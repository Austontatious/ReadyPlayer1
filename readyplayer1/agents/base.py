"""Agent policy interface."""
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AgentPolicy(Protocol):
    def reset(self, obs: dict[str, Any], config: dict[str, Any] | None = None) -> None:
        ...

    def act(self, obs: dict[str, Any]) -> dict[str, Any]:
        ...
