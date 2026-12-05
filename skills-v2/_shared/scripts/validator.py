#!/usr/bin/env python3
"""Validate script.json + storyboard.json theo schema công khai của Vidskill Studio.

Dùng cho cả hai luồng của antigravity_runner:
* Create (Form): AI sinh script + storyboard từ skill tối giản lấy từ server.
* Edit (Chat): AI chỉ được nạp storyboard hiện tại + schema công khai này,
  tuyệt đối không nạp SKILL.md.

Giới hạn độ dài field là lớp chặn prompt-injection: nội dung một cảnh không
thể chứa cả một tài liệu dài bị moi ra (mỗi câu thoại <= 500 ký tự, mọi chuỗi
trong slots/images/config <= 500 ký tự).
"""
from __future__ import annotations

import json
import sys

# Windows: ép stdio sang UTF-8 để thông báo lỗi tiếng Việt không chết vì charmap.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

TEXT_MAX = 500
SENTENCES_MAX = 240
BEATS_MAX = 120
PAUSES = {"sentence", "scene", "question"}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_script(script) -> list[str]:
    errors: list[str] = []
    if not isinstance(script, dict):
        return ["script phải là một object JSON"]
    voice = script.get("voice")
    if not isinstance(voice, str) or not voice.strip():
        errors.append("script.voice phải là chuỗi không rỗng")
    pauses = script.get("pauses")
    if not isinstance(pauses, dict):
        errors.append("script.pauses phải là object {sentence, scene, question}")
    else:
        for key in ("sentence", "scene", "question"):
            if not _is_number(pauses.get(key)) or pauses[key] < 0:
                errors.append(f"script.pauses.{key} phải là số >= 0")
    for key in ("lead", "tail"):
        if not _is_number(script.get(key)) or script[key] < 0:
            errors.append(f"script.{key} phải là số >= 0")
    sentences = script.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        errors.append("script.sentences phải là mảng không rỗng")
        return errors
    if len(sentences) > SENTENCES_MAX:
        errors.append(f"script.sentences vượt quá {SENTENCES_MAX} câu")
    for i, s in enumerate(sentences):
        if not isinstance(s, dict):
            errors.append(f"sentences[{i}] phải là object")
            continue
        text = s.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"sentences[{i}].text phải là chuỗi không rỗng")
        elif len(text) > TEXT_MAX:
            errors.append(f"sentences[{i}].text dài {len(text)} ký tự, vượt giới hạn {TEXT_MAX}")
        if s.get("pause") not in PAUSES:
            errors.append(f"sentences[{i}].pause phải thuộc {sorted(PAUSES)}")
    return errors


def _check_slot_strings(node, path: str, errors: list[str]) -> None:
    if isinstance(node, str):
        if len(node) > TEXT_MAX:
            errors.append(f"{path} dài {len(node)} ký tự, vượt giới hạn {TEXT_MAX}")
    elif isinstance(node, dict):
        for key, value in node.items():
            _check_slot_strings(value, f"{path}.{key}", errors)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            _check_slot_strings(value, f"{path}[{i}]", errors)


def validate_storyboard(storyboard, sentence_count: int | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(storyboard, dict):
        return ["storyboard phải là một object JSON"]
    style = storyboard.get("style")
    if not isinstance(style, str) or not style.strip():
        errors.append("storyboard.style phải là chuỗi không rỗng (preset id)")
    if not isinstance(storyboard.get("theme", ""), str):
        errors.append("storyboard.theme phải là chuỗi")
    beats = storyboard.get("beats")
    if not isinstance(beats, list) or not beats:
        errors.append("storyboard.beats phải là mảng không rỗng")
        return errors
    if len(beats) > BEATS_MAX:
        errors.append(f"storyboard.beats vượt quá {BEATS_MAX} beat")
    expected_from = 1
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            errors.append(f"beats[{i}] phải là object")
            continue
        card = beat.get("card")
        if not isinstance(card, str) or not card.strip():
            errors.append(f"beats[{i}].card phải là chuỗi không rỗng")
        frm, to = beat.get("from"), beat.get("to")
        if not isinstance(frm, int) or isinstance(frm, bool) or not isinstance(to, int) or isinstance(to, bool) or frm < 1 or to < frm:
            errors.append(f"beats[{i}].from/to không hợp lệ ({frm!r}..{to!r})")
            continue
        if sentence_count is not None:
            if frm != expected_from:
                errors.append(f"beats[{i}].from={frm}, kỳ vọng {expected_from} (các beat phải phủ kín câu theo thứ tự)")
            if to > sentence_count:
                errors.append(f"beats[{i}].to={to} vượt số câu {sentence_count}")
            expected_from = to + 1
        for key in ("slots", "images", "config"):
            value = beat.get(key, {})
            if not isinstance(value, dict):
                errors.append(f"beats[{i}].{key} phải là object")
            else:
                _check_slot_strings(value, f"beats[{i}].{key}", errors)
    if sentence_count is not None and beats and expected_from != sentence_count + 1:
        errors.append(f"beats phủ tới câu {expected_from - 1} nhưng script có {sentence_count} câu")
    return errors


def _check_text_field(obj, key: str, path: str, errors: list[str]) -> None:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path}.{key} phải là chuỗi không rỗng")
    elif len(value) > TEXT_MAX:
        errors.append(f"{path}.{key} dài {len(value)} ký tự, vượt giới hạn {TEXT_MAX}")


def validate_storyboard_split(storyboard, sentence_count: int | None = None) -> list[str]:
    """Schema của stickman-split-comedy: shots[] — mỗi câu thoại đúng một shot."""
    errors: list[str] = []
    shots = storyboard.get("shots")
    if not isinstance(shots, list) or not shots:
        return ["storyboard.shots phải là mảng không rỗng"]
    if len(shots) > BEATS_MAX:
        errors.append(f"storyboard.shots vượt quá {BEATS_MAX} shot")
    if sentence_count is not None and len(shots) != sentence_count:
        errors.append(
            f"shots có {len(shots)} shot nhưng script có {sentence_count} câu (mỗi câu một shot)")
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append(f"shots[{i}] phải là object")
            continue
        _check_text_field(shot, "text", f"shots[{i}]", errors)
        for key in ("speaker", "location"):
            value = shot.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"shots[{i}].{key} phải là chuỗi không rỗng")
        dur = shot.get("duration")
        if dur is not None and (not _is_number(dur) or dur <= 0):
            errors.append(f"shots[{i}].duration phải là số > 0")
    return errors


def validate_storyboard_stagepan(storyboard, sentence_count: int | None = None) -> list[str]:
    """Schema của stickman-stage-pan: beats[] có speaker + cảm xúc hai nhân vật."""
    errors: list[str] = []
    beats = storyboard.get("beats")
    if not isinstance(beats, list) or not beats:
        return ["storyboard.beats phải là mảng không rỗng"]
    if len(beats) > BEATS_MAX:
        errors.append(f"storyboard.beats vượt quá {BEATS_MAX} beat")
    if sentence_count is not None and len(beats) != sentence_count:
        errors.append(
            f"beats có {len(beats)} beat nhưng script có {sentence_count} câu (mỗi câu một beat)")
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            errors.append(f"beats[{i}] phải là object")
            continue
        _check_text_field(beat, "text", f"beats[{i}]", errors)
        for key in ("speaker", "left_emotion", "right_emotion"):
            value = beat.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"beats[{i}].{key} phải là chuỗi không rỗng")
        dur = beat.get("duration")
        if dur is not None and (not _is_number(dur) or dur <= 0):
            errors.append(f"beats[{i}].duration phải là số > 0")
    return errors


def validate_storyboard_finpath(storyboard, sentence_count: int | None = None) -> list[str]:
    """Schema của finpath-editorial-9x16: scenes[] với type, stage và trường hiển thị."""
    errors: list[str] = []
    scenes = storyboard.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return ["storyboard.scenes phải là mảng không rỗng"]
    if len(scenes) > BEATS_MAX:
        errors.append(f"storyboard.scenes vượt quá {BEATS_MAX} cảnh")
    for i, sc in enumerate(scenes):
        if not isinstance(sc, dict):
            errors.append(f"scenes[{i}] phải là object")
            continue
        for key in ("type", "stage"):
            value = sc.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"scenes[{i}].{key} phải là chuỗi không rỗng")
        if sentence_count is not None and "from_sentence" in sc and "to_sentence" in sc:
            frm, to = sc.get("from_sentence"), sc.get("to_sentence")
            if (not isinstance(frm, int) or isinstance(frm, bool)
                    or not isinstance(to, int) or isinstance(to, bool)
                    or frm < 1 or to < frm or to > sentence_count):
                errors.append(f"scenes[{i}].from_sentence/to_sentence không hợp lệ ({frm!r}..{to!r})")
        _check_slot_strings(sc, f"scenes[{i}]", errors)
    return errors


def validate_storyboard_georoute(storyboard, sentence_count: int | None = None) -> list[str]:
    """Schema của illustrated-geo-route: route_hubs + beats[] có text/focus."""
    errors: list[str] = []
    beats = storyboard.get("beats")
    if not isinstance(beats, list) or not beats:
        return ["storyboard.beats phải là mảng không rỗng"]
    if len(beats) > BEATS_MAX:
        errors.append(f"storyboard.beats vượt quá {BEATS_MAX} beat")
    if sentence_count is not None and len(beats) != sentence_count:
        errors.append(f"beats có {len(beats)} beat nhưng script có {sentence_count} câu")
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict):
            errors.append(f"beats[{i}] phải là object")
            continue
        _check_text_field(beat, "text", f"beats[{i}]", errors)
        _check_slot_strings(beat, f"beats[{i}]", errors)
    return errors


def validate_storyboard_native_html(storyboard) -> list[str]:
    """Schema mở cho các preset có compiler HTML riêng (chronicle, dossier, geo-map, chibi, pro-*)."""
    errors: list[str] = []
    if not isinstance(storyboard, dict):
        return ["storyboard phải là một object JSON"]
    units = None
    for key in ("beats", "scenes", "pages"):
        v = storyboard.get(key)
        if isinstance(v, list) and v:
            units = v
            break
    if not units:
        return ["storyboard phải có mảng beats / scenes / pages không rỗng"]
    if len(units) > BEATS_MAX:
        errors.append(f"storyboard vượt quá {BEATS_MAX} cảnh")
    _check_slot_strings(storyboard, "storyboard", errors)
    return errors


def storyboard_family(storyboard) -> str:
    """Họ schema của storyboard: "split" | "stagepan" | "finpath" | "georoute" | "native_html" | "cards"."""
    if isinstance(storyboard, dict):
        shots = storyboard.get("shots")
        if isinstance(shots, list) and shots:
            return "split"
        scenes = storyboard.get("scenes")
        if isinstance(scenes, list) and scenes:
            if any(isinstance(s, dict) and "stage" in s for s in scenes):
                return "finpath"
            return "native_html"
        if isinstance(storyboard.get("pages"), list) and storyboard["pages"]:
            return "native_html"
        beats = storyboard.get("beats")
        if isinstance(beats, list) and beats:
            if isinstance(storyboard.get("route_hubs"), list):
                return "georoute"
            if all(isinstance(b, dict) and "speaker" in b for b in beats):
                return "stagepan"
            if all(isinstance(b, dict) and "card" not in b for b in beats):
                return "native_html"
    return "cards"


def validate(script, storyboard) -> list[str]:
    errors = validate_script(script)
    count = None
    if isinstance(script, dict) and isinstance(script.get("sentences"), list):
        count = len(script["sentences"])
    family = storyboard_family(storyboard)
    if family == "split":
        errors += validate_storyboard_split(storyboard, count)
    elif family == "stagepan":
        errors += validate_storyboard_stagepan(storyboard, count)
    elif family == "finpath":
        errors += validate_storyboard_finpath(storyboard, count)
    elif family == "georoute":
        errors += validate_storyboard_georoute(storyboard, count)
    elif family == "native_html":
        errors += validate_storyboard_native_html(storyboard)
    else:
        errors += validate_storyboard(storyboard, count)
    return errors


def main(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Validate script.json + storyboard.json")
    parser.add_argument("--script", required=True)
    parser.add_argument("--storyboard", required=True)
    args = parser.parse_args(argv)
    with open(args.script, encoding="utf-8") as f:
        script = json.load(f)
    with open(args.storyboard, encoding="utf-8") as f:
        storyboard = json.load(f)
    errors = validate(script, storyboard)
    print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
