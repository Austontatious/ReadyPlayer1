import json

from readyplayer1.controller.action import ActionGamepadV1
from readyplayer1.controller.mapping_keys import KeyMapperV1
from readyplayer1.controller.primitives import serialize_primitives
from readyplayer1.traces.trace import TraceWriter, TraceStep, read_trace_jsonl


def test_trace_includes_primitives(tmp_path):
    profile = {
        "profile_name": "Desktop WASD",
        "version": 1,
        "keyboard": {
            "stick_to_wasd": {"deadzone": 0.2, "up": "W", "down": "S", "left": "A", "right": "D"},
            "buttons": {"A": "SPACE"},
        },
    }
    mapper = KeyMapperV1(profile)
    action = ActionGamepadV1()
    action.buttons.append("A")
    primitives = mapper.map_action(action)

    path = tmp_path / "trace.jsonl"
    writer = TraceWriter(
        path,
        {"run_id": "trace-prim", "agent_id": "test", "harness_type": "cu", "seed": 0, "env": {}},
    )
    step = TraceStep(
        t=0,
        obs_summary={},
        action={"type": "gamepad_v1", **action.to_dict()},
        events=[],
        primitives=serialize_primitives(primitives),
        profile={"name": "Desktop WASD", "version": 1},
        input_backend="noop",
    )
    writer.append(step)
    writer.close()

    _, steps = read_trace_jsonl(path)
    assert steps
    assert steps[0].primitives
