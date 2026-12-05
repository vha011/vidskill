#!/usr/bin/env python3
"""Unified multi-axis anti-repetition & variation planner for Vidskill Studio.

Design principles (learned from the repo's best native engines):
1. NEVER overwrite or downgrade presets with superior native planners — invoke
   their own native `plan_style` / pools directly (blueprint_style, split_style,
   stagepan_style, georoute_style, finpath_style, build_dossier, build_chronicle,
   build_geomap, cards).
2. Store persistent history in %APPDATA%/app.vidskill.studio/variation_history
   (via VIDSKILL_VARIATION_DIR) so history survives bundled/ rebuilds and works
   when projects live in OUTPUT/ instead of herk-edit-kit/video-projects/.
3. Apply the same multi-axis least-used + avoid-last + signature-dedupe engine
   (from blueprint_style.py) to:
   - Universal Story Spine (10 angles x 6 hooks x 4 pacings x 6 intent arcs = 1,440)
     for ALL 13 topic presets so even identical topics produce distinct narratives.
   - Tier 3 presets (pro-editorial, pro-geobrief, pro-geostory, chibi) that lack
     a native planner.
4. Respect user-pinned themes (`keep` rule): when user picks a theme explicitly,
   keep it and still rotate all other axes (setting, camera, transitions, layout,
   and story spine).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Persistent history directory
# ---------------------------------------------------------------------------

def history_dir() -> Path:
    env = (os.environ.get("VIDSKILL_VARIATION_DIR") or "").strip()
    if env:
        p = Path(env)
    elif os.name == "nt" and os.environ.get("APPDATA"):
        p = Path(os.environ["APPDATA"]) / "app.vidskill.studio" / "variation_history"
    else:
        p = Path.home() / ".vidskill" / "variation_history"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    out: list[dict] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
    except Exception:
        return out
    return out


def _append_jsonl(path: Path, entry: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _skills_root() -> Path:
    # scripts -> _shared -> skills-v2
    return Path(__file__).resolve().parents[2]


def _preset_file(preset_id: str, rel: str) -> Path:
    """Tìm file trong thư mục preset: ưu tiên cây skills-v2 hiện tại (bundled-staging /
    target/release/bundled), dự phòng sang VIDSKILL_ROOT/skills-v2 và repo gốc."""
    cands = [_skills_root() / preset_id / rel]
    env_root = (os.environ.get("VIDSKILL_ROOT") or "").strip()
    if env_root:
        cands.append(Path(env_root) / "skills-v2" / preset_id / rel)
    # Nếu đang chạy trực tiếp từ studio-app/bundled/skills-v2/... thì thử repo gốc
    here = Path(__file__).resolve()
    for anc in here.parents:
        cands.append(anc / "skills-v2" / preset_id / rel)
    for c in cands:
        if c.is_file():
            return c
    return cands[0]


def _load_module(name: str, file_path: Path):
    if not file_path.is_file():
        return None
    parent = str(file_path.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    spec = importlib.util.spec_from_file_location(name, str(file_path))
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Core least-used multi-axis selector (learned from blueprint_style.py)
# ---------------------------------------------------------------------------

def pick_least(vals: list[Any], counts: dict, rng: random.Random, avoid: set | tuple = ()) -> Any:
    pool = [v for v in vals if v not in avoid] or list(vals)
    lo = min(counts.get(v, 0) for v in pool)
    return rng.choice([v for v in pool if counts.get(v, 0) == lo])


def plan_axes(
    axes_map: dict[str, list[Any]],
    key_axes: tuple[str, ...],
    history: list[dict],
    rng: random.Random,
    keep: dict[str, Any] | None = None,
    max_attempts: int = 200,
) -> dict[str, Any]:
    keep = keep or {}
    used_sigs = {tuple(h.get(a) for a in key_axes) for h in history}
    last = history[-1] if history else {}
    picked: dict[str, Any] = {}
    for attempt in range(max_attempts):
        cand: dict[str, Any] = {}
        for ax, vals in axes_map.items():
            if ax in keep and keep[ax] in vals:
                cand[ax] = keep[ax]
                continue
            counts: dict[Any, int] = {}
            if attempt <= 60:
                for h in history:
                    v = h.get(ax)
                    counts[v] = counts.get(v, 0) + 1
            avoid = {last.get(ax)} if last.get(ax) in vals and len(vals) > 1 else set()
            cand[ax] = pick_least(vals, counts, rng, avoid=avoid)
        sig = tuple(cand[a] for a in key_axes)
        picked = cand
        if sig not in used_sigs:
            break
    return picked


# ---------------------------------------------------------------------------
# Layer A: Universal Narrative & Storytelling Spine (10 x 6 x 4 x 6 = 1,440)
# ---------------------------------------------------------------------------

STORY_ANGLES: dict[str, str] = {
    "data_shock": "Mở bằng một con số gây chấn động rồi bóc tách nguyên nhân đằng sau con số đó",
    "reverse_investigation": "Đi ngược từ hệ quả thực tế hiện tại rồi lần ngược dấu vết tìm nguyên nhân gốc",
    "head_to_head": "Đặt 2 phe / 2 kịch bản / 2 mô hình đối lập nhau để làm nổi bật điểm quyết định",
    "insider_story": "Kể qua góc nhìn một người trong cuộc cụ thể (doanh nghiệp, nhà đầu tư, kỹ sư, người tiêu dùng)",
    "myth_busting": "Nêu một lầm tưởng phổ biến của số đông rồi dùng dẫn chứng thực tế lật ngược hoàn toàn",
    "money_trail": "Lần theo dòng tiền: ai đang trả tiền, tiền chảy đi đâu, và ai thực sự hưởng lợi lớn nhất",
    "timeline_evolution": "Đi theo chuỗi bước ngoặt thời gian từ quá khứ đến hiện tại để thấy quy luật lặp lại",
    "mechanism_anatomy": "Giải phẫu cơ chế vận hành bên trong từng mắt xích như một cỗ máy",
    "future_scenarios": "Phân tích 2–3 kịch bản có thể xảy ra sắp tới và điều kiện kích hoạt từng kịch bản",
    "hidden_cost": "Vạch trần cái giá ẩn / rủi ro ít người nhắc tới đằng sau bề nổi hào nhoáng",
}

HOOK_STYLES: dict[str, str] = {
    "paradox_question": "Mở đầu bằng một câu hỏi nghịch lý khiến người xem khựng lại suy nghĩ",
    "shocking_stat": "Đập thẳng một con số/tỷ lệ cực đoan ngay trong 2 giây đầu tiên",
    "vivid_contrast": "Đặt hai hình ảnh/thực tế trái ngược cực mạnh cạnh nhau ngay cảnh đầu",
    "bold_claim": "Đưa ra một nhận định táo bạo đi ngược số đông rồi chứng minh ngay sau đó",
    "direct_warning": "Cảnh báo trực diện điều người xem sắp bỏ lỡ hoặc sắp bị ảnh hưởng trực tiếp",
    "micro_case": "Mở bằng một tình huống đời thực siêu cụ thể rồi phóng rộng ra bức tranh lớn",
}

PACING_MODES: dict[str, str] = {
    "fast_punchy": "Nhịp cắt nhanh, câu ngắn gọn dứt khoát, đổi góc nhìn liên tục",
    "deep_layered": "Đi sâu theo từng tầng lập luận, xây bằng chứng chắc chắn trước khi chốt",
    "dialogue_qa": "Dẫn dắt theo nhịp hỏi–đáp liên tục như đang trò chuyện giải mã cùng người xem",
    "twist_escalation": "Tăng dần kịch tính và tạo cú bẻ lái bất ngờ (twist) ở giữa video",
}

INTENT_ARCS: dict[str, list[str]] = {
    "classic_explainer": ["hook", "stat", "compare", "chart", "list", "outro"],
    "investigative_arc": ["hook", "question", "document", "map", "stat", "outro"],
    "story_driven_arc": ["hook", "character", "story", "compare", "document", "outro"],
    "data_first_arc": ["hook", "chart", "stat", "map", "compare", "outro"],
    "chronicle_arc": ["hook", "map", "story", "chart", "list", "outro"],
    "debate_arc": ["hook", "compare", "question", "document", "stat", "outro"],
}

STORY_AXES = {
    "angle": list(STORY_ANGLES.keys()),
    "hook_style": list(HOOK_STYLES.keys()),
    "pacing": list(PACING_MODES.keys()),
    "intent_arc": list(INTENT_ARCS.keys()),
}
STORY_KEY_AXES = ("angle", "hook_style", "pacing", "intent_arc")


def plan_story_spine(preset_id: str, slug: str, topic: str) -> dict[str, Any]:
    hpath = history_dir() / f"{preset_id}.story.jsonl"
    hist = _load_jsonl(hpath)
    seed = int(hashlib.sha256(f"{preset_id}|{slug}|{time.time_ns()}|{len(hist)}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)
    picked = plan_axes(STORY_AXES, STORY_KEY_AXES, hist, rng)
    picked["seed"] = seed
    picked["intents"] = INTENT_ARCS[picked["intent_arc"]]
    picked["ts"] = datetime.now(timezone.utc).isoformat()
    picked["slug"] = slug
    picked["topic"] = topic[:120]
    _append_jsonl(hpath, picked)
    return picked


# ---------------------------------------------------------------------------
# Layer B: Preset-specific visual / setting / camera / layout planners
# ---------------------------------------------------------------------------

def _plan_dossier_visual(intents: list[str], req_theme: str, rng: random.Random, hist: list[dict]) -> dict[str, Any]:
    mod = _load_module("vp_dossier", _preset_file("explained-history-dossier", "engine/build_dossier.py"))
    if not mod:
        return {}
    axes = {
        "theme": list(mod.THEMES.keys()),
        "chrome": list(mod.CHROMES.keys()),
        "texture": list(mod.TEXTURES.keys()),
        "font_pack": list(mod.FONT_PACKS.keys()),
        "photo_style": list(mod.PHOTO_STYLES.keys()),
    }
    keep = {"theme": req_theme} if req_theme in mod.THEMES else {}
    shell = plan_axes(axes, ("theme", "chrome", "texture", "font_pack", "photo_style"), hist, rng, keep=keep)
    used_here: set[str] = set()
    prev_geom = None
    lay_counts: dict[str, int] = {}
    for h in hist:
        for l in h.get("layouts") or []:
            lay_counts[l] = lay_counts.get(l, 0) + 1
    beats = []
    for i, intent in enumerate(intents, 1):
        cands = [k for k, m in mod.LAYOUTS.items() if m.get("intent") == intent] or list(mod.LAYOUTS.keys())
        strict = [k for k in cands if k not in used_here and mod.LAYOUTS[k].get("geometry") != prev_geom]
        pool = strict or [k for k in cands if mod.LAYOUTS[k].get("geometry") != prev_geom] or cands
        chosen = pick_least(pool, lay_counts, rng)
        used_here.add(chosen)
        prev_geom = mod.LAYOUTS[chosen].get("geometry")
        variant = rng.choice(mod.LAYOUTS[chosen].get("variants") or ["default"])
        beats.append({"beat": i, "intent": intent, "layout": chosen, "variant": variant})
    return {**shell, "layouts": [b["layout"] for b in beats], "beats": beats}


def _plan_chronicle_visual(intents: list[str], req_theme: str, rng: random.Random, hist: list[dict]) -> dict[str, Any]:
    mod = _load_module("vp_chronicle", _preset_file("explained-history-chronicle", "engine/build_chronicle.py"))
    if not mod:
        return {}
    axes = {"theme": list(mod.THEME_DESCS.keys())}
    keep = {"theme": req_theme} if req_theme in mod.THEME_DESCS else {}
    shell = plan_axes(axes, ("theme",), hist, rng, keep=keep)
    used_here: set[str] = set()
    prev_geo = None
    light_streak = 0
    lay_counts: dict[str, int] = {}
    for h in hist:
        for l in h.get("layouts") or []:
            lay_counts[l] = lay_counts.get(l, 0) + 1
    pages = []
    for i, intent in enumerate(intents, 1):
        pool = [lid for lid, m in mod.LAYOUTS.items() if intent in (m.get("intents") or ())] or list(mod.LAYOUTS.keys())
        scored = []
        for lid in pool:
            m = mod.LAYOUTS[lid]
            in_vid = 1 if lid in used_here else 0
            same_geo = 1 if (prev_geo and m.get("geo") == prev_geo) else 0
            tone_pen = 1 if (light_streak >= 3 and m.get("tone") == "light") else 0
            scored.append(((in_vid, same_geo, tone_pen, lay_counts.get(lid, 0), rng.random()), lid, m))
        scored.sort(key=lambda x: x[0])
        _, chosen, m = scored[0]
        used_here.add(chosen)
        prev_geo = m.get("geo")
        light_streak = light_streak + 1 if m.get("tone") == "light" else 0
        pages.append({"page": i, "intent": intent, "layout": chosen, "tone": m.get("tone", "")})
    return {**shell, "layouts": [p["layout"] for p in pages], "pages": pages}


def _plan_geomap_visual(intents: list[str], req_theme: str, rng: random.Random, hist: list[dict]) -> dict[str, Any]:
    mod = _load_module("vp_geomap", _preset_file("explained-geo-map", "engine/build_geomap.py"))
    if not mod:
        return {}
    axes = {"theme": list(mod.THEMES.keys())}
    keep = {"theme": req_theme} if req_theme in mod.THEMES else {}
    shell = plan_axes(axes, ("theme",), hist, rng, keep=keep)
    lay_counts: dict[str, int] = {}
    for h in hist:
        for l in h.get("layouts") or []:
            lay_counts[l] = lay_counts.get(l, 0) + 1
    prev_geom = None
    beats = []
    for i, intent in enumerate(intents, 1):
        cands = [k for k, v in mod.LAYOUTS.items() if v.get("intent") == intent and v.get("geom") != prev_geom]
        pool = cands or [k for k, v in mod.LAYOUTS.items() if v.get("geom") != prev_geom] or list(mod.LAYOUTS.keys())
        chosen = pick_least(pool, lay_counts, rng)
        lay_counts[chosen] = lay_counts.get(chosen, 0) + 1
        prev_geom = mod.LAYOUTS[chosen].get("geom")
        beats.append({"beat": i, "intent": intent, "layout": chosen})
    return {**shell, "layouts": [b["layout"] for b in beats], "beats": beats}


def _plan_vox_visual(intents: list[str], req_theme: str, rng: random.Random, hist: list[dict], kit_dir: str | None) -> dict[str, Any]:
    mod = _load_module("vp_cards", Path(__file__).resolve().parent / "cards.py")
    if not mod or not kit_dir:
        return {}
    try:
        _, cards = mod.load_style(kit_dir, "vox-explainer")
    except Exception:
        return {}
    axes = {"theme": list(mod.THEMES.keys())}
    keep = {"theme": req_theme} if req_theme in mod.THEMES else {}
    shell = plan_axes(axes, ("theme",), hist, rng, keep=keep)
    card_counts: dict[str, int] = {}
    for h in hist:
        for cid in h.get("cards") or []:
            card_counts[cid] = card_counts.get(cid, 0) + 1
    used_in_video: set[str] = set()
    prev_geo = None
    beats = []
    for i, intent in enumerate(intents, 1):
        pool = [cid for cid in mod.INTENT_POOLS.get(intent, []) if cid in cards]
        if not pool:
            pool = [cid for cid, c in cards.items() if c.get("tier") == "tier1"]
        scored = []
        for cid in pool:
            geo = mod.card_geometry(cid, cards[cid])
            scored.append((
                (1 if cid in used_in_video else 0, 1 if (prev_geo and geo == prev_geo) else 0, card_counts.get(cid, 0), rng.random()),
                cid,
                geo,
            ))
        scored.sort(key=lambda x: x[0])
        _, chosen, geo = scored[0]
        used_in_video.add(chosen)
        prev_geo = geo
        variants = cards[chosen].get("variants") or []
        var = rng.choice(variants) if variants else None
        beats.append({"beat": i, "intent": intent, "card": chosen, "variant": var})
    return {**shell, "cards": [b["card"] for b in beats], "beats": beats}


def _plan_blueprint_visual(req_theme: str, rng: random.Random, hist: list[dict]) -> dict[str, Any]:
    palettes = [
        "cyanotype", "graphite", "diazo", "sepia", "ozalid",
        "nightops", "arctic", "teal", "carbon", "navy-gold",
    ]
    keep = {"theme": req_theme} if req_theme in palettes else {}
    shell = plan_axes({"theme": palettes}, ("theme",), hist, rng, keep=keep)
    return shell


def _plan_tier3_visual(preset_id: str, rng: random.Random, hist: list[dict]) -> dict[str, Any]:
    if preset_id == "pro-editorial-9x16":
        axes = {
            "opening_stage": ["satellite", "dark", "kraft", "wood"],
            "tone": ["lime", "red"],
            "beat_flow": [
                "hook_stat>news_highlight>chart_bar>policy_flow>stamp_doc",
                "hook_stat>cutout>chart_line>price_table>news_highlight",
                "news_highlight>hook_stat>policy_flow>chart_bar>cutout",
                "hook_stat>stamp_doc>chart_line>cutout>price_table",
            ],
        }
        return plan_axes(axes, ("opening_stage", "tone", "beat_flow"), hist, rng)
    if preset_id == "pro-geobrief-16x9":
        axes = {
            "camera_motion": ["pan_west_east", "zoom_corridor", "overhead_sweep", "focus_jump"],
            "hud_flow": [
                "kpi_hero>cross_section>compare_bars>flow_nodes>outro_summary",
                "kpi_hero>flow_nodes>cross_section>compare_bars>outro_summary",
                "kpi_hero>compare_bars>flow_nodes>cross_section>outro_summary",
            ],
        }
        return plan_axes(axes, ("camera_motion", "hud_flow"), hist, rng)
    if preset_id == "pro-geostory-9x16":
        axes = {
            "opening_mode": ["sat_ring", "sat_pins", "vector_route"],
            "beat_flow": [
                "sat_ring>stat_card>vector_route>sat_pins>recap_list>cta_question",
                "sat_pins>vector_route>stat_card>sat_ring>recap_list>cta_question",
                "vector_route>sat_ring>sat_pins>stat_card>recap_list>cta_question",
            ],
        }
        return plan_axes(axes, ("opening_mode", "beat_flow"), hist, rng)
    if preset_id == "explained-oversimplified-chibi":
        axes = {
            "bg_setting": ["map-world", "map-asia", "office-boardroom", "news-studio", "factory-floor", "stock-floor"],
            "cast_pair": [
                "professor+citizen",
                "ceo+analyst",
                "journalist+economist",
                "investor+founder",
                "engineer+exec-woman",
            ],
            "prop_pack": ["easel-board+pointer", "chart-screen+briefcase", "megaphone+newspaper", "globe+tablet"],
        }
        return plan_axes(axes, ("bg_setting", "cast_pair", "prop_pack"), hist, rng)
    return {}


# ---------------------------------------------------------------------------
# Public hooks called by antigravity_runner.py
# ---------------------------------------------------------------------------

def plan_before_create(
    preset_id: str,
    slug: str,
    topic: str,
    req_theme: str = "",
    kit_dir: str | None = None,
) -> dict[str, Any]:
    """Run before AI Create: returns story spine + visual plan + prompt directive."""
    story = plan_story_spine(preset_id, slug, topic)
    vpath = history_dir() / f"{preset_id}.visual.jsonl"
    vhist = _load_jsonl(vpath)
    rng = random.Random(story["seed"])

    visual: dict[str, Any] = {}
    if preset_id == "explained-history-dossier":
        visual = _plan_dossier_visual(story["intents"], req_theme, rng, vhist)
    elif preset_id == "explained-history-chronicle":
        visual = _plan_chronicle_visual(story["intents"], req_theme, rng, vhist)
    elif preset_id == "explained-geo-map":
        visual = _plan_geomap_visual(story["intents"], req_theme, rng, vhist)
    elif preset_id == "explained-vox-cards":
        visual = _plan_vox_visual(story["intents"], req_theme, rng, vhist, kit_dir)
    elif preset_id == "aigeek-blueprint":
        visual = _plan_blueprint_visual(req_theme, rng, vhist)
    elif preset_id in ("pro-editorial-9x16", "pro-geobrief-16x9", "pro-geostory-9x16", "explained-oversimplified-chibi"):
        visual = _plan_tier3_visual(preset_id, rng, vhist)

    if visual:
        rec = {k: v for k, v in visual.items() if k not in ("beats", "pages")}
        rec["ts"] = story["ts"]
        rec["slug"] = slug
        rec["seed"] = story["seed"]
        _append_jsonl(vpath, rec)

    lines = [
        "\n\nHƯỚNG DẪN CHỐNG TRÙNG LẶP CHO PHIÊN NÀY (bắt buộc tuân thủ để 100 video cùng chủ đề vẫn khác biệt hoàn toàn):",
        f"- Góc tiếp cận kịch bản ({story['angle']}): {STORY_ANGLES[story['angle']]}.",
        f"- Kiểu mở bài 3 giây đầu ({story['hook_style']}): {HOOK_STYLES[story['hook_style']]}.",
        f"- Nhịp dựng ({story['pacing']}): {PACING_MODES[story['pacing']]}.",
        f"- Trình tự ý chính (intent arc): {' → '.join(story['intents'])}.",
    ]
    if visual.get("theme"):
        lines.append(f"- Theme / bảng màu đã hoạch định: `{visual['theme']}`.")
    if visual.get("chrome"):
        lines.append(
            f"- Vỏ hồ sơ (dossier shell): chrome=`{visual['chrome']}`, texture=`{visual['texture']}`, "
            f"font_pack=`{visual['font_pack']}`, photo_style=`{visual['photo_style']}`."
        )
    if visual.get("beats"):
        b_desc = ", ".join(
            f"b{b['beat']}={b.get('card') or b.get('layout')}" + (f"({b['variant']})" if b.get("variant") else "")
            for b in visual["beats"]
        )
        lines.append(f"- Gợi ý trình tự bố cục/card chống trùng (không lặp hình học liền kề): {b_desc}.")
    if visual.get("pages"):
        p_desc = ", ".join(f"p{p['page']}={p['layout']}" for p in visual["pages"])
        lines.append(f"- Gợi ý trình tự layout các trang (cân bằng sáng/tối): {p_desc}.")
    for k in ("opening_stage", "tone", "beat_flow", "camera_motion", "hud_flow", "opening_mode", "bg_setting", "cast_pair", "prop_pack"):
        if visual.get(k):
            lines.append(f"- Biến thể bối cảnh/quay/dàn cảnh `{k}`: `{visual[k]}`.")

    return {
        "story": story,
        "visual": visual,
        "seed": story["seed"],
        "prompt_block": "\n".join(lines),
    }


def apply_after_create(
    preset_id: str,
    project_dir: str,
    storyboard_path: str,
    req_theme: str,
    plan_bundle: dict[str, Any],
    notes: list[str],
) -> None:
    """Post-create hook: run superior NATIVE style planners (split/stagepan/georoute/finpath)
    or stamp non-repeating shell/seed fields onto storyboard.json."""
    sb_p = Path(storyboard_path)
    if not sb_p.is_file():
        return
    seed = int(plan_bundle.get("seed") or (time.time_ns() % 100000))
    visual = plan_bundle.get("visual") or {}
    hdir = history_dir()

    # Tier 1A: Native style planners for split / stagepan / georoute
    native_map = {
        "stickman-split-comedy": ("stickman-split-comedy", "scripts/split_style.py"),
        "stickman-stage-pan": ("stickman-stage-pan", "scripts/stagepan_style.py"),
        "illustrated-geo-route": ("illustrated-geo-route", "scripts/georoute_style.py"),
    }
    if preset_id in native_map:
        pdir, rel = native_map[preset_id]
        mod = _load_module(f"vp_native_{preset_id.replace('-', '_')}", _preset_file(pdir, rel))
        if mod and hasattr(mod, "plan_style") and hasattr(mod, "apply_plan_to_storyboard"):
            try:
                sb = json.loads(sb_p.read_text(encoding="utf-8"))
                nhist_path = hdir / f"{preset_id}.native.json"
                nhist = mod.load_history(nhist_path) if hasattr(mod, "load_history") else []
                sb["seed"] = seed
                plan = mod.plan_style(sb, nhist, seed=seed)
                # Respect explicit user palette if valid in this engine
                palettes = getattr(mod, "PALETTES", None) or getattr(mod, "CARTO_PALETTES", None) or {}
                if req_theme and req_theme in palettes:
                    plan["palette"] = req_theme
                sb = mod.apply_plan_to_storyboard(sb, plan)
                sb_p.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                if hasattr(mod, "save_history"):
                    nhist.append(plan)
                    mod.save_history(nhist_path, nhist)
                notes.append(f"Chống lặp native ({preset_id}): palette={plan.get('palette')}, camera={plan.get('camera_pack') or plan.get('camera_style')}, seed={seed}.")
            except Exception as e:
                notes.append(f"Cảnh báo lập kế hoạch chống lặp native ({preset_id}): {e}")
        return

    # Tier 1B: Native finpath_style.plan_style (6 styles x 14 palettes x cameras x transitions)
    if preset_id == "finpath-editorial-9x16":
        mod = _load_module("vp_native_finpath", _preset_file("finpath-editorial-9x16", "scripts/finpath_style.py"))
        if mod and hasattr(mod, "plan_style"):
            try:
                sb = json.loads(sb_p.read_text(encoding="utf-8"))
                styles_set = set(getattr(mod, "STYLE_PRESETS", {}).keys())
                pals_set = set(getattr(mod, "PALETTES", {}).keys())
                style_ov = req_theme if req_theme in styles_set else None
                pal_ov = req_theme if req_theme in pals_set else None
                # Let finpath_style.plan_style rotate any axis not explicitly pinned by the user
                sb["style"] = style_ov or "auto"
                sb["palette"] = pal_ov or "auto"
                for sc in sb.get("scenes") or []:
                    if isinstance(sc, dict):
                        sc.pop("camera", None)
                sb_p.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                res = mod.plan_style(
                    sb_p,
                    history_path=hdir / "finpath-editorial-9x16.native.jsonl",
                    palette_override=pal_ov,
                    style_override=style_ov,
                )
                notes.append(f"Chống lặp native (finpath): style={res.get('style')}, palette={res.get('palette')}, seed={res.get('seed')}.")
            except Exception as e:
                notes.append(f"Cảnh báo lập kế hoạch chống lặp Finpath: {e}")
        return

    # Tier 1C & Tier 2: stamp shell/theme/seed onto storyboard.json
    try:
        sb = json.loads(sb_p.read_text(encoding="utf-8"))
        if not isinstance(sb, dict):
            return
        changed = False
        if visual.get("theme") and not req_theme:
            sb["theme"] = visual["theme"]
            changed = True
        if preset_id == "explained-history-dossier":
            for k in ("chrome", "texture", "font_pack", "photo_style"):
                if visual.get(k):
                    sb[k] = visual[k]
                    changed = True
        if preset_id == "aigeek-blueprint":
            sb["seed"] = seed
            if visual.get("theme") and not req_theme:
                sb["theme"] = visual["theme"]
            changed = True
        if changed:
            sb_p.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass
