"""The practice network: a real website and real connections, all inside this computer."""
import asyncio
import random

from urllib.parse import urlencode

import pytest

from adaptiveml.watch import practice


def test_one_attack_connection_looks_like_an_ordinary_one():
    """Everything an attacker is answered, some visitor is answered too. Only the crowd tells them apart."""
    rng, answer = random.Random(3), practice.Website._answer
    visitors = {answer(m, path, urlencode(send).encode() if isinstance(send, dict) else b"")
                for _ in range(600) for m, path, send, _ in practice._plan(rng)}
    assert answer("POST", "/login", urlencode(practice._wrong_password(rng)).encode()) in visitors
    assert answer("GET", "/?123456789", b"") in visitors


@pytest.fixture(autouse=True)
def small_and_out_of_the_way(monkeypatch):
    """Short attacks on another address and port, so a test never disturbs a live session."""
    if practice.supported_here() is not None:
        pytest.skip(practice.supported_here())
    monkeypatch.setattr(practice, "SITE", "127.0.0.110")
    monkeypatch.setattr(practice, "PORT", 18_080)
    for name, value in dict(SCAN_PORTS=40, SCAN_PER_S=200, GUESSES=12, GUESSES_PER_S=100, FLOOD_REQUESTS=20,
                            BACKUP_FILES=5, BACKUP_PER_S=50).items():
        monkeypatch.setattr(practice, name, value)


def on_site(job):
    """Run `job(site, sources)` while the website is up. `sources` collects who connected."""
    async def run():
        site, sources = practice.Website(), []
        answer = site._visitor

        async def noted(reader, writer):
            sources.append(writer.get_extra_info("peername")[0])
            await answer(reader, writer)

        site._visitor = noted
        await site.start()
        try:
            return await job(site, sources)
        finally:
            site.stop()

    return asyncio.run(run())


def test_the_attacker_cannot_be_pointed_at_another_computer(monkeypatch):
    for elsewhere in ("192.168.1.1", "8.8.8.8", "10.0.0.5"):
        monkeypatch.setattr(practice, "SITE", elsewhere)
        with pytest.raises(PermissionError):
            practice._target()
        for kind in (*practice.ATTACKS, *practice.HARMLESS):
            with pytest.raises(PermissionError):
                asyncio.run(practice.act(kind))
        with pytest.raises(PermissionError):
            asyncio.run(practice.Website().start())
    assert all(a.startswith("127.") for a in (*practice.VISITORS, practice.OFFICE, *practice.ATTACKERS))


def test_visitors_get_pages_and_only_the_right_password_works():
    async def job(site, sources):
        await practice._visit(practice.VISITORS[0], [("GET", "/", None, 0), ("GET", "/notes/week-3.pdf", None, 0)])
        return site.requests, sources

    assert on_site(job) == (2, [practice.VISITORS[0]])
    answer = practice.Website._answer
    assert answer("POST", "/login", b"user=asha&password=monsoon-24")[0] == "200 OK"
    for body in (b"user=asha&password=wrong", b"user=asha", b"user=nobody&password=", b"\xff"):
        assert answer("POST", "/login", body)[0].startswith("401")
    assert answer("GET", "/secret", b"")[0].startswith("404")


def test_every_plan_a_visitor_can_make_is_answered():
    rng = random.Random(1)
    plans = [practice._plan(rng) for _ in range(200)]
    kinds = {(len(p), bool(p) and p[-1][1].startswith("/notes/")) for p in plans}
    assert (0, False) in kinds  # a spare connection that is never used
    assert len(kinds) > 4
    answers = [practice.Website._answer(m, path, urlencode(send).encode() if isinstance(send, dict) else b"")[0][:3] for p in plans for m, path, send, _ in p]
    assert set(answers) == {"200", "401", "404"} and answers.count("200") > 0.85 * len(answers)


@pytest.mark.parametrize(("kind", "tried"), [("scan", 40), ("guess", 12), ("flood", 20), ("backup", 5)])
def test_each_practice_event_really_connects_and_ends_by_itself(kind, tried):
    async def job(site, sources):
        return await asyncio.wait_for(practice.act(kind, turn=3), 20), sources

    count, sources = on_site(job)
    assert count == tried
    assert set(sources) <= {practice.OFFICE if kind == "backup" else practice.ATTACKERS[3]}
    if kind != "scan":  # a scan mostly meets closed doors
        assert len(sources) == tried


def test_an_unknown_event_is_refused():
    with pytest.raises(ValueError):
        asyncio.run(practice.act("everything"))
