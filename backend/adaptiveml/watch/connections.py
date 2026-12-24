"""Turns packet records into finished connections, each with the same 83 numbers as CIC-IDS2017.

The dataset was made with CICFlowMeter (the version corrected by Engelen et al.), so a detector that
learned from the dataset can only judge a live connection if each number is calculated in the same way.
The formulas were checked against the dataset's own rows wherever those allow it. What cannot be confirmed
without the original packets, such as the six "Bulk" numbers, follows the tool's source code.

A connection is all packets between the same two address-and-port pairs. "Fwd" is the direction of its
first packet. It is finished when
- both sides said goodbye (FIN) or one side cut it off (RST), and nothing more came for `LINGER_US`;
- it has lasted 120 s: the dataset cuts long connections there and starts a new row;
- nothing came for `QUIET_US`. The dataset waits 120 s here too. Live, that would report a scan of
  silent ports two minutes late, so this is shorter. It is the one deliberate difference.
"""
from __future__ import annotations

import math
import socket
from collections.abc import Iterable
from dataclasses import dataclass

from adaptiveml.watch.reader import ACK, CWR, ECE, FIN, ICMP, PSH, RECORD, RST, SYN, TCP, URG

LINGER_US = 250_000
QUIET_US = 10_000_000
LONGEST_US = 120_000_000
IDLE_US = 5_000_000     # a pause longer than this splits a connection into active and idle time
BULK_US = 1_000_000     # content packets closer together than this belong to one bulk transfer
BULK_PACKETS = 4        # and this many of them make it a bulk transfer

FEATURES = (
    "Dst Port", "Protocol", "Flow Duration", "Total Fwd Packet", "Total Bwd packets", "Total Length of Fwd Packet",
    "Total Length of Bwd Packet", "Fwd Packet Length Max", "Fwd Packet Length Min", "Fwd Packet Length Mean",
    "Fwd Packet Length Std", "Bwd Packet Length Max", "Bwd Packet Length Min", "Bwd Packet Length Mean",
    "Bwd Packet Length Std", "Flow Bytes/s", "Flow Packets/s", "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max",
    "Flow IAT Min", "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min", "Bwd IAT Total",
    "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min", "Fwd PSH Flags", "Bwd PSH Flags", "Fwd URG Flags",
    "Bwd URG Flags", "Fwd RST Flags", "Bwd RST Flags", "Fwd Header Length", "Bwd Header Length", "Fwd Packets/s",
    "Bwd Packets/s", "Packet Length Min", "Packet Length Max", "Packet Length Mean", "Packet Length Std",
    "Packet Length Variance", "FIN Flag Count", "SYN Flag Count", "RST Flag Count", "PSH Flag Count", "ACK Flag Count",
    "URG Flag Count", "CWR Flag Count", "ECE Flag Count", "Down/Up Ratio", "Average Packet Size", "Fwd Segment Size Avg",
    "Bwd Segment Size Avg", "Fwd Bytes/Bulk Avg", "Fwd Packet/Bulk Avg", "Fwd Bulk Rate Avg", "Bwd Bytes/Bulk Avg",
    "Bwd Packet/Bulk Avg", "Bwd Bulk Rate Avg", "Subflow Fwd Packets", "Subflow Fwd Bytes", "Subflow Bwd Packets",
    "Subflow Bwd Bytes", "FWD Init Win Bytes", "Bwd Init Win Bytes", "Fwd Act Data Pkts", "Fwd Seg Size Min",
    "Active Mean", "Active Std", "Active Max", "Active Min", "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
    "ICMP Code", "ICMP Type", "Total TCP Flow Time",
)


class _Numbers:
    """Count, sum, mean, sample standard deviation, smallest and largest of a series."""

    __slots__ = ("n", "total", "mean", "_m2", "low", "high")

    def __init__(self):
        self.n = 0
        self.total = self.mean = self._m2 = self.low = self.high = 0.0

    def add(self, v: float) -> None:
        self.n += 1
        self.total += v
        if self.n == 1:
            self.mean = self.low = self.high = v
            return
        gap = v - self.mean
        self.mean += gap / self.n
        self._m2 += gap * (v - self.mean)
        if v < self.low:
            self.low = v
        elif v > self.high:
            self.high = v

    @property
    def variance(self) -> float:
        return self._m2 / (self.n - 1) if self.n > 1 else 0.0

    @property
    def std(self) -> float:
        return math.sqrt(self.variance)


class _Side:
    """One direction of a connection."""

    __slots__ = ("content", "gaps", "header", "header_min", "psh", "urg", "rst", "last", "window", "with_content",
                 "bulk_start", "bulk_last", "bulk_n", "bulk_bytes", "bulks", "bulk_packets", "bulk_total", "bulk_us")

    def __init__(self):
        self.content, self.gaps = _Numbers(), _Numbers()
        self.header = self.psh = self.urg = self.rst = self.window = self.with_content = 0
        self.header_min = self.last = None
        self.bulk_start = self.bulk_last = self.bulk_n = self.bulk_bytes = 0
        self.bulks = self.bulk_packets = self.bulk_total = self.bulk_us = 0

    def add(self, at: int, flags: int, header: int, size: int) -> None:
        self.content.add(size)
        self.header += header
        self.header_min = header if self.header_min is None else min(self.header_min, header)
        self.psh += flags & PSH != 0
        self.urg += flags & URG != 0
        self.rst += flags & RST != 0
        if self.last is not None:
            self.gaps.add(at - self.last)
        self.last = at

    def bulk(self, at: int, size: int, other: _Side) -> None:
        if other.bulk_last > self.bulk_start:  # the other side has sent content since: not one transfer
            self.bulk_start = 0
        if size <= 0:
            return
        if self.bulk_start == 0 or at - self.bulk_last > BULK_US:
            self.bulk_start = self.bulk_last = at
            self.bulk_n, self.bulk_bytes = 1, size
            return
        self.bulk_n += 1
        self.bulk_bytes += size
        if self.bulk_n == BULK_PACKETS:
            self.bulks += 1
            self.bulk_packets += self.bulk_n
            self.bulk_total += self.bulk_bytes
            self.bulk_us += at - self.bulk_start
        elif self.bulk_n > BULK_PACKETS:
            self.bulk_packets += 1
            self.bulk_total += size
            self.bulk_us += at - self.bulk_last
        self.bulk_last = at

    def bulk_numbers(self) -> tuple[int, int, int]:
        """Content and packets per bulk transfer, and content per second within them."""
        if not self.bulks:
            return 0, 0, 0
        rate = int(self.bulk_total / (self.bulk_us / 1e6)) if self.bulk_us else 0
        return self.bulk_total // self.bulks, self.bulk_packets // self.bulks, rate


@dataclass(frozen=True, slots=True)
class Connection:
    """A finished connection: who and when (shown to people, never given to the detector) and `x`, the 83 numbers."""

    src: str
    dst: str
    src_port: int
    dst_port: int
    start_us: int
    end_us: int
    x: dict


class _Open:
    """A connection still in progress."""

    __slots__ = ("src", "dst", "sport", "dport", "proto", "start", "tcp_start", "last", "fwd", "bwd", "sizes", "gaps",
                 "flags", "active", "idle", "active_from", "active_to", "icmp", "fins", "closing")

    def __init__(self, src, dst, sport, dport, proto, at, tcp_start, icmp):
        self.src, self.dst, self.sport, self.dport, self.proto = src, dst, sport, dport, proto
        self.start = self.last = self.active_from = self.active_to = at
        self.tcp_start = at if tcp_start is None else tcp_start
        self.fwd, self.bwd = _Side(), _Side()
        self.sizes, self.gaps, self.active, self.idle = _Numbers(), _Numbers(), _Numbers(), _Numbers()
        self.flags = dict.fromkeys((FIN, SYN, RST, PSH, ACK, URG, ECE, CWR), 0)
        self.icmp, self.fins, self.closing = icmp, 0, False

    def add(self, src, sport, at, flags, header, size, window) -> None:
        first = self.sizes.n == 0
        forward = first or (src == self.src and sport == self.sport)
        side, other = (self.fwd, self.bwd) if forward else (self.bwd, self.fwd)
        side.bulk(at, size, other)
        if not first:
            gap = at - self.last
            self.gaps.add(gap)
            if gap > IDLE_US:
                if self.active_to > self.active_from:
                    self.active.add(self.active_to - self.active_from)
                self.idle.add(gap)
                self.active_from = at
            self.active_to = at
        self.last = at
        self.sizes.add(size)
        side.add(at, flags, header, size)
        if forward:
            if first:
                side.window = window
            elif size > 0:
                side.with_content += 1  # the first packet does not count, as in the dataset
        else:
            side.window = window  # the dataset keeps the latest window of the answering side
        if flags:
            for bit in self.flags:
                if flags & bit:
                    self.flags[bit] += 1
            if flags & FIN:
                self.fins |= 1 if forward else 2
            if flags & RST or self.fins == 3:
                self.closing = True

    def finish(self) -> Connection:
        f, b, sizes, gaps, flags = self.fwd, self.bwd, self.sizes, self.gaps, self.flags
        nf, nb, n = f.content.n, b.content.n, sizes.n
        us = self.last - self.start
        s = us / 1e6
        rate = (lambda v: v / s) if us > 0 else (lambda v: math.nan)  # the dataset leaves these empty too
        values = (
            self.dport, self.proto, us, nf, nb, f.content.total, b.content.total,
            f.content.high, f.content.low, f.content.mean, f.content.std,
            b.content.high, b.content.low, b.content.mean, b.content.std,
            rate(sizes.total), rate(n), gaps.mean, gaps.std, gaps.high, gaps.low,
            f.gaps.total, f.gaps.mean, f.gaps.std, f.gaps.high, f.gaps.low,
            b.gaps.total, b.gaps.mean, b.gaps.std, b.gaps.high, b.gaps.low,
            f.psh, b.psh, f.urg, b.urg, f.rst, b.rst, f.header, b.header, rate(nf), rate(nb),
            sizes.low, sizes.high, sizes.mean, sizes.std, sizes.variance,
            flags[FIN], flags[SYN], flags[RST], flags[PSH], flags[ACK], flags[URG], flags[CWR], flags[ECE],
            nb / nf, sizes.mean, f.content.mean, b.content.mean, *f.bulk_numbers(), *b.bulk_numbers(),
            nf // n, f.content.total // n, nb // n, b.content.total // n,
            f.window, b.window, f.with_content, f.header_min,
            self.active.mean, self.active.std, self.active.high, self.active.low,
            self.idle.mean, self.idle.std, self.idle.high, self.idle.low,
            self.icmp[1], self.icmp[0], self.last - self.tcp_start if self.proto == TCP else 0,
        )
        return Connection(socket.inet_ntoa(self.src), socket.inet_ntoa(self.dst), self.sport, self.dport, self.start, self.last,
                          dict(zip(FEATURES, map(float, values))))


class ConnectionTable:
    """Feed it packet records in order; it hands back each connection once it is finished."""

    def __init__(self):
        self.open: dict[tuple, _Open] = {}
        self.packets = 0
        self._swept = 0

    def add(self, record: bytes) -> list[Connection]:
        at, src, dst, sport, dport, proto, flags, header, size, window, icmp_type, icmp_code = RECORD.unpack(record)
        self.packets += 1
        done = self.sweep(at) if at - self._swept > LINGER_US // 5 else []
        a, b = (src, sport), (dst, dport)
        key = (proto, a, b) if a <= b else (proto, b, a)
        c = self.open.get(key)
        tcp_start = None
        if c is not None:
            again = c.closing and flags & SYN and not flags & ACK  # the same ports are used for a new connection
            if again or at - c.start > LONGEST_US:
                done.append(self.open.pop(key).finish())
                tcp_start = None if again else c.tcp_start
                c = None
        if c is None:
            icmp = (icmp_type, icmp_code) if proto == ICMP else (-1, -1)
            c = self.open[key] = _Open(src, dst, sport, dport, proto, at, tcp_start, icmp)
        c.add(src, sport, at, flags, header, size, window)
        return done

    def add_all(self, records: Iterable[bytes]) -> list[Connection]:
        done = []
        for record in records:
            done += self.add(record)
        return done

    def sweep(self, now_us: int) -> list[Connection]:
        """Connections that are over by `now_us`. Call it now and then even if no packet arrives."""
        self._swept = now_us
        over = [k for k, c in self.open.items() if now_us - c.last > (LINGER_US if c.closing else QUIET_US)]
        return [self.open.pop(k).finish() for k in over]

    def close(self) -> list[Connection]:
        """Everything still open, as it stands."""
        done = [c.finish() for c in self.open.values()]
        self.open.clear()
        return done


def split(blob: bytes) -> list[bytes]:
    """The records in a block sent by the reader."""
    return [blob[k:k + RECORD.size] for k in range(0, len(blob) - RECORD.size + 1, RECORD.size)]
