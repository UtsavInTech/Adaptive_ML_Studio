"""Human confirmations (adaptiveml.review) and label delays in recorded time."""
import numpy as np
import pytest

from adaptiveml.config import PipelineConfig, ReviewConfig, StreamConfig, TrialConfig
from adaptiveml.pipeline import MethodPipeline, method_spec
from adaptiveml.review import ReviewedMethod, Reviewer

F = ("a", "b")
OLD, NEW = np.zeros(2, np.float32), np.full(2, 9.0, np.float32)


def reviewer(delay=100, **kw):
    kw = dict(group_size=3, per_hour=3600, answer_time=5, radius=0.5) | kw
    r = Reviewer(F, ReviewConfig(**kw), label_delay=delay, seed=1)
    r.learn(0, OLD, False)
    return r


def test_asks_once_about_a_new_group_and_serves_the_answer_only_after_it_is_given():
    r = reviewer()
    served = [r.serve(t, NEW, False, True, float(t)) for t in range(12)]
    assert [i for i, _ in r.questions] == [2]  # the third alike row; the rest resemble it
    assert served == [False] * 7 + [True] * 5  # asked at 2, answered at 7


def test_known_traffic_and_single_odd_rows_are_not_asked_about():
    r = reviewer()
    for t in range(50):
        r.serve(t, OLD, False, False, float(t))
    r.serve(50, NEW, False, True, 50.0)
    assert not r.questions


def test_answers_expire_after_the_hold():
    r = reviewer(delay=10, hold=1.5)
    for t in range(8):
        r.serve(t, NEW, False, True, float(t))
    assert r.serve(8, NEW, False, True, 8.0) is True
    r.learn(1, NEW, True)  # its label has arrived, so it is not asked about again
    assert r.serve(30, NEW, False, True, 30.0) is False


def test_one_person_answers_one_question_at_a_time_and_the_queue_is_limited():
    r = reviewer(policy="random", pick=1, burst=10, answer_time=30, max_waiting=2)
    r.tokens = 10
    for t in range(3):
        r.serve(t, np.full(2, 9.0 * t, np.float32), False, True, float(t))
    assert [w[0] for w in r.waiting] == [30.0, 60.0]


def test_questions_stay_within_the_hourly_budget():
    r = reviewer(policy="random", pick=1, per_hour=60, burst=5, answer_time=0)
    for t in range(3600):
        r.serve(t, NEW, False, True, float(t))
    assert 55 <= len(r.questions) <= 61


def test_the_true_label_never_reaches_the_choice_or_an_early_prediction():
    rng = np.random.default_rng(0)
    rows = [np.float32(rng.integers(0, 4, 2) * 3) for _ in range(400)]
    a, b = reviewer(answer_time=1000), reviewer(answer_time=1000)
    for t, v in enumerate(rows):
        assert a.serve(t, v, False, True, t / 10) == b.serve(t, v, False, False, t / 10)
    assert a.questions == b.questions and a.questions


def test_labels_arrive_by_the_clock_and_the_method_learns_as_it_would_alone():
    clock = {"t": 0.0}
    def make():
        return MethodPipeline(method_spec("incremental", PipelineConfig()), F, warmup=5, seed=1,
                              label_delay_s=60, clock=lambda: clock["t"])
    alone, under = make(), make()
    layer = ReviewedMethod(under.process, under, reviewer(), lambda: clock["t"], warmup=5, label_delay_s=60)
    for i in range(40):
        clock["t"] = i * 7.0
        x, y = {"a": float(i % 3), "b": 1.0}, bool(i % 3)
        alone.process(i, x, y)
        _, service, stages = layer.process(i, x, y)
        assert sum(stages) == service
        if i >= 5:
            assert len(alone._pending) == min(i - 4, 9)  # rows of the last 60 s are still unlabelled
    assert alone.active.trained_on == under.active.trained_on


def test_review_needs_time_based_labels():
    with pytest.raises(ValueError):
        TrialConfig(review=ReviewConfig())
    with pytest.raises(ValueError):
        StreamConfig(scenario="csv", dataset="cicids2017", noise=0, label_delay=5, label_delay_s=5)
