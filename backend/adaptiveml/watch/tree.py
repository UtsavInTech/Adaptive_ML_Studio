"""The tree of the main results as the live detector's model: the first version of the live detector, kept
so that the network (network.py) can be compared with it on the same traffic.

It is the same Hoeffding tree, drift detection and effort controller, with the small device's limits. A
tree has no memory of single connections, so a person's answer, which teaches many of one sort at once,
would make it forget the others. Between them it practises kept connections of the other sort, one for one.
"""
from __future__ import annotations

from collections import deque

import numpy as np

from adaptiveml.config import EvaluationConfig, FeatureSelectionConfig, PipelineConfig, TrialConfig, derive_seed
from adaptiveml.config.profiles import SMALL_SIM, apply_profile, per_sample_budget_ns
from adaptiveml.effort_controller import EffortController
from adaptiveml.pipeline import MethodPipeline, method_spec

KEEP = 400  # connections of each sort kept to practise with


class TreeLearner:
    def __init__(self, features: tuple[str, ...], first: int, seed: int):
        # All inputs stay in use: in the learning rows there is only normal traffic, so nothing says yet
        # which inputs tell an attack apart.
        cfg = TrialConfig(methods=("effort",), profile=SMALL_SIM, evaluation=EvaluationConfig(warmup=first),
                          pipeline=PipelineConfig(feature_selection=FeatureSelectionConfig(k=len(features))))
        self.pipe = MethodPipeline(method_spec("effort", apply_profile(cfg.pipeline, cfg.profile, cap_model_memory=False)), features,
                                   warmup=first, seed=derive_seed(seed, "live"))
        self.control = EffortController(self.pipe, cfg.controller, cfg.profile.budgets, per_sample_budget_ns(cfg.profile, None))
        self.learned = 0
        self._normal: deque = deque(maxlen=KEEP)
        self._attacks: list[deque] = []  # one per answered attack

    @property
    def level(self) -> str:
        return self.control.levels[self.control.level].name

    @staticmethod
    def keep(x: dict, log: np.ndarray) -> dict:
        return x

    def says_attack(self, x: dict) -> bool:
        active = self.pipe.active
        _, scaled = self.pipe.pre.transform(x, active.features)
        return bool(active.model.predict_one(scaled))

    def learn(self, x: dict, attack: bool) -> bool:
        if not attack:
            self._normal.append(x)
        return self._learn(x, attack)

    def _learn(self, x: dict, attack: bool) -> bool:
        said, _, _ = self.control.process(self.learned, x, attack)
        self.learned += 1
        self.pipe.events.clear()
        return bool(said)

    def lesson(self, rows, attack: bool) -> None:
        other = list(self._normal) if attack else [x for kept in self._attacks for x in kept]
        if attack:
            self._attacks.append(rows)
        for j, x in enumerate(rows):
            self._learn(x, attack)
            if other:
                self._learn(other[-1 - j % len(other)], not attack)
