"""Fast and slow drift on data that has nothing to do with networks, with the controller of the main test.

    backend/.venv/Scripts/python.exe research_testbed/scripts/slow_drift.py run       (about ten minutes)
    backend/.venv/Scripts/python.exe research_testbed/scripts/slow_drift.py report

The main test has one kind of data, and its drift is mostly sudden. This runs the same approaches, with the same
settings and the same small device's limits, on two small public datasets (scripts/prepare_kaggle.py):

    electricity     45,312 half hours: does the price rise or fall? Noisy, the answer changes in 15% of the rows
    room occupancy  20,560 minutes: is somebody in the room? Calm, the answer changes in 0.6% of the rows

At a known row two columns exchange their values, so what a model learned about them no longer fits:

    sudden          from one row to the next
    gradual         over 2,000 rows, more and more rows are exchanged
    incremental     over 2,000 rows, every row is blended a little further

Columns and windows are those of the test of 13 October 2026 (docs/real_data_drift_results.md), which had one position
per dataset and an earlier controller. Here the drift is put at five positions, evenly spaced around that one. Every
approach also runs without a drift; the difference in the same rows is what the drift cost. (A recurring drift was
tried at the old position. Its first change is the sudden one again, so it is left out.)

Written down before the first full run (25 December 2026): nothing is tuned for this data. On electricity our controller
will probably work at full effort all the time and save nothing, because it counts changes of the answer as a sign of
drift: 2% of the rows are "full activity" for it, and here it is 15%. On room occupancy it should save time.
What came out: the first was right, the second was wrong. See the report.

Times are taken one trial at a time, three times. Three approaches always give the same predictions, which the script checks;
for the scores they run side by side. The rules of the review paper decide from measured time, so their predictions can
differ from run to run. They always run alone, and their score without a drift is the mean of three runs.
Writes reports/slow_drift/tables/*.csv and report.md.
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from adaptiveml.config import ExperimentConfig  # noqa: E402
from adaptiveml.config.profiles import SMALL_SIM  # noqa: E402

OUT = ROOT / "research_testbed" / "reports" / "slow_drift"
DATA = {
    "elec2": {"name": "Electricity", "rows": 45_312, "warmup": 1_000, "swap": ("nswprice", "nswdemand"), "starts": (10_000, 16_000, 22_000, 28_000, 34_000)},
    "occupancy": {"name": "Room occupancy", "rows": 20_560, "warmup": 3_000, "swap": ("Light", "Temperature"), "starts": (6_000, 8_000, 10_000, 12_000, 14_000)},
}
KINDS = {"sudden": {"kind": "abrupt"}, "gradual": {"kind": "gradual", "width": 2_000}, "incremental": {"kind": "incremental", "width": 2_000}}
APPROACHES = {"static": "Learn once", "incremental": "Learn from everything", "joint": "Rules from our review paper", "effort": "Ours"}
STEPS = {"prepare": ("preprocess", "select"), "predict": ("predict",), "learn": ("update",), "control": ("detect", "adapt")}
REPEATABLE = [m for m in APPROACHES if m != "joint"]
SETTLE, AFTER, TIME_REPEATS = 1_000, 2_000, 3


def experiment(data: str, methods, kind: str | None = None, start: int | None = None) -> ExperimentConfig:
    d = DATA[data]
    stream = {"scenario": "csv", "dataset": data, "noise": 0, "length": d["rows"]}
    if kind:
        stream["injection"] = {**KINDS[kind], "start": start, "swap": d["swap"]}
    return ExperimentConfig.model_validate({
        "name": f"Slow drift: {data}, {f'{kind} from row {start:,}' if kind else 'no drift'}", "seeds": [11], "profiles": [SMALL_SIM.model_dump()],
        "base": {"methods": list(methods), "stream": stream, "evaluation": {"warmup": d["warmup"]}}})


def windows(kind: str, start: int) -> dict[str, slice]:
    """From the first changed row until 1,000 rows after the last one, and the 2,000 rows that follow."""
    end = start + KINDS[kind].get("width", 1) + SETTLE
    return {"during": slice(start, end), "after": slice(end, end + AFTER)}


def trials(manifest: dict) -> dict[str, tuple[np.ndarray, np.ndarray, dict]]:
    """Per approach: the right answers, its own, and the summary."""
    folder = next(p for r in (ROOT / "results", ROOT / "backend" / "results") if (p := r / "experiments" / manifest["id"]).exists())
    out = {}
    for t in (folder / "trials").iterdir():
        method = t.name.split("__")[0]
        with gzip.open(t / "outcomes.csv.gz", "rt", encoding="utf-8") as f:
            table = np.array([[int(v) for v in row[1:3]] for row in list(csv.reader(f))[1:]])
        out[method] = (table[:, 0], table[:, 1], json.loads((t / "summary.json").read_text(encoding="utf-8"))["summaries"][method])
    return out


def write(name: str, rows: list[dict]) -> None:
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    with (OUT / "tables" / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run() -> None:
    from adaptiveml.experiments.runner import run_experiment

    times, scores = [], []
    for data, d in DATA.items():
        quiet: dict = {m: [] for m in APPROACHES}  # what each said without a drift, per run
        for repeat in range(TIME_REPEATS):  # one trial at a time
            for method, (_, said, s) in trials(run_experiment(experiment(data, APPROACHES), workers=1)).items():
                quiet[method].append(said)
                levels = ((s.get("controller") or {}).get("effort") or {}).get("rows_per_level") or {}
                times.append({"data": data, "approach": method, "repeat": repeat + 1, "us": round(s["latency_us"]["mean"], 1),
                              **{k: round(sum(s["stage_mean_us"][c] for c in columns), 1) for k, columns in STEPS.items()},
                              **{f"rows_{k}": levels.get(k, "") for k in ("cheap", "medium", "rich")}})
        for method, (_, said, _) in trials(run_experiment(experiment(data, REPEATABLE), workers=len(REPEATABLE))).items():
            assert all((said == q).all() for q in quiet[method]), f"{method} is not repeatable"
        same = all((quiet["joint"][0] == q).all() for q in quiet["joint"])
        print(f"{d['name']}: timed. Three approaches are repeatable; the rules {'were too' if same else 'were not'}", flush=True)
        for kind in KINDS:
            for start in d["starts"]:
                together = trials(run_experiment(experiment(data, REPEATABLE, kind, start), workers=len(REPEATABLE)))
                rules = trials(run_experiment(experiment(data, ["joint"], kind, start), workers=1))
                for method, (truth, said, _) in (together | rules).items():
                    for window, rows in windows(kind, start).items():
                        copied = float((truth[rows] == truth[slice(rows.start - 1, rows.stop - 1)]).mean())
                        scores.append({"data": data, "drift": kind, "start": start, "window": window, "approach": method, "with_drift": round(float((truth[rows] == said[rows]).mean()), 4),
                                       "without": round(float(np.mean([(truth[rows] == q[rows]).mean() for q in quiet[method]])), 4), "repeating_the_last_answer": round(copied, 4)})
            print(f"{d['name']}: {kind} done", flush=True)
    write("time.csv", times)
    write("scores.csv", scores)
    report()


def report() -> None:
    read = lambda name: list(csv.DictReader((OUT / "tables" / name).read_text(encoding="utf-8").splitlines()))  # noqa: E731
    scores, times = read("scores.csv"), read("time.csv")
    mean = lambda values: sum(values) / len(values)  # noqa: E731
    out = ["""# Fast and slow drift on other data

The controller of the main test, unchanged, with the other approaches and the same small device's limits, on two small public
datasets. The drift was added on purpose, at five positions in each. Every approach also ran without it. The tables show how many
percentage points of right answers the drift cost in the same rows: the mean of the five positions, lowest and highest in
brackets. Below zero means it was right more often with the drift. Script, setup and what we expected:
`research_testbed/scripts/slow_drift.py`."""]
    for data, d in DATA.items():
        out.append(f"\n## {d['name']}\n\n{d['rows']:,} rows. The drift begins at row {', '.join(f'{s:,}' for s in d['starts'])}.")
        for window, title in (("after", "Points lost once the drift was complete"), ("during", "Points lost while it happened")):
            out.append(f"\n### {title}\n\n| Approach | {' | '.join(k.capitalize() for k in KINDS)} | Right answers without a drift |\n|---|" + "--:|" * (len(KINDS) + 1))
            for approach, name in APPROACHES.items():
                mine = [r for r in scores if (r["data"], r["window"], r["approach"]) == (data, window, approach)]
                lost = {k: [100 * (float(r["without"]) - float(r["with_drift"])) for r in mine if r["drift"] == k] for k in KINDS}
                cells = [f"{mean(v):.1f} ({min(v):.1f} to {max(v):.1f})" for v in lost.values()]
                out.append(f"| {'**Ours**' if approach == 'effort' else name} | {' | '.join(cells)} | {mean([float(r['without']) for r in mine]):.1%} |")
        copied = mean([float(r["repeating_the_last_answer"]) for r in scores if (r["data"], r["window"], r["approach"]) == (data, "after", "effort")])
        out.append(f"\nRepeating the last right answer, without looking at the data, is right in {copied:.1%} of these rows.\n\n### Time per row\n\n"
                   "| Approach | Time per row | Preparing | Predicting | Learning | Checking for drift, deciding | Rows at low, medium, full effort |\n|---|--:|--:|--:|--:|--:|--:|")
        for approach, name in APPROACHES.items():
            mine = [r for r in times if (r["data"], r["approach"]) == (data, approach)]
            levels = [int(mine[0][f"rows_{k}"] or 0) for k in ("cheap", "medium", "rich")]
            out.append(f"| {'**Ours**' if approach == 'effort' else name} | {mean([float(r['us']) for r in mine]):.0f} µs | " + " | ".join(f"{mean([float(r[k]) for r in mine]):.0f}" for k in STEPS)
                       + f" | {' / '.join(f'{n / sum(levels):.0%}' for n in levels) if sum(levels) else '—'} |")
    out.append("\n## Right answers after a drift, both datasets\n\n| Approach | " + " | ".join(f"{d['name']}, {when}" for d in DATA.values() for when in ("fast drift", "slow drift", "no drift")) + " |\n|---|" + "--:|" * 6)
    for approach, name in APPROACHES.items():
        cells = []
        for data in DATA:
            mine = [r for r in scores if (r["data"], r["window"], r["approach"]) == (data, "after", approach)]
            cells += [mean([float(r["with_drift"]) for r in mine if (r["drift"] == "sudden") == fast]) for fast in (True, False)] + [mean([float(r["without"]) for r in mine])]
        out.append(f"| {'**Ours**' if approach == 'effort' else name} | " + " | ".join(f"{c:.1%}" for c in cells) + " |")
    out.append("""
## Reading

- **Ours recovers from slow drift as from fast drift.** Once the drift is complete it is about as often right as without one. So are
  the rules from the review paper. Learning from everything recovers only in part, and the model that learned once does not.
- **While the drift is going on** ours is no better than learning from everything on the electricity data, and the rules lose less. On
  the room data ours loses nothing in that time.
- **Without a drift, on the calm data, ours is right less often** than learning from everything. More than half of that is one false alarm: at
  row 14,900 it swapped in a fresh model that had seen only 1,248 rows, and that one was wrong 195 times between rows 16,158 and
  16,367. The drift alarm rang again, but ours ignores alarms shortly after a swap.
- **No time saved here.** On the network traffic, with 83 measurements per connection, ours needs about half the time of learning from
  everything. Here a row has 8 or 5 measurements. Checking for drift and deciding costs about as much as there is to save.
- **On electricity it works at full effort all the time.** The answer changes in 15% of the rows, and the controller takes such changes
  for a sign of drift. It would have to compare them with what is usual in the data.
- **The five positions differ a lot.** A difference of a few points between ours and the rules means nothing here.
- **Repeating the last answer** beats every approach on both datasets. That is a known property of such data, and why each approach is
  compared with itself, with and without the drift.
- All approaches stay far inside the time limit of 100 µs, so this data does not test how they behave when time is short.
""")
    (OUT / "report.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("\n".join(out[1:]))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step not in ("run", "report"):
        sys.exit(__doc__)
    run() if step == "run" else report()
