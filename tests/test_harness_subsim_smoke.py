import os
from pathlib import Path

import pytest

from readyplayer1.harness.adapters.subsim import SubsimHarness
from readyplayer1.agents.policies.baseline import BaselineAgent
from readyplayer1.harness.runners.deterministic import run_deterministic


def _find_subsim_path():
    env_path = os.getenv("SUBSIM_PATH")
    if env_path:
        return env_path
    default = Path("/mnt/data/subsim")
    if default.exists():
        return default.as_posix()
    return None


def test_subsim_smoke(tmp_path):
    subsim_path = _find_subsim_path()
    if not SubsimHarness.is_available(subsim_path=subsim_path):
        pytest.skip("subsim not available")

    harness = SubsimHarness(subsim_path=subsim_path)
    agent = BaselineAgent()
    result = run_deterministic(
        harness,
        agent,
        ticks=200,
        seed=7,
        out_dir=tmp_path.as_posix(),
        harness_type="subsim",
        agent_id="baseline",
        config={"subsim_path": subsim_path, "stuck_limit": 9999},
    )
    assert "run_id" in result
