#!/usr/bin/env python3
"""Unit test cho sentence_split — chạy: python test_sentence_split.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sentence_split  # noqa: E402
import validator  # noqa: E402

MAX = validator.TEXT_MAX


def words(text):
    return " ".join(text.split())


def make_paragraph(target=2778):
    base_sentences = [
        "Ngày xửa ngày xưa, ở một làng quê yên bình nằm bên dòng sông xanh, có một cậu bé chăn trâu tên là Tí.",
        "Mỗi buổi sáng, khi sương còn phủ trắng mặt đồng, Tí lại dắt trâu ra bãi cỏ non và ngồi hát vang dưới gốc đa già.",
        "Người dân trong làng ai cũng quý Tí vì cậu hiền lành, chăm chỉ và luôn sẵn lòng giúp đỡ mọi người xung quanh!",
        "Một hôm, trời bỗng nổi cơn giông lớn; mưa trút xuống như thác, nước sông dâng cao cuốn theo bao nhiêu cành khô và lá mục.",
        "Tí vội vàng chạy đi tìm con trâu đang lạc giữa bãi bồi, lòng lo lắng không yên vì đó là tài sản quý nhất của gia đình.",
        "Bạn có đoán được điều gì đã xảy ra tiếp theo không? Khi mưa tạnh, một cầu vồng rực rỡ hiện lên phía chân trời xa.",
        "Từ hôm đó, Tí hiểu rằng lòng dũng cảm và tình yêu thương sẽ giúp con người vượt qua mọi khó khăn trong cuộc sống…",
        "Câu chuyện nhỏ này vẫn được người già trong làng kể lại cho con cháu nghe vào những đêm trăng sáng bên bếp lửa hồng.",
    ]
    text = " ".join(base_sentences)
    filler_sentence = "Và cứ thế, ngày này qua ngày khác, cuộc sống bình dị nơi làng quê vẫn trôi đi êm đềm như dòng sông quê hương."
    while len(text) + 1 + len(filler_sentence) <= target:
        text = text + " " + filler_sentence
    gap = target - len(text)
    if gap >= 2:
        text = text + " " + "a" * (gap - 2) + "."
    elif gap == 1:
        text = text + "."
    assert len(text) == target, (len(text), target)
    return text


def base_script(sentences):
    return {
        "voice": "Mai Anh",
        "pauses": {"sentence": 0.35, "scene": 0.9, "question": 1.4},
        "lead": 0.4,
        "tail": 0.8,
        "sentences": sentences,
    }


def check_all_pieces_le(script):
    for i, s in enumerate(script["sentences"]):
        assert len(s["text"]) <= MAX, (i, len(s["text"]))


def test_long_paragraph_split_and_beats_remap():
    long_text = make_paragraph(2778)
    script = base_script([
        {"text": "Câu mở đầu ngắn gọn.", "pause": "sentence"},
        {"text": long_text, "pause": "scene"},
        {"text": "Câu kết thúc chương trình.", "pause": "scene"},
    ])
    storyboard = {
        "style": "vox-explainer",
        "theme": "",
        "beats": [
            {"card": "c1", "from": 1, "to": 2, "slots": {}, "images": {}, "config": {}},
            {"card": "c2", "from": 3, "to": 3, "slots": {}, "images": {}, "config": {}},
        ],
    }
    new_script, new_sb = sentence_split.normalize_script(script, storyboard)
    check_all_pieces_le(new_script)
    # Nội dung chữ được giữ nguyên (chuẩn hoá khoảng trắng ở các điểm tách).
    joined_new = " ".join(s["text"] for s in new_script["sentences"])
    joined_old = " ".join(s["text"] for s in script["sentences"])
    assert words(joined_new) == words(joined_old)
    # Số câu tăng, validator phải qua sạch (gồm cả phủ kín beat theo thứ tự).
    assert len(new_script["sentences"]) > 3
    errors = validator.validate(new_script, new_sb)
    assert errors == [], errors
    # Beat 1 phủ câu 1 + toàn bộ mảnh của câu dài; beat 2 là câu cuối.
    n = len(new_script["sentences"])
    assert new_sb["beats"][0]["from"] == 1 and new_sb["beats"][0]["to"] == n - 1
    assert new_sb["beats"][1]["from"] == n and new_sb["beats"][1]["to"] == n
    # Pause: mảnh cuối của câu gốc giữ "scene", các mảnh giữa là "sentence".
    pieces = new_script["sentences"][1:-1]
    assert pieces[-1]["pause"] == "scene"
    assert all(p["pause"] == "sentence" for p in pieces[:-1])
    print(f"  paragraph: 2778 -> {len(pieces)} pieces, total sentences {n}")


def test_single_sentence_with_commas():
    clause = "người nông dân cần cù làm việc trên cánh đồng rộng lớn xanh mướt"
    text = ", ".join([clause] * 14) + "."
    assert len(text) > MAX
    pieces = sentence_split.split_text(text)
    assert len(pieces) >= 2
    assert all(len(p) <= MAX for p in pieces)
    assert words(" ".join(pieces)) == words(text)


def test_hard_cut_single_token():
    text = "x" * 1200
    pieces = sentence_split.split_text(text)
    assert [len(p) for p in pieces] == [500, 500, 200]
    assert "".join(pieces) == text


def test_boundary_lengths():
    exact = "a" * 499 + "."
    assert len(exact) == 500
    assert sentence_split.split_text(exact) == [exact]
    over = "a" * 500 + "."
    pieces = sentence_split.split_text(over)
    assert all(len(p) <= MAX for p in pieces)
    assert "".join(pieces) == over


def test_short_script_unchanged():
    script = base_script([{"text": "Câu ngắn.", "pause": "sentence"}])
    storyboard = {"style": "s", "theme": "", "beats": [
        {"card": "c", "from": 1, "to": 1, "slots": {}, "images": {}, "config": {}}]}
    new_script, new_sb = sentence_split.normalize_script(script, storyboard)
    assert new_script is script and new_sb is storyboard


def main():
    tests = [
        test_long_paragraph_split_and_beats_remap,
        test_single_sentence_with_commas,
        test_hard_cut_single_token,
        test_boundary_lengths,
        test_short_script_unchanged,
    ]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"ALL {len(tests)} TESTS PASSED")


if __name__ == "__main__":
    main()
