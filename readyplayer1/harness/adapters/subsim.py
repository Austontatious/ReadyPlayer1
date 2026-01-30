"""Subsim in-process harness adapter."""
from __future__ import annotations

from dataclasses import dataclass
import importlib
import os
import sys
from typing import Any, Optional

from ..base import Action, Events, Obs


@dataclass
class SubsimHarness:
    subsim_path: Optional[str] = None
    max_events: int = 5

    def __post_init__(self) -> None:
        self._game = None
        self._dt = None
        self._subsim_loaded = False

    @staticmethod
    def is_available(subsim_path: Optional[str] = None) -> bool:
        try:
            _load_subsim(subsim_path)
            return True
        except Exception:
            return False

    def reset(self, seed: int, config: dict[str, Any]) -> Obs:
        subsim_path = config.get("subsim_path") or self.subsim_path
        subsim = _load_subsim(subsim_path)

        Game = subsim.game.Game
        frame_dt = subsim.config.FRAME_DT
        self._dt = frame_dt

        self._game = Game(
            headless=True,
            seed=seed,
            difficulty=config.get("difficulty", "normal"),
            mode_override=config.get("mode"),
            render=False,
        )

        obs = self._augment_obs(self._game.build_observation(), [])
        return obs

    def step(self, action: Action) -> tuple[Obs, Events, bool, dict[str, Any]]:
        if not self._game:
            raise RuntimeError("SubsimHarness not reset")

        subsim = importlib.import_module("subsim")
        InputFrame = subsim.input.InputFrame
        SubsimAction = subsim.input.Action
        events_to_trace = subsim.events.events_to_trace
        EVENT_OBJECTIVE_COMPLETE = subsim.events.EVENT_OBJECTIVE_COMPLETE
        EVENT_OBJECTIVE_FAIL = subsim.events.EVENT_OBJECTIVE_FAIL

        subsim_action = _to_subsim_action(SubsimAction, action)
        frame = InputFrame(action=subsim_action)
        self._game.mode.step(self._game, frame, self._dt)
        events = self._game.events.flush()
        events_trace = events_to_trace(events)

        obs = self._augment_obs(self._game.build_observation(), events_trace)

        done = not self._game.running
        done_reason = None
        for evt in events:
            if evt.type == EVENT_OBJECTIVE_COMPLETE:
                done = True
                done_reason = "objective_complete"
            elif evt.type == EVENT_OBJECTIVE_FAIL:
                done = True
                done_reason = "objective_fail"

        info = {
            "mode": getattr(self._game.mode, "name", ""),
            "objective": obs.get("objective"),
            "ping_cooldown": obs.get("ping_cooldown"),
            "torpedo_state": obs.get("torpedo_state"),
            "done_reason": done_reason,
        }
        return obs, events_trace, done, info

    def render(self, mode: str = "rgb_array") -> Any:
        return None

    def close(self) -> None:
        if self._game:
            self._game.shutdown()
            self._game = None

    def _augment_obs(self, obs: dict[str, Any], events: Events) -> dict[str, Any]:
        contacts = obs.get("contacts", []) or []
        best_conf = 0.0
        best_classify = 0.0
        hostile = 0
        for c in contacts:
            conf = float(c.get("confidence", 0.0) or 0.0)
            classify = float(c.get("classify", 0.0) or 0.0)
            best_conf = max(best_conf, conf)
            best_classify = max(best_classify, classify)
            if classify >= 0.7:
                hostile += 1

        stage = (obs.get("objective") or {}).get("stage", "")
        progress = _stage_progress(stage)

        summary = {
            "contacts": {
                "count": len(contacts),
                "best_confidence": best_conf,
                "best_classify": best_classify,
                "hostile_count": hostile,
            },
            "objective": {
                "stage": stage,
                "progress": progress,
            },
            "player": {
                "heading": (obs.get("player") or {}).get("heading"),
                "depth": (obs.get("player") or {}).get("depth"),
            },
            "cooldowns": {
                "ping": obs.get("ping_cooldown"),
            },
            "events": events[-self.max_events :],
        }

        obs = dict(obs)
        obs["summary"] = summary
        obs["events_recent"] = events[-self.max_events :]
        return obs


def _load_subsim(subsim_path: Optional[str] = None):
    if subsim_path is None:
        subsim_path = os.getenv("SUBSIM_PATH")

    if subsim_path:
        abs_path = os.path.abspath(subsim_path)
        if abs_path not in sys.path:
            sys.path.insert(0, abs_path)

    return importlib.import_module("subsim")


def _to_subsim_action(subsim_action_cls, action: Action):
    def _get(key: str, default: float | bool = 0.0):
        value = action.get(key, default) if isinstance(action, dict) else getattr(action, key, default)
        return value

    return subsim_action_cls(
        heading_deg=float(_get("heading_deg", 0.0)),
        pitch=float(_get("pitch", 0.0)),
        roll=float(_get("roll", 0.0)),
        ping=bool(_get("ping", False)),
        torpedo=bool(_get("torpedo", False)),
    )


def _stage_progress(stage: str) -> float:
    stages = ["LOCATE", "CLASSIFY", "ENGAGE", "EVADE", "EXTRACT", "COMPLETE"]
    if not stage:
        return 0.0
    if stage not in stages:
        return 0.0
    if len(stages) <= 1:
        return 1.0
    return stages.index(stage) / (len(stages) - 1)
