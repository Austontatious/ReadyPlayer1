"""Trace replay utilities (minimal stub)."""
from __future__ import annotations

from typing import Any

from .trace import TraceStep


def replay_trace(harness, steps: list[TraceStep]) -> list[dict[str, Any]]:
    """Replay actions against a harness and return observations."""
    observations: list[dict[str, Any]] = []
    for step in steps:
        obs, _, _, _ = harness.step(step.action)
        observations.append(dict(obs))
    return observations
