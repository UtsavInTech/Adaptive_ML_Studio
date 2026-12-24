"""Turn a recorded live session into the Live page's recording, for when it cannot run live.

    backend/.venv/Scripts/python.exe research_testbed/scripts/export_live.py data/live/session-….bin [round]

Replays one round of the recording through the same detector and score as the page itself, with a person who
answers after 6 seconds, and writes frontend/src/watch/recorded.json: what the page showed, second by
second. It holds counts and the practice network's addresses. The packet records stay in data/live/, which
is not in git.
"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # one processor core per detector, as in the app

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "research_testbed" / "scripts")]
from adaptiveml.experiments.environment import capture_environment  # noqa: E402
from adaptiveml.watch.detector import ASKING, ATTACK, NORMAL, LiveDetector  # noqa: E402
from adaptiveml.watch.once import LearnedOnce  # noqa: E402
from adaptiveml.watch.score import Score, is_attack  # noqa: E402
from adaptiveml.watch.senders import FEATURES as SENDER  # noqa: E402
from live_report import load, round_events  # noqa: E402

OUT = ROOT / "frontend" / "src" / "watch" / "recorded.json"
ANSWER_AFTER, TAIL_S = 6, 6
TOTALS = ("normal", "attacks", "ours_caught", "ours_missed", "ours_false", "once_caught", "once_missed", "once_false", "ours_asking",
          "effort_low", "effort_medium", "effort_full")


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path, turn = Path(sys.argv[1]), int(sys.argv[2]) - 1 if len(sys.argv) > 2 else 0
    rows, events = load(str(path))[turn], round_events(str(path))[turn]
    start = int(rows[0][2] * 1e6)
    end = events[-1][2] + TAIL_S * 1_000_000
    ours, once, score = LiveDetector(), LearnedOnce(), Score(start)
    todo = sorted([(at, "from", kind) for kind, at, _ in events] + [(to, "to", kind) for kind, _, to in events])
    due: list = []
    seconds: dict[int, dict] = {}
    steps, last = [], -1

    def step(second: int, now_us: int) -> None:
        snap = score.snapshot(now_us)
        e = snap["events"][-1] if snap["events"] else None
        steps.append([second, min(ours.model.learned, ours.learn_first), [snap["totals"][k] for k in TOTALS],
                      *([e["id"], e["seen"], *(e["ours"].get(s, 0) for s in (NORMAL, ATTACK, ASKING)), *(e["once"].get(s, 0) for s in (NORMAL, ATTACK))] if e else [-1]),
                      [[k.seen, sum(k.own), len(k.own)] for k in ours.kinds]])

    for c, sender, now, _ in rows:
        us = int(now * 1e6)
        if us > end:
            break
        while todo and todo[0][0] <= us:
            at, what, kind = todo.pop(0)
            score.event(kind, at) if what == "from" else score.event_over(at)
        while due and due[0][0] <= now:
            _, question, attack = due.pop(0)
            ours.answer(question, attack, now)
        while last < int((us - start) / 1e6) - 1:
            last += 1
            step(last, start + (last + 1) * 1_000_000)
        learning = not ours.ready
        verdict = ours.judge(c, sender, now)
        if verdict.asks:
            due.append((now + ANSWER_AFTER, verdict.kind, is_attack(c)))
        score.add(c, verdict, once.says_attack(c.x | dict(zip(SENDER, sender))), 0, learning=learning)
        for s, counts in score.seconds.items():
            seconds[s] = dict(counts)
    for at, what, kind in todo:
        score.event(kind, at) if what == "from" else score.event_over(at)
    length = int((end - start) / 1e6)
    while last < length:
        last += 1
        step(last, start + (last + 1) * 1_000_000)
    lanes = {k: [seconds.get(s, {}).get(k, 0) for s in range(length + 1)] for k in ("learning", *TOTALS)}
    env = capture_environment()
    after = lambda s: None if s is None else round(s - start / 1e6, 2)  # noqa: E731
    payload = {
        "about": "Written by research_testbed/scripts/export_live.py from a real session. Do not edit by hand.",
        "recorded": {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(start / 1e6)), "computer": env.get("cpu_name") or env.get("cpu") or ""},
        "seconds": length, "learned_at": score.learned_at, "learn": ours.learn_first, "usual": ours.usual, "once_facts": once.facts,
        "answer_after": ANSWER_AFTER, "totals": list(TOTALS), "lanes": lanes,
        "events": [{k: e[k] for k in ("id", "kind", "name", "attack", "from", "to", "sender", "asked_after", "question")} for e in score.events],
        "questions": [{"id": k.id, "asked": after(k.asked_at), "answered": after(k.answered_at), "attack": k.attack, "again": k.again, "facts": k.facts} for k in ours.kinds],
        "steps": steps,
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    for e in score.events:
        print(f"  {e['name']:18s} {e['seen']:5d}  ours {dict(e['ours'])}  learn once {dict(e['once'])}")
    print({k: score.totals[k] for k in TOTALS}, f"\n→ {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB, {length} s)")


if __name__ == "__main__":
    main()
