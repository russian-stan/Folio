"""PIL image → data-URL bridge for display in the webview (<img src>)."""
from __future__ import annotations

import base64
import io

from PIL import Image


def pil_to_data_url(img: Image.Image, fmt: str = "PNG") -> str:
    """Convert a PIL.Image to a base64 data-URL. Used for thumbnails and preview."""
    if img.mode not in ("RGB", "RGBA", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, fmt)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    mime = "image/png" if fmt.upper() == "PNG" else "image/jpeg"
    return f"data:{mime};base64,{data}"
