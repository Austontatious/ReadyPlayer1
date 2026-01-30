from readyplayer1.eval.metrics import compute_metrics
from readyplayer1.traces.trace import TraceStep


def test_metrics_basic():
    steps = [
        TraceStep(t=0, obs_summary={"x": 1}, action={}, events=[]),
        TraceStep(t=1, obs_summary={"x": 1}, action={}, events=[]),
        TraceStep(t=2, obs_summary={"x": 2}, action={}, events=[]),
    ]
    metrics = compute_metrics(steps)
    assert metrics["total_steps"] == 3
    assert metrics["events"] == 0
    assert metrics["stuck_steps"] >= 1
