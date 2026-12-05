#!/usr/bin/env python3
"""Đóng gói thành phẩm MỖI VIDEO VÀO 1 THƯ MỤC RIÊNG trong <ROOT>/output/<slug>/ (áp dụng mọi preset).

Cấu trúc thư mục xuất ra:
  <ROOT>/output/<slug>/
  ├── <slug>.mp4           (Video thành phẩm — tự di chuyển vào nếu đang nằm ngoài output/)
  ├── <slug>-qa.jpg        (Ảnh lưới 2x2 kiểm tra)
  ├── ASSETS.md            (Bảng liệt kê từng file ảnh/clip + giây xuất hiện để thay nhanh)
  ├── assets/img/          (Kho ảnh của riêng video này — thay đè file cùng tên để đổi hình)
  ├── assets/video/        (Kho clip B-roll nếu có)
  └── rerender.bat         (Click đúp sau khi thay ảnh/clip để tự đồng bộ & render lại MP4)

Cách dùng:
  python skills-v2/_shared/scripts/package_output.py <thư-mục-dự-án> [--slug <ten-video>]
"""
import argparse
import glob
import json
import os
import shutil
import sys


def _image_paths(value):
    """Yield file-path strings from an images value of any shape.

    Storyboards disagree about the shape of ``images``: a list of paths,
    a dict of slot -> path, or (dossier) a dict of slot -> descriptor such
    as {"query": ..., "caption": ...} which carries no file at all. Only
    real paths are yielded; descriptors without a path key are skipped.
    """
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            if isinstance(v, str):
                yield v
            elif isinstance(v, dict):
                for key in ("src", "path", "file", "url"):
                    if isinstance(v.get(key), str):
                        yield v[key]
                        break
    elif isinstance(value, list):
        for x in value:
            yield from _image_paths(x)


def collect_asset_usage(proj):
    """Đọc storyboard.json / timing.json (nếu có) để ghi rõ mỗi file ảnh dùng ở beat/giây nào."""
    usage = {}
    sb_path = os.path.join(proj, "storyboard.json")
    tm_path = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(tm_path, encoding="utf-8")) if os.path.exists(tm_path) else None
    if not os.path.exists(sb_path):
        return usage
    try:
        sb = json.load(open(sb_path, encoding="utf-8"))
    except Exception:
        return usage

    items = sb.get("beats") or sb.get("pages") or []
    for k, b in enumerate(items, 1):
        t_str = f"Cảnh {k:02d}"
        if timing and "from" in b and 1 <= b["from"] <= len(timing.get("sentences", [])):
            sec = timing["sentences"][b["from"] - 1]["start"]
            t_str = f"Cảnh {k:02d} (~{int(sec//60):02d}:{int(sec%60):02d})"
        desc = (b.get("slots", {}).get("headline") or b.get("headline") or b.get("card") or b.get("layout") or "")
        desc = str(desc).replace("<em>", "").replace("</em>", "").replace("<span class=\"hl\">", "").replace("</span>", "")
        imgs = []
        imgs += list(_image_paths(b.get("images")))
        if isinstance(b.get("backdrop"), dict):
            imgs += list(_image_paths(b["backdrop"].get("images", [])))
        if isinstance(b.get("image"), str):
            imgs.append(b["image"])
        if isinstance(b.get("video"), str):
            imgs.append(b["video"])
        for nd in b.get("nodes", []) or []:
            if isinstance(nd, dict) and isinstance(nd.get("image"), str):
                imgs.append(nd["image"])
        for im in imgs:
            if not isinstance(im, str):
                continue
            base = os.path.basename(im)
            usage.setdefault(base, []).append(f"{t_str} ({desc[:40]})")
    return usage


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="Đường dẫn thư mục dự án trong herk-edit-kit/video-projects/<slug>")
    ap.add_argument("--slug", help="Tên thư mục/video xuất ra (mặc định lấy tên thư mục dự án)")
    ap.add_argument("--out-root", help="Thư mục output gốc (mặc định <ROOT>/output)")
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    if not os.path.isdir(proj):
        sys.exit(f"Không thấy thư mục dự án: {proj}")
    slug = a.slug or os.path.basename(proj)
    # Tìm herk-edit-kit và ROOT
    kit_dir = os.path.abspath(os.path.join(proj, "..", ".."))
    root_dir = os.path.abspath(os.path.join(kit_dir, ".."))
    out_root = os.path.abspath(a.out_root) if a.out_root else os.path.join(root_dir, "output")
    bundle = os.path.join(out_root, slug)
    os.makedirs(bundle, exist_ok=True)

    def copy_into(src, dst):
        # Project already inside the bundle dir (new layout): never copy a file onto itself
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copy2(src, dst)

    # 1. Di chuyển MP4 / QA jpg nếu đang nằm rời ở output/ vào đúng thư mục riêng của video
    for ext in [".mp4", "-qa.jpg"]:
        loose = os.path.join(out_root, f"{slug}{ext}")
        target = os.path.join(bundle, f"{slug}{ext}")
        if os.path.exists(loose) and os.path.abspath(loose) != os.path.abspath(target):
            shutil.move(loose, target)

    # 2. Đồng bộ thư mục assets/img, assets/video và assets/broll sang bundle để người dùng dễ thay ảnh/clip
    copied_files = []
    for sub in ["img", "video", "broll"]:
        src_sub = os.path.join(proj, "assets", sub)
        if os.path.isdir(src_sub):
            dst_sub = os.path.join(bundle, "assets", sub)
            os.makedirs(dst_sub, exist_ok=True)
            for fn in sorted(os.listdir(src_sub)):
                sp = os.path.join(src_sub, fn)
                dp = os.path.join(dst_sub, fn)
                if os.path.isfile(sp):
                    copy_into(sp, dp)
                    if sub != "broll" or fn.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                        copied_files.append((sub, fn))

    # 2b. Copy toàn bộ file dự án liên quan (kịch bản, timing, broll_plan, mã nguồn, âm thanh gốc) vào thư mục riêng của video
    proj_copy_files = [
        "storyboard.json", "script.json", "index.html", "meta.json",
        "hyperframes.json", "broll_snippets.html", "assets.json",
        "ASSET-GUIDE.md", "lookcheck-sheet.jpg",
    ]
    for fn in proj_copy_files:
        sp = os.path.join(proj, fn)
        if os.path.isfile(sp):
            copy_into(sp, os.path.join(bundle, fn))
    audio_copy_files = ["timing.json", "broll_plan.json", "music_credits.txt", "vo.wav", "mix.wav"]
    dst_assets = os.path.join(bundle, "assets")
    os.makedirs(dst_assets, exist_ok=True)
    for fn in audio_copy_files:
        sp = os.path.join(proj, "assets", fn)
        if os.path.isfile(sp):
            copy_into(sp, os.path.join(dst_assets, fn))

    # 3. Ghi ASSETS.md hướng dẫn thay ảnh/clip trực tiếp không cần phần mềm dựng phim
    usage = collect_asset_usage(proj)
    asset_guides = {}
    aj_path = os.path.join(proj, "assets.json")
    if os.path.isfile(aj_path):
        try:
            for it in json.load(open(aj_path, encoding="utf-8")):
                aid = it.get("id", "")
                if aid:
                    asset_guides[f"{aid}.jpg"] = it
                    asset_guides[f"{aid}.png"] = it
                    asset_guides[f"{aid}.svg"] = it
        except Exception:
            pass
    # Bổ sung thông tin slot B-roll từ broll_plan.json nếu có
    bp_path = os.path.join(proj, "assets", "broll_plan.json")
    if os.path.isfile(bp_path):
        try:
            bp = json.load(open(bp_path, encoding="utf-8"))
            for sl in bp.get("slots", []):
                bfn = os.path.basename(sl.get("file", f"{sl['n']:02d}.mp4"))
                narr = str(sl.get("narration", ""))[:48]
                usage.setdefault(bfn, []).append(f"B-roll #{sl['n']:02d} ({sl['start']}s, dài {sl['duration']}s — {narr})")
        except Exception:
            pass
    lines = [
        f"# Quản lý tài nguyên video: `{slug}`",
        "",
        "## Cách thay ảnh / video nhanh (không cần mở CapCut/Premiere)",
        "1. Mở thư mục `assets\\img\\` (ảnh) hoặc `assets\\broll\\` / `assets\\video\\` (clip video) ngay bên cạnh file này.",
        "2. **Chép đè file ảnh/video mới vào đúng tên file muốn thay** (có thể dùng video/ảnh bất kỳ kích thước hay độ dài nào).",
        "3. Click đúp vào **`rerender.bat`** — hệ thống tự động:",
        "   - **Cắt/lặp video** khớp đúng độ dài slot,",
        "   - **Scale & crop giữa đúng tỉ lệ khung hình** (16:9 hoặc 9:16, **không làm méo hình**),",
        "   - **Đồng bộ & render lại** file `" + f"{slug}.mp4" + "` hoàn chỉnh.",
        "",
        "## Danh sách file ảnh & clip đang dùng trong video",
        "| File trong `assets/` | Xuất hiện ở | Ưu tiên | Hướng dẫn lấy tài liệu thay thế (v2) |",
        "|---|---|---|---|",
    ]
    for sub, fn in copied_files:
        used_at = "; ".join(usage.get(fn, ["(xem trong index.html / storyboard.json)"]))
        meta = asset_guides.get(fn, {})
        prio = "CAO" if meta.get("priority") == "high" else "Thường"
        guide = meta.get("guide") or meta.get("why") or meta.get("query") or "Chép đè file chất lượng cao cùng tên để thay"
        lines.append(f"| `assets/{sub}/{fn}` | {used_at} | {prio} | {guide} |")
    if not copied_files:
        lines.append("| *(chưa có file ảnh/clip)* | — | — | — |")
    open(os.path.join(bundle, "ASSETS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # 4. Tạo script rerender.bat 1-click thông minh (gọi sync_assets.py tự cắt/crop không méo trước khi render)
    try:
        proj_rel = os.path.relpath(proj, kit_dir).replace("\\", "/")
    except ValueError:
        # Project and kit on different drives (current layout): no relative path exists
        proj_rel = proj.replace("\\", "/")
    sync_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "sync_assets.py"))
    py_venv = os.path.join(root_dir, "VieNeu-TTS", ".venv", "Scripts", "python.exe")
    bat = f"""@echo off
chcp 65001 >nul
echo ==============================================================
echo  CHUAN HOA ANH/VIDEO (AUTO CROP & TRIM) & RENDER LAI: {slug}
echo ==============================================================
set "PY={py_venv}"
if not exist "%PY%" set "PY=python"
"%PY%" "{sync_script}" "%~dp0" "{proj}"
if errorlevel 1 (
  echo [LOI] Dong bo tai nguyen that bai!
  pause
  exit /b 1
)
pushd "{kit_dir}"
call npx.cmd hyperframes render {proj_rel} --output "{bundle}\\{slug}.mp4"
popd
echo.
echo [HOAN TAT] Video moi da luu tai: {bundle}\\{slug}.mp4
pause
"""
    open(os.path.join(bundle, "rerender.bat"), "w", encoding="utf-8").write(bat)
    print(f"-> Da dong goi thu muc rieng: {bundle}")
    print(f"   - {len(copied_files)} file asset (img/video/broll) trong {os.path.join(bundle, 'assets')}")
    print(f"   - ASSETS.md + rerender.bat (tu dong crop & cat do dai) san sang")


if __name__ == "__main__":
    main()
