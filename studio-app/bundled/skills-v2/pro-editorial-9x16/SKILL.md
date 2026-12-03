---
name: pro-editorial-9x16
description: Bộ skill dựng video giải thích tài liệu / kinh tế / tài chính / điều tra dọc 9:16 chuẩn Vox-Finpath (gom tinh hoa 4 video mẫu FDI, Gym, PNJ, Vietjet). Hỗ trợ chuyển chất liệu nền chống đơn điệu, 8 khối đồ họa nguyên tử, tự tạo bản v1 + bảng hướng dẫn ASSET-GUIDE.md để người dùng thay tư liệu thật nâng cấp bản v2 bằng 1 click.
---

# pro-editorial-9x16

Skill dựng video giải thích **dọc 9:16 (1080×1920, 30 fps)** cho các chủ đề kinh tế vĩ mô, tài chính doanh nghiệp, mô hình kinh doanh và phóng sự điều tra. Hợp nhất toàn bộ ngôn ngữ hình ảnh của 4 video tham chiếu (`fdi vn.mp4`, `gym center.mp4`, `pnj-tai-chinh.mp4`, `vietjet airline.mp4`) vào 1 trình biên dịch `storyboard.json` duy nhất.

## 1. Luật dựng bắt buộc (chất lượng 90% so với video mẫu)

1. **Kịch bản 2 phiên bản + Khóa số liệu trước khi dựng:**
   - Xuất song song **Bản 1 (Kể tự nhiên, đi thẳng sự kiện/số liệu)** và **Bản 2 (Hook 0–3s mạnh, tăng kịch tính)** kèm bảng khóa nguồn số liệu (tên báo, năm, đơn vị).
   - Mỗi câu 6–14 từ, nghỉ đúng chuẩn `build_voiceover.py` (≥ 0,7 s giữa câu, ≥ 1,3 s chuyển cảnh).
2. **Cấm nhuộm 1 màu đơn điệu (Stage Switching):**
   - Không giữ nền đen phẳng suốt video. Phải luân phiên chất liệu nền (`stage`) theo mạch truyện:
     - `dark`: nền tối `#0D0B0C` + lưới kỹ thuật (số liệu, sơ đồ chính sách, phân tích).
     - `satellite`: ảnh vệ tinh Esri/Maxar làm tối nhẹ (mở đầu, quy mô địa lý, chuỗi cung ứng).
     - `kraft`: giấy kraft ấm `#B7A98B` (hồi tưởng lịch sử, sự kiện thập niên trước).
     - `wood`: mặt bàn gỗ ấm `#4A3728` (hợp đồng, nghị định, đóng dấu pháp lý).
     - `broll`: ảnh/clip tư liệu thật làm mờ tối dưới biểu đồ hoặc bảng số.
3. **Biến cố hình ảnh mỗi 2–4 giây (không đứng hình):**
   - Mỗi cảnh bắt buộc có chuyển động liên tục (Ken Burns ảnh/vệ tinh, cột số nảy, bút dạ quang quét dòng báo, mộc đỏ đập xuống, hộp sơ đồ sáng dần).
4. **Âm thanh có điểm rơi (Twist Music Drop):**
   - Luôn chỉ định mốc câu chốt/con số gây sốc cho `mix_audio.py --twist-drops s<câu>` để cắt nhạc im bặt 0,95 s trước câu twist rồi đập SFX.
5. **Quy trình Asset 2 phiên bản (v1 Tự động → v2 Người dùng nâng cấp):**
   - **Bản v1 (xem tổng thể ngay):** AI viết `storyboard.json` (điền đủ `asset.guide` hướng dẫn lấy tài liệu) → chạy `build_editorial.py` → chạy `fetch_assets.py` (tự tải ảnh Wikimedia/NASA/vệ tinh Esri) → chạy `lookcheck.py` duyệt contact sheet → render bản v1 vào `output/<slug>/`.
   - **Bảng hướng dẫn `ASSET-GUIDE.md`:** Tự động xuất kèm bản v1, liệt kê từng file, mốc giây, mức ưu tiên (`CAO` / `Thường`) và **hướng dẫn cụ thể anh cần chụp màn hình báo nào, tải ảnh cutout gì, hay chèn clip B-roll nào**.
   - **Bản v2 (đạt 90%):** Người dùng chép đè ảnh/clip chất lượng cao vào đúng tên trong `output/<slug>/assets/` rồi click đúp `rerender.bat`.

## 2. 8 khối đồ họa nguyên tử (`type` trong `storyboard.json`)

| `type` | Công dụng | Gợi ý `stage` | SFX tự gắn |
|---|---|---|---|
| `hook_stat` | Mở đầu 0–3s: tiêu đề lớn + con số gây sốc + ảnh nền/vệ tinh | `satellite` / `broll` | `sfx_hit.wav` |
| `news_highlight` | Thẻ bài báo Việt Nam + bút dạ quang lime quét + khoanh đỏ | `dark` / `broll` | `sfx_click.wav` |
| `sticker_cutout` | Ảnh nhân vật/vật thể viền trắng sticker + nhãn băng keo nghiêng | `kraft` / `satellite` | `sfx_whoosh.wav` |
| `chart_bar` | Biểu đồ cột tối giản (lime vs đỏ) + nguồn ngay dưới trục | `dark` / `broll` | `sfx_ping.wav` |
| `chart_line` | Biểu đồ đường SVG vẽ mượt + mốc đỉnh + nguồn | `dark` / `broll` | `sfx_ping.wav` |
| `policy_flow` | Sơ đồ cơ chế 2–5 hộp viền lime phát sáng theo thứ tự nói | `dark` | `sfx_click.wav` |
| `stamp_doc` | Văn bản/nghị định/hợp đồng + con dấu đỏ đập mạnh | `wood` / `kraft` | `sfx_hit.wav` |
| `price_table` | Bảng so sánh giá/hạng mục viền sắc + tô sáng dòng trọng tâm | `dark` / `satellite` | `sfx_whoosh.wav` |

Có thể gắn thêm `timeline: {"start": "1961", "end": "2026", "active": "1967"}` lên bất kỳ cảnh nào để bật thước `TimelineRunner` ở đỉnh khung hình.

## 3. Lệnh thực thi chuẩn

```bash
# 1. Khởi tạo thư mục dự án (copy font, gsap, sfx)
skills-v2\_shared\scripts\new-project.bat pro-editorial-9x16 <slug>

# 2. Sinh giọng đọc + timing.json
<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe skills-v2\_shared\scripts\build_voiceover.py <proj> <proj>\script.json

# 3. Biên dịch storyboard.json -> index.html + hyperframes.json + assets.json + ASSET-GUIDE.md
python skills-v2/pro-editorial-9x16/engine/build_editorial.py <proj>

# 4. Tải ảnh thật & ảnh vệ tinh bản v1
python skills-v2/_shared/scripts/fetch_assets.py <proj> <proj>/assets.json

# 5. Trộn nhạc 4 hồi + cắt nhạc im bặt trước câu twist
python skills-v2/_shared/scripts/mix_audio.py <proj> --mood investigative --twist-drops s5

# 6. Cổng duyệt ảnh tĩnh TRƯỚC KHI RENDER FULL
python skills-v2/_shared/scripts/lookcheck.py <proj>

# 7. Render v1 + Đóng gói kèm ASSET-GUIDE.md & rerender.bat + QA
cd <ROOT>\herk-edit-kit
npx.cmd hyperframes render video-projects/<slug> --output ../output/<slug>/<slug>.mp4
python ..\vidskill\skills-v2\_shared\scripts\package_output.py video-projects/<slug> --slug <slug>
python ..\vidskill\skills-v2\_shared\scripts\qa_video.py ..\output\<slug>\<slug>.mp4 --project video-projects/<slug>
```

## 4. Hậu kỳ tùy chọn sau khi duyệt MP4
- **Scene Polish:** Sửa đúng 1 beat trong `storyboard.json` → chạy lại `build_editorial.py` → `lookcheck.py` → render.
- **Thumbnail & Dubbing:** Đề xuất tiêu đề CTR + mô tả + hướng dẫn ảnh bìa Editorial (nền vệ tinh/sự kiện tối + cutout viền trắng + 1 con số đỏ-lime + hook 2–4 từ) và kịch bản lồng tiếng khớp timestamp nếu người dùng cần bản tiếng Anh.
