"""Turn the rendered preview (absolute /paths) into a GitHub Pages site under /<repo>/.
Usage: python3 tools/build_pages.py <rendered-preview-dir> docs neuraldsp-jp-preview"""
import re, shutil, sys
from pathlib import Path

src, out, repo = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
base = f'/{repo}/'
if not (src / 'index.html').is_file():
    sys.exit(f'{src} is empty or missing; render the preview first (nothing was changed)')
# folders in docs/ that are published by hand, not rendered from .preview (e.g. the 3D model preview page): kept as they are
KEEP = ['3d-models', '2d']  # 2d/ = the 2D theme preview, written by tools/build_preview_2d.sh
import tempfile
_kept = tempfile.mkdtemp()
for k in KEEP:
    if (out / k).exists(): shutil.copytree(out / k, Path(_kept) / k)
if out.exists():
    shutil.rmtree(out)
shutil.copytree(src, out)
for k in KEEP:
    if (Path(_kept) / k).exists() and not (out / k).exists(): shutil.copytree(Path(_kept) / k, out / k)
shutil.rmtree(_kept, ignore_errors=True)
# root-relative URLs in attributes, inline JSON (&quot; and \") and CSS url(): add the repo prefix
# a bare "(/" is only a link inside url(); elsewhere it can be a JS regex such as .replace(/nd-base…/), which must stay as it is
pat = re.compile(r'''(=["']|&quot;|&#34;|url\(['"]?|\(['"]|:\s?["'])/(?!/)''')
for f in out.rglob('*.html'):
    s = f.read_text()
    s = pat.sub(lambda m: m.group(1) + base, s)
    # pages that only exist on the real store (help-centre app, customer accounts, policies) open on neuraldsp.jp
    s = re.sub(r'(href=")' + re.escape(base) + r'(a/|account|policies/|checkout)', r'\1https://neuraldsp.jp/\2', s)
    f.write_text(s)
# folders that also have a page of the same name (/blogs/news and /blogs/news/<article>, /collections): Pages needs index.html
for f in list(out.rglob('*.html')):
    d = f.with_suffix('')
    if d.is_dir():
        shutil.copy(f, d / 'index.html')
# retired asset names: old cached pages (browser / Pastel) still ask for them, so serve the replacement under the old name
LEGACY = {'gigcase-hero.webp': 'gigcase-hq-front45.webp', 'gigcase-photo-10.webp': 'gigcase-hq-strap.webp', 'gigcase-photo-1.webp': 'gigcase-hq-front.webp',
    'gigcase-photo-4.webp': 'gigcase-hq-open-full.webp', 'gigcase-photo-6.webp': 'gigcase-hq-open-full.webp', 'gigcase-photo-11.webp': 'gigcase-hq-strap.webp'}
for old, new in LEGACY.items():
    if (out / 'assets' / new).is_file() and not (out / 'assets' / old).exists(): shutil.copy(out / 'assets' / new, out / 'assets' / old)
# cache-busting like Shopify's ?v=: every asset link carries a short hash of the file, so a push shows up without a hard refresh
import hashlib
_ver = {}
def _v(name):
    if name not in _ver:
        fp = out / 'assets' / name
        _ver[name] = hashlib.md5(fp.read_bytes()).hexdigest()[:8] if fp.is_file() else ''
    return _ver[name]
apat = re.compile(re.escape(base) + r'assets/([A-Za-z0-9._-]+)(?![A-Za-z0-9._?-])')
for f in out.rglob('*.html'):
    s = f.read_text()
    n = apat.sub(lambda m: m.group(0) + (f'?v={_v(m.group(1))}' if _v(m.group(1)) else ''), s)
    if n != s: f.write_text(n)
(out / '.nojekyll').write_text('')
print('pages built:', sum(1 for _ in out.rglob('*.html')))
