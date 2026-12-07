// node itest.mjs <width> : real-click interaction tests on the local preview; prints PASS/FAIL lines
import { spawn } from 'node:child_process';
const W = +(process.argv[2] || 1440), B = 'http://127.0.0.1:4322';
const port = 9800 + Math.floor(Math.random() * 150);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${port}`, '--use-angle=swiftshader', '--enable-unsafe-swiftshader', `--user-data-dir=/tmp/nd-it-${port}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let l; for (let i = 0; i < 60 && !l; i++) { try { l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(l.find((t) => t.type === 'page').webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const P = new Map(); const errs = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && P.has(d.id)) { P.get(d.id)(d); P.delete(d.id); }
  if (d.method === 'Runtime.exceptionThrown') errs.push((d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text).split('\n')[0]); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; P.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) return 'EVAL-ERR ' + r.result.exceptionDetails.exception?.description?.split('\n')[0]; return r.result?.result?.value; };
await send('Emulation.setDeviceMetricsOverride', { width: W, height: 900, deviceScaleFactor: 1, mobile: W < 600 });
await send('Page.enable'); await send('Runtime.enable');
// stub the cart API: record what would be sent, reply like Shopify, and stop the redirect
await send('Page.addScriptToEvaluateOnNewDocument', { source: `window.__cart=[];const _f=window.fetch;window.fetch=function(u,o){const s=String(u);if(/cart\\/add/.test(s)){const a=JSON.parse(sessionStorage.getItem('__cart')||'[]');a.push(JSON.parse(o.body));sessionStorage.setItem('__cart',JSON.stringify(a));return Promise.resolve(new Response(JSON.stringify({items:[]}),{status:200,headers:{'Content-Type':'application/json'}}))}if(/\\/cart\\.js/.test(s))return Promise.resolve(new Response('{"item_count":1,"items":[]}',{status:200}));return _f.apply(this,arguments)};` });
const go = async (path) => { errs.length = 0; await send('Page.navigate', { url: B + path }); await sleep(3500); await ev("document.documentElement.style.scrollBehavior='auto'"); };
const click = async (sel, nth = 0) => {
  const ok = await ev(`(()=>{const e=[...document.querySelectorAll(${JSON.stringify(sel)})].filter(x=>x.getClientRects().length&&getComputedStyle(x).visibility!='hidden')[${nth}];if(!e)return false;e.scrollIntoView({block:'center'});return true})()`);
  if (!ok) return 'NOTFOUND ' + sel;
  await sleep(1200);
  const pt = await ev(`(()=>{const e=[...document.querySelectorAll(${JSON.stringify(sel)})].filter(x=>x.getClientRects().length&&getComputedStyle(x).visibility!='hidden')[${nth}];if(!e)return null;const r=e.getBoundingClientRect();const t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return [r.left+r.width/2,r.top+r.height/2,(t===e||e.contains(t)||t?.contains(e))?'':'COVERED-BY '+t?.tagName+'.'+String(t?.className).slice(0,40)]})()`);
  if (!pt) return 'NOTFOUND ' + sel;
  await sleep(250);
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x: pt[0], y: pt[1], button: 'left', clickCount: 1 });
  await sleep(500); return pt[2];
};
const out = (name, ok, info = '') => console.log(`${ok ? 'PASS' : 'FAIL'} [${W}] ${name}${info ? ' — ' + info : ''}`);
const num = (s) => +String(s).replace(/[^0-9]/g, '');

// ---------- Quad Cortex: plugin + accessory + quantity → cart payload
await go('/products/quad-cortex');
let base = num(await ev("document.querySelector('[data-total]').textContent"));
out('QC base total', base === 279000, base);
let c = await click('[data-plug-drop] > summary'); if (c) out('plugin dropdown clickable', false, c);
c = await click('[data-plug-drop] .plug'); if (c) out('plugin option clickable', false, c);
let t = num(await ev("document.querySelector('[data-total]').textContent"));
const plugInfo = await ev("(()=>{const cb=[...document.querySelectorAll('[data-plug-drop] .plug input')].find(x=>x.checked);return cb?[cb.dataset.short,+cb.dataset.price,+cb.dataset.bundlePrice||0]:null})()");
out('plugin pick updates total', plugInfo && t > base, JSON.stringify(plugInfo) + ' total ' + t);
c = await click('[data-acc] label'); if (c) out('accessory clickable', false, c);
const t2 = num(await ev("document.querySelector('[data-total]').textContent"));
out('accessory adds its price', t2 - t === 19900, `${t} → ${t2}`);
c = await click('[data-qty] button[data-step="+"]'); if (c) out('qty + clickable', false, c);
const t3 = num(await ev("document.querySelector('[data-total]').textContent"));
out('qty 2 doubles the unit', t3 === (t - 0) * 2 + 19900 || t3 === t * 2 + 19900 - 0, `${t2} → ${t3}`);
const brk0 = await ev("document.querySelector('[data-total-break]').textContent");
out('total breakdown text', /本体/.test(brk0), brk0);
c = await click('[data-add]'); if (c) out('add to cart clickable', false, c);
await sleep(1500);
out('add to cart goes to /cart', /\/cart/.test(await ev('location.pathname')), await ev('location.pathname'));
const cart = await ev("sessionStorage.getItem('__cart')||'[]'");
out('add to cart sends items', /"quantity":2/.test(cart) && (cart.match(/"id"/g) || []).length >= 2, cart);
out('QC no JS errors', !errs.length, errs.join(' | '));
await ev("sessionStorage.removeItem('__cart')");
await go('/products/quad-cortex');

// ---------- gallery arrows / thumbs
c = await click('.gallery__nav', 1); if (c) out('gallery next clickable', false, c);
const g = await ev("(()=>{const b=[...document.querySelectorAll('.gallery__thumbs button')];return b.findIndex(x=>x.getAttribute('aria-current')=='true'||x.getAttribute('aria-pressed')=='true'||x.classList.contains('is-active'))})()");
out('gallery next moves to photo 2', g === 1, 'active thumb ' + g);
c = await click('.gallery__thumbs button', 3);
const g2 = await ev("(()=>{const b=[...document.querySelectorAll('.gallery__thumbs button')];return b.findIndex(x=>x.getAttribute('aria-current')=='true'||x.getAttribute('aria-pressed')=='true'||x.classList.contains('is-active'))})()");
out('gallery thumb 4 click', g2 === 3, 'active ' + g2 + (c ? ' ' + c : ''));

// ---------- FAQ more
c = await click('[data-faq-toggle]');
out('FAQ すべての質問を見る', (await ev("document.querySelector('[data-faq-toggle]').getAttribute('aria-expanded')")) === 'true', c);
c = await click('[data-faq] details summary', 0);
out('FAQ item opens', await ev("document.querySelector('[data-faq] details').open"), c);

// ---------- PSU type picker
await go('/products/quad-cortex-psu');
c = await click('[data-hw-choice], .hw-choice, .plug--link', 1);
await sleep(2500);
out('PSU type picker → mini PSU', /mini-psu/.test(await ev('location.pathname')), (await ev('location.pathname')) + ' ' + (c || ''));
c = await click('[data-add]'); await sleep(1500);
out('mini PSU add to cart', /"quantity":1/.test(await ev("sessionStorage.getItem('__cart')||'[]'")), (await ev("sessionStorage.getItem('__cart')||'[]'")) + ' ' + (c || ''));

// ---------- plugin set page buttons
await go('/products/quadcortex-plugin-bundle-pli');
const hrefs = await ev("[...document.querySelectorAll('.bundle-go a, [data-bundle-go] a, a.bundle-go__btn')].map(a=>a.getAttribute('href'))");
out('plugin set: buy-on-hardware links', Array.isArray(hrefs) && hrefs.length >= 2 && hrefs.every((h) => /plugin=/.test(h)), JSON.stringify(hrefs));
if (Array.isArray(hrefs) && hrefs[0]) { await go(hrefs[0]); out('QC page preselects the plugin', !!(await ev("[...document.querySelectorAll('[data-plug-drop] .plug input')].some(x=>x.checked)")), await ev('location.search')); }

// ---------- homepage: dock, filter, trial dialog, newsletter
await go('/');
c = await click('[data-dock-item]', 1); await sleep(1500);
out('dock → Quad Cortex mini', /mini/i.test(await ev("document.querySelector('[data-item]:not([hidden]) .display, [data-item]:not([hidden]) h1')?.textContent||''")), c);
c = W < 761 ? (await ev("(()=>{const s=document.querySelector('.tone__select');if(!s||!s.getClientRects().length)return 'NOSELECT';s.selectedIndex=1;s.dispatchEvent(new Event('change',{bubbles:true}));return ''})()")) : await click('[data-tone-filter] [role="tab"]', 1);
const cnt = await ev("document.querySelector('[data-tone-count]').textContent + ' / visible ' + [...document.querySelectorAll('.plugin-row')].filter(x=>x.offsetParent&&!x.hidden).length");
out('plugin filter narrows the list', !/12/.test(cnt.split('/')[1]), cnt + ' ' + (c || ''));
c = await click('[data-trial-open]');
out('trial dialog opens', await ev("!!document.querySelector('dialog[open]')"), c);
await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 }); await sleep(400);
out('trial dialog closes (Esc)', !(await ev("!!document.querySelector('dialog[open]')")));
c = await click('.nd-yt, [data-yt]'); await sleep(1200);
out('plugin video plays (iframe/video)', await ev("!!document.querySelector('.plugin-media iframe, .plugin-media video')"), c);
out('home no JS errors', !errs.length, errs.join(' | '));

// ---------- header navigation
await go('/products/gig-case');
if (W >= 1000) {
  const pt = await ev("(()=>{const e=document.querySelector('[aria-controls=\"Mega-hw\"], .nav__item > a, .nav__item > button');if(!e)return null;const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()");
  if (pt) { await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: pt[0], y: pt[1] }); await sleep(600); }
  out('mega menu opens on hover', await ev("(()=>{const m=document.getElementById('Mega-hw');return !!m&&m.getBoundingClientRect().height>40&&getComputedStyle(m).visibility!='hidden'&&getComputedStyle(m).opacity>0.5})()"));
} else {
  c = await click('[aria-controls="MobileNav"], .menu-toggle, [data-mobile-toggle]');
  out('phone menu opens', await ev("(()=>{const m=document.getElementById('MobileNav');return !!m&&m.getBoundingClientRect().width>200})()"), c);
  const links = await ev("[...document.querySelectorAll('#MobileNav a')].filter(a=>a.getClientRects().length).length");
  out('phone menu has links', links > 5, links);
}
// ---------- support: shopping guide anchor
await go('/pages/support');
c = await click('a[href="/pages/shopping-guide#payment"]'); await sleep(2500);
out('support → お支払い方法 lands on its section', await ev("location.hash=='#payment'&&Math.abs(document.getElementById('payment').getBoundingClientRect().top)<200"), await ev('location.href'));
// ---------- manual TOC + jump buttons
await go('/pages/quad-cortex-manual');
if (W < 1001) { c = await click('.man-toc__head'); if (c) out('manual TOC opens', false, c); }
c = await click('.man-toc a', 5); await sleep(1500);
out('manual TOC link scrolls', (await ev('scrollY')) > 800, 'scrollY ' + (await ev('scrollY')) + ' ' + (c || ''));
out('manual no JS errors', !errs.length, errs.join(' | '));
ws.close(); chrome.kill();
