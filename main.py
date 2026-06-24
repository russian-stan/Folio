"""Entry point for Folio (PyWebView + Vue SPA in the system webview)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import webview

from image2pdf import __app_name__, __version__
from image2pdf.web.api import Api


def _frontend_url() -> str:
    """Resolve the frontend URL: Vite dev server or the built SPA from webui/dist."""
    if os.environ.get("IMG2PDF_DEV") == "1":
        return os.environ.get("IMG2PDF_DEV_URL", "http://localhost:5173")

    if getattr(sys, "frozen", False):  # PyInstaller bundle
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    else:
        base = Path(__file__).parent
    index = base / "webui" / "dist" / "index.html"
    return str(index)


def run() -> None:
    api = Api()
    window = webview.create_window(
        f"{__app_name__} v{__version__}",
        url=_frontend_url(),
        js_api=api,
        width=1280,
        height=950,
        min_size=(1000, 720),
    )
    api.set_window(window)
    webview.start()


if __name__ == "__main__":
    run()
