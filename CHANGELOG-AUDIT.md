# Audit changelog: Neural DSP JP theme (Dec 2026)

Covers everything since commit 38e8499. Every theme edit is a numbered round in `tools/apply_theme_extras.py` (rounds 42f–53), so it survives a re-run from the original theme.

## Bugs fixed
- **The PSU pages had no cart.** Any product with two hardware choices was treated as a plugin set: no cart, and buttons to 「Quad Cortex のページで購入」 linking to `/products/quad-cortex?plugin=psu`. This went unnoticed while the mini PSU did not exist. Once Neural published it, both PSU pages broke, and the live store would have broken the same way. The plugin-set layout now applies only to plugin bundles. The PSU pages show the type picker and the cart again.
- **Plugin pages had broken images.** System requirement and overview pictures pointed at an old live theme (`…/t/23/assets/…`) that Shopify no longer serves. They now ship in the theme as `assets/pl-*.webp`, taken from the live store's current copies and resized from 2–7 MB to 80–280 KB each.
- **Plugin-set pages were wider than a phone screen.** The 「Quad Cortex mini のページで購入」 button could not wrap, so 25 pages scrolled sideways by 38px at 390px wide. The buttons now wrap.
- **The extras script was not repeatable.** Two older rounds added their changes again on every run:
  - Round 33 duplicated the plugin filter settings and the product type data five times, which would have broken the Shopify upload and the filter.
  - The trial-panel round nested its button 38 levels deep. That was also in pushed commit 38e8499.
  Both are fixed. The script now gives the same files on a second run, checked by hashing the theme before and after.
- **Manual pages crashed** ("Cannot set properties of null"). The jump buttons' script sat between the manual and its own script. The manual script now finds its section directly.
- **Long hero titles overlapped.** 「Quad Cortex 用電源アダプター（PSU）」 wrapped to two lines, and the Japanese line ran into the English one. Titles over 16 characters are now set smaller with normal line spacing.
- **The homepage flashed a still image** before the 3D loaded, and the Quad Cortex sat off-centre. The still image now only appears if the 3D has not loaded after 4 seconds, and the model is centred.

## Wording that went beyond the live store (corrected)
- **PSU type picker:** it said 「どちらの電源アダプターも Quad Cortex・Quad Cortex mini・Nano Cortex でご使用いただけます」. The live store says that only for the Quad Cortex PSU (12V/3A). The mini PSU is 12V/1.25A. The picker now repeats the live wording.
- **Mini PSU subtitle:** it was copied from the Quad Cortex PSU page and claimed to power a Quad Cortex and Nano Cortex. It now uses the live mini PSU description.
- **Nano add-on note:** it said 「電源アダプターは付属しません」, which has no source. It now says only what the Nano F.A.Q. says: USB-C power (5V-1.5A) through the included cable, and that the Quad Cortex PSU is compatible.
- **Mini add-on note and default note:** both said a PSU comes in the box, which the live store does not say. The mini note now uses the live product line, and the setting has no default text.

## Improvements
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
- `audit.mjs` was run on every page at 390, 900 and 1440px: console errors, failed requests and horizontal overflow.
- `qa.mjs` was run on the main pages in dark and light: text cut off, overlapping or off-screen.
- `qa.mjs` was also run with each of the 6 seasonal campaigns (初売り, Sakura, Hanabi, Black Friday, 年末, Custom). It covered 14 key pages (home, all product types, plugin set, accessory, support, manual, collection, cart) at 390 and 1440px. Each campaign homepage banner and the PSU cart under Black Friday were also screenshotted. Only known test-timing flags remained: reveal animations caught mid-way, and inline bold text wrapping.
- Headless Chrome screenshots were taken of:
  - the product heroes and the PSU pages (desktop and phone)
  - the Accessory page
  - the 資料とサポート tiles (desktop, tablet and phone)
  - the manuals in dark mode
  - the support pages
  - the homepage load sequence
- Product text was compared against the live store's product data (`fetch-live.mjs`, read-only).
- The script was run twice and the theme compared after each run, to confirm it is repeatable.
- The theme zip was checked for preview-only files (banners, video, .glb, .hdr): none.

## Remaining limitations and decisions for you
- **Mini box contents:** the live store does not say whether a PSU comes with the Quad Cortex mini. The note now avoids the claim. Please confirm with Neural.
- **Assign template `product.mini-psu`** to the new product in Shopify admin.
- **Support pages** must be created in Shopify (handles listed in the install guide, section 16) before the footer links work on the live site.
- **The 3D models** are still served from the GitHub preview until they are uploaded to Shopify, either as product media or as Theme settings → 3D models.
- **The John Mayer X background video** still comes from the live store's theme files (videos cannot ship inside a theme). Upload `jmx-bg-video.mp4` to Content → Files and paste the link into that section before launch, or it will break the next time the live theme is replaced.
- **Live checkout, accounts and the Shopify search** cannot be tested on the static preview.
- **Real-device testing** (iOS Safari, Android Chrome) was not done. Phone checks used Chrome's phone emulation.
