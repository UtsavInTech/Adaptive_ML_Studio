"""The live page's "Learn once" detector: a deep network that studied the whole 2017 week on a graphics
card and was then frozen (research_testbed/deep/learned_once.py). Run here with NumPy alone."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from adaptiveml.review import Reviewer
from adaptiveml.watch import connections, senders

WEIGHTS = Path(__file__).with_name("learned_once.npz")
FEATURES = (*connections.FEATURES, *senders.FEATURES)


class LearnedOnce:
    def __init__(self, path: Path = WEIGHTS):
        with np.load(path) as f:
            self.facts = json.loads(str(f["facts"]))
            self._mean, self._spread = f["mean"], f["spread"]
            self._layers = [(f[f"w{k}"], f[f"b{k}"]) for k in range(sum(name.startswith("w") for name in f.files))]

    def says_attack(self, x: dict) -> bool:
        """`x`: the 83 numbers of a connection and its sender's three."""
        h = Reviewer.squash(np.fromiter((x[f] for f in FEATURES), dtype=np.float64, count=len(FEATURES)))
        h = np.clip((h - self._mean) / self._spread, -5, 5)
        *hidden, (w, b) = self._layers
        for u, c in hidden:
            h = np.maximum(u @ h + c, 0)
        return bool((w @ h + b)[0] > 0)
