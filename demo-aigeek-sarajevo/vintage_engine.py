"""AI Geek Documentary — Vintage 2D Silent-Film Insert (PIL + NumPy, 1080p @ 30fps).
Insert range: 13.40s (f402) to 18.60s (f558) = 5.20s (156 frames).
"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = r"d:\Downloads\git\vidskill\demo-aigeek-sarajevo"
W, H, FPS = 1920, 1080, 30
F0, F1 = 402, 558  # 13.40s -> 18.60s
T0, T1 = F0 / FPS, F1 / FPS
S2 = T0 + 1.65     # 15.05s: side-view street action scene
S3 = T0 + 3.95     # 17.35s: intertitle card
SHOT_T = 16.95     # synced to "Hai phát súng vang lên."

MONO = r"d:\Downloads\git\vidskill\skills-v2\_shared\fonts\IBMPlexMono-Bold.ttf"
SERIF = r"C:\Windows\Fonts\timesbd.ttf"
INK = (52, 38, 26); PAPER = (226, 208, 172); MID = (150, 124, 92); DARK = (88, 66, 46); RED = (182, 42, 34)

_FC = {}
def F(p, s):
    k = (p, int(s))
    if k not in _FC: _FC[k] = ImageFont.truetype(p, int(s))
    return _FC[k]

def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = cl(x); return x*x*(3 - 2*x)

def J(t, k, a=2.0):
    q = int(t * 12)
    r = np.random.default_rng(q * 97 + k)
    return float(r.uniform(-a, a))

def wline(d, pts, t, k, fill=INK, w=5):
    pts = [(x + J(t, k+i), y + J(t, k+i+50)) for i, (x, y) in enumerate(pts)]
    d.line(pts, fill=fill, width=w, joint="curve")

def wpoly(d, pts, t, k, fill, outline=INK, w=4):
    pts = [(x + J(t, k+i, 1.5), y + J(t, k+i+50, 1.5)) for i, (x, y) in enumerate(pts)]
    d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=outline, width=w)

# ---------------- scene 1: sepia schematic street map ----------------
QUAY_Y = 640
PATH = [(1650, QUAY_Y), (960, QUAY_Y), (930, 595), (930, 470)]

def map_scene(t):
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    for y in range(0, H, 60): d.line([(0, y), (W, y)], fill=(214, 195, 158), width=1)
    river = [(x, 760 + 18*math.sin(x/140.0)) for x in range(-20, W+40, 40)]
    d.line(river, fill=MID, width=70)
    wline(d, [(x, y-36) for x, y in river], t, 1, DARK, 3)
    wline(d, [(x, y+36) for x, y in river], t, 2, DARK, 3)

    for x0 in range(80, W, 300):
        for y0 in (180, 380):
            if 860 < x0+130 < 1010: continue
            wpoly(d, [(x0, y0), (x0+220, y0), (x0+220, y0+150), (x0, y0+150)], t, x0+y0, (205, 184, 146), DARK, 3)

    wline(d, [(0, QUAY_Y), (W, QUAY_Y)], t, 10, INK, 34); d.line([(0, QUAY_Y), (W, QUAY_Y)], fill=PAPER, width=24)
    wline(d, [(930, QUAY_Y), (930, 120)], t, 20, INK, 30); d.line([(930, QUAY_Y-14), (930, 120)], fill=PAPER, width=20)
    wpoly(d, [(895, 700), (965, 700), (965, 830), (895, 830)], t, 30, (210, 190, 150), INK, 4)

    f = F(MONO, 26)
    d.text((1300, QUAY_Y+30), "BẾN APPEL", font=f, fill=INK)
    tx = Image.new("RGBA", (420, 44), (0, 0, 0, 0))
    ImageDraw.Draw(tx).text((0, 0), "PHỐ FRANZ JOSEPH", font=f, fill=INK)
    txr = tx.rotate(90, expand=True)
    im.paste(txr, (968, 120), txr)
    d.text((990, 800), "CẦU LATIN", font=f, fill=INK)
    d.text((70, 56), "SARAJEVO  ·  28 THÁNG 6, 1914", font=F(SERIF, 50), fill=INK)

    u = ease((t - T0 - 0.15) / 0.95)
    segs = [math.dist(PATH[i], PATH[i+1]) for i in range(3)]
    L = u * sum(segs); pos = PATH[0]; trail = [PATH[0]]
    for i, s in enumerate(segs):
        if L <= s:
            a, b = PATH[i], PATH[i+1]
            pos = (a[0] + (b[0]-a[0])*L/s, a[1] + (b[1]-a[1])*L/s)
            trail.append(pos); break
        L -= s; trail.append(PATH[i+1]); pos = PATH[i+1]

    for i in range(len(trail) - 1):
        a, b = trail[i], trail[i+1]; n = int(math.dist(a, b) // 22)
        for k in range(0, n, 2):
            p, q = k/max(n, 1), (k+1)/max(n, 1)
            d.line([(a[0]+(b[0]-a[0])*p, a[1]+(b[1]-a[1])*p), (a[0]+(b[0]-a[0])*q, a[1]+(b[1]-a[1])*q)], fill=RED, width=7)
    d.rounded_rectangle([pos[0]-26, pos[1]-17, pos[0]+26, pos[1]+17], 8, fill=INK)

    if t > T0 + 0.75:
        d.ellipse([1010-14, 585-14, 1010+14, 585+14], fill=INK)
        d.text((1040, 545), "G. PRINCIP"[:int((t-T0-0.75)*24)], font=f, fill=INK)
    if t > T0 + 1.00:
        u2 = cl((t - T0 - 1.00) / 0.30); pts = []
        for i in range(int(60*u2) + 2):
            th = -1.6 + 2*math.pi*1.05*i/60.0
            pts.append((960 + 120*math.cos(th) + J(t, i, 2), 540 + 95*math.sin(th) + J(t, i+9, 2)))
        d.line(pts, fill=RED, width=7)
        d.text((430, 465), "RẼ NHẦM — XE CHẾT MÁY"[:int((t-T0-1.02)*36)], font=F(MONO, 30), fill=RED)
    return im

# ---------------- scene 2: street side view ----------------
def car(d, x, y, t, spin):
    wpoly(d, [(x-300, y-40), (x+260, y-40), (x+300, y-110), (x+330, y-110), (x+330, y+20), (x-310, y+20)], t, 300, DARK)
    wpoly(d, [(x+220, y-40), (x+330, y-40), (x+330, y+20), (x+220, y+20)], t, 310, (70, 52, 36))
    wline(d, [(x+330, y-30), (x+350, y-30)], t, 320, INK, 10)
    wline(d, [(x-60, y-40), (x-140, y-210)], t, 330, INK, 8)
    wpoly(d, [(x-320, y-60), (x-240, y-200), (x-200, y-200), (x-260, y-40)], t, 335, (110, 88, 64))
    for px, k in ((x-150, 0), (x-60, 1), (x+120, 2)):
        wpoly(d, [(px-30, y-40), (px+30, y-40), (px+26, y-130), (px-26, y-130)], t, 340+k*10,
              (60, 46, 34) if k != 1 else (205, 196, 176))
        d.ellipse([px-22+J(t, k), y-178, px+22+J(t, k), y-132], fill=(196, 170, 136), outline=INK, width=3)
        if k == 0:
            d.ellipse([px-55, y-200, px+55, y-168], fill=(60, 46, 34), outline=INK, width=3)
            d.ellipse([px-25, y-225, px+25, y-180], fill=(60, 46, 34))
        if k == 1:
            d.rectangle([px-22, y-200, px+22, y-172], fill=(60, 46, 34))
            for f in range(7): wline(d, [(px, y-200), (px+30-f*10, y-245+abs(f-3)*6)], t, 360+f, (110, 120, 80), 5)
        if k == 2: d.rectangle([px-24, y-192, px+24, y-172], fill=INK)
    for wx in (x-200, x+200):
        d.ellipse([wx-75, y-35, wx+75, y+115], fill=(40, 30, 22))
        d.ellipse([wx-55, y-15, wx+55, y+95], fill=(120, 96, 70))
        for s in range(8):
            a = spin + s*math.pi/4
            d.line([(wx, y+40), (wx+52*math.cos(a), y+40+52*math.sin(a))], fill=INK, width=5)
        d.ellipse([wx-12, y+28, wx+12, y+52], fill=INK)

def figure(d, x, y, t, k, col=INK, arm=0.0, scale=1.0):
    s = scale
    wpoly(d, [(x-34*s, y), (x+34*s, y), (x+40*s, y-170*s), (x-40*s, y-170*s)], t, k, col, INK, 3)
    d.ellipse([x-26*s, y-230*s, x+26*s, y-172*s], fill=col)
    d.rectangle([x-30*s, y-238*s, x+30*s, y-222*s], fill=col)
    for lx in (-18, 18): wline(d, [(x+lx*s, y), (x+lx*s, y+120*s)], t, k+5+lx, col, int(18*s))
    sx, sy = x+30*s, y-150*s
    wline(d, [(sx, sy), (sx + 120*s*math.sin(arm*math.pi/2), sy + 120*s*math.cos(arm*math.pi/2))], t, k+9, col, int(16*s))

def street(t):
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    lt = t - S2
    for i in range(0, 520, 8):
        d.rectangle([0, i, W, i+8], fill=tuple(int(c*(0.92+0.08*i/520)) for c in PAPER))
    for i, x0 in enumerate([-40, 380, 760, 1240, 1640]):
        top = 150 + (i % 2)*70
        wpoly(d, [(x0, top), (x0+400, top), (x0+400, 760), (x0, 760)], t, 400+i*20,
              (196, 174, 138) if i % 2 else (182, 158, 122), INK, 4)
        for r in range(3):
            for c in range(3):
                wx, wy = x0+50+c*120, top+50+r*150
                if wy+90 < 640:
                    wpoly(d, [(wx, wy), (wx+70, wy), (wx+70, wy+100), (wx, wy+100)], t, 500+i*30+r*3+c, (98, 76, 54), INK, 3)

    wpoly(d, [(380, 560), (780, 560), (760, 620), (400, 620)], t, 600, (140, 112, 80))
    for k in range(8): d.line([(400+k*48, 562), (410+k*48, 618)], fill=PAPER, width=10)
    d.text((440, 640), "DELIKATESSEN", font=F(SERIF, 40), fill=INK)

    d.rectangle([0, 760, W, 820], fill=(170, 146, 110)); d.line([(0, 820), (W, 820)], fill=INK, width=5)
    d.rectangle([0, 820, W, H], fill=(196, 176, 140))
    for k in range(0, W, 140): d.line([(k, 960), (k+70, 960)], fill=(170, 150, 116), width=6)

    for i, cx in enumerate(range(80, W, 115)):
        if 560 < cx < 760: continue
        bob = math.sin(t*3 + i)*3
        figure(d, cx, 790+bob, t, 700+i*11, col=(118, 94, 68) if i % 2 else (100, 80, 58), arm=0, scale=0.8)

    if lt < 0.85: cx = 2320 - 1080*ease(lt/0.85)
    elif lt < 1.15: cx = 1240 + 28*ease((lt-0.85)/0.30)
    else: cx = 1268
    spin = -cx / 75.0
    jolt = math.sin(lt*60)*3.5 if 0.85 < lt < 1.15 else 0.0
    car(d, cx, 870 + jolt, t, spin)

    px = 600 + 175*ease((lt - 1.10)/0.55)
    arm = ease((lt - 1.55)/0.30)
    figure(d, px, 930, t, 900, col=(24, 18, 12), arm=arm, scale=1.25)
    if 1.15 < lt < 1.95:
        d.text((px-90, 500), "G. PRINCIP"[:int((lt-1.15)*22)], font=F(MONO, 32), fill=RED)
        d.line([(px, 540), (px, 650)], fill=RED, width=4)

    st = t - SHOT_T
    if st > 0:
        for k in range(6):
            r = 22 + st*70 + k*8; ox = px+200 + k*25 + st*45; oy = 700 - k*10 - st*32
            if st < 1.2:
                d.ellipse([ox-r, oy-r, ox+r, oy+r], fill=(236, 226, 206))
    return im

def intertitle():
    im = Image.new("RGB", (W, H), (18, 14, 10)); d = ImageDraw.Draw(im)
    d.rectangle([180, 140, W-180, H-140], outline=(200, 180, 140), width=4)
    d.rectangle([200, 160, W-200, H-160], outline=(200, 180, 140), width=1)
    for (x, y) in ((200, 160), (W-200, 160), (200, H-160), (W-200, H-160)):
        d.ellipse([x-12, y-12, x+12, y+12], fill=RED)
    for s, y, ff in (("Hai phát súng.", 325, F(SERIF, 92)),
                     ("Thái tử và phu nhân", 505, F(SERIF, 66)),
                     ("gục ngã ngay tại chỗ.", 595, F(SERIF, 66))):
        bb = ff.getbbox(s); w = bb[2] - bb[0]
        d.text(((W - w)/2 - bb[0], y), s, font=ff, fill=(232, 218, 190))
    d.line([(W/2-160, 462), (W/2+160, 462)], fill=RED, width=4)
    return im

# --------------- film treatment (pure PIL + NumPy) ---------------
yy, xx = np.ogrid[:H, :W]
VIG = (1.0 - 0.62*np.clip(((xx-W/2)/(W*0.58))**2 + ((yy-H/2)/(H*0.58))**2, 0, 1))[..., None].astype(np.float32)

def film(img, t, fi):
    a = np.asarray(img, dtype=np.float32)
    g = a.mean(axis=2, keepdims=True)
    sep = np.concatenate([g*1.07, g*0.95, g*0.78], axis=2)
    redmask = ((a[..., 0] > a[..., 1]*1.55) & (a[..., 0] > 120))[..., None]
    a = np.where(redmask, a, sep*0.85 + a*0.15)
    r = np.random.default_rng(fi)
    a *= 0.93 + 0.07*r.random()
    a = a * VIG + r.normal(0, 12.5, (H, W, 1))
    out_im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), mode="RGB")
    d = ImageDraw.Draw(out_im)
    for _ in range(int(r.integers(0, 3))):
        x = int(r.integers(0, W))
        col = (235, 225, 200) if r.random() < 0.6 else (40, 30, 20)
        d.line([(x, 0), (x + int(r.integers(-18, 18)), H)], fill=col, width=1)
    for _ in range(int(r.integers(2, 8))):
        dx, dy = int(r.integers(0, W)), int(r.integers(0, H))
        rad = int(r.integers(1, 4))
        d.ellipse([dx-rad, dy-rad, dx+rad, dy+rad], fill=(25, 18, 12))
    # gate weave via integer roll (fast & authentic)
    out = np.array(out_im)
    out = np.roll(out, int(round(r.normal(0, 1.5))), axis=1)
    out = np.roll(out, int(round(r.normal(0, 2.0))), axis=0)
    return out

def apply_iris(out, r):
    m = ((xx - W/2)**2 + (yy - H/2)**2 <= r*r).astype(np.uint8) * 255
    m_im = Image.fromarray(m, mode="L").filter(ImageFilter.GaussianBlur(7))
    mf = (np.array(m_im, dtype=np.float32) / 255.0)[..., None]
    return np.clip(out.astype(np.float32) * mf, 0, 255).astype(np.uint8)

def frame(fi):
    t = fi / FPS
    tq = math.floor(t*12)/12.0 if (t < SHOT_T - 0.05 or t > SHOT_T + 0.35) else t
    if t < S2: img = map_scene(tq)
    elif t < S3: img = street(tq)
    else: img = intertitle()

    out = film(img, t, fi)
    st = t - SHOT_T
    if 0.0 <= st < 0.25:
        k = 1.0 - st/0.25
        out = np.clip(out.astype(np.float32) + 230.0*k, 0, 255).astype(np.uint8)
        out = np.roll(out, int(16*k), axis=0)

    full = math.hypot(W/2, H/2)
    if t < T0 + 0.45: out = apply_iris(out, full * ease((t - T0)/0.45))
    if S2 - 0.20 < t < S2: out = apply_iris(out, full * (1.0 - ease((t - (S2 - 0.20))/0.20)))
    if S2 <= t < S2 + 0.25: out = apply_iris(out, full * ease((t - S2)/0.25))
    if t > T1 - 0.42: out = apply_iris(out, full * (1.0 - ease((t - (T1 - 0.42))/0.42)))
    return out

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        stills_dir = os.path.join(BASE, "qc_stills")
        os.makedirs(stills_dir, exist_ok=True)
        for s in sys.argv[2].split(","):
            t = float(s)
            Image.fromarray(frame(int(round(t * FPS))), mode="RGB").save(
                os.path.join(stills_dir, f"vintage_{t:05.2f}.jpg"), quality=90
            )
        print("Saved vintage stills to", stills_dir)
    else:
        out_mp4 = os.path.join(BASE, "vintage.mp4")
        p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out_mp4],
            stdin=subprocess.PIPE
        )
        for fi in range(F0, F1):
            p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
        print("Rendered", out_mp4)
