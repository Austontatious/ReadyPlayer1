"""Computer-use (pixel + input) interface."""
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ComputerUseEnv(Protocol):
    def reset(self, config: dict[str, Any]) -> dict[str, Any]:
        ...

    def step(self, action: dict[str, Any]) -> tuple[dict[str, Any], bool, dict[str, Any]]:
        ...

    def close(self) -> None:
        ...
