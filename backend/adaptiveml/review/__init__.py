"""Human confirmations: ask a person about a few rows, and use the answers until the labels arrive.

With late labels a model stays blind to a new kind of traffic for a full label delay. This layer sits
on top of any method. It may ask one person `per_hour` questions an hour (a token bucket, so unused
questions can be saved up to `burst`), and none while `max_waiting` are unanswered. An answer takes `answer_time` and is remembered:
rows that closely resemble an answered row are served with that answer, until the ordinary labels have
had time to teach the model (`hold` label delays). One person answers one question at a time. The model itself is never touched, so the layer can
be judged on its own. It is a nearest-neighbour memory with a query rule, not a new learner.

Which rows are asked about (`policy`):
- "groups": rows unlike anything labelled or asked about before, once at least `group_size` similar
  ones have turned up recently. One odd row is noise; a group of alike, unknown rows is news.
- "unlike": a random choice among the rows unlike anything asked about before.
- "alerts": a random choice among the rows the model flags as attacks (today's usual practice).
- "random": a random choice among all rows.
The random policies use the same budget, answers and memory, so they isolate the value of choosing.

Rows are compared by the mean absolute difference of signed-log inputs. Raw inputs are used, so the
distance does not move when the model's scaler adapts.
"""
from __future__ import annotations

import random
from collections import deque
from time import perf_counter_ns

import numpy as np

from adaptiveml.config import ReviewConfig


class _Rows:
    """A ring of row vectors with a value and a time each, searched by distance."""

    def __init__(self, size: int, width: int):
        self.v = np.full((size, width), np.inf, dtype=np.float32)
        self.value = [None] * size
        self.at = np.full(size, -1e18)
        self.n = 0
        self.next = 0

    def add(self, v, value, at: float) -> int:
        k, size = self.next, len(self.value)
        self.v[k], self.value[k], self.at[k] = v, value, at
        self.next = (k + 1) % size
        self.n = min(self.n + 1, size)
        return k

    def distances(self, v):
        return np.abs(self.v[: self.n] - v).mean(axis=1)


class Reviewer:
    def __init__(self, features, cfg: ReviewConfig, *, label_delay: float, seed: int, positive=True):
        self.features, self.cfg, self.positive = tuple(features), cfg, positive
        self.hold = cfg.hold * label_delay
        self.free_at = -1e18  # when the person is done with the questions asked so far
        self.tokens, self.last = 1.0, None
        self.rng = random.Random(seed)
        width = len(self.features)
        self.known = _Rows(cfg.known_rows, width)      # labelled rows, one per kind of traffic
        self.recent = _Rows(cfg.recent_rows, width)    # recent rows unlike any known or asked row
        self.asked = _Rows(max(1, cfg.memory_rows), width)  # rows sent to the person, answered or not
        self.waiting: deque = deque()                  # (time due, slot in `asked`, time asked, true label)
        self.answers = [None] * len(self.asked.value)
        self.questions: list[tuple[int, bool]] = []    # (row, the model's prediction)
        self.changed = 0                               # served answers that differ from the model

    def vector(self, x: dict):
        v = np.fromiter((x[f] for f in self.features), dtype=np.float64, count=len(self.features))
        return self.squash(v)

    @staticmethod
    def squash(v):
        v = np.nan_to_num(v, nan=0.0, posinf=0.0, neginf=0.0)
        return (np.sign(v) * np.log1p(np.abs(v))).astype(np.float32)

    # ------------------------------------------------------------------ per row
    def serve(self, i: int, v, y_pred, y, now: float):
        """The answer to serve for row i. `y` is the person's answer if this row is asked about; it is
        kept aside until the person has had time to give it. `now` is the recorded time (s)."""
        cfg = self.cfg
        while self.waiting and self.waiting[0][0] <= now:
            _, slot, asked_at, truth = self.waiting.popleft()
            if self.asked.at[slot] == asked_at:
                self.answers[slot] = truth
        if self.last is not None:
            self.tokens = min(cfg.burst, self.tokens + (now - self.last) * cfg.per_hour / 3600)
        self.last = now
        served, near_asked = y_pred, False
        if self.asked.n:
            d = self.asked.distances(v)
            d[now - self.asked.at[: self.asked.n] > self.hold] = np.inf
            k = int(d.argmin())
            if d[k] <= cfg.radius:
                near_asked = True
                if self.answers[k] is not None:
                    served = self.answers[k]
                    self.changed += served != y_pred
        wanted = self._wants(i, v, y_pred, near_asked)
        if wanted and self.tokens >= 1 and len(self.waiting) < cfg.max_waiting:
            self.tokens -= 1
            slot = self.asked.add(v, None, now)
            self.answers[slot] = None
            self.free_at = max(self.free_at, now) + cfg.answer_time
            self.waiting.append((self.free_at, slot, now, y))
            self.questions.append((i, y_pred))
        return served

    def _wants(self, i: int, v, y_pred, near_asked: bool) -> bool:
        cfg = self.cfg
        if cfg.policy == "random":
            return self.rng.random() < cfg.pick
        if cfg.policy == "alerts":
            return y_pred == self.positive and self.rng.random() < cfg.pick
        if cfg.policy == "unlike":
            return not near_asked and self.rng.random() < cfg.pick
        if near_asked or (self.known.n and self.known.distances(v).min() <= cfg.radius):
            return False
        alike = 0
        if self.recent.n:
            alike = int((self.recent.distances(v) <= cfg.radius).sum())
        self.recent.add(v, None, i)
        return alike + 1 >= cfg.group_size

    def learn(self, i: int, v, y) -> None:
        """A row's ordinary label has arrived: its kind of traffic is known from now on."""
        if self.cfg.policy != "groups":
            return
        if self.known.n and self.known.distances(v).min() <= self.cfg.radius:
            return
        self.known.add(v, y, i)

    def report(self) -> dict:
        return {"policy": self.cfg.policy, "questions": len(self.questions),
                "questions_on_alerts": sum(p == self.positive for _, p in self.questions),
                "predictions_changed": self.changed, "hold": self.hold}


class ReviewedMethod:
    """A method's per-row `process` with the review layer on top, for the engine. The method learns
    exactly as it would alone; only the served prediction can change. The layer's time counts as
    controller time and is included in the service time."""

    def __init__(self, process, pipe, reviewer: Reviewer, clock, *, warmup: int, label_delay_s: float):
        self.inner, self.pipe, self.reviewer, self.clock = process, pipe, reviewer, clock
        self.warmup, self.delay = warmup, label_delay_s
        self.pending: deque = deque()  # (time served, row, vector, label) until the label is due
        self.rows = self.ns = 0

    def process(self, i, x, y):
        y_pred, service, stages = self.inner(i, x, y)
        start = perf_counter_ns()
        reviewer = self.reviewer
        v = reviewer.vector(x)
        if i < self.warmup:
            reviewer.learn(i, v, y)
            return y_pred, service, stages
        now, pending = self.clock(), self.pending
        while pending and pending[0][0] <= now - self.delay:
            reviewer.learn(*pending.popleft()[1:])
        pending.append((now, i, v, y))
        served = reviewer.serve(i, v, y_pred, y, now)
        elapsed = perf_counter_ns() - start
        self.rows += 1
        self.ns += elapsed
        self.pipe.controller_cost_ns[0] += elapsed
        stages = list(stages)
        stages[4] += elapsed
        return served, service + elapsed, tuple(stages)

    def report(self) -> dict:
        return self.reviewer.report() | {"mean_us": self.ns / self.rows / 1e3 if self.rows else None}
