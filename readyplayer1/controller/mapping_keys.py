"""Gamepad -> keyboard mapping."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .action import ActionGamepadV1
from .primitives import KeyDown, KeyUp, Wait, KeyPrimitive
from .profiles import load_profile


@dataclass
class KeyMapperV1:
    profile: dict[str, Any]

    @staticmethod
    def from_path(path: str) -> "KeyMapperV1":
        return KeyMapperV1(load_profile(path))

    def map_action(self, action: ActionGamepadV1) -> list[KeyPrimitive]:
        keyboard = self.profile.get("keyboard") or {}
        stick_map = keyboard.get("stick_to_wasd") or {}
        deadzone = float(stick_map.get("deadzone", 0.2))

        keys_down: list[str] = []
        if action.left_stick.y > deadzone:
            keys_down.append(str(stick_map.get("up", "W")))
        if action.left_stick.y < -deadzone:
            keys_down.append(str(stick_map.get("down", "S")))
        if action.left_stick.x < -deadzone:
            keys_down.append(str(stick_map.get("left", "A")))
        if action.left_stick.x > deadzone:
            keys_down.append(str(stick_map.get("right", "D")))

        button_map = keyboard.get("buttons") or {}
        for button in action.buttons:
            key = button_map.get(button)
            if key:
                keys_down.append(str(key))

        keys_down = list(dict.fromkeys(keys_down))
        if not keys_down:
            return []

        duration_ms = int(action.duration_ms)
        primitives: list[KeyPrimitive] = [KeyDown(key=k) for k in keys_down]
        primitives.append(Wait(ms=duration_ms))
        primitives.extend(KeyUp(key=k) for k in keys_down)
        return primitives
