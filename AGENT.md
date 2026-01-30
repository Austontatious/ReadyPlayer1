# ReadyPlayer1 Agent Guide

## What this is
ReadyPlayer1 is an agentic playtester framework for games and interactive apps. It supports:
- In-process deterministic harnesses (fast, CI-friendly)
- Computer-use playtests (pixels + input)
- Replayable reports (traces, artifacts, metrics)

## What counts as done
- Core harness + trace system runs locally with no API keys
- Subsim in-process adapter can run a deterministic playtest
- CLI emits run_id, output directory, and pass/fail summary
- Tests pass in CI (computer-use tests skipped by default)
- references/ stays gitignored and is populated only by tools/import_references.sh

## Commands
- Doctor: `r1 doctor`
- Subsim run: `r1 subsim run --seed 7 --ticks 2000 --agent baseline --out runs/`
- Tests: `pytest`

## Architecture map
- `readyplayer1/core/` config, logging, time, artifacts, schema
- `readyplayer1/harness/` in-process harness interface + adapters + runners
- `readyplayer1/agents/` policies (baseline) + scripted agents
- `readyplayer1/computer_use/` pixel+input framework (stubs)
- `readyplayer1/traces/` trace format + replay + video glue
- `readyplayer1/eval/` metrics, validators, reports
- `tools/` scripts for references + environment checks

## No secrets committed
- Never commit `.env` or tokens
- `.env.example` is safe and required
- `references/` is gitignored

## Add a new harness adapter
1. Implement `HarnessBase` in `readyplayer1/harness/adapters/<name>.py`
2. Provide `reset`, `step`, `render`, `close`
3. Map native game actions/obs into ReadyPlayer1 `Action`/`Obs`
4. Add a smoke test under `tests/`
5. Wire into CLI command

## Add a new agent policy
1. Implement `AgentPolicy` in `readyplayer1/agents/policies/<name>.py`
2. Update the policy registry in `readyplayer1/agents/policies/__init__.py`
3. Add a unit test for basic behavior

## Regenerate goldens (future)
- Run `r1 subsim trace --seed <seed> --ticks <n> --out runs/` and copy
  `runs/<run_id>/trace.jsonl` into the golden location.
- Update `PROJECT_MEMORY.md` with the new golden reference.
