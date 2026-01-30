import os
import sys
from pathlib import Path

import pytest

from readyplayer1.computer_use.runner import ComputerUseRunner, CURunConfig
from readyplayer1.agents.scripted.nav_smoke import NavSmokeAgent


def test_cu_runner_integration(tmp_path):
    if os.getenv("RUN_CU_INTEGRATION") != "1":
        pytest.skip("integration test disabled")
    if not os.getenv("DISPLAY"):
        pytest.skip("no DISPLAY for GUI")

    app_path = Path(__file__).parent / "fixtures" / "cu_dummy_app.py"
    cmd = f"{sys.executable} {app_path.as_posix()}"

    config = CURunConfig(
        cmd=cmd,
        profile_path="profiles/desktop_keyboard_wasd.yaml",
        backend="noop",
        seconds=3,
        out_dir=tmp_path.as_posix(),
        capture_hz=2.0,
        save_every_seconds=1.0,
        change_threshold=0.05,
        stable_frames=1,
        max_stuck_seconds=2.0,
        dry_run=True,
    )
    runner = ComputerUseRunner(config)
    agent = NavSmokeAgent()
    result = runner.run(agent)

    run_dir = Path(result["out_dir"])
    assert run_dir.exists()
    assert (run_dir / "trace.jsonl").exists()
    assert (run_dir / "report.md").exists()
    assert (run_dir / "screens").exists()
