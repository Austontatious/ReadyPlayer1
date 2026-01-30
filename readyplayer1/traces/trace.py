"""Unified trace utilities."""
from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from pathlib import Path
from typing import Any, Iterable

from ..core.time import utc_now_iso


@dataclass
class TraceStep:
    t: float | int
    obs_summary: dict[str, Any]
    action: dict[str, Any]
    events: list[dict[str, Any]]
    reward: float | None = None
    done: bool | None = None
    info: dict[str, Any] | None = None
    primitives: list[dict[str, Any]] | None = None
    profile: dict[str, Any] | None = None
    input_backend: str | None = None


@dataclass
class TraceBundle:
    metadata: dict[str, Any]
    steps: list[TraceStep]
    artifacts: dict[str, Any]
    outcome: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "metadata": self.metadata,
            "steps": [asdict(step) for step in self.steps],
            "artifacts": self.artifacts,
            "outcome": self.outcome,
        }


class TraceWriter:
    def __init__(self, path: Path, metadata: dict[str, Any]) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("w", encoding="utf-8")
        meta = dict(metadata)
        meta.setdefault("timestamp", utc_now_iso())
        self._write_line({"type": "meta", "metadata": meta})

    def append(self, step: TraceStep) -> None:
        self._write_line({"type": "step", "step": asdict(step)})

    def close(self) -> None:
        if self._fh:
            self._fh.close()

    def _write_line(self, payload: dict[str, Any]) -> None:
        self._fh.write(json.dumps(payload, ensure_ascii=True) + "\n")
        self._fh.flush()


def read_trace_jsonl(path: Path) -> tuple[dict[str, Any], list[TraceStep]]:
    metadata: dict[str, Any] = {}
    steps: list[TraceStep] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if record.get("type") == "meta":
                metadata = record.get("metadata", {})
            elif record.get("type") == "step":
                step = record.get("step", {})
                steps.append(
                    TraceStep(
                        t=step.get("t", 0),
                        obs_summary=step.get("obs_summary", {}),
                        action=step.get("action", {}),
                        events=step.get("events", []),
                        reward=step.get("reward"),
                        done=step.get("done"),
                        info=step.get("info"),
                        primitives=step.get("primitives"),
                        profile=step.get("profile"),
                        input_backend=step.get("input_backend"),
                    )
                )
    return metadata, steps


def summarize_obs(obs: dict[str, Any]) -> dict[str, Any]:
    if "summary" in obs and isinstance(obs["summary"], dict):
        return obs["summary"]
    summary: dict[str, Any] = {}
    if "t" in obs:
        summary["t"] = obs.get("t")
    if "objective" in obs:
        summary["objective"] = obs.get("objective")
    if "player" in obs:
        summary["player"] = {
            "heading": (obs.get("player") or {}).get("heading"),
            "depth": (obs.get("player") or {}).get("depth"),
        }
    if "contacts" in obs:
        summary["contacts_count"] = len(obs.get("contacts") or [])
    return summary


def normalize_action(action: Any) -> dict[str, Any]:
    if isinstance(action, dict):
        return dict(action)
    if hasattr(action, "__dict__"):
        return dict(action.__dict__)
    return {"value": action}
