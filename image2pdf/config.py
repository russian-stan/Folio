"""Constants and defaults for Folio."""
from __future__ import annotations

# Page dimensions in millimetres (portrait orientation: width, height).
PAGE_SIZES_MM: dict[str, tuple[float, float]] = {
    "A4": (210.0, 297.0),
    "A3": (297.0, 420.0),
    "Letter": (215.9, 279.4),
    "Legal": (215.9, 355.6),
}

# Special page-size value: page matches the image dimensions.
PAGE_SIZE_FIT = "fit"

# Page-size choices exposed to the user (fixed sizes + fit-to-image).
PAGE_SIZE_CHOICES: list[str] = list(PAGE_SIZES_MM.keys()) + [PAGE_SIZE_FIT]

ORIENTATIONS: list[str] = ["portrait", "landscape"]

# Human-readable orientation labels for the UI.
ORIENTATION_LABELS: dict[str, str] = {"portrait": "Portrait", "landscape": "Landscape"}

# Image scaling modes on the page.
SCALING_MODES: dict[str, str] = {
    "contain": "Fit to page",
    "cover": "Fill page",
    "stretch": "Stretch to page",
    "actual": "Original size",
}

# Conversion defaults.
DEFAULT_OUTPUT_NAME = "output.pdf"
DEFAULT_QUALITY = 90          # 0..100, used by the quality path
DEFAULT_MARGIN_MM = 0.0
DEFAULT_DPI = 300
DEFAULT_PAGE_SIZE = PAGE_SIZE_FIT
DEFAULT_ORIENTATION = "portrait"
DEFAULT_SCALING = "contain"

# Thumbnail size in the image list (px).
THUMBNAIL_SIZE = 60

# DPI for preview-panel rendering (speed/sharpness trade-off).
PREVIEW_DPI = 110

# Target-size compression default (MB).
DEFAULT_TARGET_MB = 5.0

# Persisted app state filename (inside config_dir()).
STATE_FILENAME = "state.json"

# Appearance themes.
APPEARANCE_MODES = ["System", "Dark", "Light"]
DEFAULT_APPEARANCE = "Dark"

# Unit conversion factor.
MM_TO_PT = 72.0 / 25.4


def mm_to_pt(mm: float) -> float:
    return mm * MM_TO_PT


def mm_to_px(mm: float, dpi: int) -> int:
    return int(round(mm * dpi / 25.4))
