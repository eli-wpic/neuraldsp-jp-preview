#!/bin/bash
# Render the theme preview into .preview and run Shopify theme-check. Lives in the repo (the session scratchpad gets wiped).
# Usage: bash tools/build_preview.sh   (from the repo root)
set -e
cd "$(dirname "$0")/.."
THEME=../neuraldsp-jp-theme
node tools/preview/render.mjs "$THEME" .preview > /tmp/nd-render.log 2>&1 || { tail -20 /tmp/nd-render.log; exit 1; }
tail -1 /tmp/nd-render.log
rsync -a --delete "$THEME/assets/" .preview/assets/
cp tools/preview/models/*.glb .preview/assets/
for f in tools/preview/banners/*; do cp "$f" ".preview/assets/nd-pv-ban-$(basename "$f")"; done
test -s .preview/index.html
node tools/preview/check.mjs "$THEME" | tail -1
