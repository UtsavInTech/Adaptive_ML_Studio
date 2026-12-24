"""A small practice network inside this laptop: a college website, its visitors, and a safe attacker.

Every address here starts with 127, which computers keep for themselves: traffic to them never reaches a
cable or the Wi-Fi. The connections are real ones, made by Windows' own network code, so the detector
sees what it would see on a wire. Only the people are imitated: programs play the visitors.

    127.0.0.10        the website (open http://127.0.0.10 in a browser while it runs)
    127.0.0.21 - .32  twelve visitors who read pages, log in and download notes
    127.0.0.66        the attacker

The attacker can only reach the practice website: the address is fixed in this file, and `_target` refuses
anything that is not a 127 address. Its speed and length are capped, so the laptop stays usable.
"""
from __future__ import annotations

import asyncio
import contextlib
import random
import socket
from urllib.parse import parse_qs, urlencode

SITE = "127.0.0.10"
PORT = 80
VISITORS = tuple(f"127.0.0.{n}" for n in range(21, 33))
ATTACKER = "127.0.0.66"
VISIT_GAP_S = 1.2  # how long a visitor waits between visits, on average
USERS = {"asha": "monsoon-24", "rahul": "library-7", "meera": "canteen-12"}

ATTACKS = {"scan": "Port scan", "guess": "Password guessing", "flood": "Request flood"}
SCAN_PORTS, SCAN_AT_ONCE, SCAN_WAIT_S = 900, 60, 0.25
GUESSES, GUESS_GAP_S = 400, 0.03
FLOOD_REQUESTS, FLOOD_PER_S = 1_200, 100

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


# ---------------------------------------------------------------- the website
class Website:
    """A tiny web server. It answers on several connections at once and keeps them open for more requests."""

    def __init__(self):
        self.server: asyncio.Server | None = None
        self.requests = 0

    async def start(self) -> None:
        self.server = await asyncio.start_server(self._visitor, SITE, PORT, backlog=512)

    def stop(self) -> None:
        if self.server is not None:
            self.server.close()
            self.server = None

    async def _visitor(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while True:
                head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=20)
                line, *rows = head.decode("latin-1").split("\r\n")
                method, path, _ = line.split(" ", 2)
                headers = {k.strip().lower(): v.strip() for k, _, v in (r.partition(":") for r in rows) if k}
                body = await reader.readexactly(min(int(headers.get("content-length") or 0), 10_000))
                self.requests += 1
                await asyncio.sleep(random.uniform(0.001, 0.012))  # looking something up takes a moment
                status, kind, answer = self._answer(method, path, body)
                close = headers.get("connection", "").lower() == "close"
                writer.write(f"HTTP/1.1 {status}\r\nContent-Type: {kind}\r\nContent-Length: {len(answer)}\r\n"
                             f"Connection: {'close' if close else 'keep-alive'}\r\n\r\n".encode() + answer)
                await writer.drain()
                if close:
                    break
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError, ValueError, OSError):
            pass  # the visitor left, or did not speak the web's language
        finally:
            writer.close()

    @staticmethod
    def _answer(method: str, path: str, body: bytes) -> tuple[str, str, bytes]:
        if method == "POST" and path == "/login":
            form = parse_qs(body.decode("utf-8", "replace"))
            user, password = (form.get(k, [""])[0] for k in ("user", "password"))
            if password and USERS.get(user) == password:
                return "200 OK", "text/html", _page("Your results", f"Hello {user}. Computer networks: A. Statistics: B+.")
            return "401 Unauthorized", "text/html", _page("Wrong password", "That user and password do not match.")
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


async def _request(reader, writer, method: str, path: str, form: dict | None = None, *, last: bool) -> None:
    """One request on an open connection, read to the end of its answer."""
    body = urlencode(form or {}).encode()
    writer.write((f"{method} {path} HTTP/1.1\r\nHost: {SITE}\r\nUser-Agent: Mozilla/5.0\r\nAccept: text/html,*/*\r\n"
                  f"Content-Length: {len(body)}\r\nConnection: {'close' if last else 'keep-alive'}\r\n\r\n").encode() + body)
    await writer.drain()
    head = await reader.readuntil(b"\r\n\r\n")
    length = int(head.lower().split(b"content-length:")[1].split(b"\r\n")[0])
    await reader.readexactly(length)


async def _visit(source: str, steps: list[tuple[str, str, dict | None, float]]) -> None:
    """One connection by one visitor: the steps in order, each with the pause before it."""
    reader, writer = await asyncio.open_connection(_target(), PORT, local_addr=(source, 0))
    try:
        for k, (method, path, form, pause) in enumerate(steps):
            await asyncio.sleep(pause)
            await _request(reader, writer, method, path, form, last=k == len(steps) - 1)
    finally:
        writer.close()
        with contextlib.suppress(OSError):
            await writer.wait_closed()


def _plan(rng: random.Random) -> list[tuple[str, str, dict | None, float]]:
    """What a visitor does this time: a glance, some reading, a login, or a download."""
    page = lambda pause: ("GET", rng.choice(list(PAGES)), None, pause)  # noqa: E731
    kind = rng.choices(("glance", "read", "login", "download"), (4, 4, 1, 2))[0]
    if kind == "glance":
        return [page(0)]
    if kind == "read":
        return [page(0 if k == 0 else rng.uniform(0.1, 1.6)) for k in range(rng.randint(2, 6))]
    if kind == "login":
        user = rng.choice(list(USERS))
        return [page(0), ("POST", "/login", {"user": user, "password": USERS[user]}, rng.uniform(1, 3)), page(rng.uniform(0.3, 1.5))]
    return [page(0), ("GET", f"/notes/week-{rng.randint(1, 14)}.pdf", None, rng.uniform(0.2, 1.2))]


async def visitors(seed: int = 7) -> None:
    """All visitors, until cancelled."""
    async def person(source: str, rng: random.Random) -> None:
        while True:
            await asyncio.sleep(rng.expovariate(1 / VISIT_GAP_S))
            with contextlib.suppress(OSError, asyncio.IncompleteReadError):
                await _visit(source, _plan(rng))

    await asyncio.gather(*(person(a, random.Random(f"{seed}-{a}")) for a in VISITORS))


# ---------------------------------------------------------------- the attacker
async def attack(kind: str, seed: int = 7) -> int:
    """One practice attack on the practice website, from start to end. Returns how many connections it tried."""
    rng = random.Random(f"{seed}-{kind}")
    if kind == "scan":
        return await _scan(rng)
    if kind == "guess":
        return await _guess(rng)
    if kind == "flood":
        return await _flood(rng)
    raise ValueError(f"unknown practice attack: {kind}")


async def _scan(rng: random.Random) -> int:
    """Knocks on many doors (ports) of the website's computer to see which are open."""
    loop, ports = asyncio.get_running_loop(), rng.sample(range(1, 10_000), SCAN_PORTS)
    gate = asyncio.Semaphore(SCAN_AT_ONCE)

    async def knock(port: int) -> None:
        async with gate:
            with socket.socket() as s, contextlib.suppress(OSError, TimeoutError):
                s.setblocking(False)
                s.bind((ATTACKER, 0))
                await asyncio.wait_for(loop.sock_connect(s, (_target(), port)), SCAN_WAIT_S)

    await asyncio.gather(*(knock(p) for p in ports))
    return len(ports)


async def _guess(rng: random.Random) -> int:
    """Tries one password after another on the login page."""
    async def one() -> None:
        form = {"user": rng.choice(list(USERS)), "password": f"{rng.choice(('summer', 'admin', 'college'))}{rng.randint(0, 9999)}"}
        with contextlib.suppress(OSError, asyncio.IncompleteReadError):
            await _visit(ATTACKER, [("POST", "/login", form, 0)])

    running = set()
    for _ in range(GUESSES):
        task = asyncio.ensure_future(one())
        running.add(task)
        task.add_done_callback(running.discard)
        await asyncio.sleep(GUESS_GAP_S)
    await asyncio.gather(*running)
    return GUESSES


async def _flood(rng: random.Random) -> int:
    """Many quick requests at once, to keep the website busy. Capped at FLOOD_PER_S a second."""
    async def one() -> None:
        with contextlib.suppress(OSError, asyncio.IncompleteReadError):
            await _visit(ATTACKER, [("GET", f"/?{rng.randint(0, 10**9)}", None, 0)])

    running, step = set(), 5
    for _ in range(FLOOD_REQUESTS // step):
        for _ in range(step):
            task = asyncio.ensure_future(one())
            running.add(task)
            task.add_done_callback(running.discard)
        await asyncio.sleep(step / FLOOD_PER_S)
    await asyncio.gather(*running)
    return FLOOD_REQUESTS
