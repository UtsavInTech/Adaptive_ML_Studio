"""Measured processes ask Windows not to slow them down (adaptiveml.engine.steady)."""
import subprocess
import sys

from adaptiveml.engine.steady import keep_full_speed


def test_it_never_raises_and_says_whether_it_did_anything():
    assert keep_full_speed() is (sys.platform == "win32")


def test_it_is_switched_on_where_trials_run():
    """Both places that measure must ask, each in its own process."""
    code = """
import adaptiveml.engine.steady as steady, adaptiveml.engine.worker as worker, adaptiveml.experiments.runner as runner, queue
asked = []
steady.keep_full_speed = lambda: asked.append(1)
from adaptiveml.config import TrialConfig, StreamConfig, EvaluationConfig
cfg = TrialConfig(methods=("static",), stream=StreamConfig(length=300), evaluation=EvaluationConfig(warmup=100)).model_dump_json()
runner._run_serialised(cfg)
runner._run_streaming(cfg, None, queue.Queue())
import inspect
assert "keep_full_speed()" in inspect.getsource(worker.live_worker)
print(len(asked))
"""
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.stdout.strip() == "2", done.stderr
