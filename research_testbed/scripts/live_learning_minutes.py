"""How much does the live detector depend on who happens to visit while it learns?

    backend/.venv/Scripts/python.exe research_testbed/scripts/live_learning_minutes.py data/live/session-….bin

The live detector takes the first 250 connections for normal. In one live session a visitor was unusually busy in
that minute, and most of the password guessing that followed was missed. The rounds of a recording have only a few
learning times, so this makes more of them: every stretch of 250 visits in a row, from anywhere in the recording,
is put before every round of attacks. Then once more with busier visitors: the twelve are merged into six, four and
three, so that each makes two, three and four times as many connections.

Writes reports/live/tables/learning_minutes.csv, one line per combination. Takes about a minute.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # one processor core per detector, as in the app

import csv  # noqa: E402
import dataclasses  # noqa: E402
import sys  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

from live_report import OUT, load, replay  # noqa: E402

from adaptiveml.watch import practice  # noqa: E402
from adaptiveml.watch.detector import ATTACK, LiveDetector  # noqa: E402
from adaptiveml.watch.senders import Senders, refused  # noqa: E402

LEARN = LiveDetector().learn_first
GROUPS = {1: 12, 2: 6, 3: 4, 4: 3}  # times as busy: visitors left
STEP = 2 * LEARN                    # from one stretch to the next, so that they do not overlap


def stretches(rounds: list[list]) -> list[list]:
    """Ordinary visits only, `LEARN` in a row."""
    out = []
    for rows in rounds:
        visits = [r for r in rows if r[3] is None]
        out += [visits[k:k + LEARN] for k in range(0, len(visits) - LEARN + 1, STEP)]
    return out


def session(learning: list, rows: list, groups: int) -> list:
    """`learning` moved to just before the round's events, with the visitors merged into `groups`."""
    rest = rows[LEARN:]
    shift = rest[0][2] - learning[-1][2] - 0.1
    who = {v: practice.VISITORS[i % groups] for i, v in enumerate(practice.VISITORS)}
    crowd, out = Senders(), []
    for c, _, now, event in [(c, s, t + shift, None) for c, s, t, _ in learning] + rest:
        c = dataclasses.replace(c, src=who.get(c.src, c.src))
        out.append((c, crowd.add(c.src, c.dst_port, refused(c.x), now), now, event))
    return out


_rounds: dict = {}


def one(path: str, turn: int, stretch: int, busier: int) -> dict:
    if path not in _rounds:
        _rounds[path] = load(path)
    rounds = _rounds[path]
    rows = session(stretches(rounds)[stretch], rounds[turn], GROUPS[busier])
    said: dict = defaultdict(Counter)
    questions = 0
    for event, verdict, _, questions in replay(rows):
        said[event or ("visits", 1)][verdict.says] += 1
    share = lambda kind, time: round(said[(kind, time)][ATTACK] / max(1, sum(said[(kind, time)].values())), 4)  # noqa: E731
    return {"learning": stretch + 1, "round": turn + 1, "times_as_busy": busier, "busiest_visitor": int(max(r[1][0] for r in rows[:LEARN])),
            **{f"{kind}_{time}": share(kind, time) for kind in practice.ATTACKS for time in (1, 2)},
            "visits": sum(said[("visits", 1)].values()), "visits_called_attacks": said[("visits", 1)][ATTACK], "questions": questions}


def main() -> None:
    if len(sys.argv) != 2 or not Path(sys.argv[1]).exists():
        sys.exit(__doc__)
    path = sys.argv[1]
    rounds = load(path)
    jobs = [(path, turn, k, busier) for busier in GROUPS for k in range(len(stretches(rounds))) for turn in range(len(rounds))]
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(one, *zip(*jobs), chunksize=8))
    with (OUT / "learning_minutes.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for busier in GROUPS:
        mine = [r for r in rows if r["times_as_busy"] == busier]
        mean = lambda key: sum(r[key] for r in mine) / len(mine)  # noqa: B023, E731
        print(f"{len(mine)} sessions, visitors {busier}x as busy (up to {max(r['busiest_visitor'] for r in mine)} connections in ten seconds): "
              + ", ".join(f"{k} 2nd time {mean(f'{k}_2'):.1%}, lowest {min(r[f'{k}_2'] for r in mine):.1%}" for k in practice.ATTACKS)
              + f"; visits called attacks {sum(r['visits_called_attacks'] for r in mine) / sum(r['visits'] for r in mine):.3%}; {mean('questions'):.2f} questions")


if __name__ == "__main__":
    main()
