---
name: bds-review-sales
description: Video review bán đất / quỹ đất dọc 9:16 kiểu "gửi vị trí lô đất có ngay video" — zoom vệ tinh kiểu Google Earth, sơ đồ phân lô hồng, ranh giới hành chính, tuyến đường phát sáng, tiện ích, thẻ thông tin nền lưới tối, lợi ích, kêu gọi liên hệ. AI chỉ điền BẢNG NHẬP LIỆU (INPUT.md) rồi chạy 1 lệnh; engine tự viết kịch bản, tìm bản đồ, dựng và render.
---

# bds-review-sales (9:16 · 1080×1920 · 30 fps)

Rút từ video mẫu `bat-dong-san-review-sales` (4 s → 91 s; 4 s đầu và đoạn người nói cuối là quảng cáo của kênh, không thuộc sản phẩm).
Ảnh tham chiếu: `reference/ref-sheet-01..04.jpg` (1 khung/giây từ giây 4), `reference/template-snapshot.jpg` (kết quả engine).

> **LUẬT VÀNG CHO AI:** không viết HTML, không tự vẽ bản đồ, không sửa engine. Chỉ **điền bảng `INPUT.md`** và chạy **`run_bds.py`**.
> Mọi chữ/số trên hình và lời đọc đều sinh từ bảng. Sai ở đâu thì sửa bảng rồi chạy lại.

## Bước 0 — Hỏi người dùng (1 tin nhắn, chỉ hỏi mục còn thiếu)

> Anh gửi giúp em các thông tin lô đất (thiếu mục nào em bỏ phần đó):
> 1. **Vị trí lô đất**: link Google Maps hoặc tọa độ (bắt buộc)
> 2. **Giá bán** + pháp lý (vd: 1 tỷ, sổ hồng trao tay)
> 3. **Số lô, diện tích, mặt tiền, chiều sâu**, đường nội khu, hạ tầng
> 4. **Địa chỉ** (cũ và mới sau sáp nhập), tên đường trước lô + lộ giới
> 5. **Địa điểm xung quanh**: đường lớn, cầu, khu công nghiệp, trường, chợ, sông, trung tâm, sân bay… (kèm khoảng cách/thời gian nếu có)
> 6. **Ảnh thực tế** (đường, lô đất, sơ đồ) — chép vào `assets/img/`
> 7. **Số điện thoại**, giọng đọc (mặc định `voice_choice.txt`), có muốn phụ đề không

## Quy trình (3 bước)

1. **Tạo dự án** (Windows): `skills-v2\_shared\scripts\new-project.bat bds-review-sales <slug>`
   (macOS/Linux: `bash skills-v2/_shared/scripts/new-project.sh bds-review-sales <slug>`). Dự án có sẵn `INPUT.md` mẫu (ví dụ quỹ đất 22 lô Bình Lợi).
2. **Điền `INPUT.md`** trong `herk-edit-kit/video-projects/<slug>/` theo thông tin người dùng (xem "Cách điền bảng"). Chép ảnh vào `assets/img/`.
3. **Chạy 1 lệnh** (bằng python của VieNeu-TTS):
   ```powershell
   & "<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe" skills-v2\bds-review-sales\engine\run_bds.py <slug>
   ```
   Tự làm: bảng → `storyboard.json` → kiểm tra → tìm tọa độ/ranh giới/đường đi + tải ảnh vệ tinh (`GEO.md`) → giọng đọc → nhạc 4 hồi → `index.html` → lint → render `<ROOT>/output/<slug>/<slug>.mp4` → ảnh QA → đóng gói → `qa_video.py`.
   Thêm `--no-render` để xem trước (`npx hyperframes preview video-projects/<slug>`), `--no-voice` để dựng thử không cần TTS.

**Sau khi chạy, đọc `GEO.md`.** Mục "Cảnh báo" liệt kê địa điểm không tìm được / tìm thấy nhưng không có ranh giới. Cách sửa: điền cột **Tọa độ** (copy từ Google Maps: chuột phải → số tọa độ) hoặc cột **Tên tìm kiếm** (tên trên OpenStreetMap) rồi chạy lại. Engine **từ chối** kết quả không chứa đủ chữ của tên cần tìm, nên không bao giờ đặt nhầm "Cầu Bạch Đằng" ở Hải Phòng.

## Cách điền bảng (`INPUT.md`)

| Bảng | Dùng cho | Lưu ý |
|---|---|---|
| 1. Thông tin chính | Giá, pháp lý, địa chỉ, quỹ đất, đường, ngân hàng, CTA | Chỉ bắt buộc **Vị trí lô đất**. Ô trống = bỏ phần đó hoặc dùng câu chung không nêu số liệu (các ô "Câu …" ghi đè câu chung) |
| 2. Địa điểm liền kề | Bản đồ kết nối, KCN, tiện ích, sông, di chuyển | Cột **Loại** quyết định cảnh và icon (danh sách trong bảng) |
| 3. Lợi ích | Màn nền lưới: icon 3D + tiêu đề + ảnh | Trống = 3 lợi ích mặc định (an cư/nhà trọ, sinh lời, ngân hàng) |
| 4. Ảnh thực tế | Cảnh hạ tầng (khung ảnh trượt vào) + ảnh nhỏ cảnh mặt đường | Không có ảnh → cảnh hạ tầng tự chuyển thành cảnh bản đồ |
| 5. Lời đọc tự viết | Ghi đè câu đọc của 1 cảnh + **từ khóa hiện trên hình** | Từ khóa nên nằm trong câu đọc |

- Viết số/đơn vị tự nhiên (`80 m² – 116,9 m²`, `TP. Hồ Chí Minh`, `TL. 768`, `70%`): engine tự đổi sang dạng đọc ("mét vuông", "thành phố", "tỉnh lộ", "phần trăm") khi gửi TTS, giữ nguyên chữ trên hình.
- Mỗi câu ≤ 25 từ. Muốn video ngắn: bớt địa điểm/câu, không rút ngắn nghỉ.
- `Góc xoay sơ đồ`: xoay sơ đồ phân lô cho khớp hướng đường thật (xem ảnh cảnh `lo-dat` trong bản xem trước, chỉnh ±10° rồi dựng lại). Có ảnh sơ đồ thật thì điền `Ảnh sơ đồ`.
- `Tìm ranh giới địa chỉ cũ`: để trống nếu xã/huyện cũ đã sáp nhập (OSM chỉ còn đơn vị mới) — cảnh vẫn có chữ 3D lớn.
- Đơn vị hành chính mới (sau 2025, vd "Phường Tân Triều", "Thành phố Đồng Nai") có ranh giới trên OSM.

## Cấu trúc video (16 cảnh, tự bỏ cảnh thiếu dữ liệu)

| # | Cảnh (`id`) | Hình | Nguồn trong bảng |
|---|---|---|---|
| 1 | `mo-dau` | Mây tan → zoom vào lô; "GIÁ CHỈ HƠN:" trắng, **giá đỏ 3D**, pháp lý vàng gõ chữ | Giá bán, Chữ trước giá, Pháp lý |
| 2 | `lo-dat` | Zoom sát: sơ đồ phân lô hồng, viền xanh nét đứt phát sáng, ghim đỏ + nhãn "VỊ TRÍ QUỸ ĐẤT" | Số lô, Số dãy, Mặt tiền, Chiều sâu, Góc xoay |
| 3 | `dia-chi` | Lùi ra, chữ 3D bay vào: dòng 1 trắng bóng xanh, dòng 2 đỏ | Địa chỉ cũ, Chữ lớn địa chỉ |
| 4 | `hanh-chinh` | Vùng tím ranh giới đơn vị mới + nhãn đỏ/trắng | Địa chỉ mới, Tìm ranh giới địa chỉ mới |
| 5 | `khu-vuc` | Lùi ra cả tỉnh: vùng xanh + ghim nơi giáp ranh | Tỉnh / thành phố, Giáp ranh |
| 6 | `quy-dat` | Nền lưới tối: sơ đồ + thẻ viền vàng, chữ gõ từng ký tự (tiêu đề vàng, nhãn trắng, số đỏ) | Số lô, Diện tích, Mặt tiền (chữ), Đường nội khu |
| 7 | `ha-tang` | Nền lưới: 1–3 ảnh khung trắng trượt vào | Hạ tầng + bảng Ảnh thực tế |
| 8 | `mat-duong` | Đường nhựa vẽ dọc tuyến + tên đường vàng + ảnh nhỏ góc dưới | Đường trước lô, Lộ giới |
| 9 | `ket-noi` | Đường hồng/cam nét đứt phát sáng + thẻ tên đường xanh; tuyến xanh tới cầu + ảnh chú thích | Địa điểm loại `duong`, `cau` |
| 10 | `kcn` | Vùng đỏ/tím các KCN + ảnh chú thích | Loại `kcn` |
| 11 | `tien-ich` | Đường vàng "400 MÉT" + ô icon vàng + tên tiện ích | Bán kính tiện ích, loại `truong`, `cho`… |
| 12 | `song` | Bản đồ tối, dòng sông phát sáng xanh→vàng, trích dẫn trắng dưới + vàng trên | Loại `song` |
| 13 | `di-chuyen` | Tuyến ô tô vàng + "10 PHÚT", vùng sân bay xanh, ghi chú đỏ | Loại `trung-tam`, `san-bay` (+ Chữ trên hình) |
| 14 | `tong-ket` | Tất cả điểm trên một bản đồ | Câu tổng kết (cần ≥ 3 địa điểm) |
| 15 | `loi-ich` | Nền lưới: icon 3D bạc hà → tiêu đề → ảnh có chú thích, lần lượt từng lợi ích | Bảng Lợi ích / Ngân hàng hỗ trợ |
| 16 | `lien-he` | Sơ đồ trên vệ tinh + "LIÊN HỆ NGAY HÔM NAY" vàng viền xanh + dòng đỏ + số điện thoại | Câu kêu gọi, Số điện thoại, Câu liên hệ |

## Thông số phong cách (đo từ video mẫu)

| Thành phần | Giá trị |
|---|---|
| Ảnh vệ tinh | Esri Clarity (ít mây) → dự phòng Esri chuẩn; zoom tối đa z19; 12 tầng z8–19 ghép liền, camera zoom mượt kiểu Google Earth |
| Ghim lô | đỏ `#e3262f`, vòng sóng tỏa nhịp 1,6 s; nhãn nền `#0a2a31` viền cyan `#3fd3ea`, chữ trắng 800 nghiêng |
| Sơ đồ phân lô | lô hồng `#f7b4cb` viền trắng, đường nhựa `#26272b` vạch giữa trắng, đường nội khu vạch vàng `#f2c200`, viền ngoài nét đứt `#bfe8ff` + quầng `#2ea8ff` |
| Vùng | xanh `#16d38a`, tím `#8b3dff`, đỏ `#ff2448`, xanh dương `#3d4bff`; mờ 58 %, viền trắng 4 px vẽ dần |
| Tuyến | vàng `#ffc928` (khoảng cách/thời gian), hồng `#ff3df2` & cyan `#3ee6ff` nét đứt (đường/cầu), cam viền đen (tỉnh lộ), sông gradient `#2ff3ff→#d6ff3a` quầng 50 px |
| Chữ | Be Vietnam Pro 800 nghiêng; giá 176 px đỏ `#f3192b` đổ khối 3 lớp; chữ lớn 148 px; trích dẫn 54 px HOA; CTA 70 px vàng `#f6ff3a` viền xanh đậm |
| Màn nền lưới | đen → xanh `#091a86`, lưới trắng 14 % ô 90 px trôi chậm; thẻ viền vàng `#e8f01e` |
| Nhịp | camera 0,8–2,4 s/lần chuyển; phần tử hiện theo từng câu; nghỉ 0,62 s giữa câu, 0,95 s cuối cảnh |
| Âm thanh | giọng + nhạc `upbeat` 4 hồi (-14 LUFS); whoosh khi chuyển cảnh, hit khi hiện giá/CTA, ping khi hiện điểm |

## Dành cho model mạnh: sửa thẳng `storyboard.json`

Lệnh rời: `python engine/build_bds.py init|check|geo|script|build|acts <dự-án>`. Khi đã sửa tay `storyboard.json`, chạy `run_bds.py <slug> --keep-storyboard` (không sinh lại từ bảng).
Cảnh bản đồ (`type`: `hook` `site` `area` `region` `road` `connect` `nearby` `quote` `travel` `overview` `cta` `map`) nhận các khóa:
`say` (list câu), `zoom`, `center` (`site` / khóa địa điểm / `[lat,lon]`), `fit` (list điểm để tự canh khung), `plan` (true/false), `price{pre,value,sub}`, `big_text[]`,
`areas[{query|place, color, label, radius_m}]`, `lines[{to, from, mode: straight|drive, road, river, points, style: yellow|magenta|cyan|orange|road|river, label, tag}]`,
`pois[]`, `callouts[]`, `photo`, `quotes[{text, pos: top|bottom, color: white|yellow|red, at}]`, `cta{line1,line2,phone}`, `dim`.
Màn nền lưới: `lot-card{title, rows[[nhãn, giá trị]], notes[]}`, `photos{photos[{src, caption}]}`, `benefits{items[{icon, title, photos[]}]}`.
`at` (số câu, tính từ 1) ép phần tử hiện đúng lúc đọc câu đó.

## Không được làm
- Không lấy ảnh vệ tinh/ảnh chụp màn hình Google Maps/Earth (vi phạm điều khoản); engine dùng Esri + OSM và ghi nguồn ở góc dưới + `GEO.md`.
- Không bịa khoảng cách, giá, pháp lý, quy hoạch: chỉ dùng số người dùng đưa. Cột khoảng cách để trống thì câu đọc không nêu số.
- Không bỏ qua cảnh báo trong `GEO.md`: địa điểm sai vị trí làm hỏng cả cảnh bản đồ.

## Hạn chế
- Tuyến đường theo tên chỉ vẽ được nếu OSM có tên đó; không có thì hiện nhãn tên đường cạnh lô (điền `Tìm đường trước lô` bằng tên OSM để có nét đường).
- Khu công nghiệp thường không có ranh giới trên OSM → vòng tròn 700 m quanh điểm.
- Đoạn người nói ở cuối video mẫu (quảng cáo kênh) không thuộc preset; muốn có thì ghép bằng `talking-head-edit`.
