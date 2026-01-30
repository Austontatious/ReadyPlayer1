"""Linux desktop environment driver."""
from __future__ import annotations

import subprocess
import time
from typing import Any

from ..screen import ScreenCapture, Frame
from ..input import InputController, apply_primitives


class LinuxDesktopEnv:
    def __init__(self) -> None:
        self._proc: subprocess.Popen | None = None
        self._capture = ScreenCapture()
        self._input = InputController()
        self._start_time = None
        self._max_seconds = None

    def reset(self, config: dict[str, Any]) -> dict[str, Any]:
        cmd = config.get("cmd")
        if not cmd:
            raise ValueError("cmd is required")
        cwd = config.get("cwd")
        self._max_seconds = config.get("max_seconds")
        self._proc = subprocess.Popen(cmd, shell=True, cwd=cwd)
        self._start_time = time.perf_counter()
        return self._observe()

    def step(
        self,
        primitives: list[dict[str, Any]] | None,
        *,
        backend: str = "noop",
        dry_run: bool = False,
    ) -> tuple[dict[str, Any], bool, dict[str, Any]]:
        apply_primitives(primitives, backend=backend, dry_run=dry_run, controller=self._input)
        obs = self._observe()
        done = False
        reason = None
        if self._proc and self._proc.poll() is not None:
            done = True
            reason = "process_exited"
        if self._max_seconds is not None and self._start_time:
            if (time.perf_counter() - self._start_time) > float(self._max_seconds):
                done = True
                reason = "max_seconds"
        return obs, done, {"done_reason": reason}

    def close(self) -> None:
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except Exception:
                self._proc.kill()
        self._proc = None

    def _observe(self) -> dict[str, Any]:
        return {
            "t": time.time(),
            "frame": self._capture.grab(),
        }

    def capture(self) -> Frame | None:
        return self._capture.grab()

    def process_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def process_exit_code(self) -> int | None:
        if not self._proc:
            return None
        return self._proc.poll()
