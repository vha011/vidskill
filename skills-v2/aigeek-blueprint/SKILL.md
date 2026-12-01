---
name: aigeek-blueprint
description: Data-driven variant of the AI Geek documentary pipeline. Renders 1080p (16:9 or 9:16) "engineering blueprint" documentaries from a single storyboard.json — cyanotype/graphite/diazo drafting sheet, plotter-drawn line-art icons, dimension lines, numbered callouts, target-lock reticles, revision clouds, split-flap title block, and a green-phosphor CRT radar insert — with auto camera, auto sound design and Vietnamese-safe fonts. Use when the user asks for "aigeek blueprint", "bản vẽ kỹ thuật", "video radar/UFO/quân sự/công nghệ kiểu blueprint", or a new-look AI Geek video without editing Python.
---

# AI Geek Blueprint (biến thể của `aigeek-documentary`)

Dòng đầu tiên của tin nhắn đầu tiên khi vào skill này phải là đúng tiêu đề:

# **BLUEPRINT PIPELINE · POWERED BY AI GEEK**

## Khác gì bản gốc

| | `aigeek-documentary` (gốc) | `aigeek-blueprint` (biến thể này) |
|---|---|---|
| Bề mặt | Bảng chứng cứ xanh teal, ảnh ghim, dây đỏ | Tờ bản vẽ kỹ thuật: lưới mm, khung tờ có toạ độ A–F / 1–10, khối tên bản vẽ ở góc |
| Bảng màu | Cố định, một màu đỏ `#d0312d` | 10 bảng: `cyanotype`, `graphite`, `diazo`, `sepia`, `ozalid`, `nightops`, `arctic`, `teal`, `carbon`, `navy-gold`; ghi đè từng màu được |
| Hình ảnh | Bắt buộc có ảnh tư liệu cho từng card | Chạy được **không cần ảnh**: 21 icon nét vẽ (tàu khu trục `ship`/`destroyer`, tàu sân bay `carrier`, tàu ngầm `submarine`, tiêm kích `jet`, máy bay lớn `airliner`, trực thăng `helicopter`, UAV `drone`, tên lửa `missile`, rocket, xe tăng `tank`, vật thể "tic tac", radar, toà nhà, người, vệ tinh, chip, địa cầu, tài liệu, camera) + điểm ngắm; ảnh thật (tuỳ chọn) được in kiểu cyanotype và "hiện hình" khi xuất hiện |
| Ký hiệu | Vòng tròn rung, gạch chân, dây đỏ, thẻ băng đen | Đường kích thước có mũi tên, chú thích đánh số, khung khoá mục tiêu, đám mây sửa đổi, tuyến bay nét đứt có độ cong, bộ đếm số |
| Màn chuyển | Phim câm sepia (engine riêng + `splice.sh`) | Màn **radar CRT phosphor** (quét, vệt lưu ảnh, blip di chuyển/nhảy cóc, thước độ cao) nằm ngay trong timeline, chuyển cảnh kiểu tắt/bật màn CRT |
| Thẻ năm / luận điểm / kết | Năm cuộn số, gạch đỏ, glitch đỏ | Khối tên bản vẽ với số lật kiểu split-flap; luận điểm gạch cam; khung tờ tự vẽ + glitch |
| Trích dẫn cameo | Băng đen + cột sóng | Dải "TX" truyền tin + dao động ký |
| Cách làm mỗi video | Sửa trực tiếp `board_engine.py` (toạ độ, keyframe camera, thời điểm viết cứng) | **Chỉ viết `storyboard.json`**; không sửa Python |
| Đồng bộ giọng | Gõ tay số giây | Tham chiếu theo id câu và từ khoá: `"b3"`, `"b3.end"`, `"b3@0.4"`, `"b3~radar"`, kèm `+0.3`/`-0.2` |
| Camera | Tự viết từng keyframe | Chỉ ghi `focus` (id, danh sách id, toạ độ hoặc `"all"`); engine tự tính zoom vừa khung (gồm cả nhãn dưới icon và mọi vật thể hiện ra trong shot), đường đi, độ trôi chậm, rung khi đóng dấu. Camera luôn **thẳng** (không nghiêng), mỗi shot **chỉ hiện vật thể của shot đó** — hình của cảnh trước mờ đi khi camera chuyển |
| Âm thanh | Tự viết `cues.json` | Cue sinh tự động từ storyboard (gõ chữ, bút vẽ, khoá mục tiêu, ping radar, lật số, dập dấu…); nốt nền và nhịp đổi theo từng video |
| Font | FreeMono/Caladea đường dẫn Linux (không có dấu tiếng Việt) | 4 bộ font nội bộ `_shared/fonts` (IBM Plex Mono, Roboto, Inter, Barlow Condensed, Be Vietnam Pro), hiển thị đủ dấu tiếng Việt |
| Khung hình | Chỉ 16:9 | 16:9 hoặc 9:16 (`"format"`); chữ tự co cho vừa khung, mọi nhãn/chú thích bị kẹp trong vùng an toàn, chú thích tự lật bên khi sắp tràn mép; lệnh `check` báo vật thể bị cắt mép |
| Không trùng lặp | — | 12 trục phong cách (`style`): bảng màu, lưới, khung tờ, chất giấy, bộ font, kiểu vẽ ra, kiểu chú thích, nhịp camera, nét tuyến, khối tiêu đề, màu radar, bố cục; `blueprint_style.py plan` chọn tổ hợp ít dùng nhất và không bao giờ lặp tổ hợp của video trước |

## Script

| Script | Vai trò |
|---|---|
| `scripts/blueprint_engine.py` | Engine dựng hình. Các chế độ: `stills`, `check`, `grid`, `cues`, `full` |
| `scripts/blueprint_style.py` | Chọn phong cách không trùng: `plan` (ghi `style` vào storyboard + in vùng đặt cảnh), `show`, `history` |
| `scripts/sound_bed.py` | Tổng hợp nền drone/pulse và SFX offline từ cue |
| `scripts/estimate_timing.py` | Ước lượng `assets/timing.json` từ `script.json` để dựng thử trước khi có giọng |
| `../aigeek-documentary/scripts/build_vo_cameo.py` | Dùng chung với bản gốc: sinh giọng VieNeu-TTS (người dẫn chuyện và giọng cameo), ghi `assets/vo.wav` và `assets/timing.json` chuẩn |

Cài thư viện Python một lần (dùng venv của VieNeu-TTS cũng được): `pip install numpy opencv-python-headless pillow scipy`. Cần `ffmpeg` trong PATH.

Đặc tả đầy đủ của storyboard nằm ở `references/storyboard-spec.md`; ví dụ hoàn chỉnh ở `examples/nimitz-2004/`.

## Quy trình 4 giai đoạn

### 1. Banner và gợi ý chủ đề
Mở đầu bằng banner, rồi đưa 3 nhóm, mỗi nhóm 5 tựa (tìm và kiểm chứng trên web trước với tin gần đây):
- **Công nghệ & kỹ thuật**: chip, vệ tinh, sự cố kỹ thuật, cuộc đua AI, hạ tầng.
- **Quân sự & hàng không**: đánh chặn, sự cố radar, tai nạn máy bay, tàu chiến (không tả cảnh bạo lực).
- **UFO / UAP**: các vụ có dữ liệu radar, video hồng ngoại, điều trần chính phủ.

Hỏi người dùng chọn một tựa (hoặc tự đề xuất), rồi hỏi **thời lượng 60 giây – 20 phút** và khung **16:9 hay 9:16**. Không viết kịch bản trước khi có thời lượng.

### 2. Kịch bản
Khoảng 140 từ/phút (tiếng Việt ≈ 4,3 âm tiết/giây). Giao **chi tiết câu chuyện** đã kiểm chứng (mốc thời gian, nhân vật, số liệu; câu nào chỉ là lời kể thì ghi rõ "theo lời kể") và **lời đọc sạch** trong blockquote, không có mốc thời gian hay nhãn. Đồng thời ghi `script.json` (định dạng `build_vo_cameo.py`, mỗi câu một `id`, câu cameo có `role: "cameo"`, `speaker`, `quote`, `fx: "radio"`). Trích dẫn cameo phải có thật; nếu dịch thì ghi "(lược dịch)".

### 3. Dựng storyboard và QC ảnh tĩnh (chưa cần giọng)
```bash
python scripts/estimate_timing.py <proj> <proj>/script.json        # timing ước lượng
python scripts/blueprint_style.py plan <proj>/storyboard.json --scenes 8   # BẮT BUỘC mỗi video mới: chọn phong cách + vùng đặt cảnh
python scripts/blueprint_engine.py <proj>/storyboard.json grid      # world_grid.jpg: đọc toạ độ đặt vật thể
python scripts/blueprint_engine.py <proj>/storyboard.json stills 1.5,6,12,...   # qa/contact_sheet.jpg + kiểm tra khung
```
- **Không trùng video trước:** luôn chạy `plan` trước khi đặt toạ độ (không chép `style`, `seed` hay toạ độ của ví dụ hoặc video cũ). Người dùng đã chọn màu thì giữ bằng `--keep palette` (có thể kèm trục khác, ví dụ `--keep palette,phosphor`). `plan` in ra danh sách vùng theo bố cục được chọn (`row`, `column`, `zigzag`, `diagonal`, `ring`, `grid`): đặt cụm vật thể của cảnh thứ k quanh vùng thứ k. Lịch sử nằm ở `<ROOT>/output/.aigeek-blueprint-history.json` và được ghi lại sau mỗi lần `full`.
- **Một shot = một cụm vật thể.** Mỗi mục `camera` là một shot: chỉ vật thể có trong `focus`, `keep` và vật thể xuất hiện (`show`) trong shot đó được vẽ; vật thể của shot trước tự mờ đi. Muốn giữ vật thể cũ trong khung thì thêm id vào `focus` hoặc `keep`. Callout, counter và khung khoá chỉ sống trong shot của chúng; `"focus": "all"` là cảnh tổng kết hiện lại mọi thứ.
- Đặt các cụm cách nhau ≥ 900 đơn vị để camera zoom vào một cụm không thấy mép cụm bên cạnh. Video 9:16 mặc định dùng tờ dọc 3200×5200; chữ `label` lớn phải hẹp hơn ~2600 đơn vị.
- Không dùng `rot` trên camera (khung bị nghiêng). Xoay vật thể (`rot` của item) thì được.
- Mỗi câu kịch bản cần ít nhất một sự kiện hình ảnh: camera đổi `focus`, một item xuất hiện, hoặc một ký hiệu. Neo ký hiệu vào **từ được đọc** bằng `"bN~từ"`.
- Mỗi video có tối đa **1–2 màn radar** và **1–2 con dấu**; luận điểm (`thesis`) đặt trước kết.
- Lệnh `stills` (hoặc `check`) in `frame check: OK` hoặc danh sách `FRAME: ... is cut by the frame edge`. Phải đạt **OK** trước khi render đầy đủ; sai thì dời toạ độ, tách cụm, thu nhỏ `size`/`sizes` hoặc giảm `fill`.
- Mở `qa/contact_sheet.jpg` xem từng ô: chú thích không đè lên nhau, không đè nhãn; đường kích thước và đám mây ôm đúng mục tiêu. Sai thì sửa toạ độ/`off`/`offset` rồi render lại ảnh tĩnh. Chỉ render bản đầy đủ khi bảng tĩnh đã sạch.

### 4. Giọng đọc và render đầy đủ
```bash
<ROOT>/VieNeu-TTS/.venv/Scripts/python.exe ../aigeek-documentary/scripts/build_vo_cameo.py <proj> <proj>/script.json
python scripts/blueprint_engine.py <proj>/storyboard.json stills ...    # QC lại vì timing thật đã đổi
python scripts/blueprint_engine.py <proj>/storyboard.json full --out <ROOT>/output/<slug>/<slug>.mp4
```
Lệnh `build_vo_cameo.py` ghi đè `timing.json` ước lượng bằng timing thật; storyboard không phải sửa vì chỉ tham chiếu theo id. Lệnh `full` chia frame cho nhiều tiến trình song song, ghép lại, tạo nền âm thanh và SFX, nén nền âm theo giọng (sidechain), chuẩn hoá −14 LUFS rồi xuất H.264/AAC. Nếu người dùng gửi sẵn file MP3/WAV thì đặt vào `assets/vo.wav` và dựng `timing.json` bằng `../aigeek-documentary/scripts/align_timing.py` (hoặc Whisper).

Bàn giao gồm: MP4, `qa/contact_sheet.jpg`, `script.json`, `storyboard.json`.

## Quy tắc cốt lõi
- Một camera liên tục, luôn thẳng, trên một tờ bản vẽ; chỉ được cắt ở màn radar (tắt/bật CRT) và ở glitch kết. Mỗi shot chỉ hiện hình của shot đó.
- Mỗi video mới phải có `style` riêng do `blueprint_style.py plan` chọn; chọn icon đúng loại (tàu sân bay dùng `carrier`, tàu ngầm dùng `submarine`, không dùng chung `ship`).
- Màu nhấn (`accent`) chỉ dùng cho thông tin có ý nghĩa: kích thước, tuyến bay, khoá mục tiêu, đám mây sửa đổi, con dấu, số liệu then chốt. Nét `ink` dùng cho vật thể; `dim` dùng cho lưới và chi tiết phụ.
- Không bịa số liệu hay trích dẫn. Tư liệu chưa kiểm chứng phải ghi "theo lời kể" ngay trong lời đọc.
- Không tả bạo lực. Va chạm diễn tả bằng `flash`/`shake` và ký hiệu.
- Không lấy ảnh người thật trên web; ảnh chỉ dùng khi người dùng cung cấp hoặc nguồn có giấy phép tự do.
