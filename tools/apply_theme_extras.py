"""Post-processing after convert_live_to_theme.py: settings that come from the theme's own assets, not the live site.
- 写真 uses the transparent photo sets shipped in assets/ (qc/mini/nano/psu/minipsu-photo-N.webp)
- every plugin page offers the same plugin with Quad Cortex or Quad Cortex mini
- both PSUs are offered as accessories on every hardware page (all PSUs work with all hardware)
Usage: python3 tools/apply_theme_extras.py neuraldsp-jp-theme"""
import json, re, sys
from pathlib import Path

THEME = Path(sys.argv[1])
T = THEME / 'templates'
PHOTOS = {'product.quad-cortex': ('qc', 5), 'product.quad-cortex-mini': ('mini', 4), 'product.nano-cortex': ('nano', 5),
          'product.psu': ('psu', 4)}
# review: each product offers only its own PSU (Nano uses the Quad Cortex PSU; it ships with a USB-C cable only)
ACCESSORIES = {'product.quad-cortex': ['gig-case', 'quad-cortex-psu'],
               'product.quad-cortex-mini': ['quad-cortex-mini-psu'],
               'product.nano-cortex': ['quad-cortex-psu']}
CODE = {'corywongx': 'cor', 'fortin-nameless-suite-x': 'for', 'gojirax': 'goj', 'misha-mansoor-x': 'mis', 'nollyx': 'nol',
        'parallaxx': 'par', 'petrucci-x': 'pet', 'plinix': 'pli', 'rabea-x': 'rab', 'soldano-slo-100x': 'slo', 'tim-henson-x': 'tim'}


def load(name):
    raw = (T / f'{name}.json').read_text()
    m = re.match(r'^\s*/\*[\s\S]*?\*/\s*', raw)
    head = m.group(0) if m else ''
    return head, json.loads(raw[len(head):])


def save(name, head, data):
    (T / f'{name}.json').write_text(head + json.dumps(data, ensure_ascii=False, indent=2))


for f in sorted(T.glob('product.*.json')):
    name = f.stem
    head, d = load(name)
    main = d['sections'].get('main')
    if not main:
        continue
    st = main.setdefault('settings', {})
    if name in PHOTOS:
        key, n = PHOTOS[name]
        st['photo_assets'] = ','.join(f'{key}-photo-{i}.webp' for i in range(1, n + 1))
    if name in ACCESSORIES:
        st['accessories'] = ACCESSORIES[name]
        st['show_accessories'] = True
    sfx = name.split('.', 1)[1]
    code = None
    if sfx.startswith('quad-cortex-mini-') and len(sfx) == len('quad-cortex-mini-') + 3:
        code = sfx[-3:]
    elif sfx.startswith('quadcortex-'):
        code = CODE.get(sfx[len('quadcortex-'):])
    elif sfx == 'archetype-john-mayer-x':
        code = 'joh'
    if code:
        st['hardware_choices'] = [f'quadcortex-plugin-bundle-{code}', f'quadcortex-mini-plugin-bundle-{code}']
    save(name, head, d)

# template for the new mini PSU product (create the product in Shopify, then assign this template)
head, psu = load('product.psu')
hero = next((k for k in psu['order'] if psu['sections'][k]['type'] == 'nd-hero'), None)
if hero:
    psu['sections'][hero]['settings'].update(title='Quad Cortex mini 電源アダプター（PSU）', asset_image='minipsu-photo-1.webp',
        subtitle='Quad Cortex mini用電源アダプターです。Quad Cortex・Nano Cortexでもご使用いただけます。')
psu['sections']['main']['settings']['photo_assets'] = ','.join(f'minipsu-photo-{i}.webp' for i in (1, 2, 4, 5, 7))
save('product.mini-psu', '/*\n * Mini PSU: create the product (handle quad-cortex-mini-psu) and assign this template. Hero copy is a draft to confirm.\n */\n', psu)
print('ok')

# plugin pages: the hero is the plugin's video only (no product card picture on top)
for f in sorted(T.glob('product.*.json')):
    head, d = load(f.stem)
    changed = False
    for k in d['order']:
        sec = d['sections'][k]
        if sec['type'] == 'nd-hero' and sec.get('settings', {}).get('video_url') and ('plugin' in json.dumps(sec, ensure_ascii=False).lower() or 'archetype' in json.dumps(sec, ensure_ascii=False).lower() or ' x' in sec['settings'].get('title', '').lower()):
            for key in ('image', 'image_url', 'asset_image'):
                if sec['settings'].pop(key, None) is not None:
                    changed = True
    if changed:
        save(f.stem, head, d)

# Cortex Control / Cortex Cloud: the film loops behind the hero and plays in place (same as product pages)
for name in ('page.cortex-control', 'page.neuraldsp-account'):
    head, d = load(name)
    vid = next((d['sections'][k]['settings'].get('youtube_id') for k in d['order'] if d['sections'][k]['type'] == 'nd-video'), None)
    hero = next((k for k in d['order'] if d['sections'][k]['type'] == 'nd-hero'), None)
    if vid and hero:
        hs = d['sections'][hero]['settings']
        hs.update(bg_youtube=vid, film_url=f'https://youtu.be/{vid}', overlay=hs.get('overlay', 55))
        hs.pop('image_url', None)
        d['order'] = [k for k in d['order'] if d['sections'][k]['type'] != 'nd-video']
        d['sections'] = {k: v for k, v in d['sections'].items() if k in d['order']}
        save(name, head, d)
print('extras ok')

# live legal pages link to Japanese page handles that only work through a redirect; point them at the real pages
for f in list(T.glob('*.json')) + list((THEME / 'sections').glob('*.json')):
    s = f.read_text()
    o = s
    for a, b in (('/pages/返金ポリシー', '/pages/refund-policy'), ('/pages/プライバシーポリシー', '/pages/privacy-policy')):
        s = s.replace(a, b)
    if s != o:
        f.write_text(s)

# mini page: the visual comparison (same as the homepage, without the chooser) before the full table, which sits behind a button
head, m = load('product.quad-cortex-mini')
_, home = load('index')
if 'compare' not in m['order'] and 'compare' in home['sections'] and 'rich_text_ewyvb6' in m['order']:
    comp = json.loads(json.dumps(home['sections']['compare']))
    comp['settings'].update(show_chooser=False, eyebrow='Compare', heading='Quad Cortex mini と比べる', body='')
    m['sections']['compare'] = comp
    m['order'].insert(m['order'].index('rich_text_ewyvb6'), 'compare')
    m['sections']['rich_text_ewyvb6']['settings']['collapsed_label'] = '詳しい比較表を見る（機能・入出力）'
    save('product.quad-cortex-mini', head, m)

# product pages end the same way: no closing photo on the mini page, no 製品アップデート button anywhere
for f in sorted(T.glob('product.*.json')):
    head, d = load(f.stem)
    changed = False
    if f.stem == 'product.quad-cortex-mini' and 'single_image_g7kzr7' in d['order']:
        d['order'].remove('single_image_g7kzr7'); d['sections'].pop('single_image_g7kzr7', None); changed = True
    for k in d['order']:
        sec = d['sections'][k]
        if sec['type'] != 'nd-specs':
            continue
        drop = [b for b, blk in sec.get('blocks', {}).items() if '製品アップデート' in blk.get('settings', {}).get('label', '')]
        for b in drop:
            sec['blocks'].pop(b); sec['block_order'] = [x for x in sec.get('block_order', []) if x != b]; changed = True
    if changed:
        save(f.stem, head, d)
        print('cleaned', f.stem)

# ---- client review round (Nov 2026) ----
GENRES = {'pli': 'progressive,versatile', 'goj': 'acg', 'cor': 'versatile,oldschool', 'joh': 'oldschool,versatile',
          'mis': 'progressive,acg', 'tim': 'progressive,acg', 'rab': 'acg,versatile', 'pet': 'progressive,versatile',
          'nol': 'progressive', 'slo': 'oldschool', 'for': 'acg', 'par': 'bass'}
for name in ('index', 'page.quadcortex-plugin-bundle', 'page.quadcortex-mini-plugin-bundle'):
    head, d = load(name)
    sec = d['sections'].get('plugins')
    if sec:
        for b in sec['blocks'].values():
            code = b['settings'].get('product', '')[-3:]
            if code in GENRES:
                b['settings']['tones'] = GENRES[code]
        st = sec['settings']
        for k in ('tone_clean', 'tone_crunch', 'tone_highgain', 'tone_ambient', 'tone_map'):
            st.pop(k, None)
    if name != 'index' and 'main' in d['sections']:
        d['sections']['main'].setdefault('settings', {}).update(
            title_override='プラグインセット',
            subtitle='プラグインは Quad Cortex または Quad Cortex mini とのセットでのみご購入いただけます。お好きなプラグインを選び、本体と一緒にお求めください。')
    save(name, head, d)

# comparison: front-facing photos for every product
FRONT = {'quad-cortex': 'qc-photo-1.webp', 'quad-cortex-mini': 'mini-photo-2.webp', 'nano-cortex': 'nano-photo-1.webp'}
for name in ('index', 'product.quad-cortex-mini'):
    head, d = load(name)
    if 'compare' in d['sections']:
        for b in d['sections']['compare']['blocks'].values():
            b['settings']['image_asset'] = FRONT.get(b['settings'].get('product'), '')
        save(name, head, d)

# Cortex Control / Cloud: still picture behind the title (a muted YouTube loop shows a bot check in some browsers); the film still plays on click
for name in ('page.cortex-control', 'page.neuraldsp-account'):
    head, d = load(name)
    hero = next((k for k in d['order'] if d['sections'][k]['type'] == 'nd-hero'), None)
    if hero:
        hs = d['sections'][hero]['settings']
        hs.pop('bg_youtube', None)
        hs['bg_image_url'] = 'https://cdn.shopify.com/s/files/1/0747/8109/8202/files/hero_1_7da1ff2b-0c59-4f40-ba10-c336e631ad91.webp?v=1743734645'
        save(name, head, d)

# PSU pages: choose between the Quad Cortex PSU and the mini PSU
for name in ('product.psu', 'product.mini-psu'):
    head, d = load(name)
    d['sections']['main']['settings'].update(hardware_choices=['quad-cortex-psu', 'quad-cortex-mini-psu'], hardware_heading='タイプを選ぶ',
        hardware_sub='どちらの電源アダプターも Quad Cortex・Quad Cortex mini・Nano Cortex でご使用いただけます。',
        soon_label='Quad Cortex mini 電源アダプター（PSU）', soon_image='minipsu-photo-1.webp')
    save(name, head, d)

# Gig Case: real photos instead of renders
head, d = load('product.gig-case')
# five distinct real photos: angled with strap, front, open with a Quad Cortex, packed with cables, side
d['sections']['main']['settings']['photo_assets'] = ','.join(f'gigcase-photo-{i}.webp' for i in (10, 1, 4, 6, 11))
save('product.gig-case', head, d)

# Nano Cortex signal chain: vertical tabs (category list → devices + chain picture) instead of one long text block
head, d = load('product.nano-cortex')
if 'custom_liquid_qmu8mb' in d['sections'] and d['sections']['custom_liquid_qmu8mb']['type'] == 'nd-feature':
    src = d['sections']['custom_liquid_qmu8mb']['settings']
    parts = re.split(r'<h2>(.*?)</h2>', src.get('body', ''))
    chunks = [(src.get('heading', 'Neural Capture'), parts[0])] + list(zip(parts[1::2], parts[2::2]))
    link = re.search(r'<p>\s*<a href="([^"]+)"[^>]*>\s*([^<]+?)\s*</a>\s*</p>\s*$', chunks[-1][1])
    if link:
        chunks[-1] = (chunks[-1][0], chunks[-1][1][:link.start()])
    img = {'Neural Capture': 'capture', 'Impulse Responses': 'cab', 'Pre Effects': 'pre', 'Post Effects': 'post', 'EQ（イコライザー）': 'eq', 'インプットゲート': 'input-gate'}
    base = 'https://cdn.shopify.com/s/files/1/0747/8109/8202/files/nc-{}-chain.webp'
    blocks = {}
    for i, (label, body) in enumerate(chunks):
        st = {'label': label.strip(), 'body': body.strip()}
        if label.strip() in img:
            st['image_url'] = base.format(img[label.strip()])
        blocks[f'tab_{i}'] = {'type': 'tab', 'settings': st}
    d['sections']['custom_liquid_qmu8mb'] = {'type': 'nd-tabs', 'settings': {'heading': 'シグナルチェーン',
        **({'link_label': link.group(2), 'link_url': link.group(1)} if link else {})}, 'blocks': blocks, 'block_order': list(blocks)}
    save('product.nano-cortex', head, d)

# menu: the page covers Cortex Control and Cortex Cloud
p = THEME / 'sections' / 'header-group.json'
s = p.read_text()
p.write_text(s.replace('"label": "Cortex Cloud"', '"label": "Cortex Control"').replace('"label": "Cortex Control / Cloud"', '"label": "Cortex Control"'))
print('review round ok')

# Quad Cortex: the full film Shopify already hosts plays in place (no YouTube embed needed)
head, d = load('product.quad-cortex')
d['sections']['main']['settings']['film_mp4'] = 'https://cdn.shopify.com/videos/c/o/v/850a2016b0514a52a3e5448579317965.mp4'
save('product.quad-cortex', head, d)
# mini PSU: five distinct photos (no repeats)
head, d = load('product.mini-psu')
d['sections']['main']['settings']['photo_assets'] = ','.join(f'minipsu-photo-{i}.webp' for i in (1, 2, 4, 5, 7))
save('product.mini-psu', head, d)

# ---- client review round 2 (Nov 2026) ----
# Cortex Control hidden for now: menu tab, homepage section, Quad Cortex page section.
# "disabled": true is Shopify's own hide switch, so each one comes back with the eye icon in the theme editor (or by deleting the flag).
for name, key in (('index', 'cortex_control'), ('product.quad-cortex', 'custom_liquid_aieqim')):
    head, d = load(name)
    if key in d['sections']:
        d['sections'][key]['disabled'] = True
        save(name, head, d)
MANUALS = ('Quad Cortex マニュアル|https://neuraldsp.com/manual/quad-cortex\n'
           'Quad Cortex mini マニュアル|https://neuraldsp.com/manual/quad-cortex-mini\n'
           'Nano Cortex マニュアル|https://neuraldsp.com/manual/nano-cortex')
for grp in ('header-group', 'footer-group'):
    p = THEME / 'sections' / f'{grp}.json'
    g = json.loads(p.read_text())
    sec = next(iter(g['sections'].values()))
    for b in sec['blocks'].values():
        st = b['settings']
        if grp == 'header-group' and st.get('url') == '/pages/neuraldsp-account':
            b['disabled'] = True
        if grp == 'footer-group':
            if st.get('title') == 'コミュニティ':
                b['disabled'] = True  # community column hidden (review); unhide in the editor if wanted
            if st.get('title') == 'サポート':
                st['links'] = re.sub(r'^ユーザーマニュアル\|[^\n]*', MANUALS, st['links'], flags=re.M)
            if st.get('title') == '製品':  # the Cortex Cloud link goes to the hidden Cortex Control / Cloud page
                st['links'] = '\n'.join(l for l in st['links'].split('\n') if not l.endswith('/pages/neuraldsp-account'))
    if grp == 'footer-group':
        sec['settings']['legal'] = ('Neural DSP®, Neural Capture®, Capture®, Quad Cortex®, Archetype®, Algorithmically Perfect®, and Nameless® '
                                    'are registered trademarks of Neural DSP Technologies Oy.')
    p.write_text(json.dumps(g, ensure_ascii=False, indent=2))
# plugin list: no download note under the buttons
for name in ('index', 'page.quadcortex-plugin-bundle', 'page.quadcortex-mini-plugin-bundle'):
    head, d = load(name)
    if 'plugins' in d['sections']:
        d['sections']['plugins']['settings']['trial_note'] = ''
        save(name, head, d)
# Nano Cortex: 360° film centred on white; the Yo Onitan sound demo hidden
head, d = load('product.nano-cortex')
if 'custom_liquid_d6ym6c' in d['sections']:
    d['sections']['custom_liquid_d6ym6c']['settings'].update(layout='media', light=True)
if 'video_89yj6x' in d['sections']:
    d['sections']['video_89yj6x']['disabled'] = True
save('product.nano-cortex', head, d)
# shopping guide: smaller type, left-aligned
head, d = load('page.shopping-guide')
for k, sec in d['sections'].items():
    if sec['type'] in ('nd-faq', 'main-page'):
        sec.setdefault('settings', {})['compact'] = True
save('page.shopping-guide', head, d)
print('review round 2 ok')

# ---- client review round 3 (Nov 2026) ----
# hardware pages: photos are the key visual (the 3D viewer stays in the theme: set Left column back to "3D model + photos" to return it)
for name in ('product.quad-cortex', 'product.quad-cortex-mini', 'product.nano-cortex'):
    head, d = load(name)
    d['sections']['main']['settings']['media_mode'] = '3d'  # all three hardware pages use the 3D viewer with view buttons, film and 写真 (Eli, Nov 16)
    if name == 'product.nano-cortex':
        d['sections']['main']['settings']['acc_note'] = '本体には USB-C ケーブルが付属します（電源アダプターは付属しません）。USB-C ケーブルからの給電でもご使用いただけます。'
    save(name, head, d)
# Quad Cortex: the touchscreen film has a white background baked in around the unit; clip it to the unit's outline
head, d = load('product.quad-cortex')
if 'image_with_text_gqqlkf' in d['sections']:
    d['sections']['image_with_text_gqqlkf']['settings']['clip_white'] = True
    save('product.quad-cortex', head, d)
print('review round 3 ok')

# ---- client review round 4 (Nov 16): follow neuraldsp.com/quad-cortex(-mini) for Neural Capture, I/O and the QC vs mini table ----
import html as _html
def insert_after(d, after, key, sec):
    d['sections'][key] = sec
    if key in d['order']: d['order'].remove(key)
    i = d['order'].index(after) + 1 if after in d['order'] else len(d['order'])
    d['order'].insert(i, key)

CAPV = {'type': 'nd-capture-versions', 'settings': {'eyebrow': '', 'heading': '', 'body': ''},
  'blocks': {
    'v1': {'type': 'version', 'settings': {'title': 'Neural Capture', 'version': 'Version 1', 'color': '#7cc4f5', 'where': 'デバイス上で処理',
      'text': '<p>高速・効率的で、完全にオフライン対応。Neural Capture V1 は本体上で直接動作し、多くのアンプ、キャビネット、オーバードライブペダルに対して正確なキャプチャ結果を提供します。日常的な使用や、透明感のあるゲインステージ、処理負荷を気にせず複雑なプリセットを構築したい場合に最適です。</p>'}},
    'v2': {'type': 'version', 'settings': {'title': 'Neural Capture', 'version': 'Version 2', 'color': '#f5cf3d', 'where': 'クラウドで処理',
      'text': '<p>Neural Capture V2 は Cortex Cloud を使用し、より高解像度なアルゴリズムで Capture を処理します。ファズやコンプレッサー、ダイナミクスの高いチューブアンプなど、タッチへの反応が重要な機材に対して、さらに高い精度を実現。ボリュームノブ操作によるクリーンアップ、アンプのサグやブルーム、速いトランジェント、ブレンドコントロールといった繊細な挙動まで、極めて正確にキャプチャします。</p>'}}},
  'block_order': ['v1', 'v2']}

def versus_from_table_html(h):
    """Turn the old comparison HTML (three <table>s with footnotes between them) into nd-versus blocks."""
    blocks, order = {}, []
    def add(t, st):
        k = f'{t}_{len(order)}'; blocks[k] = {'type': t, 'settings': st}; order.append(k)
    titles = ['CorOS 機能', 'ハードウェア I/O', 'その他']
    parts = re.split(r'(<table.*?</table>)', h, flags=re.S)
    ti = 0
    for part in parts:
        if part.startswith('<table'):
            add('group', {'title': titles[ti] if ti < len(titles) else f'表 {ti+1}'}); ti += 1
            for tr in re.findall(r'<tbody>(.*?)</tbody>', part, re.S)[0].split('</tr>'):
                m = re.search(r'<th>(.*?)</th><td>(.*?)</td><td>(.*?)</td>', tr, re.S)
                if not m: continue
                clean = lambda x: _html.unescape(re.sub(r'<br\s*/?>', '\n', x)).strip()
                add('row', {'label': clean(m.group(1)), 'a': clean(m.group(2)), 'b': clean(m.group(3))})
        elif ti:
            for p in re.findall(r'<p>(\*.*?)</p>', part, re.S):
                add('note', {'text': _html.unescape(p).strip()})
    # numbers updated to the official table (neuraldsp.com/quad-cortex-mini, Nov 2026)
    fix = {'バーチャル・デバイス・ライブラリ': ('200+', '200+'), 'Neural Capture ライブラリ': ('2000+', '2000+'),
           'インパルス・レスポンス（IR）ライブラリ': ('1000+', '1000+'), 'ユーザー・キャプチャ保存数': None,
           '外形寸法': ('22.8 × 11.8 × 6.5 cm（8.9 × 4.6 × 2.5インチ）', '29 × 19.5 × 6.9 cm（11.4 × 7.7 × 2.7インチ）'),
           '電源スイッチ': ('対応', '対応'), 'パラメーター・エンコーダー割り当て': ('対応*', '対応（最大10個同時）')}
    for k in order:
        st = blocks[k]['settings']
        if blocks[k]['type'] != 'row': continue
        if st['label'] == 'ユーザー・キャプチャ保存数': st['label'] = 'ユーザー・キャプチャー保存数'
        if fix.get(st['label']): st['a'], st['b'] = fix[st['label']]
        if st['label'] == '価格': st['a'] = st['b'] = '__drop__'
    order = [k for k in order if blocks[k]['settings'].get('a') != '__drop__']  # price is shown under each photo from the live product
    blocks = {k: blocks[k] for k in order}
    return blocks, order

head, mini = load('product.quad-cortex-mini')
old = mini['sections'].get('rich_text_ewyvb6', {}).get('settings', {}).get('html', '')
vblocks, vorder = versus_from_table_html(old)
def versus(heading):
    return {'type': 'nd-versus', 'settings': {'eyebrow': 'Compare', 'heading': heading,
        'product_a': 'quad-cortex-mini', 'image_a': 'mini-top.webp', 'width_a': 22.8,
        'product_b': 'quad-cortex', 'image_b': 'qc-top.webp', 'width_b': 29,
        'feature_label': '機能', 'tax_label': '税込', 'cta_label': '詳しく見る'},
        'blocks': json.loads(json.dumps(vblocks)), 'block_order': list(vorder)}

MINI_HL = [('Quad Cortex の処理能力をそのまま', 'フラッグシップの性能を、コンパクトなボディに。'),
           ('直感的なビジュアル操作', 'グリッド型のシグナルフローを備えた 7インチタッチスクリーン。'),
           ('Neural Capture テクノロジー', '実機のアンプ、キャビネット、ドライブペダル、コンプレッサーを、極めて高精度なデジタルレプリカとして作成・演奏できます。'),
           ('設置面積は 50% 以上コンパクト', 'Quad Cortex のパワーを、どこへでも。')]
# Quad Cortex mini
if vorder:
    insert_after(mini, 'rich_text_w4egmi', 'versus', versus('Quad Cortex と比べる'))
    for k in ('compare', 'rich_text_ewyvb6'):
        if k in mini['sections']: mini['sections'][k]['disabled'] = True  # replaced by "versus"; switch back on in the editor if needed
insert_after(mini, 'rich_text_4vbhpb', 'capture_versions', json.loads(json.dumps(CAPV)))
io = mini['sections']['custom_liquid_tpwyqn']
io['settings'].update(layout='stacked', show_numbers=False, image_asset='mini-rear.webp', image_url='')
for i, (t, x) in enumerate(MINI_HL):
    io['blocks'][f'hl_{i}'] = {'type': 'highlight', 'settings': {'title': t, 'text': x}}
io['block_order'] = [f'hl_{i}' for i in range(len(MINI_HL))] + [b for b in io['block_order'] if not b.startswith('hl_')]
save('product.quad-cortex-mini', head, mini)

# Quad Cortex
head, qc = load('product.quad-cortex')
insert_after(qc, 'rich_text_4vbhpb', 'capture_versions', json.loads(json.dumps(CAPV)))
qc['sections']['custom_liquid_tpwyqn']['settings'].update(layout='stacked', show_numbers=True)
if vorder: insert_after(qc, 'rich_text_dgvea3', 'versus', versus('Quad Cortex mini と比べる'))
save('product.quad-cortex', head, qc)

# Nano keeps its side-by-side list with numbers
head, d = load('product.nano-cortex')
for k, sec in d['sections'].items():
    if sec['type'] == 'nd-numbered': sec['settings'].setdefault('show_numbers', True)
save('product.nano-cortex', head, d)

# comparisons are Quad Cortex and Quad Cortex mini only: Nano hidden in the homepage chooser (switch the block back on to return it)
head, d = load('index')
c = d['sections'].get('compare')
if c and 'm2' in c['blocks']:
    c['blocks']['m2']['disabled'] = True
    c['blocks']['m0']['settings']['recommend_for'] = 'features_yes,features_no,portable_no,price_no'
    c['settings']['body'] = '2つの質問に答えると、Quad Cortex と Quad Cortex mini のどちらがおすすめか分かります。'
save('index', head, d)
print('review round 4 ok', len(vorder), 'table blocks')

# the Neural Capture text sections no longer carry the V1/V2 paragraphs and the English V1 card image: the cards below show them
for name in ('product.quad-cortex', 'product.quad-cortex-mini'):
    head, d = load(name)
    f = d['sections'].get('rich_text_4vbhpb')
    if f:
        b = f['settings'].get('body', '')
        if '高速・効率的で' in b:
            f['settings']['body'] = re.sub(r'(<br/>)+</p>', '</p>', b[:b.index('<p>高速・効率的で')])
        if 'capture-v1-img' in f['settings'].get('image_url', ''):
            f['settings']['image_url'] = ''
            f['settings']['layout'] = 'center'
    save(name, head, d)
print('round 4 capture text ok')

# ---- round 5 (Nov 16): hardware sections laid out like neuraldsp.com (heading + yellow separator, photo full width, list in columns) ----
# The old image_url on the Nano controls / I/O and the mini I/O was neuraldsp.jp's yellow heading separator, not a photo.
NANO_CTRL_PINS = {'1': (39.8, 36.8), '2': (75.3, 36.8), '3': (11.5, 16.0), '4': (85.8, 16.0), '5': (31.0, 16.0), '6': (48.6, 16.0),
                  '7': (66.3, 16.0), '8': (9.1, 39.3), '9': (88.1, 39.3), '10': (9.3, 62.6), '11': (88.1, 62.6), '12': (9.0, 87.4)}
NANO_IO_PINS = {'1': (13.6, 67), '2': (27.5, 67), '3': (51.0, 70.8), '4': (60.9, 67), '5': (72.9, 70.3), '6': (80.1, 26.4), '7': (80.5, 72.5), '8': (87.9, 70.3)}
def pins(sec, table):
    for b in sec['block_order']:
        st = sec['blocks'][b]['settings']
        if sec['blocks'][b]['type'] != 'item': continue
        xy = table.get(str(st.get('number', '')))
        if xy: st['x'], st['y'] = str(xy[0]), str(xy[1])
        else: st.pop('x', None); st.pop('y', None)

head, d = load('product.nano-cortex')
c = d['sections']['rich_text_qkpgfd']
c['settings'].update(layout='stacked', head_position='above', separator=True, show_numbers=True, image_url='', image_asset='nano-top.webp', media_max=600)
pins(c, NANO_CTRL_PINS)
io = d['sections']['rich_text_ae8n7g']
io['settings'].update(layout='stacked', head_position='above', separator=True, show_numbers=True, image_url='', image_asset='nano-rear.webp', media_max=820)
pins(io, NANO_IO_PINS)
save('product.nano-cortex', head, d)

head, d = load('product.quad-cortex-mini')
d['sections']['custom_liquid_tpwyqn']['settings'].update(head_position='above', separator=True, image_url='')
save('product.quad-cortex-mini', head, d)

head, d = load('product.quad-cortex')
d['sections']['custom_liquid_tpwyqn']['settings'].update(head_position='below', separator=True)
save('product.quad-cortex', head, d)
print('round 5 hardware sections ok')

# ---- round 6 (Nov 16): campaign off by default (QC opens first), Latest News hidden (switch back on in the editor) ----
head, d = load('index')
q = d['sections'].get('qc3d')
if q:
    for b in q['blocks'].values():
        if b['type'] == 'campaign': b['settings']['enabled'] = False
if 'news' in d['sections']: d['sections']['news']['disabled'] = False  # back on the homepage (global site has Latest news at the bottom)
save('index', head, d)
for grp in ('header-group', 'footer-group'):
    p = THEME / 'sections' / f'{grp}.json'
    g = json.loads(p.read_text())
    for sec in g['sections'].values():
        for b in sec.get('blocks', {}).values():
            st = b['settings']
            if st.get('url') == '/blogs/news': b['disabled'] = True
            if isinstance(st.get('links'), str) and '/blogs/news' in st['links']:
                st['links'] = '\n'.join(l for l in st['links'].split('\n') if '/blogs/news' not in l)
    p.write_text(json.dumps(g, ensure_ascii=False, indent=2))
print('round 6 ok')

# ---- round 7 (Nov 16): what the global pages have and ours didn't ----
sys.path.insert(0, str(Path(__file__).parent))
from nano_faq_ja import NANO_FAQ
COROS_LIST = ('<ul><li>X 対応プラグイン 5 種類が新たに Quad Cortex に対応し、合計 70 種類以上の新しいバーチャルデバイスを追加</li>'
              '<li>すべての Quad Cortex / Quad Cortex mini ユーザー向けに、8 種類の新しいバーチャルデバイス</li>'
              '<li>Device Presets：より速く、より柔軟にリグを組める新しい方法</li>'
              '<li>Neural DSP チームによる 2,000 種類以上のファクトリー Device Presets</li>'
              '<li>お気に入り／最近使った項目メニューを刷新</li></ul>')
def coros(url):
    return {'type': 'nd-update', 'settings': {'badge': 'MAJOR UPDATE', 'heading': 'CorOS 4.1.0 を公開しました', 'youtube_id': 'NSDRgQ0qxz0',
            'list_heading': '4.1.0 の新機能', 'body': COROS_LIST, 'button_label': '変更履歴をすべて見る', 'button_url': url}}
def cols(heading, body, items, n=3):
    blocks = {f'c{i}': {'type': 'column', 'settings': {'title': t, 'text': f'<p>{x}</p>'}} for i, (t, x) in enumerate(items)}
    return {'type': 'nd-columns', 'settings': {'heading': heading, 'body': body, 'columns': n}, 'blocks': blocks, 'block_order': list(blocks)}

# Quad Cortex: global-style CorOS block (with the official first-look video), the four feature cards, Plugin Compatibility
head, d = load('product.quad-cortex')
old = d['sections'].get('custom_liquid_jamdvc')
if old:
    insert_after(d, 'custom_liquid_jamdvc', 'coros_update', coros(old['settings'].get('button_url', '')))
    old['disabled'] = True
cards = [('キャビネットブロック & EQ', '<p><strong>キャビネットブロック</strong></p><p>1,000 種類以上の完璧にキャプチャーされたインパルスレスポンスを収録した、世界でも屈指の IR コレクション。実際のスタジオのように、スピーカーの周りに配置できるバーチャルマイクを備えた唯一の製品です。サードパーティ製 IR も簡単に読み込めます。</p><p><strong>パワフルなパラメトリック EQ</strong></p><p>すべてを指先でコントロール。7 インチのマルチタッチディスプレイを最大限に活かした、直感的で楽しく使えるパラメトリック EQ です。</p>'),
         ('比類のない直感性と柔軟性', '<p><strong>ドラッグ＆ドロップ</strong></p><p>ブロックをドラッグ＆ドロップするだけで、順番やルーティングを数秒で変更できます。</p><p><strong>入力と出力</strong></p><p>ワンスワイプで入出力の設定を確認・調整できます。</p>'),
         ('スイッチングモード', '<p>モードの切り替えはとても簡単。機能へのアクセスやスイッチのカスタマイズも自在です。</p><p><strong>Stomp モード</strong></p><p>アナログのペダルボードのように、リグ内の好きなブロックをフットスイッチに割り当ててオン／オフできます。</p><p><strong>Scene モード</strong></p><p>フットスイッチ 1 つで、リグ内の複数のブロックの設定を瞬時に切り替えられます。</p><p><strong>Preset モード</strong></p><p>8 つのバーチャルリグに瞬時にアクセスできます。</p>'),
         ('コンポーネント', '<p>美しいアルマイト加工のアルミニウム・ユニボディに、色あせないレーザー刻印のグラフィック。マルチタッチディスプレイは、厚さ 1.8mm の化学強化 Corning® 保護ガラスで守られています。</p>')]
pc = {f'k{i}': {'type': 'card', 'settings': {'title': t, 'text': x}} for i, (t, x) in enumerate(cards)}
insert_after(d, 'custom_liquid_cypaxf', 'feature_cards', {'type': 'nd-popcards', 'settings': {'heading': '', 'more_label': '詳しく見る'}, 'blocks': pc, 'block_order': list(pc)})
insert_after(d, 'custom_liquid_tpwyqn', 'plugin_compat', {'type': 'nd-feature', 'settings': {'layout': 'center', 'heading': 'Plugin Compatibility',
    'body': '<p>Neural DSP のプラグインを Quad Cortex に読み込んで、新たな可能性を広げましょう。</p>', 'button_label': '詳しく見る', 'button_url': '/pages/quad-cortex-and-plugin-bundle'}})
save('product.quad-cortex', head, d)

# Quad Cortex mini: CorOS block near the top, and the control details under 速く、直感的な操作性のための設計
head, d = load('product.quad-cortex-mini')
qc_url = old['settings'].get('button_url', '') if old else ''
insert_after(d, 'product_newsletter_popup_qjp3np', 'coros_update', coros(qc_url))
gh = json.dumps(d['sections'].get('rich_text_gh63bm', {}), ensure_ascii=False)
if 'Parameter Focus' not in gh:
    insert_after(d, 'rich_text_gh63bm', 'mini_controls', cols('', '', [
        ('タッチスクリーンとロータリーフットスイッチ', '7 インチのタッチスクリーンと 4 基のステンレス製ロータリーフットスイッチで、音作りでも演奏中でも、指先と足元で反応よく確かな操作が可能です。'),
        ('Parameter Focus System', 'ブロックを選択すると、ロータリーフットスイッチが最も関連性の高いパラメーターに自動で割り当てられます。耳で音を作り込み、すばやく設定を変えられるので、メニュー操作ではなく演奏に集中できます。'),
        ('柔軟なスイッチングモード', '演奏スタイルに合わせて操作方法を選べます。Preset モード：リグ全体を切り替え／Scene モード：1 つのプリセット内でシームレスに変化／Stomp モード：ペダルボード感覚で操作／Hybrid モード：フットスイッチの列ごとにモードを組み合わせ。'),
        ('Gig View', '大きな文字とわかりやすい表示で、ライブに最適な高コントラストのレイアウト。Opposite Page Preview で反対側のページの割り当ても一目で確認でき、曲の途中で迷うことはありません。')], 4))
save('product.quad-cortex-mini', head, d)

# Nano Cortex: NanOS 2.3.0 (was 2.2.0), players and use cases, all 40 FAQs
head, d = load('product.nano-cortex')
o = d['sections'].get('custom_liquid_6hmybr')
if o:
    insert_after(d, 'custom_liquid_6hmybr', 'nanos_update', {'type': 'nd-update', 'settings': {'badge': 'UPDATE', 'heading': 'NanOS 2.3.0 を公開しました',
        'list_heading': '2.3.0 の新機能',
        'body': '<p>新しいエフェクト 5 種類</p><ul><li>Blossom (ST)（Strymon® BigSky® の Bloom モードにインスパイア）</li><li>Shimmer</li><li>Poly Octaver（Electro-Harmonix® POG® にインスパイア）</li><li>Wham（DigiTech® Whammy® にインスパイア）</li><li>Chief OC2（BOSS® OC-2 にインスパイア）</li></ul><p>メトロノーム</p>',
        'button_label': '変更履歴をすべて見る（英語）', 'button_url': 'https://neuraldsp.com/nano-cortex-updates/nanos-2-3-0-is-now-available'}})
    o['disabled'] = True
insert_after(d, 'rich_text_w8yrhb', 'players', cols('あらゆるプレイヤーに。あらゆるセットアップに。',
    '<p>あらゆるレベルのギタリスト、ベーシストのために。経験豊富なプロも、スタジオ中心のクリエイターも、これから始める方も、Nano Cortex なら手間なく世界最高峰のトーンが手に入ります。</p>', [
    ('ツアーミュージシャン', '重いリグはもう必要ありません。スタジオグレードのサウンド、アンプとキャビネットの置き換え、ペダルボードへのシームレスな統合まで、ライブにそのまま使える完全なセットアップがギグバッグに収まります。内蔵の Transpose エフェクトでチューニングを瞬時に変え、FOH や FRFR キャビネットに直接接続して、毎晩どこでも安定したトーンを。'),
    ('スタジオプレイヤー／プロデューサー', 'キャビネットのマイキングも、完璧なテイクを追いかける必要もありません。Nano Cortex は高品質な USB オーディオインターフェース（24bit / 48kHz、4 イン / 3 アウト）としても使え、お気に入りのアンプで録音したり、それをキャプチャーして持ち運んだりできます。クリーンで、速く、静か。現代のセッションのために。'),
    ('これから始める方', 'デジタル機材が初めてでも大丈夫。箱から出してすぐに素晴らしいサウンドを作れ、Cortex Cloud の何千ものトーンを試しながら、高価なペダルやアンプを揃えなくてもリグを広げられます。ヘッドフォンで静かに練習したり、モニターにつないだり。ひらめいたときは、そのまま高音質でコンピューターに録音できます。')]))
insert_after(d, 'players', 'use_cases', cols('1 台で、無限の可能性。',
    '<p>Nano Cortex は、オールインワンのリグであり、アンプとキャビネットの代わりであり、パワフルなマルチエフェクターでもあります。しかもギグバッグに収まるサイズです。</p>', [
    ('どこでも、完全なリグを', 'ステージでも、スタジオでも、リハーサルでも、自宅での曲作りでも、柔軟な入出力を備えた完全なシグナルチェーンを提供します。アンプ不要のギター／ベースリグ一式が、インスピレーションが湧いたその場で使えます。'),
    ('妥協のないアンプ＆キャビネットの置き換え', '重い機材は家に置いていきましょう。お気に入りのアンプやキャビネットの Neural Capture を読み込むことも、自分で作成することもできます。内蔵の IR ローダーで好みのキャビネットに差し替えることも可能。既存のペダルボードに組み込み、PA システムや FRFR キャビネットに直接接続すれば、重い機材を運ぶ手間のない理想的なライブセットアップが完成します。'),
    ('ストンプボックスにも、マルチエフェクターにも', '既存のセットアップに組み込めば、お気に入りのドライブペダルの極めて正確なレプリカを最大 256 個保存できるコンパクトなペダルに。さらに、音作りに使える充実したエフェクトも揃っています。')]))
f = d['sections']['collapsible_content_xx4f6y']
have = {b['settings'].get('question') for b in f['blocks'].values()}
for i, (q, a) in enumerate(NANO_FAQ):
    if q in have: continue
    k = f'faq_{i + 8}'
    f['blocks'][k] = {'type': 'qa', 'settings': {'question': q, 'answer': a}}
    f['block_order'].append(k)
save('product.nano-cortex', head, d)
print('round 7 ok')

# Nano intro: as on neuraldsp.com — heading + first paragraph, the photo, then the Neural Capture paragraphs under it
head, d = load('product.nano-cortex')
sec = d['sections'].get('custom_liquid_hjp4qe')
if sec and '<p>Neural Captureは登場以来' in sec['settings'].get('body', ''):
    b = sec['settings']['body']; i = b.index('<p>Neural Captureは登場以来')
    sec['settings']['body'] = b[:i]
    sec['settings']['body_after'] = ('<p>Neural Captureは登場以来、アンプやキャビネット、ドライブペダルのキャプチャと再現において他に類を見ない精度を実現し、演奏時のリアルさとレスポンスの良さはアーティストやエンジニアから高く評価されてきました。</p>'
                                     '<p>そして今、その革新的なテクノロジーは、いつでもどこでもインスピレーションを形にできる、現場対応型のポータブルユニットに凝縮されています。</p>'
                                     '<p>ポータブルかつプロフェッショナルなトーンの未来へようこそ。</p>')
    sec['settings']['layout'] = 'media-top'
    save('product.nano-cortex', head, d)
print('nano intro ok')

# ---- round 8 (Nov 16): 写真 opens on the front photo; サウンドを聴いて選ぶ goes straight to the plugin list ----
FRONT_FIRST = {'product.quad-cortex': 'qc-photo-1.webp,qc-photo-2.webp,qc-photo-3.webp,qc-photo-4.webp,qc-photo-5.webp',
               'product.quad-cortex-mini': 'mini-photo-2.webp,mini-photo-1.webp,mini-photo-3.webp,mini-photo-4.webp',
               'product.nano-cortex': 'nano-photo-1.webp,nano-photo-2.webp,nano-photo-3.webp,nano-photo-4.webp,nano-photo-5.webp'}
for name, photos in FRONT_FIRST.items():
    head, d = load(name)
    st = d['sections']['main']['settings']
    st['photo_assets'] = photos
    if name == 'product.quad-cortex': st['bundle_help_url'] = '/pages/quad-cortex-and-plugin-bundle#plugins'
    if name == 'product.quad-cortex-mini': st['bundle_help_url'] = '/pages/quad-cortex-mini-plugin#plugins'
    save(name, head, d)
print('round 8 ok')

# ---- round 9: long text runs across the page instead of a narrow column beside a small image ----
head, d = load('product.quad-cortex-mini')
k = d['sections'].get('rich_text_dzy9mb')
if k and '<p>classic' in k['settings'].get('body', ''):
    b = k['settings']['body']; k['settings']['body'] = b[:b.index('<p>classic')]
    k['settings']['layout'] = 'center'; k['settings']['image_url'] = ''
    insert_after(d, 'rich_text_dzy9mb', 'toolkit_stats', {'type': 'nd-stats', 'settings': {'heading': '', 'link_label': '全デバイスリスト', 'link_url': 'https://neuraldsp.com/device-list'},
        'blocks': {'s0': {'type': 'stat', 'settings': {'value': '90+', 'label': 'classic / modern / contemporary を網羅するアンプ・モデル'}},
                   's1': {'type': 'stat', 'settings': {'value': '100+', 'label': '完全なシグナルチェーンを組めるエフェクト＆ユーティリティ'}},
                   's2': {'type': 'stat', 'settings': {'value': '1000+', 'label': '柔軟なマイク配置に対応するキャビネット IR'}}},
        'block_order': ['s0', 's1', 's2']})
k = d['sections'].get('rich_text_krypv3')
if k and '<h2>' in k['settings'].get('body', ''):
    b = k['settings']['body']; k['settings']['body'] = b[:b.index('<h2>')]
    k['settings']['layout'] = 'media-top'
    insert_after(d, 'rich_text_krypv3', 'first_look', cols('', '', [(t, x) for t, x in MINI_HL], 4))
io = d['sections']['custom_liquid_tpwyqn']  # the four highlights now sit under 小さなボディ。大きなサウンド。 — not repeated in 入力と出力
for b in [b for b in io['block_order'] if b.startswith('hl_')]:
    io['blocks'].pop(b, None)
io['block_order'] = [b for b in io['block_order'] if not b.startswith('hl_')]
save('product.quad-cortex-mini', head, d)
print('round 9 ok')

# ---- round 10: QC rear panel = transparent photo + numbered markers (works on dark and white) ----
QC_IO_PINS = {'1': (9.2, 56), '2': (25.7, 33), '3': (37.8, 33), '4': (51.7, 59), '5': (43.9, 71), '6': (69.1, 65), '7': (82.6, 33), '8': (89.4, 74), '10': (43.9, 33)}
head, d = load('product.quad-cortex')
io = d['sections']['custom_liquid_tpwyqn']
io['settings'].update(image_url='', image_asset='qc-rear.webp', media_max=1100, show_numbers=True)
pins(io, QC_IO_PINS)
save('product.quad-cortex', head, d)
print('round 10 ok')

# ---- round 11: Black Friday hero item — follows Theme settings → Colours → campaign (switch + dates) ----
head, d = load('index')
q = d['sections']['qc3d']
if 'bf' not in q['blocks']:
    q['blocks']['bf'] = {'type': 'campaign', 'settings': {'enabled': True, 'follow_site': True, 'dock_label': 'BLACK FRIDAY', 'dock_sub': '期間限定',
        'model': 'qc', 'eyebrow': 'Neural DSP ／ 期間限定キャンペーン', 'title': 'BLACK\nFRIDAY', 'lead': '',
        'button_label': 'キャンペーン対象を見る', 'button_url': '/collections/all'}}
    q['block_order'].insert(0, 'bf')
save('index', head, d)
print('round 11 ok')

# ---- round 12: mini rear panel gets numbered markers too, so hovering a description lights its jack ----
MINI_IO_PINS = {'1': (2.2, 52), '2': (10.2, 70.7), '3': (18.7, 70.7), '4': (27.3, 70.7), '5': (37.0, 58.5), '6': (58.8, 41), '7': (75.9, 41),
                '8': (84.4, 41), '9': (91.7, 41), '10': (58.8, 70.7), '11': (75.9, 70.7), '12': (91.7, 70.7)}
head, d = load('product.quad-cortex-mini')
io = d['sections']['custom_liquid_tpwyqn']
io['settings']['show_numbers'] = True
pins(io, MINI_IO_PINS)
save('product.quad-cortex-mini', head, d)
print('round 12 ok')

# ---- round 13: homepage follows neuraldsp.com — Latest news at the bottom; the two-question chooser is not on the global homepage (hidden, switch back on in the editor) ----
head, d = load('index')
if 'news' in d['sections']: d['sections']['news']['disabled'] = False
if 'compare' in d['sections']: d['sections']['compare']['disabled'] = True
save('index', head, d)
print('round 13 ok')

# ---- round 14 (Pastel #77, Alan): 写真 = one front photo only, no film button on hardware pages ----
FRONT_ONLY = {'product.quad-cortex': 'qc-photo-1.webp', 'product.quad-cortex-mini': 'mini-photo-2.webp', 'product.nano-cortex': 'nano-photo-1.webp'}
for name, photo in FRONT_ONLY.items():
    head, d = load(name)
    st = d['sections']['main']['settings']
    st['photo_assets'] = photo
    st['film_url'] = ''; st['film_mp4'] = ''
    save(name, head, d)
print('round 14 ok')

# ---- round 15: match the global pages — QC page has no QC-vs-mini table; no newsletter popup button on QC / mini (hidden, switch back on in the editor) ----
for name, keys in (('product.quad-cortex', ('versus', 'product_newsletter_popup_qjp3np')), ('product.quad-cortex-mini', ('product_newsletter_popup_qjp3np',))):
    head, d = load(name)
    for k in keys:
        if k in d['sections']: d['sections'][k]['disabled'] = True
    save(name, head, d)
print('round 15 ok')

# ---- round 16: the 写真 / no-film rule applies to EVERY product page with the viewer (bundles included), not just the three hardware pages ----
for f in sorted(T.glob('product*.json')):
    name = f.stem
    head, d = load(name)
    changed = False
    for sec in d['sections'].values():
        if sec.get('type') != 'main-product': continue
        st = sec.setdefault('settings', {})
        if st.get('film_url') or st.get('film_mp4'):
            st['film_url'] = ''; st['film_mp4'] = ''; changed = True
        if st.get('media_mode') == '3d' or 'plugin' in name or name.startswith('product.quadcortex') or name.startswith('product.archetype') or name.startswith('product.quad-cortex-mini-'):
            front = 'mini-photo-2.webp' if ('mini' in name) else ('nano-photo-1.webp' if 'nano' in name else 'qc-photo-1.webp')
            if st.get('photo_assets', '') != front:
                st['photo_assets'] = front; changed = True
    if changed: save(name, head, d)
print('round 16 ok')

# ---- round 17 (Pastel #64 "use official page as ref"): every section mapped to the band and layout neuraldsp.com uses ----
# value: (band, layout or None, extra settings)
LAYOUT_MAP = {
  'product.quad-cortex': {
    'custom_liquid_6bnyff': ('dark', None, {}), 'coros_update': ('dark', None, {}),
    'rich_text_6pwqvc': ('light', None, {}), 'single_image_lgwrmz': ('light', 'bleed', {}),          # Vulgar Display of Power
    'custom_liquid_bz3bhn': ('card', 'media-top', {}),                                                    # Want to run four amplifier models…
    'single_image_ahaieh': ('dark', 'bleed', {}), 'rich_text_4vbhpb': ('dark', 'stack', {}),           # Neural Capture
    'capture_versions': ('dark', None, {}),
    'image_with_text_gqqlkf': ('light', 'media-left', {}),                                                # We figured out a better way
    'custom_liquid_cypaxf': ('dark', None, {}), 'feature_cards': ('light', None, {}), 'custom_liquid_qbqcpw': ('light', None, {}),
    'custom_liquid_tpwyqn': ('dark', None, {}),
    'plugin_compat': ('card', None, {'card_image_url': ''}),
    'rich_text_dgvea3': ('light', 'stack', {}),                                                            # Cortex Cloud
    'collapsible_content_qcfaq1': ('light', None, {}), 'custom_liquid_ewjyyk': ('light', None, {}),
  },
  'product.quad-cortex-mini': {
    'coros_update': ('dark', None, {}),
    'rich_text_krypv3': ('dark', 'stack', {}), 'first_look': ('dark', None, {}),                         # Looks small. Plays big.
    'rich_text_6pwqvc': ('light', 'stack', {}),                                                            # Arena-level performance
    'rich_text_dzy9mb': ('dark', 'stack', {}), 'toolkit_stats': ('dark', None, {}),                      # A complete creative toolkit
    'single_image_tpda8j': ('dark', 'bleed', {}), 'rich_text_4vbhpb': ('dark', 'stack', {}), 'capture_versions': ('dark', None, {}),
    'rich_text_dgvea3': ('light', 'stack', {}),                                                            # Cortex Cloud
    'custom_liquid_88nkjy': ('dark', 'stack', {}),                                                         # The Grid
    'single_image_gffdxp': ('dark', 'bleed', {}), 'rich_text_gh63bm': ('dark', 'stack', {}), 'mini_controls': ('dark', None, {}),
    'custom_liquid_tpwyqn': ('dark', None, {}),
    'single_image_ahaieh': ('dark', 'bleed', {}), 'rich_text_w4egmi': ('light', 'stack', {}),            # Use cases
    'versus': ('light', None, {}), 'custom_liquid_gqvxw7': ('dark', 'stack', {}),
    'collapsible_content_rqxwrm': ('light', None, {}), 'custom_liquid_ewjyyk': ('light', None, {}),
  },
  'product.nano-cortex': {
    'custom_liquid_hjp4qe': ('dark', None, {}), 'nanos_update': ('card', None, {'badge': ''}),
    'custom_liquid_d6ym6c': ('light', None, {}), 'multicolumn_34lwl7': ('light', None, {}),
    'rich_text_wrphyg': ('dark', 'media-top', {}),                                                         # Neural Capture
    'image_with_text_tkrdtf': ('light', 'media-left', {}), 'custom_liquid_qmu8mb': ('light', None, {}),
    'single_image_z4r3uf': ('dark', 'bleed', {}), 'rich_text_vhphgl': ('dark', 'stack', {}),            # Travel light
    'background_video_wqmbwc': ('dark', 'bleed', {}),                                                       # Play anywhere
    'rich_text_qkpgfd': ('dark', None, {}), 'rich_text_ae8n7g': ('dark', None, {}),
    'rich_text_w8yrhb': ('card', 'stack', {}),                                                              # Cortex Cloud
    'players': ('light', None, {}), 'use_cases': ('dark', None, {}),
    'collapsible_content_xx4f6y': ('light', None, {}), 'custom_liquid_wu4vmx': ('light', None, {}),
  },
}
for name, m in LAYOUT_MAP.items():
    head, d = load(name)
    for k, (band, layout, extra) in m.items():
        sec = d['sections'].get(k)
        if not sec: print('missing', name, k); continue
        st = sec.setdefault('settings', {})
        st['band'] = band
        if layout: st['layout'] = layout
        st.update(extra)
    save(name, head, d)
print('round 17 ok')

# ---- round 18: QC feature cards exactly like neuraldsp.com (video cards → white dialog with tabs). Media served from Neural's own CDN. ----
CT = 'https://videos.ctfassets.net/8puu65w27ud0/'; CI = 'https://images.ctfassets.net/8puu65w27ud0/'
QC_CARDS = [
 {'title': 'キャビネットブロック & EQ', 'card_media': CT + '7IXeF3b8LSB7uh2Yp2aWi9/0bc8c0ec08625a5438082a13c3fd33aa/QC_cabblock-eq_24.mp4',
  'tab1_name': 'キャビネットブロック', 'tab1_media': CT + '1z5U9odsd84k6Ugv8jL6qO/1847c3464d6315945264b7e41ec9001c/Cabsim-1.m4v', 'tab1_title': 'キャビネットブロック',
  'tab1_text': '<p>1,000 種類以上の完璧にキャプチャーされたインパルスレスポンスを収録した、世界でも屈指の IR コレクション。実際のスタジオのように、スピーカーの周りに配置できるバーチャルマイクを備えた唯一の製品です。サードパーティ製 IR も簡単に読み込めます。</p>',
  'tab2_name': 'パワフルなパラメトリック EQ', 'tab2_media': CT + '7umy5uz9KUZr0fbRgZlo8B/d3e940f043793780f7ea27a1c12e6a37/Eq-1.m4v', 'tab2_title': 'パワフルなパラメトリック EQ',
  'tab2_text': '<p>すべてを指先でコントロール。7 インチのマルチタッチディスプレイを最大限に活かした、直感的で楽しく使えるパラメトリック EQ です。</p>'},
 {'title': '比類のない直感性と柔軟性', 'card_media': CT + '2jvB5BKciF0iXv7Gs8U3aM/313e0a05b43a11af1869a6adc6e226b7/QC_unparalleled-intuitiveness_24.mp4',
  'tab1_name': 'ドラッグ＆ドロップ', 'tab1_media': CT + '6A2RrNp6wvgCIurDxzD8hw/048b08e6fac4f94f37970bdc8679c6ba/drag_drop_Render_3_2-drag_And_Drop.m4v', 'tab1_title': 'ドラッグ＆ドロップ',
  'tab1_text': '<p>ブロックをドラッグ＆ドロップするだけで、順番やルーティングを数秒で変更できます。</p>',
  'tab2_name': '入力と出力', 'tab2_media': CT + '4UQS1qkgZAoLJPDNJt0Exl/00456fad6eebea79a19b69d6fb972442/inputs_outputsRender_3_3-io_Settings.m4v', 'tab2_title': '入力と出力',
  'tab2_text': '<p>ワンスワイプで入出力の設定を確認・調整できます。</p>'},
 {'title': 'スイッチングモード', 'card_media': CI + '50k3sK4DG491nj29A0ytwy/29eecb713b5d0b5e43550b1c18d16847/QC_switching-modes.png',
  'intro': '<p>モードの切り替えはとても簡単。機能へのアクセスやスイッチのカスタマイズも自在です。</p>',
  'tab1_name': 'Stomp モード', 'tab1_media': CT + '3d665e8dQZ4tuLDF4TjmMn/071d218fa2659358e7a6f2369d4a5062/Stomp_mode.m4v', 'tab1_title': 'Stomp モード',
  'tab1_text': '<p>アナログのペダルボードのように、リグ内の好きなブロックをフットスイッチに割り当ててオン／オフできます。</p>',
  'tab2_name': 'Scene モード', 'tab2_media': CT + '1g6okMCwrIIn8ClDbrm25n/fa23ab616b774089174bd444dd8b5cc4/Scene_Mode.m4v', 'tab2_title': 'Scene モード',
  'tab2_text': '<p>フットスイッチ 1 つで、リグ内の複数のブロックの設定を瞬時に切り替えられます。</p>',
  'tab3_name': 'Preset モード', 'tab3_media': CT + '6wPExdLEVlIC7fBHX3Srlc/aa73c2a0aadee1d53de3fda33c8b8b46/Preset_Mode.m4v', 'tab3_title': 'Preset モード',
  'tab3_text': '<p>8 つのバーチャルリグに瞬時にアクセスできます。</p>'},
 {'title': 'コンポーネント', 'card_media': CT + '5CbaYNIYCjCidmVOqZc6OP/7b00b0aa95d84a8ffc3fef69cfef5731/QC_components_24.mp4',
  'intro': '<p>美しいアルマイト加工のアルミニウム・ユニボディに、色あせないレーザー刻印のグラフィック。マルチタッチディスプレイは、厚さ 1.8mm の化学強化 Corning® 保護ガラスで守られています。</p>',
  'detail_html': ('<img src="' + CI + '5btw1Q95bBvjXJxulUs0ln/5d4faed3b83eac3382321be23e03607a/QC_components_front_image.png" alt="Quad Cortex 正面" loading="lazy">'
                  '<ul class="nd-pop__rows"><li>マルチタッチセンサー搭載の 7 インチディスプレイ</li><li>進化し続ける、超リアルなバーチャルデバイスのコレクション</li><li>Neural Capture™</li><li>独自開発のステンレス製ストンプ＋ロータリー・アクチュエーター</li></ul>'
                  '<img src="' + CI + '4dq6ChkkbQ1h18pxK07sIa/b4ad9b5b20ee8ab978f7bcb8c6f89349/QC_components_back_image.png" alt="Quad Cortex 内部" loading="lazy">'
                  '<ul class="nd-pop__rows"><li>500MHz で動作する SHARC+ ×4 と ARM コア ×2</li><li>ワイヤレスでのプリセット共有、クラウドバックアップ、OTA ファームウェア更新などに対応する Wi-Fi モジュール</li><li>アルマイト加工アルミニウム・ユニボディ</li><li>Cirrus Logic 製コーデックと超低レイテンシーの USB オーディオ伝送で、高音質オーディオインターフェースとしても使用可能</li></ul>')},
]
head, d = load('product.quad-cortex')
fc = d['sections']['feature_cards']
fc['blocks'] = {f'k{i}': {'type': 'card', 'settings': c} for i, c in enumerate(QC_CARDS)}
fc['block_order'] = list(fc['blocks'])
fc['settings']['band'] = 'light'
save('product.quad-cortex', head, d)
print('round 18 ok')

# ---- round 19: animated campaign banner on the homepage (shows only during the site campaign); demo built from layers ----
head, d = load('index')
if 'campaign_banner' not in d['sections']:
    d['sections']['campaign_banner'] = {'type': 'nd-campaign', 'settings': {'follow_site': True, 'full_width': False,
        'layer_product': 'qc-three-quarter-1600.webp', 'title_text': 'BLACK\nFRIDAY', 'script_text': 'Sale', 'ribbon_text': '11.20 - 12.03',
        'body_text': 'ハードウェア全品対象！豪華特典プレゼント！\nさらに、Pluginセット購入でPluginが無料！',
        'motion': 'calm', 'glow': True, 'parallax': True, 'alt': 'BLACK FRIDAY Sale', 'url': '/collections/all'}}
    d['order'].insert(d['order'].index('qc3d') + 1, 'campaign_banner')
save('index', head, d)
# accessory note: the PSU can still be bought — say one comes in the box
for name in ('product.quad-cortex', 'product.quad-cortex-mini'):
    head, d = load(name)
    d['sections']['main']['settings']['acc_note'] = '本体には電源アダプターが 1 つ付属します。予備や追加用としてもご購入いただけます。'
    save(name, head, d)
print('round 19 ok')

# ---- round 20: the Black Friday hero item IS the animated banner (top of the homepage); separate banner section hidden ----
head, d = load('index')
bf = d['sections']['qc3d']['blocks'].get('bf')
if bf:
    bf['settings'].update(model='none', banner=True, layer_product='qc-three-quarter-1600.webp', title_text='BLACK\nFRIDAY', script_text='Sale',
        ribbon_text='11.20 - 12.03', body_text='ハードウェア全品対象！豪華特典プレゼント！\nさらに、Pluginセット購入でPluginが無料！', motion='calm', glow=True, parallax=True)
if 'campaign_banner' in d['sections']: d['sections']['campaign_banner']['disabled'] = True
save('index', head, d)
print('round 20 ok')

# ---- round 21: campaign banner = one uploaded image + effect layers on top (no per-element animation). Demo = the Black Friday mock flattened to one image. ----
LAYER_KEYS = ('layer_bg', 'layer_product', 'title_text', 'script_text', 'ribbon_text', 'body_text', 'layer_extra', 'motion', 'glow', 'parallax')
head, d = load('index')
bf = d['sections']['qc3d']['blocks'].get('bf')
if bf:
    for k in LAYER_KEYS: bf['settings'].pop(k, None)
    bf['settings'].update(model='none', banner=True, image_asset='campaign-banner-demo.jpg', fx_sheen=True, fx_glow=True, fx_sparks=True, fx_grain=False, fx_push=False)
cb = d['sections'].get('campaign_banner')
if cb:
    for k in LAYER_KEYS: cb['settings'].pop(k, None)
    cb['settings'].update(image_asset='campaign-banner-demo.jpg')
save('index', head, d)
print('round 21 ok')

# ---- round 22 (QA pass): Japanese copy cleanup on every template ----
# no half-width space between digits and Japanese ("1 つ" -> "1つ"), so lines don't break between them;
# "<br/><br/>" paragraph gaps in product copy become real paragraphs (spacing then follows the type scale).
JA = '　-ヿ㐀-鿿＀-￯'
_r1 = re.compile(r'(?<=[0-9]) (?=[' + JA + '])'); _r2 = re.compile(r'(?<=[' + JA + ']) (?=[0-9])')
_br = re.compile(r'(?:<br ?/?>\s*){2,}')
def _clean(v, prod):
    if isinstance(v, str):
        v = _r2.sub('', _r1.sub('', v))
        if prod and '<p>' in v: v = _br.sub('</p><p>', v)
        return v
    if isinstance(v, list): return [_clean(x, prod) for x in v]
    if isinstance(v, dict): return {k: _clean(x, prod) for k, x in v.items()}
    return v
for path in sorted(T.glob('*.json')):
    name = path.stem
    head, d = load(name)
    d2 = _clean(d, name.startswith('product.') or name == 'index')
    if d2 != d: save(name, head, d2)
print('round 22 ok')

# ---- round 23: the real Black Friday key visual (KV-5-5.png from the team), used exactly as supplied ----
head, d = load('index')
for blk in (d['sections']['qc3d']['blocks'].get('bf'), d['sections'].get('campaign_banner')):
    if blk: blk['settings']['image_asset'] = 'campaign-banner-bf.webp'; blk['settings'].setdefault('alt', 'BLACK FRIDAY Sale 11.20 - 12.03')
save('index', head, d)
print('round 23 ok')

# ---- round 26: seasonal campaigns = the client's own graphic banner + background/button colours only (demo banners removed) ----
head, d = load('index')
bf = d['sections']['qc3d']['blocks'].get('bf')
if bf:
    for k in ('mobile_image_asset', 'banner_bleed'): bf['settings'].pop(k, None)
    bf['settings'].update(dock_label='BLACK FRIDAY', dock_sub='期間限定', eyebrow='Neural DSP ／ 期間限定キャンペーン', title='BLACK\nFRIDAY',
        button_label='キャンペーン対象を見る', button_url='/collections/all', image_asset='campaign-banner-bf.webp',
        fx_sheen=True, fx_glow=True, fx_sparks=True, fx_grain=False, fx_push=False, alt='BLACK FRIDAY Sale 11.20 - 12.03')
save('index', head, d)
print('round 26 ok')

# ---- round 27: 14-day trial downloads = Neural's own download pages (neuraldsp.com/downloads → right-click Windows/macOS → Copy link address) ----
import urllib.parse as _up
TRIAL_VER = {'archetype-plini': '1.0.2', 'archetype-gojira': '1.0.2', 'archetype-cory-wong': '1.0.1', 'archetype-john-mayer': '1.1.0',
    'archetype-misha-mansoor': '1.1.0', 'archetype-tim-henson': '1.1.0', 'archetype-rabea': '1.1.0', 'archetype-petrucci': '1.0.0',
    'archetype-nolly': '1.0.2', 'soldano-slo-100': '1.0.0', 'fortin-nameless-suite': '1.0.1', 'parallax': '1.0.0'}
def _trial(slug, ver, plat):
    return 'https://neuraldsp.com/download-confirmation/' + slug + '?' + _up.urlencode({'version': ver + ' (X)', 'platform': plat}, quote_via=_up.quote)
for tpl in ('index', 'page.quadcortex-plugin-bundle', 'page.quadcortex-mini-plugin-bundle'):
    head, d = load(tpl)
    n = 0
    for sec in d['sections'].values():
        if sec.get('type') != 'nd-plugin-discovery': continue
        for b in sec.get('blocks', {}).values():
            st = b.setdefault('settings', {})
            slug = (st.get('plugin_url') or '').rstrip('/').split('/')[-1]
            if slug in TRIAL_VER:
                v = TRIAL_VER[slug]
                st['win_url'] = _trial(slug, v, 'pc'); st['mac_url'] = _trial(slug, v, 'macOS'); st['version'] = 'バージョン ' + v + ' (X)'; n += 1
    save(tpl, head, d)
    print('round 27', tpl, n)
p = THEME / 'snippets/nd-trial-panel.liquid'
t = p.read_text()
old = '<a class="btn btn--primary btn--nochev" href="{{ url }}" download>{{ label }}</a>'
if old in t and "url contains '://'" not in t:  # once only (it used to wrap again on every run)
    t = t.replace(old, '{%- if url contains \'://\' -%}<a class="btn btn--primary btn--nochev" href="{{ url }}" target="_blank" rel="noopener">{{ label }}</a>{%- else -%}<a class="btn btn--primary btn--nochev" href="{{ url }}" download>{{ label }}</a>{%- endif -%}')
    p.write_text(t)
p = THEME / 'sections/nd-plugin-discovery.liquid'
t = p.read_text()
t = t.replace('"label": "Windows installer (file in Content → Files)"', '"label": "Windows download link"').replace('"label": "macOS installer (file in Content → Files)"', '"label": "macOS download link"')
t = re.sub(r'("id": "mac_url", "label": "macOS download link", "info": ")[^"]*"', r'\1Open neuraldsp.com/downloads, right-click Windows / macOS under the plugin → Copy link address, and paste it here. Blank = 準備中."', t)
p.write_text(t)
print('round 27 ok')

# ---- round 28: Gig Case = Neural's retail photography (4 clean transparent shots; old low-quality cutouts retired) ----
head, d = load('product.gig-case')
d['sections']['main']['settings']['photo_assets'] = 'gigcase-hq-front.webp,gigcase-hq-front45.webp,gigcase-hq-strap.webp,gigcase-hq-open-full.webp'
for sec in d['sections'].values():
    st = sec.get('settings', {})
    if st.get('asset_image') == 'gigcase-hero.webp': st['asset_image'] = 'gigcase-hq-front45.webp'
save('product.gig-case', head, d)
p = THEME / 'snippets/nd-product-thumb.liquid'
p.write_text(p.read_text().replace("assign cut = 'gigcase-hero.webp'", "assign cut = 'gigcase-hq-front45.webp'"))
for old in ('gigcase-hero.webp', 'gigcase-photo-1.webp', 'gigcase-photo-4.webp', 'gigcase-photo-6.webp', 'gigcase-photo-10.webp', 'gigcase-photo-11.webp'):
    (THEME / 'assets' / old).unlink(missing_ok=True)
print('round 28 ok')

# ---- round 29: feature sections can use a theme-asset photo (transparent); Gig Case white-background photos replaced ----
p = THEME / 'sections/nd-feature.liquid'
t = p.read_text()
if 'image_asset' not in t:
    t = t.replace("  assign s = section.settings\n  assign has_media = false\n  if s.image != blank or s.image_url != blank",
        "  assign s = section.settings\n  assign img_url = s.image_url\n  if s.image_asset != blank\n    assign img_url = s.image_asset | asset_url\n  endif\n  assign has_media = false\n  if s.image != blank or img_url != blank", 1)
    t = t.replace("url: s.image_url, alt: s.image_alt", "url: img_url, alt: s.image_alt")
    t = t.replace('      "id": "image_url",', '      "id": "image_asset",\n      "label": "Photo from theme assets (optional)",\n      "info": "File name of a transparent photo shipped with the theme, e.g. gigcase-hq-strap.webp. Used instead of the image URL."\n    },\n    {\n      "type": "text",\n      "id": "image_url",', 1)
    p.write_text(t)
head, d = load('product.gig-case')
for k, asset in (('rich_text_phjttt', 'gigcase-hq-open-full.webp'), ('rich_text_pmd6aq', 'gigcase-hq-sleeve.webp'), ('rich_text_7xeexj', 'gigcase-hq-open-empty.webp'), ('rich_text_y6jmfx', 'gigcase-hq-strap.webp'), ('rich_text_qhvrkw', 'gigcase-hq-back.webp'), ('rich_text_tnjdpm', 'gigcase-hq-front45.webp')):
    if k in d['sections']:
        st = d['sections'][k]['settings']; st['image_asset'] = asset; st.pop('mobile_image_url', None)
save('product.gig-case', head, d)
print('round 29 ok')

# ---- round 30: product-name proofread (all templates/sections): "Quad Cortex mini" lowercase mini; official Plugin names ----
NAME_FIX = [
    (r'Archetype\s*[:：]?\s*(Fortin Nameless Suite X)', r'\1'), (r'Archetype\s*[:：]?\s*(Soldano SLO-100 X)', r'\1'),
    (r'Archetype\s*[:：]?\s*(Parallax X)', r'\1'), (r'Archetype\s*[：]\s*', 'Archetype: '),
    (r'Archetype (Plini|Gojira|Cory Wong|John Mayer|Misha Mansoor|Tim Henson|Rabea|Petrucci|Nolly) X', r'Archetype: \1 X'),
    (r'Quad Cortex Mini(?![A-Za-z])', 'Quad Cortex mini'), (r'QUAD CORTEX MINI', 'Quad Cortex mini'), (r'(<th>)QUAD CORTEX(</th>)', r'\1Quad Cortex\2'),
]
n30 = 0
for f in list((THEME / 'templates').glob('*.json')) + list((THEME / 'sections').glob('*.liquid')) + list((THEME / 'sections').glob('*.json')) + list((THEME / 'snippets').glob('*.liquid')):
    t = f.read_text(); o = t
    for a, b in NAME_FIX: t = re.sub(a, b, t)
    if t != o: f.write_text(t); n30 += 1
print('round 30 ok', n30, 'files')

# ---- round 31: homepage 3D scroll keeps turning one way (last chapter used to swing back = "reversed" animation) ----
p = THEME / 'assets/nd-3d.js'
t = p.read_text()
for a, b in (("{ pos: [4.5, 3.9, 6.1], tgt: [0, 0.2, 0], ox: 0.19 },", "{ pos: [-5.0, 3.9, 6.1], tgt: [0, 0.2, 0], ox: 0.19 }, // last step continues the same turn (front-left again) instead of swinging back"),
             ("{ pos: [5.1, 3.9, 6.3], tgt: [0, 0.42, 0], ox: 0.2 },", "{ pos: [-5.1, 3.9, 6.3], tgt: [0, 0.42, 0], ox: 0.2 },"),
             ("{ pos: [4.4, 4.2, 5.6], tgt: [0, 0.45, 0], ox: 0.19 },", "{ pos: [-4.6, 4.2, 5.6], tgt: [0, 0.45, 0], ox: 0.19 },")):
    t = t.replace(a, b)
p.write_text(t)
print('round 31 ok')

# ---- round 32: plugin picker on hardware pages — one field per chosen plugin, no duplicates, thumbnail A/B switch ----
p = THEME / 'config/settings_schema.json'
sch = json.loads(p.read_text())
if not any(g.get('name') == 'Plugin picker' for g in sch):
    sch.append({'name': 'Plugin picker', 'settings': [
        {'type': 'paragraph', 'content': 'How customers add plugins on the Quad Cortex / Quad Cortex mini pages. Switch these to compare layouts (A/B).'},
        {'type': 'select', 'id': 'plug_picker_style', 'label': 'Layout', 'default': 'fields', 'options': [
            {'value': 'fields', 'label': 'One field per plugin (＋ プラグインを追加)'}, {'value': 'dropdown', 'label': 'One dropdown with checkboxes'}]},
        {'type': 'select', 'id': 'plug_picker_thumb', 'label': 'Plugin images in the list', 'default': 'plugin', 'options': [
            {'value': 'plugin', 'label': 'Plugin only (hide the repeated hardware)'}, {'value': 'both', 'label': 'Full image (hardware + plugin)'}, {'value': 'none', 'label': 'No images'}]},
    ]})
    p.write_text(json.dumps(sch, ensure_ascii=False, indent=2))
p = THEME / 'sections/main-product.liquid'
t = p.read_text()
old = '<details class="plug-drop" data-plug-drop>\n          <summary class="plug-drop__btn"><span data-plug-summary>{{ s.plug_pick }}</span><i aria-hidden="true"></i></summary>'
if old in t:
    t = t.replace(old, '{%- assign pick_style = settings.plug_picker_style | default: \'fields\' -%}\n'
        '        <div class="plug-fields" data-plug-fields data-remove-label="削除" hidden></div>\n'
        '        <details class="plug-drop plug-drop--{{ pick_style }} plug-thumb--{{ settings.plug_picker_thumb | default: \'plugin\' }}" data-plug-drop data-style="{{ pick_style }}" data-add-label="＋ プラグインを追加" data-picked-label="選択済み">\n'
        '          <summary class="plug-drop__btn"><span data-plug-summary>{{ s.plug_pick }}</span><i aria-hidden="true"></i></summary>')
    t = t.replace('<span class="plug__price yen">+{{ addon_price | money_without_trailing_zeros }}</span>\n            </label>',
                  '<span class="plug__price yen">+{{ addon_price | money_without_trailing_zeros }}</span>\n              <span class="plug__picked" aria-hidden="true">選択済み</span>\n            </label>')
    p.write_text(t)
p = THEME / 'assets/nd-product.js'
t = p.read_text()
if 'data-plug-fields' not in t:
    t = t.replace("  /* accessories */", '''  /* "fields" layout: each chosen plugin gets its own row (with ×), the dropdown below adds the next one.
     A plugin that is already chosen shows 「選択済み」 in the list and can't be picked twice. */
  const drop = $('[data-plug-drop]', root), fields = $('[data-plug-fields]', root);
  const fieldsMode = drop?.dataset.style === 'fields' && fields;
  if (fieldsMode) {
    plugs.forEach((cb) => cb.closest('.plug').addEventListener('click', (e) => { if (cb.checked) { e.preventDefault(); } }, true));
    plugs.forEach((cb) => cb.addEventListener('change', () => { if (cb.checked) drop.open = false; }));
    fields.addEventListener('click', (e) => {
      const x = e.target.closest('[data-unpick]'); if (!x) return;
      const cb = plugs.find((o) => o.value === x.dataset.unpick); if (cb) { cb.checked = false; cb.dispatchEvent(new Event('change')); }
    });
  }
  const drawFields = () => {
    if (!fieldsMode) return;
    const p = state.plugs;
    fields.hidden = !p.length;
    fields.innerHTML = p.map((cb, i) => {
      const img = cb.closest('.plug').querySelector('img');
      return `<div class="plug-field"><span class="plug-field__n">${i + 1}</span>${img ? `<img src="${img.currentSrc || img.src}" alt="" width="60" height="38">` : ''}<span class="plug-field__name">${cb.dataset.short}</span><span class="plug-field__price yen">+${money(+cb.dataset.price)}</span><button type="button" class="plug-field__x" data-unpick="${cb.value}" aria-label="${fields.dataset.removeLabel} ${cb.dataset.short}">×</button></div>`;
    }).join('');
    plugs.forEach((cb) => cb.closest('.plug').classList.toggle('is-picked', cb.checked));
    const sum = $('[data-plug-summary]', root);
    if (sum) { sum.dataset.pick ??= sum.textContent; sum.textContent = p.length ? drop.dataset.addLabel : sum.dataset.pick; }
    drop.hidden = !multi && p.length > 0; // one plugin per order without add-ons: no second field
  };

  /* accessories */''', 1)
    pass  # render() hook edited in place (see nd-product.js)
    p.write_text(t)
css = '''
/* plugin picker: one field per chosen plugin + thumbnail switch (Theme settings → Plugin picker) */
.plug-fields { display: grid; gap: 8px; margin-bottom: 10px; }
.plug-field { display: grid; grid-template-columns: 22px auto 1fr auto 32px; align-items: center; gap: 12px; padding: 10px 10px 10px 14px; border: 1px solid var(--line-2); border-radius: 12px; background: rgba(var(--ink-rgb), .04); }
.plug-field__n { font-size: var(--fs-xs); color: var(--text-3); font-variant-numeric: tabular-nums; }
.plug-field img { width: 60px; height: 38px; object-fit: contain; border-radius: 4px; }
.plug-field__name { font-size: var(--fs-s); font-weight: 600; color: var(--text-hi); min-width: 0; }
.plug-field__price { font-size: var(--fs-s); color: var(--text-2); }
.plug-field__x { width: 32px; height: 32px; border-radius: 8px; border: 0; background: none; color: var(--text-2); font-size: 20px; line-height: 1; cursor: pointer; }
.plug-field__x:hover { color: var(--text-hi); background: rgba(var(--ink-rgb), .08); }
.plug-field__x:active { transform: scale(.94); }
.plug__picked { display: none; }
.plug-drop--fields .plug.is-picked { cursor: default; opacity: .5; }
.plug-drop--fields .plug.is-picked .plug__picked { display: block; grid-column: 3 / 5; grid-row: 1; justify-self: end; font-size: var(--fs-xs); color: var(--text-2); }
.plug-drop--fields .plug.is-picked :is(.plug__price, input) { visibility: hidden; }
.plug-drop--fields .plug-drop__btn { color: var(--text); }
.plug-thumb--plugin .plug img { width: 40px !important; height: 40px !important; object-fit: cover !important; object-position: 100% 50% !important; }
.plug-fields:has(~ .plug-thumb--plugin) .plug-field img { width: 40px; height: 40px; object-fit: cover; object-position: 100% 50%; }
.plug-drop.plug-thumb--plugin .plug { grid-template-columns: 40px 1fr auto 20px !important; }
.plug-thumb--none .plug img, .plug-fields:has(~ .plug-thumb--none) .plug-field img { display: none; }
.plug-drop.plug-thumb--none .plug { grid-template-columns: 1fr auto 20px !important; }
.plug-drop.plug-thumb--none .plug :is(.plug__name) { grid-column: 1; } .plug-drop.plug-thumb--none .plug .plug__price { grid-column: 2; } .plug-drop.plug-thumb--none .plug input { grid-column: 3; }
.plug-fields:has(~ .plug-thumb--none) .plug-field { grid-template-columns: 22px 1fr auto 32px; }
@media (max-width: 600px) { .plug-field { grid-template-columns: 18px auto 1fr auto 32px; gap: 10px; padding-left: 12px; } }
'''
p = THEME / 'assets/nd-product.css'
t = p.read_text()
if 'plug-field {' not in t: p.write_text(t + css)
print('round 32 ok')

# ---- round 33: Plugin page = bundle-only, compatibility tags, simple title; category switch for A/B (style vs Archetype / Non-Archetype / Bass) ----
p = THEME / 'sections/nd-plugin-discovery.liquid'
t = p.read_text()
if 'category_mode' not in t:  # (was 'plug-tags', which round 44 removes — that made this round repeat)
    t = t.replace('<h2 id="PluginsTitle-{{ section.id }}">{{ s.heading }}</h2>', '{%- if s.heading != blank -%}<h2 id="PluginsTitle-{{ section.id }}">{{ s.heading }}</h2>{%- endif -%}')
    t = t.replace('<p class="compat">{{ s.compat_label }}：Quad Cortex ／ Quad Cortex mini <span>（Nano Cortex {{ s.not_supported }}）</span></p>',
        '<ul class="plug-tags" aria-label="{{ s.compat_label | escape }}"><li>Quad Cortex ／ Quad Cortex mini {{ s.compat_word | default: \'対応\' }}</li>{%- if s.bundle_only_label != blank -%}<li class="is-bundle">{{ s.bundle_only_label }}</li>{%- endif -%}</ul>\n'
        '            <p class="compat-note">Nano Cortex {{ s.not_supported }}{%- if s.bundle_only_note != blank -%}・{{ s.bundle_only_note }}{%- endif -%}</p>')
    # category mode (A/B): genre tabs or Archetype / Non-Archetype / Bass; ?cat=type|genre overrides for testing
    t = t.replace('''        "tones": [''', '''        "mode": {{ s.category_mode | default: 'genre' | json }},
        "types": [
          { "id": "all", "label": {{ s.tone_all | json }} },
          { "id": "archetype", "label": {{ s.type_archetype | default: 'Archetype' | json }} },
          { "id": "nonarchetype", "label": {{ s.type_other | default: 'Non-Archetype' | json }} },
          { "id": "bass", "label": {{ s.tone_bass | json }} }
        ],
        "tones": [''', 1)
    t = t.replace('<article class="plugin-row reveal" data-tones="{{ b.tones | replace: \',\', \' \' }}"',
        '{%- liquid\n          assign ptype = \'nonarchetype\'\n          assign pname = b.name | default: bp.title\n          if pname contains \'Archetype\'\n            assign ptype = \'archetype\'\n          elsif b.tones contains \'bass\'\n            assign ptype = \'bass\'\n          endif\n        -%}\n        <article class="plugin-row reveal" data-tones="{{ b.tones | replace: \',\', \' \' }}" data-types="{{ ptype }}"')
    t = t.replace('<a class="mini-card" href="{{ p.url }}" data-tones="{{ p_tones }}">',
        '{%- if p.title contains \'Archetype\' -%}{%- assign mtype = \'archetype\' -%}{%- elsif p_tones contains \'bass\' or p.title contains \'Parallax\' or p.title contains \'Darkglass\' -%}{%- assign mtype = \'bass\' -%}{%- else -%}{%- assign mtype = \'nonarchetype\' -%}{%- endif -%}\n              <a class="mini-card" href="{{ p.url }}" data-tones="{{ p_tones }}" data-types="{{ mtype }}">')
    t = t.replace('    { "type": "text", "id": "rail_label", "label": "Filter label", "default": "サウンドの傾向で探す" },',
        '    { "type": "select", "id": "category_mode", "label": "Plugin categories (A/B)", "default": "genre", "options": [{ "value": "genre", "label": "Music style (Progressive / ACG / …)" }, { "value": "type", "label": "Archetype / Non-Archetype / Bass" }], "info": "Each plugin keeps its own style line either way. Add ?cat=type or ?cat=genre to the page URL to preview the other one." },\n'
        '    { "type": "text", "id": "rail_label", "label": "Filter label", "default": "サウンドの傾向で探す" },\n'
        '    { "type": "text", "id": "rail_label_type", "label": "Filter label (Archetype mode)", "default": "タイプで探す" },\n'
        '    { "type": "text", "id": "type_archetype", "label": "Type: Archetype", "default": "Archetype" },\n'
        '    { "type": "text", "id": "type_other", "label": "Type: Non-Archetype", "default": "Archetype 以外" },')
    t = t.replace('<p class="tone__label">{{ s.rail_label }}</p>', '<p class="tone__label" data-label-genre="{{ s.rail_label | escape }}" data-label-type="{{ s.rail_label_type | default: \'タイプで探す\' | escape }}">{{ s.rail_label }}</p>')
    t = t.replace('    { "type": "text", "id": "not_supported", "label": "Not supported", "default": "非対応" },',
        '    { "type": "text", "id": "not_supported", "label": "Not supported", "default": "非対応" },\n'
        '    { "type": "text", "id": "compat_word", "label": "Compatible tag word", "default": "対応" },\n'
        '    { "type": "text", "id": "bundle_only_label", "label": "Bundle-only tag", "default": "セット販売のみ" },\n'
        '    { "type": "text", "id": "bundle_only_note", "label": "Bundle-only note", "default": "プラグイン単品ではご購入いただけません" },')
    t = t.replace('"label": "Plugin page button", "default": "詳しく見る"', '"label": "Plugin page button", "default": "セットを見る"')
    p.write_text(t)
p = THEME / 'assets/plugin-discovery.js'
t = p.read_text()
if 'cfg.mode' not in t:
    t = t.replace("  const rows = [...root.querySelectorAll('.plugin-row')];", """  // A/B: categories by music style (default) or Archetype / Non-Archetype / Bass; ?cat=type|genre overrides the theme setting
  const qcat = new URLSearchParams(location.search).get('cat');
  const byType = (qcat || cfg.mode) === 'type';
  if (byType) cfg.tones = cfg.types;
  const key = byType ? 'types' : 'tones';
  const lbl = root.querySelector('.tone__label'); if (lbl && byType) lbl.textContent = lbl.dataset.labelType;
  const rows = [...root.querySelectorAll('.plugin-row')];""", 1)
    t = t.replace("const test = (el) => id === 'all' || (el.dataset.tones || '').split(/[\\s,]+/).includes(id);", "const test = (el) => id === 'all' || (el.dataset[key] || '').split(/[\\s,]+/).includes(id);")
    p.write_text(t)
for tpl in ('page.quadcortex-plugin-bundle', 'page.quadcortex-mini-plugin-bundle'):
    head, d = load(tpl)
    m = d['sections'].get('main', {}).get('settings', {})
    hw = 'Quad Cortex mini' if 'mini' in tpl else 'Quad Cortex'
    m['title_override'] = 'Plugin'
    m['subtitle'] = f'プラグインは {hw} とのセット販売のみです。プラグイン単品ではご購入いただけません。'
    for sec in d['sections'].values():
        if sec.get('type') == 'nd-plugin-discovery':
            sec['settings']['eyebrow'] = ''; sec['settings']['heading'] = ''
    save(tpl, head, d)
css = '''
/* plugin rows: compatibility + bundle-only tags (lined boxes, no fill — never coloured) */
.plug-tags { display: flex; flex-wrap: wrap; gap: 6px; list-style: none; margin: 2px 0 0; padding: 0; }
.plug-tags li { display: inline-flex; align-items: center; padding: 4px 10px; border-radius: 6px; background: none; border: 1px solid rgba(var(--ink-rgb), .32); color: var(--text-hi); font-size: var(--fs-xs); font-weight: 500; letter-spacing: .02em; line-height: 1.3; } /* same outline as the 14日間無料体験 button */
html[data-scheme="light"] .plug-tags li { color: var(--text); border-color: rgba(17, 18, 20, .3); }
.plug-tags svg { width: 12px; height: 12px; flex: none; }
.plugin-copy .compat-note { font-size: var(--fs-xs); color: var(--text-3); margin-top: -6px; }
'''
p = THEME / 'assets/nd-home.css'
t = p.read_text()
if '.plug-tags' not in t: p.write_text(t + css)
print('round 33 ok')

# ---- round 34: Japanese user manuals as theme pages (text + images from tools/build_manuals.py), linked from footer, product spec buttons, shopping guide ----
MAN = [('quad-cortex', 'Quad Cortex', 'CorOS 4.1.1 対応', 'qc-photo-1.webp', 100),
       ('quad-cortex-mini', 'Quad Cortex mini', 'CorOS 4.1.1 対応', 'mini-photo-2.webp', 79),
       ('nano-cortex', 'Nano Cortex', 'NanOS 2.3.0 対応', 'nano-photo-1.webp', 50)]
for key, name, ver, photo, sc in MAN:
    (T / f'page.{key}-manual.json').write_text(
        f'/*\n * {name} user manual: create a page with handle {key}-manual and assign this template.\n'
        ' * The manual itself lives in snippets/nd-manual-' + key + '.liquid (generated by tools/build_manuals.py from the client\'s Japanese manual).\n */\n'
        + json.dumps({'sections': {'manual': {'type': 'nd-manual', 'settings': {
            'manual': key, 'eyebrow': 'ユーザー・マニュアル', 'title': f'{name} ユーザー・マニュアル', 'version': ver,
            'product_label': '製品ページ', 'product_url': f'/products/{key}',
            'official_label': '英語版マニュアル（公式）', 'official_url': f'https://neuraldsp.com/manual/{key}',
            'note': '<p>本マニュアルは Neural DSP 公式オンライン・マニュアルの日本語版です。画面の英語表記は実機に合わせています。最新の情報は英語版マニュアルもあわせてご確認ください。</p>'}}},
            'order': ['manual']}, ensure_ascii=False, indent=2))
(T / 'page.user-manuals.json').write_text(
    '/*\n * User manuals index: create a page with handle user-manuals and assign this template.\n */\n'
    + json.dumps({'sections': {'hub': {'type': 'nd-manual-hub', 'settings': {
        'eyebrow': 'サポート', 'heading': 'ユーザー・マニュアル',
        'intro': '<p>各製品の使い方を日本語でご覧いただけます。</p>', 'button_label': 'マニュアルを読む'},
        'blocks': {f'm{i}': {'type': 'manual', 'settings': {'title': n, 'version': v, 'image_asset': ph, 'scale': sc, 'url': f'/pages/{k}-manual'}} for i, (k, n, v, ph, sc) in enumerate(MAN)},
        'block_order': [f'm{i}' for i in range(len(MAN))]}}, 'order': ['hub']}, ensure_ascii=False, indent=2))
# footer: manuals point at the new pages
p = SEC / 'footer-group.json' if 'SEC' in globals() else THEME / 'sections/footer-group.json'
t = p.read_text()
for key, *_ in MAN:
    t = t.replace(f'https://neuraldsp.com/manual/{key}\\n', f'/pages/{key}-manual\\n')
p.write_text(t)
# product pages: a マニュアル button in the spec-card row
for key, *_ in MAN:
    head, d = load(f'product.{key}')
    for sec in d['sections'].values():
        if sec.get('type') != 'nd-specs': continue
        blocks = sec.setdefault('blocks', {}); order = sec.setdefault('block_order', [])
        hit = [k for k, b in blocks.items() if b['settings'].get('label') == 'マニュアル']
        if hit:
            blocks[hit[0]]['settings']['url'] = f'/pages/{key}-manual'
        else:
            blocks['manual'] = {'type': 'card', 'settings': {'label': 'マニュアル', 'url': f'/pages/{key}-manual'}}
            order.append('manual')
    save(f'product.{key}', head, d)
head, d = load('page.shopping-guide')
for sec in d['sections'].values():
    for b in sec.get('blocks', {}).values():
        if b['settings'].get('title') == 'ユーザーマニュアル':
            b['settings']['link_url'] = '/pages/user-manuals'
save('page.shopping-guide', head, d)
css = '''
/* user manual pages (sections/nd-manual, nd-manual-hub) */
.man-hero { padding-block: clamp(40px, 7vw, 88px) clamp(24px, 4vw, 40px); }
.man-hero__title { font-size: clamp(30px, 4vw, 52px); line-height: 1.2; color: var(--text-hi); margin: 6px 0 0; }
.man-hero__ver { color: var(--text-2); font-size: var(--fs-s); margin-top: 10px; }
.man-hero__actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
.man-layout { display: grid; grid-template-columns: 1fr; gap: 24px; padding-bottom: 96px; }
@media (min-width: 990px) { .man-layout { grid-template-columns: 280px minmax(0, 1fr); gap: 56px; } }
.man-toc { position: sticky; top: 8px; z-index: 5; align-self: start; }
@media (min-width: 990px) { .man-toc { top: 24px; max-height: calc(100vh - 48px); overflow: auto; overscroll-behavior: contain; scrollbar-width: thin; } }
.man-toc__box { border: 1px solid var(--line); border-radius: 12px; background: var(--bg-raised); }
@media (min-width: 990px) { .man-toc__box { border: 0; background: none; } .man-toc__head { pointer-events: none; } .man-toc__head::after { display: none; } }
.man-toc__head { list-style: none; cursor: pointer; padding: 14px 16px; font-weight: 700; color: var(--text-hi); display: flex; justify-content: space-between; align-items: center; }
.man-toc__head::-webkit-details-marker { display: none; }
.man-toc__head::after { content: ""; width: 8px; height: 8px; border-right: 2px solid currentColor; border-bottom: 2px solid currentColor; transform: rotate(45deg) translateY(-3px); transition: transform .2s; }
.man-toc__box[open] .man-toc__head::after { transform: rotate(-135deg) translateY(-1px); }
.man-toc__list { list-style: none; margin: 0; padding: 0 8px 12px; max-height: 60vh; overflow: auto; }
@media (min-width: 990px) { .man-toc__list { max-height: none; overflow: visible; padding: 0; } }
.man-toc__list > li > a { display: grid; grid-template-columns: 28px 1fr; gap: 6px; padding: 8px 8px; border-radius: 8px; color: var(--text-2); text-decoration: none; font-size: var(--fs-s); line-height: 1.5; }
.man-toc__list > li > a span { color: var(--text-3, var(--text-2)); font-variant-numeric: tabular-nums; }
.man-toc__list > li > a:hover, .man-toc__list > li > a.is-on { color: var(--text-hi); background: rgba(var(--ink-rgb), .06); }
.man-toc__list > li > a.is-on { font-weight: 700; }
.man-toc__list ol { display: none; list-style: none; margin: 2px 0 8px 42px; padding: 0; }
.man-toc__list > li:has(> a.is-on) ol { display: block; }
.man-toc__list ol a { display: block; padding: 4px 0; color: var(--text-2); font-size: var(--fs-xs); line-height: 1.5; text-decoration: none; }
.man-toc__list ol a:hover { color: var(--text-hi); }
.man-body { min-width: 0; max-width: 820px; color: var(--text-2); font-size: var(--fs-m); line-height: 1.9; overflow-wrap: anywhere; }
.man-body > section + section { margin-top: 72px; padding-top: 48px; border-top: 1px solid var(--line); }
.man-body p { margin: .8em 0 0; }
.man-body strong { color: var(--text-hi); }
.man-body a { color: var(--accent-text, var(--text-hi)); text-underline-offset: 3px; }
.man-ch { display: flex; flex-direction: column; gap: 6px; font-size: clamp(26px, 3vw, 38px); line-height: 1.25; color: var(--text-hi); margin: 0 0 8px; scroll-margin-top: 80px; }
.man-ch__n { font-size: var(--fs-s); font-weight: 700; letter-spacing: .08em; color: var(--text-2); }
.man-body h3 { font-size: var(--fs-xl); line-height: 1.4; color: var(--text-hi); margin: 2.2em 0 0; scroll-margin-top: 80px; }
.man-body h4 { font-size: var(--fs-l); line-height: 1.5; color: var(--text-hi); margin: 1.8em 0 0; scroll-margin-top: 80px; }
.man-fig { margin: 1.2em 0 0; padding: clamp(10px, 2vw, 18px); background: #fff; border-radius: 12px; }
.man-fig img { display: block; width: 100%; max-width: var(--dw, 100%); height: auto; margin: 0 auto; }
.man-body p img { display: inline-block; height: 1.4em; width: auto; vertical-align: -.3em; background: #fff; border-radius: 4px; padding: 1px; }
.man-note { margin: 1.4em 0 0; padding: 16px 18px; border-left: 3px solid var(--text-hi); background: rgba(var(--ink-rgb), .05); border-radius: 0 10px 10px 0; font-size: var(--fs-s); }
.man-note > p:first-child { margin-top: 0; }
.man-table { margin: 1.4em 0 0; overflow-x: auto; border: 1px solid var(--line); border-radius: 10px; }
.man-table table { width: 100%; border-collapse: collapse; font-size: var(--fs-s); line-height: 1.7; }
.man-table th, .man-table td { padding: 10px 12px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--line); min-width: 8em; }
.man-table th { color: var(--text-hi); background: rgba(var(--ink-rgb), .05); font-weight: 700; }
.man-table tr:last-child td { border-bottom: 0; }
.man-table p { margin: 0; } .man-table p + p { margin-top: .4em; }
.man-foot { margin-top: 72px; padding-top: 24px; border-top: 1px solid var(--line); font-size: var(--fs-xs); color: var(--text-2); }
.man-top { display: inline-block; margin-top: 24px; font-size: var(--fs-s); color: var(--text-2); }
.man-hub { padding-bottom: 96px; }
.man-hub__intro { color: var(--text-2); margin-top: 12px; }
.man-hub__grid { list-style: none; margin: 0; padding: 0; display: grid; gap: 16px; grid-template-columns: 1fr; }
@media (min-width: 750px) { .man-hub__grid { grid-template-columns: repeat(3, 1fr); } }
.man-card__link { display: flex; flex-direction: column; align-items: flex-start; gap: 6px; height: 100%; padding: 20px; border: 1px solid var(--line); border-radius: 16px; background: var(--bg-raised); text-decoration: none; color: inherit; }
.man-card__media { width: 100%; aspect-ratio: 4 / 3; display: grid; place-items: center; margin-bottom: 10px; }
.man-card__media img { width: calc(92% * var(--sc, 1)); height: auto; }
.man-card__title { font-size: var(--fs-xl); font-weight: 700; color: var(--text-hi); }
.man-card__ver { font-size: var(--fs-s); color: var(--text-2); }
.man-card__btn { margin-top: auto; }
.man-card__link:hover { border-color: var(--line-strong); }
'''
p = THEME / 'assets/nd-sections.css'
t = p.read_text()
mk = '\n/* user manual pages'
if mk in t: t = t[:t.index(mk)].rstrip() + '\n'
p.write_text(t + css)
print('round 34 ok')

# ---- round 35: seasonal/campaign themes = a light layer over the normal site (strip, slight tint, main buttons, accents) + homepage banner (video/still/GIF) ----
# replaces the old full-recolour "campaign" colour scheme, banner effects and hero-dock campaign items
p = THEME / 'layout/theme.liquid'
t = p.read_text()
if 'nd-season-head' not in t:
    first, rest = t.split('\n', 1)
    if first.startswith('{%- comment -%} Campaign colours'): t = rest
    t = t.replace('data-ctone="{{ campaign_tone }}"', 'data-ctone="dark"')
    a = t.index("  {%- liquid\n    assign today = 'now'"); b = t.index("  {{ 'nd-base.css'")
    t = t[:a] + ("  {%- if settings.color_bar -%}<script>(function(){var h=document.documentElement;try{var s=localStorage.getItem('nd-scheme');if(s==='light'||s==='dark')h.dataset.scheme=s}catch(e){}})()</script>{%- endif -%}\n"
                 "  {%- render 'nd-season-head' -%}\n") + t[b:]
    a = t.index("  {%- if campaign_live and settings.campaign_strip -%}"); b = t.index("  {%- if settings.color_bar -%}\n    <div class=\"nd-colorbar\"")
    t = t[:a] + "  {%- render 'nd-season-strip' -%}\n" + t[b:]
    t = re.sub(r"\n      \{%- if campaign_live -%\}<button type=\"button\" data-scheme-set=\"campaign\".*?\{%- endif -%\}", '', t)
    assert 'campaign_live' not in t, 'campaign_live left in theme.liquid'
    p.write_text(t)
# Theme settings: campaign settings move out of Colours into their own group
p = THEME / 'config/settings_schema.json'
sch = json.loads(p.read_text())
for g in sch:
    if g.get('name') == 'Colours':
        keep, drop = [], False
        for x in g['settings']:
            if x.get('type') == 'header' and ('ampaign' in x.get('content', '') or 'Fine-tuning' in x.get('content', '')): drop = True; continue
            if (x.get('id') or '').startswith('campaign_') or (x.get('type') == 'paragraph' and 'campaign' in x.get('content', '')): continue
            if drop and x.get('type') == 'header': drop = False
            if not drop: keep.append(x)
        g['settings'] = keep
sch = [g for g in sch if g.get('name') != 'Campaign']
camp = {'name': 'Campaign', 'settings': [
    {'type': 'paragraph', 'content': 'A light seasonal layer over the normal site: a strip above the menu, a slight background tint, main buttons and small accents in the season colour, and the homepage campaign banner. Products, photos and layout stay the same. Off by default.'},
    {'type': 'checkbox', 'id': 'campaign_on', 'label': 'Campaign on', 'default': False},
    {'type': 'select', 'id': 'campaign_theme', 'label': 'Theme', 'default': 'hanabi', 'options': [
        {'value': 'hatsuuri', 'label': '初売り (New Year) — gold'}, {'value': 'sakura', 'label': 'Sakura (spring) — dusty pink'},
        {'value': 'hanabi', 'label': 'Hanabi (summer) — amber'}, {'value': 'blackfriday', 'label': 'Black Friday — red'},
        {'value': 'yearend', 'label': '年末 (year-end) — silver'}, {'value': 'custom', 'label': 'Campaign (custom colour)'}]},
    {'type': 'text', 'id': 'campaign_start', 'label': 'Start date', 'info': 'YYYY-MM-DD, Japan time. Empty = starts now.'},
    {'type': 'text', 'id': 'campaign_end', 'label': 'End date', 'info': 'YYYY-MM-DD, Japan time. The theme switches itself off after this day.'},
    {'type': 'paragraph', 'content': 'Check before launch: add ?theme=hanabi (or hatsuuri, sakura, blackfriday, yearend, custom) to any page address — only you see it. ?theme=off ends the preview.'},
    {'type': 'header', 'content': 'Strip above the menu'},
    {'type': 'text', 'id': 'campaign_label', 'label': 'Campaign name', 'info': 'e.g. 夏フェス'},
    {'type': 'text', 'id': 'campaign_strip_text', 'label': 'Strip text', 'info': 'e.g. 8/1 – 8/31'},
    {'type': 'url', 'id': 'campaign_strip_link', 'label': 'Strip link'},
    {'type': 'header', 'content': 'Campaign (custom) theme'},
    {'type': 'color', 'id': 'campaign_accent', 'label': 'Accent colour', 'default': '#7fd1c4', 'info': 'Buttons and small accents for review / creator / launch campaigns. The background stays normal.'}]}
idx = next(i for i, g in enumerate(sch) if g.get('name') == 'Colours') + 1
sch.insert(idx, camp)
p.write_text(json.dumps(sch, ensure_ascii=False, indent=2))
p = THEME / 'config/settings_data.json'
sd = json.loads(p.read_text())
if isinstance(sd.get('current'), dict):
    for k in [k for k in sd['current'] if k.startswith('campaign_')]: del sd['current'][k]
    p.write_text(json.dumps(sd, ensure_ascii=False, indent=2))
# homepage: banner first; old hero-dock campaign items out
head, d = load('index')
q = d['sections']['qc3d']
for b in ('bf', 'campaign'):
    q.get('blocks', {}).pop(b, None)
    if b in q.get('block_order', []): q['block_order'].remove(b)
d['sections']['campaign_banner'] = {'type': 'nd-campaign', 'settings': {'show_text': True, 'eyebrow': '', 'heading': '', 'dates': '', 'button_label': '', 'url': '', 'alt': ''}}
d['order'] = ['campaign_banner'] + [o for o in d['order'] if o != 'campaign_banner']
save('index', head, d)
(THEME / 'snippets/nd-banner.liquid').unlink(missing_ok=True)
css = '''
/* seasonal / campaign theme layer (snippets/nd-season-head) */
.nd-strip { background: rgba(var(--ink-rgb), .04); border-bottom: 1px solid var(--line); }
.nd-strip > a, .nd-strip > div { min-height: 36px; padding: 6px var(--gutter); gap: 4px 14px; font-size: var(--fs-xs); font-weight: 500; color: var(--text-2); }
html[data-season] .nd-strip__name { color: var(--s-text); font-family: inherit; font-stretch: normal; font-variation-settings: normal; font-size: var(--fs-s); font-weight: 700; letter-spacing: .04em; }
html[data-season] .eyebrow { color: var(--s-text); }
html[data-season] .site-header a[aria-current="page"] { box-shadow: inset 0 -1px 0 var(--s-text); }
html[data-season] .site-footer { border-top: 1px solid color-mix(in srgb, var(--s-accent) 40%, transparent); }
.nd-sban { position: relative; overflow: hidden; background: var(--bg-inset); }
.nd-sban__media { position: relative; aspect-ratio: 3 / 1; max-height: 78vh; }
.nd-sban__media > img, .nd-sban__media > video, .nd-sban__guide { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }
.nd-sban__m { display: none !important; }
@media (max-width: 749px) {
  .nd-sban:not(.nd-sban--one) .nd-sban__media, .nd-sban__media:has(.nd-sban__guide) { aspect-ratio: 4 / 5; max-height: none; }
  .nd-sban:not(.nd-sban--one) .nd-sban__d, .nd-sban__guide .nd-sban__d { display: none !important; }
  .nd-sban:not(.nd-sban--one) .nd-sban__m, .nd-sban__guide .nd-sban__m { display: block !important; }
}
.nd-sban__guide { display: flex; align-items: flex-start; justify-content: flex-end; padding: 14px 18px; border: 1px dashed var(--line-strong); box-sizing: border-box; color: var(--text-3, var(--text-2)); font-size: var(--fs-xs); background: rgba(var(--ink-rgb), .03); }
.nd-sban__text { position: absolute; inset: 0; display: flex; align-items: center; pointer-events: none; }
.nd-sban.has-text .nd-sban__media::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(var(--bg-rgb), .72), rgba(var(--bg-rgb), 0) 62%); pointer-events: none; }
.nd-sban__text .container { width: 100%; }
.nd-sban__copy { max-width: 520px; pointer-events: auto; }
.nd-sban__h { font-size: clamp(26px, 3.4vw, 48px); line-height: 1.2; color: var(--text-hi); margin: 6px 0 0; }
.nd-sban__dates { color: var(--text-2); font-size: var(--fs-s); margin-top: 8px; }
.nd-sban__copy .btn { margin-top: 18px; }
.nd-sban__copy .btn:empty, .nd-sban__copy > :empty { display: none; }
@media (max-width: 749px) {
  .nd-sban__text { align-items: flex-end; padding-bottom: 24px; }
  .nd-sban.has-text .nd-sban__media::after { background: linear-gradient(0deg, rgba(var(--bg-rgb), .8), rgba(var(--bg-rgb), 0) 55%); }
}
.nd-sban__link { position: absolute; inset: 0; }
html[data-season] .shopify-section:has(> .nd-sban) + .shopify-section > .qc3d { margin-top: 0; } /* the 3D hero normally tucks under the header */
.nd-season-pick { position: fixed; left: 12px; bottom: 12px; z-index: 90; background: var(--bg-raised); border: 1px solid var(--line-strong); border-radius: 10px; padding: 8px 10px; font-size: var(--fs-xs); color: var(--text-2); }
.nd-season-pick select { margin-left: 6px; font: inherit; color: var(--text); background: var(--bg); border: 1px solid var(--line-strong); border-radius: 6px; padding: 4px 6px; }
'''
p = THEME / 'assets/nd-base.css'
t = p.read_text()
mk = '\n/* seasonal / campaign theme layer'
if mk in t: t = t[:t.index(mk)].rstrip() + '\n'
p.write_text(t + css)
print('round 35 ok')

# ---- round 36: Neural's own 3D models (from NeuralDSP-3D-Web-Package) replace the photo-built boxes in every 3D spot ----
# Shopify refuses .glb/.hdr inside a theme, so: the .glb comes from each product's media (3D model) or a Files link in
# Theme settings → 3D models (snippets/nd-3d-models.liquid); the studio .hdr ships as assets/nd-studio-rgbe.png (tools/hdr_to_png.py).
p = THEME / 'layout/theme.liquid'
t = p.read_text()
t = re.sub(r"\n  <script>window\.ND_GLB=.*?</script>", '', t)
if "render 'nd-3d-models'" not in t:
    i = t.index('<script type="importmap">'); j = t.index('</script>', i) + len('</script>')
    t = t[:j] + "\n  {%- render 'nd-3d-models' -%}" + t[j:]
p.write_text(t)
p = THEME / 'config/settings_schema.json'
sch = json.loads(p.read_text())
if not any(g.get('name') == '3D models' for g in sch):
    sch.append({'name': '3D models', 'settings': [
        {'type': 'paragraph', 'content': "Neural's 3D models (.glb) for the homepage hero and product pages. Easiest: add the .glb to the product itself (Products → Quad Cortex → Media → Add media → choose the .glb); it is picked up automatically. Or upload it to Content → Files and paste the link below. Without either, the photo-built model is shown."},
        {'type': 'text', 'id': 'glb_qc', 'label': 'Quad Cortex model link (.glb)'},
        {'type': 'text', 'id': 'glb_mini', 'label': 'Quad Cortex mini model link (.glb)'},
        {'type': 'text', 'id': 'glb_nano', 'label': 'Nano Cortex model link (.glb)'}]})
    p.write_text(json.dumps(sch, ensure_ascii=False, indent=2))
assert (THEME / 'assets/nd-studio-rgbe.png').exists(), 'missing assets/nd-studio-rgbe.png (tools/hdr_to_png.py)'
assert (THEME / 'snippets/nd-3d-models.liquid').exists()
bad = [f.name for f in (THEME / 'assets').iterdir() if f.suffix.lower() in ('.glb', '.gltf', '.hdr', '.usdz')]
assert not bad, f'Shopify refuses these in a theme: {bad}'
print('round 36 ok')

# ---- round 37: product pages show the real product photos, not 3D renders (Eli, Dec 8 2026). Each view button shows its photo;
#      the photo drifts gently while the page scrolls. The homepage 3D story is unchanged. ----
p = THEME / 'sections/main-product.liquid'
t = p.read_text()
a = t.find('          <div class="pdp-3d__stage nd-viewer__stage" data-3d-stage')
if a != -1:
    b = t.index('          {%- liquid\n            assign film_id', a)
    t = t[:a] + '''          {%- case s.model -%}
            {%- when 'mini' -%}{%- assign shots = 'mini-photo-2.webp,mini-top.webp,mini-photo-1.webp,mini-photo-4.webp,mini-three-quarter-1600.webp' -%}
            {%- when 'nano' -%}{%- assign shots = 'nano-photo-1.webp,nano-top.webp,nano-photo-3.webp,nano-photo-2.webp,nano-three-quarter-1600.webp' -%}
            {%- else -%}{%- assign shots = 'qc-photo-1.webp,qc-screen.webp,qc-photo-3.webp,qc-photo-5.webp,qc-three-quarter-1600.webp' -%}
          {%- endcase -%}
          {%- if s.view_photos != blank -%}{%- assign shots = s.view_photos -%}{%- endif -%}
          {%- assign shot_list = shots | remove: ' ' | split: ',' -%}
          <div class="pdp-3d__stage pdp-shots" data-shots-stage>
            {%- for f in shot_list -%}
              <figure class="pdp-shot{% if forloop.first %} is-on{% endif %}" data-shot="{{ forloop.index0 }}"><img src="{{ f | asset_url }}" alt="{{ product.title | escape }}" width="1800" height="1200"{% if forloop.first %} fetchpriority="high"{% else %} loading="lazy"{% endif %}></figure>
            {%- endfor -%}
          </div>
''' + t[b:]
    t = t.replace('''{%- if section.settings.media_mode == '3d' -%}<script type="module" src="{{ 'nd-3d.js' | asset_url }}"></script>{%- endif -%}''',
                  '''{%- if section.settings.media_mode == '3d' -%}<script src="{{ 'nd-shots.js' | asset_url }}" defer></script>{%- endif -%}''')
    t = t.replace('{ "value": "gallery", "label": "Photo gallery" }, { "value": "3d", "label": "3D model + photos" }',
                  '{ "value": "gallery", "label": "Photo gallery" }, { "value": "3d", "label": "Photo per view button + photos" }')
    t = t.replace('    { "type": "text", "id": "view_labels",',
                  '    { "type": "text", "id": "view_photos", "label": "Photo for each view button (theme asset file names, comma separated, same order as the buttons)", "info": "Leave empty for the default product photos." },\n    { "type": "text", "id": "view_labels",', 1)
    p.write_text(t)
assert 'data-shots-stage' in t and 'data-3d-stage' not in t and 'nd-shots.js' in t
css = '''
/* product photo per view button (no 3D renders on product pages): crossfade + rise on change, gentle drift while scrolling */
.pdp-shots { --sp: 0; }
.pdp-shot { position: absolute; inset: 110px var(--gutter) 110px; margin: 0; display: grid; place-items: center; opacity: 0; transition: opacity .6s var(--ease-out); pointer-events: none; }
.pdp-shot.is-on { opacity: 1; }
.pdp-shot img { width: auto; height: auto; max-width: min(80%, 920px); max-height: 100%; object-fit: contain; filter: drop-shadow(0 34px 34px rgba(0, 0, 0, .55));
  translate: 0 calc((.5 - var(--sp)) * 40px); scale: calc(1.03 - var(--sp) * .06); transition: translate .5s var(--ease-out), scale .5s var(--ease-out); }
.pdp-shot.is-on img { animation: nd-shot-in .8s var(--ease-out) both; }
@keyframes nd-shot-in { from { opacity: 0; transform: translateY(22px) scale(.96); } }
@media (max-width: 1000px) { .pdp-shot { inset: 64px var(--gutter) 84px; } .pdp-shot img { max-width: 92%; } }
@media (prefers-reduced-motion: reduce) { .pdp-shot img { translate: none; scale: none; animation: none !important; } }
html[data-scheme="light"] .pdp-shot img { filter: drop-shadow(0 26px 26px rgba(0, 0, 0, .22)); }
'''
p = THEME / 'assets/nd-product.css'
t = p.read_text()
if '.pdp-shots' not in t: p.write_text(t + css)
js = '''/* Product pages: one real product photo per view button (no 3D renders). The caption follows the button;
   while the page scrolls the photo drifts and settles a little (none for reduced motion). */
(function () {
  document.querySelectorAll('[data-shots-stage]').forEach(function (stage) {
    var sec = stage.closest('[data-3d="viewer"]') || stage.parentNode;
    var shots = [].slice.call(stage.querySelectorAll('[data-shot]'));
    var btns = [].slice.call(sec.querySelectorAll('[data-view]'));
    var cap = sec.querySelector('[data-view-caption]');
    function set(i) {
      var k = Math.min(i, shots.length - 1);
      shots.forEach(function (s, j) { s.classList.toggle('is-on', j === k); });
      btns.forEach(function (b, j) { b.setAttribute('aria-pressed', String(j === i)); });
      if (cap) {
        var t = cap.querySelector('[data-view-title]'), x = cap.querySelector('[data-view-text]');
        if (t) t.textContent = (btns[i] && btns[i].dataset.title) || '';
        if (x) x.textContent = (btns[i] && btns[i].dataset.caption) || '';
      }
    }
    btns.forEach(function (b, i) { b.addEventListener('click', function () { set(i); }); });
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var wrap = stage.closest('.pdp-wrap') || sec, raf = 0;
    function upd() {
      raf = 0;
      var r = wrap.getBoundingClientRect();
      var p = Math.max(0, Math.min(1, -r.top / Math.max(1, r.height - innerHeight)));
      stage.style.setProperty('--sp', p.toFixed(4));
    }
    addEventListener('scroll', function () { if (!raf) raf = requestAnimationFrame(upd); }, { passive: true });
    upd();
  });
})();
'''
(THEME / 'assets/nd-shots.js').write_text(js)
print('round 37 ok')

# ---- round 38: plugin bundle product pages (QC/mini + plugin) are information only: no 本体を選ぶ selector, no cart.
#      Bundle explanation + 詳しく見る (scrolls to the details below), then buttons to buy on the Quad Cortex / mini page
#      with this plugin pre-selected (?plugin=<code>) (Eli, Dec 8 2026). ----
p = THEME / 'sections/main-product.liquid'
t = p.read_text()
if 'bundle-info' not in t:
    a = t.index("      {%- if s.hardware_choices.count > 1 or s.hardware_choices.count == 1 and s.soon_label != blank -%}")
    b = t.index("      {%- if s.show_bundles and s.bundles.count > 0 -%}", a)
    old_hw = t[a:b]
    new = '''      {%- assign info_only = false -%}
      {%- if s.hardware_choices.count > 1 -%}{%- assign info_only = true -%}{%- endif -%}
      {%- if info_only -%}
        {%- assign plug_code = s.hardware_choices.first.handle | split: '-' | last -%}
        <a class="btn btn--outline btn--nochev bundle-more" href="#BundleDetails-{{ section.id }}" data-bundle-more>{{ s.details_label | default: '詳しく見る' }}</a>
        <hr>
        <div class="bundle-info">
          <h2 class="buy__h">{{ s.bundle_info_heading | default: 'セット販売について' }}</h2>
          <p class="buy__sub">{{ s.bundle_info_text | default: 'このプラグインは Quad Cortex または Quad Cortex mini とのセット販売です。プラグイン単品ではご購入いただけません。本体のページでこのプラグインを選んでご購入ください。' }}</p>
        </div>
        <div class="bundle-go">
          {%- for h in s.hardware_choices -%}
            {%- liquid
              if h.handle contains 'mini'
                assign hw_name = 'Quad Cortex mini'
                assign hw_url = all_products['quad-cortex-mini'].url | default: '/products/quad-cortex-mini'
              else
                assign hw_name = 'Quad Cortex'
                assign hw_url = all_products['quad-cortex'].url | default: '/products/quad-cortex'
              endif
            -%}
            <a class="btn {% if forloop.first %}btn--primary{% else %}btn--outline{% endif %} btn--nochev bundle-go__btn" href="{{ hw_url }}?plugin={{ plug_code }}">
              <span>{{ hw_name }} {{ s.bundle_go_label | default: 'のページで購入' }}</span>
              <span class="yen">{% render 'nd-price', price: h.price, compare: h.compare_at_price %}</span>
            </a>
          {%- endfor -%}
        </div>
      {%- else -%}
''' + old_hw.replace('      {%- if s.hardware_choices.count > 1 or s.hardware_choices.count == 1 and s.soon_label != blank -%}', '      {%- if s.hardware_choices.count == 1 and s.soon_label != blank -%}', 1) + '''      {%- endif -%}

'''
    t = t[:a] + new + t[b:]
    # no total / cart / sticky bar on information-only bundle pages
    a = t.index('      <hr>\n      <div class="total">')
    b = t.index('      {%- endform -%}', a) + len('      {%- endform -%}')
    t = t[:a] + '      {%- unless info_only -%}\n' + t[a:b] + '\n      {%- endunless -%}' + t[b:]
    t = t.replace('  <div class="sticky-buy" data-sticky inert>', '  {%- unless info_only -%}\n  <div class="sticky-buy" data-sticky inert>', 1)
    a = t.index('  {%- unless info_only -%}\n  <div class="sticky-buy"')
    b = t.index('  </div>\n  </div>\n', a) + len('  </div>\n  </div>\n')
    t = t[:b] + '  {%- endunless -%}\n' + t[b:]
    t = t.replace('</div>\n{%- if section.settings.media_mode == \'3d\' -%}', '</div>\n<span id="BundleDetails-{{ section.id }}" class="bundle-anchor" aria-hidden="true"></span>\n{%- if section.settings.media_mode == \'3d\' -%}', 1)
    t = t.replace('    { "type": "text", "id": "hardware_heading", "label": "Heading", "default": "本体を選ぶ" },',
        '    { "type": "text", "id": "hardware_heading", "label": "Heading", "default": "本体を選ぶ" },\n'
        '    { "type": "paragraph", "content": "Plugin bundle pages (2 hardware choices) show no selector or cart: the bundle explanation and buttons to buy on the Quad Cortex / mini page with the plugin pre-selected." },\n'
        '    { "type": "text", "id": "details_label", "label": "Bundle page: details button", "default": "詳しく見る" },\n'
        '    { "type": "text", "id": "bundle_info_heading", "label": "Bundle page: heading", "default": "セット販売について" },\n'
        '    { "type": "textarea", "id": "bundle_info_text", "label": "Bundle page: explanation", "default": "このプラグインは Quad Cortex または Quad Cortex mini とのセット販売です。プラグイン単品ではご購入いただけません。本体のページでこのプラグインを選んでご購入ください。" },\n'
        '    { "type": "text", "id": "bundle_go_label", "label": "Bundle page: buy button (after the hardware name)", "default": "のページで購入" },', 1)
    p.write_text(t)
assert 'bundle-info' in t and t.count('{%- unless info_only -%}') == 2
css = '''
/* plugin bundle pages: information only — explanation + buttons to buy on the hardware page */
.bundle-more { justify-self: start; }
.bundle-go { display: grid; gap: 10px; }
.bundle-go__btn { width: 100%; justify-content: space-between; gap: 16px; }
.bundle-go__btn .yen { font-weight: 600; opacity: .85; }
.bundle-anchor { display: block; height: 0; scroll-margin-top: 80px; }
'''
p = THEME / 'assets/nd-product.css'
t = p.read_text()
if '.bundle-go' not in t: p.write_text(t + css)
p = THEME / 'assets/nd-product.js'
t = p.read_text()
if 'no cart on bundle info pages' not in t:
    t = t.replace('''function init(root) {
  const data = JSON.parse($('[data-product-json]', root).textContent);
  const S = data.strings;
  const state = {
    variant: data.variants.find((v) => String(v.id) === $('[data-variant-input]', root).value) || data.variants[0],''', '''function init(root) {
  if (!$('[data-buy-form]', root)) { initGallery(root); initFilm(root); initCollapse(root); return; } // no cart on bundle info pages (photos, film, description only)
  const data = JSON.parse($('[data-product-json]', root).textContent);
  const S = data.strings;
  const state = {
    variant: data.variants.find((v) => String(v.id) === $('[data-variant-input]', root).value) || data.variants[0],''', 1)
    assert 'no cart on bundle info pages' in t
    p.write_text(t)
print('round 38 ok')

# ---- round 39: manual drawings on the dark site: no white boxes. Line drawings (black lines on white) turn into white lines
#      on the page colour inside an outlined frame; colour screenshots keep their colours in the same frame (Eli, Dec 8 2026). ----
p = THEME / 'sections/nd-manual.liquid'
t = p.read_text()
if 'man-fig--line' not in t:
    t = t.replace('{% schema %}', '''<script>
  /* line drawing = mostly white, almost no colour → mark it so dark mode can draw it as white lines (images are theme assets, same origin) */
  (function () {
    function test(img) {
      try {
        var c = document.createElement('canvas'), w = c.width = 48, h = c.height = Math.max(1, Math.round(48 * img.naturalHeight / img.naturalWidth));
        var x = c.getContext('2d'); x.drawImage(img, 0, 0, w, h);
        var d = x.getImageData(0, 0, w, h).data, white = 0, colour = 0, n = d.length / 4;
        for (var i = 0; i < d.length; i += 4) {
          var r = d[i], g = d[i + 1], b = d[i + 2], a = d[i + 3], mx = Math.max(r, g, b), mn = Math.min(r, g, b);
          if (a < 24 || mn > 225) { white++; continue; } /* transparent counts as paper */
          if (mx - mn > 40) colour++;
        }
        if (white / n > 0.55 && colour / n < 0.08) img.closest('.man-fig').classList.add('man-fig--line');
      } catch (e) {}
    }
    document.querySelectorAll('.man-fig img').forEach(function (img) {
      if (img.complete && img.naturalWidth) test(img); else img.addEventListener('load', function () { test(img); }, { once: true });
    });
  })();
</script>
{% schema %}''', 1)
    p.write_text(t)
css = '''
/* manual figures: outlined frame instead of a white box on the dark site; line drawings become white lines */
html:not([data-scheme="light"]) .man-fig { background: none; border: 1px solid rgba(var(--ink-rgb), .18); }
html:not([data-scheme="light"]) .man-fig:not(.man-fig--line) img { border-radius: 6px; }
html:not([data-scheme="light"]) .man-fig--line img { filter: invert(1) hue-rotate(180deg) brightness(1.35); }
html[data-scheme="light"] .man-fig { border: 1px solid rgba(17, 18, 20, .14); }
'''
p = THEME / 'assets/nd-sections.css'
t = p.read_text()
if 'man-fig--line' not in t: p.write_text(t + css)
print('round 39 ok')

# ---- round 40: support centre in the theme (articles imported from the old help-centre app by tools/build_support.py),
#      menu links to the app (/a/support/...) mapped to our pages, and links to the live store made relative (Eli, Dec 8 2026) ----
for f in ('sections/nd-support.liquid', 'snippets/nd-support-index.liquid', 'snippets/nd-support-linkmap.liquid', 'templates/page.support.json'):
    assert (THEME / f).exists(), f'missing {f}: run tools/build_support.py <theme>'
for f in ('sections/footer.liquid', 'sections/header.liquid'):
    p = THEME / f
    t = p.read_text()
    for v in ('link.url', 'child.url', 'grandchild.url', 'href'):
        t = t.replace('href="{{ ' + v + ' }}"', 'href="{% render \'nd-support-linkmap\', url: ' + v + ' %}"')
    p.write_text(t)
live = re.compile(r'https?://(?:www\.)?neuraldsp\.jp(?![\w.-]|/cdn/)(/[^"\'\s<>\\)]*)?')
for d in ('templates', 'sections', 'snippets'):
    for p in (THEME / d).iterdir():
        if p.suffix not in ('.json', '.liquid') or p.name == 'nd-support-linkmap.liquid': continue
        t = p.read_text()
        n = live.sub(lambda m: m.group(1) or '/', t)
        n = n.replace('href="/a/support/support-category/troubleshooting', 'href="/pages/support#troubleshooting').replace('href="/a/support/support-category/shopping-guide', 'href="/pages/shopping-guide')
        if n != t: p.write_text(n)
css = '''
/* support centre (imported help articles) — same layout as the manuals */
.sup .eyebrow a { color: inherit; text-decoration: none; }
.sup .eyebrow a:hover { color: var(--text); }
.sup-group + .sup-group { margin-top: 18px; }
.sup-group__h { margin: 0 0 6px; font-size: var(--fs-xs); font-weight: 600; letter-spacing: .04em; color: var(--text-3); }
.sup-group ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }
.sup-group a { display: block; padding: 6px 10px; border-radius: 8px; color: var(--text-2); font-size: var(--fs-s); text-decoration: none; }
.sup-group a:hover { color: var(--text); background: rgba(var(--ink-rgb), .05); }
.sup-group a[aria-current="page"] { color: var(--text-hi); background: rgba(var(--ink-rgb), .08); font-weight: 600; }
.sup-hub { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; padding-bottom: 24px; }
.sup-hub .sup-group { margin: 0; padding: 22px 20px; border: 1px solid rgba(var(--ink-rgb), .16); border-radius: 14px; scroll-margin-top: 90px; }
.sup-hub .sup-group__h { font-size: var(--fs-m); color: var(--text-hi); letter-spacing: 0; margin-bottom: 12px; }
.sup-hub .sup-group a { padding: 8px 0; border-radius: 0; border-top: 1px solid var(--line); font-size: var(--fs-s); }
.sup-hub .sup-group a::after { content: "→"; float: right; color: var(--text-3); }
.sup-hub .sup-group a:hover { background: none; }
.sup-body { font-size: var(--fs-m); line-height: 1.9; color: var(--text-2); }
.sup-body h3 { margin: 1.8em 0 .5em; font-size: var(--fs-l); color: var(--text-hi); line-height: 1.4; }
.sup-body h4 { margin: 1.6em 0 .4em; font-size: var(--fs-m); color: var(--text-hi); }
.sup-body > :first-child { margin-top: 0; }
.sup-body strong { color: var(--text); }
.sup-body a { color: var(--text-hi); text-decoration: underline; text-underline-offset: 3px; }
.sup-body ul, .sup-body ol { padding-left: 1.4em; }
.sup-body li + li { margin-top: .3em; }
.sup-body table { width: 100%; border-collapse: collapse; font-size: var(--fs-s); margin: 1em 0; display: block; overflow-x: auto; }
.sup-body th, .sup-body td { border-bottom: 1px solid var(--line); padding: 10px 12px; text-align: left; vertical-align: top; }
.sup-body th { color: var(--text-hi); }
.sup-fig { margin: 1.2em 0; padding: clamp(10px, 2vw, 18px); border: 1px solid rgba(var(--ink-rgb), .16); border-radius: 12px; }
.sup-fig img { display: block; max-width: 100%; height: auto; margin: 0 auto; border-radius: 6px; }
.sup-cta { margin: 1em 0; }
.sup-cta .btn { text-decoration: none; }
.sup-faq { border-top: 1px solid var(--line); }
.sup-faq:last-of-type { border-bottom: 1px solid var(--line); }
.sup-faq summary { list-style: none; cursor: pointer; display: flex; justify-content: space-between; gap: 16px; padding: 18px 0; color: var(--text-hi); font-weight: 600; line-height: 1.5; }
.sup-faq summary::-webkit-details-marker { display: none; }
.sup-faq summary::after { content: "+"; flex: none; font-weight: 400; font-size: 1.3em; line-height: 1; color: var(--text-2); transition: transform .3s var(--ease-out); }
.sup-faq[open] summary::after { transform: rotate(45deg); }
.sup-faq__a { padding: 0 0 18px; }
.sup-faq__a > :first-child { margin-top: 0; }
.sup-help { display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap; margin: 48px 0 72px; padding: 28px 32px; border: 1px solid rgba(var(--ink-rgb), .16); border-radius: 16px; }
.sup-help__h { margin: 0 0 4px; font-size: var(--fs-l); }
.sup-help p { margin: 0; color: var(--text-2); font-size: var(--fs-s); }
.sup--hub .man-hero { padding-bottom: 32px; }
html[data-scheme="light"] :is(.sup-hub .sup-group, .sup-fig, .sup-help) { border-color: rgba(17, 18, 20, .14); }
@media (max-width: 1000px) { .sup-help { padding: 22px; } }
'''
p = THEME / 'assets/nd-sections.css'
t = p.read_text()
if '.sup-hub' not in t: p.write_text(t + css)
print('round 40 ok')

# ---- round 41: product FAQs stay complete on the page (good for search / AI answers: every question is in the HTML,
#      plus FAQPage structured data). A 詳しく見る button links to the full F.A.Q. support page (Eli, Dec 8 2026) ----
p = THEME / 'sections/nd-faq.liquid'
t = p.read_text()
if 'nd-faq__go' not in t:
    old_btn = '    {%- if section.blocks.size > visible -%}\n      <button type="button" class="btn btn--down nd-faq__more"'
    assert old_btn in t, 'nd-faq button not found'
    t = t.replace(old_btn, '    {%- if section.blocks.size > visible or section.settings.more_url != blank -%}<div class="nd-faq__actions">{%- endif -%}\n' + old_btn, 1)
    end = t.index('{%- endif -%}', t.index('data-faq-toggle')) + len('{%- endif -%}')
    t = t[:end] + ("\n    {%- if section.settings.more_url != blank -%}<a class=\"btn btn--outline btn--nochev nd-faq__go\" href=\"{{ section.settings.more_url }}\">{{ section.settings.more_url_label | default: '詳しく見る' }}</a>{%- endif -%}"
                   "\n    {%- if section.blocks.size > visible or section.settings.more_url != blank -%}</div>{%- endif -%}") + t[end:]
    ld = ('</section>\n{%- if section.settings.faq_schema and section.blocks.size > 0 -%}\n'
          '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{%- for block in section.blocks -%}'
          '{"@type":"Question","name":{{ block.settings.question | strip_html | strip | json }},"acceptedAnswer":{"@type":"Answer","text":{{ block.settings.answer | strip_html | strip | json }}}}'
          '{%- unless forloop.last -%},{%- endunless -%}{%- endfor -%}]}</script>\n{%- endif -%}\n{% schema %}')
    t = t.replace('</section>\n{% schema %}', ld, 1)
    anchor = '    {\n      "type": "text",\n      "id": "less_label",'
    assert anchor in t
    t = t.replace(anchor, '    {\n      "type": "url",\n      "id": "more_url",\n      "label": "Full FAQ page (adds a 詳しく見る button)"\n    },\n'
                  '    {\n      "type": "text",\n      "id": "more_url_label",\n      "label": "Full FAQ button text",\n      "default": "詳しく見る"\n    },\n'
                  '    {\n      "type": "checkbox",\n      "id": "faq_schema",\n      "label": "Add FAQ structured data (helps Google and AI answers)",\n      "default": true\n    },\n' + anchor, 1)
    assert t.count('more_url') >= 4 and 'FAQPage' in t and 'faq_schema' in t, 'nd-faq patch failed'
    p.write_text(t)
for tpl_name, url in (('product.nano-cortex.json', '/pages/support-nano-faq'), ('product.quad-cortex.json', '/pages/support-qc-faq'), ('product.quad-cortex-mini.json', '/pages/support-qc-faq')):
    p = THEME / 'templates' / tpl_name
    t = p.read_text()
    m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
    j = json.loads(t[len(head):])
    for sec in j['sections'].values():
        if sec['type'] == 'nd-faq':
            sec.setdefault('settings', {})['more_url'] = url
    p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
p = THEME / 'assets/nd-sections.css'
t = p.read_text()
if '.nd-faq__actions' not in t:
    p.write_text(t + '.nd-faq__actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; margin-top: 24px; }\n.nd-faq__actions .nd-faq__more { margin: 0; }\n')
print('round 41 ok')
p = THEME / 'assets/nd-sections.css'
t = p.read_text()
if '.sup-fig img { max-height' not in t:
    p.write_text(t + '.sup-fig img { max-height: min(600px, 75vh); width: auto; } /* tall screenshots (Windows dialogs) stay a sensible size */\n')
print('round 41b ok')

# ---- round 42: manuals. (a) line drawings are marked when the theme is built (man-fig--line), not only in the browser,
#      so dark mode shows white lines even when Shopify serves the pictures from its CDN. (b) ↑/↓ jump buttons (Eli, Dec 8 2026) ----
import subprocess as _sp, tempfile as _tf
def _is_line(asset):
    with _tf.NamedTemporaryFile(suffix='.pam') as tmp:
        r = _sp.run(['dwebp', str(asset), '-pam', '-scale', '48', '0', '-o', tmp.name], capture_output=True)
        if r.returncode:
            r = _sp.run(['dwebp', str(asset), '-pam', '-o', tmp.name], capture_output=True)
            if r.returncode: return False
        data = open(tmp.name, 'rb').read()
    hdr_end = data.index(b'ENDHDR\n') + 7
    hdr = dict(l.split(b' ', 1) for l in data[:hdr_end].split(b'\n')[1:-2])
    w, h, depth = int(hdr[b'WIDTH']), int(hdr[b'HEIGHT']), int(hdr[b'DEPTH'])
    px = data[hdr_end:]
    step = max(1, (w * h) // 2500)   # ~2500 samples is plenty
    white = colour = n = 0
    for i in range(0, w * h, step):
        o = i * depth; r, g, b = px[o], px[o + 1], px[o + 2]; a = px[o + 3] if depth > 3 else 255
        n += 1; mx, mn = max(r, g, b), min(r, g, b)
        if a < 24 or mn > 225: white += 1; continue
        if mx - mn > 40: colour += 1
    return n and white / n > 0.55 and colour / n < 0.08
for f in sorted((THEME / 'snippets').glob('nd-manual-*.liquid')):
    t = f.read_text()
    def _mark(m):
        src = re.search(r"\{\{ '([^']+)' \| asset_url \}\}", m.group(0))
        if not src or 'man-fig--line' in m.group(1): return m.group(0)
        a = THEME / 'assets' / src.group(1)
        return m.group(0).replace('class="man-fig', 'class="man-fig man-fig--line', 1) if a.exists() and _is_line(a) else m.group(0)
    n = re.sub(r'<figure (class="man-fig[^"]*")>\s*<img[^>]*>', _mark, t)
    if n != t: f.write_text(n)
    print(' ', f.name, n.count('man-fig--line'), 'line drawings of', n.count('<figure class="man-fig'))
p = THEME / 'sections/nd-manual.liquid'
t = p.read_text()
if 'man-jump' not in t:
    t = t.replace('</section>\n<script>', '''  <div class="man-jump" data-man-jump hidden>
    <button type="button" class="man-jump__btn" data-jump="top" aria-label="{{ s.top_label | default: 'ページの先頭へ' | escape }}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg></button>
    <button type="button" class="man-jump__btn" data-jump="end" aria-label="最後へ"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>
  </div>
</section>
<script>
  (function () { /* ↑ / ↓ : jump to the top or the end of the manual; appears once the reader has scrolled into it */
    var sec = document.currentScript.previousElementSibling, box = sec.querySelector('[data-man-jump]'), body = sec.querySelector('.man-body');
    if (!box || !body) return;
    box.addEventListener('click', function (e) {
      var b = e.target.closest('[data-jump]'); if (!b) return;
      var y = b.dataset.jump === 'top' ? 0 : body.getBoundingClientRect().bottom + scrollY - innerHeight + 40;
      scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
    });
    var on = function () { box.hidden = scrollY < 500; };
    addEventListener('scroll', on, { passive: true }); on();
  })();
</script>
<script>''', 1)
    assert 'man-jump' in t, 'manual jump patch failed'
    p.write_text(t)
p = THEME / 'assets/nd-sections.css'
t = p.read_text()
if '.man-jump' not in t:
    p.write_text(t + '''.man-jump { position: fixed; right: 16px; bottom: 16px; z-index: 44; display: grid; gap: 8px; }
.man-jump[hidden] { display: none; }
.man-jump__btn { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 50%; border: 1px solid rgba(var(--ink-rgb), .22); background: rgba(12, 13, 15, .82); color: var(--text-hi); backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px); cursor: pointer; transition: transform .15s var(--ease-out), border-color .2s; }
.man-jump__btn:hover { border-color: rgba(var(--ink-rgb), .5); }
.man-jump__btn:active { transform: scale(.94); }
html[data-scheme="light"] .man-jump__btn { background: rgba(255, 255, 255, .9); border-color: rgba(17, 18, 20, .2); color: var(--text); }
@media (max-width: 760px) { .man-jump { right: 12px; bottom: 12px; } .man-jump__btn { width: 40px; height: 40px; } }
''')
print('round 42 ok')
# round 42b: no blue accent on genre tabs or compare badges (white on dark, black on light)
p = THEME / 'assets/nd-home.css'
t = p.read_text()
t = t.replace('bottom: -1px; height: 2px; background: var(--accent); transform: scaleX(0);', 'bottom: -1px; height: 2px; background: var(--text-hi); transform: scaleX(0);')
t = t.replace('border-radius: 999px; background: var(--accent); color: #04121f; font-size: var(--fs-xs); font-weight: 700;', 'border-radius: 6px; background: var(--text-hi); color: var(--bg, #0b0c0e); font-size: var(--fs-xs); font-weight: 700;')
if 'html[data-scheme="light"] .tone__tabs button::after' not in t:
    t += 'html[data-scheme="light"] .tone__tabs button::after { background: var(--text); }\nhtml[data-scheme="light"] .compare__badge { background: var(--text); color: #fff; }\n'
p.write_text(t)
print('round 42b ok')
# round 42c: default accent is white on dark / black on light (follows neuraldsp.com; the user rejected blue markers twice).
#            Seasonal campaigns still set their own --accent.
p = THEME / 'assets/nd-base.css'
t = p.read_text()
t = t.replace('  --accent: #4ea3ff;\n  --accent-soft: rgba(78, 163, 255, 0.14);\n  --accent-glow: rgba(78, 163, 255, 0.45);',
              '  --accent: #ffffff;\n  --accent-soft: rgba(255, 255, 255, 0.1);\n  --accent-glow: rgba(255, 255, 255, 0.22);')
t = t.replace('--accent: #1d6fd8; --accent-soft: rgba(29, 111, 216, 0.1); --accent-glow: rgba(29, 111, 216, 0.3);',
              '--accent: #111214; --accent-soft: rgba(17, 18, 20, 0.08); --accent-glow: rgba(17, 18, 20, 0.18);')
assert '#4ea3ff' not in t and '#1d6fd8' not in t, 'accent swap failed'
p.write_text(t)
for f in ('assets/nd-sections.css', 'assets/nd-home.css', 'assets/nd-product.css'):
    p = THEME / f; t = p.read_text()
    t = t.replace('background: var(--accent); color: #04121f;', 'background: var(--accent); color: var(--bg, #0b0c0e);')
    p.write_text(t)
print('round 42c ok')
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
t = t.replace('--badge-bg: #111214; --badge-fg: #fff; --accent-text: #1d6fd8;', '--badge-bg: #111214; --badge-fg: #fff; --accent-text: #111214;')
t = t.replace('--badge-bg: #fff; --badge-fg: #0b0b0b; --accent-text: #4ea3ff;', '--badge-bg: #fff; --badge-fg: #0b0b0b; --accent-text: #fff;')
p.write_text(t)
p = THEME / 'assets/nd-base.css'; t = p.read_text()
if '.nd-prose a:not(.btn) { text-decoration: underline' not in t:
    t += '.nd-prose a:not(.btn), .faq a, .picker-note a, .specs a, .plugin-info a { text-decoration: underline; text-underline-offset: 3px; } /* links are white/black now, so the underline marks them */\n'
p.write_text(t)
print('round 42d ok')
# round 42e: tablet widths (761–1023): genre label on top, tabs in one scrollable row (they wrapped into two rows)
p = THEME / 'assets/nd-home.css'; t = p.read_text()
if '/* tone tablet */' not in t:
    t += '@media (min-width: 761px) and (max-width: 1023px) { /* tone tablet */ .tone { grid-template-columns: minmax(0, 1fr) auto; gap: 12px 24px; } .tone__label { grid-column: 1 / -1; } .tone__tabs { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; } .tone__tabs button { white-space: nowrap; } }\n'
    p.write_text(t)
print('round 42e ok')
# round 42f: any old help-centre link stored in a setting (button URL fields, not only href="…") → our support pages,
#            using the same table as snippets/nd-support-linkmap.liquid
_lm = (THEME / 'snippets/nd-support-linkmap.liquid').read_text()
_pairs = re.findall(r"if u == '(/a/support[^']*)'.*?\n\s*assign out = '([^']+)'", _lm)
_map = dict(_pairs)
def _sup(m):
    import urllib.parse as _u
    raw = m.group(1); dec = _u.unquote(raw)
    return '"' + _map.get(dec, _map.get(raw, '/pages/support')) + '"'
for p in (THEME / 'templates').glob('*.json'):
    t = p.read_text()
    n = re.sub(r'"(/a/support(?:/[^"]*)?)"', _sup, t)
    if n != t: p.write_text(n); print('  support link fixed in', p.name)
print('round 42f ok')
# round 43: homepage opening. (a) No flash of the still photo (other size/angle) before the 3D is ready: the photo stays hidden
#           and only shows if the 3D has not loaded after 4 s (same rule as the product viewer). (b) opening product centred in the
#           free space right of the text (ox -0.18 → -0.15) (Eli, Dec 8 2026)
p = THEME / 'assets/nd-qc3d.css'; t = p.read_text()
if 'nd-poster-late' not in t:
    t += '.js .qc3d__stage:not(.is-fallback):not(.is-ready):not(.is-media) .qc3d__poster { opacity: 0; animation: nd-poster-late .6s 4s forwards; } /* no flash of the still before the 3D */\n.js .qc3d__stage.is-ready .qc3d__poster { animation: none; opacity: 0; }\n'
    p.write_text(t)
p = THEME / 'assets/nd-3d.js'; t = p.read_text()
t = t.replace("{ pos: [-4.6, 4.3, 6.3], tgt: [0, 0.2, 0], ox: -0.18 }", "{ pos: [-4.6, 4.3, 6.3], tgt: [0, 0.2, 0], ox: -0.15 }")
t = t.replace("{ pos: [-4.4, 4.0, 5.6], tgt: [0, 0.25, 0], ox: -0.18 }", "{ pos: [-4.4, 4.0, 5.6], tgt: [0, 0.25, 0], ox: -0.15 }")
t = t.replace("{ pos: [-4.2, 4.4, 5.6], tgt: [0, 0.45, 0], ox: -0.18 }", "{ pos: [-4.2, 4.4, 5.6], tgt: [0, 0.45, 0], ox: -0.15 }")
p.write_text(t)
print('round 43 ok')

# ---- round 44: (a) hardware product pages open like the Gig Case page (centred product, name, short text, 購入する / 詳しく見る),
#      buy area below — so every product page is laid out the same. Copy = each product's own tagline + first sentence.
#      (b) plugin cards: no tag boxes; compatibility is one plain line (Eli, Dec 8 2026) ----
_HERO = {
    'product.quad-cortex.json': ('Quad Cortex', 'qc-three-quarter-1600.webp', '世界最高峰のフロア型アンプモデラー\nQuad Cortex® は、Neural DSP が開発した最先端のフロア型アンプモデラー & マルチエフェクターです。'),
    'product.quad-cortex-mini.json': ('Quad Cortex mini', 'mini-three-quarter-1600.webp', '妥協ゼロ。ただ、コンパクト。\nQuad Cortex の体験を、コンパクトで使いやすいフォーマットに凝縮した次世代フロア型アンプモデラー＆マルチエフェクターです。'),
    'product.nano-cortex.json': ('Nano Cortex', 'nano-three-quarter-1600.webp', 'あなたのトーン。あなたのリグ。どこでもプレイ\nNano Cortex® は、Neural DSP が開発した手のひらサイズのデジタルアンプ & エフェクトプロセッサーです。'),
}
for name, (title, img, sub) in _HERO.items():
    p = THEME / 'templates' / name
    t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
    j = json.loads(t[len(head):])
    if 'hero' not in j['sections']:
        j['sections']['hero'] = {'type': 'nd-hero', 'settings': {'title': title, 'subtitle': sub, 'asset_image': img, 'show_buy': True, 'buy_label': '購入する', 'overlay': 0, 'button_label': '詳しく見る', 'button_url': '#buy'}}
        j['order'].insert(0, 'hero')
        p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
p = THEME / 'sections/nd-plugin-discovery.liquid'; t = p.read_text()
old_tags = """<ul class="plug-tags" aria-label="{{ s.compat_label | escape }}"><li>Quad Cortex ／ Quad Cortex mini {{ s.compat_word | default: '対応' }}</li>{%- if s.bundle_only_label != blank -%}<li class="is-bundle">{{ s.bundle_only_label }}</li>{%- endif -%}</ul>
            <p class="compat-note">Nano Cortex {{ s.not_supported }}{%- if s.bundle_only_note != blank -%}・{{ s.bundle_only_note }}{%- endif -%}</p>"""
if old_tags in t:
    t = t.replace(old_tags, """<p class="compat-note">Quad Cortex ／ Quad Cortex mini {{ s.compat_word | default: '対応' }}{%- if s.bundle_only_label != blank -%}・{{ s.bundle_only_label }}{%- endif -%}<br>Nano Cortex {{ s.not_supported }}{%- if s.bundle_only_note != blank -%}・{{ s.bundle_only_note }}{%- endif -%}</p>""")
    p.write_text(t)
assert 'plug-tags' not in t, 'plugin tags still present'
print('round 44 ok')

# ---- round 45: manuals — real dark versions of the line drawings (transparent background, white lines; coloured marks keep
#      their colour), saved as man-<id>-d.webp. Dark mode shows that file; light mode shows the original. No CSS filter (Eli, Dec 8 2026) ----
_GEQ = ("format=rgba,geq="
        "r='if(gt(max(r(X,Y),max(g(X,Y),b(X,Y)))-min(r(X,Y),min(g(X,Y),b(X,Y))),40),r(X,Y),255)':"
        "g='if(gt(max(r(X,Y),max(g(X,Y),b(X,Y)))-min(r(X,Y),min(g(X,Y),b(X,Y))),40),g(X,Y),255)':"
        "b='if(gt(max(r(X,Y),max(g(X,Y),b(X,Y)))-min(r(X,Y),min(g(X,Y),b(X,Y))),40),b(X,Y),255)':"
        "a='(255-min(r(X,Y),min(g(X,Y),b(X,Y))))*alpha(X,Y)/255'")
def _dark(src, dst):
    with _tf.TemporaryDirectory() as d:
        pam, png = os.path.join(d, 'a.pam'), os.path.join(d, 'a.png')
        _sp.run(['dwebp', '-quiet', str(src), '-pam', '-o', pam], check=True)
        _sp.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', pam, '-vf', _GEQ, png], check=True)
        _sp.run(['cwebp', '-quiet', '-q', '82', '-alpha_q', '90', png, '-o', str(dst)], check=True)
import os
_made = 0
for f in sorted((THEME / 'snippets').glob('nd-manual-*.liquid')):
    t = f.read_text()
    def _swap(m):
        global _made
        fig_cls, img = m.group(1), m.group(2)
        if 'man-img--light' in img: return m.group(0)
        name = re.search(r"\{\{ '([^']+)' \| asset_url \}\}", img).group(1)
        dark = name.replace('.webp', '-d.webp')
        if not (THEME / 'assets' / dark).exists(): _dark(THEME / 'assets' / name, THEME / 'assets' / dark); _made += 1
        light_img = img.replace('<img ', '<img class="man-img--light" ', 1)
        dark_img = img.replace('<img ', '<img class="man-img--dark" ', 1).replace("'" + name + "'", "'" + dark + "'")
        return f'<figure class="{fig_cls}">{light_img}{dark_img}'
    n = re.sub(r'<figure class="(man-fig man-fig--line[^"]*)">\s*(<img[^>]*>)', _swap, t)
    if n != t: f.write_text(n)
print('  dark line drawings made:', _made)
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
t = t.replace('html:not([data-scheme="light"]) .man-fig--line img { filter: invert(1) hue-rotate(180deg) brightness(1.35); }\n', '')
if '.man-img--dark' not in t:
    t += ('.man-img--dark { display: none; }\n'
          'html:not([data-scheme="light"]) .man-fig--line .man-img--light { display: none; }\n'
          'html:not([data-scheme="light"]) .man-fig--line .man-img--dark { display: block; }\n'
          'html:not([data-scheme="light"]) .man-fig--line { background: none; }\n')
p.write_text(t)
p = THEME / 'sections/nd-manual.liquid'; t = p.read_text()
# the in-browser detector is no longer needed for drawings already marked; keep it only for unmarked figures, never re-filter
p.write_text(t)
print('round 45 ok')
# round 44b: hero cut-outs trimmed to the product (the QC file has wide empty margins, so it looked smaller than the others)
def _trim(src, dst, pad=0.04):
    with _tf.TemporaryDirectory() as d:
        pam = os.path.join(d, 'a.pam'); _sp.run(['dwebp', '-quiet', str(src), '-pam', '-o', pam], check=True)
        data = open(pam, 'rb').read(); e = data.index(b'ENDHDR\n') + 7
        hdr = dict(l.split(b' ', 1) for l in data[:e].split(b'\n')[1:-2]); w, h = int(hdr[b'WIDTH']), int(hdr[b'HEIGHT']); px = data[e:]
        xs = []; ys = []
        for y in range(0, h, 2):
            row = px[y * w * 4:(y + 1) * w * 4]
            for x in range(0, w, 2):
                if row[x * 4 + 3] > 16: xs.append(x); ys.append(y)
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); p = int(max(x1 - x0, y1 - y0) * pad)
        x0, y0 = max(0, x0 - p), max(0, y0 - p); x1, y1 = min(w, x1 + p), min(h, y1 + p)
        _sp.run(['cwebp', '-quiet', '-q', '86', '-alpha_q', '95', '-crop', str(x0), str(y0), str(x1 - x0), str(y1 - y0), str(src), '-o', str(dst)], check=True)
for name, (title, img, sub) in _HERO.items():
    trimmed = img.replace('-1600.webp', '-hero.webp')
    if not (THEME / 'assets' / trimmed).exists(): _trim(THEME / 'assets' / img, THEME / 'assets' / trimmed)
    p = THEME / 'templates' / name; t = p.read_text()
    if f'"asset_image": "{img}"' in t: p.write_text(t.replace(f'"asset_image": "{img}"', f'"asset_image": "{trimmed}"'))
print('round 44b ok')
# round 44c: per-hero cut-out width (wide, flat products like the Quad Cortex need more width to look the same size)
p = THEME / 'sections/nd-hero.liquid'; t = p.read_text()
if 'asset_width' not in t:
    t = t.replace('<div class="nd-hero__product nd-hero__product--asset">', '<div class="nd-hero__product nd-hero__product--asset"{% if s.asset_width > 0 %} style="width: min({{ s.asset_width }}px, 86vw)"{% endif %}>', 1)
    t = t.replace('    { "type": "checkbox", "id": "show_buy",', '    { "type": "number", "id": "asset_width", "label": "Cut-out width in px (optional, default 420)" },\n    { "type": "checkbox", "id": "show_buy",', 1)
    assert t.count('asset_width') >= 3, 'hero width patch failed'
    p.write_text(t)
p = THEME / 'templates/product.quad-cortex.json'; t = p.read_text()
if '"asset_width"' not in t: p.write_text(t.replace('"asset_image": "qc-three-quarter-hero.webp"', '"asset_image": "qc-three-quarter-hero.webp",\n        "asset_width": 600', 1))
print('round 44c ok')

# ---- round 46: the spec/manual buttons at the end of product pages (a lone マニュアル button) become a titled
#      「資料とサポート」 block: outlined link tiles with a one-line note and an arrow (Eli, Dec 8 2026) ----
p = THEME / 'sections/nd-specs.liquid'; t = p.read_text()
if 'nd-specs__item' not in t:
    a = t.index('<section class="nd-specs'); b = t.index('</section>') + len('</section>')
    t = t[:a] + '''<section class="nd-specs{% if section.settings.band != blank %} nd-band nd-band--{{ section.settings.band }}{% endif %}">
  <div class="container">
    {%- if section.settings.heading != blank -%}<h2 class="nd-specs__h">{{ section.settings.heading }}</h2>{%- endif -%}
    <div class="nd-specs__grid">
    {%- for block in section.blocks -%}
      {%- assign b = block.settings -%}
      {%- capture inner -%}<span class="nd-specs__label">{{ b.label }}</span>{%- if b.note != blank -%}<span class="nd-specs__note">{{ b.note }}</span>{%- endif -%}<span class="nd-specs__arrow" aria-hidden="true">→</span>{%- endcapture -%}
      {%- if b.modal_html != blank -%}
        <button type="button" class="nd-specs__item" data-dialog-open="Spec-{{ block.id }}" {{ block.shopify_attributes }}>{{ inner }}</button>
        <dialog class="nd-dialog" id="Spec-{{ block.id }}" aria-label="{{ b.label | escape }}">
          <button type="button" class="nd-dialog__close" data-dialog-close aria-label="{{ 'general.close' | t }}">{% render 'icon', name: 'close' %}</button>
          <h2>{{ b.label }}</h2>
          <div class="nd-prose nd-prose--table">{{ b.modal_html }}</div>
        </dialog>
      {%- else -%}
        <a class="nd-specs__item" href="{{ b.url }}"{% if b.url contains 'http' %}{% unless b.url contains request.host %} target="_blank" rel="noopener"{% endunless %}{% endif %} {{ block.shopify_attributes }}>{{ inner }}</a>
      {%- endif -%}
    {%- endfor -%}
    </div>
  </div>
</section>''' + t[b:]
    t = t.replace('''        {
          "type": "text",
          "id": "label",
          "label": "Label"
        },''', '''        {
          "type": "text",
          "id": "label",
          "label": "Label"
        },
        {
          "type": "text",
          "id": "note",
          "label": "One-line note under the label"
        },''', 1)
    t = t.replace('  "settings": [\n    {\n      "type": "select",\n      "id": "band",', '  "settings": [\n    { "type": "text", "id": "heading", "label": "Heading", "default": "資料とサポート" },\n    {\n      "type": "select",\n      "id": "band",', 1)
    p.write_text(t)
css = '''.nd-specs__h { margin: 0 0 20px; font-size: var(--fs-l); }
.nd-specs__grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
.nd-specs__item { position: relative; display: grid; gap: 4px; align-content: start; min-height: 96px; padding: 20px 48px 20px 20px; border: 1px solid rgba(var(--ink-rgb), .16); border-radius: 12px; background: none; color: var(--text-hi); text-align: left; text-decoration: none; font: inherit; cursor: pointer; transition: border-color .2s, transform .15s var(--ease-out); }
.nd-specs__item:hover { border-color: rgba(var(--ink-rgb), .45); }
.nd-specs__item:active { transform: scale(.99); }
.nd-specs__label { font-weight: 600; font-size: var(--fs-m); }
.nd-specs__note { color: var(--text-2); font-size: var(--fs-s); line-height: 1.6; }
.nd-specs__arrow { position: absolute; right: 20px; top: 20px; color: var(--text-3); transition: transform .2s var(--ease-out); }
.nd-specs__item:hover .nd-specs__arrow { transform: translateX(3px); color: var(--text); }
'''
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
if '.nd-specs__grid' not in t: p.write_text(t + css)
_SPECS = {
    'product.quad-cortex.json': [('マニュアル', 'すべての機能と操作方法', '/pages/quad-cortex-manual'), ('サポート', 'ダウンロード、デバイス一覧、お問い合わせ', '/pages/support')],
    'product.quad-cortex-mini.json': [('マニュアル', 'すべての機能と操作方法', '/pages/quad-cortex-mini-manual'), ('サポート', 'ダウンロード、デバイス一覧、お問い合わせ', '/pages/support')],
}
for name, cards in _SPECS.items():
    p = THEME / 'templates' / name; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
    j = json.loads(t[len(head):])
    for sec in j['sections'].values():
        if sec['type'] == 'nd-specs' and len(sec.get('blocks', {})) < 3:
            sec['blocks'] = {f'card_{i}': {'type': 'card', 'settings': {'label': l, 'note': n, 'url': u}} for i, (l, n, u) in enumerate(cards)}
            sec['block_order'] = list(sec['blocks']); sec['settings']['band'] = ''
    p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
p = THEME / 'templates/product.nano-cortex.json'; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
j = json.loads(t[len(head):])
for sec in j['sections'].values():
    if sec['type'] == 'nd-specs':
        bl = sec['blocks']
        for k, v in bl.items():
            st = v['settings']
            if st.get('label') == '詳細を見る': st['label'] = 'よくある質問'; st['note'] = 'Nano Cortex のすべての質問と回答'
            elif st.get('label') == 'ハードウェア仕様': st.setdefault('note', '入出力・電源・サイズ・重量')
            elif st.get('label') == 'マニュアル': st.setdefault('note', 'すべての機能と操作方法')
        if 'support' not in bl:
            bl['support'] = {'type': 'card', 'settings': {'label': 'サポート', 'note': 'ダウンロード、デバイス一覧、お問い合わせ', 'url': '/pages/support'}}; sec['block_order'].append('support')
        sec['settings']['band'] = ''
p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
# collapse the trial button if an older run nested it
p = THEME / 'snippets/nd-trial-panel.liquid'; t = p.read_text()
_one = "{%- if url contains '://' -%}<a class=\"btn btn--primary btn--nochev\" href=\"{{ url }}\" target=\"_blank\" rel=\"noopener\">{{ label }}</a>{%- else -%}<a class=\"btn btn--primary btn--nochev\" href=\"{{ url }}\" download>{{ label }}</a>{%- endif -%}"
t2 = re.sub(r"(\{%- if url contains '://' -%\}<a class=\"btn btn--primary btn--nochev\" href=\"\{\{ url \}\}\" target=\"_blank\" rel=\"noopener\">\{\{ label \}\}</a>\{%- else -%\})+<a class=\"btn btn--primary btn--nochev\" href=\"\{\{ url \}\}\" download>\{\{ label \}\}</a>(\{%- endif -%\})+", lambda m: _one, t)
if t2 != t: p.write_text(t2)
print('round 46 ok')
# round 46b: manual scripts find their own section (the jump-button script sits between, so "previous element" was wrong → TOC script crashed)
p = THEME / 'sections/nd-manual.liquid'; t = p.read_text()
t = t.replace("var sec = document.currentScript.previousElementSibling, box", "var sec = document.querySelector('[data-manual]'), box")
t = t.replace("    const root = document.currentScript.previousElementSibling;", "    const root = document.querySelector('[data-manual]');")
p.write_text(t)
print('round 46b ok')
# round 47: PSU pages follow the live store (Dec 2026): new titles; the mini PSU text no longer claims it powers a Quad Cortex /
#           Nano Cortex (it is 12V/1.25A — the old placeholder text was copied from the Quad Cortex PSU page)
for name, old_t, new_t, old_s, new_s in (
    ('product.mini-psu.json', 'Quad Cortex mini 電源アダプター（PSU）', 'Quad Cortex mini 用電源アダプター（PSU）',
     'Quad Cortex mini用電源アダプターです。Quad Cortex・Nano Cortexでもご使用いただけます。', 'Quad Cortex mini 用の純正電源アダプターです。ロック式DC端子を採用し、AC 100-240V の入力電圧に対応しています。'),
    ('product.psu.json', '電源アダプター（PSU）', 'Quad Cortex 用電源アダプター（PSU）', None, None)):
    p = THEME / 'templates' / name; t = p.read_text()
    t = t.replace(f'"title": "{old_t}"', f'"title": "{new_t}"')
    if old_s: t = t.replace(old_s, new_s)
    p.write_text(t)
print('round 47 ok')
# round 48: mini PSU (on sale Dec 2026). The PSU type picker no longer says both adapters power every unit — the live store says
#           only the Quad Cortex PSU (12V/3A) also works with Nano Cortex / Quad Cortex mini. The mini PSU joins the
#           accessories menu and the accessory page.
_OLD_SUB = 'どちらの電源アダプターも Quad Cortex・Quad Cortex mini・Nano Cortex でご使用いただけます。'
_NEW_SUB = 'Quad Cortex 用電源アダプターは、Nano Cortex・Quad Cortex mini でもご使用いただけます。'
for name in ('product.psu.json', 'product.mini-psu.json'):
    p = THEME / 'templates' / name; t = p.read_text()
    if _OLD_SUB in t: p.write_text(t.replace(_OLD_SUB, _NEW_SUB))
p = THEME / 'sections/header-group.json'; t = p.read_text()
_old = 'Gig Case|/products/gig-case\\n電源アダプター（PSU）|/products/quad-cortex-psu"'
_new = 'Gig Case|/products/gig-case\\nQuad Cortex 用電源アダプター（PSU）|/products/quad-cortex-psu\\nQuad Cortex mini 用電源アダプター（PSU）|/products/quad-cortex-mini-psu"'
if _old in t: p.write_text(t.replace(_old, _new))
p = THEME / 'templates/page.accessory.json'; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
j = json.loads(t[len(head):]); sec = j['sections'].get('multicolumn_lez77y')  # gone since round 57e (product grid)
if sec and 'column_2' not in sec['blocks']:
    sec['blocks']['column_1']['settings']['title'] = 'Quad Cortex 用電源アダプター（PSU）'
    sec['blocks']['column_2'] = {'type': 'column', 'settings': {
        'image_url': 'https://cdn.shopify.com/s/files/1/0747/8109/8202/files/Quad-Cortex-mini-PSU-4.jpg?v=1796277116',
        'title': 'Quad Cortex mini 用電源アダプター（PSU）', 'link_label': '詳しく見る', 'link_url': '/products/quad-cortex-mini-psu'}}
    sec['block_order'].append('column_2'); sec['settings']['columns'] = 3
    p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
print('round 48 ok')
# round 48b: Nano add-on note only says what the support F.A.Q. says (USB-C 5V-1.5A power via the included cable; the Quad Cortex PSU works)
p = THEME / 'templates/product.nano-cortex.json'; t = p.read_text()
t = t.replace('本体には USB-C ケーブルが付属します（電源アダプターは付属しません）。USB-C ケーブルからの給電でもご使用いただけます。',
              '付属の USB-C ケーブルで給電できます（USB-C 5V-1.5A）。Quad Cortex 用電源アダプターもご使用いただけます。')
p.write_text(t)
print('round 48b ok')
# round 48c: the mini add-on note no longer says a PSU is in the box (not stated anywhere on the live store) — uses the live product line
p = THEME / 'templates/product.quad-cortex-mini.json'; t = p.read_text()
t = t.replace('"acc_note": "本体には電源アダプターが1つ付属します。予備や追加用としてもご購入いただけます。"', '"acc_note": "Quad Cortex mini 用の純正電源アダプターです。"')
p.write_text(t)
print('round 48c ok')
# round 49: long hero titles (e.g. "Quad Cortex mini 用電源アダプター（PSU）") wrap onto two lines; at the display size's .92 line height the
#           Japanese line ran into the Latin one. Titles over 16 characters get a smaller size and normal line height.
p = THEME / 'sections/nd-hero.liquid'; t = p.read_text()
t = t.replace('<h1 class="nd-hero__title">{{ s.title }}</h1>', '<h1 class="nd-hero__title{% if s.title.size > 16 %} nd-hero__title--long{% endif %}">{{ s.title }}</h1>')
p.write_text(t)
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
_css = '\n/* round 49: long hero titles */\n.nd-hero__title.nd-hero__title--long { font-size: calc(var(--fs-display) * .6); line-height: 1.12; text-wrap: balance; }\n'
if 'round 49: long hero titles' not in t: p.write_text(t + _css)
print('round 49 ok')
# round 50: no よくある質問 tile under 資料とサポート — the F.A.Q. section right above already ends with 詳しく見る to the same page
for _n in ('product.nano-cortex.json', 'product.quad-cortex.json', 'product.quad-cortex-mini.json'):
  p = THEME / 'templates' / _n; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
  j = json.loads(t[len(head):]); ch = False
  for sec in j['sections'].values():
    if sec['type'] == 'nd-specs':
        for k in [k for k, v in sec['blocks'].items() if v['settings'].get('label') in ('よくある質問', '詳細を見る')]:
            del sec['blocks'][k]; sec['block_order'].remove(k); ch = True
  if ch: p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
print('round 50 ok')
# round 50b: the add-on note has no default text (the old default said a PSU is always in the box)
p = THEME / 'sections/main-product.liquid'; t = p.read_text()
t = t.replace('"id": "acc_note", "label": "Note", "default": "本体には電源アダプターが付属します。"', '"id": "acc_note", "label": "Note"')
p.write_text(t)
print('round 50b ok')
# round 51: the plugin-set layout (no cart, 「…のページで購入」) switched on whenever a product had two hardware choices. Now that the
#           mini PSU exists, both PSU pages lost their cart. It now applies only to plugin bundles; two ordinary choices show the type picker.
p = THEME / 'sections/main-product.liquid'; t = p.read_text()
t = t.replace("{%- if s.hardware_choices.count > 1 -%}{%- assign info_only = true -%}{%- endif -%}",
              "{%- if s.hardware_choices.count > 1 and s.hardware_choices.first.handle contains 'plugin-bundle' -%}{%- assign info_only = true -%}{%- endif -%}")
t = t.replace("      {%- if s.hardware_choices.count == 1 and s.soon_label != blank -%}\n        <hr>",
              "      {%- assign show_hw = false -%}{%- if s.hardware_choices.count > 1 -%}{%- assign show_hw = true -%}{%- elsif s.hardware_choices.count == 1 and s.soon_label != blank -%}{%- assign show_hw = true -%}{%- endif -%}\n      {%- if show_hw -%}\n        <hr>")
p.write_text(t)
print('round 51 ok')
# round 51b: plugin-set buy buttons may wrap on phones (「Quad Cortex mini のページで購入 ¥…」 pushed the page 38px wider than the screen)
p = THEME / 'assets/nd-product.css'; t = p.read_text()
_css = '\n/* round 51b: buy column never wider than the screen */\n.pdp > * { min-width: 0; }\n.bundle-go__btn { white-space: normal; height: auto; min-height: 48px; padding-top: 10px; padding-bottom: 10px; text-align: left; line-height: 1.35; }\n.bundle-go__btn .yen { white-space: nowrap; }\n'
if 'round 51b: buy column' not in t: p.write_text(t + _css)
print('round 51b ok')
# round 52: no check marks — the 送料無料 / 返品 / 保証 lines under the cart become one plain row separated by thin lines
p = THEME / 'assets/nd-product.css'; t = p.read_text()
_css = '\n/* round 52: trust row without check marks */\n.trust { display: flex; flex-wrap: wrap; gap: 4px 0; }\n.trust li { display: inline; }\n.trust li::before { content: none; }\n.trust li + li::before { content: ""; display: inline-block; width: 1px; height: .9em; background: var(--line-2); margin: 0 12px; vertical-align: -1px; }\n'
if 'round 52: trust row' not in t: p.write_text(t + _css)
print('round 52 ok')
# round 52b: the single-choice type picker (Quad Cortex / mini, PSU type) marks the current item with a radio dot, not a tick
p = THEME / 'assets/nd-product.css'; t = p.read_text()
_css = '\n/* round 52b: type picker radio dot */\n.plug--link[aria-current="page"] .plug__tick { background: radial-gradient(circle, var(--paper) 0 5px, transparent 5.5px) !important; border-color: var(--paper); }\n'
if 'round 52b: type picker radio dot' not in t: p.write_text(t + _css)
print('round 52b ok')
# round 52c: Quad Cortex PSU page — the picker line repeated the description right above it
p = THEME / 'templates/product.psu.json'; t = p.read_text()
t = t.replace('"hardware_sub": "Quad Cortex 用電源アダプターは、Nano Cortex・Quad Cortex mini でもご使用いただけます。"', '"hardware_sub": ""')
p.write_text(t)
print('round 52c ok')
p = THEME / 'sections/main-product.liquid'; t = p.read_text()
t = t.replace('          <p class="buy__sub">{{ s.hardware_sub }}</p>', '          {%- if s.hardware_sub != blank -%}<p class="buy__sub">{{ s.hardware_sub }}</p>{%- endif -%}')
p.write_text(t)
print('round 52d ok')
# round 53: plugin pages pointed at images in an old live theme (…/t/23/assets/…) that Shopify no longer serves (404). The images
#           now ship in the theme (assets/pl-*.webp, resized from the live store's current copies, 80–280 KB instead of 2–7 MB).
#           nd-media accepts a bare asset file name. The background video cannot ship in a theme, so it points at the live store's
#           current copy (theme 42) — move it to Content → Files before launch (see install guide).
_PL = ['jmx-overview-all-clean', 'jmx-system-requirements-3', 'misha-system-requirements', 'petrucci-system-requirements', 'rabea-system-requirements', 'thx-system-requirements']
for _n in _PL: assert (THEME / 'assets' / f'pl-{_n}.webp').exists(), f'missing assets/pl-{_n}.webp'
p = THEME / 'snippets/nd-media.liquid'; t = p.read_text()
_old = "  {%- assign _u = url | split: '?' | first -%}\n  {%- if _u contains 'cdn.shopify.com'"
_new = ("  {%- assign _u = url | split: '?' | first -%}\n  {%- assign _asset = true -%}{%- if _u contains '/' -%}{%- assign _asset = false -%}{%- endif -%}\n"
        "  {%- if _asset -%}\n    <img src=\"{{ _u | asset_url }}\" width=\"{{ _w }}\" height=\"{{ _h }}\" alt=\"{{ _alt | escape }}\" loading=\"{{ _loading }}\" decoding=\"async\"{% if class %} class=\"{{ class }}\"{% endif %}>\n"
        "  {%- elsif _u contains 'cdn.shopify.com'")
if _old in t: p.write_text(t.replace(_old, _new))
for f in (THEME / 'templates').glob('*.json'):
    t = f.read_text(); t2 = re.sub(r'https://cdn\.shopify\.com/s/files/1/0747/8109/8202/t/23/assets/([a-z0-9-]+)\.(?:webp|png)\?v=\d+', lambda m: f'pl-{m.group(1)}.webp' if m.group(1) in _PL else m.group(0), t)
    t2 = t2.replace('https://cdn.shopify.com/s/files/1/0747/8109/8202/t/23/assets/jmx-bg-video.mp4?v=1788765617', 'https://cdn.shopify.com/s/files/1/0747/8109/8202/t/42/assets/jmx-bg-video.mp4')
    if t2 != t: f.write_text(t2)
print('round 53 ok')
# round 53b: product eyebrow (「Neural DSP ／ Quad Cortex 用電源アダプター（PSU）」) wraps in balanced lines, no lone 「プター（PSU）」
p = THEME / 'assets/nd-product.css'; t = p.read_text()
if 'round 53b' not in t: p.write_text(t + '\n/* round 53b */\n.buy .chapter__eyebrow { text-wrap: balance; }\n')
print('round 53b ok')
# round 54: the user confirmed (2026-12-08) that the Quad Cortex mini ships with a PSU; the PSU sold here is a spare/extra
p = THEME / 'templates/product.quad-cortex-mini.json'; t = p.read_text()
t = t.replace('"acc_note": "Quad Cortex mini 用の純正電源アダプターです。"', '"acc_note": "本体には電源アダプターが1つ付属します。予備や追加用としてもご購入いただけます。"')
p.write_text(t)
p = THEME / 'templates/product.mini-psu.json'; t = p.read_text()
_s = 'Quad Cortex mini 用の純正電源アダプターです。ロック式DC端子を採用し、AC 100-240V の入力電圧に対応しています。'
if _s in t: p.write_text(t.replace(_s, _s + '本体にも1つ付属しています。予備や追加用にどうぞ。'))
print('round 54 ok')
# round 55 (user, 2026-12-08):
#  a) homepage 00–04 buttons could not be clicked — the chapter-copy layer ignores the pointer (pointer-events: none) and the
#     stepper inherited it, so clicks fell through to the 3D canvas
#  b) chapter text flashed past: it was fully visible at one exact scroll point and gone within a third of a screen. Each chapter
#     now stays fully visible for ~2/3 of its stretch, and the story is longer (480svh → 640svh ≈ 1.1 screens per chapter)
#  c) every hardware product uses the Gig Case photo gallery (large photo, arrows, thumbnails) with the full retail photo set
#     from Neural (Quad Cortex 1–5, mini 1–4, Nano 1–5; assets/*-photo-N.webp), front photo first
p = THEME / 'assets/nd-qc3d.css'; t = p.read_text()
t = t.replace('.qc3d { position: relative; height: 480svh;', '.qc3d { position: relative; height: 640svh;').replace('  .qc3d { height: 440svh; }', '  .qc3d { height: 600svh; }')
if 'round 55a' not in t: t += '\n/* round 55a: the stepper takes clicks (its parent layer passes the pointer through to the 3D) */\n.qc3d__nav, .qc3d__nav button { pointer-events: auto; }\n'
p.write_text(t)
p = THEME / 'assets/nd-3d.js'; t = p.read_text()
t = t.replace("c.style.opacity = Math.max(0, Math.min(1, 1 - Math.abs(p - i) * 2.4));\n      c.style.transform = `translateY(${(i - p) * 36}px)`;",
              "c.style.opacity = Math.max(0, Math.min(1, (0.5 - Math.abs(p - i)) / 0.18)); // fully visible for |p−i| < 0.32, gone at 0.5\n      c.style.transform = `translateY(${(i - p) * 24}px)`;")
p.write_text(t)
_GAL = {'product.quad-cortex.json': 'qc-photo-1.webp,qc-photo-2.webp,qc-photo-3.webp,qc-photo-4.webp,qc-photo-5.webp',
        'product.quad-cortex-mini.json': 'mini-photo-2.webp,mini-photo-1.webp,mini-photo-3.webp,mini-photo-4.webp',
        'product.nano-cortex.json': 'nano-photo-1.webp,nano-photo-2.webp,nano-photo-3.webp,nano-photo-4.webp,nano-photo-5.webp'}
for name, photos in _GAL.items():
    for ph in photos.split(','): assert (THEME / 'assets' / ph).exists(), ph
    p = THEME / 'templates' / name; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
    j = json.loads(t[len(head):]); st = j['sections']['main']['settings']
    if st.get('media_mode') == '3d' or st.get('photo_assets') != photos:
        st['media_mode'] = 'gallery'; st['photo_assets'] = photos
        p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
print('round 55 ok')
# round 55d: gallery thumbnails stay in one row (6 photos wrapped onto two rows on phones); extra ones swipe sideways
p = THEME / 'assets/nd-product.css'; t = p.read_text()
t = re.sub(r'\n/\* round 55d \*/[\s\S]*$', '', t)
if True: p.write_text(t + '\n/* round 55d */\n.gallery__thumbs { display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; scroll-snap-type: x proximity; padding: 3px; margin: -3px; }\n.gallery__thumbs::-webkit-scrollbar { display: none; }\n.gallery__thumbs button { flex: 0 0 calc((100% - 32px) / 5); scroll-snap-align: start; }\n@media (max-width: 760px) { .gallery__thumbs button { flex-basis: calc((100% - 24px) / 4.4); } }\n')
print('round 55d ok')
# round 56a: すべての質問を見る did nothing — since round 41 put it in .nd-faq__actions, "previous element" was no longer the list
p = THEME / 'assets/core.js'; t = p.read_text()
t = t.replace("    const list = btn.previousElementSibling;\n    const more = btn.textContent;", "    const list = btn.closest('section, .nd-faq, [data-faq-wrap]')?.querySelector('[data-faq]') || btn.previousElementSibling;\n    if (!list) return;\n    const more = btn.textContent;")
p.write_text(t)
print('round 56a ok')
# round 56b (user): product heroes show the product facing front, not at an angle — front retail photo, trimmed; widths keep the
#                   real size order (Gig Case ≥ Quad Cortex > mini > Nano)
_FRONT = {'product.quad-cortex.json': ('qc-photo-1.webp', 600), 'product.quad-cortex-mini.json': ('mini-photo-2.webp', 460),
          'product.nano-cortex.json': ('nano-photo-1.webp', 340), 'product.gig-case.json': ('gigcase-hq-front.webp', 600)}
for name, (src, width) in _FRONT.items():
    dst = src.replace('.webp', '-hero.webp')
    if not (THEME / 'assets' / dst).exists(): _trim(THEME / 'assets' / src, THEME / 'assets' / dst)
    p = THEME / 'templates' / name; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
    j = json.loads(t[len(head):]); ch = False
    for sec in j['sections'].values():
        if sec['type'] == 'nd-hero' and (sec['settings'].get('asset_image') != dst or sec['settings'].get('asset_width') != width):
            sec['settings']['asset_image'] = dst; sec['settings']['asset_width'] = width; ch = True
    if ch: p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
print('round 56b ok')
# round 56c (user): manuals go back to the original white page — the manual section is a white band in every site colour, and
#                   line drawings show the original (light) image. The dark copies (man-*-d.webp) stay unused for now.
p = THEME / 'sections/nd-manual.liquid'; t = p.read_text()
t = t.replace('<section class="man" data-manual>', '<section class="man nd-band--light" data-manual>')
p.write_text(t)
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
if 'round 56c' not in t:
    t += ('\n/* round 56c: manuals on white */\n.man.nd-band--light { padding-bottom: 1px; }\n'
          'html .nd-band--light .man-fig--line .man-img--light { display: block; }\nhtml .nd-band--light .man-fig--line .man-img--dark { display: none; }\n'
          '.man.nd-band--light .man-toc__box { background: #fff; }\n')
    p.write_text(t)
print('round 56c ok')
# round 56d (user): plugin cards' セットを見る → 詳しく見る, opening the plugin page at its explanation (#details), not the buy box.
#                   The plugin-set page's own 詳しく見る pointed at #BundleDetails-…, which did not exist — both now use #details,
#                   an anchor at the end of the product section (= where the plugin explanation starts).
p = THEME / 'sections/main-product.liquid'; t = p.read_text()
t = t.replace('href="#BundleDetails-{{ section.id }}" data-bundle-more', 'href="#details" data-bundle-more')
if 'id="details"' not in t:
    t = t.replace('<script type="module" src="{{ \'nd-product.js\' | asset_url }}"></script>', '{%- if s.hardware_choices.count > 1 and s.hardware_choices.first.handle contains \'plugin-bundle\' -%}<div id="details" class="pdp-details-anchor"></div>{%- endif -%}\n<script type="module" src="{{ \'nd-product.js\' | asset_url }}"></script>', 1)
p.write_text(t)
p = THEME / 'sections/nd-plugin-discovery.liquid'; t = p.read_text()
t = t.replace('<a class="btn btn--primary" href="{{ bp.url }}">{{ s.details_label }}</a>', '<a class="btn btn--primary" href="{{ bp.url }}#details">{{ s.details_label }}</a>')
t = t.replace('"default": "セットを見る", "info": "Plugins are sold with a Quad Cortex or Quad Cortex mini, so this opens the plugin page where the hardware is chosen."',
              '"default": "詳しく見る", "info": "Opens the plugin page at its explanation (#details)."')
p.write_text(t)
for f in (THEME / 'templates').glob('*.json'):
    t = f.read_text()
    if '"details_label": "セットを見る"' in t: f.write_text(t.replace('"details_label": "セットを見る"', '"details_label": "詳しく見る"'))
p = THEME / 'assets/nd-product.css'; t = p.read_text()
if 'round 56d' not in t: p.write_text(t + '\n/* round 56d */\n.pdp-details-anchor { scroll-margin-top: 72px; height: 0; }\n')
print('round 56d ok')
# round 57 (user: "still looks AI-generated, find the problems yourself"): design-polish pass. Everything visual lives in one
#   file, assets/nd-polish.css, rewritten whole on every run and loaded last, so it can be read (and removed) in one place.
p = THEME / 'layout/theme.liquid'; t = p.read_text()
if 'nd-polish.css' not in t:
    t = t.replace("  <script type=\"importmap\">", "  {{ 'nd-polish.css' | asset_url | stylesheet_tag }}\n  <script type=\"importmap\">", 1)
    p.write_text(t)
# 57a homepage story: the model holds still at each chapter and turns only between them (middle half of each step), so a
#     chapter's text is never read over a moving model — before, 04's price and awards sat on top of the turning unit.
#     The text keeps its own timing (fully visible within 0.32 of its chapter), which the user asked for (round 55b).
p = THEME / 'assets/nd-3d.js'; t = p.read_text()
if 'const hold = (x)' not in t:
    t = t.replace("    const p = held ? n : raw; view?.setProgress(p);",
                  "    const p = held ? n : raw; view?.setProgress(hold(p));", 1)
    t = t.replace("  const update = () => {\n    const raw = progress()",
                  "  const hold = (x) => { const i = Math.floor(x), f = x - i; return i + Math.max(0, Math.min(1, (f - 0.25) / 0.5)); };\n  const update = () => {\n    const raw = progress()", 1)
# 57b the floating buy pill belongs to the 3D story only — further down it covered headings (top-right on phones)
t = t.replace("const buyToggle = () => document.body.classList.toggle('show-buy', scrollY > innerHeight * 0.45 && cur.dataset.kind !== 'campaign');",
              "const buyToggle = () => document.body.classList.toggle('show-buy', scrollY > innerHeight * 0.45 && sec.getBoundingClientRect().bottom > innerHeight * 0.75 && cur.dataset.kind !== 'campaign');")
# 57c screen 03 (inputs/outputs list): camera a little further back and the unit further right, clear of the list
for old, new in [("{ pos: [3.1, 1.8, -5.2], tgt: [0, 0.22, -0.6], ox: -0.21 }", "{ pos: [3.6, 2.1, -6.0], tgt: [0, 0.22, -0.6], ox: -0.27 }"),
                 ("{ pos: [2.9, 1.8, -5.2], tgt: [0, 0.3, -0.3], ox: -0.22 }", "{ pos: [3.35, 2.1, -6.0], tgt: [0, 0.3, -0.3], ox: -0.27 }"),
                 ("{ pos: [3.0, 2.2, -5.8], tgt: [0, 0.5, -0.3], ox: -0.22 }", "{ pos: [3.45, 2.5, -6.6], tgt: [0, 0.5, -0.3], ox: -0.27 }")]:
    t = t.replace(old, new)
p.write_text(t)
# 57d plugin list: the same two-line compatibility note was printed under all 12 plugins — now once, under the intro
p = THEME / 'sections/nd-plugin-discovery.liquid'; t = p.read_text()
_note = "<p class=\"compat-note\">Quad Cortex ／ Quad Cortex mini {{ s.compat_word | default: '対応' }}{%- if s.bundle_only_label != blank -%}・{{ s.bundle_only_label }}{%- endif -%}<br>Nano Cortex {{ s.not_supported }}{%- if s.bundle_only_note != blank -%}・{{ s.bundle_only_note }}{%- endif -%}</p>"
if '            ' + _note + '\n' in t:
    t = t.replace('            ' + _note + '\n', '')
    t = t.replace("      {%- if s.body != blank -%}<div class=\"nd-prose\">{{ s.body }}</div>{%- endif -%}\n    </header>",
                  "      {%- if s.body != blank -%}<div class=\"nd-prose\">{{ s.body }}</div>{%- endif -%}\n      " + _note.replace('class="compat-note"', 'class="compat-note compat-note--once"') + "\n    </header>", 1)
    p.write_text(t)
print('round 57 ok')
# round 57 css: tools/nd-polish.css → assets/nd-polish.css (whole file)
_pol = (Path(__file__).parent / 'nd-polish.css').read_text()
p = THEME / 'assets/nd-polish.css'
if not p.exists() or p.read_text() != _pol: p.write_text(_pol)
print('round 57 css ok')
# round 57e Accessory page: three link tiles on white photos, no prices → the same product cards as the collection pages
p = THEME / 'sections/nd-product-grid.liquid'; _pg = (Path(__file__).parent / 'nd-product-grid.liquid').read_text()
if not p.exists() or p.read_text() != _pg: p.write_text(_pg)
p = THEME / 'templates/page.accessory.json'; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
j = json.loads(t[len(head):])
if 'multicolumn_lez77y' in j['sections']:
    j['sections'] = {'main': j['sections']['main'], 'accessory_grid': {'type': 'nd-product-grid', 'settings': {'products': ['gig-case', 'quad-cortex-psu', 'quad-cortex-mini-psu']}}}
    j['order'] = ['main', 'accessory_grid']
    p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
# 57f contact form: 必須 sits on the label line (the label is a grid, so the mark had dropped onto its own row)
p = THEME / 'sections/contact-form.liquid'; t = p.read_text()
t = t.replace("<label>{{ 'contact.name' | t }}<input", "<label><span>{{ 'contact.name' | t }}</span><input")
t = t.replace("<label>{{ 'contact.email' | t }} <span class=\"badge badge--req\">{{ 'general.required' | t }}</span><input", "<label><span>{{ 'contact.email' | t }}<span class=\"badge badge--req\">{{ 'general.required' | t }}</span></span><input")
t = t.replace("<label>{{ 'contact.phone' | t }}<input", "<label><span>{{ 'contact.phone' | t }}</span><input")
t = t.replace("<label>{{ 'contact.message' | t }} <span class=\"badge badge--req\">{{ 'general.required' | t }}</span><textarea", "<label><span>{{ 'contact.message' | t }}<span class=\"badge badge--req\">{{ 'general.required' | t }}</span></span><textarea")
p.write_text(t)
print('round 57e-f ok')
# 57g support list: the three お買い物ガイド links all opened the top of the same page — each now lands on its own topic
p = THEME / 'templates/page.shopping-guide.json'; t = p.read_text(); m = re.match(r'\s*/\*[\s\S]*?\*/', t); head = m.group(0) if m else ''
j = json.loads(t[len(head):]); ch = False
for key, anchor in (('collapsible_content_upwnpm', 'order'), ('collapsible_content_6h96qt', 'payment'), ('collapsible_content_nzb8tf', 'shipping')):
    sec = j['sections'].get(key)
    if sec and sec['settings'].get('anchor') != anchor: sec['settings']['anchor'] = anchor; ch = True
if ch: p.write_text(head + ('\n' if head else '') + json.dumps(j, ensure_ascii=False, indent=2))
p = THEME / 'snippets/nd-support-index.liquid'; t = p.read_text()
for label, anchor in (('配送・送料について', 'shipping'), ('ご注文について', 'order'), ('お支払い方法について', 'payment')):
    t = t.replace(f'<a href="/pages/shopping-guide" data-sup-key="/pages/shopping-guide">{label}</a>', f'<a href="/pages/shopping-guide#{anchor}" data-sup-key="/pages/shopping-guide">{label}</a>')
p.write_text(t)
print('round 57g ok')
# 57h layout shift: nd-media gave every linked image 1600×1000, so sections grew or shrank by up to 500px as images loaded
#     (9 pages). snippets/nd-img-size.liquid holds the measured sizes; nd-media uses them when no size is passed.
p = THEME / 'snippets/nd-img-size.liquid'; _is = (Path(__file__).parent / 'nd-img-size.liquid').read_text()
if not p.exists() or p.read_text() != _is: p.write_text(_is)
p = THEME / 'snippets/nd-media.liquid'; t = p.read_text()
if "render 'nd-img-size'" not in t:
    t = t.replace("  {%- assign _u = url | split: '?' | first -%}\n",
                  "  {%- assign _u = url | split: '?' | first -%}\n"
                  "  {%- assign _k = _u -%}{%- if _u contains '/assets/' -%}{%- assign _k = _u | split: '/' | last -%}{%- endif -%}\n"
                  "  {%- if h == blank -%}{%- capture _dims -%}{%- render 'nd-img-size', u: _k -%}{%- endcapture -%}{%- assign _dims = _dims | strip -%}"
                  "{%- if _dims != blank -%}{%- assign _d = _dims | split: ' ' -%}{%- assign _w = _d[0] -%}{%- assign _h = _d[1] -%}{%- endif -%}{%- endif -%}\n", 1)
    p.write_text(t)
print('round 57h ok')
# 57i numbered diagrams (rear panel / top view with pins) had no size at all → the measured size from nd-img-size
p = THEME / 'sections/nd-numbered.liquid'; t = p.read_text()
_old = '<img src="{{ section.settings.image_asset | asset_url }}" alt="{{ section.settings.heading | escape }}" loading="lazy">'
if _old in t:
    t = t.replace(_old, "{%- capture _dims -%}{%- render 'nd-img-size', u: section.settings.image_asset -%}{%- endcapture -%}{%- assign _d = _dims | strip | split: ' ' -%}"
                        '<img src="{{ section.settings.image_asset | asset_url }}" alt="{{ section.settings.heading | escape }}"{% if _d.size == 2 %} width="{{ _d[0] }}" height="{{ _d[1] }}"{% endif %} loading="lazy">')
    p.write_text(t)
print('round 57i ok')
# 57j support article images: their ratio as --r, so CSS can give the width before the image loads (no jump while reading)
def _ratio(m):
    w, h = int(m.group(2)), int(m.group(3))
    return f'{m.group(1)} width="{w}" height="{h}" style="--r: {w / h:.4f}"'
for f in (THEME / 'snippets').glob('nd-support-*.liquid'):
    t = f.read_text()
    n = re.sub(r'(<figure class="sup-fig"><img src="\{\{ \'[^\']+\' \| asset_url \}\}") width="(\d+)" height="(\d+)"(?! style)', _ratio, t)
    if n != t: f.write_text(n)
print('round 57j ok')
# 57k phone framing (portrait only; desktop untouched): screen 00 showed a small unit above a big empty gap and screen 03 cut the
#     unit off at the top. Views can now carry pz (portrait size factor, <1 = bigger) and poy (portrait vertical offset, default .2).
p = THEME / 'assets/nd-3d.js'; t = p.read_text()
if 'const pz =' not in t:
    t = t.replace("    if (portrait) s.radius *= Math.max(1.2, 0.9 / aspect);",
                  "    const pz = (a.pz ?? 1) + ((b.pz ?? 1) - (a.pz ?? 1)) * f;\n    if (portrait) s.radius *= Math.max(1.2, 0.9 / aspect) * (this.mode === 'scroll' ? pz : 1);", 1)
    t = t.replace("    const oy = portrait && this.mode === 'scroll' ? 0.2 : 0;",
                  "    const oy = portrait && this.mode === 'scroll' ? (a.poy ?? 0.2) + ((b.poy ?? 0.2) - (a.poy ?? 0.2)) * f : 0;", 1)
    for old, new in [
        ("{ pos: [-4.6, 4.3, 6.3], tgt: [0, 0.2, 0], ox: -0.15 }", "{ pos: [-4.6, 4.3, 6.3], tgt: [0, 0.2, 0], ox: -0.15, pz: 0.84, poy: 0.17 }"),
        ("{ pos: [3.6, 2.1, -6.0], tgt: [0, 0.22, -0.6], ox: -0.27 }", "{ pos: [3.6, 2.1, -6.0], tgt: [0, 0.22, -0.6], ox: -0.27, pz: 1.3, poy: 0.25 }"),
        ("{ pos: [-4.4, 4.0, 5.6], tgt: [0, 0.25, 0], ox: -0.15 }", "{ pos: [-4.4, 4.0, 5.6], tgt: [0, 0.25, 0], ox: -0.15, pz: 0.86, poy: 0.17 }"),
        ("{ pos: [3.35, 2.1, -6.0], tgt: [0, 0.3, -0.3], ox: -0.27 }", "{ pos: [3.35, 2.1, -6.0], tgt: [0, 0.3, -0.3], ox: -0.27, pz: 1.4, poy: 0.31 }"),
        ("{ pos: [-4.2, 4.4, 5.6], tgt: [0, 0.45, 0], ox: -0.15 }", "{ pos: [-4.2, 4.4, 5.6], tgt: [0, 0.45, 0], ox: -0.15, pz: 0.72, poy: 0.17 }"),
        ("{ pos: [3.45, 2.5, -6.6], tgt: [0, 0.5, -0.3], ox: -0.27 }", "{ pos: [3.45, 2.5, -6.6], tgt: [0, 0.5, -0.3], ox: -0.27, pz: 1.05, poy: 0.15 }")]:
        t = t.replace(old, new)
    p.write_text(t)
print('round 57k ok')
# 58 homepage screen 01/02 framing (desktop and phone): the close-up views put the unit so near the camera that it ran under the
#    00–04 buttons and off the right edge (worst on mini and Nano). Scroll views can carry d (distance factor, >1 = further away).
p = THEME / 'assets/nd-3d.js'; t = p.read_text()
if 'v.d &&' not in t:
    t = t.replace("  if (k !== 1) V.forEach((v) => { v.pos = v.pos.map((p, j) => v.tgt[j] + (p - v.tgt[j]) * k); });",
                  "  if (k !== 1) V.forEach((v) => { v.pos = v.pos.map((p, j) => v.tgt[j] + (p - v.tgt[j]) * k); });\n"
                  "  if (mode !== 'viewer') V.forEach((v) => { if (v.d && v.d !== 1) v.pos = v.pos.map((p, j) => v.tgt[j] + (p - v.tgt[j]) * v.d); });", 1)
    for old, new in [
        ("{ pos: [-0.75, 4.5, 1.95], tgt: [0, 0.45, -0.38], ox: -0.24 }", "{ pos: [-0.75, 4.5, 1.95], tgt: [0, 0.45, -0.38], ox: -0.2, d: 1.55 }"),
        ("{ pos: [3.5, 1.05, 3.5], tgt: [0.1, 0.25, 0.5], ox: -0.15 }", "{ pos: [3.5, 1.05, 3.5], tgt: [0.1, 0.25, 0.5], ox: -0.17, d: 1.45 }"),
        ("{ pos: [-0.6, 5.4, 2.2], tgt: [0, 0.5, -0.05], ox: -0.24 }", "{ pos: [-0.6, 5.4, 2.2], tgt: [0, 0.5, -0.05], ox: -0.2, d: 1.45 }"),
        ("{ pos: [3.4, 2.8, 3.6], tgt: [0.2, 0.35, 0.2], ox: -0.2 }", "{ pos: [3.4, 2.8, 3.6], tgt: [0.2, 0.35, 0.2], ox: -0.18, d: 1.15 }"),
        ("{ pos: [-0.5, 6.4, 2.4], tgt: [0, 0.8, -0.1], ox: -0.24 }", "{ pos: [-0.5, 6.4, 2.4], tgt: [0, 0.8, -0.1], ox: -0.2, d: 1.35 }"),
        ("{ pos: [4.4, 2.0, 4.2], tgt: [0.2, 0.6, 0.4], ox: -0.2 }", "{ pos: [4.4, 2.0, 4.2], tgt: [0.2, 0.6, 0.4], ox: -0.18, d: 1.12 }")]:
        assert old in t, old
        t = t.replace(old, new)
    p.write_text(t)
print('round 58 ok')

# ---- round 59: seasonal themes toned down. Only the strip, a faint background tint and the banner change.
# Buttons, labels, menu line and footer stay as normal. Banner text is always white on a dark fade (banners are dark artwork),
# so light mode no longer washes the banner out.
p = THEME / 'snippets/nd-season-head.liquid'; t = p.read_text()
old = "  html[data-season][data-scheme] { --btn1-bg: var(--s-accent); --btn1-fg: var(--s-ink); --btn1-hover: color-mix(in srgb, var(--s-accent) 86%, #fff); }\n"
if old in t: t = t.replace(old, '')
t = re.sub(r"  html\[data-season\]\[data-scheme=\"dark\"\]:not\(\[data-season=\"custom\"\]\) \{ --dk-040405:.*?\n", '', t)
old = 'html[data-season][data-scheme="dark"]:not([data-season="custom"]) { --bg: var(--s-bg); --bg-rgb: var(--s-bg-rgb); }'
if old in t: t = t.replace(old, 'html[data-season][data-scheme="dark"]:not([data-season="custom"]) { --bg: color-mix(in srgb, var(--s-bg) 45%, #050506); }')
t = t.replace('{ --bg: color-mix(in srgb, var(--s-accent) 5%, #fff); }', '{ --bg: color-mix(in srgb, var(--s-accent) 2%, #fff); }')
t = t.replace("  What it changes: strip above the menu, a slight background tint, main (購入する) buttons, eyebrow labels,\n  the active menu underline and a hairline above the footer; plus the homepage banner (sections/nd-campaign).",
              "  What it changes: the strip above the menu, a faint background tint, and the homepage banner (sections/nd-campaign).\n  Buttons, labels, menus and everything else stay exactly as normal.")
p.write_text(t)
assert '--btn1-bg: var(--s-accent)' not in t and '--dk-040405' not in t

p = THEME / 'assets/nd-base.css'; t = p.read_text()
for old in ['html[data-season] .eyebrow { color: var(--s-text); }\n',
            'html[data-season] .site-header a[aria-current="page"] { box-shadow: inset 0 -1px 0 var(--s-text); }\n',
            'html[data-season] .site-footer { border-top: 1px solid color-mix(in srgb, var(--s-accent) 40%, transparent); }\n']:
    t = t.replace(old, '')
old = '.nd-sban.has-text .nd-sban__media::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(var(--bg-rgb), .72), rgba(var(--bg-rgb), 0) 62%); pointer-events: none; }'
if old in t:
    t = t.replace(old, '.nd-sban.has-text .nd-sban__media::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(0,0,0,.55), rgba(0,0,0,0) 60%); pointer-events: none; }\n'
        '.nd-sban__copy { --text-hi: #fff; --text-2: rgba(255,255,255,.72); --btn1-bg: #fff; --btn1-fg: #0b0b0b; --btn1-hover: #e6e6e6; color: #fff; }\n'
        '.nd-sban__copy .eyebrow { color: rgba(255,255,255,.72); }')
t = t.replace('background: linear-gradient(0deg, rgba(var(--bg-rgb), .8), rgba(var(--bg-rgb), 0) 55%); }', 'background: linear-gradient(0deg, rgba(0,0,0,.6), rgba(0,0,0,0) 55%); }')
p.write_text(t)
assert 'html[data-season] .eyebrow' not in t and 'rgba(0,0,0,.55), rgba(0,0,0,0) 60%' in t

# preview example banners are all stills now (no animated snow/petals/fireworks)
p = THEME / 'snippets/nd-season-strip.liquid'; t = p.read_text()
t = t.replace("vid = { hatsuuri: 1, sakura: 1, hanabi: 1, yearend: 1 }[s];", "vid = false;")
t = t.replace("(vid ? '.mp4' : '.jpg');", "(vid ? '.mp4' : '.jpg') + '?v=59';")
p.write_text(t)
assert 'vid = false;' in t and re.search(r"'\?v=\d+';", t)
print('round 59 ok')

# ---- round 60: tighter camera depth range. With 0.1–100, iPad GPUs lacked depth precision and drew the inside of the
# Nano jack sockets as hollow tubes. The model is 3 units wide and the camera stays 3+ units away, so 0.5–40 is safe.
# Camera only; materials, lighting and tone mapping untouched.
p = THEME / 'assets/nd-3d.js'; t = p.read_text()
if 'PerspectiveCamera(30, 1, 0.1, 100)' in t:
    t = t.replace('PerspectiveCamera(30, 1, 0.1, 100)', 'PerspectiveCamera(30, 1, 0.5, 40)', 1)
    p.write_text(t)
assert 'PerspectiveCamera(30, 1, 0.5, 40)' in t
print('round 60 ok')

# ---- round 61: the campaign artwork is the BACKGROUND of the homepage's first screen (behind the 3D product and text),
# not a separate banner block above it. It fades out as visitors scroll to screen 01. While it shows, the hero text uses
# the dark-scheme colours so it stays readable on the artwork in light mode too. Section file: tools/rounds/nd-campaign-61.liquid
src = (Path(__file__).parent / 'rounds/nd-campaign-61.liquid').read_text()
(THEME / 'sections/nd-campaign.liquid').write_text(src)
p = THEME / 'assets/nd-base.css'; t = p.read_text()
MARK = '/* campaign background (round 61) */'
css = MARK + '''
.nd-sbg { position: absolute; inset: 0; z-index: 0; pointer-events: none; transition: opacity .15s linear; }
.nd-sbg .nd-sban__media { position: absolute; inset: 0; aspect-ratio: auto; max-height: none; }
.nd-sbg .nd-sban__media > img, .nd-sbg .nd-sban__media > video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }
.nd-sbg::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(0,0,0,.45), rgba(0,0,0,0) 55%); }
.nd-sbg .nd-sban__m { display: none !important; }
@media (max-width: 749px) {
  .nd-sbg:not(.nd-sbg--one) .nd-sban__d, .nd-sbg .nd-sban__guide .nd-sban__d { display: none !important; }
  .nd-sbg:not(.nd-sbg--one) .nd-sban__m, .nd-sbg .nd-sban__guide .nd-sban__m { display: block !important; }
  .nd-sbg::after { background: linear-gradient(0deg, rgba(0,0,0,.55), rgba(0,0,0,0) 60%); }
}
.qc3d__sticky :is(.chapter, .chapter *, .qc3d__hint, .qc3d__nav button) { transition-property: color, background-color, border-color, opacity, transform, translate; }
.qc3d.sbg-on .qc3d__sticky {
  --bg: #0a0b0c; --bg-raised: #111315; --bg-panel: #16181b; --bg-inset: #0d0e10; --line: #262a2e; --line-strong: #3a3f45; --line-2: rgba(239, 235, 228, 0.18);
  --text: #f3f2ef; --text-2: #b9bcc0; --text-3: #868b91; --text-hi: #fff; --accent: #ffffff; --accent-soft: rgba(255, 255, 255, 0.1);
  --paper: #efebe4; --on-paper: #0b0b0b; --ink-rgb: 239, 235, 228; --bg-rgb: 10, 11, 12;
  --btn1-bg: #fff; --btn1-fg: #0b0b0b; --btn1-hover: #e9e9e9; --btn2-bg: #55585b; --btn2-fg: #fff; --btn2-hover: #64686b; color: var(--text);
}
'''
if MARK not in t:
    t = t.rstrip() + '\n\n' + css
    p.write_text(t)
assert MARK in t

# preview-only example backgrounds: full-screen sizes, cache version bumped
p = THEME / 'snippets/nd-season-strip.liquid'; t = p.read_text()
t = t.replace("+ '?v=59';", "+ '?v=61';")
t = t.replace("if (!media || !css || (!media.querySelector('.nd-sban__guide') && !media.dataset.pv)) return;",
              "if (!media || !css || media.dataset.pv === s || media.querySelector('template')) return;")
t = t.replace("media.dataset.pv = s; media.parentNode.classList.remove('nd-sban--one');", "media.dataset.pv = s; media.parentNode.classList.remove('nd-sbg--one');")
t = t.replace("'<span class=\"nd-sban__sample\">見本（デザイナーが差し替え）</span>'", "''")
p.write_text(t)
assert "'?v=61'" in t and "media.querySelector('template')) return;" in t and "nd-sbg--one" in t
p = THEME / 'templates/index.json'; t = p.read_text()
for k in ['show_text', 'eyebrow', 'heading', 'dates', 'button_label', 'url', 'alt']:
    t = re.sub(r'(\n\s*"campaign_banner": \{\s*"type": "nd-campaign",\s*"settings": \{[^}]*?)\s*"%s": [^,\n}]*,?' % k, r'\1', t)
t = re.sub(r'("campaign_banner": \{\s*"type": "nd-campaign",\s*"settings": \{[^}]*?),(\s*\})', r'\1\2', t)
p.write_text(t)
blk = re.search(r'"campaign_banner": \{.*?\n    \}', t, re.S).group(0)
assert not any('"%s"' % k in blk for k in ['show_text', 'heading', 'button_label']), blk
print('round 61 ok')

# ---- round 62 (user, 2026-12-09): manuals follow the site colour again (dark page in dark mode), but every figure keeps the
# ORIGINAL white image on a white card. The white-line copies (man-*-d.webp) stay unused.
p = THEME / 'sections/nd-manual.liquid'; t = p.read_text()
t = t.replace('<section class="man nd-band--light" data-manual>', '<section class="man" data-manual>')
p.write_text(t)
assert '<section class="man" data-manual>' in t
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
MARK = '/* round 62: manuals follow dark mode, figures stay white */'
if MARK not in t:
    t += ('\n' + MARK + '\n'
          '.man-fig--line .man-img--light { display: block !important; }\n.man-fig--line .man-img--dark { display: none !important; }\n'
          'html:not([data-scheme="light"]) :is(.man-fig, .man-fig--line) { background: #fff; border: 0; }\n')
    p.write_text(t)
print('round 62 ok')

# ---- round 63 (user, 2026-12-09): manual contents list follows the Word outline — every chapter's sections are always listed
# (before, a chapter's sections only appeared once you were reading it, which hid e.g. Neural Capture Version 2).
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
MARK = '/* round 63: manual contents shows every section */'
if MARK not in t:
    t += '\n' + MARK + '\n.man-toc__list ol { display: block; }\n.man-toc__list ol a.is-on, .man-toc__list ol a[aria-current] { color: var(--text-hi); }\n'
    p.write_text(t)
print('round 63 ok')

# ---- round 64 (client, 2026-12-10): the mini's name is a wordmark — "Quad Cortex mini" in IBM Plex Sans, normal case,
# "mini" bold — never the wide display font in capitals. Any big title that reads Quad Cortex mini is rewritten.
p = THEME / 'layout/theme.liquid'; t = p.read_text()
MARK = '<!-- nd-wordmark (round 64) -->'
if MARK not in t:
    js = (MARK + '\n<script>(function(){var re=/^quad\\s*cortex\\s*mini$/i,sel=".display,.buy__title,.nd-hero__title,.headline-en,.chapter__title,h1,h2";'
          'document.querySelectorAll(sel).forEach(function(el){if(el.querySelector("img,svg")||!re.test(el.textContent.replace(/\\s+/g," ").trim()))return;'
          'el.innerHTML="Quad Cortex <b>mini</b>";el.classList.add("nd-wm");});})();</script>\n')
    t = t.replace('</body>', js + '</body>', 1)
    p.write_text(t)
assert MARK in t
p = THEME / 'assets/nd-base.css'; t = p.read_text()
MARK = '/* round 64: Quad Cortex mini wordmark */'
if MARK not in t:
    t = t.rstrip() + '\n\n' + MARK + '\n.nd-wm { font-family: var(--font) !important; font-weight: 400 !important; font-stretch: normal !important; font-variation-settings: normal !important; text-transform: none !important; letter-spacing: -0.02em !important; }\n.nd-wm b { font-weight: 700; }\n'
    p.write_text(t)
print('round 64 ok')

# ---- round 65 (user, 2026-12-11): "mini" is always lowercase — also inside titles styled in capitals
# (e.g. QUAD CORTEX mini + ARCHETYPE, QUAD CORTEX mini 用電源アダプター). The word is wrapped in <span class="nd-lc">.
p = THEME / 'layout/theme.liquid'; t = p.read_text()
MARK = '<!-- nd-mini-lowercase (round 65) -->'
if MARK not in t:
    js = (MARK + '\n<script>(function(){var re=/\\bmini\\b/i;document.querySelectorAll("body *:not(script):not(style):not(.nd-wm)").forEach(function(el){'
          'var tt=getComputedStyle(el).textTransform;if(tt!=="uppercase"&&tt!=="capitalize")return;'
          '[].slice.call(el.childNodes).forEach(function(n){if(n.nodeType!==3||!re.test(n.data))return;var f=document.createDocumentFragment();'
          'n.data.split(/(\\bmini\\b)/i).forEach(function(s){if(!s)return;if(re.test(s)&&s.length===4){var sp=document.createElement("span");sp.className="nd-lc";sp.textContent="mini";f.appendChild(sp);}else f.appendChild(document.createTextNode(s));});'
          'el.replaceChild(f,n);});});})();</script>\n')
    t = t.replace('</body>', js + '</body>', 1)
    p.write_text(t)
assert MARK in t
p = THEME / 'assets/nd-base.css'; t = p.read_text()
MARK = '/* round 65: mini stays lowercase */'
if MARK not in t:
    t = t.rstrip() + '\n' + MARK + '\n.nd-lc { text-transform: none !important; }\n'
    p.write_text(t)
print('round 65 ok')

# ---- round 66 (client feedback "Neural JP 网站修改建议 2026-12-10", user: "please follow the photo i sent") ----
import shutil as _sh
R66 = Path(__file__).parent / 'rounds'
# (1) Cory Wong X is also listed under ベース (has a DI box and bass presets)
for name in ('index', 'page.quadcortex-plugin-bundle', 'page.quadcortex-mini-plugin-bundle'):
    head, d = load(name)
    for sec in d['sections'].values():
        for b in (sec.get('blocks') or {}).values():
            st = b.get('settings', {})
            if 'Cory Wong' in st.get('name', '') and 'tones' in st:
                tones = [x for x in st['tones'].split(',') if x]
                if 'bass' not in tones:
                    tones.append('bass')
                st['tones'] = ','.join(tones)
    save(name, head, d)
# (2) the mini's first homepage screen also links to the plugin sounds, like Quad Cortex
head, d = load('index')
for sec in d['sections'].values():
    for b in (sec.get('blocks') or {}).values():
        st = b.get('settings', {})
        if st.get('model') == 'mini' and 'c0_title' in st:
            st['c0_link_label'] = 'プラグインの音を聴く'
            st['c0_link_url'] = '#plugins'
save('index', head, d)
# (4) PSU photos re-cut from the original photos (the old cut-outs had the shiny parts erased);
# (8) Neural Capture V1/V2 cards are neuraldsp.com's static images (no animated icon)
for f in sorted((R66 / 'assets-66').glob('*.webp')):
    _sh.copyfile(f, THEME / 'assets' / f.name)
# (5) no 3-year warranty badge on the Gig Case and the PSUs for now
for name in ('product.gig-case', 'product.psu', 'product.mini-psu'):
    head, d = load(name)
    d['sections']['main'].setdefault('settings', {})['badge_3'] = ''
    save(name, head, d)
# (6) manual pages are white only (the colour switch does not apply there)
p = THEME / 'layout/theme.liquid'; t = p.read_text()
MARK = '<!-- nd-manual-light (round 66) -->'
if MARK not in t:
    t = t.replace('</head>', MARK + "\n  {%- if template.suffix contains 'manual' -%}<script>document.documentElement.dataset.scheme='light';document.documentElement.dataset.lockScheme='light';</script>{%- endif -%}\n</head>", 1)
    p.write_text(t)
assert MARK in t
# (8) capture cards: image instead of the drawn card
p = THEME / 'sections/nd-capture-versions.liquid'; t = p.read_text()
if 'nd-capv__img' not in t:
    a = t.index('<div class="nd-capv__card">'); b = t.index('{%- if block.settings.text != blank -%}', a)
    card = t[a:b]
    t = t[:a] + ("{%- if section.settings.static_images != false -%}\n"
                 "          <img class=\"nd-capv__img\" src=\"{{ 'capture-v' | append: ci | append: '.webp' | asset_url }}\" alt=\"{{ block.settings.title | escape }} {{ block.settings.version | escape }} – {{ block.settings.where | escape }}\" width=\"1132\" height=\"620\" loading=\"lazy\">\n"
                 "          {%- else -%}\n          " + card.rstrip() + "\n          {%- endif -%}\n          ") + t[b:]
    t = t.replace('"settings": [', '"settings": [\n    { "type": "checkbox", "id": "static_images", "label": "Use neuraldsp.com card images (capture-v1/2.webp)", "default": true },', 1)
    p.write_text(t)
assert 'nd-capv__img' in t
# (11) "compatible" tag above the plugin name on QC / QC mini + plugin pages
_sh.copyfile(R66 / 'nd-compat-tag.liquid', THEME / 'snippets/nd-compat-tag.liquid')
p = THEME / 'sections/nd-feature.liquid'; t = p.read_text()
if 'nd-compat-tag' not in t:
    t = t.replace('<div class="nd-feature__copy">', '<div class="nd-feature__copy">\n        {%- if product.handle contains \'plugin-bundle\' and s.heading contains \'について\' -%}{%- render \'nd-compat-tag\' -%}{%- endif -%}', 1)
    p.write_text(t)
assert 'nd-compat-tag' in t
# (12) line under the hero buttons on plugin pages: plugins are sold only as a set
p = THEME / 'sections/nd-hero.liquid'; t = p.read_text()
if 'nd-hero__note' not in t:
    t = t.replace('      {%- endif -%}\n    </div>\n  </div>', '      {%- endif -%}\n    </div>\n    {%- if s.note != blank -%}<p class="nd-hero__note">{{ s.note }}</p>{%- endif -%}\n  </div>', 1)
    t = t.replace('"settings": [', '"settings": [\n    { "type": "text", "id": "note", "label": "Small note under the buttons" },', 1)
    p.write_text(t)
assert 'nd-hero__note' in t
NOTE = '※ プラグインは Quad Cortex / Quad Cortex mini とのセット販売のみです。単品ではご購入いただけません。'
for f in sorted(T.glob('product.*.json')):
    head, d = load(f.stem)
    hc = d['sections'].get('main', {}).get('settings', {}).get('hardware_choices') or []
    if not any('plugin-bundle' in h for h in hc):
        continue
    for sec in d['sections'].values():
        if sec['type'] == 'nd-hero':
            sec.setdefault('settings', {})['note'] = NOTE
    save(f.stem, head, d)
# (13) from a QC + plugin page, "Quad Cortex mini のページで購入" opens the QC mini + plugin page (same format), and back;
# the button for the hardware of the page you are on still opens that hardware page with the plugin chosen.
p = THEME / 'sections/main-product.liquid'; t = p.read_text()
OLD = '''            <a class="btn {% if forloop.first %}btn--primary{% else %}btn--outline{% endif %} btn--nochev bundle-go__btn" href="{{ hw_url }}?plugin={{ plug_code }}">'''
NEW = '''            {%- if h.handle == product.handle -%}{%- assign go_url = hw_url | append: '?plugin=' | append: plug_code -%}{%- else -%}{%- assign go_url = h.url | default: hw_url -%}{%- endif -%}
            <a class="btn {% if h.handle == product.handle %}btn--primary{% else %}btn--outline{% endif %} btn--nochev bundle-go__btn" href="{{ go_url }}">'''
if OLD in t:
    t = t.replace(OLD, NEW)
    p.write_text(t)
assert 'go_url' in t
# CSS for (3)…(12)
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
MARK, END = '/* round 66: client feedback 2026-12-10 */', '/* end round 66 */'
if MARK in t:
    t = t[:t.index(MARK)].rstrip() + t[t.index(END) + len(END):]
t = t.rstrip() + '\n\n' + MARK + '\n' + (R66 / 'r66.css').read_text().strip() + '\n' + END + '\n'
p.write_text(t)
p = THEME / 'assets/nd-base.css'; t = p.read_text()
MARK = '/* round 66: manuals white only */'
if MARK not in t:
    t = t.rstrip() + '\n' + MARK + '\nhtml[data-lock-scheme] .nd-colorbar { display: none; }\n'
    p.write_text(t)
print('round 66 ok')

# ---- round 67 (client 2026-12-10 items 7.1/7.2 + user "make sure except for the product titles, its all IBM"):
# every title, product names included, is IBM Plex Sans Bold in normal case like neuraldsp.com — no wide/condensed
# display font, no capitals. "Quad Cortex mini" is all bold. The Archivo font is no longer loaded.
p = THEME / 'layout/theme.liquid'; t = p.read_text()
t = t.replace('family=Archivo:wdth,wght@125,900&', '')
p.write_text(t)
assert 'Archivo' not in t
p = THEME / 'assets/nd-base.css'; t = p.read_text()
MARK, END = '/* round 67: all IBM Plex, product names bold */', '/* end round 67 */'
if MARK in t:
    t = t[:t.index(MARK)].rstrip() + t[t.index(END) + len(END):]
css = '''
:root { --display: var(--font); }
:is(.headline-en, .nd-strip__name, .display, .chapter__title, .nd-hero__title, .buy__title, .nd-stats__item strong, .nd-vgrid__copy strong, .qc3d__dock-badge, .nd-wm) {
  font-family: var(--font) !important; font-weight: 700 !important; font-stretch: normal !important; font-variation-settings: normal !important;
  text-transform: none !important; letter-spacing: -0.02em !important; }
:is(.display, .nd-hero__title, .buy__title, .headline-en) { line-height: 1.04 !important; }
.nd-wm b { font-weight: 700; }
select, option, input, textarea, button { font-family: var(--font); }
'''
t = t.rstrip() + '\n\n' + MARK + css + END + '\n'
p.write_text(t)
print('round 67 ok')

# ---- round 68 (client 2026-12-10 item 10 "LOGO调整", user: "Match neuraldsp.com"): the header shows only the Neural mark,
# at neuraldsp.com's size (≈33px tall on desktop), with no divider / region label. The label is still a header setting
# ("Region label") if it is wanted back.
hp = T.parent / 'sections/header-group.json'; t = hp.read_text()
t = t.replace('"region": "JAPAN"', '"region": ""')
hp.write_text(t)
assert '"region": "JAPAN"' not in t
p = THEME / 'assets/nd-base.css'; t = p.read_text()
MARK, END = '/* round 68: logo as on neuraldsp.com */', '/* end round 68 */'
if MARK in t:
    t = t[:t.index(MARK)].rstrip() + t[t.index(END) + len(END):]
t = t.rstrip() + '\n\n' + MARK + '\n.logo img { height: clamp(27px, 2.3vw, 33px) !important; width: auto !important; }\n' + END + '\n'
p.write_text(t)
print('round 68 ok')

# ---- round 69 (user 2026-12-14): plugin bundle pages are going away, so both "… のページで購入" buttons open the
# hardware product page (Quad Cortex / Quad Cortex mini) with this plugin chosen — never another bundle page.
p = THEME / 'sections/main-product.liquid'; t = p.read_text()
OLD69 = '''{%- if h.handle == product.handle -%}{%- assign go_url = hw_url | append: '?plugin=' | append: plug_code -%}{%- else -%}{%- assign go_url = h.url | default: hw_url -%}{%- endif -%}'''
NEW69 = '''{%- assign go_url = hw_url | append: '?plugin=' | append: plug_code -%}'''
t = t.replace(OLD69, NEW69)
assert OLD69 not in t and NEW69 in t
p.write_text(t)
print('round 69 ok')

# ---- round 70 (user 2026-12-14): the "Quad Cortex (mini) + plugin" bundle products are going away. Each plugin gets one
# explanation page, shared by Quad Cortex and Quad Cortex mini, at /pages/plugin-<name> (template page.plugin-<name>):
# hero + "how to buy" (both buttons open the hardware page with the plugin chosen) + the explanation sections, all
# carried over from the Quad Cortex bundle template. No price, no cart. Every theme link to a bundle product now opens
# the plugin page instead. (Article bodies and the Shopify navigation menus are store content, edited in the admin.)
R70 = Path(__file__).resolve().parent / 'rounds'
PLUG = {'pet': 'petrucci', 'goj': 'gojira', 'cor': 'cory-wong', 'joh': 'john-mayer', 'mis': 'misha-mansoor', 'tim': 'tim-henson',
        'rab': 'rabea', 'nol': 'nolly', 'slo': 'soldano-slo-100', 'for': 'fortin-nameless', 'par': 'parallax', 'pli': 'plini'}
for f in sorted((R70 / 'assets-70').glob('*.webp')):
    _sh.copyfile(f, THEME / 'assets' / f.name)
for n in ('nd-plugin-page-url',):
    _sh.copyfile(R70 / f'{n}.liquid', THEME / f'snippets/{n}.liquid')
_sh.copyfile(R70 / 'nd-plugin-buy.liquid', THEME / 'sections/nd-plugin-buy.liquid')
# nd-feature: compat tag also on plugin pages (setting), not only on bundle products
p = THEME / 'sections/nd-feature.liquid'; t = p.read_text()
OLD = "{%- if product.handle contains 'plugin-bundle' and s.heading contains 'について' -%}{%- render 'nd-compat-tag' -%}{%- endif -%}"
NEW = "{%- assign show_compat = s.compat_tag -%}{%- if product.handle contains 'plugin-bundle' and s.heading contains 'について' -%}{%- assign show_compat = true -%}{%- endif -%}{%- if show_compat -%}{%- render 'nd-compat-tag' -%}{%- endif -%}"
t = t.replace(OLD, NEW)
if '"id": "compat_tag"' not in t:
    i = t.index('"settings": [', t.index('{% schema %}')) + len('"settings": [')
    t = t[:i] + '\n    { "type": "checkbox", "id": "compat_tag", "label": "Show COMPATIBLE tag (Quad Cortex / mini)", "default": false },' + t[i:]
assert NEW in t
p.write_text(t)
# one page template per plugin, from the Quad Cortex bundle template
src = {}
for f in sorted(T.glob('product.*.json')):
    h, d = load(f.stem)
    m = d['sections'].get('main', {})
    hc = m.get('settings', {}).get('hardware_choices') or []
    if m.get('type') == 'main-product' and hc and hc[0].startswith('quadcortex-plugin-bundle-'):
        src[hc[0].rsplit('-', 1)[1]] = d
assert set(src) == set(PLUG), sorted(src)
for code, name in PLUG.items():
    d = src[code]; out = {'sections': {}, 'order': []}
    for k in d['order']:
        sec = json.loads(json.dumps(d['sections'][k]))
        if sec['type'] == 'nd-hero':
            st = sec['settings']; title = re.sub(r'^Quad Cortex( mini)? \+ ', '', st.get('title', ''))
            st.update(title=title, show_buy=False, button_label='購入する', button_url='#buy')
            out['sections']['hero'] = sec; out['order'].append('hero')
        elif sec['type'] == 'main-product':
            out['sections']['buy'] = {'type': 'nd-plugin-buy', 'settings': {
                'code': code, 'asset_image': f'plugin-card-{code}.webp', 'eyebrow': 'Plugin', 'title': title,
                'details_label': '詳しく見る', 'details_url': '#about'}}
            out['order'].append('buy')
        else:
            if sec['type'] == 'nd-feature' and 'について' in sec.get('settings', {}).get('heading', ''):
                sec['settings']['compat_tag'] = True
            out['sections'][k] = sec; out['order'].append(k)
    head = f'/*\n * Plugin explanation page /pages/plugin-{name} (round 70). Nothing is sold here: the buttons open the\n * Quad Cortex / Quad Cortex mini page with this plugin chosen. Built from the Quad Cortex + plugin bundle page.\n */\n'
    save(f'page.plugin-{name}', head, out)
# discovery cards: "詳しく見る" opens the plugin page (block setting, filled from the plugin code)
p = THEME / 'sections/nd-plugin-discovery.liquid'; t = p.read_text()
OLD = '''{%- if bp != blank -%}<a class="btn btn--primary" href="{{ bp.url }}#details">{{ s.details_label }}</a>{%- endif -%}'''
NEW = '''{%- if b.page_url != blank -%}<a class="btn btn--primary" href="{{ b.page_url }}">{{ s.details_label }}</a>{%- endif -%}'''
t = t.replace(OLD, NEW)
if '"id": "page_url"' not in t:
    t = t.replace('"id": "plugin_url"', '"id": "page_url", "label": "Plugin page (explanation)" },\n        { "type": "text", "id": "plugin_url"', 1)
assert NEW in t and '"id": "page_url"' in t
p.write_text(t)
def plug_url(handle):
    return f"/pages/plugin-{PLUG[handle.rsplit('-', 1)[1]]}"
for f in sorted(T.glob('*.json')):
    h, d = load(f.stem); before = json.dumps(d, ensure_ascii=False)
    for sec in d.get('sections', {}).values():
        if sec.get('type') == 'nd-plugin-discovery':
            for b in sec.get('blocks', {}).values():
                pr = b.get('settings', {}).get('product', '')
                if 'plugin-bundle-' in pr:
                    b['settings']['page_url'] = plug_url(pr)
    s2 = re.sub(r'(?:https://neuraldsp\.jp)?/products/quadcortex(?:-mini)?-plugin-bundle-([a-z]+)(?:#details)?',
                lambda m: f'/pages/plugin-{PLUG[m.group(1)]}', json.dumps(d, ensure_ascii=False))
    if s2 != before:
        save(f.stem, h, json.loads(s2))
# product cards (collections): a bundle product links to its plugin page
p = THEME / 'snippets/product-card.liquid'; t = p.read_text()
OLD = '<a class="nd-card" href="{{ product.url }}">'
NEW = '''{%- assign card_url = product.url -%}{%- if product.handle contains 'plugin-bundle' -%}{%- assign pc = product.handle | split: '-' | last -%}{%- capture card_url -%}{% render 'nd-plugin-page-url', code: pc %}{%- endcapture -%}{%- endif -%}
<a class="nd-card" href="{{ card_url }}">'''
t = t.replace(OLD, NEW)
assert 'card_url' in t
p.write_text(t)
p = THEME / 'assets/nd-sections.css'; t = p.read_text()
MARK, END = '/* round 70: plugin pages */', '/* end round 70 */'
if MARK in t:
    t = t[:t.index(MARK)].rstrip() + t[t.index(END) + len(END):]
t = t.rstrip() + '\n\n' + MARK + '\n' + (R70 / 'r70.css').read_text() + END + '\n'
p.write_text(t)
print('round 70 ok')

# ---- round 71 (link audit 2026-12-14): the imported support FAQs had placeholder links (href="#", same on the live store).
# Nano "こちら" → our Nano device list page; the 6 CorOS 3.0.0 video titles have no known URL, so they are plain text
# (not dead links) until Neural sends the video links.
for n, fix in (('nd-support-nano-faq', lambda t: t.replace('全デバイスの一覧は<a href="#">こちら</a>', '全デバイスの一覧は<a href="/pages/support-nano-device-list">こちら</a>')),
               ('nd-support-qc-faq', lambda t: re.sub(r'<a href="#">([^<]+)</a>', r'\1', t))):
    p = THEME / f'snippets/{n}.liquid'; t = fix(p.read_text())
    assert 'href="#"' not in t, n
    p.write_text(t)
print('round 71 ok')

# ---- round 72 (2026-12-21): the 3D lighting is packed from Neural's CURRENT studio.hdr every run (it had been packed once
# from an older, darker .hdr, so chrome footswitches/knobs looked black next to Neural's model-viewer page).
_sp.run([sys.executable, str(Path(__file__).resolve().parent / 'hdr_to_png.py'),
         str(Path(__file__).resolve().parent / 'preview/models/studio.hdr'), str(THEME / 'assets/nd-studio-rgbe.png')],
        check=True, stdout=_sp.DEVNULL)
print('round 72 ok')

# ---- round 73: CorOS / Quad Cortex Control 4.2.0 (neuraldsp.jp/blogs/news/coros-quad-cortex-control-4-2-0) ----
# Product-page update blocks move from 4.1.0 to 4.2.0 (bullets trace to the JP article; no 4.2.0 video exists, so the
# article's own image replaces the 4.1.0 YouTube). "Cortex Control" was renamed "Quad Cortex Control": rename it in live
# labels/copy, but leave versioned manuals (CorOS 4.1.1), install paths and historical "Cortex Control 4.x" titles alone.
import re as _re73, json as _json73
_U73 = '/blogs/news/coros-quad-cortex-control-4-2-0'
_IMG73 = 'https://neuraldsp.jp/cdn/shop/articles/Neural-DSP-QC-family-420-2400.jpg?v=1797576355'
_LI73 = ['18種の無料バーチャルデバイスを追加（ギターアンプ4機種、Drawbar Organ Synth、Poly Octaver Ensemble、Harmony Reverb、Cielo (ST) など）',
         'ベース専用エフェクト4種（モディファイドコーラス、ファズ、オートワウ、9バンドグラフィックEQ）を追加',
         '外部MIDIコントローラーから、プリセットの送り／戻しやGridのバイパス、Output Mute／Soloを操作可能に',
         '新しいリレーティブMIDI CCメッセージタイプで、ロータリーエンコーダーからパラメーターを操作可能に',
         'フルスクリーンの新しいメインメニュー（ショートカットを最大9つ固定）',
         'Cortex Controlは「Quad Cortex Control」に名称を変更']
_BODY73 = '<ul>' + ''.join(f'<li>{x}</li>' for x in _LI73) + '</ul>'
for _f in ['templates/product.quad-cortex.json', 'templates/product.quad-cortex-mini.json']:
    _p = THEME / _f; _t = _p.read_text()
    _m = _re73.match(r'\s*/\*.*?\*/\s*', _t, _re73.S); _head = _m.group(0) if _m else ''
    _d = _json73.loads(_t[len(_head):])
    for _s in _d['sections'].values():
        _st = _s.get('settings', {})
        if 'CorOS 4.' in str(_st.get('heading', '')) and 'を公開しました' in str(_st.get('heading', '')):
            _st['heading'] = 'CorOS 4.2.0を公開しました'; _st['button_url'] = _U73; _st['image_url'] = _IMG73
            if _s['type'] == 'nd-update':
                _st['youtube_id'] = ''; _st['list_heading'] = '4.2.0の新機能'; _st['body'] = _BODY73
            else:
                _st['body'] = '<h3>4.2.0の新機能</h3>' + _BODY73
    _p.write_text(_head + _json73.dumps(_d, ensure_ascii=False, indent=2) + '\n')
_RN73 = _re73.compile(r'(?<!Quad )(?<![\w/\\])Cortex Control(?!\s?\d)(?!は「Quad Cortex Control」)')
_n73 = 0
for _f in ['sections/header-group.json', 'snippets/nd-support-index.liquid', 'snippets/nd-support-qc-faq.liquid',
           'snippets/nd-support-qc-midi-pc-calculator.liquid', 'templates/index.json', 'templates/page.neuraldsp-account.json',
           'templates/page.cortex-control.json', 'templates/product.quad-cortex.json', 'templates/product.quad-cortex-mini.json']:
    _p = THEME / _f; _t = _p.read_text(); _t2, _k = _RN73.subn('Quad Cortex Control', _t)
    if _k: _p.write_text(_t2); _n73 += _k
print('round 73 ok', _n73, 'renames')
# round 73b: user asked to show 4.2.0 on the manuals too (version lines only; manual body unchanged)
_n73b = 0
for _f in ['templates/page.quad-cortex-manual.json', 'templates/page.quad-cortex-mini-manual.json', 'templates/page.user-manuals.json',
           'snippets/nd-manual-quad-cortex.liquid', 'snippets/nd-manual-quad-cortex-mini.liquid', 'sections/nd-manual.liquid']:
    _p = THEME / _f; _t = _p.read_text(); _t2, _k = _re73.subn(r'CorOS 4\.1\.1', 'CorOS 4.2.0', _t)
    if _k: _p.write_text(_t2); _n73b += _k
print('round 73b ok', _n73b)

# ---- round 74: homepage hero 2D mode (client 12-21: launch with 2D photos, keep room to bring the 3D back) ----
# Theme settings → 3D models → "Homepage hero" (3D model / 2D photos). 2D keeps the same hero content, dock, chapters and
# buy bar, but each chapter cross-fades to a retail photo of the part it describes, and three.js / the .glb links are not
# loaded at all. The 2D copy of the theme (tools/make_2d_theme.py) is this theme with the setting on 2D.
import shutil as _sh74, subprocess as _sp74
_R74 = Path(__file__).resolve().parent / 'rounds'
_sh74.copyfile(_R74 / 'assets-74/nd-hero-2d.js', THEME / 'assets/nd-hero-2d.js')
# only Neural's retail photos (Quad Cortext Photos / Quad Cortex Mini / Nano Cortex Retail folders = assets/*-photo-N.webp);
# chapters walk round the unit: front → screen → footswitches → I/O → buy (front again)
_SHOTS74 = {'qc': 'qc-photo-1-hero qc-photo-2 qc-photo-3 qc-photo-4 qc-photo-1',
            'mini': 'mini-photo-2-hero mini-photo-2 mini-photo-1 mini-photo-3 mini-photo-2',
            'nano': 'nano-photo-1-hero nano-photo-1 nano-photo-3 nano-photo-2 nano-photo-1'}
_SCALE74 = {'qc': '1', 'mini': '0.88', 'nano': '0.74'}  # one visual weight per model (77: brief — true scale is for comparison tables)
def _dim74(f):
    o = _sp74.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0',
                   str(THEME / 'assets' / f)], capture_output=True, text=True).stdout.strip().split(',')
    return int(o[0]), int(o[1])
_snip = ["{%- comment -%} 2D hero photos, one per chapter (00–04), for sections/nd-qc3d.liquid in 2D mode. Written by tools/apply_theme_extras.py round 74. {%- endcomment -%}",
         "{%- case model -%}"]
for _k, _v in _SHOTS74.items():
    _snip.append(f"{{%- when '{_k}' -%}}")
    for _i, _n in enumerate(_v.split()):
        _w, _h = _dim74(_n + '.webp'); _wide = ''
        _on = ' is-on' if _i == 0 else ''
        _ld = '{% if eager %} fetchpriority="high"{% else %} loading="lazy"{% endif %}' if _i == 0 else ' loading="lazy"'
        _snip.append(f"<img class=\"qc3d__shot{_wide}{_on}\" style=\"--s: {_SCALE74[_k]}\" data-shot=\"{_i}\" src=\"{{{{ '{_n}.webp' | asset_url }}}}\" alt=\"\" width=\"{_w}\" height=\"{_h}\"{_ld}>")
_snip.append("{%- endcase -%}")
(THEME / 'snippets/nd-hero-2d-shots.liquid').write_text('\n'.join(_snip) + '\n')
_q = THEME / 'sections/nd-qc3d.liquid'; _t = _q.read_text()
if 'is-2d' not in _t:
    _t = _t.replace('<section class="qc3d{% if first_block.type == \'campaign\' %} is-single{% endif %}"',
                    '<section class="qc3d{% if first_block.type == \'campaign\' %} is-single{% endif %}{% if settings.hero_mode == \'2d\' %} is-2d{% endif %}"', 1)
    _t = _t.replace('      <canvas aria-label="{{ s.canvas_label | escape }}" role="img"></canvas>\n',
        "      {%- if settings.hero_mode == '2d' -%}\n"
        "        {%- for block in section.blocks -%}\n"
        "          {%- if block.type == 'product' -%}\n"
        "            <div class=\"qc3d__shots\" data-shots-for=\"{{ forloop.index0 }}\"{% if forloop.index0 != first_id %} hidden{% endif %}>{%- render 'nd-hero-2d-shots', model: block.settings.model, eager: forloop.first -%}</div>\n"
        "          {%- endif -%}\n"
        "        {%- endfor -%}\n"
        "      {%- else -%}\n"
        "      <canvas aria-label=\"{{ s.canvas_label | escape }}\" role=\"img\"></canvas>\n"
        "      {%- endif -%}\n", 1)
    _t = _t.replace("<script type=\"module\" src=\"{{ 'nd-3d.js' | asset_url }}\"></script>",
        "{%- if settings.hero_mode == '2d' -%}<script src=\"{{ 'nd-hero-2d.js' | asset_url }}\" defer></script>{%- else -%}<script type=\"module\" src=\"{{ 'nd-3d.js' | asset_url }}\"></script>{%- endif -%}", 1)
    assert _t.count('hero_mode') == 3, 'round 74: nd-qc3d anchors not found'
    _q.write_text(_t)
_l = THEME / 'layout/theme.liquid'; _t = _l.read_text()
if 'hero_mode' not in _t:
    _a = '  <script type="importmap">'; _b = "  {%- render 'nd-3d-models' -%}\n"
    assert _a in _t and _b in _t
    _t = _t.replace(_a, "  {%- unless settings.hero_mode == '2d' -%}\n" + _a, 1).replace(_b, _b + "  {%- endunless -%}\n", 1)
    _l.write_text(_t)
_ss = THEME / 'config/settings_schema.json'; _sd = json.loads(_ss.read_text())
for _g in _sd:
    if _g.get('name') == '3D models' and not any(x.get('id') == 'hero_mode' for x in _g['settings']):
        _g['settings'].insert(1, {"type": "select", "id": "hero_mode", "label": "Homepage hero",
            "options": [{"value": "3d", "label": "3D model"}, {"value": "2d", "label": "2D photos"}], "default": "3d",
            "info": "2D photos: the same hero story with a retail photo per chapter, without loading the 3D models. Switch back to 3D model when the models are ready."})
_ss.write_text(json.dumps(_sd, ensure_ascii=False, indent=2) + '\n')
_c = THEME / 'assets/nd-qc3d.css'; _t = _c.read_text(); _M = '/* round 74: 2D hero */'
_t = _t.split('\n' + _M)[0].rstrip('\n') + '\n' + _M + '\n' + (_R74 / 'r74.css').read_text().strip() + '\n/* end round 74 */\n'
_c.write_text(_t)
print('round 74 ok')

# ---- round 75: ending card (04) title used line-height 0.9, so two-line names (Quad Cortex mini) collided; match the opening title (1.04) ----
_c = THEME / 'assets/nd-qc3d.css'; _t = _c.read_text(); _M = '/* round 75: 04 title line height */'
if _M not in _t:
    _c.write_text(_t.rstrip('\n') + '\n' + _M + '\n.qc3d .chapter--right .chapter__title { line-height: 1.04 !important; }\n')
print('round 75 ok')

# ---- round 76: buy bar and product dock overlapped on mid-size screens (both themes) ----
_sh74.copyfile(Path(__file__).resolve().parent / 'rounds/assets-76/nd-hero-fit.js', THEME / 'assets/nd-hero-fit.js')
_q = THEME / 'sections/nd-qc3d.liquid'; _t = _q.read_text()
if 'nd-hero-fit.js' not in _t:
    _a = "{%- if settings.hero_mode == '2d' -%}<script src=\"{{ 'nd-hero-2d.js' | asset_url }}\" defer></script>"
    assert _a in _t
    _q.write_text(_t.replace(_a, "<script src=\"{{ 'nd-hero-fit.js' | asset_url }}\" defer></script>\n" + _a, 1))
_c = THEME / 'assets/nd-qc3d.css'; _t = _c.read_text(); _M = '/* round 76: buy bar vs dock */'
if _M not in _t:
    _c.write_text(_t.rstrip('\n') + '\n' + _M + '\nbody.nd-bar-tight .qc3d__buybar-name { display: none; }\n.qc3d__dock { transition: left .3s var(--ease-out), translate .3s var(--ease-out); }\n')
print('round 76 ok')
# 3D hero: the dock's jump back to the top of the hero (and ?chapter= links) used behavior 'auto', which the site-wide
# html { scroll-behavior: smooth } turns into an animated scroll back through every chapter. 'instant' (scroll code only;
# no change to the 3D model, materials or lighting).
_j = THEME / 'assets/nd-3d.js'; _t = _j.read_text()
_t = _t.replace("scrollTo({ top, behavior: 'auto' }); }", "scrollTo({ top, behavior: 'instant' }); }", 1).replace("goto(deep, 'auto'); update();", "goto(deep, 'instant'); update();", 1)
_j.write_text(_t)
print('round 76b ok')

# ---- round 77: 2D visual/UX brief (22 Dec) — hero as one composition; phones scroll normally; newsletter never covers buying ----
_R = Path(__file__).resolve().parent / 'rounds'
def _block77(path, mark, body):
    t = path.read_text(); m, e = '/* round 77: ' + mark + ' */', '/* end round 77 ' + mark + ' */'
    if m in t: t = t[:t.index(m)] + t[t.index(e) + len(e):].lstrip('\n')
    path.write_text(t.rstrip('\n') + '\n' + m + '\n' + body.strip() + '\n' + e + '\n')
_block77(THEME / 'assets/nd-qc3d.css', '2D hero composition', (_R / 'r77.css').read_text())
_block77(THEME / 'assets/nd-sections.css', 'newsletter button', (_R / 'r77-nl.css').read_text())
_sh74.copyfile(_R / 'assets-77/nd-nl-guard.js', THEME / 'assets/nd-nl-guard.js')
_q = THEME / 'sections/nd-newsletter.liquid'; _t = _q.read_text()
if 'nd-nl-guard.js' not in _t:
    _a = '{{ s.popup_button }}</button>'
    assert _a in _t
    _q.write_text(_t.replace(_a, _a + "\n  <script src=\"{{ 'nd-nl-guard.js' | asset_url }}\" defer></script>", 1))
for _f in ('templates/index.json', 'sections/nd-qc3d.liquid'):  # the skip button names where it goes
    _p = THEME / _f; _t = _p.read_text()
    _p.write_text(_t.replace('"skip_label": "スキップ"', '"skip_label": "プラグインを見る"').replace('"default": "スキップ"', '"default": "プラグインを見る"'))
print('round 77 ok')
# a space after the title's line break, so the name still reads "Quad Cortex" where the break is hidden
_q = THEME / 'sections/nd-qc3d.liquid'; _t = _q.read_text()
for _v in ('b.title', 'b.c0_title'):
    _t = _t.replace('<h1 class="display">{{ ' + _v + ' | newline_to_br }}</h1>', '<h1 class="display">{{ ' + _v + " | newline_to_br | replace: '<br />', '<br /> ' }}</h1>")
_q.write_text(_t)
print('round 77b ok')
# product hero: stacked group + price next to 購入する (store price, never typed in)
_block77(THEME / 'assets/nd-sections.css', 'product hero', (_R / 'r77-hero.css').read_text())
_q = THEME / 'sections/nd-hero.liquid'; _t = _q.read_text()
_a = "      {%- if s.show_buy and buy_product != blank -%}\n        <button class=\"btn btn--primary\""
if 'nd-hero-price' not in _t:
    assert _a in _t
    _q.write_text(_t.replace(_a, "      {%- if s.show_buy and buy_product != blank -%}\n        <p class=\"price nd-hero-price\">{% render 'nd-price', price: buy_product.price, compare: buy_product.compare_at_price %} <small>税込</small></p>\n        <button class=\"btn btn--primary\"", 1))
print('round 77c ok')

# ---- round 78: 2D brief phase 2 (pacing, long-page jumps, store pages) ----
import json as _j78, re as _re78
def _block78(path, mark, body):
    t = path.read_text(); m, e = '/* round 78: ' + mark + ' */', '/* end round 78 ' + mark + ' */'
    if m in t: t = t[:t.index(m)] + t[t.index(e) + len(e):].lstrip('\n')
    path.write_text(t.rstrip('\n') + '\n' + m + '\n' + body.strip() + '\n' + e + '\n')
_block78(THEME / 'assets/nd-qc3d.css', '2D pacing', (_R / 'r78.css').read_text())
_block78(THEME / 'assets/nd-sections.css', 'store pages', (_R / 'r78-site.css').read_text())
for _n in ('nd-jump.js', 'nd-plugins-all.js'):
    _sh74.copyfile(_R / 'assets-78' / _n, THEME / 'assets' / _n)

def _edit78(rel, old, new, marker):
    p = THEME / rel; t = p.read_text()
    if marker in t: return
    assert old in t, (rel, old[:60])
    p.write_text(t.replace(old, new, 1))

# jump links on long product pages
_edit78('sections/main-product.liquid', '{% schema %}', "<script src=\"{{ 'nd-jump.js' | asset_url }}\" defer></script>\n{% schema %}", 'nd-jump.js')
# cart: message and action as one spaced group
_edit78('sections/main-cart.liquid', "      <p>{{ 'cart.empty' | t }}</p>\n      <a class=\"btn btn--primary\" href=\"{{ routes.all_products_collection_url }}\">{{ 'cart.continue' | t }}</a>",
        "      <div class=\"nd-cart-empty\"><p>{{ 'cart.empty' | t }}</p>\n      <a class=\"btn btn--primary\" href=\"{{ routes.all_products_collection_url }}\">{{ 'cart.continue' | t }}</a></div>", 'nd-cart-empty')
# article: lead image once when the body already opens with the same file; hide inline images that no longer exist
_edit78('sections/main-article.liquid', "  {%- if article.image -%}<div class=\"container nd-article__hero\">",
        "  {%- assign hero_file = article.image.src | split: '/' | last | split: '?' | first -%}\n  {%- if article.image and article.content contains hero_file -%}{%- assign hero_file = 'dup' -%}{%- endif -%}\n  {%- if article.image and hero_file != 'dup' -%}<div class=\"container nd-article__hero\">", "hero_file")
_edit78('sections/main-article.liquid', '{% schema %}',
        "<script>document.querySelectorAll('.nd-article img').forEach((i) => { const gone = () => { (i.closest('figure') || i).hidden = true; }; if (i.complete && !i.naturalWidth && i.src) gone(); else i.addEventListener('error', gone); });</script>\n{% schema %}", 'naturalWidth')
# plugin pages: the hardware buttons land on the buying panel
_p = THEME / 'sections/nd-plugin-buy.liquid'; _t = _p.read_text()
if '?plugin={{ s.code }}#buy' not in _t: _p.write_text(_t.replace('?plugin={{ s.code }}"', '?plugin={{ s.code }}#buy"'))
# homepage plugins: featured rows, then すべてのプラグインを見る (count)
_edit78('sections/nd-plugin-discovery.liquid', 'data-plugins aria-labelledby', "data-plugins{% if s.home_limit > 0 %} data-limit=\"{{ s.home_limit }}\"{% endif %} aria-labelledby", 'data-limit')
_edit78('sections/nd-plugin-discovery.liquid', '<article class="plugin-row reveal"', '<article class="plugin-row reveal{% if s.home_limit > 0 and forloop.index > s.home_limit %} is-extra{% endif %}"', 'is-extra')
_edit78('sections/nd-plugin-discovery.liquid', '<p class="tone__empty" data-tone-empty hidden>{{ s.empty_label }}</p>',
        "<p class=\"tone__empty\" data-tone-empty hidden>{{ s.empty_label }}</p>\n      {%- if s.home_limit > 0 and section.blocks.size > s.home_limit -%}<p class=\"plugins__all\"><button type=\"button\" class=\"btn btn--outline btn--nochev\" data-plugins-all>{{ s.all_label | default: 'すべてのプラグインを見る' }}（{{ section.blocks.size }}）</button></p><script src=\"{{ 'nd-plugins-all.js' | asset_url }}\" defer></script>{%- endif -%}", 'data-plugins-all')
_edit78('sections/nd-plugin-discovery.liquid', '{ "type": "text", "id": "anchor", "label": "Anchor id", "default": "plugins" },',
        '{ "type": "text", "id": "anchor", "label": "Anchor id", "default": "plugins" },\n    { "type": "number", "id": "home_limit", "label": "Featured rows shown first (0 = show all)", "default": 0 },\n    { "type": "text", "id": "all_label", "label": "Show-all button text", "default": "すべてのプラグインを見る" },', '"home_limit"')

def _tj78(rel, fn):
    p = THEME / 'templates' / rel; raw = p.read_text()
    head = _re78.match(r'^/\*.*?\*/\s*', raw, _re78.S); head = head.group(0) if head else ''
    d = _j78.loads(raw[len(head):]); before = _j78.dumps(d, sort_keys=True)
    fn(d)
    if _j78.dumps(d, sort_keys=True) != before: p.write_text(head + _j78.dumps(d, ensure_ascii=False, indent=2) + '\n')
def _home78(d): d['sections']['plugins']['settings'].setdefault('home_limit', 4)
_tj78('index.json', _home78)
# bundle pages name the selected hardware instead of "Plugin"
def _bundle78(title):
    def f(d):
        st = d['sections']['main']['settings']
        if st.get('title_override') == 'Plugin': st['title_override'] = title
    return f
_tj78('page.quadcortex-plugin-bundle.json', _bundle78('Quad Cortex プラグインセット'))
_tj78('page.quadcortex-mini-plugin-bundle.json', _bundle78('Quad Cortex mini プラグインセット'))
# accessory products: the purchase block (gallery + title + price) is the introduction
def _acc78(d):
    h = d['sections'].get('hero')
    if h and h.get('type') == 'nd-hero': h['disabled'] = True
for _f in ('product.psu.json', 'product.mini-psu.json', 'product.gig-case.json'): _tj78(_f, _acc78)
# beginners guide: the same label was rendered twice
def _guide78(d):
    st = d['sections']['hero']['settings']
    if st.get('body') == '<h3>プラグイン要件とコードの有効化</h3>': st['body'] = ''
_tj78('page.plugin-guide.json', _guide78)
# policies: same approved text, split into paragraphs, headings, lists and rules
def _policy_html78(h):
    if 'nd-prose--policy' in h or '<br/><br/>' not in h: return h
    out = []
    for para in _re78.findall(r'<p>(.*?)</p>', h, _re78.S):
        for blk in para.split('<br/><br/>'):
            blk = blk.strip()
            if not blk: continue
            if blk == '⸻': out.append('<hr>'); continue
            lines = blk.split('<br/>')
            if all(l.lstrip().startswith('•') for l in lines):
                out.append('<ul>' + ''.join('<li>' + l.lstrip().lstrip('•').strip() + '</li>' for l in lines) + '</ul>'); continue
            _sm = _re78.fullmatch(r'<strong>([^<]{1,60})</strong>', blk)
            if _sm: out.append('<h2>' + _sm.group(1).strip() + '</h2>'); continue
            if len(lines) == 1 and len(blk) <= 40 and not _re78.search(r'[。、：:）)]$', blk) and '<' not in blk and not blk[0] in '(（•':
                out.append('<h2>' + blk + '</h2>'); continue
            out.append('<p>' + blk + '</p>')
    return '<div class="nd-prose--policy">' + ''.join(out) + '</div>'
def _pol78(d):
    for k in d['order']:
        st = d['sections'][k]
        if st['type'] == 'nd-html': st['settings']['html'] = _policy_html78(st['settings']['html'])
for _f in ('page.privacy-policy.json', 'page.terms-of-service.json'): _tj78(_f, _pol78)

# ---- round 79: 2D brief phase 2b (model details, product list, search, manuals, account) ----
def _block79(path, mark, body):
    t = path.read_text(); m, e = '/* round 79: ' + mark + ' */', '/* end round 79 ' + mark + ' */'
    if m in t: t = t[:t.index(m)] + t[t.index(e) + len(e):].lstrip('\n')
    path.write_text(t.rstrip('\n') + '\n' + m + '\n' + body.strip() + '\n' + e + '\n')
_block79(THEME / 'assets/nd-sections.css', 'details', (_R / 'r79-site.css').read_text())
_sh74.copyfile(_R / 'assets-79/nd-manual-nav.js', THEME / 'assets/nd-manual-nav.js')
_edit78('sections/nd-manual.liquid', '{% schema %}', "<script src=\"{{ 'nd-manual-nav.js' | asset_url }}\" defer></script>\n{% schema %}", 'nd-manual-nav.js')
# Nano: stray "> " left from the source formatting
_p = THEME / 'templates/product.nano-cortex.json'; _t = _p.read_text()
if '<p>&gt; さらに、Cortex Cloud' in _t: _p.write_text(_t.replace('<p>&gt; さらに、Cortex Cloud', '<p>さらに、Cortex Cloud'))
# search: keep a useful empty state
_edit78('sections/main-search.liquid', "{%- else -%}{%- if search.performed -%}<p>{{ 'search.none' | t }}</p>{%- endif -%}",
        "{%- else -%}{%- if search.performed -%}<div class=\"nd-search-empty\"><p>{{ 'search.none' | t }}</p><p class=\"nd-search-empty__links\"><a class=\"btn btn--outline btn--nochev\" href=\"{{ routes.all_products_collection_url }}\">{{ 'collections.all' | t }}</a><a class=\"btn btn--outline btn--nochev\" href=\"/pages/support\">サポート</a></p></div>{%- endif -%}", 'nd-search-empty')
# product list: hardware, accessories and plugin sets as separate groups
_edit78('sections/main-collection.liquid', """    <div class="nd-grid">
      {%- for product in collection.products -%}{% render 'product-card', product: product %}{%- else -%}<p>{{ 'collections.empty' | t }}</p>{%- endfor -%}
    </div>""", """    {%- capture g_hw -%}{%- for product in collection.products -%}{%- unless product.title contains ' + ' or product.title contains 'PSU' or product.title contains '電源' or product.title contains 'Gig Case' -%}{% render 'product-card', product: product %}{%- endunless -%}{%- endfor -%}{%- endcapture -%}
    {%- capture g_acc -%}{%- for product in collection.products -%}{%- unless product.title contains ' + ' -%}{%- if product.title contains 'PSU' or product.title contains '電源' or product.title contains 'Gig Case' -%}{% render 'product-card', product: product %}{%- endif -%}{%- endunless -%}{%- endfor -%}{%- endcapture -%}
    {%- capture g_set -%}{%- for product in collection.products -%}{%- if product.title contains ' + ' -%}{% render 'product-card', product: product %}{%- endif -%}{%- endfor -%}{%- endcapture -%}
    {%- assign n_groups = 0 -%}{%- if g_hw != blank -%}{%- assign n_groups = n_groups | plus: 1 -%}{%- endif -%}{%- if g_acc != blank -%}{%- assign n_groups = n_groups | plus: 1 -%}{%- endif -%}{%- if g_set != blank -%}{%- assign n_groups = n_groups | plus: 1 -%}{%- endif -%}
    {%- if n_groups > 1 -%}
      {%- if g_hw != blank -%}<h2 class="nd-collection__group">ハードウェア</h2><div class="nd-grid">{{ g_hw }}</div>{%- endif -%}
      {%- if g_acc != blank -%}<h2 class="nd-collection__group">アクセサリー</h2><div class="nd-grid">{{ g_acc }}</div>{%- endif -%}
      {%- if g_set != blank -%}<h2 class="nd-collection__group">プラグインセット</h2><div class="nd-grid">{{ g_set }}</div>{%- endif -%}
    {%- else -%}
    <div class="nd-grid">
      {%- for product in collection.products -%}{% render 'product-card', product: product %}{%- else -%}<p>{{ 'collections.empty' | t }}</p>{%- endfor -%}
    </div>
    {%- endif -%}""", 'nd-collection__group')
_p = THEME / 'sections/main-collection.liquid'; _t = _p.read_text()
if '{%- paginate collection.products by 24 -%}' in _t: _p.write_text(_t.replace('{%- paginate collection.products by 24 -%}', '{%- paginate collection.products by 48 -%}'))
# hero: optional jump link (account page → the account block)
_edit78('sections/nd-hero.liquid', "    {%- if s.note != blank -%}<p class=\"nd-hero__note\">",
        "    {%- if s.jump_label != blank and s.jump_url != blank -%}<a class=\"nd-hero__jump\" href=\"{{ s.jump_url }}\">{{ s.jump_label }}</a>{%- endif -%}\n    {%- if s.note != blank -%}<p class=\"nd-hero__note\">", 'nd-hero__jump')
_p = THEME / 'sections/nd-hero.liquid'; _t = _p.read_text()
if '"id": "jump_label"' not in _t:
    _i = _t.index('"id": "button_url"'); _j = _t.index('}', _i) + 1
    _t = _t[:_j] + ',\n    { "type": "text", "id": "jump_label", "label": "Jump link text (under the buttons)" },\n    { "type": "text", "id": "jump_url", "label": "Jump link target, e.g. #account" }' + _t[_j:]
    _p.write_text(_t)
_p = THEME / 'sections/nd-feature.liquid'; _t = _p.read_text()
if '"id": "anchor"' not in _t:
    _t = _t.replace('<section{% if s.card_image_url', '<section{% if s.anchor != blank %} id="{{ s.anchor }}"{% endif %}{% if s.card_image_url', 1)
    _i = _t.index('"settings": ['); _t = _t[:_i + 13] + '\n    { "type": "text", "id": "anchor", "label": "Anchor id (for jump links)" },' + _t[_i + 13:]
    _p.write_text(_t)
def _acct79(d):
    d['sections']['a_rich_text_hkrcam']['settings'].setdefault('anchor', 'account')
    h = d['sections']['c_custom_liquid_3xrhay']['settings']
    h.setdefault('jump_label', 'NeuralDSP アカウントについて'); h.setdefault('jump_url', '#account')
_tj78('page.neuraldsp-account.json', _acct79)
# search: keep the typed words in the field (Shopify fills it; this covers cached/static pages)
_edit78('sections/main-search.liquid', '{%- endpaginate -%}', "{%- endpaginate -%}\n<script>(() => { const i = document.getElementById('SearchInput'), q = new URLSearchParams(location.search).get('q'); if (i && !i.value && q) i.value = q; })();</script>", "URLSearchParams(location.search).get('q')")
# 79b: Windows download buttons → Quad Cortex Control 4.2.0 (link as listed on neuraldsp.com/quad-cortex-control)
_OLD79 = 'https://downloads.neuraldsp.com/file/cortex-control-installers/v_4.1.0/windows/Cortex%20Control%20v4.1.0.exe'
_NEW79 = 'https://downloads.neuraldsp.com/file/cortex-control-installers/v_4.2.0/windows/Quad%20Cortex%20Control%20v4.2.0.exe'
for _f in ('page.neuraldsp-account.json', 'page.cortex-control.json'):
    _p = THEME / 'templates' / _f; _t = _p.read_text()
    if _OLD79 in _t: _p.write_text(_t.replace(_OLD79, _NEW79))
# 79c: product gallery thumbnails capped (they were 150–180px boxes with a small product inside)
_block79(THEME / 'assets/nd-product.css', 'gallery thumbs', (_R / 'r79-gallery.css').read_text())
