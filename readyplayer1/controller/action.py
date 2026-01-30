"""Canonical gamepad action schema."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


Button = Literal[
    "A",
    "B",
    "X",
    "Y",
    "L1",
    "R1",
    "L2_BTN",
    "R2_BTN",
    "START",
    "SELECT",
    "L3",
    "R3",
    "DPAD_UP",
    "DPAD_DOWN",
    "DPAD_LEFT",
    "DPAD_RIGHT",
]

VALID_BUTTONS = {
    "A",
    "B",
    "X",
    "Y",
    "L1",
    "R1",
    "L2_BTN",
    "R2_BTN",
    "START",
    "SELECT",
    "L3",
    "R3",
    "DPAD_UP",
    "DPAD_DOWN",
    "DPAD_LEFT",
    "DPAD_RIGHT",
}


ACTION_GAMEPAD_V1_SCHEMA = {
    "type": "object",
    "required": ["buttons", "left_stick", "right_stick", "triggers", "duration_ms"],
    "properties": {
        "buttons": {"type": "array", "items": {"type": "string", "enum": sorted(VALID_BUTTONS)}},
        "left_stick": {"type": "object", "required": ["x", "y"]},
        "right_stick": {"type": "object", "required": ["x", "y"]},
        "triggers": {"type": "object", "required": ["L2", "R2"]},
        "duration_ms": {"type": "integer", "minimum": 20, "maximum": 5000},
    },
}


@dataclass
class Stick:
    x: float = 0.0
    y: float = 0.0

    @staticmethod
    def from_dict(data: dict) -> "Stick":
        return Stick(x=float(data.get("x", 0.0)), y=float(data.get("y", 0.0)))

    def to_dict(self) -> dict:
        return {"x": float(self.x), "y": float(self.y)}


@dataclass
class Triggers:
    L2: float = 0.0
    R2: float = 0.0

    @staticmethod
    def from_dict(data: dict) -> "Triggers":
        return Triggers(L2=float(data.get("L2", 0.0)), R2=float(data.get("R2", 0.0)))

    def to_dict(self) -> dict:
        return {"L2": float(self.L2), "R2": float(self.R2)}


@dataclass
class ActionGamepadV1:
    buttons: list[Button] = field(default_factory=list)
    left_stick: Stick = field(default_factory=Stick)
    right_stick: Stick = field(default_factory=Stick)
    triggers: Triggers = field(default_factory=Triggers)
    duration_ms: int = 120

    def to_dict(self) -> dict:
        return {
            "buttons": list(self.buttons),
            "left_stick": self.left_stick.to_dict(),
            "right_stick": self.right_stick.to_dict(),
            "triggers": self.triggers.to_dict(),
            "duration_ms": int(self.duration_ms),
        }

    @staticmethod
    def from_dict(data: dict) -> "ActionGamepadV1":
        if data is None:
            data = {}
        buttons_raw = data.get("buttons", []) or []
        buttons = [b for b in buttons_raw if b in VALID_BUTTONS]
        left = Stick.from_dict(data.get("left_stick", {}) or {})
        right = Stick.from_dict(data.get("right_stick", {}) or {})
        triggers = Triggers.from_dict(data.get("triggers", {}) or {})
        duration = int(data.get("duration_ms", 120) or 120)
        return ActionGamepadV1(
            buttons=buttons,
            left_stick=left,
            right_stick=right,
            triggers=triggers,
            duration_ms=duration,
        ).clamp()

    def clamp(self) -> "ActionGamepadV1":
        self.left_stick.x = _clamp(self.left_stick.x, -1.0, 1.0)
        self.left_stick.y = _clamp(self.left_stick.y, -1.0, 1.0)
        self.right_stick.x = _clamp(self.right_stick.x, -1.0, 1.0)
        self.right_stick.y = _clamp(self.right_stick.y, -1.0, 1.0)
        self.triggers.L2 = _clamp(self.triggers.L2, 0.0, 1.0)
        self.triggers.R2 = _clamp(self.triggers.R2, 0.0, 1.0)
        self.duration_ms = int(_clamp(float(self.duration_ms), 20.0, 5000.0))
        return self


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))
