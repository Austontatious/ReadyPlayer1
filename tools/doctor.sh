#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python - <<'PY'
import importlib
import sys

print("ReadyPlayer1 doctor")
print("python:", sys.version.split()[0])

def check(name):
    try:
        importlib.import_module(name)
        print(f"{name}: ok")
    except Exception:
        print(f"{name}: missing")

check("subsim")
check("mss")
check("pynput")
check("cv2")
check("openai")
PY
