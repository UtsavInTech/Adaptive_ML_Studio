"""A fast binary copy of the prepared CIC-IDS2017 stream, for the deep-learning comparison.

    backend/.venv/Scripts/python.exe research_testbed/deep/prepare.py        (about a minute, once)

Writes data/cicids2017/prepared/fast/ (never committed):
    x.npy      the 83 numbers of every connection, in the stream's order (empty fields are NaN)
    y.npy      True for an attack
    kind.npy   the original label as a small number; kinds.json gives the names
    end.npy    when each connection ended, in seconds
    src.npy    who opened it, as a small number: used only to count how busy a sender is
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "cicids2017" / "prepared" / "cicids2017-chronological.csv"
RAW = ROOT / "data" / "cicids2017" / "raw"
OUT = SOURCE.parent / "fast"
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday")
PARTS = 10  # processes: well under the number of cores, so the laptop stays usable
EPOCH = datetime(1970, 1, 1)
FIRST = 7  # columns before the 83 numbers: row, source_day, source_id, ts_start, ts_end, attack_type, label


def cut(path: Path, parts: int) -> list[tuple[int, int]]:
    """Byte ranges that start and end at line breaks, without the header."""
    size = path.stat().st_size
    with path.open("rb") as f:
        f.readline()
        marks = [f.tell()]
        for k in range(1, parts):
            f.seek(marks[0] + (size - marks[0]) * k // parts)
            f.readline()
            marks.append(f.tell())
    return list(zip(marks, [*marks[1:], size]))


def read_part(span: tuple[int, int]):
    with SOURCE.open("rb") as f:
        f.seek(span[0])
        lines = f.read(span[1] - span[0]).decode().splitlines()
    x = np.empty((len(lines), 83), dtype=np.float32)
    label, kind, end, day, ident = [], [], [], [], []
    for k, line in enumerate(lines):
        row = line.split(",")
        x[k] = [float(v) if v else np.nan for v in row[FIRST:]]
        label.append(row[6] == "ATTACK")
        kind.append(row[5])
        end.append((datetime.fromisoformat(row[4]) - EPOCH).total_seconds())
        day.append(DAYS.index(row[1]))
        ident.append(int(row[2]))
    return x, np.array(label), kind, np.array(end), np.array(day, dtype=np.int8), np.array(ident)


def sources(day: str) -> tuple[np.ndarray, list[str]]:
    """The sender's address of every row of a raw day, by the row's own id."""
    ids, addresses = [], []
    with (RAW / f"{day}.csv").open(encoding="utf-8") as f:
        next(f)
        for line in f:
            a, _, src, _ = line.split(",", 3)
            ids.append(int(a))
            addresses.append(src)
    out = [""] * (max(ids) + 1)
    for i, a in zip(ids, addresses):
        out[i] = a
    return out


def main() -> None:
    if not SOURCE.exists():
        sys.exit("The network dataset is missing. Run scripts/prepare_cicids2017.py first.")
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(min(PARTS, max(1, (os.cpu_count() or 2) // 2))) as pool:
        senders = pool.map(sources, DAYS)
        parts = list(pool.map(read_part, cut(SOURCE, PARTS)))
        senders = list(senders)
    kinds = [k for p in parts for k in p[2]]
    names = sorted(set(kinds))
    day, ident = np.concatenate([p[4] for p in parts]), np.concatenate([p[5] for p in parts])
    who = [senders[d][i] for d, i in zip(day.tolist(), ident.tolist())]
    addresses = {a: k for k, a in enumerate(sorted(set(who)))}
    np.save(OUT / "x.npy", np.concatenate([p[0] for p in parts]))
    np.save(OUT / "y.npy", np.concatenate([p[1] for p in parts]))
    np.save(OUT / "kind.npy", np.array([names.index(k) for k in kinds], dtype=np.int8))
    np.save(OUT / "end.npy", np.concatenate([p[3] for p in parts]))
    np.save(OUT / "src.npy", np.array([addresses[a] for a in who], dtype=np.int32))
    (OUT / "kinds.json").write_text(json.dumps(names, indent=1), encoding="utf-8")
    y = np.load(OUT / "y.npy")
    print(f"{len(y):,} connections, {int(y.sum()):,} attacks, {len(names)} labels, {len(addresses)} senders → {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
