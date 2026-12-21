# Render the 2D theme into .preview-2d and publish it at docs/2d (GitHub: /neuraldsp-jp-preview/2d/). Run after build_pages.py for the main preview.
set -e; cd "$(dirname "$0")/.."; THEME=../neuraldsp-jp-theme-2d
python3 tools/make_2d_theme.py
node tools/preview/render.mjs "$THEME" .preview-2d > /tmp/nd-render-2d.log 2>&1 || { tail -20 /tmp/nd-render-2d.log; exit 1; }
tail -1 /tmp/nd-render-2d.log
rsync -a --delete "$THEME/assets/" .preview-2d/assets/
for f in tools/preview/banners/*; do cp "$f" ".preview-2d/assets/nd-pv-ban-$(basename "$f")"; done
test -s .preview-2d/index.html
python3 tools/build_pages.py .preview-2d docs/2d neuraldsp-jp-preview/2d
