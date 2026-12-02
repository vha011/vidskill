---
name: stickman-split-comedy
description: >
  Hoạt hình 2D Stickman đối thoại hài đa bối cảnh dọc 9:16 (kiểu gọi điện thoại /
  cắt cảnh song song giữa 2-4 không gian, banner hook phía trên, phụ đề karaoke nổi từ).
  Tự động đa dạng hoá 100+ video không trùng lặp theo đủ 5 trục: bối cảnh, đồ vật,
  background/ánh sáng, kiểu chuyển cảnh và góc camera.
---

# Stickman Split Comedy (9:16)

Dựng video hài đối thoại stickman 2D dọc **1080×1920 (9:16, 30 fps)** theo phong cách cắt cảnh luân phiên giữa nhiều phòng (như cuộc gọi lén, đối thoại song song hai đầu dây, hiểu lầm công sở / tình cảm / gia đình).

## Quy trình 3 bước

1. **Viết `storyboard.json`** — chỉ mô tả nhân vật, câu thoại, cảm xúc và nhóm vị trí (`location: "A" / "B"`), **không cần chọn sẵn phòng hay góc máy** để hệ thống tự đa dạng hoá. Xem mẫu tại `examples/late-night-call/storyboard.json` và schema tại `references/storyboard-spec.md`.
2. **Lập kế hoạch chống trùng 100 video**:
   ```bash
   python3 skills-v2/stickman-split-comedy/scripts/split_style.py plan storyboard.json
   ```
   Lệnh đọc lịch sử `.render-history.jsonl` và chọn tổ hợp chưa dùng qua cả 5 trục:
   - **Bối cảnh (12 phòng)**: `living_room`, `bedroom`, `cafe_booth`, `office_cubicle`, `kitchen_island`, `balcony_night`, `car_interior`, `restaurant_table`, `gym_corner`, `hospital_wait`, `barbershop`, `rooftop_bar`.
   - **Đồ vật (12 đồ cầm tay + 12 đồ trang trí phòng)**: điện thoại, ly cà phê, trà sữa, ly rượu, hoa, tạ, laptop, túi mua sắm, monstera, đèn cây, mèo ngủ, biển neon...
   - **Background**: 10 bảng màu × 6 hoạ tiết tường × 4 ánh sáng thời điểm (`morning_sun`, `golden_hour`, `overcast_soft`, `night_city`) × 6 kiểu banner hook.
   - **Theme màu (18 bảng màu + `--theme`)**: `warm_sage`, `cozy_amber`, `pastel_peach`, `midnight_teal`, `nordic_cream`, `terracotta_sun`, `lavender_dusk`, `cafe_espresso`, `mint_retro`, `rose_studio`, `sunset_coral`, `matcha_latte`, `cyber_violet`, `ocean_breeze`, `honey_mustard`, `sakura_milk`, `retro_teal_pop`, `espresso_gold` (xem danh sách qua `split_style.py themes`, khoá màu qua `--theme <tên>`).
   - **Transition (8 kiểu)**: `hard_cut`, `whip_pan_h`, `whip_pan_v`, `zoom_punch`, `split_reveal`, `iris_pop`, `flash_cut`, `slide_push`.
   - **Góc camera (8 gói + 8 góc máy + lật sân khấu)**: `medium_wide`, `medium_closeup`, `tight_reaction`, `dutch_tilt_subtle`, `over_shoulder_bias`, `low_hero_angle`, `slow_push_in`, `pull_back_reveal`.
3. **Kiểm tra khung hình & render MP4**:
   ```bash
   python3 skills-v2/stickman-split-comedy/scripts/split_engine.py stills storyboard.json
   python3 skills-v2/stickman-split-comedy/scripts/split_engine.py full storyboard.json --out output.mp4
   ```
   - Nếu đã tạo giọng đọc bằng VieNeu-TTS (`voice.wav`), thêm `--voice voice.wav`. Nếu không có, engine tự tổng hợp nhạc nền sitcom + SFX chuyển cảnh.
   - Luôn đảm bảo `stills` báo `frame check: OK` trước khi render bản đầy đủ.

## Kiểm chứng chống trùng 100 video
```bash
python3 skills-v2/stickman-split-comedy/scripts/split_style.py verify --runs 100 skills-v2/stickman-split-comedy/examples/late-night-call/storyboard.json
```

## Thể loại phù hợp
- Tiểu phẩm hài đối thoại 2 đầu dây (điện thoại, gọi video, nói dối bị phát hiện).
- Tình huống công sở, gia đình, cặp đôi, bạn thân cà khịa (30 giây – 2 phút).

**Phụ thuộc:** `pillow`, `numpy`, `ffmpeg`.
