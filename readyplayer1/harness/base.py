"""In-process harness interface."""
from __future__ import annotations

from typing import Any, Mapping, Protocol, runtime_checkable


Action = Mapping[str, Any]
Obs = Mapping[str, Any]
Events = list[dict[str, Any]]


@runtime_checkable
class HarnessBase(Protocol):
    def reset(self, seed: int, config: dict[str, Any]) -> Obs:
        ...

    def step(self, action: Action) -> tuple[Obs, Events, bool, dict[str, Any]]:
        ...

    def render(self, mode: str = "rgb_array") -> Any:
        ...

    def close(self) -> None:
        ...
