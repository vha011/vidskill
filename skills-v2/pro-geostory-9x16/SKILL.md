---
name: pro-geostory-9x16
description: Bộ skill dựng video kể chuyện địa lý / kinh tế quốc gia dọc 9:16 (mô phỏng phong cách singapore.mp4). Xen kẽ mượt giữa ảnh vệ tinh Esri/Maxar thật và bản đồ chính trị phẳng màu đậm, vòng tròn vàng #FFD708, nhãn pill ✓/✕, ghim HQ, phụ đề viền đen nổi từ khóa vàng, kèm ASSET-GUIDE.md để nâng cấp bản v2.
---

# pro-geostory-9x16

Skill dựng video **dọc 9:16 (1080×1920, 30 fps)** theo phong cách kể chuyện địa lý – kinh tế ngắn gọn, gần gũi (đối chiếu trực tiếp từ `singapore.mp4`). Phù hợp giải thích vì sao một quốc gia/thành phố/cảng biển giàu lên, vị trí chiến lược, hoặc so sánh địa lý khu vực.

## 1. Luật dựng cốt lõi (90% như `singapore.mp4`)

1. **Xen kẽ 2 chất liệu bản đồ:**
   - **Vệ tinh thật (`kind: "satellite"`):** Dùng khi soi cảng container, eo biển, khu tài chính, vị trí thực địa (AI tự tải Esri World Imagery theo `bbox`).
   - **Bản đồ vector phẳng (`kind: "map"`):** Dùng khi giải thích tổng quan khu vực, tuyến thương mại xuyên lục địa, biên giới các nước (AI tự vẽ từ ranh giới thật Natural Earth).
2. **Ngôn ngữ nhấn màu Vàng `#FFD708`:** Vòng tròn khoanh vùng, tuyến tàu chạy, từ khóa trong phụ đề và số thứ tự bài học đều thống nhất 1 màu vàng rực nổi bật trên cả nền vệ tinh xanh đậm lẫn bản đồ màu.
3. **Nhãn trực quan dễ đọc trong 1 giây:**
   - Pill badge trắng góc trái trên (`Không dầu ✕`, `Cảng thật lớn ✓`).
   - Thẻ trắng nổi số liệu lớn (`1/4 hàng hóa toàn cầu`).
   - Phụ đề giữa dưới viền đen đậm, bôi vàng cụm từ khóa quan trọng (`highlight_word`).
4. **Quy trình Asset 2 phiên bản (v1 Tự động → `ASSET-GUIDE.md` → v2 Nâng cấp):**
   - Bản v1 chạy tự động hoàn toàn bằng ảnh vệ tinh Esri + bản đồ Natural Earth.
   - Người dùng xem v1, đối chiếu `ASSET-GUIDE.md` để thay ảnh vệ tinh góc nghiêng 3D (Google Earth Studio) hoặc bản đồ vẽ màu nổi bật hơn vào `output/<slug>/assets/img/` rồi bấm `rerender.bat`.

## 2. 6 chế độ cảnh (`type` trong `storyboard.json`)

| `type` | Công dụng |
|---|---|
| `sat_ring` | Ảnh vệ tinh + vòng tròn vàng `#FFD708` khoanh vùng + chuỗi nhãn pill ✓/✕ |
| `vector_route` | Bản đồ khu vực + tuyến hàng hải vàng vẽ dần + nhãn mũi tên vàng |
| `stat_card` | Thẻ trắng nổi con số trọng tâm (`1/4`) kèm biểu đồ tròn mini |
| `sat_pins` | Cận cảnh vệ tinh + tiêu đề vàng + các ghim `HQ` / địa điểm nảy lên |
| `recap_list` | Tổng kết theo số thứ tự (`1 Đứng đúng chỗ`) trên nền bản đồ |
| `cta_question` | Kéo bản đồ về khu vực liên hệ (VD: Việt Nam) + vòng tròn vàng `?` + câu hỏi CTA |

## 3. Lệnh thực thi chuẩn

```bash
skills-v2\_shared\scripts\new-project.bat pro-geostory-9x16 <slug>
<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe skills-v2\_shared\scripts\build_voiceover.py <proj> <proj>\script.json
python skills-v2/pro-geostory-9x16/engine/build_geostory.py <proj>
python skills-v2/_shared/scripts/fetch_assets.py <proj> <proj>/assets.json
python skills-v2/_shared/scripts/mix_audio.py <proj> --mood upbeat --twist-drops s4
python skills-v2/_shared/scripts/lookcheck.py <proj>
```
Sau khi duyệt `lookcheck-sheet.jpg` → render MP4, `package_output.py`, và `qa_video.py`.
