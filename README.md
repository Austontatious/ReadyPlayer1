# ReadyPlayer1

ReadyPlayer1 is an agentic playtester framework for games and interactive apps. It runs fast, deterministic, in-process playtests today and grows into computer-use, pixel+input playtesting for black-box apps.

## 30-second quickstart
```bash
cd /mnt/data/ReadyPlayer1
python -m venv .venv
source .venv/bin/activate
pip install -e .

r1 doctor
r1 subsim run --seed 7 --ticks 300 --agent baseline --out runs/
```

## Subsim example run
```bash
r1 subsim run --seed 7 --ticks 2000 --agent baseline --out runs/
```
Expected output includes a run ID and an output directory, for example:
```
run_id: 20250130T120000Z-abc123
out_dir: runs/20250130T120000Z-abc123
result: pass
```

## What artifacts are generated
Each run writes to `runs/<run_id>/`:
- `trace.jsonl` (streaming trace steps)
- `report.json` (full trace bundle + metrics)
- `report.md` (human summary)
- `logs.txt`
- `screens/` and `video.mp4` (optional for computer-use)

## Controller Layer
ReadyPlayer1 exposes a canonical gamepad action space (`ActionGamepadV1`) that can be mapped to
touch or keyboard primitives via profiles. Profiles use normalized coordinates (0..1) for
resolution independence.

Validate a profile:
```bash
python -m readyplayer1.cli controller validate-profile profiles/generic_mobile_dualstick.yaml
```

Preview an action mapping:
```bash
python -m readyplayer1.cli controller preview \
  --profile profiles/generic_mobile_dualstick.yaml \
  --action '{"buttons":["A"],"left_stick":{"x":-0.7,"y":0.7},"duration_ms":120}'
```

Example profile (touch):
```yaml
profile_name: "Generic Mobile Dual Stick"
version: 1
touch:
  left_stick_region: {x0: 0.08, y0: 0.60, x1: 0.32, y1: 0.92}
  right_stick_region: {x0: 0.68, y0: 0.60, x1: 0.92, y1: 0.92}
  buttons:
    A: {x: 0.88, y: 0.78}
```

## Black-box mode (computer-use)
ReadyPlayer1 can run scripted playtests against any desktop app by capturing frames and injecting input.

Backend notes:
- **pynput** works on most desktops (X11/Wayland)
- **xdotool** works on X11 only
- Use `r1 cu doctor` to check your environment

Example:
```bash
r1 cu run --cmd "python -m subsim" \
  --agent nav_smoke \
  --profile profiles/desktop_keyboard_wasd.yaml \
  --backend pynput \
  --seconds 20 \
  --save-every-seconds 2
```

Artifacts:
- `runs/<id>/screens/step_*.png` (interval)
- `runs/<id>/screens/change_*.png` (visual changes)
- `runs/<id>/report.md` (pass/fail + reasons)

### Emulator targets
For Android emulators or scrcpy windows, run the emulator normally and point `--cmd` at the emulator
launcher. Many emulators map keyboard keys to taps, so keyboard profiles work as a first pass.

## Roadmap
1. In-process harnesses (today)
2. Computer-use (pixels + input) drivers and agents
3. Mobile-first playtesting and remote device orchestration

## Notes
- No secrets are committed. Use `.env` locally.
- `references/` is gitignored and populated by `tools/import_references.sh`.
