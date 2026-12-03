---
name: explained-oversimplified-chibi
description: Preset giải thích hoạt hình phong cách OverSimplified Chibi (nhân vật đầu tròn thân chuông + tay que cầm đạo cụ, 18 ngành nghề hiện đại, bản đồ cổ điển & cảnh thực, hỗ trợ 9:16 dọc và 16:9 ngang).
---

# explained-oversimplified-chibi (9:16 Shorts/Reels & 16:9 YouTube)

Phong cách học từ video giải thích hài hước dạng *OverSimplified*:
- **Nhân vật:** Đầu tròn chibi, thân hình chuông không chân, nét mực tối `#1D1916` + đổ bóng mềm, hệ **tay que** cầm đạo cụ linh hoạt.
- **18 Ngành nghề hiện đại (`role`):** `ceo`, `exec-woman`, `dev`, `doctor`, `engineer`, `police`, `judge`, `trader`, `scientist`, `chef`, `pilot`, `journalist`, `farmer`, `shipper`, `professor`, `citizen`, `worker`, `banker`.
- **6 Biểu cảm (`expr`):** `happy`, `neutral`, `smug`, `angry`, `worried`, `shock_jaw` (há hốc mồm sốc nặng đặc trưng).
- **Đạo cụ cầm tay (`hold`):** `steak`, `burger`, `pointer`, `cash`, `wave`.
- **Bối cảnh (`bg`):** `map-usa` (bản đồ Mỹ cổ điển + tùy chọn `cattle_belt: true`), `ranch-texas` (trang trại đồng cỏ + chuồng đỏ), `bbq-diner` (tiệc nướng BBQ sân sau).
- **Props thả vào cảnh (`props`):** `cow`, `steak`, `burger`, `easel-board`, `stat-bars`, `thought-bubble`, `flag-usa`.

## Giọng Cameo đa nhân vật & Bong bóng thoại
Mỗi câu (`beat`) hỗ trợ đối thoại cameo bằng giọng VieNeu-TTS riêng + tự bật bong bóng thoại trên đầu nhân vật `speaker`:
- **Tự động theo ngành nghề:** chỉ cần thêm `"cameo": true` vào `beat` (tự chọn giọng khớp `role`, ví dụ `professor`/`judge`/`scientist` → `Thiền Tâm Đức`, `ceo`/`banker`/`pilot` → `Minh Đức`, `exec-woman`/`journalist` → `Mai Anh`, `doctor` → `Thùy Dung`, `citizen` → `Trúc Ly`, `dev`/`shipper` → `Hải Đăng`, `farmer`/`chef`/`worker`/`engineer` → `Thái Sơn`, `police`/`trader` → `Quang Sơn`).
- **Chỉ định đích danh:** thêm `"voice": "Trúc Ly"` vào `beat` (hoặc vào nhân vật trong `chars`) và tùy chọn `"bubble": "124 ký thật á?!"`.

```json
{
  "text": "Gì cơ, tận 124 ký thịt một năm á?!",
  "speaker": "cit",
  "cameo": true,
  "expr": "shock_jaw",
  "bubble": "124 ký thật á?!"
}
```

## Chạy trọn gói 1 lệnh (`run_chibi.py`)

```powershell
& "<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe" skills-v2\explained-oversimplified-chibi\engine\run_chibi.py <slug>
```
Tự động: xuất `script.json` → sinh giọng VieNeu-TTS → trộn nhạc 4 hồi → biên dịch `index.html` → `hyperframes lint` (0 lỗi) → render vào `<ROOT>\output\<slug>\<slug>.mp4` → ảnh QA 2×2 → đóng gói `package_output.py` → kiểm duyệt `qa_video.py`.
