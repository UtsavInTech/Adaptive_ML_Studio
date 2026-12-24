"""The traffic reader: the only part of the project that runs with administrator rights.

Windows lets a program read network packets only if it was started as administrator. To keep that part
small enough to check by eye, it is this one file: it needs nothing but Python itself, and it does four
things.

1. It opens Windows' own packet feed on one address of this computer.
2. It drops every packet that is not to or from the watched addresses (`--only`).
3. Of the rest it keeps one short record: time, addresses, ports, sizes and flags. The content of a
   packet is never kept, stored or passed on.
4. It sends the records to the app, which runs without extra rights, and stops when the app stops.

The app starts it (see `start_reader`), and Windows asks the person at the computer for permission.
"""
from __future__ import annotations

import argparse
import socket
import struct
import sys
import time

# time (µs), source, destination, source port, destination port, protocol, flags, header bytes,
# content bytes, window, ICMP type, ICMP code (-1 when it is not ICMP)
RECORD = struct.Struct("<q4s4sHHBBHIHhh")
TCP, UDP, ICMP = 6, 17, 1
FIN, SYN, RST, PSH, ACK, URG, ECE, CWR = 1, 2, 4, 8, 16, 32, 64, 128
FLUSH_S = 0.05
_TWO = struct.Struct("!H")


def parse(data: bytes, at_us: int) -> bytes | None:
    """One record from a raw IPv4 packet, or None if it is not a whole TCP, UDP or ICMP packet."""
    if len(data) < 20 or data[0] >> 4 != 4:
        return None
    ip = (data[0] & 15) * 4
    if _TWO.unpack_from(data, 6)[0] & 0x1FFF:  # a later fragment: it has no ports
        return None
    total = _TWO.unpack_from(data, 2)[0] or len(data)  # 0 when the network card joined several packets
    proto, src, dst = data[9], data[12:16], data[16:20]
    if proto == TCP and len(data) >= ip + 20:
        header = (data[ip + 12] >> 4) * 4
        return RECORD.pack(at_us, src, dst, _TWO.unpack_from(data, ip)[0], _TWO.unpack_from(data, ip + 2)[0], proto,
                           data[ip + 13], header, max(0, total - ip - header), _TWO.unpack_from(data, ip + 14)[0], -1, -1)
    if proto == UDP and len(data) >= ip + 8:
        return RECORD.pack(at_us, src, dst, _TWO.unpack_from(data, ip)[0], _TWO.unpack_from(data, ip + 2)[0], proto,
                           0, 8, max(0, total - ip - 8), 0, -1, -1)
    if proto == ICMP and len(data) >= ip + 8:
        return RECORD.pack(at_us, src, dst, 0, 0, proto, 0, 0, max(0, total - ip - 8), 0, data[ip], data[ip + 1])
    return None


def open_feed(address: str) -> socket.socket:
    """Windows' packet feed for the network that `address` belongs to."""
    feed = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_IP)
    feed.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 24)  # room for bursts
    feed.bind((address, 0))
    # 1 = everything on the network, 3 = everything that reaches this computer. Some networks refuse 1.
    for mode in (1, 3):
        try:
            feed.ioctl(socket.SIO_RCVALL, mode)
            break
        except OSError:
            if mode == 3:
                raise
    feed.settimeout(FLUSH_S)
    return feed


def read(feed: socket.socket, only: set[bytes], send, stop_after_s: float) -> None:
    clock = time.perf_counter_ns
    offset = time.time_ns() - clock()  # the precise timer, moved to the time of day
    batch, sent = [], time.monotonic()
    end = sent + stop_after_s
    while True:
        try:
            data = feed.recv(65535)
        except TimeoutError:
            data = b""
        if data and (data[12:16] in only or data[16:20] in only):
            record = parse(data, (clock() + offset) // 1000)
            if record is not None:
                batch.append(record)
        now = time.monotonic()
        if now - sent >= FLUSH_S:
            # An empty batch still goes out once a second, so that a closed app is noticed.
            if batch or now - sent >= 1.0:
                send(struct.pack("<I", len(batch)) + b"".join(batch))
                batch, sent = [], now
        if now >= end:
            return


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--app-port", type=int, required=True, help="where the app is listening on this computer")
    parser.add_argument("--token", required=True, help="proves to the app that this is the reader it started")
    parser.add_argument("--address", default="127.0.0.1", help="an address of this computer, on the network to read")
    parser.add_argument("--only", required=True, help="comma-separated addresses; every other packet is dropped")
    parser.add_argument("--minutes", type=float, default=60, help="stops by itself after this long")
    args = parser.parse_args()
    app = socket.create_connection(("127.0.0.1", args.app_port), timeout=10)
    app.settimeout(10)
    try:
        app.sendall(args.token.encode() + b"\n")
        try:
            feed = open_feed(args.address)
        except OSError as exc:
            app.sendall(b"failed " + str(exc).encode("utf-8", "replace")[:300] + b"\n")
            return
        app.sendall(b"ready\n")
        with feed:
            read(feed, {socket.inet_aton(a) for a in args.only.split(",")}, app.sendall, args.minutes * 60)
    except (OSError, KeyboardInterrupt):
        pass  # the app closed: nothing left to read for
    finally:
        app.close()


if __name__ == "__main__":
    sys.exit(main())
