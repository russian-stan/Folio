<div align="center">

# Folio

<img src="assets/icon.png" width="128" alt="Folio" />

Cross-platform (Windows / macOS) desktop application for converting images to multi-page PDF
with advanced settings. UI — **Vue 3 SPA in the system webview** (PyWebView: WKWebView/macOS,
WebView2/Windows), backend and processing — Python.

</div>

## ✨ Features

- 📂 **Import:** file-picker dialog + native drag-and-drop; formats JPG, JPEG, PNG, BMP, TIFF, WEBP.
- 🖼️ **Image list:** thumbnails, ±90° rotation, move up/down and drag-to-reorder, remove, sort by name/date.
- 📄 **PDF settings:** page size (A4 / A3 / Letter / Legal or "fit to image"),
  **per-page orientation** (portrait / landscape),
  margins (mm), scaling mode (fit / fill / stretch / original size).
- 🎚️ **Quality:** 1–100% slider, **Lossless** mode (`img2pdf`, no re-compression), or **target-size
  compression** (auto-selects quality/DPI to hit a given MB limit).
- 🩶 **Grayscale:** single-channel mode — genuinely reduces the output PDF size.
- 👁️ **Page preview:** live preview showing how the image will be placed on the page with current settings.
- 🏷️ **Metadata:** author, title, keywords — written to PDF properties.
- 🌙 **UX:** background processing with a **Cancel** button and progress bar; dark theme by default
  (System / Dark / Light switching); **settings and theme are remembered** between launches.

## 🚀 Installation & Running

```bash
# 1) Python dependencies
python3.11 -m venv .venv
source .venv/bin/activate        # macOS/Linux  (Windows: .venv\Scripts\activate)
pip install -r requirements.txt

# 2) Frontend (Vue 3 + Vite)
cd webui && npm install && cd ..

# 3) Run (loads the built SPA from webui/dist)
.venv/bin/python main.py
```

> 💡 **Frontend hot-reload dev:** run `cd webui && npm run dev` in one terminal, then
> `IMG2PDF_DEV=1 .venv/bin/python main.py` in another. The window connects to Vite at http://localhost:5173.

## 📦 Building a distributable bundle

The project includes a build script that handles icon generation, frontend compilation, and PyInstaller in one step:

```bash
./build.sh
```

Output: **`dist/Folio.app`** (macOS).

> ⚠️ On first launch Gatekeeper may require approval (right-click → "Open"). For public distribution the app must be signed and notarised.

**Manual steps (if needed):**
```bash
bash assets/build_icns.sh            # rebuild icon.icns from icon.png
cd webui && npm run build && cd ..   # build the frontend
.venv/bin/pyinstaller image2pdf.spec # package the app
```

The spec bundles the compiled SPA (`webui/dist`) and pywebview (+pyobjc on macOS), builds in
onedir mode. The system webview (WKWebView / WebView2) is provided by the OS — build on the OS you are targeting.

## 🏗️ Architecture

```
main.py                 # entry point: creates the webview window, passes Api as js_api
image2pdf/              # Python backend (core has no GUI dependency)
├── config.py           # page sizes, defaults, mm↔pt/px conversion
├── models.py           # ImageItem (rotation/orientation), ConversionSettings
├── formats.py          # supported image format list
├── image_ops.py        # thumbnails, rotation, grayscale, page composition
├── pdf_builder.py      # build_pdf(): lossless/quality/target-size paths + render_page_image()
├── state.py            # save/restore settings and theme between launches
├── platform_utils.py   # application config directory (cross-platform)
└── web/
    ├── api.py          # Api class — JS bridge (window.pywebview.api.*): list,
    │                   #   thumbnails, preview, conversion, progress/cancel, session
    └── imaging.py      # PIL.Image → data-URL for <img>
webui/                  # frontend (Vue 3 + Vite)
├── src/api.js          # bridge wrapper + Python→JS event receiver
├── src/store.js        # Pinia store (UI state)
└── src/components/     # Toolbar, ImageList, PreviewPane, SettingsPanel, StatusBar
```

The PDF generation core (`pdf_builder` / `image_ops` / `models`) has no GUI dependency and is fully covered by headless tests.

## 🧪 Tests

```bash
pip install pytest pypdf
.venv/bin/python -m pytest tests/ -q
```
