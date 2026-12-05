# BACKLOG — Vidskill Studio

> Kế hoạch gốc: `STUDIO_APP_PLAN.md` (5 Phase). File này là **bảng việc sống**: việc gì xong, việc gì đang làm, việc gì chờ.
> Cập nhật lần cuối: **2026-12-05 11:17 (+07)** — hoàn tất hệ thống chống lặp 100 video cùng chủ đề (học & giữ nguyên cơ chế gốc mạnh nhất của 9 engine, mở rộng sang 4 engine còn lại + tầng Story Spine + `unique_slug` + chip `✦ Tự động`) và xuất bản release `.exe` mới (`11:16:49`).

---

## ✅ TRẠNG THÁI 2026-12-05 — ĐÃ SỬA SCAFFOLD + NỐI ENGINE 14/20 CARD `showreel_presets.html`

### Đã hoàn tất & xác minh ngày 05/12

1. **Sửa gốc rễ lỗi scaffold (`new-project.ps1` trỏ nhầm `output\new-project.ps1`) — XONG.**
   - Gốc rễ: `studio-app/backend/prep-bundled.mjs` chép đè cả `repo/skills-v2/_shared/` lên `bundled/`, làm mất `new-project.bat`/`ps1` bản app. Đã loại trừ `_shared/` khi overlay và vá tách `=` trong `studio-app/bundled/skills-v2/_shared/scripts/new-project.bat`.
   - Kiểm chứng: `prep-bundled.mjs` exit 0, `0` file `SKILL.md` trong gói; toàn bộ 14 preset đều qua bước `scaffold` exit 0.

2. **Nối thêm 8 engine native (Phương án 1 + sửa `dossier` local) — XONG (không sửa preset gốc):**
   - `Family::Finpath` (`finpath-editorial-9x16`): `voiceover` → `engine` (`finpath_engine.py render --fetch`) → `qa`.
   - `Family::GeoRoute` (`illustrated-geo-route`): `voiceover` → `mix` → `assets` → `engine` (`georoute_engine.py full`) → `package` → `qa`.
   - `Family::HtmlCompiler` qua cầu nối `skills-v2/_shared/scripts/html_compiler_bridge.py` (`voiceover` → `mix` → `engine` → `assets` → `lint` → `render` → `package` → `qa`) cho **7 preset có compiler HTML riêng**: `explained-history-dossier`, `explained-history-chronicle`, `explained-geo-map`, `pro-editorial-9x16`, `pro-geobrief-16x9`, `pro-geostory-9x16`, `explained-oversimplified-chibi`.
   - Đồng bộ `antigravity_runner.py`, `validator.py`, `qa_video.py`, `html_compiler_bridge.py` ở cả `studio-app/bundled/skills-v2/_shared/scripts/` và `skills-v2/_shared/scripts/`.
   - Test tự động: `cargo test` **88 passed, 0 failed** (21 lib + 6 media + 42 pipeline + 19 story, 1 ignored); `tsc --noEmit` & `vite build` 0 lỗi; `py_compile` 0 lỗi.

3. **Bảng kiểm chứng Create thật đầu-cuối cho 20/20 card trong `showreel_presets.html` (05/12):**

| # | Preset (`showreel_presets.html`) | Họ pipeline | Kết quả Create thật (AI Router → MP4) | Ghi chú |
|---|---|---|---|---|
| 1 | `finpath-editorial-9x16` | `Finpath` | ✅ **MP4 32,17s** (1080×1920, 27,0 MB) | **QA ĐẠT** (−14,2 LUFS, 0 lỗi) |
| 2 | `stickman-stage-pan` | `StickmanStagePan` | ✅ **MP4 36,25s** (1080×1920, 1,96 MB) | **QA ĐẠT** |
| 3 | `aigeek-blueprint` | `Blueprint` | ✅ **MP4 29,50s** (1920×1080, 88,4 MB) | **QA ĐẠT** |
| 4 | `explained-vox-cards` | `Cards` | ✅ **MP4 36,43s** (1920×1080, 13,1 MB) | **QA ĐẠT** |
| 5 | `pro-geobrief-16x9` | `HtmlCompiler` | ✅ **MP4 20,77s** (1920×1080, 0,55 MB) | **QA ĐẠT** |
| 6 | `pro-editorial-9x16` | `HtmlCompiler` | ✅ **MP4 19,97s** (1080×1920, 0,50 MB) | **QA ĐẠT** |
| 7 | `explained-oversimplified-chibi` | `HtmlCompiler` | ✅ **MP4 23,87s** (1080×1920, 4,58 MB) | **QA ĐẠT** |
| 8 | `pro-geostory-9x16` | `HtmlCompiler` | ✅ **MP4 23,23s** (1080×1920, 0,58 MB) | Có tiếng; QA cảnh báo LRA 2,6 do test chạy `mix_audio` không `--acts` |
| 9 | `illustrated-geo-route` | `GeoRoute` | ✅ **MP4 20,00s** (1080×1920, 6,04 MB) | Có tiếng; engine gốc xuất −26,1 LUFS (không sửa preset gốc) |
| 10 | `explained-history-dossier` | `HtmlCompiler` | ✅ **MP4 20,00s** (1920×1080, 1,01 MB) | Có tiếng; sửa xong lỗi rơi về `cards.py`; QA báo 2 đoạn tĩnh (đặc trưng engine gốc) |
| 11 | `explained-history-chronicle` | `HtmlCompiler` | ✅ **MP4 36,83s** (1920×1080, 4,17 MB) | Có tiếng; QA báo 2 đoạn tĩnh (đặc trưng engine gốc) |
| 12 | `explained-geo-map` | `HtmlCompiler` | ✅ **MP4 29,73s** (1080×1920, 1,82 MB) | Có tiếng; QA báo 3 đoạn tĩnh (đặc trưng engine gốc) |
| 13 | `stickman-split-comedy` | `StickmanSplit` | ⚠️ Chạy đúng nhưng render chậm | Đã xuất MP4 1080×1920 (12,03s/42,9s) trước khi chạm timeout 600s của script test |
| 14 | `bds-review-sales` | `Bds` | ⚠️ Luồng hỏi-đáp chat | Create lần đầu AI trả bảng chưa khớp khung → rơi về `awaiting=true` hỏi tọa độ trong chat (video thật 110,2s đã chứng minh 04/12) |
| 15–16 | `talking-head-edit`, `short-form-edit` | Video quay thật (`INPUT.md`) | ⬜ Chưa nối luồng UI | Đã kiểm chứng `faster_whisper` có sẵn trong venv; cần video người nói quay thật |
| 17–20 | `explained-cartoon-story-hyd`, `promo-city-montage`, `animated-story-ai`, `aigeek-documentary` | Ngoại lệ / bị chặn | ⛔ Bị chặn ngoài app | 3 preset dính `muse2api` đang khóa; `aigeek-documentary` là script one-off |

4. **UX nút "➜ Đưa vào chat" tự mở "Phiên mới" — XONG (05/12 10:33):** bấm "Đưa vào chat" ở `PresetCarousel` nay gọi `newSession()` (xoá lịch sử chat, trạng thái pipeline, `slug`, `bdsWait`) trước khi điền câu lệnh mới vào ô nhập (`studio-app/src/App.tsx`, `npm run build` 0 lỗi).

5. **Vá lỗi Vox (`It all comes down to one number.` / `$NaN`) & Finpath (`s07` `nodes` chuỗi) — XONG (05/12 10:58):**
   - `_card_id_prompt_block` trong `antigravity_runner.py` nay nạp tên `slots` & `img` thật từ `style.json` + `custom-cards.json` kèm quy tắc tiếng Việt + schema `{x, y}` cho `vox.custom.stock-chart`.
   - `_repair_vox_slots_and_config` tự chuẩn hoá `title`→`headline`, `headline`/`highlight`→`pre/key/post`, và `points[].label/value`→`{x, y}` — xác minh trực tiếp trên `kinh-te-vn-2027-se-ra-sao` (`b01` hết chữ tiếng Anh, `b02` hết `$NaN`/`$UNDEFINED`).
   - `_normalize_finpath_scene_fields` chuẩn hoá mảng/object con của cả 14 loại cảnh Finpath (`nodes`, `items`, `bars`, `columns`, `points`, `rows`, `clauses`, `polaroids`, `left`/`right`, `title_lines`, `tags`) — xác minh trực tiếp trên `huong-di-cua-kinh-doanh-2027` (`12/12` cảnh gồm `s07` render 1080×1920 OK).

6. **Hệ thống chống lặp 100 video khác nhau dù cùng 1 chủ đề — XONG & KIỂM CHỨNG (05/12 11:16):**
   - **Kiến trúc 3 tầng (tôn trọng & giữ nguyên toàn bộ cơ chế gốc mạnh hơn trong `skills-v2/<preset>/`):**
     - *Tier 1A (`stickman-split-comedy`, `stickman-stage-pan`, `illustrated-geo-route`):* phát hiện lỗi gốc là app chưa gọi `*_style.py plan` nên engine rơi về fallback `history=[], seed=42` (mọi video y hệt nhau). Nay `variation_planner.py` gọi trực tiếp `plan_style` + `apply_plan_to_storyboard` gốc của từng preset với lịch sử bền ở `%APPDATA%\app.vidskill.studio\variation_history\` và `seed` riêng.
     - *Tier 1B (`finpath-editorial-9x16`):* sửa lỗi runner từng khóa cứng `finpath-classic` + `finpath-lime`; nay gọi trực tiếp `finpath_style.plan_style` gốc xoay trọn 6 style × 14 palette × camera × transition (giữ nguyên màu khi user ghim tay).
     - *Tier 1C (`aigeek-blueprint`):* xoay `palette` ít dùng nhất + `seed` mới + `unique_slug` để `blueprint_style.resolve` gốc tự xoay đủ 15 trục cấu trúc/bề mặt.
     - *Tier 2 (`explained-vox-cards`, `explained-history-dossier`, `explained-history-chronicle`, `explained-geo-map`):* nạp trực tiếp pool gốc (`THEMES`, `CHROMES`, `TEXTURES`, `FONT_PACKS`, `PHOTO_STYLES`, `LAYOUTS`, `INTENT_POOLS`) và xoay theo lịch sử bền ở `%APPDATA%` (khắc phục việc `scan_history` cũ chỉ quét `herk-edit-kit/video-projects` rỗng), cấm trùng `geometry` liền kề và cân bằng sáng/tối.
     - *Tier 3 (`pro-editorial-9x16`, `pro-geobrief-16x9`, `pro-geostory-9x16`, `explained-oversimplified-chibi`):* áp dụng chuẩn chọn đa trục ít-dùng-nhất (`pick_least` + tránh video liền trước + chống trùng chữ ký học từ `blueprint_style.py`) cho trình tự cảnh, chất liệu sân khấu, chuyển động camera, bối cảnh và cặp nhân vật.
     - *Tầng chung cho cả 13 preset:* **Story Spine** (10 góc tiếp cận × 6 kiểu mở bài 3s × 4 nhịp dựng × 6 intent arc = **1.440 cấu trúc kể chuyện**), `pipeline::unique_slug` tự tăng `-2`, `-3`… khi tạo lại cùng chủ đề (không còn lỗi `"đã tồn tại"`), và chip **`✦ Tự động`** làm mặc định trong `PresetCarousel.tsx` (bấm chọn màu cụ thể sẽ ghim màu đó và vẫn xoay mọi trục còn lại).
   - **Kiểm chứng:**
     - Stress test 100 video cùng 1 chủ đề: Story Spine **100/100 không trùng**; **13/13 preset** đạt đa dạng vỏ/bối cảnh/camera (10/10 hoặc 9/10); test ghim `finpath-gold` giữ đúng palette.
     - Test sống 2 video AI Create liên tiếp cùng 1 chủ đề `"Kinh tế Việt Nam 2027 sẽ ra sao?"`: Video #1 (`finpath-classic` + `finpath-lime`, góc cái giá ẩn) vs Video #2 (`paper-dossier` + `finpath-crimson`, góc 3 kịch bản) — khác hoàn toàn style, màu, tiêu đề, hook và trình tự cảnh.
     - `cargo test`: **89 passed, 0 failed** (gồm `unique_slug_tu_tang_hau_to_khi_trung_thu_muc`); `npm run build`: **0 lỗi**.

7. **Build release `.exe` mới nhất (2026-12-05 11:16:49) — ĐÃ XÁC MINH PRODUCTION:**
   - File: `studio-app/backend/target/release/vidskill-studio.exe` (**4.853.248 B**, `2026-12-05 11:16:49`).
   - Xác minh: `TAURI_BUILD_EXIT=0`, `PROD_INDEX=True`, `PROD_ASSETS=True`, `SKILL_MD_COUNT=0`, `VP_OK=True`, `BRIDGE_OK=True`.

---

## 🗂 THÔNG TIN BÀN GIAO & QUY CHUẨN VẬN HÀNH

- **Repo:** `D:\Downloads\git\vidskill` (working tree có thay đổi 04/12 + 05/12 chưa commit).
- **Preset gốc bất khả xâm phạm:** `skills-v2/<preset>/` — không sửa nội dung preset/skill/engine gốc.
- **Chống lộ skill:** gói app (`bundled-staging` / `target/release/bundled`) không được chứa `SKILL.md`.
- **Build release:** trong `studio-app/` chạy `npm run tauri -- build --no-bundle` (đóng app trước khi build; xác minh `/index.html`, `/assets/index-`, `0` file `SKILL.md`).
- **AI Router local:** OnlyDEVS tại `http://127.0.0.1:57120/v1`, model `gemini-4-hydrogen-medium`, cấu hình ở `%APPDATA%\app.vidskill.studio\server.json`.
- **Media Server live:** Instabox `studioapp` (`https://8642-agrdfc6wz4g2xvikbaqh2u5htq.instabox.tech`, catalog **v9**, 20 preset đúng `showreel_presets.html` commit `95931bf`, quota 200/ngày).

---

## B. VIỆC CHƯA LÀM / HẠNG MỤC TIẾP THEO

1. **[TRƯỚC MẮT]** Voic đóng `vidskill-studio.exe` đang mở → chạy lại `npm run tauri -- build --no-bundle` để xuất bản `.exe` gộp đủ 14 engine đã nối (đã biên dịch sẵn nên link rất nhanh).
2. **Nối luồng UI cho 2 preset edit video quay thật (`talking-head-edit`, `short-form-edit`)** nếu Voic muốn đưa vào app (`faster_whisper` đã có sẵn trong venv).
3. **Nghe kiểm chứng audio thật cho bản sửa TTS đọc giá BĐS** & rà `_create_bds` nếu muốn AI điền thẳng `INPUT.md` ngay lượt Create đầu tiên.
4. **Yêu cầu cài thêm theo preset** (đợt sau): cài on-demand `faster-whisper` / `opencv` / `scipy` theo bảng yêu cầu từng preset.
5. **Lỗ hổng `qa_video.py`:** thêm check "thời lượng MP4 ≈ tổng timing".
6. **App gửi `hw_info` khi kích hoạt** & đổi đường dẫn `muse2api` khi muse mở khóa lại.
7. **Phase 4–5 (sau khi nghiệm thu GUI ĐẠT):** tinh chỉnh UX lỗi/responsive, bộ cài NSIS nhẹ Cách 1, bản quyền Ed25519 + keygen.
