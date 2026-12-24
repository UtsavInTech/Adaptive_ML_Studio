"""The app's end of the line to the traffic reader.

The app itself never has administrator rights. It listens on this computer only, asks Windows to start
`reader.py` as administrator, which makes Windows ask the person, and receives the reader's records.
"""
from __future__ import annotations

import ctypes
import secrets
import socket
import struct
import subprocess
import sys
from pathlib import Path

from adaptiveml.watch.connections import split
from adaptiveml.watch.reader import RECORD

READER = Path(__file__).with_name("reader.py")
CONNECT_S = 20
REFUSED = 1223  # Windows: "the operation was canceled by the user"


class ReaderError(RuntimeError):
    """The reader could not be started. The message is written for the person at the computer."""


class ReaderLink:
    def __init__(self, address: str, only: tuple[str, ...], minutes: float = 60):
        self.address, self.only, self.minutes = address, only, minutes
        self.conn: socket.socket | None = None

    def start(self, launch=None) -> None:
        """Start the reader and wait until it reads. Blocks while Windows asks for permission."""
        token = secrets.token_hex(16)
        with socket.create_server(("127.0.0.1", 0), backlog=1) as door:
            door.settimeout(CONNECT_S)
            (launch or _launch)([str(READER), "--app-port", str(door.getsockname()[1]), "--token", token, "--address", self.address,
                                 "--only", ",".join(self.only), "--minutes", str(self.minutes)])
            try:
                conn, _ = door.accept()
            except TimeoutError as exc:
                raise ReaderError("The traffic reader was started but never answered. Security software may be blocking it.") from exc
        conn.settimeout(CONNECT_S)
        self.conn = conn
        if self._line() != token:
            self.close()
            raise ReaderError("Something other than the traffic reader answered.")
        answer = self._line()
        if answer != "ready":
            self.close()
            raise ReaderError(f"Windows did not let the reader read the traffic: {answer.removeprefix('failed ')}")

    def receive(self) -> list[bytes] | None:
        """The next block of records (often empty: the reader writes at least once a second), or None
        once the reader has stopped."""
        if self.conn is None:
            return None
        try:
            n = struct.unpack("<I", self._exactly(4))[0]
            return split(self._exactly(n * RECORD.size))
        except (OSError, EOFError):
            self.close()
            return None

    def close(self) -> None:
        """The reader notices within a second, and stops."""
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def _exactly(self, n: int) -> bytes:
        parts = []
        while n:
            part = self.conn.recv(min(n, 1 << 16))
            if not part:
                raise EOFError
            parts.append(part)
            n -= len(part)
        return b"".join(parts)

    def _line(self) -> str:
        out = b""
        try:
            while not out.endswith(b"\n") and len(out) < 1_000:
                out += self._exactly(1)
        except (OSError, EOFError):
            pass
        return out.decode("utf-8", "replace").strip()


def supported() -> bool:
    return sys.platform == "win32"


def _launch(args: list[str]) -> None:
    """Run Python on `args` as administrator. `-I` keeps it from loading any module it did not come with."""
    if not supported():
        raise ReaderError("Reading live traffic works on Windows only for now.")
    from ctypes import wintypes

    python = getattr(sys, "_base_executable", None) or sys.executable
    if ctypes.windll.shell32.IsUserAnAdmin():
        subprocess.Popen([python, "-I", *args], creationflags=subprocess.CREATE_NO_WINDOW)
        return

    class Info(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]

    shell = ctypes.WinDLL("shell32", use_last_error=True)
    info = Info(cbSize=ctypes.sizeof(Info), lpVerb="runas", lpFile=python,
                lpParameters=subprocess.list2cmdline(["-I", *args]), nShow=0)
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        if ctypes.get_last_error() == REFUSED:
            raise ReaderError("Windows asked for permission and the answer was No, so nothing is being read.")
        raise ReaderError(f"Windows could not start the traffic reader (error {ctypes.get_last_error()}).")
