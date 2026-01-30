"""Deterministic runner for in-process harnesses."""
from __future__ import annotations

import platform
import time
from pathlib import Path
from typing import Any

from ...core.artifacts import RunArtifacts
from ...core.logging import init_logging, get_logger
from ...core.time import new_run_id, utc_now_iso
from ...traces.trace import TraceWriter, TraceStep, TraceBundle, summarize_obs, normalize_action
from ...eval.metrics import compute_metrics
from ...eval.reports import write_report


class RunResult(dict):
    pass


def run_deterministic(
    harness,
    agent,
    *,
    ticks: int,
    seed: int,
    out_dir: str,
    harness_type: str,
    agent_id: str,
    config: dict[str, Any] | None = None,
    run_id: str | None = None,
    max_seconds: float | None = None,
    verbose: bool = False,
) -> RunResult:
    run_id = run_id or new_run_id(harness_type)
    artifacts = RunArtifacts(Path(out_dir), run_id)
    artifacts.ensure()

    logger = init_logging(artifacts.run_dir, verbose=verbose)

    metadata = {
        "run_id": run_id,
        "timestamp": utc_now_iso(),
        "agent_id": agent_id,
        "harness_type": harness_type,
        "seed": seed,
        "env": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
    }

    trace_writer = TraceWriter(artifacts.trace_path, metadata)
    steps: list[TraceStep] = []

    cfg = config or {}
    stuck_limit = int(cfg.get("stuck_limit", 300))
    stuck_count = 0
    last_summary = None
    done_reason = None
    error: Exception | None = None

    start_time = time.perf_counter()

    try:
        obs = harness.reset(seed=seed, config=cfg)
        agent.reset(obs, config=cfg)

        for idx in range(ticks):
            action = agent.act(obs)
            obs, events, done, info = harness.step(action)
            summary = summarize_obs(dict(obs))
            step = TraceStep(
                t=obs.get("t", idx),
                obs_summary=summary,
                action=normalize_action(action),
                events=events,
                done=done,
                info=info,
            )
            trace_writer.append(step)
            steps.append(step)

            if summary == last_summary:
                stuck_count += 1
            else:
                stuck_count = 0
                last_summary = summary

            if done:
                done_reason = info.get("done_reason") if isinstance(info, dict) else None
                break

            if stuck_limit and stuck_count >= stuck_limit:
                done_reason = "stuck"
                break

            if max_seconds is not None and (time.perf_counter() - start_time) > max_seconds:
                done_reason = "max_seconds"
                break
    except Exception as exc:  # pragma: no cover - defensive
        error = exc
        logger.exception("Run failed")
    finally:
        trace_writer.close()
        harness.close()

    metrics = compute_metrics(steps)

    passed = False
    reasons: list[str] = []
    if error:
        reasons.append(f"exception: {error}")
    elif done_reason == "objective_complete":
        passed = True
        reasons.append("objective_complete")
    elif done_reason:
        reasons.append(done_reason)

    # Heuristic: if last step indicates COMPLETE, mark as pass.
    if not passed and steps:
        last_info = steps[-1].info or {}
        objective = last_info.get("objective") or {}
        if isinstance(objective, dict) and objective.get("stage") == "COMPLETE":
            passed = True
            reasons.append("objective_complete")

    if not reasons:
        reasons.append("incomplete")

    outcome = {
        "pass": passed,
        "reasons": reasons,
        "metrics": metrics,
    }

    bundle = TraceBundle(
        metadata=metadata,
        steps=steps,
        artifacts={
            "trace": artifacts.trace_path.as_posix(),
            "report_json": artifacts.report_json.as_posix(),
            "report_md": artifacts.report_md.as_posix(),
            "logs": artifacts.logs_txt.as_posix(),
        },
        outcome=outcome,
    )

    write_report(artifacts, bundle, metrics)

    result = RunResult(
        run_id=run_id,
        out_dir=artifacts.run_dir.as_posix(),
        passed=passed,
        reasons=reasons,
    )
    logger.info("run_id: %s", run_id)
    logger.info("out_dir: %s", artifacts.run_dir.as_posix())
    logger.info("result: %s", "pass" if passed else "fail")
    return result
