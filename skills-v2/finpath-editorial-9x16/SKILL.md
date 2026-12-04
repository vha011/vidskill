---
name: finpath-editorial-9x16
description: Dựng video dọc 9:16 (1080×1920, 30 fps) phong cách biên tập tài chính – kinh tế – điều tra sắc sảo, nhịp nhanh chuẩn 4 video mẫu Finpath (FDI Việt Nam, Gym Center, PNJ Tài chính, Vietjet Airline). Đầu vào đơn giản, tự dựng toàn bộ đồ hoạ + âm thanh −14 LUFS + hỗ trợ thay thế từng asset (ảnh/clip/bản đồ/chữ) và render lại siêu nhanh chỉ đúng cảnh bị đổi.
---

# Finpath Editorial 9:16 (`finpath`)

Skill sản xuất video phân tích **kinh tế · tài chính · doanh nghiệp · điều tra · chính sách** định dạng dọc **9:16 (1080×1920, 30 fps)** được thiết kế chuẩn xác từng chi tiết theo 4 video mẫu:
- `fdi vn.mp4` (Bản đồ vệ tinh phát sáng neon + TimelineRunner đỉnh + Tháp thùng hàng xuất khẩu + Chữ lớn + Phối kraft/dark)
- `gym center.mp4` (Tường ảnh shutter grid + Bảng giá phân tầng VIP Centuryon + Thẻ báo highlight neon + Nhịp cắt nhanh)
- `pnj-tai-chinh.mp4` (Biểu đồ đường/cột phát sáng + Tờ báo khoanh đỏ tay + Bối cảnh bản đồ/tư liệu)
- `vietjet airline.mp4` (Mặt bàn gỗ óc chó top-down + Hồ sơ hợp đồng + Đóng mộc đỏ rung khung + Tách cảnh giấy xé)

Động cơ render hoàn toàn bằng **Python (Pillow + NumPy + FFmpeg)** — **không cần mở trình duyệt hay HyperFrames**, có **bộ nhớ đệm từng cảnh theo mã băm SHA-256 (`.cache/segments/`)**, nên khi người dùng thay 1 ảnh/clip/số liệu ở 1 cảnh, hệ thống **chỉ render lại đúng cảnh đó** rồi ghép nối `-c:v copy` trong vài giây (nhanh hơn 10–20× so với render lại từ đầu).

---

## 1. Đầu vào tối thiểu & Câu hỏi kiểm tra (Bước 0 — Bắt buộc tuân thủ)

Người dùng chỉ cần gõ **1 dòng cực ngắn**, ví dụ:
> `finpath, 60 giây, Tại sao vàng Việt Nam đắt hơn thế giới?`
> hoặc: `Làm video kiểu Finpath về mô hình kiếm tiền của chuỗi cà phê Highland, 90 giây`

### Phân loại đầu vào
1. **Bắt buộc phải có** (chỉ hỏi nếu người dùng CHƯA nêu):
   - **Chủ đề / câu hỏi trung tâm** (hoặc link bài viết / kịch bản thô người dùng dán vào).
2. **Có mặc định thông minh — KHÔNG hỏi rườm rà nếu người dùng không nêu**, chỉ tóm tắt 1 dòng lựa chọn đang áp dụng và cho phép đổi sau:
   - **Thời lượng**: mặc định `60–75 giây` (12–16 cảnh, mỗi cảnh 2,8–4,5 giây). Hỗ trợ từ `30 giây` đến `4 phút`.
   - **Phong cách đồ hoạ (`style`)**: mặc định `finpath-classic` (chuẩn 4 video mẫu). Có **6 style preset** khác biệt rõ rệt về khung, nền, font chữ và nhãn:
     1. `finpath-classic` — Chuẩn 4 video mẫu Finpath (lưới 60px, băng keo nghiêng, sticker cắt bế; ghép mặc định `finpath-lime`)
     2. `terminal-hud` — Sàn Bloomberg / HUD kỹ thuật (khung góc chữ L, thanh ticker live, scanline, font mono; ghép mặc định `bloomberg-terminal`)
     3. `paper-dossier` — Báo chí điều tra nền giấy sáng kiểu Vox / NYT (chấm halftone giấy in, viền mực đen sắc, masthead báo chí; ghép mặc định `noir-paper`)
     4. `kinetic-brutalist` — Tạp chí năng lượng cao (góc vuông 0px, đổ bóng khối cứng, chữ Condensed; ghép mặc định `cobalt-editorial`)
     5. `cinema-noir` — Phim tài liệu điện ảnh tối (spotlight mềm, vignette sâu, tối giản sang trọng; ghép mặc định `slate-copper`)
     6. `clean-modern` — Fintech hiện đại (bo tròn lớn 28px, nhãn pill thẳng, khoảng thở tinh gọn; ghép mặc định `arctic-ice`)
   - **Combo màu (`palette`)**: hỗ trợ **14 combo màu** (12 tối + 2 nền giấy sáng), có thể ghép chéo tự do với bất kỳ `style` nào (84 tổ hợp):
     - Nhóm chuẩn Finpath: `finpath-lime` (mặc định), `finpath-gold`, `finpath-crimson`, `finpath-cyan`, `finpath-amber`, `finpath-emerald`
     - Nhóm mở rộng tối: `bloomberg-terminal` (đen + cam sàn + xanh dữ liệu), `cobalt-editorial` (navy + vàng nắng + san hô), `cyber-violet` (tím than + tím neon + xanh mint), `slate-copper` (xám đá + đồng ánh kim + ngọc lam), `olive-dossier` (rêu quân sự + vàng cát + cam tín hiệu), `arctic-ice` (xanh băng + trắng tuyết + cam san hô)
     - Nhóm nền giấy sáng: `noir-paper` (giấy báo kem + mực đen + đỏ son + xanh mực), `swiss-ivory` (trắng ngà Thuỵ Sĩ + đen tuyền + đỏ Thuỵ Sĩ)
   - Xem ảnh so sánh trực quan 8 combo tiêu biểu tại `examples/style-gallery/style_gallery.jpg`, hoặc đổi nhanh style + màu cho cả dự án bằng 1 lệnh:
     ```bash
     <PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> theme --style terminal-hud --palette bloomberg-terminal --render
     ```
   - **Giọng đọc**: mặc định giọng `Minh Đức` (hoặc giọng trong `voice_choice.txt`) qua `VieNeu-TTS` cục bộ; nếu máy chưa cài TTS, engine vẫn xuất video hoàn chỉnh kèm nhạc nền investigative + SFX đồng bộ, và có thể ghép giọng sau chỉ bằng 1 lệnh `patch --voice`.
   - **Phụ đề (`captions`)**: mặc định `off` (đúng 4 video mẫu Finpath: chữ đồ hoạ động là trung tâm, không để phụ đề đè đáy). Chỉ bật `subtle` hoặc `karaoke` khi người dùng yêu cầu.
   - **Tư liệu hình ảnh**: mặc định tự động kết hợp **ảnh vệ tinh Esri thật + ảnh Wikimedia tự do (`--fetch`) + 18 vector sticker viền trắng sắc nét**; đồng thời xuất `ASSETS.md` để người dùng thay từng ảnh/clip thật sau nếu muốn.
   - **Nhãn kênh / logo góc phải trên**: mặc định ẩn; nếu người dùng cung cấp tên kênh (`brand_text`) hoặc file logo PNG (`brand_logo`), engine tự đặt tinh tế ở góc trên bên phải.

**Chỉ gửi đúng 1 tin nhắn hỏi lại khi người dùng chưa cung cấp chủ đề/kịch bản** hoặc yêu cầu một số liệu nội bộ riêng tư (bảng giá riêng, số liệu công ty chưa công bố, file quay riêng) mà AI không thể tự tra cứu.

---

## 2. Quy chuẩn tinh xảo & nhịp điệu chuẩn 4 video mẫu (KHÔNG BỎ QUA CHI TIẾT NÀO)

Khi viết `storyboard.json`, AI **bắt buộc** giữ trọn 10 chuẩn kỹ thuật sau:

1. **Hook 0–3 giây chết người**:
   - Cảnh `s01` luôn là `satellite_zoom_hook` hoặc `title_card_slam` mở thẳng bằng **con số gây sốc hoặc mâu thuẫn** (không chào hỏi, không mở bài dài dòng).
   - Nhịp độ dồn dập: mỗi cảnh kéo dài **2,6 – 4,5 giây** (tối đa không quá 6,5 giây); bên trong mỗi cảnh vẫn có 2–3 nhịp phụ (nhãn băng keo bật vào → số nhảy đếm → highlight quét / khoanh tròn / đóng mộc) để **cứ mỗi 1,2 – 2,2 giây mắt người xem lại thấy chuyển động mới**.
2. **Không bao giờ để 1 nền chết quá 2 cảnh liên tiếp**:
   - Luân phiên 5 chất liệu sân khấu (`stage`): `satellite` (vệ tinh tối + mây trôi + viền neon) ↔ `dark` (lưới kỹ thuật tối + glow) ↔ `kraft_split` (giấy kraft rách mép trắng) ↔ `wood` (mặt bàn gỗ óc chó top-down) ↔ `broll` (ảnh/video B-roll làm tối).
3. **Chuyển động liên tục & Motion Blur thật**:
   - Mọi cảnh đều có chuyển động camera tinh tế (`push_in`, `pull_out`, `drift_right`, `drift_up`, `punch_settle`) — tuyệt đối **0 khung hình đứng yên**.
   - Luân phiên 6 kiểu chuyển cảnh có motion blur thật (`whip_up`, `whip_down`, `whip_left`, `zoom_blur`, `torn_wipe`, `flash_hit`) đồng bộ đúng tiếng `whip` / `paper_slide` / `boom`.
4. **Hiệu ứng vật lý & xúc giác biên tập (Editorial Craft)**:
   - **Viền sticker cắt bế trắng (Die-cut white outline)** + đổ bóng mềm cho toàn bộ ảnh cutout và 18 icon vector 2× supersampled.
   - **Bút dạ quang quét sống (Live neon highlighter)** chạy từ trái sang phải đằng sau tiêu đề báo (`news_receipt`) và điều khoản hợp đồng (`dossier_stamp`).
   - **Khoanh tròn đỏ vẽ tay (`draw_hand_oval`)** cho con số then chốt.
   - **Đóng mộc đỏ xước mực (`draw_rubber_stamp`)** rơi từ tỉ lệ 2,2× xuống 1,0× kèm **rung màn hình giảm chấn (`impact_shake`)** và tiếng `stamp_slam`.
   - **Thước thời gian (`timeline`)** đặt cố định phía trên cho chuỗi cảnh theo dòng lịch sử (kiểu `1967 ──🚗── 2026` của `fdi vn`).
5. **Kịch bản súc tích & Twist ngắt nhạc**:
   - Mỗi cảnh 1 ý sắc bén (`voice_text` dài **8–18 từ**, đọc tự nhiên ở tốc độ ~2,85 từ/giây).
   - Đánh dấu `"twist": true` ở cảnh đảo chiều quan trọng nhất (thường ở khoảng 35–55% video): `finpath_sound.py` sẽ tự động **ngắt nhạc nền 0,85 giây trước câu twist** rồi nổ cú hit tạo độ giật cảm xúc cực mạnh.
6. **Âm thanh chuẩn phát sóng**:
   - Nhạc nền investigative pulse (~114–122 BPM), tự động duck −14 dB khi có giọng đọc, lớp SFX đa tầng (`whip`, `whoosh`, `paper_slide`, `marker`, `stamp_slam`, `boom`, `pop`, `tick`, `chime`), xuất stereo 44,1 kHz chuẩn loudness **−14 đến −15,5 LUFS** (khớp 4 video mẫu).
7. **Vùng an toàn dọc 9:16**:
   - Giữ toàn bộ chữ/số quan trọng trong vùng `y: 150..1710`, `x: 54..1026` để không bị che bởi giao diện TikTok / Reels / YouTube Shorts.
   - Ghi rõ `"source"` (nguồn số liệu thật) ở đáy các cảnh biểu đồ / báo chí.

---

## 3. Thư viện 14 loại cảnh (`type`)

Chi tiết đầy đủ từng trường JSON xem trong `references/storyboard-spec.md`.

| # | `type` | Công dụng chuẩn Finpath |
|---|---|---|
| 1 | `satellite_zoom_hook` | Hook mở đầu trên vệ tinh Esri + viền quốc gia neon + mây trôi + sticker + số đếm lớn |
| 2 | `title_card_slam` | Thẻ tiêu đề đấm mạnh toàn khung trên nền ảnh/video B-roll + nhãn băng keo nghiêng |
| 3 | `shutter_grid` | Tường ảnh lưới 3×4/4×4 đen trắng có ô quét neon + con số khổng lồ ở tâm |
| 4 | `geo_route_map` | Bản đồ vệ tinh + cung bay/tuyến đường neon cong + phương tiện chạy + 1–2 thẻ Polaroid |
| 5 | `news_receipt` | Bài báo/biên lai nghiêng + ảnh chụp trong bài + bút dạ quang quét + khoanh tròn đỏ tay |
| 6 | `dossier_stamp` | Mặt bàn gỗ óc chó + tệp hồ sơ pháp lý/hợp đồng + điều khoản highlight + đóng mộc đỏ rung màn hình |
| 7 | `bar_chart` | Biểu đồ cột kính tối + cột nổi bật phát sáng neon/đỏ + nhãn tỷ lệ tăng/giảm |
| 8 | `line_chart` | Biểu đồ đường phát sáng chạy dần theo thời gian + vùng đổ bóng + ghim đỉnh/đáy |
| 9 | `tier_table` | Bảng phân tầng giá / so sánh 3–5 bậc có dòng nổi bật phát sáng (kiểu gói Centuryon) |
| 10 | `flow_network` | Sơ đồ cơ chế / dòng tiền 2–4 nút dọc có tia năng lượng chạy nối giữa các nút |
| 11 | `stack_tower` | Tháp xếp tầng thùng hàng / tiền / vàng so sánh quy mô qua các năm (kiểu xuất khẩu FDI) |
| 12 | `split_compare` | Chia đôi trên–dưới bằng đường giấy xé + nhãn `VS` so sánh đối lập đỏ vs xanh chanh |
| 13 | `sticker_collage` | Nền giấy kraft/tối xé mép + ảnh cutout/icon lớn viền trắng + tối đa 4 nhãn băng keo bay quanh |
| 14 | `kinetic_equation` | Công thức chốt luận điểm `A + B = C` (hoặc thẻ tổng kết / CTA Follow cuối video) |

---

## 4. Quy trình dựng video trọn gói (Từ yêu cầu 1 dòng → MP4 hoàn thiện)

Giả sử thư mục dự án là `<PROJ>` (ví dụ `video-projects/<slug>` hoặc `../herk-edit-kit/video-projects/<slug>`), và trình Python có `Pillow` + `NumPy` là `<PY>`:

### Bước 1: Tạo thư mục & viết `storyboard.json`
Copy mẫu `template/storyboard.json` sang `<PROJ>/storyboard.json`, điền đủ kịch bản 10–16 cảnh (luân phiên đa dạng `type` và `stage`, gắn `twist: true` ở điểm bẻ lái, gắn `timeline` cho chuỗi cảnh lịch sử nếu phù hợp).

### Bước 2: Lập kế hoạch chống trùng & kiểm tra bố cục (`plan` + `check`)
```bash
<PY> skills-v2/finpath-editorial-9x16/scripts/finpath_style.py plan <PROJ>/storyboard.json
<PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> check
```
Bắt buộc đạt `frame check: OK` (0 lỗi, 0 cảnh báo lặp nền).

### Bước 3 (Tuỳ chọn nếu máy có VieNeu-TTS): Sinh giọng đọc thật & đồng bộ timing
```bash
<PY> skills-v2/finpath-editorial-9x16/scripts/build_vo_from_storyboard.py <PROJ> --voice "Minh Đức"
```
Script tự tạo `script.json`, gọi VieNeu-TTS sinh `assets/vo.wav` + `assets/timing.json` và gắn `from_sentence`/`to_sentence` vào từng cảnh. Nếu máy không có VieNeu-TTS, bỏ qua bước này — engine tự tính thời lượng từng cảnh theo `voice_text`.

### Bước 4: Xem nhanh ảnh lưới QA trước khi render (`stills`)
```bash
<PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> stills
```
Mở `<PROJ>/qa/contact_sheet.jpg` kiểm tra: không tràn chữ, không che mất số liệu, đủ tương phản màu sắc.

### Bước 5: Render hoàn thiện (`render`)
```bash
<PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> render --fetch --out <ROOT>/output/<slug>/<slug>.mp4
```
Kết quả bàn giao trong `<ROOT>/output/<slug>/` gồm:
- `<slug>.mp4` (1080×1920, 30 fps, H.264 + AAC 192 kbps, −14 LUFS)
- `<slug>-qa.jpg` (lưới ảnh kiểm tra toàn bộ các cảnh)
- `ASSETS.md` (bảng danh sách từng `Slot ID`, mốc giây, đường dẫn file)
- `rerender_fast.bat` và `rerender_fast.sh` (bấm đúp chạy lại siêu nhanh sau khi tự thay file)

---

## 5. Thay thế từng Asset & Tạo lại siêu nhanh (Chỉ render lại phần bị thay đổi!)

Nhờ kiến trúc **cache theo mã băm nội dung từng cảnh** (`.cache/segments/<id>_<sha>.mp4`) + **nối không nén lại (`ffmpeg -c:v copy`)**, người dùng muốn đổi bất kỳ ảnh, video B-roll, bản đồ, dòng chữ hay giọng đọc nào đều chỉ mất **~5–10 giây**:

### Cách A — Đổi 1 ảnh / clip B-roll / ảnh bản đồ bằng 1 lệnh (`replace --slot`)
1. Xem danh sách `Slot ID` trong `ASSETS.md` hoặc chạy:
   ```bash
   <PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> slots
   ```
2. Thay đúng slot đó (hỗ trợ cả `.jpg`, `.png`, `.webp` lẫn video `.mp4`, `.mov`, `.webm`!):
   ```bash
   <PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> replace --slot s02_bg --file /duong/dan/clip_moi.mp4
   ```
   Engine tự copy file vào đúng slot, cập nhật `storyboard.json`, **chỉ render lại đúng 1 cảnh `s02`**, giữ nguyên cache toàn bộ các cảnh còn lại và ghép nối tức thì ra file MP4 mới!

### Cách B — Người dùng tự chép đè file trong thư mục `assets/` rồi bấm `rerender_fast`
- Chép đè ảnh/clip mới vào đúng đường dẫn ghi trong `ASSETS.md` (ví dụ `assets/media/s05_hero.png`, hoặc đổi đuôi sang `assets/media/s02_bg.mp4` cùng tên gốc).
- Bấm đúp `rerender_fast.bat` (hoặc chạy `finpath_engine.py <PROJ> patch`).
- Engine tự tính lại SHA-256 từng file, phát hiện chính xác cảnh nào vừa đổi file và chỉ render lại đúng cảnh đó!

### Cách C — Sửa chữ, số liệu, con dấu hoặc nền của riêng 1 cảnh (`replace --scene`)
```bash
<PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> replace --scene s04 --set 'headline=XUẤT KHẨU BÙNG NỔ' --set 'source=Hải quan 2026'
```

### Cách D — Đổi giọng đọc hoặc nhạc nền (0 cảnh video phải render lại!)
```bash
<PY> skills-v2/finpath-editorial-9x16/scripts/finpath_engine.py <PROJ> patch --voice assets/vo_moi.wav --music assets/nhac_moi.mp3
```
Toàn bộ các cảnh video được tái sử dụng 100% từ cache; chỉ trộn lại audio −14 LUFS và ghép trong ~2 giây!

---

## 6. Yêu cầu môi trường
- Python 3.10+ kèm `pillow` và `numpy` (`pip install pillow numpy`)
- `ffmpeg` và `ffprobe` trong `PATH`
- Font Việt hoá đã có sẵn trong repo tại `skills-v2/_shared/fonts/` (`BeVietnamPro-*`, `IBMPlexMono-*`, `BarlowCondensed-*`, `Inter.ttf`)
- Ví dụ chạy mẫu hoàn chỉnh: `examples/fdi-vietnam-showcase/`
