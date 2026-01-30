"""Computer-use runner for black-box apps."""
from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core.artifacts import RunArtifacts
from ..core.logging import init_logging
from ..core.time import new_run_id, utc_now_iso
from ..controller.action import ActionGamepadV1
from ..controller.mapping import ProfileMapperV1
from ..controller.mapping_keys import KeyMapperV1
from ..controller.primitives import serialize_primitives
from ..controller.profiles import load_profile, profile_name_version
from ..eval.metrics import compute_metrics
from ..eval.reports import write_report
from ..eval.validators import detect_stuck, detect_success
from ..traces.trace import TraceWriter, TraceStep, TraceBundle
from .envs.linux_desktop import LinuxDesktopEnv
from .screen import ScreenCapture, frame_diff_score


@dataclass
class CURunConfig:
    cmd: str
    profile_path: str
    backend: str = "noop"
    seconds: int = 60
    out_dir: str = "runs"
    capture_hz: float = 6.0
    save_every_seconds: float = 2.0
    change_threshold: float = 0.12
    stable_frames: int = 2
    stable_diff_threshold: float = 0.02
    max_stuck_seconds: float = 20.0
    success_title: str | None = None
    success_hashes: list[str] | None = None
    success_ocr: str | None = None
    dry_run: bool = False
    record_video: bool = False


class ComputerUseRunner:
    def __init__(self, config: CURunConfig) -> None:
        self.config = config
        self.env = LinuxDesktopEnv()
        self.capture = ScreenCapture()

    def run(self, agent) -> dict[str, Any]:
        run_id = new_run_id("cu")
        artifacts = RunArtifacts(Path(self.config.out_dir), run_id)
        artifacts.ensure()
        logger = init_logging(artifacts.run_dir)

        profile = load_profile(self.config.profile_path)
        profile_name, profile_version = profile_name_version(profile)

        metadata = {
            "run_id": run_id,
            "timestamp": utc_now_iso(),
            "agent_id": agent.__class__.__name__,
            "harness_type": "computer_use",
            "seed": 0,
            "env": {
                "cmd": self.config.cmd,
                "profile": profile_name,
                "profile_version": profile_version,
                "backend": self.config.backend,
            },
        }

        trace_writer = TraceWriter(artifacts.trace_path, metadata)
        steps: list[TraceStep] = []

        env_obs = self.env.reset({"cmd": self.config.cmd, "max_seconds": self.config.seconds})
        agent.reset(env_obs, config={})

        mapper = _build_mapper(profile)

        interval = 1.0 / max(1e-3, float(self.config.capture_hz))
        last_capture = 0.0
        last_save = 0.0
        last_change = time.time()
        last_action_time = None
        stable_count = 0
        prev_frame = None

        start = time.perf_counter()
        done = False
        done_reason = None

        video_frames_dir = artifacts.screens_dir / "video_frames"
        if self.config.record_video:
            video_frames_dir.mkdir(parents=True, exist_ok=True)

        step_index = 0
        while not done:
            now = time.perf_counter()
            if now - last_capture < interval:
                time.sleep(max(0.0, interval - (now - last_capture)))
            last_capture = time.perf_counter()

            frame = self.capture.grab()
            diff_score = frame_diff_score(prev_frame, frame) if frame else 1.0
            frame_hash = frame.hash if frame else None

            frame_changed = diff_score >= self.config.change_threshold
            if frame_changed:
                last_change = time.time()

            if frame is None:
                stable = True
            else:
                if prev_frame and frame_hash == prev_frame.hash and diff_score <= self.config.stable_diff_threshold:
                    stable_count += 1
                else:
                    stable_count = 0
                stable = stable_count >= max(1, int(self.config.stable_frames))

            obs = {
                "t": time.time(),
                "frame_hash": frame_hash,
                "frame_diff": diff_score,
                "frame_stable": stable,
            }

            action = ActionGamepadV1()
            if stable:
                action = ActionGamepadV1.from_dict(agent.act(obs))

            primitives = _map_action(mapper, action, profile)
            serialized = serialize_primitives(primitives)

            if serialized:
                last_action_time = time.time()

            obs, env_done, env_info = self.env.step(serialized, backend=self.config.backend, dry_run=self.config.dry_run)

            if frame and self.capture and self.capture._tools:
                if (time.time() - last_save) >= self.config.save_every_seconds:
                    last_save = time.time()
                    self.capture.save_png(frame, artifacts.screens_dir / f"step_{step_index:04d}.png")
                if frame_changed:
                    self.capture.save_png(frame, artifacts.screens_dir / f"change_{step_index:04d}.png")
                if self.config.record_video:
                    self.capture.save_png(frame, video_frames_dir / f"frame_{step_index:06d}.png")

            info = {
                "frame_hash": frame_hash,
                "frame_diff": diff_score,
                "frame_changed": frame_changed,
                "frame_stable": stable,
                "backend": self.config.backend,
                "profile": profile_name,
            }

            title_match = _success_title_match(self.config.success_title)
            if title_match:
                info["success_title_match"] = True
            hash_match = bool(self.config.success_hashes and frame_hash in self.config.success_hashes)
            if hash_match:
                info["success_hash_match"] = True
            ocr_match = _success_ocr_match(frame, self.config.success_ocr)
            if ocr_match:
                info["success_ocr_match"] = True
            success_now = title_match or hash_match or ocr_match

            step = TraceStep(
                t=obs.get("t", time.time()),
                obs_summary={
                    "frame_hash": frame_hash,
                    "frame_diff": diff_score,
                    "frame_stable": stable,
                },
                action={"type": "gamepad_v1", **action.to_dict()},
                events=[],
                done=env_done,
                info=info,
                primitives=serialized,
                profile={"name": profile_name, "version": profile_version},
                input_backend=self.config.backend,
            )
            trace_writer.append(step)
            steps.append(step)

            if success_now:
                done = True
                done_reason = "success"
                break

            if env_done:
                done = True
                done_reason = env_info.get("done_reason") if isinstance(env_info, dict) else "process_exited"
                break

            if last_action_time and (time.time() - last_change) > self.config.max_stuck_seconds:
                done = True
                done_reason = "stuck"
                break

            if (time.perf_counter() - start) > self.config.seconds:
                done = True
                done_reason = "max_seconds"
                break

            prev_frame = frame
            step_index += 1

        trace_writer.close()
        self.env.close()

        stuck, stuck_seconds = detect_stuck(steps, max_stuck_seconds=self.config.max_stuck_seconds)
        success = detect_success(steps)

        reasons: list[str] = []
        passed = False
        if success:
            passed = True
            reasons.append("success")
        elif stuck:
            reasons.append(f"stuck_{int(stuck_seconds)}s")
        if done_reason:
            reasons.append(done_reason)
        if not reasons:
            reasons.append("incomplete")

        if not passed and stuck and frame:
            self.capture.save_png(frame, artifacts.screens_dir / "fail.png")

        if self.config.record_video:
            _encode_video(video_frames_dir, artifacts.video_path, fps=max(1, int(self.config.capture_hz)))

        metrics = compute_metrics(steps)
        metrics["longest_stable_seconds"] = max(metrics.get("longest_stable_seconds", 0.0), stuck_seconds)

        outcome = {"pass": passed, "reasons": reasons, "metrics": metrics}
        bundle = TraceBundle(
            metadata=metadata,
            steps=steps,
            artifacts={
                "trace": artifacts.trace_path.as_posix(),
                "report_json": artifacts.report_json.as_posix(),
                "report_md": artifacts.report_md.as_posix(),
                "logs": artifacts.logs_txt.as_posix(),
                "screens": artifacts.screens_dir.as_posix(),
                "video": artifacts.video_path.as_posix() if artifacts.video_path.exists() else None,
            },
            outcome=outcome,
        )
        write_report(artifacts, bundle, metrics)

        logger.info("run_id: %s", run_id)
        logger.info("out_dir: %s", artifacts.run_dir.as_posix())
        logger.info("result: %s", "pass" if passed else "fail")

        return {
            "run_id": run_id,
            "out_dir": artifacts.run_dir.as_posix(),
            "passed": passed,
            "reasons": reasons,
        }


def _build_mapper(profile: dict[str, Any]):
    if profile.get("touch") is not None:
        return ProfileMapperV1(profile)
    if profile.get("keyboard") is not None:
        return KeyMapperV1(profile)
    return None


def _map_action(mapper, action: ActionGamepadV1, profile: dict[str, Any]):
    if mapper is None:
        return []
    if hasattr(mapper, "map_action"):
        if profile.get("touch") is not None:
            return mapper.map_action(action, screen_size=(1920, 1080))
        return mapper.map_action(action)
    return []


def _encode_video(frames_dir: Path, output: Path, fps: int) -> None:
    if not frames_dir.exists():
        return
    if not shutil.which("ffmpeg"):
        return
    input_pattern = (frames_dir / "frame_%06d.png").as_posix()
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            str(fps),
            "-i",
            input_pattern,
            "-pix_fmt",
            "yuv420p",
            output.as_posix(),
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _success_title_match(target: str | None) -> bool:
    if not target:
        return False
    title = _active_window_title()
    if not title:
        return False
    return target.lower() in title.lower()


def _success_ocr_match(frame, target: str | None) -> bool:
    if not target or frame is None:
        return False
    try:  # pragma: no cover - optional
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore

        image = Image.frombytes("RGB", (frame.width, frame.height), frame.rgb)
        text = pytesseract.image_to_string(image)
        return target.lower() in text.lower()
    except Exception:
        return False


def _active_window_title() -> str | None:
    if not shutil.which("xdotool"):
        return None
    try:
        result = subprocess.run(
            ["xdotool", "getactivewindow", "getwindowname"],
            check=False,
            capture_output=True,
            text=True,
        )
        title = result.stdout.strip()
        return title if title else None
    except Exception:
        return None
