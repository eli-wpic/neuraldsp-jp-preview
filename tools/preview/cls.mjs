// node cls.mjs <width> <pagelist> : sections that change height after scrolling through the page (layout shift while reading)
import { spawn } from 'node:child_process'; import fs from 'node:fs';
const [W, list] = [+process.argv[2], process.argv[3]];
const port = 9950 + Math.floor(Math.random() * 40);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${port}`, '--use-angle=swiftshader', '--enable-unsafe-swiftshader', `--user-data-dir=/tmp/nd-cls-${port}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let l; for (let i = 0; i < 60 && !l; i++) { try { l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(l.find((t) => t.type === 'page').webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const P = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && P.has(d.id)) { P.get(d.id)(d); P.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; P.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => (await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true })).result?.result?.value;
await send('Emulation.setDeviceMetricsOverride', { width: W, height: 900, deviceScaleFactor: 1, mobile: W < 600 }); await send('Page.enable');
for (const pg of fs.readFileSync(list, 'utf8').split('\n').filter(Boolean)) {
  await send('Page.navigate', { url: 'http://127.0.0.1:4322/' + pg }); await sleep(3000);
  const r = await ev(`(async()=>{document.documentElement.style.scrollBehavior='auto';const s=[...document.querySelectorAll('.shopify-section')];const h0=s.map(x=>x.offsetHeight);const H=document.documentElement.scrollHeight;for(let y=0;y<H;y+=700){scrollTo(0,y);await new Promise(r=>setTimeout(r,120))}await new Promise(r=>setTimeout(r,2500));return s.map((x,i)=>[x.id.replace('shopify-section-',''),h0[i],x.offsetHeight]).filter(x=>Math.abs(x[2]-x[1])>40)})()`);
  if (r?.length) console.log(pg, JSON.stringify(r));
}
console.log('CLS DONE'); ws.close(); chrome.kill();
