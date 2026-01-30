"""Screen capture helpers."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import time
from pathlib import Path
from typing import Any, Optional


@dataclass
class Frame:
    width: int
    height: int
    rgb: bytes
    ts: float
    hash: str


class ScreenCapture:
    def __init__(self) -> None:
        self._mss = None
        self._tools = None
        try:  # pragma: no cover - optional
            import mss  # type: ignore
            from mss import tools  # type: ignore

            self._mss = mss
            self._tools = tools
        except Exception:
            self._mss = None
            self._tools = None

    def grab(self) -> Optional[Frame]:
        if not self._mss:
            return None
        with self._mss.mss() as sct:
            monitor = sct.monitors[0]
            shot = sct.grab(monitor)
            rgb = shot.rgb
            return Frame(
                width=shot.width,
                height=shot.height,
                rgb=rgb,
                ts=time.time(),
                hash=frame_hash(rgb),
            )

    def save_png(self, frame: Frame, path: Path) -> None:
        if not self._tools:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        self._tools.to_png(frame.rgb, (frame.width, frame.height), output=path.as_posix())


def frame_hash(rgb: bytes) -> str:
    return hashlib.sha1(rgb).hexdigest()


def frame_diff_score(prev: Frame | None, curr: Frame | None, sample_stride: int = 97) -> float:
    if prev is None or curr is None:
        return 1.0
    if prev.width != curr.width or prev.height != curr.height:
        return 1.0
    a = prev.rgb
    b = curr.rgb
    if not a or not b:
        return 1.0
    stride = max(1, int(sample_stride))
    total = 0
    count = 0
    for i in range(0, min(len(a), len(b)), stride):
        total += abs(a[i] - b[i])
        count += 1
    if count == 0:
        return 0.0
    return total / (count * 255.0)
