"""OSS driver stubs (OpenCUA or similar)."""
from __future__ import annotations

from typing import Any


class OSSDriver:
    def __init__(self) -> None:
        self.ready = False

    def load(self) -> None:
        self.ready = True

    def next_actions(self, screenshot: Any) -> list[dict[str, Any]]:
        return []
