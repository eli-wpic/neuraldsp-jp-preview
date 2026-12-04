#!/usr/bin/env python3
"""Turn the client's Japanese user manuals (Google Docs → .docx / zipped HTML) into theme snippets + assets.

    python3 tools/build_manuals.py <manuals-src dir> <theme dir>

manuals-src holds quad-cortex.docx, quad-cortex-mini.docx, nano-cortex.zip (or .docx).
Writes snippets/nd-manual-<key>.liquid (part: 'toc' renders the chapter list, anything else the body)
and assets/man-<hash>.webp (shared images are stored once). Re-run whenever Neural sends a new manual.
The translator's appendix (翻訳・用語に関する注記: editing notes, glossary sources) is internal and is left out.
"""
import hashlib, html, os, re, shutil, subprocess, sys, tempfile, zipfile

SRC, THEME = sys.argv[1], sys.argv[2]
KEYS = ['quad-cortex', 'quad-cortex-mini', 'nano-cortex']
MAX_W = 1200  # px; source images are ~2000px wide screenshots/diagrams


def pandoc_html(key, tmp):
    docx = os.path.join(SRC, key + '.docx')
    if os.path.exists(docx):
        out = subprocess.run(['pandoc', docx, '-t', 'html5', '--wrap=none', f'--extract-media={tmp}'], capture_output=True, text=True, check=True).stdout
        return out, tmp
    # Google Docs "Web page (.html, zipped)": bold lives in CSS classes, so turn those spans into <strong> first
    z = os.path.join(SRC, key + '.zip')
    zd = os.path.join(tmp, 'zip'); zipfile.ZipFile(z).extractall(zd)
    f = next(x for x in os.listdir(zd) if x.endswith('.html'))
    t = open(os.path.join(zd, f), encoding='utf-8').read()
    css = re.search(r'<style[^>]*>(.*?)</style>', t, re.S).group(1)
    bold = set(re.findall(r'\.(c\d+)\{[^}]*font-weight:700', css))
    def sp(m):
        cls = set(m.group(1).split())
        return f'<span class="{m.group(1)}"><strong>{m.group(2)}</strong></span>' if cls & bold and m.group(2).strip() and '<img' not in m.group(2) else m.group(0)
    t = re.sub(r'<span class="([^"]*)">((?:(?!</?span).)*)</span>', sp, t, flags=re.S)
    open(os.path.join(zd, 'pre.html'), 'w', encoding='utf-8').write(t)
    out = subprocess.run(['pandoc', 'pre.html', '-f', 'html-native_spans-native_divs', '-t', 'html5', '--wrap=none'], capture_output=True, text=True, check=True, cwd=zd).stdout
    return out, zd


def webp(png, assets):
    w = int(re.search(r'pixelWidth: (\d+)', subprocess.run(['sips', '-g', 'pixelWidth', png], capture_output=True, text=True).stdout).group(1))
    h = hashlib.sha1(open(png, 'rb').read()).hexdigest()[:10]
    name = f'man-{h}.webp'; dst = os.path.join(assets, name)
    if not os.path.exists(dst):
        args = ['cwebp', '-quiet', '-q', '78', '-m', '6']
        if w > MAX_W: args += ['-resize', str(MAX_W), '0']
        subprocess.run(args + [png, '-o', dst], check=True)
    info = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', dst], capture_output=True, text=True).stdout
    return name, int(re.search(r'pixelWidth: (\d+)', info).group(1)), int(re.search(r'pixelHeight: (\d+)', info).group(1))


def strip_tags(s): return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def table(m):
    t = m.group(0)
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S)
    cells = [re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S) for r in rows]
    if all(len(c) == 1 for c in cells):  # one-column table = the manual's grey note box
        return '<aside class="man-note">' + ''.join(c[0] for c in cells) + '</aside>'
    head = ''.join(f'<th>{c}</th>' for c in cells[0])
    body = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in cells[1:])
    return f'<div class="man-table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def build(key, assets, used):
    tmp = tempfile.mkdtemp()
    t, base = pandoc_html(key, tmp)
    t = t[t.index('<h1'):]
    m = re.search(r'<p>(?:<strong>)?\s*翻訳・用語に関する注記', t)
    if m: t = t[:m.start()]
    # images
    def img(m):
        tag = m.group(0)
        src = html.unescape(re.search(r'src="([^"]+)"', tag).group(1))
        p = src if os.path.isabs(src) else os.path.join(base, src)
        if not os.path.exists(p): return ''
        name, w, h = webp(p, assets); used.add(name)
        st = re.search(r'width:\s*([\d.]+)(in|px)', tag)
        disp = round(float(st.group(1)) * (96 if st.group(2) == 'in' else 1)) if st else w
        alt = html.escape(html.unescape((re.search(r'alt="([^"]*)"', tag) or [None, ''])[1]))
        return f'<img src="{{{{ \'{name}\' | asset_url }}}}" width="{w}" height="{h}" alt="{alt}" loading="lazy" decoding="async" style="--dw:{min(disp, 760)}px">'
    t = re.sub(r'<img[^>]*?/?>', img, t, flags=re.S)
    t = re.sub(r'<p>\s*(<img[^>]*>)\s*</p>', r'<figure class="man-fig">\1</figure>', t)
    t = re.sub(r'<table.*?</table>', table, t, flags=re.S)
    t = re.sub(r'<colgroup>.*?</colgroup>', '', t, flags=re.S)
    t = re.sub(r'\s(?:style|class)="(?!--dw|man-)[^"]*"', '', t)
    t = re.sub(r'</?u>', '', t)
    t = re.sub(r'<a href="(https?://[^"]+)">', r'<a href="\1" target="_blank" rel="noopener">', t)
    t = re.sub(r'href="#chapter_(\d+)"', lambda m: f'href="#ch-{int(m.group(1)):02d}"', t)
    # headings: chapter h1 → h2 section, h2 → h3, h3 → h4
    t = re.sub(r'<h3(\s|>)', r'<h4\1', t).replace('</h3>', '</h4>')
    t = re.sub(r'<h2(\s|>)', r'<h3\1', t).replace('</h2>', '</h3>')
    chapters = []
    def ch(m):
        inner = m.group(1)
        num = re.search(r'(\d{1,2})', strip_tags(inner.split('<br')[0])).group(1).zfill(2)
        title = strip_tags(inner.split('<br', 1)[1].split('>', 1)[1]) if '<br' in inner else strip_tags(inner)
        chapters.append([num, title, []])
        close = '</section>' if len(chapters) > 1 else ''
        return f'{close}<section class="man-chapter" id="ch-{num}" data-ch><h2 class="man-ch"><span class="man-ch__n">{num}</span>{html.escape(title)}</h2>'
    t = re.sub(r'<h1[^>]*>(.*?)</h1>', ch, t, flags=re.S) + '</section>'
    n = [0]
    def sub(m):
        n[0] += 1; sid = f'{key}-s{n[0]}'
        # attach to the chapter this heading is in
        pos = m.start(); idx = len(re.findall(r'<section class="man-chapter"', t[:pos])) - 1
        chapters[max(idx, 0)][2].append((sid, strip_tags(m.group(1))))
        return f'<h3 id="{sid}">{m.group(1)}</h3>'
    t = re.sub(r'<h3[^>]*>(.*?)</h3>', sub, t, flags=re.S)
    t = re.sub(r'<p>\s*</p>', '', t)
    t = re.sub(r'\n{2,}', '\n', t)
    assert '{%' not in t.replace("{{ '", '') and t.count('{{') == t.count("{{ 'man-"), 'liquid in manual text'
    toc = ''.join(
        f'<li><a href="#ch-{num}" data-toc="ch-{num}"><span>{num}</span>{html.escape(title)}</a>'
        + ('<ol>' + ''.join(f'<li><a href="#{sid}">{html.escape(s)}</a></li>' for sid, s in subs) + '</ol>' if subs else '')
        + '</li>' for num, title, subs in chapters)
    out = ("{%- comment -%} Generated by tools/build_manuals.py from the client's Japanese manual — re-run that script instead of editing. {%- endcomment -%}\n"
           f"{{%- if part == 'toc' -%}}<ol class=\"man-toc__list\">{toc}</ol>{{%- else -%}}\n{t}\n{{%- endif -%}}\n")
    path = os.path.join(THEME, 'snippets', f'nd-manual-{key}.liquid')
    open(path, 'w', encoding='utf-8').write(out)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{key}: {len(chapters)} chapters, {n[0]} sections, {len(out)//1024} KB snippet')


assets = os.path.join(THEME, 'assets'); used = set()
for k in KEYS:
    if os.path.exists(os.path.join(SRC, k + '.docx')) or os.path.exists(os.path.join(SRC, k + '.zip')): build(k, assets, used)
for f in os.listdir(assets):  # drop images from an older manual version
    if f.startswith('man-') and f.endswith('.webp') and f not in used: os.remove(os.path.join(assets, f))
print(len(used), 'images,', sum(os.path.getsize(os.path.join(assets, f)) for f in used) // 1024, 'KB')
