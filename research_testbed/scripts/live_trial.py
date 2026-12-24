"""A full rehearsal of the live detector, with the script in the person's place.

    1. Start the app (backend on port 8000).
    2. backend/.venv/Scripts/python.exe research_testbed/scripts/live_trial.py
    3. Click Yes when Windows asks for permission.

It waits until the detector has learned what normal looks like, then plays `--rounds` rounds. In a round,
every practice attack and the harmless backup happen twice, in an order that differs from round to round,
and before each round there is a quiet stretch long enough for a new detector to learn in. Questions are
answered `--answer-after` seconds after they appear, always correctly.

The packet records (never content) go to data/live/, which is not in git, so that live_report.py can
replay the same traffic: there, every round is judged by a detector that knows nothing yet.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

APP = "http://127.0.0.1:8000/api/watch"
ORDERS = (("scan", "guess", "flood", "backup"), ("flood", "backup", "guess", "scan"), ("guess", "scan", "backup", "flood"),
          ("backup", "flood", "scan", "guess"), ("guess", "flood", "backup", "scan"), ("scan", "backup", "flood", "guess"))
ATTACKERS = ("127.0.0.6", "127.0.0.7")


def ask(path: str = "", body: dict | None = None) -> dict:
    request = Request(APP + path, method="GET" if body is None else "POST", headers={"Content-Type": "application/json"},
                      data=None if body is None else json.dumps(body).encode())
    try:
        with urlopen(request, timeout=10) as answer:
            return json.load(answer)
    except HTTPError as exc:
        sys.exit(f"The app said no: {json.load(exc).get('detail')}")


def watch_until(done, answer_after: float, quiet: list) -> dict:
    """Follow the state until `done(state)`, answering questions on the way."""
    while True:
        state = ask()
        if state["phase"] in ("failed", "stopped"):
            sys.exit(f"The live detector {state['phase']}: {state.get('message')}")
        for q in state.get("questions", []):
            if q["attack"] is None and state["now"] - q["asked"] >= answer_after:
                event = next((e for e in reversed(state["events"]) if e["from"] <= q["asked"] + 0.5), None)
                truth = event is not None and event["attack"] and q["facts"]["senders"][0].startswith(ATTACKERS)
                ask("/answer", {"question": q["id"], "attack": truth})
                quiet.append(q["id"])
                print(f"  {state['now']:6.1f} s  answered question {q['id']}: {'an attack' if truth else 'normal'}", flush=True)
        if done(state):
            return state
        time.sleep(0.25)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--answer-after", type=float, default=6, help="seconds the person needs")
    parser.add_argument("--pause", type=float, default=6, help="quiet seconds between two events")
    parser.add_argument("--quiet", type=float, default=55, help="quiet seconds before a round after the first")
    parser.add_argument("--rounds", type=int, default=1, choices=range(1, len(ORDERS) + 1))
    args = parser.parse_args()
    answered: list = []
    recording = ask("/start", {"record": True})["recording"]
    print("Click Yes in the Windows box.", flush=True)
    state = watch_until(lambda s: s["phase"] == "watching", args.answer_after, answered)
    print(f"  {state['now']:6.1f} s  learned what normal looks like from {state['learning']['of']} connections", flush=True)
    for k, kind in enumerate(kind for order in ORDERS[:args.rounds] for kind in order * 2):
        begin, wait = ask()["now"], args.quiet if k and k % 8 == 0 else args.pause
        watch_until(lambda s, t=begin, w=wait: s["now"] - t >= w, args.answer_after, answered)
        n = len(ask()["events"])
        ask("/act", {"kind": kind})
        state = watch_until(lambda s, n=n: len(s["events"]) > n and s["events"][n]["to"] is not None, args.answer_after, answered)
        e = state["events"][n]
        print(f"  {state['now']:6.1f} s  {e['name']}: {e['seen']} connections; ours {e['ours']}, learn once {e['once']}"
              + (f"; asked after {e['asked_after']} s" if e["asked_after"] is not None else ""), flush=True)
    begin = ask()["now"]
    state = watch_until(lambda s: s["now"] - begin >= args.pause, args.answer_after, answered)
    ask("/stop", {})
    print(json.dumps({"totals": state["totals"], "speed": state["speed"], "questions": len(state["questions"]), "packets": state["packets"]}, indent=1))
    print("recording:", recording)


if __name__ == "__main__":
    main()
