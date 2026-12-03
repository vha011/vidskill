#!/usr/bin/env python3
"""Bridge between the Vidskill app pipeline and the aigeek-blueprint engine.

The app drafts a cards-family storyboard for this preset (beats[] whose
cards are blueprint-title / blueprint-subject / ...) plus an app-format
assets/timing.json (sentences[] with numeric ids). The blueprint engine
instead consumes a scenes storyboard (references/storyboard-spec.md) and
a timing.json whose beats carry line ids b1..bN. This bridge translates
both files, writes storyboard.blueprint.json + assets/timing.blueprint.json
into the project, then runs the engine. The app's own storyboard.json,
script.json and timing.json are left untouched.

Invoked by the pipeline exactly like the stickman engines:
  app_bridge.py full <storyboard.json> --out <video.mp4> --voice <vo.wav>
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "blueprint_engine.py")

PALETTES = {
    "cyanotype", "graphite", "diazo", "sepia", "ozalid",
    "nightops", "arctic", "teal", "carbon", "navy-gold",
}
INTENTS = {
    "title", "subject", "compare", "group", "facts",
    "route", "timeline", "stat", "recap",
}


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)


def as_number(value):
    """Coerce a numeric string to int/float; pass numbers through; else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        text = value.strip().replace(",", ".")
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                return None
    return None


def keep_at(el):
    """Keep an element's own timing ref only when it is already engine-shaped."""
    at = el.get("at")
    if isinstance(at, (int, float)):
        return at
    if isinstance(at, str) and at.strip().startswith("b"):
        return at.strip()
    return None


def put(scene, key, value):
    if value is not None and value != "" and value != []:
        scene[key] = value


def beat_intent(beat):
    cfg = beat.get("config") or {}
    if cfg.get("intent") in INTENTS:
        return cfg["intent"]
    card = str(beat.get("card") or "")
    if card.startswith("blueprint-"):
        cand = card[len("blueprint-"):]
        if cand in INTENTS:
            return cand
    return None


def timed_items(raw, fields):
    """Map a list of slot dicts onto engine element dicts (real data only)."""
    items = []
    for el in raw or []:
        if not isinstance(el, dict):
            continue
        item = {}
        for f in fields:
            put(item, f, el.get(f))
        at = keep_at(el)
        if at is not None:
            item["at"] = at
        if item:
            items.append(item)
    return items


def translate_beat(beat, index, n_sentences):
    intent = beat_intent(beat)
    if intent is None:
        print(f"[blueprint] Bỏ qua beat {index}: không rõ intent (card={beat.get('card')!r}).")
        return None
    slots = beat.get("slots") or {}
    cfg = beat.get("config") or {}
    icon = cfg.get("icon") or slots.get("icon")
    try:
        start = int(beat.get("from") or 1)
    except (TypeError, ValueError):
        start = 1
    start = min(max(start, 1), max(n_sentences, 1))

    scene = {"id": f"s{index}", "at": f"b{start}", "intent": intent}

    if intent == "title":
        put(scene, "kicker", slots.get("kicker"))
        put(scene, "title", slots.get("title"))
        put(scene, "sub", slots.get("sub"))
    elif intent == "subject":
        put(scene, "icon", icon)
        put(scene, "label", slots.get("label"))
        put(scene, "title", slots.get("title") or slots.get("label"))
        put(scene, "specs", timed_items(slots.get("specs"), ("label", "value")))
        parts = []
        for p in slots.get("parts") or []:
            if isinstance(p, str):
                parts.append({"text": p})
            elif isinstance(p, dict) and p.get("text"):
                item = {"text": p["text"]}
                at = keep_at(p)
                if at is not None:
                    item["at"] = at
                parts.append(item)
        put(scene, "parts", parts)
    elif intent in ("compare", "group"):
        put(scene, "title", slots.get("heading") or slots.get("title") or slots.get("label"))
        items = []
        for it in slots.get("items") or []:
            if not isinstance(it, dict):
                continue
            item = {}
            put(item, "icon", it.get("icon") or icon)
            put(item, "label", it.get("label"))
            if intent == "compare":
                put(item, "value", it.get("value"))
                num = as_number(it.get("num"))
                if num is not None:
                    item["num"] = num
            at = keep_at(it)
            if at is not None:
                item["at"] = at
            if item:
                items.append(item)
        put(scene, "items", items)
    elif intent == "facts":
        put(scene, "heading", slots.get("heading") or slots.get("title"))
        put(scene, "icon", icon)
        lines = []
        for ln in slots.get("lines") or []:
            if isinstance(ln, str):
                lines.append({"text": ln})
            elif isinstance(ln, dict) and ln.get("text"):
                item = {"text": ln["text"]}
                at = keep_at(ln)
                if at is not None:
                    item["at"] = at
                lines.append(item)
        put(scene, "lines", lines)
    elif intent == "route":
        put(scene, "label", slots.get("label"))
        put(scene, "title", slots.get("title") or slots.get("heading"))
        points = []
        for p in slots.get("points") or []:
            if isinstance(p, str):
                points.append({"label": p})
            elif isinstance(p, dict) and p.get("label"):
                item = {"label": p["label"]}
                put(item, "icon", p.get("icon"))
                at = keep_at(p)
                if at is not None:
                    item["at"] = at
                points.append(item)
        put(scene, "points", points)
    elif intent == "timeline":
        put(scene, "title", slots.get("title") or slots.get("heading"))
        put(scene, "events", timed_items(slots.get("events"), ("date", "text")))
    elif intent == "stat":
        put(scene, "title", slots.get("title") or slots.get("label"))
        put(scene, "label", slots.get("label"))
        value = as_number(slots.get("value"))
        if value is not None:
            scene["value"] = value
        maxv = as_number(slots.get("max"))
        if maxv is not None:
            scene["max"] = maxv
        put(scene, "unit", slots.get("unit"))
        put(scene, "note", slots.get("note") or slots.get("sub"))
    elif intent == "recap":
        put(scene, "title", slots.get("title") or slots.get("heading"))
    return scene


def convert_timing(app_timing):
    beats = []
    for s in app_timing.get("sentences") or []:
        start = float(s.get("start") or 0.0)
        end = float(s.get("end") or start)
        beats.append({
            "id": f"b{s.get('i')}",
            "role": "narrator",
            "speaker": "",
            "text": s.get("text", ""),
            "start": start,
            "end": end,
            "dur": round(end - start, 3),
            "pause_after": float(s.get("pause_after") or 0.0),
        })
    total = app_timing.get("total")
    if not isinstance(total, (int, float)):
        total = beats[-1]["end"] if beats else 0.0
    return {"total_dur": total, "beats": beats, "cameo_quotes": []}


def project_format(project):
    try:
        meta = load_json(os.path.join(project, "meta.json"))
        w, h = meta.get("width") or 0, meta.get("height") or 0
        if h and w and h > w:
            return "9:16"
    except (OSError, ValueError):
        pass
    return "16:9"


def translate(project, sb, voice_arg):
    timing_path = os.path.join(project, "assets", "timing.json")
    if not os.path.isfile(timing_path):
        sys.exit(f"[blueprint] Chưa có {timing_path} — chạy bước Sinh giọng đọc trước.")
    timing = convert_timing(load_json(timing_path))
    if not timing["beats"]:
        sys.exit("[blueprint] timing.json không có câu nào — không dịch được.")
    write_json(os.path.join(project, "assets", "timing.blueprint.json"), timing)

    scenes = []
    for beat in sb.get("beats") or []:
        if isinstance(beat, dict):
            scene = translate_beat(beat, len(scenes) + 1, len(timing["beats"]))
            if scene is not None:
                scenes.append(scene)
    if not scenes:
        sys.exit("[blueprint] Không dịch được cảnh nào từ storyboard của app.")

    out = {
        "format": project_format(project),
        "preset": "aigeek-blueprint",
        "timing": "assets/timing.blueprint.json",
        "scenes": scenes,
    }
    theme = str(sb.get("theme") or "").strip()
    if theme in PALETTES:
        out["palette"] = theme
    if voice_arg:
        out["voice"] = voice_arg
    for scene in scenes:
        if scene["intent"] == "title" and scene.get("title"):
            out["sheet"] = {"title": scene["title"]}
            break
    dest = os.path.join(project, "storyboard.blueprint.json")
    write_json(dest, out)
    print(f"[blueprint] Đã dịch {len(scenes)} cảnh -> {dest}")
    return dest


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    sb_path = None
    out_path = None
    voice = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--out" and i + 1 < len(args):
            out_path = args[i + 1]
            i += 2
        elif a == "--voice" and i + 1 < len(args):
            voice = args[i + 1]
            i += 2
        elif a.startswith("--"):
            i += 1
        elif sb_path is None and a.endswith(".json"):
            sb_path = a
            i += 1
        else:
            i += 1  # mode word ("full") and any other positional
    if sb_path is None:
        sys.exit("[blueprint] Thiếu storyboard.json trong lệnh gọi.")
    if out_path is None:
        sys.exit("[blueprint] Thiếu --out <video.mp4> trong lệnh gọi.")

    project = os.path.dirname(os.path.abspath(sb_path))
    sb = load_json(sb_path)
    if isinstance(sb.get("scenes"), list) and sb["scenes"]:
        target = sb_path  # native blueprint storyboard: feed the engine as-is
        print("[blueprint] Storyboard đã ở schema scenes — chạy thẳng engine.")
    else:
        target = translate(project, sb, voice)

    check = subprocess.run([sys.executable, ENGINE, target, "check"])
    if check.returncode != 0:
        print("[blueprint] check báo có vật thể chạm mép khung — vẫn render tiếp, xem log ở trên.")

    full = subprocess.run([sys.executable, ENGINE, target, "full", "--out", out_path])
    return full.returncode


if __name__ == "__main__":
    sys.exit(main())
