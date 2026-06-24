"""Supported image formats."""
from __future__ import annotations

import os

# Extensions supported by Pillow out of the box (lowercase, with dot).
SUPPORTED_EXTS: set[str] = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def is_supported(path) -> bool:
    """Does the path look like a supported image (by extension)?"""
    return os.path.splitext(str(path))[1].lower() in SUPPORTED_EXTS


def pywebview_file_types() -> tuple[str, ...]:
    """Format filter for webview.create_file_dialog (format "Label (*.ext;*.ext)")."""
    patterns = ";".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTS))
    return (f"Images ({patterns})", "All files (*.*)")
