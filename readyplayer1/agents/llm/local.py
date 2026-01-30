"""Optional local model wrapper (stub)."""
from __future__ import annotations

from typing import Any


class LocalPolicy:
    def __init__(self, model_path: str | None = None) -> None:
        self.model_path = model_path

    def reset(self, obs: dict[str, Any], config: dict[str, Any] | None = None) -> None:
        return None

    def act(self, obs: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("Local policy not implemented")
