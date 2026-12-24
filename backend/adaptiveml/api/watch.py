"""The live detector over HTTP: start, stop, launch a practice attack, answer a question, read the state.

The state also goes out over the app's event stream, as messages of type "watch".
"""
from __future__ import annotations

import time

from fastapi import APIRouter, Body, HTTPException

from adaptiveml.results import REPO_ROOT
from adaptiveml.watch import practice
from adaptiveml.watch.link import supported
from adaptiveml.watch.session import Watch, WatchBusy

RECORDINGS = REPO_ROOT / "data" / "live"  # not in git


def make_router(watch: Watch, guard) -> APIRouter:
    router = APIRouter(prefix="/api/watch")

    def do(action, *args):
        try:
            action(*args)
        except WatchBusy as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return {"ok": True}

    @router.get("")
    def state() -> dict:
        reason = "The live detector reads traffic on Windows only for now." if not supported() else practice.supported_here()
        return watch.state | {"active": watch.active, "cannot_run": reason, "site": f"http://{practice.SITE}",
                              "events_offered": [{"kind": k, "name": n, "attack": k in practice.ATTACKS}
                                                 for k, n in (practice.ATTACKS | practice.HARMLESS).items()]}

    @router.post("/start")
    def start(body: dict | None = Body(None)) -> dict:
        guard()
        record_to = None
        if (body or {}).get("record"):
            RECORDINGS.mkdir(parents=True, exist_ok=True)
            record_to = str(RECORDINGS / f"session-{time.strftime('%Y%m%d-%H%M%S')}.bin")
        return do(watch.start, record_to) | {"recording": record_to}

    @router.post("/stop")
    def stop() -> dict:
        return do(watch.stop)

    @router.post("/act")
    def act(body: dict = Body(...)) -> dict:
        return do(watch.act, body.get("kind"))

    @router.post("/answer")
    def answer(body: dict = Body(...)) -> dict:
        question, attack = body.get("question"), body.get("attack")
        if not isinstance(question, int) or not isinstance(attack, bool):
            raise HTTPException(422, "say which question, and whether it is an attack")
        return do(watch.answer, question, attack)

    return router
