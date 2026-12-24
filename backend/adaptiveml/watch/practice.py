"""A small practice network inside this laptop: a college website, its visitors, and a safe attacker.

Every address here starts with 127, which computers keep for themselves: traffic to them never reaches a
cable or the Wi-Fi. The connections are real ones, made by Windows' own network code, so the detector
sees what it would see on a wire. Only the people are imitated: programs play the visitors.

    127.0.0.10        the website (open http://127.0.0.10 in a browser while it runs)
    127.0.0.21 - .32  twelve visitors who read pages, log in and download notes
    127.0.0.40        the office computer, which sends a backup of its files at night: unusual but harmless
    127.0.0.66 - .79  attackers: every new attack comes from the next address

The attacker can only reach the practice website: nothing it is told names a target, and `_target` refuses
anything that is not a 127 address. Its speed and length are capped, so the laptop stays usable. Each
attack lasts about 25 seconds, which leaves time to answer the detector's question while it goes on.
"""
from __future__ import annotations

import asyncio
import contextlib
import os
import random
import socket
from urllib.parse import parse_qs, urlencode

# The tests set these two, so that their practice network never mixes with one that is being watched.
SITE = os.environ.get("ADAPTIVEML_PRACTICE_SITE", "127.0.0.10")
PORT = int(os.environ.get("ADAPTIVEML_PRACTICE_PORT", 80))
VISITORS = tuple(f"127.0.0.{n}" for n in range(21, 33))
OFFICE = "127.0.0.40"
ATTACKERS = tuple(f"127.0.0.{n}" for n in range(66, 80))
VISIT_GAP_S = 0.5  # how long a visitor waits between visits, on average
USERS = {"asha": "monsoon-24", "rahul": "library-7", "meera": "canteen-12"}

ATTACKS = {"scan": "Port scan", "guess": "Password guessing", "flood": "Request flood"}
HARMLESS = {"backup": "Night backup"}
# How many connections, and how many a second.
SCAN_PORTS, SCAN_PER_S = 1_000, 40
GUESSES, GUESSES_PER_S = 300, 12
FLOOD_REQUESTS, FLOOD_PER_S = 1_500, 60
BACKUP_FILES, BACKUP_PER_S = 60, 2.5
KNOCK_WAIT_S = 0.25  # how long the scan waits for a door to open
LARGEST_UPLOAD = 2_000_000
PATIENCE_S = 5  # the website hangs up on a visitor who says nothing for this long
PACKET = 1_448  # content bytes in one packet on an ordinary cable

PAGES = {
    "/": ("Practice College", "Welcome. This small website exists only on this laptop. The detector watches who visits it."),
    "/notices": ("Notices", "Mid-semester results are out. The library closes at 8 pm on Friday."),
    "/timetable": ("Timetable", "Monday 9:00 Data structures. 11:00 Computer networks. 14:00 Project hour."),
    "/results": ("Results", "Please log in to see your results."),
    "/library": ("Library", "New this month: books on networks, statistics and machine learning."),
}


def _page(title: str, text: str, seed: int = 0) -> bytes:
    links = " ".join(f'<a href="{path}">{name}</a>' for path, (name, _) in PAGES.items())
    filler = "".join(f"<li>{title} item {k}: {(k * 7919 + seed) % 10_000}</li>" for k in range(30))
    form = ('<form method="post" action="/login"><input name="user" placeholder="User"> '
            '<input name="password" type="password" placeholder="Password"> <button>Log in</button></form>')
    style = "body{font:16px/1.6 system-ui;max-width:42rem;margin:3rem auto;padding:0 1rem}a{margin-right:1rem}"
    return (f"<!doctype html><html lang=en><meta charset=utf-8><title>{title}</title><style>{style}</style>"
            f"<nav>{links}</nav><h1>{title}</h1><p>{text}</p>{form}<ul>{filler}</ul></html>").encode()


async def _send(writer: asyncio.StreamWriter, data: bytes) -> None:
    """Send in packets of the size a cable carries. Inside one computer Windows would make them up to 45
    times larger, which no detector trained on a real network has ever seen."""
    writer.transport.set_write_buffer_limits(high=0)  # wait for each packet before handing over the next
    for k in range(0, len(data), PACKET):
        writer.write(data[k:k + PACKET])
        await writer.drain()


# ---------------------------------------------------------------- the website
class Website:
    """A tiny web server. It answers on several connections at once and keeps them open for more requests."""

    def __init__(self):
        self.server: asyncio.Server | None = None
        self.requests = 0

    async def start(self) -> None:
        self.server = await asyncio.start_server(self._visitor, _target(), PORT, backlog=512)

    def stop(self) -> None:
        if self.server is not None:
            self.server.close()
            self.server = None

    async def _visitor(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while True:
                head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=PATIENCE_S)
                line, *rows = head.decode("latin-1").split("\r\n")
                method, path, _ = line.split(" ", 2)
                headers = {k.strip().lower(): v.strip() for k, _, v in (r.partition(":") for r in rows) if k}
                size = int(headers.get("content-length") or 0)
                if not 0 <= size <= LARGEST_UPLOAD:
                    break
                body = await reader.readexactly(size)
                self.requests += 1
                await asyncio.sleep(random.uniform(0.02, 0.05))  # looking something up takes a moment
                status, kind, answer = self._answer(method, path, body)
                close = headers.get("connection", "").lower() == "close"
                await _send(writer, f"HTTP/1.1 {status}\r\nContent-Type: {kind}\r\nContent-Length: {len(answer)}\r\n"
                                    f"Connection: {'close' if close else 'keep-alive'}\r\n\r\n".encode() + answer)
                if close:
                    break
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError, ValueError, OSError):
            pass  # the visitor left, or did not speak the web's language
        finally:
            writer.close()

    @staticmethod
    def _answer(method: str, path: str, body: bytes) -> tuple[str, str, bytes]:
        path = path.split("?")[0]
        if method == "POST" and path == "/login":
            form = parse_qs(body.decode("utf-8", "replace"))
            user, password = (form.get(k, [""])[0] for k in ("user", "password"))
            if password and USERS.get(user) == password:
                return "200 OK", "text/html", _page("Your results", f"Hello {user}. Computer networks: A. Statistics: B+.")
            return "401 Unauthorized", "text/html", _page("Wrong password", "That user and password do not match.")
        if method == "POST" and path == "/backup":
            return "200 OK", "text/plain", b"stored"
        if path.startswith("/notes/"):
            return "200 OK", "application/pdf", bytes(20_000 + sum(path.encode()) * 211 % 380_000)
        if path in PAGES:
            return "200 OK", "text/html", _page(*PAGES[path], seed=len(path))
        return "404 Not Found", "text/html", _page("Not found", "There is no such page.")


# ---------------------------------------------------------------- people
def _target() -> str:
    """The only address the practice programs may contact. Refuses anything outside this laptop."""
    if not socket.inet_aton(SITE).startswith(b"\x7f"):
        raise PermissionError("the practice network must stay on 127 addresses")
    return SITE


def supported_here() -> str | None:
    """Why the practice network cannot run on this computer, or None. It needs addresses such as 127.0.0.21,
    which Windows and Linux have ready and a Mac does not."""
    for address in (SITE, VISITORS[0]):
        with socket.socket() as s:
            try:
                s.bind((address, 0))
            except OSError:
                return f"This computer does not offer the address {address}, which the practice network needs."
    return None


async def _request(reader, writer, method: str, path: str, send: dict | int | None = None, *, last: bool) -> None:
    """One request on an open connection, read to the end of its answer. `send` is a form, or the size of a file."""
    body = bytes(send) if isinstance(send, int) else urlencode(send or {}).encode()
    await _send(writer, (f"{method} {path} HTTP/1.1\r\nHost: {SITE}\r\nUser-Agent: Mozilla/5.0\r\nAccept: text/html,*/*\r\n"
                         f"Content-Length: {len(body)}\r\nConnection: {'close' if last else 'keep-alive'}\r\n\r\n").encode() + body)
    head = await reader.readuntil(b"\r\n\r\n")
    length = int(head.lower().split(b"content-length:")[1].split(b"\r\n")[0])
    await reader.readexactly(length)


async def _visit(source: str, steps: list[tuple[str, str, dict | int | None, float]]) -> None:
    """One connection by one visitor: the steps in order, each with the pause before it."""
    reader, writer = await asyncio.open_connection(_target(), PORT, local_addr=(source, 0))
    try:
        if not steps:
            await asyncio.sleep(random.uniform(0.2, PATIENCE_S + 1))
        for k, (method, path, send, pause) in enumerate(steps):
            await asyncio.sleep(pause)
            await _request(reader, writer, method, path, send, last=k == len(steps) - 1)
    finally:
        writer.close()
        with contextlib.suppress(OSError):
            await writer.wait_closed()


def _plan(rng: random.Random) -> list[tuple[str, str, dict | int | None, float]]:
    """What a visitor does this time: a glance, some reading, a login, or a download. Or nothing at all:
    browsers open spare connections in case they need them, and close them unused.

    Ordinary people also mistype a password, and browsers ask for a site icon that is not there. If only
    attackers ever got those answers, a detector could learn that instead of learning what an attack is."""
    page = lambda pause: ("GET", rng.choice(list(PAGES)), None, pause)  # noqa: E731
    kind = rng.choices(("glance", "read", "login", "download", "spare"), (4, 4, 1, 2, 1))[0]
    if kind == "spare":
        return []
    icon = [("GET", "/favicon.ico", None, rng.uniform(0, 0.05))] if rng.random() < 0.15 else []
    if kind == "glance":
        return [page(0), *icon]
    if kind == "read":
        return [page(0), *icon, *(page(rng.uniform(0.1, 1.6)) for _ in range(rng.randint(1, 5)))]
    if kind == "login":
        user = rng.choice(list(USERS))
        right = ("POST", "/login", {"user": user, "password": USERS[user]}, rng.uniform(1, 3))
        slip = [("POST", "/login", _wrong_password(rng), rng.uniform(0, 2))] if rng.random() < 0.4 else []
        if slip and rng.random() < 0.5:  # and gives up, or tries again on a new connection
            return slip
        return [page(0), *slip, right, page(rng.uniform(0.3, 1.5))]
    return [page(0), ("GET", f"/notes/week-{rng.randint(1, 14)}.pdf", None, rng.uniform(0.2, 1.2))]


async def visitors() -> None:
    """All visitors, until cancelled. They behave differently every time."""
    async def person(source: str, rng: random.Random) -> None:
        while True:
            await asyncio.sleep(rng.expovariate(1 / VISIT_GAP_S))
            with contextlib.suppress(OSError, asyncio.IncompleteReadError):
                await _visit(source, _plan(rng))

    await asyncio.gather(*(person(a, random.Random()) for a in VISITORS))


# ---------------------------------------------------------------- what the presenter can start
async def act(kind: str, turn: int = 0) -> int:
    """One practice attack, or the harmless backup, from start to end. Returns how many connections it made.
    `turn` picks the attacker's address, so that no two attacks in a row come from the same computer."""
    _target()  # refuse before anything starts
    rng, attacker = random.Random(f"{turn}-{kind}"), ATTACKERS[turn % len(ATTACKERS)]
    if kind == "scan":  # knocks on many doors (ports) of the website's computer to see which are open
        ports = iter(rng.sample(range(1, 10_000), SCAN_PORTS))
        return await _repeat(lambda: _knock(attacker, next(ports)), SCAN_PORTS, SCAN_PER_S)
    if kind == "guess":  # tries one password after another on the login page
        return await _repeat(lambda: _visit(attacker, [("POST", "/login", _wrong_password(rng), 0)]), GUESSES, GUESSES_PER_S)
    if kind == "flood":  # asks for the same page again and again, to keep the website busy
        return await _repeat(lambda: _visit(attacker, [("GET", f"/?{rng.randint(0, 10**9)}", None, 0)]), FLOOD_REQUESTS, FLOOD_PER_S)
    if kind == "backup":  # the office computer stores its files, one connection each
        return await _repeat(lambda: _visit(OFFICE, [("POST", "/backup", rng.randint(300_000, 900_000), 0)]), BACKUP_FILES, BACKUP_PER_S)
    raise ValueError(f"nothing in the practice network is called {kind}")


async def _repeat(start, times: int, per_second: float) -> int:
    """`start()` a connection `times` times at a steady pace, and wait for the last one to end."""
    clock, running = asyncio.get_running_loop().time, set()
    begin = clock()

    async def one(job) -> None:
        with contextlib.suppress(OSError, asyncio.IncompleteReadError):
            await job

    for k in range(times):
        task = asyncio.ensure_future(one(start()))
        running.add(task)
        task.add_done_callback(running.discard)
        await asyncio.sleep(max(0.0, begin + (k + 1) / per_second - clock()))
    await asyncio.gather(*running)
    return times


def _wrong_password(rng: random.Random) -> dict:
    return {"user": rng.choice(list(USERS)), "password": f"{rng.choice(('summer', 'admin', 'college'))}{rng.randint(0, 9999)}"}


async def _knock(attacker: str, port: int) -> None:
    with socket.socket() as s, contextlib.suppress(TimeoutError):
        s.setblocking(False)
        s.bind((attacker, 0))
        await asyncio.wait_for(asyncio.get_running_loop().sock_connect(s, (_target(), port)), KNOCK_WAIT_S)
