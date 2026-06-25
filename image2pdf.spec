# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Folio on Linux (PyWebView + Vue SPA, onedir binary).

Build the frontend first:
    cd webui && npm run build
Then:
    .venv/bin/pyinstaller image2pdf.spec

The bundle includes the compiled SPA (webui/dist) and pywebview. The system webview
(WebKitGTK) is provided by the OS — it is not bundled. PyInstaller ignores the icon=
argument for Linux ELF binaries, so no icon is embedded here (use a .desktop entry with
assets/icon.png for desktop integration).
"""
import os

from PyInstaller.utils.hooks import collect_all


def _tree(src, prefix):
    """Collect all files under src as datas with the given destination prefix."""
    out = []
    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        dest = prefix if rel == "." else os.path.join(prefix, rel)
        for f in files:
            out.append((os.path.join(root, f), dest))
    return out


# Compiled frontend (required — the window will be blank without it).
datas = _tree("webui/dist", os.path.join("webui", "dist"))
binaries = []
# Linux uses the GTK/WebKitGTK backend.
hiddenimports = ["webview.platforms.gtk"]

for _pkg in ("webview",):
    _d, _b, _h = collect_all(_pkg)
    datas += _d
    binaries += _b
    hiddenimports += _h

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "_tkinter", "PySide6"],
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Folio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Folio",
)
