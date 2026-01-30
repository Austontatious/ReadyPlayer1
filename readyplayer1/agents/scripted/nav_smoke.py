"""Menu navigation smoke agent emitting gamepad actions."""
from __future__ import annotations

from typing import Any

from ...controller.action import ActionGamepadV1


class NavSmokeAgent:
    def __init__(self) -> None:
        self._step = 0
        self._last_hash = None
        self._stable_count = 0

    def reset(self, obs: dict[str, Any], config: dict[str, Any] | None = None) -> None:
        self._step = 0
        self._last_hash = None
        self._stable_count = 0

    def act(self, obs: dict[str, Any]) -> dict[str, Any]:
        self._step += 1
        action = ActionGamepadV1()

        frame_hash = obs.get("frame_hash")
        if frame_hash and frame_hash == self._last_hash:
            self._stable_count += 1
        else:
            self._stable_count = 0
        self._last_hash = frame_hash

        if self._stable_count > 12:
            action.buttons.append("B")
            return action.to_dict()

        if self._step % 10 == 0:
            action.buttons.append("A")
        if self._step % 5 == 0:
            action.left_stick.x = 0.7
        elif self._step % 3 == 0:
            action.left_stick.y = -0.7

        return action.to_dict()
