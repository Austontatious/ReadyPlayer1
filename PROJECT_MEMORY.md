# PROJECT_MEMORY

## Day 0 (2026-01-30)
### Current state
- Repo scaffold created with core runtime, CLI, tests, and CI workflow.
- Subsim in-process harness and baseline policy wired for deterministic runs.
- Computer-use stubs and reference import tooling added.

### Decisions
- Trace format: ReadyPlayer1 Trace v1 (metadata + steps + artifacts + outcome)
- Harness API: reset/step/render/close
- Priority: in-process deterministic harnesses first
 - JSONL trace stream with meta + step records

### Next steps
- Run tools/import_references.sh to pull reference repos
- Expand computer-use env (screen capture + input reliability)
- Add golden trace comparisons
- Refine subsim policy and objective metrics

## 2026-01-30 — Controller Layer v1
- Implemented ActionGamepadV1 schema + clamp + serialization.
- Added controller primitives, profile loader, and touch/keyboard mappers.
- Integrated controller actions + primitives into CU trace steps with backend metadata.
- Added controller CLI validate/preview commands and sample profiles.
- Tests + CI updated; noop backend supports dry-run.

## 2026-01-30 — MVP Home Stretch (Computer-use)
- Implemented CU runner with capture hashing, stability gating, stuck detection, and pass/fail reasons.
- Added real input backends (pynput + xdotool fallback) and CU doctor diagnostics.
- Keyframe screenshots + optional video encoding with ffmpeg.
- Report generator expanded with summaries, metrics, action histogram, and screenshot list.
- Black-box mode documented with emulator notes.
