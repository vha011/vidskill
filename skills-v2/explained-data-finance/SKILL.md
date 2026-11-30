---
name: explained-data-finance
description: Video giải thích dữ liệu tài chính / kinh tế dọc 9:16 (v2 Data-Driven: 6 bảng màu, 12 layout dọc chống lặp 100+ video, kho Asset 3D Isometric SVG, ảnh thật Ken Burns, biểu đồ cột 3D & đường gradient, phụ đề Karaoke).
---

# explained-data-finance (v2 — Data-Driven 3D · Chống lặp 100+ video)

Dọc **9:16 (1080×1920, 30 fps)**. Không dùng khung HTML 5-beat tĩnh nữa; luôn dựng qua engine **`engine/build_finance.py`** để đảm bảo mỗi video trong 100 video cùng prompt đều khác nhau về bảng màu, cấu trúc beat, biểu đồ và minh họa 3D.

## Quy trình bắt buộc (v2)
1. **Giọng đọc & Timing**: `build_voiceover.py` → `assets/timing.json`, `mix_audio.py` → `assets/mix.wav`.
2. **Lập kế hoạch chống lặp (`plan`)**:
   ```powershell
   python skills-v2/explained-data-finance/engine/build_finance.py plan --intents hook,compare,doc,chart,outro --seed <slug> --json
   ```
   Engine tự quét các video `explained-data-finance` trước đó, chọn **Theme ít dùng nhất** (`emerald-terminal`, `obsidian-gold`, `midnight-bloomberg`, `carbon-crimson`, `slate-quant`, `paper-wsj`), xoay vòng `texture`, `chrome`, và **cấm 2 beat liền kề trùng hình học**.
3. **Minh họa 3D & Ảnh thật (bắt buộc)**:
   - Mọi cảnh đều có **ảnh thật** (`photo`: Wikimedia/NASA) hoặc **Asset 3D Isometric SVG** (`3d-gold-coins`, `3d-rocket`, `3d-factory`, `3d-vault`, `3d-chart-up`, `3d-globe`).
   - Tuyệt đối không để cảnh chỉ có 2 ô chữ trơ trọi trên nền trống.
4. **Biên dịch, Lint, Render, Đóng gói & QA**:
   ```powershell
   python skills-v2/explained-data-finance/engine/build_finance.py build <thư-mục-dự-án>
   ```
   Sau đó `npx hyperframes lint` (0 lỗi) → `render` → `package_output.py` → `qa_video.py`.
