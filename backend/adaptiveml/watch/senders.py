"""How a sender behaves: three numbers that one connection alone cannot show.

One wrong password looks exactly like one ordinary login. What gives an attack away is the crowd: two
hundred of them from the same computer in ten seconds. So next to the 83 numbers of a connection, the
live detector looks at what its sender finished in the last `WINDOW_S` seconds:

    Sender connections   how many connections (counted up to `MANY`: beyond that, busy is busy)
    Sender ports         how many different ports it tried (same limit)
    Sender refused       the share that were refused or never answered

The sender's address itself is never an input. A detector that learned "this address is bad" would be
useless against the next one.
"""
from __future__ import annotations

from collections import deque

WINDOW_S = 10.0
MANY = 30
FEATURES = ("Sender connections", "Sender ports", "Sender refused")


class _Sender:
    __slots__ = ("recent", "ports", "refused")

    def __init__(self):
        self.recent: deque = deque()  # (time, port, refused), oldest first
        self.ports: dict[int, int] = {}
        self.refused = 0


class Senders:
    """Running counts per sender, so a connection costs the same in a flood as on a quiet day."""

    def __init__(self):
        self._senders: dict = {}
        self._cleaned = 0.0

    def add(self, sender, port: int, refused: bool, now: float) -> tuple[float, float, float]:
        """Note a finished connection and return its sender's three numbers, this connection included."""
        s = self._senders.get(sender)
        if s is None:
            s = self._senders[sender] = _Sender()
        recent, ports, old = s.recent, s.ports, now - WINDOW_S
        while recent and recent[0][0] <= old:
            _, p, r = recent.popleft()
            s.refused -= r
            if ports[p] == 1:
                del ports[p]
            else:
                ports[p] -= 1
        recent.append((now, port, refused))
        ports[port] = ports.get(port, 0) + 1
        s.refused += refused
        if now - self._cleaned > WINDOW_S:  # forget senders that have gone quiet
            self._cleaned = now
            for k in [k for k, v in self._senders.items() if v.recent[-1][0] <= old]:
                del self._senders[k]
        n = len(recent)
        return float(min(MANY, n)), float(min(MANY, len(ports))), s.refused / n


def refused(x) -> bool:
    """No content ever came back: the door was closed, or nobody answered."""
    return x["Total Length of Bwd Packet"] == 0
