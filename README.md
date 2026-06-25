<div align="center">

# Folio

<img src="assets/icon.png" width="128" alt="Folio" />

Cross-platform (macOS / Windows / Linux) desktop application for converting images to multi-page PDF
with advanced settings. UI — **Vue 3 SPA in the system webview** (PyWebView: WKWebView/macOS,
WebView2/Windows, WebKitGTK/Linux), backend and processing — Python.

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

## 🌿 Repository layout (branches)

The shared application code lives on **`master`**. The OS-specific packaging (build script,
PyInstaller spec, icon tooling) lives on one branch per OS:

| Branch | Build from | Produces |
|--------|-----------|----------|
| `master` | — (source of truth: app code, tests, docs) | — |
| `macos` | `./build.sh` | `dist/Folio.app` |
| `windows` | `.\build.ps1` | `dist\Folio\Folio.exe` |
| `linux` | `./build.sh` | `dist/Folio/Folio` |

To **develop**, work on `master`. To **build**, check out your OS branch (it is `master` plus that
OS's build files). Maintainers propagate code changes with `git checkout <os> && git merge master`
(see [Maintainer workflow](#-maintainer-workflow)).

## 🚀 Development

Development uses the same code on every OS — only the shell commands differ.

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd webui && npm install && cd ..        # frontend deps (Vue 3 + Vite)
.venv/bin/python main.py                # loads the built SPA from webui/dist
```

On **Linux**, PyWebView needs a GTK/WebKit backend plus system libraries:

```bash
pip install "pywebview[gtk]"
# Debian/Ubuntu system packages:
sudo apt install python3-gi gir1.2-webkit2-4.1 libcairo2-dev
```

### Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt          # also pulls pythonnet for the WebView2 backend
cd webui; npm install; cd ..
.venv\Scripts\python main.py
```

> Windows uses the **WebView2** runtime (pre-installed on Windows 11 and current Windows 10; otherwise
> install Microsoft Edge WebView2 Runtime).

> 💡 **Frontend hot-reload:** run `cd webui && npm run dev` in one terminal, then start the app with
> the `IMG2PDF_DEV=1` environment variable set (macOS/Linux: `IMG2PDF_DEV=1 .venv/bin/python main.py`;
> Windows PowerShell: `$env:IMG2PDF_DEV=1; .venv\Scripts\python main.py`). The window connects to Vite
> at http://localhost:5173.

## 📦 Building a distributable bundle

PyInstaller builds a bundle for the OS it runs on — **build each platform on that platform**. Check out
your OS branch and run its script. (`pyinstaller` is a build-only tool: `pip install pyinstaller`.)

### macOS — branch `macos`

```bash
git checkout macos
./build.sh                # icon.icns → frontend → PyInstaller
```

Output: **`dist/Folio.app`**.

> ⚠️ On first launch Gatekeeper may require approval (right-click → "Open"). For public distribution
> the app must be signed and notarised.

### Windows — branch `windows`

```powershell
git checkout windows
.\build.ps1               # icon.ico → frontend → PyInstaller
```

Output: **`dist\Folio\Folio.exe`** (onedir folder).

### Linux — branch `linux`

```bash
git checkout linux
./build.sh                # frontend → PyInstaller
```

Output: **`dist/Folio/Folio`** (onedir folder).

## 🔧 Maintainer workflow

All application code is edited on `master`; the OS branches only add build files. After changing code:

```bash
git checkout master
# ...commit your changes...
git checkout macos   && git merge master
git checkout windows && git merge master
git checkout linux   && git merge master
```

Merges stay conflict-free because the build files (`build.sh` / `build.ps1` / `image2pdf.spec` /
icon tooling) exist only on the OS branches — `master` never touches them.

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
