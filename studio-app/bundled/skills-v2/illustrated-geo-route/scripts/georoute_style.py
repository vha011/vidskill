#!/usr/bin/env python3
"""Illustrated Geo Route — anti-repeat diversity planner (100+ unique videos).

Guarantees 100 videos produce 100 distinct outputs across all 5 axes:
  1. map_setting   (bối cảnh vùng bản đồ, kiểu đường tuyến, hướng bố cục)
  2. props         (phương tiện di chuyển, mascot dẫn chuyện góc màn hình, gói icon phụ)
  3. background    (10 bảng màu bản đồ editorial, 5 nền biển, 4 chất liệu giấy, 4 kiểu badge)
  4. transition    (8 kiểu chuyển động/chuyển cảnh bản đồ)
  5. camera        (8 phong cách góc quay & tracking tuyến đường + góc mascot)
"""
import argparse
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_HISTORY = SKILL_DIR / ".render-history.jsonl"

MAP_REGIONS = [
    "mekong_delta",
    "red_river_delta",
    "central_coast",
    "southeast_hub",
    "central_highlands",
    "vietnam_north_south",
    "malacca_trade",
    "east_sea_corridor",
    "archipelago_islands",
    "alpine_valley_route",
]

VEHICLES = [
    "delivery_truck",
    "cargo_ship",
    "motorbike",
    "freight_train",
    "cargo_plane",
    "fishing_boat",
    "pickup_van",
    "cold_chain_truck",
]

MASCOTS = [
    "buffalo_nonla",
    "cat_explorer",
    "duck_reporter",
    "owl_analyst",
    "shiba_guide",
    "frog_farmer",
    "crane_scholar",
    "turtle_historian",
]

ROUTE_STYLES = [
    "glow_gold",
    "dashed_emerald",
    "double_cream",
    "pulse_cyan",
    "ink_orange",
]

CARTO_PALETTES = {
    "terracotta_teal": {
        "land": "#D45238", "land_edge": "#B03B24", "neighbor": "#E5DEC9",
        "ocean_top": "#4A8BA8", "ocean_bot": "#2B5E78", "river": "#599AB5",
        "route": "#FFD447", "route_alt": "#5CE1E6", "title_hi": "#FFE14D",
        "ribbon": "#E2335D", "sub_hi": "#FFE14D", "ink": "#1C1A18",
    },
    "ochre_navy": {
        "land": "#D89A3C", "land_edge": "#A87022", "neighbor": "#EFE5CF",
        "ocean_top": "#2D5278", "ocean_bot": "#19334F", "river": "#3B6A94",
        "route": "#FF595E", "route_alt": "#FFE066", "title_hi": "#FFE066",
        "ribbon": "#D64045", "sub_hi": "#FFD166", "ink": "#161B24",
    },
    "sage_cobalt": {
        "land": "#6C9A6E", "land_edge": "#4C754F", "neighbor": "#E4E8D8",
        "ocean_top": "#3E6E9E", "ocean_bot": "#244A73", "river": "#5085B8",
        "route": "#FFBE0B", "route_alt": "#FB5607", "title_hi": "#FFE066",
        "ribbon": "#E63946", "sub_hi": "#FFDA47", "ink": "#18211C",
    },
    "burgundy_slate": {
        "land": "#A64253", "land_edge": "#7D2C3A", "neighbor": "#E6D9CE",
        "ocean_top": "#4F6D7A", "ocean_bot": "#314954", "river": "#638594",
        "route": "#FFD166", "route_alt": "#70D6FF", "title_hi": "#FFD166",
        "ribbon": "#F46036", "sub_hi": "#FFE156", "ink": "#1C1519",
    },
    "vintage_parchment": {
        "land": "#C9A875", "land_edge": "#9E7C4B", "neighbor": "#EFE5D1",
        "ocean_top": "#6D9BA6", "ocean_bot": "#487480", "river": "#7DAAB5",
        "route": "#C83E37", "route_alt": "#264653", "title_hi": "#FFDA52",
        "ribbon": "#B83333", "sub_hi": "#FFD659", "ink": "#241D15",
    },
    "emerald_aegean": {
        "land": "#2F857A", "land_edge": "#1F6158", "neighbor": "#DFE6DA",
        "ocean_top": "#326B96", "ocean_bot": "#1C4566", "river": "#4482B0",
        "route": "#FFCE44", "route_alt": "#FF7F50", "title_hi": "#FFE066",
        "ribbon": "#E84855", "sub_hi": "#FFE066", "ink": "#132120",
    },
    "indigo_gold": {
        "land": "#49548A", "land_edge": "#313A66", "neighbor": "#DADCE8",
        "ocean_top": "#2A3656", "ocean_bot": "#182038", "river": "#3E4E78",
        "route": "#FFB703", "route_alt": "#8ECAE6", "title_hi": "#FFD166",
        "ribbon": "#EF476F", "sub_hi": "#FFD166", "ink": "#121524",
    },
    "rust_nordic": {
        "land": "#C65D3B", "land_edge": "#984125", "neighbor": "#ECE4D9",
        "ocean_top": "#5A7D8C", "ocean_bot": "#3A5764", "river": "#6E94A4",
        "route": "#F6D55C", "route_alt": "#3CAEA3", "title_hi": "#FFE26A",
        "ribbon": "#D93848", "sub_hi": "#FFE26A", "ink": "#1F1815",
    },
    "plum_cerulean": {
        "land": "#7D4E75", "land_edge": "#5B3455", "neighbor": "#E8DFE6",
        "ocean_top": "#3B7EA1", "ocean_bot": "#22536E", "river": "#4F95B8",
        "route": "#FFD166", "route_alt": "#06D6A0", "title_hi": "#FFE066",
        "ribbon": "#EF476F", "sub_hi": "#FFE066", "ink": "#1B131C",
    },
    "olive_petrol": {
        "land": "#8B8C47", "land_edge": "#66672E", "neighbor": "#EAE6D3",
        "ocean_top": "#2F6673", "ocean_bot": "#1D444E", "river": "#407C8A",
        "route": "#FF9F1C", "route_alt": "#FFBF69", "title_hi": "#FFE066",
        "ribbon": "#E71D36", "sub_hi": "#FFD166", "ink": "#1A1C14",
    },
    "neon_atlas": {
        "land": "#2B2D42", "land_edge": "#1A1B2A", "neighbor": "#3E4259",
        "ocean_top": "#16192B", "ocean_bot": "#0B0D18", "river": "#222944",
        "route": "#00F5D4", "route_alt": "#FF2E88", "title_hi": "#00F5D4",
        "ribbon": "#FF2E88", "sub_hi": "#FFE14D", "ink": "#0A0B14",
    },
    "tropical_coral": {
        "land": "#F26A4F", "land_edge": "#C94932", "neighbor": "#F7E6CA",
        "ocean_top": "#1FB5B0", "ocean_bot": "#117B82", "river": "#36C9C3",
        "route": "#FFE64D", "route_alt": "#FFFFFF", "title_hi": "#FFF066",
        "ribbon": "#1D3557", "sub_hi": "#FFE64D", "ink": "#1A1C22",
    },
    "midnight_radar": {
        "land": "#1D3C34", "land_edge": "#102620", "neighbor": "#2A4741",
        "ocean_top": "#0F2229", "ocean_bot": "#071318", "river": "#17333D",
        "route": "#B8FF3C", "route_alt": "#38E8FF", "title_hi": "#B8FF3C",
        "ribbon": "#FF4757", "sub_hi": "#B8FF3C", "ink": "#071012",
    },
    "sakura_kyoto": {
        "land": "#E88D9E", "land_edge": "#BF6578", "neighbor": "#F7ECEE",
        "ocean_top": "#4A6FA5", "ocean_bot": "#2D4B78", "river": "#6389BD",
        "route": "#FFE066", "route_alt": "#FFF5F7", "title_hi": "#FFE66D",
        "ribbon": "#C92A4C", "sub_hi": "#FFE066", "ink": "#1E1520",
    },
    "emerald_jungle": {
        "land": "#2D936C", "land_edge": "#1C6B4D", "neighbor": "#DCE8D5",
        "ocean_top": "#215A78", "ocean_bot": "#11384F", "river": "#317394",
        "route": "#FFD13B", "route_alt": "#FF7849", "title_hi": "#FFE055",
        "ribbon": "#E63946", "sub_hi": "#FFD13B", "ink": "#10201A",
    },
    "sunset_sahara": {
        "land": "#E07A38", "land_edge": "#B5581E", "neighbor": "#F5DFC2",
        "ocean_top": "#4F4A7D", "ocean_bot": "#2C2852", "river": "#666099",
        "route": "#FFE156", "route_alt": "#6BF0E0", "title_hi": "#FFE666",
        "ribbon": "#C82842", "sub_hi": "#FFE156", "ink": "#1E1614",
    },
    "nordic_frost": {
        "land": "#6C91B0", "land_edge": "#4A6E8C", "neighbor": "#E6EEF4",
        "ocean_top": "#2B4157", "ocean_bot": "#182738", "river": "#3B5773",
        "route": "#FF9F1C", "route_alt": "#72EFDD", "title_hi": "#FFD166",
        "ribbon": "#E63946", "sub_hi": "#FFD166", "ink": "#101A24",
    },
    "golden_dynasty": {
        "land": "#C43B3B", "land_edge": "#942222", "neighbor": "#F2E2C4",
        "ocean_top": "#24495E", "ocean_bot": "#132C3B", "river": "#33607A",
        "route": "#FFD447", "route_alt": "#FFF3C4", "title_hi": "#FFD447",
        "ribbon": "#1D3557", "sub_hi": "#FFD447", "ink": "#1A1212",
    },
}

OCEAN_TEXTURES = [
    "radial_vignette",
    "bathymetry_rings",
    "halftone_waves",
    "latitude_grid",
    "contour_ripples",
]

PAPER_TEXTURES = ["warm_paper", "linen_grain", "newsprint_dots", "clean_matte"]
RIBBON_STYLES = ["tag_skew", "pill_bold", "bookmark_flag", "stamp_box"]

TRANSITIONS = [
    "continuous_glide",
    "swoosh_zoom_arc",
    "snap_whip_blur",
    "orbit_tilt_ease",
    "step_hop_bounce",
    "pullback_dive",
    "ribbon_wipe",
    "spotlight_dim",
]

CAMERA_STYLES = [
    "chase_vehicle_tight",
    "overview_to_hub",
    "diagonal_sweep",
    "spiral_reveal",
    "split_origin_dest",
    "low_horizon_lead",
    "zoom_pulse_callout",
    "wide_corridor_drift",
]

DECOR_STICKERS = [
    "produce_crate", "fish_seafood", "money_sack", "gold_coin", "coffee_phin",
    "pho_banhmi", "shipping_boxes", "farmer_chibi", "driver_chibi", "merchant_chibi",
    "factory", "port_crane", "market_stall", "warehouse", "fuel_barrel",
    "rice_sack", "container_stack", "smartphone_order", "clock_night", "bridge_icon",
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


def _pick_least_used(choices: list, counts: dict, last_val, rng: random.Random):
    pool = [c for c in choices if c != last_val] or list(choices)
    min_c = min(counts.get(c, 0) for c in pool)
    best = [c for c in pool if counts.get(c, 0) <= min_c + 1]
    return rng.choice(best)


def signature_of(plan: dict) -> str:
    payload = {
        "region": plan["region"],
        "route_style": plan["route_style"],
        "vehicle": plan["vehicle"],
        "mascot": plan["mascot"],
        "mascot_corner": plan["mascot_corner"],
        "accent_stickers": plan["accent_stickers"],
        "palette": plan["palette"],
        "ocean_texture": plan["ocean_texture"],
        "paper_texture": plan["paper_texture"],
        "ribbon_style": plan["ribbon_style"],
        "transition": plan["transition"],
        "camera_style": plan["camera_style"],
        "map_tilt": plan["map_tilt"],
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def plan_style(storyboard: dict, history: list[dict], seed: int | None = None) -> dict:
    forced_theme = storyboard.get("theme")
    if seed is None:
        seed = random.SystemRandom().randint(1, 2**31 - 1)
    rng = random.Random(seed)
    used_sigs = {h.get("signature") for h in history if h.get("signature")}
    last = history[-1] if history else {}

    axes = ("region", "route_style", "vehicle", "mascot", "palette", "ocean_texture", "paper_texture", "ribbon_style", "transition", "camera_style")
    counts = {k: {} for k in axes}
    for h in history:
        for k in axes:
            v = h.get(k)
            if v:
                counts[k][v] = counts[k].get(v, 0) + 1

    locked_region = storyboard.get("lock_region")
    for _attempt in range(400):
        region = locked_region or _pick_least_used(MAP_REGIONS, counts["region"], last.get("region"), rng)
        route_style = _pick_least_used(ROUTE_STYLES, counts["route_style"], last.get("route_style"), rng)
        vehicle = _pick_least_used(VEHICLES, counts["vehicle"], last.get("vehicle"), rng)
        mascot = _pick_least_used(MASCOTS, counts["mascot"], last.get("mascot"), rng)
        mascot_corner = "bottom_right" if last.get("mascot_corner") == "bottom_left" else "bottom_left"
        if forced_theme and forced_theme in CARTO_PALETTES:
            palette = forced_theme
        else:
            palette = _pick_least_used(list(CARTO_PALETTES.keys()), counts["palette"], last.get("palette"), rng)
        ocean_texture = _pick_least_used(OCEAN_TEXTURES, counts["ocean_texture"], last.get("ocean_texture"), rng)
        paper_texture = _pick_least_used(PAPER_TEXTURES, counts["paper_texture"], last.get("paper_texture"), rng)
        ribbon_style = _pick_least_used(RIBBON_STYLES, counts["ribbon_style"], last.get("ribbon_style"), rng)
        transition = _pick_least_used(TRANSITIONS, counts["transition"], last.get("transition"), rng)
        camera_style = _pick_least_used(CAMERA_STYLES, counts["camera_style"], last.get("camera_style"), rng)
        accent_stickers = rng.sample(DECOR_STICKERS, 4)
        map_tilt = rng.choice([-2.5, 0.0, 2.5])
        show_compass = bool(rng.randint(0, 1))

        plan = {
            "seed": seed,
            "planned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "region": region,
            "route_style": route_style,
            "vehicle": vehicle,
            "mascot": mascot,
            "mascot_corner": mascot_corner,
            "accent_stickers": accent_stickers,
            "palette": palette,
            "ocean_texture": ocean_texture,
            "paper_texture": paper_texture,
            "ribbon_style": ribbon_style,
            "transition": transition,
            "camera_style": camera_style,
            "map_tilt": map_tilt,
            "show_compass": show_compass,
        }
        sig = signature_of(plan)
        if sig not in used_sigs:
            plan["signature"] = sig
            return plan
        seed += 1
        rng = random.Random(seed)
    raise RuntimeError("Could not find unique plan")


def apply_plan_to_storyboard(sb: dict, plan: dict) -> dict:
    sb = json.loads(json.dumps(sb))
    sb["style_plan"] = plan
    return sb


def cmd_plan(args):
    sb_path = Path(args.storyboard)
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    if getattr(args, "theme", None):
        if args.theme not in CARTO_PALETTES:
            raise SystemExit(f"Unknown theme '{args.theme}'. Available: {', '.join(CARTO_PALETTES.keys())}")
        sb["theme"] = args.theme
    hist_path = Path(args.history) if args.history else DEFAULT_HISTORY
    history = load_history(hist_path)
    plan = plan_style(sb, history, seed=args.seed)
    sb_out = apply_plan_to_storyboard(sb, plan)
    out_path = Path(args.out) if args.out else sb_path
    out_path.write_text(json.dumps(sb_out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.no_record:
        append_history(hist_path, {
            "slug": sb.get("slug", sb_path.parent.name),
            **{k: plan[k] for k in ("signature", "region", "route_style", "vehicle", "mascot", "mascot_corner", "palette", "ocean_texture", "paper_texture", "ribbon_style", "transition", "camera_style", "planned_at")},
        })
    print(f"Planned style [{plan['signature']}] -> {out_path}")
    print(f"  Bối cảnh bản đồ : region={plan['region']}, route={plan['route_style']}, tilt={plan['map_tilt']}°")
    print(f"  Đồ vật/Sticker  : vehicle={plan['vehicle']}, mascot={plan['mascot']} ({plan['mascot_corner']}), extras={plan['accent_stickers']}")
    print(f"  Background      : palette={plan['palette']}, ocean={plan['ocean_texture']}, paper={plan['paper_texture']}, ribbon={plan['ribbon_style']}")
    print(f"  Transition      : {plan['transition']}")
    print(f"  Camera          : {plan['camera_style']}")


def cmd_show(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    print(json.dumps(sb.get("style_plan", {}), indent=2, ensure_ascii=False))


def cmd_history(args):
    hist_path = Path(args.history) if args.history else DEFAULT_HISTORY
    hist = load_history(hist_path)
    print(f"History ({len(hist)} renders):")
    for i, h in enumerate(hist[-20:], 1):
        print(f"  {i:3d}. [{h.get('signature')}] reg={h.get('region')} pal={h.get('palette')} veh={h.get('vehicle')} tr={h.get('transition')} cam={h.get('camera_style')}")


def cmd_verify(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    runs = args.runs
    history = []
    sigs = set()
    axes = ("region", "vehicle", "mascot", "palette", "transition", "camera_style")
    consec = {k: 0 for k in axes}
    distinct = {k: set() for k in ("region", "route_style", "vehicle", "mascot", "palette", "ocean_texture", "paper_texture", "transition", "camera_style")}
    for i in range(runs):
        plan = plan_style(sb, history, seed=20000 + i * 41)
        sig = plan["signature"]
        assert sig not in sigs, f"Duplicate signature at run {i}"
        sigs.add(sig)
        if history:
            prev = history[-1]
            for ax in axes:
                if ax == "region" and sb.get("lock_region"):
                    continue
                if plan[ax] == prev[ax]:
                    consec[ax] += 1
        for k in distinct:
            distinct[k].add(plan[k])
        history.append(plan)
    print(f"VERIFIED {len(sigs)}/{runs} UNIQUE VIDEOS (0 duplicates)")
    for k, s in distinct.items():
        print(f"  Distinct {k:14s}: {len(s)}")
    print(f"  Consecutive repeats   : {consec}")
    assert all(v == 0 for v in consec.values()), f"Consecutive repeat detected: {consec}"
    print("PASS: All 5 axes vary cleanly with 0 consecutive repeats.")


def main():
    p = argparse.ArgumentParser(description="Illustrated Geo Route diversity planner")
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("plan")
    sp.add_argument("storyboard")
    sp.add_argument("--out")
    sp.add_argument("--seed", type=int, default=None)
    sp.add_argument("--theme", help="Lock a specific cartography color theme")
    sp.add_argument("--history")
    sp.add_argument("--no-record", action="store_true")
    sp.set_defaults(func=cmd_plan)
    st = sub.add_parser("themes", help="List available cartography themes")
    st.set_defaults(func=lambda _a: print("\n".join(CARTO_PALETTES.keys())))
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
