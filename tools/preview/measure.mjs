// Batch-measure pages without screenshots: node measure.mjs <jobs.json>  jobs: [{url, size:"WxH", js}]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const port = 9800 + Math.floor(Math.random() * 150);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${port}`, '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--hide-scrollbars', `--user-data-dir=/tmp/nd-meas-${port}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let l; for (let i = 0; i < 60 && !l; i++) { try { l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(l.find((t) => t.type === 'page').webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const p = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && p.has(d.id)) { p.get(d.id)(d); p.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; p.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Page.enable');
for (const j of jobs) {
  const [W, H = 900] = String(j.size || '1363x936').split('x').map(Number);
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: W < 600 });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: j.rm ? 'reduce' : 'no-preference' }] });
  await send('Page.navigate', { url: j.url }); await sleep(j.wait || 3000);
  const r = await send('Runtime.evaluate', { expression: j.js, awaitPromise: true, returnByValue: true });
  if (j.out) { await sleep(j.after || 900); const sc = await send('Page.captureScreenshot', { format: 'jpeg', quality: 72 }); fs.writeFileSync(j.out, Buffer.from(sc.result.data, 'base64')); }
  console.log(`${j.size} ${j.url.replace(/^https?:\/\/[^/]+/, '')} → ${JSON.stringify(r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description)}`);
}
ws.close(); chrome.kill(); process.exit(0);
