"""Report on late answers and human confirmations, from saved runs (shown on the Results page).

    backend/.venv/Scripts/python.exe research_testbed/scripts/checks_report.py      (Windows)
    backend/.venv/bin/python research_testbed/scripts/checks_report.py              (macOS, Linux)

Reads the newest completed run of each preset checks_<day>_base.yaml (right answers one hour late) and
checks_<day>_groups.yaml (the same, and a person answers a few questions) and writes
research_testbed/reports/checks/: report.md and tables/checks.csv. Numbers are read from the runs'
summary.json; nothing is typed in. The setting and its limits are in research/human_checks.md.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "results" / "experiments"
OUT = ROOT / "research_testbed" / "reports" / "checks"
DAYS = {"tuesday": "development", "wednesday": "development", "thursday": "held out", "friday": "held out"}
COLUMNS = ["day", "use", "mode", "attacks", "caught", "missed", "recall", "normal", "false_alarms", "false_alarm_rate",
           "errors", "questions", "run"]


def newest(name: str) -> tuple[str, dict]:
    for path in sorted(RUNS.glob("*/manifest.json"), reverse=True):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest["name"] == name and manifest["status"] == "completed":
            summary = next(path.parent.glob("trials/*/summary.json"))
            return manifest["id"], json.loads(summary.read_text(encoding="utf-8"))["summaries"]["incremental"]
    sys.exit(f"No completed run named “{name}”. Run its preset in research_testbed/presets first.")


def main() -> None:
    rows = []
    for day, use in DAYS.items():
        for mode, kind in (("late", "base"), ("late + person", "groups")):
            run, s = newest(f"Checks {kind} {day} h1")
            a = s["scores_after_warmup"]
            rows.append({
                "day": day, "use": use, "mode": mode, "attacks": a["tp"] + a["fn"], "caught": a["tp"], "missed": a["fn"],
                "recall": a["recall"] or 0.0, "normal": a["fp"] + a["tn"], "false_alarms": a["fp"],
                "false_alarm_rate": a["fp"] / (a["fp"] + a["tn"]), "errors": a["fp"] + a["fn"],
                "questions": (s.get("review") or {}).get("questions", 0), "run": run,
            })
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    with (OUT / "tables" / "checks.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Late answers and human confirmations", "",
        "The learner that learns from everything, seed 11, all rows of each day, warm-up 1,000. The right answer to a",
        "connection arrives one hour after it, by the dataset's own clock. With “a person”, one person is asked about at",
        "most 60 connections an hour, takes 30 seconds each, and each answer is used for similar connections until the",
        "ordinary answers arrive. **The person is simulated: the answers are the dataset's labels, so they are always",
        "right.** Settings were chosen on Tuesday and Wednesday and frozen before Thursday and Friday were run. Not yet",
        "combined with the effort controller. Full record: `research_testbed/research/human_checks.md`.", "",
        "| Day | Use | Answers | Attacks caught | Attacks missed | False alarms | Mistakes | Questions |",
        "|---|---|---|--:|--:|--:|--:|--:|",
    ]
    for r in rows:
        lines.append(f"| {r['day'].capitalize()} | {r['use']} | {r['mode']} | {100 * r['recall']:.1f} % | {r['missed']:,} of {r['attacks']:,} | "
                     f"{100 * r['false_alarm_rate']:.2f} % | {r['errors']:,} | {r['questions'] or '—'} |")
    lines += ["", "Runs:", ""] + [f"- {r['day']}, {r['mode']}: `{r['run']}`" for r in rows]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[10:20]))


if __name__ == "__main__":
    main()
