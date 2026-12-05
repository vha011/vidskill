#!/usr/bin/env python3
"""Engine preset bds-review-sales (video review bất động sản dọc 9:16 trên ảnh vệ tinh).

  python build_bds.py init   <dự-án> [--input INPUT.md]  bảng nhập liệu -> storyboard.json (tự sinh kịch bản)
  python build_bds.py plan   <dự-án>                     xoay vòng / đổi phong cách, hook, camera, nhịp kịch bản
  python build_bds.py styles                             liệt kê phong cách, kiểu mở đầu, camera, nhịp kịch bản
  python build_bds.py check  <dự-án>                     kiểm tra storyboard, báo lỗi dễ hiểu
  python build_bds.py geo    <dự-án>                     tìm tọa độ/ranh giới/đường + tải ảnh vệ tinh
  python build_bds.py script <dự-án>                     xuất script.json cho build_voiceover.py
  python build_bds.py build  <dự-án>                     dựng index.html

Thường chỉ cần: run_bds.py <slug> (chạy đủ các bước + giọng + nhạc + render + đóng gói).
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bds_build as B  # noqa: E402
import bds_geo as G  # noqa: E402
import bds_input as I  # noqa: E402
import bds_page as P  # noqa: E402
import bds_styles as ST  # noqa: E402

SKILL = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(SKILL, "..", ".."))
KNOWN = set(B.TYPE_DEF) | set(B.PANELS)


def load_sb(proj):
    p = os.path.join(proj, "storyboard.json")
    if not os.path.isfile(p):
        sys.exit(f"[LỖI] Chưa có {p}. Chạy: build_bds.py init {proj}")
    try:
        return json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"[LỖI] storyboard.json sai cú pháp JSON ở dòng {e.lineno}, cột {e.colno}: {e.msg}")


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def cmd_init(proj, inp=None, style="", hook="", camera="", flow=""):
    inp = inp or os.path.join(proj, "INPUT.md")
    if not os.path.isfile(inp):
        os.makedirs(proj, exist_ok=True)
        shutil.copy(os.path.join(SKILL, "template", "INPUT.md"), os.path.join(proj, "INPUT.md"))
        sys.exit(f"Đã tạo bảng nhập liệu mẫu: {os.path.join(proj, 'INPUT.md')}\nĐiền bảng rồi chạy lại lệnh.")
    sb, warns = I.build_storyboard(inp, proj, style_override=style, hook_override=hook,
                                   camera_override=camera, flow_override=flow)
    save_json(os.path.join(proj, "storyboard.json"), sb)
    ST.record_history(os.path.basename(os.path.normpath(proj)),
                      sb.get("style"), sb.get("hook"), sb.get("camera"), sb.get("flow"))
    n = sum(len(s["say"]) for s in sb["scenes"])
    words = sum(len(I.speakable(x).split()) for s in sb["scenes"] for x in s["say"])
    print(f"Đã tạo storyboard.json: {len(sb['scenes'])} cảnh, {n} câu, ~{words / 3.6 + n * 0.75:.0f} giây")
    print(f"  Loại hình: {sb.get('property_type')} · Style: {sb.get('style')} · Hook: {sb.get('hook')} · Camera: {sb.get('camera')} · Flow: {sb.get('flow')}")
    for s in sb["scenes"]:
        print(f"  [{s['id']:<10}] {s['type']:<12} {' '.join(s['say'])[:88]}")
    for w in warns:
        print("  [CẢNH BÁO] " + w)
    return sb


def cmd_styles():
    print("=== LOẠI HÌNH BĐS ===")
    for k, v in ST.PROPERTY_TYPES.items():
        print(f"  {k:<12} {v['label']} (gợi ý: {', '.join(v['preferred_styles'])})")
    print("\n=== 6 PHONG CÁCH (STYLE) ===")
    for k, v in ST.STYLES.items():
        print(f"  {k:<18} {v['name']}")
    print("\n=== 4 KIỂU MỞ ĐẦU (HOOK) ===")
    for k, v in ST.HOOKS.items():
        print(f"  {k:<18} {v}")
    print("\n=== 4 CHẾ ĐỘ CAMERA ===")
    for k, v in ST.CAMERAS.items():
        print(f"  {k:<18} {v}")
    print("\n=== 4 NHỊP KỊCH BẢN (FLOW) ===")
    for k, v in ST.FLOWS.items():
        print(f"  {k:<18} {v}")


def cmd_plan(proj, inp=None, style="", hook="", camera="", flow=""):
    """Đổi cách thể hiện (style/hook/camera/flow) cho dự án hiện có mà giữ nguyên dữ liệu gốc."""
    inp = inp or os.path.join(proj, "INPUT.md")
    if os.path.isfile(inp):
        return cmd_init(proj, inp=inp, style=style, hook=hook, camera=camera, flow=flow)
    sb = load_sb(proj)
    has_media = any(sc.get("media") or sc.get("items") or sc.get("photos") for sc in sb.get("scenes") or [])
    pres = ST.pick_presentation(sb.get("property_type", "dat-le"), has_media=has_media, proj=proj,
                                style_req=style, hook_req=hook, camera_req=camera, flow_req=flow)
    sb.update(pres)
    save_json(os.path.join(proj, "storyboard.json"), sb)
    ST.record_history(os.path.basename(os.path.normpath(proj)),
                      pres["style"], pres["hook"], pres["camera"], pres["flow"])
    print(f"Đã cập nhật cách thể hiện: style={pres['style']} · hook={pres['hook']} · camera={pres['camera']} · flow={pres['flow']}")
    return sb


def cmd_check(proj):
    sb = load_sb(proj)
    errs, warns = [], []
    if not G.parse_coords(sb.get("site")):
        errs.append("site: thiếu/không đọc được tọa độ vị trí (dùng 'vĩ độ, kinh độ' hoặc link Google Maps).")
    if sb.get("style") and sb["style"] not in ST.STYLES:
        warns.append(f"style '{sb['style']}' không có trong danh sách ({', '.join(ST.STYLES)}), sẽ dùng mặc định.")
    if sb.get("camera") and sb["camera"] not in ST.CAMERAS:
        warns.append(f"camera '{sb['camera']}' không có trong danh sách ({', '.join(ST.CAMERAS)}).")
    places = sb.get("places") or {}
    for i, sc in enumerate(sb.get("scenes") or []):
        tag = f"cảnh {i + 1} ({sc.get('id', sc.get('type'))})"
        if sc.get("type") not in KNOWN:
            errs.append(f"{tag}: type '{sc.get('type')}' không hợp lệ. Dùng: {', '.join(sorted(KNOWN))}")
        says = sc.get("say") or []
        if not says:
            errs.append(f"{tag}: thiếu 'say' (câu đọc). Mỗi cảnh cần ít nhất 1 câu.")
        for s in says if isinstance(says, list) else [says]:
            if len(s.split()) > 32:
                warns.append(f"{tag}: câu dài {len(s.split())} từ, nên tách đôi: '{s[:50]}…'")
        refs = list(sc.get("pois") or []) + list(sc.get("callouts") or [])
        refs += [x.get("to") for x in sc.get("lines") or [] if isinstance(x.get("to"), str)]
        for r in refs:
            if r and r != "site" and r not in places and not G.parse_coords(r):
                errs.append(f"{tag}: tham chiếu địa điểm '{r}' không có trong 'places'.")
        media_srcs = [sc.get("photo"), sc.get("hero_image")]
        if isinstance(sc.get("media"), dict):
            media_srcs.append(sc["media"].get("src"))
        for lst_k in ("photos", "items"):
            for p in sc.get(lst_k) or []:
                if isinstance(p, dict) and p.get("src"):
                    media_srcs.append(p["src"])
        for ph in media_srcs:
            if ph and not os.path.isfile(os.path.join(proj, ph)):
                warns.append(f"{tag}: không thấy file tư liệu '{ph}' (sẽ bỏ qua).")
    for e in errs:
        print("  [LỖI] " + e)
    for w in warns:
        print("  [CẢNH BÁO] " + w)
    if errs:
        sys.exit(1)
    print(f"storyboard hợp lệ: {len(sb.get('scenes', []))} cảnh (style={sb.get('style', 'satellite-sales')}, camera={sb.get('camera', 'cinematic-zoom')}).")
    return sb


def cmd_geo(proj):
    sb = load_sb(proj)
    print("Tìm địa điểm, ranh giới, đường đi…")
    geo = G.resolve_geo(sb, proj)
    print("Tải ảnh vệ tinh theo tầng zoom…")
    views = B.all_views(sb, geo)
    geo["layers"] = G.build_layers(proj, views, geo["site"])
    callouts = {c for sc in sb.get("scenes", []) for c in sc.get("callouts") or []}
    for key in callouts:
        p = (sb.get("places") or {}).get(key, {})
        if key in geo["places"] and not (p.get("photo") and os.path.isfile(os.path.join(proj, p["photo"]))):
            t = G.make_thumb(proj, key, geo["places"][key])
            if t:
                geo["thumbs"][key] = t
    save_json(os.path.join(proj, "assets", "geo", "geo.json"), geo)
    lines = ["# GEO.md — kết quả tìm bản đồ", "", f"Lô đất: {geo['site'][0]:.6f}, {geo['site'][1]:.6f}", "",
             "| Địa điểm | Tọa độ | Cách lô |", "|---|---|---|"]
    for k, ll in geo["places"].items():
        name = (sb.get("places") or {}).get(k, {}).get("name", k)
        lines.append(f"| {name} | {ll[0]:.5f}, {ll[1]:.5f} | {G.dist_m(ll, geo['site']) / 1000:.1f} km |")
    lines += ["", "## Cảnh báo", ""] + [f"- {w}" for w in geo["warnings"] or ["(không có)"]]
    lines += ["", f"{G.ESRI_CREDIT}. Dữ liệu địa danh © OpenStreetMap contributors. Chỉ đường: OSRM.", ""]
    open(os.path.join(proj, "GEO.md"), "w", encoding="utf-8").write("\n".join(lines))
    print(f"Xong: {len(geo['places'])} địa điểm, {len(geo['shapes'])} hình, {len(geo['layers'])} tầng ảnh. Xem GEO.md")
    return geo


def voice_choice():
    for d in (REPO, os.path.dirname(REPO)):
        p = os.path.join(d, "voice_choice.txt")
        if os.path.isfile(p):
            v = open(p, encoding="utf-8").read().strip()
            if v:
                return v.splitlines()[0].strip()
    return ""


def cmd_script(proj):
    sb = load_sb(proj)
    sc = B.export_script(sb, voice_choice())
    save_json(os.path.join(proj, "script.json"), sc)
    print(f"Đã xuất script.json: {len(sc['sentences'])} câu, giọng: {sc['voice'] or '(mặc định)'}")
    return sc


def cmd_build(proj):
    sb = load_sb(proj)
    gp = os.path.join(proj, "assets", "geo", "geo.json")
    if os.path.isfile(gp):
        geo = json.load(open(gp, encoding="utf-8"))
    else:
        print("  [CẢNH BÁO] Chưa chạy 'geo' → dựng không có ảnh vệ tinh/ranh giới.")
        site = G.parse_coords(sb.get("site")) or [10.8, 106.7]
        geo = {"site": site, "places": {}, "shapes": {}, "layers": [], "thumbs": {}}
    info = P.build_page(proj, sb, geo, REPO)
    print(f"Đã dựng index.html: {info['scenes']} cảnh, {info['total']:.1f}s, {info['layers']} tầng ảnh, style={info.get('style')}"
          + ("" if info["real_timing"] else " (thời lượng ƯỚC LƯỢNG, chưa có giọng đọc)"))


def acts_spec(sb):
    """Mốc 4 hồi nhạc theo câu: mở (hook) - thân (giới thiệu) - cao trào (kết nối/tiện ích) - kết (lợi ích/CTA)."""
    idx, n = {}, 0
    for sc in sb.get("scenes", []):
        idx.setdefault(sc.get("id") or sc.get("type"), n + 1)
        idx.setdefault(sc.get("type"), n + 1)
        n += len(sc.get("say") or [])
    pick = lambda keys: next((idx[k] for k in keys if k in idx), None)
    marks = [("build", pick(["quy-dat", "spec-card", "lot-card", "ha-tang", "media-tour", "lo-dat", "site", "dia-chi", "area"])),
             ("climax", pick(["ket-noi", "kcn", "connect", "tien-ich", "nearby", "di-chuyen", "travel"])),
             ("resolve", pick(["loi-ich", "benefits", "lien-he", "cta"]))]
    out, last = ["hook:0"], 1
    for role, s in marks:
        if s and s > last:
            out.append(f"{role}:s{s}")
            last = s
    return ",".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["init", "plan", "styles", "check", "geo", "script", "build", "acts"])
    ap.add_argument("project", nargs="?")
    ap.add_argument("--input")
    ap.add_argument("--style", default="")
    ap.add_argument("--hook", default="")
    ap.add_argument("--camera", default="")
    ap.add_argument("--flow", default="")
    a = ap.parse_args()
    if a.cmd == "styles":
        cmd_styles()
        return
    if not a.project:
        sys.exit("[LỖI] Cần chỉ định đường dẫn thư mục dự án.")
    proj = os.path.abspath(a.project)
    if a.cmd == "init":
        cmd_init(proj, a.input, style=a.style, hook=a.hook, camera=a.camera, flow=a.flow)
    elif a.cmd == "plan":
        cmd_plan(proj, a.input, style=a.style, hook=a.hook, camera=a.camera, flow=a.flow)
    elif a.cmd == "check":
        cmd_check(proj)
    elif a.cmd == "geo":
        cmd_geo(proj)
    elif a.cmd == "script":
        cmd_script(proj)
    elif a.cmd == "build":
        cmd_build(proj)
    elif a.cmd == "acts":
        print(acts_spec(load_sb(proj)))


if __name__ == "__main__":
    main()
