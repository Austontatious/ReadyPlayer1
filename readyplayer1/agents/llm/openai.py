"""Optional OpenAI policy wrapper (stub)."""
from __future__ import annotations

import os
from typing import Any


def is_available() -> bool:
    return bool(os.getenv("READYPLAYER1_OPENAI_API_KEY"))


class OpenAIPolicy:
    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self.model = model
        self._client = None

    def reset(self, obs: dict[str, Any], config: dict[str, Any] | None = None) -> None:
        if not is_available():
            raise RuntimeError("READYPLAYER1_OPENAI_API_KEY not set")
        try:
            import openai  # type: ignore

            self._client = openai
        except Exception as exc:  # pragma: no cover - optional dependency
            raise RuntimeError("OpenAI SDK not available") from exc

    def act(self, obs: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("LLM policy not implemented")
