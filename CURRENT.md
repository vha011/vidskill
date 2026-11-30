# CURRENT — Ảnh chụp trạng thái hiện tại

> Cập nhật: **2026-11-29 19:50 (GMT+7)** · Nhánh: `main` · Commit cuối: `7f0e007`
> Chi tiết đầy đủ: xem `BACKLOG.md`

---

## TL;DR

**Đang ở Phase 2, gần xong.** Giao diện 3 tầng và toàn bộ dây chuyền Python đã chạy thật.
Còn thiếu: **UI upload giọng clone**, và **toàn bộ Phase 3** (cầu nối LLM Antigravity + watcher video).

| Phase | Trạng thái |
|---|---|
| 1 — Khung + UI 3 tầng | ✅ Xong, đã xác minh end-to-end |
| 2 — Python bridge + voice clone | 🟡 Backend xong · UI thiếu |
| 3 — Antigravity + watcher video | ⛔ Chưa bắt đầu |
| 4 — UX polish | ⬜ Chờ |
| 5 — License Ed25519 | ⬜ Chờ (chỉ sau khi P1–P4 ĐẠT) |

---

## Xác minh gần nhất

```
cargo test   → 48 passed, 0 failed, 1 ignored
               media 6 · pipeline 23 · story 19
npm run build → tsc sạch · vite OK (189 kB js / 15 kB css)
```

Test `ignored`: `ghi_kich_ban_vao_du_an_that_roi_python_doc_duoc` cần dự án thật tại
`herk-edit-kit/video-projects/studio-e2e` mới chạy được.

---

## Việc tiếp theo — 3 bước cụ thể

1. **Upload giọng clone trong `VoiceStudio`** — `api.cloneVoice()` đã có sẵn, chỉ cần
   nút chọn/kéo-thả file → gọi → phát `preview.wav`. Đây là mục nghiệm thu Phase 2.
2. **Sửa `clone_voice` blocking** — đổi `Command::output()` sang spawn + event
   (giống `run_step`), nếu không UI sẽ đứng khi clone giọng dài.
3. **Giải phóng ổ C:** — còn ~2,0 GB; cần thêm trước lần build release kế tiếp.

---

## Điểm mấu chốt cần nhớ

- **Chat hiện KHÔNG gọi AI.** `send()` trong `App.tsx` chỉ: `parseCommand` → `makeSlug` →
  `scaffoldProject` → chạy pipeline. Kịch bản do `story.rs` dựng **tất định** từ chủ đề.
  → Phase 3 là phần thay thế cơ chế này bằng LLM thật.
- **Media URL** phải là `http://vidskill.localhost/<path>`, không phải `vidskill://media/...`.
- **Build release** phải bằng `npx tauri build`, không dùng `cargo build --release`.
- `studio-app/` **chưa commit** vào git.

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
