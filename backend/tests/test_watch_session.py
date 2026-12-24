"""A whole live session, with a stand-in reader that plays made-up packets instead of reading real ones."""
import random
import socket
import struct
import subprocess
import sys
import threading
import time

import pytest

from adaptiveml.watch import practice
from adaptiveml.watch.connections import ConnectionTable
from adaptiveml.watch.detector import ASKING, ATTACK, FEATURES, NORMAL, LiveDetector, Verdict
from adaptiveml.watch.link import supported
from adaptiveml.watch.once import LearnedOnce
from adaptiveml.watch.reader import ACK, FIN, PSH, RST, SYN, parse
from adaptiveml.watch.score import Score
from adaptiveml.watch.senders import FEATURES as SENDER, MANY, WINDOW_S, Senders, refused
from adaptiveml.watch.session import Watch, WatchBusy, now_us
from tests.test_watch_connections import tcp

SITE, ATTACKER = practice.SITE, practice.ATTACKERS[0]


# ---------------------------------------------------------------- made-up traffic
def visit(source, port, at, rng, content=200):
    """A page read by a visitor: seven packets."""
    steps = [(0, 1, SYN, 0), (60, 0, SYN | ACK, 0), (110, 1, ACK, 0), (200, 1, PSH | ACK, content + rng.randint(-40, 40)),
             (30_000 + rng.randint(0, 9_000), 0, PSH | ACK, 1_448), (39_100, 0, PSH | ACK | FIN, 180), (39_300, 1, ACK | FIN, 0), (39_350, 0, ACK, 0)]
    return [parse(tcp(source, SITE, port, 80, f, n) if out else tcp(SITE, source, 80, port, f, n), at + dt) for dt, out, f, n in steps]


def store(source, port, at, pieces=200):
    """A file stored on the server: many full packets out, a short answer back."""
    end = 200 + 40 * pieces
    steps = [(0, 1, SYN, 0), (60, 0, SYN | ACK, 0), (110, 1, ACK, 0), *((200 + 40 * k, 1, PSH | ACK, 1_448) for k in range(pieces)),
             (end + 100, 0, PSH | ACK | FIN, 120), (end + 200, 1, ACK | FIN, 0), (end + 250, 0, ACK, 0)]
    return [parse(tcp(source, SITE, port, 80, f, n) if out else tcp(SITE, source, 80, port, f, n), at + dt) for dt, out, f, n in steps]


def knock(port, to, at):
    return [parse(tcp(ATTACKER, SITE, port, to, SYN, options=12), at), parse(tcp(SITE, ATTACKER, to, port, RST | ACK), at + 21)]


def story(start, visits=420, scan_from=340, scan=120, seed=1):
    """`visits` page reads, ten a second, with a port scan of `scan` knocks starting at visit `scan_from`."""
    rng, out = random.Random(seed), []
    for k in range(visits):
        out += visit(practice.VISITORS[k % 12], 20_000 + k, start + k * 100_000, rng)
    for k in range(scan):
        out += knock(40_000 + k, 1 + k, start + scan_from * 100_000 + k * 40_000)
    return sorted(out, key=lambda r: struct.unpack_from("<q", r)[0])


def judge_all(records, detector, answers=lambda k: None):
    """Everything the live process does with records, without the processes. Returns (connection, verdict) pairs."""
    table, crowd, out = ConnectionTable(), Senders(), []
    for c in table.add_all(records) + table.close():
        now = c.end_us / 1e6
        verdict = detector.judge(c, crowd.add(c.src, c.dst_port, refused(c.x), now), now)
        out.append((c, verdict))
        for k in detector.waiting:
            said = answers(k)
            if said is not None and now - k.asked_at > 1:
                detector.answer(k.id, said, now)
    return out


# ---------------------------------------------------------------- the detector, with either model
@pytest.fixture(params=["network", "tree"])
def model(request):
    return request.param


def test_ordinary_traffic_raises_no_question_and_no_alarm(model):
    d = LiveDetector(model=model)
    seen = judge_all(story(0, scan=0), d)
    assert {v.says for _, v in seen} == {NORMAL} and not d.kinds and d.ready
    assert len(d.first_rows) == d.learn_first == 250 and d.usual == 9  # ten visits a second by twelve visitors


def test_one_question_and_the_answer_covers_the_rest_of_the_attack(model):
    d = LiveDetector(model=model)
    seen = judge_all(story(0), d, answers=lambda k: True)
    scan = [v.says for c, v in seen if c.src == ATTACKER]
    assert len(d.kinds) == 1 and d.kinds[0].facts["senders"] == [ATTACKER] and d.kinds[0].facts["ports"] == d.group_size
    # 14 pass before there is a group to ask about, about 26 wait for the answer (it takes a second), the rest are caught
    assert scan.index(ASKING) == d.group_size - 1 and scan[-75:] == [ATTACK] * 75
    assert not [c for c, v in seen if c.src != ATTACKER and v.says != NORMAL]
    assert sum(d.kinds[0].own) >= 45 and sum(d.own) >= 45  # the model alone has learned both


def test_a_harmless_novelty_is_left_alone_after_no(model):
    d = LiveDetector(model=model)
    seen = judge_all(story(0), d, answers=lambda k: False)
    assert [v.says for c, v in seen if c.src == ATTACKER][-50:] == [NORMAL] * 50
    assert len(d.kinds) == 1


def test_a_changed_answer_leaves_no_trace_of_the_wrong_one(model):
    d = LiveDetector(model=model)
    judge_all(story(0), d, answers=lambda k: False)
    kind = d.kinds[0]
    x = kind.rows[-1]
    assert d.model.says_attack(x) is False
    assert d.answer(kind.id, True, 99.0) == len(kind.rows)
    assert d.model.says_attack(x) is True and d.answer(kind.id, True, 99.0) == 0
    assert not any(d.model.says_attack(o) for o in d.first_rows)


def test_nothing_is_learned_from_an_unanswered_question(model):
    d = LiveDetector(model=model)
    judge_all(story(0, visits=340), d)  # nobody answers; the scan starts after the last visit
    assert d.kinds[0].attack is None
    assert d.model.learned == 340


def test_a_known_attack_from_a_new_computer_needs_no_question(model):
    d = LiveDetector(model=model)
    again = [r.replace(socket.inet_aton(ATTACKER), socket.inet_aton("127.0.0.99")) for r in story(0, visits=420, scan_from=0, scan=60)]
    later = [struct.pack("<q", struct.unpack_from("<q", r)[0] + 60_000_000) + r[8:] for r in again]
    seen = judge_all(story(0) + later, d, answers=lambda k: True)
    assert len(d.kinds) == 1 and [v.says for c, v in seen if c.src == "127.0.0.99"][-45:] == [ATTACK] * 45
    assert not [c for c, v in seen if c.src in practice.VISITORS and v.says != NORMAL]


def guesses(attacker, start, count=300):
    """Password guessing: single connections that look like any visit, twelve a second, from one computer."""
    rng = random.Random(9)
    return [r for k in range(count) for r in visit(attacker, 45_000 + k, start + k * 83_000, rng)]


def test_a_busy_visitor_while_it_learns_does_not_hide_password_guessing(model):
    """One wrong password looks like one visit, so only the sender's count gives it away. If a visitor is busy during
    the learning time, an attacker who is far busier must still stand out: the first time and the second."""
    d, rng = LiveDetector(model=model), random.Random(2)
    busy = [r for k in range(10) for r in visit(practice.VISITORS[3], 30_000 + k, 8_000_000 + k * 400_000, rng)]
    attacks = [*guesses(ATTACKER, 45_000_000), *guesses("127.0.0.99", 80_000_000)]
    seen = judge_all(sorted(story(0, visits=1_100, scan=0) + busy + attacks, key=lambda r: struct.unpack_from("<q", r)[0]), d, answers=lambda k: True)
    first, second = ([v.says for c, v in seen if c.src == a] for a in (ATTACKER, "127.0.0.99"))
    assert max(d._first_busy) == 19  # connections in ten seconds; the others make about nine
    assert first.index(ASKING) < 75 and first.count(ATTACK) > 200
    assert ASKING not in second and second.count(ATTACK) > 250
    assert not [c for c, v in seen if c.src in practice.VISITORS and v.says != NORMAL]


def test_something_new_is_not_blamed_for_an_attack_it_does_not_resemble(model):
    """After an attack, everything unusual the model has ever seen was an attack. A few big uploads are new, and
    too few to ask about: they must pass. (The tree alone would call all fourteen attacks.)"""
    d = LiveDetector(model=model)
    uploads = [r for k in range(14) for r in store("127.0.0.40", 50_000 + k, 50_000_000 + k * 50_000)]
    seen = judge_all(story(0) + uploads, d, answers=lambda k: True)
    assert [v.says for c, v in seen if c.src == "127.0.0.40"] == [NORMAL] * 14 and len(d.kinds) == 1


def test_the_senders_address_is_never_an_input(model):
    d = LiveDetector(model=model)
    assert not any("IP" in f or "Src" in f for f in FEATURES)
    a, b = (judge_all([r.replace(socket.inet_aton(ATTACKER), socket.inet_aton(new)) for r in story(0)], LiveDetector(model=model), lambda k: True)
            for new in (ATTACKER, "127.0.0.99"))
    assert [v.says for _, v in a] == [v.says for _, v in b]


def test_sender_numbers():
    s = Senders()
    first = [s.add("a", p, True, t) for t, p in enumerate((80, 81, 81))]
    assert first == [(1, 1, 1), (2, 2, 1), (3, 2, 1)]
    assert s.add("b", 80, False, 3) == (1, 1, 0)
    assert s.add("a", 80, False, WINDOW_S + 1.5) == (2, 2, 0.5)  # only the last ten seconds count
    assert s.add("c", 1, False, 100) == (1, 1, 0) and set(s._senders) == {"c"}
    for k in range(MANY * 2):
        busy = s.add("c", k, True, 100)
    assert busy[:2] == (MANY, MANY)


def test_the_installed_network_knows_a_2017_port_scan():
    """Knocks like those in the recording: 24 bytes of header, a window of 1,024, refused after 43 µs."""
    t, crowd, once, records = ConnectionTable(), Senders(), LearnedOnce(), []
    for k in range(300):
        at, to = k * 5_000, 1 + 37 * k
        records += [parse(tcp(ATTACKER, SITE, 40_000 + k, to, SYN, options=4), at),
                    parse(tcp(SITE, ATTACKER, to, 40_000 + k, RST | ACK, window=0), at + 43)]
    said = [once.says_attack(c.x | dict(zip(SENDER, crowd.add(c.src, c.dst_port, refused(c.x), c.end_us / 1e6))))
            for c in t.add_all(records) + t.close()]
    assert once.facts["connections"] == 2_099_976 and len(said) == 300 and all(said[-200:])


def test_the_installed_network_counts_a_sender_as_it_did_in_its_training():
    table, once = ConnectionTable(), LearnedOnce()
    c = (table.add_all(visit(practice.VISITORS[0], 1, 0, random.Random(1))) + table.close())[0]
    goes_in = lambda n: once.inputs(c.x | dict(zip(SENDER, (n, 1.0, 0.0)))).tolist()  # noqa: E731
    assert goes_in(30.0) == goes_in(float(MANY)) != goes_in(29.0)


# ---------------------------------------------------------------- the score
def test_the_score_counts_every_connection_once():
    d, s, asked = LiveDetector(), Score(0), None
    s.event("scan", 140_000_000)
    pairs = judge_all(story(0, visits=1_500, scan_from=1_400), d, answers=lambda k: True)  # quiet for so long that it works little
    for k, (c, v) in enumerate(pairs):
        s.add(c, v, k % 2 == 0, 1_000, learning=k < d.learn_first)
        asked = asked or (v.says == ASKING and v)
    s.event_over(145_000_000)
    snap = s.snapshot(151_000_000)
    t, event = snap["totals"], snap["events"][0]
    assert t["attacks"] == 120 == t["ours_caught"] + t["ours_missed"] + t["ours_asking"] == t["once_caught"] + t["once_missed"]
    assert t["normal"] == 1_500 - 250 and t["ours_false"] == 0 and t["once_false"] > 0
    assert event["seen"] == 120 == sum(event["ours"].values()) and event["question"] == 0 and 0 < event["asked_after"] < 2
    lanes = snap["lanes"]
    assert t["effort_low"] + t["effort_medium"] + t["effort_full"] == 120 + 1_250  # every judged connection has its effort
    assert t["effort_low"] > 0 and t["effort_full"] > 0
    assert sum(lanes["learning"]) == 250 and sum(lanes["ours_caught"]) == t["ours_caught"] and len(lanes["normal"]) == 152
    assert snap["feed"][0]["t"] >= snap["feed"][-1]["t"] and len(snap["feed"]) == 12


def test_the_picture_keeps_three_minutes():
    s = Score(0)
    c = ConnectionTable()
    for r in knock(1, 2, 5_000_000):
        c.add(r)
    s.add(c.close()[0], Verdict(ATTACK, None, 10), False, 10, learning=False)
    assert sum(s.snapshot(6_000_000)["lanes"]["ours_caught"]) == 1
    late = s.snapshot(400_000_000)
    assert sum(late["lanes"]["ours_caught"]) == 0 and len(late["lanes"]["normal"]) == 180 and late["totals"]["ours_caught"] == 1


# ---------------------------------------------------------------- the session, with its processes
def play(args):
    """Stands in for the reader: 340 visits at once, then a scan as it would happen."""
    port, token = int(args[args.index("--app-port") + 1]), args[args.index("--token") + 1]

    def run():
        with socket.create_connection(("127.0.0.1", port)) as s:
            send = lambda rows: s.sendall(struct.pack("<I", len(rows)) + b"".join(rows))  # noqa: E731
            s.sendall(token.encode() + b"\nready\n")
            begin = now_us()
            send(story(begin - 34_000_000, visits=340, scan=0))
            for k in range(200):
                time.sleep(0.02)
                send(knock(40_000 + k, 1 + k, now_us()))
            for _ in range(40):  # then only the once-a-second sign of life
                time.sleep(0.25)
                send([])

    threading.Thread(target=run, daemon=True).start()


def refuse(args):
    from adaptiveml.watch.link import ReaderError
    raise ReaderError("Windows asked for permission and the answer was No, so nothing is being read.")


def until(condition, seconds=25):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def watch(monkeypatch):
    if not supported() or practice.supported_here():
        pytest.skip("live reading needs Windows")
    monkeypatch.setenv("ADAPTIVEML_PRACTICE_PORT", "18081")
    monkeypatch.setenv("ADAPTIVEML_PRACTICE_SITE", "127.0.0.110")
    messages = []
    w = Watch(messages.append)
    w.messages = messages
    yield w
    w.shutdown()


def test_a_session_learns_asks_and_stops(watch, tmp_path):
    with pytest.raises(WatchBusy, match="Start the live detector"):
        watch.act("scan")
    watch.start(str(tmp_path / "one.bin"), launch=play)
    with pytest.raises(WatchBusy, match="already running"):
        watch.start()
    assert until(lambda: watch.state.get("questions")), watch.state
    assert watch.state["phase"] == "watching" and watch.state["learning"] == {"done": 250, "of": 250}
    watch.answer(0, True)
    assert until(lambda: watch.state["questions"][0]["attack"] is True)
    assert until(lambda: watch.state["totals"]["ours_caught"] > 50)
    assert watch.state["totals"]["ours_false"] == 0
    with pytest.raises(WatchBusy, match="no longer open"):
        watch.answer(7, True)
    with pytest.raises(ValueError):
        watch.act("everything")
    watch.stop()
    assert until(lambda: watch.state["phase"] == "stopped") and not watch.active
    assert until(lambda: not watch._practice.is_alive() and not watch._detector.is_alive())
    assert (tmp_path / "one.bin").stat().st_size > 10_000 and (tmp_path / "one.json").exists()
    assert {"type", "watch"} == set(watch.messages[-1])


def test_the_detector_can_still_choose_one_core_when_it_starts():
    """NumPy reads the setting once, when it is loaded. So nothing may load it before the detector's process does."""
    assert subprocess.run([sys.executable, "-c", "import sys, adaptiveml.watch.session; sys.exit('numpy' in sys.modules)"]).returncode == 0


def test_a_no_to_windows_is_told_plainly(watch):
    watch.start(launch=refuse)
    assert until(lambda: watch.state["phase"] == "failed")
    assert "the answer was No" in watch.state["message"] and not watch.active


def test_what_was_called_normal_is_asked_about_again_when_it_explodes(model):
    """A person says "normal" about fifteen knocks. When three hundred come within a minute, it asks once more."""
    d, said = LiveDetector(model=model), []

    def person(k):
        said.append(k.again)
        return k.again > 0  # "normal" the first time, "an attack" the second

    seen = judge_all(story(0, visits=600, scan=700), d, answers=person)
    scan = [v.says for c, v in seen if c.src == ATTACKER]
    assert len(d.kinds) == 1 and d.kinds[0].again == 1 and d.kinds[0].attack is True
    assert NORMAL in scan[100:300] and scan[-250:] == [ATTACK] * 250
    assert sum(v.asks for _, v in seen) == 2
    assert d.model.says_attack(d.kinds[0].rows[-1]) is True  # nothing of the first answer is left in the model
    assert not [c for c, v in seen if c.src != ATTACKER and v.says != NORMAL]


def test_a_small_harmless_group_is_never_asked_about_twice(model):
    d = LiveDetector(model=model)
    seen = judge_all(story(0, scan=280), d, answers=lambda k: False)
    assert sum(v.asks for _, v in seen) == 1 and d.kinds[0].again == 0
