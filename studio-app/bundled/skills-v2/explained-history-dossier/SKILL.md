---
name: explained-history-dossier
description: Video giải thích hồ sơ tư liệu / lịch sử / chính sách / điều tra v3 (16:9 · 1920×1080) chống lặp 100+ video. Gồm 12 bảng màu (7 nền tối + 5 nền giấy sáng), 6 kiểu khung (chrome), 5 chất liệu nền (texture), 4 bộ font Việt hóa, 4 kiểu xử lý ảnh (5.760 tổ hợp vỏ), 28 layout beat theo intent, lệnh remix cùng nội dung khác cách thể hiện, không mũi tên thừa, chữ đứng yên sắc nét, ảnh zoom mượt trong khung cố định.
---

# explained-history-dossier (v3) — 100 Video Khác Nhau, Cùng Nội Dung Khác Cách Thể Hiện

Ngang **16:9 (1920×1080, 30 fps)**. Kiến trúc Data-Driven chống lặp toàn diện với **5 trục biến thiên vỏ (5.760 tổ hợp)** × **28 layout beat (mỗi layout 2–3 biến thể)** + **lệnh `remix`** cho phép dựng **cùng 1 nội dung (`storyboard.json`)** ra hàng trăm cách thể hiện khác hẳn nhau.

> **QUY TẮC SỐ 1 (v3):** KHÔNG tự viết tay `index.html`. Luôn lập kế hoạch bằng `engine/build_dossier.py plan` (hoặc đổi cách thể hiện bằng `build_dossier.py remix`), rồi biên dịch ra `index.html` bằng `engine/build_dossier.py build`.

---

## 1. 5 Trục Biến Thiên Vỏ (5.760 Tổ Hợp)

Xem đầy đủ bằng lệnh: `python skills-v2/explained-history-dossier/engine/build_dossier.py themes`

1. **12 Bảng màu (`themes/`):**
   - **7 nền tối (Dark Archive):** `olive-archive`, `slate-intel`, `charcoal-bureau`, `sepia-ledger`, `navy-maritime`, `obsidian-red`, `forest-vault`.
   - **5 nền giấy sáng (Light Archival Paper):** `parchment-ink`, `newsprint-press`, `blueprint-paper`, `warm-manila`, `ivory-editorial`.
2. **6 Kiểu khung (`chrome`):** `classic-bar`, `classified-stamp`, `editorial-rule`, `minimal-frame`, `folder-tab`, `broadcast-ticker`.
3. **5 Chất liệu nền (`texture`):** `clean-gradient`, `micro-grid`, `dot-matrix`, `ledger-lines`, `crosshair-radar`.
4. **4 Bộ Font Việt hóa (`font_pack`):** `roboto-mono`, `condensed-press` (Barlow Condensed + Inter), `vietnam-editorial` (Be Vietnam Pro), `inter-tech` (Inter).
5. **4 Phong cách ảnh (`photo_style`):** `archival-bw`, `sepia-film`, `muted-cinema`, `high-contrast-noir`.

---

## 2. Kho 28 Layout Beat theo `intent`

Xem đầy đủ bằng lệnh: `python skills-v2/explained-history-dossier/engine/build_dossier.py list`

| Intent | Các layout xoay vòng |
|---|---|
| `hook` (3) | `hook.photo-panel` · `hook.full-bleed` · `hook.split-headline` |
| `stat` (5) | `stat.unit-grid` · `stat.bar-compare` · `stat.kpi-trio` · `stat.trend-line` · `stat.big-callout` |
| `pivot` (3) | `pivot.dossier-shift` · `pivot.cause-chain` · `pivot.quote-verdict` |
| `phase` (4) | `phase.timeline-rail` · `phase.event-cards` · `phase.photo-brief` · `phase.vertical-dossier` |
| `compare` (3) | `compare.versus-split` · `compare.matrix-table` · `compare.scorecard` |
| `map` (3) | `map.dossier-geo` · `map.focus-banner` · `map.split-callout` |
| `document` (2) | `doc.excerpt-highlight` · `doc.redacted-file` |
| `profile` (2) | `doc.entity-profile` · `doc.dual-profile` |
| `outro` (3) | `outro.metric-question` · `outro.verdict-summary` · `outro.split-takeaway` |

---

## 3. Quy trình dựng & Remix (cùng nội dung, khác cách thể hiện)

### Cách A — Video mới từ đầu
```powershell
python skills-v2/explained-history-dossier/engine/build_dossier.py plan `
  --intents hook,stat,pivot,map,phase,compare,outro --seed <slug> --json
python skills-v2/explained-history-dossier/engine/build_dossier.py build "<ROOT>\herk-edit-kit\video-projects\<slug>"
```

### Cách B — Remix cùng nội dung sang cách thể hiện hoàn toàn khác
```powershell
python skills-v2/explained-history-dossier/engine/build_dossier.py remix `
  "<ROOT>\herk-edit-kit\video-projects\<slug>\storyboard.json" `
  --seed <ten-phien-ban-moi> `
  --out "<ROOT>\herk-edit-kit\video-projects\<slug>\storyboard.json"
python skills-v2/explained-history-dossier/engine/build_dossier.py build "<ROOT>\herk-edit-kit\video-projects\<slug>"
```
`remix` tự động đổi cả 5 trục vỏ (`theme`, `chrome`, `texture`, `font_pack`, `photo_style`) và hoán đổi chéo layout cùng `intent` (kèm bộ chuyển đổi dữ liệu tự động), đồng thời cấm 2 beat liền kề trùng hình học.

---

## 4. Luật cứng chất lượng hình ảnh
- **Không rung chữ:** Tuyệt đối không scale/translate `.stage` hay khối chứa chữ; chữ đứng yên 100% sau khi xuất hiện.
- **Zoom ảnh mượt trong khung cố định:** Khung `.photo` đứng cứng (`overflow:hidden`), ảnh bên trong tràn mép `inset:-6px` và chỉ zoom `img` (`scale 1.0 → 1.08`), không bao giờ hở viền trắng.
- **Không mũi tên vô nghĩa:** Mũi tên chỉ xuất hiện trong `pivot.cause-chain` (nối trực tiếp Bước 1 → 2 → 3), `pivot.dossier-shift` (`A → B`), và `map.*` (nối 2 tọa độ điểm thật).
