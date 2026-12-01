#!/usr/bin/env python3
"""Biến danh sách cảnh ngắn (assets/shots.json) thành assets/plan.json đúng schema short-form-edit của herk,
rồi chạy bộ kiểm tra của herk + báo cáo nhịp.

  python plan_tool.py build <project> [--profile short|long]   shots.json -> plan.json (+ footage-ledger.json), rồi check
  python plan_tool.py check <project> [--profile short|long]   chỉ kiểm tra plan.json hiện có

AI chỉ viết shots.json; script tự tính thời điểm cắt (căn khung hình), mốc neo, sự kiện, phụ đề 1–3 từ,
sổ B-roll (hash SHA-256). Ví dụ shots.json:
{
  "emphasis": {"sai": "red", "AI": "teal", "miễn phí": "green"},
  "shots": [
    {"anchor": "Bạn có biết", "layout": "broll-split", "kind": "phone-stats", "title": "80% XEM TRÊN ĐIỆN THOẠI"},
    {"anchor": "Hôm nay", "layout": "face"},
    {"anchor": "Bước một", "layout": "paper", "text": "BƯỚC 1\\nCẮT LẶNG", "pops": [{"anchor": "khoảng lặng", "text": "−30%"}]},
    {"anchor": "thêm phụ đề", "layout": "face", "zoom": 1.25},
    {"anchor": "chèn cảnh", "layout": "broll", "kind": "broll-hands", "from": 1.0, "holdReason": "giữ trọn hành động"}
  ]
}
- anchor: cụm từ ĐÚNG như trong assets/transcript.json, theo thứ tự xuất hiện. Cảnh đầu tiên luôn bắt đầu ở 0.
- layout: face (người nói) | split (chữ/đồ họa ở trên, người nói ở dưới; cần "title" hoặc "text") | broll-split (clip ở trên,
  người nói ở dưới) | broll (clip toàn khung) | paper (thẻ chữ toàn khung; cần "text"). broll/broll-split cần "kind" = assets/<kind>.mp4.
- Tùy chọn: title (chữ trên khung B-roll), text (thẻ paper, \\n xuống dòng), zoom (face, 1.1–1.3 = punch-in),
  from (giây bắt đầu trong clip B-roll), fit: "contain" (giữ trọn khung clip), pops (nhãn bật lên đúng từ),
  sfx (tap|swipe|impact|check|none), holdReason (bắt buộc khi cảnh dài hơn 2,2 s không có sự kiện nào).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VALIDATORS = os.path.join(HERE, "..", "scripts")
LAYOUTS = {"face", "split", "broll", "broll-split", "paper"}
SPEAKER_LAYOUTS = {"face", "split", "broll-split"}
DEFAULT_SFX = {"split": "swipe", "broll": "swipe", "broll-split": "swipe", "paper": "impact", "face": "none"}
PROFILES = {
    # Số đo từ EDITING-PLAYBOOK của herk (reel) và mức "để bài giảng có chỗ thở" cho video dài.
    "short": {"avg_shot": (1.1, 1.4), "max_shot": 2.8, "first_cut": (0.6, 1.0), "absent": 3.5, "cadence_strict": True},
    "long": {"avg_shot": (3.0, 8.0), "max_shot": 20.0, "first_cut": (0.6, 3.0), "absent": 8.0, "cadence_strict": False},
}
CAPTION_LEAD = 2 / 30
SENT_END = ".?!…"
SOFT = ",;:"


def norm(t):
    return re.sub(r"[^\w]", "", t.lower())


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def find_phrase(words, phrase, start_idx):
    toks = [norm(t) for t in phrase.split() if norm(t)]
    keys = [norm(w["text"]) for w in words]
    for i in range(start_idx, len(words) - len(toks) + 1):
        if keys[i:i + len(toks)] == toks:
            return i
    return None


def suggest(words, phrase, start_idx):
    first = norm(phrase.split()[0]) if phrase.split() else ""
    hits = [i for i in range(start_idx, len(words)) if norm(words[i]["text"]) == first][:3]
    return [" ".join(w["text"] for w in words[i:i + 4]) for i in hits]


def build_captions(words, emphasis, max_words=3, max_chars=18):
    emph = {}
    for k, v in (emphasis or {}).items():
        toks = [norm(t) for t in k.split() if norm(t)]
        emph[tuple(toks)] = v
    colors = [None] * len(words)
    phrase_id = [None] * len(words)  # không ngắt phụ đề giữa một cụm từ khóa
    keys = [norm(w["text"]) for w in words]
    for toks, color in emph.items():
        for i in range(len(words) - len(toks) + 1):
            if tuple(keys[i:i + len(toks)]) == toks:
                for j in range(i, i + len(toks)):
                    colors[j] = color
                    phrase_id[j] = i

    groups, cur = [], []
    for i, w in enumerate(words):
        if cur:
            gap = w["start"] - words[cur[-1]]["end"]
            text_len = len(" ".join(words[j]["text"] for j in cur + [i]))
            same_phrase = phrase_id[i] is not None and phrase_id[i] == phrase_id[cur[-1]]
            phrase_len = sum(1 for p in phrase_id if p == i) if phrase_id[i] == i else 1
            too_long = len(cur) + phrase_len > max_words or text_len > max_chars
            if gap >= 0.25 or (not same_phrase and too_long):
                groups.append(cur)
                cur = []
        cur.append(i)
        if w["text"][-1:] in SENT_END + SOFT:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

    caps, prev_end = [], 0.0
    for gi, g in enumerate(groups):
        first, last = words[g[0]], words[g[-1]]
        s = max(prev_end, round(first["start"] - CAPTION_LEAD, 3))
        if gi == 0 and s < 0.1:
            s = 0.0  # khung đầu tiên đã có phụ đề
        e = round(last["end"] + 0.35, 3)
        if gi + 1 < len(groups):
            e = min(e, max(last["end"], round(words[groups[gi + 1][0]]["start"] - CAPTION_LEAD, 3)))
        cap_words = []
        for j in g:
            w = words[j]
            cw = {"text": w["text"], "start": w["start"], "end": w["end"]}
            if "sourceStart" in w:
                cw["sourceStart"], cw["sourceEnd"] = w["sourceStart"], w["sourceEnd"]
            if colors[j]:
                cw["color"] = colors[j]
            cap_words.append(cw)
        caps.append({"start": s, "end": e, "words": cap_words})
        prev_end = e
    return caps


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clip_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def cmd_build(proj, profile):
    assets = os.path.join(proj, "assets")
    tr = load(os.path.join(assets, "transcript.json"))
    edl = load(os.path.join(assets, "edit-decisions.json"))
    fps = int(edl.get("fps", 30))
    duration = float(edl["duration"])
    words = [w for w in tr["words"] if w.get("type", "word") != "spacing"]
    spec = load(os.path.join(assets, "shots.json"))
    shots = spec["shots"]

    errors, scenes, events, idx = [], [], [], 0
    for n, sh in enumerate(shots):
        layout = sh.get("layout", "face")
        if layout not in LAYOUTS:
            errors.append(f"cảnh {n + 1}: layout {layout!r} không hợp lệ ({', '.join(sorted(LAYOUTS))})")
            continue
        if "broll" in layout and not sh.get("kind"):
            errors.append(f"cảnh {n + 1} ({layout}) thiếu \"kind\" (tên clip assets/<kind>.mp4)")
        if layout == "split" and not (sh.get("title") or sh.get("text")):
            errors.append(f"cảnh {n + 1} (split) cần \"title\" hoặc \"text\" cho nửa trên")
        if layout == "paper" and not sh.get("text"):
            errors.append(f"cảnh {n + 1} (paper) cần \"text\"")
        if n == 0:
            hit = 0
        else:
            hit = find_phrase(words, sh["anchor"], idx)
            if hit is None:
                alt = suggest(words, sh["anchor"], idx)
                errors.append(f"cảnh {n + 1}: không thấy anchor {sh['anchor']!r} sau từ #{idx}"
                              + (f"; gần giống: {alt}" if alt else ""))
                continue
        anchor_time = words[hit]["start"]
        start = 0.0 if not scenes else int(anchor_time * fps) / fps
        if scenes and start <= scenes[-1]["start"]:
            errors.append(f"cảnh {n + 1}: anchor {sh['anchor']!r} quá sát cảnh trước (cần cách ít nhất 1 khung)")
            continue
        n_words = max(1, len(sh.get("anchor", "").split()))
        sc = {k: v for k, v in sh.items() if k not in ("anchor", "pops")}
        narrated_open = n == 0 and spec.get("narrated") and anchor_time > 0.2
        sc.update({"id": f"s{len(scenes):02d}", "start": round(start, 6), "layout": layout,
                   # Thuyết minh VieNeu có 0,5 s lặng đầu bài: cảnh mở đầu neo vào khung 0.
                   "anchor": "(mở đầu)" if narrated_open else (sh.get("anchor") or " ".join(w["text"] for w in words[:3])),
                   "anchorTime": 0.0 if narrated_open else round(anchor_time, 3)})
        if n == 0 and anchor_time > 0.2 and not spec.get("narrated"):
            errors.append(f"lời đầu tiên bắt đầu ở {anchor_time:.2f}s (> 0,2 s): chạy lại finalize_cut.py --lead 0.1")
        scenes.append(sc)
        ev = sh.get("sfx", DEFAULT_SFX[layout])
        events.append({"time": round(start, 3), "type": ev, "visual": sc["id"], "anchor": sc["anchor"]})
        pops = []
        for p in sh.get("pops", []):
            ph = find_phrase(words, p["anchor"], hit)
            if ph is None:
                errors.append(f"cảnh {n + 1}: không thấy pop anchor {p['anchor']!r}")
                continue
            t = words[ph]["start"]
            pops.append({"text": p["text"], "time": round(t, 3)})
            events.append({"time": round(t, 3), "type": p.get("sfx", "check"), "visual": sc["id"], "anchor": p["anchor"]})
        if pops:
            sc["pops"] = pops
        idx = hit + (n_words if n else 0)

    for i, sc in enumerate(scenes):
        sc["end"] = round(scenes[i + 1]["start"], 6) if i + 1 < len(scenes) else duration
        for p in sc.get("pops", []):
            if not sc["start"] <= p["time"] < sc["end"]:
                errors.append(f"{sc['id']}: pop {p['text']!r} ở {p['time']}s nằm ngoài cảnh")
    if errors:
        print("LỖI shots.json:\n  " + "\n  ".join(errors))
        sys.exit(1)

    plan = {"duration": duration, "fps": fps, "profile": profile, "scenes": scenes,
            "events": sorted(events, key=lambda e: e["time"]),
            # Tiếng Việt tính theo âm tiết: 1–3 từ tiếng Anh của herk ~ tối đa 4 âm tiết.
            "captions": build_captions(words, spec.get("emphasis"),
                                       *((4, 22) if str(tr.get("language", "vi")).startswith("vi") else (3, 18)))}
    for k in ("faceX", "faceY", "title", "trackFace", "narrated"):
        if k in spec:
            plan[k] = spec[k]
    dump(os.path.join(assets, "plan.json"), plan)

    ledger, footage = [], [s for s in scenes if "broll" in s["layout"]]
    for s in footage:
        rel = f"assets/{s['kind']}.mp4"
        path = os.path.join(proj, rel)
        if not os.path.isfile(path):
            continue
        src_from = float(s.get("from", 0))
        cd = clip_duration(path) or 0
        span = s["end"] - s["start"]
        if cd and src_from + span > cd + 0.05:
            print(f"  [CẢNH BÁO] {s['id']}: clip {rel} dài {cd:.2f}s, không đủ cho {span:.2f}s từ giây {src_from}")
        ledger.append({"scene": s["id"], "sourceSceneId": s.get("sceneId", s["kind"]), "asset": rel, "sha256": sha256(path),
                       "sourceStart": src_from, "sourceEnd": round(src_from + min(span, cd or span), 3),
                       "framing": s.get("framing", {"9x16": "kiểm tra hành động còn trong khung", "16x9": "kiểm tra hành động còn trong khung"})})
    if footage:
        dump(os.path.join(assets, "footage-ledger.json"), ledger)
    print(f"-> assets/plan.json: {len(scenes)} cảnh, {len(plan['events'])} sự kiện, {len(plan['captions'])} cụm phụ đề")
    return cmd_check(proj, profile)


def run_validator(name, proj):
    r = subprocess.run(["node", os.path.join(VALIDATORS, name), proj], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "errors": [f"{name} không chạy được: {(r.stderr or r.stdout).strip()[:300]}"]}


def cmd_check(proj, profile):
    plan = load(os.path.join(proj, "assets", "plan.json"))
    rule = PROFILES[profile]
    res = run_validator("validate-plan.mjs", proj)
    errs = res.get("errors", [])
    cadence = [e for e in errs if e.startswith("Unexplained visual-event gap")]
    if not rule["cadence_strict"]:
        errs = [e for e in errs if e not in cadence]
    hard = list(errs)
    if any("broll" in s["layout"] for s in plan["scenes"]):
        foot = run_validator("validate-footage.mjs", proj)
        hard += [f"footage: {e}" for e in foot.get("errors", [])]

    warns = []
    scenes = plan["scenes"]
    lens = [s["end"] - s["start"] for s in scenes]
    avg = sum(lens) / len(lens)
    lo, hi = rule["avg_shot"]
    if not lo <= avg <= hi:
        warns.append(f"độ dài cảnh trung bình {avg:.2f}s (chuẩn {lo}–{hi}s)")
    for s, d in zip(scenes, lens):
        if d > rule["max_shot"] and not s.get("holdReason"):
            warns.append(f"{s['id']} dài {d:.2f}s > {rule['max_shot']}s mà không có holdReason")
    if len(scenes) > 1:
        fc = scenes[1]["start"]
        if not rule["first_cut"][0] <= fc <= rule["first_cut"][1]:
            warns.append(f"lần cắt đầu ở {fc:.2f}s (chuẩn {rule['first_cut'][0]}–{rule['first_cut'][1]}s, đúng từ có sức nặng đầu tiên)")
    absent = 0.0
    narrated = bool(plan.get("narrated"))
    if narrated:
        bad = [s["id"] for s in scenes if s["layout"] not in ("broll", "paper")]
        if bad:
            hard.append(f"video thuyết minh (narrated) chỉ dùng broll/paper; sửa cảnh {bad} (herk: không đặt giọng AI lên hình người thật)")
    for s, d in zip(scenes, [] if narrated else lens):
        absent = 0.0 if s["layout"] in SPEAKER_LAYOUTS else absent + d
        if absent > rule["absent"]:
            warns.append(f"người nói vắng {absent:.1f}s đến {s['id']} (tối đa {rule['absent']}s)")
            absent = -1e9
    kinds = [s["kind"] for s in scenes if s.get("kind") and s["layout"] != "face"]
    dup = sorted({k for k in kinds if kinds.count(k) > 1})
    if dup:
        warns.append(f"cùng một clip B-roll dùng nhiều lần: {dup} (herk: mỗi cảnh B-roll chỉ dùng một lần)")
    share = {lay: sum(d for s, d in zip(scenes, lens) if s["layout"] == lay) / plan["duration"] for lay in LAYOUTS}
    metrics = res.get("metrics", {})

    print(f"\n== Kiểm tra ({profile}) ==")
    print("Số đo: " + ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in metrics.items()))
    print("Tỷ lệ: " + ", ".join(f"{k} {v * 100:.0f}%" for k, v in share.items() if v))
    if cadence and not rule["cadence_strict"]:
        print(f"(video dài: bỏ qua {len(cadence)} lỗi nhịp 2,2 s của reel)")
    for w in warns:
        print(f"  [NHỊP] {w}")
    if hard:
        print("LỖI (phải sửa):\n  " + "\n  ".join(hard))
        sys.exit(1)
    print("ĐẠT kiểm tra cấu trúc của herk." + (" Còn cảnh báo nhịp ở trên." if warns else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "check"])
    ap.add_argument("project")
    ap.add_argument("--profile", choices=list(PROFILES), default="short")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    (cmd_build if a.cmd == "build" else cmd_check)(proj, a.profile)


if __name__ == "__main__":
    main()
