"""The live detector on another network: the recorded lab of CIC-IDS2017, with nobody giving right answers.

    backend/.venv/Scripts/python.exe research_testbed/scripts/live_on_lab.py tune       (Tuesday, Wednesday)
    backend/.venv/Scripts/python.exe research_testbed/scripts/live_on_lab.py heldout    (Thursday, Friday)

The Live page watches a practice network of our own making. This runs the same detector, unchanged, on a
network somebody else recorded. In all other tests on this dataset the detector is told whether it was right,
at once or an hour later. Here it never is. It has what it has on the Live page:

- the first `learn` connections of the day count as normal (no attack happens in them, by the dataset's dates);
- a person who answers its questions, one at a time, 30 seconds each. The person is simulated and always right:
  the answer is the dataset's label of the connection that raised the question.

The sender's three numbers come from the raw files' source addresses. `learn` and `group` were chosen on
Tuesday and Wednesday and written to reports/live/lab_chosen.json before Thursday and Friday were run
(tables/lab_heldout.csv). Thursday failed: one "normal" about a small group let a port scan through. The
detector now asks again when something called normal comes 20 times as often. `after` runs all four days with
that rule (tables/lab_after.csv). It is not a fair test any more for Thursday, which gave the idea.

    backend/.venv/Scripts/python.exe research_testbed/scripts/live_on_lab.py after      (all four days)

Needs research_testbed/deep/prepare.py's fast copy of the dataset. A day takes two to five minutes.
"""
from __future__ import annotations

import csv
import itertools
import json
import sys
import time
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from adaptiveml.watch import connections  # noqa: E402
from adaptiveml.watch.connections import Connection  # noqa: E402
from adaptiveml.watch.detector import ASKING, ATTACK, LiveDetector  # noqa: E402
from adaptiveml.watch.senders import Senders  # noqa: E402

FAST = ROOT / "data" / "cicids2017" / "prepared" / "fast"
OUT = ROOT / "research_testbed" / "reports" / "live"
STARTS = {"tuesday": 371_624, "wednesday": 693_702, "thursday": 1_190_343, "friday": 1_552_419}
ENDS = dict(zip(STARTS, [*list(STARTS.values())[1:], 2_099_976]))
ANSWER_S = 30
GRID = [{"learn": n, "group": g} for n, g in itertools.product((5_000, 10_000), (15, 30))]


def run(day: str, learn: int, group: int, asks: bool = True) -> tuple[dict, list[dict]]:
    a, b = STARTS[day], ENDS[day]
    load = lambda name: np.load(FAST / f"{name}.npy", mmap_mode="r")[a:b]  # noqa: E731
    x, y, kind = np.asarray(load("x"), dtype=np.float64), np.asarray(load("y")), np.asarray(load("kind"))
    end, src = load("end").tolist(), load("src").tolist()
    names = json.loads((FAST / "kinds.json").read_text(encoding="utf-8"))
    assert not y[:learn].any(), "an attack inside the learning connections"
    detector, crowd = LiveDetector(learn_first=learn, group_size=group), Senders()
    due: deque = deque()
    free_at, questions, says = 0.0, [], np.empty(len(y), dtype="U6")
    begin = time.perf_counter()
    for i in range(len(y)):
        now, row = end[i], x[i]
        while due and due[0][0] <= now:
            _, q, answer = due.popleft()
            detector.answer(q, answer, now)
        c = Connection(str(src[i]), "", 0, int(row[0]), 0, int(now * 1e6), dict(zip(connections.FEATURES, row.tolist())))
        verdict = detector.judge(c, crowd.add(src[i], int(row[0]), row[6] == 0, now), now)
        says[i] = verdict.says
        if verdict.asks:
            free_at = max(free_at, now) + ANSWER_S
            if asks:
                due.append((free_at, verdict.kind, bool(y[i])))
            questions.append((now, names[kind[i]]))
    seconds = time.perf_counter() - begin
    judged = np.arange(len(y)) >= learn
    count = lambda truth, said: int((judged & (y == truth) & (says == said)).sum())  # noqa: E731
    attacks, normal = int((judged & y).sum()), int((judged & ~y).sum())
    hours = (end[-1] - end[0]) / 3600
    again = sum(k.again for k in detector.kinds)
    result = {"day": day, "learn": learn, "group": group, "person": asks, "connections": len(y), "attacks": attacks,
              "caught": count(True, ATTACK), "asking": count(True, ASKING), "missed": attacks - count(True, ATTACK) - count(True, ASKING),
              "caught_share": count(True, ATTACK) / attacks, "asking_share": count(True, ASKING) / attacks,
              "false_alarms": count(False, ATTACK), "false_share": count(False, ATTACK) / normal, "normal_asking": count(False, ASKING),
              "questions": len(questions), "asked_again": again, "questions_about_normal": sum(k == "BENIGN" or "Attempted" in k for _, k in questions),
              "questions_an_hour": len(questions) / hours, "us_per_connection": seconds / len(y) * 1e6}
    kinds = [{"day": day, "attack": names[k], "connections": int(m.sum()), "caught": int((says[m] == ATTACK).sum()), "asking": int((says[m] == ASKING).sum()),
              "questions": Counter(q for _, q in questions)[names[k]]}
             for k in np.unique(kind[y]) if (m := judged & y & (kind == k)).any()]
    return result, kinds


def show(r: dict) -> None:
    print(f"{r['day']:9s} learn {r['learn']:6,d} group {r['group']}{'' if r['person'] else ' nobody answers'}: caught {r['caught_share']:.1%}, waiting for an answer {r['asking_share']:.1%}, "
          f"missed {r['missed']:,} of {r['attacks']:,}; false alarms {r['false_alarms']:,} ({r['false_share']:.2%}); {r['questions']} questions "
          f"({r['questions_an_hour']:.0f} an hour, {r['questions_about_normal']} about normal traffic); {r['us_per_connection']:.0f} µs", flush=True)


def main() -> None:
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step not in ("tune", "heldout", "after"):
        sys.exit(__doc__)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    if step == "tune":
        jobs = [(d, g["learn"], g["group"]) for g in GRID for d in ("tuesday", "wednesday")]
    else:
        chosen = json.loads((OUT / "lab_chosen.json").read_text(encoding="utf-8"))
        jobs = [(d, chosen["learn"], chosen["group"]) for d in (("thursday", "friday") if step == "heldout" else STARTS)]
    results, kinds = [], []
    with ProcessPoolExecutor(8) as pool:
        for r, k in pool.map(run, *zip(*jobs)):
            show(r)
            results.append(r)
            kinds += [{"learn": r["learn"], "group": r["group"], **row} for row in k]
    write(OUT / "tables" / f"lab_{step}.csv", results)
    write(OUT / "tables" / f"lab_{step}_by_attack.csv", kinds)
    if step == "tune":
        # What a person at the screen loses: an attack let through, or a false alarm. Waiting costs nothing here.
        lost = {json.dumps(g): sum(r["missed"] + r["false_alarms"] for r in results if (r["learn"], r["group"]) == (g["learn"], g["group"])) for g in GRID}
        best = json.loads(min(lost, key=lost.get))
        print("missed + false alarms on both days:", lost, "\nchosen:", best)
        (OUT / "lab_chosen.json").write_text(json.dumps(best | {"chosen_on": ["tuesday", "wednesday"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, indent=1) + "\n",
                                             encoding="utf-8", newline="\n")


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()} for r in rows])


if __name__ == "__main__":
    main()
