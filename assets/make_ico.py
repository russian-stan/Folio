"""Generate assets/icon.ico from assets/icon.png using Pillow.

Pillow is already a project dependency, so no external tools (ImageMagick) are needed.
Run from the project root: ``python assets/make_ico.py``.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "icon.png"
DST = ROOT / "icon.ico"

# Standard Windows icon sizes (Explorer, taskbar, Alt-Tab, high-DPI).
SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def main() -> None:
    img = Image.open(SRC).convert("RGBA")
    img.save(DST, format="ICO", sizes=SIZES)
    print(f"built: {DST}")


if __name__ == "__main__":
    main()
