"""The live detector's network on the recorded days, told every answer: the fair comparison with our tree.

    backend/.venv/Scripts/python.exe research_testbed/scripts/network_on_days.py mistakes     (about a minute)
    backend/.venv/Scripts/python.exe research_testbed/scripts/network_on_days.py time         (close other programs first)

Runs backend/adaptiveml/watch/network.py exactly as the live detector uses it, on the 83 numbers of each
connection. Like our detectors in the main results it knows nothing in the morning, starts from the first
1,000 connections of the day, judges each of the others before it is told the answer, and learns.

    always      a learning step after every block of 32 connections
    our rule    after a mistake every block, until it has been right 2,000 times in a row; then 1 block in 20

Its settings were chosen on Tuesday and Wednesday (and on recordings of the practice network) before Thursday
and Friday were run. Our rule was changed once after that, again on Tuesday, Wednesday and the practice network,
and Thursday and Friday were run a second time. The first rule's results are kept in
tables/live_network_first_rule.csv; its code is commit 35b0297.

Writes reports/deep/tables/live_network.csv and live_network_time.csv.
Needs research_testbed/deep/prepare.py's fast copy of the dataset.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # one processor core, as for our other detectors

import csv  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from adaptiveml.engine.steady import keep_full_speed  # noqa: E402
from adaptiveml.watch import network  # noqa: E402

FAST = ROOT / "data" / "cicids2017" / "prepared" / "fast"
OUT = ROOT / "research_testbed" / "reports" / "deep" / "tables"
STARTS = {"tuesday": 371_624, "wednesday": 693_702, "thursday": 1_190_343, "friday": 1_552_419}
ENDS = dict(zip(STARTS, [*list(STARTS.values())[1:], 2_099_976]))
FIRST, SEEDS, CALM = 1_000, (11, 12, 13), network.CALM


def run(day: str, rule: str, seed: int, connections: int | None = None) -> dict:
    keep_full_speed()
    network.CALM = CALM if rule == "our rule" else 10**9
    a = STARTS[day]
    b = ENDS[day] if connections is None else a + connections
    x = np.nan_to_num(np.asarray(np.load(FAST / "x.npy", mmap_mode="r")[a:b]), nan=0.0, posinf=0.0, neginf=0.0)
    x = (np.sign(x) * np.log1p(np.abs(x))).astype(np.float32)
    truth = np.load(FAST / "y.npy")[a:b]
    answers, said = truth.tolist(), np.empty(b - a, dtype=bool)
    model = network.NetworkLearner(x.shape[1], FIRST, seed)
    begin = time.perf_counter()
    for i in range(b - a):
        said[i] = model.learn(x[i], answers[i])
    seconds = time.perf_counter() - begin
    s, t = said[FIRST:], truth[FIRST:]
    return {"day": day, "rule": rule, "seed": seed, "connections": len(t), "attacks": int(t.sum()), "caught_share": float((s & t).sum() / t.sum()) if t.any() else 0.0,
            "false_share": float((s & ~t).sum() / (~t).sum()), "mistakes": int((s != t).sum()),
            "blocks_learned": (model.net.steps - network.FIRST_STEPS) / model._blocks, "us_per_connection": seconds / (b - a) * 1e6}


def main() -> None:
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "mistakes":
        jobs = [(d, r, s) for d in STARTS for r in ("always", "our rule") for s in SEEDS]
        with ProcessPoolExecutor(8) as pool:
            rows = list(pool.map(run, *zip(*jobs)))
        for d in STARTS:
            for r in ("always", "our rule"):
                mine = [x for x in rows if (x["day"], x["rule"]) == (d, r)]
                print(f"{d:9s} {r:8s} mistakes " + " / ".join(f"{x['mistakes']:,}" for x in mine) + f"   caught {np.mean([x['caught_share'] for x in mine]):.1%}"
                      f"   false alarms {np.mean([x['false_share'] for x in mine]):.2%}   learned from {np.mean([x['blocks_learned'] for x in mine]):.0%} of the blocks")
        write(OUT / "live_network.csv", [{k: v for k, v in r.items() if k != "us_per_connection"} for r in rows])
    elif step == "time":
        rows = [run("thursday", r, s, 200_000) for s in SEEDS for r in ("always", "our rule")]
        for r in ("always", "our rule"):
            print(f"{r:8s} " + " / ".join(f"{x['us_per_connection']:.1f}" for x in rows if x["rule"] == r) + " µs per connection")
        write(OUT / "live_network_time.csv", [{k: r[k] for k in ("day", "rule", "seed", "connections", "blocks_learned", "us_per_connection")} for r in rows])
    else:
        sys.exit(__doc__)


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()} for r in rows])


if __name__ == "__main__":
    main()
