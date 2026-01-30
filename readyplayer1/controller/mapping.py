"""Gamepad -> touch profile mapper."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .action import ActionGamepadV1, Stick
from .normalize import polar_from_stick
from .primitives import Tap, TouchDown, TouchMove, TouchUp, Wait, TouchPrimitive
from .profiles import (
    load_profile,
    profile_screen_size,
    normalized_point_to_px,
    normalized_region_to_px,
)


@dataclass
class ProfileMapperV1:
    profile: dict[str, Any]
    mode: str = "impulse"  # impulse or continuous

    def __post_init__(self) -> None:
        if self.mode not in {"impulse", "continuous"}:
            raise ValueError("mode must be impulse or continuous")
        self._touch_ids = {"left": None, "right": None}
        self._next_touch_id = 1

    @staticmethod
    def from_path(path: str, mode: str = "impulse") -> "ProfileMapperV1":
        return ProfileMapperV1(load_profile(path), mode=mode)

    def map_action(self, action: ActionGamepadV1, screen_size: tuple[int, int] | None = None) -> list[TouchPrimitive]:
        touch = self.profile.get("touch") or {}
        width, height = profile_screen_size(self.profile, fallback=screen_size)
        deadzone = float(touch.get("deadzone", 0.12))
        stick_max_radius = float(touch.get("stick_max_radius", 0.35))
        tap_duration = int(touch.get("tap_duration_ms", 80))
        drag_duration = int(touch.get("drag_duration_ms", 120))

        primitives: list[TouchPrimitive] = []

        if "left_stick_region" in touch:
            primitives.extend(
                self._map_stick(
                    "left",
                    action.left_stick,
                    touch["left_stick_region"],
                    width,
                    height,
                    deadzone,
                    stick_max_radius,
                    action.duration_ms or drag_duration,
                )
            )
        if "right_stick_region" in touch:
            primitives.extend(
                self._map_stick(
                    "right",
                    action.right_stick,
                    touch["right_stick_region"],
                    width,
                    height,
                    deadzone,
                    stick_max_radius,
                    action.duration_ms or drag_duration,
                )
            )

        buttons = touch.get("buttons") or {}
        for button in action.buttons:
            point = buttons.get(button)
            if point:
                x, y = normalized_point_to_px(float(point["x"]), float(point["y"]), width, height)
                primitives.append(Tap(x=x, y=y, ms=tap_duration))

        dpad = touch.get("dpad") or {}
        if dpad.get("enabled"):
            primitives.extend(
                self._map_dpad(action.left_stick, buttons, dpad, width, height, tap_duration, deadzone)
            )

        return primitives

    def _map_stick(
        self,
        name: str,
        stick: Stick,
        region: dict[str, Any],
        width: int,
        height: int,
        deadzone: float,
        stick_max_radius: float,
        duration_ms: int,
    ) -> list[TouchPrimitive]:
        primitives: list[TouchPrimitive] = []
        _, magnitude = polar_from_stick(stick)

        if magnitude < deadzone:
            if self.mode == "continuous" and self._touch_ids.get(name) is not None:
                primitives.append(TouchUp(id=int(self._touch_ids[name])))
                self._touch_ids[name] = None
            return primitives

        x0, y0, x1, y1 = normalized_region_to_px(region, width, height)
        center_x = int((x0 + x1) / 2)
        center_y = int((y0 + y1) / 2)
        region_w = max(1, x1 - x0)
        region_h = max(1, y1 - y0)
        radius_px = stick_max_radius * min(region_w, region_h)

        target_x = center_x + int(stick.x * radius_px)
        target_y = center_y - int(stick.y * radius_px)
        target_x = max(x0, min(x1, target_x))
        target_y = max(y0, min(y1, target_y))

        if self.mode == "continuous":
            if self._touch_ids.get(name) is None:
                self._touch_ids[name] = self._next_touch_id
                self._next_touch_id += 1
                primitives.append(TouchDown(id=self._touch_ids[name], x=center_x, y=center_y))
            primitives.append(TouchMove(id=self._touch_ids[name], x=target_x, y=target_y))
            return primitives

        touch_id = 1 if name == "left" else 2
        primitives.append(TouchDown(id=touch_id, x=center_x, y=center_y))
        primitives.append(TouchMove(id=touch_id, x=target_x, y=target_y))
        primitives.append(Wait(ms=int(duration_ms)))
        primitives.append(TouchUp(id=touch_id))
        return primitives

    def _map_dpad(
        self,
        stick: Stick,
        buttons: dict[str, Any],
        dpad: dict[str, Any],
        width: int,
        height: int,
        tap_duration: int,
        deadzone: float,
    ) -> list[TouchPrimitive]:
        angle, magnitude = polar_from_stick(stick)
        if magnitude < dpad.get("threshold", deadzone):
            return []

        snap = float(dpad.get("snap_deg", 45.0))
        direction = None
        if _angle_in_window(angle, 0.0, snap):
            direction = "DPAD_RIGHT"
        elif _angle_in_window(angle, 90.0, snap):
            direction = "DPAD_UP"
        elif _angle_in_window(angle, 180.0, snap):
            direction = "DPAD_LEFT"
        elif _angle_in_window(angle, 270.0, snap):
            direction = "DPAD_DOWN"

        if not direction:
            return []
        point = buttons.get(direction)
        if not point:
            return []
        x, y = normalized_point_to_px(float(point["x"]), float(point["y"]), width, height)
        return [Tap(x=x, y=y, ms=tap_duration)]


def _angle_in_window(angle: float, target: float, window: float) -> bool:
    delta = abs((angle - target + 180.0) % 360.0 - 180.0)
    return delta <= window
