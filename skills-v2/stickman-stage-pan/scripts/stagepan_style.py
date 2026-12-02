#!/usr/bin/env python3
"""Stickman Stage Pan — anti-repeat diversity planner (100+ unique videos).

Guarantees 100 videos produce 100 distinct results across all 5 axes:
  1. venue          (12 bối cảnh sân khấu rộng 2 người ngồi đối diện)
  2. props          (20 đồ vật trung tâm bàn + 16 đồ cầm tay cho từng nhân vật)
  3. background     (10 bảng màu phòng, 6 khung cảnh cửa sổ, 6 kiểu tường, 6 kiểu meme header)
  4. transition     (8 kiểu lia camera / whip-pan giữa 2 nhân vật)
  5. camera         (8 góc quay / khung hình + lật sân khấu trái/phải)
"""
import argparse
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_HISTORY = SKILL_DIR / ".render-history.jsonl"

VENUES = [
    "cafe_window",
    "bistro_booth",
    "office_interview",
    "park_bench",
    "bar_counter",
    "living_couch",
    "library_table",
    "diner_retro",
    "rooftop_terrace",
    "clinic_desk",
    "subway_bench",
    "bakery_counter",
]

TABLE_PROPS = [
    "vase_flower", "candle_jar", "menu_stand", "condiment_caddy", "laptop_open",
    "cake_plate", "teapot_set", "napkin_box", "potted_succulent", "coffee_press",
    "receipt_tray", "board_game", "stack_books", "water_pitcher", "lamp_small",
    "salt_pepper", "fruit_bowl", "desk_nameplate", "trophy_mug", "none_clean",
]

HAND_PROPS = [
    "iced_cup_straw", "water_bottle", "smartphone", "coffee_mug",
    "menu_card", "wine_glass", "clipboard", "bubble_tea",
    "fork_plate", "microphone", "envelope", "sunglasses",
    "book", "flower_single", "car_keys", "empty_hands",
]

PALETTES = {
    "warm_peach": {
        "wall": "#D49B7A", "wall_sh": "#B97F5E", "floor": "#8C654A", "floor_d": "#6D4B35",
        "wood": "#7A543B", "table": "#DFAC8A", "chair": "#6D4B36", "head": "#D6D8DC",
        "head_sh": "#B8BCC4", "banner_bg": "#141214", "banner_fg": "#FFFFFF", "accent": "#FFCE44", "ink": "#1C1816",
    },
    "sage_cream": {
        "wall": "#C6D3BF", "wall_sh": "#A9BA9F", "floor": "#A37E5D", "floor_d": "#7F5F42",
        "wood": "#7E5B42", "table": "#E2CBA8", "chair": "#5C4738", "head": "#E2E4E6",
        "head_sh": "#C4C8CE", "banner_bg": "#151917", "banner_fg": "#FFFFFF", "accent": "#F4A261", "ink": "#1A1D1B",
    },
    "dusty_rose": {
        "wall": "#D9B2B8", "wall_sh": "#BC9198", "floor": "#8F6A5E", "floor_d": "#6F4E44",
        "wood": "#785349", "table": "#E7CFC4", "chair": "#5E3F3B", "head": "#E5E2E6",
        "head_sh": "#C9C3CC", "banner_bg": "#1C1317", "banner_fg": "#FFF8FA", "accent": "#FFD166", "ink": "#1E161A",
    },
    "mint_cafe": {
        "wall": "#AED4CA", "wall_sh": "#8CB8AD", "floor": "#A97D5A", "floor_d": "#845E40",
        "wood": "#7F593D", "table": "#E8D3B2", "chair": "#5A4435", "head": "#DCE2E4",
        "head_sh": "#BCC6CA", "banner_bg": "#111B1A", "banner_fg": "#FFFFFF", "accent": "#FF9F1C", "ink": "#141F1E",
    },
    "midnight_lounge": {
        "wall": "#38465C", "wall_sh": "#273347", "floor": "#4A3A36", "floor_d": "#332623",
        "wood": "#624638", "table": "#8E6C55", "chair": "#3D2B24", "head": "#DCE0E8",
        "head_sh": "#B5BCCB", "banner_bg": "#0B0E14", "banner_fg": "#F8FAFC", "accent": "#5EEAD4", "ink": "#11141C",
    },
    "golden_bistro": {
        "wall": "#DFBF84", "wall_sh": "#C29F63", "floor": "#875B3E", "floor_d": "#66422A",
        "wood": "#6E462C", "table": "#EED8AF", "chair": "#563826", "head": "#E2DFDA",
        "head_sh": "#C4BFB8", "banner_bg": "#1A140E", "banner_fg": "#FFF9EE", "accent": "#FF8C42", "ink": "#1C150F",
    },
    "sky_studio": {
        "wall": "#B8CFE0", "wall_sh": "#97B3C8", "floor": "#9E7A60", "floor_d": "#7A5B44",
        "wood": "#7C5B45", "table": "#E2D2BC", "chair": "#51433B", "head": "#E3E7EC",
        "head_sh": "#C2CAD4", "banner_bg": "#121822", "banner_fg": "#FFFFFF", "accent": "#FFD166", "ink": "#141A24",
    },
    "olive_warm": {
        "wall": "#C2BA8F", "wall_sh": "#A39B70", "floor": "#8A6648", "floor_d": "#694B33",
        "wood": "#6E4F37", "table": "#E1CCA6", "chair": "#543E2D", "head": "#DFE0DB",
        "head_sh": "#C0C2BA", "banner_bg": "#181912", "banner_fg": "#FFFDF4", "accent": "#F4A261", "ink": "#1B1C14",
    },
    "slate_modern": {
        "wall": "#BFC5CC", "wall_sh": "#9FA7B0", "floor": "#7D685A", "floor_d": "#5E4C40",
        "wood": "#6B5648", "table": "#D8C9B8", "chair": "#433B36", "head": "#E6E8EB",
        "head_sh": "#C6CBD1", "banner_bg": "#121418", "banner_fg": "#FFFFFF", "accent": "#FF6B6B", "ink": "#16181C",
    },
    "butter_morning": {
        "wall": "#E8D7A8", "wall_sh": "#CDB886", "floor": "#A67752", "floor_d": "#825A3B",
        "wood": "#845B3E", "table": "#F0DEC0", "chair": "#634530", "head": "#E4E2DE",
        "head_sh": "#C6C2BC", "banner_bg": "#1C1810", "banner_fg": "#FFFFFF", "accent": "#FF9F1C", "ink": "#1E1912",
    },
}

WINDOW_VIEWS = [
    "sunny_trees", "sunset_city", "rainy_street",
    "night_lights", "coastal_sky", "cherry_blossoms",
]

WALL_FINISHES = [
    "framed_gallery", "oak_wainscot", "brick_loft",
    "pastel_tiles", "vertical_slats", "vintage_stripe",
]

HEADER_STYLES = [
    "brush_black", "torn_paper", "chalk_ribbon",
    "sticker_tape", "bold_pill", "handwritten_strip",
]

TRANSITIONS = [
    "whip_pan_blur",
    "smooth_glide",
    "snappy_overshoot",
    "cut_reaction",
    "zoom_out_pan_in",
    "pendulum_drift",
    "push_punch",
    "dramatic_crawl",
]

CAMERA_STYLES = [
    "classic_1v1_pan",
    "tight_closeup_pan",
    "two_shot_opening",
    "over_table_low",
    "off_center_comedy",
    "escalating_zoom_in",
    "wide_to_tight_punch",
    "deadpan_wide_hold",
]

OUTFIT_COLORS = [
    "#5B246D", "#204A87", "#A4343A", "#2E7D5B", "#C06C28",
    "#4A4E69", "#8E3B63", "#2A6F7B", "#6A7B35", "#353942",
]


def load_history(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def append_history(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _pick_least_used(choices: list, counts: dict, last_val, rng: random.Random, exclude=None):
    exclude = set(exclude or [])
    pool = [c for c in choices if c not in exclude] or list(choices)
    non_recent = [c for c in pool if c != last_val]
    if non_recent:
        pool = non_recent
    min_c = min(counts.get(c, 0) for c in pool)
    best = [c for c in pool if counts.get(c, 0) <= min_c + 1]
    return rng.choice(best)


def signature_of(plan: dict) -> str:
    payload = {
        "venue": plan["venue"],
        "table_prop": plan["table_prop"],
        "left_prop": plan["left_prop"],
        "right_prop": plan["right_prop"],
        "palette": plan["palette"],
        "window_view": plan["window_view"],
        "wall_finish": plan["wall_finish"],
        "header_style": plan["header_style"],
        "transition": plan["transition"],
        "camera_style": plan["camera_style"],
        "flip_stage": plan["flip_stage"],
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def plan_style(storyboard: dict, history: list[dict], seed: int | None = None) -> dict:
    if seed is None:
        seed = random.SystemRandom().randint(1, 2**31 - 1)
    rng = random.Random(seed)
    used_sigs = {h.get("signature") for h in history if h.get("signature")}
    last = history[-1] if history else {}

    axes = ("venue", "table_prop", "left_prop", "right_prop", "palette", "window_view", "wall_finish", "header_style", "transition", "camera_style")
    counts = {k: {} for k in axes}
    for h in history:
        for k in axes:
            v = h.get(k)
            if v:
                counts[k][v] = counts[k].get(v, 0) + 1

    for _attempt in range(400):
        venue = _pick_least_used(VENUES, counts["venue"], last.get("venue"), rng)
        table_prop = _pick_least_used(TABLE_PROPS, counts["table_prop"], last.get("table_prop"), rng)
        left_prop = _pick_least_used(HAND_PROPS, counts["left_prop"], last.get("left_prop"), rng)
        right_prop = _pick_least_used(HAND_PROPS, counts["right_prop"], last.get("right_prop"), rng, exclude={left_prop})
        palette = _pick_least_used(list(PALETTES.keys()), counts["palette"], last.get("palette"), rng)
        window_view = _pick_least_used(WINDOW_VIEWS, counts["window_view"], last.get("window_view"), rng)
        wall_finish = _pick_least_used(WALL_FINISHES, counts["wall_finish"], last.get("wall_finish"), rng)
        header_style = _pick_least_used(HEADER_STYLES, counts["header_style"], last.get("header_style"), rng)
        transition = _pick_least_used(TRANSITIONS, counts["transition"], last.get("transition"), rng)
        camera_style = _pick_least_used(CAMERA_STYLES, counts["camera_style"], last.get("camera_style"), rng)
        flip_stage = bool(rng.randint(0, 1))

        left_color = rng.choice(OUTFIT_COLORS)
        right_color = rng.choice([c for c in OUTFIT_COLORS if c != left_color])

        plan = {
            "seed": seed,
            "planned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "venue": venue,
            "table_prop": table_prop,
            "left_prop": left_prop,
            "right_prop": right_prop,
            "palette": palette,
            "window_view": window_view,
            "wall_finish": wall_finish,
            "header_style": header_style,
            "transition": transition,
            "camera_style": camera_style,
            "flip_stage": flip_stage,
            "left_outfit_color": left_color,
            "right_outfit_color": right_color,
        }
        sig = signature_of(plan)
        if sig not in used_sigs:
            plan["signature"] = sig
            return plan
        seed += 1
        rng = random.Random(seed)
    raise RuntimeError("Could not find unique style plan")


def apply_plan_to_storyboard(sb: dict, plan: dict) -> dict:
    sb = json.loads(json.dumps(sb))
    sb["style_plan"] = plan
    return sb


def cmd_plan(args):
    sb_path = Path(args.storyboard)
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    hist_path = Path(args.history) if args.history else DEFAULT_HISTORY
    history = load_history(hist_path)
    plan = plan_style(sb, history, seed=args.seed)
    sb_out = apply_plan_to_storyboard(sb, plan)
    out_path = Path(args.out) if args.out else sb_path
    out_path.write_text(json.dumps(sb_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.no_record:
        append_history(hist_path, {
            "slug": sb.get("slug", sb_path.parent.name),
            **{k: plan[k] for k in ("signature", "venue", "table_prop", "left_prop", "right_prop", "palette", "window_view", "wall_finish", "header_style", "transition", "camera_style", "flip_stage", "planned_at")},
        })
    print(f"Planned style [{plan['signature']}] -> {out_path}")
    print(f"  Bối cảnh   : venue={plan['venue']}, flip={plan['flip_stage']}")
    print(f"  Đồ vật     : table={plan['table_prop']}, left={plan['left_prop']}, right={plan['right_prop']}")
    print(f"  Background : palette={plan['palette']}, view={plan['window_view']}, wall={plan['wall_finish']}, header={plan['header_style']}")
    print(f"  Transition : {plan['transition']}")
    print(f"  Camera     : {plan['camera_style']}")


def cmd_show(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    print(json.dumps(sb.get("style_plan", {}), indent=2, ensure_ascii=False))


def cmd_history(args):
    hist_path = Path(args.history) if args.history else DEFAULT_HISTORY
    hist = load_history(hist_path)
    print(f"History ({len(hist)} renders):")
    for i, h in enumerate(hist[-20:], 1):
        print(f"  {i:3d}. [{h.get('signature')}] venue={h.get('venue')} pal={h.get('palette')} tr={h.get('transition')} cam={h.get('camera_style')}")


def cmd_verify(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    runs = args.runs
    history = []
    sigs = set()
    axes = ("venue", "table_prop", "palette", "transition", "camera_style")
    consec = {k: 0 for k in axes}
    distinct = {k: set() for k in ("venue", "table_prop", "left_prop", "right_prop", "palette", "window_view", "wall_finish", "header_style", "transition", "camera_style")}
    for i in range(runs):
        plan = plan_style(sb, history, seed=30000 + i * 53)
        sig = plan["signature"]
        assert sig not in sigs, f"Duplicate signature at run {i}"
        sigs.add(sig)
        if history:
            prev = history[-1]
            for ax in axes:
                if plan[ax] == prev[ax]:
                    consec[ax] += 1
        for k in distinct:
            distinct[k].add(plan[k])
        history.append(plan)
    print(f"VERIFIED {len(sigs)}/{runs} UNIQUE VIDEOS (0 duplicates)")
    for k, s in distinct.items():
        print(f"  Distinct {k:14s}: {len(s)}")
    print(f"  Consecutive repeats   : {consec}")
    assert all(v == 0 for v in consec.values()), f"Consecutive repeat: {consec}"
    print("PASS: All 5 axes vary cleanly with 0 consecutive repeats.")


def main():
    p = argparse.ArgumentParser(description="Stickman Stage Pan diversity planner")
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("plan")
    sp.add_argument("storyboard")
    sp.add_argument("--out")
    sp.add_argument("--seed", type=int, default=None)
    sp.add_argument("--history")
    sp.add_argument("--no-record", action="store_true")
    sp.set_defaults(func=cmd_plan)
    ss = sub.add_parser("show")
    ss.add_argument("storyboard")
    ss.set_defaults(func=cmd_show)
    sh = sub.add_parser("history")
    sh.add_argument("--history")
    sh.set_defaults(func=cmd_history)
    sv = sub.add_parser("verify")
    sv.add_argument("storyboard")
    sv.add_argument("--runs", type=int, default=100)
    sv.set_defaults(func=cmd_verify)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
