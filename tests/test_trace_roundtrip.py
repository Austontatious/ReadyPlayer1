from readyplayer1.traces.trace import TraceWriter, TraceStep, read_trace_jsonl


def test_trace_roundtrip(tmp_path):
    path = tmp_path / "trace.jsonl"
    writer = TraceWriter(path, {"run_id": "roundtrip", "agent_id": "baseline", "harness_type": "test", "seed": 1, "env": {}})
    writer.append(TraceStep(t=0, obs_summary={"a": 1}, action={"b": 2}, events=[]))
    writer.append(TraceStep(t=1, obs_summary={"a": 2}, action={"b": 3}, events=[]))
    writer.close()

    meta, steps = read_trace_jsonl(path)
    assert meta["run_id"] == "roundtrip"
    assert len(steps) == 2
    assert steps[1].obs_summary["a"] == 2
