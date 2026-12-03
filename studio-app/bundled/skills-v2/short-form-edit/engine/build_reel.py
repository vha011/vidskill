#!/usr/bin/env python3
"""Dựng assets/plan.json (schema short-form-edit của herk) thành dự án HyperFrames 9:16, 16:9 hoặc cả hai.

  python build_reel.py <project> [--aspect 9:16|16:9|both] [--out-dir <dir>]

Bố cục (cắt cứng giữa các cảnh, như reel của herk):
  face         người nói toàn khung; "zoom" 1.1–1.3 = punch-in vào mặt; đẩy chậm 3 % suốt cảnh
  split        chữ/số lớn ở trên ("title", "text"), người nói ở dưới (9:16) / bên phải (16:9)
  broll-split  clip assets/<kind>.mp4 ở trên, người nói ở dưới; "title" là nhãn trên clip
  broll        clip toàn khung, đẩy chậm; "fit": "contain" để giữ trọn khung clip
  paper        thẻ giấy toàn khung với "text", nghiêng nhẹ suốt cảnh (không đứng im)
Phụ đề: cụm 1–3 từ, chữ in hoa đậm, hộp tối viền sáng mảnh, đổi cứng, màu nhấn từ "emphasis";
9:16 đặt ở đường nối khi split, thấp hơn (ngang ngực) khi punch-in, trong vùng an toàn x 90–930.
Âm thanh: video người nói tắt tiếng; tiếng lấy từ assets/mix.wav (nếu có) hoặc từ chính video.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "talking-head-edit", "engine"))
from build_talking_head import (ASPECT_SUFFIX, ASPECTS, copy_shared_assets, default_video,  # noqa: E402
                                esc, link_asset, try_probe)

COLORS = {"red": "#FF4D42", "teal": "#2DD4BF", "green": "#4ADE80", "lime": "#CBF73E", "gold": "#F5D82A"}
SFX = {"swipe": ("sfx_whoosh.wav", 0.16, 0.8), "tap": ("sfx_click.wav", 0.22, 0.2),
       "impact": ("sfx_hit.wav", 0.18, 0.9), "check": ("sfx_ping.wav", 0.14, 0.6)}


def color(c):
    return COLORS.get(c, c) if c else None


def layout_geometry(is_v, plan, fx=None, fy=None):
    fx = float(fx if fx is not None else plan.get("faceX", 0.5))
    fy = float(fy if fy is not None else plan.get("faceY", 0.36 if is_v else 0.4))
    if is_v:
        return {
            "split_stage": {"x": 0, "y": round(min(880, max(0, 1400 - fy * 1920)))},
            "caption_y": {"face": 1430, "zoom": 1520, "split": 880, "broll-split": 880, "broll": 1430, "paper": 1580},
            "pop_y": {"face": 1180, "split": 700, "broll-split": 700, "broll": 330, "paper": 1300},
            "origin": f"{fx * 100:.0f}% {fy * 100:.0f}%",
        }
    return {
        "split_stage": {"x": round(min(1000, max(0, 1460 - fx * 1920))), "y": 0},
        "caption_y": {k: 930 for k in ("face", "zoom", "split", "broll-split", "broll", "paper")},
        "pop_y": {"face": 760, "split": 820, "broll-split": 820, "broll": 150, "paper": 860},
        "origin": f"{fx * 100:.0f}% {fy * 100:.0f}%",
    }


def track_faces(video, scenes, size):
    """Tâm mặt (tỉ lệ 0–1) giữa mỗi cảnh có người nói, nếu có OpenCV; người nói đổi chỗ giữa các cú máy."""
    import shutil
    import tempfile
    from reframe import detect_face
    out, tmp = {}, tempfile.mkdtemp(prefix="reel_face_")
    try:
        for sc in scenes:
            if sc["layout"] in ("face", "split", "broll-split"):
                s, e = float(sc["start"]), float(sc["end"])
                hit = detect_face(video, [s + (e - s) * 0.5], tmp)
                if hit:
                    out[sc["id"]] = (hit[0] / size[0], hit[1] / size[1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def build_variant(src_dir, proj_dir, plan, aspect):
    is_v = aspect == "9:16"
    W, H = ASPECTS[aspect]
    os.makedirs(proj_dir, exist_ok=True)
    copy_shared_assets(proj_dir)
    dur = float(plan["duration"])
    # Video thuyết minh (giọng VieNeu, không có người nói): chỉ broll/paper, không cần video người nói.
    narrated = bool(plan.get("narrated"))
    video_src = None if narrated else (plan.get("video") or default_video(src_dir, aspect))
    fallback_audio = video_src or "assets/vo.wav"
    audio_src = plan.get("audio") or ("assets/mix.wav" if os.path.isfile(os.path.join(src_dir, "assets", "mix.wav")) else fallback_audio)
    clips = [f"assets/{s['kind']}.mp4" for s in plan["scenes"] if "broll" in s["layout"]]
    if os.path.abspath(src_dir) != os.path.abspath(proj_dir):
        for rel in [video_src, audio_src] + clips:
            link_asset(src_dir, proj_dir, rel)

    warns = []
    probed = try_probe(os.path.join(proj_dir, video_src)) if video_src else None
    if narrated:
        bad = [s["id"] for s in plan["scenes"] if s["layout"] not in ("broll", "paper")]
        if bad:
            warns.append(f"video thuyết minh chỉ dùng broll/paper; cảnh {bad} sẽ hiện nền trống")
    elif not probed:
        warns.append(f"không đọc được video người nói {video_src}")
    elif (probed[1] > probed[0]) != is_v:
        warns.append(f"{video_src} sai hướng cho {aspect}: chạy talking-head-edit/engine/reframe.py --target {aspect} "
                     f"ra assets/edited-{ASPECT_SUFFIX[aspect]}.mp4")
    for c in clips:
        if not os.path.isfile(os.path.join(proj_dir, c)):
            warns.append(f"thiếu clip {c}")

    faces = {}
    if probed and plan.get("trackFace", True):
        faces = track_faces(os.path.join(proj_dir, video_src), plan["scenes"], probed[:2])
        if not faces:
            warns.append("không dò được mặt (cần opencv-python-headless<5): dùng faceX/faceY cố định trong plan")
    dom, js, audio = [], [], []
    track = [1]

    def next_track():
        track[0] += 1
        return track[0]

    audio.append(f'<audio id="voice" src="{esc(audio_src)}" data-start="0" data-duration="{dur:.3f}" data-track-index="1" data-volume="1"></audio>')

    for sc in plan["scenes"]:
        sid, lay = sc["id"], sc["layout"]
        geo = layout_geometry(is_v, plan, *faces.get(sid, (sc.get("faceX"), sc.get("faceY"))))
        s, e = float(sc["start"]), float(sc["end"])
        span = max(0.05, e - s)
        zoom = float(sc.get("zoom", 1.0)) if lay == "face" else 1.0
        o0 = 1 if s < 0.01 else 0  # khung đầu tiên phải có nội dung ngay (herk), không hiện dần từ trong suốt
        if narrated:
            pass
        elif lay in ("split", "broll-split"):
            st = geo["split_stage"]
            js.append(f'tl.set("#stage", {{ x: {st["x"]}, y: {st["y"]}, scale: 1, transformOrigin: "{geo["origin"]}" }}, {s:.3f});')
        else:
            js.append(f'tl.set("#stage", {{ x: 0, y: 0, transformOrigin: "{geo["origin"]}" }}, {s:.3f});')
            js.append(f'tl.fromTo("#stage", {{ scale: {zoom} }}, {{ scale: {zoom * 1.03:.4f}, duration: {max(0.04, span - 0.02):.3f}, ease: "none" }}, {s:.3f});')
        cap_key = "zoom" if (lay == "face" and zoom > 1.05) else lay
        js.append(f'tl.set("#caps", {{ y: {geo["caption_y"][cap_key]} }}, {s:.3f});')

        if lay != "face":
            inner = ""
            title = esc(sc.get("title"))
            if "broll" in lay:
                fit = "contain" if sc.get("fit") == "contain" else "cover"
                inner += (f'<div class="media" id="{sid}-m"><video id="{sid}-v" src="assets/{esc(sc["kind"])}.mp4" data-start="{s:.3f}" '
                          f'data-duration="{span:.3f}" data-media-start="{float(sc.get("from", 0)):.3f}" '
                          f'data-track-index="{next_track()}" muted playsinline style="object-fit:{fit}"></video></div>')
                if title:
                    inner += f'<div class="tag" id="{sid}-t">{title}</div>'
                js.append(f'tl.fromTo("#{sid}-m", {{ scale: 1 }}, {{ scale: 1.06, duration: {span:.3f}, ease: "none" }}, {s:.3f});')
                if title:
                    js.append(f'tl.fromTo("#{sid}-t", {{ y: -20, opacity: {o0} }}, {{ y: 0, opacity: 1, duration: 0.25, ease: "power3.out" }}, {s + 0.05:.3f});')
            elif lay == "split":
                inner += (f'<div class="board" id="{sid}-b"><div class="big" id="{sid}-big">{title}</div>'
                          f'<div class="small" id="{sid}-small">{esc(sc.get("text")).replace(chr(10), "<br>")}</div></div>')
                js.append(f'tl.fromTo("#{sid}-big", {{ scale: 0.82, opacity: {o0} }}, {{ scale: 1, opacity: 1, duration: 0.32, ease: "back.out(1.7)" }}, {s:.3f});')
                js.append(f'tl.fromTo("#{sid}-small", {{ y: 26, opacity: {o0} }}, {{ y: 0, opacity: 1, duration: 0.3, ease: "power3.out" }}, {s + 0.12:.3f});')
                js.append(f'tl.fromTo("#{sid}-b", {{ scale: 1 }}, {{ scale: 1.04, duration: {span:.3f}, ease: "none" }}, {s:.3f});')
            elif lay == "paper":
                lines = [esc(x) for x in str(sc.get("text", "")).split("\n")]
                inner += f'<div class="sheet" id="{sid}-p">' + "".join(
                    f'<div class="line" id="{sid}-l{i}">{ln}</div>' for i, ln in enumerate(lines)) + "</div>"
                js.append(f'tl.fromTo("#{sid}-p", {{ rotation: -2.2, scale: 0.94 }}, {{ rotation: 0.6, scale: 1.0, duration: {span:.3f}, ease: "power1.out" }}, {s:.3f});')
                js.append(f'tl.fromTo("{",".join(f"#{sid}-l{i}" for i in range(len(lines)))}", {{ y: 40, opacity: {o0} }}, '
                          f'{{ y: 0, opacity: 1, duration: 0.28, stagger: 0.12, ease: "power3.out" }}, {s:.3f});')
            cls = {"broll-split": "panel top", "split": "panel top", "broll": "panel full", "paper": "panel full paper"}[lay]
            dom.append(f'<div class="{cls}" id="{sid}">{inner}</div>')
            js.append(f'tl.set("#{sid}", {{ opacity: 1 }}, {s:.3f});')
            js.append(f'tl.set("#{sid}", {{ opacity: 0 }}, {e:.3f});')

        for k, p in enumerate(sc.get("pops", [])):
            pid = f"{sid}-pop{k}"
            dom.append(f'<div class="pop" id="{pid}" style="top:{geo["pop_y"][lay]}px">{esc(p["text"])}</div>')
            js.append(f'tl.fromTo("#{pid}", {{ opacity: 0, scale: 0.5, rotation: -8 }}, {{ opacity: 1, scale: 1, rotation: -3, duration: 0.3, ease: "back.out(2)" }}, {float(p["time"]):.3f});')
            js.append(f'tl.set("#{pid}", {{ opacity: 0 }}, {e:.3f});')

    swipes = 0
    for ev in plan.get("events", []):
        kind = ev.get("type", "none")
        if kind == "swipe":
            swipes += 1
            if swipes % 3 == 0:
                continue  # herk: để vài lần chuyển không có âm
            if swipes % 2 == 0:
                kind = "tap"
        if kind not in SFX:
            continue
        wav, vol, d = SFX[kind]
        t = max(0.0, float(ev["time"]) - 0.03)
        audio.append(f'<audio id="sfx{len(audio)}" src="assets/{wav}" data-start="{t:.3f}" data-duration="{d}" data-track-index="{next_track()}" data-volume="{vol}"></audio>')

    caps_html = []
    for i, g in enumerate(plan.get("captions", [])):
        parts = []
        for w in g["words"]:
            c = color(w.get("color"))
            style = f' style="color:{c}"' if c else ""
            parts.append(f'<span{style}>{esc(w["text"])}</span>')
        caps_html.append(f'<div class="cap" id="cap{i}">{" ".join(parts)}</div>')
        js.append(f'tl.set("#cap{i}", {{ opacity: 1 }}, {float(g["start"]):.3f});')
        js.append(f'tl.set("#cap{i}", {{ opacity: 0 }}, {float(g["end"]):.3f});')

    with open(os.path.join(proj_dir, "hyperframes.json"), "w", encoding="utf-8") as f:
        json.dump({"width": W, "height": H, "fps": int(plan.get("fps", 30)), "duration": round(dur, 3)}, f, indent=2)
    css = CSS_V if is_v else CSS_H
    stage_html = ("" if narrated else
                  f'<div id="stage"><video id="speaker" src="{esc(video_src)}" data-start="0" data-duration="{dur:.3f}" '
                  f'data-track-index="0" muted playsinline></video></div>')
    html = f'''<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{esc(plan.get("title", "Reel"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face {{ font-family: "BeVietnam"; font-weight: 700; src: url("assets/fonts/BeVietnamPro-Bold.ttf"); }}
@font-face {{ font-family: "BeVietnam"; font-weight: 800; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf"); }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #0B0D12; font-family: "BeVietnam", sans-serif; color: #fff; }}
#root {{ position: absolute; inset: 0; width: {W}px; height: {H}px; overflow: hidden; }}
#stage {{ position: absolute; inset: 0; width: {W}px; height: {H}px; }}
#stage video {{ width: 100%; height: 100%; object-fit: cover; }}
.panel {{ position: absolute; left: 0; opacity: 0; overflow: hidden; z-index: 20; background: #0B0D12; }}
.media {{ position: absolute; inset: 0; }}
.media video {{ width: 100%; height: 100%; background: #0B0D12; }}
.tag {{ position: absolute; left: 40px; top: 48px; padding: 10px 20px; border-radius: 10px; background: rgba(12,14,18,0.88);
  border: 2px solid rgba(255,255,255,0.28); font-weight: 800; font-size: 34px; letter-spacing: 0.02em; }}
.board {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px;
  background: radial-gradient(ellipse at 50% 40%, #1A2230 0%, #0B0D12 75%); text-align: center; padding: 0 70px; }}
.board .big {{ font-weight: 800; color: #CBF73E; line-height: 1; }}
.board .small {{ font-weight: 800; text-transform: uppercase; line-height: 1.15; }}
.paper {{ background: #E9E2D2; display: flex; align-items: center; justify-content: center; }}
.sheet {{ background: #F4EFE4; color: #17130E; padding: 70px 80px; border-radius: 6px; text-align: center;
  box-shadow: 0 30px 60px rgba(40,30,15,0.35), 0 4px 10px rgba(40,30,15,0.25); }}
.sheet .line {{ font-weight: 800; text-transform: uppercase; line-height: 1.12; }}
.pop {{ position: absolute; z-index: 40; left: 0; right: 0; margin: 0 auto; width: fit-content; opacity: 0; padding: 12px 26px;
  background: #CBF73E; color: #0B0D12; font-weight: 800; border-radius: 10px; box-shadow: 0 10px 30px rgba(0,0,0,0.45); }}
#caps {{ position: absolute; top: 0; z-index: 50; height: 0; }}
.cap {{ position: absolute; left: 0; right: 0; top: 0; margin: 0 auto; width: fit-content; max-width: 100%; transform: translateY(-50%);
  opacity: 0; text-align: center; text-transform: uppercase; font-weight: 800; line-height: 1.15;
  background: rgba(12,14,18,0.88); border: 2px solid rgba(255,255,255,0.28); border-radius: 14px; }}
{css}
</style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{dur:.3f}" data-width="{W}" data-height="{H}">
{stage_html}
{chr(10).join(audio)}
{chr(10).join(dom)}
<div id="caps">{"".join(caps_html)}</div>
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}};
window.__timelines["root"] = tl;
</script>
</body>
</html>
'''
    with open(os.path.join(proj_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Dựng {proj_dir} ({aspect} {W}x{H}, {dur:.2f}s, {len(plan['scenes'])} cảnh, "
          f"{len(plan.get('captions', []))} cụm phụ đề, {len(audio) - 1} SFX)")
    for w in warns:
        print(f"  [CẢNH BÁO] {w}")
    return proj_dir


CSS_V = """
.top { top: 0; width: 1080px; height: 880px; border-bottom: 3px solid rgba(255,255,255,0.85); }
.full { top: 0; width: 1080px; height: 1920px; }
.board .big { font-size: 190px; } .board .small { font-size: 58px; }
.sheet { max-width: 900px; } .sheet .line { font-size: 92px; }
.pop { font-size: 46px; }
#caps { left: 90px; right: 150px; }
.cap { font-size: 62px; padding: 10px 24px; }
"""

CSS_H = """
.top { top: 0; width: 1000px; height: 1080px; border-right: 3px solid rgba(255,255,255,0.85); }
.full { top: 0; width: 1920px; height: 1080px; }
.board .big { font-size: 170px; } .board .small { font-size: 56px; }
.sheet { max-width: 1300px; } .sheet .line { font-size: 96px; }
.pop { font-size: 40px; }
#caps { left: 160px; right: 160px; }
.cap { font-size: 50px; padding: 8px 22px; }
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--aspect", choices=["9:16", "16:9", "both"], default="9:16")
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    src = os.path.abspath(a.project)
    with open(os.path.join(src, "assets", "plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    if a.aspect == "both":
        base = os.path.normpath(a.out_dir or src)
        built = [build_variant(src, f"{base}-{ASPECT_SUFFIX[x]}", plan, x) for x in ("9:16", "16:9")]
    else:
        built = [build_variant(src, a.out_dir or src, plan, a.aspect)]
    print("\nLint + render (trong <ROOT>/herk-edit-kit):")
    for d in built:
        name = os.path.basename(os.path.normpath(d))
        print(f"  npx hyperframes lint video-projects/{name}")
        print(f"  npx hyperframes render video-projects/{name} --output ../output/{name}/{name}.mp4")


if __name__ == "__main__":
    main()
