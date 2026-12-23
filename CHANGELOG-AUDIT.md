# Audit changelog: Neural DSP JP theme (Dec 2026)

Covers everything since commit 38e8499. Every theme edit is a numbered round in `tools/apply_theme_extras.py` (rounds 42f–57), so it survives a re-run from the original theme.

## Bugs fixed
- **The Nano jacks rendered as hollow tubes on iPad (round 60).** The 3D camera's depth range (0.1–100) was too wide for iPad graphics chips, so the inside of the jack sockets showed through. The range is now 0.5–40, which fits the model and camera distances with room to spare. Camera only; materials and lighting unchanged.
- **The PSU pages had no cart.** Any product with two hardware choices was treated as a plugin set: no cart, and buttons to 「Quad Cortex のページで購入」 linking to `/products/quad-cortex?plugin=psu`. This went unnoticed while the mini PSU did not exist. Once Neural published it, both PSU pages broke, and the live store would have broken the same way. The plugin-set layout now applies only to plugin bundles. The PSU pages show the type picker and the cart again.
- **Plugin pages had broken images.** System requirement and overview pictures pointed at an old live theme (`…/t/23/assets/…`) that Shopify no longer serves. They now ship in the theme as `assets/pl-*.webp`, taken from the live store's current copies and resized from 2–7 MB to 80–280 KB each.
- **Plugin-set pages were wider than a phone screen.** The 「Quad Cortex mini のページで購入」 button could not wrap, so 25 pages scrolled sideways by 38px at 390px wide. The buttons now wrap.
- **The extras script was not repeatable.** Two older rounds added their changes again on every run:
  - Round 33 duplicated the plugin filter settings and the product type data five times, which would have broken the Shopify upload and the filter.
  - The trial-panel round nested its button 38 levels deep. That was also in pushed commit 38e8499.
  Both are fixed. The script now gives the same files on a second run, checked by hashing the theme before and after.
- **Manual pages crashed** ("Cannot set properties of null"). The jump buttons' script sat between the manual and its own script. The manual script now finds its section directly.
- **Long hero titles overlapped.** 「Quad Cortex 用電源アダプター（PSU）」 wrapped to two lines, and the Japanese line ran into the English one. Titles over 16 characters are now set smaller with normal line spacing.
- **すべての質問を見る did nothing.** Since the button was moved into a button row, its script looked for the question list in the wrong place. Fixed and checked with real mouse clicks on the Quad Cortex, mini and Nano pages at phone and desktop widths.
- **The homepage 00–04 buttons could not be clicked.** The text layer above the 3D story blocked clicks. Fixed and checked with real clicks.
- **Pages jumped while scrolling.** Images linked from the CDN all reserved a 1600×1000 space, so sections grew or shrank by up to 500px as each image loaded. This affected 9 pages, including all hardware pages, the Gig Case and Cortex Cloud pages, and the support articles. Every image now reserves its real size (`snippets/nd-img-size.liquid`, measured from the images). A scroll test now finds no section changing height on any page.
- **Product photos were stamp-sized on the collection pages.** A rule meant for small menu thumbnails (64px) also applied to product cards. Cards now show the Quad Cortex, mini and Nano at real relative size (1 : 0.79 : 0.5).
- **Plugin cards' セットを見る linked to a section that did not exist.** It is now 詳しく見る and opens the plugin explanation (`#details`).
- **The お買い物ガイド links on the support page** all opened the top of the same page. Each now opens its own topic (ご注文, お支払い方法, 配送・送料).
- **Homepage screens 01 and 02 cut the unit off.** The close-up camera put the Quad Cortex, mini and Nano so near that they ran under the 00–04 buttons and off the edge (worst on mini and Nano). The camera now stays far enough back to show the whole unit (round 58).
- **Product gallery photos ignored real size.** Every photo filled the frame, so the mini looked wider than the Quad Cortex and the Nano as large as both. Gallery photos are now Quad Cortex 1 : mini 0.79 : Nano 0.5. Thumbnails also leave space around the product instead of filling the box.
- **The homepage flashed a still image** before the 3D loaded, and the Quad Cortex sat off-centre. The still image now only appears if the 3D has not loaded after 4 seconds, and the model is centred.

## Wording that went beyond the live store (corrected)
- **PSU type picker:** it said 「どちらの電源アダプターも Quad Cortex・Quad Cortex mini・Nano Cortex でご使用いただけます」. The live store says that only for the Quad Cortex PSU (12V/3A). The mini PSU is 12V/1.25A. The picker now repeats the live wording.
- **Mini PSU subtitle:** it was copied from the Quad Cortex PSU page and claimed to power a Quad Cortex and Nano Cortex. It now uses the live mini PSU description.
- **Nano add-on note:** it said 「電源アダプターは付属しません」, which has no source. It now says only what the Nano F.A.Q. says: USB-C power (5V-1.5A) through the included cable, and that the Quad Cortex PSU is compatible.
- **Mini box contents:** confirmed on 2026-12-08 that the mini ships with one PSU. The mini note and the mini PSU page now say the PSU sold here is a spare or extra. The note setting no longer has default text.

## Improvements
- **mini is always lowercase (round 65).** Titles styled in capitals keep the word mini lowercase (e.g. QUAD CORTEX mini + PARALLAX X, the mini PSU and mini D pages). A scan of all 83 pages at phone and desktop widths finds no Mini or MINI.
- **Quad Cortex mini wordmark (round 64).** Big titles that read Quad Cortex mini are set as 「Quad Cortex **mini**」 in IBM Plex Sans, normal case, with mini in bold, instead of the wide display font in capitals (homepage screens 00 and 04, product page hero and buy box).
- **Campaign artwork is now the homepage background (round 61).** Instead of a banner block above the homepage, the campaign artwork sits behind the first screen, under the 3D product and its text, and fades out as visitors scroll on. Nothing is added on top. Sizes: desktop 1920×1080, phone 1080×1920 (video, still or GIF). The section is now called 「ND · Campaign background」 and no longer has text or button settings.
- **Seasonal themes toned down (round 59).** A theme now changes only the strip above the menu, a faint background tint and the homepage banner. Buttons, labels, the menu line and the footer stay normal. Banner text is always white on a dark fade, so light mode no longer washes the banner out. The preview's example banners are plain stills with one front-facing product, no particles.
- **Design pass (round 57):**
  - Homepage story: the model now holds still at each screen and turns only between screens, so text is never read over a moving unit. Screen 03 (inputs and outputs) frames the unit clear of the list. On phones, screen 00 shows a larger unit and screen 03 no longer cuts it off.
  - The floating 「購入する」 pill appears only during the 3D story. Further down it covered headings on phones.
  - Award captions on screen 04 are set in two columns, so they read as lines instead of five-word stacks.
  - The plugin list printed the same two-line compatibility note under all 12 plugins. It now appears once, under the intro (hidden on the plugin page, whose header already says it).
  - Pill badges are gone: 必須 / 任意 on forms and 「MAJOR UPDATE」 are plain text.
  - Accessory page: product cards with photo, title and price, the same as the collection pages, instead of three white-photo tiles without prices.
  - Product cards sit on one quiet tile background.
  - Inputs and outputs on product pages: three wide columns instead of four narrow ones.
  - The contact form's 必須 mark sits on the label line.
  - The floating メルマガに登録する button hides while the product buy bar is showing. It covered body text on phones.
  - The support page groups flow as balanced columns.
  - Product grids show two products per row on phones, instead of one screen-tall tile each.
  - The Nano 主な特徴 list runs in two wide columns instead of four narrow ones.
  - The manual header buttons are equal full-width buttons on phones.
- **Product photos:** galleries on every hardware page use the retail photo sets (Quad Cortex 5, mini 4, Nano 5, Gig Case), with the front photo first. Heroes show the product facing front.
- **Manuals follow the site colour (round 62).** In dark mode the manual page is dark, and every figure keeps the original white image on a white card.
- **Mini PSU in the box:** the mini page and the mini PSU page say one PSU comes with the mini and the one sold here is a spare.
- **New product: Quad Cortex mini PSU.** It is now in the theme, using the live title, text, price and photos. It was added to the アクセサリー menu and the Accessory page, with the PSU titles matched to the live store.
- **Product pages:** the Quad Cortex, mini and Nano pages now open with the same hero as the Gig Case page, so all hardware pages line up.
- **資料とサポート:** the lone マニュアル button became a row of outlined links with a short note each. The F.A.Q. link was left out because the F.A.Q. section directly above already links there.
- **No check marks:**
  - Plugin cards show compatibility as plain text, with no tag boxes.
  - The 送料無料 ｜ 14日以内返品可 ｜ 3年保証 line is plain text.
  - The single-choice type picker marks the selected item with a radio dot.
  - Multi-select checkboxes (plugins, accessories) keep their standard tick.
- **No blue anywhere:** the accent colour is white on dark and black on light. That covers tabs, underlines, badges and links.
- **Manuals:**
  - Line drawings have a dark-mode copy (transparent background, white lines, 171 images), so nothing shows up as a white box on black.
  - ↑/↓ jump buttons.
  - Tall figures are capped in height.
- **Support centre:** the 14 help-centre articles are built into the theme with their images. Old `/a/support` links are mapped automatically, and the F.A.Q. pages carry FAQPage structured data.
- **F.A.Q. on product pages:** each page keeps its full F.A.Q. for search and AI answers, with FAQPage data and a 詳しく見る link to the full support F.A.Q.

## How it was checked
- Every built page was rendered by `render.mjs`, and `check.mjs` reported 0 Liquid or JSON errors.
- `audit.mjs` was run on all 83 pages at 390, 900 and 1440px: console errors, failed requests and horizontal overflow.
- `qa.mjs` was run on the main pages in dark and light: text cut off, overlapping or off-screen.
- `qa.mjs` was also run with each of the 6 seasonal campaigns (初売り, Sakura, Hanabi, Black Friday, 年末, Custom). It covered 14 key pages (home, all product types, plugin set, accessory, support, manual, collection, cart) at 390 and 1440px. Each campaign homepage banner and the PSU cart under Black Friday were also screenshotted. Only known test-timing flags remained: reveal animations caught mid-way, and inline bold text wrapping.
- Headless Chrome screenshots were taken of:
  - the product heroes and the PSU pages (desktop and phone)
  - the Accessory page
  - the 資料とサポート tiles (desktop, tablet and phone)
  - the manuals (white)
  - the support pages
  - the homepage load sequence
- `tools/preview/itest.mjs` checks interactions with real mouse clicks at 390 and 1440px:
  - plugin picker, accessory, quantity and total
  - the cart request sent by カートに追加する
  - gallery arrows and thumbnails
  - F.A.Q. expand
  - PSU type switch
  - plugin-set links preselecting the plugin
  - homepage dock, plugin filter, trial dialog and video
  - mega menu and phone menu
  - support anchors and manual contents
  The cart itself cannot run on the static preview, so the test records the request instead.
- A scroll test (`tools/preview/cls.mjs`) loads every page and compares section heights before and after all images load (no changes over 40px).
- Product text was compared against the live store's product data (`fetch-live.mjs`, read-only).
- The script was run twice and the theme compared after each run, to confirm it is repeatable.
- The theme zip was checked for preview-only files (banners, video, .glb, .hdr): none.

## Remaining limitations and decisions for you
- **Assign template `product.mini-psu`** to the new product in Shopify admin.
- **Support pages** must be created in Shopify (handles listed in the install guide, section 16) before the footer links work on the live site.
- **The 3D models** are still served from the GitHub preview until they are uploaded to Shopify, either as product media or as Theme settings → 3D models.
- **The John Mayer X background video** still comes from the live store's theme files (videos cannot ship inside a theme). Upload `jmx-bg-video.mp4` to Content → Files and paste the link into that section before launch, or it will break the next time the live theme is replaced.
- **Live checkout, accounts and the Shopify search** cannot be tested on the static preview.
- **Preview-only stand-ins:** card logos, the sort menu options and the cart are drawn by Shopify on the live store. The preview shows placeholders for them.
- **Quad Cortex mini D cards** (artist-only products) show the store's own angled photo, so they look larger than the mini. Put the front photo first in that product's media in Shopify admin, or confirm it is the same unit as the mini and the theme can use the mini's front photo.
- **Real-device testing** (iOS Safari, Android Chrome) was not done. Phone checks used Chrome's phone emulation.

## 2026-12-14 — client feedback "Neural JP 网站修改建议 2026-12-10" (rounds 66–67)
- (1) Cory Wong X also listed under ベース. (2) mini's first homepage screen links to プラグインの音を聴く. (3) eyebrow dot centred on its text.
- (4) PSU photos re-cut from the original photos (old cut-outs had the shiny parts erased; white/dark both broken). Sources: mini-PSU/*.jpg, Quad Cortex PSU/from-shopify/psu-1.jpg.
- (5) no 3年保証 badge on Gig Case and both PSUs. (6) manual pages white only; colour switch hidden there (replaces round 62's dark manuals).
- (7) all titles incl. product names IBM Plex Sans Bold, normal case; Archivo no longer loaded; "Quad Cortex mini" all bold.
- (8) Neural Capture V1/V2 cards = neuraldsp.com static images (capture-v1/2.webp), no animation.
- (9.1) mini page text centred. (9.2) comparison units centred together.
- (11) COMPATIBLE tag above "…について" on every QC / QC mini + plugin page. (12) note under hero buttons: plugins sold only as a set.
- (13) QC + plugin page → "Quad Cortex mini のページで購入" opens the QC mini + plugin page (and back).
- (10) logo: not changed yet — waiting for what to adjust.
- (10) logo: matches neuraldsp.com — Neural mark only, ≈33px tall; JAPAN label removed (header setting "Region label" can bring it back). Round 68.

## Round 69 + PSU photo re-cut (2026-12-14)
- PSU photos (minipsu-photo-1/2/4/5/7, psu-photo-1) re-cut in Photoshop 2027 (Select Subject → layer mask, trim, max 1800px) — no white halos on cables, loop gaps transparent.
- セット販売 buttons on plugin pages both open the hardware product page with the plugin chosen (/products/quad-cortex?plugin=…, /products/quad-cortex-mini?plugin=…); no links to other bundle pages.

## Round 70 — plugin explanation pages replace bundle products (2026-12-14)
- 12 new page templates `page.plugin-<name>` (petrucci, gojira, cory-wong, john-mayer, misha-mansoor, tim-henson, rabea, nolly, soldano-slo-100, fortin-nameless, parallax, plini), one per plugin, shared by Quad Cortex and mini: hero + new section `nd-plugin-buy` (artwork, セット販売 text, buttons to /products/quad-cortex?plugin=… and /products/quad-cortex-mini?plugin=…, no price/cart) + the explanation sections from the Quad Cortex bundle page.
- Every theme link to a bundle product now opens the plugin page: discovery "詳しく見る" (new block setting page_url), overview page cards, collection product cards (snippet `nd-plugin-page-url`), template links.
- Not in the theme: 5 news article bodies still link to bundle products; the Shopify navigation menu needs the same change in the admin.

## Round 71 — link audit (2026-12-14)
- Crawled all 122 preview pages (7,181 links): 0 broken internal links; every ?plugin= code valid; #buy/#about anchors exist.
- Fixed: /collections showed 8 empty cards (preview renderer passed collections as an object; Shopify unaffected).
- Fixed: placeholder href="#" links imported from the live support FAQs — Nano "こちら" → /pages/support-nano-device-list; the 6 CorOS 3.0.0 video titles are plain text until Neural sends the video URLs.
- Open (need Neural): neuraldsp.com/profile and neuraldsp.com/dmca return 404; thesycon.de latency checker page is gone (Windows optimisation guide).

## New 3D models from Neural (2026-12-21)
- "NeuralDSP 3D - website upload.zip": QuadCortex/QuadCortexMini/NanoCortex.glb replace nd-qc/nd-mini/nd-nano.glb (preview + GitHub Pages default copy + 3d-models-for-shopify/; old ones in 3d-models-for-shopify/previous-2026-12-08/). studio.hdr unchanged. Viewer untouched (materials, lighting, tone mapping as supplied); checked on the homepage 3D section for all three.
- tools/build_preview.sh: the preview build steps now live in the repo.
- Round 72: assets/nd-studio-rgbe.png had been packed from an older, darker studio.hdr (mean 1.33 vs 1.47, peak 6.3 vs 9.1), so chrome footswitches/knobs rendered black compared with Neural's model-viewer page. It is now re-packed from the current studio.hdr (tools/preview/models/studio.hdr) on every extras run; decoded values match the .hdr exactly.

## Round 73 — CorOS / Quad Cortex Control 4.2.0 (2026-12-21)
- Quad Cortex and Quad Cortex mini product pages: the CorOS update block is now 4.2.0 (bullets from the JP article /blogs/news/coros-quad-cortex-control-4-2-0, the article image replaces the 4.1.0 video, and the button links to that article).
- "Cortex Control" was renamed "Quad Cortex Control" in the menu, the support index, the homepage, the Cortex Control/account pages, the QC FAQ and the MIDI calculator (46 places).
- Not changed: the user manuals (still versioned CorOS 4.1.1), the English Cortex Control manual, install folder paths, and old "Cortex Control 4.x" news titles.
- 73b: manual version lines CorOS 4.1.1 → 4.2.0 (user request; manual body text unchanged).

## Round 74 — 2D homepage hero + 2D theme (2026-12-21)
- Client agreed to launch with 2D product photos and bring the 3D back later. New theme setting: 3D models → Homepage hero (3D model / 2D photos).
- 2D keeps the same hero story, dock, chapters 00–04 and buy bar; each chapter cross-fades to a retail photo of that part (front, screen/top, footswitches, I/O, three-quarter). three.js and the .glb files are not loaded.
- `tools/make_2d_theme.py` → `neuraldsp-jp-theme-2d/` + `neuraldsp-jp-theme-2d.zip` (main theme with the setting on 2D). `tools/build_preview_2d.sh` → GitHub /neuraldsp-jp-preview/2d/.
- The main theme (default 3D) is unchanged in behaviour.
- 74b: 2D hero uses only the retail photos (front → screen → footswitches → I/O → buy), sized per device and to real relative size (QC 1, mini 0.79, Nano 0.5); no overlap with copy at 390/820/1440/2000.
- 74c: 2D hero photo starts 64px after the copy column on every desktop width (aligned to the 1280px page); ending card (04) = front photo for all three units.
- Preview blog refreshed from the live feed: adds "CorOS／Quad Cortex Control 4.2.0 リリース" and "MESA/Boogie Mark IIC+ Suite X". Preview renderer now strips the feed's CDATA wrapper (a stray "]]>" showed at the end of every preview article; the live store was not affected).
- 74d: 2D hero on desktop lines up with the 1280px page (logo, copy, 00–04 buttons, スキップ, buy bar); photo centred between copy and buttons. 3D theme keeps its edge-pinned buttons.
- 75: ending card (04) title line height 0.9 → 1.04 (two-line names like Quad Cortex mini collided); both themes.
- 74e: 2D hero 00–04 buttons jump straight to the chapter (html smooth-scroll made them run through every chapter in between) and the copy/photo cross-fade.
- 76: buy bar and product dock overlapped on mid-size desktop screens: the bar drops the product name, and the dock moves right if they still meet (assets/nd-hero-fit.js, both themes).
- 76b: clicking a product in the dock (and ?chapter= links) scrolled back through every chapter because html smooth-scroll animated the jump; now instant, in both the 2D and 3D hero (scroll code only).

## Round 77 (22 Dec) — 2D visual/UX brief, first pass
- Homepage 2D hero, desktop: copy ≈40% / product the rest; photo widths at 1363 px QC 512, mini 451, Nano 379 (scales 1 / .88 / .74; true scale kept for comparison tables); names on one line (Quad Cortex, Nano Cortex; mini keeps its line); copy rhythm 10/14/10/22; price 20–26 px; photo and copy share one midpoint; award captions quieter.
- Homepage 2D hero, phones/portrait: no pinning. Selector first, then each photo with its copy below (no overlap at 320/375/393); full model names wrap instead of "…".
- Model switch: next photo decoded before the swap, stale taps cancelled, selected tab changes instantly; only the selected tab is in the tab order.
- Floating 購入する hides while an inline 購入する is on screen; buy-bar/dock fit re-runs after a product switch (hit-tested centre + both ends at 1024/1363/1600 on all products and chapters).
- Bottom controls lifted by the colour strip height until the stage pins (dock no longer 9 px off-screen at load).
- 00–04: 44 px targets, chapter names as accessible labels and hover/focus labels. スキップ → プラグインを見る.
- Product heroes (QC, mini, Nano): photo, name, benefit, price, actions stacked as one centred group; title 34 px under the photo on desktop, 24 px on phones; price (store data) next to 購入する; 購入する visible without scrolling at 375×667.
- Newsletter button: in the page on phones; on desktop it steps aside near buying controls, notes, dialogs and the footer.
- Mobile menu: opens/closes correctly in a top-level browser at 375 and 768 (the review's failure was frame-only).

## Round 78 (22 Dec) — 2D brief, phase 2
- 2D homepage hardware: 4.2 viewport heights instead of 6.4; 320 ms photo crossfade, 220 ms copy; reduced motion uses normal scrolling.
- Long product pages: sticky jump bar (購入・主な機能・入出力・比較・よくある質問・仕様), built from the sections present.
- Homepage plugins: 4 featured rows, then すべてのプラグインを見る（12）; any genre filter shows all (theme setting home_limit).
- Plugin pages: one title scale (26–44 px); hardware buttons land on #buy.
- Bundle pages titled Quad Cortex / Quad Cortex mini プラグインセット.
- Accessories: 3 equal columns; PSU / mini PSU / Gig Case open on the gallery + purchase block (intro hero disabled, not deleted).
- Cart empty spacing; article lead image shown once; deleted inline images hidden; phone article title 24 px.
- Utility titles 26–40 px; contact title aligned to form; long buttons wrap.
- Privacy policy and terms: same text split into paragraphs, headings, lists and rules; 780 px reading column.
- Beginners guide duplicate heading removed.

## Round 79 (22 Dec) — 2D brief, phase 2b
- mini I/O strip: 18 px edge room for the active ring; Nano stray "&gt;" removed.
- Comparison table: model names stay pinned under the jump bar.
- All products grouped: ハードウェア 5 / アクセサリー 3 / プラグインセット 24 (one page of 48).
- Search: keeps the query; empty result offers すべての製品 and サポート.
- Manuals: current section marked in 目次; diagrams open larger (Esc/tap closes).
- Account page: hero link "NeuralDSP アカウントについて" → #account (new optional anchor on nd-feature, jump link on nd-hero).
- Short phones (≤740 px tall): hero description hidden so price and 購入する are in the first view.
- Proof sheets: theme-previews/2d-brief-proof (before = 6aeec62, after = round 79).

## 23 Dec — CorOS 4.2.0 manuals, download link, gallery thumbnails
- Quad Cortex and Quad Cortex mini manuals rebuilt from the client's CorOS 4.2.0 .docx (source: manuals-src-1223; Nano unchanged from 1209). QC 12 ch / 67 sections / 150 images; mini 12 / 70 / 159.
- Cortex Control Windows button → Quad Cortex Control v4.2.0 installer (link from neuraldsp.com/quad-cortex-control).
- Product gallery thumbnails capped at 104 px (84 px on phones); product fills its box.
