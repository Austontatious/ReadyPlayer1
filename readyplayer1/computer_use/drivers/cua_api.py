"""Pluggable CUA-style driver interface."""
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ComputerUseModel(Protocol):
    def decide(
        self,
        *,
        screenshot: Any,
        instruction: str | None = None,
        history: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        ...


class CUADriver:
    def __init__(self, model: ComputerUseModel) -> None:
        self.model = model
        self.history: list[dict[str, Any]] = []

    def next_actions(self, screenshot: Any, instruction: str | None = None) -> list[dict[str, Any]]:
        actions = self.model.decide(screenshot=screenshot, instruction=instruction, history=self.history)
        self.history.append({"screenshot": bool(screenshot), "actions": actions})
        return actions
