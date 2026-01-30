# QA Runbook

## Subsim in-process smoke
1. Run: `r1 subsim run --seed 7 --ticks 300 --agent baseline --out runs/`
2. Verify output prints run_id, out_dir, result
3. Confirm artifacts exist:
   - `runs/<run_id>/trace.jsonl`
   - `runs/<run_id>/report.json`
   - `runs/<run_id>/report.md`
   - `runs/<run_id>/logs.txt`

## Verify subsim completes a loop
- Increase ticks to 2000 and ensure no crash:
  `r1 subsim run --seed 7 --ticks 2000 --agent baseline --out runs/`

## Computer-use smoke (optional)
1. Run: `r1 cu run --cmd "python -m subsim" --agent nav_smoke --profile profiles/desktop_keyboard_wasd.yaml --backend pynput --seconds 30 --save-every-seconds 2`
2. Verify a capture loop starts and logs activity
3. Confirm artifacts:
   - `runs/<run_id>/screens/step_*.png`
   - `runs/<run_id>/report.md`
