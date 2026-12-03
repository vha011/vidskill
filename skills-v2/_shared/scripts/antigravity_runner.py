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
{{"script": {{"voice": "{voice}", "pauses": {{"sentence": 0.35, "scene": 0.9, "question": 1.4}},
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
        "pauses": {"sentence": 0.35, "scene": 0.9, "question": 1.4},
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
