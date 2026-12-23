"""Record the Demo page's run, so the page can also play without a server.

    backend/.venv/Scripts/python.exe research_testbed/scripts/export_demo.py      (Windows)
    backend/.venv/bin/python research_testbed/scripts/export_demo.py              (macOS, Linux)

The demo replays 60,000 real connections of Friday 7 July 2017 (CIC-IDS2017, corrected) through three
detectors at once:

    rows      0-12,000  learning: all three learn; the stretch holds a real attack, a port scan
    rows 12,000-17,833  the port scan goes on: an attack all three have learned
    rows 17,833-38,178  normal traffic
    rows 38,178-60,000  a DDoS flood begins: an attack none of them has seen

Friday played no part in designing or calibrating the controller. The detectors' decisions do not
depend on measured time, so every run gives the same counts; only the times differ between computers.

Writes frontend/src/demo/friday.json: the definition (which the page also uses to start the live run)
and, per block of 100 connections, what each detector caught, missed and wrongly flagged, and its mean
time per connection. Close other programs first: the times are measured. Takes about 40 seconds.
"""
from __future__ import annotations

import csv
import json
import os
import platform
import sys
import time
from datetime import datetime, timedelta
from itertools import islice
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from adaptiveml.config import TrialConfig  # noqa: E402
from adaptiveml.config.profiles import BUILTIN_PROFILES  # noqa: E402
from adaptiveml.engine import run_trial  # noqa: E402
from adaptiveml.engine.steady import keep_full_speed  # noqa: E402
from adaptiveml.experiments.environment import capture_environment  # noqa: E402
import adaptiveml.stream.static as static  # noqa: E402

OUT = ROOT / "frontend" / "src" / "demo" / "friday.json"
START, WARMUP, LENGTH, BLOCK = 1_930_000, 12_000, 60_000, 100
METHODS = ["static", "incremental", "effort"]
CONFIG = {
    "seed": 11,
    "methods": METHODS,
    "stream": {"scenario": "csv", "dataset": "cicids2017", "noise": 0, "start": START, "length": LENGTH},
    "evaluation": {"warmup": WARMUP, "block_size": BLOCK},
    "profile": "small_sim",
}
# The dataset's timestamps are UTC. Its authors list attack times in local time (Fredericton, UTC-3 in
# July): the DDoS is listed at 15:56 and starts at 18:56:42 here.
LAB_OFFSET = timedelta(hours=-3)


def clock(path: Path, every: int) -> list[list]:
    """[row, local time] at every `every` rows of the demo, from each connection's recorded end."""
    out = []
    with path.open(newline="", encoding="utf-8") as f:
        column = next(csv.reader([next(f)])).index("ts_end")
        for i, row in enumerate(csv.reader(islice(f, START, START + LENGTH))):
            if i % every == 0:
                out.append([i, (datetime.fromisoformat(row[column]) + LAB_OFFSET).strftime("%H:%M:%S")])
    return out


def phases(schedule: dict) -> list[dict]:
    """The stretches after the learning rows, from the dataset's own attack dates."""
    inside = [p for p in schedule["attack_periods"] if p["end_row"] >= START and p["start_row"] < START + LENGTH]
    scan = next(p for p in inside if p["attack_type"] == "Portscan")
    flood = next(p for p in inside if p["attack_type"] == "DDoS")
    a, b = scan["end_row"] + 1 - START, flood["start_row"] - START
    return [
        {"key": "known", "from": WARMUP, "to": a, "attack": "Port scan"},
        {"key": "quiet", "from": a, "to": b, "attack": None},
        {"key": "new", "from": b, "to": LENGTH, "attack": "DDoS"},
    ]


def main() -> None:
    os.environ.setdefault("PYTHONHASHSEED", "0")
    entry = next(e for e in static.catalog() if e["id"] == "cicids2017")
    if not entry["available"]:
        sys.exit("The network dataset is missing. Run scripts/prepare_cicids2017.py first.")
    data = static.DATA_ROOT / entry["file"]
    schedule = json.loads((static.DATA_ROOT / entry["schedule"]).read_text(encoding="utf-8"))
    cfg = TrialConfig.model_validate(CONFIG | {"profile": BUILTIN_PROFILES["small_sim"].model_dump()})
    keep_full_speed()
    print("Running the demo at full speed…")
    result = run_trial(cfg)
    env = capture_environment()
    tracks = {}
    for method in METHODS:
        blocks = [b for b in result.blocks[method] if b["start"] >= WARMUP]
        tracks[method] = {k: [b[k] for b in blocks] for k in ("tp", "fn", "fp")}
        tracks[method]["us"] = [round(b["service_mean_ns"] / 1e3, 1) for b in blocks]
        s = result.summaries[method]["scores_after_warmup"]
        print(f"  {method:12s} caught {s['tp']:,} of {s['tp'] + s['fn']:,}, false alarms {s['fp']:,}, "
              f"{result.summaries[method]['latency_us']['mean']:.0f} µs per connection")
    payload = {
        "about": "Written by research_testbed/scripts/export_demo.py. Do not edit by hand.",
        "name": "Demo: a new attack arrives",
        "date": "Friday 7 July 2017",
        "config": CONFIG,
        "dataset_sha256": entry["sha256"],
        "phases": phases(schedule),
        "clock": clock(data, 500),
        "recorded": {
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "computer": env.get("cpu_name") or env.get("cpu") or platform.processor(),
            "os": platform.system(),
        },
        "tracks": tracks,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
