---
name: promo-city-montage
description: Video quảng bá thành phố / điểm đến / thương hiệu kiểu "MORE …" (ngang 16:9). Montage cảnh thật cắt nhanh, chữ động lớn "MORE STORIES / TASTES / ENERGY / CULTURE", nhãn địa danh song ngữ 2 góc dưới, phụ đề giữa, logo góc trái, màn kết logo nhiều màu. AI chỉ viết 1 file storyboard.json rồi chạy đúng 1 lệnh run_promo.py.
---

# promo-city-montage (16:9 · 1920×1080 · 30 fps)

Mẫu gốc: `video-reference/vibrant-hcmc.mp4` (60 s, "Vibrant Ho Chi Minh City – More Vibrant Than Ever").
Ảnh mẫu: `reference/01…07-*.jpg` (từng kiểu chữ) và `reference/contact-*.jpg` (2 khung/giây).
File mẫu đầy đủ, tái hiện đúng video gốc: `template/storyboard.json`. **Luôn bắt đầu bằng cách sửa file mẫu này, không viết từ đầu.**

> **3 LUẬT BẮT BUỘC**
> 1. Chỉ sửa `storyboard.json`. Không sửa `index.html` bằng tay (mỗi lần chạy sẽ bị ghi đè).
> 2. Giữ đúng **khung kể chuyện 5 phần** ở mục 2. Đổi nội dung, không đổi cấu trúc.
> 3. Chạy **đúng 1 lệnh** `run_promo.py <slug>`. Lệnh báo `[LỖI]` thì đọc dòng lỗi, sửa `storyboard.json`, chạy lại.

---

## 1. Video mẫu trông như thế nào (để đối chiếu)

| Thành phần | Mô tả | Engine làm sẵn |
|---|---|---|
| Hình | Cảnh thật quay đẹp (flycam, cận món ăn, người đi dạo), **cắt rất nhanh 0,8–2,5 s/cảnh**, ~70 cảnh/60 s | Mỗi shot tự chạy chuyển động máy nhẹ + chỉnh màu ấm |
| Chữ lớn | Be Vietnam Pro ExtraBold, IN HOA, trắng hoặc vàng chanh `#F5FF0F`, đè thẳng lên hình, không nền | 5 kiểu `title_style` |
| Phụ đề | 1 dòng giữa đáy, chữ trắng thường, có bóng | Tự lấy từ `vo` |
| Nhãn địa danh | Trái: `# Tên tiếng Việt` + ghi chú nghiêng. Phải: bản tiếng Anh, căn phải | `place_vi/note_vi/place_en/note_en` |
| Logo | Góc trên trái, trắng, suốt video | `brand.script` + `brand.name` (hoặc file `brand.logo`) |
| Màn kết | Dải màu quét ngang → nền trắng, chữ "MORE" nhiều màu (chữ O là vòng cầu vồng), slogan viết tay, URL + hashtag | Beat cuối `"end": true` |
| Âm thanh | Giọng đọc ngắn từng câu + nhạc sôi động | VieNeu-TTS + `mix_audio.py --mood upbeat` |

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
| `voice` | – | Tên giọng VieNeu (để trống = `voice_choice.txt`) |
| `grade` | – | `warm` (mặc định, giống mẫu) · `teal` · `film` · `clean` |
| `accent` | – | Màu chữ nhấn, mặc định `#F5FF0F` |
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
| `pause` | `"short"` (0,7 s, mặc định) · `"long"` (1,2 s) · số giây |
| `title` | Chữ lớn, các phần ngăn bằng `\|`: `"MORE\|TASTES"` |
| `title_style` | `stack` · `build` · `split` · `outline` · `echo` · `none` (xem mục 4) |
| `title_pos` | Chỉ cho `build`: `top-left` (mặc định) · `top` · `center` |
| `shots` | 1–4 shot (mục 5) |
| `end` | `true` chỉ ở beat CUỐI: hiện các shot rồi chuyển màn logo |
| `dur` | Giây, chỉ dùng khi không có `vo` hoặc `narration: false` |

### Mỗi shot (`shots[]`) — cần ít nhất 1 nguồn hình
| Trường | Giá trị |
|---|---|
| `file` | Clip/ảnh của người dùng, vd `"footage/ben-thanh.mp4"` (ưu tiên số 1) |
| `prompt` | Mô tả cảnh **tiếng Anh** cho Muse tạo clip AI 6 s (ưu tiên số 2). Engine tự nối khối style chung |
| `photo` | Từ khóa tìm ảnh tự do trên Wikimedia Commons (dự phòng, ảnh tĩnh sẽ tự chuyển động) |
| `place_vi`, `note_vi` | Nhãn góc trái: `"# Chợ Bến Thành"`, `"Ngôi chợ cổ xây dựng từ năm 1912"` |
| `place_en`, `note_en` | Nhãn góc phải bản tiếng Anh |
| `move` | `push-in` · `pull-out` · `pan-left` · `pan-right` · `rise` · `still` (bỏ trống = tự xoay vòng) |
| `tr` | Chuyển vào shot này: `cut` (mặc định) · `flash` · `dissolve` · `whip` |
| `w` | Tỉ lệ thời lượng trong beat (mặc định 1; 1.4 = dài hơn) |
| `trim` | Bỏ qua bao nhiêu giây đầu clip (mặc định 0.3) |

Ngoài `file`, có thể thả clip vào `footage/` đặt tên theo **số thứ tự shot toàn video**: `footage/07_phu-chau.mp4` (shot thứ 7). FOOTAGE.md liệt kê số của từng shot.

---

## 4. Năm kiểu chữ lớn (`title_style`) — ảnh mẫu trong `reference/`

| Kiểu | Trông như | Dùng cho | Ảnh |
|---|---|---|---|
| `stack` | Dòng nhỏ trên, dòng cực lớn dưới, giữa trên | Tên thành phố mở đầu: `"HO CHI MINH\|CITY"` | 01 |
| `build` | Từng từ hiện lần lượt, trắng, góc trên trái | Chương 1: `"MORE\|STORIES"` | 03 |
| `echo` | 3 lớp chữ viền vàng nhấp nháy + chữ dọc mép trái, rồi chữ trắng đặc | Chương 2: `"MORE\|TASTES"` | 04 |
| `split` | 2 từ vàng tách xa nhau, chừa khe giữa cho tòa nhà/chủ thể | Chương 3: `"MORE\|ENERGY"` (thêm `"gap": 220` để khe rộng hơn) | 05 |
| `outline` | Từ 1 đặc, từ 2 viền rỗng rồi tô đầy | Chương 4: `"MORE\|CULTURE"` | 06 |

Cỡ chữ tự co theo độ dài. Mỗi phần nên ≤ 12 ký tự.

---

## 5. Chọn cảnh (quyết định 80% độ giống)

- Mỗi beat 1–3 shot; tổng **35–50 shot cho 60 s**. Shot cùng chương phải cùng chủ đề (chương TASTES toàn món ăn cận cảnh).
- Xen kẽ: flycam rộng → cận cảnh → người (quay lưng/đi bộ) → flycam. Không đặt 2 flycam giống nhau liền nhau.
- Beat B và D luôn có **một người trẻ quay lưng / đi bộ** khám phá (nhân vật dẫn dắt).
- `tr: "flash"` cho cảnh đêm/lửa; `tr: "whip"` 1–2 lần cả video để đổi nhịp; `dissolve` cho cảnh sông nước.
- Viết `prompt` theo mẫu: *khung máy + chủ thể + hành động + ánh sáng + chuyển động máy*. Không yêu cầu chữ, logo, mặt người nổi tiếng.
- Luôn ghi thêm `photo` làm dự phòng khi Muse lỗi.

---

## 6. Chạy

1. Tạo dự án (Windows): `skills-v2\_shared\scripts\new-project.bat promo-city-montage <slug>` → có sẵn `storyboard.json` mẫu.
2. Sửa `herk-edit-kit\video-projects\<slug>\storyboard.json` theo mục 2–5. Clip của người dùng chép vào `footage\`.
3. Kiểm tra nhanh (không tốn thời gian render):
   `python skills-v2\promo-city-montage\engine\build_promo.py check ..\herk-edit-kit\video-projects\<slug>`
4. Chạy trọn gói:
   ```powershell
   & "<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe" skills-v2\promo-city-montage\engine\run_promo.py <slug>
   ```
   Tự làm: kiểm tra → giọng đọc + `timing.json` → clip AI Muse cho shot có `prompt` → gom & chuẩn hóa hình (+ ảnh Wikimedia) → nhạc sôi động −14 LUFS → `index.html` → lint → render `<ROOT>\output\<slug>\<slug>.mp4` → ảnh QA 2×2 → đóng gói → `qa_video.py`.
   Tùy chọn: `--no-muse` (không gọi Muse), `--no-photo`, `--music nhac.mp3` (nhạc riêng), `--no-render` (dừng sau lint).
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
