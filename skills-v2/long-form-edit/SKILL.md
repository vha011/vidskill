---
name: long-form-edit
description: Dựng trọn một video người nói dài (YouTube 16:9, vài phút đến vài chục phút) theo quy trình edit-video của herk-edit-kit — chép lời, cắt lặng, duyệt lỗi nói, thiết kế lớp hình theo câu chuyện, đồ họa động, kiểm tra trước khi render. Bản chép từ edit-video của herk, chạy 100% trên máy (transcribe_vi.py, Muse, VieNeu-TTS); có đường cho model nhẹ (Hydrogen) dùng chung bộ công cụ với short-form-edit.
---

# long-form-edit (vidskill) — video người nói dài kiểu herk

Chép từ `edit-video` của [herk-edit-kit](https://github.com/nateherkai/herk-edit-kit) (MIT, Nate Herk — xem `../short-form-edit/HERK-LICENSE.txt`), đổi tên cho rõ: video dài 16:9. Reel/Short dùng `short-form-edit`.

Giữ trọn bản quay gốc trong `video-projects/<slug>/`. Đọc brief hoặc `DESIGN.md` của dự án. Thiếu hướng hình ảnh thì đề xuất một kiểu từ `<ROOT>/herk-edit-kit/style-library/registry.json` dựa trên nội dung.

Đường dẫn (`<ROOT>`, `<PY>`, `<SK>`, `<P>`) và bảng thay dịch vụ giống hệt `short-form-edit/SKILL.md`: chép lời bằng `transcribe_vi.py` (không ElevenLabs), clip/ảnh AI bằng Muse (không Kie), giọng AI bằng VieNeu-TTS.

## Quy trình

1. **Kiểm tra nguồn:** `ffprobe` thời lượng, luồng, độ phân giải. Chép video vào `<P>/assets/raw.mp4`.
2. **Chép lời trên máy:** `<PY> <SK>/_shared/scripts/transcribe_vi.py <P>/assets/raw.mp4 --lang vi --model medium` (máy có GPU: `--model large-v3`). Đã có transcript khớp đúng video thì dùng lại. Đọc hết, sửa tên riêng, xóa câu Whisper bịa trong khoảng lặng.
3. **Cắt lặng** (đọc `<ROOT>/herk-edit-kit/.agents/skills/cut-silences/SKILL.md`): chạy `cut-silences.mjs` **không** `--apply` → EDL + transcript đã đổi thời gian.
4. **Lỗi nói** (đọc `cut-mistakes/SKILL.md`): `find-cut-candidates.mjs` → `<PY> <SK>/short-form-edit/engine/review_cuts.py <P>` → đọc `assets/cut-review.md`, xem từng chỗ trong ngữ cảnh; lặp từ có chủ ý ("không bao giờ, không bao giờ") **không phải** lỗi. Video dài có nhiều đoạn nói lại xa nhau: tăng giới hạn nếu cần, vd. `--max-cut 15`, nhưng đọc kỹ từng dòng NHẬN. Ghi quyết định vào `approved-cuts.json`, rồi `apply-cuts.mjs` **không** `--apply`. Không cần cắt thì để `{"cuts": []}`.
5. **Chốt bản cắt một lần encode:** `<PY> <SK>/short-form-edit/engine/finalize_cut.py <P>` → `edited-clean.mp4`, `transcript.json`, `edit-decisions.json`. Mọi thời điểm về sau đều theo file này; không trộn thời gian của bản gốc với bản đã cắt.
6. **Câu chuyện bằng hình** (đọc `<ROOT>/herk-edit-kit/.agents/skills/video-storytelling/SKILL.md`): viết `<P>/DESIGN.md` có beat sheet — mỗi beat một ý hình, gắn với một cụm lời nói (anchor), có callback có chủ đích. Video dài cần **một thế giới hình ảnh xuyên suốt**: giữ một bảng màu, một kiểu chữ, một "ngữ pháp" vị trí (vd. trái → phải là tiến tới kết quả) cho cả video; đừng đổi đồ họa liên tục khiến người xem phải định hướng lại.
7. **Dựng đồ họa** — chọn một trong hai đường:
   - **Model nhẹ (Hydrogen):** viết `assets/shots.json` y như bước 8 của `short-form-edit` (layout `face`, `split`, `broll-split`, `broll`, `paper`; `kind`, `zoom`, `pops`, `emphasis`), rồi:
     ```bash
     <PY> <SK>/short-form-edit/engine/plan_tool.py build <P> --profile long
     <PY> <SK>/short-form-edit/engine/build_reel.py <P> --aspect 16:9
     ```
     Nhịp video dài (hồ sơ `long`): cảnh trung bình 3–8 s, không cảnh nào quá 20 s nếu không có `holdReason`, người nói không vắng quá 8 s. Phần lớn thời gian là `face`; chèn `paper` cho luận điểm / danh sách / con số lớn, `broll-split` hoặc `broll` cho bằng chứng, `zoom` để nhấn ý. Bộ kiểm tra của herk vẫn chạy; riêng luật "≤ 2,2 s mỗi sự kiện" của reel được bỏ qua ở video dài.
     Muốn thẻ đồ họa phong phú hơn (glass card, số liệu, sơ đồ) mà vẫn không phải viết HTML: dùng `talking-head-edit` (`edit_plan.json`, có `stat`, `flowchart`, `floating_card`…) trên cùng `edited-clean.mp4` + `transcript.json`.
   - **Model mạnh:** đọc `MOTION_PHILOSOPHY.md`, `<ROOT>/herk-edit-kit/.agents/skills/hyperframes/SKILL.md`, `hyperframes-video-beats/SKILL.md`, `gsap`, và dùng `style-library` (hoặc `python <SK>/_shared/scripts/cards.py list --style kallaway`) để chọn/điều chỉnh card. Chỉ dùng asset local, font local có dấu tiếng Việt (BeVietnamPro, Inter, Roboto, IBM Plex Mono, Barlow Condensed).
8. **Nhạc & giọng:** nhạc nền `<PY> <SK>/talking-head-edit/engine/mix_talking_head.py <P> --words assets/transcript.json` (nhạc thấp hơn giọng ~11 dB, −14 LUFS). Cần đọc thêm câu nào bằng giọng AI (giới thiệu chương, chú thích) thì dùng VieNeu-TTS qua `build_voiceover.py`; **không** đặt giọng AI lên hình người thật đang nói và không tự dựng câu kêu gọi mà người nói không nói.
9. **Kiểm tra trước khi render:** `plan_tool.py check <P> --profile long` (nếu đi đường Hydrogen), `npx hyperframes lint video-projects/<slug>` phải 0 errors, 0 warnings; `npx hyperframes snapshot video-projects/<slug> --review`; xem trước bằng `npx hyperframes preview`.
10. **Render nháp, xem, sửa, rồi render bản cuối:** xem khung hình đã encode và các chỗ chuyển cảnh, nghe qua các chỗ cắt. Kiểm tra: khung mặt không bị cắt, chữ đọc được, không có khung đen, tiếng – hình khớp. Sửa hết rồi mới render bản cuối. Đã được giao "làm xong và tự sửa" thì không hỏi lại từng bước.

## Bàn giao
MP4 cuối (`<ROOT>/output/<slug>/<slug>.mp4`, đóng gói bằng `package_output.py`), `edit-decisions.json`, `transcript.json`, composition, và `VERIFY.md` ghi rõ đã kiểm tra gì và còn giới hạn gì. Bộ dò tự động chỉ đề xuất chỗ cắt; quyết định biên tập vẫn cần đọc ngữ cảnh.
