"""Baseline policy for deterministic in-process harnesses."""
from __future__ import annotations

from typing import Any


class BaselineAgent:
    def __init__(self) -> None:
        self._step = 0
        self._heading = 0.0
        self._last_ping_step = -999

    def reset(self, obs: dict[str, Any], config: dict[str, Any] | None = None) -> None:
        self._step = 0
        self._heading = float((obs.get("player") or {}).get("heading", 0.0) or 0.0)
        self._last_ping_step = -999

    def act(self, obs: dict[str, Any]) -> dict[str, Any]:
        self._step += 1
        player = obs.get("player") or {}
        contacts = obs.get("contacts") or []
        ping_cooldown = float(obs.get("ping_cooldown", 0.0) or 0.0)
        torpedo_state = obs.get("torpedo_state", "idle")

        action = {
            "heading_deg": float(player.get("heading", self._heading) or self._heading),
            "pitch": 0.0,
            "roll": 0.0,
            "ping": False,
            "torpedo": False,
        }

        if not contacts:
            # Explore: slow sweep with occasional ping.
            self._heading = (self._heading + 2.0) % 360.0
            action["heading_deg"] = self._heading
            if ping_cooldown <= 0.0 and (self._step - self._last_ping_step) > 30:
                action["ping"] = True
                self._last_ping_step = self._step
            return action

        # Gather info: choose best contact by confidence/classification.
        best = max(contacts, key=lambda c: max(float(c.get("confidence", 0.0) or 0.0), float(c.get("classify", 0.0) or 0.0)))
        bearing = float(best.get("bearing", action["heading_deg"]) or action["heading_deg"])
        classify = float(best.get("classify", 0.0) or 0.0)
        distance = float(best.get("distance", 0.0) or 0.0)

        action["heading_deg"] = bearing

        if classify < 0.4:
            # Low confidence: ping occasionally if safe.
            if ping_cooldown <= 0.0 and (self._step - self._last_ping_step) > 20:
                action["ping"] = True
                self._last_ping_step = self._step
            return action

        # Act: engage if hostile, with two-step torpedo flow.
        if torpedo_state in {"idle", "ready"}:
            action["torpedo"] = True

        # Threat response: turn away when very close/high confidence.
        if classify >= 0.8 and distance > 0:
            action["heading_deg"] = (bearing + 180.0) % 360.0
            action["ping"] = False

        return action
