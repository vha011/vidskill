---
name: explained-history-chronicle
description: Video giải thích lịch sử / địa chính trị / kinh tế dài theo phong cách "biên niên sử trên giấy" (Chronicle v2 — Data-Driven, 22 layout đa dạng, 7 bảng màu, hỗ trợ đa ảnh + video B-roll + bản đồ thật + biểu đồ đường/cột + chống lặp 100%).
---

# explained-history-chronicle (v2 — Data-Driven & Chống lặp 100%)

Ngang 16:9 (1920×1080). Giữ trọn bản sắc "biên niên sử trên giấy" (nền giấy đa giác / lưới kỹ thuật, chữ `Barlow Condensed ExtraBold` + `IBM Plex Mono`, cụm nhấn màu, băng keo, thẻ ghi chú kem, bản đồ tối xen trang sáng), nhưng **bỏ cách nhân bản 7 khối HTML cứng** sang engine **`engine/build_chronicle.py`** gồm **22 layout khác biệt hoàn toàn về hình học** và **7 bảng màu**.

> **Nguyên tắc sống còn của v2**:
> 1. **100 video không có 2 video nào lặp khuôn**: dùng `build_chronicle.py plan` để xoay vòng bảng màu, xoay vòng hình thức thể hiện dù cùng thể loại nội dung (so sánh, liệt kê, số liệu, nhân vật), cấm 2 trang liền kề trùng hình học.
> 2. **Hình ảnh & video tư liệu phải bám sát từng thực thể trong câu nói**: tìm đúng ảnh/clip thật (Wikimedia Commons, NASA, kho video tư liệu/AI) cho từng nhân vật, địa danh, sự kiện — không dùng ảnh chung chung lặp đi lặp lại.

---

## 1. Kho 22 Layout Chronicle v2

Xem đầy đủ: `python skills-v2/explained-history-chronicle/engine/build_chronicle.py list`

| Nhóm nội dung (`intent`) | Các hình thức thể hiện luân phiên (không lặp khuôn) |
|---|---|
| **Mở đầu (`hook`)** | `hook-polaroid-stat` (Polaroid + số lớn) · `hook-fullbleed-cut` (ảnh tràn khung tối) · `hook-filmstrip` (dải phim 35mm 3 ảnh) · `video-editorial` (clip video tràn khung) |
| **Nhân vật & Đa ảnh (`character`, `multi-photo`)** | `multi-polaroid` (**2–4 Polaroid rơi theo nhịp câu**) · `evidence-board` (**bảng nối dây đỏ 2–3 nhân vật**) · `portrait-quote` (chân dung thật + thẻ trích dẫn kem) · `video-split-brief` (nửa khung clip video + thẻ ghi chú) |
| **Video B-roll (`video-broll`)** | `video-editorial` (video toàn khung + dải tiêu đề Chronicle) · `video-split-brief` (khung video đóng viền phim + thẻ kem bên cạnh) |
| **Bản đồ (`map`)** | `map-full` (bản đồ thật Natural Earth toàn khung + vùng đỏ + đường chấm) · `map-split-log` (trái nhật ký 3 mốc ngày · phải bản đồ thật zoom) |
| **Biểu đồ & Số liệu (`chart`, `stat`)** | `line-chart` (biểu đồ đường SVG thật + mốc sự kiện + `%`) · `bar-chart` (biểu đồ cột ngang so sánh) · `dual-stat` (2 số đại tự đếm lên) · `ledger-table` (sổ cái thống kê + dấu mộc) |
| **So sánh (`compare`)** | `clash-factions` (đối đầu cắt chéo `VS`, không chia 2 cột) · `tug-bar` (thanh giằng co tương quan) · `correction-paper` (gạch đỏ nhận định cũ → bôi màu mới) · `bar-chart` |
| **Liệt kê & Hồ sơ (`list`, `document`, `timeline`)** | `bento-grid` (lưới Bento bất đối xứng 3–4 ô) · `timeline-strip` (trục thời gian ngang 3–4 mốc kèm ảnh) · `checklist-note` (danh sách `☒` đỏ + thẻ kem + mộc) · `doc-highlight` (cắt báo/hồ sơ quẹt bút dạ quang `<mark>`) |
| **Dẫn dắt & Kết (`question`, `outro`)** | `question-center` · `correction-paper` · `bento-grid` |

---

## 2. 7 Bảng màu (`themes/*.css`)

Xem danh sách: `python skills-v2/explained-history-chronicle/engine/build_chronicle.py themes`
- `paper` (giấy xám + vàng `#F3C31B`) · `sepia-archive` (ố vàng hoài cổ) · `ocean-chart` (hải đồ xanh lạnh) · `slate-grid` (nền tối lưới kỹ thuật + cam) · `sage-graph` (xanh rêu kẻ ô ly + đỏ đất nung) · `crimson-press` (giấy kraft + đỏ báo chí) · `midnight-atlas` (bản đồ đêm xanh than + vàng điện).

---

## 3. Quy trình dựng chuẩn Chronicle v2

1. **Giọng đọc & Timing**: Soạn kịch bản có số liệu, mốc ngày, tên nhân vật/địa danh cụ thể → `build_voiceover.py` → `assets/timing.json` (nghỉ chuẩn ≥0,7 s / ≥1,3 s / ≥1,5 s).
2. **Lập kế hoạch chống lặp (`plan`)**:
   ```bash
   python skills-v2/explained-history-chronicle/engine/build_chronicle.py plan \
     --intents hook,question,character,map,investigation,document,chart,compare,list,outro \
     --seed <slug-du-an>
   ```
   Script tự quét các video `*-chronicle` đã dựng, đề xuất **theme ít dùng nhất**, **layout khác biệt cho từng intent**, tự xen kẽ **Sáng (giấy) ↔ Tối (bản đồ/video/chart)** và cấm 2 trang liền kề trùng hình học.
3. **Săn đúng Ảnh thật, Bản đồ thật & Video B-roll (Bước quyết định chất lượng)**:
   - Lập `assets.json` tách chi tiết từng thực thể trong kịch bản: **mỗi nhân vật, địa danh, sự kiện phải có query tiếng Anh cụ thể** (VD: `"Jensen Huang Stanford 2026"`, `"ASML EUV lithography cleanroom"`, `"Cuban Missile Crisis U-2 recon photo 1962"`).
   - Chạy `fetch_assets.py <dự-án> assets.json` để tải ảnh thật Wikimedia/NASA và vẽ bản đồ thật Natural Earth (`assets/maps/*.svg`).
   - Với **cảnh nhiều nhân vật** (VD: A gặp B) hoặc cảnh lịch sử/hiện đại không có ảnh công khai: dùng ảnh minh họa AI (Muse / `image-generator`, ghi nhãn `"ẢNH MINH HỌA · AI"`) để đưa lần lượt 2–4 ảnh vào `multi-polaroid` hoặc `evidence-board`.
   - Với **video clip B-roll** (từ kho tư liệu miễn phí hoặc tạo bằng Muse theo `BROLL-VIDEO.md`): lưu vào `assets/video/*.mp4` và gắn thẳng vào `"video": "assets/video/clip1.mp4"` trong layout `video-editorial` hoặc `video-split-brief`.
4. **Biên dịch `storyboard.json` → `index.html`**:
   ```bash
   python skills-v2/explained-history-chronicle/engine/build_chronicle.py build <thư-mục-dự-án> <thư-mục-dự-án>/storyboard.json
   ```
   Nếu có marker `<!--asset:ID-->` cho bản đồ Natural Earth/ảnh tải sau, chạy lại `fetch_assets.py <thư-mục-dự-án> assets.json` ngay sau `build` để nhúng thẳng SVG bản đồ và ảnh vào `index.html`.
5. **Nhạc 4 hồi, Lint, Snapshot & QA**:
   - `mix_audio.py` → `assets/mix.wav` (−14 LUFS).
   - `npx hyperframes lint video-projects/<slug>` (**0 lỗi**).
   - `npx hyperframes snapshot` kiểm tra bằng mắt các trang trọng tâm (đa ảnh, bản đồ, biểu đồ, đối đầu, Bento) → `render` → `qa_video.py` phải **ĐẠT** (0 đoạn đứng yên > 3,5 s).
