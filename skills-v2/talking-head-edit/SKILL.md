# talking-head-edit — dựng video người nói (quay thật / phỏng vấn) bản Data-Driven

Dùng khi người dùng **có video người nói** (tự quay, podcast, phỏng vấn YouTube) và muốn ra video hoàn thiện có chiều sâu biên tập: bỏ khoảng lặng, cắt câu vấp, phụ đề tiếng Việt, **ảnh minh họa Ken Burns**, **split-screen động**, **full-screen Aurora Glass stat/B-roll**, **sơ đồ vẽ trực tiếp**, **đảo chữ Kinetic Typography** và SFX.

Xuất được **ngang 16:9** (`1920×1080`, YouTube), **dọc 9:16** (`1080×1920`, TikTok/Reels/Shorts) hoặc **cả hai từ cùng một `edit_plan.json`**, bất kể anh quay ngang hay quay dọc bằng điện thoại.

## Đổi dịch vụ trả phí sang 100% Local
| Bước | Herk gốc | Ở đây |
|---|---|---|
| Chép lời từng từ | ElevenLabs Scribe | `python skills-v2/_shared/scripts/transcribe_vi.py <video> --lang vi|en --model small` |
| Ảnh minh họa / B-roll | Kie.ai | Ảnh AI (`image-generator` / `muse.py`) + ảnh tư liệu tự do (`fetch_assets.py`) |
| Biên dịch HyperFrames | Tự viết tay HTML/GSAP | **`engine/build_talking_head.py`** (Data-Driven, 0 lỗi lint, chống đè chữ/cắt mặt) |
| Đổi khung 16:9 ↔ 9:16 | Tự crop tĩnh | **`engine/reframe.py`** (tự dò cắt cảnh, bám khuôn mặt, nền mờ cho video dọc) |

---

## Hỏi trước khi làm
Nếu người dùng chưa nói rõ thì hỏi đúng một câu: **"Anh muốn bản dọc 9:16, ngang 16:9, hay cả hai?"** (mặc định: quay dọc → 9:16, quay ngang → 16:9). Không cần hỏi họ quay ngang hay dọc: `reframe.py` tự nhận ra, kể cả video điện thoại có metadata xoay.

## Ma trận khung hình
| Video gốc | Muốn 16:9 | Muốn 9:16 |
|---|---|---|
| **Quay ngang** | Dùng thẳng `edited-clean.mp4` | `reframe.py --target 9:16` → cắt dọc bám mặt từng cú máy |
| **Quay dọc** (điện thoại) | `reframe.py --target 16:9` → người ở giữa + nền mờ hai bên (`--fit crop` nếu muốn cận mặt) | `reframe.py --target 9:16` → chỉ chuẩn hóa 1080×1920, 30 fps |

`reframe.py` xuất `edited-16x9.mp4` / `edited-9x16.mp4` cạnh `edited-clean.mp4`; trình biên dịch tự lấy đúng file theo khung (ưu tiên `edited-<khung>.mp4`, không có thì dùng `edited-clean.mp4`) và **cảnh báo nếu video sai hướng** so với khung.

---

## Quy trình chuẩn (mọi model AI đều chạy được tương đương)

### Bước 1 — Chuẩn bị video
Tạo `<ROOT>/herk-edit-kit/video-projects/<slug>/assets/`, lưu video gốc tại `assets/raw.mp4` (không ghi đè file này).

### Bước 2 — Chép lời, cắt khoảng lặng & lọc câu vấp
1. Chép lời video gốc (chạy ở thư mục repo này):
   ```bash
   <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/_shared/scripts/transcribe_vi.py <project>/assets/raw.mp4 --lang vi --model small
   ```
   *(Video tiếng Anh dùng `--lang en`.)*
2. Cắt khoảng lặng (chạy trong `<ROOT>/herk-edit-kit`):
   ```bash
   node .agents/skills/cut-silences/scripts/cut-silences.mjs video-projects/<slug>/assets/raw.json --video video-projects/<slug>/assets/raw.mp4 --out-dir video-projects/<slug>/assets --output video-projects/<slug>/assets/edited-silenced.mp4 --apply
   ```
3. Tìm & áp dụng cắt câu vấp / cắt rút gọn:
   ```bash
   node .agents/skills/cut-mistakes/scripts/find-cut-candidates.mjs video-projects/<slug>/assets/raw.silence-transcript.json --out-dir video-projects/<slug>/assets
   # Ghi approved-cuts.json rồi chạy:
   node .agents/skills/cut-mistakes/scripts/apply-cuts.mjs video-projects/<slug>/assets/raw.silence-transcript.json --cuts video-projects/<slug>/assets/approved-cuts.json --video video-projects/<slug>/assets/edited-silenced.mp4 --output video-projects/<slug>/assets/edited-clean.mp4 --out-dir video-projects/<slug>/assets --apply
   ```
4. **Chép lời lại bản đã cắt** (ở thư mục repo) để có thời điểm từng từ khớp timeline cuối, dùng cho phụ đề & karaoke:
   ```bash
   <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/_shared/scripts/transcribe_vi.py <project>/assets/edited-clean.mp4 --lang vi --model small
   ```
   → `assets/edited-clean.json`

### Bước 3 — Đổi khung theo ma trận ở trên (chỉ chạy dòng cần)
```bash
# quay ngang -> bản dọc
<python> skills-v2/talking-head-edit/engine/reframe.py <project>/assets/edited-clean.mp4 <project>/assets/edited-9x16.mp4 --target 9:16
# quay dọc -> bản ngang (nền mờ; thêm --fit crop nếu muốn cận mặt)
<python> skills-v2/talking-head-edit/engine/reframe.py <project>/assets/edited-clean.mp4 <project>/assets/edited-16x9.mp4 --target 16:9
# quay dọc -> bản dọc (chuẩn hóa 1080x1920 30 fps)
<python> skills-v2/talking-head-edit/engine/reframe.py <project>/assets/edited-clean.mp4 <project>/assets/edited-9x16.mp4 --target 9:16
```
- Dò cắt cảnh bằng `gt(scene,0.28)`, mỗi cú máy lấy 3 khung dò khuôn mặt rồi bám theo. Cần `pip install "opencv-python-headless<5"` (OpenCV 5 đã bỏ bộ dò mặt Haar); không có thì tự lùi về phân loại cận/toàn cảnh/thẻ chữ theo độ sáng.
- Xem trước không encode: thêm `--dry-run`. Chỉnh tay từng đoạn: `--overrides shots.json` (`[[start, end, crop_x hoặc crop_y], ...]`).
- `reframe_9x16.py` cũ vẫn chạy được (= `reframe.py --target 9:16`).

### Bước 4 — Chuẩn bị ảnh minh họa & viết `edit_plan.json`
**Nguyên tắc bắt buộc để video có điểm chạm (KHÔNG chỉ làm phụ đề + thẻ góc nhỏ):**
- Cứ mỗi **12–20 giây** phải có một thay đổi thị giác rõ rệt, xen kẽ tối thiểu **4–5 chế độ cảnh** khác nhau từ 7 mẫu dựng sẵn:
  1. `hook`: Tiêu đề mở đầu + thanh sáng + camera push-in nhẹ. 16:9 mặc định góc dưới-trái, `"position": "right"` để né người đứng bên trái.
  2. `split`: Chia khung động (**Trái/Phải** ở 16:9; **Trên 760px / video đẩy xuống `y:+600`** ở 9:16 để trọn khuôn mặt ở nửa dưới) kèm ảnh Ken Burns + `pills` / `steps` / `badges` / `number` / `quote`.
  3. `stat`: Toàn màn hình Aurora Glass hiển thị số liệu lớn + 3 thẻ gạch đầu dòng.
  4. `broll`: Cắt cảnh ảnh minh họa toàn màn hình Ken Burns + hộp chú thích.
  5. `floating_card`: Thẻ ảnh nổi nghiêng nhẹ. 16:9 mặc định góc trên-phải, `"position": "left"` để né người đứng bên phải.
  6. `flowchart`: Sơ đồ 3–4 bước vẽ trực tiếp theo mạch nói (nút cuối `highlight: true` màu vàng).
  7. `word_swap`: Cao trào đảo chữ (1 dòng ở 16:9, 2 tầng ở 9:16, không chồng chữ).
- Lưu ảnh minh họa vào `<project>/assets/img/*.jpg`.
- Mẫu đầy đủ: `skills-v2/talking-head-edit/examples/edit_plan.example.json`.

**Các trường cấp gốc**
| Trường | Ý nghĩa |
|---|---|
| `aspect` | `"16:9"`, `"9:16"` hoặc `"both"` (ghi đè được bằng `--aspect`) |
| `words` | Đường dẫn transcript từng từ (`assets/edited-clean.json`) → tự chia phụ đề cho từng khung |
| `subs` | (Tùy chọn, khi không có `words`) `[[start, end, "câu"], ...]` |
| `captions` | `auto` (mặc định: 9:16 karaoke, 16:9 theo dòng) · `karaoke` · `line` · `none` |
| `duration` | Bỏ trống thì lấy đúng thời lượng video |
| `video` | Bỏ trống để tự chọn `edited-<khung>.mp4`; chỉ ghi khi dùng tên file khác |

**Một plan cho hai khung:** mọi scene (và cấp gốc) có thể chứa khối `"16:9": {...}` / `"9:16": {...}` để đổi riêng chữ, ảnh, thời điểm, vị trí cho khung đó; thêm `"only": "9:16"` (hoặc `"16:9"`) để cảnh chỉ xuất hiện ở một khung. Ví dụ tiêu đề split dài cần xuống dòng ở bản dọc:
```json
{ "type": "split", "title": "Không Có Công Thức Cố Định", "9:16": { "title": "Không Có\nCông Thức Cố Định" }, ... }
```

**Phụ đề:** bản 9:16 là karaoke từng từ (sáng Lime `#CBF73E`, phóng `1.18×` đúng lúc nói, cụm ≤ 4 từ / 24 ký tự, nằm trong vùng an toàn TikTok `bottom: 290px`, né cột icon bên phải). Bản 16:9 là phụ đề theo câu ≤ 58 ký tự ở chân khung.

### Bước 5 — Biên dịch, Lint, Render & Đóng gói
1. Biên dịch (tự copy font tiếng Việt, SFX, `gsap.min.js`; in **[CẢNH BÁO]** nếu cảnh chồng thời gian, thiếu ảnh, video sai hướng, khoảng trống > 25 s không có cảnh minh họa):
   ```bash
   <python> skills-v2/talking-head-edit/engine/build_talking_head.py <project> <project>/edit_plan.json --aspect 16:9|9:16|both
   ```
   - Một khung: ghi thẳng vào `<project>/`.
   - `both`: tạo **2 dự án anh em** `video-projects/<slug>-16x9/` và `video-projects/<slug>-9x16/` (video & ảnh được hard-link từ `<slug>/assets`, không tốn thêm dung lượng). Sửa plan rồi chạy lại lệnh là cập nhật cả hai.
2. Lint (phải đạt **0 errors, 0 warnings**) và render từng dự án (nếu ổ C đầy, đặt `$env:TEMP = "<ROOT>\_tmp"`):
   ```bash
   cd <ROOT>/herk-edit-kit
   npx.cmd hyperframes lint video-projects/<slug>-9x16
   npx.cmd hyperframes render video-projects/<slug>-9x16 --output ../output/<slug>-9x16/<slug>-9x16.mp4
   npx.cmd hyperframes lint video-projects/<slug>-16x9
   npx.cmd hyperframes render video-projects/<slug>-16x9 --output ../output/<slug>-16x9/<slug>-16x9.mp4
   ```
   Kiểm tra nhanh trước khi render: `npx.cmd hyperframes snapshot video-projects/<slug>-9x16 --frames 6`.
3. Xuất lưới ảnh QA 6 khung hình cho **mỗi** bản (đối soát không cắt mặt, thẻ không che người, không chồng chữ, đủ dấu tiếng Việt), chạy `package_output.py <dự án> --slug <slug>-9x16` (và `-16x9`) và `qa_video.py` (bỏ qua mục nghỉ giữa câu vì người thật nói đã qua `cut-silences`).

## Lưu ý
- Lệnh `node .agents/skills/...` của herk cần **FFmpeg 7+** (`-/filter_complex`); `reframe.py` và trình biên dịch chạy được với FFmpeg 6.
- Không ghi đè `assets/raw.mp4`.
- Phụ đề tiếng Việt dùng font local `BeVietnamPro`.
- Bản dọc từ video quay ngang bị cắt mất ~68% bề ngang: người nói nên đứng gần giữa khung khi quay nếu biết trước sẽ cần bản dọc.
