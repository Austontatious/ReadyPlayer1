"""Artifact paths and run directory helpers."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunArtifacts:
    base_dir: Path
    run_id: str

    def ensure(self) -> None:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.screens_dir.mkdir(parents=True, exist_ok=True)

    @property
    def run_dir(self) -> Path:
        return self.base_dir / self.run_id

    @property
    def trace_path(self) -> Path:
        return self.run_dir / "trace.jsonl"

    @property
    def report_json(self) -> Path:
        return self.run_dir / "report.json"

    @property
    def report_md(self) -> Path:
        return self.run_dir / "report.md"

    @property
    def logs_txt(self) -> Path:
        return self.run_dir / "logs.txt"

    @property
    def screens_dir(self) -> Path:
        return self.run_dir / "screens"

    @property
    def video_path(self) -> Path:
        return self.run_dir / "video.mp4"

    @property
    def video_frames_dir(self) -> Path:
        return self.screens_dir / "video_frames"

    def step_screen(self, index: int) -> Path:
        return self.screens_dir / f"step_{index:04d}.png"

    def change_screen(self, index: int) -> Path:
        return self.screens_dir / f"change_{index:04d}.png"

    def fail_screen(self) -> Path:
        return self.screens_dir / "fail.png"
