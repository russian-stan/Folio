# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Folio (PyWebView + Vue SPA, onedir + macOS .app).

Build the frontend first:
    cd webui && npm install && npm run build
Then:
    pyinstaller image2pdf.spec

The bundle includes the compiled SPA (webui/dist) and pywebview (+pyobjc on macOS).
The system webview (WKWebView / WebView2) is provided by the OS — it is not bundled.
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
hiddenimports = ["webview.platforms.cocoa"]

for _pkg in ("webview",):
    _d, _b, _h = collect_all(_pkg)
    datas += _d
    binaries += _b
    hiddenimports += _h

ICON = "assets/icon.icns"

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
    icon=ICON,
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

app = BUNDLE(
    coll,
    name="Folio.app",
    icon=ICON,
    bundle_identifier="com.folio.app",
    info_plist={
        "CFBundleName": "Folio",
        "CFBundleDisplayName": "Folio",
        "NSHighResolutionCapable": True,
    },
)
