---
name: pro-geobrief-16x9
description: Bộ skill dựng video tài liệu bản đồ / địa chính trị / chuỗi cung ứng ngang 16:9 chuẩn phóng sự dữ liệu (mô phỏng phong cách kenhdao-mallaca.mp4). Nền ảnh vệ tinh thật chuyển động mượt, tuyến hàng hải phát sáng, hệ thẻ HUD kính tối, phụ đề dải mờ đáy trái, xuất kèm ASSET-GUIDE.md để nâng cấp tư liệu bản v2.
---

# pro-geobrief-16x9

Skill dựng video **ngang 16:9 (1920×1080, 30 fps)** theo phong cách phóng sự bản đồ dữ liệu (Cartographic Documentary Briefing — đối chiếu trực tiếp từ `kenhdao-mallaca.mp4`). Phù hợp cho chủ đề địa chính trị, eo biển/cảng biển, tuyến thương mại, hạ tầng, năng lượng, chuỗi cung ứng toàn cầu.

## 1. Luật dựng bắt buộc (chất lượng 90% như `kenhdao-mallaca.mp4`)

1. **Nền vệ tinh thật liên tục (Continuous Satellite Stage):**
   - Mỗi cảnh dùng 1 ảnh vệ tinh thật (`kind: "satellite"` kèm `bbox: [minLon, minLat, maxLon, maxLat]`) do `fetch_assets.py` tự tải từ Esri World Imagery, kết hợp camera pan/zoom mượt (`camera: {"fromScale": 1.0, "toScale": 1.15, ...}`).
2. **Bố cục HUD chuẩn truyền hình (không chồng lấn):**
   - **Góc trái trên:** Kicker đánh số chương (`01 · MỞ ĐẦU · MALACCA`) + Tiêu đề lớn trắng in hoa + Dòng phụ vàng nhấn `#F6C945`.
   - **Bên phải / trung tâm:** Thẻ dữ liệu kính tối `rgba(9,16,20,0.84)` viền mảnh (KPI, biểu đồ so sánh, sơ đồ mặt cắt, mạng lưới nút) hoặc tuyến đường vàng phát sáng vẽ trực tiếp trên bản đồ.
   - **Đáy trái:** Dải phụ đề tối mờ trải ngang chữ trắng sạch, có dòng chú thích nhỏ phía trên (`ĐƯỜNG HÀNG HẢI VẼ MÔ PHỎNG - KHÔNG PHẢI DỮ LIỆU AIS`).
3. **Mạch dữ liệu trung thực & chuyển động mỗi 2–4 giây:**
   - Mọi số liệu đều gắn nguồn (EIA, IMO, World Bank…) ngay trong thẻ HUD.
   - Tuyến đường vẽ dần bằng SVG `stroke-dashoffset`, cột biểu đồ chạy lên, camera luôn trôi chậm — không cảnh nào đứng im > 3 giây.
4. **Quy trình Asset 2 phiên bản (v1 Tự động → `ASSET-GUIDE.md` → v2 Nâng cấp):**
   - AI tự tải ảnh vệ tinh từng vùng tọa độ để dựng xong bản v1 xem ngay, đồng thời xuất `ASSET-GUIDE.md` gợi ý những vùng cần thay bằng ảnh vệ tinh độ phân giải siêu cao (Copernicus Browser / Google Earth Studio) hoặc ảnh tư liệu cảng biển thật rồi bấm `rerender.bat`.

## 2. 6 mô-đun HUD (`type` trong `storyboard.json`)

| `type` | Công dụng |
|---|---|
| `kpi_hero` | Thẻ KPI số lớn bên phải (`23,2 TRIỆU THÙNG / NGÀY`) + chỉ số phụ + nguồn |
| `route_map` | Tuyến chính vàng phát sáng + các tuyến thay thế nét đứt + ghim địa danh + bảng chú giải |
| `cross_section` | Sơ đồ mặt cắt minh họa độ rộng eo biển / luồng tàu hai chiều (`≈ 16 KM`) |
| `compare_bars` | Biểu đồ cột ngang/dọc so sánh các tuyến hoặc mốc lịch sử (`Malacca` vs `Hormuz`) |
| `flow_nodes` | Sơ đồ chuỗi nút kết nối (`Nguồn cung → Cảng biển → Thị trường` / hợp tác 3 quốc gia) |
| `outro_summary` | Kéo rộng toàn cảnh bản đồ + câu kết in đậm góc phải dưới + thẻ từ khóa |

## 3. Lệnh thực thi chuẩn

```bash
skills-v2\_shared\scripts\new-project.bat pro-geobrief-16x9 <slug>
<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe skills-v2\_shared\scripts\build_voiceover.py <proj> <proj>\script.json
python skills-v2/pro-geobrief-16x9/engine/build_geobrief.py <proj>
python skills-v2/_shared/scripts/fetch_assets.py <proj> <proj>/assets.json
python skills-v2/_shared/scripts/mix_audio.py <proj> --mood dramatic --twist-drops s4
python skills-v2/_shared/scripts/lookcheck.py <proj>
```
Sau khi duyệt `lookcheck-sheet.jpg` → render MP4, `package_output.py`, và `qa_video.py`.
