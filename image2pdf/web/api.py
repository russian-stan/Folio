"""Python↔JS bridge for PyWebView: all UI logic is expressed as methods of `Api`.

Methods are accessible from the frontend as `window.pywebview.api.<method>(...)`. Image list
state lives here; the core (`pdf_builder` / `image_ops` / `models`) is reused as-is.
"""
from __future__ import annotations

import base64
import threading
from collections import OrderedDict
from dataclasses import asdict
from pathlib import Path
from threading import Event

import webview

from .. import config, image_ops, state
from ..formats import is_supported, pywebview_file_types
from ..models import ConversionSettings, ImageItem
from ..pdf_builder import (
    ConversionCancelled,
    ConversionError,
    build_pdf,
    render_page_image,
)
from ..platform_utils import config_dir
from .imaging import pil_to_data_url

_THUMB = config.THUMBNAIL_SIZE * 2  # extra resolution for retina displays


class Api:
    def __init__(self):
        self._items: "OrderedDict[str, ImageItem]" = OrderedDict()
        self._counter = 0
        self._thumb_base: dict[str, object] = {}  # path -> base thumbnail PIL image (no rotation)
        self._window = None
        self._cancel: Event | None = None
        # Conversion task state (polled by the frontend via poll()).
        self._job: dict = {"state": "idle", "done": 0, "total": 0}

    def set_window(self, window) -> None:
        self._window = window

    # ------------------------------------------------------------- helpers
    def _new_id(self) -> str:
        self._counter += 1
        return f"i{self._counter}"

    def _thumb_url(self, item: ImageItem) -> str:
        key = str(item.path)
        base = self._thumb_base.get(key)
        if base is None:
            try:
                base = image_ops.make_thumbnail(item.path, _THUMB)
            except Exception:
                return ""
            self._thumb_base[key] = base
        shown = image_ops.apply_rotation(base, item.rotation)
        return pil_to_data_url(shown)

    def _dto(self, iid: str, item: ImageItem) -> dict:
        return {
            "id": iid,
            "name": item.name,
            "rotation": item.rotation,
            "orientation": item.orientation,
            "thumb": self._thumb_url(item),
        }

    def _list(self) -> list[dict]:
        return [self._dto(i, it) for i, it in self._items.items()]

    # (macOS webview events from worker threads are unreliable — progress is delivered via poll())

    def _add_paths(self, paths, orientation: str | None = None) -> list[dict]:
        ori = orientation if orientation in config.ORIENTATIONS else config.DEFAULT_ORIENTATION
        existing = {str(it.path) for it in self._items.values()}
        for p in paths or []:
            p = Path(p)
            if is_supported(p) and p.is_file() and str(p) not in existing:
                self._items[self._new_id()] = ImageItem(path=p, orientation=ori)
                existing.add(str(p))
        return self._list()

    # --------------------------------------------------------------- meta
    def meta(self) -> dict:
        labels = {k: k for k in config.PAGE_SIZES_MM}
        labels[config.PAGE_SIZE_FIT] = "Fit to image"
        return {
            "page_sizes": config.PAGE_SIZE_CHOICES,
            "page_size_labels": labels,
            "page_size_fit": config.PAGE_SIZE_FIT,
            "scaling_modes": config.SCALING_MODES,
            "orientations": config.ORIENTATIONS,
            "orientation_labels": config.ORIENTATION_LABELS,
            "appearance_modes": config.APPEARANCE_MODES,
            "default_appearance": config.DEFAULT_APPEARANCE,
            "defaults": asdict(ConversionSettings()),
        }

    # ----------------------------------------------------------- import
    def pick_images(self, orientation: str | None = None) -> list[dict]:
        if self._window is None:
            return self._list()
        files = self._window.create_file_dialog(
            webview.OPEN_DIALOG, allow_multiple=True, file_types=pywebview_file_types()
        )
        return self._add_paths(files or [], orientation)

    def add_dropped(self, files: list, orientation: str | None = None) -> list[dict]:
        """files: [{name, data}] where data is base64 (or data-URL) file content."""
        cache = config_dir() / "dropcache"
        cache.mkdir(parents=True, exist_ok=True)
        paths = []
        for f in files or []:
            try:
                name = Path(f.get("name", "image")).name
                data = f.get("data", "")
                if "," in data and data.strip().startswith("data:"):
                    data = data.split(",", 1)[1]
                raw = base64.b64decode(data)
                self._counter += 1  # unique filename in the temp cache
                dest = cache / f"{self._counter:05d}_{name}"
                dest.write_bytes(raw)
                paths.append(dest)
            except Exception:
                continue
        return self._add_paths(paths, orientation)

    # --------------------------------------------------------- mutations
    def list(self) -> list[dict]:
        return self._list()

    def remove(self, ids: list) -> list[dict]:
        for i in ids or []:
            self._items.pop(i, None)
        return self._list()

    def clear(self) -> list[dict]:
        self._items.clear()
        self._thumb_base.clear()
        return []

    def reorder(self, ids: list) -> list[dict]:
        new = OrderedDict()
        for i in ids or []:
            if i in self._items:
                new[i] = self._items[i]
        # Re-add any items that went missing (guard against desync).
        for i, it in self._items.items():
            new.setdefault(i, it)
        self._items = new
        return self._list()

    def rotate(self, iid: str, cw: bool) -> dict | None:
        it = self._items.get(iid)
        if it is None:
            return None
        it.rotate_cw() if cw else it.rotate_ccw()
        return self._dto(iid, it)

    def toggle_orientation(self, iid: str) -> dict | None:
        it = self._items.get(iid)
        if it is None:
            return None
        it.toggle_orientation()
        return self._dto(iid, it)

    def set_orientation_all(self, orientation: str) -> list[dict]:
        """Apply an orientation to all pages at once (global selection overwrites per-page overrides)."""
        if orientation not in config.ORIENTATIONS:
            orientation = config.DEFAULT_ORIENTATION
        for it in self._items.values():
            it.orientation = orientation
        return self._list()

    def sort(self, by: str) -> list[dict]:
        pairs = list(self._items.items())
        if by == "date":
            pairs.sort(key=lambda kv: kv[1].path.stat().st_mtime if kv[1].path.exists() else 0)
        else:  # name
            pairs.sort(key=lambda kv: kv[1].path.name.lower())
        self._items = OrderedDict(pairs)
        return self._list()

    # ----------------------------------------------------------- preview
    def preview(self, iid: str, settings_dict: dict) -> str:
        it = self._items.get(iid)
        if it is None:
            return ""
        try:
            settings = ConversionSettings.from_dict(settings_dict or {})
            page = render_page_image(it, settings, dpi_override=config.PREVIEW_DPI)
            return pil_to_data_url(page)
        except Exception:
            return ""

    # ----------------------------------------------------------- session
    def startup(self) -> dict:
        """Restore only export settings and theme. The image list is intentionally
        NOT restored — it starts empty on every launch."""
        data = state.load()
        return {
            "settings": data.get("settings"),
            "theme": data.get("theme"),
            "items": [],
        }

    def persist(self, settings_dict: dict, theme: str) -> bool:
        """Persist only export settings and theme. The file list is not saved between runs."""
        state.save({
            "settings": settings_dict or {},
            "theme": theme or config.DEFAULT_APPEARANCE,
        })
        return True

    # ----------------------------------------------------------- conversion
    def convert(self, settings_dict: dict) -> dict:
        if not self._items:
            return {"status": "empty"}
        settings = ConversionSettings.from_dict(settings_dict or {})

        out = None
        if self._window is not None:
            res = self._window.create_file_dialog(
                webview.SAVE_DIALOG,
                save_filename=settings.output_name or "output.pdf",
                file_types=("PDF files (*.pdf)", "All files (*.*)"),
            )
            if not res:
                return {"status": "cancelled_dialog"}
            out = res[0] if isinstance(res, (list, tuple)) else res
        if not out:
            return {"status": "cancelled_dialog"}

        out_path = Path(out)
        if out_path.suffix.lower() != ".pdf":
            out_path = out_path.with_suffix(".pdf")

        items = list(self._items.values())
        self._cancel = Event()
        self._job = {"state": "running", "pct": 0}

        def _progress(done, total):
            pct = int(done / total * 100) if total else 0
            # Monotonic: the indicator never goes backwards within a single conversion.
            if pct > self._job.get("pct", 0):
                self._job["pct"] = pct

        def worker():
            try:
                build_pdf(items, settings, out_path,
                          progress_cb=_progress, cancel_event=self._cancel)
                size_mb = out_path.stat().st_size / (1024 * 1024) if out_path.exists() else 0
                self._job = {"state": "done", "name": out_path.name, "size_mb": round(size_mb, 1)}
            except ConversionCancelled:
                self._job = {"state": "cancelled"}
            except ConversionError as exc:
                self._job = {"state": "error", "message": str(exc)}
            except Exception as exc:  # noqa: BLE001
                self._job = {"state": "error", "message": f"Unexpected error: {exc}"}

        threading.Thread(target=worker, daemon=True).start()
        return {"status": "started", "total": len(items)}

    def poll(self) -> dict:
        """Current conversion task state (polled by the frontend)."""
        return dict(self._job)

    def cancel(self) -> bool:
        if self._cancel is not None:
            self._cancel.set()
            return True
        return False
