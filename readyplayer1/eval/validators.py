"""Trace validators and evaluation helpers."""
from __future__ import annotations

from typing import Any

from ..core.schema import validate_trace_v1
from ..traces.trace import TraceStep


def validate_trace_bundle(trace: dict[str, Any]) -> list[str]:
    return validate_trace_v1(trace)


def detect_stuck(steps: list[TraceStep], max_stuck_seconds: float = 20.0) -> tuple[bool, float]:
    longest = longest_stable_run_seconds(steps, require_actions=True)
    return longest >= max_stuck_seconds, longest


def detect_success(steps: list[TraceStep]) -> bool:
    for step in steps:
        info = step.info or {}
        if info.get("success_title_match") or info.get("success_hash_match") or info.get("success_ocr_match"):
            return True
    return False


def longest_stable_run_seconds(steps: list[TraceStep], require_actions: bool = False) -> float:
    longest = 0.0
    start = None
    last_t = None
    had_actions = False
    for step in steps:
        stable = (step.info or {}).get("frame_stable")
        t = float(step.t) if step.t is not None else None
        if stable:
            if start is None:
                start = t
                had_actions = False
            last_t = t
            if require_actions and step.primitives:
                had_actions = True
        else:
            if start is not None and last_t is not None:
                if not require_actions or had_actions:
                    longest = max(longest, last_t - start)
            start = None
            last_t = None
            had_actions = False
    if start is not None and last_t is not None:
        if not require_actions or had_actions:
            longest = max(longest, last_t - start)
    return longest
