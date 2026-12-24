"""One live session: the traffic reader, the detectors and the practice network, each in its own process.

    reader (administrator)  ──records──▶  detector process  ──state, 4 times a second──▶  the app
    practice network        ──"attack started/over"──▶  detector process (for the score only)

The app's own process only starts and stops things and passes on the person's answers.
"""
from __future__ import annotations

import asyncio
import json
import multiprocessing as mp
import os
import queue
import threading
import time
import traceback
from pathlib import Path

from adaptiveml.watch import practice
from adaptiveml.watch.link import ReaderError, ReaderLink, supported

EVERY_S = 0.25
MINUTES = 60


def now_us() -> int:
    return time.time_ns() // 1_000


# ---------------------------------------------------------------- the practice network's process
def practice_process(commands, detector) -> None:
    async def run() -> None:
        site = practice.Website()
        try:
            await site.start()
        except OSError as exc:
            detector.put({"type": "failed", "message": f"The practice website could not start on {practice.SITE}, port {practice.PORT}. "
                                                       f"Another program may be using it. ({exc})"})
            return
        people = asyncio.ensure_future(practice.visitors())
        while (command := await asyncio.to_thread(commands.get))["type"] != "stop":
            detector.put({"type": "event", "kind": command["kind"], "at": now_us()})
            await practice.act(command["kind"], turn=command["turn"])
            detector.put({"type": "event_over", "at": now_us()})
        people.cancel()
        site.stop()

    asyncio.run(run())


# ---------------------------------------------------------------- the detectors' process
def detector_process(commands, out, record_to: str | None, launch=None) -> None:
    link = ReaderLink(practice.SITE, (practice.SITE,), minutes=MINUTES)
    try:
        out.put({"phase": "permission"})
        link.start(launch)
        _watch(link, commands, out, record_to)
    except ReaderError as exc:
        out.put({"phase": "failed", "message": str(exc)})
    except Exception as exc:  # noqa: BLE001  the page must learn why it stopped
        out.put({"phase": "failed", "message": f"The detector stopped: {exc!r}", "detail": traceback.format_exc()})
    finally:
        link.close()


def _watch(link: ReaderLink, commands, out, record_to: str | None) -> None:
    os.environ["OPENBLAS_NUM_THREADS"] = "1"  # one processor core is enough, and twice as fast for such small sums as sharing them out
    from adaptiveml.engine.steady import keep_full_speed
    from adaptiveml.watch.connections import ConnectionTable
    from adaptiveml.watch.detector import LiveDetector
    from adaptiveml.watch.once import LearnedOnce
    from adaptiveml.watch.score import Score
    from adaptiveml.watch.senders import FEATURES, Senders, refused

    keep_full_speed()
    table, crowd, ours, once = ConnectionTable(), Senders(), LiveDetector(), LearnedOnce()
    start = now_us()
    score, marks, sent, stopped, usual = Score(start), [], 0.0, None, None
    keep = open(record_to, "wb") if record_to else None  # noqa: SIM115  closed below
    clock = time.perf_counter_ns
    try:
        while stopped is None:
            records = link.receive()
            if records is None:
                stopped = "The traffic reader has stopped."
                records = []
            if keep:
                keep.write(b"".join(records))
            now = now_us()
            for c in [*table.add_all(records), *table.sweep(now)]:
                t = c.end_us / 1e6
                sender = crowd.add(c.src, c.dst_port, refused(c.x), t)
                learning = not ours.ready
                verdict = ours.judge(c, sender, t)
                begin = clock()
                said = once.says_attack(c.x | dict(zip(FEATURES, sender)))
                score.add(c, verdict, said, clock() - begin, learning=learning)
            while True:
                try:
                    command = commands.get_nowait()
                except queue.Empty:
                    break
                marks.append(command | {"received": now})
                if command["type"] == "stop":
                    stopped = ""
                elif command["type"] == "failed":
                    raise ReaderError(command["message"])
                elif command["type"] == "event":
                    score.event(command["kind"], command["at"])
                elif command["type"] == "event_over":
                    score.event_over(command["at"])
                elif command["type"] == "answer" and command["question"] < len(ours.kinds):
                    ours.answer(command["question"], command["attack"], now / 1e6)
            if stopped is not None or time.monotonic() - sent >= EVERY_S:
                sent = time.monotonic()
                phase = "stopped" if stopped is not None else "watching" if ours.ready else "learning"
                usual = usual or ours.usual
                out.put({"phase": phase, "message": stopped, "learning": {"done": min(ours.model.learned, ours.learn_first), "of": ours.learn_first},
                         "packets": table.packets, "questions": [_question(k, start) for k in ours.kinds],
                         "usual": usual, "ordinary_own": [sum(ours.own), len(ours.own)], "once_facts": once.facts, **score.snapshot(now)})
    finally:
        if keep:
            keep.close()
            Path(record_to).with_suffix(".json").write_text(json.dumps(marks), encoding="utf-8")


def _question(k, start_us: int) -> dict:
    after = lambda s: None if s is None else round(s - start_us / 1e6, 2)  # noqa: E731
    return {"id": k.id, "asked": after(k.asked_at), "answered": after(k.answered_at), "attack": k.attack, "seen": k.seen,
            "own": [sum(k.own), len(k.own)], "again": k.again, "facts": k.facts}


# ---------------------------------------------------------------- the app's side
class WatchBusy(RuntimeError):
    """What was asked cannot be done at this moment. The message is for the person."""


class Watch:
    def __init__(self, publish=lambda message: None):
        self._publish, self._lock = publish, threading.Lock()
        self._detector = self._practice = self._to_detector = self._to_practice = None
        self._acts = 0
        self.state: dict = {"phase": "idle", "message": None}

    @property
    def active(self) -> bool:
        return self._detector is not None and self._detector.is_alive() and self.state["phase"] in ("permission", "learning", "watching")

    def start(self, record_to: str | None = None, launch=None) -> dict:
        reason = "Reading live traffic works on Windows only for now." if not supported() else practice.supported_here()
        if reason:
            raise WatchBusy(reason)
        with self._lock:
            if self.active:
                raise WatchBusy("The live detector is already running.")
            os.environ.setdefault("PYTHONHASHSEED", "0")
            ctx = mp.get_context("spawn")
            self._to_detector, self._to_practice, out = ctx.Queue(), ctx.Queue(), ctx.Queue()
            self._detector = ctx.Process(target=detector_process, args=(self._to_detector, out, record_to, launch), daemon=True)
            self._practice = ctx.Process(target=practice_process, args=(self._to_practice, self._to_detector), daemon=True)
            self.state, self._acts = {"phase": "permission", "message": None}, 0
            self._detector.start()
            self._practice.start()
            threading.Thread(target=self._follow, args=(self._detector, self._practice, self._to_practice, out), daemon=True).start()
        return self.state

    def _follow(self, detector, network, to_practice, out) -> None:
        """Pass on the detector process's state until it ends, then end the practice network too."""
        while True:
            try:
                state = out.get(timeout=0.5)
            except queue.Empty:
                if detector.is_alive():
                    continue
                state = {"phase": "failed", "message": "The detector stopped without saying why."}
            self.state = {"message": None, **state}
            self._publish({"type": "watch", "watch": self.state})
            if state["phase"] in ("failed", "stopped"):
                break
        to_practice.put({"type": "stop"})
        network.join(3)
        if network.is_alive():  # it may be in the middle of an attack
            network.terminate()

    def act(self, kind: str) -> None:
        if kind not in practice.ATTACKS | practice.HARMLESS:
            raise ValueError(f"nothing in the practice network is called {kind}")
        if not self.active or self.state["phase"] != "watching":
            raise WatchBusy("The detector is still learning what normal looks like." if self.active else "Start the live detector first.")
        events = self.state.get("events", [])
        if len(events) < self._acts or (events and events[-1]["to"] is None):
            raise WatchBusy("Wait until the last one is over.")
        self._to_practice.put({"type": "act", "kind": kind, "turn": self._acts})
        self._acts += 1

    def answer(self, question: int, attack: bool) -> None:
        if not self.active or not 0 <= question < len(self.state.get("questions", [])):
            raise WatchBusy("That question is no longer open.")
        self._to_detector.put({"type": "answer", "question": question, "attack": attack})

    def stop(self) -> None:
        if self.active:
            if self.state["phase"] == "permission":  # Windows is still waiting for the person
                self._detector.terminate()
                self.state = {"phase": "stopped", "message": ""}
            else:
                self._to_detector.put({"type": "stop"})

    def shutdown(self) -> None:
        for process in (self._detector, self._practice):
            if process is not None and process.is_alive():
                process.terminate()
