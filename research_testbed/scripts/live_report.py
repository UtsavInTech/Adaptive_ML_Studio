"""Replay recorded live sessions through the detector and its variants, and write the live report's tables.

    backend/.venv/Scripts/python.exe research_testbed/scripts/live_report.py data/live/session-*.bin

The recordings come from live_trial.py: real packets of the practice network, without content. A recording
holds one or more rounds of attacks with a quiet stretch before each; every round is judged by a new
detector that learns from that stretch. Replaying the same traffic makes fair comparisons possible, which
a live run cannot give:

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
QUIET_US = 35_000_000  # a pause this long between two events separates two rounds


def load(path: str) -> list[list]:
    """The finished connections of a recording, round by round, each with the practice event it belongs to."""
    table = ConnectionTable()
    connections = table.add_all(split(Path(path).read_bytes())) + table.close()
    marks = json.loads(Path(path).with_suffix(".json").read_text(encoding="utf-8"))
    turns, events, starts, over = Counter(), [], [0], None  # `starts`: when each round's quiet stretch begins
    for m in marks:
        if m["type"] == "event":
            if over is not None and m["at"] - over > QUIET_US:
                starts.append(over + 2_000_000)
                turns.clear()
            turns[m["kind"]] += 1
            events.append((m["at"], m["kind"], turns[m["kind"]]))
        elif m["type"] == "event_over":
            over = m["at"]
    crowd, rounds = Senders(), [[] for _ in starts]
    for c in connections:
        now = c.end_us / 1e6
        ours = is_attack(c) or c.src == practice.OFFICE
        event = next(((k, r) for at, k, r in reversed(events) if c.start_us >= at - 50_000), None) if ours else None
        rounds[max(i for i, s in enumerate(starts) if c.end_us >= s)].append((c, crowd.add(c.src, c.dst_port, refused(c.x), now), now, event))
    return rounds


def round_events(path: str) -> list[list[tuple[str, int, int]]]:
    """Per round, its events in order: what, from when, until when (µs)."""
    rounds, over = [[]], None
    for m in json.loads(Path(path).with_suffix(".json").read_text(encoding="utf-8")):
        if m["type"] == "event":
            if over is not None and m["at"] - over > QUIET_US:
                rounds.append([])
            rounds[-1].append((m["kind"], m["at"], m["at"]))
        elif m["type"] == "event_over":
            over = m["at"]
            rounds[-1][-1] = (*rounds[-1][-1][:2], over)
    return rounds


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


def tally(path: str, turn: int, variant: str) -> tuple[str, int, str, dict]:
    rows = load(path)[turn]
    out: dict = defaultdict(Counter)
    if variant == "learn once":
        once, learned = LearnedOnce(), LiveDetector().learn_first
        for c, sender, _, event in rows[learned:]:
            out[event or ("visits", 1)]["attack" if once.says_attack(c.x | dict(zip(SENDER, sender))) else "normal"] += 1
        return path, turn, variant, dict(out)
    options = {"ours": {}, "model alone": {}, "no crowd": {"crowd": False}, "one wrong answer": {"wrong_first": True}}
    options |= {f"answer after {s} s": {"answer_after": s} for s in DELAYS}
    questions = 0
    for event, verdict, alone, questions in replay(rows, **options[variant]):
        says = verdict.says if variant != "model alone" else ATTACK if alone else "normal"
        out[event or ("visits", 1)][says] += 1
    out[("questions", 1)]["all"] = questions
    return path, turn, variant, dict(out)


def main() -> None:
    paths = [p for a in sys.argv[1:] for p in sorted(glob(a))]
    if not paths:
        sys.exit(__doc__)
    variants = ["ours", "model alone", "no crowd", "learn once", "one wrong answer", *(f"answer after {s} s" for s in DELAYS)]
    names = practice.ATTACKS | practice.HARMLESS | {"visits": "Ordinary visits"}
    jobs = [(p, k, v) for p in paths for k in range(len(load(p))) for v in variants]
    lines = []
    with ProcessPoolExecutor(8) as pool:
        for path, turn, variant, counts in pool.map(tally, *zip(*jobs)):
            questions = counts.pop(("questions", 1), {}).get("all", "")
            for (kind, time), c in sorted(counts.items(), key=lambda kv: (list(names).index(kv[0][0]), kv[0][1])):
                n = sum(c.values())
                lines.append({"recording": Path(path).stem, "round": turn + 1, "detector": variant, "traffic": names[kind], "time": time,
                              "connections": n, "said_attack": c["attack"], "asking": c["asking"], "said_normal": c["normal"],
                              "share_attack": round(c["attack"] / n, 4), "questions_in_round": questions})
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "rounds.csv", lines)
    summary = []
    for v in variants:
        for kind in names.values():
            for time in (1, 2):
                rows = [r for r in lines if (r["detector"], r["traffic"], r["time"]) == (v, kind, time)]
                if rows:
                    n = sum(r["connections"] for r in rows)
                    summary.append({"detector": v, "traffic": kind, "time": time, "rounds": len(rows), "connections": n,
                                    "share_attack": round(sum(r["said_attack"] for r in rows) / n, 4), "share_asking": round(sum(r["asking"] for r in rows) / n, 4),
                                    "lowest_round": min(r["share_attack"] for r in rows), "highest_round": max(r["share_attack"] for r in rows)})
    write(OUT / "live.csv", summary)
    for v in variants:
        asked = [r["questions_in_round"] for r in lines if r["detector"] == v and r["traffic"] == names["visits"]]
        print(f"\n{v}   questions per round: {asked}")
        for r in summary:
            if r["detector"] == v:
                print(f"  {r['traffic']:18s} #{r['time']}  {r['connections']:6,d} in {r['rounds']} rounds: attack {r['share_attack']:7.2%} "
                      f"({r['lowest_round']:.1%} to {r['highest_round']:.1%}), asking {r['share_asking']:.1%}")
    print(f"\n→ {OUT.relative_to(ROOT)}")


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
