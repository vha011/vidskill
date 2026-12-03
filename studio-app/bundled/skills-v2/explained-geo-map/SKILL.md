---
name: explained-geo-map
description: Video giải thích địa chính trị / kinh tế trên bản đồ dọc 9:16 (v2 Data-Driven: 6 bảng màu bản đồ, 10 layout dọc chống lặp 100+ video, dùng bản đồ thật Natural Earth + ảnh thật, vòng tròn luôn gắn ghim địa danh, tuyến đường luôn có đầu mũi tên rõ ràng).
---

# explained-geo-map (v2 — Data-Driven · Bản đồ thật & Chống lặp 100+ video)

Dọc **9:16 (1080×1920, 30 fps)**. Không vẽ polygon giả hay dùng khung HTML 5-beat tĩnh; luôn dựng qua engine **`engine/build_geomap.py`** để đảm bảo 100 video cùng prompt đều khác nhau về bảng màu bản đồ và cấu trúc beat.

## Quy trình bắt buộc (v2)
1. **Bản đồ thật**: dùng `fetch_assets.py` tạo `assets/maps/<id>.svg` từ Natural Earth (ISO-3, pins, route).
2. **Lập kế hoạch chống lặp (`plan`)**:
   ```powershell
   python skills-v2/explained-geo-map/engine/build_geomap.py plan --intents hook,history,paradox,route,outro --seed <slug> --json
   ```
   Xoay vòng **6 bảng màu** (`atlas-coastal`, `night-satellite`, `vintage-cartography`, `tactical-radar`, `crimson-geopolitics`, `cobalt-ocean`) và **10 layout dọc**.
3. **Luật hiển thị**:
   - **Vòng tròn định vị (`hook.target-pin`)**: bắt buộc gắn ghim tọa độ + nhãn địa danh cụ thể, không bao giờ là vòng tròn trống.
   - **Tuyến đường (`map.route-arrow`)**: bắt buộc có **đầu mũi tên (`marker-end`)** + nhãn điểm đầu & điểm cuối.
4. **Biên dịch, Lint, Render, Đóng gói & QA**:
   ```powershell
   python skills-v2/explained-geo-map/engine/build_geomap.py build <thư-mục-dự-án>
   ```
   Sau đó `npx hyperframes lint` (0 lỗi) → `render` → `package_output.py` → `qa_video.py`.
