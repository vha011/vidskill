# KẾ HOẠCH KIẾN TRÚC & TRIỂN KHAI: VIDSKILL STUDIO (WINDOWS DESKTOP APP — RUST / TAURI)

> **Mục đích tài liệu:** Bản thiết kế kỹ thuật (Blueprint) để giao cho AI coding (DeepSeek / Agent) triển khai từng giai đoạn một cách chuẩn xác, bám sát mã nguồn hiện có của hệ thống `vidskill`.

---

## 1. QUYẾT ĐỊNH NỀN TẢNG: DESKTOP APP (TAURI v2 + RUST)

**Kết luận:** Xây dựng **Windows Desktop App bằng Tauri v2 (Rust backend + Web UI frontend)** — **KHÔNG dùng Electron**, **KHÔNG chỉ làm Web App thuần**.

### Lý do chọn Tauri v2 + Rust
1. **Chống crack tốt nhất trong nhóm app có giao diện hiện đại:**
   - Toàn bộ logic bảo mật (đọc phần cứng tạo **Mã máy duy nhất / Hardware ID**, xác thực **Mã kích hoạt** bằng chữ ký số bất đối xứng **Ed25519**, kiểm tra bản quyền trước khi mở khóa chức năng) nằm hoàn toàn trong **Rust native binary (`.exe`)**, không lộ mã nguồn JS/Python như Electron hay Web App.
   - Có thể áp dụng `strip`, `LTO`, `panic = "abort"` và các lớp anti-tamper/anti-debug trong Rust.
2. **Gọn nhẹ & hiệu năng cao:**
   - Dùng sẵn Microsoft Edge WebView2 trên Windows → file `.exe` chỉ ~8–15 MB (nhẹ hơn Electron ~10 lần), tốn ít RAM khi máy đang chạy song song `VieNeu-TTS` và `HyperFrames` render video.
3. **Tái sử dụng 100% tài nguyên UI có sẵn:**
   - Frontend dùng HTML/CSS/TypeScript (Vite + React hoặc Vanilla TS) → kế thừa trực tiếp thiết kế dark-mode, dữ liệu preset từ `showreel_presets.html` và dữ liệu 25 giọng từ `nghe_thu_giong.html`.
4. **Dễ phát triển theo giai đoạn:**
   - Giai đoạn 1–4 tập trung làm tính năng & test mượt hoàn toàn (có thể bật cờ `LICENSE_ENABLED = false` khi test).
   - **Giai đoạn 5 (Cuối cùng):** Bật màn hình xác thực mã kích hoạt + build bản phát hành có bảo vệ.

---

## 2. BẢN ĐỒ HỆ THỐNG HIỆN CÓ & CẤU TRÚC APP MỚI

### Thư mục hiện có trên máy (`<ROOT>` = thư mục cha của `vidskill`)
```text
<ROOT>/
├── vidskill/
│   ├── AGENTS.md                        # Luật điều phối & cú pháp lệnh chuẩn
│   ├── showreel_presets.html            # Nguồn dữ liệu preset, mô tả, ảnh preview, bảng màu
│   ├── nghe_thu_giong.html              # Nguồn dữ liệu 25 giọng (id, file, gender, region, style, star)
│   ├── voice_samples/                   # 25 file .wav nghe thử
│   ├── skills-v2/                       # Các preset & script dùng chung
│   │   └── _shared/scripts/build_voiceover.py
│   └── studio-app/                      # <-- [DỰ ÁN MỚI SẼ TẠO TẠI ĐÂY]
├── herk-edit-kit/                       # Engine render video HyperFrames
├── VieNeu-TTS/                          # Engine giọng đọc & Instant Voice Cloning (v3 Turbo)
│   └── .venv/Scripts/python.exe
└── output/                              # Nơi xuất video MP4 kết quả (<slug>/<slug>.mp4)
```

### Cấu trúc thư mục đề xuất cho `vidskill/studio-app/`
```text
studio-app/
├── src-tauri/                           # [RUST CORE]
│   ├── Cargo.toml                       # tauri v2, notify, tokio, ed25519-dalek, sha2, sysinfo/wmi
│   ├── tauri.conf.json
│   └── src/
│       ├── main.rs                      # Entry point
│       ├── lib.rs                       # Đăng ký Tauri commands & state
│       ├── config.rs                    # Tự động tìm <ROOT>, vidskill, VieNeu-TTS, output
│       ├── watcher.rs                   # Theo dõi thư mục <ROOT>/output/ (notify crate)
│       ├── media.rs                     # Liệt kê video output, ảnh QA, serve/stream file an toàn
│       ├── bridge.rs                    # Quản lý tiến trình Python Bridge (Antigravity + VieNeu-TTS)
│       └── license/                     # [PHASE 5 - LÀM CUỐI CÙNG]
│           ├── mod.rs                   # Trạng thái kích hoạt, đọc/ghi file license
│           ├── hwid.rs                  # Sinh Mã máy duy nhất (Hardware ID)
│           └── verify.rs                # Xác thực Activation Key bằng Ed25519 Public Key
├── bridge/                              # [PYTHON BRIDGE] Chạy bằng VieNeu-TTS/.venv/Scripts/python.exe
│   ├── server.py                        # Local RPC/HTTP/WebSocket (chỉ lắng nghe 127.0.0.1)
│   ├── antigravity_client.py            # Cầu nối gửi/nhận chat với Google Antigravity
│   └── voice_clone.py                   # Xử lý upload audio 3–8s → clone giọng qua VieNeu-TTS v3 Turbo
├── tools/                               # [ADMIN TOOL - KHÔNG ĐÓNG GÓI VÀO APP CLIENT]
│   └── keygen/                          # Tool Rust CLI cho Admin tạo Activation Key từ Mã máy
└── src/                                 # [FRONTEND UI — Vite + React + TypeScript]
    ├── App.tsx
    ├── components/
    │   ├── TopHeader.tsx                # Trạng thái kết nối Antigravity, nút mở app Antigravity, nút Đảo Panel
    │   ├── PresetCarousel.tsx           # Tầng 1: Card preset + Prev/Next + nút đưa lệnh vào Chat
    │   ├── VideoPlayerPanel.tsx         # Tầng 2A: Play/Pause, Stop, -5s, +5s, seekbar, chọn lịch sử video
    │   ├── ChatPanel.tsx                # Tầng 2B: Khung chat yêu cầu tạo/sửa video + progress log
    │   ├── VoiceStudio.tsx              # Tầng 3: Danh sách 25+ giọng, lọc, nghe thử, upload clone
    │   └── LicenseModal.tsx             # [PHASE 5] Màn hình nhập mã kích hoạt + Mã máy + nút Copy
    └── data/
        ├── presets.ts                   # Tách sạch từ showreel_presets.html
        └── voices.ts                    # Tách sạch từ nghe_thu_giong.html + merge custom_voices
```

---

## 3. ĐẶC TẢ CHI TIẾT CÁC TÍNH NĂNG

### 3.1. Tầng 1 — Thanh Preset Carousel (Trên cùng)
- Hiển thị danh sách các preset từ `showreel_presets.html` / `AGENTS.md`:
  - `explained-vox-cards` (16:9), `explained-history-dossier` (16:9), `explained-history-chronicle` (16:9), `explained-cartoon-story-hyd` (16:9), `explained-fdi-timeline` (9:16), `explained-data-finance` (9:16), `explained-geo-map` (9:16), `explained-gym-business` (9:16), `explained-investigative` (9:16), `talking-head-edit`, `animated-story-ai`.
- **Nút điều hướng:** Có nút **Quay lại (Prev ◀)** và **Tiếp theo (Next ▶)** để trượt qua các card preset (hỗ trợ cả cuộn ngang mượt).
- **Nội dung mỗi Card:** Ảnh preview, tên preset, badge tỉ lệ (`16:9` / `9:16`), chọn nhanh bảng màu (nếu preset có `themes/` như `history-chronicle`, `history-dossier`).
- **Nút "Đưa vào khung Chat":**
  - Tự động lắp ghép chuỗi lệnh chuẩn theo `AGENTS.md` vào ô nhập chat (kèm giọng đang chọn ở Tầng 3), ví dụ:
    ```text
    A, explained-vox-cards, Thùy Dung, 2 phút, [Nhập chủ đề video tại đây]
    ```
  - Focus con trỏ ngay vào đoạn `[Nhập chủ đề video tại đây]` để người dùng gõ chủ đề và nhấn Gửi.

### 3.2. Tầng 2 — Khu vực làm việc 2 Panel + Nút Đảo vị trí (`⇄`)
- Mặc định: **Trái = Khung xem Video**, **Phải = Khung Chat**.
- **Nút Đảo 2 Panel (`⇄ Swap Panels`):**
  - Đặt ở thanh công cụ giữa hoặc trên header.
  - Khi bấm, hoán đổi vị trí Trái ↔ Phải mượt mà (dùng CSS Flex/Grid order) và lưu lại vào `localStorage` để giữ nguyên cho lần mở sau.
  - Cho phép kéo thay đổi độ rộng 2 panel (resizable splitter).

#### Panel Video Player (`VideoPlayerPanel`)
- **Bộ nút điều khiển bắt buộc:**
  - `Play / Pause` (phím tắt `Space`).
  - `Stop` (dừng phát và đưa thời gian về `00:00`).
  - `Pre -5s` (tua lùi 5 giây, phím tắt `←`).
  - `Next +5s` (tua tiến 5 giây, phím tắt `→`).
- **Tiện ích bổ sung:**
  - Thanh timeline (seekbar) hiển thị `mm:ss / mm:ss`, chỉnh âm lượng, tốc độ phát (`0.75x`, `1x`, `1.25x`, `1.5x`), nút toàn màn hình.
  - Dropdown/thanh chọn **Lịch sử video trong `<ROOT>/output/`** (tự động quét các file `<slug>/<slug>.mp4`, sắp xếp mới nhất lên đầu).
  - Nút mở nhanh thư mục chứa video (`output/<slug>/`) và xem ảnh QA (`<slug>-qa.jpg`).
  - **Tự động cập nhật:** Khi Antigravity render xong file `.mp4` mới (hoặc ghi đè file cũ sau khi sửa), Rust `watcher.rs` gửi event xuống Frontend → Video Player tự nạp video mới nhất (kèm cache-bust timestamp) và hiện thông báo *"Video mới đã sẵn sàng!"*.

#### Panel Chat (`ChatPanel`)
- Khung hội thoại 2 chiều: tin nhắn User và phản hồi từ Google Antigravity.
- Hiển thị **trạng thái tiến độ realtime** khi AI đang làm việc (ví dụ: *Đang soạn kịch bản → Đang tạo giọng VieNeu-TTS → Đang render HyperFrames → Hoàn tất*).
- Hỗ trợ **chat nối tiếp nhiều lượt (Multi-turn)** để chỉnh sửa video hiện tại (ví dụ: *"Đổi giọng sang Hải Đăng"*, *"Cảnh 3 chữ hơi nhỏ, tăng kích thước lên 20%"*, *"Rút ngắn đoạn mở đầu còn 5 giây"*).
- Có nút **"Phiên mới (New Video)"** để bắt đầu 1 dự án video khác sạch ngữ cảnh.

### 3.3. Tầng 3 — Kho Giọng Đọc & Upload Clone Giọng (`VoiceStudio`)
- **Hiển thị 25 giọng sẵn có** (đọc từ `nghe_thu_giong.html` & phát trực tiếp file từ `vidskill/voice_samples/*.wav`) + các giọng người dùng tự clone.
- **Bộ lọc đa điều kiện (kết hợp được với nhau):**
  - Giới tính: `Tất cả` | `Nam` | `Nữ`
  - Vùng miền: `Tất cả` | `Bắc` | `Trung` | `Nam`
  - Nhãn: `⭐ Nổi bật` | `🎙️ Giọng đã Clone`
  - Ô tìm kiếm nhanh theo tên giọng.
- **Hành động trên mỗi Card giọng:**
  - Nút **Nghe thử** (chỉ phát 1 giọng tại 1 thời điểm — bấm giọng mới tự dừng giọng đang phát).
  - Nút **"Chọn giọng này"**: đặt làm giọng đang hoạt động (tự động cập nhật vào câu lệnh preset khi bấm đưa vào chat, đồng thời tùy chọn lưu vào `voice_choice.txt`).
- **Tính năng Upload & Clone giọng mới:**
  - Form gọn (hoặc Modal):
    1. Chọn/kéo thả file âm thanh mẫu (`.wav` hoặc `.mp3`, khuyến nghị 3–8 giây, rõ tiếng).
    2. Nhập tên giọng (ví dụ: `Giọng Anh Hùng`), chọn Giới tính & Vùng miền.
    3. (Tùy chọn) Nhập câu mẫu nghe thử (mặc định có sẵn 1 câu tiếng Việt chuẩn).
  - **Luồng xử lý Backend (`voice_clone.py`):**
    1. Lưu file gốc vào `vidskill/custom_voices/<slug>/ref.wav` (tự chuẩn hóa format bằng FFmpeg nếu là `.mp3`).
    2. Gọi **VieNeu-TTS v3 Turbo** (`instant voice cloning`, có sẵn auto-denoise) để tổng hợp 1 file `preview.wav` cho người dùng nghe thử ngay.
    3. Ghi metadata vào `vidskill/custom_voices/voices.json`.
    4. **Mở rộng `skills-v2/_shared/scripts/build_voiceover.py`:** Nếu tên giọng nằm trong `custom_voices/voices.json`, truyền `ref_audio` tương ứng vào `tts.infer(...)` để toàn bộ pipeline làm video dùng được giọng clone mượt mà như giọng mặc định.

---

## 4. CƠ CHẾ KẾT NỐI GOOGLE ANTIGRAVITY (BRIDGE ARCHITECTURE)

### Luồng hoạt động tổng thể
```text
[Tauri Frontend UI]
       │ (Tauri invoke / WebSocket local)
       ▼
[Rust Core (src-tauri)] ──(notify crate)──► Theo dõi <ROOT>/output/**/*.mp4
       │ (Spawn & quản lý lifecycle)
       ▼
[Python Bridge (bridge/server.py)]
       ├──► Google Antigravity Engine (SDK / App)
       │      • Workspace: <ROOT>/vidskill (tự đọc AGENTS.md + skills-v2)
       │      • Thực thi tool, chạy script, render video ra <ROOT>/output/
       └──► VieNeu-TTS (.venv)
              • Clone giọng & sinh file preview.wav
```

### Chi tiết kết nối Antigravity
- **Cơ chế chính (Khuyên dùng — ổn định nhất cho chat nhiều lượt):**
  - `bridge/antigravity_client.py` sử dụng **Antigravity Python SDK** (`pip install google-antigravity`, class `Agent` + `LocalAgentConfig` với `CapabilitiesConfig()` bật quyền chạy lệnh & sửa file trong workspace `<ROOT>/vidskill`).
  - Mỗi phiên làm video giữ 1 instance `Agent` để user chat đi chat lại (tạo video → xem → chat sửa → render lại) ngay trên cùng 1 hội thoại, stream `token`, `thoughts`, và `tool_calls` realtime về khung Chat.
- **Tích hợp bật Google Antigravity App đã cài trên máy:**
  - Rust có lệnh `launch_antigravity_app` (tìm đường dẫn cài đặt Google Antigravity trên Windows và mở ứng dụng khi user bật chế độ đồng bộ hoặc bấm nút *"Mở Google Antigravity App"* trên header).
  - Nếu hệ thống có cấu hình biến `ANTIGRAVITY_LS_ADDRESS` & `ANTIGRAVITY_CSRF_TOKEN`, có thể hỗ trợ tùy chọn đẩy prompt qua `ConversationService/CreateConversation` để phiên làm việc hiện trực tiếp trên ứng dụng desktop Antigravity.
- **Auto-detect kết quả Video:**
  - Rust dùng crate `notify` theo dõi `<ROOT>/output/`.
  - Khi phát hiện file `.mp4` được tạo mới hoặc cập nhật (debounce ~1.5 giây sau khi ghi xong để tránh đọc file đang render dở), Rust emit event `video-ready` kèm đường dẫn file lên Frontend → Video Player tự động load và hiển thị.

---

## 5. CHẾ ĐỘ XÁC THỰC MÃ KÍCH HOẠT & CHỐNG CRACK (RUST — PHASE 5)

> **Lưu ý quan trọng:** Toàn bộ phần này đặt sau feature flag `require_license` (mặc định **TẮT** trong quá trình phát triển & test Phase 1–4; chỉ **BẬT** và hoàn thiện ở **Phase 5** sau khi anh xác nhận app đã chạy hoàn hảo).

### 5.1. Cơ chế sinh Mã máy duy nhất (Hardware ID — `src-tauri/src/license/hwid.rs`)
- Rust truy vấn trực tiếp phần cứng Windows (WMI / WinAPI, không gọi lệnh shell dễ bị giả mạo):
  1. `MachineGuid` (Windows Registry)
  2. Motherboard Serial / BIOS UUID
  3. CPU ProcessorId
  4. Disk Drive Serial (ổ hệ điều hành)
- Nối các giá trị + chuỗi salt bí mật biên dịch trong binary → băm **SHA-256** → định dạng gọn dễ đọc & gửi cho Admin:
  - Ví dụ: `VSK-8F3A-92C1-4D7E-B109`

### 5.2. Cơ chế Mã kích hoạt không thể tạo Keygen (Ed25519 Asymmetric Signature)
- **Không dùng thuật toán đối xứng hay chuỗi cứng** (vì dịch ngược sẽ viết được keygen).
- Dùng chữ ký số bất đối xứng **Ed25519** (`ed25519-dalek` trong Rust):
  - **Admin giữ `PRIVATE_KEY`** (trong tool nội bộ `tools/keygen/`, tuyệt đối không phân phối).
  - **App Client chỉ nhúng `PUBLIC_KEY`** (32 bytes, an toàn dù bị soi binary).
- **Cấu trúc Payload của License:**
  ```json
  {
    "hwid": "VSK-8F3A-92C1-4D7E-B109",
    "plan": "PRO",
    "expires_at": 1893456000
  }
  ```
  *(Nếu bán vĩnh viễn thì `expires_at: null`)*
- **Activation Key gửi cho khách:** `Base32/Base64Url(payload_bytes + "." + ed25519_signature_64bytes)`.
- **Quy trình kích hoạt trên máy khách:**
  1. Mở app → nếu chưa có license hợp lệ → hiện **Màn hình Xác thực (License Gate)** che toàn bộ app (và ở tầng Rust, mọi Tauri command quan trọng như `send_chat`, `clone_voice`, `render` đều từ chối chạy nếu trạng thái `is_licensed == false`, tránh bị bypass bằng DevTools!).
  2. Màn hình hiển thị:
     - **Mã máy duy nhất** của khách (`VSK-xxxx-xxxx-xxxx-xxxx`) + nút **"📋 Copy mã máy để gửi Admin"**.
     - Ô nhập **Mã kích hoạt (Activation Key)** + nút **"Kích hoạt"**.
  3. Khi khách dán key → Rust giải mã payload → kiểm tra chữ ký bằng `PUBLIC_KEY` → kiểm tra `payload.hwid == current_machine_hwid` → kiểm tra hạn sử dụng (nếu có).
  4. Hợp lệ → lưu license vào `%APPDATA%\VidskillStudio\license.dat` → mở khóa app.

### 5.3. Gia cố chống crack khi Build Release (`Cargo.toml` & Tauri)
- Tắt hoàn toàn DevTools trong bản Release (`devtools: false`).
- `Cargo.toml` release profile:
  ```toml
  [profile.release]
  opt-level = "z"
  lto = true
  codegen-units = 1
  panic = "abort"
  strip = true
  ```
- Kiểm tra bản quyền **tại tầng Rust backend** cho mỗi lệnh cốt lõi (không chỉ ẩn/hiện modal bằng JS).
- Dùng `tools/keygen` (Rust CLI) cho Admin:
  ```bash
  keygen.exe --hwid VSK-8F3A-92C1-4D7E-B109 --plan PRO --days 365
  ```

---

## 6. LỘ TRÌNH TRIỂN KHAI CHO DEEPSEEK (5 PHASE — LÀM TUẦN TỰ)

> **Chỉ dẫn cho DeepSeek:** Thực hiện lần lượt từng Phase. Kết thúc mỗi Phase phải kiểm tra chạy được (compile xanh + test được tính năng của Phase đó) trước khi sang Phase tiếp theo. **KHÔNG làm Phase 5 trước khi người dùng xác nhận Phase 1–4 đã test đạt.**

### Phase 1: Khởi tạo khung Tauri v2 (Rust) + Giao diện 3 tầng (Chưa cần AI)
- Khởi tạo dự án Tauri v2 + React/Vite/TypeScript trong `vidskill/studio-app/`.
- Xây dựng **Tầng 1 (PresetCarousel)** đọc dữ liệu preset tách từ `showreel_presets.html`, có nút Prev/Next, chọn bảng màu, và nút *"Đưa vào chat"*.
- Xây dựng **Tầng 2 (Split Workspace)**:
  - `VideoPlayerPanel`: Play/Pause, Stop, `-5s`, `+5s`, seekbar, quét và phát thử ngay các file `.mp4` đang có sẵn trong `<ROOT>/output/`.
  - `ChatPanel`: UI khung chat + nút nhận lệnh từ Preset Carousel.
  - Nút **Đảo 2 Panel (`⇄`)** hoạt động mượt, lưu trạng thái.
- Xây dựng **Tầng 3 (VoiceStudio)**: đọc 25 giọng từ `nghe_thu_giong.html`, phát audio từ `vidskill/voice_samples/`, đủ bộ lọc (Nam/Nữ, Bắc/Trung/Nam, Nổi bật) và nút Chọn giọng.
- **Tiêu chí nghiệm thu Phase 1:** Mở app Windows `.exe` (chế độ dev) xem được video có sẵn trong `output/`, tua ±5s/Stop mượt, đảo được 2 panel, lọc và nghe thử được 25 giọng, bấm chọn preset đẩy được câu lệnh vào ô chat.

### Phase 2: Tích hợp Python Bridge & Voice Cloning (VieNeu-TTS)
- Viết `bridge/server.py` (FastAPI/uvicorn trên `127.0.0.1`, port động hoặc cấu hình) chạy bằng `<ROOT>/VieNeu-TTS/.venv/Scripts/python.exe`, được Rust tự khởi động khi mở app và tự tắt khi đóng app.
- Viết `bridge/voice_clone.py`: nhận file upload `.wav/.mp3` + metadata → gọi VieNeu-TTS v3 Turbo tạo `preview.wav` → lưu vào `vidskill/custom_voices/`.
- Cập nhật `VoiceStudio` UI để upload giọng mới, hiện ngay giọng vừa clone vào danh sách và lọc được theo mục `Giọng đã Clone`.
- Cập nhật `skills-v2/_shared/scripts/build_voiceover.py` hỗ trợ tự nhận diện giọng từ `custom_voices/voices.json`.
- **Tiêu chí nghiệm thu Phase 2:** Upload 1 file giọng 5 giây → sinh được file nghe thử → nghe lại được ngay trên UI và gọi thử `build_voiceover.py` thành công với giọng mới.

### Phase 3: Cầu nối Google Antigravity & Tự động nạp Video kết quả
- Cài và kết nối `bridge/antigravity_client.py` với **Antigravity Python SDK** (`google-antigravity`), trỏ workspace về `<ROOT>/vidskill`.
- Stream phản hồi chat & trạng thái thực thi (WebSocket) từ Python Bridge → UI `ChatPanel`.
- Thêm nút mở **Google Antigravity App** từ Rust (`launch_antigravity_app`).
- Viết `src-tauri/src/watcher.rs` (dùng crate `notify`) theo dõi `<ROOT>/output/` → tự động đẩy video mới render xong lên `VideoPlayerPanel`.
- **Tiêu chí nghiệm thu Phase 3:** Chọn preset + giọng → bấm đưa vào chat → nhập chủ đề → gửi → thấy AI chạy và tự hiện video kết quả bên Video Player → chat tiếp yêu cầu chỉnh sửa → video cập nhật bản mới.

### Phase 4: Tinh chỉnh UX & Người dùng nghiệm thu toàn bộ tính năng
- Hoàn thiện xử lý lỗi (thiếu môi trường, mất kết nối bridge, hủy tác vụ đang chạy, cảnh báo khi render lỗi).
- Tối ưu giao diện responsive cho nhiều kích thước màn hình Windows.
- **Checkpoint:** Người dùng trực tiếp test trọn vẹn luồng tạo & sửa video. Chỉ sau khi người dùng xác nhận **ĐẠT** mới chuyển sang Phase 5.

### Phase 5 (CUỐI CÙNG): Màn hình Xác thực Bản quyền & Đóng gói Chống Crack (Rust)
- Triển khai `src-tauri/src/license/` (`hwid.rs`, `verify.rs`, `mod.rs`) dùng **Ed25519**.
- Triển khai `src/components/LicenseModal.tsx` (hiển thị Mã máy duy nhất + nút Copy gửi Admin + ô nhập Activation Key).
- Bật kiểm tra license ở tầng Rust cho tất cả command quan trọng + tắt DevTools bản release.
- Xây dựng tool CLI nội bộ `tools/keygen/` cho Admin sinh mã kích hoạt từ Mã máy.
- Build bản cài đặt Windows hoàn chỉnh (`npm run tauri build`) với cấu hình `strip + LTO + panic=abort`.
- **Tiêu chí nghiệm thu Phase 5:** Mở app trên máy chưa kích hoạt bị chặn ở màn hình License → Copy mã máy → chạy `keygen` tạo mã → dán vào kích hoạt thành công → khởi động lại app vào thẳng không cần nhập lại; đổi mã sai hoặc mã của máy khác bị từ chối.
