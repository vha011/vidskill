---
name: stickman-stage-pan
description: >
  Hoạt hình 2D Stickman một sân khấu rộng 2.5x, lia camera ngang qua lại giữa hai nhân vật
  ngồi đối diện (kiểu meme hẹn hò / phỏng vấn / cà phê / sitcom 9:16, 24 fps, có vệt cọ
  tiêu đề meme phía trên và hành động đứng dậy bỏ đi tạo punchline). Chống trùng 100+ video
  theo đủ 5 trục: bối cảnh, đồ vật, background, kiểu lia chuyển cảnh và góc camera.
---

# Stickman Stage Pan (9:16)

Dựng video hoạt hình meme stickman dọc **1080×1920 (9:16, 24 fps)** trên một sân khấu toàn cảnh rộng (`2600×1920`), nơi hai nhân vật ngồi đối diện nhau còn camera lia ngang (whip-pan / smooth-glide / zoom punch) qua lại giữa hai người — hỗ trợ cả pha đứng dậy bước ra khỏi khung hình để chốt hài.

## Quy trình 3 bước

1. **Viết `storyboard.json`** — mô tả câu tiêu đề meme (`header_text`), nhân vật trái/phải và chuỗi `beats` đối đáp (`focus: "left" | "right" | "both"`, cảm xúc và hành động `sit_talk`, `point_accuse`, `facepalm`, `stand_up`, `walk_out_right`...). Xem mẫu ở `examples/dating-2026/storyboard.json`.
2. **Lập kế hoạch chống trùng 100 video**:
   ```bash
   python3 skills-v2/stickman-stage-pan/scripts/stagepan_style.py plan storyboard.json
   ```
   Tự động xoay vòng qua cả 5 trục, lưu lịch sử `.render-history.jsonl`:
   - **Bối cảnh sân khấu (12 địa điểm)**: `cafe_window`, `bistro_booth`, `office_interview`, `park_bench`, `bar_counter`, `living_couch`, `library_table`, `diner_retro`, `rooftop_terrace`, `clinic_desk`, `subway_bench`, `bakery_counter`.
   - **Đồ vật (20 đồ giữa bàn + 16 đồ cầm tay)**: hoa tươi, nến, laptop, bánh ngọt, bộ trà, menu, ly cà phê đá ống hút, chai nước, trà sữa, điện thoại, ly rượu, hoa hồng...
   - **Background**: 10 bảng màu phòng × 6 khung cảnh cửa sổ (`sunny_trees`, `sunset_city`, `rainy_street`, `night_lights`, `coastal_sky`, `cherry_blossoms`) × 6 kiểu tường × 6 kiểu tiêu đề meme (`brush_black`, `torn_paper`, `chalk_ribbon`, `sticker_tape`, `bold_pill`, `handwritten_strip`).
   - **Transition lia camera (8 kiểu)**: `whip_pan_blur`, `smooth_glide`, `snappy_overshoot`, `cut_reaction`, `zoom_out_pan_in`, `pendulum_drift`, `push_punch`, `dramatic_crawl`.
   - **Góc camera (8 kiểu + lật sân khấu)**: `classic_1v1_pan`, `tight_closeup_pan`, `two_shot_opening`, `over_table_low`, `off_center_comedy`, `escalating_zoom_in`, `wide_to_tight_punch`, `deadpan_wide_hold`.
3. **Kiểm tra khung hình & render MP4**:
   ```bash
   python3 skills-v2/stickman-stage-pan/scripts/stagepan_engine.py stills storyboard.json
   python3 skills-v2/stickman-stage-pan/scripts/stagepan_engine.py full storyboard.json --out output.mp4
   ```

## Kiểm chứng chống trùng 100 video
```bash
python3 skills-v2/stickman-stage-pan/scripts/stagepan_style.py verify --runs 100 skills-v2/stickman-stage-pan/examples/dating-2026/storyboard.json
```

## Thể loại phù hợp
- Meme ngắn 15–45 giây: hẹn hò 2026, phỏng vấn xin việc, đi khám bệnh, tán gẫu quán cà phê, trả giá, chia bill, tình huống đứng dậy bỏ về.

**Phụ thuộc:** `pillow`, `numpy`, `ffmpeg`.
