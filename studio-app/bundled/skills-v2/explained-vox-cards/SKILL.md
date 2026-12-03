# explained-vox-cards (v2) — Video giải thích Vox đa dạng, chống lặp 100%

Ngang 16:9 (1920×1080). Kết hợp **106 card thiết kế của `herk-edit-kit` (`01-vox-explainer`)** + **8 Custom Vox v2 Cards** (`custom-cards/`) + **6 bảng màu (Themes)** + **Layering nền ảnh/clip với 26 card Tier-2** + **Bộ lập kế hoạch chống lặp (`cards.py plan`)**.

> **Mục tiêu sống còn của v2**: Dựng **100 video không có 2 video nào giống nhau** về nhịp hình và cách trình bày. Dù cùng thể loại nội dung (so sánh, liệt kê, nhân vật, số liệu, bản đồ), hình thức thể hiện **phải luân phiên đổi mới** giữa các video và giữa các beat.

---

## 1. Kho 114 Card & 8 Custom Card Vox v2

Ngoài 106 card gốc của herk, `cards.py` tự động nạp 8 custom card chuyên trị những cảnh hay bị tẻ nhạt/lối mòn:

| Custom Card v2 | Công dụng | Biến thể (`config.variant`) |
|---|---|---|
| `vox.custom.photo-sequence` | **Đa ảnh theo nhịp câu (2–4 ảnh/beat)** — VD: câu 1 hiện nhân vật A → câu 2 hiện nhân vật B → câu 3 hiện ảnh 2 người đi chung | `polaroid-cascade`, `split-stack`, `cinema-cuts` |
| `vox.custom.evidence-board` | **Bảng hồ sơ nối dây đỏ** giữa 2–3 nhân vật/tổ chức kèm nhãn quan hệ & con dấu | `default` |
| `vox.custom.stock-chart` | **Biểu đồ đường chứng khoán/dữ liệu thật** vẽ nét SVG từ mảng `points`, ghim mốc sự kiện, giá đầu→cuối & `%` tăng/giảm | `paper`, `dark-ticker` |
| `vox.custom.route-map` | **Bản đồ địa lý lục địa thật** đặt ghim theo `[lat, lon]` & vẽ tuyến mũi tên đứt nét (thay hẳn `section.map` vô nghĩa) | `pacific`, `world`, `asia`, `europe`, `us` |
| `vox.custom.doc-highlight` | **Cắt báo / hồ sơ quẹt bút dạ quang** (`<mark>...</mark>`) chạy sáng từng từ khóa + ảnh hiện trường & mộc đỏ | `default` |
| `vox.custom.clash-quotes` | **Đối đầu 2 luồng quan điểm kiểu tờ báo cắt chéo** + dấu `VS` (thay thế bảng 2 cột tẻ nhạt) | `default` |
| `vox.custom.scale-duel` | **Thanh giằng co tỷ trọng đối lập** 2 lực / 2 chỉ số (thay thế bảng 2 cột) | `default` |
| `vox.custom.mosaic-list` | **Liệt kê 3–4 ý kiểu Bento báo chí bất đối xứng** (thay thế 3 dải ngang lặp lại, 100% tiếng Việt) | `bento-hero`, `stagger-stamps` |

Ngoài ra, mọi beat có thể dùng **Layering** (`backdrop` gồm 1–4 ảnh chạy Ken Burns + `overlay` là bất kỳ card nào trong **26 card Tier-2** `lower-third.*` / `label.*` ở track 2) để video có chiều sâu như Vox thật, không bị cảm giác "trình chiếu slide".

---

## 2. 6 Bảng màu (Themes) — Không khóa cứng 1 màu xanh

Xem danh sách: `python skills-v2/_shared/scripts/cards.py themes`
- `vox-yellow`: Vox cổ điển (giấy báo ấm + vàng nghệ `#F4C430`)
- `vox-crimson`: Điều tra / Bê bối (giấy kraft + đỏ báo chí `#D93829`)
- `vox-emerald`: Tài chính / Kinh tế (giấy sáng + xanh ngọc `#10B981`)
- `vox-cobalt`: Địa chính trị / Công nghệ (giấy lạnh + xanh cobalt `#2563EB`)
- `vox-noir`: Phòng tin tối (nền than `#161513` + vàng điện `#F5C518` — dùng cho cả video nặng hoặc bật `"dark": true` cho riêng 1–2 beat cao trào)
- `vox-blue`: Giấy kem + xanh AIS (mặc định gốc)

---

## 3. Quy trình dựng chuẩn Vox v2 (BẮT BUỘC)

### Bước 1: Giọng đọc & Timing
Soạn kịch bản có **số liệu cụ thể** (khi nhắc cổ phiếu tăng/giảm, phải ghi rõ giá đầu → giá cuối hoặc `%`, không viết chung chung "tăng mạnh"). Chạy `build_voiceover.py` → `assets/timing.json`.

### Bước 2: Chạy Bộ lập kế hoạch chống lặp (`cards.py plan`)
**CẤM tự bốc tay lại 12 card quen mặt.** Trước khi viết `storyboard.json`, AI bắt buộc gán `intent` cho từng beat rồi chạy:
```bash
python skills-v2/_shared/scripts/cards.py plan \
  --intents hook,question,character,map,investigation,document,stat,story,compare,climax,chart,list,outro \
  --seed <slug-du-an>
```
Script tự quét toàn bộ các video `*-vox` trước đó trong `herk-edit-kit/video-projects/`, chọn **Theme ít dùng nhất**, chọn **card ít dùng nhất** theo từng `intent`, xoay vòng `variant`, và **cấm 2 beat liền kề trùng hình học bố cục**.

Các `intent` hỗ trợ: `hook`, `question`, `character`, `story`, `investigation`, `document`, `map`, `chart`, `stat`, `compare`, `list`, `timeline`, `climax`, `outro`.

### Bước 3: Ánh xạ Ảnh ↔ Thực thể trong lời thoại (Visual-Script Binding)
- **Mỗi nhân vật, địa danh, sự kiện được nhắc trong câu thoại PHẢI có ảnh tương ứng** (tối thiểu 10–18 ảnh/video 2 phút, KHÔNG dùng 5 ảnh cho cả video).
- Nếu 1 beat nhắc **2 nhân vật trở lên** (VD: Jensen Huang và Alice Huang): bắt buộc dùng `vox.custom.photo-sequence` (hoặc `vox.custom.evidence-board`, `section.collage`, `overview.filmstrip`) để đưa lần lượt ảnh nhân vật A → ảnh nhân vật B → ảnh cả 2 cùng khung hình/bối cảnh.
- Nếu nhân vật/cảnh không có ảnh công khai trên Wikimedia Commons: tạo ảnh minh họa bằng AI (Muse hoặc `image-generator`) theo phong cách báo chí tư liệu và ghi `"ẢNH MINH HỌA · AI"` trong slot `source`.
- **Kiểm tra chéo 1-1** tên file ảnh và nội dung câu thoại trước khi build — tuyệt đối không dán nhầm ảnh của beat khác.

### Bước 4: Dựng `storyboard.json` & Ghép bằng `cards.py build`
```bash
python skills-v2/_shared/scripts/mix_audio.py <thư-mục-dự-án> --acts hook:0,build:15,climax:64,resolve:83
python skills-v2/_shared/scripts/cards.py build <thư-mục-dự-án> <thư-mục-dự-án>/storyboard.json
```
`cards.py build` tự động:
- Nạp cả card gốc + custom card + theme + layering Tier-2.
- Việt hóa chữ tiếng Anh cứng trong card gốc (`PHASE ONE` → `MỤC 01`, `ARCHIVE` → `TƯ LIỆU`, `STEP 01` → `BƯỚC 01`).
- Chạy **Variety Audit**: cảnh báo ngay nếu 2 beat liền kề cùng hình học, ảnh bị dùng trùng, card lặp ≥3 video gần nhất, hoặc beat >8.5s mà chỉ đứng yên 1 ảnh tĩnh.

### Bước 5: Lint → Kiểm tra khung hình → Render → QA
```bash
cd ../herk-edit-kit
npx hyperframes lint video-projects/<slug>
npx hyperframes render video-projects/<slug> --output ../output/<slug>.mp4
```
Trích xuất ảnh kiểm tra ở các beat quan trọng (đặc biệt beat nhân vật, bản đồ, biểu đồ, so sánh, liệt kê), xem bằng mắt thật trước khi bàn giao, và chạy `qa_video.py` ĐẠT.

---

## 4. Luật cứng chống lối mòn
1. **Không lặp card trong cùng 1 video** và không lặp công thức bố cục giữa 2 video liên tiếp.
2. **Không dùng `section.map`** khi có tuyến đường/địa lý — dùng `vox.custom.route-map`.
3. **Không dùng `section.split` cho diễn biến giá/cổ phiếu** — dùng `vox.custom.stock-chart` hoặc `stat.column-chart` / `stat.trend-delta` với số liệu cụ thể.
4. **So sánh (compare)** phải xoay vòng qua 6 hình thức khác nhau: `vox.custom.clash-quotes`, `vox.custom.scale-duel`, `section.correction`, `stat.versus`, `overview.matrix`, `overview.compare` — không được lúc nào cũng chia 2 cột.
5. **Liệt kê (list)** phải xoay vòng qua 10 hình thức: `vox.custom.mosaic-list` (`bento-hero` / `stagger-stamps`), `overview.card-deck`, `overview.dossier`, `overview.quad`, `overview.index-cards`, `overview.board`, `overview.checklist`, `overview.numbered-list`, `overview.agenda-bars`, `overview.big-type`.
6. **Beat dài ≥8 giây** bắt buộc có chuyển biến thị giác ở giữa beat (đa ảnh `photo-sequence`, vẽ biểu đồ/tuyến bản đồ, quẹt dạ quang nhiều cụm từ, hoặc `backdrop` đa ảnh + `overlay` Tier-2).
