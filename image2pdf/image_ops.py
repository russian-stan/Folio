"""Image operations: thumbnails, orientation, rotation, grayscale, page composition.

Pure Pillow functions reused by the PDF-generation paths (pdf_builder) and the UI (thumbnails).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from .models import ConversionSettings, ImageItem


def load_oriented(path: Path) -> Image.Image:
    """Open an image and apply EXIF orientation (camera photos)."""
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    return img


def apply_rotation(img: Image.Image, rotation: int) -> Image.Image:
    """Rotate clockwise by a multiple of 90° (rotation: 0 / 90 / 180 / 270)."""
    rotation %= 360
    if rotation == 0:
        return img
    # PIL.rotate: positive angle = counter-clockwise; negate for clockwise.
    return img.rotate(-rotation, expand=True)


def to_grayscale(img: Image.Image) -> Image.Image:
    """Convert to grayscale (single-channel "L" mode — smaller PDF size)."""
    return ImageOps.grayscale(img)


def apply_color_effects(img: Image.Image, settings: ConversionSettings) -> Image.Image:
    """Apply grayscale conversion according to settings."""
    if settings.grayscale:
        return to_grayscale(img)
    return img


def make_thumbnail(path: Path, size: int) -> Image.Image:
    """Square thumbnail with side=size, preserving aspect ratio (RGB)."""
    img = load_oriented(path)
    img = img.convert("RGB")
    img.thumbnail((size, size), Image.LANCZOS)
    return img


def _ensure_rgb(img: Image.Image, background=(255, 255, 255)) -> Image.Image:
    """Convert to RGB, compositing transparency over a solid background (white by default)."""
    if img.mode == "RGB":
        return img
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        canvas = Image.new("RGB", rgba.size, background)
        canvas.paste(rgba, mask=rgba.split()[-1])
        return canvas
    return img.convert("RGB")


def has_alpha(path: Path) -> bool:
    """Quick header check: does the file contain an alpha channel / transparency?"""
    with Image.open(path) as img:
        return img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)


def compose_page(
    img: Image.Image,
    page_px: tuple[int, int],
    margins_px: int,
    scaling: str,
) -> Image.Image:
    """Composite an image onto a white page of the given size using the requested scaling mode.

    Preserves the image mode: "L" (grayscale) stays single-channel (smaller PDF),
    otherwise converts to RGB. Returns a page of size page_px.
    """
    if img.mode not in ("L", "RGB"):
        img = _ensure_rgb(img)
    mode = img.mode
    background = 255 if mode == "L" else (255, 255, 255)
    page_w, page_h = page_px
    canvas = Image.new(mode, (page_w, page_h), background)

    # Content area after applying margins.
    content_w = max(1, page_w - 2 * margins_px)
    content_h = max(1, page_h - 2 * margins_px)
    iw, ih = img.size

    if scaling == "stretch":
        placed = img.resize((content_w, content_h), Image.LANCZOS)

    elif scaling == "cover":
        scale = max(content_w / iw, content_h / ih)
        resized = img.resize((max(1, int(iw * scale)), max(1, int(ih * scale))), Image.LANCZOS)
        placed = _center_crop(resized, content_w, content_h)

    elif scaling == "actual":
        # Natural size; clip to content area if larger.
        placed = _center_crop(img, min(iw, content_w), min(ih, content_h))

    else:  # contain (default)
        scale = min(content_w / iw, content_h / ih)
        placed = img.resize((max(1, int(iw * scale)), max(1, int(ih * scale))), Image.LANCZOS)

    # Centre the result within the content area.
    off_x = margins_px + (content_w - placed.width) // 2
    off_y = margins_px + (content_h - placed.height) // 2
    canvas.paste(placed, (off_x, off_y))
    return canvas


def _center_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Centre-crop to target_w × target_h (no-op if image is already smaller)."""
    iw, ih = img.size
    target_w = min(target_w, iw)
    target_h = min(target_h, ih)
    left = (iw - target_w) // 2
    top = (ih - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))


def processed_image(item: ImageItem, settings: ConversionSettings) -> Image.Image:
    """Open an image and apply EXIF orientation, user rotation, and colour effects.

    Page size and margins are NOT applied here — that is handled by pdf_builder (quality path)
    or img2pdf (lossless path).
    """
    img = load_oriented(item.path)
    img = apply_rotation(img, item.rotation)
    img = apply_color_effects(img, settings)
    # Keep grayscale images as single-channel "L" — reduces the output PDF size.
    return img if img.mode == "L" else _ensure_rgb(img)
