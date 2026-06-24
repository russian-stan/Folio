"""Headless tests for the PDF generation core (no GUI)."""
from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfReader

import threading

from image2pdf import image_ops, state
from image2pdf.models import ConversionSettings, ImageItem
from image2pdf.pdf_builder import (
    ConversionCancelled,
    ConversionError,
    build_pdf,
    render_page_image,
)


@pytest.fixture
def images(tmp_path: Path) -> list[ImageItem]:
    """Three test images of different sizes/colours."""
    items = []
    for i, (size, color) in enumerate(
        [((400, 300), (200, 30, 30)), ((300, 500), (30, 120, 200)), ((256, 256), (40, 160, 40))]
    ):
        p = tmp_path / f"img_{i}.png"
        Image.new("RGB", size, color).save(p)
        items.append(ImageItem(path=p))
    return items


def _page_count(pdf: Path) -> int:
    return len(PdfReader(str(pdf)).pages)


def test_quality_a4(images, tmp_path):
    out = tmp_path / "quality_a4.pdf"
    settings = ConversionSettings(page_size="A4", quality=85)
    build_pdf(images, settings, out)
    assert out.exists() and out.stat().st_size > 0
    assert _page_count(out) == len(images)


def test_quality_fit(images, tmp_path):
    out = tmp_path / "quality_fit.pdf"
    settings = ConversionSettings(page_size="fit")
    build_pdf(images, settings, out)
    assert _page_count(out) == len(images)


def test_lossless_fit(images, tmp_path):
    out = tmp_path / "lossless_fit.pdf"
    settings = ConversionSettings(lossless=True, page_size="fit")
    build_pdf(images, settings, out)
    assert _page_count(out) == len(images)


def test_lossless_a4_with_effects(images, tmp_path):
    # Rotation + grayscale => lossless path goes through temporary PNGs.
    images[0].rotation = 90
    out = tmp_path / "lossless_effects.pdf"
    settings = ConversionSettings(lossless=True, page_size="A4", grayscale=True, margin_mm=10)
    build_pdf(images, settings, out)
    assert _page_count(out) == len(images)


def test_per_page_orientation(images, tmp_path):
    # Different pages, different orientation — page dimensions must differ.
    from pypdf import PdfReader

    images[0].orientation = "portrait"
    images[1].orientation = "landscape"
    out = tmp_path / "orient.pdf"
    build_pdf(images[:2], ConversionSettings(page_size="A4"), out)
    pages = PdfReader(str(out)).pages
    p0 = (float(pages[0].mediabox.width), float(pages[0].mediabox.height))
    p1 = (float(pages[1].mediabox.width), float(pages[1].mediabox.height))
    assert p0[0] < p0[1]   # portrait: width < height
    assert p1[0] > p1[1]   # landscape: width > height


def test_grayscale_reduces_size(tmp_path):
    # Genuinely colourful noise (3 distinct channels): grayscale PDF must be smaller.
    r = Image.effect_noise((1500, 1500), 90).convert("L")
    g = Image.effect_noise((1500, 1500), 90).convert("L")
    b = Image.effect_noise((1500, 1500), 90).convert("L")
    color = Image.merge("RGB", (r, g, b))
    p = tmp_path / "color.png"
    color.save(p)
    item = ImageItem(path=p)
    out_color = tmp_path / "color.pdf"
    out_gray = tmp_path / "gray.pdf"
    build_pdf([item], ConversionSettings(page_size="fit", quality=85), out_color)
    build_pdf([item], ConversionSettings(page_size="fit", quality=85, grayscale=True), out_gray)
    assert out_gray.stat().st_size < out_color.stat().st_size


def test_metadata_written(images, tmp_path):
    out = tmp_path / "meta.pdf"
    settings = ConversionSettings(
        page_size="A4", title="My Document", author="Test Author", keywords="a, b, c"
    )
    build_pdf(images, settings, out)
    meta = PdfReader(str(out)).metadata
    assert meta is not None
    assert meta.title == "My Document"
    assert meta.author == "Test Author"


def test_progress_callback(images, tmp_path):
    seen = []
    build_pdf(images, ConversionSettings(page_size="fit"), tmp_path / "p.pdf",
              progress_cb=lambda d, t: seen.append((d, t)))
    assert seen[-1] == (len(images), len(images))


def test_empty_raises(tmp_path):
    with pytest.raises(ConversionError):
        build_pdf([], ConversionSettings(), tmp_path / "x.pdf")


def test_scaling_modes_produce_pages(images, tmp_path):
    for mode in ("contain", "cover", "stretch", "actual"):
        out = tmp_path / f"scale_{mode}.pdf"
        build_pdf(images, ConversionSettings(page_size="A4", scaling=mode), out)
        assert _page_count(out) == len(images)


def test_grayscale_effect(images, tmp_path):
    out = tmp_path / "gray.pdf"
    build_pdf(images, ConversionSettings(page_size="A4", grayscale=True), out)
    assert out.exists()


def test_compose_page_dimensions():
    img = Image.new("RGB", (100, 50), (255, 0, 0))
    page = image_ops.compose_page(img, (400, 600), 20, "contain")
    assert page.size == (400, 600)


# --------------------------------------------------------------------------- #
# Additional feature tests
# --------------------------------------------------------------------------- #
def test_render_page_image_a4_size(images):
    s = ConversionSettings(page_size="A4", dpi=150)
    page = render_page_image(images[0], s)
    # A4 @150dpi ≈ 1240x1754
    assert abs(page.size[0] - 1240) <= 2 and abs(page.size[1] - 1754) <= 2


def test_render_page_image_dpi_override(images):
    s = ConversionSettings(page_size="A4")
    small = render_page_image(images[0], s, dpi_override=72)
    big = render_page_image(images[0], s, dpi_override=300)
    assert big.size[0] > small.size[0]


def test_target_size_shrinks(tmp_path):
    # Large noisy image so JPEG compression genuinely affects file size.
    import os
    big = Image.effect_noise((2000, 2000), 80).convert("RGB")
    p = tmp_path / "noise.png"
    big.save(p)
    item = ImageItem(path=p)
    out = tmp_path / "target.pdf"
    target_mb = 0.5
    build_pdf([item], ConversionSettings(page_size="A4", quality=95,
              target_size_enabled=True, target_size_mb=target_mb), out)
    assert out.exists()
    assert out.stat().st_size <= target_mb * 1024 * 1024


def test_target_progress_is_single_monotonic_sweep(tmp_path):
    # Unreachable target => many internal passes, but progress must be a single monotonic 0→100 sweep.
    big = Image.effect_noise((1500, 1500), 90).convert("RGB")
    p = tmp_path / "n.png"; big.save(p)
    item = ImageItem(path=p)
    pcts = []
    build_pdf([item], ConversionSettings(page_size="A4", quality=95,
              target_size_enabled=True, target_size_mb=0.05), tmp_path / "t.pdf",
              progress_cb=lambda d, t: pcts.append(round(d / t * 100)))
    assert all(pcts[i] <= pcts[i + 1] for i in range(len(pcts) - 1))  # monotonic
    assert pcts[-1] == 100


def test_cancel_raises_and_cleans(images, tmp_path):
    ev = threading.Event()
    ev.set()  # cancelled before the first iteration
    out = tmp_path / "cancelled.pdf"
    with pytest.raises(ConversionCancelled):
        build_pdf(images, ConversionSettings(page_size="A4"), out, cancel_event=ev)
    assert not out.exists()


def test_settings_new_fields_roundtrip():
    s = ConversionSettings(target_size_enabled=True, target_size_mb=3.0, grayscale=True)
    restored = ConversionSettings.from_dict(s.to_dict())
    assert restored.target_size_enabled and restored.target_size_mb == 3.0
    assert restored.grayscale is True


def test_state_save_load_roundtrip(monkeypatch, tmp_path):
    # Redirect the config directory to a temp path.
    monkeypatch.setattr(state, "config_dir", lambda: tmp_path)
    state.save({"theme": "Dark", "files": ["a.png"]})
    loaded = state.load()
    assert loaded["theme"] == "Dark" and loaded["files"] == ["a.png"]
