# talking-head-edit — dựng video người nói (quay thật / phỏng vấn) bản Data-Driven

Dùng khi người dùng **có video người nói** (tự quay, podcast, phỏng vấn YouTube) và muốn ra video hoàn thiện có chiều sâu biên tập: bỏ khoảng lặng, cắt câu vấp, phụ đề tiếng Việt, **ảnh minh họa Ken Burns**, **split-screen động**, **full-screen Aurora Glass stat/B-roll**, **sơ đồ vẽ trực tiếp**, **đảo chữ Kinetic Typography** và SFX.
Hỗ trợ cả **ngang 16:9** (`1920×1080`) và **dọc 9:16 TikTok** (`1080×1920`, tự động canh giữa nhân vật theo từng cú máy + vùng an toàn TikTok).

## Đổi dịch vụ trả phí sang 100% Local
| Bước | Herk gốc | Ở đây |
|---|---|---|
| Chép lời từng từ | ElevenLabs Scribe | `python skills-v2/_shared/scripts/transcribe_vi.py <video> --lang vi|en --model small` |
| Ảnh minh họa / B-roll | Kie.ai | Ảnh AI (`image-generator` / `muse.py`) + ảnh tư liệu tự do (`fetch_assets.py`) |
| Biên dịch HyperFrames | Tự viết tay HTML/GSAP | **`engine/build_talking_head.py`** (Data-Driven, 0 lỗi lint, chống đè chữ/cắt mặt) |
| Crop dọc 9:16 TikTok | Tự crop tĩnh | **`engine/reframe_9x16.py`** (tự dò cắt cảnh & canh giữa nhân vật) |

---

## Quy trình chuẩn (mọi model AI đều chạy được tương đương)

### Bước 1 — Chuẩn bị video & Chép lời
1. Tạo `<ROOT>/herk-edit-kit/video-projects/<slug>/assets/`, lưu video gốc tại `assets/raw.mp4`.
2. Chép lời:
   ```bash
   <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/_shared/scripts/transcribe_vi.py <project>/assets/raw.mp4 --lang vi --model small
   ```
   *(Video tiếng Anh dùng `--lang en`.)*

### Bước 2 — Cắt khoảng lặng & Lọc câu vấp (trong `<ROOT>/herk-edit-kit`)
1. Cắt khoảng lặng:
   ```bash
   node .agents/skills/cut-silences/scripts/cut-silences.mjs video-projects/<slug>/assets/raw.json --video video-projects/<slug>/assets/raw.mp4 --out-dir video-projects/<slug>/assets --output video-projects/<slug>/assets/edited-silenced.mp4 --apply
   ```
2. Tìm & áp dụng cắt câu vấp / cắt rút gọn:
   ```bash
   node .agents/skills/cut-mistakes/scripts/find-cut-candidates.mjs video-projects/<slug>/assets/raw.silence-transcript.json --out-dir video-projects/<slug>/assets
   # Ghi approved-cuts.json rồi chạy:
   node .agents/skills/cut-mistakes/scripts/apply-cuts.mjs video-projects/<slug>/assets/raw.silence-transcript.json --cuts video-projects/<slug>/assets/approved-cuts.json --video video-projects/<slug>/assets/edited-silenced.mp4 --output video-projects/<slug>/assets/edited-clean.mp4 --out-dir video-projects/<slug>/assets --apply
   ```

### Bước 3 — (Nếu làm bản dọc 9:16 TikTok) Tự động canh giữa nhân vật
```bash
<ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/talking-head-edit/engine/reframe_9x16.py <project>/assets/edited-clean.mp4 <project>/assets/edited-9x16.mp4
```
Script tự dò điểm cắt cảnh (`gt(scene,0.28)`), dò khuôn mặt (nếu có OpenCV) hoặc phân loại góc cận/toàn cảnh/thẻ chữ để canh nhân vật vào chính giữa khung `1080×1920`, xuất 30 fps với keyframe đều (`-g 30`).

### Bước 4 — Chuẩn bị ảnh minh họa & Viết `edit_plan.json`
**Nguyên tắc bắt buộc để video có điểm chạm (KHÔNG chỉ làm phụ đề + thẻ góc nhỏ):**
- Cứ mỗi **12–20 giây** phải có một thay đổi thị giác rõ rệt, xen kẽ tối thiểu **4–5 chế độ cảnh** khác nhau từ 7 mẫu dựng sẵn trong `engine/build_talking_head.py`:
  1. `hook`: Tiêu đề mở đầu + thanh sáng + camera push-in nhẹ.
  2. `split`: Chia khung động (**Trái/Phải** ở 16:9; **Trên 760px / Dưới đẩy `y:+600`** ở 9:16 để trọn khuôn mặt nằm giữa nửa dưới) kèm ảnh Ken Burns + `pills` / `steps` / `badges` / `number` / `quote`.
  3. `stat`: Toàn màn hình Aurora Glass hiển thị số liệu lớn + 3 thẻ gạch đầu dòng.
  4. `broll`: Cắt cảnh ảnh minh họa toàn màn hình Ken Burns + hộp chú thích.
  5. `floating_card`: Thẻ ảnh nổi nghiêng nhẹ kiểu biên tập.
  6. `flowchart`: Sơ đồ 3–4 bước vẽ trực tiếp theo mạch nói (nút cuối `highlight: true` màu vàng).
  7. `word_swap`: Cao trào đảo chữ trực tiếp (tự tính tọa độ pixel thực tế, 1 dòng ở 16:9 và 2 tầng ở 9:16, không chồng chữ).
- Xem mẫu đầy đủ tại `skills-v2/talking-head-edit/examples/edit_plan.example.json`.
- Lưu ảnh minh họa vào `<project>/assets/img/*.jpg`.

### Bước 5 — Biên dịch, Lint, Render & Đóng gói
1. Biên dịch `edit_plan.json` → `index.html`, `hyperframes.json`, `assets/data.js` (tự động copy font tiếng Việt, SFX, `gsap.min.js`):
   ```bash
   <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/talking-head-edit/engine/build_talking_head.py <project> <project>/edit_plan.json [--aspect 16:9|9:16]
   ```
2. Kiểm tra lint (phải đạt **0 errors, 0 warnings**) và render (nếu ổ C đầy, đặt `$env:TEMP = "<ROOT>\_tmp"`):
   ```bash
   cd <ROOT>/herk-edit-kit
   npx.cmd hyperframes lint video-projects/<slug>
   npx.cmd hyperframes render video-projects/<slug> --output ../output/<slug>/<slug>.mp4
   ```
3. Xuất lưới ảnh kiểm tra QA 6 khung hình (đối soát không cắt mặt, không chồng chữ, đủ dấu tiếng Việt), chạy `package_output.py` và `qa_video.py` (bỏ qua mục nghỉ giữa câu vì người thật nói đã qua `cut-silences`).

## Lưu ý
- Cần **FFmpeg 7+** (`-/filter_complex`).
- Không ghi đè `assets/raw.mp4`.
- Phụ đề tiếng Việt dùng font local `BeVietnamPro`; bản 9:16 tự động đặt phụ đề trong vùng an toàn TikTok (`bottom: 290px`, né cột icon bên phải).
