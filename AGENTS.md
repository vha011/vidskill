# 🎬 HƯỚNG DẪN ĐIỀU PHỐI HỆ THỐNG EXPLAINED VIDEO (AGENTS.MD)

> **Dành cho mọi AI Agent (Antigravity, Gemini, Claude Code, Cursor)**:
> **Trước tiên đọc `skills-v2/_shared/HERK-KIT.md`**: herk-edit-kit có sẵn 406 card thiết kế và các skill (motion-showreel, short-form-edit); dùng chúng thay vì tự vẽ. Ảnh/clip AI dùng **Muse** (không dùng Kie), giọng dùng **VieNeu-TTS** (không dùng ElevenLabs).
> Đây là bản đồ kiến trúc và quy chuẩn sản xuất video giải thích tự động (Explained Video Engine) chạy **100% Offline Local** trên máy tính. Bắt buộc đọc kỹ file này khi bắt đầu bất kỳ tác vụ tạo video hoặc preset mới.

---

## 🚀 0. KHỞI ĐỘNG TRÊN MÁY MỚI (AI ĐỌC TRƯỚC KHI LÀM BẤT CỨ GÌ)

`<ROOT>` = **thư mục cha của repo này** (nơi chứa `vidskill/`). Không có đường dẫn cố định; tự xác định bằng `cd ..` từ thư mục repo.

1. Kiểm tra môi trường: tồn tại `<ROOT>/herk-edit-kit/node_modules` và `<ROOT>/VieNeu-TTS/.venv`?
2. Nếu **thiếu** → chạy `setup_all.bat` ở gốc repo (Windows). Script tự cài Git/Node/Python/FFmpeg qua winget nếu thiếu, clone `herk-edit-kit` + `VieNeu-TTS` vào `<ROOT>`, `npm install`, tạo `.venv`, cài PyTorch + VieNeu-TTS, đăng ký skill. Lần đầu có thể mất 10–20 phút và tải model giọng đọc. Nếu vừa cài công cụ mới mà lệnh chưa nhận, mở lại terminal rồi chạy lại script (chạy lại an toàn).
3. Tạo dự án từ preset. **Windows (mặc định, không cần Git Bash):** `skills-v2\_shared\scripts\new-project.bat <preset> <slug> [--theme=<màu>]`. macOS/Linux/Git Bash: lệnh `bash` dưới đây. Cả hai làm giống nhau:
   `bash skills-v2/_shared/scripts/new-project.sh <preset> <slug> [--theme=<màu>]` (mặc định tìm `herk-edit-kit` ở `<ROOT>`; video xuất ra `<ROOT>/output/`)
   Script copy template, font, SFX, `gsap.min.js` và `meta.json`/`hyperframes.json` mẫu vào `video-projects/<slug>`.
4. Giọng đọc: dùng `<ROOT>/VieNeu-TTS/.venv/Scripts/python.exe` (Linux/macOS: `.venv/bin/python`).
5. **Chọn giọng & Preset**: mở `showreel_presets.html` để xem showreel các preset & bảng màu, và mở `nghe_thu_giong.html` để nghe thử 25 giọng VieNeu-TTS rồi chọn tên giọng muốn dùng. Tên giọng truyền vào `infer(voice=...)` phải đúng ID hiển thị trong `nghe_thu_giong.html`.

### Bước 0 — HỎI NHANH TRƯỚC KHI LÀM (bắt buộc)

Khi người dùng yêu cầu làm video (hoặc mở repo và nói "bắt đầu", "làm video", "xin chào"…), AI **không được tự chọn hộ**. Gửi **đúng một tin nhắn** theo mẫu dưới, chỉ giữ lại các mục người dùng **chưa** nêu, rồi chờ trả lời. Người dùng đã nêu đủ thì bỏ qua bước này. Mục nào họ không trả lời thì dùng mặc định ghi trong ngoặc và nói rõ đã dùng mặc định.

> Em làm video theo các lựa chọn sau, anh chọn giúp (trả lời kiểu "A, vox-cards, Thùy Dung, 3 phút" hoặc "C, dọc, file D:\quay\clip1.mp4"):
>
> **1. Cách làm hình** (mặc định A)
> - **A — Đồ họa động + ảnh/bản đồ thật:** dựng từ template; em tự tìm ảnh tư liệu tự do (Wikimedia, NASA), vẽ bản đồ từ ranh giới thật, trộn nhạc theo hồi (mở – cao trào – kết), ra video luôn kèm danh sách asset (`ASSETS.md`) để anh thay ảnh nào muốn.
> - **B — Đồ họa + cảnh phim AI:** như A, thêm khoảng cứ 25–30 giây một clip 5–8 giây do Muse tạo qua pool `muse2api` (có SFX, không nhạc, không giọng). Em tự viết file prompt, tự gọi `muse.py batch` đẩy qua pool `muse2api` (tự bật server cục bộ nếu chưa chạy, tự điều phối giữa các tài khoản), nhận clip về lưu dạng `01_<noi_dung>.mp4` rồi tự `broll.py ingest` và render bản cuối. Chỉ dùng cho preset ngang 16:9.
> - **C — Dựng video người nói anh tự quay:** anh đưa file video; em chép lời tiếng Việt trên máy, bỏ khoảng lặng, cắt câu vấp, thêm phụ đề, card chữ/số, cảnh chèn Muse, nhạc, SFX theo skill của herk-edit-kit (`skills-v2/talking-head-edit`). Dọc 9:16, ngang 16:9 hoặc cả hai (ghi "cả hai" để ra 2 file từ một lần dựng), quay ngang hay quay dọc đều được. Muốn đúng phong cách reel của herk thì ghi "kiểu herk" (skill `short-form-edit`; video dài 16:9: `long-form-edit`).
>
> **2. Preset** (xem danh sách ở mục 2; gợi ý theo chủ đề: giải thích chung / lịch sử / sự kiện, muốn đẹp nhất → `explained-vox-cards` (card thiết kế sẵn của herk-edit-kit); lịch sử dài → `explained-history-chronicle`, hồ sơ tư liệu → `explained-history-dossier`, kinh tế vĩ mô → `explained-fdi-timeline`, tài chính doanh nghiệp → `explained-data-finance`, bản đồ/địa chính trị → `explained-geo-map`, điều tra → `explained-investigative`, kinh doanh → `explained-gym-business`, bán đất / review bất động sản → `bds-review-sales` (chỉ cần điền bảng `INPUT.md`), quảng bá thành phố / điểm đến / thương hiệu kiểu "MORE …" → `promo-city-montage`)
>
> **3. Màu** (chỉ preset có `themes/`; hiện là `explained-history-chronicle` mặc định `paper`, và `explained-history-dossier` với 6 bảng màu `olive-archive`, `slate-intel`, `charcoal-bureau`, `sepia-ledger`, `navy-maritime`, `obsidian-red` — mặc định xoay vòng tự động qua `build_dossier.py plan`): `paper` giấy xám như video mẫu · `sepia-archive` ố vàng hoài cổ · `ocean-chart` xanh lạnh hải đồ · `slate-grid` nền tối lưới kỹ thuật + cam tín hiệu · `sage-graph` xanh rêu kẻ ô ly + đỏ đất nung. Preset khác dùng màu cố định của preset.
>
> **4. Giọng đọc** (mặc định giọng trong `voice_choice.txt`, chưa có hoặc muốn đổi thì mở `nghe_thu_giong.html` để nghe thử 25 giọng và chọn tên giọng)
>
> **5. Thời lượng và nguồn kịch bản** (anh dán kịch bản, hoặc em tự viết từ nguồn anh đưa)

Sau khi có câu trả lời: nhắc lại một dòng tóm tắt lựa chọn, rồi làm đủ các bước ở mục 3. Chọn **C** thì làm theo `skills-v2/talking-head-edit/SKILL.md` (hoặc `skills-v2/short-form-edit/SKILL.md` khi người dùng ghi "kiểu herk", `skills-v2/long-form-edit/SKILL.md` cho video dài kiểu herk) (bỏ qua mục giọng đọc và màu). Chọn **B** thì thêm bước clip AI (`skills-v2/_shared/BROLL-VIDEO.md`) và giao bảng slot kèm file prompt trong `<ROOT>/output/`. Chỉ hỏi lại khi thiếu thông tin không có mặc định (chủ đề, kịch bản).

### Mẫu câu lệnh siêu ngắn (người dùng chỉ cần gõ 1 dòng)

> `A, <tên preset hoặc viết tắt>, <màu nếu chọn>, <giọng nếu đổi>, <thời lượng>, <Chủ đề>`
>
> Ví dụ cực gọn:
> - `A, cartoon-hyd, 2 phút, Elon Musk chọn Florida hay Texas?` *(tự dùng giọng trong `voice_choice.txt` + cameo đa giọng + tự chọn màu/bối cảnh trong 80 BG + hành động đi/chạy + chạy 1 lệnh `run_hyd.py` xuất vào `output/<slug>/`)*
> - `A, explained-cartoon-story-hyd, Hải Đăng, 2 phút, Tại sao Nvidia thắng áp đảo AI?`
> - Alias viết tắt được hỗ trợ: `cartoon-hyd` = `explained-cartoon-story-hyd`, `vox` = `explained-vox-cards`, `dossier` = `explained-history-dossier`, `chronicle` = `explained-history-chronicle`, `bds` = `bds-review-sales`, `promo` = `promo-city-montage`, `finpath` = `finpath-editorial-9x16`.
> - `A, promo, 1 phút, Quảng bá Đà Nẵng` *(sửa `storyboard.json` mẫu theo khung 5 phần trong `skills-v2/promo-city-montage/SKILL.md`, rồi chạy đúng 1 lệnh `run_promo.py <slug>`)*

**Luật mặc định AI tự động áp dụng (người dùng KHÔNG cần nhắc lại):** (a) tra bảng mục 2 chọn preset và tỉ lệ khung; (b) đọc `skills-v2/<preset>/SKILL.md`; (c) với `explained-cartoon-story-hyd`: **tự động** dùng `studio-scene` (chọn bối cảnh đúng chủ đề trong kho 80 BG + mix `props` + `atmosphere`), gắn `"action"` di chuyển (`pace`, `run-back`, `walk-in-left`...) để nhân vật không đứng im, bật cameo đa giọng, và chạy **đúng 1 lệnh `run_hyd.py <slug>`**; (c2) với `bds-review-sales`: chỉ điền bảng `INPUT.md` của dự án từ thông tin người dùng (không viết HTML/kịch bản), chạy **đúng 1 lệnh `run_bds.py <slug>`**, rồi đọc `GEO.md` và sửa bảng nếu có cảnh báo; (d) với mọi preset khác: chạy đủ 4 bước ở mục 3, lint 0 errors, render vào **`<ROOT>/output/<slug>/<slug>.mp4`** và chạy `package_output.py` để gom trọn bộ file liên quan vào thư mục riêng `<ROOT>/output/<slug>/`. Nếu người dùng muốn thêm clip AI (cách B): làm theo `skills-v2/_shared/BROLL-VIDEO.md`. Chỉ hỏi lại những mục còn thiếu không có mặc định (chủ đề).

---

## 🗺️ 1. BẢN ĐỒ CẤU TRÚC THƯ MỤC HỆ THỐNG

Thư mục làm việc chính của người dùng là `vidskill`. Hai hệ sinh thái phụ trợ (`herk-edit-kit` và `VieNeu-TTS`) nằm ở thư mục cha cùng cấp:

```
<ROOT>/   (thư mục CHA của repo vidskill)
├── vidskill\                           <-- [WORKSHOP & KHO PRESETS] Thư mục làm việc hiện tại
│   ├── AGENTS.md                       <-- File này (Chỉ dẫn AI)
│   ├── skills-v2\                      <-- Kho Preset Templates chuẩn hóa
│   │   ├── explained-fdi-timeline\     (Dọc 9:16 · Lịch sử kinh tế / chính sách theo năm)
│   │   ├── explained-history-dossier\  (Ngang 16:9 · Hồ sơ tư liệu lịch sử / chiến dịch)
│   │   ├── explained-history-chronicle\ (Ngang 16:9 · Lịch sử dài, nền giấy sáng, bản đồ + Polaroid)
│   │   ├── explained-vox-cards\        (Ngang 16:9 · Ghép card Vox của herk-edit-kit, khuyên dùng)
│   │   ├── talking-head-edit\          (Dọc/ngang · Dựng video người nói quay thật bằng skill của herk)
│   │   ├── short-form-edit\            (Dọc 9:16 + ngang · Reel người nói kiểu herk, chép từ short-form-edit của herk)
│   │   ├── long-form-edit\             (Ngang 16:9 · Video người nói dài kiểu herk, chép từ edit-video của herk)
│   │   ├── animated-story-ai\         (Ngang 16:9 · Hoạt hình 3D nhân vật AI, truyện dài: sổ nhân vật, kịch bản, shot list)
│   │   ├── promo-city-montage\        (Ngang 16:9 · Montage quảng bá thành phố/điểm đến kiểu "MORE …", 1 lệnh run_promo.py)
│   │   ├── explained-data-finance\     (Dọc 9:16 · Báo cáo tài chính / cổ phiếu PNJ)
│   │   ├── explained-geo-map\          (Dọc 9:16 · Địa chính trị / bản đồ Singapore)
│   │   ├── explained-gym-business\     (Dọc 9:16 · Mô hình kinh doanh / hòa vốn Gym)
│   │   ├── explained-investigative\    (Dọc 9:16 · Phóng sự điều tra nợ / tòa án Vietjet)
│   │   ├── bds-review-sales\           (Dọc 9:16 · Review bán đất trên ảnh vệ tinh: điền INPUT.md → run_bds.py)
│   │   ├── motion-graphics\            (Chuyển động đồ họa ngắn)
│   │   ├── cinematic-movie\            (Phim ngắn kể chuyện)
│   │   └── _shared\                    (Fonts Việt hóa, Audio SFX, gsap.min.js)
│   └── video-reference\                <-- Kho video gốc .mp4 & ảnh bóc tách từng khung hình
│
├── herk-edit-kit\                      <-- [RENDER ENGINE] Hệ thống dựng & xuất video HyperFrames
│   ├── video-projects\                 <-- Nơi khởi tạo mã nguồn dự án mới (index.html, assets/)
│   ├── node_modules\                   <-- Thư viện HyperFrames, GSAP
│   └── package.json
│
├── output\                             <-- [KẾT QUẢ] Toàn bộ MP4, ảnh QA, VERIFY.md (cùng cấp vidskill)
│
└── VieNeu-TTS\                         <-- [AI VOICE ENGINE] Thuyết minh tiếng Việt Offline
    ├── .venv\Scripts\python.exe        <-- Trình thông dịch Python chứa PyTorch & VieNeu-TTS
    └── src\vieneu\                     <-- Thư viện sinh giọng đọc (25 giọng chuẩn 3 miền)
```

---

## ⚡ 2. CÚ PHÁP RA LỆNH CỦA NGƯỜI DÙNG & BẢNG ÁNH XẠ PRESET

Khi người dùng yêu cầu làm video mới theo cấu trúc:
> *"Dùng preset [Tên Preset] làm video giải thích về [Chủ đề], [thời lượng], [giọng đọc]..."*

Agent tra cứu bảng ánh xạ sau để chọn đúng template gốc trong `skills-v2/`:

| Tên gọi người dùng | Thư mục Template trong `skills-v2/` | Tỉ lệ | Video mẫu tham chiếu | Màu sắc / Visual nhận diện |
|---|---|---|---|---|
| **FDI Timeline** / Kinh tế vĩ mô | `explained-fdi-timeline` | **9:16** (1080×1920) | `video-reference/fdi vn.mp4` | Nền `#0D0B0C`, Lime `#CBF73E`, Thước TimelineRunner đỉnh, Thùng hàng xếp tầng, Sơ đồ phát sáng, Mộc đỏ |
| **History Dossier** / Lịch sử (v3 chống lặp 100+ video) | `explained-history-dossier` | **16:9** (1920×1080) | `video-reference/lichsu-vietnam.mp4` | **Data-Driven v3**: 28 layout beat theo `intent`, 12 bảng màu (7 tối + 5 giấy sáng), 6 khung `chrome`, 5 `texture`, 4 `font_pack`, 4 `photo_style` (5.760 tổ hợp vỏ), hỗ trợ `build_dossier.py plan` & `remix` (cùng nội dung khác cách thể hiện). Chữ đứng yên không rung, ảnh zoom mượt cố định khung, không mũi tên thừa |
| **History Chronicle** / Lịch sử dài (Triều Tiên) | `explained-history-chronicle` | **16:9** (1920×1080) | `video-reference/trieu-tien-chronicle.mp4` (bản nén 1280×720 của video 30:39) | Nền giấy sáng `#E1E1DB`, nhấn vàng `#F3C31B`, mực `#0F0F0F`, chữ Barlow Condensed, nhãn mono gõ từng chữ, Polaroid + băng keo, Bản đồ vệ tinh đen trắng + vùng đỏ + ghim xanh |
| **Vox Cards** / Giải thích cắt dán kiểu Vox (khuyên dùng) | `explained-vox-cards` | **16:9** (1920×1080) | `herk-edit-kit/style-library/01-vox-explainer` (106 card) | Giấy báo `#efe9dc`, mực `#17130e`, xanh nhấn `#37BDF8`, đỏ `#e23b2e`; Fraunces + Archivo; ảnh đen trắng thật; chuyển động stop-motion. Không vẽ layout: chọn card bằng `cards.py list`, điền slot, ghép bằng `cards.py build` |
| **Cartoon Story** / Hoạt hình kể chuyện 2D Cutout | `explained-cartoon-story` | **16:9** (1920×1080) | `How a Chinese Spy Got Inside Nvidia`, `Why Companies Are Hiring Humans Again` | Nhân vật đầu tròn 2.5D Modular SVG + bối cảnh 2.5D tách lớp + Black Punchline Card + Cameo đa giọng VieNeu-TTS. Bản mở để tùy biến tự do SVG/GSAP |
| **Cartoon Story (Hydrogen)** / Hoạt hình 2D cho model nhẹ | `explained-cartoon-story-hyd` | **16:9** (1920×1080) | Như trên | Bản **Data-Driven tối ưu cho model Hydrogen**: AI chỉ viết `storyboard.json` (7 bối cảnh, 7 kiểu tóc, 5 trang phục, Robot AI, cameo đa giọng), chạy `engine/build_cartoon.py` tự biên dịch ra `index.html` 0 lỗi lint |
| **Talking Head** / Video người nói quay thật | `talking-head-edit` | **9:16**, **16:9** hoặc cả hai | `herk-edit-kit/examples/showcase/ai-edits-everything-*.mp4` | Dùng skill `short-form-edit` / `edit-video` của herk; chép lời bằng `transcribe_vi.py` (không ElevenLabs); không cần giọng VieNeu; cần FFmpeg 7+ |
| **Short-form kiểu herk** / Reel người nói | `short-form-edit` | **9:16** (+ 16:9) | `herk-edit-kit/examples/showcase/ai-edits-everything-*.mp4` | Chép từ `short-form-edit` của herk: cắt cứng 1–2 s, B-roll trên – người nói dưới, phụ đề 1–3 từ in hoa, punch-in; AI chỉ viết `shots.json`, `plan_tool.py` + `build_reel.py` dựng (chạy được với Hydrogen) |
| **Long-form kiểu herk** / Video người nói dài | `long-form-edit` | **16:9** | — | Chép từ `edit-video` của herk; dùng chung công cụ với `short-form-edit` (`--profile long`) |
| **Data Finance** / PNJ Tài chính | `explained-data-finance` | **9:16** (1080×1920) | `video-reference/pnj-tai-chinh.mp4` | Nền tối `#080F0D`, Lime `#ADF400`, Vàng `#FEC73C`, Đỏ `#E70A23`, Biểu đồ đường/cột, Thẻ báo khoanh đỏ, Con dấu |
| **Geo Map** / Singapore / Bản đồ | `explained-geo-map` | **9:16** (1080×1920) | `video-reference/singapore.mp4` | Bản đồ phẳng màu + ảnh vệ tinh, Vàng nhấn `#FFD708` (vòng tròn, năm, nhãn, đường tàu), Nhãn pop-up, Phụ đề từ khóa vàng |
| **Gym Business** / Điểm hòa vốn | `explained-gym-business` | **9:16** (1080×1920) | `video-reference/gym center.mp4` | Nền ảnh vệ tinh tối (`#0E1114`), Lime `#CBF73E`, Đỏ `#C5202B`, Bảng giá viền trắng, Thẻ báo highlight lime, Biểu đồ cột, Chú giải bản đồ |
| **Investigative** / Vietjet Điều tra | `explained-investigative` | **9:16** (1080×1920) | `video-reference/vietjet airline.mp4` | Nền xám than `#252525` có lưới, Lime `#CCF53C`, Đỏ `#E3202E`, Nhãn giấy kraft + lime xé mép, Băng giấy rách, Dây lime nét đứt, Dấu mộc |
| **BĐS Review Sales** / Review bán nhà phố, căn hộ, đất lẻ, quỹ đất | `bds-review-sales` | **9:16** (1080×1920) | `video-reference/bat-dong-san-review-sales.mp4` (từ giây 4) | **Strict Mode + Đa dạng v2**: không tự bịa số lô/lợi ích/ranh giới giả; hỗ trợ 6 loại hình BĐS, nhúng trực tiếp clip quay thực tế `.mp4/.mov` + ảnh + bản đồ vệ tinh, **6 phong cách** (`satellite-sales`, `luxury-noir`, `editorial-ivory`, `modern-blueprint`, `warm-home`, `street-reel`) × **4 kiểu mở đầu** × **4 chế độ camera** (gồm 2.5D) × **4 nhịp kịch bản**, tự xoay vòng chống lặp qua `build_bds.py init/plan` |
| **Animated Story AI** / Hoạt hình nhân vật AI dài | `animated-story-ai` | **16:9** (1920×1080) | `video-reference/mario-animation-ai.mp4` (68 s mở đầu) | Hình do AI tạo (ảnh khóa → clip 2 s), KHÔNG dùng template HTML để vẽ hình; HyperFrames chỉ ghép clip + giọng + nhạc; đọc `SKILL.md` của skill trước khi làm |
| **Promo City** / Quảng bá thành phố, điểm đến, thương hiệu | `promo-city-montage` | **16:9** (1920×1080) | `video-reference/vibrant-hcmc.mp4` (60 s) | Montage cảnh thật cắt nhanh 0,8–2,5 s; chữ lớn Be Vietnam Pro ExtraBold trắng/vàng chanh `#F5FF0F` (5 kiểu `stack/build/echo/split/outline`); nhãn địa danh song ngữ 2 góc dưới; logo góc trái; màn kết logo nhiều màu. **Data-driven**: AI chỉ viết `storyboard.json`, chạy `run_promo.py <slug>`; hình lấy từ clip người dùng → Muse → ảnh Wikimedia |
| **Pro Editorial 9:16** / Bộ skill mới (Tài chính · Kinh tế · Điều tra) | `pro-editorial-9x16` | **9:16** (1080×1920) | `fdi vn.mp4`, `gym center.mp4`, `pnj-tai-chinh.mp4`, `vietjet airline.mp4` | Hợp nhất 4 video dọc vào 1 compiler `build_editorial.py` (8 khối nguyên tử: báo highlight, cutout viền trắng, mộc đỏ, biểu đồ cột/đường, sơ đồ chính sách, bảng giá, chuyển chất liệu nền dark/satellite/kraft/wood). Tự dựng bản v1 + xuất `ASSET-GUIDE.md` để người dùng thay tư liệu nâng bản v2 |
| **Pro GeoBrief 16:9** / Phóng sự bản đồ dữ liệu | `pro-geobrief-16x9` | **16:9** (1920×1080) | `kenhdao-mallaca.mp4` | Bản đồ vệ tinh Esri/Sentinel-2 chạy liên tục toàn khung + camera pan/zoom mượt, tuyến hàng hải vàng phát sáng + tuyến vòng nét đứt, hệ HUD thẻ kính tối (KPI, mặt cắt eo biển, bar chart, chuỗi nút), dải phụ đề đáy trái. Compiler `build_geobrief.py` + `ASSET-GUIDE.md` |
| **Pro GeoStory 9:16** / Kể chuyện địa lý dọc | `pro-geostory-9x16` | **9:16** (1080×1920) | `singapore.mp4` | Xen kẽ mượt vệ tinh thật Esri ↔ bản đồ chính trị Natural Earth, vòng tròn vàng `#FFD708`, nhãn pill ✓/✕, ghim `HQ`, phụ đề viền đen nổi từ khóa vàng. Compiler `build_geostory.py` + `ASSET-GUIDE.md` |
| **Stickman Split Comedy** (`split-comedy`) / Hài stickman đa bối cảnh | `stickman-split-comedy` | **9:16** (1080×1920) | Video hài đối thoại đa phòng 9:16 | Nhân vật stickman 2D đầu tròn cắt cảnh giữa 12 bối cảnh phòng (tiếp xúc ghế/bàn/giường chuẩn), 24 đồ vật, 18 theme màu × 6 kiểu tường × 4 ánh sáng, 8 transition, 8 gói góc camera + banner hook + phụ đề karaoke. `split_style.py plan` chống trùng 100/100 video → `split_engine.py stills/full` |
| **Illustrated Geo Route** (`geo-route`) / Kể chuyện bản đồ minh hoạ & mascot | `illustrated-geo-route` | **9:16** (1080×1920) | Video hành trình bản đồ minh hoạ 9:16 | Bản đồ vẽ phẳng editorial 2200×2800 lia camera mượt liên tục, xe/tàu chạy dọc tuyến phát sáng, 20 icon sticker chibi viền trắng, 8 mascot góc màn hình, 18 theme màu, thẻ nguồn báo chí, phụ đề karaoke. `georoute_style.py plan` chống trùng 100/100 video → `georoute_engine.py stills/full` |
| **Stickman Stage Pan** (`stage-pan`) / Hài stickman sân khấu rộng lia ngang | `stickman-stage-pan` | **9:16** (1080×1920) | Video meme stickman lia ngang 24 fps | Sân khấu toàn cảnh rộng 2700×2700 (32 địa điểm, 20 đồ bàn + 16 đồ cầm tay, 18 theme màu), hai nhân vật ngồi đối diện, camera whip-pan/glide qua lại (8 kiểu lia × 8 góc máy), tiêu đề vệt cọ meme, hành động đứng dậy bỏ đi chốt hài. `stagepan_style.py plan` chống trùng 100/100 video → `stagepan_engine.py stills/full` |
| **Finpath Editorial 9:16** (`finpath`) / Biên tập tài chính – kinh tế – điều tra tốc độ cao | `finpath-editorial-9x16` | **9:16** (1080×1920) | 4 video mẫu Finpath (`fdi vn.mp4`, `gym center.mp4`, `pnj-tai-chinh.mp4`, `vietjet airline.mp4`) | Động cơ Python thuần (Pillow + NumPy + FFmpeg) với 14 loại cảnh chuẩn Finpath, **6 phong cách đồ hoạ** (`finpath-classic`, `terminal-hud`, `paper-dossier`, `kinetic-brutalist`, `cinema-noir`, `clean-modern`) × **14 combo màu** (12 tối + 2 nền giấy sáng `noir-paper`, `swiss-ivory`), 18 sticker viền trắng, motion blur thật, nhạc + SFX −14 LUFS có ngắt nhạc twist. **Cache theo từng cảnh** cho phép thay 1 ảnh/clip/chữ (`replace`/`patch`) hoặc đổi style/màu (`theme`) siêu nhanh |

---

## 🛠️ 3. QUY TRÌNH THỰC THI 4 BƯỚC (STANDARD OPERATING PROCEDURE)

Mọi video đều phải thực hiện tuần tự qua 4 bước khép kín sau:

### Bước 1: Khởi tạo dự án & Soạn kịch bản (Script Breakdown)
1. Tạo thư mục dự án mới trong:
   `<ROOT>/herk-edit-kit/video-projects/<ten-du-an>/`
2. Tạo thư mục `assets/` bên trong và copy tài nguyên dùng chung từ `vidskill/skills-v2/_shared/`:
   - `assets/gsap.min.js`
   - `assets/*.wav` (SFX: whoosh, click, ping, hit)
   - `assets/fonts/` (Inter.ttf, BeVietnamPro-*.ttf, Roboto.ttf, IBMPlexMono-*.ttf, BarlowCondensed-*.ttf)
   - Nhạc: không copy; `mix_audio.py` tự tải nhạc CC BY theo hồi (xem `skills-v2/_shared/music-library.json`) hoặc dùng file nhạc của người dùng (`--music build=đường/dẫn.mp3`)
   - Ảnh/bản đồ: `fetch_assets.py` theo `assets.json` (xem `skills-v2/_shared/PIPELINE.md` bước 5b)
3. Phân chia kịch bản thành các phân đoạn (Beats/Scenes) tương ứng với từng mốc nội dung (mỗi phân đoạn từ 5 – 8 giây).

### Bước 2: Sinh giọng đọc AI & Đo thời lượng thực tế (Audio Sync)
Chạy script Python bằng trình thông dịch của VieNeu-TTS:
- **Executable**: `<ROOT>/VieNeu-TTS/.venv/Scripts/python.exe`
- **Cách gọi model**:
  ```python
  import sys, wave, os
  sys.path.insert(0, r"<ROOT>/VieNeu-TTS/src")
  from vieneu import Vieneu

  vieneu = Vieneu()
  # Các giọng chuẩn: "Thùy Dung" (Nữ miền Nam tin tức), "Minh Đức" (Nam tin tức), "Trúc Ly" (Nữ miền Nam trẻ trung)
  audio = vieneu.infer(text, voice="Thùy Dung")
  vieneu.save(audio, r"assets/vo_s1.wav")
  vieneu.close()
  ```
- **Dùng `skills-v2/_shared/scripts/build_voiceover.py`** thay vì tự ghép: nó sinh từng câu, ghép `vo.wav` với khoảng nghỉ chuẩn và ghi `assets/timing.json` (thời điểm từng câu) làm căn cứ keyframes/duration trên timeline GSAP. Chi tiết `script.json` ở đầu file script.
- **NHỊP NGHỈ (bắt buộc, không đọc dồn):** giữa câu cùng trang ≥ 0,7 s; câu cuối của trang/chuyển cảnh ≥ 1,3 s; sau câu hỏi dẫn dắt ≥ 1,5 s; đầu bài 0,5 s; cuối bài giữ ≥ 1,5 s. Muốn ngắn hơn thì bớt câu, không bớt nghỉ. Hình mới phải vào xong trước khi câu kế bắt đầu.

### Bước 3: Dựng mã HTML/GSAP (`index.html`) & Phụ đề Karaoke
1. Lấy khung mẫu từ `vidskill/skills-v2/<preset>/template/index.html`.
2. Tạo file cấu hình `hyperframes.json` (ghi rõ `width`, `height`, `fps: 30`, `duration`).
3. **Quy tắc Audio**:
   - **Giọng + nhạc trộn sẵn bằng `skills-v2/_shared/scripts/mix_audio.py`** → một file `assets/mix.wav` (nhạc theo 4 hồi, tự hạ dưới giọng khi có lời, −14 LUFS), gắn bằng một thẻ `<audio id="mix" ... data-volume="1">`. Không dùng một vòng nhạc 30 s cho cả video. Ghi công nhạc (`music_credits.txt`) khi bàn giao.
   - Mỗi clip âm thanh / hình ảnh chồng lớp **phải có `data-track-index` riêng biệt**, không được trùng nhau.
4. **Quy tắc Phụ đề chân trang (Captions)**:
   - Đối với video dọc (9:16): Triển khai dạng **Karaoke Word-by-Word Runner**. Từng từ `<span class="w">` nhảy sáng màu Lime `#CBF73E` kết hợp phóng to `scale: 1.18x` theo đúng thời gian nói thực tế; không hiển thị huy hiệu model thừa.
   - Đối với video ngang (16:9): không dùng Karaoke; theo từng skill (dossier: nhãn ngày + dòng nguồn mỗi trang; chronicle: nhãn mono gõ từng chữ + cụm nhấn nền vàng).

### Bước 4: Kiểm tra Linter & Render Video
1. **Kiểm tra chuẩn HyperFrames** (phải đạt 0 errors):
   ```bash
   cd "<ROOT>/herk-edit-kit"
   npx hyperframes lint video-projects/<ten-du-an>
   ```
2. **Kết xuất video hoàn thiện (MỖI VIDEO 1 THƯ MỤC RIÊNG — áp dụng cho TẤT CẢ preset)**:
   ```bash
   cd "<ROOT>/herk-edit-kit"
   npx hyperframes render video-projects/<ten-du-an> --output ../output/<ten-video>/<ten-video>.mp4
   ```
3. **Trích xuất ảnh kiểm tra**: Dùng FFmpeg trích xuất lưới 2×2 (4 phân cảnh) vào `<ROOT>/output/<ten-video>/<ten-video>-qa.jpg` để đối soát trước khi bàn giao.
4. **Đóng gói thư mục riêng kèm kho asset & `rerender.bat`**:
   ```bash
   python skills-v2/_shared/scripts/package_output.py <ROOT>/herk-edit-kit/video-projects/<ten-du-an> --slug <ten-video>
   ```
   Tạo trọn bộ `<ROOT>/output/<ten-video>/` gồm: `<ten-video>.mp4`, `<ten-video>-qa.jpg`, `assets/img/` (+ `assets/video/`), `ASSETS.md` và `rerender.bat` (người dùng muốn thay ảnh/clip chỉ cần chép đè đúng tên file vào `assets/` rồi click đúp `rerender.bat`).
5. **Kiểm tra thành phẩm**: `python skills-v2/_shared/scripts/qa_video.py <ROOT>/output/<ten-video>/<ten-video>.mp4 --project <thư-mục-dự-án>` phải ĐẠT trước khi bàn giao.

---

## 🚫 4. NGUYÊN TẮC CỐT LÕI (DO'S & DON'TS)

- **TUÂN THỦ PRESET GỐC**: Làm theo template có sẵn trong `skills-v2/` và đối chiếu ảnh trong `skills-v2/<preset>/reference/` (nếu có). Không tự ý vẽ lại layout, không đổi bảng màu hoặc font chữ ngoài quy định.
- **TỈ LỆ KHUNG HÌNH BẤT DI BẤT DỊCH**:
  + `explained-history-dossier`, `explained-history-chronicle`, `animated-story-ai`: Bắt buộc ngang **16:9** (1920×1080).
  + Tất cả các preset kinh tế, tài chính, bản đồ khác: Bắt buộc dọc **9:16** (1080×1920).
- **KHÔNG CHÈN TẠP ÂM / BADGE THỪA**: Không hiển thị các nhãn kỹ thuật như "VieNeu-TTS :: Thùy Dung" lên khung hình trừ khi người dùng yêu cầu rõ ràng.
- **FONT CHỮ NỘI BỘ**: Chỉ sử dụng font local đã nhúng trong `assets/fonts/` (Inter, BeVietnamPro, Roboto, IBM Plex Mono, Barlow Condensed) để chống lỗi vỡ chữ có dấu tiếng Việt khi render headless.
