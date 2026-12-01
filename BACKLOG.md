# BACKLOG — Vidskill Studio

> Kế hoạch gốc: `STUDIO_APP_PLAN.md` (5 Phase). File này là **bảng việc sống**:
> việc gì xong, việc gì đang làm, việc gì chờ.
> Cập nhật lần cuối: **2026-11-29 19:50 (GMT+7)**

---

## 1. ĐÃ LÀM XONG

### Phase 1 — Khung Tauri v2 + giao diện 3 tầng ✅ HOÀN TẤT

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Khung Tauri v2 + React 18 + Vite 5 | ✅ | `studio-app/` |
| Tầng 1 — Preset carousel (11 preset, 4 có theme) | ✅ | `catalog.ts` chép tay từ `showreel_presets.html` |
| Tầng 2 — 2 panel video/chat + splitter + nút đảo ⇄ | ✅ | kéo được, đảo được |
| Tầng 3 — Voice studio (25 giọng, lọc giới tính/vùng/sao/tìm kiếm) | ✅ | `nghe_thu_giong.html` |
| Chat tự soạn câu lệnh đúng format `AGENTS.md` | ✅ | `A, <preset>, <giọng>, 60 giây, [theme], <chủ đề>` |
| Phát media qua `http://vidskill.localhost/` | ✅ | percent-encode tên file tiếng Việt |
| Chốt an toàn path traversal (`canonicalize().starts_with(root)`) | ✅ | có test |
| Dò `<ROOT>` 3 tầng (env → cwd → vị trí .exe) | ✅ | |
| Hỗ trợ 2 layout `output/` (mới lồng, cũ phẳng) | ✅ | 16 + 20 video |
| `serve_range` → 206 Partial Content (tua video chính xác) | ✅ | |
| CSP + `%TEMP%\vidskill-protocol.log` | ✅ | eprintln không hiện ở release |

**Bẫy đã gỡ (ghi lại để không vấp lại):**
- Media URL **phải** là `http://vidskill.localhost/...` — không phải `vidskill://media/...` (WebView2 coi scheme lạ là navigation → trang lỗi).
- Build release **phải** dùng `npm run tauri build` / `npx tauri build`. `cargo build --release` nhúng `devUrl` → app cố nối `localhost:1420` → trang lỗi.
- Thiếu Windows SDK debug libs → `LNK1181: dbghelp.lib` → cài `Microsoft.VisualStudio.Component.Windows11SDK.26100`.

### Phase 2 — Python Bridge & Voice Cloning 🟢 CODE XONG 2026-12-01 (chờ nghiệm thu GUI)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Chạy pipeline Python thật từ Rust (`run_step`) | ✅ | spawn + stream stdout/stderr |
| Event `pipeline:line / done / abort / error / complete` | ✅ | có lọc theo `run_id` |
| 8 bước dây chuyền | ✅ | voiceover → mix → assets → cards → lint → render → package → qa |
| `check_env` — kiểm tra python venv / node / hyperframes | ✅ | `EnvReport` |
| Huỷ tác vụ đang chạy (`cancel_step`) | ✅ | |
| Sinh `script.json` + `storyboard.json` từ chủ đề | ✅ | `story.rs`, **khuôn tất định — chưa gọi LLM** |
| `clone_voice` command (Rust) | ✅ | gọi `voice_clone.py` qua python venv |
| `api.cloneVoice()` (frontend) | ✅ | đã khai báo trong `api.ts` |
| UI upload giọng + nghe thử | ✅ | `VoiceStudio`: chọn file (lệnh Rust `pick_audio_files`) / kéo thả → `cloneVoice add` → `say` phát `preview.wav`; nút lọc **Clone (n)**; xoá giọng clone |
| **`bridge/server.py` (FastAPI/uvicorn tự bật/tắt)** | ❌ | chưa tạo; hiện chạy trực tiếp bằng `std::process::Command` |
| build_voiceover tự nhận giọng clone | ✅ | thiết kế `voices.json` đã bỏ: `clone_voice.py` lưu vào kho VieNeu `~/.vieneu/user_voices_v3_turbo.json`; `build_voiceover.py` nay nạp kho đó (`_load_user_voices`) trước khi synth |

**Test:** `48 passed, 0 failed` (media 6 · pipeline 23 · story 19 + 1 ignored cần dự án thật).
Frontend: `tsc -b` sạch, `vite build` OK (210 kB js / 15 kB css) — chạy lại 2026-12-01.

### Công cụ kiểm thử đã có
- `studio-app/tools/ws.py` — WebSocket client tối giản, không cần lib ngoài.
- `studio-app/tools/ui_test.py` — test UI end-to-end qua Chrome DevTools Protocol (**10/10 PASS**).
- `studio-app/tools/launch_capture.py` — chạy app + chụp màn hình qua PrintWindow.

---

## 2. ĐANG LÀM / VIỆC TRƯỚC MẮT

- [x] **Dọn ổ C:** — đã xoá 2 snapshot build `cargo target` trong
      `~/.workbuddy-ai/workspace/sessions/95833538-…/modify_backup_v2/commits/{3,4}`
      (10,2 GB: 6.343 file `.o`, `.pdb`, `.rmeta` — artifact sinh tự động, không phải source).
      → Đo lại 2026-12-01: ổ C còn **22 GB** trống — không còn gấp.
- [x] **Đưa `studio-app/` vào git** — kiểm chứng 2026-12-01: đã tracked và sạch (ghi chú cũ đã lỗi thời).

---

## 3. VIỆC TIẾP THEO (theo thứ tự ưu tiên)

### Phase 2 — đóng nốt
- [x] `VoiceStudio`: nút chọn file (Rust `pick_audio_files` qua plugin dialog) + kéo thả `.wav/.mp3` → `api.cloneVoice({action:"add"})` → nghe thử bằng `say` ra `preview.wav` (2026-12-01).
- [x] Lọc mục **"Giọng đã Clone"**: nút **Clone (n)** trong `VoiceStudio` + giọng clone hiện cùng danh sách (nhãn Clone).
- [x] `clone_voice` **blocking** → đã chuyển spawn + event giống `run_step`: trả `run_id`, event `clone:line` / `clone:done` / `clone:error`; `api.cloneVoice` giữ giao diện Promise cho UI.
- [x] `build_voiceover.py` tự nhận giọng clone qua kho VieNeu user voices (thay cho `custom_voices/voices.json`).
- [ ] **Nghiệm thu GUI:** người dùng mở app, clone thử 1 giọng thật và chạy pipeline 1 video ngắn bằng giọng clone.

### Phase 3 — Thin Server + Antigravity 🟡 3A XONG KHUNG 2026-12-01

**3A — `vidskill-server/` (repo riêng tại `D:\Downloads\git\vidskill-server`):** FastAPI + SQLite;
activate bằng activation key ký Ed25519 + HWID → JWT + session key bọc AES-256-GCM;
`/showreels` + admin CRUD (bump version); `/skill` watermark theo license + mã hoá session key +
quota ngày; `/compile` storyboard → bundle zip (engine `cards.py` khi có kit, `fallback` khi chưa);
`/runtime/manifest`; Docker + Caddy sẵn. **pytest 8 passed** + smoke uvicorn thật OK.
Việc còn: `git init` repo server (allowlist chưa có `git init`), chốt VPS + deploy, đồng bộ
bản slim herk-edit-kit (~7,5 GB bản gốc) vào `app/compiler/kit/`, viết skill tối giản thật cho
từng preset (đang là file mẫu), sinh presigned URL R2 cho manifest. **3B chưa bắt đầu.**
(Đặc tả cũ của Phase 3 bên dưới đã được plan v2 thay thế — giữ để đối chiếu.)
Hiện `send()` trong `App.tsx` **không gọi LLM**; nó `parseCommand` → `makeSlug` → `scaffoldProject` → chạy pipeline bằng `story.rs` (khuôn tất định). Đây là phần lớn nhất còn lại.

- [ ] `bridge/antigravity_client.py` + **Antigravity Python SDK** (`google-antigravity`), workspace trỏ `<ROOT>/vidskill`.
- [ ] Stream phản hồi chat về `ChatPanel` (WebSocket) — thay khuôn tất định bằng kịch bản do LLM viết.
- [ ] Nút **mở Google Antigravity App** từ Rust (`launch_antigravity_app`).
- [ ] `src-tauri/src/watcher.rs` (crate `notify`) theo dõi `<ROOT>/output/` → tự đẩy video mới render vào `VideoPlayerPanel`.
- [ ] **Nghiệm thu:** preset + giọng → gửi chủ đề → AI chạy → video tự hiện; chat tiếp để sửa → video cập nhật bản mới.

### Phase 4 — Tinh chỉnh UX
- [ ] Xử lý lỗi: thiếu môi trường, mất kết nối bridge, huỷ tác vụ, render lỗi.
- [ ] Responsive cho nhiều kích thước màn hình Windows.
- [ ] **Checkpoint:** người dùng test trọn luồng tạo & sửa video, xác nhận **ĐẠT**.

### Phase 5 — Bản quyền & chống crack ⛔ CHƯA LÀM (chỉ sau khi P1–P4 ĐẠT)
- [ ] `license/{hwid,verify,mod}.rs` — **Ed25519** bất đối xứng.
- [ ] `LicenseModal.tsx` — hiện Mã máy + Copy + ô nhập Activation Key.
- [ ] Gate license ở tầng Rust cho mọi command quan trọng + tắt DevTools bản release.
- [ ] `tools/keygen/` — CLI nội bộ sinh key từ Mã máy.
- [ ] Build installer: `strip + LTO + panic=abort`.

---

## 4. NỢ KỸ THUẬT / RỦI RO

| Vấn đề | Mức | Ghi chú |
|---|---|---|
| Dung lượng ổ C | 🟢 Đã xử lý | đo 2026-12-01 còn 22 GB trống |
| `clone_voice` blocking async runtime | 🟢 Đã sửa | spawn + event từ 2026-12-01 |
| Snapshot backup sinh tự động trong `~/.workbuddy-ai/workspace/sessions/` | 🟡 TB | Không loại trừ `src-tauri/target` → mỗi lần sửa file lại backup cả GB |
| `studio-app/` chưa commit | 🟢 Đã xử lý | đã tracked trong git; Phase 2 đã commit ở `2da6636` |
| `catalog.ts` chép tay từ HTML | 🟢 Thấp | Sửa preset/giọng phải sửa 2 nơi |
