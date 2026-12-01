---
name: explained-data-finance
description: Video giải thích dữ liệu tài chính / kinh tế dọc 9:16 (v3 Data-Driven: 12 bảng màu × 6 texture × 5 chrome × 4 bộ font × 4 kiểu phụ đề = 5.760 tổ hợp vỏ, 16 layout dọc không trùng lặp, lệnh remix cho 100+ video cùng 1 prompt).
---

# explained-data-finance (v3 — Data-Driven 3D · Chống lặp 100+ video)

Dọc **9:16 (1080×1920, 30 fps)**. Luôn dựng qua engine **`engine/build_finance.py`** để đảm bảo mỗi video trong 100 video cùng prompt đều khác biệt hoàn toàn về bảng màu, chất liệu nền, khung tiêu đề, bộ font, kiểu phụ đề, cấu trúc beat, biểu đồ và minh họa 3D.

## 5 trục biến thiên vỏ (5.760 tổ hợp) + 16 layout beat
- **12 bảng màu** (9 tối: `emerald-terminal`, `obsidian-gold`, `midnight-bloomberg`, `carbon-crimson`, `slate-quant`, `cobalt-fintech`, `forest-wealth`, `espresso-macro`, `indigo-quant`; 3 sáng: `paper-wsj`, `ivory-economist`, `blueprint-ledger`)
- **6 chất liệu nền** (`radial-grid`, `ticker-lines`, `dot-matrix`, `blueprint-mesh`, `diagonal-stripes`, `clean-glow`)
- **5 kiểu khung đỉnh** (`terminal-hud`, `ticker-strip`, `editorial-rule`, `minimal-pill`, `ledger-tab`)
- **4 bộ font Việt hóa** (`inter-terminal`, `vietnam-modern`, `condensed-press`, `roboto-quant`)
- **4 kiểu phụ đề Karaoke** (`karaoke-clean`, `karaoke-pill`, `karaoke-highlight`, `karaoke-underline`)
- **16 layout có hình học riêng biệt**: `hook.photo-kpi`, `hook.3d-vault`, `hook.split-card`, `chart.3d-bars`, `compare.duel-cards`, `compare.vs-stack`, `doc.press-clipping`, `doc.quote-dossier`, `chart.candlestick-area`, `chart.donut-split`, `chart.horizontal-bars`, `stat.3d-stack`, `flow.capital-chain`, `list.bento-metrics`, `outro.verdict-3d`, `outro.photo-takeaway`.

## Quy trình bắt buộc (v3)
1. **Giọng đọc & Timing**: `build_voiceover.py` → `assets/timing.json`, `mix_audio.py` → `assets/mix.wav`.
2. **Lập kế hoạch chống lặp (`plan`)**:
   ```powershell
   python skills-v2/explained-data-finance/engine/build_finance.py plan --intents hook,doc,compare,compare,chart,list,outro --seed <slug> --json
   ```
   Engine tự quét các video `explained-data-finance` trước đó, chọn 5 trục vỏ ít dùng nhất và **cấm 2 beat liền kề trùng hình học**.
3. **Nhân bản cùng 1 prompt ra 100 phiên bản khác nhau (`remix`)**:
   ```powershell
   python skills-v2/explained-data-finance/engine/build_finance.py remix <storyboard.json> --seed <slug-moi> --out <storyboard-moi.json>
   ```
   Tự đổi toàn bộ 5 trục vỏ và chuyển đổi chéo layout cùng `intent` (kèm bộ chuyển đổi dữ liệu tự động).
4. **Biên dịch, Lint, Render, Đóng gói & QA**:
   ```powershell
   python skills-v2/explained-data-finance/engine/build_finance.py build <thư-mục-dự-án>
   ```
   Sau đó `npx hyperframes lint` (0 lỗi) → `render` → `package_output.py` → `qa_video.py`.
