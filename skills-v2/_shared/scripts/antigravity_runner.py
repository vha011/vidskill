#!/usr/bin/env python3
"""Cầu AI cho Vidskill Studio (Phase 3B) — Create bằng Form + Edit bằng Chat.

Giao thức: đọc MỘT object JSON từ stdin, ghi MỘT object JSON ra stdout.
Skill (nếu có) chỉ đi qua stdin trong RAM — không ghi ra đĩa, không in ra log.

Create: {"mode": "create", "skill": "<skill tối giản từ Thin Server>",
         "form": {"topic", "preset_id", "theme", "voice", "seconds"},
         "project_dir": "..."}
  -> sinh script.json + storyboard.json trong project_dir (đã qua validator).

Edit:   {"mode": "edit", "instruction": "...", "project_dir": "...",
         "script": {...}, "storyboard": {...}}        # KHÔNG có skill
  -> ghi lại storyboard.json (và script.json nếu đổi), trả "summary" là các
     dòng diff do code tự sinh từ phép so sánh cũ/mới. ChatPanel chỉ hiện
     summary này — tuyệt đối không hiện raw text của AI.

Backend AI: google-antigravity SDK nếu đã cài + có API key. Chưa có SDK thì
Create rơi xuống bộ sinh tất định (dev stub, ghi rõ trong notes để không ai
nhầm là nội dung AI thật), còn Edit báo lỗi sdk_unavailable vì không có cách
sửa nội dung nào khác mà không dùng LLM.
"""
from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess
import sys

# Windows: ép stdio sang UTF-8 để JSON tiếng Việt không chết vì charmap.
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validator  # noqa: E402
import sentence_split  # noqa: E402


class SdkUnavailable(Exception):
    pass


# ---------------------------------------------------------------------------
# Backend AI (điểm tích hợp duy nhất với google-antigravity SDK)
# ---------------------------------------------------------------------------

class SdkError(Exception):
    """SDK đã cài + đã có key nhưng lần gọi thật thất bại (auth/mạng/harness)."""


def _router_generate(system_instructions: str, prompt: str) -> str:
    # Router AI cục bộ (OnlyDEVS Antigravity) — API kiểu OpenAI tại
    # VIDSKILL_AI_BASE_URL (vd http://127.0.0.1:57120/v1), khoá Bearer
    # VIDSKILL_AI_API_KEY, model VIDSKILL_MODEL. Quota tính theo pool tài
    # khoản Antigravity của khách, không cần Gemini API key. Mở kết nối
    # KHÔNG qua proxy (router là localhost, proxy hệ thống sẽ chặn nhầm).
    import urllib.error
    import urllib.request

    base = os.environ["VIDSKILL_AI_BASE_URL"].rstrip("/")
    key = os.environ.get("VIDSKILL_AI_API_KEY", "")
    model = os.environ.get("VIDSKILL_MODEL") or "gemini-4-hydrogen-medium"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_instructions},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=1200) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise SdkError(f"AI router HTTP {e.code}: {detail}") from e
    except Exception as e:
        raise SdkError(f"Không gọi được AI router {base}: {type(e).__name__}: {e}") from e
    try:
        return data["choices"][0]["message"]["content"] or ""
    except Exception:
        raise SdkError(f"AI router trả phản hồi lạ: {json.dumps(data)[:300]}")


def _sdk_generate(system_instructions: str, prompt: str) -> str:
    # google-antigravity 0.1.x không có hàm generate() rời: bề mặt thật là
    # Agent + LocalAgentConfig (harness local đóng gói sẵn localharness.exe),
    # chat() trả ChatResponse dạng stream — lấy toàn văn bằng await resp.text().
    # enabled_tools=[] để agent chỉ sinh văn bản, không chạm file/lệnh nào.
    if os.environ.get("VIDSKILL_AI_BASE_URL"):
        return _router_generate(system_instructions, prompt)

    try:
        from google.antigravity import Agent, LocalAgentConfig
        from google.antigravity.types import CapabilitiesConfig
    except ImportError:
        raise SdkUnavailable("google-antigravity SDK chưa được cài trên máy này")
    api_key = next(
        (os.environ[k] for k in ("ANTIGRAVITY_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY")
         if os.environ.get(k)),
        None,
    )
    if not api_key:
        raise SdkUnavailable("Chưa có API key cho Antigravity (ANTIGRAVITY_API_KEY / GOOGLE_API_KEY / GEMINI_API_KEY)")

    async def _run() -> str:
        kwargs = {}
        model = os.environ.get("VIDSKILL_MODEL")
        if model:
            kwargs["model"] = model
        config = LocalAgentConfig(
            api_key=api_key,
            system_instructions=system_instructions,
            capabilities=CapabilitiesConfig(enabled_tools=[]),
            **kwargs,
        )
        async with Agent(config) as agent:
            resp = await agent.chat(prompt)
            return await resp.text()

    import asyncio

    try:
        return asyncio.run(_run())
    except SdkUnavailable:
        raise
    except Exception as e:  # auth/mạng/harness — báo rõ, không rơi xuống stub
        raise SdkError(f"{type(e).__name__}: {e}") from e


def _extract_json_object(text: str) -> dict:
    start = text.find("{")
    if start < 0:
        raise ValueError("AI không trả về JSON")
    depth = 0
    in_str = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError("JSON từ AI bị cắt giữa chừng")


CREATE_PROMPT = """Chủ đề: {topic}
Preset: {preset_id} · Theme: {theme} · Giọng đọc: {voice} · Thời lượng mục tiêu: {seconds} giây.

Hãy viết kịch bản video giải thích và trả về DUY NHẤT một object JSON dạng:
{{"script": {{"voice": "{voice}", "pauses": {{"sentence": 0.7, "scene": 1.3, "question": 1.5}},
"lead": 0.4, "tail": 0.8, "sentences": [{{"text": "...", "pause": "sentence|scene|question"}}]}},
"storyboard": {{"style": "{style}", "theme": "{theme}", "lang": "vi",
"beats": [{{"card": "<card id>", "from": 1, "to": 2, "slots": {{}}, "images": {{}}, "config": {{}}}}]}}}}
Các beat phải phủ kín mọi câu theo thứ tự (from của beat sau = to của beat trước + 1),
mỗi câu tối đa 500 ký tự. Không thêm bất kỳ chữ nào ngoài JSON."""

# Hai preset stickman có engine riêng với schema storyboard riêng — KHÔNG dùng
# schema card ở trên. Prompt theo đúng template của từng preset.
STICKMAN_FAMILIES = {"stickman-split-comedy": "split", "stickman-stage-pan": "stagepan"}

CREATE_PROMPT_SPLIT = """Chủ đề: {topic}
Preset: {preset_id} (stickman hài màn hình chia đôi, hai nhân vật a và b) · Giọng đọc: {voice} · Thời lượng mục tiêu: {seconds} giây.

Hãy viết một đoạn hội thoại hài hai nhân vật theo đúng skill được cấp và trả về DUY NHẤT một object JSON dạng:
{{"script": {{"voice": "{voice}", "pauses": {{"sentence": 0.7, "scene": 1.3, "question": 1.5}},
"lead": 0.4, "tail": 0.8, "sentences": [{{"text": "...", "pause": "sentence|scene|question"}}]}},
"storyboard": {{"slug": "{slug}", "hook_banner": "<câu hook ngắn, IN HOA>", "hook_emoji": "laugh",
"characters": {{"a": {{"hair": "ponytail", "hair_color": "#E6C174", "body": "dress"}}, "b": {{"hair": "cap_orange", "body": "shirt"}}}},
"shots": [{{"location": "A", "speaker": "a", "cast": ["a"], "emotion": "suspicious", "text": "<nguyên văn câu thoại>", "duration": 2.8}}]}}}}
Bắt buộc: mỗi câu trong script.sentences có ĐÚNG một shot theo cùng thứ tự và shot.text trùng nguyên văn câu thoại đó.
location là "A" khi speaker là "a", "B" khi speaker là "b"; cast là mảng nhân vật xuất hiện trong shot.
Mỗi câu tối đa 500 ký tự. Không thêm bất kỳ chữ nào ngoài JSON."""

CREATE_PROMPT_STAGEPAN = """Chủ đề: {topic}
Preset: {preset_id} (stickman sân khấu hai nhân vật left và right) · Giọng đọc: {voice} · Thời lượng mục tiêu: {seconds} giây.

Hãy viết một đoạn hội thoại hài hai nhân vật theo đúng skill được cấp và trả về DUY NHẤT một object JSON dạng:
{{"script": {{"voice": "{voice}", "pauses": {{"sentence": 0.7, "scene": 1.3, "question": 1.5}},
"lead": 0.4, "tail": 0.8, "sentences": [{{"text": "...", "pause": "sentence|scene|question"}}]}},
"storyboard": {{"slug": "{slug}", "header_text": "<tiêu đề ngắn>", "header_emoji": "laugh", "show_subtitles": true,
"characters": {{"left": {{"hair": "bun"}}, "right": {{"hair": "spiky"}}}},
"beats": [{{"focus": "left", "speaker": "left", "left_emotion": "smug", "right_emotion": "neutral", "text": "<nguyên văn câu thoại>", "duration": 2.8}}]}}}}
Bắt buộc: mỗi câu trong script.sentences có ĐÚNG một beat theo cùng thứ tự và beat.text trùng nguyên văn câu thoại đó.
focus trùng với speaker của beat. Mỗi câu tối đa 500 ký tự. Không thêm bất kỳ chữ nào ngoài JSON."""

EDIT_SYSTEM_STICKMAN = """Bạn là Edit Agent của Vidskill Studio. Storyboard hiện tại thuộc họ stickman
(schema riêng: "shots" với speaker/location/emotion, hoặc "beats" với speaker/left_emotion/right_emotion).
Chỉ sửa nội dung theo yêu cầu, GIỮ NGUYÊN cấu trúc schema đó: không đổi sang schema card,
không thêm/bớt trường lạ. Mỗi shot/beat vẫn ứng với đúng một câu trong script theo thứ tự
và trường text của shot/beat phải trùng nguyên văn câu thoại tương ứng (nếu sửa lời thoại
thì sửa đồng thời ở cả script.sentences và shot/beat).
script: {"voice": str, "pauses": {"sentence": float, "scene": float, "question": float},
"lead": float, "tail": float, "sentences": [{"text": str (<= 500 ký tự), "pause": "sentence|scene|question"}]}
Trả về DUY NHẤT một object JSON {"script": ..., "storyboard": ...} là bản đầy đủ sau khi sửa."""

EDIT_SYSTEM = """Bạn là Edit Agent của Vidskill Studio. Bạn chỉ được sửa storyboard/script
hiện tại theo yêu cầu của người dùng, dựa trên schema công khai dưới đây.
TUYỆT ĐỐI không bịa thêm trường ngoài schema, không đổi preset (storyboard.style).

script: {"voice": str, "pauses": {"sentence": float, "scene": float, "question": float},
"lead": float, "tail": float, "sentences": [{"text": str (<= 500 ký tự), "pause": "sentence|scene|question"}]}
storyboard: {"style": str, "theme": str, "lang": str,
"beats": [{"card": str, "from": int, "to": int, "slots": {}, "images": {}, "config": {}}]}
Các beat phải phủ kín mọi câu theo thứ tự. Trả về DUY NHẤT một object JSON
{"script": ..., "storyboard": ...} là bản đầy đủ sau khi sửa."""


# ---------------------------------------------------------------------------
# Lớp chặn card id cho họ cards: prompt soạn chỉ được dùng card id có thật
# trong kit, và id lạ nào lọt qua khâu soạn đều bị sửa trước khi ghi đĩa —
# cards.py sys.exit ngay khi gặp id không có trong registry, nên id lạ tới
# được bước cards là cả video chết oan.
# ---------------------------------------------------------------------------

def _find_kit() -> str | None:
    # Cùng danh sách ứng viên như find_kit() của cards.py (trừ đối số --kit):
    # runner nằm cùng thư mục với cards.py nên các đường tương đối theo HERE
    # trỏ đúng kit mà pipeline truyền cho cards.py qua --kit.
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    env_root = os.environ.get("VIDSKILL_ROOT")
    if env_root:
        candidates.append(os.path.join(env_root, "editkit"))
    candidates += [
        os.path.join(here, "..", "..", "..", "editkit"),
        os.path.join(here, "..", "..", "..", "..", "editkit"),
        os.path.join(os.getcwd(), "editkit"),
        os.path.join(here, "..", "..", "..", "..", "herk-edit-kit"),
        os.path.join(os.getcwd(), "herk-edit-kit"),
    ]
    for k in candidates:
        if k and os.path.exists(os.path.join(k, "style-library", "registry.json")):
            return os.path.abspath(k)
    return None


_CARD_IDS_CACHE: dict[str, frozenset | None] = {}


def _valid_card_ids(style: str) -> frozenset | None:
    """Tập card id mà cards.py chấp nhận cho `style`, nạp đúng cách
    load_style() của cards.py nạp: registry.json -> style.json của style,
    cộng custom-cards.json nếu là vox-explainer. None = style không thuộc
    kit (FDI/stickman...) hoặc không tìm thấy kit -> lớp chặn không can thiệp."""
    if style in _CARD_IDS_CACHE:
        return _CARD_IDS_CACHE[style]
    ids: frozenset | None = None
    kit = _find_kit()
    if kit:
        try:
            reg = json.load(open(os.path.join(kit, "style-library", "registry.json"), encoding="utf-8"))
            entry = next((s for s in reg.get("styles", []) if s.get("id") == style), None)
            if entry is not None:
                lib = os.path.join(kit, "style-library")
                folder = os.path.join(lib, (entry.get("folder") or "").strip("/") or "")
                if not os.path.isdir(folder):
                    folder = next(os.path.join(lib, d) for d in os.listdir(lib) if d.endswith(style))
                sj = json.load(open(os.path.join(folder, "style.json"), encoding="utf-8"))
                found = {c["id"] for c in sj.get("cards", []) if isinstance(c, dict) and c.get("id")}
                if style == "vox-explainer":
                    here = os.path.dirname(os.path.abspath(__file__))
                    cjson = os.path.join(here, "..", "..", "explained-vox-cards", "custom-cards", "custom-cards.json")
                    if os.path.exists(cjson):
                        cj = json.load(open(cjson, encoding="utf-8"))
                        found |= {c["id"] for c in cj.get("cards", []) if isinstance(c, dict) and c.get("id")}
                ids = frozenset(found)
        except Exception:
            ids = None
    _CARD_IDS_CACHE[style] = ids
    return ids


def _card_id_prompt_block(style: str) -> str:
    valid = _valid_card_ids(style)
    if not valid:
        return ""
    return (
        f"\n\nDANH SÁCH CARD ID HỢP LỆ của style {style}: trường \"card\" (và \"overlay.card\") "
        "của mỗi beat CHỈ được dùng đúng một id trong danh sách sau, chép nguyên văn, "
        "không tự chế id ngoài danh sách:\n" + ", ".join(sorted(valid))
    )


# Card trung tính thay cho id bịa không ánh xạ được — luôn kiểm tra lại có
# thật trong kit tại runtime trước khi dùng.
_FALLBACK_CARD = {
    "vox-explainer": "vox-explainer.t1.overview.card-deck",
    "kallaway": "kallaway.t1.section.chaptercard",
}


def _tail_segments(card_id: str, style: str) -> list[str]:
    parts = card_id.split(".")
    if parts and parts[0] == style:
        parts = parts[1:]
    return parts


def _map_card_id(fake: str, style: str, valid: frozenset) -> str | None:
    """Ánh xạ id bịa sang id thật gần nhất có cơ sở: khớp hậu tố dài nhất
    trong cùng style (tên card, rồi nhóm+tên, rồi tier+nhóm+tên). Hòa thì ưu
    tiên tier t1 trước t2 trước các tier còn lại, rồi thứ tự chữ cái — tất định."""
    fake_tail = _tail_segments(fake, style)
    if not fake_tail:
        return None
    best = None
    best_key = None
    for cand in valid:
        cand_tail = _tail_segments(cand, style)
        n = 0
        while n < len(fake_tail) and n < len(cand_tail) and fake_tail[-1 - n] == cand_tail[-1 - n]:
            n += 1
        if n == 0:
            continue
        tier_rank = {"t1": 0, "t2": 1}.get(cand_tail[0] if cand_tail else "", 2)
        key = (-n, tier_rank, cand)
        if best_key is None or key < best_key:
            best_key = key
            best = cand
    return best


def _fallback_card(style: str, valid: frozenset) -> str:
    named = _FALLBACK_CARD.get(style)
    if named and named in valid:
        return named
    sections = sorted(c for c in valid if ".section." in c)
    return sections[0] if sections else sorted(valid)[0]


def _engine_style(storyboard: dict) -> str | None:
    """Style engine của kit mà storyboard này sẽ chạy — cùng quy tắc với
    local_engine_style() của backend app: giữ nguyên nếu style đã là style
    của kit; storyboard mang id preset ở style nhưng beat dùng card
    vox-explainer.* thì engine là vox-explainer; còn lại None."""
    current = (storyboard.get("style") or "").strip()
    if current in ("vox-explainer", "kallaway"):
        return current
    beats = storyboard.get("beats")
    if isinstance(beats, list) and any(
        isinstance(b, dict) and isinstance(b.get("card"), str)
        and b["card"].startswith("vox-explainer.")
        for b in beats
    ):
        return "vox-explainer"
    return None


def _repair_card_ids(storyboard: dict, notes: list[str]) -> None:
    """Sửa tại chỗ mọi card id không có thật trong storyboard họ cards
    (beat.card + beat.overlay.card): ánh xạ được thì thay bằng id thật gần
    nhất, không thì thay bằng card trung tính của style, và ghi note từng
    lần sửa. Không suy được style engine của kit -> giữ nguyên storyboard."""
    if not isinstance(storyboard, dict):
        return
    style = _engine_style(storyboard) or ""
    valid = _valid_card_ids(style)
    if not valid:
        return
    beats = storyboard.get("beats")
    if not isinstance(beats, list):
        return
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        holders = [beat]
        overlay = beat.get("overlay")
        if isinstance(overlay, dict):
            holders.append(overlay)
        for holder in holders:
            old = holder.get("card")
            if not isinstance(old, str) or not old.strip() or old in valid:
                continue
            new = _map_card_id(old, style, valid) or _fallback_card(style, valid)
            holder["card"] = new
            notes.append(f"Đã sửa card id không có thật ở beat {i + 1}: '{old}' → '{new}'.")

_SLOT_TYPES_CACHE: dict[str, dict | None] = {}


def _card_slot_types(style: str) -> dict | None:
    """{card_id: {slot_name: slot_type}} nạp từ cùng nguồn registry với
    _valid_card_ids (style.json của style + custom-cards.json nếu là
    vox-explainer). None = style không thuộc kit hoặc không nạp được ->
    lớp chặn ảnh không can thiệp."""
    if style in _SLOT_TYPES_CACHE:
        return _SLOT_TYPES_CACHE[style]
    result = None
    kit = _find_kit()
    if kit:
        try:
            reg = json.load(open(os.path.join(kit, "style-library", "registry.json"), encoding="utf-8"))
            entry = next((s for s in reg.get("styles", []) if s.get("id") == style), None)
            if entry is not None:
                lib = os.path.join(kit, "style-library")
                folder = os.path.join(lib, (entry.get("folder") or "").strip("/") or "")
                if not os.path.isdir(folder):
                    folder = next(os.path.join(lib, d) for d in os.listdir(lib) if d.endswith(style))
                sj = json.load(open(os.path.join(folder, "style.json"), encoding="utf-8"))
                cards = [c for c in sj.get("cards", []) if isinstance(c, dict) and c.get("id")]
                if style == "vox-explainer":
                    here = os.path.dirname(os.path.abspath(__file__))
                    cjson = os.path.join(here, "..", "..", "explained-vox-cards", "custom-cards", "custom-cards.json")
                    if os.path.exists(cjson):
                        cj = json.load(open(cjson, encoding="utf-8"))
                        cards += [c for c in cj.get("cards", []) if isinstance(c, dict) and c.get("id")]
                result = {
                    c["id"]: {s["name"]: s.get("type", "") for s in c.get("slots", [])
                              if isinstance(s, dict) and s.get("name")}
                    for c in cards
                }
        except Exception:
            result = None
    _SLOT_TYPES_CACHE[style] = result
    return result


def _promised_asset_paths(project_dir: str) -> set:
    """Đường dẫn file mà bước assets (fetch_assets.py) sẽ tạo từ
    assets.json của dự án: tham chiếu tới các đường này là hợp lệ dù
    file chưa tồn tại ở khâu soạn."""
    promised = set()
    try:
        items = json.load(open(os.path.join(project_dir, "assets.json"), encoding="utf-8"))
    except Exception:
        return promised
    if isinstance(items, list):
        for it in items:
            if not isinstance(it, dict):
                continue
            if it.get("file"):
                promised.add(str(it["file"]).replace("\\", "/"))
            iid = it.get("id")
            if iid:
                if it.get("kind") == "map":
                    promised.add(f"assets/maps/{iid}.svg")
                else:
                    promised.add(f"assets/img/{iid}.jpg")
    return promised


def _image_ref_ok(project_dir: str, value, promised: set) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    if value.startswith(("http://", "https://", "data:")):
        return True
    if value.replace("\\", "/") in promised:
        return True
    return os.path.exists(os.path.join(project_dir, value))


def _repair_image_refs(storyboard: dict, project_dir: str, notes: list[str]) -> None:
    """Gỡ tham chiếu ảnh không trỏ tới file có thật trong dự án (mục
    trong beat.images, slot kiểu image của card, backdrop.images/image,
    overlay.images). Bản soạn hay điền cụm từ tìm kiếm vào ô ảnh;
    cards.py gắn nguyên văn thành <img src="cụm từ"> và bước lint chặn
    cả video vì file không tồn tại. Ô ảnh bị gỡ -> card dựng ở trạng
    thái không ảnh, người dùng thêm ảnh thật sau. Chỉ áp cho storyboard
    họ cards (suy được style engine của kit); họ khác giữ nguyên."""
    if not isinstance(storyboard, dict) or not project_dir:
        return
    style = _engine_style(storyboard) or ""
    slot_types = _card_slot_types(style)
    if slot_types is None:
        return
    beats = storyboard.get("beats")
    if not isinstance(beats, list):
        return
    promised = _promised_asset_paths(project_dir)
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            continue
        types = slot_types.get(beat.get("card")) or {}
        images = beat.get("images")
        if isinstance(images, dict):
            for name in list(images):
                if not _image_ref_ok(project_dir, images[name], promised):
                    notes.append(f"Đã gỡ ô ảnh '{name}' ở beat {i + 1}: '{images[name]}' không phải file ảnh có trong dự án.")
                    del images[name]
        slots = beat.get("slots")
        if isinstance(slots, dict):
            for name in list(slots):
                if types.get(name) == "image" and not _image_ref_ok(project_dir, slots[name], promised):
                    notes.append(f"Đã gỡ slot ảnh '{name}' ở beat {i + 1}: '{slots[name]}' không phải file ảnh có trong dự án.")
                    del slots[name]
        backdrop = beat.get("backdrop")
        if isinstance(backdrop, dict):
            bimg = backdrop.get("images")
            if isinstance(bimg, list):
                kept = [v for v in bimg if _image_ref_ok(project_dir, v, promised)]
                if len(kept) != len(bimg):
                    notes.append(f"Đã gỡ ảnh nền không có file thật ở beat {i + 1}.")
                    backdrop["images"] = kept
            if isinstance(backdrop.get("image"), str) and not _image_ref_ok(project_dir, backdrop["image"], promised):
                notes.append(f"Đã gỡ ảnh nền không có file thật ở beat {i + 1}.")
                backdrop.pop("image", None)
        overlay = beat.get("overlay")
        if isinstance(overlay, dict) and isinstance(overlay.get("images"), dict):
            for name in list(overlay["images"]):
                if not _image_ref_ok(project_dir, overlay["images"][name], promised):
                    del overlay["images"][name]



# ---------------------------------------------------------------------------
# Bộ sinh tất định (dev stub) — chỉ để chạy thông chuỗi khi chưa có SDK
# ---------------------------------------------------------------------------

_HOOK = "vox-explainer.t1.section.fullbleed"
_POINTS = [
    "vox-explainer.t1.overview.numbered-list",
    "vox-explainer.t1.overview.card-deck",
    "vox-explainer.t1.stat.giant-left",
    "vox-explainer.t1.section.indexcard",
    "vox-explainer.t1.stat.timeline-point",
]
_QUESTION = "vox-explainer.t1.section.bracket"
_OUTRO = "vox-explainer.t1.section.stacked"


def _stub_create(form: dict) -> tuple[dict, dict]:
    topic = (form.get("topic") or "Chủ đề chưa đặt tên").strip()
    seconds = int(form.get("seconds") or 60)
    voice = form.get("voice") or "Mai Anh"
    theme = form.get("theme") or ""
    preset_id = form.get("preset_id") or "explained-vox-cards"
    low = topic.lower()

    body = [
        f"{topic} — bắt đầu từ một chi tiết mà ít người để ý.",
        f"Để hiểu rõ {low}, trước hết cần nhìn vào bối cảnh đã tạo nên nó.",
        "Thứ nhất, những sự kiện nền tảng cho thấy bức tranh toàn cảnh của vấn đề.",
        "Thứ hai, các mốc diễn biến chính nối tiếp nhau theo một logic rõ ràng.",
        "Vậy điều gì sẽ xảy ra tiếp theo?",
        "Thứ ba, tác động của vấn đề lan ra nhiều phía, không chỉ dừng ở một nhóm người.",
        "Tuy nhiên, vẫn còn những ý kiến trái chiều cần được cân nhắc thấu đáo.",
        "Nhìn lại toàn bộ, các mảnh ghép dần khớp thành một kết luận chung.",
        f"Và đó là toàn cảnh về {low}. Cảm ơn bạn đã theo dõi.",
    ]
    target = max(3, min(len(body), round(seconds / 7)))
    texts = body[:target]
    if target >= 3 and texts[-1] != body[-1]:
        texts[-1] = body[-1]

    sentences = []
    for i, text in enumerate(texts):
        pause = "question" if text.endswith("?") else ("scene" if i == len(texts) - 1 else "sentence")
        sentences.append({"text": text, "pause": pause})
    script = {
        "voice": voice,
        "pauses": {"sentence": 0.7, "scene": 1.3, "question": 1.5},
        "lead": 0.4,
        "tail": 0.8,
        "sentences": sentences,
    }

    beats = []
    point_idx = 0
    for i, s in enumerate(sentences):
        if i == 0:
            card = _HOOK
        elif i == len(sentences) - 1:
            card = _OUTRO
        elif s["text"].endswith("?"):
            card = _QUESTION
        else:
            card = _POINTS[point_idx % len(_POINTS)]
            point_idx += 1
        beat = {"card": card, "from": i + 1, "to": i + 1, "slots": {}, "images": {}, "config": {}}
        if i == 0:
            beat["slots"] = {"title": topic[:60]}
        beats.append(beat)
    storyboard = {"style": preset_id, "theme": theme, "lang": "vi", "beats": beats}
    return script, storyboard


def _stub_stickman(form: dict, family: str) -> tuple[dict, dict]:
    """Stub tất định cho hai preset stickman: dùng lại câu của _stub_create
    nhưng storyboard theo schema của engine (shots[] / beats có speaker)."""
    script, _ = _stub_create(form)
    script["pauses"] = {"sentence": 0.7, "scene": 1.3, "question": 1.5}
    topic = (form.get("topic") or "Chuyện hài").strip()
    sentences = script["sentences"]
    if family == "split":
        emotions = ["suspicious", "smug", "worried", "excited", "tired", "neutral"]
        shots = []
        for i, s in enumerate(sentences):
            sp = "a" if i % 2 == 0 else "b"
            shots.append({"location": sp.upper(), "speaker": sp, "cast": [sp],
                          "emotion": emotions[i % len(emotions)],
                          "text": s["text"], "duration": 2.8})
        storyboard = {
            "hook_banner": topic.upper()[:60], "hook_emoji": "laugh",
            "characters": {"a": {"hair": "ponytail", "hair_color": "#E6C174", "body": "dress"},
                           "b": {"hair": "cap_orange", "body": "shirt"}},
            "shots": shots,
        }
    else:
        pairs = [("smug", "neutral"), ("neutral", "deadpan"),
                 ("deadpan", "smug"), ("smug", "deadpan")]
        beats = []
        for i, s in enumerate(sentences):
            sp = "left" if i % 2 == 0 else "right"
            le, ri = pairs[i % len(pairs)]
            beats.append({"focus": sp, "speaker": sp, "left_emotion": le,
                          "right_emotion": ri, "text": s["text"], "duration": 2.8})
        storyboard = {
            "header_text": topic[:60], "header_emoji": "laugh", "show_subtitles": True,
            "characters": {"left": {"hair": "bun"}, "right": {"hair": "spiky"}},
            "beats": beats,
        }
    return script, storyboard


def _resync_stickman(script: dict, storyboard: dict, family: str) -> tuple[dict, dict]:
    """Ép storyboard stickman khớp 1-1 với script.sentences (theo thứ tự, text
    nguyên văn) — engine ghép shot/beat với tiếng theo chỉ số. Giữ lại các
    trường dàn cảnh (speaker/emotion/location...) của unit cùng vị trí; thiếu
    thì xoay vòng unit đã có, hết mẫu thì dùng dàn cảnh mặc định."""
    sentences = (script or {}).get("sentences") or []
    key = "shots" if family == "split" else "beats"
    units = storyboard.get(key)
    if not isinstance(units, list):
        units = []
    out: list[dict] = []
    for i, s in enumerate(sentences):
        if i < len(units) and isinstance(units[i], dict):
            unit = dict(units[i])
        elif out:
            unit = dict(out[i % len(out)])
        elif family == "split":
            sp = "a" if i % 2 == 0 else "b"
            unit = {"location": sp.upper(), "speaker": sp, "cast": [sp],
                    "emotion": "neutral", "duration": 2.8}
        else:
            sp = "left" if i % 2 == 0 else "right"
            unit = {"focus": sp, "speaker": sp, "left_emotion": "neutral",
                    "right_emotion": "neutral", "duration": 2.8}
        unit["text"] = s.get("text", "") if isinstance(s, dict) else ""
        out.append(unit)
    storyboard = dict(storyboard)
    storyboard[key] = out
    return script, storyboard


# ---------------------------------------------------------------------------
# Diff summary cho Edit (code tự sinh, không dùng lời của AI)
# ---------------------------------------------------------------------------

def diff_summary(old_script: dict, new_script: dict, old_sb: dict, new_sb: dict) -> list[str]:
    lines: list[str] = []
    old_beats = old_sb.get("beats", [])
    new_beats = new_sb.get("beats", [])
    if len(old_beats) != len(new_beats):
        lines.append(f"✓ Đã thay đổi số cảnh: {len(old_beats)} → {len(new_beats)}")
    for i, (ob, nb) in enumerate(zip(old_beats, new_beats), start=1):
        if ob.get("card") != nb.get("card"):
            lines.append(f"✓ Đã cập nhật Cảnh {i} (`{nb.get('card')}`)")
        elif ob.get("slots") != nb.get("slots") or ob.get("config") != nb.get("config"):
            lines.append(f"✓ Đã sửa nội dung Cảnh {i}")
    old_s = old_script.get("sentences", [])
    new_s = new_script.get("sentences", [])
    if len(old_s) != len(new_s):
        lines.append(f"✓ Đã thay đổi số câu thoại: {len(old_s)} → {len(new_s)}")
    for i, (os_, ns_) in enumerate(zip(old_s, new_s), start=1):
        ot, nt = os_.get("text", ""), ns_.get("text", "")
        if ot != nt:
            if len(nt) < len(ot):
                lines.append(f"✓ Đã rút gọn lời thoại câu {i}")
            elif len(nt) > len(ot):
                lines.append(f"✓ Đã mở rộng lời thoại câu {i}")
            else:
                lines.append(f"✓ Đã sửa lời thoại câu {i}")
    if len(lines) > 12:
        extra = len(lines) - 12
        lines = lines[:12] + [f"… và {extra} thay đổi khác"]
    return lines or ["✓ Đã áp dụng thay đổi (nội dung tổng thể giữ nguyên cấu trúc)"]


# ---------------------------------------------------------------------------
# Xử lý chính
# ---------------------------------------------------------------------------

def _write_json(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Preset bds-review-sales: khâu soạn sinh INPUT.md + ảnh thật trích từ video
# nguồn. Engine của preset tự sinh lời đọc, bản đồ vệ tinh, giọng, nhạc và
# render từ bảng đó ở bước `engine` (qua bds_bridge.py).
# ---------------------------------------------------------------------------

BDS_INPUT_PROMPT = """Chủ đề / dữ liệu bất động sản người dùng cấp:
{topic}

Giọng đọc: {voice} · Thời lượng mục tiêu: {seconds} giây.

Hãy điền BẢNG NHẬP LIỆU (INPUT.md) của preset bds-review-sales (Strict Mode):
- Xác định đúng `Loại hình` (`nha-pho` | `biet-thu` | `can-ho` | `dat-le` | `quy-dat` | `mat-bang`).
- Để `Phong cách | auto`, `Kiểu mở đầu | auto`, `Camera | auto`, `Nhịp kịch bản | auto` trừ khi người dùng chỉ định rõ.
- CHỈ điền dữ liệu người dùng đã cung cấp. TUYỆT ĐỐI KHÔNG bịa giá, số lô, diện tích, khoảng cách, pháp lý, lợi ích hay lời khen — mục nào không có dữ liệu thật thì ĐỂ TRỐNG (engine tự bỏ cảnh tương ứng).
- Nếu bán nhà phố/căn hộ/biệt thự/đất lẻ: ĐỂ TRỐNG `Số lô`.
- Trả về DUY NHẤT nội dung file INPUT.md (markdown, bắt đầu bằng "# INPUT"), không thêm chữ nào khác."""


def _bds_find_video(topic: str) -> str:
    """Đường dẫn video nguồn người dùng dán trong chủ đề (nếu có)."""
    for pat in (
        r'"([A-Za-z]:\\[^"]+?\.(?:mp4|mov|mkv|webm))"',
        r"([A-Za-z]:\\[^\s\"']+?\.(?:mp4|mov|mkv|webm))",
        r'"(/[^"]+?\.(?:mp4|mov|mkv|webm))"',
        r"(/[^\s\"']+?\.(?:mp4|mov|mkv|webm))",
    ):
        m = re.search(pat, topic, re.I)
        if m:
            return m.group(1)
    return ""


def _bds_prepare_media(topic: str, project_dir: str, notes: list) -> list:
    """Đưa video quay thật vào assets/video/ để phát clip động trực tiếp trong HyperFrames."""
    video = _bds_find_video(topic)
    if not video:
        return []
    if not os.path.isfile(video):
        notes.append(f"Không thấy video nguồn '{video}' trên máy — bỏ qua tư liệu video.")
        return []
    vid_dir = os.path.join(project_dir, "assets", "video")
    os.makedirs(vid_dir, exist_ok=True)
    dur = 0.0
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", video],
            capture_output=True, text=True, timeout=30)
        dur = float((out.stdout or "0").strip() or 0)
    except Exception:
        dur = 0.0
    dest = os.path.join(vid_dir, "quay-thuc-te.mp4")
    if os.path.splitext(video)[1].lower() == ".mp4":
        shutil.copy2(video, dest)
        ok = os.path.isfile(dest)
    else:
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", video, "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "22", "-an", "-pix_fmt", "yuv420p", dest],
            capture_output=True, timeout=180)
        ok = r.returncode == 0 and os.path.isfile(dest)
    if not ok:
        notes.append("Không đưa được video nguồn vào assets/video/ — bỏ qua.")
        return []
    rel = "assets/video/quay-thuc-te.mp4"
    if dur >= 18:
        starts = [round(dur * f, 1) for f in (0.04, 0.28, 0.54, 0.78)]
        roles = ["mo-dau", "tour", "tour", "mat-duong"]
        items = [(rel, r, t) for r, t in zip(roles, starts)]
    elif dur >= 8:
        items = [(rel, "mo-dau", 0.0), (rel, "tour", round(dur * 0.45, 1))]
    else:
        items = [(rel, "mo-dau", 0.0)]
    notes.append(f"Đã gắn video quay thực tế ({rel}, {dur:.1f}s) thành {len(items)} phân đoạn động trong Bảng 4.")
    return items


def _bds_set_voice(text: str, voice: str) -> str:
    """Gán/cập nhật dòng 'Giọng đọc' trong Bảng 1 của INPUT.md."""
    pat = re.compile(r"(\|\s*Giọng đọc\s*\|)[^|]*(\|)")
    if pat.search(text):
        return pat.sub(lambda m: f"{m.group(1)} {voice} {m.group(2)}", text, count=1)
    m = re.search(r"(\|\s*Tên dự án\s*\|[^\n]*\n)", text)
    if m:
        return text[: m.end()] + f"| Giọng đọc | {voice} |\n" + text[m.end():]
    return text


def _bds_input_text(topic: str, form: dict, skill: str, notes: list) -> str:
    """Nội dung INPUT.md: bảng người dùng dán sẵn → dùng nguyên văn; chưa
    có thì nhờ AI điền theo skill của server; AI không khả dụng → khung
    tối thiểu kèm ghi chú (engine tự bỏ cảnh thiếu dữ liệu, không bịa số)."""
    if "Tên dự án" in topic and "|" in topic:
        lines = [ln for ln in topic.splitlines() if not _bds_find_video(ln) or "|" in ln]
        text = "\n".join(lines).strip()
        if not text.startswith("#"):
            text = "# INPUT — BẢNG NHẬP LIỆU BĐS\n\n" + text
        notes.append("Dùng nguyên văn bảng dữ liệu người dùng dán cho INPUT.md.")
        return text
    if skill:
        try:
            raw = _sdk_generate(skill, BDS_INPUT_PROMPT.format(
                topic=topic, voice=form.get("voice", ""), seconds=form.get("seconds", 60)))
            text = raw.strip()
            if "```" in text:
                parts = text.split("```")
                text = parts[1] if len(parts) >= 3 else text.replace("```", "")
                text = text.strip()
            if "Tên dự án" in text and "Vị trí" in text:
                return text
            notes.append("AI trả bảng nhập liệu chưa đạt cấu trúc — dùng khung tối thiểu.")
        except SdkError as e:
            notes.append(f"AI lỗi khi điền bảng nhập liệu ({e}) — dùng khung tối thiểu.")
        except SdkUnavailable as e:
            notes.append(f"Chưa dùng được AI ({e}) — dùng khung tối thiểu.")
    first = next((ln.strip() for ln in topic.splitlines() if ln.strip()), "Review bất động sản")
    notes.append("INPUT.md mới ở khung tối thiểu: cần bổ sung 'Vị trí lô đất' (link Google Maps) và các thông số trước khi dựng — engine tự bỏ cảnh thiếu dữ liệu.")
    return (
        "# INPUT — BẢNG NHẬP LIỆU BĐS\n\n"
        "## Bảng 1 — Thông tin chính\n"
        "| Mục | Nội dung |\n|---|---|\n"
        "| Loại hình | |\n"
        f"| Tên dự án | {first[:80]} |\n"
        "| Vị trí | |\n"
        "| Phong cách | auto |\n"
        "| Kiểu mở đầu | auto |\n"
        "| Camera | auto |\n"
        "| Nhịp kịch bản | auto |\n"
        f"| Giọng đọc | {form.get('voice', '')} |\n"
        "| Nhạc | upbeat |\n| Phụ đề | không |\n\n"
        "## Ghi chú dữ liệu gốc\n\n" + topic + "\n"
    )


def _create_bds(form: dict, project_dir: str, skill: str, notes: list) -> dict:
    topic = (form.get("topic") or "").strip()
    if not topic:
        return {"ok": False, "code": "bad_request", "error": "Chưa có dữ liệu bất động sản để soạn INPUT.md"}
    media_items = _bds_prepare_media(topic, project_dir, notes)
    text = _bds_input_text(topic, form, skill, notes)
    voice = (form.get("voice") or "").strip()
    if voice:
        text = _bds_set_voice(text, voice)
    if media_items and "| assets/video/" not in text and "| assets/img/" not in text:
        rows = "\n".join(f"| {src} | | {role} | {trim} | |" for src, role, trim in media_items)
        text = (text.rstrip() + "\n\n## Bảng 4 — Ảnh & Video thực tế\n"
                "| File (ảnh/video) | Chữ chú thích | Khu vực / Cảnh | Từ giây | Câu đọc |\n"
                "|---|---|---|---|---|\n" + rows + "\n")
    with open(os.path.join(project_dir, "INPUT.md"), "w", encoding="utf-8") as f:
        f.write(text)
    notes.append("Đã tạo INPUT.md cho preset bds-review-sales — bước Dựng video sẽ chạy engine của preset (bản đồ vệ tinh, giọng đọc, nhạc, render) từ bảng này.")
    return {"ok": True, "mode": "create", "sentences": 0, "beats": 0, "notes": notes}


def do_create(req: dict) -> dict:
    form = req.get("form") or {}
    project_dir = req.get("project_dir") or ""
    if not project_dir or not os.path.isdir(project_dir):
        return {"ok": False, "code": "bad_request", "error": "project_dir không tồn tại"}
    skill = req.get("skill") or ""
    notes: list[str] = []
    preset_id = form.get("preset_id", "")
    family = STICKMAN_FAMILIES.get(preset_id)
    slug = os.path.basename(os.path.normpath(project_dir))
    if preset_id == "bds-review-sales":
        # Họ Bds: đầu ra của khâu soạn là INPUT.md (+ ảnh thật), không phải
        # script/storyboard — xem `_create_bds`.
        return _create_bds(form, project_dir, skill, notes)
    # Style trong storyboard.json la style cua engine cards (vd vox-explainer),
    # KHONG phai preset id: ban mau scaffold trong project_dir la nguon dung.
    # Ban sinh (AI hoac stub) thuong tra style = preset id khien cards.py tu
    # choi moi preset — doc style mau truoc va ep lai sau khi sinh.
    tpl_style = ""
    try:
        with open(os.path.join(project_dir, "storyboard.json"), encoding="utf-8") as f:
            tpl_style = (json.load(f).get("style") or "").strip()
    except Exception:
        tpl_style = ""
    try:
        if not skill:
            raise SdkUnavailable("Chưa nhận được skill từ server")
        if family == "split":
            prompt = CREATE_PROMPT_SPLIT.format(
                topic=form.get("topic", ""), preset_id=preset_id, slug=slug,
                voice=form.get("voice", ""), seconds=form.get("seconds", 60))
        elif family == "stagepan":
            prompt = CREATE_PROMPT_STAGEPAN.format(
                topic=form.get("topic", ""), preset_id=preset_id, slug=slug,
                voice=form.get("voice", ""), seconds=form.get("seconds", 60))
        else:
            prompt = CREATE_PROMPT.format(
                topic=form.get("topic", ""), preset_id=preset_id,
                style=tpl_style or preset_id,
                theme=form.get("theme", ""), voice=form.get("voice", ""), seconds=form.get("seconds", 60))
            prompt += _card_id_prompt_block(tpl_style or preset_id)
        raw = _sdk_generate(skill, prompt)
        data = _extract_json_object(raw)
        script, storyboard = data.get("script"), data.get("storyboard")
        if script is None or storyboard is None:
            return {"ok": False, "code": "validation", "error": "AI không trả đủ script + storyboard"}
    except SdkError as e:
        return {"ok": False, "code": "sdk_error", "error": f"Antigravity SDK lỗi: {e}"}
    except SdkUnavailable as e:
        if family:
            script, storyboard = _stub_stickman(form, family)
        else:
            script, storyboard = _stub_create(form)
        notes.append(f"DEV STUB: chưa dùng AI thật ({e}). Kịch bản dưới đây do bộ sinh tất định tạo để chạy thông chuỗi.")
    if family:
        # Storyboard stickman theo schema của engine — không ép style/theme của
        # họ cards; slug luôn là slug của thư mục dự án.
        storyboard["slug"] = slug
    elif tpl_style:
        storyboard["style"] = tpl_style
    # Model đôi khi nhồi cả đoạn văn vào một sentence (vài nghìn ký tự):
    # tách về <= 500 ký tự/câu trước khi validate, kẻo fail toàn bộ lần tạo.
    script, storyboard = sentence_split.normalize_script(script, storyboard)
    if family:
        script, storyboard = _resync_stickman(script, storyboard, family)
    _repair_card_ids(storyboard, notes)
    _repair_image_refs(storyboard, project_dir, notes)
    errors = validator.validate(script, storyboard)
    if errors:
        return {"ok": False, "code": "validation", "error": "; ".join(errors)}
    _write_json(os.path.join(project_dir, "script.json"), script)
    _write_json(os.path.join(project_dir, "storyboard.json"), storyboard)
    units = storyboard.get("shots") or storyboard.get("beats") or []
    return {"ok": True, "mode": "create", "sentences": len(script["sentences"]), "beats": len(units), "notes": notes}


def do_edit(req: dict) -> dict:
    project_dir = req.get("project_dir") or ""
    if not project_dir or not os.path.isdir(project_dir):
        return {"ok": False, "code": "bad_request", "error": "project_dir không tồn tại"}
    old_script = req.get("script") or {}
    old_sb = req.get("storyboard") or {}
    instruction = (req.get("instruction") or "").strip()
    if not instruction:
        return {"ok": False, "code": "bad_request", "error": "Thiếu yêu cầu chỉnh sửa"}
    prompt = (
        "Yêu cầu chỉnh sửa: " + instruction
        + "\n\nstoryboard hiện tại:\n" + json.dumps(old_sb, ensure_ascii=False)
        + "\n\nscript hiện tại:\n" + json.dumps(old_script, ensure_ascii=False)
    )
    sb_family = validator.storyboard_family(old_sb)
    system = EDIT_SYSTEM_STICKMAN if sb_family in ("split", "stagepan") else EDIT_SYSTEM
    if sb_family == "cards":
        system += _card_id_prompt_block((old_sb.get("style") or "").strip())
    try:
        raw = _sdk_generate(system, prompt)
    except SdkError as e:
        return {"ok": False, "code": "sdk_error", "error": f"Antigravity SDK lỗi: {e}"}
    except SdkUnavailable as e:
        return {"ok": False, "code": "sdk_unavailable", "error": str(e)}
    try:
        data = _extract_json_object(raw)
    except ValueError as e:
        return {"ok": False, "code": "validation", "error": str(e)}
    new_script = data.get("script") or old_script
    new_sb = data.get("storyboard") or old_sb
    if old_sb.get("style"):
        new_sb["style"] = old_sb["style"]
    new_script, new_sb = sentence_split.normalize_script(new_script, new_sb)
    if sb_family in ("split", "stagepan"):
        new_script, new_sb = _resync_stickman(new_script, new_sb, sb_family)
    _repair_card_ids(new_sb, [])
    _repair_image_refs(new_sb, project_dir, [])
    errors = validator.validate(new_script, new_sb)
    if errors:
        return {"ok": False, "code": "validation", "error": "; ".join(errors)}
    _write_json(os.path.join(project_dir, "storyboard.json"), new_sb)
    if new_script != old_script:
        _write_json(os.path.join(project_dir, "script.json"), new_script)
    return {"ok": True, "mode": "edit", "summary": diff_summary(old_script, new_script, old_sb, new_sb)}


def main() -> int:
    try:
        req = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "code": "bad_request", "error": f"stdin không phải JSON: {e}"}, ensure_ascii=False))
        return 1
    mode = req.get("mode")
    if mode == "create":
        result = do_create(req)
    elif mode == "edit":
        result = do_edit(req)
    else:
        result = {"ok": False, "code": "bad_request", "error": f"mode không hợp lệ: {mode!r}"}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
