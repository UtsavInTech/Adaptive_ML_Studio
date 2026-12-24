"""Replay recorded live sessions through the detector and its variants, and write the live report's tables.

    backend/.venv/Scripts/python.exe research_testbed/scripts/live_report.py data/live/session-*.bin

The recordings come from live_trial.py: real packets of the practice network, without content. Replaying
the same traffic makes fair comparisons possible, which a live run cannot give:

    ours                 the detector of the Live page
    no crowd             the same, but blind to how busy a sender is (only the connection's 83 numbers)
    model alone          what ours' own model says, without looking up the person's answers
    learn once           the frozen deep network
    answer after ... s   ours, with a slower or faster person
    one wrong answer     ours, when the first question about an attack is answered "normal", then corrected

Writes research_testbed/reports/live/tables/*.csv. Everything is deterministic for a given recording.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from glob import glob
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from adaptiveml.watch import practice  # noqa: E402
from adaptiveml.watch.connections import ConnectionTable, split  # noqa: E402
from adaptiveml.watch.detector import ATTACK, LiveDetector  # noqa: E402
from adaptiveml.watch.once import LearnedOnce  # noqa: E402
from adaptiveml.watch.score import is_attack  # noqa: E402
from adaptiveml.watch.senders import FEATURES as SENDER, Senders, refused  # noqa: E402

OUT = ROOT / "research_testbed" / "reports" / "live" / "tables"
DELAYS = (2, 6, 15, 30)


def load(path: str):
    """The finished connections of a recording, each with the practice event it belongs to."""
    table = ConnectionTable()
    connections = table.add_all(split(Path(path).read_bytes())) + table.close()
    marks = json.loads(Path(path).with_suffix(".json").read_text(encoding="utf-8"))
    starts = [(m["at"], m["kind"]) for m in marks if m["type"] == "event"]
    rounds, events = Counter(), []
    for at, kind in starts:
        rounds[kind] += 1
        events.append((at, kind, rounds[kind]))
    crowd, rows = Senders(), []
    for c in connections:
        now = c.end_us / 1e6
        ours = is_attack(c) or c.src == practice.OFFICE
        event = next(((k, r) for at, k, r in reversed(events) if c.start_us >= at - 50_000), None) if ours else None
        rows.append((c, crowd.add(c.src, c.dst_port, refused(c.x), now), now, event))
    return rows


def replay(rows, *, answer_after: float = 6, crowd: bool = True, wrong_first: bool = False):
    """Yields (event, verdict, model alone) per connection after the learning time."""
    d, due, seen, wronged = LiveDetector(), [], 0, False
    for c, sender, now, event in rows:
        while due and due[0][0] <= now:
            _, q, answer = due.pop(0)
            d.answer(q, answer, now)
        sender = sender if crowd else (1.0, 1.0, 0.0)
        learning = not d.ready
        x = c.x | dict(zip(SENDER, sender))
        alone = None if learning else d._guess(x)
        verdict = d.judge(c, sender, now)
        if len(d.kinds) > seen:
            seen, truth = len(d.kinds), is_attack(c)
            if wrong_first and truth and not wronged:
                wronged = True
                due += [(now + answer_after, verdict.kind, False), (now + answer_after + 45, verdict.kind, True)]
            else:
                due.append((now + answer_after, verdict.kind, truth))
            due.sort()
        if not learning:
            yield event, verdict, alone, len(d.kinds)


def tally(path: str, variant: str) -> tuple[str, str, dict]:
    rows = load(path)
    out: dict = defaultdict(Counter)
    if variant == "learn once":
        once, learned = LearnedOnce(), LiveDetector().learn_first
        for c, sender, _, event in rows[learned:]:
            out[event or ("visits", 1)]["attack" if once.says_attack(c.x | dict(zip(SENDER, sender))) else "normal"] += 1
        return path, variant, dict(out)
    options = {"ours": {}, "model alone": {}, "no crowd": {"crowd": False}, "one wrong answer": {"wrong_first": True}}
    options |= {f"answer after {s} s": {"answer_after": s} for s in DELAYS}
    questions = 0
    for event, verdict, alone, questions in replay(rows, **options[variant]):
        says = verdict.says if variant != "model alone" else ATTACK if alone else "normal"
        out[event or ("visits", 1)][says] += 1
    out[("questions", 1)]["all"] = questions
    return path, variant, dict(out)


def main() -> None:
    paths = [p for a in sys.argv[1:] for p in sorted(glob(a))]
    if not paths:
        sys.exit(__doc__)
    variants = ["ours", "model alone", "no crowd", "learn once", "one wrong answer", *(f"answer after {s} s" for s in DELAYS)]
    names = practice.ATTACKS | practice.HARMLESS | {"visits": "Ordinary visits"}
    lines = []
    with ProcessPoolExecutor(8) as pool:
        for path, variant, counts in pool.map(tally, *zip(*((p, v) for p in paths for v in variants))):
            questions = counts.pop(("questions", 1), {}).get("all", "")
            for (kind, turn), c in sorted(counts.items(), key=lambda kv: (list(names).index(kv[0][0]), kv[0][1])):
                n = sum(c.values())
                lines.append({"session": Path(path).stem, "detector": variant, "traffic": names[kind], "time": turn, "connections": n,
                              "said_attack": c["attack"], "asking": c["asking"], "said_normal": c["normal"],
                              "share_attack": round(c["attack"] / n, 4), "questions_in_session": questions})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "live.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, lines[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(lines)
    for v in variants:
        print(f"\n{v}")
        for r in lines:
            if r["detector"] == v:
                print(f"  {r['session'][-15:]}  {r['traffic']:18s} #{r['time']}  {r['connections']:5d}: attack {r['share_attack']:7.2%}  asking {r['asking']:4d}  normal {r['said_normal']:5d}")
    print(f"\n→ {(OUT / 'live.csv').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
