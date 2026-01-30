"""Report generation."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..core.artifacts import RunArtifacts
from ..traces.trace import TraceBundle


def write_report(artifacts: RunArtifacts, bundle: TraceBundle, metrics: dict[str, Any]) -> None:
    report = bundle.to_dict()
    report_outcome = report.get("outcome", {})
    report_outcome["metrics"] = metrics
    report["outcome"] = report_outcome

    artifacts.run_dir.mkdir(parents=True, exist_ok=True)
    artifacts.report_json.write_text(json.dumps(report, indent=2, ensure_ascii=True), encoding="utf-8")

    md = _render_markdown(report)
    artifacts.report_md.write_text(md, encoding="utf-8")


def _render_markdown(report: dict[str, Any]) -> str:
    metadata = report.get("metadata", {})
    outcome = report.get("outcome", {})
    metrics = outcome.get("metrics", {})
    steps = report.get("steps", []) or []

    action_hist = _action_histogram(steps)
    screenshots = _extract_screens(report)

    lines = [
        "# ReadyPlayer1 Report",
        "",
        "## Summary",
        f"run_id: {metadata.get('run_id')}",
        f"agent: {metadata.get('agent_id')}",
        f"harness: {metadata.get('harness_type')}",
        f"timestamp: {metadata.get('timestamp')}",
        f"backend: {metadata.get('env', {}).get('backend')}",
        f"profile: {metadata.get('env', {}).get('profile')} (v{metadata.get('env', {}).get('profile_version')})",
        "",
        f"result: {'pass' if outcome.get('pass') else 'fail'}",
        f"reasons: {', '.join(outcome.get('reasons', []))}",
        "",
        "## Metrics",
    ]
    for key, value in metrics.items():
        lines.append(f"- {key}: {value}")

    lines.append("")
    lines.append("## Action Histogram")
    if action_hist:
        for key, value in sorted(action_hist.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"- {key}: {value}")
    else:
        lines.append("- (none)")

    lines.append("")
    lines.append("## Screenshots")
    if screenshots:
        for item in screenshots:
            lines.append(f"- {item}")
    else:
        lines.append("- (none)")

    lines.append("")
    lines.append("## Last 20 Steps")
    excerpt = steps[-20:] if len(steps) > 20 else steps
    if not excerpt:
        lines.append("- (none)")
    else:
        for step in excerpt:
            action = step.get("action", {})
            prims = step.get("primitives") or []
            lines.append(f"- t={step.get('t')} action={action} primitives={len(prims)}")

    return "\n".join(lines) + "\n"


def _action_histogram(steps: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for step in steps:
        action = step.get("action", {}) or {}
        buttons = action.get("buttons") if isinstance(action, dict) else None
        if isinstance(buttons, list):
            for button in buttons:
                counts[str(button)] = counts.get(str(button), 0) + 1
    return counts


def _extract_screens(report: dict[str, Any]) -> list[str]:
    artifacts = report.get("artifacts", {}) or {}
    screens_dir = artifacts.get("screens")
    if not screens_dir:
        return []
    try:
        path = Path(screens_dir)
        if not path.exists():
            return []
        return sorted(p.name for p in path.iterdir() if p.is_file())
    except Exception:
        return []
