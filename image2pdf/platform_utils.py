"""Cross-platform utilities: application config directory."""
from __future__ import annotations

import os
import sys
from pathlib import Path

_APP_DIR_NAME = "Image2PDF"


def config_dir() -> Path:
    """Directory for user application data (persisted state)."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:  # Linux / other
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / _APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path
