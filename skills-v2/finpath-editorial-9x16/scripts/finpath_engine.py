#!/usr/bin/env python3
"""Finpath Editorial 9:16 — Modular High-Craft Vertical Video Engine.

Features:
  - 1080x1920 @ 30fps broadcast-grade rendering (Pillow + NumPy + FFmpeg)
  - Per-scene content-hashed MP4 segment cache (.cache/segments/)
  - Instant partial re-render: replace any photo, video B-roll, map, or text in 1 scene
    and re-render ONLY that scene, splicing the final MP4 with `-c:v copy` in seconds!
  - Parallel multi-worker scene rendering
  - Auto-generates ASSETS.md + rerender_fast.bat/.sh + qa/contact_sheet.jpg

Usage:
  python finpath_engine.py <project_dir_or_storyboard> check
  python finpath_engine.py <project_dir_or_storyboard> stills
  python finpath_engine.py <project_dir_or_storyboard> render [--out out.mp4] [--fetch]
  python finpath_engine.py <project_dir_or_storyboard> replace --slot s04_hero --file new.png
  python finpath_engine.py <project_dir_or_storyboard> replace --scene s04 --set headline="MỚI"
  python finpath_engine.py <project_dir_or_storyboard> patch [--voice vo.wav] [--music bgm.mp3]
  python finpath_engine.py <project_dir_or_storyboard> slots
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from finpath_assets import (
    MediaPool,
    collect_all_slots,
    collect_scene_slots,
    fetch_missing_assets,
    replace_slot_file,
    resolve_asset_path,
    sha256_file,
    write_assets_guide,
)
from finpath_scenes import SCENE_TYPES, get_scene_events, render_scene_frame
from finpath_sound import build_master_audio
from finpath_style import FPS, H, W, PALETTES, STYLE_PRESETS, get_palette, load_font, plan_style

ENGINE_VERSION = "1.1.0"


def resolve_project_and_sb(target: Path) -> tuple[Path, Path]:
    target = target.resolve()
    if target.is_dir():
        sb = target / "storyboard.json"
        if not sb.exists():
            raise FileNotFoundError(f"storyboard.json not found in {target}")
        return target, sb
    if target.is_file():
        return target.parent, target
    raise FileNotFoundError(f"Target not found: {target}")


def estimate_scene_duration(scene: dict[str, Any]) -> float:
    """Computes snappy Finpath pacing: explicit duration > word-count estimate (2.85 w/s) > 3.6s."""
    if scene.get("duration") is not None:
        return max(1.2, float(scene["duration"]))
    vo = str(scene.get("voice_text") or scene.get("caption") or "").strip()
    if vo:
        words = len(vo.split())
        return round(max(2.2, min(9.0, words / 2.85 + 0.45)), 2)
    stype = scene.get("type", "")
    return 2.8 if stype in ("title_card_slam", "shutter_grid") else 3.8


def resolve_timeline(project_dir: Path, sb: dict[str, Any]) -> list[dict[str, Any]]:
    """Aligns scenes to assets/timing.json if present (from VieNeu-TTS), else estimates cleanly."""
    timing_path = project_dir / "assets" / "timing.json"
    sents = []
    if timing_path.exists():
        try:
            sents = json.loads(timing_path.read_text(encoding="utf-8")).get("sentences", [])
        except Exception:
            sents = []

    scenes = sb.get("scenes", [])
    resolved: list[dict[str, Any]] = []
    t_cursor = 0.0
    for idx, sc in enumerate(scenes):
        sid = sc.get("id") or f"s{idx + 1:02d}"
        sc_copy = dict(sc)
        sc_copy["id"] = sid
        if sents and "from_sentence" in sc and "to_sentence" in sc:
            i0 = max(0, int(sc["from_sentence"]) - 1)
            i1 = min(len(sents) - 1, int(sc["to_sentence"]) - 1)
            start = float(sents[i0]["start"]) if idx > 0 else 0.0
            end = float(sents[i1]["end"]) + float(sents[i1].get("pause_after", 0.45))
            dur = max(1.2, end - start)
            if not sc_copy.get("voice_text"):
                sc_copy["voice_text"] = " ".join(s.get("text", "") for s in sents[i0:i1 + 1]).strip()
        else:
            dur = estimate_scene_duration(sc_copy)
        # Frame-quantized duration ensures zero A/V drift across -c:v copy splices.
        n_frames = max(int(round(dur * FPS)), int(1.2 * FPS))
        exact_dur = n_frames / FPS
        next_trans = scenes[idx + 1].get("transition_in", "hard_cut") if idx + 1 < len(scenes) else "hard_cut"
        trans_out = next_trans if next_trans in ("whip_up", "whip_down", "whip_left", "zoom_blur") else "hard_cut"
        resolved.append({
            "idx": idx,
            "id": sid,
            "scene": sc_copy,
            "start": round(t_cursor, 4),
            "dur": exact_dur,
            "end": round(t_cursor + exact_dur, 4),
            "n_frames": n_frames,
            "trans_out": trans_out,
        })
        t_cursor += exact_dur
    return resolved


def compute_scene_hash(
    project_dir: Path,
    sb: dict[str, Any],
    item: dict[str, Any],
) -> str:
    """Content hash covering scene JSON + style globals + SHA-256 of every referenced asset file."""
    sc = item["scene"]
    slots = collect_scene_slots(sc, item["idx"])
    asset_fingerprints = {}
    for sl in slots:
        p = resolve_asset_path(project_dir, sl["rel_path"])
        asset_fingerprints[sl["slot_id"]] = sha256_file(p) if p else "procedural"

    logo_p = resolve_asset_path(project_dir, sb.get("brand_logo"))
    payload = {
        "v": ENGINE_VERSION,
        "style": sb.get("style", "finpath-classic"),
        "palette": sb.get("palette", "finpath-lime"),
        "style_seed": int(sb.get("style_seed", 1)),
        "caption_mode": sb.get("captions", "off"),
        "brand_text": sb.get("brand_text", ""),
        "brand_logo": sha256_file(logo_p) if logo_p else "",
        "n_frames": item["n_frames"],
        "trans_out": item["trans_out"],
        "scene": sc,
        "assets": asset_fingerprints,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _render_segment_worker(task: dict[str, Any]) -> dict[str, Any]:
    t0_wall = time.perf_counter()
    project_dir = Path(task["project_dir"])
    seg_path = Path(task["seg_path"])
    sc = task["scene"]
    n_frames = int(task["n_frames"])
    dur = float(task["dur"])
    pal = get_palette(task["palette"], task.get("style"))
    seed = int(task["seed"])
    caption_mode = str(task["caption_mode"])
    brand_text = task.get("brand_text") or None
    trans_out = str(task["trans_out"])

    media = MediaPool(project_dir)
    brand_logo = media.get_frame(task.get("brand_logo")) if task.get("brand_logo") else None

    seg_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_seg = seg_path.with_suffix(".tmp.mp4")

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-video_track_timescale", "30000",
        "-g", str(FPS), "-bf", "0",
        "-movflags", "+faststart",
        str(tmp_seg),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for fi in range(n_frames):
            t_local = fi / FPS
            frame = render_scene_frame(
                scene=sc,
                t=t_local,
                dur=dur,
                pal=pal,
                media=media,
                seed=seed,
                caption_mode=caption_mode,
                brand_logo=brand_logo,
                brand_text=brand_text,
                trans_out=trans_out,
            )
            if frame.size != (W, H) or frame.mode != "RGB":
                frame = frame.convert("RGB").resize((W, H), Image.Resampling.BILINEAR)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited {rc} rendering scene {task['id']}")
        tmp_seg.replace(seg_path)
    finally:
        if tmp_seg.exists():
            tmp_seg.unlink(missing_ok=True)

    return {
        "id": task["id"],
        "seg_path": str(seg_path),
        "frames": n_frames,
        "elapsed": round(time.perf_counter() - t0_wall, 2),
    }


def cmd_check(project_dir: Path, sb_path: Path) -> int:
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    timeline = resolve_timeline(project_dir, sb)
    errors: list[str] = []
    warnings: list[str] = []

    if not timeline:
        errors.append("Storyboard has 0 scenes.")
    total_dur = sum(it["dur"] for it in timeline)

    prev_stage = None
    same_stage_streak = 0
    for it in timeline:
        sc = it["scene"]
        sid = it["id"]
        stype = sc.get("type", "")
        if stype not in SCENE_TYPES:
            errors.append(f"[{sid}] Unknown scene type '{stype}'. Valid: {', '.join(SCENE_TYPES)}")
        if it["dur"] > 9.5:
            warnings.append(f"[{sid}] Duration {it['dur']:.1f}s > 9.5s — split into 2 punchier scenes for Finpath pacing.")
        stage = sc.get("stage", "dark")
        if stage == prev_stage:
            same_stage_streak += 1
            if same_stage_streak >= 3:
                warnings.append(f"[{sid}] 4+ consecutive scenes share stage '{stage}' — vary dark/kraft/satellite/wood/broll.")
        else:
            same_stage_streak = 0
            prev_stage = stage

        hl = str(sc.get("headline") or "")
        if len(hl) > 68:
            warnings.append(f"[{sid}] Headline ({len(hl)} chars) may wrap >3 lines; keep <= 55 chars.")

    slots = collect_all_slots(sb)
    existing = sum(1 for s in slots if (project_dir / s["rel_path"]).exists())

    print(f"Finpath Check: {sb.get('title', project_dir.name)}")
    print(f"  Scenes: {len(timeline)} | Total duration: {total_dur:.2f}s | Style: {sb.get('style', 'finpath-classic')} | Palette: {sb.get('palette', 'finpath-lime')}")
    print(f"  Asset slots: {existing}/{len(slots)} present on disk (missing slots use procedural/auto-fetch)")
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  ERROR: {e}")
    if errors:
        return 1
    print("  frame check: OK")
    return 0


def cmd_stills(project_dir: Path, sb_path: Path, out_sheet: Path | None = None, only_scenes: set[str] | None = None) -> Path:
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    timeline = resolve_timeline(project_dir, sb)
    pal = get_palette(sb.get("palette"), sb.get("style"))
    seed = int(sb.get("style_seed", 1))
    caption_mode = str(sb.get("captions", "off"))
    media = MediaPool(project_dir)
    brand_logo = media.get_frame(sb.get("brand_logo")) if sb.get("brand_logo") else None
    brand_text = sb.get("brand_text") or None

    qa_dir = project_dir / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)

    thumbs: list[tuple[str, Image.Image]] = []
    for it in timeline:
        sid = it["id"]
        still_p = qa_dir / f"{sid}.jpg"
        if only_scenes and sid not in only_scenes and still_p.exists():
            im = Image.open(still_p).convert("RGB")
        else:
            t_sample = min(it["dur"] * 0.68, max(0.4, it["dur"] - 0.45))
            im = render_scene_frame(
                scene=it["scene"],
                t=t_sample,
                dur=it["dur"],
                pal=pal,
                media=media,
                seed=seed + it["idx"] * 13,
                caption_mode=caption_mode,
                brand_logo=brand_logo,
                brand_text=brand_text,
                trans_out="hard_cut",
            )
            im.save(still_p, quality=88)
        thumbs.append((f"{sid} · {it['scene'].get('type','')} ({it['start']:.1f}s)", im))

    cols = min(4, max(1, len(thumbs)))
    rows = math.ceil(len(thumbs) / cols)
    tw, th = 360, 640
    pad = 16
    header_h = 34
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + header_h + pad) + pad), (12, 14, 16))
    ds = ImageDraw.Draw(sheet)
    f_lbl = load_font("mono", 18)

    for idx, (lbl, im) in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + header_h + pad)
        ds.rectangle((x0, y0, x0 + tw, y0 + header_h), fill=(26, 30, 34))
        ds.text((x0 + 10, y0 + 17), lbl[:34], font=f_lbl, fill=(203, 247, 62), anchor="lm")
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0 + header_h))

    out = out_sheet or (qa_dir / "contact_sheet.jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    print(f"QA contact sheet saved: {out} ({len(thumbs)} scenes)")
    return out


def _write_rerender_helpers(project_dir: Path, out_mp4: Path) -> None:
    engine_abs = Path(__file__).resolve()
    out_dir = out_mp4.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    bat = (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        "echo [Finpath Fast Rerender] Chi render lai cac canh co file thay doi...\r\n"
        f'python "{engine_abs}" "{project_dir}" patch --out "{out_mp4}"\r\n'
        "pause\r\n"
    )
    sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'echo "[Finpath Fast Rerender] Re-rendering only modified scenes..."\n'
        f'python3 "{engine_abs}" "{project_dir}" patch --out "{out_mp4}"\n'
    )
    for folder in {project_dir, out_dir}:
        (folder / "rerender_fast.bat").write_text(bat, encoding="utf-8")
        sh_p = folder / "rerender_fast.sh"
        sh_p.write_text(sh, encoding="utf-8")
        try:
            os.chmod(sh_p, 0o755)
        except Exception:
            pass


def render_video(
    project_dir: Path,
    sb_path: Path,
    out_mp4: Path,
    voice_wav: Path | None = None,
    music_file: Path | None = None,
    do_fetch: bool = False,
    force_scenes: set[str] | None = None,
    force_all: bool = False,
    workers: int | None = None,
) -> dict[str, Any]:
    t_start = time.perf_counter()
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    if "style_seed" not in sb or sb.get("palette") == "auto":
        plan_style(sb_path)
        sb = json.loads(sb_path.read_text(encoding="utf-8"))

    if do_fetch:
        fetched = fetch_missing_assets(project_dir, sb, allow_network=True)
        print(f"Assets check/fetch: {json.dumps(fetched, ensure_ascii=False)}")

    timeline = resolve_timeline(project_dir, sb)
    if not timeline:
        raise ValueError("Storyboard has no scenes.")

    cache_dir = project_dir / ".cache" / "segments"
    cache_dir.mkdir(parents=True, exist_ok=True)

    palette = sb.get("palette", "finpath-lime")
    style_name = sb.get("style", "finpath-classic")
    seed = int(sb.get("style_seed", 1))
    caption_mode = str(sb.get("captions", "off"))

    tasks_to_run: list[dict[str, Any]] = []
    seg_paths: list[Path] = []
    cached_ids: list[str] = []
    dirty_ids: list[str] = []

    for it in timeline:
        sid = it["id"]
        shash = compute_scene_hash(project_dir, sb, it)
        seg_p = cache_dir / f"{sid}_{shash}.mp4"
        seg_paths.append(seg_p)
        must_render = (
            force_all
            or (force_scenes is not None and sid in force_scenes)
            or (not seg_p.exists())
            or seg_p.stat().st_size < 4096
        )
        if must_render:
            dirty_ids.append(sid)
            tasks_to_run.append({
                "id": sid,
                "project_dir": str(project_dir),
                "seg_path": str(seg_p),
                "scene": it["scene"],
                "n_frames": it["n_frames"],
                "dur": it["dur"],
                "style": style_name,
                "palette": palette,
                "seed": seed + it["idx"] * 13,
                "caption_mode": caption_mode,
                "brand_logo": sb.get("brand_logo"),
                "brand_text": sb.get("brand_text"),
                "trans_out": it["trans_out"],
            })
        else:
            cached_ids.append(sid)

    t_render0 = time.perf_counter()
    if tasks_to_run:
        n_workers = workers or min(max(1, (os.cpu_count() or 2)), len(tasks_to_run), 6)
        print(f"Rendering {len(tasks_to_run)}/{len(timeline)} scene(s) with {n_workers} worker(s) ({len(cached_ids)} cached)...")
        if n_workers == 1 or len(tasks_to_run) == 1:
            for task in tasks_to_run:
                res = _render_segment_worker(task)
                print(f"  [rendered] {res['id']} ({res['frames']}f in {res['elapsed']}s)")
        else:
            with concurrent.futures.ProcessPoolExecutor(max_workers=n_workers) as ex:
                for res in ex.map(_render_segment_worker, tasks_to_run):
                    print(f"  [rendered] {res['id']} ({res['frames']}f in {res['elapsed']}s)")
    else:
        print(f"All {len(timeline)} scene(s) are up-to-date in cache! Skipping video re-render.")
    render_sec = round(time.perf_counter() - t_render0, 2)

    total_dur = sum(it["dur"] for it in timeline)
    sfx_cues: list[tuple[float, str, float]] = []
    twist_times: list[float] = []
    for it in timeline:
        sc_sfx, _ = get_scene_events(it["scene"], it["dur"])
        for t_loc, kind, gain in sc_sfx:
            sfx_cues.append((it["start"] + t_loc, kind, gain))
        if it["scene"].get("twist"):
            twist_times.append(it["start"])

    if voice_wav is None:
        for cand in (project_dir / "assets" / "vo.wav", project_dir / "assets" / "voice.wav"):
            if cand.exists():
                voice_wav = cand
                break
    if music_file is None and sb.get("music_file"):
        music_file = resolve_asset_path(project_dir, sb["music_file"])

    audio_sig = hashlib.sha256(json.dumps({
        "dur": round(total_dur, 3),
        "sfx": [(round(a, 3), b, round(c, 2)) for a, b, c in sfx_cues],
        "twists": [round(x, 3) for x in twist_times],
        "vo": sha256_file(voice_wav) if voice_wav else "",
        "music": sha256_file(music_file) if music_file else "",
        "seed": seed,
    }, sort_keys=True).encode()).hexdigest()[:14]
    audio_wav = project_dir / ".cache" / f"audio_{audio_sig}.wav"
    if not audio_wav.exists():
        build_master_audio(
            duration=total_dur,
            sfx_cues=sfx_cues,
            twist_times=twist_times,
            out_wav=audio_wav,
            voice_wav=voice_wav,
            music_file=music_file,
            seed=seed,
        )

    t_splice0 = time.perf_counter()
    concat_txt = project_dir / ".cache" / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in seg_paths) + "\n",
        encoding="utf-8",
    )
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    splice_sec = round(time.perf_counter() - t_splice0, 2)

    timings_summary = [(it["id"], it["start"], it["end"]) for it in timeline]
    write_assets_guide(project_dir, sb, timings_summary, project_dir / "ASSETS.md")
    if out_mp4.parent.resolve() != project_dir.resolve():
        write_assets_guide(project_dir, sb, timings_summary, out_mp4.parent / "ASSETS.md")
    _write_rerender_helpers(project_dir, out_mp4)
    qa_sheet = cmd_stills(
        project_dir,
        sb_path,
        out_sheet=out_mp4.with_name(f"{out_mp4.stem}-qa.jpg"),
        only_scenes=set(dirty_ids) if cached_ids else None,
    )

    manifest = {
        "out_mp4": str(out_mp4.resolve()),
        "qa_sheet": str(qa_sheet.resolve()),
        "total_duration": round(total_dur, 2),
        "scenes_total": len(timeline),
        "scenes_rendered": len(dirty_ids),
        "scenes_cached": len(cached_ids),
        "render_seconds": render_sec,
        "splice_seconds": splice_sec,
        "total_seconds": round(time.perf_counter() - t_start, 2),
    }
    (project_dir / ".cache" / "last_build.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"DONE -> {out_mp4} ({total_dur:.2f}s) | "
        f"rendered={len(dirty_ids)}, cached={len(cached_ids)} | "
        f"render={render_sec}s, splice={splice_sec}s, total={manifest['total_seconds']}s"
    )
    return manifest


def _parse_typed_val(raw: str) -> Any:
    low = raw.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return json.loads(raw)
    except Exception:
        return raw


def _default_out_mp4(project_dir: Path, sb_path: Path, cli_out: str | None) -> Path:
    if cli_out:
        return Path(cli_out).resolve()
    last = project_dir / ".cache" / "last_build.json"
    if last.exists():
        try:
            return Path(json.loads(last.read_text(encoding="utf-8"))["out_mp4"])
        except Exception:
            pass
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    slug = sb.get("slug") or project_dir.name
    return project_dir / f"{slug}.mp4"


def cmd_replace(args: argparse.Namespace, project_dir: Path, sb_path: Path) -> None:
    touched_scenes: set[str] = set()
    if args.slot and args.file:
        info = replace_slot_file(project_dir, sb_path, args.slot, Path(args.file))
        print(f"Replaced slot {info['slot_id']} -> {info['rel_path']} (scene={info['scene_id']}, sha={info['sha256']})")
        if info["scene_id"] != "GLOBAL":
            touched_scenes.add(info["scene_id"])
    elif args.scene and args.set:
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        found = False
        for idx, sc in enumerate(sb.get("scenes", [])):
            sid = sc.get("id") or f"s{idx + 1:02d}"
            if sid == args.scene:
                for pair in args.set:
                    if "=" not in pair:
                        raise ValueError(f"--set expects key=value, got: {pair}")
                    k, v = pair.split("=", 1)
                    sc[k.strip()] = _parse_typed_val(v.strip())
                touched_scenes.add(sid)
                found = True
                break
        if not found:
            raise ValueError(f"Scene '{args.scene}' not found in storyboard.json")
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Updated scene {args.scene} fields: {args.set}")
    else:
        raise ValueError("Provide either (--slot <ID> --file <PATH>) or (--scene <ID> --set key=val)")

    out_mp4 = _default_out_mp4(project_dir, sb_path, args.out)
    render_video(
        project_dir=project_dir,
        sb_path=sb_path,
        out_mp4=out_mp4,
        voice_wav=Path(args.voice) if args.voice else None,
        music_file=Path(args.music) if args.music else None,
        force_scenes=touched_scenes if touched_scenes else None,
        workers=args.workers,
    )


def cmd_slots(project_dir: Path, sb_path: Path) -> None:
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    timeline = resolve_timeline(project_dir, sb)
    tmap = {it["id"]: (it["start"], it["end"]) for it in timeline}
    slots = collect_all_slots(sb)
    print(f"Replaceable asset slots for {sb.get('title', project_dir.name)} ({len(slots)} total):")
    for s in slots:
        t0, t1 = tmap.get(s["scene_id"], (0.0, 0.0))
        p = project_dir / s["rel_path"]
        st = f"FILE ({p.stat().st_size // 1024}KB)" if p.exists() else "PROCEDURAL"
        print(f"  {s['slot_id']:18s} | {s['scene_id']:6s} | {t0:5.1f}-{t1:5.1f}s | {s['kind']:14s} | {st:14s} | {s['rel_path']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Finpath Editorial 9:16 Video Engine")
    ap.add_argument("target", type=Path, help="Project directory or storyboard.json path")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="Validate storyboard, pacing, and safe zones")
    sub.add_parser("slots", help="List every replaceable asset slot and its timestamp")

    p_st = sub.add_parser("stills", help="Render QA stills & contact sheet")
    p_st.add_argument("--out", default=None)

    p_ren = sub.add_parser("render", help="Render full video (reuses cached unchanged scenes)")
    p_ren.add_argument("--out", default=None)
    p_ren.add_argument("--voice", default=None)
    p_ren.add_argument("--music", default=None)
    p_ren.add_argument("--fetch", action="store_true", help="Auto-fetch Esri maps & Wikimedia photos")
    p_ren.add_argument("--force", action="store_true", help="Ignore segment cache and re-render all scenes")
    p_ren.add_argument("--workers", type=int, default=None)

    p_rep = sub.add_parser("replace", help="Replace 1 asset or scene text and fast-splice ONLY that scene")
    p_rep.add_argument("--slot", default=None, help="Slot ID from `slots` / ASSETS.md (e.g. s04_hero)")
    p_rep.add_argument("--file", default=None, help="New image (.jpg/.png/.webp) or video (.mp4/.mov) file")
    p_rep.add_argument("--scene", default=None, help="Scene ID to update text/fields (e.g. s04)")
    p_rep.add_argument("--set", action="append", default=[], help="key=value override (repeatable)")
    p_rep.add_argument("--out", default=None)
    p_rep.add_argument("--voice", default=None)
    p_rep.add_argument("--music", default=None)
    p_rep.add_argument("--workers", type=int, default=None)

    p_pat = sub.add_parser("patch", help="Auto-detect modified files/scenes and fast-splice only dirty scenes")
    p_pat.add_argument("--scenes", default="", help="Optional comma-separated scene IDs to force re-render")
    p_pat.add_argument("--out", default=None)
    p_pat.add_argument("--voice", default=None)
    p_pat.add_argument("--music", default=None)
    p_pat.add_argument("--workers", type=int, default=None)

    p_thm = sub.add_parser("theme", help="Switch visual style and/or color palette for the project")
    p_thm.add_argument("--style", default=None, choices=sorted(STYLE_PRESETS.keys()))
    p_thm.add_argument("--palette", default=None, choices=sorted(PALETTES.keys()))
    p_thm.add_argument("--render", action="store_true", help="Immediately re-render video with new theme")
    p_thm.add_argument("--out", default=None)
    p_thm.add_argument("--workers", type=int, default=None)

    args = ap.parse_args()
    project_dir, sb_path = resolve_project_and_sb(args.target)

    if args.cmd == "check":
        sys.exit(cmd_check(project_dir, sb_path))
    elif args.cmd == "slots":
        cmd_slots(project_dir, sb_path)
    elif args.cmd == "stills":
        cmd_stills(project_dir, sb_path, Path(args.out) if args.out else None)
    elif args.cmd == "render":
        out_mp4 = _default_out_mp4(project_dir, sb_path, args.out)
        render_video(
            project_dir=project_dir,
            sb_path=sb_path,
            out_mp4=out_mp4,
            voice_wav=Path(args.voice) if args.voice else None,
            music_file=Path(args.music) if args.music else None,
            do_fetch=args.fetch,
            force_all=args.force,
            workers=args.workers,
        )
    elif args.cmd == "replace":
        cmd_replace(args, project_dir, sb_path)
    elif args.cmd == "patch":
        out_mp4 = _default_out_mp4(project_dir, sb_path, args.out)
        forced = {s.strip() for s in args.scenes.split(",") if s.strip()} if args.scenes else None
        render_video(
            project_dir=project_dir,
            sb_path=sb_path,
            out_mp4=out_mp4,
            voice_wav=Path(args.voice) if args.voice else None,
            music_file=Path(args.music) if args.music else None,
            force_scenes=forced,
            workers=args.workers,
        )
    elif args.cmd == "theme":
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        if args.style:
            sb["style"] = args.style
            if not args.palette:
                sb["palette"] = STYLE_PRESETS[args.style]["default_palette"]
        if args.palette:
            sb["palette"] = args.palette
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Theme updated -> style={sb.get('style', 'finpath-classic')}, palette={sb.get('palette', 'finpath-lime')}")
        cmd_stills(project_dir, sb_path)
        if args.render:
            out_mp4 = _default_out_mp4(project_dir, sb_path, args.out)
            render_video(project_dir=project_dir, sb_path=sb_path, out_mp4=out_mp4, workers=args.workers)


if __name__ == "__main__":
    main()
