from readyplayer1.eval.validators import detect_stuck
from readyplayer1.traces.trace import TraceStep


def test_detect_stuck():
    steps = [
        TraceStep(t=0, obs_summary={}, action={}, events=[], info={"frame_stable": True}, primitives=[{"type": "KEY_DOWN"}]),
        TraceStep(t=1, obs_summary={}, action={}, events=[], info={"frame_stable": True}, primitives=[{"type": "KEY_DOWN"}]),
        TraceStep(t=2, obs_summary={}, action={}, events=[], info={"frame_stable": True}, primitives=[{"type": "KEY_DOWN"}]),
    ]
    stuck, seconds = detect_stuck(steps, max_stuck_seconds=2)
    assert stuck
    assert seconds >= 2
