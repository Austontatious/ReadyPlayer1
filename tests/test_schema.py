from readyplayer1.core.schema import validate_trace_v1
from readyplayer1.traces.trace import TraceBundle, TraceStep


def test_trace_schema():
    bundle = TraceBundle(
        metadata={
            "run_id": "test",
            "timestamp": "2026-01-30T00:00:00Z",
            "agent_id": "baseline",
            "harness_type": "subsim",
            "seed": 7,
            "env": {},
        },
        steps=[
            TraceStep(
                t=0,
                obs_summary={"objective": {"stage": "LOCATE"}},
                action={"heading_deg": 0.0},
                events=[],
            )
        ],
        artifacts={},
        outcome={"pass": True, "reasons": ["test"], "metrics": {}},
    )
    errors = validate_trace_v1(bundle.to_dict())
    assert errors == []
