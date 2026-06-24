"""PDF generation from a list of images.

Paths: lossless (img2pdf), quality (Pillow), and target-size compression.
The single-page compositing step is factored into `render_page_image` so it can be
reused by the preview panel.
"""
from __future__ import annotations

import io
import tempfile
from dataclasses import replace
from pathlib import Path
from threading import Event
from typing import Callable, Optional

import img2pdf

from . import config, image_ops
from .models import ConversionSettings, ImageItem

ProgressCb = Optional[Callable[[int, int], None]]


class ConversionError(Exception):
    """PDF generation error (displayed to the user)."""


class ConversionCancelled(ConversionError):
    """Conversion cancelled by the user."""


def _check_cancel(cancel_event: Optional[Event]) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("Conversion cancelled.")


def build_pdf(
    items: list[ImageItem],
    settings: ConversionSettings,
    out_path: Path,
    progress_cb: ProgressCb = None,
    cancel_event: Optional[Event] = None,
) -> Path:
    """Build a PDF from the image list and settings. Returns the output path.

    progress_cb(done, total) is called as images are processed.
    cancel_event — if set during processing, ConversionCancelled is raised.
    """
    if not items:
        raise ConversionError("Image list is empty.")

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if settings.target_size_enabled and not settings.lossless:
            _build_to_target(items, settings, out_path, progress_cb, cancel_event)
        elif settings.lossless:
            _build_lossless(items, settings, out_path, progress_cb, cancel_event)
        else:
            _build_quality(items, settings, out_path, progress_cb, cancel_event)
    except ConversionCancelled:
        # Remove the partially written file.
        if out_path.exists():
            try:
                out_path.unlink()
            except OSError:
                pass
        raise
    return out_path


# --------------------------------------------------------------------------- #
# Page-size helpers and single-page renderer
# --------------------------------------------------------------------------- #
def _page_size_mm(settings: ConversionSettings, orientation: str) -> Optional[tuple[float, float]]:
    """Page size in mm with orientation applied. None means fit-to-image."""
    if settings.page_size == config.PAGE_SIZE_FIT:
        return None
    w, h = config.PAGE_SIZES_MM[settings.page_size]
    if orientation == "landscape":
        w, h = h, w
    return (w, h)


def _page_size_px(
    settings: ConversionSettings, img_size: tuple[int, int], dpi: int, orientation: str
) -> tuple[int, int]:
    """Page size in pixels at the given DPI (for raster paths)."""
    size_mm = _page_size_mm(settings, orientation)
    margin_px = config.mm_to_px(settings.margin_mm, dpi)
    if size_mm is None:  # fit to image + margins
        iw, ih = img_size
        return (iw + 2 * margin_px, ih + 2 * margin_px)
    return (config.mm_to_px(size_mm[0], dpi), config.mm_to_px(size_mm[1], dpi))


def render_page_image(
    item: ImageItem, settings: ConversionSettings, dpi_override: Optional[int] = None
) -> "image_ops.Image.Image":
    """Composite a single image onto its page using the current settings.

    Page orientation is taken from the item itself (item.orientation) — individual pages
    can be portrait or landscape independently. Used by the preview panel and quality path.
    """
    dpi = dpi_override or settings.dpi
    img = image_ops.processed_image(item, settings)
    page_px = _page_size_px(settings, img.size, dpi, item.orientation)
    margin_px = config.mm_to_px(settings.margin_mm, dpi)
    scaling = "contain" if settings.page_size == config.PAGE_SIZE_FIT else settings.scaling
    page = image_ops.compose_page(img, page_px, margin_px, scaling)
    page.info["dpi"] = (dpi, dpi)
    return page


# --------------------------------------------------------------------------- #
# Quality path (Pillow)
# --------------------------------------------------------------------------- #
def _build_quality(
    items: list[ImageItem],
    settings: ConversionSettings,
    out_path: Path,
    progress_cb: ProgressCb,
    cancel_event: Optional[Event] = None,
) -> None:
    total = len(items)
    pages: list = []

    for idx, item in enumerate(items):
        _check_cancel(cancel_event)
        try:
            page = render_page_image(item, settings)
        except Exception as exc:
            raise ConversionError(f"Could not process '{item.name}': {exc}") from exc
        pages.append(page)
        if progress_cb:
            progress_cb(idx + 1, total)

    save_kwargs = _pillow_metadata(settings)
    quality = max(1, min(100, settings.quality))
    pages[0].save(
        out_path,
        "PDF",
        save_all=True,
        append_images=pages[1:],
        resolution=float(settings.dpi),
        quality=quality,
        **save_kwargs,
    )


def _pillow_metadata(settings: ConversionSettings) -> dict:
    meta = {}
    if settings.title:
        meta["title"] = settings.title
    if settings.author:
        meta["author"] = settings.author
    if settings.keywords:
        meta["keywords"] = settings.keywords
    return meta


# --------------------------------------------------------------------------- #
# Target-size path (iterates quality/DPI over the quality path)
# --------------------------------------------------------------------------- #
def _build_to_target(
    items: list[ImageItem],
    settings: ConversionSettings,
    out_path: Path,
    progress_cb: ProgressCb,
    cancel_event: Optional[Event] = None,
) -> None:
    target_bytes = int(max(0.1, settings.target_size_mb) * 1024 * 1024)

    # Candidates in descending quality order, then descending DPI (capped at settings values).
    qualities = sorted({q for q in (settings.quality, 70, 55, 40, 25) if q <= settings.quality},
                       reverse=True)
    dpis = sorted({d for d in (settings.dpi, 200, 150, 96) if d <= settings.dpi}, reverse=True)
    combos = [(dpi, q) for dpi in dpis for q in qualities]

    # Unified progress across all passes — monotonic 0→100 (no reset per pass).
    n = len(items)
    total_units = max(1, len(combos) * n)

    for idx, (dpi, q) in enumerate(combos):
        _check_cancel(cancel_event)
        attempt = replace(settings, quality=q, dpi=dpi, target_size_enabled=False)

        def _sub(done, _total, _idx=idx):
            if progress_cb:
                progress_cb(_idx * n + done, total_units)

        _build_quality(items, attempt, out_path, _sub, cancel_event)
        if out_path.stat().st_size <= target_bytes:
            break
    # Target reached or all combinations exhausted — advance progress to 100%.
    if progress_cb:
        progress_cb(total_units, total_units)


# --------------------------------------------------------------------------- #
# Lossless path (img2pdf)
# --------------------------------------------------------------------------- #
def _build_lossless(
    items: list[ImageItem],
    settings: ConversionSettings,
    out_path: Path,
    progress_cb: ProgressCb,
    cancel_event: Optional[Event] = None,
) -> None:
    # Each image is converted as its own page (with its own orientation) and merged
    # via pypdf — a single img2pdf layout call cannot handle per-page orientation.
    from pypdf import PdfReader, PdfWriter

    total = len(items)
    writer = PdfWriter()
    with tempfile.TemporaryDirectory(prefix="image2pdf_") as tmp:
        tmp_dir = Path(tmp)
        for idx, item in enumerate(items):
            _check_cancel(cancel_event)
            try:
                needs_temp = (
                    item.rotation != 0
                    or settings.needs_pixel_edit
                    or image_ops.has_alpha(item.path)
                )
                if needs_temp:
                    img = image_ops.processed_image(item, settings)
                    tmp_path = tmp_dir / f"{idx:05d}.png"
                    img.save(tmp_path, "PNG")  # PNG = lossless
                    src = str(tmp_path)
                else:
                    src = str(item.path)  # embed the original as-is

                layout = _img2pdf_layout(settings, item.orientation)
                kwargs = {"layout_fun": layout} if layout is not None else {}
                page_bytes = img2pdf.convert([src], **kwargs)
            except Exception as exc:
                raise ConversionError(f"Could not process '{item.name}': {exc}") from exc

            for p in PdfReader(io.BytesIO(page_bytes)).pages:
                writer.add_page(p)
            if progress_cb:
                progress_cb(idx + 1, total)

    _write_pdf_metadata(writer, settings)
    with open(out_path, "wb") as f:
        writer.write(f)


def _img2pdf_layout(settings: ConversionSettings, orientation: str):
    """img2pdf layout function for a fixed page size; None for fit-to-image."""
    size_mm = _page_size_mm(settings, orientation)
    if size_mm is None:
        return None
    pagesize_pt = (config.mm_to_pt(size_mm[0]), config.mm_to_pt(size_mm[1]))
    border_pt = config.mm_to_pt(settings.margin_mm)
    return img2pdf.get_layout_fun(pagesize=pagesize_pt, border=(border_pt, border_pt))


def _write_pdf_metadata(writer, settings: ConversionSettings) -> None:
    """Write PDF metadata to a pypdf writer."""
    meta = {}
    if settings.title:
        meta["/Title"] = settings.title
    if settings.author:
        meta["/Author"] = settings.author
    if settings.keywords:
        meta["/Keywords"] = settings.keywords
    if meta:
        writer.add_metadata(meta)
