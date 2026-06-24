#!/bin/bash
# Сборка assets/icon.icns из assets/icon.png (требует macOS: sips, iconutil).
set -e
cd "$(dirname "$0")"

SRC="icon.png"
SET="icon.iconset"
rm -rf "$SET" && mkdir "$SET"

for sz in 16 32 128 256 512; do
  sips -z $sz $sz       "$SRC" --out "$SET/icon_${sz}x${sz}.png"      >/dev/null
  sips -z $((sz*2)) $((sz*2)) "$SRC" --out "$SET/icon_${sz}x${sz}@2x.png" >/dev/null
done

iconutil -c icns "$SET" -o icon.icns
rm -rf "$SET"
echo "built: $(pwd)/icon.icns"
