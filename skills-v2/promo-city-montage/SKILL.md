---
name: promo-city-montage
description: Video quảng bá thành phố / điểm đến / thương hiệu kiểu "MORE …" (ngang 16:9). Montage cảnh thật cắt nhanh, chữ động lớn "MORE STORIES / TASTES / ENERGY / CULTURE", nhãn địa danh song ngữ 2 góc dưới, phụ đề giữa, logo góc trái, màn kết logo nhiều màu. AI chỉ viết 1 file storyboard.json rồi chạy đúng 1 lệnh run_promo.py.
---

# promo-city-montage v2 (16:9 · 1920×1080 · 30 fps)

Mẫu gốc: `video-reference/vibrant-hcmc.mp4` (60 s, "Vibrant Ho Chi Minh City – More Vibrant Than Ever").
Ảnh mẫu: `reference/01…07-*.jpg` (từng kiểu chữ) và `reference/contact-*.jpg` (2 khung/giây).
File mẫu đầy đủ, tái hiện đúng video gốc: `template/storyboard.json`. **Luôn bắt đầu bằng cách sửa file mẫu này, không viết từ đầu.**

> **3 LUẬT BẮT BUỘC**
> 1. Chỉ sửa `storyboard.json`. Không sửa `index.html` bằng tay (mỗi lần chạy sẽ bị ghi đè).
> 2. Giữ đúng **khung kể chuyện 5 phần** ở mục 2. Đổi nội dung, không đổi cấu trúc.
> 3. Chạy **đúng 1 lệnh** `run_promo.py <slug>`. Lệnh báo `[LỖI]` thì đọc dòng lỗi, sửa `storyboard.json`, chạy lại.
> 4. **Ưu tiên video động (≥ 80% shot là `.mp4`)** — hạn chế tối đa rơi về ảnh tĩnh Wikimedia.

---

## 0. Đầu vào cần chuẩn bị (3 chế độ linh hoạt)

### A. Đầu vào về nội dung (chỉ cần brief ngắn — AI tự tra cứu internet bổ sung)
- **Điểm đến / thương hiệu** + thời lượng mục tiêu (chuẩn 60 s).
- **4 chương "MORE …"** (mặc định: `STORIES`, `TASTES`, `ENERGY`, `CULTURE`; hoặc đổi thành `NATURE`, `NIGHTS`, `INNOVATION`, `SMILES`…).
- **Địa danh / món ăn / hoạt động tiêu biểu**: nếu người dùng chưa liệt kê đủ, AI **tự tìm hiểu trên internet** để xác minh tên thật song ngữ Việt–Anh, năm xây dựng, đặc sản địa phương.
- **Nhận diện thương hiệu**: `brand.name`, `brand.script`, `brand.logo` (file PNG trong suốt nếu có), `end_word`, `end_left`/`end_right`, `url`, `hashtag`.
- **Âm thanh & phụ đề**: giọng VieNeu (hoặc `"narration": false`), nhạc nền (`--music` 1 bài EDM/Tropical House/Pop trọn 60 s sẽ mượt hơn ghép nhiều bài), và `"subtitles": false` (sạch như video mẫu; đặt `true` nếu muốn hiện phụ đề đọc ở đáy).

### B. Đầu vào về video (3 chế độ — kết hợp được với nhau)
| Chế độ | Người dùng cần cung cấp gì? | Lệnh chạy |
|---|---|---|
| **1. Có sẵn thư mục clip quay thật** *(đẹp nhất, giống mẫu ≥ 90%)* | **15–25 clip ngang 16:9** (mỗi clip 5–15 s, đa dạng flycam / món ăn / người đi bộ / cảnh đêm). Đặt tên có từ khóa không dấu hoặc tiếng Anh (`flycam_song_han.mp4`, `banh_xeo.mp4`, `cau_rong_dem.mp4`) hoặc chia thư mục con `stories/`, `tastes/`, `energy/`, `culture/`. | `run_promo.py <slug> --footage-dir <thư-mục> --auto-slice --no-muse` |
| **2. AI tự tìm video trên Internet** *(không cần quay)* | Không cần file clip. AI viết `video_query` tiếng Anh ngắn (2–4 từ) cho từng shot. Engine tự tải video ngang 16:9 miễn phí theo thứ tự **Pexels Video → Pixabay Video → Wikimedia Commons Video** (thêm `PEXELS_API_KEY` / `PIXABAY_API_KEY` miễn phí vào `.env` ở gốc repo để có kho 4K cực đẹp; không có key vẫn tự tìm Wikimedia Video + ảnh Wikimedia). | `run_promo.py <slug> --no-muse` |
| **3. Kết hợp clip thật + Muse AI + Internet** | Đưa 5–15 clip đặc trưng địa phương vào `footage/` hoặc `--footage-dir`; cảnh còn thiếu để Muse tạo clip AI (`prompt`) hoặc tự tải stock video (`video_query`). | `run_promo.py <slug> --footage-dir <thư-mục>` |

**Thứ tự gom hình 5 tầng cho từng shot:**
1. `"file"` chỉ định riêng trong `storyboard.json`
2. Thư mục `footage/` (đánh số `01_*.mp4`) hoặc `--footage-dir` (tự khớp từ khóa theo `tags`/`place_vi`/`place_en`/`video_query`; bật `--auto-slice` tự cắt nhiều đoạn không trùng thời điểm từ các clip dài)
3. Clip AI Muse (tạo vào `footage/NN_*.mp4` nếu không dùng `--no-muse`)
4. **Stock Video Internet** (`video_query` → Pexels → Pixabay → Wikimedia Commons Video; tắt bằng `--no-stock`)
5. Ảnh độ phân giải cao Wikimedia Commons (`photo`; tắt bằng `--no-photo`)

---

## 1. Video mẫu trông như thế nào (để đối chiếu)

| Thành phần | Mô tả | Engine làm sẵn |
|---|---|---|
| Hình | Cảnh video động quay đẹp (flycam, cận món ăn, người đi dạo), **cắt nhanh 0,6–1,8 s/cảnh**, **45–65 cảnh/60 s** | Gom hình 5 tầng + chuyển động máy nhẹ + chỉnh màu ấm |
| Chữ lớn | Be Vietnam Pro ExtraBold, IN HOA, trắng + vàng chanh `#F5FF0F`: quét chữ `O` vàng, 3 lớp viền nghiêng, vòng đồng tâm tỏa sáng, nháy song ngữ `CULTURE`/`VĂN HÓA` | 5 kiểu `title_style` + `title_alt` |
| Phụ đề | Video mẫu **không bật phụ đề** (`"subtitles": false`) để nhường chỗ nhãn địa danh; nếu bật (`true`), tự nhích lên trên nhãn địa danh, không đè nhau | `"subtitles": false/true` |
| Nhãn địa danh | Góc dưới trái (`left: 92px`): `# Tên tiếng Việt` + ghi chú nghiêng. Góc dưới phải (`right: 92px`): bản tiếng Anh | `place_vi/note_vi/place_en/note_en` |
| Logo | Góc trên trái, trắng, tự hiện sau tiêu đề mở đầu và đổi sang bản tối trên màn kết trắng | `brand.script` + `brand.name` (hoặc file `brand.logo`) |
| Màn kết | Cảnh cuối **thu nhỏ thành ống kính tròn (`clip-path`) lọt đúng tâm chữ `O` cầu vồng** của logo `MORE` trên nền trắng, slogan viết tay, URL + hashtag | Beat cuối `"end": true` |
| Âm thanh | Giọng đọc ngắn nhịp quảng cáo (`pause: tight/short/long`) + nhạc sôi động + SFX `whoosh` + `hit` vào từng chương | VieNeu-TTS + `mix_audio.py` + `sfx_whoosh/sfx_hit` |

---

## 2. Khung kể chuyện 5 phần (copy nguyên)

| Phần | Beat | Ví dụ (TP.HCM) | `title_style` |
|---|---|---|---|
| A. Mở | 1 | "Bạn đã biết Thành phố Hồ Chí Minh." | `stack` ("HO CHI MINH\|CITY") |
| B. Bẻ lái | 1 | "Nhưng nơi đây luôn có nhiều hơn thế." (người quay lưng nhìn biểu tượng) | không |
| C. 4 chương "MORE" | mỗi chương 3 beat: 1 beat tên chương + 2 beat "Từ … / đến …" | STORIES → TASTES → ENERGY → CULTURE | lần lượt `build`, `echo`, `split`, `outline` |
| D. Kêu gọi | 2 | "Hãy đến với ___ bạn đã biết, / và khám phá ___ bạn chưa biết." | không |
| E. Kết | 1, `"end": true` | "Rực rỡ hơn bao giờ hết." | màn logo tự động |

Chương gợi ý cho địa điểm khác: `STORIES` (di sản), `TASTES` (ẩm thực), `ENERGY` (đô thị/hạ tầng), `CULTURE` (lễ hội/nghệ thuật), `NATURE` (thiên nhiên), `NIGHTS` (đời sống đêm), `ADVENTURE`, `SMILES` (con người). Chọn đúng 4.

Câu đọc (`vo`): **≤ 12 từ**, giọng quảng cáo, không số liệu, không liệt kê "thứ nhất, thứ hai". Câu "Từ …" và "đến …" tách thành 2 beat.

---

## 3. Các trường trong `storyboard.json`

### Cấp ngoài
| Trường | Bắt buộc | Giá trị |
|---|---|---|
| `narration` | – | `true` (mặc định, có giọng đọc) / `false` (chỉ nhạc; mỗi beat cần `dur`) |
| `subtitles` | – | `false` (sạch giống video mẫu) / `true` (hiện phụ đề lời đọc) |
| `voice` | – | Tên giọng VieNeu (để trống = `voice_choice.txt`) |
| `grade` | – | `warm` (mặc định, giống mẫu) · `teal` · `film` · `clean` |
| `accent` | – | Màu chữ nhấn, mặc định `#F5FF0F` |
| `style` | – | Gói phong cách đồng bộ cho bối cảnh mới: `vibrant-city` (mặc định, giống mẫu TP.HCM) · `luxury-resort` · `neon-pulse` · `eco-nature` · `street-festival` · `swiss-brand` |
| `font_pack` | – | Bộ font: `vietnam` (Be Vietnam Pro) · `condensed` (Barlow Condensed điện ảnh) · `tech-mono` (IBM Plex Mono) · `editorial` (Inter + Mono) |
| `label_style` | – | Kiểu nhãn địa danh: `corner-italic` · `glass-pill` · `minimal-line` · `hud-tag` · `stamp-badge` |
| `end_style` | – | Kiểu màn kết & chuyển cảnh cuối: `iris-rainbow` · `dark-monogram` · `dark-neon` · `iris-clean` · `wipe-bold` · `split-curtain` |
| `frame` | – | `full` (toàn khung) · `cinema` (thanh letterbox điện ảnh 2.39:1) |
| `music` | – | File nhạc riêng (mp3/wav) dùng xuyên suốt video (hoặc truyền `--music`) |
| `footage_dir` | – | Thư mục clip raw mặc định (có thể ghi đè bằng `--footage-dir`) |
| `auto_slice` | – | `true`: tự cắt nhiều đoạn không trùng từ các clip dài trong `footage_dir` |
| `brand.name` | ✔ | Tên ở logo, vd `"DA NANG CITY"` |
| `brand.script` | – | Chữ viết tay trên logo, vd `"Vibrant"` |
| `brand.logo` | – | Ảnh logo PNG trong dự án (vd `assets/logo.png`), có thì thay logo chữ |
| `brand.end_word` | – | Chữ to màn kết, mặc định `MORE` (chữ O tự thành vòng màu) |
| `brand.end_left` / `end_right` | – | Chữ viết tay dưới chữ to, vd `"Vibrant"` / `"than ever"` |
| `brand.url` / `hashtag` | – | Dòng chữ dưới cùng màn kết |

### Mỗi beat (`beats[]`)
| Trường | Giá trị |
|---|---|
| `vo` | Câu đọc (cũng là phụ đề). Bỏ trống thì phải có `dur` |
| `sub` | Phụ đề khác câu đọc (vd tiếng Anh). `"-"` = ẩn phụ đề |
| `pause` | `"tight"` (0,22 s — nối cặp "Từ… / đến…") · `"short"` (0,42 s, mặc định) · `"long"` (0,80 s — chuyển chương) · số giây |
| `title` | Chữ lớn, các phần ngăn bằng `\|`: `"MORE\|TASTES"` |
| `title_alt` | *(chỉ cho `outline`)* Chữ nháy song ngữ nhanh (vd `"MORE\|VĂN HÓA"`) trước khi tô trắng đặc |
| `title_style` | `stack` · `build` · `split` · `outline` · `echo` · `bar-reveal` · `stamp` · `cinema-sub` · `none` (xem mục 4) |
| `title_pos` | Chỉ cho `build`: `top-left` (mặc định) · `top` · `center` |
| `shots` | 1–6 shot (mục 5; chương ẩm thực/cao trào có thể 3–5 shot cắt nhanh) |
| `end` | `true` chỉ ở beat CUỐI: hiện các shot rồi chuyển màn logo |
| `dur` | Giây, chỉ dùng khi không có `vo` hoặc `narration: false` |

### Mỗi shot (`shots[]`) — cần ít nhất 1 nguồn hình
| Trường | Giá trị |
|---|---|
| `file` | Clip/ảnh của người dùng, vd `"footage/ben-thanh.mp4"` (ưu tiên số 1) |
| `video_query` | Từ khóa tiếng Anh ngắn (2–4 từ) tìm **video động 16:9** miễn phí từ Pexels / Pixabay / Wikimedia Video |
| `tags` | Từ khóa phụ (Việt/Anh) giúp khớp đúng clip trong thư mục `--footage-dir` của người dùng |
| `prompt` | Mô tả cảnh **tiếng Anh** cho Muse tạo clip AI 6 s. Engine tự nối khối style chung |
| `photo` | Từ khóa tìm ảnh tự do trên Wikimedia Commons (dự phòng, ảnh tĩnh sẽ tự chuyển động) |
| `place_vi`, `note_vi` | Nhãn góc trái: `"# Chợ Bến Thành"`, `"Ngôi chợ cổ xây dựng từ năm 1912"` |
| `place_en`, `note_en` | Nhãn góc phải bản tiếng Anh |
| `move` | `push-in` · `pull-out` · `pan-left` · `pan-right` · `rise` · `still` (bỏ trống = tự xoay vòng) |
| `tr` | Chuyển vào shot này: `cut` (mặc định) · `flash` (lóe sáng vàng ấm) · `dissolve` · `whip` (lia ngang có motion blur) · `zoom-in` (phóng đẩy có motion blur) |
| `w` | Tỉ lệ thời lượng trong beat (mặc định 1; 1.4 = dài hơn) |
| `trim` | Bỏ qua bao nhiêu giây đầu clip (mặc định 0.3) |

Ngoài `file`, có thể thả clip vào `footage/` đặt tên theo **số thứ tự shot toàn video**: `footage/07_phu-chau.mp4` (shot thứ 7). FOOTAGE.md liệt kê số của từng shot.

---

## 4. Tám kiểu chữ lớn (`title_style`) & 6 gói phong cách đa bối cảnh

| Kiểu | Trông như | Dùng cho | Ảnh |
|---|---|---|---|
| `stack` | Dòng nhỏ trên, dòng cực lớn dưới, giữa trên | Tên thành phố mở đầu: `"HO CHI MINH\|CITY"` | 01 |
| `build` | Chữ đầu (`MORE`) đấm vào màu vàng chanh rồi chuyển trắng khi chữ sau trượt ra | Chương 1: `"MORE\|STORIES"` | 03 |
| `echo` | Quét chữ `O` vàng lớn → 3 lớp chữ viền nghiêng vàng + chữ dọc mép trái → chữ trắng đặc | Chương 2: `"MORE\|TASTES"` | 04 |
| `split` | Quét chữ `O` vàng + vòng đồng tâm → 2 từ vàng tách rộng dạt ra 2 bên chừa khe giữa | Chương 3: `"MORE\|ENERGY"` (`"gap": 250`) | 05 |
| `outline` | Vòng đồng tâm vàng tỏa ra + từ 1 đặc, từ 2 viền rỗng → nháy song ngữ (`title_alt`) → tô trắng đặc | Chương 4: `"MORE\|CULTURE"`, `"title_alt": "MORE\|VĂN HÓA"` | 06 |
| `bar-reveal` | Thanh nhấn dọc bên trái + chữ phụ giãn chữ + tiêu đề lớn trượt ra | Thương hiệu, dự án BĐS, doanh nghiệp (`swiss-brand` / `luxury-resort`) | — |
| `stamp` | Khối đóng dấu nghiêng nền màu nhấn nổi bật giữa khung | Ẩm thực, lễ hội, khuyến mãi, sự kiện (`street-festival`) | — |
| `cinema-sub` | Tiêu đề điện ảnh thưa chữ + đường gạch mảnh cân giữa | Resort, thiên nhiên, biển đảo, phim thương hiệu (`luxury-resort` / `eco-nature`) | — |

**Đa dạng hóa cho bối cảnh / yêu cầu mới (không bị lặp khuôn TP.HCM):**
- Chọn nhanh 1 trong 6 gói bằng `"style"` trong `storyboard.json`, cờ `--style <tên>` khi chạy `run_promo.py`, hoặc chạy `build_promo.py plan <proj> --seed <mã-video>` để tự xoay vòng tổ hợp màu/font/nhãn/màn kết chống trùng lặp.
- Kịch bản không bắt buộc cố định 4 chương "MORE": với video ngắn 15–30 s (2–3 chương) hoặc giới thiệu doanh nghiệp/resort/sự kiện, đổi tự do tên chương, nhịp `pause`, và `end_word` (VD tên thương hiệu thay cho `MORE`).

Cỡ chữ tự co theo độ dài. Mỗi phần nên ≤ 12 ký tự.

---

## 5. Chọn cảnh (quyết định 80% độ giống)

- Mỗi beat 1–5 shot; tổng **45–65 shot cho 60 s** (nhịp cắt trung bình 0,8–1,2 s/shot; đoạn ẩm thực/cao trào 0,55–0,8 s).
- Xen kẽ: flycam rộng → cận cảnh → người (quay lưng/đi bộ) → flycam. Không đặt 2 flycam giống nhau liền nhau.
- Beat B và D luôn có **một người trẻ quay lưng / đi bộ** khám phá (nhân vật dẫn dắt).
- `tr: "flash"` cho cảnh đêm/lửa; `tr: "zoom-in"` cho cú mở chương; `tr: "whip"` 1–2 lần cả video để đổi nhịp; `dissolve` cho cảnh sông nước.
- Viết `prompt` theo mẫu: *khung máy + chủ thể + hành động + ánh sáng + chuyển động máy*. Không yêu cầu chữ, logo, mặt người nổi tiếng.
- Luôn ghi kèm `video_query` (2–4 từ tiếng Anh tìm stock video động) + `photo` (dự phòng ảnh Wikimedia).

---

## 6. Chạy

1. Tạo dự án (Windows): `skills-v2\_shared\scripts\new-project.bat promo-city-montage <slug>` → có sẵn `storyboard.json` mẫu.
2. Sửa `herk-edit-kit\video-projects\<slug>\storyboard.json` theo mục 2–5. Clip của người dùng chép vào `footage\`.
3. Kiểm tra nhanh (không tốn thời gian render):
   `python skills-v2\promo-city-montage\engine\build_promo.py check ..\herk-edit-kit\video-projects\<slug>`
4. Chạy trọn gói:
   ```powershell
   & "<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe" skills-v2\promo-city-montage\engine\run_promo.py <slug> --footage-dir D:\clip-quay --auto-slice --no-muse
   ```
   Tự làm: kiểm tra → giọng đọc + `timing.json` → clip AI Muse (nếu bật) → gom & chuẩn hóa hình 5 tầng (clip người dùng / stock video internet / ảnh Wikimedia) → nhạc sôi động −14 LUFS → `index.html` → lint → render `<ROOT>\output\<slug>\<slug>.mp4` → ảnh QA 2×2 → đóng gói → `qa_video.py`.
   Tùy chọn: `--footage-dir <thư-mục>` (thư mục clip quay thật), `--auto-slice` (tự cắt nhiều đoạn từ clip dài), `--no-muse`, `--no-stock` (không tải stock video internet), `--no-photo`, `--music nhac.mp3` (nhạc riêng 1 bài xuyên suốt — khuyên dùng), `--no-render` (dừng sau lint).
5. Mở `output\<slug>\<slug>-qa.jpg` và `FOOTAGE.md`. Shot nào hiện **"THIẾU HÌNH #NN"** → thêm `file`/`photo` hoặc chép clip `footage\NN_*.mp4` rồi chạy lại bước 4 (giọng đọc và clip đã có được giữ lại, không tạo lại).

---

## 7. Lỗi hay gặp

| Thông báo | Sửa |
|---|---|
| `storyboard.json sai cú pháp JSON: dòng X` | Thiếu dấu phẩy / ngoặc ở dòng X. Chuỗi có dấu `"` bên trong phải viết `\"` |
| `cần ít nhất một nguồn hình` | Thêm `prompt` + `photo` cho shot đó |
| `title_style "split" cần đúng 2 phần` | Viết `"MORE\|ENERGY"` |
| `timing.json không khớp storyboard` | Chạy lại `run_promo.py` (không chạy rời từng bước) |
| Muse lỗi / chưa có tài khoản | Chạy `--no-muse`; shot dùng ảnh `photo` |

Sửa câu `vo` rồi chạy lại: engine tự tạo lại giọng **chỉ cho câu đã đổi**, câu khác giữ nguyên.

Ghi công: nhạc trong `music_credits.txt`; ảnh Wikimedia trong `FOOTAGE.md`. Font logo Dancing Script (OFL, `_shared/fonts/OFL-DancingScript.txt`).
