# CURRENT — Ảnh chụp trạng thái hiện tại

> Cập nhật: **2026-12-02 17:05 (GMT+7)** · Nhánh: `studio-plan-v2` · Commit cuối: `13ff8bc` (trước commit tài liệu này)
> Chi tiết đầy đủ: xem `BACKLOG.md`

---

## TL;DR

**Phase 2 đã code xong (2026-12-01).** Giao diện 3 tầng, dây chuyền Python và giọng clone
đã nối đủ vòng: upload → clone nền (không đứng UI) → nghe thử → pipeline dùng giọng clone.
Còn thiếu: **nghiệm thu GUI của người dùng** (Phase 2). **Phase 3A đã dựng khung xong**
(2026-12-01): `vidskill-server/` (FastAPI + SQLite) ở `D:\Downloads\git\vidskill-server` —
đủ 7 endpoint theo plan v2, pytest 8 passed, chạy thử uvicorn OK. **Phase 3B đã code xong**
(2026-12-02): app gọi được Thin Server (activate/showreels/skill/compile/manifest, giải mã
trong RAM), bước cards compile trên server, cầu AI Create/Edit, watcher video-ready, modal
Thin Server + Kết nối Muse. Đã deploy thử server lên Instabox (bản test, tự pause).
Còn chờ: nghiệm thu GUI 3B, nhập API key Gemini để bật AI thật (SDK đã cài + nối
xong 2026-12-02), chốt VPS deploy thường trực. **AI qua router cục bộ OnlyDEVS
(2026-12-02 chiều):** app đã hỗ trợ gọi router Antigravity tại 127.0.0.1:57120/v1
(pool tài khoản của khách) thay cho Gemini API key — cấu hình trong modal Thin
Server (địa chỉ + key + model + nút Kiểm tra), đã điền sẵn địa chỉ và model ưu tiên gemini-4-hydrogen vào
server.json; còn chờ người dùng dán API key của router rồi nghiệm thu tạo video thật.

| Phase | Trạng thái |
|---|---|
| 1 — Khung + UI 3 tầng | ✅ Xong, đã xác minh end-to-end |
| 2 — Python bridge + voice clone | 🟢 Code xong · chờ nghiệm thu GUI |
| 3 — Thin Server + Antigravity + watcher | 🟢 3A xong · 3B code xong · chờ nghiệm thu GUI + SDK thật |
| 4 — UX polish | ⬜ Chờ |
| 5 — License Ed25519 | ⬜ Chờ (chỉ sau khi P1–P4 ĐẠT) |

---

## Xác minh gần nhất

```
cargo test   → pass toàn bộ, 0 failed (48 test cũ + 6 test mới: config 3 · crypto 3)
               chạy lại 2026-12-02 sau Phase 3B
npm run build → tsc sạch · vite OK (219 kB js / 16 kB css)
smoke runner trên máy thật → antigravity_runner.py tạo script.json + storyboard.json
               hợp lệ (9 câu / 9 beat cho 60s) sau khi ép stdio UTF-8
```

Test `ignored`: `ghi_kich_ban_vao_du_an_that_roi_python_doc_duoc` cần dự án thật tại
`herk-edit-kit/video-projects/studio-e2e` mới chạy được.

---

## Việc tiếp theo — 3 bước cụ thể

1. **Nghiệm thu Phase 2 (người dùng):** mở app → Voice Studio → clone thử 1 giọng
   (file mẫu 20–60 giây) → nghe thử → chạy pipeline 1 video ngắn với giọng clone đó.
2. **Nghiệm thu Phase 3B (người dùng):** mở app → nút **Thin Server** → nhập địa chỉ
   bản test Instabox + activation key test → **Kích hoạt** → tạo 1 video (bước cards sẽ
   compile trên server, log pipeline ghi rõ) → thử sửa bằng chat (cần SDK, xem bước 3).
3. **AI thật:** SDK đã cài + runner đã nối đúng Agent API (2026-12-02) — chỉ còn nhập
   API key Gemini: chạy `setx GEMINI_API_KEY "<key>"` trong terminal rồi mở lại app.
   Chưa có key thì Create vẫn chạy bộ sinh tất định (notes ghi DEV STUB), Edit báo
   `sdk_unavailable`.
   Đã kiểm chứng chế độ không-key (2026-12-02): SDK lẫn harness đều bắt buộc Gemini
   API key trên đường mặc định — đăng nhập Antigravity của máy không thay được key
   qua SDK này; đường không-key chỉ còn Vertex / gateway `base_url` / LiteRT local.
   ĐÃ CHỐT (2026-12-02): dùng API key AI Studio của khách (BYOK) — máy hiện CHƯA
   có key, chờ người dùng `setx GEMINI_API_KEY` rồi chạy probe đo quota (BACKLOG).
   KẾT QUẢ ĐO QUOTA (2026-12-02): lượt test 5 video 0 video (lỗi scaffold, chưa
   chạm API); ma trận key 2 dừng ngay preset đầu với 429 (Free Tier 20 lượt
   `generate_content`/ngày cho `gemini-4-hydrogen`); ma trận key 3 (14:33–15:30)
   chạy 5 preset rồi dừng vì 429 ở preset thứ 5 (lỗi ghi model `gemini-3.6-flash`,
   thử lại sau ~23h11m) — 0 video hoàn chỉnh: 4 preset đầu lỗi bước cards
   (`cards.py` chưa có style cho preset explained-*). Số video/giờ và video/ngày
   VẪN CHƯA đo được bằng video thật; trần lý thuyết ≈ 10 video/ngày trên key mới
   vẫn chỉ là ước tính. Cần key mới (hoặc chờ reset quota) + bổ sung style cards
   rồi chạy lại. Chi tiết xem BACKLOG.
4. **Deploy thường trực:** chốt VPS → `git init` cho `vidskill-server/` (allowlist AkiMCP
   chưa có `git init`) → docker compose + Caddy theo README → đồng bộ bản slim của
   herk-edit-kit vào `app/compiler/kit/` để bật engine cards thật (kit gốc ~7,5 GB).
5. Ổ C: còn **22 GB** trống (đo 2026-12-01) — không cần dọn gấp nữa.

---

## Điểm mấu chốt cần nhớ

- **Chat đã có cầu AI (Phase 3B) nhưng mặc định vẫn tất định.** Khi đã cấu hình
  activation key (modal Thin Server), `send()` soạn kịch bản qua `ai_draft_script`
  (skill tối giản từ server → `antigravity_runner.py`); chưa cấu hình thì vẫn dùng
  `story.rs` tất định. Tin nhắn thường trên dự án đã có (không bắt đầu bằng `A,`) được
  coi là yêu cầu sửa → `ai_edit_project` (không nạp SKILL.md, chỉ hiện diff tóm tắt).
  SDK google-antigravity 0.1.24 đã cài vào venv VieNeu và runner đã nối Agent API
  thật (commit `66c05c7`; test bằng key giả trả về API_KEY_INVALID từ Google) — chỉ
  còn thiếu API key thật. Chưa có key thì Create dùng bộ sinh tất định của runner
  (notes ghi rõ DEV STUB), Edit báo `sdk_unavailable`. Lưu ý: import lạnh của SDK
  mất ~109 giây trên máy này, nên lần gọi AI đầu tiên của app sẽ chậm.
- **Bản test Instabox:** `https://8642-agrdfc6wz4g2xvikbaqh2u5htq.instabox.tech`
  (máy `studioapp`, free sandbox — tự pause sau 30 phút, tối đa chạy 2 giờ; license
  test đã tạo sẵn trên máy đó). Chỉ để kiểm chứng, không phải deploy thường trực.
- **muse2api ĐÃ verify thật (2026-12-02):** bản www222fff/muse2api 0.4.0 tại
  `D:\Downloads\git\muse2api`, deps đã cài vào venv VieNeu (app khởi động muse2api
  bằng chính venv python đó qua PYTHONPATH=src). `/admin/*` bắt buộc
  `Authorization: Bearer <key trong data/api_key>`; import đúng dạng
  `{"accounts": [...]}` — app đã sửa theo ở commit `66c05c7`, cargo test pass.
  Pool hiện có 17 tài khoản nhưng available = 0 (2 invalid): kiểm tra lại tài
  khoản Muse khi dùng thật.
- **Media URL** phải là `http://vidskill.localhost/<path>`, không phải `vidskill://media/...`.
- **Build release** phải bằng `npx tauri build`, không dùng `cargo build --release`.
- `studio-app/` **đã nằm trong git** (kiểm chứng 2026-12-01); thay đổi Phase 2
  (lib.rs, api.ts, VoiceStudio.tsx, build_voiceover.py) đã commit ở `2da6636`.
- **Thin Server (3A)** nằm ở repo riêng `D:\Downloads\git\vidskill-server` (chưa `git init`):
  chạy local bằng `python run.py serve` (cổng 8642), test bằng `python run.py pytest`,
  tạo license bằng `python run.py license`. `/compile` đang dùng engine `fallback` khi
  chưa có kit; có `VIDSKILL_KIT_DIR` thì tự chuyển sang `cards.py` thật.
- **Giọng clone** lưu ở `~/.vieneu/user_voices_v3_turbo.json` (kho của VieNeu, do
  `clone_voice.py` quản) — không dùng `custom_voices/voices.json` như bản nháp cũ.
  `build_voiceover.py` đã nạp kho này trước khi synth nên `script.json` ghi tên giọng
  clone là chạy được. `clone_voice` (Rust) nay chạy nền: trả `run_id` ngay, kết quả
  về qua event `clone:done`/`clone:error`, log qua `clone:line`.

---

## Môi trường

Rust 1.100.1 · MSVC Build Tools 14.44.35207 · Windows SDK 10.0.26100 · Node 22.22.2 · npm 10.9.7
Chrome 158 + `agent-browser` (dùng cho `ui_test.py`).

## Lệnh hay dùng

```bash
cd studio-app/src-tauri && cargo test            # 48 test
cd studio-app && npm run build                    # typecheck + vite
cd studio-app && npx tauri build                  # build release ĐÚNG cách
cd studio-app && python tools/ui_test.py          # E2E qua CDP (cần app đang chạy)
```


## Cap nhat 2026-12-02 (toi): Router OnlyDEVS chay that

- Da co video hoan chinh dau tien qua router OnlyDEVS (pool Antigravity,
  model gemini-4-hydrogen-medium): Create 21s, Edit 14s, tong chuoi ~6 phut,
  file o Videos-da-lam\test-quota-api\router-explained-vox-cards.mp4.
- Da sua goc re loi cards (runner ep style engine tu storyboard mau) - cac
  preset explained-* khong con chet o buoc cards khi chay local.
- ai_model trong cau hinh app = gemini-4-hydrogen-medium (router khong co id
  Hydrogen tran). Buoc tiep: nghiem thu trong GUI app (dan key -> Kiem tra
  router -> tao video), va giai quyet nguon skill cho app (Thin Server).
