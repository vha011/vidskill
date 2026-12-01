# KẾ HOẠCH KIẾN TRÚC & TRIỂN KHAI v2: VIDSKILL STUDIO (DESKTOP + THIN SERVER BẢO VỆ SKILL)

> **⚠️ BẮT ĐẦU ĐỌC TỪ ĐÂY (DÀNH CHO MUSE — TRÁNH NHẦM LẪN VỚI VIỆC ĐANG LÀM):**
> 1. **KHÔNG ĐẬP ĐI LÀM LẠI** code Phase 1 & Phase 2 đã viết (`pipeline.rs`, `story.rs`, `media.rs`, `protocol.rs`, 48 Rust tests PASS).
> 2. **VIỆC ĐANG LÀM DỞ (LÀM XONG TRƯỚC):** Hoàn tất 3 đầu việc cuối của **Phase 2** (xem mục 5 — Phase 2 & `CURRENT.md`).
> 3. **PHẦN KIẾN TRÚC MỚI (CHỈ ÁP DỤNG TỪ PHASE 3 TRỞ ĐI):** Toàn bộ nội dung **Thin Server + 5 lớp bảo vệ Skill + bộ 3 Local Runtime (`VieNeu-TTS`, `herk-edit-kit`, `muse2api`) + Kết nối Muse** dưới đây **thay thế hoàn toàn** đặc tả Phase 3 & Phase 5 của bản v1 cũ.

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
│  └── Bộ 3 Local Runtime (cài trên máy khách, gom từ 1 repo/Release chung)│
│      ├── VieNeu-TTS     (lồng tiếng + Instant Voice Cloning)             │
│      ├── herk-edit-kit  (HyperFrames + FFmpeg render .mp4 → xóa temp)    │
│      └── muse2api       (127.0.0.1:18610 — sinh clip video AI từ tài     │
│                          khoản Muse của khách để gắn vào bước `assets`)  │
└──────────────────────────────────────────────────────────────────────────┘
```

### Quy ước đóng gói Local Runtime (Cloudflare R2) & cập nhật `config.rs`
- **Tách làm 2 kho phân phối:**
  1. **Repo Private (`vidskill-server`):** Chỉ chứa `SKILL.md`, kho template, compiler (`cards.py`, `build_*.py`) — tuyệt đối không phân phối cho khách.
  2. **Cloudflare R2 (Private Bucket — gói Free 10 GB, egress \$0):** Chứa 3 gói runtime nhẹ, tách rời nhau để cập nhật độc lập:
     - `herk-runtime-vX.zip` (`herk-edit-kit` + FFmpeg + Node portable).
     - `muse2api-runtime-vX.zip` (`muse2api` + Python gọn).
     - `vieneu-runtime-vX.zip` (`VieNeu-TTS` + Python gọn — **KHÔNG đóng gói file model AI nặng** vào zip; model giọng đọc tự tải từ Hugging Face ở lần chạy đầu tiên và lưu cố định qua biến môi trường `HF_HOME=%LOCALAPPDATA%\VidskillStudio\runtime\hf_cache` để các lần cập nhật sau không phải tải lại).
- **Cơ chế tải 1-click trên `studio-app`:** Lần đầu mở app (hoặc khi có phiên bản mới), app gọi `GET /api/v1/runtime/manifest` (có xác thực License) → Thin Server trả về `version`, `sha256` và **Presigned URL có hạn 30 phút** trỏ thẳng tới Cloudflare R2 → Rust tải trực tiếp từ R2 (hỗ trợ resume qua HTTP `Range`, kiểm tra `SHA-256`) và giải nén vào `%LOCALAPPDATA%\VidskillStudio\runtime\`. Khi tải model Hugging Face lần đầu, UI hiện rõ tiến độ để khách không tưởng app treo.
- **Cập nhật `src-tauri/src/config.rs`:** Hiện tại `config.rs` nhận diện `<ROOT>` dựa vào thư mục `vidskill/skills-v2`. Khi phát hành cho khách (không còn `skills-v2/` trên máy khách), cập nhật `config.rs` ưu tiên dò thư mục runtime chứa `herk-edit-kit` / `VieNeu-TTS` / `muse2api` / `output` (vẫn giữ tương thích ngược với cấu trúc dev có `vidskill/skills-v2`).

### Kết nối tài khoản Muse (`muse2api` Cookie Import — đơn giản cho user)
Chrome **chặn** ứng dụng ngoài tự động cài unpacked extension vào trình duyệt đang chạy. Vì vậy `studio-app` cung cấp nút **"Kết nối tài khoản Muse"** (tự bật `muse2api` ngầm tại `http://127.0.0.1:18610`) với 2 cách cực dễ cho người dùng:
1. **Cách mặc định (0 bước cài extension — khuyên dùng):** Mở một cửa sổ con Tauri WebView2 trỏ thẳng tới `https://muse.ai`. Khách đăng nhập bình thường trong cửa sổ đó → Rust đọc cookie của `muse.ai` và `POST` thẳng vào `http://127.0.0.1:18610/admin/accounts/import` → tự đóng cửa sổ và hiện badge **"✓ Đã kết nối Muse"**.
2. **Cách dùng Chrome Extension local (nếu khách đã đăng nhập sẵn trên Chrome — không dùng Chrome Web Store):**
   - Nút trong app tự chuẩn bị thư mục `muse2api/src/muse2api/web/extension/`, **copy sẵn đường dẫn vào Clipboard**, đồng thời **mở sẵn `chrome://extensions`** trên Chrome kèm hướng dẫn 3 bước ngắn (*Bật Developer Mode → Load unpacked → `Ctrl+V` + Enter*).
   - Khách bấm **Import** trên extension ở tab `muse.ai`; app tự polling `GET http://127.0.0.1:18610/admin/accounts` để tự đổi trạng thái **"✓ Đã kết nối Muse"** ngay khi cookie được import thành công.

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
| `/api/v1/runtime/manifest` | `GET` | Token | Trả danh sách 3 gói runtime (`herk`, `muse2api`, `vieneu`) kèm `version`, `sha256` và **Cloudflare R2 Presigned URL** (hạn 30 phút) để `studio-app` tải trực tiếp từ R2. |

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
4. **Cập nhật bước `cards` trong `pipeline.rs` & `config.rs`:**
   - Cập nhật `config.rs` dò được thư mục runtime (`VieNeu-TTS`, `herk-edit-kit`, `muse2api`, `output`) mà không đòi buộc phải có `vidskill/skills-v2` trên máy khách (vẫn giữ tương thích ngược khi chạy dev).
   - Sau bước `voiceover`/`mix`/`assets`, gửi `storyboard.json` + độ dài audio lên Server `POST /api/v1/compile` → giải nén bundle HTML vào thư mục tạm → chạy `render` (HyperFrames) + `package` (FFmpeg) + `qa` → **xóa sạch thư mục HTML tạm**.
5. **Rust `watcher.rs` (`notify` crate):** Theo dõi `<ROOT>/output/` (debounce ~1.5s) → emit event `video-ready` để `VideoPlayerPanel` tự nạp video mới nhất.
6. **Tích hợp bật `muse2api` & Kết nối tài khoản Muse:**
   - Rust tự khởi động `muse2api` ngầm (`127.0.0.1:18610`) khi cần chạy preset có clip AI (hoặc khi bấm nút **"Kết nối Muse"**).
   - Thêm modal **"Kết nối tài khoản Muse"**: ưu tiên mở cửa sổ con WebView2 đăng nhập `https://muse.ai` → Rust tự lấy cookie gửi `POST /admin/accounts/import`; kèm tùy chọn cài Chrome Extension local (tự mở `chrome://extensions` + copy sẵn đường dẫn `muse2api/src/muse2api/web/extension/` vào Clipboard + hướng dẫn 3 bước) + polling `GET /admin/accounts` để tự báo **"✓ Đã kết nối Muse"**.
- **Nghiệm thu Phase 3B:** Chọn preset từ server → điền form tạo video → AI viết kịch bản, server biên dịch HTML, máy khách render `.mp4` và tự hiện lên `VideoPlayerPanel` → gõ chat sửa cảnh/lời thoại → video cập nhật bản mới; kết nối tài khoản Muse thành công không cần mở terminal; kiểm tra ổ đĩa không sót `SKILL.md` hay HTML tạm; test prompt injection vào ô chủ đề & ô chat đều bị chặn.

### Phase 4: First-Run Setup (R2 Runtime), UX Polish & Nghiệm thu tổng thể
- **Màn hình Setup lần đầu (Runtime Updater):** Gọi `GET /api/v1/runtime/manifest`, tải 3 gói runtime từ R2 Presigned URL (hỗ trợ resume + kiểm tra `SHA-256`), giải nén vào `%LOCALAPPDATA%\VidskillStudio\runtime\`, đặt `HF_HOME` cố định vào `runtime\hf_cache` và hiển thị tiến độ khi VieNeu-TTS tải model từ Hugging Face lần đầu.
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
