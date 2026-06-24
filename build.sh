#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "==> Building icon..."
bash assets/build_icns.sh

echo "==> Building frontend..."
cd webui && npm run build && cd ..

echo "==> Building app bundle..."
.venv/bin/pyinstaller image2pdf.spec --noconfirm

echo ""
echo "Done: dist/Folio.app"
