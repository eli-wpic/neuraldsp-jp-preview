// PREVIEW ONLY: example campaign banners (desktop 1920×1080 + phone 1080×1920, behind the homepage's first screen) so each seasonal theme looks finished on the
// GitHub preview. Made locally from the product cut-out photos (no AI generation). Never copied into the Shopify theme —
// designers supply the real banners. Output: tools/preview/banners/<season>-d|m.mp4|jpg  (copied to .preview/assets/ at build).
// Usage: node tools/preview/make_banners.mjs [season ...]
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const HERE = import.meta.dirname;
const ASSETS = path.resolve(HERE, '../../../neuraldsp-jp-theme/assets');
const OUT = path.join(HERE, 'banners'); fs.mkdirSync(OUT, { recursive: true });
const TMP = fs.mkdtempSync('/tmp/nd-ban-');
const img = (f) => 'data:image/webp;base64,' + fs.readFileSync(path.join(ASSETS, f)).toString('base64');

// kind: video (6 s seamless loop) or still. Product sits right on desktop / top on phone; the left/bottom stays calm for the banner text.
const S = { // calm full-screen backgrounds (desktop 1920×1080, phone 1080×1920): seasonal gradient + soft glow, no product (the 3D product sits on top)
  hatsuuri: { kind: 'still', bg: ['#15110b', '#060505'], glow: '#c9a55a', fx: 'none', prod: [] },
  sakura: { kind: 'still', bg: ['#1a1015', '#070506'], glow: '#d98fa6', fx: 'none', prod: [] },
  hanabi: { kind: 'still', bg: ['#0b1124', '#04050a'], glow: '#ffb547', fx: 'none', prod: [] },
  blackfriday: { kind: 'still', bg: ['#0e0808', '#000000'], glow: '#cb2b1e', fx: 'none', prod: [] },
  yearend: { kind: 'still', bg: ['#0c1813', '#040706'], glow: '#c8ccd0', fx: 'none', prod: [] },
  custom: { kind: 'still', bg: ['#0b1716', '#040707'], glow: '#7fd1c4', fx: 'none', prod: [] }
};
const only = process.argv.slice(2);
const FPS = 24, T = 6, N = FPS * T;

const page = (cfg, W, H, phone) => `<!doctype html><body style="margin:0;background:#000"><canvas id=c width=${W} height=${H}></canvas><script>
const cfg=${JSON.stringify({ ...cfg, prodSrc: cfg.prod.map(img), rel: cfg.prod.map((f) => ({ qc: 1, mini: 0.68, nano: 0.5 })[f.split('-')[0]]) })},W=${W},H=${H},phone=${phone},T=${T};
const c=document.getElementById('c'),x=c.getContext('2d');
let R=1234;const rnd=()=>((R=Math.imul(R^R>>>15,2246822507)+0x6d2b79f5|0)>>>0)/4294967296;
const ims=cfg.prodSrc.map(s=>{const i=new Image();i.src=s;return i;});
window.ready=Promise.all(ims.map(i=>i.decode())).then(()=>1);
const hex=(h,a)=>{const n=parseInt(h.slice(1),16);return 'rgba('+(n>>16)+','+(n>>8&255)+','+(n&255)+','+a+')';};
// product anchor
const cx=phone?W*.5:W*.66, cy=phone?H*.3:H*.5, pw=phone?W*.62:W*.3;
const P=Array.from({length:phone?90:130},()=>({x:rnd(),y:rnd(),s:rnd(),k:1+Math.floor(rnd()*2),p:rnd()*6.283,w:rnd()}));
const B=Array.from({length:7},(_,i)=>({t:i/5+rnd()*.08,x:phone?.15+rnd()*.7:.42+rnd()*.55,y:phone?.08+rnd()*.4:.12+rnd()*.55,r:.6+rnd()*.6,h:rnd()}));
function fx(t){const u=t/T;x.save();
 if(cfg.fx==='dust'||cfg.fx==='snow'){for(const p of P){const up=cfg.fx==='dust'?-1:1;const y=((p.y+up*p.k*u)%1+1)%1;const xx=p.x+Math.sin(u*6.283*p.k+p.p)*.01;const r=(cfg.fx==='dust'?1+p.s*2.4:1.4+p.s*3)*(phone?1.4:1);
   x.fillStyle=hex(cfg.glow,(cfg.fx==='dust'?.25:.35)+p.w*.5*Math.abs(Math.sin(u*6.283*p.k+p.p)));x.beginPath();x.arc(xx*W,y*H,r,0,7);x.fill();}}
 if(cfg.fx==='petals'){for(const p of P.slice(0,phone?40:60)){const y=((p.y+p.k*u)%1+1)%1,xx=((p.x+.5*p.k*u*(.4+p.w*.3))%1+1)%1;const a=u*6.283*p.k+p.p,s=(8+p.s*12)*(phone?1.5:1);
   x.save();x.translate(xx*W,y*H);x.rotate(a);x.scale(1,Math.abs(Math.cos(a))*.6+.4);x.fillStyle=hex(cfg.glow,.45+p.w*.4);x.beginPath();x.ellipse(0,0,s,s*.55,0,0,7);x.fill();x.restore();}}
 if(cfg.fx==='fireworks'){for(const b of B){let q=((u-b.t)%1+1)%1;if(q>.4)continue;q/=.4;const ease=1-Math.pow(1-q,3),rad=ease*b.r*(phone?W*.35:H*.45),al=(1-q)*(q<.05?q/.05:1);
   const col=b.h<.5?cfg.glow:'#ffffff';for(let k=0;k<60;k++){const a=k/60*6.283+b.h;const px=b.x*W+Math.cos(a)*rad,py=b.y*H+Math.sin(a)*rad+q*q*rad*.25;
   x.strokeStyle=hex(col,Math.min(1,al*1.2));x.lineWidth=phone?4:3;x.shadowColor=hex(col,.8);x.shadowBlur=8;x.beginPath();x.moveTo(px-Math.cos(a)*rad*.12,py-Math.sin(a)*rad*.12);x.lineTo(px,py);x.stroke();}}}
 if(cfg.fx==='beam'){for(let i=0;i<3;i++){const y=H*(phone?.58:.72)+i*(phone?14:10);const g=x.createLinearGradient(0,0,W,0);g.addColorStop(0,hex(cfg.glow,0));g.addColorStop(.6,hex(cfg.glow,.75-i*.25));g.addColorStop(1,hex(cfg.glow,0));x.fillStyle=g;x.fillRect(0,y,W,2);}}
 if(cfg.fx==='lines'){x.strokeStyle=hex(cfg.glow,.18);x.lineWidth=1;for(let i=0;i<14;i++){x.beginPath();const y=H*(i/14);x.moveTo(phone?0:W*.35,y);x.bezierCurveTo(W*.6,y+H*.2,W*.8,y-H*.2,W,y+H*.1);x.stroke();}}
 x.restore();}
window.frame=(t)=>{
 const g=x.createLinearGradient(0,0,0,H);g.addColorStop(0,cfg.bg[0]);g.addColorStop(1,cfg.bg[1]);x.fillStyle=g;x.fillRect(0,0,W,H);
 const br=.55+.12*Math.sin(t/T*6.283);const rg=x.createRadialGradient(cx,cy,0,cx,cy,phone?W*.75:H*1.1);rg.addColorStop(0,hex(cfg.glow,.30*br));rg.addColorStop(1,hex(cfg.glow,0));x.fillStyle=rg;x.fillRect(0,0,W,H);
 fx(t);
 if(!ims.length)return c.toDataURL('image/jpeg',.9).slice(23);const z=1+.025*(.5-.5*Math.cos(t/T*6.283));const n=ims.length;
 const ws=ims.map((im,i)=>pw*(n>1?.66*cfg.rel[i]/Math.max(...cfg.rel):1)),fit=Math.min(1,...ims.map((im,i)=>(phone?H*.42:H*.7)/(ws[i]*im.naturalHeight/im.naturalWidth)));
 ims.forEach((im,i)=>{const w=ws[i]*fit*z,h=w*im.naturalHeight/im.naturalWidth;const ox=n>1?(i?.24:-.24)*pw:0,oy=n>1?(i?h*.12:-h*.06):0;const px=cx+ox-w/2,py=cy+oy-h/2;
  x.save();x.fillStyle='rgba(0,0,0,.5)';x.filter='blur('+(phone?24:18)+'px)';x.beginPath();x.ellipse(cx+ox,py+h*.97,w*.42,h*.05,0,0,7);x.fill();x.restore();x.drawImage(im,px,py,w,h);});
 return c.toDataURL('image/jpeg',.92).slice(23);};
</script>`;

const port = 9800 + Math.floor(Math.random() * 100);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=/tmp/nd-ban-chrome-${port}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let l; for (let i = 0; i < 60 && !l; i++) { try { l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(l.find((t) => t.type === 'page').webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map(); ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => (await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true })).result?.result?.value;
await send('Page.enable');

for (const [name, cfg] of Object.entries(S)) {
  if (only.length && !only.includes(name)) continue;
  for (const [suf, W, H] of [['d', 1920, 1080], ['m', 1080, 1920]]) {
    const hf = path.join(TMP, `${name}-${suf}.html`); fs.writeFileSync(hf, page(cfg, W, H, suf === 'm'));
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await send('Page.navigate', { url: 'file://' + hf }); await sleep(800);
    for (let i = 0; i < 50 && !(await ev('typeof window.ready')); i++) await sleep(100);
    await ev('window.ready');
    if (cfg.kind === 'still') {
      fs.writeFileSync(path.join(OUT, `${name}-${suf}.jpg`), Buffer.from(await ev('frame(1.5)'), 'base64'));
    } else {
      const dir = fs.mkdtempSync(path.join(TMP, name + suf));
      for (let f = 0; f < N; f++) fs.writeFileSync(path.join(dir, String(f).padStart(4, '0') + '.jpg'), Buffer.from(await ev(`frame(${f / FPS})`), 'base64'));
      const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(dir, '%04d.jpg'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '27', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', path.join(OUT, `${name}-${suf}.mp4`)]);
      if (r.status) throw new Error(String(r.stderr));
    }
    console.log(name, suf, 'ok');
  }
}
ws.close(); chrome.kill(); fs.rmSync(TMP, { recursive: true, force: true });
