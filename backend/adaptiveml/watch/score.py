"""Keeps score of the live run: what each detector said, against what the practice network really did.

The detectors are never told the truth. It is known only here, from the attackers' addresses, because we
launched the attack ourselves.
"""
from __future__ import annotations

from collections import Counter, deque

from adaptiveml.watch.connections import Connection
from adaptiveml.watch.detector import ASKING, ATTACK, NORMAL, Verdict
from adaptiveml.watch.practice import ATTACKERS, ATTACKS, HARMLESS, OFFICE

SHOWN_S = 180   # seconds in the picture
FEED = 12       # latest connections in the list
YOURS, YOURS_S = 3, 60  # the person's own visits stay on top of it for a minute
SPEED_ROWS = 200
EFFORT = {"cheap": "effort_low", "medium": "effort_medium", "rich": "effort_full"}  # the controller's names, and the page's
YOU = "127.0.0.1"  # the person at this computer, visiting the website in a browser


def is_attack(c: Connection) -> bool:
    return c.src in ATTACKERS or c.dst in ATTACKERS


class Score:
    def __init__(self, start_us: int):
        self.start_us = start_us
        self.learned_at: float | None = None
        self.seconds: dict[int, Counter] = {}
        self.totals: Counter = Counter()
        self.events: list[dict] = []
        self.feed: deque = deque(maxlen=FEED)
        self.yours: deque = deque(maxlen=YOURS)
        self.us = {"ours": deque(maxlen=SPEED_ROWS), "once": deque(maxlen=SPEED_ROWS)}
        self.level: str | None = None

    def at(self, us: int) -> float:
        return round((us - self.start_us) / 1e6, 2)

    # ------------------------------------------------------------------ what happens
    def event(self, kind: str, at_us: int) -> None:
        self.events.append({"id": len(self.events), "kind": kind, "name": (ATTACKS | HARMLESS)[kind], "attack": kind in ATTACKS,
                            "from": self.at(at_us), "to": None, "sender": None, "asked_after": None, "question": None, "seen": 0,
                            "ours": Counter(), "once": Counter()})

    def event_over(self, at_us: int) -> None:
        if self.events:
            self.events[-1]["to"] = self.at(at_us)

    def add(self, c: Connection, ours: Verdict, once_attack: bool, once_ns: int, *, learning: bool) -> None:
        t, attack = self.at(c.end_us), is_attack(c)
        once = ATTACK if once_attack else NORMAL
        self.us["ours"].append(ours.ns)
        self.us["once"].append(once_ns)
        self.level = ours.level
        (self.yours if c.src == YOU else self.feed).append({
                          "t": t, "from": c.src, "you": c.src == YOU, "port": c.dst_port, "sent": int(c.x["Total Length of Fwd Packet"]),
                          "received": int(c.x["Total Length of Bwd Packet"]), "ms": round((c.end_us - c.start_us) / 1e3, 1),
                          "attack": attack, "ours": None if learning else ours.says, "once": once})
        second = self.seconds.setdefault(int(t), Counter())
        if learning:
            second["learning"] += 1
            return
        if self.learned_at is None:
            self.learned_at = t
        for who, says in (("ours", ours.says), ("once", once)):
            key = f"{who}_{_mark(attack, says)}"
            second[key] += 1
            self.totals[key] += 1
        if ours.level in EFFORT:
            second[EFFORT[ours.level]] += 1
            self.totals[EFFORT[ours.level]] += 1
        second["attacks" if attack else "normal"] += 1
        self.totals["attacks" if attack else "normal"] += 1
        event = next((e for e in reversed(self.events) if self.at(c.start_us) >= e["from"] - 0.05), None)
        if event is not None and (attack if event["attack"] else c.src == OFFICE):
            event["seen"] += 1
            event["sender"] = c.src
            event["ours"][ours.says] += 1
            event["once"][once] += 1
            if ours.says == ASKING and event["question"] is None:
                event["question"], event["asked_after"] = ours.kind, round(t - event["from"], 1)

    # ------------------------------------------------------------------ what the page shows
    def snapshot(self, now_us: int) -> dict:
        now = max(0.0, self.at(now_us))
        first = max(0, int(now) - SHOWN_S + 1)
        for s in [s for s in self.seconds if s < first]:
            del self.seconds[s]
        rows = [self.seconds.get(s, {}) for s in range(first, int(now) + 1)]
        keys = ("learning", "normal", "attacks", *(f"{who}_{m}" for who in ("ours", "once") for m in ("caught", "missed", "false")), "ours_asking", *EFFORT.values())
        return {
            "now": now, "learned_at": self.learned_at,
            "lanes": {"from": first, **{k: [r.get(k, 0) for r in rows] for k in keys}},
            "totals": {k: self.totals[k] for k in keys[1:]},
            "events": [e | {"ours": dict(e["ours"]), "once": dict(e["once"])} for e in self.events],
            "feed": [*(r for r in reversed(self.yours) if now - r["t"] < YOURS_S), *reversed(self.feed)][:FEED],
            "speed": {who: round(sum(v) / len(v) / 1e3, 1) if v else None for who, v in self.us.items()} | {"level": self.level},
        }


def _mark(attack: bool, says: str) -> str:
    """What a verdict is worth: caught, missed, a false alarm, asking, or nothing to report."""
    if says == ASKING:
        return "asking"
    if attack:
        return "caught" if says == ATTACK else "missed"
    return "false" if says == ATTACK else "quiet"
