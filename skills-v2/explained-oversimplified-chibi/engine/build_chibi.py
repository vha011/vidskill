#!/usr/bin/env python3
"""Biên dịch storyboard.json + assets/timing.json -> index.html, hyperframes.json, meta.json
cho preset `explained-oversimplified-chibi` (hỗ trợ cả 9:16 dọc và 16:9 ngang).
"""
import argparse
import html
import json
import os
import shutil
import sys

# Bảng giọng Cameo mặc định theo 18 ngành nghề (đều là ID chuẩn trong nghe_thu_giong.html)
ROLE_CAMEO_VOICES = {
    "ceo": "Minh Đức",
    "exec-woman": "Mai Anh",
    "dev": "Hải Đăng",
    "doctor": "Thùy Dung",
    "engineer": "Thái Sơn",
    "police": "Quang Sơn",
    "judge": "Thiền Tâm Đức",
    "trader": "Quang Sơn",
    "scientist": "Thiền Tâm Đức",
    "chef": "Thái Sơn",
    "pilot": "Minh Đức",
    "journalist": "Mai Anh",
    "farmer": "Thái Sơn",
    "shipper": "Hải Đăng",
    "professor": "Thiền Tâm Đức",
    "citizen": "Trúc Ly",
    "worker": "Thái Sơn",
    "banker": "Minh Đức",
}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def get_default_narrator_voice(sb):
    if sb.get("voice"):
        return sb["voice"]
    here = os.path.dirname(os.path.abspath(__file__))
    vc_path = os.path.abspath(os.path.join(here, "..", "..", "..", "voice_choice.txt"))
    if os.path.exists(vc_path):
        txt = open(vc_path, encoding="utf-8").read().strip()
        if txt:
            return txt
    return "Adam bựa"


def resolve_beat_voice(sc, b, narrator_voice):
    """Ưu tiên: beat.voice > char.voice (nếu beat.cameo) > ROLE_CAMEO_VOICES[role] (nếu beat.cameo) > narrator."""
    if b.get("voice"):
        return b["voice"]
    speaker_key = b.get("speaker")
    ch_match = None
    for ch in sc.get("chars", []):
        if speaker_key and (ch.get("key") == speaker_key or ch.get("role") == speaker_key):
            ch_match = ch
            break
    if b.get("cameo"):
        if ch_match and ch_match.get("voice"):
            return ch_match["voice"]
        role = (ch_match.get("role") if ch_match else speaker_key) or "citizen"
        v = ROLE_CAMEO_VOICES.get(role, "Trúc Ly")
        if v == narrator_voice:
            v = "Trúc Ly" if narrator_voice != "Trúc Ly" else "Hải Đăng"
        return v
    return narrator_voice


def export_script(proj, sb):
    narrator_voice = get_default_narrator_voice(sb)
    sentences = []
    for sc in sb.get("scenes", []):
        beats = sc.get("beats", [])
        for i, b in enumerate(beats):
            is_last = (i == len(beats) - 1)
            pause = b.get("pause", 0.7 if is_last else 0.45)
            v = resolve_beat_voice(sc, b, narrator_voice)
            sentences.append({
                "text": b["text"],
                "voice": v,
                "pause": pause,
            })
    script = {
        "voice": narrator_voice,
        "lead": float(sb.get("lead", 0.35)),
        "tail": float(sb.get("tail", 0.9)),
        "sentences": sentences,
    }
    out_path = os.path.join(proj, "script.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=2)
    cameo_cnt = sum(1 for s in sentences if s["voice"] != narrator_voice)
    print(f"Đã xuất {out_path} ({len(sentences)} câu, narrator='{narrator_voice}', cameo={cameo_cnt} câu)")


def compile_html(proj, sb):
    timing_path = os.path.join(proj, "assets", "timing.json")
    if not os.path.exists(timing_path):
        sys.exit(f"Không tìm thấy {timing_path} — hãy chạy build_voiceover.py trước.")
    timing_data = json.load(open(timing_path, encoding="utf-8"))
    t_items = timing_data.get("sentences", timing_data) if isinstance(timing_data, dict) else timing_data

    aspect = sb.get("aspect", "9:16")
    W, H = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    fps = int(sb.get("fps", 30))

    here = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(proj, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    shutil.copy2(os.path.join(here, "chibi_cast.js"), os.path.join(assets_dir, "chibi_cast.js"))
    shutil.copy2(os.path.join(here, "chibi_scenes.js"), os.path.join(assets_dir, "chibi_scenes.js"))

    # Map beats to timing
    idx = 0
    scene_plans = []
    all_chars = []
    sfx_tags = []
    sfx_count = 0
    dur_map = {"sfx_whoosh.wav": 0.55, "sfx_ping.wav": 0.55, "sfx_hit.wav": 0.55, "sfx_click.wav": 0.35}

    for si, sc in enumerate(sb.get("scenes", [])):
        sid = f"s{si + 1}"
        beats = sc.get("beats", [])
        beat_plans = []
        s_start = None
        s_end = None
        for b in beats:
            ti = t_items[idx]
            idx += 1
            st = float(ti["start"])
            en = float(ti["end"])
            se = float(ti.get("scene_end", en + 0.3))
            if s_start is None:
                s_start = 0.0 if si == 0 else st
            s_end = se
            beat_plans.append({
                "text": b["text"],
                "caption": b.get("caption") or b["text"],
                "bubble": b.get("bubble") or (b["text"] if b.get("cameo") else ""),
                "cameo": bool(b.get("cameo", False) or b.get("voice")),
                "start": st,
                "end": en,
                "speaker": b.get("speaker"),
                "expr": b.get("expr"),
                "sfx": b.get("sfx"),
                "shake": bool(b.get("shake", False)),
            })
            if b.get("sfx") and os.path.exists(os.path.join(proj, "assets", b["sfx"])):
                sfx_count += 1
                sf = b["sfx"]
                tr = (sfx_count % 5) + 1
                sfx_tags.append(
                    f'  <audio id="sfx{sfx_count}" src="assets/{esc(sf)}" data-start="{round(st, 2)}" '
                    f'data-duration="{dur_map.get(sf, 0.6)}" data-track-index="{tr}" data-volume="0.55"></audio>'
                )
        if si > 0 and os.path.exists(os.path.join(proj, "assets", "sfx_whoosh.wav")):
            sfx_count += 1
            tr = (sfx_count % 5) + 1
            sfx_tags.append(
                f'  <audio id="sfx{sfx_count}" src="assets/sfx_whoosh.wav" data-start="{round(s_start, 2)}" '
                f'data-duration="0.6" data-track-index="{tr}" data-volume="0.45"></audio>'
            )

        chars_plan = []
        for ci, ch in enumerate(sc.get("chars", [])):
            cid = f"{sid}-c{ci + 1}"
            chars_plan.append({
                "id": cid,
                "key": ch.get("key") or ch.get("role"),
                "role": ch.get("role", "citizen"),
                "x": ch.get("x", W // 2),
                "y": ch.get("y", int(H * 0.62)),
                "scale": ch.get("scale", 1.55 if W < H else 1.35),
                "flip": bool(ch.get("flip", False)),
                "expr": ch.get("expr", "happy"),
                "hold": ch.get("hold"),
                "enter": ch.get("enter", "hop-up"),
            })
            all_chars.append([cid, chars_plan[-1]])

        scene_plans.append({
            "sid": sid,
            "start": round(s_start, 3),
            "end": round(s_end, 3),
            "bg": sc.get("bg", "map-usa"),
            "bg_opts": {
                "bg": sc.get("bg", "map-usa"),
                "highlight_color": sc.get("highlight_color"),
                "map_label": sc.get("map_label"),
                "cattle_belt": bool(sc.get("cattle_belt", False)),
                "props": sc.get("props", []),
            },
            "camera": sc.get("camera", "zoom-in"),
            "title_badge": sc.get("title_badge", ""),
            "chars": chars_plan,
            "beats": beat_plans,
        })

    # Make scenes seamless & match audio length exactly
    for i in range(len(scene_plans) - 1):
        scene_plans[i]["end"] = scene_plans[i + 1]["start"]
    total = float(timing_data.get("total_duration", scene_plans[-1]["end"])) if isinstance(timing_data, dict) else scene_plans[-1]["end"]
    scene_plans[-1]["end"] = round(total, 3)

    scenes_html = []
    for sp in scene_plans:
        sid = sp["sid"]
        chars_div = []
        for ch in sp["chars"]:
            sz = int(240 * ch["scale"])
            left = int(ch["x"] - sz / 2)
            top = int(ch["y"] - sz / 2)
            bub_top = max(160, top - 110)
            bub_left = max(48, min(W - 420, int(ch["x"] - 190)))
            chars_div.append(
                f'      <div id="{ch["id"]}" class="chibi-char" style="left:{left}px;top:{top}px;width:{sz}px;height:{sz}px;"></div>\n'
                f'      <div id="{ch["id"]}-bub" class="cameo-bubble" style="left:{bub_left}px;top:{bub_top}px;"></div>'
            )
        badge_html = f'<div class="scene-badge">{esc(sp["title_badge"])}</div>' if sp["title_badge"] else ""
        scenes_html.append(f"""  <section id="{sid}" class="scene">
    <div id="{sid}-cam" class="cam-layer">
      <svg id="{sid}-bg" class="bg-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"></svg>
{chr(10).join(chars_div)}
    </div>
    {badge_html}
  </section>""")

    cap_bottom = 260 if W < H else 85
    cap_size = 56 if W < H else 46

    html_out = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>{esc(sb.get("title", "OverSimplified Chibi Video"))}</title>
<style>
  @font-face {{
    font-family: 'BeVietnamPro';
    src: url('assets/fonts/BeVietnamPro-Bold.ttf');
    font-weight: 700;
  }}
  @font-face {{
    font-family: 'BeVietnamPro';
    src: url('assets/fonts/BeVietnamPro-ExtraBold.ttf');
    font-weight: 800;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {W}px; height: {H}px; overflow: hidden;
    background: #1C2127;
    font-family: 'BeVietnamPro', sans-serif;
  }}
  #root {{
    position: relative; width: {W}px; height: {H}px; overflow: hidden;
  }}
  .scene {{
    position: absolute; inset: 0; width: {W}px; height: {H}px;
    opacity: 0; overflow: hidden;
  }}
  .cam-layer {{
    position: absolute; inset: 0; width: {W}px; height: {H}px;
    transform-origin: center center;
  }}
  .bg-svg {{ position: absolute; inset: 0; display: block; }}
  .chibi-char {{ position: absolute; pointer-events: none; transform-origin: 50% 88%; }}
  .cameo-bubble {{
    position: absolute; max-width: 380px; min-width: 160px;
    background: #FFFFFF; color: #1D1916;
    border: 4px solid #1D1916; border-radius: 24px;
    padding: 14px 22px; font-size: 28px; font-weight: 800; line-height: 1.25;
    text-align: center; opacity: 0; pointer-events: none; z-index: 40;
    box-shadow: 0 10px 24px rgba(0,0,0,0.28);
    transform-origin: 50% 100%;
  }}
  .cameo-bubble::after {{
    content: ""; position: absolute; bottom: -16px; left: 50%; transform: translateX(-50%);
    border-width: 16px 12px 0 12px; border-style: solid;
    border-color: #1D1916 transparent transparent transparent;
  }}
  .scene-badge {{
    position: absolute; top: 88px; left: 50%; transform: translateX(-50%);
    background: rgba(20, 22, 26, 0.84);
    color: #FDE047;
    border: 3px solid rgba(253, 224, 71, 0.65);
    padding: 12px 32px;
    border-radius: 999px;
    font-size: 30px; font-weight: 800; letter-spacing: 1px;
    white-space: nowrap;
    box-shadow: 0 10px 28px rgba(0,0,0,0.4);
  }}
  #caption-wrap {{
    position: absolute; left: 56px; right: 56px; bottom: {cap_bottom}px;
    text-align: center; pointer-events: none; z-index: 50;
  }}
  #caption-text {{
    display: inline-block;
    font-size: {cap_size}px; font-weight: 800; line-height: 1.24;
    color: #FFFFFF;
    text-shadow: 0 5px 16px rgba(0,0,0,0.92), 0 0 4px rgba(0,0,0,0.95), 2px 2px 0 #111;
    padding: 10px 24px;
    border-radius: 16px;
  }}
</style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{round(total, 2)}" data-width="{W}" data-height="{H}">
{chr(10).join(scenes_html)}
  <div id="caption-wrap"><div id="caption-text"></div></div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{round(total, 2)}" data-track-index="9" data-volume="1"></audio>
{chr(10).join(sfx_tags)}
</div>
<script src="assets/gsap.min.js"></script>
<script src="assets/chibi_cast.js"></script>
<script src="assets/chibi_scenes.js"></script>
<script>
(function () {{
  const W = {W}, H = {H};
  const PLANS = {json.dumps(scene_plans, ensure_ascii=False)};
  const CHARS = {json.dumps(all_chars, ensure_ascii=False)};

  PLANS.forEach((p) => {{
    window.renderChibiBackdrop(p.sid + '-bg', p.bg_opts, W, H);
  }});
  CHARS.forEach(([cid, cfg]) => {{
    window.renderChibiChar(cid, cfg);
  }});

  const tl = gsap.timeline({{ paused: true }});
  const capEl = document.getElementById('caption-text');

  function setExpr(cid, expr, at) {{
    if (!document.getElementById(cid)) return;
    tl.set('#' + cid + ' .expr', {{ opacity: 0 }}, at);
    tl.set('#' + cid + ' .expr-' + (expr || 'happy'), {{ opacity: 1 }}, at);
  }}

  function talkHop(cid, baseExpr, s, e) {{
    if (!document.getElementById(cid)) return;
    let tog = true;
    for (let t = s; t < e - 0.14; t += 0.22) {{
      if (baseExpr !== 'shock_jaw') {{
        setExpr(cid, tog ? 'talk' : (baseExpr || 'happy'), t);
      }}
      tl.to('#' + cid, {{ y: tog ? -14 : 0, rotation: tog ? 2.5 : -2.2, duration: 0.16, ease: 'sine.inOut' }}, t);
      tog = !tog;
    }}
    setExpr(cid, baseExpr || 'happy', e);
    tl.to('#' + cid, {{ y: 0, rotation: 0, duration: 0.18 }}, e);
  }}

  PLANS.forEach((p, si) => {{
    const s = p.start, e = p.end, dur = Math.max(0.5, e - s);
    tl.set('#' + p.sid, {{ opacity: 1 }}, s);
    if (si < PLANS.length - 1) {{
      tl.set('#' + p.sid, {{ opacity: 0 }}, e);
    }}

    // Subtle OverSimplified camera drift
    if (p.camera === 'zoom-in') {{
      tl.fromTo('#' + p.sid + '-cam', {{ scale: 1.0 }}, {{ scale: 1.06, duration: dur, ease: 'none' }}, s);
    }} else if (p.camera === 'zoom-out') {{
      tl.fromTo('#' + p.sid + '-cam', {{ scale: 1.08 }}, {{ scale: 1.0, duration: dur, ease: 'none' }}, s);
    }} else if (p.camera === 'pan-right') {{
      tl.fromTo('#' + p.sid + '-cam', {{ x: -24, scale: 1.05 }}, {{ x: 24, scale: 1.05, duration: dur, ease: 'none' }}, s);
    }}

    // Props pop-in
    const props = document.querySelectorAll('#' + p.sid + '-bg .chibi-prop');
    props.forEach((pr, idx) => {{
      tl.fromTo(pr, {{ opacity: 0, y: 28 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: 'back.out(1.6)' }}, s + 0.12 + idx * 0.14);
    }});

    // Characters enter with OverSimplified bounce/hop
    p.chars.forEach((ch, idx) => {{
      const delay = s + 0.06 + idx * 0.12;
      if (ch.enter === 'hop-left') {{
        tl.fromTo('#' + ch.id, {{ x: -240, opacity: 0, rotation: -8 }}, {{ x: 0, opacity: 1, rotation: 0, duration: 0.55, ease: 'back.out(1.5)' }}, delay);
      }} else if (ch.enter === 'hop-right') {{
        tl.fromTo('#' + ch.id, {{ x: 240, opacity: 0, rotation: 8 }}, {{ x: 0, opacity: 1, rotation: 0, duration: 0.55, ease: 'back.out(1.5)' }}, delay);
      }} else {{
        tl.fromTo('#' + ch.id, {{ y: 90, opacity: 0, scale: 0.82 }}, {{ y: 0, opacity: 1, scale: 1.0, duration: 0.48, ease: 'back.out(1.7)' }}, delay);
      }}
    }});

    // Beats: captions + speaking character animation + expression swaps
    p.beats.forEach((b) => {{
      tl.call(() => {{ capEl.textContent = b.caption; }}, null, b.start);
      tl.fromTo('#caption-text', {{ scale: 0.92, opacity: 0.65 }}, {{ scale: 1, opacity: 1, duration: 0.18, ease: 'back.out(1.8)' }}, b.start);

      let targetChar = p.chars.find((c) => c.key === b.speaker || c.role === b.speaker) || p.chars[0];
      if (targetChar) {{
        const ex = b.expr || targetChar.expr || 'happy';
        setExpr(targetChar.id, ex, b.start);
        talkHop(targetChar.id, ex, b.start, b.end);
        if (b.bubble) {{
          const bubEl = document.getElementById(targetChar.id + '-bub');
          if (bubEl) {{
            tl.call(() => {{ bubEl.textContent = b.bubble; }}, null, b.start);
            tl.fromTo('#' + targetChar.id + '-bub', {{ opacity: 0, scale: 0.72, y: 12 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.24, ease: 'back.out(1.8)' }}, b.start);
            tl.to('#' + targetChar.id + '-bub', {{ opacity: 0, scale: 0.85, duration: 0.18 }}, b.end + 0.12);
          }}
        }}
      }}
      if (b.shake) {{
        [[-14, 8], [14, -8], [-10, -6], [10, 6], [0, 0]].forEach(([dx, dy], k) => {{
          tl.to('#' + p.sid + '-cam', {{ x: dx, y: dy, duration: 0.05, ease: 'none' }}, b.start + k * 0.05);
        }});
      }}
    }});
  }});

  tl.to({{}}, {{ duration: 0.01 }}, {round(total, 2)});
  window.__timelines = window.__timelines || {{}};
  window.__timelines['root'] = tl;
}})();
</script>
</body>
</html>
"""
    with open(os.path.join(proj, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_out)

    hf = {"width": W, "height": H, "fps": fps, "duration": round(total, 2)}
    with open(os.path.join(proj, "hyperframes.json"), "w", encoding="utf-8") as f:
        json.dump(hf, f, indent=2)

    meta = {"title": sb.get("title", "OverSimplified Chibi"), "preset": "explained-oversimplified-chibi", "aspect": aspect, "duration": round(total, 2)}
    with open(os.path.join(proj, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"Đã biên dịch index.html ({len(scene_plans)} cảnh, {W}x{H}, {total:.2f}s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", help="Thư mục dự án chứa storyboard.json")
    ap.add_argument("--export-script", action="store_true", help="Xuất script.json")
    a = ap.parse_args()
    sb = json.load(open(os.path.join(a.project, "storyboard.json"), encoding="utf-8-sig"))
    if a.export_script:
        export_script(a.project, sb)
    else:
        compile_html(a.project, sb)


if __name__ == "__main__":
    main()
