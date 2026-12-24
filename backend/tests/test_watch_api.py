"""The live detector over HTTP. Nothing here reads traffic: the session itself is tested in test_watch_session.py."""
import pytest
from fastapi.testclient import TestClient

from adaptiveml.api import app as server
from adaptiveml.watch.session import WatchBusy


@pytest.fixture
def client():
    with TestClient(server.app) as c:
        yield c


def test_the_page_learns_what_it_can_launch(client):
    state = client.get("/api/watch").json()
    assert state["phase"] == "idle" and state["active"] is False and state["site"] == "http://127.0.0.10"
    assert {(o["kind"], o["attack"]) for o in state["events_offered"]} == {("scan", True), ("guess", True), ("flood", True), ("backup", False)}
    assert client.get("/api/health").json()["watch_active"] is False


def test_nothing_can_be_launched_or_answered_before_it_watches(client):
    launch = client.post("/api/watch/act", json={"kind": "scan"})
    assert launch.status_code == 409 and launch.json()["detail"] == "Start the live detector first."
    assert client.post("/api/watch/answer", json={"question": 0, "attack": True}).status_code == 409
    assert client.post("/api/watch/stop").status_code == 200  # stopping nothing is fine


@pytest.mark.parametrize("body", [{"question": 0}, {"question": "0", "attack": True}, {"question": 0, "attack": "yes"}, {}])
def test_an_unclear_answer_is_refused(client, body):
    assert client.post("/api/watch/answer", json=body).status_code == 422


def test_only_the_practice_events_can_be_named(client):
    for kind in ("everything", None, "scan; rm"):
        assert client.post("/api/watch/act", json={"kind": kind}).status_code == 422


def test_it_shares_the_computer_with_no_other_run(client, monkeypatch):
    started = []
    monkeypatch.setattr(server.watch, "start", lambda *a: started.append(a))
    monkeypatch.setattr(type(server.live), "active", property(lambda self: True))
    assert client.post("/api/watch/start").status_code == 409 and not started
    monkeypatch.setattr(type(server.live), "active", property(lambda self: False))
    assert client.post("/api/watch/start").status_code == 200 and started == [(None,)]
    monkeypatch.setattr(type(server.watch), "active", property(lambda self: True))
    replay = {"methods": ["static"], "stream": {"length": 3_000}, "evaluation": {"warmup": 500}}
    busy = client.post("/api/live", json={"config": replay})
    assert busy.status_code == 409 and "live detector is running" in busy.json()["detail"]
    assert client.post("/api/experiments", json={"preset": next(iter(server._load_presets("experiments")))}).status_code == 409


def test_a_second_start_is_explained(client, monkeypatch):
    def refuse(*_):
        raise WatchBusy("The live detector is already running.")
    monkeypatch.setattr(server.watch, "start", refuse)
    again = client.post("/api/watch/start")
    assert again.status_code == 409 and "already running" in again.json()["detail"]
