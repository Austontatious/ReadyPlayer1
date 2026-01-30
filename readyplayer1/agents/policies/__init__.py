"""Policy registry."""
from __future__ import annotations

from .baseline import BaselineAgent

POLICIES = {
    "baseline": BaselineAgent,
}

__all__ = ["POLICIES", "BaselineAgent"]
