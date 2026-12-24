"""Train the live page's "Learn once" detector: a deep network that studies the whole 2017 week, then stops.

    research_testbed/deep/.venv/Scripts/python.exe research_testbed/deep/learned_once.py      (needs an NVIDIA card)

It gets everything a detector could wish for: all 2,099,976 recorded connections with their right answers,
the same 86 inputs as the live detector, and a graphics card. Then it is frozen and installed on this
laptop, as a bought detector would be. Writes backend/adaptiveml/watch/learned_once.npz: its weights and
the facts about its training. The app runs it with NumPy, so it needs neither PyTorch nor a graphics card.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[2]
FAST = ROOT / "data" / "cicids2017" / "prepared" / "fast"
OUT = ROOT / "backend" / "adaptiveml" / "watch" / "learned_once.npz"
SEED, EPOCHS, BATCH, WIDTHS = 11, 8, 4096, (256, 128)
sys.path.insert(0, str(ROOT / "backend" / "adaptiveml" / "watch"))
import senders  # noqa: E402  (this file on its own needs nothing else of the app)


def inputs() -> tuple[np.ndarray, np.ndarray]:
    """The 83 numbers and the sender's three, on a log scale."""
    x = np.load(FAST / "x.npy")
    count = senders.Senders(many=30)  # as in backend/adaptiveml/watch/once.py
    port, refused = x[:, 0].astype(int).tolist(), (x[:, 6] == 0).tolist()
    who, end = np.load(FAST / "src.npy").tolist(), np.load(FAST / "end.npy").tolist()
    crowd = np.array([count.add(w, p, r, t) for w, p, r, t in zip(who, port, refused, end)], dtype=np.float32)
    z = np.concatenate([np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0), crowd], axis=1)
    return np.sign(z) * np.log1p(np.abs(z)), np.load(FAST / "y.npy")


def train(z: np.ndarray, y: np.ndarray, seed: int = SEED) -> tuple[nn.Sequential, np.ndarray, np.ndarray, float]:
    mean, spread = z.mean(0), z.std(0)
    spread[spread == 0] = 1
    torch.manual_seed(seed)
    x = torch.from_numpy(np.clip((z - mean) / spread, -5, 5).astype(np.float32)).cuda()
    t = torch.from_numpy(y.astype(np.float32)).cuda()
    layers, width = [], x.shape[1]
    for w in WIDTHS:
        layers += [nn.Linear(width, w), nn.ReLU(), nn.Dropout(0.1)]
        width = w
    net = nn.Sequential(*layers, nn.Linear(width, 1)).cuda()
    steps = EPOCHS * -(-len(x) // BATCH)
    optimiser = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-4)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, steps)
    start = time.perf_counter()
    for _ in range(EPOCHS):
        for rows in torch.randperm(len(x), device="cuda").split(BATCH):
            loss = nn.functional.binary_cross_entropy_with_logits(net(x[rows])[:, 0], t[rows])
            optimiser.zero_grad(set_to_none=True)
            loss.backward()
            optimiser.step()
            schedule.step()
    torch.cuda.synchronize()
    return net.eval(), mean, spread, time.perf_counter() - start


def main() -> None:
    if not FAST.exists():
        sys.exit("Run research_testbed/deep/prepare.py first.")
    z, y = inputs()
    net, mean, spread, seconds = train(z, y)
    weights = {}
    for k, layer in enumerate(m for m in net if isinstance(m, nn.Linear)):
        weights[f"w{k}"], weights[f"b{k}"] = layer.weight.detach().cpu().numpy(), layer.bias.detach().cpu().numpy()
    h = np.clip((z - mean) / spread, -5, 5).astype(np.float32)
    said = np.concatenate([_says(weights, part) for part in np.array_split(h, 40)])
    facts = {"connections": len(y), "attacks": int(y.sum()), "seconds": round(seconds, 1), "card": torch.cuda.get_device_name(0),
             "numbers_learned": int(sum(w.size for w in weights.values())), "seed": SEED,
             "caught_on_2017": round(float((said & y).sum() / y.sum()), 5), "false_alarms_on_2017": round(float((said & ~y).sum() / (~y).sum()), 6)}
    np.savez_compressed(OUT, mean=mean, spread=spread, facts=json.dumps(facts), **weights)
    print(json.dumps(facts, indent=1), f"\n→ {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")


def _says(w: dict, h: np.ndarray) -> np.ndarray:
    for k in range(len(WIDTHS)):
        h = np.maximum(h @ w[f"w{k}"].T + w[f"b{k}"], 0)
    k = len(WIDTHS)
    return (h @ w[f"w{k}"].T + w[f"b{k}"])[:, 0] > 0


if __name__ == "__main__":
    main()
