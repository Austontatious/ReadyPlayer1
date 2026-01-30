"""Time helpers."""
from __future__ import annotations

from datetime import datetime, timezone
import uuid


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id(prefix: str | None = None) -> str:
    ts = utc_now().strftime("%Y%m%dT%H%M%SZ")
    suffix = uuid.uuid4().hex[:6]
    if prefix:
        return f"{ts}-{prefix}-{suffix}"
    return f"{ts}-{suffix}"
