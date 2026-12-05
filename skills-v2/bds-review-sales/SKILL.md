---
name: bds-review-sales
description: Video review bán nhà phố, biệt thự, căn hộ, lô đất lẻ và quỹ đất phân lô dọc 9:16 — chế độ nghiêm ngặt không bịa số liệu, hỗ trợ nhúng trực tiếp clip quay thực tế + ảnh + bản đồ vệ tinh, 6 phong cách thiết kế × 4 kiểu mở đầu × 4 chế độ camera × 4 nhịp kịch bản, tự xoay vòng chống trùng lặp khi bán nhiều căn/lô liên tiếp.
---

# bds-review-sales v2 (9:16 · 1080×1920 · 30 fps)

Phục vụ bán **nhiều loại hình BĐS khác nhau** (`nha-pho`, `biet-thu`, `can-ho`, `dat-le`, `quy-dat`, `mat-bang`) với **6 phong cách**, **4 kiểu mở đầu**, **4 chế độ camera** và **4 nhịp kịch bản** tự động xoay vòng để tránh trùng lặp giữa các video.

> **LUẬT VÀNG CHO AI (STRICT MODE):**
> 1. Không viết HTML, không tự vẽ bản đồ, không sửa engine. Chỉ **điền bảng `INPUT.md`** và chạy **`run_bds.py`**.
> 2. **TUYỆT ĐỐI KHÔNG BỊA THÔNG TIN:** chỉ điền những gì người dùng cung cấp. Ô nào thiếu thì **để trống** — engine tự bỏ cảnh/trường đó, không tự điền 20 lô, không tự bịa kích thước, không tự bịa lợi ích/tăng giá, không vẽ vòng tròn ranh giới giả khi OSM không có ranh giới thật.
> 3. Khi có nhiều căn/lô, để `Phong cách = auto`, `Kiểu mở đầu = auto`, `Camera = auto` để engine tự xoay vòng không lặp lại dự án liền trước.

## Bước 0 — Hỏi người dùng (1 tin nhắn, chỉ hỏi mục còn thiếu)

> Anh gửi giúp em thông tin bất động sản cần quay review (mục nào chưa có em bỏ qua, không tự điền):
> 1. **Loại hình & Vị trí**: nhà phố / biệt thự / căn hộ / đất lẻ / quỹ đất + link Google Maps hoặc tọa độ *(bắt buộc)*
> 2. **Giá bán & Pháp lý**: ví dụ 4,5 tỷ, sổ hồng riêng / hoàn công
> 3. **Thông số thực tế**: diện tích đất/sử dụng, kích thước ngang×dài, kết cấu số tầng, phòng ngủ/WC, hướng, hiện trạng (hoặc số lô nếu là quỹ đất)
> 4. **Địa chỉ & Đường trước nhà/lô**: địa chỉ hiện tại (và mới nếu có), tên đường + độ rộng/lộ giới
> 5. **Địa điểm xung quanh** *(nếu có)*: đường lớn, metro, cầu, KCN, trường, chợ, bệnh viện, sông, trung tâm… kèm khoảng cách/thời gian thật
> 6. **Clip quay thật (`.mp4/.mov`) & ảnh thực tế**: mặt tiền, các phòng, flycam, đường trước nhà — chép vào `assets/video/` và `assets/img/`
> 7. **Số điện thoại**, giọng đọc (mặc định `voice_choice.txt`), phong cách mong muốn (hoặc để `auto` tự xoay vòng)

## Quy trình (3 bước)

1. **Tạo dự án** (Windows): `skills-v2\_shared\scripts\new-project.bat bds-review-sales <slug>`
   (macOS/Linux: `bash skills-v2/_shared/scripts/new-project.sh bds-review-sales <slug>`). File `INPUT.md` khởi tạo ở dạng **khung trống** (xem ví dụ tại `template/INPUT.example-nha-pho.md` và `template/INPUT.example-quy-dat.md`).
2. **Điền `INPUT.md`** trong `herk-edit-kit/video-projects/<slug>/` theo đúng dữ liệu thật. Chép ảnh vào `assets/img/`, clip quay thật (`.mp4/.mov/.webm`) vào `assets/video/`.
3. **Chạy 1 lệnh** (bằng python của VieNeu-TTS):
   ```powershell
   & "<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe" skills-v2\bds-review-sales\engine\run_bds.py <slug> [--style luxury-noir] [--hook media-hero] [--camera angled-25d] [--flow property-tour]
   ```
   Tự làm: bảng → `storyboard.json` → kiểm tra → tìm tọa độ/ranh giới/đường đi + tải ảnh vệ tinh (`GEO.md`) → giọng đọc → nhạc 4 hồi → `index.html` → lint → render `<ROOT>/output/<slug>/<slug>.mp4` → ảnh QA → đóng gói → `qa_video.py`.
   Thêm `--no-render` để xem trước (`npx hyperframes preview video-projects/<slug>`), `--no-voice` để dựng thử không cần TTS.

Lệnh phụ hữu ích:
- Xem danh sách đầy đủ phong cách / hook / camera / nhịp kịch bản: `python skills-v2/bds-review-sales/engine/build_bds.py styles`
- Đổi cách thể hiện cho cùng 1 bất động sản (remix không đổi số liệu): `python skills-v2/bds-review-sales/engine/build_bds.py plan <thư-mục-dự-án> --style warm-home --hook split-showcase`

**Sau khi chạy, đọc `GEO.md`.** Mục "Cảnh báo" liệt kê địa điểm không tìm được / tìm thấy nhưng không có ranh giới. Cách sửa: điền cột **Tọa độ** (copy từ Google Maps: chuột phải → số tọa độ) hoặc cột **Tên tìm kiếm** (tên trên OpenStreetMap) rồi chạy lại. Engine **từ chối** kết quả không chứa đủ chữ của tên cần tìm, nên không bao giờ đặt nhầm "Cầu Bạch Đằng" ở Hải Phòng.

## Đa dạng thể hiện (6 Phong cách × 4 Kiểu mở đầu × 4 Camera × 4 Nhịp kịch bản)

Để `auto` (mặc định) trong `INPUT.md`, engine tự quét lịch sử các dự án đã làm để xoay vòng tổ hợp chưa trùng, đồng thời ưu tiên phong cách hợp với `Loại hình`:

| Trục | Các lựa chọn | Phù hợp nhất |
|---|---|---|
| **Phong cách (`style`)** | `satellite-sales` (xanh-vàng-đỏ năng động) · `luxury-noir` (đen than + vàng champagne tối giản) · `editorial-ivory` (giấy sáng báo chí + xanh ngọc) · `modern-blueprint` (xanh kỹ thuật + cyan) · `warm-home` (nâu ấm + kem an cư) · `street-reel` (tương phản cao, đen + xanh chanh) | Nhà phố/biệt thự/căn hộ: `luxury-noir`, `warm-home`, `street-reel`, `editorial-ivory` · Đất lẻ/quỹ đất: `satellite-sales`, `modern-blueprint`, `editorial-ivory` |
| **Kiểu mở đầu (`hook`)** | `media-hero` (clip/ảnh thật full-screen + thẻ giá) · `split-showcase` (nửa trên vệ tinh zoom + nửa dưới clip/ảnh thật) · `satellite-drop` (mây tan + zoom vệ tinh) · `minimal-card` (thẻ tiêu đề/giá trên bản đồ mờ) | Có clip/ảnh mặt tiền → `media-hero` hoặc `split-showcase`; chỉ có tọa độ đất → `satellite-drop` hoặc `minimal-card` |
| **Camera (`camera`)** | `cinematic-zoom` (top-down mượt chuẩn) · `smooth-drift` (tới điểm nhanh rồi đẩy zoom chậm liên tục) · `angled-25d` (nghiêng nhẹ 2.5D kiểu flycam ở cảnh cận) · `dynamic-pan` (đổi chiều zoom + nghiêng góc nhẹ theo từng cảnh) | Tự xoay vòng giữa các video để bản đồ không lặp 1 góc nhìn phẳng |
| **Nhịp kịch bản (`flow`)** | `property-tour` (giá → thông số → tour ảnh/clip → đường → bản đồ & tiện ích → CTA) · `location-first` (vị trí → hành chính → thông số → hạ tầng → kết nối → CTA) · `investor-brief` (giá → thông số → đường & kết nối → KCN → hành chính → CTA) · `quick-highlight` (rút gọn 30–45 s cho Reels/Shorts) | Nhà/căn hộ tự chọn `property-tour`; quỹ đất chọn `investor-brief`; đất lẻ chọn `location-first` |

## Cách điền bảng (`INPUT.md`)

| Bảng | Dùng cho | Lưu ý |
|---|---|---|
| 1. Thông tin chính | Loại hình, giá, pháp lý, thông số nhà/đất, phong cách, CTA | Chỉ bắt buộc **Vị trí**. Ô trống = bỏ qua hoàn toàn, không tự điền số liệu hay lời khen |
| 2. Địa điểm liền kề | Bản đồ kết nối, KCN, tiện ích, sông, di chuyển | Cột **Loại** quyết định cảnh và icon (`metro`, `duong`, `cau`, `kcn`, `truong`, `cho`, `benh-vien`, `tttm`, `song`, `san-bay`…) |
| 3. Điểm nổi bật / Lợi ích | Màn icon 3D + tiêu đề + ảnh/clip minh họa | **Trống = bỏ hẳn cảnh** (chỉ giữ mục vay ngân hàng nếu có điền `Ngân hàng hỗ trợ`) |
| 4. Ảnh & Video thực tế | Mở đầu (`mo-dau`), tour không gian (`tour`), mặt đường (`mat-duong`) | Nhận cả ảnh (`.jpg/.png/.webp`) và **video quay thật** (`.mp4/.mov/.webm`), có cột `Từ giây` để cắt đoạn đẹp và `Câu đọc` riêng |
| 5. Lời đọc tự viết | Ghi đè câu đọc của 1 cảnh + **từ khóa hiện trên hình** | Dùng được cả tên cảnh mới (`vi-tri`, `thong-so`, `tour`) lẫn cũ (`lo-dat`, `quy-dat`, `ha-tang`) |

- Viết số/đơn vị tự nhiên (`80 m² – 116,9 m²`, `TP. Hồ Chí Minh`, `TL. 768`, `70%`): engine tự đổi sang dạng đọc ("mét vuông", "thành phố", "tỉnh lộ", "phần trăm") khi gửi TTS, giữ nguyên chữ trên hình.
- Mỗi câu ≤ 25 từ. Muốn video ngắn: chọn `Nhịp kịch bản = quick-highlight` hoặc bớt địa điểm/câu, không rút ngắn nghỉ.
- Sơ đồ phân lô **chỉ vẽ** khi `Loại hình = quy-dat` và có `Số lô > 1` (hoặc có `Ảnh sơ đồ`). Với `dat-le` có nhập cả `Mặt tiền` và `Chiều sâu`, engine vẽ đúng 1 khung ranh thửa đơn có ghi kích thước; với nhà phố/căn hộ/biệt thự, không vẽ sơ đồ phân lô.

## Dành cho model mạnh: sửa thẳng `storyboard.json`

Lệnh rời: `python engine/build_bds.py init|plan|styles|check|geo|script|build|acts <dự-án>`. Khi đã sửa tay `storyboard.json`, chạy `run_bds.py <slug> --keep-storyboard` (không sinh lại từ bảng).
Khóa cấp dự án: `property_type`, `style`, `hook`, `camera`, `flow`.
Cảnh bản đồ (`type`: `hook` `split-hook` `minimal-hook` `site` `area` `region` `road` `connect` `nearby` `quote` `travel` `overview` `cta` `map`) nhận:
`say`, `zoom`, `center`, `fit`, `plan`, `price{pre,value,sub}`, `media{src,kind,trim,dur,caption}`, `big_text[]`,
`areas[{query|place, color, label, allow_circle, radius_m}]`, `lines[...]`, `pois[]`, `callouts[]`, `photo`, `quotes[...]`, `cta{line1,line2,phone}`, `dim`.
Cảnh panel (`type`): `media-hook`, `spec-card` (hoặc `lot-card`), `media-tour` (hoặc `photos`), `benefits`.
`at` (số câu, tính từ 1) ép phần tử hiện đúng lúc đọc câu đó.

## Không được làm
- Không lấy ảnh vệ tinh/ảnh chụp màn hình Google Maps/Earth (vi phạm điều khoản); engine dùng Esri + OSM và ghi nguồn ở góc dưới + `GEO.md`.
- Không bịa khoảng cách, giá, pháp lý, số lô, diện tích, quy hoạch, lợi ích hay câu khen không có nguồn: ô nào thiếu thì để trống.
- Không bỏ qua cảnh báo trong `GEO.md`: địa điểm sai vị trí làm hỏng cả cảnh bản đồ.

## Hạn chế
- Tuyến đường theo tên chỉ vẽ được nếu OSM có tên đó; không có thì hiện nhãn tên đường cạnh lô (điền `Tìm đường trước lô` bằng tên OSM để có nét đường).
- Khu công nghiệp/sân bay không có ranh giới trên OSM → engine **không vẽ vòng tròn giả**, chỉ hiển thị ghim/nhãn điểm trung thực (chỉ vẽ vòng tròn khi sửa tay `storyboard.json` và đặt `"allow_circle": true`).
- Đoạn người nói ở cuối video mẫu (quảng cáo kênh) không thuộc preset; muốn có thì ghép bằng `talking-head-edit`.
