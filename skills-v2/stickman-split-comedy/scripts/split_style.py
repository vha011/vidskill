#!/usr/bin/env python3
"""Stickman Split Comedy — anti-repeat diversity planner (100+ unique videos).

Guarantees that generating 100 videos (even from the exact same script) varies
all 5 creative axes:
  1. setting_pair   (bối cảnh phòng/không gian cho từng nhóm nhân vật)
  2. prop_bundle    (đồ vật cầm tay + đồ trang trí phòng)
  3. background     (bảng màu, hoạ tiết tường, ánh sáng thời điểm trong ngày, kiểu banner)
  4. transition     (kiểu chuyển cảnh giữa các bối cảnh)
  5. camera         (góc máy, framing, nhịp zoom, lật ngang sân khấu)

CLI:
  python3 split_style.py plan <storyboard.json> [--seed N] [--history path]
  python3 split_style.py show <storyboard.json>
  python3 split_style.py history [--history path]
  python3 split_style.py verify --runs 100 <storyboard.json>
"""
import argparse
import hashlib
import itertools
import json
import random
from datetime import datetime, timezone
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_HISTORY = SKILL_DIR / ".render-history.jsonl"

ROOMS = [
    "living_room", "bedroom", "cafe_booth", "office_cubicle",
    "kitchen_island", "balcony_night", "car_interior", "restaurant_table",
    "gym_corner", "hospital_wait", "barbershop", "rooftop_bar",
]

HAND_PROPS = [
    "smartphone", "coffee_mug", "boba_cup", "wine_glass",
    "remote_control", "newspaper", "laptop", "bouquet",
    "shopping_bag", "clipboard", "dumbbell", "car_keys",
]

ROOM_PROPS = [
    "potted_monstera", "floor_lamp", "table_lamp", "wall_gallery",
    "bookshelf", "neon_sign", "wall_clock", "patterned_rug",
    "ceiling_pendant", "cat_sleeping", "mirror_oval", "hanging_plant",
]

PALETTES = {
    "warm_sage": {
        "wall": "#C6D3BC", "wall_shadow": "#A9BA9E", "floor": "#C88B63", "floor_dark": "#9E6644",
        "accent": "#3C8E8A", "accent2": "#E78C61", "wood": "#A56B46", "bed": "#3C4952",
        "blanket": "#C89552", "blanket_alt": "#DFC092", "sub_hi": "#FF9A2E", "banner_bg": "#151618",
        "banner_fg": "#FFFFFF", "ink": "#1C1A18",
    },
    "cozy_amber": {
        "wall": "#E8D2B5", "wall_shadow": "#CEB18D", "floor": "#9E6B47", "floor_dark": "#7B4F32",
        "accent": "#C95D42", "accent2": "#E0A44B", "wood": "#7C4D30", "bed": "#47373B",
        "blanket": "#B85D43", "blanket_alt": "#E7C699", "sub_hi": "#FFD147", "banner_bg": "#1B1615",
        "banner_fg": "#FFF8EE", "ink": "#1E1714",
    },
    "pastel_peach": {
        "wall": "#EAC6B5", "wall_shadow": "#D4A592", "floor": "#B67D59", "floor_dark": "#8F5D40",
        "accent": "#4D7C8A", "accent2": "#E26D5A", "wood": "#9B6242", "bed": "#3B4A59",
        "blanket": "#D98A6C", "blanket_alt": "#F2D8C4", "sub_hi": "#FFE156", "banner_bg": "#191519",
        "banner_fg": "#FFFFFF", "ink": "#1B181A",
    },
    "midnight_teal": {
        "wall": "#314957", "wall_shadow": "#233642", "floor": "#4D3B36", "floor_dark": "#362824",
        "accent": "#E89B4F", "accent2": "#5EC2B7", "wood": "#6C4C3A", "bed": "#1E2B36",
        "blanket": "#4A7C89", "blanket_alt": "#A9CDD1", "sub_hi": "#5EEAD4", "banner_bg": "#0C1117",
        "banner_fg": "#F1F5F9", "ink": "#11161C",
    },
    "nordic_cream": {
        "wall": "#EAE6DC", "wall_shadow": "#D1CBBF", "floor": "#C7A683", "floor_dark": "#A48461",
        "accent": "#4E6E81", "accent2": "#D97B59", "wood": "#8F6B4E", "bed": "#3D4854",
        "blanket": "#7393A7", "blanket_alt": "#DFD9CC", "sub_hi": "#FF8C42", "banner_bg": "#1C1D20",
        "banner_fg": "#FFFFFF", "ink": "#1B1B1D",
    },
    "terracotta_sun": {
        "wall": "#DFB095", "wall_shadow": "#C59074", "floor": "#A36449", "floor_dark": "#7F4A34",
        "accent": "#2E6F6E", "accent2": "#EAB543", "wood": "#7A4832", "bed": "#3F353A",
        "blanket": "#C86D51", "blanket_alt": "#EED3B7", "sub_hi": "#FFE066", "banner_bg": "#1F1512",
        "banner_fg": "#FFF8F0", "ink": "#1D1512",
    },
    "lavender_dusk": {
        "wall": "#C7C2DC", "wall_shadow": "#ABA4C5", "floor": "#8C6D62", "floor_dark": "#6B5047",
        "accent": "#5A5D8F", "accent2": "#E58E7B", "wood": "#755548", "bed": "#2E2E4A",
        "blanket": "#8E84B8", "blanket_alt": "#DEDAF0", "sub_hi": "#FFB74D", "banner_bg": "#171424",
        "banner_fg": "#FFFFFF", "ink": "#181524",
    },
    "cafe_espresso": {
        "wall": "#C9B49B", "wall_shadow": "#AF967A", "floor": "#6F4E37", "floor_dark": "#523826",
        "accent": "#3C6E58", "accent2": "#D48842", "wood": "#5D3E2B", "bed": "#352822",
        "blanket": "#A36B42", "blanket_alt": "#DFCBAE", "sub_hi": "#FFB347", "banner_bg": "#1A130F",
        "banner_fg": "#FFF6EA", "ink": "#19130F",
    },
    "mint_retro": {
        "wall": "#B8D8CE", "wall_shadow": "#97BFB3", "floor": "#C9966D", "floor_dark": "#A4724E",
        "accent": "#D96652", "accent2": "#F0B956", "wood": "#9B6846", "bed": "#2F4850",
        "blanket": "#55948B", "blanket_alt": "#DCEEE8", "sub_hi": "#FF9F1C", "banner_bg": "#141D1D",
        "banner_fg": "#FFFFFF", "ink": "#162020",
    },
    "rose_studio": {
        "wall": "#E3C5CB", "wall_shadow": "#CAA4AC", "floor": "#AD7E69", "floor_dark": "#875D4B",
        "accent": "#3E6B7E", "accent2": "#D66B6B", "wood": "#845848", "bed": "#45333B",
        "blanket": "#C47D89", "blanket_alt": "#F2DDE1", "sub_hi": "#FFD166", "banner_bg": "#1D1418",
        "banner_fg": "#FFFFFF", "ink": "#1E1518",
    },
    "sunset_coral": {
        "wall": "#F7C5A8", "wall_shadow": "#E5A584", "floor": "#9E5A49", "floor_dark": "#783E31",
        "accent": "#1E6F78", "accent2": "#FF6B6B", "wood": "#844838", "bed": "#2A3D4D",
        "blanket": "#F27D66", "blanket_alt": "#FFE4CF", "sub_hi": "#FFE64D", "banner_bg": "#1B1218",
        "banner_fg": "#FFF8F2", "ink": "#1B1416",
    },
    "matcha_latte": {
        "wall": "#D4E0B8", "wall_shadow": "#B7C894", "floor": "#B6885E", "floor_dark": "#8C6340",
        "accent": "#3B6E52", "accent2": "#E79E52", "wood": "#8E603B", "bed": "#2E4037",
        "blanket": "#6E9A68", "blanket_alt": "#EEF2DE", "sub_hi": "#FFB703", "banner_bg": "#152119",
        "banner_fg": "#F7FAF0", "ink": "#162018",
    },
    "cyber_violet": {
        "wall": "#382E5C", "wall_shadow": "#271F45", "floor": "#2E2538", "floor_dark": "#1E1726",
        "accent": "#FF4D8D", "accent2": "#3CF2E0", "wood": "#533E68", "bed": "#1B1730",
        "blanket": "#7B52C7", "blanket_alt": "#D9CEFF", "sub_hi": "#3CF2E0", "banner_bg": "#100B22",
        "banner_fg": "#FFFFFF", "ink": "#120E20",
    },
    "ocean_breeze": {
        "wall": "#BCE0EE", "wall_shadow": "#97C8DB", "floor": "#C49A6C", "floor_dark": "#9B744B",
        "accent": "#1D5B79", "accent2": "#F28F3B", "wood": "#946A44", "bed": "#204054",
        "blanket": "#3B8EA5", "blanket_alt": "#E2F4FA", "sub_hi": "#FFD13B", "banner_bg": "#0F2230",
        "banner_fg": "#FFFFFF", "ink": "#13222E",
    },
    "honey_mustard": {
        "wall": "#F2DC9B", "wall_shadow": "#DBC078", "floor": "#9E6642", "floor_dark": "#78492C",
        "accent": "#2E5E59", "accent2": "#D95D39", "wood": "#7F4D2F", "bed": "#333A3F",
        "blanket": "#D68A2E", "blanket_alt": "#FBF0CF", "sub_hi": "#FF6B35", "banner_bg": "#1E170F",
        "banner_fg": "#FFF9EB", "ink": "#1D160E",
    },
    "sakura_milk": {
        "wall": "#F7DCE2", "wall_shadow": "#E2BCC5", "floor": "#C4927B", "floor_dark": "#9C6E5A",
        "accent": "#5B6D92", "accent2": "#F06E8B", "wood": "#9B6D5B", "bed": "#3B384D",
        "blanket": "#EB8CA3", "blanket_alt": "#FFF0F4", "sub_hi": "#FFD447", "banner_bg": "#21141C",
        "banner_fg": "#FFFFFF", "ink": "#20151B",
    },
    "retro_teal_pop": {
        "wall": "#8FD3C9", "wall_shadow": "#6BB8AD", "floor": "#CC7D51", "floor_dark": "#A15C38",
        "accent": "#E64C4C", "accent2": "#FFCA3A", "wood": "#9A5A3A", "bed": "#1E3F44",
        "blanket": "#2A7F82", "blanket_alt": "#DFF6F2", "sub_hi": "#FFE14D", "banner_bg": "#122124",
        "banner_fg": "#FFFFFF", "ink": "#132022",
    },
    "espresso_gold": {
        "wall": "#4A3A32", "wall_shadow": "#362923", "floor": "#2E231E", "floor_dark": "#1E1613",
        "accent": "#E0A646", "accent2": "#D96B43", "wood": "#6B4A35", "bed": "#251C19",
        "blanket": "#A87438", "blanket_alt": "#EBD6B3", "sub_hi": "#FFD15C", "banner_bg": "#120D0A",
        "banner_fg": "#FFF4E0", "ink": "#140E0C",
    },
}

WALL_PATTERNS = [
    "gallery_frames", "wainscot_stripe", "brick_accent",
    "arched_niche", "wood_slats", "botanical_dots",
]
DAY_MOODS = ["morning_sun", "golden_hour", "overcast_soft", "night_city"]
BANNER_STYLES = [
    "pill_dark", "ribbon_tape", "comic_burst",
    "neon_bar", "clean_card", "polaroid_strip",
]
TRANSITIONS = [
    "hard_cut", "whip_pan_h", "whip_pan_v", "zoom_punch",
    "split_reveal", "iris_pop", "flash_cut", "slide_push",
]
CAMERA_PACKS = [
    "classic_shot_reverse", "tight_reaction_punch", "slow_push_drama",
    "dynamic_dutch_beat", "wide_to_tight_escalate", "split_peek_combo",
    "over_shoulder_bias", "bouncy_sitcom_zoom",
]
CAMERA_ANGLES = [
    "medium_wide", "medium_closeup", "tight_reaction", "dutch_tilt_subtle",
    "over_shoulder_bias", "low_hero_angle", "slow_push_in", "pull_back_reveal",
]
OUTFIT_COLORS = [
    "#8E8349", "#1E1F24", "#46689E", "#B65446", "#3E7D6A",
    "#7A528C", "#C77D3A", "#546573", "#AD4B6B", "#4B7B42",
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
        "rooms": plan["rooms"],
        "hand_props": plan["hand_props"],
        "room_props": plan["room_props"],
        "palette": plan["palette"],
        "wall_pattern": plan["wall_pattern"],
        "day_mood": plan["day_mood"],
        "banner_style": plan["banner_style"],
        "transition": plan["transition"],
        "secondary_transition": plan["secondary_transition"],
        "camera_pack": plan["camera_pack"],
        "shot_angles": plan["shot_angles"],
        "flip_rooms": plan["flip_rooms"],
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def plan_style(storyboard: dict, history: list[dict], seed: int | None = None) -> dict:
    forced_theme = storyboard.get("theme")
    if seed is None:
        seed = random.SystemRandom().randint(1, 2**31 - 1)
    rng = random.Random(seed)

    shots = storyboard.get("shots", [])
    loc_keys = []
    for s in shots:
        loc = s.get("location", "A")
        if loc not in loc_keys:
            loc_keys.append(loc)
    if not loc_keys:
        loc_keys = ["A", "B"]

    used_sigs = {h.get("signature") for h in history if h.get("signature")}
    last = history[-1] if history else {}

    counts = {
        "palette": {}, "wall_pattern": {}, "day_mood": {}, "banner_style": {},
        "transition": {}, "camera_pack": {}, "room_pair": {}, "hand_prop": {},
    }
    for h in history:
        for k in ("palette", "wall_pattern", "day_mood", "banner_style", "transition", "camera_pack"):
            v = h.get(k)
            if v:
                counts[k][v] = counts[k].get(v, 0) + 1
        rp = tuple(h.get("rooms", {}).values())
        if rp:
            counts["room_pair"][rp] = counts["room_pair"].get(rp, 0) + 1
        for hp in h.get("hand_props", {}).values():
            counts["hand_prop"][hp] = counts["hand_prop"].get(hp, 0) + 1

    last_rooms = tuple(last.get("rooms", {}).values()) if last else ()
    room_combos = list(itertools.permutations(ROOMS, min(len(loc_keys), 3)))

    for attempt in range(400):
        if attempt < 80:
            picked_rooms = _pick_least_used(room_combos, counts["room_pair"], last_rooms, rng)
        else:
            picked_rooms = tuple(rng.sample(ROOMS, len(loc_keys)))
        rooms_map = {loc_keys[i]: picked_rooms[i % len(picked_rooms)] for i in range(len(loc_keys))}

        hand_props_map = {}
        room_props_map = {}
        used_hp = set()
        for loc in loc_keys:
            hp = _pick_least_used(
                HAND_PROPS, counts["hand_prop"],
                last.get("hand_props", {}).get(loc), rng, exclude=used_hp,
            )
            hand_props_map[loc] = hp
            used_hp.add(hp)
            room_props_map[loc] = rng.sample(ROOM_PROPS, 3)

        if forced_theme and forced_theme in PALETTES:
            palette = forced_theme
        else:
            palette = _pick_least_used(list(PALETTES.keys()), counts["palette"], last.get("palette"), rng)
        wall_pattern = _pick_least_used(WALL_PATTERNS, counts["wall_pattern"], last.get("wall_pattern"), rng)
        day_mood = _pick_least_used(DAY_MOODS, counts["day_mood"], last.get("day_mood"), rng)
        banner_style = _pick_least_used(BANNER_STYLES, counts["banner_style"], last.get("banner_style"), rng)
        transition = _pick_least_used(TRANSITIONS, counts["transition"], last.get("transition"), rng)
        secondary_transition = rng.choice([t for t in TRANSITIONS if t != transition])
        camera_pack = _pick_least_used(CAMERA_PACKS, counts["camera_pack"], last.get("camera_pack"), rng)

        pack_pools = {
            "classic_shot_reverse": ["medium_wide", "medium_closeup", "slow_push_in"],
            "tight_reaction_punch": ["medium_closeup", "tight_reaction", "low_hero_angle"],
            "slow_push_drama": ["slow_push_in", "medium_wide", "tight_reaction"],
            "dynamic_dutch_beat": ["dutch_tilt_subtle", "medium_closeup", "over_shoulder_bias"],
            "wide_to_tight_escalate": ["medium_wide", "medium_closeup", "tight_reaction"],
            "split_peek_combo": ["over_shoulder_bias", "medium_wide", "pull_back_reveal"],
            "over_shoulder_bias": ["over_shoulder_bias", "medium_closeup", "low_hero_angle"],
            "bouncy_sitcom_zoom": ["medium_wide", "tight_reaction", "pull_back_reveal", "slow_push_in"],
        }
        pool = pack_pools[camera_pack]
        shot_angles = []
        for _ in shots:
            ang = rng.choice(pool)
            if shot_angles and ang == shot_angles[-1] and len(pool) > 1:
                ang = rng.choice([a for a in pool if a != shot_angles[-1]])
            shot_angles.append(ang)

        flip_rooms = {loc: bool(rng.randint(0, 1)) for loc in loc_keys}
        char_variants = {cid: {"outfit_color": rng.choice(OUTFIT_COLORS)} for cid in storyboard.get("characters", {})}

        plan = {
            "seed": seed,
            "planned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "rooms": rooms_map,
            "hand_props": hand_props_map,
            "room_props": room_props_map,
            "palette": palette,
            "wall_pattern": wall_pattern,
            "day_mood": day_mood,
            "banner_style": banner_style,
            "transition": transition,
            "secondary_transition": secondary_transition,
            "camera_pack": camera_pack,
            "shot_angles": shot_angles,
            "flip_rooms": flip_rooms,
            "char_variants": char_variants,
        }
        sig = signature_of(plan)
        if sig not in used_sigs:
            plan["signature"] = sig
            return plan
        seed += 1
        rng = random.Random(seed)
    raise RuntimeError("Exhausted attempts while searching for unique style plan")


def apply_plan_to_storyboard(sb: dict, plan: dict) -> dict:
    sb = json.loads(json.dumps(sb))
    sb["style_plan"] = plan
    for idx, shot in enumerate(sb.get("shots", [])):
        loc = shot.get("location", "A")
        shot["resolved_room"] = shot.get("room") or plan["rooms"].get(loc, "living_room")
        shot["resolved_hand_prop"] = shot.get("hand_prop") or plan["hand_props"].get(loc, "smartphone")
        shot["resolved_room_props"] = shot.get("room_props") or plan["room_props"].get(loc, ["potted_monstera", "table_lamp", "wall_gallery"])
        shot["resolved_camera"] = shot.get("camera") or (plan["shot_angles"][idx] if idx < len(plan["shot_angles"]) else "medium_wide")
        shot["resolved_flip"] = shot.get("flip") if "flip" in shot else plan["flip_rooms"].get(loc, False)
        if idx > 0:
            is_punch = shot.get("punchline", False)
            shot["resolved_transition"] = shot.get("transition") or (
                plan["secondary_transition"] if is_punch else plan["transition"]
            )
        else:
            shot["resolved_transition"] = "none"
    return sb


def cmd_plan(args):
    sb_path = Path(args.storyboard)
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    if getattr(args, "theme", None):
        if args.theme not in PALETTES:
            raise SystemExit(f"Unknown theme '{args.theme}'. Available: {', '.join(PALETTES.keys())}")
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
            "signature": plan["signature"],
            "rooms": plan["rooms"],
            "hand_props": plan["hand_props"],
            "palette": plan["palette"],
            "wall_pattern": plan["wall_pattern"],
            "day_mood": plan["day_mood"],
            "banner_style": plan["banner_style"],
            "transition": plan["transition"],
            "camera_pack": plan["camera_pack"],
            "planned_at": plan["planned_at"],
        })
    print(f"Planned style [{plan['signature']}] -> {out_path}")
    print(f"  Bối cảnh   : {plan['rooms']}")
    print(f"  Đồ vật     : hand={plan['hand_props']} | room={plan['room_props']}")
    print(f"  Background : palette={plan['palette']}, wall={plan['wall_pattern']}, mood={plan['day_mood']}, banner={plan['banner_style']}")
    print(f"  Transition : primary={plan['transition']}, punch={plan['secondary_transition']}")
    print(f"  Camera     : pack={plan['camera_pack']}, flips={plan['flip_rooms']}")


def cmd_show(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    plan = sb.get("style_plan")
    if not plan:
        print("No style_plan yet. Run: split_style.py plan <storyboard.json>")
        return
    print(json.dumps(plan, indent=2, ensure_ascii=False))


def cmd_history(args):
    hist_path = Path(args.history) if args.history else DEFAULT_HISTORY
    hist = load_history(hist_path)
    print(f"History ({len(hist)} renders) at {hist_path}:")
    for i, h in enumerate(hist[-20:], 1):
        print(f"  {i:3d}. [{h.get('signature')}] rooms={h.get('rooms')} pal={h.get('palette')} tr={h.get('transition')} cam={h.get('camera_pack')}")


def cmd_verify(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    runs = args.runs
    history = []
    sigs = set()
    consec_axis_same = {"rooms": 0, "palette": 0, "transition": 0, "camera_pack": 0}
    distinct = {
        "rooms": set(), "hand_props": set(), "palette": set(), "wall_pattern": set(),
        "day_mood": set(), "banner_style": set(), "transition": set(), "camera_pack": set(),
    }
    for i in range(runs):
        plan = plan_style(sb, history, seed=10000 + i * 37)
        sig = plan["signature"]
        assert sig not in sigs, f"Duplicate signature on run {i}: {sig}"
        sigs.add(sig)
        if history:
            prev = history[-1]
            if tuple(plan["rooms"].values()) == tuple(prev["rooms"].values()):
                consec_axis_same["rooms"] += 1
            for ax in ("palette", "transition", "camera_pack"):
                if plan[ax] == prev[ax]:
                    consec_axis_same[ax] += 1
        distinct["rooms"].add(tuple(plan["rooms"].values()))
        distinct["hand_props"].add(tuple(plan["hand_props"].values()))
        for ax in ("palette", "wall_pattern", "day_mood", "banner_style", "transition", "camera_pack"):
            distinct[ax].add(plan[ax])
        history.append(plan)

    print(f"VERIFIED {len(sigs)}/{runs} UNIQUE VIDEOS (0 duplicates)")
    print(f"  Distinct room pairs  : {len(distinct['rooms'])}")
    print(f"  Distinct hand props  : {len(distinct['hand_props'])}")
    print(f"  Distinct palettes    : {len(distinct['palette'])}/{len(PALETTES)}")
    print(f"  Distinct wall styles : {len(distinct['wall_pattern'])}/{len(WALL_PATTERNS)}")
    print(f"  Distinct day moods   : {len(distinct['day_mood'])}/{len(DAY_MOODS)}")
    print(f"  Distinct banners     : {len(distinct['banner_style'])}/{len(BANNER_STYLES)}")
    print(f"  Distinct transitions : {len(distinct['transition'])}/{len(TRANSITIONS)}")
    print(f"  Distinct cameras     : {len(distinct['camera_pack'])}/{len(CAMERA_PACKS)}")
    print(f"  Consecutive repeats  : {consec_axis_same}")
    assert all(v == 0 for v in consec_axis_same.values()), f"Consecutive axis repeat: {consec_axis_same}"
    print("PASS: All 5 axes vary cleanly with 0 consecutive repeats.")


def main():
    p = argparse.ArgumentParser(description="Stickman Split Comedy diversity planner")
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("plan")
    sp.add_argument("storyboard")
    sp.add_argument("--out")
    sp.add_argument("--seed", type=int, default=None)
    sp.add_argument("--theme", help="Lock a specific color theme palette")
    sp.add_argument("--history")
    sp.add_argument("--no-record", action="store_true")
    sp.set_defaults(func=cmd_plan)

    st = sub.add_parser("themes", help="List available color themes")
    st.set_defaults(func=lambda _a: print("\n".join(PALETTES.keys())))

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
