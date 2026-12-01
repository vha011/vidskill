# KẾ HOẠCH KIẾN TRÚC & TRIỂN KHAI v2: VIDSKILL STUDIO (DESKTOP + THIN SERVER BẢO VỆ SKILL)

> **Mục đích tài liệu:** Bản thiết kế kỹ thuật (Blueprint) chính thức để giao cho **Muse / AI Coding Agent** triển khai tiếp từ trạng thái hiện tại của `studio-app/` (xem `CURRENT.md` & `BACKLOG.md`).
> **Thay thế hoàn toàn** kế hoạch v1 cũ: giữ nguyên **100% thành quả Phase 1 & Phase 2** (`pipeline.rs`, `story.rs`, `media.rs`, `protocol.rs`, 48 Rust tests PASS), chỉ thay đổi kiến trúc **Phase 3 & Phase 5** sang mô hình **Desktop App + Thin Server** nhằm bảo vệ `SKILL.md`, kho Template HTML/GSAP và chống crack — trong khi vẫn dùng **Antigravity Python SDK** và máy khách để render video (tiết kiệm 100% tiền token AI & GPU server).

---

## 1. TRẠNG THÁI HIỆN TẠI & SO SÁNH VỚI KẾ HOẠCH CŨ

### Những gì ĐÃ XONG & GIỮ NGUYÊN (KHÔNG đập đi làm lại)
- **Phase 1 (✅ Xong — 10/10 UI E2E PASS):** Tauri v2 + React 18 + Vite 5, giao diện 3 tầng (`PresetCarousel`, `VideoPlayerPanel`, `ChatPanel`, `VoiceStudio`), splitter + đảo panel `⇄`, media URL `http://vidskill.localhost/`, `serve_range` 206, dò `<ROOT>` 3 tầng.
- **Phase 2 Backend (🟡 Gần xong — 48 Rust tests PASS):**
  - `src-tauri/src/pipeline.rs` đã chạy trực tiếp dây chuyền 8 bước (`voiceover → mix → assets → cards → lint → render → package → qa`) qua `run_step` + event streaming + `cancel_step` + `check_env`.
  - `src-tauri/src/story.rs` sinh `script.json` + `storyboard.json` tất định (sẽ giữ làm fallback offline/test và bộ schema chuẩn).
  - `clone_voice` backend + `api.cloneVoice()` frontend đã có.

### Những gì THAY ĐỔI so với kế hoạch v1 (bắt buộc để bảo vệ Skill)
| Hạng mục | Kế hoạch v1 (Cũ — **ĐÃ BỎ**) | Kế hoạch v2 (Mới — **ÁP DỤNG**) |
|---|---|---|
| **Danh sách Presets & Showreels** | Chép tay tĩnh từ `showreel_presets.html` vào `catalog.ts` | Tải động từ **Thin Server (`GET /api/v1/showreels`)**, có cache local; Admin cập nhật mẫu mới lúc nào khách thấy ngay |
| **Phase 3: Antigravity SDK** | Trỏ workspace thẳng vào `<ROOT>/vidskill` chứa `AGENTS.md` + `skills-v2/` trần; in raw chat/thoughts; có nút mở Google Antigravity App đồng bộ prompt | **Không có `AGENTS.md`/`skills-v2/` trên máy khách.** Tách **Create Agent** (Form + skill giải mã trong RAM) và **Edit Agent** (Chat sửa JSON không nạp `SKILL.md`); khóa raw output |
| **Bước `cards` (Biên dịch HTML/GSAP)** | Chạy `cards.py` / `build_*.py` + kho template trên máy khách | **Chuyển lên Thin Server (`POST /api/v1/compile`)**: gửi `storyboard.json` + độ dài audio → nhận bundle HTML/JS đã minify cho **đúng 1 video** → render xong xóa sạch thư mục tạm |
| **Phase 5: License & Chống crack** | Ed25519 + HWID offline thuần | Nâng cấp **Ed25519 + HWID + Server Session Key** + Certificate Pinning + đóng gói Python bằng **Nuitka** + Watermarking theo license |

> **Bẫy kỹ thuật cần tiếp tục giữ từ `BACKLOG.md`:**
> - Media URL **phải** là `http://vidskill.localhost/...` (không dùng `vidskill://media/...`).
> - Build release **phải** dùng `npm run tauri build` / `npx tauri build` (không dùng `cargo build --release` riêng lẻ).

---

## 2. KIẾN TRÚC TỔNG THỂ (DESKTOP APP + THIN SERVER)

```text
┌──────────────────────────────────────────────────────────────────────────┐
│                 THIN SERVER (VPS 1-2 vCPU, 1-2GB RAM, ~$5-10/tháng)      │
│                          FastAPI + SQLite + Caddy (HTTPS)                │
│                                                                          │
│  [Tài sản bí mật - KHÔNG BAO GIỜ phân phối xuống máy khách]              │
│  ├── skills_store/     (SKILL.md tối giản cho từng preset)               │
│  ├── templates_store/  (Kho HTML/CSS/GSAP cards + themes)                │
│  ├── compiler/         (cards.py, build_*.py — biên dịch JSON → HTML)    │
│  └── showreels/        (Danh sách showreels + ảnh/video preview cập nhật)│
└───────────────────────────────▲──────────────────────────────────────────┘
                                │ HTTPS + Certificate Pinning
                                │ + AES-256-GCM Payload (Session Key)
┌───────────────────────────────▼──────────────────────────────────────────┐
│                MÁY KHÁCH WINDOWS (studio-app — Tauri v2 + Rust)          │
│                                                                          │
│  [Frontend React]                                                        │
│  ├── Tầng 1: PresetCarousel (tải Showreels từ Server + cache local)      │
│  ├── Tầng 2A: VideoPlayerPanel (xem output/, tự reload khi video-ready)  │
│  ├── Tầng 2B: Create Form (tạo mới) + Safe Edit Chat (sửa storyboard)    │
│  └── Tầng 3: VoiceStudio (25 giọng + Upload Clone giọng VieNeu-TTS)      │
│                                                                          │
│  [Rust Core (src-tauri)]                                                 │
│  ├── pipeline.rs (8 bước; đổi bước `cards` gọi Server /api/v1/compile)   │
│  ├── server_client.rs (reqwest + Cert Pinning gọi Thin Server)           │
│  ├── crypto.rs (AES-256-GCM giải mã skill trong RAM + zeroize)           │
│  ├── watcher.rs (notify crate theo dõi output/ phát event video-ready)   │
│  └── license/ (HWID + Ed25519 + Windows Credential Manager)              │
│                                                                          │
│  [Python Worker — đóng gói Nuitka khi release]                           │
│  ├── antigravity_runner.py (Create Agent: RAM skill | Edit Agent: Schema)│
│  ├── validator.py (JSON Schema + giới hạn độ dài field + sinh diff text) │
│  └── Local Render: VieNeu-TTS → HyperFrames → FFmpeg → .mp4 (xóa temp)   │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 3. CƠ CHẾ BẢO VỆ TÀI SẢN 5 LỚP (BẮT BUỘC TUÂN THỦ)

### Lớp 1: Khóa đầu ra Chat & Tách 2 Agent *(Chặn moi prompt qua chat)*
1. **Create Agent (Tạo video lần đầu):**
   - Nhận đầu vào qua **Form có cấu trúc** (Preset, Theme, Giọng đọc, Thời lượng, Chủ đề/Nội dung bài viết).
   - Nhận bản `skill` giải mã từ RAM vào `LocalAgentConfig(system_instructions=...)`, ép đầu ra là JSON `script.json` + `storyboard.json` hợp lệ.
2. **Edit Agent (Chat sửa video — Multi-turn):**
   - Khi dự án đã có `storyboard.json`, mọi tin nhắn chỉnh sửa của user (*"Đổi cảnh 3 sang biểu đồ cột"*, *"Rút ngắn lời thoại đoạn 2"*...) đi qua **Edit Agent**.
   - Edit Agent **KHÔNG nạp `SKILL.md` bí mật** — chỉ nạp `storyboard.json` hiện tại + JSON Schema công khai của các loại card và thuộc tính cho phép.
3. **Khóa hiển thị đầu ra (`ChatPanel`):**
   - **Tuyệt đối không in raw text hay `thoughts` của AI ra giao diện.**
   - Validate chặt JSON bằng `validator.py` + giới hạn độ dài từng field (ví dụ: `title <= 80` ký tự, `narration <= 500` ký tự/cảnh) để chặn hành vi lừa AI nhét `SKILL.md` vào nội dung cảnh.
   - Nếu AI trả về sai schema → từ chối hiển thị và báo lỗi chung chung (*"Không thể xử lý yêu cầu, vui lòng thử lại"*).
   - Phản hồi trên `ChatPanel` do **code app tự sinh từ phép so sánh (diff)** giữa `storyboard` cũ và mới (ví dụ: *"✓ Đã cập nhật Cảnh 3 (`bar_chart`) và rút gọn lời thoại Cảnh 2"*).

### Lớp 2: Rút gọn `SKILL.md` & Biên dịch HTML trên Server
- `SKILL.md` cấp cho máy khách viết ở mức **tối giản** (chỉ mô tả tư duy chia cảnh & loại card trừu tượng).
- Toàn bộ kho Template HTML/CSS/GSAP, quy tắc dàn trang chi tiết, timing và script biên dịch (`cards.py`, `build_*.py`) **nằm trên Server**.
- Cấp skill theo chế độ **Lazy Load**: user chọn preset nào mới gọi `/api/v1/skill` lấy đúng preset đó (có rate-limit/ngày).
- Bước `cards` trong `pipeline.rs` gọi `POST /api/v1/compile` nhận bundle HTML/JS đã minify cho **riêng 1 video đó**; sau bước `package` xuất `.mp4` thì **xóa sạch thư mục HTML tạm**.

### Lớp 3: Bảo vệ đường truyền (Chặn Fiddler / Charles / mitmproxy)
- **Certificate Pinning** trong Rust (`server_client.rs` dùng `reqwest` + `rustls`): chỉ tin đúng SPKI/certificate hash của domain server. Phát hiện MITM proxy → ngắt kết nối ngay.
- **Mã hóa tầng ứng dụng (AES-256-GCM):** Nội dung skill từ `/api/v1/skill` được mã hóa bằng **session key ngắn hạn** (cấp khi xác thực `license_id + HWID`), không gửi chữ rõ kể cả bên trong HTTPS.

### Lớp 4: In-Memory Only & Đóng gói nhị phân
- **Không ghi `SKILL.md` xuống ổ đĩa:** Rust giải mã trong RAM (`crypto.rs`), truyền sang `antigravity_runner` qua stdin/IPC (không tạo file `.md` tạm), sau đó xóa sạch vùng nhớ bằng `zeroize`.
- **Đóng gói script Python bằng Nuitka** thành binary (`.exe`/`.pyd`) khi release, không phân phối file `.py` trần.
- **Tắt DevTools** trong bản Tauri release (`devtools: false`), Cargo profile: `strip = true`, `lto = true`, `panic = "abort"`.
- **Không** làm nút đồng bộ/đẩy prompt sang ứng dụng Google Antigravity desktop bên ngoài.

### Lớp 5: Watermarking theo License
- Server tự động chèn dấu vân tay vô hình (zero-width characters hoặc biến thể cụm từ gắn với mã băm `license_id`) vào skill khi trả về để truy vết tài khoản nếu bị rò rỉ.

---

## 4. ĐẶC TẢ THIN SERVER (`vidskill-server/` — Repo Private riêng)

```text
vidskill-server/
├── Dockerfile
├── docker-compose.yml          # FastAPI + Caddy (tự động HTTPS)
├── Caddyfile
├── requirements.txt            # fastapi, uvicorn, pydantic, cryptography, pyjwt
├── app/
│   ├── main.py                 # Entry point + rate limiting
│   ├── config.py               # Biến môi trường (Ed25519 keys, JWT secret, admin key)
│   ├── db.py                   # SQLite (licenses, devices, usage_logs, showreels)
│   ├── crypto.py               # Ed25519 verify, AES-256-GCM encrypt, watermarking
│   ├── routes/
│   │   ├── auth.py             # POST /api/v1/auth/activate, /refresh
│   │   ├── showreels.py        # GET  /api/v1/showreels + Admin CRUD cập nhật showreel
│   │   ├── skill.py            # POST /api/v1/skill (trả skill mã hóa + watermark)
│   │   └── compile.py          # POST /api/v1/compile (storyboard.json → HTML bundle)
│   └── compiler/               # Chuyển các script cards.py, build_*.py & templates lên đây
└── data/
    ├── skills/                 # Các file SKILL.md tối giản theo từng preset
    ├── showreels/              # showreels.json + thumbnail/video demo
    └── vidskill.db
```

### Hợp đồng API
| Endpoint | Method | Xác thực | Mô tả |
|---|---|---|---|
| `/api/v1/auth/activate` | `POST` | Public | Nhận `{ hwid, activation_key }`. Xác thực chữ ký Ed25519 + HWID + hạn dùng → trả `{ access_token, session_key_wrapped, expires_at }`. |
| `/api/v1/showreels` | `GET` | Token | Trả danh sách preset & showreels (`version`, danh sách preset, themes, URL preview). App cache local và chỉ tải lại khi `version` đổi. |
| `/api/v1/admin/showreels` | `POST/PUT` | Admin Key | Cho phép Admin cập nhật/thêm mới danh sách showreels & preset trực tiếp trên server. |
| `/api/v1/skill` | `POST` | Token | Nhận `{ preset_id, theme }`. Kiểm tra quota ngày → gắn watermark theo `license_id` → mã hóa AES-256-GCM bằng session key → trả payload mã hóa. |
| `/api/v1/compile` | `POST` | Token | Nhận `{ preset_id, theme, storyboard_json, audio_durations }`. Validate schema → biên dịch HTML/CSS/GSAP → minify → trả về bundle `.zip` của **duy nhất 1 video đó**. |

---

## 5. LỘ TRÌNH TRIỂN KHAI CHO MUSE (TIẾP NỐI TRỰC TIẾP TỪ `CURRENT.md`)

> **Chỉ dẫn cho Muse:**
> - **Phase 1 đã xong** (giữ nguyên). Thực hiện lần lượt từng mục bên dưới; sau mỗi Phase phải chạy `cargo test` và `npm run build` xanh trước khi đi tiếp.
> - Giữ cờ `DEV_BYPASS_LICENSE = true` trong Phase 2–4; chỉ bật `false` ở Phase 5 sau khi User xác nhận Phase 1–4 ĐẠT.

### Phase 2 (Đóng nốt phần còn thiếu)
1. **UI Upload giọng clone trong `VoiceStudio.tsx`:** Thêm nút chọn/kéo-thả `.wav/.mp3` → gọi `api.cloneVoice({ action: "create" })` → phát thử `preview.wav` ngay trên UI + bộ lọc `"Giọng đã Clone"`.
2. **Sửa `clone_voice` blocking trong Rust:** Đổi `Command::output()` sang spawn + event (giống `run_step` trong `pipeline.rs`) để UI không bị đơ khi clone giọng.
3. **Tích hợp `custom_voices/voices.json`:** Cập nhật `build_voiceover.py` tự nhận diện `ref_audio` cho giọng đã clone.
- **Nghiệm thu Phase 2:** Upload 1 file giọng 5s → nghe thử mượt không đơ UI → chạy pipeline tạo voiceover thành công bằng giọng vừa clone; `cargo test` xanh.

### Phase 3A: Dựng Thin Server (`vidskill-server/`)
1. Khởi tạo dự án FastAPI + SQLite + Docker + Caddyfile theo mục 4.
2. Triển khai 4 API cốt lõi (`/auth/activate`, `/showreels` + `/admin/showreels`, `/skill` mã hóa AES-256-GCM + watermark, `/compile` biên dịch `storyboard.json` → HTML bundle đã minify).
3. Chuyển các script biên dịch (`cards.py`, `build_*.py`) và kho template từ repo local lên `vidskill-server/app/compiler/`.
- **Nghiệm thu Phase 3A:** Viết `pytest` kiểm thử đủ 4 API: thêm showreel mới thấy ngay ở `/showreels`, `/skill` trả ciphertext + watermark, `/compile` sinh được bundle HTML hợp lệ cho HyperFrames.

### Phase 3B: Kết nối Server + Antigravity SDK An toàn + Watcher
1. **`PresetCarousel.tsx`:** Tải danh sách Showreels từ `GET /api/v1/showreels` (fallback cache local khi offline).
2. **Rust `server_client.rs` & `crypto.rs`:** Gọi `/skill`, giải mã **trong RAM**, truyền sang Python qua stdin/IPC rồi `zeroize` ngay lập tức (không ghi file `.md` ra ổ cứng).
3. **Python `antigravity_runner.py` + `validator.py`:**
   - **Tạo mới (Form):** Chạy `google-antigravity` SDK với `system_instructions` từ RAM → xuất `script.json` + `storyboard.json` → validate schema & giới hạn độ dài từng field.
   - **Sửa video (Edit Chat):** Chỉ nạp `storyboard.json` hiện tại + JSON Schema công khai (**không nạp `SKILL.md`**) → validate → sinh câu tóm tắt diff hiển thị trên `ChatPanel` (tuyệt đối không in raw text/thoughts).
4. **Cập nhật bước `cards` trong `pipeline.rs`:** Sau bước `voiceover`/`mix`/`assets`, gửi `storyboard.json` + độ dài audio lên Server `POST /api/v1/compile` → giải nén bundle HTML vào thư mục tạm → chạy `render` (HyperFrames) + `package` (FFmpeg) + `qa` → **xóa sạch thư mục HTML tạm**.
5. **Rust `watcher.rs` (`notify` crate):** Theo dõi `<ROOT>/output/` (debounce ~1.5s) → emit event `video-ready` để `VideoPlayerPanel` tự nạp video mới nhất.
- **Nghiệm thu Phase 3B:** Chọn preset từ server → điền form tạo video → AI viết kịch bản, server biên dịch HTML, máy khách render `.mp4` và tự hiện lên `VideoPlayerPanel` → gõ chat sửa cảnh/lời thoại → video cập nhật bản mới; kiểm tra ổ đĩa không sót `SKILL.md` hay HTML tạm; test prompt injection vào ô chủ đề & ô chat đều bị chặn.

### Phase 4: UX Polish & Nghiệm thu tổng thể
- Xử lý lỗi rõ ràng (mất mạng tới server, hết quota ngày, thiếu môi trường, hủy tác vụ giữa chừng).
- Hoàn thiện responsive cho nhiều kích thước màn hình Windows.
- **Checkpoint:** User trực tiếp test trọn vẹn luồng tạo & sửa video; xác nhận **ĐẠT** mới sang Phase 5.

### Phase 5 (CUỐI CÙNG): License Ed25519 + Hardening & Build Release
1. Triển khai `src-tauri/src/license/` (`hwid.rs`, `verify.rs`, `mod.rs`) dùng **Ed25519** + lưu token vào **Windows Credential Manager**.
2. Triển khai `LicenseModal.tsx` (hiển thị HWID + nút Copy gửi Admin + ô nhập Activation Key) và khóa mọi Tauri command cốt lõi ở tầng Rust khi chưa kích hoạt.
3. Bật **Certificate Pinning** trong `server_client.rs` theo SPKI hash của domain server thật.
4. Xây dựng CLI nội bộ `tools/keygen/` cho Admin sinh `Activation Key` từ HWID.
5. Đóng gói Python worker bằng **Nuitka**; cấu hình Release (`devtools: false`, `strip = true`, `lto = true`, `panic = "abort"`) và build bộ cài bằng `npx tauri build`.
- **Nghiệm thu Phase 5:** Máy chưa kích hoạt bị chặn ở cả UI, Rust và Server; bật Fiddler/mitmproxy bị app ngắt kết nối; kích hoạt đúng HWID chạy mượt; sai HWID hoặc đổi key bị từ chối.
