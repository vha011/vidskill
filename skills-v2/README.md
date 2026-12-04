# skills-v2 — bộ skill làm video cho Gemini Flash

Bản cũ (`SKILL.md`, `setup_all.bat`, `README.zip`) giữ nguyên ở thư mục gốc. Bộ mới nằm hoàn toàn trong thư mục này.

## Chọn skill

| Loại video | Skill | Video mẫu | Trạng thái |
|---|---|---|---|
| Giải thích cắt dán báo chí kiểu Vox, ngang 16:9 (khuyên dùng) | `explained-vox-cards/` | `elon-vox.mp4` | Đầy đủ (114 card, chống lặp) |
| Địa chính trị / quốc gia trên bản đồ | `explained-geo-map/` | `cang-bien-viet-nam.mp4` | Đầy đủ |
| Phân tích số liệu tài chính doanh nghiệp | `explained-data-finance/` | `pnj-khung-hoang-tai-chinh.mp4` | Đầy đủ |
| Điều tra vụ việc có hợp đồng/tiền/tòa án | `explained-investigative/` | `gdp-viet-nam-2026.mp4` | Đầy đủ |
| Lịch sử kinh tế / chính sách theo năm | `explained-fdi-timeline/` | `fdi-my-vn-2027.mp4` | Đầy đủ |
| Điều tra kinh doanh một chuỗi/thị trường | `explained-gym-business/` | `california-vo-tran.mp4` | Đầy đủ |
| Hoạt hình 2D Caricature kể chuyện (tối ưu Hydrogen) | `explained-cartoon-story-hyd/` | `elon-cartoon-hyd.mp4` | Đầy đủ (80 bối cảnh, đa giọng) |
| Hoạt hình hài hước OverSimplified Chibi | `explained-oversimplified-chibi/` | `usa-meat-demo.mp4` | Đầy đủ (18 ngành nghề) |
| Phim tài liệu bảng chứng cứ AI Geek | `aigeek-documentary/` | `demo-aigeek-sarajevo.mp4` | Đầy đủ |
| Bản vẽ kỹ thuật Blueprint & Radar CRT | `aigeek-blueprint/` | *(ví dụ `examples/us-warships-korea/`)* | Đầy đủ (viết nội dung theo cảnh, 32 bố cục + cấu trúc/chuyển cảnh/giao diện luân phiên chống trùng) |
| Dựng người nói quay thật (ngang 16:9 & dọc 9:16) | `talking-head-edit/` | `taylor-swift-stories-2m.mp4`, `taylor-swift-stories-tiktok.mp4` | Đầy đủ |
| Review bán đất / quỹ đất trên ảnh vệ tinh (điền bảng `INPUT.md` → `run_bds.py`) | `bds-review-sales/` | `bat-dong-san-review-sales.mp4` | Đầy đủ 16 cảnh, tự tìm bản đồ |
| Lịch sử / chiến dịch, ngang 16:9, nền TỐI, hồ sơ tư liệu | `explained-history-dossier/` | `elon-dossier.mp4` | Đầy đủ v3 (28 layout, 12 theme) |
| Lịch sử dài, ngang 16:9, nền GIẤY SÁNG, bản đồ + polaroid | `explained-history-chronicle/` | `elon-chronicle.mp4` | Đầy đủ (22 layout, 7 theme) |
| Motion graphics ngắn | `motion-graphics/` | chưa có | Khung hướng dẫn |
| Phim ngắn / kể chuyện (khung chung) | `cinematic-movie/` | chưa có | Khung hướng dẫn |
| Hoạt hình 3D kể chuyện dài, nhân vật do AI tạo | `animated-story-ai/` | `mario-animation-ai.mp4` (68 s mở đầu) | Quy trình + sổ nhân vật + kịch bản/shot; ghép bằng HyperFrames đã kiểm |
| Quảng bá thành phố / điểm đến / thương hiệu kiểu "MORE …", ngang 16:9 | `promo-city-montage/` | `vibrant-hcmc.mp4` (60 s) | Engine data-driven: `storyboard.json` → 1 lệnh `run_promo.py`; đã render thử 67 s, lint 0 lỗi |
| Hoạt hình 2D Stickman đối thoại hài đa bối cảnh, dọc 9:16 (cắt cảnh 2–4 phòng, banner hook + karaoke) | `stickman-split-comedy/` | *(ví dụ `examples/late-night-call/`)* | Đầy đủ (12 phòng chuẩn tiếp xúc ghế/bàn, 24 đồ vật, 18 theme màu, 8 transition, 8 gói camera — kiểm chứng 100/100 video không trùng) |
| Kể chuyện hành trình bản đồ minh hoạ dọc 9:16 (camera lia mượt, xe chạy tuyến, sticker chibi viền trắng, mascot góc màn hình) | `illustrated-geo-route/` | *(ví dụ `examples/cho-dem-binh-dien/`)* | Đầy đủ (10 bản đồ vùng, 8 phương tiện, 8 mascot, 20 sticker, 18 theme màu, 8 transition, 8 kiểu camera — kiểm chứng 100/100 video không trùng) |
| Hoạt hình 2D Stickman một sân khấu rộng lia camera ngang (whip-pan 24 fps, tiêu đề vệt cọ meme, hành động bỏ đi chốt hài), dọc 9:16 | `stickman-stage-pan/` | *(ví dụ `examples/dating-2026/`)* | Đầy đủ (32 địa điểm sân khấu, 20 đồ bàn + 16 đồ cầm tay, 18 theme màu, 8 kiểu lia camera, 8 góc máy — kiểm chứng 100/100 video không trùng) |
| Biên tập phân tích tài chính – kinh tế – điều tra dọc 9:16 chuẩn 4 video mẫu Finpath (nhịp nhanh, motion blur, 6 style × 14 combo màu, thay 1 asset render lại siêu nhanh) | `finpath-editorial-9x16/` | *(ví dụ `examples/fdi-vietnam-showcase/` & `examples/style-gallery/`)* | Đầy đủ (14 loại cảnh, 6 phong cách đồ hoạ × 14 combo màu gồm cả nền giấy sáng, 18 sticker viền trắng, nhạc + SFX −14 LUFS, cache từng cảnh theo SHA-256 cho phép `replace`/`patch`/`theme` siêu nhanh) |

Gemini đọc theo thứ tự: `_shared/PIPELINE.md` → `<skill>/SKILL.md` → mở `<skill>/template/index.html` và `<skill>/reference/*.jpg`. Làm theo template, không tự thiết kế lại.

## Cấu trúc

```
skills-v2/
  _shared/PIPELINE.md         8 bước, luật HyperFrames, bảng SFX, checklist QA, lỗi hay gặp
  _shared/scripts/new-project.sh   tạo dự án từ template
  _shared/fonts, audio, gsap.min.js
  _shared/gemini-preset-review/    đánh giá 4 preset Gemini dựng (REVIEW.md + ảnh snapshot)
  <skill>/SKILL.md, template/index.html, reference/
```

## Đã kiểm chứng
- 5 template: `hyperframes lint` 0 lỗi (1 cảnh báo `timeline_track_too_dense`, chấp nhận được), `snapshot` đã xem từng khung (`reference/template-snapshot.jpg`).
- Render thật: `explained-data-finance` (28 s) và `explained-fdi-timeline` (30 s), 1080×1920, có audio.
- 4 preset Gemini trong README.zip (bản cập nhật): lint sạch nhưng lệch phong cách so với video mẫu → xem `_shared/gemini-preset-review/REVIEW.md`.
