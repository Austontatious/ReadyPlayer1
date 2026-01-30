from readyplayer1.controller.action import ActionGamepadV1


def test_action_roundtrip():
    data = {
        "buttons": ["A", "B", "INVALID"],
        "left_stick": {"x": 0.2, "y": -0.3},
        "right_stick": {"x": 0.4, "y": 0.5},
        "triggers": {"L2": 0.8, "R2": 0.1},
        "duration_ms": 150,
    }
    action = ActionGamepadV1.from_dict(data)
    out = action.to_dict()
    assert "INVALID" not in out["buttons"]
    assert out["left_stick"]["x"] == 0.2
    assert out["left_stick"]["y"] == -0.3
    assert out["duration_ms"] == 150


def test_action_clamp():
    action = ActionGamepadV1.from_dict(
        {
            "buttons": ["A"],
            "left_stick": {"x": 3.0, "y": -3.0},
            "right_stick": {"x": -2.0, "y": 2.0},
            "triggers": {"L2": 2.0, "R2": -1.0},
            "duration_ms": 99999,
        }
    )
    assert action.left_stick.x == 1.0
    assert action.left_stick.y == -1.0
    assert action.right_stick.x == -1.0
    assert action.right_stick.y == 1.0
    assert action.triggers.L2 == 1.0
    assert action.triggers.R2 == 0.0
    assert action.duration_ms == 5000
