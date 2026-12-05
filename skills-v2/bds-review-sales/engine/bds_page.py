"""Ráp index.html: CSS + lớp ảnh vệ tinh + lớp phủ từng cảnh + JS timeline (GSAP, tất định)."""
import json
import os
import shutil

import bds_build as B
import bds_styles as ST

CSS = r"""
@font-face{font-family:"BVP";font-weight:500;src:url(assets/fonts/BeVietnamPro-Medium.ttf)}
@font-face{font-family:"BVP";font-weight:700;src:url(assets/fonts/BeVietnamPro-Bold.ttf)}
@font-face{font-family:"BVP";font-weight:800;src:url(assets/fonts/BeVietnamPro-ExtraBold.ttf)}
@font-face{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}
@font-face{font-family:"BarlowC";font-weight:700;src:url(assets/fonts/BarlowCondensed-Bold.ttf)}
@font-face{font-family:"BarlowC";font-weight:800;src:url(assets/fonts/BarlowCondensed-ExtraBold.ttf)}
@font-face{font-family:"Mono";font-weight:400;src:url(assets/fonts/IBMPlexMono-Regular.ttf)}
@font-face{font-family:"Mono";font-weight:700;src:url(assets/fonts/IBMPlexMono-Bold.ttf)}
html,body{margin:0;background:#000}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;background:radial-gradient(circle at 50% 40%,#2c3a25,#0d130c);font-family:"BVP","Inter",sans-serif;perspective:1400px}
#mapstage{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:50% 45%;transform-style:preserve-3d}
#map,#dim,#clouds,.ov,.panel{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden}
.lay{position:absolute;left:0;top:0;transform-origin:0 0;
 -webkit-mask-image:linear-gradient(90deg,transparent 0,#000 5%,#000 95%,transparent 100%),linear-gradient(180deg,transparent 0,#000 5%,#000 95%,transparent 100%);
 -webkit-mask-composite:source-in;mask-composite:intersect}
#dim{background:#000;opacity:0}
.ovsvg{position:absolute;left:0;top:0;overflow:visible}
.at{position:absolute;width:0;height:0}
.cw{position:absolute;left:-450px;width:900px;bottom:0;display:flex;justify-content:center;align-items:flex-end}
.cm{position:absolute;left:-460px;width:920px;top:-160px;height:320px;display:flex;justify-content:center;align-items:center}
.pin{position:absolute;left:-30px;top:-80px;width:60px;height:80px}
.pinsvg{width:60px;height:80px;filter:drop-shadow(0 6px 6px rgba(0,0,0,.6))}
.ring{position:absolute;left:-40px;top:-20px;width:80px;height:40px;border-radius:50%;border:4px solid #ff4d57;opacity:0}
.tag{padding:7px 18px;background:linear-gradient(#11444e,#0a2a31);border:3px solid #3fd3ea;border-radius:6px;color:#fff;
 font:800 italic 26px/1.2 "BVP";letter-spacing:.5px;box-shadow:0 0 18px rgba(63,211,234,.55);white-space:nowrap}
.priceb{position:absolute;left:50px;top:290px;width:980px;box-sizing:border-box}
.pre{font:800 italic 50px/1.2 "BVP";color:#fff;text-shadow:0 3px 0 #000,0 6px 16px rgba(0,0,0,.8)}
.price{font:800 italic 176px/1.2 "BVP";color:#f3192b;letter-spacing:-3px;white-space:nowrap;transform-origin:25% 60%;
 text-shadow:0 2px 0 #ffd5d5,0 5px 0 #b10f1e,0 9px 0 #870a16,0 13px 0 #5e0610,0 24px 30px rgba(0,0,0,.65)}
.sub{margin-top:4px;font:800 italic 54px/1.2 "BVP";color:#ffe14a;text-shadow:0 3px 0 #000,0 0 14px rgba(0,0,0,.85)}
.bigt{position:absolute;left:40px;width:1000px;box-sizing:border-box;text-align:center;transform:translateY(-50%)}
.big1,.big2{font:800 italic 140px/1.18 "BVP";letter-spacing:-2px;white-space:normal;overflow-wrap:break-word}
.big1{color:#fff;text-shadow:0 4px 0 #0f8a55,0 8px 0 #0b6a41,0 12px 0 #074d2f,0 22px 34px rgba(0,0,0,.7)}
.big2{color:#ff2335;text-shadow:0 4px 0 #fff,0 8px 0 #a50d1b,0 12px 0 #6a0711,0 22px 34px rgba(0,0,0,.7)}
.alab{text-align:center}
.al1,.al2{font:800 italic 62px/1.2 "BVP";white-space:nowrap;paint-order:stroke fill}
.al1{color:#ff2b3a;-webkit-text-stroke:3px #fff;text-shadow:0 6px 16px rgba(0,0,0,.7)}
.al2{color:#fff;text-shadow:0 3px 0 #000,0 8px 18px rgba(0,0,0,.8)}
.llab{font:800 italic 46px/1.2 "BVP";color:#ffd21a;-webkit-text-stroke:2px #151515;paint-order:stroke fill;white-space:nowrap;text-shadow:0 0 14px rgba(0,0,0,.8)}
.ltag{font:800 italic 32px/1.2 "BVP";color:#fff;background:#1b2f9e;border:3px solid #fff;border-radius:5px;padding:4px 14px;white-space:nowrap;box-shadow:0 6px 14px rgba(0,0,0,.5)}
.poi{position:absolute;left:-25px;top:-25px;transform-origin:25px 25px}
.pi{width:50px;height:50px;box-sizing:border-box;background:#121212;border:3px solid #ffd21a;border-radius:9px;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 12px rgba(0,0,0,.7)}
.pi svg{width:32px;height:32px}
.pl{position:absolute;top:2px;left:60px;font:700 27px/1.2 "BVP";color:#fff;white-space:normal;width:max-content;max-width:360px;
 background:rgba(8,12,18,.72);padding:5px 11px;border-radius:7px;text-shadow:0 2px 3px #000;box-sizing:border-box}
.poi.l .pl{left:auto;right:60px;text-align:right}
.callout{position:absolute;background:#fff;padding:5px;border-radius:4px;box-shadow:0 12px 26px rgba(0,0,0,.65)}
.callout img{display:block;width:100%;height:160px;object-fit:cover}
.cl{background:#111;color:#fff;font:700 26px/1.25 "BVP";padding:6px 8px;text-align:center}
.inset{position:absolute;left:60px;top:1190px;width:470px;height:320px;border:7px solid #fff;overflow:hidden;background:#222;box-shadow:0 16px 34px rgba(0,0,0,.65)}
.inset img,.inset video,.pframe img,.pframe video,.bph img,.bph video,.mimg,.mvid{display:block;width:100%;height:100%;object-fit:cover}
.map-card{position:absolute;left:56px;right:56px;bottom:170px;height:520px;border-radius:18px;overflow:hidden;border:4px solid rgba(255,255,255,.85);background:#111;box-shadow:0 20px 44px rgba(0,0,0,.7)}
.minset-cap{position:absolute;left:0;right:0;bottom:0;padding:14px 22px;background:linear-gradient(transparent,rgba(0,0,0,.85));color:#fff;font:700 30px/1.25 "BVP"}
.hero-media{position:absolute;inset:0;overflow:hidden;background:#090a0d}
.hero-card{position:absolute;left:0;right:0;bottom:0;padding:120px 60px 170px;background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.78) 38%,rgba(0,0,0,.95) 100%);box-sizing:border-box}
.hero-addr{margin-top:16px;font:700 34px/1.3 "BVP";color:rgba(255,255,255,.9)}
.badge-pill{display:inline-block;padding:8px 22px;margin-bottom:14px;border-radius:999px;background:#e3262f;color:#fff;font:800 26px/1.2 "BVP";letter-spacing:1.4px;text-transform:uppercase}
.split-bottom{position:absolute;left:0;right:0;top:980px;bottom:0;overflow:hidden;background:#111;border-top:6px solid #fff}
.split-bar{position:absolute;left:44px;right:44px;top:790px;padding:24px 32px;border-radius:18px;background:rgba(10,14,22,.92);border:3px solid rgba(255,255,255,.85);color:#fff;box-shadow:0 18px 40px rgba(0,0,0,.65);text-align:center;box-sizing:border-box}
.split-pre{font:700 26px/1.2 "BVP";letter-spacing:1.2px;opacity:.85}
.split-price{font:800 84px/1.1 "BVP";color:#ffe14a;margin-top:4px}
.split-sub{font:700 32px/1.25 "BVP";color:#fff;margin-top:6px}
.min-card{position:absolute;left:64px;right:64px;top:50%;transform:translateY(-50%);padding:48px 44px;border-radius:24px;background:rgba(10,12,18,.84);border:2px solid rgba(255,255,255,.35);text-align:center;box-shadow:0 24px 60px rgba(0,0,0,.65);box-sizing:border-box}
.min-addr{margin-top:18px;font:700 32px/1.3 "BVP";color:rgba(255,255,255,.88)}
.pplan-img{position:absolute;left:90px;top:110px;width:900px;height:580px;border-radius:16px;overflow:hidden;border:4px solid rgba(255,255,255,.75);box-shadow:0 16px 36px rgba(0,0,0,.55);background:#111}
.pplan-img img{width:100%;height:100%;object-fit:contain;background:#fff}
.spec-hero{position:absolute;left:70px;top:110px;width:940px;height:520px;border-radius:18px;overflow:hidden;border:4px solid rgba(255,255,255,.7);box-shadow:0 18px 42px rgba(0,0,0,.6);background:#111}
.spec-hero img{width:100%;height:100%;object-fit:cover}
.kpi-row{position:absolute;left:70px;right:70px;top:170px;display:flex;gap:20px;justify-content:center}
.kpi-box{flex:1;padding:24px 18px;border-radius:14px;background:rgba(255,255,255,.08);border:2px solid rgba(255,255,255,.28);text-align:center;box-sizing:border-box}
.kpi-lbl{font:700 22px/1.2 "Mono","Inter",sans-serif;color:rgba(255,255,255,.72);letter-spacing:1px}
.kpi-val{margin-top:10px;font:800 38px/1.15 "BVP";color:#ffe14a;overflow-wrap:break-word}
.tour-slide{position:absolute;inset:0;overflow:hidden;background:#0a0b0e}
.tour-scrim{position:absolute;left:0;right:0;bottom:0;height:460px;background:linear-gradient(transparent,rgba(0,0,0,.85));pointer-events:none}
.tour-idx{position:absolute;right:46px;top:90px;padding:8px 18px;border-radius:999px;background:rgba(0,0,0,.62);border:1.5px solid rgba(255,255,255,.5);color:#fff;font:700 26px/1 "Mono","Inter",sans-serif}
.tour-cap{position:absolute;left:60px;right:60px;bottom:220px;text-align:center;font:800 46px/1.25 "BVP";color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95)}
.quote{position:absolute;left:55px;right:55px;text-align:center;font:800 italic 46px/1.25 "BVP";text-transform:uppercase;text-shadow:0 3px 0 #000,0 0 20px rgba(0,0,0,.95)}
.quote .w,.btit .w{display:inline-block}
.cta{position:absolute;left:40px;width:1000px;top:1120px;box-sizing:border-box;text-align:center}
.c1{font:800 italic 66px/1.2 "BVP";color:#f6ff3a;-webkit-text-stroke:4px #0c3a10;paint-order:stroke fill;text-shadow:0 6px 0 #0c3a10,0 12px 22px rgba(0,0,0,.7)}
.c2{margin-top:12px;font:800 italic 52px/1.2 "BVP";color:#ff2335;-webkit-text-stroke:4px #fff;paint-order:stroke fill;text-shadow:0 8px 20px rgba(0,0,0,.7)}
.c3{margin:24px auto 0;width:max-content;max-width:960px;box-sizing:border-box;background:#e3262f;color:#fff;font:800 54px/1.2 "BVP";padding:10px 34px;border-radius:70px;border:4px solid #fff;box-shadow:0 10px 24px rgba(0,0,0,.6)}
.panel{background:linear-gradient(180deg,#000 0%,#02030b 50%,#091a86 100%)}
.grid{position:absolute;left:0;top:0;width:1080px;height:1920px;
 background-image:linear-gradient(rgba(255,255,255,.14) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.14) 2px,transparent 2px);
 background-size:90px 90px}
.pplan{position:absolute;left:140px;top:110px;width:800px;height:600px;filter:drop-shadow(0 0 22px rgba(46,168,255,.45))}
.lcard{position:absolute;left:80px;right:80px;top:750px;max-height:830px;box-sizing:border-box;overflow:hidden;border:3px solid #e8f01e;padding:26px 28px 32px;text-align:center;background:rgba(0,0,0,.35)}
.lt{font:800 italic 52px/1.22 "BVP";color:#f4f42a;overflow-wrap:break-word}
.ll{margin-top:14px;font:500 italic 38px/1.22 "BVP";color:#fff;overflow-wrap:break-word}
.lv{font:700 italic 42px/1.22 "BVP";color:#ff2b3a;overflow-wrap:break-word}
.ln{margin-top:14px;font:700 italic 34px/1.22 "BVP";color:#e8f01e;overflow-wrap:break-word}
.pframe{position:absolute;border:7px solid #fff;background:#222;box-shadow:0 18px 40px rgba(0,0,0,.7)}
.pcap,.bcap{position:absolute;left:0;right:0;top:calc(100% + 14px);bottom:auto;text-align:center;font:800 italic 36px/1.22 "BVP";color:#fff;text-shadow:0 3px 0 #000,0 0 12px rgba(0,0,0,.9);overflow-wrap:break-word}
.pframe.compact .pcap{font-size:30px}
.bitem{position:absolute;left:0;top:0;width:1080px;height:1920px}
.bicon{position:absolute;left:420px;top:150px;width:240px;height:228px}
.bicon svg{width:100%;height:100%}
.btit{position:absolute;left:60px;right:60px;top:405px;text-align:center;font:800 46px/1.25 "BVP";color:#fff}
.bph{position:absolute;border:6px solid #fff;background:#222;box-shadow:0 16px 36px rgba(0,0,0,.7)}
.bph.one{left:130px;top:580px;width:820px;height:520px}
.bph.two.t0{left:190px;top:560px;width:700px;height:380px}
.bph.two.t1{left:190px;top:1080px;width:700px;height:380px}
.bitem.solo .bicon{left:330px;top:520px;width:420px;height:400px}
.bitem.solo .btit{top:980px;font-size:58px}
#clouds{pointer-events:none}
.cloud{position:absolute;border-radius:50%;background:radial-gradient(circle,rgba(255,255,255,.97) 0%,rgba(255,255,255,.85) 38%,rgba(255,255,255,0) 70%)}
#attr{position:absolute;right:22px;bottom:16px;font:500 18px/1.2 "Inter";color:rgba(255,255,255,.6);text-shadow:0 1px 2px #000}
#caps{position:absolute;left:50px;right:50px;bottom:110px;height:150px;display:flex;align-items:center;justify-content:center;pointer-events:none;z-index:20}
.cap{position:absolute;left:0;right:0;text-align:center;font:800 46px/1.28 "BVP";color:#fff;-webkit-text-stroke:2px rgba(0,0,0,.65);paint-order:stroke fill;text-shadow:0 3px 0 #000,0 5px 16px rgba(0,0,0,.95);opacity:0}
.cap .w{display:inline-block;margin:0 .16em}
"""

JS = r"""
(function(){
const D = __DATA__;
const tl = gsap.timeline({paused:true});
const Q = (s, r) => Array.from((r || document).querySelectorAll(s));
// Tự co cỡ chữ nếu tràn khung ngang/dọc để không mất chữ ở mép 1080x1920
const fitW = (sel, maxW) => Q(sel).forEach(el => {
  const sw = el.scrollWidth;
  if (sw > maxW) {
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs > 18) el.style.fontSize = Math.max(18, Math.floor(fs * (maxW / sw) * 0.96)) + 'px';
  }
});
fitW('.big1,.big2,.price,.split-price,.c1,.c2,.c3', 950);
fitW('.al1,.al2,.llab,.ltag,.tag,.lt,.tour-cap', 840);
Q('.lcard').forEach(card => {
  if (card.scrollHeight > 820) {
    const k = Math.max(0.65, 810 / card.scrollHeight);
    Q('.lt,.ll,.lv,.ln', card).forEach(el => { el.style.fontSize = Math.floor(parseFloat(getComputedStyle(el).fontSize) * k) + 'px'; });
  }
});
D.cam.forEach(([t, d, ease, st]) => st.forEach(([id, x, y, s]) => {
  if (d <= 0) tl.set('#' + id, {x: x, y: y, scale: s}, t);
  else tl.to('#' + id, {x: x, y: y, scale: s, duration: d, ease: ease}, t);
}));
D.vis.forEach(([t, ids]) => D.layers.forEach(id => tl.set('#' + id, {autoAlpha: ids.indexOf(id) >= 0 ? 1 : 0}, t)));
D.dim.forEach(([t, v]) => tl.to('#dim', {opacity: v, duration: 0.4}, t));
if ((D.stage || []).length) tl.set('#mapstage', {scale: 1, rotationX: 0, rotation: 0}, 0);
(D.stage || []).forEach(([t, d, sc, rx, rz]) => {
  tl.to('#mapstage', {scale: sc, rotationX: rx, rotation: rz, duration: d, ease: 'sine.inOut'}, t);
});
if (D.intro) tl.fromTo('#clouds', {opacity: 1, scale: 1}, {opacity: 0, scale: 2.8, duration: 1.9, ease: 'power2.in'}, 0.1);
Q('[data-fx]').forEach(el => {
  const fx = el.dataset.fx, t = parseFloat(el.dataset.t || '0'), d = parseFloat(el.dataset.d || '0.6');
  if (fx === 'pop') tl.fromTo(el, {opacity: 0, scale: 0.2}, {opacity: 1, scale: 1, duration: 0.45, ease: 'back.out(2.2)'}, t);
  else if (fx === 'fade') tl.fromTo(el, {opacity: 0}, {opacity: 1, duration: 0.35}, t);
  else if (fx === 'up') tl.fromTo(el, {opacity: 0, y: 40}, {opacity: 1, y: 0, duration: 0.5, ease: 'power2.out'}, t);
  else if (fx === 'drop') tl.fromTo(el, {opacity: 0, y: -90}, {opacity: 1, y: 0, duration: 0.6, ease: 'bounce.out'}, t);
  else if (fx === 'zoomtext') tl.fromTo(el, {opacity: 0, scale: 2.3}, {opacity: 1, scale: 1, duration: 0.7, ease: 'power3.out'}, t);
  else if (fx === 'line') {
    tl.fromTo(el, {opacity: 0}, {opacity: 1, duration: 0.01}, t);
    Q('.mk', el).forEach(m => { const L = parseFloat(m.dataset.len); tl.fromTo(m, {strokeDashoffset: L}, {strokeDashoffset: 0, duration: d, ease: 'power1.inOut'}, t); });
  } else if (fx === 'area') {
    const L = parseFloat(el.dataset.len);
    tl.fromTo(el, {fillOpacity: 0, strokeDashoffset: L}, {fillOpacity: parseFloat(el.dataset.op), strokeDashoffset: 0, duration: 1.1, ease: 'power2.out'}, t);
  } else if (fx === 'plan') {
    const b = Q('.pb', el), lots = Q('.lot', el);
    if (b.length) tl.fromTo(b, {opacity: 0}, {opacity: 1, duration: 0.4}, t);
    if (lots.length) tl.fromTo(lots, {opacity: 0}, {opacity: 1, duration: 0.25, stagger: Math.min(0.05, 1.2 / lots.length)}, t + 0.2);
  } else if (fx === 'slide') {
    const f = (el.dataset.from || '0,600,0').split(',').map(parseFloat);
    tl.fromTo(el, {opacity: 0, x: f[0], y: f[1], rotation: f[2] * 2}, {opacity: 1, x: 0, y: 0, rotation: f[2], duration: 0.7, ease: 'power3.out'}, t);
  } else if (fx === 'type') {
    const ch = Q('.ch', el);
    if (ch.length) tl.fromTo(ch, {opacity: 0}, {opacity: 1, duration: 0.01, stagger: Math.min(0.035, 1.2 / ch.length)}, t);
  } else if (fx === 'words') {
    const w = Q('.w', el);
    if (w.length) tl.fromTo(w, {opacity: 0, y: 24}, {opacity: 1, y: 0, duration: 0.35, stagger: 0.08, ease: 'power2.out'}, t);
  } else if (fx === 'pulse') {
    const end = parseFloat(el.dataset.until);
    for (let a = t + 0.4; a < end - 1.2; a += 1.6)
      tl.fromTo(el, {opacity: 0.9, scale: 0.4}, {opacity: 0, scale: 2.2, duration: 1.3, ease: 'power1.out', immediateRender: false}, a);
  } else if (fx === 'griddrift') {
    const end = parseFloat(el.dataset.until);
    tl.fromTo(el, {backgroundPosition: '0px 0px'}, {backgroundPosition: '0px 180px', duration: Math.max(0.5, end - t), ease: 'none'}, t);
  } else if (fx === 'kenburns') {
    tl.fromTo(el, {scale: 1.0}, {scale: 1.09, duration: Math.max(0.5, d), ease: 'none'}, t);
  }
});
Q('[data-exit]').forEach(el => { const t = parseFloat(el.dataset.exit); if (!isNaN(t)) tl.to(el, {opacity: 0, duration: 0.25}, t); });
const capsEl = document.getElementById('caps');
if (capsEl) D.caps.forEach(([a, b, txt]) => {
  const c = document.createElement('div'); c.className = 'cap';
  c.innerHTML = txt.split(' ').map(w => '<span class="w">' + w + '</span>').join(' ');
  capsEl.appendChild(c);
  tl.set(c, {opacity: 1}, a).set(c, {opacity: 0}, b);
  const ws = c.querySelectorAll('.w'), step = (b - a) / Math.max(1, ws.length);
  ws.forEach((w, j) => { const t0 = a + j * step; tl.to(w, {color: '#CBF73E', scale: 1.18, duration: 0.08}, t0).to(w, {color: '#ffffff', scale: 1, duration: 0.1}, t0 + step * 0.85); });
});
window.__timelines = window.__timelines || {};
window.__timelines['root'] = tl;
})();
"""

DEFS = """<svg width="0" height="0" style="position:absolute"><defs>
<filter id="glow6" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="glow10" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="9"/></filter>
<linearGradient id="riverGrad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1080" y2="1920">
<stop offset="0" stop-color="#2ff3ff"/><stop offset=".5" stop-color="#6dffb0"/><stop offset="1" stop-color="#d6ff3a"/></linearGradient>
</defs></svg>"""

CLOUDS = [(-260, -120, 900), (480, -220, 980), (-300, 700, 1000), (520, 820, 900), (60, 1500, 1100), (-100, 260, 700), (600, 1300, 800)]


def ensure_assets(proj, repo):
    shared = os.path.join(repo, "skills-v2", "_shared")
    a = os.path.join(proj, "assets")
    os.makedirs(os.path.join(a, "fonts"), exist_ok=True)
    if not os.path.isfile(os.path.join(a, "gsap.min.js")):
        shutil.copy(os.path.join(shared, "gsap.min.js"), a)
    for f in os.listdir(os.path.join(shared, "fonts")):
        if not os.path.isfile(os.path.join(a, "fonts", f)):
            shutil.copy(os.path.join(shared, "fonts", f), os.path.join(a, "fonts"))
    for f in os.listdir(os.path.join(shared, "audio")):
        if f.endswith(".wav") and not os.path.isfile(os.path.join(a, f)):
            shutil.copy(os.path.join(shared, "audio", f), a)
    meta_p = os.path.join(proj, "meta.json")
    meta = json.load(open(meta_p, encoding="utf-8")) if os.path.isfile(meta_p) else {}
    meta.update({"id": meta.get("id") if meta.get("id") not in (None, "starter") else os.path.basename(proj),
                 "name": meta.get("name") or os.path.basename(proj), "width": 1080, "height": 1920, "fps": 30})
    json.dump(meta, open(meta_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    hf = os.path.join(proj, "hyperframes.json")
    if not os.path.isfile(hf):
        json.dump({"paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}},
                  open(hf, "w", encoding="utf-8"), indent=2)


def _chunk_captions(text, a, b, max_words=6):
    """Chia phụ đề thành từng cụm ngắn 5-6 chữ, tránh mồ côi 1-2 chữ ở cuối."""
    words = str(text or "").split()
    if not words:
        return []
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 3 and w[-1:] in ",;:–-"):
            chunks.append(cur)
            cur = []
    if cur:
        if chunks and len(cur) <= 2 and len(chunks[-1]) >= 4:
            merged = chunks.pop() + cur
            mid = (len(merged) + 1) // 2
            chunks.extend([merged[:mid], merged[mid:]])
        else:
            chunks.append(cur)
    weights = [max(1, sum(len(w) for w in ch) + len(ch)) for ch in chunks]
    tot_w = sum(weights)
    span = max(0.05, b - a)
    out, t = [], a
    for i, (ch, wt) in enumerate(zip(chunks, weights)):
        t2 = b if i == len(chunks) - 1 else t + span * (wt / tot_w)
        out.append([round(t, 3), round(t2, 3), " ".join(ch)])
        t = t2
    return out


def build_page(proj, sb, geo, repo, log=print):
    ensure_assets(proj, repo)
    style_id = sb.get("style") or "satellite-sales"
    st_cfg = ST.get_style(style_id)
    times, total, real = B.load_timing(proj, sb)
    wins = B.scene_windows(sb, times, total)
    views = B.scene_views(sb, geo)
    layers = [dict(l, id=f"L{l['L']}") for l in geo.get("layers", [])]
    cam, vis, arrivals = B.camera(layers, sb, views, wins)
    stage = B.stage_motion(sb, views, wins, arrivals)
    scenes = sb["scenes"]
    map_ovs, panels, sfx, dims = [], [], [], []
    vid_track = [10]

    def next_vid_track():
        v = vid_track[0]
        vid_track[0] += 1
        return v

    for ev in cam:
        if ev[1] >= 0.8:
            sfx.append((ev[0], "whoosh"))
    last = len(scenes) - 1
    for k, sc in enumerate(scenes):
        w = wins[k]
        st, en = round(w["start"], 3), round(w["end"], 3)
        dur = round(max(0.1, en - st), 3)
        ex = "" if k == last else f' data-exit="{round(en - 0.28, 3)}"'
        if views[k] is None:
            inner, ev = B.panel_html(k, sc, sb, w, proj, track_fn=next_vid_track)
            panels.append(f'<div id="p{k}" class="panel clip" data-start="{st}" data-duration="{dur}" data-track-index="4" '
                          f'data-fx="fade" data-t="{st}"{ex}>{inner}</div>')
        else:
            inner, ev = B.map_overlay(k, sc, sb, geo, views[k], w, arrivals.get(k, st + 0.3), proj, track_fn=next_vid_track)
            map_ovs.append(f'<div id="s{k}" class="ov clip" data-start="{st}" data-duration="{dur}" data-track-index="3"{ex}>{inner}</div>')
            dims.append([st, float(sc.get("dim", B.TYPE_DEF.get(sc.get("type"), {}).get("dim", 0)))])
        sfx += ev
    lay_html = "".join(f'<img id="{l["id"]}" class="lay" src="{l["src"]}" alt="" style="width:{l["cols"]*256}px;height:{l["rows"]*256}px">'
                       for l in layers)
    intro = bool(scenes) and scenes[0].get("type") == "hook" and bool(layers)
    clouds = ""
    if intro:
        blobs = "".join(f'<div class="cloud" style="left:{x}px;top:{y}px;width:{s}px;height:{int(s*0.8)}px"></div>' for x, y, s in CLOUDS)
        clouds = f'<div id="clouds" class="clip" data-start="0" data-duration="2.2" data-track-index="5">{blobs}</div>'
    audio = ""
    for name in ("mix.wav", "vo.wav"):
        if os.path.isfile(os.path.join(proj, "assets", name)):
            audio = (f'<audio id="mix" src="assets/{name}" data-start="0" data-duration="{total}" data-track-index="9" '
                     f'data-volume="1"></audio>')
            break
    caps = []
    if sb.get("captions"):
        flat = B.flatten(sb)
        for f, (a, b) in zip(flat, times):
            caps.extend(_chunk_captions(f["text"], a, b, max_words=6))
    data = {"cam": cam, "vis": vis, "layers": [l["id"] for l in layers], "dim": dims, "stage": stage, "intro": intro, "caps": caps}
    credit = f'<div id="attr" class="clip" data-start="0" data-duration="{total}" data-track-index="6">Ảnh vệ tinh: Esri, Maxar</div>' if layers else ""
    capdiv = f'<div id="caps" class="clip" data-start="0" data-duration="{total}" data-track-index="7"></div>' if caps else ""
    full_css = CSS + "\n" + st_cfg["css"]
    js_out = JS.replace("#CBF73E", st_cfg.get("caption_hi", "#CBF73E")).replace(
        "__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    )
    doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{B.esc(sb.get("title", "Review BĐS"))}</title>
<script src="assets/gsap.min.js"></script>
<style>{full_css}</style></head><body>
{DEFS}
<div id="root" class="st-{B.esc(style_id)}" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="mapstage">
    <div id="map" class="clip" data-start="0" data-duration="{total}" data-track-index="0">{lay_html}</div>
    <div id="dim" class="clip" data-start="0" data-duration="{total}" data-track-index="1"></div>
{chr(10).join(map_ovs)}
  </div>
{chr(10).join(panels)}
  {clouds}
  {credit}
  {capdiv}
  {audio}
{B.sfx_tags(proj, sfx, total)}
</div>
<script>{js_out}</script>
</body></html>
"""
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(doc)
    return {"total": total, "scenes": len(scenes), "layers": len(layers), "real_timing": real, "cam": len(cam), "style": style_id}
