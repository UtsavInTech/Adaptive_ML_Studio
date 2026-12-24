"""A small neural network that keeps learning, on an ordinary processor, and only when it matters.

The comparison with bigger models (research_testbed/reports/deep) found that a network which keeps
learning makes fewer mistakes than our tree, and that our rule makes it a third cheaper. This is that
network for the live detector, written with NumPy so that it needs neither PyTorch nor a graphics card.

**The network.** The 86 numbers of a connection go in; two layers of 256 and 128 units follow; one number
comes out, above zero for "attack". That is about 55,000 weights, or 220 KB.

**Measured against what is usual here.** Every number is first compared with the learning time: how far is it
from the average, in units of its usual spread? Thirty connections in ten seconds mean nothing by themselves;
where visitors make five, they stand out. This halved the mistakes, on the recorded days as well as live.

**Learning.** It learns in blocks of `BLOCK` connections whose right answer is known, one step per block. A
step looks at the block and at `OLD` earlier connections, so that it does not forget: a network that saw only
the newest traffic would soon call everything an attack, or nothing. The earlier ones come from a memory of
`KEPT` connections, half of it the latest, half a fair sample of everything before. Attacks and normal
connections are drawn in equal numbers, however rare one of them is at the moment.

**Only when it matters** (our rule). After a mistake it learns from every block. Once it has been right
`CALM` times as often in a row as it needed to learn what is normal, 1 block in `REST` is enough: after 500
connections on the Live page, 2,000 on the recorded days. This is the idea of our effort controller, for a
learner that works in blocks. Two is the shortest calm time that made no more mistakes on Tuesday and
Wednesday than learning from every block. (The first version calmed down after 128 connections, but took every
change between normal and attack for a sign that something happens. On those days it learned more, and worse.)

**A lesson.** When a person answers a question, waiting for the next block would be too slow. It learns the
group at once, half of every step from the group and half from what it knew before, until it has it right.
Then it stays alert, as after a mistake.
"""
from __future__ import annotations

import numpy as np

WIDTHS = (256, 128)
BLOCK, OLD, KEPT = 32, 96, 5_000
CALM, REST = 2, 20
RATE = 1e-3               # the size of a learning step (chosen on Tuesday and Wednesday, reports/deep/chosen.json)
FIRST_STEPS = 40          # steps on the learning connections, before anything is judged
LESSON_STEPS, LESSON_SIDE = 200, 64  # at most this many steps per lesson, with this many connections of each side
LESSON_RIGHT, MARGIN = 0.98, 1.0  # a lesson ends when this share is right, and clearly so
LEAK = 0.01               # what a silent unit still passes on, so that it can learn to speak again
LEAST_SPREAD, WIDEST = 0.1, 6.0  # on the log scale: numbers that never varied count as varying a little
LOW, FULL = "cheap", "rich"  # the effort controller's names for its lowest and highest level


class Network:
    """The weights, what they say, and one learning step (Adam, as in the comparison)."""

    def __init__(self, inputs: int, rng: np.random.Generator):
        sizes = [inputs, *WIDTHS, 1]
        spread = [1 / np.sqrt(n) for n in sizes[:-1]]
        self.w = [rng.uniform(-s, s, (n, m)).astype(np.float32) for s, n, m in zip(spread, sizes, sizes[1:])]
        self.b = [rng.uniform(-s, s, m).astype(np.float32) for s, m in zip(spread, sizes[1:])]
        self._mean = [np.zeros_like(p) for p in (*self.w, *self.b)]
        self._square = [np.zeros_like(p) for p in (*self.w, *self.b)]
        self.steps = 0

    def score(self, x: np.ndarray) -> np.ndarray:
        """Above zero for "attack". `x`: one connection, or one per row."""
        for w, b in zip(self.w[:-1], self.b[:-1]):
            x = x @ w + b
            x = np.maximum(x, LEAK * x)
        return (x @ self.w[-1] + self.b[-1])[..., 0]

    def gradients(self, x: np.ndarray, attack: np.ndarray) -> list[np.ndarray]:
        """How the mean loss (cross-entropy) changes with every weight: first all `w`, then all `b`."""
        layers = [x]
        for w, b in zip(self.w[:-1], self.b[:-1]):
            h = layers[-1] @ w + b
            layers.append(np.maximum(h, LEAK * h))
        out = (layers[-1] @ self.w[-1] + self.b[-1])[:, 0]
        sure = 1 / (1 + np.exp(-np.clip(out, -50, 50)))
        back = ((sure - attack) / len(x)).astype(np.float32)[:, None]
        gw, gb = [], []
        for k in reversed(range(len(self.w))):
            gw.append(layers[k].T @ back)
            gb.append(back.sum(axis=0))
            if k:
                back = (back @ self.w[k].T) * np.where(layers[k] > 0, np.float32(1), np.float32(LEAK))
        return [*reversed(gw), *reversed(gb)]

    def step(self, x: np.ndarray, attack: np.ndarray) -> None:
        self.steps += 1
        fast, slow = 1 - 0.9 ** self.steps, 1 - 0.999 ** self.steps
        for p, g, m, s in zip((*self.w, *self.b), self.gradients(x, attack), self._mean, self._square):
            m += 0.1 * (g - m)
            s += 0.001 * (g * g - s)
            p -= (RATE / fast) * m / (np.sqrt(s / slow) + 1e-8)


class Memory:
    """`KEPT` connections with their answers: the latest half, and a fair sample of all of them."""

    def __init__(self, inputs: int, rng: np.random.Generator):
        half = KEPT // 2
        self._x = np.empty((2 * half, inputs), dtype=np.float32)
        self._attack = np.zeros(2 * half, dtype=bool)
        self._half, self._rng, self.seen = half, rng, 0

    def add(self, x: np.ndarray, attack: bool) -> None:
        self.seen += 1
        k = (self.seen - 1) % self._half
        self._x[k], self._attack[k] = x, attack
        # Every connection ever seen has the same chance of being in the sample.
        k = self.seen - 1 if self.seen <= self._half else int(self._rng.integers(self.seen))
        if k < self._half:
            self._x[self._half + k], self._attack[self._half + k] = x, attack

    def draw(self, n: int, attack: bool) -> tuple[np.ndarray, np.ndarray]:
        """`n` connections with that answer, or none if there are none yet."""
        size = min(self.seen, self._half)
        rows = np.flatnonzero(np.concatenate([self._attack[:size], self._attack[self._half:self._half + size]]) == attack)
        if len(rows):
            rows = rows[self._rng.integers(len(rows), size=n)]
            rows[rows >= size] += self._half - size
        return self._x[rows], self._attack[rows]

    def draw_both(self, n: int) -> tuple[np.ndarray, np.ndarray]:
        """`n` connections, attacks and normal ones in equal numbers."""
        (a, ya), (b, yb) = self.draw(n // 2, True), self.draw(n // 2, False)
        return np.concatenate([a, b]), np.concatenate([ya, yb])


class NetworkLearner:
    """The live detector's model: judges a connection, and learns those whose answer is known. Connections come
    as their numbers on the log scale, where 10 against 20 counts like 1,000 against 2,000."""

    def __init__(self, inputs: int, first: int, seed: int):
        rng = np.random.default_rng(seed)
        self.net, self.memory, self._rng = Network(inputs, rng), Memory(inputs, rng), rng
        self.first = first       # this many connections are learned before anything is judged
        self.learned = 0
        self.right = 0           # connections in a row that it judged right
        self._average, self._spread = np.zeros(inputs, dtype=np.float32), np.ones(inputs, dtype=np.float32)
        self._first: list[np.ndarray] = []
        self._block: list[tuple[np.ndarray, bool]] = []
        self._blocks = 0

    @staticmethod
    def keep(x: dict, log: np.ndarray) -> np.ndarray:
        """The form in which this model wants a connection."""
        return log.astype(np.float32)

    @property
    def level(self) -> str:
        return FULL if self.right < CALM * self.first else LOW

    def _against_usual(self, x: np.ndarray) -> np.ndarray:
        return np.clip((x - self._average) / self._spread, -WIDEST, WIDEST)

    def says_attack(self, x: np.ndarray) -> bool:
        return bool(self.net.score(self._against_usual(x)) > 0)

    def learn(self, x: np.ndarray, attack: bool) -> bool:
        """Learn a connection whose answer is known. Returns what the network said about it just before."""
        said = self.says_attack(x)
        self.learned += 1
        self.memory.add(x, attack)
        if self.learned <= self.first:
            self._first.append(x)
            if self.learned == self.first:
                self._end_of_learning_time()
            return said
        self.right = self.right + 1 if said == attack else 0
        self._block.append((x, attack))
        if len(self._block) == BLOCK:
            self._end_of_block()
        return said

    def _end_of_learning_time(self) -> None:
        first = np.stack(self._first)
        self._average, self._spread = first.mean(axis=0), np.maximum(first.std(axis=0), LEAST_SPREAD)
        self._first.clear()
        for _ in range(FIRST_STEPS):
            self._step(*self.memory.draw_both(BLOCK + OLD))

    def _end_of_block(self) -> None:
        self._blocks += 1
        if self.level == FULL or self._blocks % REST == 0:
            x, attack = self.memory.draw_both(OLD)
            self._step(np.concatenate([[r for r, _ in self._block], x]), np.concatenate([[a for _, a in self._block], attack]))
        self._block.clear()

    def _step(self, x: np.ndarray, attack: np.ndarray) -> None:
        self.net.step(self._against_usual(x), attack)

    def lesson(self, rows, attack: bool) -> int:
        """A person's answer about a group. Returns the number of steps it took."""
        for x in rows:
            self.memory.add(x, attack)
        self.learned += len(rows)
        self.right = 0
        group = np.stack(rows)
        for step in range(LESSON_STEPS):
            x, a = self.memory.draw(LESSON_SIDE, not attack)
            batch = self._against_usual(np.concatenate([group[self._rng.integers(len(group), size=LESSON_SIDE)], x]))
            truth = np.concatenate([np.full(LESSON_SIDE, attack), a])
            if step > 5 and (np.where(truth, 1, -1) * self.net.score(batch) > MARGIN).mean() >= LESSON_RIGHT:
                return step
            self.net.step(batch, truth)
        return LESSON_STEPS
