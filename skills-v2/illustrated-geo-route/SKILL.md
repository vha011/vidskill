---
name: illustrated-geo-route
description: >
  Kể chuyện hành trình bản đồ minh hoạ dọc 9:16 với camera lia mượt liên tục,
  phương tiện chạy dọc tuyến đường, icon sticker viền trắng dạng chibi, mascot
  dẫn chuyện góc màn hình và phụ đề karaoke tiếng Việt. Chống trùng 100+ video
  theo đủ 5 trục: bối cảnh bản đồ, đồ vật/mascot, background cartography, chuyển cảnh, góc camera.
---

# Illustrated Geo Route (9:16)

Dựng video kể chuyện địa lý / chuỗi cung ứng / kinh tế vùng dọc **1080×1920 (9:16, 30 fps)** trên một tấm bản đồ minh hoạ cỡ lớn (`2200×2800`), máy quay lia mượt liên tục theo tuyến đường, kèm sticker viền trắng, nhãn nguồn báo chí và mascot góc màn hình.

## Quy trình 3 bước

1. **Viết `storyboard.json`** — chia kịch bản thành các `beats` gắn với điểm bản đồ (`overview`, `origin`, `mid1`, `mid2`, `hub`, `dest`, `branch`, `vehicle`). Xem mẫu tại `examples/cho-dem-binh-dien/storyboard.json` và schema tại `references/storyboard-spec.md`.
2. **Lập kế hoạch chống trùng 100 video**:
   ```bash
   python3 skills-v2/illustrated-geo-route/scripts/georoute_style.py plan storyboard.json
   ```
   Tự động xoay vòng không trùng lịch sử qua cả 5 trục:
   - **Bối cảnh bản đồ**: 10 vùng bản đồ (`mekong_delta`, `red_river_delta`, `central_coast`, `southeast_hub`, `central_highlands`, `vietnam_north_south`, `malacca_trade`, `east_sea_corridor`, `archipelago_islands`, `alpine_valley_route`) × 5 kiểu đường tuyến (`glow_gold`, `dashed_emerald`, `double_cream`, `pulse_cyan`, `ink_orange`). (Có thể đặt `"lock_region"` nếu câu chuyện gắn cứng 1 vùng địa lý cụ thể, 4 trục còn lại vẫn xoay vòng chống trùng.)
   - **Đồ vật & Sticker**: 8 phương tiện chạy tuyến (`delivery_truck`, `cargo_ship`, `motorbike`, `freight_train`, `cargo_plane`, `fishing_boat`, `pickup_van`, `cold_chain_truck`), 8 mascot góc màn hình (`buffalo_nonla`, `cat_explorer`, `duck_reporter`, `owl_analyst`, `shiba_guide`, `frog_farmer`, `crane_scholar`, `turtle_historian`) và 20 icon sticker viền trắng.
   - **Background / Cartography**: 10 bảng màu bản đồ editorial × 5 nền biển × 4 chất liệu giấy × 4 kiểu thẻ nguồn (`tag_skew`, `pill_bold`, `bookmark_flag`, `stamp_box`).
   - **Theme màu bản đồ (18 bảng màu + `--theme`)**: thêm 8 bảng màu tương phản cao (`neon_atlas`, `tropical_coral`, `midnight_radar`, `sakura_kyoto`, `emerald_jungle`, `sunset_sahara`, `nordic_frost`, `golden_dynasty`). Xem qua `georoute_style.py themes` hoặc khoá bằng `--theme <tên>`.
   - **Transition (8 kiểu)**: `continuous_glide`, `swoosh_zoom_arc`, `snap_whip_blur`, `orbit_tilt_ease`, `step_hop_bounce`, `pullback_dive`, `ribbon_wipe`, `spotlight_dim`.
   - **Góc camera (8 kiểu + đổi góc mascot)**: `chase_vehicle_tight`, `overview_to_hub`, `diagonal_sweep`, `spiral_reveal`, `split_origin_dest`, `low_horizon_lead`, `zoom_pulse_callout`, `wide_corridor_drift`.
3. **Kiểm tra khung hình & render MP4**:
   ```bash
   python3 skills-v2/illustrated-geo-route/scripts/georoute_engine.py stills storyboard.json
   python3 skills-v2/illustrated-geo-route/scripts/georoute_engine.py full storyboard.json --out output.mp4
   ```

## Kiểm chứng chống trùng 100 video
```bash
python3 skills-v2/illustrated-geo-route/scripts/georoute_style.py verify --runs 100 skills-v2/illustrated-geo-route/examples/cho-dem-binh-dien/storyboard.json
```

## Thể loại phù hợp
- Chuỗi cung ứng nông sản / thủy sản, tuyến logistics, chợ đầu mối, hành trình hàng hóa qua đêm.
- Văn hóa ẩm thực vùng miền, kinh tế địa phương, du lịch đường bộ / đường biển (45 giây – 3 phút).

**Phụ thuộc:** `pillow`, `numpy`, `ffmpeg`.
