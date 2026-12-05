# CURRENT — Ảnh chụp trạng thái hiện tại

> Cập nhật: **2026-12-05 11:17 (+07)** · Nhánh: `studio-plan-v2` (working tree có thay đổi 04/12 + 05/12 chưa commit)
> Chi tiết đầy đủ: xem `BACKLOG.md`

---

## TL;DR

Đã hoàn tất **Phương án 2** (test lại nhóm đã nối) và **Phương án 1** (nối engine native cho nhóm còn thiếu trong 20 card `showreel_presets.html`):
- **Lỗi scaffold đã sửa sạch** (`prep-bundled.mjs` không còn đè `_shared/`, vá tách `=` trong `new-project.bat`).
- **Toàn bộ 14/20 card tạo từ chủ đề trong `showreel_presets.html` đã nối đúng engine native** (gồm `Finpath`, `GeoRoute`, và 7 preset `HtmlCompiler` qua `html_compiler_bridge.py` mà không sửa preset gốc):
  - **12/14 card đã chạy Create thật qua AI Router → xuất MP4 có tiếng thành công trong ngày 05/12** (7 card `QA ĐẠT` tuyệt đối: `finpath-editorial-9x16`, `stickman-stage-pan`, `aigeek-blueprint`, `explained-vox-cards`, `pro-geobrief-16x9`, `pro-editorial-9x16`, `explained-oversimplified-chibi`; 5 card ra MP4 + tiếng chuẩn với ghi chú QA của engine gốc: `pro-geostory-9x16`, `illustrated-geo-route`, `explained-history-dossier`, `explained-history-chronicle`, `explained-geo-map`).
  - **2/14 card có ghi nhận:** `stickman-split-comedy` (render CPU nặng, vượt timeout 600s ở 42,9s video dù đã ghi khung 1080×1920) và `bds-review-sales` (rơi về luồng hỏi-đáp chat `awaiting=true`, đã chứng minh MP4 110,2s hôm 04/12).
  - **6/20 card còn lại:** 2 card edit video quay thật (`talking-head-edit`, `short-form-edit`, chưa nối luồng UI) + 4 card bị chặn ngoài app (3 dính `muse2api` đang khóa, 1 script one-off `aigeek-documentary`).
- **UX nút "Đưa vào chat":** đã thêm tự động mở **Phiên mới** (`newSession()`, xoá sạch hội thoại/pipeline/`slug`/`bdsWait`) trước khi điền câu lệnh mới trong `studio-app/src/App.tsx` (`npm run build` 0 lỗi).
- **Vá Vox & Finpath:** `_card_id_prompt_block` + `_repair_vox_slots_and_config` (chặn chữ mẫu tiếng Anh & `$NaN`/`$UNDEFINED` trên `stock-chart`) và `_normalize_finpath_scene_fields` cho cả 14 loại cảnh Finpath (chặn lỗi `nodes` dạng chuỗi ở `flow_network`) — đã kiểm chứng trực tiếp trên 2 dự án lỗi của Voic (`huong-di-cua-kinh-doanh-2027` 12/12 cảnh OK; `kinh-te-vn-2027-se-ra-sao` `b01`/`b02` sạch).
- **Chống lặp 100 video cùng 1 chủ đề (`variation_planner.py` + `unique_slug` + chip `✦ Tự động`):** tận dụng nguyên vẹn `plan_style`/pool gốc của 9 engine (`split`, `stagepan`, `georoute`, `finpath`, `blueprint`, `dossier`, `chronicle`, `geomap`, `vox` — gỡ lỗi `seed=42` & khóa cứng `finpath-lime`), mở rộng chuẩn đa trục ít-dùng-nhất cho 4 preset còn lại (`pro-*`, `chibi`), cộng tầng Story Spine (1.440 tổ hợp) và lịch sử bền trong `%APPDATA%\app.vidskill.studio\variation_history\`. Stress test **100/100 + 13/13 preset ĐẠT**; test sống 2 video AI Create cùng chủ đề ra 2 style/palette/góc kể/cảnh hoàn toàn khác nhau.
- **Build `.exe` mới nhất HOÀN TẤT (`2026-12-05 11:16:49`):** `studio-app/backend/target/release/vidskill-studio.exe` (**4.853.248 B** · `PROD_INDEX=True` · `PROD_ASSETS=True` · `SKILL_MD_COUNT=0` · `VP_OK=True` · `BRIDGE_OK=True`).

| Hạng mục | Trạng thái |
|---|---|
| Phase 1 — Khung Tauri v2 + UI 3 tầng | ✅ Xong |
| Phase 2 — Python bridge + voice clone | ✅ Code xong |
| Phase 3 — Thin Server + OnlyDEVS Router + 14 engine native | ✅ Code, test E2E & build `.exe` 11:01 hoàn tất · Chờ Voic mở app kiểm tra chéo |
| Phase 4 — UX polish & 2 preset edit video quay thật | ⬜ Chờ chốt |
| Phase 5 — License Ed25519 + bộ cài NSIS nhẹ | ⬜ Chờ (sau khi P1–P4 ĐẠT) |

---

## Xác minh gần nhất (2026-12-05)

```
cargo test (studio-app/backend)  → 89 passed, 0 failed (21 lib · 6 media · 43 pipeline · 19 story · 1 ignored)
tsc --noEmit / vite build        → 0 lỗi (dist/assets/index-BH61XDxX.js 269 kB)
prep-bundled.mjs                 → exit 0 · 0 file SKILL.md trong bundled-staging
Variation stress + live 2-video  → Story Spine 100/100 · 13/13 preset PASS · 2 video thật cùng chủ đề khác style/màu/hook/cảnh
Create E2E thật (AI Router)      → 12/14 preset chủ đề ra MP4 thật có tiếng (7 QA ĐẠT, 5 ghi chú engine gốc)
tauri build --no-bundle          → exit 0 · vidskill-studio.exe 4.853.248 B (11:16:49) · PROD=True · SKILL_MD=0 · VP_OK=True
```

---

## Việc tiếp theo

1. **Voic đóng `vidskill-studio.exe` đang chạy** rồi báo em chạy lại `npm run tauri -- build --no-bundle` (~15–30s) để ghi bản `.exe` mới chứa đủ 14 engine.
2. **Nghiệm thu GUI trên bản `.exe` mới** và chốt có cần nối thêm 2 card edit video quay thật (`talking-head-edit`, `short-form-edit`) hay commit working tree không.
