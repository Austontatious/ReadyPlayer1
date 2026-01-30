"""Normalization helpers for stick math."""
from __future__ import annotations

import math

from .action import Stick


def stick_from_polar(angle_deg: float, magnitude: float) -> Stick:
    magnitude = max(0.0, min(1.0, float(magnitude)))
    rad = math.radians(float(angle_deg))
    return Stick(x=math.cos(rad) * magnitude, y=math.sin(rad) * magnitude)


def polar_from_stick(stick: Stick) -> tuple[float, float]:
    x = float(stick.x)
    y = float(stick.y)
    magnitude = min(1.0, math.sqrt(x * x + y * y))
    angle = math.degrees(math.atan2(y, x))
    if angle < 0:
        angle += 360.0
    return angle, magnitude
