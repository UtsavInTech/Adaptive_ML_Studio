"""Live reading: packets → records → connections with the dataset's 83 numbers. No administrator rights needed."""
import csv
import json
import math
import socket
import struct
import threading

import pytest

from adaptiveml.results import REPO_ROOT
from adaptiveml.watch.connections import FEATURES, LINGER_US, LONGEST_US, QUIET_US, ConnectionTable, split
from adaptiveml.watch.link import ReaderError, ReaderLink
from adaptiveml.watch.reader import ACK, FIN, PSH, RECORD, RST, SYN, UDP, parse

A, B = "127.0.0.21", "127.0.0.10"


def tcp(src, dst, sport, dport, flags, size=0, *, window=1024, options=0):
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 40 + options + size, 1, 0, 64, 6, 0, socket.inet_aton(src), socket.inet_aton(dst))
    return ip + struct.pack("!HHIIBBHHH", sport, dport, 0, 0, ((20 + options) // 4) << 4, flags, window, 0, 0) + bytes(options + size)


def udp(src, dst, sport, dport, size):
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 28 + size, 1, 0, 64, UDP, 0, socket.inet_aton(src), socket.inet_aton(dst))
    return ip + struct.pack("!HHHH", sport, dport, 8 + size, 0) + bytes(size)


def talk(table, steps, sport=5000):
    """Feed (time µs, "→" or "←", flags, content bytes) steps between visitor A and server B, port 80."""
    done = []
    for at, way, flags, size in steps:
        ends = (A, B, sport, 80) if way == "→" else (B, A, 80, sport)
        done += table.add(parse(tcp(*ends, flags, size), at))
    return done


VISIT = [(0, "→", SYN, 0), (100, "←", SYN | ACK, 0), (200, "→", ACK, 0), (300, "→", PSH | ACK, 90),
         (5_300, "←", PSH | ACK, 1_000), (5_400, "←", FIN | ACK, 0), (5_500, "→", FIN | ACK, 0), (5_600, "←", ACK, 0)]


def test_the_features_are_the_datasets_in_the_same_order():
    schedule = REPO_ROOT / "data" / "cicids2017" / "prepared" / "schedule.json"
    catalog = json.loads((REPO_ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))
    assert set(next(e for e in catalog if e["id"] == "cicids2017")["features"]) <= set(FEATURES)
    if schedule.exists():
        assert tuple(json.loads(schedule.read_text(encoding="utf-8"))["columns_written"]) == FEATURES


def test_a_scanned_closed_port_gives_the_datasets_own_row():
    """One knock and one refusal, as in Friday's port scan: "1521, 6, 43 µs, 1, 1, …"."""
    t = ConnectionTable()
    t.add(parse(tcp("127.0.0.66", B, 5555, 1521, SYN, window=1024, options=4), 1_000_000))
    t.add(parse(tcp(B, "127.0.0.66", 1521, 5555, RST | ACK, window=0), 1_000_043))
    (c,) = t.sweep(1_000_043 + LINGER_US + 1)
    row = {"Dst Port": 1521, "Protocol": 6, "Flow Duration": 43, "Total Fwd Packet": 1, "Total Bwd packets": 1,
           "Total Length of Fwd Packet": 0, "Fwd Header Length": 24, "Bwd Header Length": 20, "Fwd Seg Size Min": 24,
           "FWD Init Win Bytes": 1024, "Bwd Init Win Bytes": 0, "SYN Flag Count": 1, "RST Flag Count": 1, "ACK Flag Count": 1,
           "Bwd RST Flags": 1, "Active Mean": 0, "Idle Mean": 0, "ICMP Type": -1, "Total TCP Flow Time": 43}
    assert {k: c.x[k] for k in row} == row
    assert (c.src, c.dst_port) == ("127.0.0.66", 1521)


def test_an_ordinary_visit():
    t = ConnectionTable()
    assert talk(t, VISIT) == []  # over, but the last packets are waited for
    (c,) = t.sweep(5_600 + LINGER_US + 1)
    x = c.x
    assert (x["Total Fwd Packet"], x["Total Bwd packets"], x["Flow Duration"]) == (4, 4, 5_600)
    assert (x["Total Length of Fwd Packet"], x["Total Length of Bwd Packet"], x["Fwd Act Data Pkts"]) == (90, 1_000, 1)
    assert (x["SYN Flag Count"], x["FIN Flag Count"], x["PSH Flag Count"], x["ACK Flag Count"]) == (2, 2, 2, 7)
    assert x["Fwd Packet Length Std"] == pytest.approx(45) and x["Bwd Packet Length Std"] == pytest.approx(500)
    assert x["Flow Bytes/s"] == pytest.approx(1_090 / 0.0056) and x["Subflow Fwd Bytes"] == 11 and x["Subflow Fwd Packets"] == 0
    assert not t.open


def test_a_new_connection_on_the_same_ports_starts_a_new_row():
    t = ConnectionTable()
    talk(t, VISIT)
    (first,) = talk(t, [(9_000, "→", SYN, 0)])
    assert first.x["Total Fwd Packet"] == 4 and len(t.open) == 1


def test_long_and_silent_connections_end_as_in_the_dataset():
    t = ConnectionTable()
    keepalive = [(k * 6_000_000, "→", ACK, 10) for k in range(22)]  # a packet every 6 s for 126 s
    (cut,) = talk(t, keepalive)
    assert cut.x["Flow Duration"] == LONGEST_US and cut.x["Idle Max"] == 6_000_000 and cut.x["Active Mean"] == 0
    (rest,) = t.sweep(21 * 6_000_000 + QUIET_US + 1)
    assert rest.x["Total Fwd Packet"] == 1 and rest.x["Total TCP Flow Time"] == 126_000_000  # since the very beginning
    assert math.isnan(rest.x["Flow Bytes/s"])  # no duration, no rate: empty in the dataset


def test_active_and_idle_time():
    t = ConnectionTable()
    talk(t, [(0, "→", ACK, 1), (400, "←", ACK, 1), (7_000_400, "→", ACK, 1), (7_000_600, "←", ACK, 1)])
    (c,) = t.close()
    assert (c.x["Active Mean"], c.x["Idle Mean"]) == (400, 7_000_000)  # the last active piece is not counted, as there


def test_bulk_transfer():
    t = ConnectionTable()
    talk(t, [(0, "→", ACK, 5)] + [(1_000 * k, "←", ACK, 1_000) for k in range(1, 7)])
    (c,) = t.close()
    assert (c.x["Bwd Bytes/Bulk Avg"], c.x["Bwd Packet/Bulk Avg"], c.x["Bwd Bulk Rate Avg"]) == (6_000, 6, 1_200_000)
    assert c.x["Fwd Bytes/Bulk Avg"] == 0


def test_udp_and_what_is_not_a_connection():
    t = ConnectionTable()
    t.add(parse(udp(A, B, 5353, 53, 50), 0))
    t.add(parse(udp(B, A, 53, 5353, 162), 60_668))
    (c,) = t.close()
    assert (c.x["Fwd Header Length"], c.x["Subflow Fwd Bytes"], c.x["Total TCP Flow Time"]) == (8, 25, 0)
    fragment = bytearray(udp(A, B, 1, 2, 9))
    fragment[7] = 5
    assert parse(bytes(fragment), 0) is None and parse(b"\x60" + bytes(60), 0) is None and parse(b"", 0) is None


def test_records_hold_no_content():
    secret = b"password=monsoon-24"
    record = parse(tcp(A, B, 1, 80, PSH | ACK)[:40] + secret, 0)
    assert len(record) == RECORD.size == 34 and secret[:8] not in record


def test_every_checkable_formula_on_the_datasets_own_rows():
    """The relations the live numbers rely on hold in the published rows."""
    path = REPO_ROOT / "data" / "cicids2017" / "raw" / "friday.csv"
    if not path.exists():
        pytest.skip("the dataset is not on this computer")
    with path.open(newline="", encoding="utf-8") as f:
        rows = [r for k, r in zip(range(20_000), csv.DictReader(f)) if k % 10 == 0]
    for r in rows:
        v = {k: float(r[k]) for k in FEATURES}
        n, us = v["Total Fwd Packet"] + v["Total Bwd packets"], v["Flow Duration"]
        size = v["Total Length of Fwd Packet"] + v["Total Length of Bwd Packet"]
        assert v["Packet Length Mean"] == pytest.approx(size / n) == pytest.approx(v["Average Packet Size"])
        assert v["Subflow Fwd Bytes"] == v["Total Length of Fwd Packet"] // n
        assert v["Flow IAT Mean"] == pytest.approx(us / (n - 1) if n > 1 else 0)
        assert (v["Idle Max"] > 0) == (v["Flow IAT Max"] > 5e6)
        assert us <= LONGEST_US


# ---------------------------------------------------------------- the line between the app and the reader
def stand_in(*lines: bytes, token=None):
    """A reader without rights: connects like the real one and sends what it is told."""
    def launch(args):
        port, right = int(args[args.index("--app-port") + 1]), args[args.index("--token") + 1]

        def run():
            with socket.create_connection(("127.0.0.1", port)) as s:
                s.sendall((token or right).encode() + b"\n" + b"".join(lines))

        threading.Thread(target=run, daemon=True).start()
    return launch


def test_the_app_receives_records_until_the_reader_stops():
    records = [parse(tcp(A, B, 1, 80, SYN), k) for k in range(3)]
    link = ReaderLink(B, (B,))
    link.start(stand_in(b"ready\n", struct.pack("<I", 3) + b"".join(records), struct.pack("<I", 0)))
    assert link.receive() == records and link.receive() == [] and link.receive() is None


def test_a_stranger_or_a_refusal_is_reported_in_plain_words():
    with pytest.raises(ReaderError, match="Something other than"):
        ReaderLink(B, (B,)).start(stand_in(b"ready\n", token="guess"))
    with pytest.raises(ReaderError, match="access denied"):
        ReaderLink(B, (B,)).start(stand_in(b"failed access denied\n"))


def test_split_ignores_a_half_record():
    assert len(split(bytes(RECORD.size * 2 + 5))) == 2
