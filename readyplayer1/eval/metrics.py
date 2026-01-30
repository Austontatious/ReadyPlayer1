"""Metrics computation for runs."""
from __future__ import annotations

from typing import Any

from ..traces.trace import TraceStep
from .validators import longest_stable_run_seconds


def compute_metrics(steps: list[TraceStep]) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    metrics["total_steps"] = len(steps)

    if steps:
        try:
            metrics["duration"] = float(steps[-1].t) - float(steps[0].t)
        except Exception:
            metrics["duration"] = None
    else:
        metrics["duration"] = 0.0

    metrics["events"] = sum(len(step.events or []) for step in steps)
    metrics["stuck_steps"] = longest_stuck_run(steps)
    metrics["time_to_goal"] = time_to_goal(steps)
    metrics["longest_stable_seconds"] = longest_stable_run_seconds(steps)
    return metrics


def longest_stuck_run(steps: list[TraceStep]) -> int:
    longest = 0
    current = 0
    last = None
    for step in steps:
        obs = step.obs_summary
        if obs == last:
            current += 1
        else:
            longest = max(longest, current)
            current = 0
            last = obs
    longest = max(longest, current)
    return longest


def time_to_goal(steps: list[TraceStep]) -> float | None:
    for step in steps:
        info = step.info or {}
        objective = info.get("objective") or {}
        stage = objective.get("stage") if isinstance(objective, dict) else None
        if stage == "COMPLETE":
            try:
                return float(step.t)
            except Exception:
                return None
        if info.get("done_reason") == "objective_complete":
            try:
                return float(step.t)
            except Exception:
                return None
    return None
