"""The live detector's network: right mathematics, and learning only when it matters."""
import numpy as np
import pytest

from adaptiveml.watch import network as n
from adaptiveml.watch.network import FULL, LOW, Memory, Network, NetworkLearner

INPUTS = 12


def ordinary(rng, k=1):
    """Connections on the log scale: a few numbers that vary, the others always the same."""
    x = np.zeros((k, INPUTS), dtype=np.float32)
    x[:, :4] = 5 + rng.normal(0, 0.3, (k, 4))
    return x


def attack(rng, k=1):
    x = ordinary(rng, k)
    x[:, 6] = 3 + rng.normal(0, 0.1, k)  # something that is never seen in ordinary traffic
    return x


def ready(seed=1, first=200):
    rng, m = np.random.default_rng(seed), NetworkLearner(INPUTS, first, seed)
    for x in ordinary(rng, first):
        assert m.learn(x, False) in (True, False)
    return rng, m


def test_the_gradients_are_right():
    """Against the slow way: move one weight a little and see how the loss changes."""
    rng = np.random.default_rng(0)
    net = Network(INPUTS, rng)
    net.w, net.b = [w.astype(np.float64) for w in net.w], [b.astype(np.float64) for b in net.b]
    x, y = rng.normal(size=(20, INPUTS)), rng.random(20) < 0.4

    def loss():
        s = net.score(x)
        return np.mean(np.logaddexp(0, s) - y * s)

    grads = net.gradients(x, y)
    for p, g in zip((*net.w, *net.b), grads):
        for _ in range(6):
            at = tuple(int(rng.integers(k)) for k in p.shape)
            kept = p[at]
            p[at] = kept + 1e-5
            up = loss()
            p[at] = kept - 1e-5
            down = loss()
            p[at] = kept
            assert g[at] == pytest.approx((up - down) / 2e-5, abs=1e-6)


def test_huge_scores_do_not_break_a_step():
    rng = np.random.default_rng(0)
    net = Network(INPUTS, rng)
    net.w[-1] *= 1e4
    with np.errstate(all="raise"):
        net.step(rng.normal(size=(32, INPUTS)).astype(np.float32), np.ones(32, dtype=bool))
    assert all(np.isfinite(w).all() for w in net.w)


def test_the_memory_keeps_the_latest_and_a_fair_sample(monkeypatch):
    monkeypatch.setattr(n, "KEPT", 400)
    rng = np.random.default_rng(3)
    m = Memory(1, rng)
    for k in range(4_000):
        m.add(np.array([k], dtype=np.float32), k % 10 == 0)
    assert sorted(m._x[:200, 0]) == list(range(3_800, 4_000))
    sample = m._x[200:, 0]
    assert 1_600 < sample.mean() < 2_400 and sample.min() < 200  # old ones are still there
    x, y = m.draw_both(100)
    assert y.sum() == 50 and (x[y, 0] % 10 == 0).all()  # as many attacks as normal ones, though only one in ten is
    assert len(Memory(1, rng).draw(5, True)[0]) == 0


def test_it_learns_a_group_from_one_answer_and_keeps_what_it_knew():
    rng, m = ready()
    assert not any(m.says_attack(x) for x in ordinary(rng, 100))
    steps = m.lesson(list(attack(rng, 15)), True)
    assert steps < n.LESSON_STEPS
    assert np.mean([m.says_attack(x) for x in attack(rng, 200)]) > 0.98
    assert np.mean([m.says_attack(x) for x in ordinary(rng, 200)]) < 0.02


def test_a_long_attack_does_not_make_it_forget_normal_traffic():
    rng, m = ready()
    m.lesson(list(attack(rng, 15)), True)
    for x in attack(rng, 3_000):
        m.learn(x, True)
    assert np.mean([m.says_attack(x) for x in ordinary(rng, 300)]) < 0.02


def test_it_works_hard_only_after_a_mistake():
    rng, m = ready()

    def steps(rows, answer):
        before = m.net.steps
        for x in rows:
            m.learn(x, answer)
        return m.net.steps - before

    assert steps(ordinary(rng, 384), False) == 12 and m.level == FULL  # 12 blocks, all learned
    steps(ordinary(rng, 32), False)
    assert m.right >= n.CALM * m.first == 400 and m.level == LOW
    assert steps(ordinary(rng, 32 * 100), False) == 5  # 1 block in 20

    m.lesson(list(attack(rng, 15)), True)  # a person's answer wakes it up
    assert m.level == FULL and steps(attack(rng, 320), True) == 10
    for _ in range(40):  # attacks and visits alternate, and it gets them right: nothing to learn
        steps(attack(rng, 20), True)
        steps(ordinary(rng, 12), False)
    assert m.level == LOW

    odd = attack(rng, 1)
    m.learn(odd[0], not m.says_attack(odd[0]))  # one mistake is enough
    assert m.level == FULL and m.right == 0


def test_the_same_traffic_gives_the_same_network():
    a, b = ready(5)[1], ready(5)[1]
    assert all(np.array_equal(x, y) for x, y in zip(a.net.w, b.net.w))
