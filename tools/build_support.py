#!/usr/bin/env python3
"""Import the live store's help-centre articles (BetterDocs app at neuraldsp.jp/a/support/...) into the theme as our own pages.

    python3 tools/build_support.py <theme dir>

Read-only GETs of the public article pages. For each article writes:
  snippets/nd-support-<key>.liquid   cleaned article body (no app styles; FAQ questions become accordions)
  templates/page.support-<key>.json  page template (section nd-support, sidebar of all support articles)
  assets/sup-<hash>.webp             article images, re-hosted in the theme
plus snippets/nd-support-index.liquid (the sidebar / hub list). Manuals and the shopping guide already exist as
theme pages, so their links point there instead. Re-run when Neural changes an article.
"""
import hashlib, html, json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request

THEME = sys.argv[1]
BASE = 'https://neuraldsp.jp'
UA = {'User-Agent': 'theme-preview'}

# (group, [(title, live path, key or existing page url)])
GROUPS = [
    ('はじめに', [
        ('ユーザー・マニュアル', '/a/support/getting-started/user-manuals', '/pages/user-manuals'),
        ('ナレッジベース', '/a/support/getting-started/knowledge-base', 'knowledge-base'),
        ('ソフトウェアのダウンロード', '/a/support/getting-started/software-downloads', 'software-downloads'),
    ]),
    ('お買い物ガイド', [
        ('配送・送料について', '/a/support/shopping-guide/配送・送料について', '/pages/shopping-guide#shipping'),
        ('ご注文について', '/a/support/shopping-guide/about-order', '/pages/shopping-guide#order'),
        ('お支払い方法について', '/a/support/shopping-guide/about-payment-methods', '/pages/shopping-guide#payment'),
    ]),
    ('Quad Cortex®', [
        ('ユーザー・マニュアル', '/a/support/quad-cortex/usermanual', '/pages/quad-cortex-manual'),
        ('デバイス一覧', '/a/support/quad-cortex/quad-cortex-device-list', 'qc-device-list'),
        ('シリアル番号', '/a/support/quad-cortex/quad-cortex-serial-number', 'qc-serial-number'),
        ('MIDI PC Calculator', '/a/support/quad-cortex/quad-cortex®-midi-pc-calculator', 'qc-midi-pc-calculator'),
        ('よくある質問（F.A.Q.）', '/a/support/quad-cortex/quad-cortex-faq', 'qc-faq'),
    ]),
    ('Quad Cortex mini', [
        ('ユーザー・マニュアル', '/a/support/quad-cortex-mini/user-manual411', '/pages/quad-cortex-mini-manual'),
    ]),
    ('Cortex Control™', [
        ('ユーザー・マニュアル', '/a/support/cortex-control™/cortex-control-user-manual-2026121', 'cortex-control-manual'),
    ]),
    ('Nano Cortex®', [
        ('ユーザー・マニュアル', '/a/support/nano-cortex/ユーザーマニュアル（nanos-220）', '/pages/nano-cortex-manual'),
        ('電源について', '/a/support/nano-cortex/nano-cortex-power-sources', 'nano-power-sources'),
        ('デバイス一覧', '/a/support/nano-cortex/nano-cortex-device-list', 'nano-device-list'),
        ('シリアル番号', '/a/support/nano-cortex/nano-cortex-serial-number', 'nano-serial-number'),
        ('よくある質問（F.A.Q.）', '/a/support/nano-cortex/nano-cortex-faq', 'nano-faq'),
    ]),
    ('トラブルシューティング', [
        ('Windows® 最適化ガイド', '/a/support/troubleshooting/windows®-最適化ガイド', 'windows-optimization'),
        ('macOS® 最適化ガイド', '/a/support/troubleshooting/macos®-optimization-guide', 'macos-optimization'),
        ('Neural DSP 公式フォーラム', '/a/support/troubleshooting/neural-dsp公式フォーラム', 'forum'),
    ]),
]
EXTRA_MAP = {  # other app URLs seen in menus / articles
    '/a/support': '/pages/support',
    '/a/support/support-category/troubleshooting': '/pages/support#troubleshooting',
    '/a/support/support-category/shopping-guide': '/pages/shopping-guide',
}


def url_of(target):
    return target if target.startswith('/') else '/pages/support-' + target


def norm(p):
    p = urllib.parse.unquote(p.split('#')[0].split('?')[0]).rstrip('/')
    return p.replace(BASE, '')


LINKMAP = {norm(path): url_of(t) for _, items in GROUPS for _, path, t in items}
LINKMAP.update(EXTRA_MAP)


def get(path, binary=False):
    u = path if path.startswith('http') else BASE + urllib.parse.quote(path, safe='/%')
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        b = r.read()
    return b if binary else b.decode('utf-8', 'replace')


def balanced_div(t, start):
    """inner HTML of the <div ...> that starts at index start"""
    i = t.index('>', start) + 1
    depth, j = 1, i
    for m in re.finditer(r'<(/?)div\b', t[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return t[i:i + m.start()]
    return t[i:]


def rehost(src, assets):
    try:
        data = get(src, binary=True)
    except Exception as e:
        print('  image failed', src, e); return None
    h = hashlib.sha1(data).hexdigest()[:10]
    if data.lstrip()[:5] in (b'<?xml', b'<svg ') or b'<svg' in data[:400]:  # vector diagrams stay SVG (Shopify accepts .svg assets)
        if re.search(rb'<script|on\w+=', data, re.I): print('  svg with script skipped', src); return None
        name = f'sup-{h}.svg'; out = os.path.join(assets, name)
        open(out, 'wb').write(data)
        vb = re.search(rb'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', data)
        return name, ((round(float(vb.group(1))), round(float(vb.group(2)))) if vb else (1200, 800))
    name = f'sup-{h}.webp'
    out = os.path.join(assets, name)
    if not os.path.exists(out):
        with tempfile.NamedTemporaryFile(suffix='.img', delete=False) as f:
            f.write(data); tmp = f.name
        r = subprocess.run(['cwebp', '-quiet', '-q', '82', '-resize', '1400', '0', tmp, '-o', out], capture_output=True)
        if r.returncode:  # small images / gif: keep size
            r = subprocess.run(['cwebp', '-quiet', '-q', '82', tmp, '-o', out], capture_output=True)
        os.unlink(tmp)
        if r.returncode:
            print('  convert failed', src); return None
    w = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', out], capture_output=True, text=True).stdout
    wh = re.findall(r'pixel(?:Width|Height): (\d+)', w)
    return name, (int(wh[0]), int(wh[1])) if len(wh) == 2 else (1200, 800)


def clean(body, assets, title=''):
    body = re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->', '', body, flags=re.S)
    body = re.sub(r'<(/?)span\b[^>]*>', '', body)                      # app/editor spans carry only colours
    body = re.sub(r'\s(style|class|id|data-[\w-]+|start|target|rel)="[^"]*"', '', body)
    body = re.sub(r'<(/?)h[1-3]\b', r'<\1h3', body)
    body = re.sub(r'<(/?)h[5-6]\b', r'<\1h4', body)

    def img(m):
        src = re.search(r'src="([^"]+)"', m.group(0))
        if not src: return ''
        r = rehost(html.unescape(src.group(1)), assets)
        if not r: return ''
        name, (w, h) = r
        return f'<img src="{{{{ \'{name}\' | asset_url }}}}" width="{w}" height="{h}" alt="" loading="lazy" decoding="async">'
    body = re.sub(r'<img\b[^>]*>', img, body)

    def link(m):
        href = html.unescape(m.group(1))
        p = norm(href) if (href.startswith(BASE) or href.startswith('/a/support')) else None
        if p is not None:
            href = LINKMAP.get(p, href.replace(BASE, ''))
        elif href.startswith(BASE):
            href = href.replace(BASE, '') or '/'
        ext = href.startswith('http')
        return f'<a href="{html.escape(href)}"' + (' target="_blank" rel="noopener"' if ext else '') + '>'
    body = re.sub(r'<a\b[^>]*?href="([^"]*)"[^>]*>', link, body)
    body = re.sub(r'<a\b(?![^>]*href)[^>]*>', '<a>', body)
    def linked(m):
        href, im = m.group(1), m.group(2)
        wh = re.search(r'width="(\d+)" height="(\d+)"', im)
        wide = wh and int(wh.group(1)) > 3 * int(wh.group(2))
        ext = ' target="_blank" rel="noopener"' if href.startswith('http') else ''
        btn = f'<p class="sup-cta"><a class="btn btn--outline btn--nochev" href="{href}"{ext}>{html.escape(title)} を開く{"（公式サイト）" if ext else ""}</a></p>'
        return btn if wide else f'<figure class="sup-fig">{im}</figure>{btn}'
    body = re.sub(r'<p>\s*(?:<strong>)?\s*<a href="([^"]*)"[^>]*>\s*(<img[^>]*>)\s*</a>\s*(?:</strong>)?\s*</p>', linked, body)
    # wide decorative banners (generic header art) add nothing on our page
    body = re.sub(r'<p>\s*(?:<strong>)?\s*(<img[^>]*width="(\d+)" height="(\d+)"[^>]*>)\s*(?:</strong>)?\s*</p>', lambda m: '' if int(m.group(2)) > 3 * int(m.group(3)) else m.group(0), body)
    body = re.sub(r'<p>\s*(&nbsp;|\s)*</p>', '', body)
    body = re.sub(r'<p>\s*(<img[^>]*>)\s*</p>', lambda m: '' if (lambda w: w and int(w.group(1)) > 3 * int(w.group(2)))(re.search(r'width="(\d+)" height="(\d+)"', m.group(1))) else f'<figure class="sup-fig">{m.group(1)}</figure>', body)
    body = re.sub(r'(?:<div>\s*|<section>\s*)+(.*?)(?:\s*</div>|\s*</section>)+\s*$', r'\1', body, flags=re.S) if body.startswith(('<div', '<section')) else body
    body = re.sub(r'\n\s*\n+', '\n', body)
    return body.strip()


PRODUCT_ONLY_FAQ = {'nano-faq': [('product.nano-cortex.json', ['グローバルバイパス'])]}


def faqify(body):
    """FAQ articles: each h4 question + following content becomes <details> (same accordion as the product-page FAQ)"""
    parts = re.split(r'(<h4>.*?</h4>)', body, flags=re.S)
    if len(parts) < 5: return body
    out = [parts[0]]
    for q, a in zip(parts[1::2], parts[2::2]):
        qt = re.sub(r'<[^>]+>', '', q).strip()
        qt = re.sub(r'^\d+\.\s*', '', qt)
        out.append(f'<details class="sup-faq"><summary>{qt}</summary><div class="sup-faq__a">{a.strip()}</div></details>')
    return '\n'.join(out)


def main():
    assets = os.path.join(THEME, 'assets'); snippets = os.path.join(THEME, 'snippets'); templates = os.path.join(THEME, 'templates')
    for group, items in GROUPS:
        for title, path, target in items:
            if target.startswith('/'): continue
            print('fetch', path)
            t = get(path)
            m = re.search(r'<div class="description"', t)
            body = balanced_div(t, m.start()) if m else ''
            body = clean(body, assets, title)
            if target.endswith('faq'):
                # the live FAQ starts with a numbered list of its own questions (a manual table of contents): drop it
                body = re.sub(r'^\s*(<figure class="sup-fig">.*?</figure>\s*)?<ol>.*?</ol>\s*(<figure class="sup-fig">.*?</figure>)?', '', body, count=1, flags=re.S)
                body = faqify(body)
                # questions that exist only in the product-page FAQ: add them here, so the product page can show 5 and link to this one full list
                for tpl_name, keys in PRODUCT_ONLY_FAQ.get(target, []):
                    src = re.sub(r'^\s*/\*[\s\S]*?\*/', '', open(os.path.join(templates, tpl_name), encoding='utf-8').read())
                    for sec in json.loads(src)['sections'].values():
                        if sec.get('type') != 'nd-faq': continue
                        for b in sec.get('blocks', {}).values():
                            q = b.get('settings', {}).get('question', '')
                            if any(k in q for k in keys):
                                body += f'\n<details class="sup-faq"><summary>{q}</summary><div class="sup-faq__a">{b["settings"].get("answer", "")}</div></details>'
            if target.endswith('faq'):
                # FAQPage structured data, so search engines and AI answers can read each question and answer
                qa = [{'@type': 'Question', 'name': html.unescape(re.sub(r'<[^>]+>', '', q)).strip(), 'acceptedAnswer': {'@type': 'Answer', 'text': re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', a))).strip()}}
                      for q, a in re.findall(r'(?s)<details class="sup-faq"><summary>(.*?)</summary><div class="sup-faq__a">(.*?)</div></details>', body)]
                if qa: body += '\n<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': qa}, ensure_ascii=False).replace('</', '<\\/') + '</script>'
            upd = re.search(r'(最終更新|Updated)[^<]{0,40}', t)
            with open(os.path.join(snippets, f'nd-support-{target}.liquid'), 'w', encoding='utf-8') as f:
                f.write('{%- comment -%} Imported from ' + BASE + path + ' by tools/build_support.py — edit the source article and re-run. {%- endcomment -%}\n' + body + '\n')
            tpl = {'sections': {'main': {'type': 'nd-support', 'settings': {'article': target, 'group': group, 'title': title}}}, 'order': ['main']}
            with open(os.path.join(templates, f'page.support-{target}.json'), 'w', encoding='utf-8') as f:
                f.write('/*\n * Support article page (imported from the help centre). Create a page with handle support-' + target + ' and this template.\n */\n' + json.dumps(tpl, ensure_ascii=False, indent=2))
            print('  ->', len(body), 'chars')
    # sidebar / hub list
    rows = []
    for gi, (group, items) in enumerate(GROUPS):
        anchor = ['getting-started', 'shopping-guide', 'quad-cortex', 'quad-cortex-mini', 'cortex-control', 'nano-cortex', 'troubleshooting'][gi]
        lis = ''.join(f'<li><a href="{url_of(tg)}" data-sup-key="{tg}">{html.escape(ti)}</a></li>' for ti, _, tg in items)
        rows.append(f'<div class="sup-group" id="{anchor}"><h3 class="sup-group__h">{html.escape(group)}</h3><ul>{lis}</ul></div>')
    with open(os.path.join(snippets, 'nd-support-index.liquid'), 'w', encoding='utf-8') as f:
        f.write('{%- comment -%} All support articles, grouped (sidebar on article pages, list on /pages/support). Written by tools/build_support.py. {%- endcomment -%}\n' + '\n'.join(rows) + '\n')
    with open(os.path.join(snippets, 'nd-support-linkmap.liquid'), 'w', encoding='utf-8') as f:
        # menus in Shopify admin still point at the old help-centre app: map those URLs to the new pages while rendering
        pairs = sorted(LINKMAP.items(), key=lambda kv: -len(kv[0]))
        f.write('{%- comment -%} Usage: {% render \'nd-support-linkmap\', url: link.url %} → prints the new URL. Old help-centre (/a/support/...) links go to our pages. {%- endcomment -%}\n')
        f.write('{%- liquid\n  assign u = url | url_decode\n  assign out = url\n')
        for k, v in pairs:
            f.write(f"  if u == '{k}' or u == '{BASE}{k}'\n    assign out = '{v}'\n  endif\n")
        f.write('  echo out\n-%}\n')
    keys = [tg for _, items in GROUPS for _, _, tg in items if not tg.startswith('/')]
    case = '\n'.join(f"        {{%- when '{k}' -%}}{{%- render 'nd-support-{k}' -%}}" for k in keys)
    sec = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'support_section.liquid'), encoding='utf-8').read().replace('%%CASE%%', case)
    open(os.path.join(THEME, 'sections', 'nd-support.liquid'), 'w', encoding='utf-8').write(sec)
    hub = {'sections': {'main': {'type': 'nd-support', 'settings': {'article': 'hub', 'title': 'サポート'}}}, 'order': ['main']}
    open(os.path.join(templates, 'page.support.json'), 'w', encoding='utf-8').write('/*\n * Support hub (all help articles). Create a page with handle support and this template.\n */\n' + json.dumps(hub, ensure_ascii=False, indent=2))
    print('done', len(keys), 'articles')


main()
