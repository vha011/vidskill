# BACKLOG — Vidskill Studio

> Kế hoạch gốc: `STUDIO_APP_PLAN.md` (5 Phase). File này là **bảng việc sống**:
> việc gì xong, việc gì đang làm, việc gì chờ.
> Cập nhật lần cuối: **2026-12-02 12:21 (GMT+7)**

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

### Phase 3 — Thin Server + Antigravity 🟢 3A XONG · 3B CODE XONG 2026-12-02 (chờ nghiệm thu GUI + SDK/muse2api thật)

**3A — `vidskill-server/` (repo riêng tại `D:\Downloads\git\vidskill-server`):** FastAPI + SQLite;
activate bằng activation key ký Ed25519 + HWID → JWT + session key bọc AES-256-GCM;
`/showreels` + admin CRUD (bump version); `/skill` watermark theo license + mã hoá session key +
quota ngày; `/compile` storyboard → bundle zip (engine `cards.py` khi có kit, `fallback` khi chưa);
`/runtime/manifest`; Docker + Caddy sẵn. **pytest 8 passed** + smoke uvicorn thật OK.
Việc còn của 3A: `git init` repo server (allowlist chưa có `git init`), chốt VPS + deploy
thường trực, đồng bộ bản slim herk-edit-kit (~7,5 GB bản gốc) vào `app/compiler/kit/`, viết
skill tối giản thật cho từng preset (đang là file mẫu), sinh presigned URL R2 cho manifest.
Đã deploy THỬ lên Instabox (máy `studioapp`, free sandbox): public tại
`https://8642-agrdfc6wz4g2xvikbaqh2u5htq.instabox.tech` — chỉ để test, máy tự pause sau
30 phút và tối đa chạy 2 giờ.

**3B — app kết nối server (code xong 2026-12-02, commits `413fcf9` `de05088` `1474dcc`
`eb30730` `b008fcc`):**
- `config.rs` dò thêm bố cục runtime (`%LOCALAPPDATA%\VidskillStudio\runtime`) trước bố cục
  dev; `crypto.rs` + `server_client.rs` gọi đủ activate/refresh/showreels/skill/compile/
  manifest, giải mã AES-256-GCM trong RAM (khớp byte với server), token + session key chỉ ở RAM.
- PresetCarousel lấy showreels từ server (gộp trên catalog local + cache localStorage).
- Bước `cards` gọi `/compile` trước, lỗi thì tự rơi về `cards.py` local kèm lý do trong log.
- Create/Edit qua `skills-v2/_shared/scripts/antigravity_runner.py` + `validator.py`
  (schema công khai + giới hạn độ dài field); skill chỉ đi qua stdin, Edit không nhận skill,
  ChatPanel chỉ hiện dòng diff do code tự sinh. Chưa cài `google-antigravity` SDK + API key
  nên Create đang chạy bộ sinh tất định (có ghi DEV STUB trong notes), Edit báo
  `sdk_unavailable` — cài SDK là việc tiếp theo để có AI thật.
- `watcher.rs` (crate `notify`, debounce 1,5s) → event `video-ready` → app tự mở video mới.
- muse2api: `muse_connect.rs` + modal Kết nối Muse (WebView2 đăng nhập muse.ai → import
  cookie; dự phòng extension Chrome). **Đã verify với bản thật 0.4.0** tại
  `D:\Downloads\git\muse2api` (2026-12-02): admin API bắt buộc Bearer key (đọc từ
  `data/api_key`), payload import `{"accounts": [...]}` — app đã sửa theo, commit `66c05c7`.
- Modal "Thin Server" ở header: nhập base_url + activation key + Kích hoạt.

- [x] Cầu AI phía Python (`antigravity_runner.py`) + validator theo schema công khai.
- [x] `backend/src/watcher.rs` (crate `notify`) theo dõi `<ROOT>/output/` → event `video-ready`.
- [x] Cài **Antigravity Python SDK** (`google-antigravity` 0.1.24 vào venv VieNeu, 2026-12-02) + nối lại runner theo Agent API thật (commit `66c05c7`). Còn thiếu: API key Gemini của người dùng (`setx GEMINI_API_KEY`).
- [x] Kiểm chứng chế độ KHÔNG dùng Gemini API key (2026-12-02, theo yêu cầu người dùng): chạy thử `LocalAgentConfig` không key trên máy thật — SDK chặn ngay (`ValueError: A Gemini API key is required`); bỏ qua lớp chặn của SDK thì chính `localharness.exe` cũng từ chối (`Failed to create model API: a Gemini API key is required`). Kết luận: SDK 0.1.24 KHÔNG có chế độ dùng đăng nhập Google của app Antigravity để thay key. Đường không-key duy nhất: Vertex (cần GCP project + ADC), `base_url` trỏ gateway ngoài, hoặc LiteRT model local.
- [x] **Chốt đường AI thật (2026-12-02):** Chọn thử nghiệm dùng **API key Gemini từ Google AI Studio của khách (BYOK)** (`GEMINI_API_KEY` — đường đã nối sẵn).
- [ ] **Test thực tế quota tạo video bằng API key của khách:** chạy tạo/sửa video thật qua app để đo chính xác ra được bao nhiêu video (theo giờ / theo ngày) trước khi chạm giới hạn RPM/RPD của key AI Studio.
  - Chuẩn bị (2026-12-02): đã kiểm tra máy — CHƯA có key nào (cả process env lẫn registry user env đều trống). Đã viết sẵn `D:\Downloads\git\quota_probe.py`: nạp key từ registry vào RAM (không in/ghi key), đo số chat liên tiếp tới khi chạm 429 để suy ra video/giờ + video/ngày. Chờ người dùng tự `setx GEMINI_API_KEY "<key>"` (key không qua chat) là chạy đo ngay. Rủi ro cần chốt ở lần chạy đầu có key: model mặc định của SDK là tên nội bộ `gemini-4-hydrogen` — key AI Studio công khai có thể không gọi được; probe tự thử lại bằng `gemini-2.5-flash` nếu lỗi model.
  - Mở rộng (lệnh của chủ dự án 2026-12-02): bài test video chạy liên tiếp tới khi HẾT quota của key hiện tại (không dừng ở 5 video; trần an toàn 30 video); hết key này chủ dự án cấp key khác để test thống kê tiếp. Số liệu chốt: tổng lượt Create/Edit + số video hoàn chỉnh tại thời điểm chạm 429.
  - Điều chỉnh phạm vi (lệnh của chủ dự án 2026-12-02): thay vòng lặp 1 preset bằng MA TRẬN — 1 chủ đề kinh tế (giá vàng biến động và ảnh hưởng túi tiền người dân) chạy qua TẤT CẢ preset tạo từ chủ đề (17 preset, trừ explained-data-finance đã có 5 video ở lượt đầu; 6 preset dạng edit từ video gốc như talking-head-edit/long-form-edit/short-form-edit/cinematic-movie/promo-city-montage/bds-review-sales không thuộc luồng tạo từ chủ đề nên không đưa vào). Lượt ma trận tự chạy nối tiếp sau lượt 5 video đầu, vẫn dừng ngay khi chạm 429.
  - KẾT QUẢ KEY 1 (2026-12-02 ~10:54): chạm 429 ngay ở lượt Create đầu tiên của lượt chạy lại (video quota1202-01); kiểm tra lại bằng 1 lượt gọi chẩn đoán lúc ~11:24 vẫn 429 → quota NGÀY đã cạn, không phải giới hạn theo phút. Chỉ ~2 lượt gọi AI thành công được ghi nhận trước đó (2 chat probe) — quota của key này cho model gemini-4-hydrogen rất nhỏ. Đang chờ key 2 của chủ dự án để chạy tiếp.
  - Lỗi driver ma trận (2026-12-02): driver tìm project ở `vidskill\video-projects` trong khi `new-project.ps1` tạo project ở `herk-edit-kit\video-projects` → cả 17 preset bị ghi scaffold_failed, 0 lượt API; đã sửa driver (PROJECTS = herk-edit-kit\video-projects, npx chạy từ thư mục kit). Ngoài ra 8 preset có SKILL.md nhưng KHÔNG có template nên new-project.ps1 từ chối ('Không có template cho <preset>'): aigeek-blueprint, aigeek-documentary, animated-story-ai, motion-graphics, pro-editorial-9x16, pro-geobrief-16x9, pro-geostory-9x16, explained-oversimplified-chibi — ma trận rút còn 10 preset có template (9 explained-* + data-finance), 1 chủ đề, chạy lại khi có key 2.
  - KEY 2 (2026-12-02 ~12:15): chủ dự án đã set key 2; kiểm chứng bằng lượt gọi trực tiếp google-genai tới model `gemini-4-hydrogen` → OK sau 11 giây (key hợp lệ, còn quota). Lượt probe qua agent harness trước đó treo >17 phút không ra kết quả (đã dừng) — đường agent chậm/không ổn định theo thời điểm, mỗi Create của ma trận vẫn cho tối đa 900s. Ma trận 10 preset đã khởi chạy lại với key 2. (Phát hiện phụ: model `gemini-2.5-flash` đã bị Google đóng với người dùng mới — trả 404, gợi ý gemini-3.5-flash-lite; chỉ ảnh hưởng script probe cũ, app dùng gemini-4-hydrogen.)
  - Template đã bổ sung (2026-12-02, chủ dự án tự thêm): cả 24 preset nay đều có template/ (ít nhất 1 trong index.html / storyboard.json / INPUT.md); kiểm chứng scaffold đủ 8 preset từng thiếu → rc=0. Ma trận mở rộng đủ 24 preset (gồm cả 6 preset dạng edit) và đã chạy lại lúc ~14:22 sau khi quota key 2 hồi (gọi trực tiếp OK). Lưu ý trần Free Tier 20 lượt generate/ngày: mỗi Create qua agent tốn nhiều lượt nội bộ nên ma trận có thể lại dừng sớm ở 429 — đó chính là số liệu cần đo. (Lượt đó vẫn dừng ngay preset đầu vì 429: cửa sổ quota hồi chỉ đủ 1 lượt gọi trực tiếp, Create qua agent đốt hết ngay.)
  - KEY 3 + đổi model (2026-12-02 ~14:25, lệnh của chủ dự án): chủ dự án set key 3 và cho dùng dòng flash. Kiểm chứng trực tiếp trên key 3: `gemini-3.8-flash` TREO cả đường gọi trực tiếp (timeout 180s) lẫn đường agent (Create >9 phút không ra kết quả, đã dừng); `gemini-3.5-flash` OK 47s, `gemini-3.5-flash-lite` OK 1s, `gemini-3-flash` 404. Chốt chạy ma trận bằng `gemini-3.5-flash`: runner đã hỗ trợ chọn model qua env `VIDSKILL_MODEL` (LocalAgentConfig.model), driver ma trận set sẵn model này.
  - ROUTER CỤC BỘ OnlyDEVS (2026-12-02 ~17:00, lệnh của chủ dự án): chủ dự án dựng OnlyDEVS Antigravity Manager (github.com/Khoahihi1/OnlyDEVS-Antigravity) — router API kiểu OpenAI tại http://127.0.0.1:57120/v1, chạy bằng pool tài khoản Antigravity nên KHÔNG cần Gemini API key AI Studio nữa (key chỉ còn là đường dự phòng khi để trống cấu hình router). App đã hỗ trợ đủ vòng: server.json thêm ai_base_url/ai_api_key/ai_model; runner có đường _router_generate (POST /chat/completions, không qua proxy); lib.rs truyền env cho runner qua ServerState.ai_env(); modal Thin Server thêm mục AI router + nút Kiểm tra router (GET /models). Kiểm chứng: cargo test --lib 6/6, npm run build OK, runner smoke với key sai trả đúng lỗi 401 của router. Đã điền sẵn ai_base_url vào server.json của app (AppData/Roaming/app.vidskill.studio); ai_model chốt theo lệnh của chủ dự án là `gemini-4-hydrogen` (ưu tiên Hydrogen trước — tài khoản ProLite của anh có Hydrogen; mặc định dự phòng trong runner cũng là model này) — chủ dự án chỉ cần dán API key agt_… trong giao diện. Pool OnlyDEVS lúc đầu 0 acc; chủ dự án đã thêm 1 acc ProLite (Gemini 3.8: 100% quota 5h + tuần).
  - KẾT QUẢ LƯỢT 5 VIDEO (2026-12-02 ~12:21, task task_1796181932854_ab23w): log ghi `TEST DONE videos=5 quota_hit=False`, nhưng cả 5 video đều `scaffold_failed` — driver lúc chạy gọi `new-project.bat`, lỗi `new-project.ps1` không tồn tại ở `D:\Downloads\git\vidskill\new-project.ps1`; 0 lượt gọi API, 0 video hoàn chỉnh, `results.json` không được ghi (driver chỉ ghi file ở nhánh create; nhánh scaffold-fail `continue` trước khi ghi). Lượt này KHÔNG đo được quota. (Bản driver trên đĩa nay đã khác: gọi thẳng `.ps1` thay vì `.bat`; `.bat` hiện tại dùng `%~dp0` đúng — lỗi thuộc về bản driver/bat lúc chạy test.)
  - KẾT QUẢ MA TRẬN KEY 2 (2026-12-02 ~12:13, `Videos-da-lam\test-quota-api\matrix-results.json`): preset đầu tiên (`mx-explained-data-finance`) `create_failed` ngay với 429 `RESOURCE_EXHAUSTED` — `Generate content requests per day limit exceeded on Free Tier`, model `gemini-4-hydrogen`, giới hạn 20 lượt/ngày, `quota_hit=true`, ma trận dừng. Key 2 trước đó chỉ gọi trực tiếp thành công 1 lượt (~11 giây) rồi cạn; lỗi ghi rõ hạn mức tính theo project (`GenerateRequestsPerDayPerProjectPerModel`) — chưa rõ key 2 có chung project với key 1 không, nhưng thực tế cả 2 key đều cạn trong ngày 02/12. Google gợi ý thử lại sau ~2h39m (khoảng 14:53). Hệ quả: với Free Tier 20 lượt/ngày và mỗi video tốn 2 lượt gọi AI (Create + Edit), trần lý thuyết ≈ 10 video/ngày trên key mới chưa dùng — CHƯA kiểm chứng bằng video thật; muốn đo thật cần key mới (hoặc chờ reset quota ngày) rồi chạy lại sau khi sửa driver.
  - KẾT QUẢ MA TRẬN KEY 3 (2026-12-02 14:33–15:30, task task_1796196820842_5ec8r, `Videos-da-lam\test-quota-api\matrix-results.json`): log ghi `MATRIX DONE presets=5 quota_hit=True` — ma trận 24 preset dừng ở preset thứ 5 vì 429, 0 video hoàn chỉnh. 4 preset đầu `pipeline_failed:cards` (Create OK, voiceover + mix OK, nhưng `cards.py` không có style cho preset — chỉ có vox-explainer, kallaway): explained-data-finance (~20,5 phút, Edit timeout 900s), explained-cartoon-story (~21,5 phút, Edit validation: script.voice/sentences và storyboard.style/beats rỗng), explained-cartoon-story-hyd (~4,2 phút, cùng lỗi validation), explained-fdi-timeline (~10,9 phút, cùng lỗi validation). Preset thứ 5 (`mx-explained-geo-map`, bắt đầu 15:30) `edit_quota`: 429 `RESOURCE_EXHAUSTED` — `Generate content requests per day limit exceeded on Free Tier`, giới hạn 20 lượt/ngày, Google gợi ý thử lại sau ~23h11m. Lưu ý: lỗi 429 ghi model `gemini-3.6-flash` trong khi ma trận cấu hình chạy `gemini-3.5-flash` (env VIDSKILL_MODEL) — chưa rõ model nào thực sự bị tính quota. Hệ quả: với 0 video hoàn chỉnh, số video/giờ và video/ngày VẪN CHƯA đo được bằng video thật; trần lý thuyết ≈ 10 video/ngày/key mới vẫn chỉ là ước tính. Muốn đo thật cần key mới (hoặc chờ reset quota ngày) + bổ sung style cards cho các preset explained-* trước khi chạy lại.
- [x] **Chốt domain server (2026-12-02):** `motion.aimain.io.vn` (domain chủ dự án đã mua). App đã fix `DEFAULT_BASE_URL` = `https://motion.aimain.io.vn` (server.json nào còn giữ mặc định local cũ sẽ tự nâng cấp khi app mở; biến env `VIDSKILL_SERVER_URL` vẫn override được khi dev). Caddyfile của vidskill-server đã đổi sang domain này. Còn lại: chốt VPS + trỏ DNS `motion` về VPS + deploy docker compose. Quy tắc chủ dự án chốt 2026-12-02: VPS nào giữ domain `motion.aimain.io.vn` thì VPS đó là bản chạy chính; hiện tại tạm dùng Instabox (URL riêng của sandbox). cargo test --lib PASSED sau đổi domain motion.aimain.io.vn (chạy lại 2026-12-03) — 10 passed, 0 failed. Lưu ý: crate nay ở `studio-app/backend/` (đã dời khỏi `src-tauri/`).
- **SỰ CỐ (2026-12-02) — AI thật chưa chạy được vì SDK bắt buộc Gemini API key.** Triệu chứng: không có key thì Create rơi về bộ sinh tất định (DEV STUB), Edit báo `sdk_unavailable`. Nguyên nhân gốc: `google-antigravity` 0.1.24 lẫn `localharness.exe` đều bắt buộc Gemini API key trên endpoint mặc định (bằng chứng 2 lớp ở mục kiểm chứng trên); chế độ dùng đăng nhập Google của app Antigravity không tồn tại trong SDK này. Ảnh hưởng: chặn nghiệm thu AI thật của Phase 3B. Trạng thái: **đã chốt thử đường API key AI Studio của khách (BYOK)** — chờ cấu hình key và test thực tế số lượng video tạo được.
- **Sự cố phụ (2026-12-02 ~08:01–08:05) — AkiMCP chập chờn:** nhiều call liên tiếp trả `MCP request did not complete` (find_path, write_file, task_start, get_file_info), tự hồi phục sau ~5 phút; không mất dữ liệu (write không thành thì file không tồn tại — đã kiểm chứng bằng get_file_info). Chưa rõ nguyên nhân; nếu tái diễn cần xem log server AkiMCP trên máy.
- [ ] **Nghiệm thu 3B:** cấu hình key ở modal Thin Server → chọn preset → gửi chủ đề → cards
  compile trên server → video tự hiện; chat sửa → video cập nhật bản mới.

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
| Snapshot backup sinh tự động trong `~/.workbuddy-ai/workspace/sessions/` | 🟡 TB | Không loại trừ `backend/target` → mỗi lần sửa file lại backup cả GB |
| `studio-app/` chưa commit | 🟢 Đã xử lý | đã tracked trong git; Phase 2 đã commit ở `2da6636` |
| `catalog.ts` chép tay từ HTML | 🟢 Thấp | Sửa preset/giọng phải sửa 2 nơi |


## 2026-12-02 (toi) - Router OnlyDEVS: video that dau tien + sua goc re loi style cards

- Test router end-to-end (headless, skill local): Create 21s + Edit 14s bang
  gemini-4-hydrogen-medium, voiceover/mix/assets OK -> VIDEO HOAN CHINH DAU
  TIEN cua ca ngay: Videos-da-lam\test-quota-api\router-explained-vox-cards.mp4
  (~122 MB, render 228s, tong chuoi ~6 phut). AI chay bang pool Antigravity,
  KHONG ton quota AI Studio.
- Router KHONG co id "gemini-4-hydrogen" tran - chi co -low/-medium/-high/
  -xhigh/-sonar/-tiered-*. Da doi ai_model trong server.json cua app va mac
  dinh cua runner sang gemini-4-hydrogen-medium (da kiem chung song).
- GOC RE loi cards o ca ma tran key 3: CREATE_PROMPT ep storyboard.style =
  preset id, trong khi cards.py can style cua engine (vox-explainer/kallaway)
  von nam trong storyboard mau cua template. Da sua antigravity_runner:
  Create doc style mau tu storyboard.json scaffold san va ep lai sau khi sinh
  (ca duong AI lan stub); Edit giu nguyen style cu. Kiem chung: project
  router-vox-2 Create qua router -> style vox-explainer, cards se chay.
- Ton dong nho: 1 o anh o beat cuoi thieu file (cards canh bao, render co 1
  media_load_failed); lint bao 1 loi logo SVG (khong chan render).


## 2026-12-03 - Yeu cau cai them THEO PRESET (de dot sau lam - Voic chot)

- Phat hien (ra soat 03/12): app CHUA khai bao yeu cau rieng theo preset.
  RuntimeSetup/runtime_setup.rs chi co 7 thanh phan nen co dinh (code,
  editkit, node_modules, venv, models giong, bin); catalog.ts khong co
  truong requirements. Preset can cai them ma may khach chua co se vang loi
  giua chung o buoc dung.
- Preset can cai them (bang chung trong SKILL.md/scripts):
  + talking-head-edit, long-form-edit, short-form-edit: faster-whisper
    (scripts/transcribe_vi.py chep loi) + model Whisper tai lan dau dung
    (medium ~1,5 GB). Thieu la buoc chep loi dung han.
  + short-form-edit, talking-head-edit: opencv-python-headless<5 de bam
    mat/reframe - thieu van chay, giam chat.
  + aigeek-blueprint: numpy, opencv-python-headless, scipy, pillow (1 lan).
  + aigeek-documentary: Whisper chi la tuy chon (co fallback uoc luong).
  + Nhom explained-* khong can gi them.
- Thiet ke da chot huong (chua lam): khai bao bang yeu cau theo preset
  trong app (goi pip + model + dung luong uoc tinh); khi user dung preset
  do lan dau ma thieu -> app hien buoc cai them ngay luc do (cai vao dung
  venv runtime + tai model ve cache, co tien do) roi moi chay pipeline.
  KHONG nhoi san vao goi nen vi Whisper + model ~2 GB, da so khach khong
  dung toi.
