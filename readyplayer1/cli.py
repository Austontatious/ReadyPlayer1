"""CLI for ReadyPlayer1."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .core.config import load_env
from .core.time import new_run_id, utc_now_iso
from .core.artifacts import RunArtifacts
from .core.logging import init_logging
from .controller.action import ActionGamepadV1
from .controller.mapping import ProfileMapperV1
from .controller.mapping_keys import KeyMapperV1
from .controller.primitives import serialize_primitives
from .controller.profiles import load_profile, profile_name_version
from .harness.adapters.subsim import SubsimHarness
from .harness.runners.deterministic import run_deterministic
from .agents.policies import POLICIES
from .agents.scripted.nav_smoke import NavSmokeAgent
from .computer_use.runner import ComputerUseRunner, CURunConfig


def main() -> None:
    load_env()

    parser = argparse.ArgumentParser(prog="r1")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="environment checks")

    controller_parser = sub.add_parser("controller", help="controller tools")
    controller_sub = controller_parser.add_subparsers(dest="subcommand")
    controller_validate = controller_sub.add_parser("validate-profile", help="validate controller profile")
    controller_validate.add_argument("profile", type=str)
    controller_preview = controller_sub.add_parser("preview", help="preview mapping")
    controller_preview.add_argument("--profile", required=True, type=str)
    controller_preview.add_argument("--action", required=True, type=str, help="JSON action payload")

    subsim_parser = sub.add_parser("subsim", help="subsim harness")
    subsim_sub = subsim_parser.add_subparsers(dest="subcommand")

    subsim_run = subsim_sub.add_parser("run", help="run deterministic subsim")
    subsim_run.add_argument("--seed", type=int, default=7)
    subsim_run.add_argument("--ticks", type=int, default=300)
    subsim_run.add_argument("--agent", type=str, default="baseline")
    subsim_run.add_argument("--out", type=str, default="runs")
    subsim_run.add_argument("--subsim-path", type=str, default=None)

    subsim_trace = subsim_sub.add_parser("trace", help="write subsim trace")
    subsim_trace.add_argument("--seed", type=int, default=7)
    subsim_trace.add_argument("--ticks", type=int, default=300)
    subsim_trace.add_argument("--agent", type=str, default="baseline")
    subsim_trace.add_argument("--out", type=str, default="runs")
    subsim_trace.add_argument("--subsim-path", type=str, default=None)

    cu_parser = sub.add_parser("cu", help="computer-use")
    cu_sub = cu_parser.add_subparsers(dest="subcommand")
    cu_run = cu_sub.add_parser("run", help="run computer-use smoke")
    cu_run.add_argument("--cmd", type=str, required=True)
    cu_run.add_argument("--agent", type=str, default="nav_smoke")
    cu_run.add_argument("--seconds", type=int, default=60)
    cu_run.add_argument("--out", type=str, default="runs")
    cu_run.add_argument("--profile", type=str, required=True)
    cu_run.add_argument("--backend", type=str, default="noop", choices=["noop", "pynput", "xdotool"])
    cu_run.add_argument("--dry-run", action="store_true")
    cu_run.add_argument("--capture-hz", type=float, default=6.0)
    cu_run.add_argument("--save-every-seconds", type=float, default=2.0)
    cu_run.add_argument("--change-threshold", type=float, default=0.12)
    cu_run.add_argument("--stable-frames", type=int, default=2)
    cu_run.add_argument("--max-stuck-seconds", type=float, default=20.0)
    cu_run.add_argument("--success-title", type=str, default=None)
    cu_run.add_argument("--success-ocr", type=str, default=None)
    cu_run.add_argument("--success-hash", action="append", default=[])
    cu_run.add_argument("--record-video", action="store_true")

    cu_doctor = cu_sub.add_parser("doctor", help="computer-use environment checks")

    args = parser.parse_args()

    if args.command == "doctor":
        _cmd_doctor()
        return
    if args.command == "controller" and args.subcommand in {"validate-profile", "preview"}:
        _cmd_controller(args)
        return
    if args.command == "subsim" and args.subcommand in {"run", "trace"}:
        _cmd_subsim(args)
        return
    if args.command == "cu" and args.subcommand == "doctor":
        _cmd_cu_doctor()
        return
    if args.command == "cu" and args.subcommand == "run":
        _cmd_cu(args)
        return

    parser.print_help()
    sys.exit(1)


def _cmd_doctor() -> None:
    print("ReadyPlayer1 doctor")
    print(f"python: {sys.version.split()[0]}")

    subsim_ok = SubsimHarness.is_available()
    print(f"subsim: {'ok' if subsim_ok else 'missing'}")

    for pkg in ("mss", "pynput", "opencv-python", "openai"):
        try:
            __import__(pkg.replace("-", "_"))
            status = "ok"
        except Exception:
            status = "missing"
        print(f"{pkg}: {status}")


def _cmd_controller(args: argparse.Namespace) -> None:
    if args.subcommand == "validate-profile":
        profile = load_profile(args.profile)
        name, version = profile_name_version(profile)
        print(f"valid: {name} (v{version})")
        return

    if args.subcommand == "preview":
        profile = load_profile(args.profile)
        raw_action = json.loads(args.action)
        action = ActionGamepadV1.from_dict(raw_action)

        primitives = _map_action_to_primitives(profile, action)
        print(json.dumps(serialize_primitives(primitives), indent=2))
        return


def _cmd_subsim(args: argparse.Namespace) -> None:
    policy_cls = POLICIES.get(args.agent)
    if not policy_cls:
        raise SystemExit(f"Unknown agent: {args.agent}")

    harness = SubsimHarness(subsim_path=args.subsim_path)
    agent = policy_cls()

    result = run_deterministic(
        harness,
        agent,
        ticks=args.ticks,
        seed=args.seed,
        out_dir=args.out,
        harness_type="subsim",
        agent_id=args.agent,
        config={"subsim_path": args.subsim_path} if args.subsim_path else {},
    )

    _print_result(result)


def _cmd_cu(args: argparse.Namespace) -> None:
    agent = NavSmokeAgent()
    config = CURunConfig(
        cmd=args.cmd,
        profile_path=args.profile,
        backend=args.backend,
        seconds=args.seconds,
        out_dir=args.out,
        capture_hz=args.capture_hz,
        save_every_seconds=args.save_every_seconds,
        change_threshold=args.change_threshold,
        stable_frames=args.stable_frames,
        max_stuck_seconds=args.max_stuck_seconds,
        success_title=args.success_title,
        success_ocr=args.success_ocr,
        success_hashes=args.success_hash or [],
        dry_run=args.dry_run,
        record_video=args.record_video,
    )
    runner = ComputerUseRunner(config)
    result = runner.run(agent)
    _print_result(result)


def _cmd_cu_doctor() -> None:
    import os
    import shutil

    print("ReadyPlayer1 CU doctor")
    display = os.getenv("DISPLAY")
    wayland = os.getenv("WAYLAND_DISPLAY")
    print(f"DISPLAY: {display or 'none'}")
    print(f"WAYLAND_DISPLAY: {wayland or 'none'}")

    def check_import(name: str) -> str:
        try:
            __import__(name)
            return "ok"
        except Exception:
            return "missing"

    print(f"mss: {check_import('mss')}")
    print(f"pynput: {check_import('pynput')}")
    print(f"ffmpeg: {'ok' if shutil.which('ffmpeg') else 'missing'}")
    print(f"xdotool: {'ok' if shutil.which('xdotool') else 'missing'}")

    recommended = "pynput" if check_import("pynput") == "ok" else "xdotool"
    if wayland and not display:
        recommended = "pynput"
    print(f"recommended backend: {recommended}")


def _print_result(result: dict) -> None:
    print(f"run_id: {result.get('run_id')}")
    print(f"out_dir: {result.get('out_dir')}")
    print(f"result: {'pass' if result.get('passed') else 'fail'}")


def _map_action_to_primitives(profile: dict, action: ActionGamepadV1):
    if profile.get("touch") is not None:
        mapper = ProfileMapperV1(profile)
        return mapper.map_action(action, screen_size=(1920, 1080))
    if profile.get("keyboard") is not None:
        mapper = KeyMapperV1(profile)
        return mapper.map_action(action)
    return []
