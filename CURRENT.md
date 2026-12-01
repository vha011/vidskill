# CURRENT — Ảnh chụp trạng thái hiện tại

> Cập nhật: **2026-12-01 23:50 (GMT+7)** · Nhánh: `studio-plan-v2` · Commit cuối: `3839594`
> Chi tiết đầy đủ: xem `BACKLOG.md`

---

## TL;DR

**Phase 2 đã code xong (2026-12-01).** Giao diện 3 tầng, dây chuyền Python và giọng clone
đã nối đủ vòng: upload → clone nền (không đứng UI) → nghe thử → pipeline dùng giọng clone.
Còn thiếu: **nghiệm thu GUI của người dùng** (Phase 2). **Phase 3A đã dựng khung xong**
(2026-12-01): `vidskill-server/` (FastAPI + SQLite) ở `D:\Downloads\git\vidskill-server` —
đủ 7 endpoint theo plan v2, pytest 8 passed, chạy thử uvicorn OK; còn chờ chốt VPS để deploy
và Phase 3B (app kết nối server).

| Phase | Trạng thái |
|---|---|
| 1 — Khung + UI 3 tầng | ✅ Xong, đã xác minh end-to-end |
| 2 — Python bridge + voice clone | 🟢 Code xong · chờ nghiệm thu GUI |
| 3 — Thin Server + Antigravity + watcher | 🟡 3A xong khung + test · 3B chưa làm |
| 4 — UX polish | ⬜ Chờ |
| 5 — License Ed25519 | ⬜ Chờ (chỉ sau khi P1–P4 ĐẠT) |

---

## Xác minh gần nhất

```
cargo test   → 48 passed, 0 failed, 1 ignored (chạy lại 2026-12-01 sau sửa Phase 2)
               media 6 · pipeline 23 · story 19
npm run build → tsc sạch · vite OK (210 kB js / 15 kB css)
```

Test `ignored`: `ghi_kich_ban_vao_du_an_that_roi_python_doc_duoc` cần dự án thật tại
`herk-edit-kit/video-projects/studio-e2e` mới chạy được.

---

## Việc tiếp theo — 3 bước cụ thể

1. **Nghiệm thu Phase 2 (người dùng):** mở app → Voice Studio → clone thử 1 giọng
   (file mẫu 20–60 giây) → nghe thử → chạy pipeline 1 video ngắn với giọng clone đó.
2. **Deploy Phase 3A:** chốt VPS → `git init` cho `vidskill-server/` (allowlist AkiMCP
   chưa có `git init`) → docker compose + Caddy theo README → đồng bộ bản slim của
   herk-edit-kit vào `app/compiler/kit/` để bật engine cards thật (kit gốc ~7,5 GB).
3. Ổ C: còn **22 GB** trống (đo 2026-12-01) — không cần dọn gấp nữa.

---

## Điểm mấu chốt cần nhớ

- **Chat hiện KHÔNG gọi AI.** `send()` trong `App.tsx` chỉ: `parseCommand` → `makeSlug` →
  `scaffoldProject` → chạy pipeline. Kịch bản do `story.rs` dựng **tất định** từ chủ đề.
  → Phase 3 là phần thay thế cơ chế này bằng LLM thật.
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
