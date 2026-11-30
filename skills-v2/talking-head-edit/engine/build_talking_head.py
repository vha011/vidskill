#!/usr/bin/env python3
"""Biên dịch edit_plan.json -> dự án HyperFrames (16:9 hoặc 9:16 TikTok) chuẩn 0 lỗi lint.

Cách dùng:
  python build_talking_head.py <project_dir> <edit_plan.json> [--aspect 16:9|9:16]

Hỗ trợ 7 loại cảnh minh họa (scenes trong edit_plan.json):
  1. hook          : Tiêu đề mở đầu + thanh sáng + camera push-in nhẹ
  2. split         : Chia khung động (Trái/Phải ở 16:9, Trên/Dưới chống cắt mặt ở 9:16) kèm ảnh Ken Burns + pills/steps/số lớn
  3. stat          : Toàn màn hình Aurora Glass hiển thị số liệu lớn + 3 thẻ gạch đầu dòng
  4. broll         : Cắt cảnh ảnh minh họa toàn màn hình Ken Burns + hộp chú thích
  5. floating_card : Thẻ ảnh nổi nghiêng nhẹ kiểu biên tập (Polaroid / Vinyl)
  6. flowchart     : Sơ đồ 3-4 bước vẽ trực tiếp theo mạch nói (nút cuối nổi bật màu vàng)
  7. word_swap     : Cao trào Kinetic Typography tự tính tọa độ hoán đổi 2 từ khóa (1 dòng ở 16:9, 2 tầng ở 9:16, không chồng chữ)
"""
import argparse
import html as html_lib
import json
import os
import shutil

SHARED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "_shared"))

SFX_DURATIONS = {
    "sfx_whoosh.wav": 0.80,
    "sfx_ping.wav": 0.60,
    "sfx_hit.wav": 0.90,
    "sfx_click.wav": 0.20,
}

ACCENT_MAP = {
    "cyan": "#37BDF8",
    "gold": "#F5D82A",
    "red": "#FF3B30",
    "lime": "#CBF73E",
}


def copy_shared_assets(proj_dir):
    assets_dir = os.path.join(proj_dir, "assets")
    fonts_dst = os.path.join(assets_dir, "fonts")
    os.makedirs(fonts_dst, exist_ok=True)
    os.makedirs(os.path.join(assets_dir, "img"), exist_ok=True)

    for fname in os.listdir(os.path.join(SHARED_DIR, "fonts")):
        src = os.path.join(SHARED_DIR, "fonts", fname)
        dst = os.path.join(fonts_dst, fname)
        if os.path.isfile(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)

    for fname in os.listdir(os.path.join(SHARED_DIR, "audio")):
        if fname.endswith(".wav"):
            src = os.path.join(SHARED_DIR, "audio", fname)
            dst = os.path.join(assets_dir, fname)
            if not os.path.exists(dst):
                shutil.copy2(src, dst)

    gsap_dst = os.path.join(assets_dir, "gsap.min.js")
    if not os.path.exists(gsap_dst):
        shutil.copy2(os.path.join(SHARED_DIR, "gsap.min.js"), gsap_dst)


def esc(s):
    return html_lib.escape(str(s or ""))


def accent_hex(name):
    if not name:
        return "#37BDF8"
    return ACCENT_MAP.get(name, name if name.startswith("#") else "#37BDF8")


def build_project(proj_dir, plan, aspect_override=None):
    copy_shared_assets(proj_dir)

    aspect = aspect_override or plan.get("aspect", "16:9")
    is_vertical = aspect == "9:16"
    W, H = (1080, 1920) if is_vertical else (1920, 1080)
    dur = float(plan["duration"])
    title = plan.get("title", "Talking Head Video")
    video_src = plan.get("video", "assets/edited-9x16.mp4" if is_vertical else "assets/edited-clean.mp4")
    scenes = plan.get("scenes", [])
    subs = plan.get("subs", [])

    with open(os.path.join(proj_dir, "hyperframes.json"), "w", encoding="utf-8") as f:
        json.dump({"width": W, "height": H, "fps": 30, "duration": round(dur, 3)}, f, indent=2)

    with open(os.path.join(proj_dir, "assets", "data.js"), "w", encoding="utf-8") as f:
        f.write(f"window.SUBS = {json.dumps(subs, ensure_ascii=False)};\n")

    # Collect SFX audio tags & scene DOM + GSAP JS
    audio_tags = []
    scene_dom = []
    scene_js = []
    sfx_idx = 0

    def add_sfx(t, wav, vol=0.22):
        nonlocal sfx_idx
        if not wav:
            return
        d = SFX_DURATIONS.get(wav, 0.70)
        audio_tags.append(
            f'  <audio id="sfx-{sfx_idx}" src="assets/{wav}" data-start="{t:.2f}" '
            f'data-duration="{d:.2f}" data-track-index="{sfx_idx + 1}" data-volume="{vol}"></audio>'
        )
        sfx_idx += 1

    # Subtle opening camera push-in
    scene_js.append('tl.to("#video-stage", { scale: 1.06, duration: 5.5, ease: "power1.inOut" }, 0.0);')
    scene_js.append('tl.to("#video-stage", { scale: 1.0, duration: 1.0, ease: "power2.out" }, 6.2);')

    for i, sc in enumerate(scenes):
        stype = sc["type"]
        s = float(sc["start"])
        e = float(sc["end"])
        span = max(1.0, e - s)
        acc = accent_hex(sc.get("accent", "cyan"))
        sid = f"sc-{i}"

        if stype == "hook":
            add_sfx(s, sc.get("sfx", "sfx_hit.wav"), 0.22)
            scene_dom.append(
                f'  <div class="scene-hook" id="{sid}">\n'
                f'    <div class="hook-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'    <div class="hook-title">{esc(sc.get("title")).replace(chr(10), "<br>")}</div>\n'
                f'    <div class="hook-bar" id="{sid}-bar"></div>\n'
                f'  </div>'
            )
            if is_vertical:
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: -36, filter: "blur(12px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.65, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: "expo.out" }}, {s+0.25:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -24, filter: "blur(8px)", duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')
            else:
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, x: -50, filter: "blur(12px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.7, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.85, ease: "expo.out" }}, {s+0.25:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, x: -30, filter: "blur(8px)", duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

        elif stype == "split":
            add_sfx(s, sc.get("sfx", "sfx_whoosh.wav"), 0.20)
            side = sc.get("side", "right")
            img_tag = f'    <img id="{sid}-img" src="{esc(sc["image"])}" alt="">\n' if sc.get("image") else ""
            num_html = f'<div class="split-num" id="{sid}-num" style="color:{acc};">{esc(sc["number"])}</div>' if sc.get("number") else ""
            badges_html = ""
            if sc.get("badges"):
                b_items = "".join(
                    f'<span class="split-badge" id="{sid}-b-{bi}" style="border-color:{acc};">{esc(b)}</span>'
                    for bi, b in enumerate(sc["badges"])
                )
                badges_html = f'<div class="split-badges">{b_items}</div>'

            body_html = ""
            if sc.get("pills"):
                p_items = "".join(
                    f'<div class="kw-pill" id="{sid}-p-{pi}" style="border-color:{acc};">{esc(p["text"] if isinstance(p, dict) else p)}</div>'
                    for pi, p in enumerate(sc["pills"])
                )
                body_html = f'<div class="pill-grid">{p_items}</div>'
            elif sc.get("steps"):
                st_items = "".join(
                    f'<div class="split-step" id="{sid}-st-{si}" style="border-left-color:{acc};">{esc(st)}</div>'
                    for si, st in enumerate(sc["steps"])
                )
                body_html = f'<div class="split-steps">{st_items}</div>'
            elif sc.get("quote"):
                body_html = f'<div class="split-quote" id="{sid}-q" style="border-left-color:{acc};">{esc(sc["quote"])}</div>'

            side_cls = "top-split" if is_vertical else f"side-split side-{side}"
            border_prop = f"border-bottom-color:{acc};" if is_vertical else (f"border-right-color:{acc};" if side == "left" else f"border-left-color:{acc};")
            header_html = (
                f'<div class="num-row">{num_html}<div class="panel-title">{esc(sc.get("title")).replace(chr(10), "<br>")}</div></div>'
                if (is_vertical and num_html)
                else f'{num_html}<div class="panel-title">{esc(sc.get("title")).replace(chr(10), "<br>")}</div>'
            )
            scene_dom.append(
                f'  <div class="{side_cls}" id="{sid}" style="{border_prop}">\n'
                f'{img_tag}'
                f'    <div class="split-scrim"></div>\n'
                f'    <div class="split-content">\n'
                f'      <div><div class="panel-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div>{header_html}{badges_html}</div>\n'
                f'      {body_html}\n'
                f'    </div>\n'
                f'  </div>'
            )

            if is_vertical:
                scene_js.append(f'tl.to("#video-stage", {{ y: 600, scale: 1.0, duration: 0.75, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: -760 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -760, duration: 0.55, ease: "power3.in" }}, {e-0.55:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ y: 0, scale: 1.0, duration: 0.65, ease: "power3.inOut" }}, {e-0.5:.2f});')
            else:
                vx = 320 if side == "left" else -340
                px = -900 if side == "left" else 920
                scene_js.append(f'tl.to("#video-stage", {{ x: {vx}, scale: 1.05, duration: 0.8, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, x: {px} }}, {{ opacity: 1, x: 0, duration: 0.75, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, x: {px}, duration: 0.55, ease: "power3.in" }}, {e-0.55:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ x: 0, scale: 1.0, duration: 0.7, ease: "power3.inOut" }}, {e-0.5:.2f});')

            if sc.get("image"):
                scene_js.append(f'tl.fromTo("#{sid}-img", {{ scale: 1.0 }}, {{ scale: 1.13, duration: {span:.2f}, ease: "none" }}, {s:.2f});')
            if sc.get("number"):
                scene_js.append(f'tl.fromTo("#{sid}-num", {{ scale: 0.7, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.6)" }}, {s+0.3:.2f});')
            if sc.get("badges"):
                b_sel = ",".join(f"#{sid}-b-{bi}" for bi in range(len(sc["badges"])))
                scene_js.append(f'tl.fromTo("{b_sel}", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.45, stagger: 0.9, ease: "back.out(1.6)" }}, {s+1.2:.2f});')
            if sc.get("pills"):
                for pi, p in enumerate(sc["pills"]):
                    pt = float(p["at"]) if isinstance(p, dict) and "at" in p else (s + 0.8 + pi * 0.9)
                    scene_js.append(f'tl.fromTo("#{sid}-p-{pi}", {{ opacity: 0, y: 18, scale: 0.88 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.32, ease: "back.out(1.8)" }}, {pt:.2f});')
            if sc.get("steps"):
                st_sel = ",".join(f"#{sid}-st-{si}" for si in range(len(sc["steps"])))
                scene_js.append(f'tl.fromTo("{st_sel}", {{ opacity: 0, x: -28 }}, {{ opacity: 1, x: 0, duration: 0.48, stagger: 1.6, ease: "power3.out" }}, {s+1.6:.2f});')
            if sc.get("quote"):
                scene_js.append(f'tl.fromTo("#{sid}-q", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, {s+2.2:.2f});')

        elif stype == "stat":
            add_sfx(s, sc.get("sfx", "sfx_hit.wav"), 0.22)
            chips = sc.get("chips", [])
            chips_html = "".join(
                f'<div class="stat-chip" id="{sid}-c-{ci}"><span>{ci+1:02d}</span>{esc(c)}</div>'
                for ci, c in enumerate(chips)
            )
            scene_dom.append(
                f'  <div class="scene-stat" id="{sid}">\n'
                f'    <div class="dot-grid"></div>\n'
                f'    <div class="aurora-orb" id="{sid}-orb"></div>\n'
                f'    <div class="stat-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'    <div class="stat-mega" id="{sid}-num">{esc(sc.get("stat"))}</div>\n'
                f'    <div class="stat-sub">{esc(sc.get("subtitle")).replace(chr(10), "<br>")}</div>\n'
                f'    <div class="stat-chips">{chips_html}</div>\n'
                f'  </div>'
            )
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-num", {{ opacity: 0, scale: 0.78, filter: "blur(18px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.75, ease: "expo.out" }}, {s+0.15:.2f});')
            if chips:
                c_sel = ",".join(f"#{sid}-c-{ci}" for ci in range(len(chips)))
                scene_js.append(f'tl.fromTo("{c_sel}", {{ opacity: 0, y: 28 }}, {{ opacity: 1, y: 0, duration: 0.5, stagger: 0.35, ease: "power3.out" }}, {s+0.8:.2f});')
            scene_js.append(f'tl.to("#{sid}-orb", {{ scale: 1.15, duration: {span:.2f}, ease: "none" }}, {s:.2f});')
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

        elif stype == "broll":
            add_sfx(s, sc.get("sfx", "sfx_whoosh.wav"), 0.22)
            scene_dom.append(
                f'  <div class="scene-broll" id="{sid}">\n'
                f'    <img id="{sid}-img" src="{esc(sc["image"])}" alt="">\n'
                f'    <div class="broll-scrim"></div>\n'
                f'    <div class="broll-callout" id="{sid}-call" style="border-color:{acc};">\n'
                f'      <div class="ck" style="color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'      <div class="ch">{esc(sc.get("title"))}</div>\n'
                f'      <div class="cd">{esc(sc.get("desc"))}</div>\n'
                f'    </div>\n'
                f'  </div>'
            )
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.55, ease: "power2.out" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-img", {{ scale: 1.02 }}, {{ scale: 1.15, duration: {span:.2f}, ease: "none" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-call", {{ opacity: 0, y: 32, filter: "blur(10px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.65, ease: "power3.out" }}, {s+0.45:.2f});')
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, duration: 0.55, ease: "power2.in" }}, {e-0.55:.2f});')

        elif stype == "floating_card":
            add_sfx(s, sc.get("sfx", "sfx_whoosh.wav"), 0.20)
            scene_dom.append(
                f'  <div class="scene-float" id="{sid}">\n'
                f'    <div class="float-img-wrap">\n'
                f'      <img id="{sid}-img" src="{esc(sc["image"])}" alt="">\n'
                f'      <div class="float-badge" style="color:{acc};border-color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'    </div>\n'
                f'    <div class="float-body"><h2>{esc(sc.get("title"))}</h2><p>{esc(sc.get("desc"))}</p></div>\n'
                f'  </div>'
            )
            y_in = -45 if is_vertical else 45
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: {y_in}, rotation: 2.5, scale: 0.92 }}, {{ opacity: 1, y: 0, rotation: -1.0, scale: 1, duration: 0.7, ease: "back.out(1.3)" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-img", {{ scale: 1.0 }}, {{ scale: 1.12, duration: {span:.2f}, ease: "none" }}, {s:.2f});')
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -32, scale: 0.94, duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

        elif stype == "flowchart":
            add_sfx(s, sc.get("sfx", "sfx_ping.wav"), 0.20)
            nodes = sc.get("nodes", [])
            n_html = []
            for ni, nd in enumerate(nodes):
                if ni > 0:
                    arr = "↺" if nd.get("highlight") else "↓"
                    n_html.append(f'    <div class="act-arrow" id="{sid}-arr-{ni}">{arr}</div>')
                hl = " gold" if nd.get("highlight") else ""
                n_html.append(
                    f'    <div class="act-node{hl}" id="{sid}-nd-{ni}">\n'
                    f'      <div class="act-tag">{esc(nd.get("tag"))}</div>\n'
                    f'      <div class="act-h">{esc(nd.get("title"))}</div>\n'
                    f'      <div class="act-p">{esc(nd.get("desc"))}</div>\n'
                    f'    </div>'
                )
            cls = "top-split flow-panel" if is_vertical else "side-split side-right flow-panel"
            scene_dom.append(
                f'  <div class="{cls}" id="{sid}">\n'
                f'    <div><div class="panel-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div><div class="panel-title">{esc(sc.get("title"))}</div></div>\n'
                f'{chr(10).join(n_html)}\n'
                f'  </div>'
            )
            if is_vertical:
                scene_js.append(f'tl.to("#video-stage", {{ y: 600, scale: 1.0, duration: 0.75, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: -760 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -760, duration: 0.55, ease: "power3.in" }}, {e-0.55:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ y: 0, scale: 1.0, duration: 0.65, ease: "power3.inOut" }}, {e-0.5:.2f});')
            else:
                scene_js.append(f'tl.to("#video-stage", {{ x: -330, scale: 1.05, duration: 0.8, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, x: 880 }}, {{ opacity: 1, x: 0, duration: 0.75, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, x: 880, duration: 0.6, ease: "power3.in" }}, {e-0.6:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ x: 0, scale: 1.0, duration: 0.7, ease: "power3.inOut" }}, {e-0.55:.2f});')
            for ni, nd in enumerate(nodes):
                nt = float(nd.get("at", s + 1.5 + ni * (span / max(1, len(nodes) + 1))))
                sel = f"#{sid}-arr-{ni},#{sid}-nd-{ni}" if ni > 0 else f"#{sid}-nd-{ni}"
                if nd.get("highlight"):
                    add_sfx(nt, "sfx_hit.wav", 0.22)
                scene_js.append(f'tl.fromTo("{sel}", {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.55, stagger: 0.14, ease: "power3.out" }}, {nt:.2f});')

        elif stype == "word_swap":
            flip_at = float(sc.get("flip_at", s + span * 0.45))
            add_sfx(s, sc.get("sfx", "sfx_whoosh.wav"), 0.20)
            add_sfx(flip_at, "sfx_hit.wav", 0.26)
            p1, w1 = esc(sc.get("prefix1", "DROP A")), esc(sc.get("word1", "NAME"))
            p2, w2 = esc(sc.get("prefix2", ", BREAK A")), esc(sc.get("word2", "HEART"))
            if is_vertical:
                p2_clean = p2.lstrip(", ")
                inner = (
                    f'    <div class="swap-rows">\n'
                    f'      <div class="swap-row"><span class="sw-fixed">{p1}</span><span class="sw-word sw-a" id="{sid}-w1">{w1}</span></div>\n'
                    f'      <div class="swap-row"><span class="sw-fixed">{p2_clean}</span><span class="sw-word sw-b" id="{sid}-w2">{w2}</span></div>\n'
                    f'    </div>'
                )
            else:
                inner = (
                    f'    <div class="swap-stage">\n'
                    f'      <span class="sw-fixed">{p1}</span><span class="sw-word sw-a" id="{sid}-w1">{w1}</span>\n'
                    f'      <span class="sw-fixed">{p2}</span><span class="sw-word sw-b" id="{sid}-w2">{w2}</span>\n'
                    f'    </div>'
                )
            scene_dom.append(
                f'  <div class="scene-swap" id="{sid}">\n'
                f'    <div class="dot-grid"></div><div class="swap-orb"></div>\n'
                f'    <div class="swap-kicker">{esc(sc.get("kicker"))}</div>\n'
                f'{inner}\n'
                f'    <div class="swap-caption" id="{sid}-cap">{esc(sc.get("caption"))}</div>\n'
                f'  </div>'
            )
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-w1,#{sid}-w2", {{ scale: 0.8, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.5, stagger: 0.2, ease: "back.out(1.7)" }}, {s+0.3:.2f});')
            if is_vertical:
                scene_js.append(
                    f'(() => {{ const a=document.getElementById("{sid}-w1"), b=document.getElementById("{sid}-w2"); '
                    f'const dy=b.getBoundingClientRect().top - a.getBoundingClientRect().top; '
                    f'tl.to(a, {{ y: dy, x: 64, duration: 0.36, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(a, {{ x: 0, duration: 0.32, ease: "back.out(1.6)" }}, {flip_at+0.36:.2f}); '
                    f'tl.to(b, {{ y: -dy, x: -64, duration: 0.36, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(b, {{ x: 0, duration: 0.32, ease: "back.out(1.6)" }}, {flip_at+0.36:.2f}); }})();'
                )
            else:
                scene_js.append(
                    f'(() => {{ const a=document.getElementById("{sid}-w1"), b=document.getElementById("{sid}-w2"); '
                    f'const dx=b.offsetLeft - a.offsetLeft; '
                    f'tl.to(a, {{ x: dx, y: -48, duration: 0.38, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(a, {{ y: 0, duration: 0.34, ease: "bounce.out" }}, {flip_at+0.38:.2f}); '
                    f'tl.to(b, {{ x: -dx, y: 48, duration: 0.38, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(b, {{ y: 0, duration: 0.34, ease: "bounce.out" }}, {flip_at+0.38:.2f}); }})();'
                )
            scene_js.append(f'tl.to("#{sid}-cap", {{ borderColor: "#F5D82A", color: "#F5D82A", duration: 0.4 }}, {flip_at+0.25:.2f});')

    css_layout = _vertical_css() if is_vertical else _horizontal_css()
    html_out = f'''<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <title>{esc(title)}</title>
  <script src="assets/gsap.min.js"></script>
  <script src="assets/data.js"></script>
  <style>
    @font-face {{ font-family: "BeVietnam"; font-weight: 500; src: url("assets/fonts/BeVietnamPro-Medium.ttf"); }}
    @font-face {{ font-family: "BeVietnam"; font-weight: 700; src: url("assets/fonts/BeVietnamPro-Bold.ttf"); }}
    @font-face {{ font-family: "BeVietnam"; font-weight: 800; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf"); }}
    @font-face {{ font-family: "PlexMono"; font-weight: 700; src: url("assets/fonts/IBMPlexMono-Bold.ttf"); }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #0A0E14; font-family: "BeVietnam", sans-serif; color: #F0EEE9; }}
    #root, #video-stage, #main-video {{ position: absolute; inset: 0; width: {W}px; height: {H}px; overflow: hidden; }}
    #video-stage {{ transform-origin: 50% 42%; }}
    #main-video {{ object-fit: cover; }}
    .dot-grid {{ position: absolute; inset: 0; opacity: 0.18; background-image: radial-gradient(rgba(255,255,255,0.6) 1.5px, transparent 1.5px); background-size: 44px 44px; pointer-events: none; }}
    .panel-kicker {{ font-family: "PlexMono", monospace; font-size: 19px; letter-spacing: 0.18em; text-transform: uppercase; }}
    .split-scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,14,20,0.84) 0%, rgba(10,14,20,0.32) 45%, rgba(10,14,20,0.92) 100%); }}
    .pill-grid {{ display: flex; flex-wrap: wrap; gap: 14px; }}
    .kw-pill {{ padding: 12px 24px; border-radius: 999px; font-weight: 700; font-size: 23px; background: rgba(16,22,34,0.86); border: 1.5px solid #37BDF8; color: #FFF; opacity: 0; }}
    .split-badges {{ margin-top: 10px; }}
    .split-badge {{ display: inline-block; padding: 10px 20px; border-radius: 12px; margin-right: 12px; margin-top: 8px; background: rgba(255,59,48,0.22); border: 1.5px solid #FF3B30; font-family: "PlexMono", monospace; font-size: 18px; font-weight: 700; color: #FFF; }}
    .split-steps {{ display: flex; flex-direction: column; gap: 14px; }}
    .split-step {{ padding: 16px 24px; border-radius: 16px; background: rgba(16,22,34,0.86); border-left: 5px solid #F5D82A; font-weight: 700; font-size: 25px; }}
    .split-quote {{ padding: 24px 28px; border-radius: 20px; background: rgba(10,14,20,0.88); border-left: 5px solid #FF3B30; font-weight: 800; font-size: 34px; line-height: 1.26; }}
    .sw-a {{ background: rgba(55,189,248,0.18); border: 2.5px solid #37BDF8; color: #37BDF8; box-shadow: 0 0 36px rgba(55,189,248,0.36); }}
    .sw-b {{ background: rgba(255,59,48,0.20); border: 2.5px solid #FF3B30; color: #FF3B30; box-shadow: 0 0 36px rgba(255,59,48,0.36); }}
    .act-node {{ padding: 20px 26px; border-radius: 20px; background: rgba(255,255,255,0.05); border: 1.5px solid rgba(55,189,248,0.35); opacity: 0; }}
    .act-node.gold {{ background: rgba(245,216,42,0.12); border-color: #F5D82A; box-shadow: 0 0 32px rgba(245,216,42,0.22); }}
    .act-tag {{ font-family: "PlexMono", monospace; font-size: 16px; letter-spacing: 0.16em; color: #37BDF8; margin-bottom: 4px; }}
    .act-node.gold .act-tag {{ color: #F5D82A; }}
    .act-h {{ font-weight: 800; font-size: 27px; color: #FFF; }}
    .act-p {{ font-size: 19px; color: rgba(240,238,233,0.78); margin-top: 4px; }}
    .act-arrow {{ text-align: center; font-size: 26px; color: #37BDF8; opacity: 0; line-height: 1; }}
{css_layout}
  </style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{dur:.3f}" data-width="{W}" data-height="{H}">
  <div id="video-stage">
    <video id="main-video" class="clip" src="{esc(video_src)}" data-start="0" data-duration="{dur:.3f}" data-track-index="0" data-has-audio="true" data-volume="1" playsinline></video>
  </div>
{chr(10).join(audio_tags)}
{chr(10).join(scene_dom)}
  <div class="vignette-bottom"></div>
  <div class="sub-wrap" id="sub-wrap"></div>
</div>
<script>
  const tl = gsap.timeline({{ paused: true }});
  {chr(10).join(scene_js)}
  const subWrap = document.getElementById("sub-wrap");
  window.SUBS.forEach(([s, e, text], idx) => {{
    const el = document.createElement("div");
    el.className = "sub-line";
    el.id = `sub-${{idx}}`;
    el.textContent = text;
    subWrap.appendChild(el);
    tl.set(el, {{ display: "inline-block" }}, s);
    tl.fromTo(el, {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.14, ease: "power2.out" }}, s);
    tl.to(el, {{ opacity: 0, duration: 0.10, ease: "power1.in" }}, Math.max(s + 0.16, e - 0.08));
    tl.set(el, {{ display: "none" }}, e);
  }});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["root"] = tl;
</script>
</body>
</html>
'''
    with open(os.path.join(proj_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_out)
    print(f"Compiled {proj_dir} ({aspect} {W}x{H}, {dur:.2f}s, {len(scenes)} scenes, {len(subs)} subs, {sfx_idx} SFX)")


def _horizontal_css():
    return """
    .vignette-bottom { position: absolute; left: 0; right: 0; bottom: 0; height: 260px; background: linear-gradient(to top, rgba(6,10,16,0.9) 0%, rgba(6,10,16,0.35) 55%, transparent 100%); pointer-events: none; z-index: 40; }
    .scene-hook { position: absolute; left: 84px; bottom: 185px; z-index: 25; opacity: 0; }
    .hook-kicker { font-family: "PlexMono", monospace; font-size: 20px; letter-spacing: 0.22em; margin-bottom: 10px; }
    .hook-title { font-weight: 800; font-size: 76px; line-height: 1.08; color: #FFF; text-shadow: 0 6px 32px rgba(0,0,0,0.85); }
    .hook-bar { width: 320px; height: 5px; margin-top: 16px; border-radius: 4px; background: linear-gradient(90deg, #37BDF8, #F5D82A); transform-origin: left center; }
    .side-split { position: absolute; top: 0; width: 900px; height: 1080px; background: #0A0E14; box-shadow: 0 0 80px rgba(0,0,0,0.8); overflow: hidden; z-index: 22; opacity: 0; }
    .side-right { right: 0; border-left: 2.5px solid #37BDF8; }
    .side-left { left: 0; border-right: 2.5px solid #F5D82A; }
    .side-split img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0.80; }
    .split-content { position: relative; z-index: 2; padding: 68px 56px 180px 56px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; }
    .flow-panel { padding: 60px 56px 175px 56px; display: flex; flex-direction: column; justify-content: space-between; background: linear-gradient(160deg, rgba(10,14,20,0.96), rgba(7,18,28,0.96)); }
    .panel-title { font-weight: 800; font-size: 48px; line-height: 1.15; margin-top: 8px; }
    .split-num { font-weight: 800; font-size: 165px; line-height: 0.95; }
    .scene-stat { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding-bottom: 110px; overflow: hidden; }
    .aurora-orb { position: absolute; width: 1400px; height: 700px; bottom: -260px; left: 260px; background: radial-gradient(ellipse at center, rgba(55,189,248,0.45) 0%, rgba(55,189,248,0.12) 45%, transparent 72%); pointer-events: none; }
    .stat-kicker { font-family: "PlexMono", monospace; font-size: 24px; letter-spacing: 0.24em; margin-bottom: 12px; z-index: 2; }
    .stat-mega { font-weight: 800; font-size: 210px; line-height: 1; background: linear-gradient(180deg, #FFF 20%, #37BDF8 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; filter: drop-shadow(0 0 42px rgba(55,189,248,0.45)); z-index: 2; }
    .stat-sub { font-weight: 700; font-size: 36px; margin-top: 14px; z-index: 2; }
    .stat-chips { display: flex; gap: 22px; margin-top: 42px; z-index: 2; }
    .stat-chip { padding: 18px 32px; border-radius: 20px; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.18); font-weight: 700; font-size: 24px; }
    .stat-chip span { color: #F5D82A; font-family: "PlexMono", monospace; margin-right: 10px; }
    .scene-broll { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; overflow: hidden; }
    .scene-broll img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
    .broll-scrim { position: absolute; inset: 0; background: radial-gradient(ellipse at 55% 48%, transparent 25%, rgba(10,14,20,0.78) 100%); }
    .broll-callout { position: absolute; top: 110px; left: 96px; max-width: 640px; padding: 28px 34px; border-radius: 24px; background: rgba(16,20,28,0.80); border: 1.5px solid #F5D82A; box-shadow: 0 24px 60px rgba(0,0,0,0.65); }
    .broll-callout .ck { font-family: "PlexMono", monospace; font-size: 18px; letter-spacing: 0.18em; }
    .broll-callout .ch { font-weight: 800; font-size: 46px; line-height: 1.18; margin-top: 8px; color: #FFF; }
    .broll-callout .cd { font-size: 22px; color: rgba(240,238,233,0.82); margin-top: 10px; line-height: 1.4; }
    .scene-float { position: absolute; top: 88px; right: 76px; width: 580px; border-radius: 26px; overflow: hidden; background: rgba(16,22,34,0.92); border: 1.5px solid rgba(255,255,255,0.18); box-shadow: 0 28px 75px rgba(0,0,0,0.72); z-index: 22; opacity: 0; }
    .float-img-wrap { width: 100%; height: 320px; overflow: hidden; position: relative; }
    .float-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .float-badge { position: absolute; top: 18px; left: 18px; padding: 8px 16px; border-radius: 999px; background: rgba(10,14,20,0.88); border: 1px solid #37BDF8; font-family: "PlexMono", monospace; font-size: 15px; letter-spacing: 0.14em; }
    .float-body { padding: 26px 30px; }
    .float-body h2 { font-weight: 800; font-size: 38px; color: #FFF; margin-bottom: 8px; }
    .float-body p { font-size: 21px; color: rgba(240,238,233,0.8); line-height: 1.4; }
    .scene-swap { position: absolute; inset: 0; background: #0A0E14; z-index: 35; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding-bottom: 120px; overflow: hidden; }
    .swap-orb { position: absolute; width: 1300px; height: 650px; bottom: -220px; left: 310px; background: radial-gradient(ellipse at center, rgba(255,59,48,0.38) 0%, rgba(55,189,248,0.16) 45%, transparent 72%); }
    .swap-kicker { font-family: "PlexMono", monospace; font-size: 22px; letter-spacing: 0.24em; color: #F5D82A; margin-bottom: 28px; z-index: 2; }
    .swap-stage { position: relative; width: 1760px; height: 220px; display: flex; align-items: center; justify-content: center; gap: 22px; z-index: 2; white-space: nowrap; }
    .sw-fixed { font-weight: 800; font-size: 72px; color: rgba(240,238,233,0.88); white-space: nowrap; }
    .sw-word { display: inline-flex; align-items: center; justify-content: center; width: 310px; padding: 14px 0; border-radius: 22px; font-weight: 800; font-size: 72px; position: relative; white-space: nowrap; }
    .swap-caption { font-size: 30px; color: rgba(240,238,233,0.78); margin-top: 32px; z-index: 2; padding: 12px 28px; border-radius: 999px; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14); }
    .sub-wrap { position: absolute; left: 150px; right: 150px; bottom: 38px; display: flex; justify-content: center; text-align: center; z-index: 50; pointer-events: none; }
    .sub-line { display: none; padding: 14px 32px; border-radius: 16px; background: rgba(8,12,18,0.86); border: 1px solid rgba(255,255,255,0.16); font-weight: 700; font-size: 34px; line-height: 1.35; color: #FFF; max-width: 1480px; }
"""


def _vertical_css():
    return """
    .vignette-bottom { position: absolute; left: 0; right: 0; bottom: 0; height: 520px; background: linear-gradient(to top, rgba(6,10,16,0.92) 0%, rgba(6,10,16,0.45) 55%, transparent 100%); pointer-events: none; z-index: 38; }
    .scene-hook { position: absolute; top: 200px; left: 64px; right: 64px; text-align: center; z-index: 25; opacity: 0; }
    .hook-kicker { font-family: "PlexMono", monospace; font-size: 22px; letter-spacing: 0.22em; margin-bottom: 12px; }
    .hook-title { font-weight: 800; font-size: 72px; line-height: 1.1; color: #FFF; text-shadow: 0 8px 34px rgba(0,0,0,0.9); }
    .hook-bar { width: 300px; height: 6px; margin: 18px auto 0 auto; border-radius: 4px; background: linear-gradient(90deg, #37BDF8, #F5D82A); transform-origin: center; }
    .top-split { position: absolute; top: 0; left: 0; width: 1080px; height: 760px; background: #0A0E14; border-bottom: 3px solid #37BDF8; box-shadow: 0 28px 80px rgba(0,0,0,0.85); overflow: hidden; z-index: 22; opacity: 0; }
    .top-split img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0.80; }
    .split-content { position: relative; z-index: 2; padding: 120px 52px 32px 52px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; }
    .flow-panel { padding: 110px 48px 28px 48px; display: flex; flex-direction: column; justify-content: space-between; background: linear-gradient(160deg, rgba(10,14,20,0.96), rgba(7,18,28,0.96)); }
    .panel-title { font-weight: 800; font-size: 50px; line-height: 1.14; margin-top: 6px; }
    .num-row { display: flex; align-items: baseline; gap: 24px; }
    .split-num { font-weight: 800; font-size: 145px; line-height: 0.9; }
    .scene-stat { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 120px 64px 360px 64px; text-align: center; overflow: hidden; }
    .aurora-orb { position: absolute; width: 1100px; height: 900px; bottom: -250px; left: -10px; background: radial-gradient(ellipse at center, rgba(55,189,248,0.45) 0%, rgba(55,189,248,0.12) 48%, transparent 74%); pointer-events: none; }
    .stat-kicker { font-family: "PlexMono", monospace; font-size: 24px; letter-spacing: 0.22em; margin-bottom: 16px; z-index: 2; }
    .stat-mega { font-weight: 800; font-size: 196px; line-height: 1; background: linear-gradient(180deg, #FFF 20%, #37BDF8 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; filter: drop-shadow(0 0 42px rgba(55,189,248,0.5)); z-index: 2; }
    .stat-sub { font-weight: 700; font-size: 36px; margin-top: 22px; line-height: 1.3; z-index: 2; }
    .stat-chips { display: flex; flex-direction: column; gap: 18px; margin-top: 48px; width: 100%; max-width: 780px; z-index: 2; }
    .stat-chip { padding: 22px 32px; border-radius: 22px; text-align: left; background: rgba(255,255,255,0.06); border: 1.5px solid rgba(255,255,255,0.18); font-weight: 700; font-size: 28px; }
    .stat-chip span { color: #F5D82A; font-family: "PlexMono", monospace; margin-right: 14px; }
    .scene-broll { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; overflow: hidden; }
    .scene-broll img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 55% 50%; }
    .broll-scrim { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,14,20,0.82) 0%, transparent 35%, transparent 65%, rgba(10,14,20,0.92) 100%); }
    .broll-callout { position: absolute; top: 180px; left: 56px; right: 56px; padding: 30px 34px; border-radius: 24px; background: rgba(16,20,28,0.82); border: 1.5px solid #F5D82A; box-shadow: 0 24px 60px rgba(0,0,0,0.7); }
    .broll-callout .ck { font-family: "PlexMono", monospace; font-size: 19px; letter-spacing: 0.18em; }
    .broll-callout .ch { font-weight: 800; font-size: 48px; line-height: 1.15; margin-top: 8px; color: #FFF; }
    .broll-callout .cd { font-size: 24px; color: rgba(240,238,233,0.84); margin-top: 10px; line-height: 1.4; }
    .scene-float { position: absolute; top: 155px; left: 70px; right: 70px; border-radius: 28px; overflow: hidden; background: rgba(16,22,34,0.92); border: 1.5px solid rgba(255,255,255,0.2); box-shadow: 0 28px 75px rgba(0,0,0,0.78); z-index: 24; opacity: 0; }
    .float-img-wrap { width: 100%; height: 340px; overflow: hidden; position: relative; }
    .float-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .float-badge { position: absolute; top: 18px; left: 18px; padding: 8px 18px; border-radius: 999px; background: rgba(10,14,20,0.88); border: 1.5px solid #37BDF8; font-family: "PlexMono", monospace; font-size: 18px; letter-spacing: 0.14em; }
    .float-body { padding: 24px 30px; }
    .float-body h2 { font-weight: 800; font-size: 40px; color: #FFF; margin-bottom: 6px; }
    .float-body p { font-size: 23px; color: rgba(240,238,233,0.82); line-height: 1.38; }
    .scene-swap { position: absolute; inset: 0; background: #0A0E14; z-index: 35; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 120px 60px 360px 60px; overflow: hidden; }
    .swap-orb { position: absolute; width: 1100px; height: 800px; bottom: -180px; left: -10px; background: radial-gradient(ellipse at center, rgba(255,59,48,0.38) 0%, rgba(55,189,248,0.16) 45%, transparent 72%); }
    .swap-kicker { font-family: "PlexMono", monospace; font-size: 22px; letter-spacing: 0.22em; color: #F5D82A; margin-bottom: 44px; z-index: 2; }
    .swap-rows { display: flex; flex-direction: column; gap: 36px; align-items: center; z-index: 2; }
    .swap-row { display: flex; align-items: center; gap: 24px; white-space: nowrap; }
    .sw-fixed { font-weight: 800; font-size: 76px; color: rgba(240,238,233,0.9); width: 340px; text-align: right; white-space: nowrap; }
    .sw-word { display: inline-flex; align-items: center; justify-content: center; width: 360px; padding: 16px 0; border-radius: 24px; font-weight: 800; font-size: 76px; position: relative; white-space: nowrap; }
    .swap-caption { font-size: 28px; color: rgba(240,238,233,0.82); margin-top: 52px; z-index: 2; padding: 16px 32px; border-radius: 999px; background: rgba(255,255,255,0.06); border: 1.5px solid rgba(255,255,255,0.16); text-align: center; }
    .sub-wrap { position: absolute; left: 56px; right: 112px; bottom: 290px; display: flex; justify-content: center; text-align: center; z-index: 50; pointer-events: none; }
    .sub-line { display: none; padding: 16px 28px; border-radius: 20px; background: rgba(8,12,18,0.88); border: 1.5px solid rgba(203,247,62,0.45); font-weight: 800; font-size: 40px; line-height: 1.32; color: #FFF; }
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project_dir")
    ap.add_argument("plan_json")
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default=None, help="Ghi đè tỉ lệ trong JSON")
    args = ap.parse_args()
    plan = json.load(open(args.plan_json, encoding="utf-8"))
    build_project(args.project_dir, plan, aspect_override=args.aspect)


if __name__ == "__main__":
    main()
