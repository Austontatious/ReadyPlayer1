"""ReadyPlayer1 Trace v1 schema and validation."""
from __future__ import annotations

from typing import Any


TRACE_V1_SCHEMA = {
    "type": "object",
    "required": ["metadata", "steps", "artifacts", "outcome"],
    "properties": {
        "metadata": {
            "type": "object",
            "required": ["run_id", "timestamp", "agent_id", "harness_type", "seed", "env"],
        },
        "steps": {"type": "array"},
        "artifacts": {"type": "object"},
        "outcome": {"type": "object", "required": ["pass", "reasons", "metrics"]},
    },
}


def _require(obj: dict, key: str, errors: list[str]) -> Any:
    if key not in obj:
        errors.append(f"missing key: {key}")
        return None
    return obj[key]


def validate_trace_v1(trace: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(trace, dict):
        return ["trace must be a dict"]

    metadata = _require(trace, "metadata", errors)
    steps = _require(trace, "steps", errors)
    artifacts = _require(trace, "artifacts", errors)
    outcome = _require(trace, "outcome", errors)

    if isinstance(metadata, dict):
        for key in ("run_id", "timestamp", "agent_id", "harness_type", "seed", "env"):
            _require(metadata, key, errors)
    elif metadata is not None:
        errors.append("metadata must be a dict")

    if steps is not None:
        if not isinstance(steps, list):
            errors.append("steps must be a list")
        else:
            for idx, step in enumerate(steps):
                if not isinstance(step, dict):
                    errors.append(f"step[{idx}] must be a dict")
                    continue
                for key in ("t", "obs_summary", "action", "events"):
                    if key not in step:
                        errors.append(f"step[{idx}] missing {key}")
    if artifacts is not None and not isinstance(artifacts, dict):
        errors.append("artifacts must be a dict")
    if isinstance(outcome, dict):
        for key in ("pass", "reasons", "metrics"):
            _require(outcome, key, errors)
    elif outcome is not None:
        errors.append("outcome must be a dict")

    return errors
