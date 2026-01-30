from readyplayer1.controller.action import ActionGamepadV1, Stick
from readyplayer1.controller.mapping import ProfileMapperV1
from readyplayer1.controller.profiles import normalized_point_to_px


def _profile():
    return {
        "profile_name": "Test",
        "version": 1,
        "screen": {"width": 1000, "height": 1000},
        "touch": {
            "left_stick_region": {"x0": 0.0, "y0": 0.0, "x1": 1.0, "y1": 1.0},
            "buttons": {},
            "dpad": {"enabled": False},
            "deadzone": 0.1,
            "stick_max_radius": 0.5,
            "tap_duration_ms": 80,
            "drag_duration_ms": 120,
        },
    }


def test_stick_mapping_target():
    mapper = ProfileMapperV1(_profile())
    action = ActionGamepadV1(left_stick=Stick(x=1.0, y=0.0))
    primitives = mapper.map_action(action)
    move = [p for p in primitives if getattr(p, "type", "") == "TOUCH_MOVE"]
    assert move
    assert move[0].x == 1000
    assert move[0].y == 500


def test_normalized_coords_to_px():
    x, y = normalized_point_to_px(0.5, 0.25, 200, 100)
    assert x == 100
    assert y == 25


def test_deadzone_release_continuous():
    mapper = ProfileMapperV1(_profile(), mode="continuous")
    action = ActionGamepadV1(left_stick=Stick(x=0.8, y=0.0))
    primitives = mapper.map_action(action)
    assert any(getattr(p, "type", "") == "TOUCH_DOWN" for p in primitives)

    release_action = ActionGamepadV1(left_stick=Stick(x=0.0, y=0.0))
    primitives = mapper.map_action(release_action)
    assert any(getattr(p, "type", "") == "TOUCH_UP" for p in primitives)
