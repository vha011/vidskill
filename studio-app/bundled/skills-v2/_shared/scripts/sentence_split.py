#!/usr/bin/env python3
"""Tự động chia câu thoại dài quá giới hạn của validator (TEXT_MAX = 500).

Bối cảnh: model qua router đôi khi trả nguyên cả đoạn văn trong MỘT
sentence (vài nghìn ký tự) dù prompt đã ghi "mỗi câu tối đa 500 ký tự".
validator.py chặn cứng 500 ký tự/câu nên toàn bộ lần tạo fail ở khâu
validate. Module này là lớp chuẩn hoá tất định chạy TRƯỚC validator trong
antigravity_runner (cả Create lẫn Edit — hai đường đều qua đó):

* sentence nào dài quá giới hạn thì tách thành nhiều sentence, giữ nguyên
  toàn bộ nội dung chữ;
* storyboard.beats tham chiếu câu theo from/to (1-based, phủ kín theo thứ
  tự) nên phải ánh xạ lại theo vị trí câu mới sau khi tách.

Thứ tự ưu tiên khi tách một đoạn quá dài:
1. Ranh giới hết câu tiếng Việt: . ! ? … (kể cả khi có dấu ngoặc kép đóng
   ngay sau dấu câu). Mỗi câu con thành một sentence riêng.
2. Một câu đơn vẫn quá dài: tách tại ; rồi , rồi — và đóng gói các mảnh
   lại gần giới hạn (các mảnh vốn thuộc cùng một câu gốc).
3. Vẫn không có ranh giới: cắt tại biên từ (khoảng trắng cuối cùng trong
   giới hạn); bất đắc dĩ mới cắt cứng đúng giới hạn ký tự.

Trường pause: các mảnh giữa của một câu gốc nhận pause "sentence"; mảnh
cuối giữ nguyên pause của câu gốc (nhịp scene/question nằm ở cuối câu).
Mọi field khác của sentence được sao nguyên sang từng mảnh.
"""
from __future__ import annotations

import re

try:
    from validator import TEXT_MAX
except Exception:  # chạy độc lập ngoài thư mục scripts
    TEXT_MAX = 500

# Hết câu: dấu kết thúc, có thể kèm dấu đóng ngoặc/ngoặc kép, rồi khoảng trắng.
_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+|(?<=[.!?…][\"\'\u201d\u2019\u00bb])\s+")
# Ranh giới yếu hơn cho một câu đơn quá dài (dấu ở cuối mảnh bên trái).
_WEAK_BOUNDARIES = [
    re.compile(r"(?<=;)\s+"),
    re.compile(r"(?<=,)\s+"),
    re.compile(r"(?<=\u2014)\s+"),
]


def _pack(pieces: list[str], limit: int) -> list[str]:
    """Đóng gói các mảnh liên tiếp thành chunk <= limit (nối bằng 1 khoảng trắng)."""
    chunks: list[str] = []
    cur = ""
    for piece in pieces:
        if not cur:
            cur = piece
        elif len(cur) + 1 + len(piece) <= limit:
            cur = cur + " " + piece
        else:
            chunks.append(cur)
            cur = piece
    if cur:
        chunks.append(cur)
    return chunks


def _hard_split(text: str, limit: int) -> list[str]:
    """Cắt tại biên từ; một từ đơn dài hơn limit thì cắt cứng tại limit."""
    out: list[str] = []
    rest = text
    while len(rest) > limit:
        cut = rest.rfind(" ", 0, limit + 1)
        if cut <= 0:
            out.append(rest[:limit])
            rest = rest[limit:]
        else:
            out.append(rest[:cut])
            rest = rest[cut + 1:]
    if rest:
        out.append(rest)
    return out


def _split_oversize(segment: str, limit: int, level: int = 0) -> list[str]:
    """Tách một câu đơn quá dài bằng các ranh giới yếu dần, cuối cùng cắt cứng."""
    if len(segment) <= limit:
        return [segment]
    if level < len(_WEAK_BOUNDARIES):
        parts = [p for p in _WEAK_BOUNDARIES[level].split(segment) if p]
        if len(parts) > 1:
            pieces: list[str] = []
            for part in parts:
                pieces.extend(_split_oversize(part, limit, level + 1))
            return _pack(pieces, limit)
    return _hard_split(segment, limit)


def split_text(text: str, limit: int = TEXT_MAX) -> list[str]:
    """Chia một đoạn text thành các mảnh đều <= limit, giữ nguyên nội dung chữ."""
    if len(text) <= limit:
        return [text]
    segments = [s for s in _SENTENCE_END.split(text) if s]
    if len(segments) <= 1:
        return _split_oversize(text, limit)
    out: list[str] = []
    for segment in segments:
        out.extend(_split_oversize(segment, limit))
    return out


def normalize_script(script, storyboard):
    """Tách mọi sentence dài quá TEXT_MAX và ánh xạ lại beats.from/to.

    Trả (script, storyboard) mới nếu có câu bị tách; trả nguyên bản nếu
    không có gì thay đổi. Beat nào có from/to không hợp lệ thì giữ nguyên
    (validator sẽ báo lỗi như cũ).
    """
    if not isinstance(script, dict):
        return script, storyboard
    sentences = script.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return script, storyboard
    new_sentences: list = []
    spans: list[tuple[int, int]] = []  # (đầu, cuối) 0-based của câu cũ trong mảng mới
    changed = False
    for sentence in sentences:
        start = len(new_sentences)
        text = sentence.get("text") if isinstance(sentence, dict) else None
        if isinstance(text, str) and len(text) > TEXT_MAX:
            pieces = split_text(text)
            if len(pieces) > 1:
                changed = True
                for j, piece in enumerate(pieces):
                    clone = dict(sentence)
                    clone["text"] = piece
                    if j < len(pieces) - 1:
                        clone["pause"] = "sentence"
                    new_sentences.append(clone)
            else:
                new_sentences.append(sentence)
        else:
            new_sentences.append(sentence)
        spans.append((start, len(new_sentences) - 1))
    if not changed:
        return script, storyboard
    new_script = dict(script)
    new_script["sentences"] = new_sentences
    new_storyboard = storyboard
    if isinstance(storyboard, dict) and isinstance(storyboard.get("beats"), list):
        new_beats: list = []
        for beat in storyboard["beats"]:
            if not isinstance(beat, dict):
                new_beats.append(beat)
                continue
            frm, to = beat.get("from"), beat.get("to")
            valid = (
                isinstance(frm, int) and not isinstance(frm, bool)
                and isinstance(to, int) and not isinstance(to, bool)
                and 1 <= frm <= len(spans) and 1 <= to <= len(spans)
            )
            if valid:
                clone = dict(beat)
                clone["from"] = spans[frm - 1][0] + 1
                clone["to"] = spans[to - 1][1] + 1
                new_beats.append(clone)
            else:
                new_beats.append(beat)
        new_storyboard = dict(storyboard)
        new_storyboard["beats"] = new_beats
    return new_script, new_storyboard
