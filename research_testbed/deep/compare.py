"""Would a bigger model do better? Deep learning and a random forest on the recorded week.

    research_testbed/deep/.venv/Scripts/python.exe research_testbed/deep/compare.py tune       (Tuesday, Wednesday)
    research_testbed/deep/.venv/Scripts/python.exe research_testbed/deep/compare.py heldout    (Thursday, Friday)
    research_testbed/deep/.venv/Scripts/python.exe research_testbed/deep/compare.py cost       (time on one processor core)

Needs an NVIDIA card and prepare.py's fast copy of the dataset. Two questions, two groups of models:

Trained once, on every connection of all earlier days with its right answer, then frozen:
    forest      a random forest of 100 trees (scikit-learn): the usual strong choice for tables of numbers
    network     a deep network that judges each connection by itself
    memory      a recurrent network (GRU) that also remembers the connections before it, so it can see bursts
    normal-only an autoencoder that studies only normal traffic and flags what it cannot reproduce

Kept learning: the same deep network, trained in the same way, then updated all through the day. After every
`BLOCK` connections it gets their right answers and takes a step, mixing in older connections so that it
does not forget. Ours gets each answer one connection later, so this one is up to `BLOCK` connections behind.
    keeps learning          may draw on every connection it has ever seen, which means keeping them all
    keeps learning (small)  one step per block, and room for `KEPT` connections: what a small device could hold
    learns when it matters  the small one with our controller's idea: it takes the step only if one of the last `calm`
                            blocks held a mistake or a change between normal and attack, and otherwise on 1 block in 20

    …, new each day         the last two again, but knowing nothing in the morning: like our own detectors in the main
                            results, they start from the first `FIRST` connections of the day, not from the earlier days

Settings are chosen on Wednesday (and Tuesday for the network that keeps learning; Monday, the only day before
it, has no attack to learn from), written to reports/deep/chosen.json and then used once on Thursday and Friday.
Inputs are the 83 numbers our detectors use: on a log scale, centred with the earlier days' statistics.
"""
from __future__ import annotations

import csv
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn.functional import binary_cross_entropy_with_logits as bce

ROOT = Path(__file__).resolve().parents[2]
FAST = ROOT / "data" / "cicids2017" / "prepared" / "fast"
OUT = ROOT / "research_testbed" / "reports" / "deep"
STARTS = {"monday": 0, "tuesday": 371_624, "wednesday": 693_702, "thursday": 1_190_343, "friday": 1_552_419}
ENDS = dict(zip(STARTS, [*list(STARTS.values())[1:], 2_099_976]))
BLOCK, KEPT, SEEDS = 32, 5_000, (11, 12, 13)
FIRST = 1_000  # connections our own detectors learn from before the day's score starts
GPU = "cuda"


# ---------------------------------------------------------------- data
class Week:
    def __init__(self):
        x = np.nan_to_num(np.load(FAST / "x.npy"), nan=0.0, posinf=0.0, neginf=0.0)
        self.z = torch.from_numpy(np.sign(x) * np.log1p(np.abs(x))).to(GPU)
        self.y = np.load(FAST / "y.npy")
        self.t = torch.from_numpy(self.y.astype(np.float32)).to(GPU)
        self.kind, self.names = np.load(FAST / "kind.npy"), json.loads((FAST / "kinds.json").read_text(encoding="utf-8"))

    def day(self, name: str):
        """All rows scaled by the days before `name`; the number of rows before it; the end of the day."""
        first, end = STARTS[name], ENDS[name]
        before = self.z[:first]
        mean, spread = before.mean(0), before.std(0)
        spread[spread == 0] = 1
        return ((self.z[:end] - mean) / spread).clamp_(-5, 5), first, end


def score(said: np.ndarray, truth: np.ndarray) -> dict:
    caught, missed = int((said & truth).sum()), int((~said & truth).sum())
    false = int((said & ~truth).sum())
    return {"attacks": caught + missed, "caught": caught, "caught_share": caught / max(1, caught + missed), "false_alarms": false,
            "false_share": false / max(1, int((~truth).sum())), "mistakes": missed + false}


# ---------------------------------------------------------------- models that are trained once
def network(widths, dropout: float, inputs: int = 83) -> nn.Sequential:
    layers, w = [], inputs
    for v in widths:
        layers += [nn.Linear(w, v), nn.ReLU(), nn.Dropout(dropout)]
        w = v
    return nn.Sequential(*layers, nn.Linear(w, 1)).to(GPU)


def fit(net, x, t, *, epochs: int, lr: float, weight_decay: float, batch: int = 4096):
    steps = epochs * -(-len(x) // batch)
    optimiser = torch.optim.AdamW(net.parameters(), lr, weight_decay=weight_decay)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, steps)
    net.train()
    for _ in range(epochs):
        for rows in torch.randperm(len(x), device=GPU).split(batch):
            loss = bce(net(x[rows])[:, 0], t[rows])
            optimiser.zero_grad(set_to_none=True)
            loss.backward()
            optimiser.step()
            schedule.step()
    return net.eval()


@torch.no_grad()
def says(net, x) -> np.ndarray:
    return torch.cat([net(part)[:, 0] > 0 for part in x.split(200_000)]).cpu().numpy()


class Remembering(nn.Module):
    """Reads the connections in order and carries a memory from one to the next. It never sees an answer."""

    def __init__(self, width: int, dropout: float):
        super().__init__()
        self.first = nn.Sequential(nn.Linear(83, width), nn.ReLU(), nn.Dropout(dropout))
        self.memory = nn.GRU(width, width, batch_first=True)
        self.last = nn.Linear(2 * width, 1)

    def forward(self, x, state=None):
        h = self.first(x)
        m, state = self.memory(h, state)
        return self.last(torch.cat([h, m], -1))[..., 0], state


def fit_memory(x, t, *, width: int, dropout: float, epochs: int, lr: float, length: int = 256, batch: int = 32):
    net = Remembering(width, dropout).to(GPU)
    optimiser = torch.optim.AdamW(net.parameters(), lr, weight_decay=1e-4)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, epochs * (len(x) // (length * batch) + 1))
    for _ in range(epochs):
        shift = int(torch.randint(length, (1,)))
        starts = torch.arange(shift, len(x) - length, length, device=GPU)
        for some in starts[torch.randperm(len(starts), device=GPU)].split(batch):
            rows = some[:, None] + torch.arange(length, device=GPU)
            loss = bce(net(x[rows])[0], t[rows])
            optimiser.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimiser.step()
            schedule.step()
    return net.eval()


@torch.no_grad()
def memory_says(net, x) -> np.ndarray:
    out, state = [], None
    for part in x.split(20_000):
        logit, state = net(part[None], state)
        out.append(logit[0] > 0)
    return torch.cat(out).cpu().numpy()


def fit_normal_only(x, *, narrow: int, epochs: int, lr: float, share: float):
    """An autoencoder of normal traffic, and the error that all but `share` of it stays under."""
    net = nn.Sequential(nn.Linear(83, 64), nn.ReLU(), nn.Linear(64, narrow), nn.ReLU(), nn.Linear(narrow, 64), nn.ReLU(), nn.Linear(64, 83)).to(GPU)
    optimiser = torch.optim.AdamW(net.parameters(), lr)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, epochs * -(-len(x) // 4096))
    for _ in range(epochs):
        for rows in torch.randperm(len(x), device=GPU).split(4096):
            loss = ((net(x[rows]) - x[rows]) ** 2).mean()
            optimiser.zero_grad(set_to_none=True)
            loss.backward()
            optimiser.step()
            schedule.step()
    net.eval()
    return net, float(np.quantile(odd(net, x), 1 - share))


@torch.no_grad()
def odd(net, x) -> np.ndarray:
    return torch.cat([((net(p) - p) ** 2).mean(1) for p in x.split(200_000)]).cpu().numpy()


# ---------------------------------------------------------------- the network that keeps learning
TRAINED = [0, 0]  # blocks learned from, and all blocks, in the last call of keep_learning


def keep_learning(net, x, t, first: int, end: int, *, lr: float, steps: int, old: int, kept: int | None = None, recent: int = 20_000,
                  calm: int | None = None) -> np.ndarray:
    """Judge a block, get its answers, take `steps` steps on it with `old` earlier connections mixed in: half of
    them recent, half from all of the past. With `kept`, the past is a fair sample of that many connections."""
    optimiser = torch.optim.AdamW(net.parameters(), lr, weight_decay=0.0)
    where = x.device
    if kept is not None:
        recent, sample = kept // 2, torch.randint(0, first, (kept - kept // 2,), device=where)
    said, quiet, previous = [], 0, None
    TRAINED[:] = [0, 0]
    for a in range(first, end, BLOCK):
        b = min(a + BLOCK, end)
        with torch.no_grad():
            said.append(net(x[a:b])[:, 0] > 0)
        if kept is not None:  # every connection ever seen has the same chance of being in the sample
            enters = torch.rand(b - a, device=where) < len(sample) / torch.arange(a + 1, b + 1, device=where)
            new = torch.arange(a, b, device=where)[enters]
            sample[torch.randint(0, len(sample), (len(new),), device=where)] = new
        TRAINED[1] += 1
        if calm is not None:
            truth = t[a:b]
            low, high, wrong = torch.stack([truth.min(), truth.max(), ((said[-1] > 0) != (truth > 0)).any().float()]).tolist()
            changed = low != high or (previous is not None and low != previous)
            previous, quiet = float(truth[-1]) if low != high else low, 0 if wrong or changed else quiet + 1
            if quiet >= calm and TRAINED[1] % 20:
                continue
        TRAINED[0] += 1
        for _ in range(steps):
            half = old // 2
            past = torch.randint(0, b, (old - half,), device=where) if kept is None else sample[torch.randint(0, len(sample), (old - half,), device=where)]
            rows = torch.cat([torch.arange(a, b, device=where), torch.randint(max(0, b - recent), b, (half,), device=where), past])
            loss = bce(net(x[rows])[:, 0], t[rows])
            optimiser.zero_grad(set_to_none=True)
            loss.backward()
            optimiser.step()
    return torch.cat(said).cpu().numpy()


# ---------------------------------------------------------------- choosing the settings
GRIDS = {
    "network": [dict(widths=w, dropout=d, epochs=e, lr=r, weight_decay=1e-4) for w, d, e, r in
                itertools.product(((256, 128), (512, 256, 128)), (0.1, 0.3), (2, 8), (1e-3, 3e-4))],
    "memory": [dict(width=w, dropout=0.1, epochs=e, lr=r) for w, e, r in itertools.product((64, 128), (4, 12), (1e-3, 3e-4))],
    "normal-only": [dict(narrow=n, epochs=6, lr=1e-3, share=s) for n, s in itertools.product((8, 24), (0.0005, 0.002, 0.01))],
    "keeps learning": [dict(lr=r, steps=s, old=o) for r, s, o in itertools.product((1e-3, 3e-4), (1, 3), (96, 224))],
    "keeps learning (small)": [dict(lr=r, steps=1, old=o, kept=KEPT) for r, o in itertools.product((3e-3, 1e-3, 3e-4), (32, 96))],
    "learns when it matters": [dict(calm=c) for c in (1, 4, 16)],
    "keeps learning (small) new each day": [dict(lr=r, steps=1, old=96, kept=KEPT) for r in (1e-2, 3e-3, 1e-3)],
    "learns when it matters new each day": [dict(calm=c) for c in (1, 4, 16)],
}
ONLINE = tuple(m for m in GRIDS if m.startswith(("keeps", "learns")))
FRESH = tuple(m for m in GRIDS if m.endswith("new each day"))


def run_once(week: Week, model: str, setting: dict, day: str, seed: int, cache: dict) -> tuple[np.ndarray, float]:
    """Train on all days before `day`, judge the day. Returns what it said and the seconds of training."""
    if cache.get("day") != day:
        cache.clear()
        cache["day"], cache["data"] = day, week.day(day)
    x, first, end = cache["data"]
    torch.manual_seed(seed)
    start = time.perf_counter()
    if model == "network":
        net = fit(network(setting["widths"], setting["dropout"]), x[:first], week.t[:first], epochs=setting["epochs"], lr=setting["lr"], weight_decay=setting["weight_decay"])
        seconds = time.perf_counter() - start
        return says(net, x[first:end]), seconds
    if model == "memory":
        net = fit_memory(x[:first], week.t[:first], **setting)
        seconds = time.perf_counter() - start
        return memory_says(net, x[max(0, first - 2_000):end])[-(end - first):], seconds
    if model == "normal-only":
        net, limit = fit_normal_only(x[:first][week.t[:first] == 0], **setting)
        seconds = time.perf_counter() - start
        return odd(net, x[first:end]) > limit, seconds
    if model in FRESH:
        # Scaled without knowing the data: on the log scale the numbers lie between 0 and about 20.
        z, base = week.z[first:end] / 10, setting["start"]
        net = fit(network(base["widths"], base["dropout"]), z[:FIRST], week.t[first:first + FIRST], epochs=20, lr=1e-3, weight_decay=1e-4, batch=128)
        said = keep_learning(net, z, week.t[first:end], FIRST, end - first, **{k: v for k, v in setting.items() if k != "start"})
        return np.concatenate([np.zeros(FIRST, dtype=bool), said]), 0.0  # no attack in the first connections of these days
    if model in ONLINE:
        base = setting["start"]
        net = fit(network(base["widths"], base["dropout"]), x[:first], week.t[:first], epochs=base["epochs"], lr=base["lr"], weight_decay=base["weight_decay"])
        seconds = time.perf_counter() - start
        return keep_learning(net, x, week.t, first, end, **{k: v for k, v in setting.items() if k != "start"}), seconds
    raise ValueError(model)


def tune(week: Week) -> None:
    done = json.loads((OUT / "chosen.json").read_text(encoding="utf-8"))["settings"] if (OUT / "chosen.json").exists() else {}
    rows = read(OUT / "tables" / "tuning.csv")
    chosen, cache = done, {}  # a model that has been tuned is not tuned again
    for model in (m for m in GRIDS if m not in done):
        grid, days = GRIDS[model], ("tuesday", "wednesday") if model in ONLINE else ("wednesday",)
        if model in ONLINE:
            always = "keeps learning (small)" + (" new each day" if model in FRESH else "")
            grid = [(chosen[always] if "calm" in g else {}) | g | {"start": chosen["network"]} for g in grid]
        total = [0] * len(grid)
        for day in days:
            for k, setting in enumerate(grid):
                said, seconds = run_once(week, model, setting, day, 11, cache)
                s = score(said, week.y[STARTS[day]:ENDS[day]])
                total[k] += s["mistakes"]
                rows.append({"model": model, "day": day, "setting": json.dumps({a: b for a, b in setting.items() if a != "start"}), **s, "training_s": round(seconds, 1),
                             "blocks_learned": round(TRAINED[0] / TRAINED[1], 4) if model in ONLINE else ""})
        best = int(np.argmin(total))
        chosen[model] = grid[best]
        print(f"{model:15s} best of {len(grid)}: {total[best]:,} mistakes on {' + '.join(days)} (worst {max(total):,})  {json.dumps(grid[best])}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "tables" / "tuning.csv", rows)
    (OUT / "chosen.json").write_text(json.dumps({"chosen_on": {"tuesday": "keeps learning only", "wednesday": "all"}, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                 "settings": chosen}, indent=1) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- the held-out days
def forest(week: Week, day: str, seed: int) -> tuple[np.ndarray, float]:
    from sklearn.ensemble import RandomForestClassifier

    first, end = STARTS[day], ENDS[day]
    x = week.z[:end].cpu().numpy()
    start = time.perf_counter()
    trees = RandomForestClassifier(100, n_jobs=8, random_state=seed, max_samples=0.3).fit(x[:first], week.y[:first])
    seconds = time.perf_counter() - start
    return trees.predict(x[first:end]).astype(bool), seconds


def heldout(week: Week) -> None:
    """All models, or the ones named on the command line; the others' saved rows are kept."""
    chosen = json.loads((OUT / "chosen.json").read_text(encoding="utf-8"))["settings"]
    wanted = sys.argv[2:] or ["forest", *GRIDS]
    keep = lambda name: [r for r in read(OUT / "tables" / name) if r["model"] not in wanted]  # noqa: E731
    rows, kinds, cache = keep("heldout.csv"), keep("heldout_by_attack.csv"), {}
    for day in ("thursday", "friday"):
        first, end = STARTS[day], ENDS[day]
        truth, kind = week.y[first:end], week.kind[first:end]
        for model in wanted:
            for seed in SEEDS:
                said, seconds = forest(week, day, seed) if model == "forest" else run_once(week, model, chosen[model], day, seed, cache)
                s = score(said, truth)
                rows.append({"model": model, "day": day, "seed": seed, **s, "training_s": round(seconds, 1),
                             "blocks_learned": round(TRAINED[0] / TRAINED[1], 4) if model in ONLINE else ""})
                for k in np.unique(kind[truth]):
                    m = truth & (kind == k)
                    kinds.append({"model": model, "day": day, "seed": seed, "attack": week.names[k], "connections": int(m.sum()), "caught": int(said[m].sum())})
            mine = rows[-len(SEEDS):]
            print(f"{day:9s} {model:22s} caught " + " / ".join(f"{r['caught_share']:.1%}" for r in mine) + "   false alarms " + " / ".join(f"{r['false_share']:.2%}" for r in mine)
                  + "   mistakes " + " / ".join(f"{r['mistakes']:,}" for r in mine) + f"   training {mine[0]['training_s']} s", flush=True)
    write(OUT / "tables" / "heldout.csv", rows)
    write(OUT / "tables" / "heldout_by_attack.csv", kinds)


# ---------------------------------------------------------------- what it costs without a graphics card
def cost(week: Week, blocks: int = 1_500, repeats: int = 3) -> None:
    """Time per connection on one core of this computer's processor, as our own detectors are timed: each
    connection is judged by itself when it arrives, and the learning is shared by the block it belongs to."""
    sys.path.insert(0, str(ROOT / "backend" / "adaptiveml" / "engine"))
    from steady import keep_full_speed  # this file on its own needs nothing else of the app

    keep_full_speed()
    torch.set_num_threads(1)
    chosen = json.loads((OUT / "chosen.json").read_text(encoding="utf-8"))["settings"]
    x, first, _ = week.day("thursday")
    x, t = x[: first + 200_000].cpu(), week.t[: first + 200_000].cpu()
    rows = []
    for model in (m for m in ONLINE if m not in FRESH):  # those do the same work
        s = {k: v for k, v in chosen[model].items() if k != "start"}
        base = chosen[model]["start"]
        net = network(base["widths"], base["dropout"]).cpu().eval()
        size = sum(p.numel() for p in net.parameters())
        batch = BLOCK + s["old"]
        layers = [m for m in net if isinstance(m, nn.Linear)]
        products = sum(m.weight.numel() for m in layers)  # one connection through the network, once
        for turn in range(repeats):
            one = []
            with torch.no_grad():
                for k in range(3_000):
                    begin = time.perf_counter_ns()
                    bool(net(x[k:k + 1])[0, 0] > 0)
                    one.append(time.perf_counter_ns() - begin)
            begin = time.perf_counter_ns()
            keep_learning(net, x, t, first, first + blocks * BLOCK, **s)
            learning = (time.perf_counter_ns() - begin) / (blocks * BLOCK)
            rows.append({"model": model, "repeat": turn + 1, "judge_us": float(np.mean(one)) / 1e3, "learn_us": learning / 1e3, "total_us": (float(np.mean(one)) + learning) / 1e3,
                         "numbers_in_model": size, "connections_kept": s.get("kept") or STARTS["friday"], "kept_mb": round((s.get("kept") or STARTS["friday"]) * 84 * 4 / 1e6, 1),
                         # judging once, and `steps` passes forward and back (about three times a judgement) over the batch
                         "blocks_learned": round(TRAINED[0] / TRAINED[1], 4),
                         "multiplications": round(products * (1 + 3 * s["steps"] * batch / BLOCK * TRAINED[0] / TRAINED[1]))})
            print(rows[-1], flush=True)
    write(OUT / "tables" / "cost.csv", rows)


def read(path: Path) -> list[dict]:
    return list(csv.DictReader(path.read_text(encoding="utf-8").splitlines())) if path.exists() else []


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, max(rows, key=len), lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()} for r in rows])


if __name__ == "__main__":
    step = {"tune": tune, "heldout": heldout, "cost": cost}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if step is None:
        sys.exit(__doc__)
    if not FAST.exists():
        sys.exit("Run research_testbed/deep/prepare.py first.")
    step(Week())
