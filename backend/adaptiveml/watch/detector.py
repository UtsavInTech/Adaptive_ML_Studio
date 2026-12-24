"""Ours, live: judge every connection, ask a person about what is new, and learn from the answer.

In the experiments every connection comes with its right answer sooner or later. On a live network
nobody supplies one. So the live detector has two sources of truth, and learns from nothing else:

1. **The first `learn_first` connections count as normal.** Somebody starts the detector at a quiet
   moment; from these it learns what ordinary traffic looks like here.
2. **A person's answers.** When `group_size` connections that resemble nothing it knows turn up within
   `RECENT_S` seconds, all alike or all from one sender, it asks one question about the whole group: is
   this an attack?

How a connection is judged:
- like ordinary traffic from the learning time, or like something the person has answered → that answer;
- like a group that is waiting for an answer → "asking";
- like both ordinary traffic and an attack, or like nothing known → the model decides.

The model is "Ours" from the results: the same tree, drift detection and effort controller, with the
small device's limits. It learns every connection whose kind is known, including those that came while
the question waited. A connection the model had to decide is judged but never learned from: a guess is
not a fact.

An answer teaches many connections of one sort at once, and a model that sees nothing but attacks for a
while ends up calling everything an attack. So between them it practises kept connections of the other
sort, one for one.

One sender doing one thing is one question. An attack changes as it gets going (its sender's numbers
climb), so a group may grow with it, and a second group from the same sender joins the question that is
still waiting. Addresses are used for this grouping and shown to the person; they are never an input.

"Alike" is a distance: the mean difference over the 83 numbers of the connection (on a log scale, so
that 10 against 20 counts like 1,000 against 2,000), plus `SENDER_WEIGHT` for the sender's three.

"Normal" is not believed for ever. The answer was given about `group_size` connections. If `AGAIN` times as
many come within the same `RECENT_S` seconds, it asks once more and waits. (Added after the test on the
recorded Thursday, where one "normal" about a small group waved a whole port scan through.)

An answer can be changed. Then everything learned is thrown away and learned again from the kept
connections with the right answers: a wrong answer leaves no trace.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from statistics import median
from time import perf_counter_ns

import numpy as np

from adaptiveml.config import EvaluationConfig, FeatureSelectionConfig, PipelineConfig, TrialConfig, derive_seed
from adaptiveml.config.profiles import SMALL_SIM, apply_profile, per_sample_budget_ns
from adaptiveml.effort_controller import EffortController
from adaptiveml.pipeline import MethodPipeline, method_spec
from adaptiveml.review import Reviewer
from adaptiveml.watch import connections, senders
from adaptiveml.watch.connections import Connection

FEATURES = (*connections.FEATURES, *senders.FEATURES)
SENDER_WEIGHT = 0.5
KEEP = 400          # connections kept per kind, to learn from when an answer comes or changes
RECENT, RECENT_S = 200, 60  # unfamiliar connections remembered while waiting for more of the same
AGAIN = 20          # a group called normal is asked about again when it comes this many times as often
PRACTICE_ROWS = 50  # how the model does on its own is reported over this many connections of a kind
NORMAL, ATTACK, ASKING = "normal", "attack", "asking"

_SCALE = np.array([1 / len(connections.FEATURES)] * len(connections.FEATURES) + [SENDER_WEIGHT] * len(senders.FEATURES), dtype=np.float32)


def vector(x: dict) -> np.ndarray:
    """A connection as a point: the distance between two is the sum of absolute differences."""
    return Reviewer.squash(np.fromiter((x[f] for f in FEATURES), dtype=np.float64, count=len(FEATURES))) * _SCALE


class _Points:
    """Remembered connections as points, each with an owner. One growing block of memory, so that a lookup
    stays fast with thousands of them."""

    def __init__(self):
        self._v, self._owner, self.n = np.empty((256, len(FEATURES)), dtype=np.float32), np.empty(256, dtype=np.int64), 0

    def add(self, v: np.ndarray, owner: int) -> None:
        if self.n == len(self._v):
            self._v = np.concatenate([self._v, np.empty_like(self._v)])
            self._owner = np.concatenate([self._owner, np.empty_like(self._owner)])
        self._v[self.n], self._owner[self.n] = v, owner
        self.n += 1

    def nearest(self, v: np.ndarray) -> tuple[float, int]:
        """The distance to the closest point, and whose it is."""
        if not self.n:
            return np.inf, -1
        d = np.abs(self._v[:self.n] - v).sum(axis=1)
        k = int(d.argmin())
        return float(d[k]), int(self._owner[k])

    def nearest_of(self, owner: int, v: np.ndarray) -> float:
        mine = self._v[:self.n][self._owner[:self.n] == owner]
        return float(np.abs(mine - v).sum(axis=1).min()) if len(mine) else np.inf


@dataclass(slots=True)
class Kind:
    """A group of connections alike that the person was asked about."""

    id: int
    asked_at: float
    facts: dict
    attack: bool | None = None  # None until answered
    answered_at: float | None = None
    seen: int = 0
    rows: deque = field(default_factory=lambda: deque(maxlen=KEEP))
    own: deque = field(default_factory=lambda: deque(maxlen=PRACTICE_ROWS))  # did the model alone say the same?
    taught: bool | None = None  # the answer the model has learned
    again: int = 0              # how often it was asked about again
    limit: int = 0              # this many within RECENT_S are too many for "normal"
    times: deque = field(default_factory=deque)


@dataclass(frozen=True, slots=True)
class Verdict:
    says: str                 # normal, attack or asking
    kind: int | None          # the question it belongs to
    ns: int                   # computing time, learning included
    level: str | None = None  # the effort spent, once the learning is over
    asks: bool = False        # this connection raised a question


class LiveDetector:
    def __init__(self, *, learn_first: int = 250, group_size: int = 15, radius: float = 0.5, seed: int = 11):
        self.learn_first, self.group_size, self.radius, self.seed = learn_first, group_size, radius, seed
        self.kinds: list[Kind] = []
        self.first_rows: list[dict] = []       # the learning connections
        self._usual, self._asked = _Points(), _Points()  # ordinary traffic; the questions' traffic
        self.ordinary: deque = deque(maxlen=KEEP)  # ordinary connections to practise between attacks
        self._recent: deque = deque(maxlen=RECENT)
        self.unfamiliar = 0                    # connections that resembled nothing and were too few to ask about
        self.own: deque = deque(maxlen=PRACTICE_ROWS)  # did the model alone call ordinary traffic normal?
        self._start_model()

    # ------------------------------------------------------------------ the model
    def _start_model(self) -> None:
        # All inputs stay in use: in the learning rows there is only normal traffic, so nothing says yet
        # which inputs tell an attack apart.
        cfg = TrialConfig(methods=("effort",), profile=SMALL_SIM, evaluation=EvaluationConfig(warmup=self.learn_first),
                          pipeline=PipelineConfig(feature_selection=FeatureSelectionConfig(k=len(FEATURES))))
        self.pipe = MethodPipeline(method_spec("effort", apply_profile(cfg.pipeline, cfg.profile, cap_model_memory=False)), FEATURES,
                                   warmup=self.learn_first, seed=derive_seed(self.seed, "live"))
        self.control = EffortController(self.pipe, cfg.controller, cfg.profile.budgets, per_sample_budget_ns(cfg.profile, None))
        self.learned = 0

    def _learn(self, x: dict, attack: bool) -> bool:
        """Learn one connection. Returns what the model said about it just before."""
        said, _, _ = self.control.process(self.learned, x, attack)
        self.learned += 1
        self.pipe.events.clear()
        return bool(said)

    def _guess(self, x: dict) -> bool:
        active = self.pipe.active
        _, scaled = self.pipe.pre.transform(x, active.features)
        said = active.model.predict_one(scaled)
        return bool(said)

    # ------------------------------------------------------------------ one connection
    @property
    def ready(self) -> bool:
        return self.learned >= self.learn_first

    def judge(self, c: Connection, sender: tuple[float, float, float], now: float) -> Verdict:
        start = perf_counter_ns()
        x = c.x | dict(zip(senders.FEATURES, sender))
        v = vector(x)
        if not self.ready:
            self.first_rows.append(x)
            self.ordinary.append(x)
            if self._usual.nearest(v)[0] > self.radius / 2:
                self._usual.add(v, -1)
            self._learn(x, False)
            return Verdict(NORMAL, None, perf_counter_ns() - start)
        level = self.control.levels[self.control.level].name
        near_ordinary, _ = self._usual.nearest(v)
        near, owner = self._asked.nearest(v)
        k = self.kinds[owner] if near < near_ordinary else None
        asks = False
        if min(near, near_ordinary) > self.radius:
            before = len(self.kinds)
            says, kind = self._unfamiliar(c, x, v, now)
            asks = len(self.kinds) > before
        elif k is None:
            says, kind = NORMAL, None
            self.ordinary.append(x)
            self.own.append(not self._learn(x, False))
        elif near_ordinary <= self.radius and k.attack is not False:  # it could be either
            says, kind = ATTACK if self._guess(x) else NORMAL, None
        else:
            kind = k.id
            k.seen += 1
            k.rows.append(x)
            if near > self.radius / 2 and c.src == k.facts["senders"][0]:
                self._asked.add(v, k.id)
            if k.attack is False and self._too_many(k, now):
                k.attack, k.answered_at, k.asked_at, k.again = None, None, now, k.again + 1
                k.facts = k.facts | {"connections": k.limit, "seconds": round(now - k.times[0], 1)}
                k.limit *= AGAIN
                k.times = deque(maxlen=k.limit)
                asks = True
            if k.attack is None:
                says = ASKING
            else:
                k.own.append(self._learn(x, k.attack) == k.attack)
                says = ATTACK if k.attack else NORMAL
        return Verdict(says, kind, perf_counter_ns() - start, level, asks)

    @staticmethod
    def _too_many(k: Kind, now: float) -> bool:
        k.times.append(now)
        return len(k.times) == k.limit and now - k.times[0] <= RECENT_S

    def _unfamiliar(self, c: Connection, x: dict, v: np.ndarray, now: float) -> tuple[str, int | None]:
        recent = self._recent
        recent.append((now, c, x, v))
        while recent[0][0] < now - RECENT_S:
            recent.popleft()
        group = [r for r in recent if r[1].src == c.src]
        if len(group) < self.group_size:
            group = [r for r in recent if np.abs(r[3] - v).sum() <= self.radius]
        if len(group) < self.group_size:
            self.unfamiliar += 1
            return (ATTACK if self._guess(x) else NORMAL), None
        about = facts([r[1] for r in group], [r[2] for r in group])
        kind = next((k for k in self.waiting if k.facts["senders"][0] == about["senders"][0]), None)
        if kind is None:
            limit = AGAIN * self.group_size
            kind = Kind(len(self.kinds), now, about, limit=limit, times=deque(maxlen=limit))
            self.kinds.append(kind)
        for r in reversed(group):  # the newest first: what comes next resembles it most
            if self._asked.nearest_of(kind.id, r[3]) > self.radius / 2:
                self._asked.add(r[3], kind.id)
        kind.seen += len(group)
        kind.rows.extend(r[2] for r in group)
        taken = {id(r) for r in group}
        self._recent = deque((r for r in recent if id(r) not in taken), maxlen=RECENT)
        return ASKING, kind.id

    # ------------------------------------------------------------------ the person
    def answer(self, kind_id: int, attack: bool, now: float) -> int:
        """The person's answer to a question, or a change of mind. Returns how many connections it taught."""
        kind = self.kinds[kind_id]
        if kind.attack == attack:
            return 0
        changed = kind.taught is not None and kind.taught != attack
        kind.attack, kind.answered_at = attack, now
        kind.own.clear()
        if changed:
            self._start_model()
            for x in self.first_rows:
                self._learn(x, False)
            for k in self.kinds:
                k.taught = None
                if k.attack is not None:
                    self._teach(k)
        else:
            self._teach(kind)
        return len(kind.rows)

    def _teach(self, kind: Kind) -> None:
        kind.taught = kind.attack
        other = list(self.ordinary) if kind.attack else [x for k in self.kinds if k.attack for x in k.rows]
        for j, x in enumerate(kind.rows):
            self._learn(x, kind.attack)
            if other:
                self._learn(other[-1 - j % len(other)], not kind.attack)

    @property
    def usual(self) -> int | None:
        """How many connections an ordinary sender finishes in ten seconds, from the learning time."""
        return round(median(x[senders.FEATURES[0]] for x in self.first_rows)) if self.ready else None

    @property
    def waiting(self) -> list[Kind]:
        return [k for k in self.kinds if k.attack is None]


def facts(group: list[Connection], rows: list[dict]) -> dict:
    """What a person needs to decide, in numbers they can picture."""
    ports = Counter(c.dst_port for c in group)
    return {
        "connections": len(group),
        "senders": [s for s, _ in Counter(c.src for c in group).most_common(3)],
        "sender_count": len({c.src for c in group}),
        "ports": len(ports),
        "port": ports.most_common(1)[0][0],
        "seconds": round((group[-1].end_us - group[0].end_us) / 1e6, 1),
        "sender_connections": int(median(x[senders.FEATURES[0]] for x in rows)),
        "refused": round(sum(senders.refused(x) for x in rows) / len(rows), 2),
        "sent": int(median(x["Total Length of Fwd Packet"] for x in rows)),
        "received": int(median(x["Total Length of Bwd Packet"] for x in rows)),
        "ms": round(median(x["Flow Duration"] for x in rows) / 1e3, 1),
    }
