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
| Cách làm mỗi video | Sửa trực tiếp `board_engine.py` (toạ độ, keyframe camera, thời điểm viết cứng) | **Chỉ viết nội dung từng cảnh (`scenes`) trong `storyboard.json`**; engine tự dàn trang, không đặt toạ độ, không sửa Python |
| Đồng bộ giọng | Gõ tay số giây | Tham chiếu theo id câu và từ khoá: `"b3"`, `"b3.end"`, `"b3@0.4"`, `"b3~radar"`, kèm `+0.3`/`-0.2` |
| Camera | Tự viết từng keyframe | Chỉ ghi `focus` (id, danh sách id, toạ độ hoặc `"all"`); engine tự tính zoom vừa khung (gồm cả nhãn dưới icon và mọi vật thể hiện ra trong shot), đường đi, độ trôi chậm, rung khi đóng dấu. Camera luôn **thẳng** (không nghiêng), mỗi shot **chỉ hiện vật thể của shot đó** — hình của cảnh trước mờ đi khi camera chuyển |
| Âm thanh | Tự viết `cues.json` | Cue sinh tự động từ storyboard (gõ chữ, bút vẽ, khoá mục tiêu, ping radar, lật số, dập dấu…); nốt nền và nhịp đổi theo từng video |
| Font | FreeMono/Caladea đường dẫn Linux (không có dấu tiếng Việt) | 4 bộ font nội bộ `_shared/fonts` (IBM Plex Mono, Roboto, Inter, Barlow Condensed, Be Vietnam Pro), hiển thị đủ dấu tiếng Việt |
| Khung hình | Chỉ 16:9 | 16:9 hoặc 9:16 (`"format"`); chữ tự co cho vừa khung, mọi nhãn/chú thích bị kẹp trong vùng an toàn, chú thích tự lật bên khi sắp tràn mép; lệnh `check` báo vật thể bị cắt mép |
| Không trùng lặp | — | Khác nhau ở **bố cục và cách trình bày**, không chỉ màu: 32 bố cục cảnh theo 8 loại nội dung, 6 cách xếp cảnh trên tờ, 4 kiểu chuyển cảnh, 5 khung giao diện, 3 kiểu thẻ chương; `blueprint_style.py plan` chọn tổ hợp ít dùng nhất, không lặp bố cục của video trước. Lớp ngoài (10 bảng màu, lưới, khung tờ, chất giấy, 4 bộ font) cũng luân phiên |

## Script

| Script | Vai trò |
|---|---|
| `scripts/blueprint_engine.py` | Engine dựng hình. Các chế độ: `stills`, `check`, `grid`, `cues`, `full` |
| `scripts/blueprint_style.py` | Chọn cấu trúc và phong cách không trùng: `plan` (ghi `style` + bố cục từng cảnh vào storyboard), `show`, `history` |
| `scripts/blueprint_layouts.py` | Dàn trang `scenes`: bố cục theo loại cảnh, xếp cảnh trên tờ, camera từng cảnh (engine tự gọi) |
| `scripts/sound_bed.py` | Tổng hợp nền drone/pulse và SFX offline từ cue |
| `scripts/estimate_timing.py` | Ước lượng `assets/timing.json` từ `script.json` để dựng thử trước khi có giọng |
| `../aigeek-documentary/scripts/build_vo_cameo.py` | Dùng chung với bản gốc: sinh giọng VieNeu-TTS (người dẫn chuyện và giọng cameo), ghi `assets/vo.wav` và `assets/timing.json` chuẩn |

Cài thư viện Python một lần (dùng venv của VieNeu-TTS cũng được): `pip install numpy opencv-python-headless pillow scipy`. Cần `ffmpeg` trong PATH.

Đặc tả đầy đủ của storyboard nằm ở `references/storyboard-spec.md`; ví dụ theo cảnh (khuyên dùng) ở `examples/us-warships-korea/`, ví dụ đặt toạ độ tay ở `examples/nimitz-2004/`.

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
python scripts/estimate_timing.py <proj> <proj>/script.json         # timing ước lượng
python scripts/blueprint_style.py plan <proj>/storyboard.json        # BẮT BUỘC mỗi video mới
python scripts/blueprint_engine.py <proj>/storyboard.json stills 4,12,20,...   # qa/contact_sheet.jpg + kiểm tra khung
```
**Cách viết storyboard: chỉ viết nội dung theo cảnh (`scenes`), không đặt toạ độ.** Mỗi cảnh có `id`, `at` (câu bắt đầu cảnh), `intent` (loại cảnh) và nội dung của loại đó. Ví dụ đầy đủ: `examples/us-warships-korea/`. Đặc tả từng loại: `references/storyboard-spec.md`.

| `intent` | Dùng khi câu đọc… | Nội dung | Bố cục engine chọn luân phiên |
|---|---|---|---|
| `title` | mở bài, sang chương lớn | `title`, `sub`, `kicker` | title-left · title-center · title-plate |
| `subject` | giới thiệu **một** vật thể và thông số | `icon`, `label`, `specs` [{label, value, at}], `parts` [{text, at}] | hero-dim · spec-sheet · exploded · elevation · target |
| `compare` | so sánh 2–5 thứ | `items` [{icon, label, value, num, at}] | side-by-side · scale-bars · lineup · versus · cards |
| `group` | liệt kê một nhóm (không đoàn, hạm đội…) | `items` [{icon, label, at}] | row · grid · formation · arc · orbit |
| `facts` | liệt kê ý / đặc điểm | `heading`, `lines` [{text, at}], `icon` (tuỳ chọn) | panel · ticker · split · annotated · boxed |
| `route` | đường đi, triển khai, hải trình | `points` [{label, icon?, at}], `label` | chain · zigzag · hub |
| `timeline` | các mốc thời gian | `events` [{date, text, at}] | ruler · ladder · steps |
| `stat` | một con số lớn | `label`, `value`, `max`, `unit`, `show` | counter · gauge · bar |
| `recap` | tổng kết | `title` | toàn cảnh mọi cảnh trước |

- **Không video nào giống video nào:** `plan` chọn **cấu trúc** trước (cách xếp các cảnh trên tờ, kiểu chuyển cảnh, khung giao diện, thẻ chương, nhịp camera), rồi chọn **bố cục từng cảnh** ít dùng nhất cho loại cảnh đó, không trùng bố cục của cảnh liền trước và không trùng bố cục cùng loại ở video trước, có thể lật trái/phải. Màu, lưới, font chỉ là lớp ngoài cùng. Thử 100 lần `plan` trên cùng một kịch bản cho ra 100 trình tự bố cục khác nhau. Người dùng muốn giữ thứ gì thì `--keep palette` / `--keep layouts`. Lịch sử: `<ROOT>/output/.aigeek-blueprint-history.json`, ghi lại sau mỗi lần `plan` và `full`.
- Các trục cấu trúc: `arrange` (snake · columns · zigzag · brick · spiral · ring), `transition` (glide lướt · dip tối rồi sáng · zoom lùi ra rồi lao vào · whip lia nhanh có nhoè), `chrome` (none · sidebar bảng thông số bên cạnh · lower thanh tên cảnh dưới · strip thanh tiến độ trên · minimap bản đồ nhỏ của tờ), `chapter` (none · card thẻ chương toàn màn · corner số chương trong góc cảnh).
- Mỗi cảnh là một shot: chỉ hình của cảnh đó hiện ra, hình cảnh trước tự mờ đi. Cảnh được tự đặt cách xa nhau và tự canh vừa vùng nhìn (trừ phần giao diện), nên không cần chỉnh toạ độ.
- Neo mọi sự kiện vào **từ được đọc** bằng `"bN~từ"` trong `at`. Phần tử không ghi `at` được rải đều trong cảnh.
- Mỗi câu kịch bản cần ít nhất một sự kiện hình ảnh. Một cảnh nên dài 5–12 giây; câu dài hơn thì tách thành hai cảnh.
- Màn radar, luận điểm, con dấu, cameo vẫn dùng như cũ qua `overlays` / `marks` (tối đa **1–2 màn radar** và **1–2 con dấu**; luận điểm đặt trước kết).
- Lệnh `stills` (hoặc `check`) in bố cục từng cảnh và `frame check: OK`, hoặc danh sách `FRAME: ... is cut by the frame edge`. Phải đạt **OK** trước khi render đầy đủ; nếu lỗi thì rút ngắn chữ, bớt phần tử trong cảnh hoặc tách cảnh.
- Mở `qa/contact_sheet.jpg` xem từng ô: chữ không đè nhau, không tràn mép. Chỉ render bản đầy đủ khi bảng tĩnh đã sạch.
- Vẫn có thể đặt tay `items`/`camera`/`marks` bằng toạ độ (kiểu cũ, xem ví dụ `nimitz-2004/`), nhưng khi đó chỉ có lớp màu/lưới/font thay đổi; ưu tiên `scenes`.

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

## Thể loại phù hợp
Preset này mạnh khi nội dung **có hình khối kỹ thuật, thông số và vị trí**: vẽ được bằng nét, đo được bằng đường kích thước, đặt được lên bản đồ hay trục thời gian.

| Hợp | Ví dụ |
|---|---|
| Khí tài quân sự, hải quân, không quân | tàu sân bay, khu trục, tàu ngầm, tiêm kích, tên lửa; so sánh hai lớp tàu; cách một nhóm tác chiến được bố trí |
| Sự cố hàng không, radar, đánh chặn | vụ máy bay rơi theo dòng thời gian, vụ chặn khinh khí cầu, dữ liệu radar |
| UFO / UAP có hồ sơ | Nimitz 2004, các phiên điều trần, video hồng ngoại đã giải mật |
| Vũ trụ, tên lửa, vệ tinh | tên lửa đẩy, quỹ đạo, chòm vệ tinh, cuộc đua lên Mặt Trăng |
| Công nghệ và hạ tầng | chip, trung tâm dữ liệu, cáp biển, đập, cầu, siêu dự án |
| Địa chính trị về lực lượng | triển khai hạm đội, căn cứ, tuyến đường biển, eo biển chiến lược |
| "Cách nó hoạt động" | động cơ phản lực, radar mảng pha, lò phản ứng tàu ngầm (ở mức phổ thông) |

| Không hợp | Nên dùng |
|---|---|
| Tiểu sử, chuyện đời một con người, cảm xúc | `explained-history-dossier`, `explained-cartoon-story-hyd` |
| Lịch sử dài nhiều ảnh tư liệu | `explained-history-chronicle` |
| Tài chính, cổ phiếu, báo cáo doanh nghiệp | `explained-data-finance` |
| Bất động sản, quảng bá điểm đến | `bds-review-sales`, `promo-city-montage` |
| Kể chuyện có nhân vật, hài | `explained-cartoon-story-hyd` |

Độ dài hợp nhất là 1–8 phút (9–40 cảnh). Video dài hơn nên chia chương rõ ràng; mỗi cảnh có `title` để thẻ chương và thanh giao diện hiện đúng tên.
