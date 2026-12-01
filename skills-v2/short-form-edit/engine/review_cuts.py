#!/usr/bin/env python3
"""Duyệt đề xuất cắt của herk cut-mistakes một cách an toàn, rồi ghi assets/approved-cuts.json.

  python review_cuts.py <project> [--transcript assets/raw.silence-transcript.json]
                        [--candidates assets/raw.cut-candidates.json] [--max-cut 6] [--max-share 0.2]

Vì sao cần: bộ dò của herk dựa trên độ giống nhau giữa các đoạn, có thể đề xuất "cắt, độ tin cậy cao"
cả đoạn dài gồm phần mở đầu, và bỏ sót câu nói lại ngắn. Model mạnh đọc lại và loại được; model nhẹ thì không.
Script này:
  1. LOẠI đề xuất nguy hiểm: dài hơn --max-cut giây, xóa hơn --max-share số từ, hoặc xóa câu đầu tiên.
  2. NHẬN stutter/false_start ngắn của herk.
  3. TỰ TÌM câu nói lại: hai câu liền nhau mở đầu bằng cùng 2 từ -> cắt câu trước, cắt ở giữa khoảng lặng.
Kết quả: assets/approved-cuts.json (đưa thẳng vào apply-cuts.mjs) + assets/cut-review.md để người/AI xem lại.
Sửa tay approved-cuts.json nếu muốn giữ/bỏ một chỗ cắt.
"""
import argparse
import json
import os
import re

SENT_END = ".?!…"


def norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def load_words(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [w for w in data["words"] if w.get("type", "word") == "word" and w.get("text", "").strip()]


def sentences(words, gap=0.5):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or w["text"][-1:] in SENT_END or nxt["start"] - w["end"] >= gap:
            out.append(cur)
            cur = []
    return out


def silence_mid(words, i):
    """Điểm giữa khoảng lặng ngay trước từ i (cắt ở đó để không xén âm cuối/đầu)."""
    if i == 0:
        return max(0.0, words[0]["start"] - 0.05)
    return round((words[i - 1]["end"] + words[i]["start"]) / 2, 3)


def find_restarts(words):
    found = []
    sents = sentences(words)
    for a, b in zip(sents, sents[1:]):
        ka = [norm(words[i]["text"]) for i in a[:2]]
        kb = [norm(words[i]["text"]) for i in b[:2]]
        if len(ka) == 2 and ka == kb and len(a) <= len(b) + 2:
            text = " ".join(words[i]["text"] for i in a)
            found.append({"start": silence_mid(words, a[0]), "end": silence_mid(words, b[0]),
                          "reason": f"nói lại: bỏ lần đầu \"{text}\"", "removes": text, "source": "restart"})
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--transcript", default="assets/raw.silence-transcript.json")
    ap.add_argument("--candidates", default="assets/raw.cut-candidates.json")
    ap.add_argument("--out", default="assets/approved-cuts.json")
    ap.add_argument("--max-cut", type=float, default=6.0)
    ap.add_argument("--max-share", type=float, default=0.2)
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    words = load_words(os.path.join(proj, a.transcript))
    first_sentence_end = words[sentences(words)[0][-1]]["end"]
    cand_path = os.path.join(proj, a.candidates)
    cands = json.load(open(cand_path, encoding="utf-8"))["candidates"] if os.path.isfile(cand_path) else []

    rows, cuts = [], []
    for c in cands:
        s, e = float(c["cut"]["start"]), float(c["cut"]["end"])
        removed = sum(1 for w in words if w["start"] >= s - 0.01 and w["end"] <= e + 0.01)
        why = None
        if e - s > a.max_cut:
            why = f"dài {e - s:.1f}s > {a.max_cut:g}s"
        elif removed > a.max_share * len(words):
            why = f"xóa {removed}/{len(words)} từ"
        elif s < first_sentence_end and c.get("type") == "retake":
            why = "xóa câu mở đầu"
        elif c.get("type") not in ("stutter", "false_start", "retake"):
            why = f"loại {c.get('type')} không tự duyệt"
        ok = why is None and c.get("recommend") == "cut"
        rows.append(("NHẬN" if ok else "LOẠI", c.get("type"), s, e, c.get("removes", ""), why or c.get("note", "")))
        if ok:
            cuts.append({"start": s, "end": e, "reason": f"{c.get('type')}: {c.get('removes', '')}"})

    for r in find_restarts(words):
        if any(r["start"] < c["end"] and c["start"] < r["end"] for c in cuts):
            continue
        cuts.append({k: r[k] for k in ("start", "end", "reason")})
        rows.append(("NHẬN", "restart", r["start"], r["end"], r["removes"], "hai câu liền nhau cùng mở đầu"))

    cuts.sort(key=lambda c: c["start"])
    out = os.path.join(proj, a.out)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"cuts": cuts}, f, ensure_ascii=False, indent=2)
    md = ["# Duyệt chỗ cắt", "", "| Quyết định | Loại | Từ (s) | Đến (s) | Bỏ đi | Lý do |", "|---|---|---|---|---|---|"]
    md += [f"| {d} | {t} | {s:.2f} | {e:.2f} | {txt[:80]} | {why} |" for d, t, s, e, txt, why in rows]
    with open(os.path.join(proj, "assets", "cut-review.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md[2:]))
    print(f"\n-> {out}: {len(cuts)} chỗ cắt, tổng {sum(c['end'] - c['start'] for c in cuts):.2f}s")


if __name__ == "__main__":
    main()
