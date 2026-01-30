"""Config and environment helpers."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


def load_env(path: Optional[str] = None) -> None:
    """Load .env from the repo root or a provided path. No-op if missing."""
    if path:
        load_dotenv(path, override=False)
        return
    cwd = Path.cwd()
    env_path = cwd / ".env"
    if env_path.exists():
        load_dotenv(env_path.as_posix(), override=False)


def env(key: str, default: Optional[str] = None) -> Optional[str]:
    return os.getenv(key, default)


def bool_env(key: str, default: bool = False) -> bool:
    raw = os.getenv(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}
