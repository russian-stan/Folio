"""Persist and restore application state between runs (JSON)."""
from __future__ import annotations

import json

from . import config
from .platform_utils import config_dir


def _state_path():
    return config_dir() / config.STATE_FILENAME


def save(data: dict) -> None:
    """Write arbitrary state (settings, theme, etc.) to disk."""
    try:
        _state_path().write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception:
        # State persistence must never prevent the app from closing.
        pass


def load() -> dict:
    """Load persisted state; returns an empty dict if the file is missing or corrupt."""
    path = _state_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}
