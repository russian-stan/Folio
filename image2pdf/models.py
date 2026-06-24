"""Application data models."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path

from . import config


@dataclass
class ImageItem:
    """A single image in the conversion list."""

    path: Path
    rotation: int = 0  # user-applied clockwise rotation: 0 / 90 / 180 / 270
    orientation: str = config.DEFAULT_ORIENTATION  # page orientation: portrait | landscape

    def rotate_cw(self) -> None:
        self.rotation = (self.rotation + 90) % 360

    def rotate_ccw(self) -> None:
        self.rotation = (self.rotation - 90) % 360

    def toggle_orientation(self) -> None:
        self.orientation = "landscape" if self.orientation == "portrait" else "portrait"

    @property
    def name(self) -> str:
        return self.path.name


@dataclass
class ConversionSettings:
    """Output PDF parameters."""

    output_name: str = config.DEFAULT_OUTPUT_NAME
    output_dir: str = ""  # empty → chosen at export time
    lossless: bool = False
    quality: int = config.DEFAULT_QUALITY
    page_size: str = config.DEFAULT_PAGE_SIZE
    orientation: str = config.DEFAULT_ORIENTATION  # document-level default orientation
    margin_mm: float = config.DEFAULT_MARGIN_MM
    scaling: str = config.DEFAULT_SCALING
    grayscale: bool = False
    dpi: int = config.DEFAULT_DPI
    # Target-size compression.
    target_size_enabled: bool = False
    target_size_mb: float = config.DEFAULT_TARGET_MB
    # PDF metadata.
    author: str = ""
    title: str = ""
    keywords: str = ""

    @property
    def needs_pixel_edit(self) -> bool:
        """Whether pixel-level transforms are required (e.g. grayscale)."""
        return self.grayscale

    def to_dict(self) -> dict:
        """Serialise for presets (output paths omitted — they are context-dependent)."""
        data = asdict(self)
        data.pop("output_dir", None)
        data.pop("output_name", None)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "ConversionSettings":
        valid = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in valid})
