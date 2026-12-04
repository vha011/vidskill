#!/usr/bin/env python3
"""Finpath Editorial 9:16 — asset slot resolver, Esri dark-satellite tile fetcher,
Wikimedia stock photo fetcher, video B-roll frame reader, and ASSETS.md slot map.

Every visual slot in a storyboard has a deterministic `slot_id` (e.g. `s02_bg`,
`s05_news_photo`, `s06_portrait`) so users can drop/swap a single file and re-render
ONLY the affected scene in seconds.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

# Pre-calibrated Esri World Imagery bounding boxes (lat, lon, zoom) for instant crisp satellite backdrops
MAP_PRESETS: dict[str, tuple[float, float, int]] = {
    "vietnam": (16.2, 106.6, 5),
    "hcmc": (10.776, 106.700, 12),
    "hanoi": (21.028, 105.854, 12),
    "danang": (16.054, 108.202, 12),
    "korea": (36.4, 127.8, 6),
    "seoul": (37.566, 126.978, 11),
    "east_asia": (25.5, 116.5, 4),
    "southeast_asia": (11.5, 108.5, 4),
    "london": (51.512, -0.115, 12),
    "europe": (48.8, 10.5, 4),
    "usa": (38.5, -96.5, 4),
    "los_angeles": (34.052, -118.243, 10),
    "india_asia": (21.5, 91.0, 4),
    "world_eurasia": (28.0, 58.0, 3),
    "singapore": (1.352, 103.819, 11),
}


def sha256_file(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return "missing"
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _latlon_to_tile(lat: float, lon: float, z: int) -> tuple[float, float]:
    lat_rad = math.radians(max(-85.0, min(85.0, lat)))
    n = 2.0 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def fetch_esri_satellite(region_or_coords: Any, out_path: Path, timeout: int = 12) -> bool:
    """Fetches a real Esri World Imagery stitched 9:16 satellite image and saves to out_path."""
    if out_path.exists() and out_path.stat().st_size > 8000:
        return True
    if isinstance(region_or_coords, dict):
        lat = float(region_or_coords.get("lat", 16.2))
        lon = float(region_or_coords.get("lon", 106.6))
        z = int(region_or_coords.get("zoom", 6))
    else:
        key = str(region_or_coords or "vietnam").lower().strip()
        lat, lon, z = MAP_PRESETS.get(key, MAP_PRESETS["vietnam"])

    fx, fy = _latlon_to_tile(lat, lon, z)
    cx, cy = int(fx), int(fy)
    cols, rows = 3, 5  # 768x1280 portrait tile canvas -> scales cleanly to 1080x1920
    canvas = Image.new("RGB", (cols * 256, rows * 256), (14, 22, 28))
    n_tiles = 1 << z
    ok_count = 0
    headers = {"User-Agent": "Mozilla/5.0 FinpathEditorialEngine/1.0"}

    for r in range(rows):
        ty = cy - rows // 2 + r
        if ty < 0 or ty >= n_tiles:
            continue
        for c in range(cols):
            tx = (cx - cols // 2 + c) % n_tiles
            url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{ty}/{tx}"
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = resp.read()
                from io import BytesIO
                tile = Image.open(BytesIO(data)).convert("RGB")
                canvas.paste(tile, (c * 256, r * 256))
                ok_count += 1
            except Exception:
                pass

    if ok_count < 6:
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return True


def fetch_wikimedia_image(query: str, out_path: Path, timeout: int = 12) -> bool:
    """Fetches a real CC/public-domain Wikimedia Commons photo for v1 automatic fill."""
    if out_path.exists() and out_path.stat().st_size > 6000:
        return True
    q = str(query or "").strip()
    if not q:
        return False
    try:
        params = urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {q}",
            "gsrnamespace": "6",
            "gsrlimit": "6",
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": "1200",
            "format": "json",
        })
        url = f"https://commons.wikimedia.org/w/api.php?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "FinpathEditorialBot/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        pages = list((data.get("query") or {}).get("pages", {}).values())
        for page in pages:
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = info.get("mime", "")
            if not (mime.startswith("image/jpeg") or mime.startswith("image/png") or mime.startswith("image/webp")):
                continue
            img_url = info.get("thumburl") or info.get("url")
            if not img_url:
                continue
            req2 = urllib.request.Request(img_url, headers={"User-Agent": "FinpathEditorialBot/1.0"})
            with urllib.request.urlopen(req2, timeout=timeout) as resp2:
                raw = resp2.read()
            if len(raw) < 6000:
                continue
            from io import BytesIO
            im = Image.open(BytesIO(raw)).convert("RGB")
            if im.width < 320 or im.height < 240:
                continue
            out_path.parent.mkdir(parents=True, exist_ok=True)
            im.save(out_path, quality=92)
            return True
    except Exception:
        return False
    return False


# ---------------------------------------------------------------------------
# Slot discovery & resolution across all 14 scene types
# ---------------------------------------------------------------------------
def collect_scene_slots(scene: dict[str, Any], scene_idx: int) -> list[dict[str, Any]]:
    """Extracts every replaceable asset slot referenced by a scene."""
    sid = scene.get("id") or f"s{scene_idx + 1:02d}"
    slots: list[dict[str, Any]] = []

    def add_slot(field: str, slot_suffix: str, kind: str, default_rel: str, query: str = "", region: Any = None):
        val = scene.get(field)
        rel = val if (isinstance(val, str) and val.strip()) else default_rel
        slots.append({
            "slot_id": f"{sid}_{slot_suffix}",
            "scene_id": sid,
            "scene_idx": scene_idx,
            "field": field,
            "kind": kind,
            "rel_path": rel,
            "query": query or scene.get(f"{field}_query", ""),
            "region": region,
        })

    stage = scene.get("stage", "dark")
    stype = scene.get("type", "kinetic_equation")

    if stage == "satellite" or stype in ("satellite_zoom_hook", "geo_route_map"):
        region = scene.get("map_region") or scene.get("region") or "vietnam"
        add_slot("map_image", "map", "satellite", f"assets/maps/{sid}_map.jpg", region=region)

    if stage == "broll" or scene.get("bg_media") or scene.get("bg_query") or stype == "title_card_slam":
        add_slot("bg_media", "bg", "photo_or_video", f"assets/media/{sid}_bg.jpg", query=scene.get("bg_query", ""))

    if scene.get("hero_image") or scene.get("hero_query") or stype in ("sticker_collage", "news_receipt"):
        if scene.get("hero_image") or scene.get("hero_query") or stype == "news_receipt":
            add_slot("hero_image", "hero", "photo_or_cutout", f"assets/media/{sid}_hero.png", query=scene.get("hero_query", ""))

    if stype == "split_compare":
        add_slot("left_image", "left", "photo", f"assets/media/{sid}_left.jpg", query=scene.get("left_query", ""))
        add_slot("right_image", "right", "photo", f"assets/media/{sid}_right.jpg", query=scene.get("right_query", ""))

    # Polaroid pop-ups on geo maps
    for pi, pol in enumerate(scene.get("polaroids") or []):
        if isinstance(pol, dict):
            rel = pol.get("image") or f"assets/media/{sid}_pol{pi + 1}.jpg"
            slots.append({
                "slot_id": f"{sid}_pol{pi + 1}",
                "scene_id": sid,
                "scene_idx": scene_idx,
                "field": f"polaroids[{pi}].image",
                "kind": "photo",
                "rel_path": rel,
                "query": pol.get("query", ""),
                "region": None,
            })

    # Shutter grid photo wall
    if stype == "shutter_grid":
        imgs = scene.get("tile_images") or []
        queries = scene.get("tile_queries") or []
        count = max(len(imgs), len(queries), min(6, int(scene.get("unique_tile_slots", 4))))
        for ti in range(count):
            rel = imgs[ti] if ti < len(imgs) and imgs[ti] else f"assets/media/{sid}_tile{ti + 1}.jpg"
            q = queries[ti] if ti < len(queries) else scene.get("tile_query", "")
            slots.append({
                "slot_id": f"{sid}_tile{ti + 1}",
                "scene_id": sid,
                "scene_idx": scene_idx,
                "field": f"tile_images[{ti}]",
                "kind": "photo",
                "rel_path": rel,
                "query": q,
                "region": None,
            })

    return slots


def collect_all_slots(sb: dict[str, Any]) -> list[dict[str, Any]]:
    all_slots: list[dict[str, Any]] = []
    for idx, sc in enumerate(sb.get("scenes", [])):
        all_slots.extend(collect_scene_slots(sc, idx))
    # Optional global logo & audio slots
    if sb.get("brand_logo"):
        all_slots.append({
            "slot_id": "global_logo",
            "scene_id": "GLOBAL",
            "scene_idx": -1,
            "field": "brand_logo",
            "kind": "logo_png",
            "rel_path": sb["brand_logo"],
            "query": "",
            "region": None,
        })
    return all_slots


def resolve_asset_path(project_dir: Path, rel_path: str | None) -> Path | None:
    if not rel_path:
        return None
    p = Path(rel_path)
    cand = p if p.is_absolute() else (project_dir / p)
    if cand.exists():
        return cand
    # Match any supported image/video extension sharing the same stem
    parent = cand.parent
    if parent.exists():
        stem = cand.stem
        for ext in (".mp4", ".mov", ".webm", ".png", ".jpg", ".jpeg", ".webp"):
            alt = parent / f"{stem}{ext}"
            if alt.exists():
                return alt
    return None


def scene_asset_rel(scene: dict[str, Any], field: str, default_rel: str) -> str:
    val = scene.get(field)
    if isinstance(val, str) and val.strip():
        return val.strip()
    return default_rel


def fetch_missing_assets(project_dir: Path, sb: dict[str, Any], allow_network: bool = True) -> dict[str, str]:
    """Auto-fetches Esri satellite tiles & Wikimedia photos for any slot with a region/query
    that doesn't yet exist on disk. Safe offline fallback if network is disabled or fails."""
    results: dict[str, str] = {}
    if not allow_network:
        return results
    for slot in collect_all_slots(sb):
        target = project_dir / slot["rel_path"]
        if target.exists() and target.stat().st_size > 2000:
            results[slot["slot_id"]] = "cached"
            continue
        if slot["kind"] == "satellite" and slot.get("region"):
            ok = fetch_esri_satellite(slot["region"], target)
            results[slot["slot_id"]] = "fetched_esri" if ok else "procedural_fallback"
        elif slot.get("query"):
            ok = fetch_wikimedia_image(slot["query"], target)
            results[slot["slot_id"]] = "fetched_wikimedia" if ok else "procedural_fallback"
        else:
            results[slot["slot_id"]] = "procedural_fallback"
    return results


# ---------------------------------------------------------------------------
# Video B-roll frame sampler (allows swapping any photo slot with an MP4/MOV!)
# ---------------------------------------------------------------------------
class MediaPool:
    """Caches loaded PIL images and extracts exact frames from MP4/MOV video clips."""

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self._img_cache: dict[str, Image.Image | None] = {}
        self._video_frames: dict[str, list[Image.Image]] = {}

    def get_frame(self, rel_path: str | None, t_sec: float = 0.0, fps: int = 30, max_dur: float = 12.0) -> Image.Image | None:
        p = resolve_asset_path(self.project_dir, rel_path)
        if p is None:
            return None
        ext = p.suffix.lower()
        key = str(p.resolve())
        if ext in VIDEO_EXTS:
            frames = self._load_video_frames(p, fps=fps, max_dur=max_dur)
            if not frames:
                return None
            idx = int(round(t_sec * fps)) % len(frames)
            return frames[idx]
        if key not in self._img_cache:
            try:
                im = Image.open(p)
                im.load()
                self._img_cache[key] = im.convert("RGBA") if "A" in im.getbands() else im.convert("RGB")
            except Exception:
                self._img_cache[key] = None
        return self._img_cache[key]

    def _load_video_frames(self, path: Path, fps: int = 30, max_dur: float = 12.0) -> list[Image.Image]:
        key = f"{path.resolve()}@{fps}"
        if key in self._video_frames:
            return self._video_frames[key]
        # Extract downscaled RGB frames (540x960 cover -> fast RAM & crisp cover upscale)
        tw, th = 540, 960
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", str(path),
            "-t", f"{max_dur:.2f}",
            "-vf", f"fps={fps},scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        frames: list[Image.Image] = []
        try:
            proc = subprocess.run(cmd, capture_output=True, check=True)
            raw = proc.stdout
            stride = tw * th * 3
            n = len(raw) // stride
            for i in range(n):
                chunk = raw[i * stride:(i + 1) * stride]
                frames.append(Image.frombytes("RGB", (tw, th), chunk))
        except Exception:
            frames = []
        self._video_frames[key] = frames
        return frames


# ---------------------------------------------------------------------------
# Replace single asset slot & write ASSETS.md guide
# ---------------------------------------------------------------------------
def set_nested_field(scene: dict[str, Any], field: str, value: str) -> None:
    if "[" in field and "]." in field:
        # e.g., polaroids[0].image
        arr_name, rest = field.split("[", 1)
        idx_s, sub_key = rest.split("].", 1)
        idx = int(idx_s)
        arr = scene.setdefault(arr_name, [])
        while len(arr) <= idx:
            arr.append({})
        arr[idx][sub_key] = value
    elif "[" in field and field.endswith("]"):
        # e.g., tile_images[2]
        arr_name, rest = field.split("[", 1)
        idx = int(rest[:-1])
        arr = scene.setdefault(arr_name, [])
        while len(arr) <= idx:
            arr.append("")
        arr[idx] = value
    else:
        scene[field] = value


def replace_slot_file(project_dir: Path, storyboard_path: Path, slot_id: str, new_file: Path) -> dict[str, Any]:
    """Copies `new_file` into the project's asset slot path and updates storyboard.json if needed.
    Returns metadata about the updated scene so the engine only re-renders THAT scene."""
    if not new_file.exists():
        raise FileNotFoundError(f"Asset file not found: {new_file}")
    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    slots = collect_all_slots(sb)
    match = next((s for s in slots if s["slot_id"] == slot_id), None)
    if not match:
        valid = ", ".join(s["slot_id"] for s in slots)
        raise ValueError(f"Unknown slot_id '{slot_id}'. Available slots: {valid}")

    ext = new_file.suffix.lower() or ".jpg"
    old_rel = Path(match["rel_path"])
    # Keep same directory + stem, update extension if user replaced JPG with MP4 or PNG
    new_rel = old_rel.with_suffix(ext).as_posix()
    dest = project_dir / new_rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if new_file.resolve() != dest.resolve():
        shutil.copy2(new_file, dest)

    if match["scene_idx"] >= 0:
        set_nested_field(sb["scenes"][match["scene_idx"]], match["field"], new_rel)
    else:
        sb[match["field"]] = new_rel

    storyboard_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "slot_id": slot_id,
        "scene_id": match["scene_id"],
        "rel_path": new_rel,
        "sha256": sha256_file(dest)[:12],
    }


def write_assets_guide(
    project_dir: Path,
    sb: dict[str, Any],
    scene_timings: list[tuple[str, float, float]],
    out_path: Path,
) -> None:
    """Writes ASSETS.md listing every replaceable asset slot with exact timestamps & 1-line patch commands."""
    time_map = {sid: (t0, t1) for sid, t0, t1 in scene_timings}
    slots = collect_all_slots(sb)
    lines = [
        f"# Bảng Asset & Thay Thế Nhanh — {sb.get('title', project_dir.name)}",
        "",
        "> **Thay đổi 1 ảnh/clip và render lại chỉ đúng cảnh đó (nhanh gấp 5–20×):**",
        "> - **Cách 1 (chép đè file):** Chép đè file mới đúng đường dẫn trong cột `Đường dẫn`, sau đó chạy `rerender_fast.bat` (Windows) hoặc `bash rerender_fast.sh` (macOS/Linux).",
        "> - **Cách 2 (1 lệnh CLI):** Dùng lệnh `replace` theo đúng `Slot ID` ở bảng dưới — hỗ trợ cả ảnh `.jpg/.png/.webp` lẫn video B-roll `.mp4/.mov`!",
        "",
        "```bash",
        f"python skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py {project_dir.as_posix()} replace --slot <SLOT_ID> --file <DUONG_DAN_FILE_MOI>",
        "```",
        "",
        "| Slot ID | Cảnh | Thời điểm | Loại | Trạng thái | Đường dẫn file | Gợi ý nội dung / Query |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in slots:
        sid = s["scene_id"]
        t0, t1 = time_map.get(sid, (0.0, 0.0))
        ts_str = f"{t0:.1f}s–{t1:.1f}s" if sid != "GLOBAL" else "Toàn video"
        p = project_dir / s["rel_path"]
        if p.exists() and p.stat().st_size > 1000:
            sz_kb = p.stat().st_size // 1024
            status = f"Đã có ({sz_kb} KB)"
        else:
            status = "Đồ hoạ tự vẽ (thay ảnh/clip thật nếu muốn)"
        hint = s.get("query") or (f"Map: {s['region']}" if s.get("region") else "Ảnh/clip tuỳ chọn")
        lines.append(
            f"| `{s['slot_id']}` | `{sid}` | {ts_str} | `{s['kind']}` | {status} | `{s['rel_path']}` | {hint} |"
        )

    lines += [
        "",
        "## Thay chữ / số liệu của riêng 1 cảnh (không render lại các cảnh khác)",
        "",
        "```bash",
        f'python skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py {project_dir.as_posix()} replace --scene s04 --set headline="TIÊU ĐỀ MỚI" --set big_number="475 TỶ ĐÔ"',
        "```",
        "",
        "## Thay giọng đọc hoặc nhạc nền",
        "",
        "```bash",
        f"python skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py {project_dir.as_posix()} patch --voice assets/vo_new.wav --music assets/music_new.mp3",
        "```",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
