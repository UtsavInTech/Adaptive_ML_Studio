"""The practice network: a real website and real connections, all inside this computer."""
import asyncio
import random

import pytest

from adaptiveml.watch import practice


@pytest.fixture(autouse=True)
def small_and_out_of_the_way(monkeypatch):
    """Short attacks on another port, so a test never meets a practice network that is already running."""
    if practice.supported_here() is not None:
        pytest.skip(practice.supported_here())
    monkeypatch.setattr(practice, "PORT", 18_080)
    monkeypatch.setattr(practice, "SCAN_PORTS", 40)
    monkeypatch.setattr(practice, "GUESSES", 12)
    monkeypatch.setattr(practice, "FLOOD_REQUESTS", 20)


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
        for kind in practice.ATTACKS:
            with pytest.raises(PermissionError):
                practice._target()
                asyncio.run(practice.attack(kind))
    assert all(a.startswith("127.") for a in (*practice.VISITORS, practice.ATTACKER))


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
    kinds = {(len(p), p[-1][1].startswith("/notes/")) for p in plans}
    assert len(kinds) > 4
    assert all(practice.Website._answer(m, path, b"")[0][:3] in ("200", "401") for p in plans for m, path, _, _ in p)


@pytest.mark.parametrize(("kind", "tried"), [("scan", 40), ("guess", 12), ("flood", 20)])
def test_each_practice_attack_really_connects_and_ends_by_itself(kind, tried):
    async def job(site, sources):
        return await asyncio.wait_for(practice.attack(kind), 20), sources

    count, sources = on_site(job)
    assert count == tried
    assert set(sources) <= {practice.ATTACKER}
    if kind != "scan":  # a scan mostly meets closed doors
        assert len(sources) == tried


def test_an_unknown_attack_is_refused():
    with pytest.raises(ValueError):
        asyncio.run(practice.attack("everything"))
