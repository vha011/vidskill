---
name: short-form-edit
description: Dựng video người nói quay thật thành reel / YouTube Short / quảng cáo ngắn theo phong cách herk-edit-kit (cắt cứng 1–2 s, B-roll trên – người nói dưới, phụ đề 1–3 từ, punch-in, nhạc nền nhỏ, SFX theo hành động). Bản chép từ short-form-edit của herk, chạy 100% trên máy: chép lời transcribe_vi.py, B-roll Muse, giọng AI VieNeu-TTS. Có đường riêng cho model nhẹ (Hydrogen): AI chỉ viết shots.json, script lo phần còn lại.
---

# short-form-edit (vidskill) — reel người nói kiểu herk

Chép từ `short-form-edit` của [herk-edit-kit](https://github.com/nateherkai/herk-edit-kit) (MIT, Nate Herk — xem `HERK-LICENSE.txt`), đổi dịch vụ trả phí sang công cụ trên máy và thêm script để model nhẹ chạy được.

Đầu vào: một file video người nói (+ tùy chọn một reel tham khảo). Đầu ra mặc định: MP4 1080×1920; thêm 1920×1080 khi được yêu cầu (bố cục riêng, không phải cắt giữa).

**Cổng quan trọng nhất:** *"Trong 3 giây đầu, người xem đã tin là cần xem đến cuối chưa?"* Phải có lý do cụ thể để ở lại và phần trả lời thật trong video. Hiệu ứng, số lượng asset, độ bóng bẩy đều đứng sau.

## Thay dịch vụ của herk

| herk dùng | Ở đây dùng | Lệnh |
|---|---|---|
| ElevenLabs Scribe (chép lời) | faster-whisper trên máy | `skills-v2/_shared/scripts/transcribe_vi.py` |
| Kie.ai (clip / ảnh AI) | Muse qua muse2api | `skills-v2/_shared/scripts/muse.py` |
| ElevenLabs / Kokoro (giọng AI) | VieNeu-TTS | `skills-v2/_shared/scripts/build_voiceover.py` |
| Suno qua Kie (nhạc) | nhạc CC BY hoặc file của anh | `skills-v2/talking-head-edit/engine/mix_talking_head.py` |
| ElevenLabs SFX | `_shared/audio` (whoosh, click, hit, ping) | tự gắn theo sự kiện |
| Agent tự viết HTML/GSAP | `engine/build_reel.py` dựng từ `plan.json` | (model mạnh vẫn có thể tự viết, xem cuối file) |

Không gọi `transcribe-elevenlabs.mjs`, `kie.mjs`, `sfx.mjs` của herk.

## Đường dẫn & chuẩn bị

- `<ROOT>` = thư mục cha của repo vidskill. `<PY>` = `<ROOT>/VieNeu-TTS/.venv/Scripts/python.exe` (macOS/Linux: `.venv/bin/python`). `<SK>` = `<ROOT>/vidskill/skills-v2`.
- Dự án: `<ROOT>/herk-edit-kit/video-projects/<slug>/`, video gốc lưu ở `assets/raw.mp4`, **không ghi đè**. Gọi `<P>` = thư mục dự án này.
- Một lần: `<PY> -m pip install "opencv-python-headless<5"` để tự bám mặt (OpenCV 5 bỏ bộ dò mặt Haar). Thiếu thì vẫn chạy, chỉ dùng vị trí mặt cố định.
- Lệnh `node .agents/skills/...` chạy trong `<ROOT>/herk-edit-kit`. Lệnh `<PY> <SK>/...` chạy ở đâu cũng được.

## Quy trình (làm đúng thứ tự, không bỏ bước)

### 1. Chép lời
```bash
<PY> <SK>/_shared/scripts/transcribe_vi.py <P>/assets/raw.mp4 --lang vi --model medium
```
→ `assets/raw.json`. Mở file, **đọc hết**: sửa tên riêng sai; xóa câu Whisper bịa ra trong khoảng lặng (hay gặp: *"Hãy subscribe cho kênh Ghiền Mì Gõ để không bỏ lỡ những video hấp dẫn"*). Không bịa thời gian cho từ.

### 2. Cắt khoảng lặng & tìm lỗi nói (chỉ lập kế hoạch, KHÔNG `--apply`)
```bash
cd <ROOT>/herk-edit-kit
node .agents/skills/cut-silences/scripts/cut-silences.mjs video-projects/<slug>/assets/raw.json --out-dir video-projects/<slug>/assets
node .agents/skills/cut-mistakes/scripts/find-cut-candidates.mjs video-projects/<slug>/assets/raw.silence-transcript.json --out-dir video-projects/<slug>/assets
```

### 3. Duyệt chỗ cắt an toàn
```bash
<PY> <SK>/short-form-edit/engine/review_cuts.py <P>
```
Loại đề xuất nguy hiểm của herk (cắt > 6 s, xóa > 20 % lời, xóa câu mở đầu), nhận lỗi vấp ngắn, **tự tìm câu nói lại** (hai câu liền nhau cùng mở đầu → bỏ câu trước). Đọc `assets/cut-review.md`. Luật của herk: chỉ cắt **giữa các cụm nói một hơi**; từ đệm dính liền từ sau thì giữ; giữ lần nói sạch cuối cùng; không tăng tốc giọng. Muốn đổi thì sửa `assets/approved-cuts.json`.
```bash
node .agents/skills/cut-mistakes/scripts/apply-cuts.mjs video-projects/<slug>/assets/raw.silence-transcript.json --cuts video-projects/<slug>/assets/approved-cuts.json --out-dir video-projects/<slug>/assets
```

### 4. Chốt bản cắt (một lần encode)
```bash
<PY> <SK>/short-form-edit/engine/finalize_cut.py <P>
```
→ `assets/edited-clean.mp4`, `assets/transcript.json`, `assets/edit-decisions.json` (đúng schema herk). Cắt thẳng từ `raw.mp4`, căn khung hình, lời nói bắt đầu trong 0,1 s. Đọc dòng "Từ bị bỏ" để chắc không mất từ quan trọng. **Từ đây khóa bản cắt**; đổi cắt thì chạy lại từ bước 3 và mọi bước sau.

### 5. Đổi khung cho từng tỉ lệ
```bash
<PY> <SK>/talking-head-edit/engine/reframe.py <P>/assets/edited-clean.mp4 <P>/assets/edited-9x16.mp4 --target 9:16
<PY> <SK>/talking-head-edit/engine/reframe.py <P>/assets/edited-clean.mp4 <P>/assets/edited-16x9.mp4 --target 16:9   # chỉ khi cần bản ngang
```

### 6. Viết câu chuyện: `<P>/DESIGN.md`
Đọc `references/curiosity-and-entertainment.md` và `references/editing-playbook.md` trước. Viết ngắn, đủ các mục:
```markdown
# DESIGN
Người xem: ...            Khung: 9:16 (+16:9?)
Bài học / lợi ích có thật trong lời nói: ...
3 cách mở đầu (cùng lời nói thật, khác hình):
  A. ...   B. ...   C. ...
Chọn: ... vì ... | Câu hỏi người xem: ... | Bằng chứng thấy được trước giây 3: ... | Trả lời ở giây: ...
Chuỗi: hook (0–3s) → bằng chứng → từng ý → điểm chốt → kêu gọi (chỉ dùng câu người nói đã nói)
Asset: clip nào, cho ý nào, nguồn ở đâu
```
Và `<P>/OPEN-LOOPS.json` (một vòng chính). Tối thiểu các trường sau; muốn ghi thêm (`updates`, `resolution`…) thì theo `references/curiosity-and-entertainment.md`:
```json
[{"question": "câu hỏi người xem", "object": "thứ được gài ở đầu", "setup": 0.8, "closure": 14.2, "evidence": "câu nói nguyên văn trả lời"}]
```
Đóng vòng **trước** lời kêu gọi. Hai file này để người và AI soát câu chuyện; script không đọc chúng.

### 7. B-roll động (video luôn hơn ảnh)
Thứ tự ưu tiên của herk: (1) cảnh quay thật của thứ được nhắc tới; (2) quay màn hình thật, phóng vào đúng chỗ, có con trỏ; (3) giao diện mô phỏng ghi rõ "ví dụ"; (4) clip AI Muse với ẩn dụ cụ thể (vd. "đốt tiền" = tờ tiền cháy), dùng 2–3 s đầu liền mạch, giữ màn hình nhỏ trong khung vì chữ AI bị méo.
```bash
<PY> <SK>/_shared/scripts/muse.py batch <P>/broll-prompts.txt <P>/assets/muse --kind video --size 9:16 --duration 5
```
File prompt: `1. ...\n\n2. ...`, mỗi đoạn một cảnh. Đổi tên clip được chọn thành `assets/<kind>.mp4` (vd. `assets/phone-stats.mp4`), `<kind>` chữ thường không dấu. Mỗi clip chỉ dùng **một lần** trong một video. Không bịa số liệu/kết quả để minh họa. Logo thương hiệu: chỉ dùng file chính thức, không tự vẽ.

### 8. Viết `<P>/assets/shots.json` (AI chỉ viết file này)
```json
{
  "emphasis": { "tám mươi phần trăm": "teal", "khoảng lặng": "red", "lớn và rõ": "green" },
  "shots": [
    { "anchor": "Bạn có biết", "layout": "broll-split", "kind": "phone-stats", "title": "BẠN CÓ BIẾT?" },
    { "anchor": "tám mươi", "layout": "split", "title": "80%", "text": "XEM TRÊN ĐIỆN THOẠI" },
    { "anchor": "người xem", "layout": "face", "zoom": 1.2 },
    { "anchor": "Hôm nay", "layout": "face" },
    { "anchor": "ba bước", "layout": "paper", "text": "3 BƯỚC\nDỰNG VIDEO NGẮN" },
    { "anchor": "Bước một", "layout": "broll-split", "kind": "cut-timeline", "title": "BƯỚC 1 · CẮT LẶNG",
      "pops": [{ "anchor": "khoảng lặng", "text": "−30% THỜI LƯỢNG" }] },
    { "anchor": "Bước ba", "layout": "broll", "kind": "broll-hands", "from": 0.5, "holdReason": "giữ trọn hành động" }
  ]
}
```
| Trường | Ý nghĩa |
|---|---|
| `anchor` | Cụm từ **chép đúng** từ `assets/transcript.json`, theo thứ tự lời nói (dấu câu không bắt buộc). Cảnh bắt đầu đúng từ đó. Cảnh đầu luôn bắt đầu ở 0 s, anchor của nó chỉ để ghi chú. |
| `layout` | `face` người nói toàn khung · `split` chữ/số lớn ở trên (`title` = chữ/số to màu lime, `text` = dòng nhỏ), người nói dưới · `broll-split` clip ở trên, người nói dưới (cần `kind`; `title` = nhãn nhỏ góc clip) · `broll` clip toàn khung (cần `kind`) · `paper` thẻ chữ toàn khung (cần `text`, `\n` xuống dòng, ≤ 4 từ mỗi dòng) |
| `kind` | Tên clip `assets/<kind>.mp4` |
| `zoom` | (face) 1.15–1.3 = punch-in vào mặt, dùng để nhấn ý và đổi nhịp |
| `pops` | Nhãn bật lên đúng lúc nói `anchor` (phải nằm trong cảnh đó), chữ ngắn; vị trí tự né mặt và phụ đề |
| `from`, `fit` | Giây bắt đầu trong clip; `"contain"` để giữ trọn khung clip |
| `sfx` | `tap` · `swipe` · `impact` · `check` · `none` (mặc định tự chọn theo layout, có lần cắt không có âm) |
| `holdReason` | Bắt buộc khi một cảnh dài > 2,2 s mà không có pop nào; ghi lý do thật |
| `emphasis` | Tô màu cụm từ trong phụ đề: `red` = sai/mất mát · `teal` = khái niệm/từ khóa · `green` = hành động/kết quả. Tô 25–45 % số cụm |

**Luật nhịp reel (số đo của herk):** cắt đầu tiên ở 0,6–1,0 s, đúng từ có sức nặng đầu tiên · mỗi cảnh 1,1–1,4 s trung bình · mỗi ý trong danh sách một cảnh riêng · người nói không vắng quá 3,5 s · khung đầu tiên đã có chủ đề (`broll-split` hoặc `split`).
Hai giới hạn thời gian khác nhau: **2,2 s** là khoảng tối đa giữa hai *thay đổi hình* (lần cắt cảnh hoặc một `pop`) — bộ kiểm tra của herk báo LỖI nếu vượt mà cảnh không có `holdReason`; **2,8 s** là độ dài tối đa của *một cảnh* — vượt thì chỉ báo `[NHỊP]`. Vậy một cảnh 2,6 s có một `pop` ở giữa là hợp lệ.
Không dùng hai cảnh liền nhau cùng một kiểu hành động hình ảnh. Chữ trên hình nên cho thấy ví dụ / bằng chứng / hệ quả, đừng lặp lại nguyên văn lời nói (phụ đề đã làm việc đó). Màu `emphasis` chỉ dùng `red` / `teal` / `green` (có thêm `lime`, `gold` nhưng hạn chế).

### 9. Dựng kế hoạch & kiểm tra (lặp đến khi ĐẠT)
```bash
<PY> <SK>/short-form-edit/engine/plan_tool.py build <P>
```
Tự tính thời điểm cắt (căn khung hình), sự kiện, phụ đề (cụm ≤ 4 âm tiết, không tách cụm từ khóa, hiện trước tiếng 2 khung hình), sổ B-roll `footage-ledger.json` (SHA-256), rồi chạy **bộ kiểm tra gốc của herk** (`scripts/validate-plan.mjs`, `validate-footage.mjs`) và báo nhịp.
- `LỖI` → sửa `shots.json` theo đúng dòng lỗi rồi chạy lại. Không thấy anchor thì dùng gợi ý "gần giống" mà script in ra.
- `[NHỊP]` → nên sửa (thêm cảnh/punch-in/pop, tách cảnh dài) trừ khi có lý do biên tập rõ ràng.

### 10. Nhạc nền (bỏ qua nếu làm "raw reel" không nhạc)
```bash
<PY> <SK>/talking-head-edit/engine/mix_talking_head.py <P> --words assets/transcript.json [--mood upbeat] [--music build=D:\nhac\bai.mp3]
```
→ `assets/mix.wav`: nhạc thấp hơn giọng 11 dB (herk 9–14 dB), tự hạ dưới lời, −14 LUFS, kèm `music_credits.txt`.

### 11. Dựng, lint, render
```bash
<PY> <SK>/short-form-edit/engine/build_reel.py <P> --aspect 9:16        # hoặc --aspect both → <slug>-9x16 và <slug>-16x9
cd <ROOT>/herk-edit-kit
npx hyperframes lint video-projects/<slug>                 # phải 0 errors, 0 warnings
npx hyperframes snapshot video-projects/<slug> --review    # xem đầu + giữa mỗi cảnh, dải khung quanh mỗi lần cắt
npx hyperframes render video-projects/<slug> --output ../output/<slug>/<slug>.mp4
```

### 12. Kiểm tra trước khi giao (ghi kết quả vào `<P>/VERIFY.md`)
- 2,5 s đầu xem từng khung: không có gì che miệng; tắt tiếng vẫn hiểu chủ đề; khung đầu tiên có nghĩa.
- Dải khung quanh mọi lần cắt: không lóe khung trống, phụ đề không nằm sai cảnh; mặt người nói nằm trọn trong nửa dưới khi split.
- Khớp môi ở vài chỗ cắt so với `raw.mp4`.
- Chép lời lại file cuối (`transcribe_vi.py <mp4>`), so các từ quanh chỗ cắt: không từ nào bị cụt.
- Độ to: `ffmpeg -i <mp4> -af ebur128=peak=true -f null -` → khoảng −14 LUFS, đỉnh ≤ −1,5 dBTP, đo trên file stereo giao đi; không làm nhỏ từ cuối.
- Ghi rõ phần chưa làm được (vd. chưa nghe trực tiếp). Không gọi bản nháp là bản cuối, không hứa "viral".
- Đóng gói: `python <SK>/_shared/scripts/package_output.py <P> --slug <slug>`.

## Biến thể

**Raw reel (nhẹ):** không B-roll, không nhạc. Chỉ dùng `face` (có `zoom`) và `paper` ngắn; bỏ bước 7 và 10.

**Video thuyết minh bằng giọng AI (VieNeu-TTS, không có người quay):**
1. Viết `script.json` → `<PY> <SK>/_shared/scripts/build_voiceover.py <P> script.json` → `assets/vo.wav` + `assets/timing.json`.
2. `<PY> <SK>/_shared/scripts/transcribe_vi.py <P>/assets/vo.wav --lang vi` → `assets/vo.json`; so với kịch bản, sửa chữ sai.
3. `<PY> <SK>/short-form-edit/engine/finalize_cut.py <P> --raw assets/vo.wav --words assets/vo.json --no-cuts`
4. `shots.json` có `"narrated": true` và **chỉ** dùng `broll` / `paper` (herk: không đặt giọng AI lên hình người thật nói).
5. Nhạc: `python <SK>/_shared/scripts/mix_audio.py <P>` (đọc `vo.wav` + `timing.json`). Rồi bước 9 (thêm `--profile long` nếu video dài hơn 60 s) và 11.

## Model mạnh muốn tự dựng HTML
Có thể bỏ `build_reel.py` và tự viết composition theo các skill `hyperframes`, `gsap`, `video-storytelling`, `hyperframes-video-beats` trong `<ROOT>/herk-edit-kit/.agents/skills/` và `references/premium-motion-and-footage.md`. Vẫn phải giữ bước 1–9 (bản cắt khóa, `plan.json` qua kiểm tra của herk) và bước 12. Luật HyperFrames: một timeline GSAP dừng sẵn đăng ký ở `window.__timelines`, video tắt tiếng + `<audio>` riêng, mỗi clip một `data-track-index`, chỉ animate transform/opacity.

## Tham chiếu
- `references/editing-playbook.md` — số đo phong cách reel của herk, thứ tự B-roll, phụ đề, âm thanh, bài học.
- `references/curiosity-and-entertainment.md` — vòng mở, 3 cách mở đầu, đánh giá giải trí.
- `references/plan-schema.md` — schema `plan.json`, `transcript.json`, `edit-decisions.json`, `footage-ledger.json`.
- `references/quality-gates.md`, `references/premium-motion-and-footage.md`, `references/reference-analysis.md`.
- Video dài 16:9: dùng skill `long-form-edit`.
