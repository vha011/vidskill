# Vidskill Studio

Ứng dụng desktop (Tauri v2 + React) bọc pipeline `vidskill` thành 3 tầng giao diện.

```
studio-app/
├─ src/                     # React (frontend)
│  ├─ main.tsx
│  ├─ App.tsx               # khung 3 tầng + splitter + swap
│  ├─ styles.css            # theme tối (#0f1217 / accent #cbf73e)
│  ├─ data/catalog.ts       # 11 preset + 25 giọng (nguồn: showreel_presets.html, nghe_thu_giong.html)
│  ├─ lib/api.ts            # wrapper invoke() + fallback khi chạy vite thuần
│  └─ components/
│     ├─ PresetCarousel.tsx # Tầng 1
│     ├─ VideoPlayerPanel.tsx# Tầng 2A
│     ├─ ChatPanel.tsx      # Tầng 2B
│     └─ VoiceStudio.tsx    # Tầng 3
├─ src-tauri/               # Rust (backend)
│  ├─ src/main.rs, lib.rs
│  ├─ src/config.rs         # dò <ROOT> (herk-edit-kit / VieNeu-TTS / output)
│  ├─ src/media.rs          # quét output/ + sinh URL media
│  ├─ src/protocol.rs       # URI scheme `vidskill://` phục vụ file trong <ROOT>
│  ├─ tests/media.rs        # 6 test: quét video, path traversal, Range, URI forms
│  ├─ capabilities/default.json
│  └─ icons/                # make_icon.py sinh icon
└─ tools/                   # script kiểm thử tự động
   ├─ ui_test.py            # test UI qua Chrome DevTools Protocol
   ├─ launch_capture.py     # chạy app + chụp màn hình
   ├─ interact.py           # test tương tác bằng chuột
   ├─ ws.py                 # client WebSocket tối giản (cho CDP)
   └─ shot.py, shot.ps1
```

## Chạy

```bash
cd studio-app
npm install
npm run tauri dev      # mở app ở chế độ dev
npm run tauri build    # build .exe trong src-tauri/target/release/bundle/nsis/
```

> **Quan trọng:** phải dùng `npm run tauri build` (hoặc `npx tauri build`).
> `cargo build --release` một mình sẽ nhúng `devUrl` vào binary → app cố nối
> `http://localhost:1420` và hiện trang lỗi "can't reach this page".

Nếu mở app nhưng không thấy video: bấm **⟳ Làm mới** ở panel Video.
App tự dò `<ROOT>` theo thứ tự: biến môi trường `VIDSKILL_ROOT` → cây thư mục hiện tại → vị trí `.exe`.

## Phát media: vì sao dùng `http://vidskill.localhost/`

Tauri không dùng được `assetProtocol` có sẵn vì scope của nó khai báo tĩnh trong
`tauri.conf.json`, còn `<ROOT>` được dò động lúc chạy. Vì vậy app đăng ký URI
scheme riêng `vidskill://` (`src-tauri/src/protocol.rs`).

Trên Windows, WebView2 **không** tự biết scheme tùy chỉnh. wry xử lý việc này
bằng một lớp workaround:

1. wry đăng ký bộ lọc `WebResourceRequestedFilter("http://vidskill.*")`;
2. ta phát URL ở dạng `http://vidskill.localhost/<path>` → WebView2 coi đây là
   request HTTP bình thường và bộ lọc bắt được;
3. wry hoàn nguyên URI thành `vidskill://localhost/<path>` rồi gọi handler.

Nếu đưa thẳng `vidskill://...` vào `<video src>` / `<img src>`, WebView2 sẽ coi
đó là một *navigation* tới scheme lạ → "can't reach this page".

Handler nhận URI đã hoàn nguyên nên phải bỏ tiền tố `localhost`
(`protocol::strip_media_prefix`), rồi:

- chặn path traversal (`..`, ký tự Windows không hợp lệ, mở rộng file thực thi);
- `canonicalize()` rồi kiểm tra file nằm trong `<ROOT>`;
- trả `Content-Type` đúng theo đuôi file, hỗ trợ `Range` (206 Partial Content)
  để `<video>` tua chính xác.

## Phím tắt

| Phím | Hành động |
|---|---|
| `Space` | Play / Pause |
| `←` `→` | Lùi / tiến 5 giây |
| `S` | Dừng & về 00:00 |
| `F` | Toàn màn hình |
| `M` | Tắt / bật tiếng |
| `Enter` | Gửi tin trong ô chat (`Shift+Enter` để xuống dòng) |
| `←` `→` (khi focus thanh preset) | Lướt preset |

## Cấu hình phụ thuộc

Rust: `rustup` + MSVC Build Tools (`Microsoft.VisualStudio.Workload.VCTools`) + Windows SDK.
Node: 18+.

## Kiểm thử

```bash
# Test Rust (6 test)
cd src-tauri && cargo test

# Test UI end-to-end qua DevTools Protocol (10 mục)
python tools/ui_test.py
```

`tools/ui_test.py` mở app thật, bật remote debugging của WebView2 rồi điều khiển
UI bằng JavaScript của chính trang — kiểm tra: render 3 tầng, preset đẩy câu
lệnh `A, <preset>, <giọng>, 60 giây, [theme], ` vào ô chat, đảo 2 panel, chọn
giọng, tua ±5s, phát/dừng, lọc giọng, ảnh QA tải được, URL media hợp lệ.

## Trạng thái Phase

- [x] **Phase 1** — UI 3 tầng: preset carousel, video player, chat, voice studio
      *(đã kiểm thử end-to-end: 10/10 mục PASS)*
- [ ] **Phase 2** — Python bridge (`build_voiceover.py` → `mix_audio.py` → `fetch_assets.py` → `cards.py`) + voice clone
- [ ] **Phase 3** — `google-antigravity` SDK + watcher `notify` báo `video-ready`
- [ ] **Phase 4** — UX polish
- [ ] **Phase 5** — license Ed25519 (mặc định tắt)
