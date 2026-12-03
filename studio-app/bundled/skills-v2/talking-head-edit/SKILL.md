# talking-head-edit — dựng video người nói (quay thật / phỏng vấn) bản Data-Driven

Dùng khi người dùng **có video người nói** (tự quay, podcast, phỏng vấn YouTube) và muốn ra video hoàn thiện có chiều sâu biên tập: bỏ khoảng lặng, cắt câu vấp, phụ đề tiếng Việt, **ảnh minh họa Ken Burns**, **split-screen động**, **full-screen Aurora Glass stat/B-roll**, **sơ đồ vẽ trực tiếp**, **đảo chữ Kinetic Typography** và SFX.

Xuất được **ngang 16:9** (`1920×1080`, YouTube), **dọc 9:16** (`1080×1920`, TikTok/Reels/Shorts) hoặc **cả hai từ cùng một `edit_plan.json`**, bất kể anh quay ngang hay quay dọc bằng điện thoại.

## Đổi dịch vụ trả phí sang 100% Local
| Bước | Herk gốc | Ở đây |
|---|---|---|
| Chép lời từng từ | ElevenLabs Scribe | `python skills-v2/_shared/scripts/transcribe_vi.py <video> --lang vi|en --model small` |
| Ảnh minh họa / B-roll | Kie.ai | Ảnh AI (`image-generator` / `muse.py`) + ảnh tư liệu tự do (`fetch_assets.py`) |
| Biên dịch HyperFrames | Tự viết tay HTML/GSAP | **`engine/build_talking_head.py`** (Data-Driven, 0 lỗi lint, chống đè chữ/cắt mặt) |
| Đổi khung 16:9 ↔ 9:16 | Tự crop tĩnh | **`engine/reframe.py`** (tự dò cắt cảnh, bám khuôn mặt, nền mờ cho video dọc) |

---

## Hỏi trước khi làm
Nếu người dùng chưa nói rõ thì hỏi đúng một câu: **"Anh muốn bản dọc 9:16, ngang 16:9, hay cả hai?"** (mặc định: quay dọc → 9:16, quay ngang → 16:9). Không cần hỏi họ quay ngang hay dọc: `reframe.py` tự nhận ra, kể cả video điện thoại có metadata xoay.

## Ma trận khung hình
| Video gốc | Muốn 16:9 | Muốn 9:16 |
|---|---|---|
| **Quay ngang** | Dùng thẳng `edited-clean.mp4` | `reframe.py --target 9:16` → cắt dọc bám mặt từng cú máy |
| **Quay dọc** (điện thoại) | `reframe.py --target 16:9` → người ở giữa + nền mờ hai bên (`--fit crop` nếu muốn cận mặt) | `reframe.py --target 9:16` → chỉ chuẩn hóa 1080×1920, 30 fps |

`reframe.py` xuất `edited-16x9.mp4` / `edited-9x16.mp4` cạnh `edited-clean.mp4`; trình biên dịch tự lấy đúng file theo khung (ưu tiên `edited-<khung>.mp4`, không có thì dùng `edited-clean.mp4`) và **cảnh báo nếu video sai hướng** so với khung.

---

## Quy trình chuẩn (mọi model AI đều chạy được tương đương)

### Bước 1 — Chuẩn bị video
Tạo `<ROOT>/herk-edit-kit/video-projects/<slug>/assets/`, lưu video gốc tại `assets/raw.mp4` (không ghi đè file này).

### Bước 2 — Chép lời, cắt khoảng lặng & lọc câu vấp
1. Chép lời video gốc (chạy ở thư mục repo này):
   ```bash
   <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/_shared/scripts/transcribe_vi.py <project>/assets/raw.mp4 --lang vi --model small
   ```
   *(Video tiếng Anh dùng `--lang en`.)*
2. Cắt khoảng lặng (chạy trong `<ROOT>/herk-edit-kit`):
   ```bash
   node .agents/skills/cut-silences/scripts/cut-silences.mjs video-projects/<slug>/assets/raw.json --video video-projects/<slug>/assets/raw.mp4 --out-dir video-projects/<slug>/assets --output video-projects/<slug>/assets/edited-silenced.mp4 --apply
   ```
3. Tìm & áp dụng cắt câu vấp / cắt rút gọn:
   ```bash
   node .agents/skills/cut-mistakes/scripts/find-cut-candidates.mjs video-projects/<slug>/assets/raw.silence-transcript.json --out-dir video-projects/<slug>/assets
   # Ghi approved-cuts.json rồi chạy:
   node .agents/skills/cut-mistakes/scripts/apply-cuts.mjs video-projects/<slug>/assets/raw.silence-transcript.json --cuts video-projects/<slug>/assets/approved-cuts.json --video video-projects/<slug>/assets/edited-silenced.mp4 --output video-projects/<slug>/assets/edited-clean.mp4 --out-dir video-projects/<slug>/assets --apply
   ```
4. **Lấy transcript đã khớp bản cắt** từ bước 3: `assets/raw.mistakes-transcript.json` (không cắt câu vấp thì dùng `assets/raw.silence-transcript.json`). Thời điểm từng từ được tính từ đúng danh sách cắt nên chính xác hơn chép lời lại. Chỉ chép lời lại bằng `transcribe_vi.py` khi anh tự cắt bằng công cụ khác.

**Luật cắt của herk (bắt buộc):** chỉ cắt *giữa các cụm nói một hơi*, không cắt bên trong cụm. Từ đệm chạy liền sang từ sau thì giữ lại, vì cắt nó sẽ làm méo từ bên cạnh. Giữ nhịp ngừng tự nhiên (sau dấu phẩy, sau "Thứ nhất,"). Không tăng tốc giọng. Với mỗi câu bị nói lại, giữ lần nói sạch cuối cùng.

### Bước 3 — Đổi khung theo ma trận ở trên (chỉ chạy dòng cần)
```bash
# quay ngang -> bản dọc
<python> skills-v2/talking-head-edit/engine/reframe.py <project>/assets/edited-clean.mp4 <project>/assets/edited-9x16.mp4 --target 9:16
# quay dọc -> bản ngang (nền mờ; thêm --fit crop nếu muốn cận mặt)
<python> skills-v2/talking-head-edit/engine/reframe.py <project>/assets/edited-clean.mp4 <project>/assets/edited-16x9.mp4 --target 16:9
# quay dọc -> bản dọc (chuẩn hóa 1080x1920 30 fps)
<python> skills-v2/talking-head-edit/engine/reframe.py <project>/assets/edited-clean.mp4 <project>/assets/edited-9x16.mp4 --target 9:16
```
- Dò cắt cảnh bằng `gt(scene,0.28)`, mỗi cú máy lấy 3 khung dò khuôn mặt rồi bám theo. Cần `pip install "opencv-python-headless<5"` (OpenCV 5 đã bỏ bộ dò mặt Haar); không có thì tự lùi về phân loại cận/toàn cảnh/thẻ chữ theo độ sáng.
- Xem trước không encode: thêm `--dry-run`. Chỉnh tay từng đoạn: `--overrides shots.json` (`[[start, end, crop_x hoặc crop_y], ...]`).
- `reframe_9x16.py` cũ vẫn chạy được (= `reframe.py --target 9:16`).

### Bước 4 — Lên câu chuyện, chuẩn bị B-roll & viết `edit_plan.json`
**Viết câu chuyện trước khi chọn hình** (theo `short-form-edit` của herk): hook → bằng chứng → từng ý → điểm chốt → kêu gọi. Cổng đầu tiên: *"Trong 3 giây đầu, người xem đã có lý do rõ ràng để xem hết chưa?"* Không hứa điều video không trả lời được, không bịa số liệu hay kết quả để minh họa.

**Nhịp reel 9:16 (số đo từ video mẫu của herk):**
- Thay đổi hình đầu tiên trong **~1 s** (chữ hook, split có chủ đề ở trên, hoặc `punch`), đúng vào từ có sức nặng đầu tiên.
- Mỗi lần đổi hình cách nhau **1–3 s**. Mỗi ý trong danh sách có một nhịp riêng (`pills`/`nodes` có `at` đúng lúc nói tên).
- Người nói không vắng mặt quá **3,5 s** (16:9: 6 s): cảnh toàn màn hình (`stat`, `broll`, `word_swap`) phải ngắn, xen `punch` để không quay lại cùng một khung hình.
- Tỷ lệ gợi ý: split 30–40 %, B-roll toàn màn hình 15–25 %, punch-in 5–15 %, người nói ~45 %.

**B-roll: video động luôn hơn ảnh tĩnh.** Ưu tiên (1) cảnh quay thật của thứ được nhắc tới, (2) quay màn hình thật phóng vào đúng chỗ, (3) giao diện mô phỏng có ghi "ví dụ", (4) clip AI của Muse (`muse.py batch` → `assets/video/`, ẩn dụ cụ thể, dùng 2–3 s đầu liền mạch). Ảnh tĩnh + zoom không được tính là B-roll; trình biên dịch sẽ cảnh báo. Mỗi cảnh B-roll chỉ dùng một lần trong một video (dùng lại giữa bản 16:9 và 9:16 thì được).

**8 mẫu cảnh** (`type`):
  1. `hook`: Tiêu đề mở đầu + thanh sáng. 16:9 mặc định góc dưới-trái, `"position": "right"` để né người đứng bên trái.
  2. `split`: Chia khung động (**Trái/Phải** ở 16:9; **Trên 760px / video đẩy xuống** ở 9:16, phụ đề tự nhảy lên đường nối) + `pills` / `steps` / `badges` / `number` / `quote`.
  3. `stat`: Toàn màn hình số liệu lớn + tối đa 3 thẻ.
  4. `broll`: Toàn màn hình clip/ảnh + hộp chú thích.
  5. `floating_card`: Thẻ nổi nghiêng nhẹ. 16:9 mặc định góc trên-phải (`"position": "left"` để né người bên phải); 9:16 nằm dưới mặt, trên phụ đề.
  6. `flowchart`: Sơ đồ 3–4 bước theo mạch nói (nút cuối `highlight: true`).
  7. `word_swap`: Cao trào đảo chữ.
  8. `punch`: Cắt cứng phóng to người nói (`"scale": 1.15–1.3`, `"focus": [x, y]` = tâm mặt theo tỉ lệ khung, mặc định giữa, mắt ở 36 %), dài 0,6–2 s, không SFX. Dùng để nhấn ý và đổi nhịp; không chồng với `split`/`flowchart`.
- `split`, `broll`, `floating_card` nhận `"video": "assets/video/01_x.mp4"` (clip tự chạy, `"video_from": 2.0` để bỏ đoạn đầu) hoặc `"image"`.
- SFX: mặc định xoay vòng whoosh/click, không dùng whoosh ở mọi lần chuyển. `"sfx": "none"` để tắt; nên để vài lần chuyển không có âm.
- Mẫu đầy đủ: `skills-v2/talking-head-edit/examples/edit_plan.example.json`.

**Các trường cấp gốc**
| Trường | Ý nghĩa |
|---|---|
| `aspect` | `"16:9"`, `"9:16"` hoặc `"both"` (ghi đè được bằng `--aspect`) |
| `words` | Transcript từng từ khớp bản cắt (`assets/raw.mistakes-transcript.json`) → tự chia phụ đề cho từng khung |
| `emphasis` | Tô màu từ khóa trong phụ đề: `{"sai": "red", "AI": "teal", "miễn phí": "green"}` (đỏ = cách sai/mất mát, teal = khái niệm, xanh lá = hành động/kết quả; tô 25–45 % cụm là đủ) |
| `subs` | (Tùy chọn, khi không có `words`) `[[start, end, "câu"], ...]` |
| `captions` | `auto` (mặc định: 9:16 karaoke, 16:9 theo dòng) · `karaoke` · `line` · `none` |
| `audio` | Bỏ trống: dùng `assets/mix.wav` nếu có (Bước 4b), không thì dùng tiếng của video |
| `duration` | Bỏ trống thì lấy đúng thời lượng video |
| `video` | Bỏ trống để tự chọn `edited-<khung>.mp4`; chỉ ghi khi dùng tên file khác |

**Một plan cho hai khung:** mọi scene (và cấp gốc) có thể chứa khối `"16:9": {...}` / `"9:16": {...}` để đổi riêng chữ, ảnh, thời điểm, vị trí cho khung đó; thêm `"only": "9:16"` (hoặc `"16:9"`) để cảnh chỉ xuất hiện ở một khung. Ví dụ tiêu đề split dài cần xuống dòng ở bản dọc:
```json
{ "type": "split", "title": "Không Có Công Thức Cố Định", "9:16": { "title": "Không Có\nCông Thức Cố Định" }, ... }
```

**Phụ đề:** bản 9:16 là karaoke 1–3 từ một cụm, ngắt theo cụm nói (sáng Lime `#CBF73E`, phóng `1.18×` đúng lúc nói). Cụm hiện trước tiếng 2 khung hình và đổi cứng, không nảy. Hộp tối viền sáng mảnh để không chìm trên nền tối. Phụ đề nằm trong vùng an toàn TikTok (`bottom: 290px`, né cột icon bên phải) và nhảy lên đường nối khi có split. Bản 16:9 là phụ đề theo câu ≤ 58 ký tự ở chân khung.

### Bước 4b — Nhạc nền (tùy chọn, nên có)
```bash
<python> skills-v2/talking-head-edit/engine/mix_talking_head.py <project> --words assets/raw.mistakes-transcript.json [--mood upbeat] [--music build=D:\nhac\bai.mp3]
```
Lệnh này tách giọng từ `edited-clean.mp4`, trộn nhạc CC BY theo 4 hồi bằng `mix_audio.py`: nhạc thấp hơn giọng 11 dB (`--gap`, herk dùng 9–14 dB), tự hạ dưới lời nói, chuẩn −14 LUFS. Kết quả là `assets/mix.wav` kèm `music_credits.txt`, trình biên dịch tự dùng. Video dạng "raw reel" (chỉ cắt, không nhạc) thì bỏ qua bước này.

### Bước 5 — Biên dịch, Lint, Render & Đóng gói
1. Biên dịch (tự copy font tiếng Việt, SFX, `gsap.min.js`). Lệnh in **[CẢNH BÁO]** khi: cảnh chồng thời gian, thiếu ảnh/clip, video sai hướng, người nói vắng quá lâu, hook đến muộn hơn 1 s, quá lâu không đổi hình, hoặc B-roll chỉ là ảnh tĩnh:
   ```bash
   <python> skills-v2/talking-head-edit/engine/build_talking_head.py <project> <project>/edit_plan.json --aspect 16:9|9:16|both
   ```
   - Một khung: ghi thẳng vào `<project>/`.
   - `both`: tạo **2 dự án anh em** `video-projects/<slug>-16x9/` và `video-projects/<slug>-9x16/` (video & ảnh được hard-link từ `<slug>/assets`, không tốn thêm dung lượng). Sửa plan rồi chạy lại lệnh là cập nhật cả hai.
2. Lint (phải đạt **0 errors, 0 warnings**) và render từng dự án (nếu ổ C đầy, đặt `$env:TEMP = "<ROOT>\_tmp"`):
   ```bash
   cd <ROOT>/herk-edit-kit
   npx.cmd hyperframes lint video-projects/<slug>-9x16
   npx.cmd hyperframes render video-projects/<slug>-9x16 --output ../output/<slug>-9x16/<slug>-9x16.mp4
   npx.cmd hyperframes lint video-projects/<slug>-16x9
   npx.cmd hyperframes render video-projects/<slug>-16x9 --output ../output/<slug>-16x9/<slug>-16x9.mp4
   ```
   Kiểm tra nhanh trước khi render: `npx.cmd hyperframes snapshot video-projects/<slug>-9x16 --review` (ảnh đầu + giữa mỗi cảnh, dải khung quanh mỗi lần cắt, bản cỡ điện thoại).
3. **Kiểm tra như herk** cho **mỗi** bản trước khi giao:
   - 2,5 s đầu, xem từng khung: không có gì che miệng hay mặt; chữ hook đọc được khi tắt tiếng.
   - Dải khung quanh mọi lần cắt/chuyển cảnh: không lóe khung trống, phụ đề không nằm sai cảnh.
   - Khớp môi: so vài khung ở lần cắt với video gốc.
   - Độ to: `ffmpeg -i <mp4> -af ebur128=peak=true -f null -` → khoảng −14 LUFS, đỉnh ≤ −1,5 dBTP, đo trên file giao.
   - Chép lời lại file cuối rồi so các từ quanh chỗ cắt, để chắc không có từ bị cụt.
   - Chạy `package_output.py <dự án> --slug <slug>-9x16` (và `-16x9`) và `qa_video.py`. Bỏ qua mục nghỉ giữa câu, vì người thật nói đã qua `cut-silences`.
   Ghi lại trong `VERIFY.md` đã kiểm tra gì và còn gì chưa kiểm được (ví dụ chưa nghe trực tiếp).

## So với `short-form-edit` của herk
| | herk `short-form-edit` | `talking-head-edit` (ở đây) |
|---|---|---|
| Cách làm | Agent mạnh tự dựng từng video bằng HTML/GSAP theo playbook | AI viết `edit_plan.json`, trình biên dịch dựng ra 0 lỗi lint, model nhẹ cũng làm được |
| Dịch vụ | ElevenLabs Scribe, Kie.ai (trả phí) | Chép lời trên máy, Muse, nhạc CC BY (miễn phí) |
| 16:9 + 9:16 | Dựng riêng từng bản | Một plan ra hai bản, tự đổi khung bám mặt |
| Độ đa dạng hình | Không giới hạn: cảnh 3D, cắt dán, quay màn hình thật | 8 mẫu cảnh có sẵn; cần thứ mới thì phải sửa trình biên dịch |
| Kiểm tra biên tập | Sổ vòng mở (`OPEN-LOOPS.json`), 3 bản mở đầu, xem lại toàn bộ | Cảnh báo nhịp tự động + danh sách kiểm tra ở trên |

Muốn chất lượng cao nhất cho một video quan trọng và có model mạnh: dùng thẳng `short-form-edit` của herk, chỉ thay dịch vụ trả phí (xem `_shared/HERK-KIT.md`). Làm nhiều video đều tay, nhanh, miễn phí: dùng skill này.

## Lưu ý
- Lệnh `node .agents/skills/...` của herk cần **FFmpeg 7+** (`-/filter_complex`); `reframe.py` và trình biên dịch chạy được với FFmpeg 6.
- Không ghi đè `assets/raw.mp4`.
- Phụ đề tiếng Việt dùng font local `BeVietnamPro`.
- Bản dọc từ video quay ngang bị cắt mất ~68% bề ngang: người nói nên đứng gần giữa khung khi quay nếu biết trước sẽ cần bản dọc.
