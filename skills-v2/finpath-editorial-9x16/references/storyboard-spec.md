# Finpath Editorial 9:16 — Tài liệu kỹ thuật `storyboard.json`

## 1. Trường cấp gốc (Root)

| Trường | Kiểu | Mặc định | Mô tả |
|---|---|---|---|
| `slug` | string | tên thư mục | Tên định danh file đầu ra |
| `title` | string | bắt buộc | Tiêu đề video (hiện trong `ASSETS.md` và log) |
| `style` | string | `"finpath-classic"` | 1 trong 6 phong cách đồ hoạ: `finpath-classic`, `terminal-hud`, `paper-dossier`, `kinetic-brutalist`, `cinema-noir`, `clean-modern`, hoặc `"auto"` |
| `palette` | string | `"finpath-lime"` | 1 trong 14 combo màu: `finpath-lime`, `finpath-gold`, `finpath-crimson`, `finpath-cyan`, `finpath-amber`, `finpath-emerald`, `bloomberg-terminal`, `cobalt-editorial`, `cyber-violet`, `slate-copper`, `olive-dossier`, `arctic-ice`, `noir-paper` (sáng), `swiss-ivory` (sáng), hoặc `"auto"` |
| `captions` | string | `"off"` | `"off"` (chuẩn Finpath), `"subtle"` (chữ nhỏ đáy), hoặc `"karaoke"` (chạy từng từ neon) |
| `brand_text` | string | `""` | Nhãn thương hiệu nhỏ góc phải trên (để trống nếu không cần) |
| `brand_logo` | string | `""` | Đường dẫn logo PNG trong suốt góc phải trên (slot `global_logo`) |
| `music_file` | string | `""` | Đường dẫn nhạc nền riêng (để trống = engine tự sinh nhạc investigative pulse) |
| `scenes` | array | bắt buộc | Mảng các cảnh theo thứ tự phát |

## 2. Trường dùng chung trên mọi cảnh (`scenes[i]`)

| Trường | Kiểu | Mô tả |
|---|---|---|
| `id` | string | Mã cảnh (`"s01"`, `"s02"`, ...). Dùng để định danh slot và lệnh `replace` |
| `type` | string | 1 trong 14 loại cảnh dưới đây |
| `stage` | string | `"dark"`, `"satellite"`, `"kraft"`, `"kraft_split"`, `"wood"`, `"broll"` |
| `duration` | number | Thời lượng (giây). Bỏ trống sẽ tự ước lượng từ `voice_text` (~2,85 từ/giây) |
| `voice_text` | string | Lời đọc tiếng Việt của cảnh (dùng cho VieNeu-TTS và ước lượng nhịp) |
| `kicker` | string | Nhãn băng keo nghiêng phía trên tiêu đề (ngắn 2–5 từ) |
| `headline` | string | Tiêu đề chính của cảnh (tối đa ~50 ký tự để gói gọn 2–3 dòng) |
| `source` | string | Nguồn số liệu ở đáy khung hình (ví dụ `"Tổng cục Thống kê"`) |
| `mood` | string | `"normal"` hoặc `"crisis"` (chuyển nhấn sang đỏ cảnh báo & B&W) |
| `twist` | boolean | `true` = tự động ngắt nhạc nền 0,85s ngay trước cảnh này tạo cao trào |
| `camera` | string | `"push_in"`, `"pull_out"`, `"drift_right"`, `"drift_up"`, `"punch_settle"` |
| `transition_in` | string | `"whip_up"`, `"whip_down"`, `"whip_left"`, `"zoom_blur"`, `"torn_wipe"`, `"flash_hit"`, `"hard_cut"` |
| `stamp` | string | Con dấu đỏ xước mực đóng mạnh kèm rung khung (ví dụ `"HẾT HIỆU LỰC"`) |
| `stamp_at` | number | Thời điểm (giây trong cảnh) con dấu đập xuống (mặc định ~1,25s) |
| `timeline` | object | Thước thời gian trên đỉnh: `{"start_year": 2008, "end_year": 2025, "from_year": 2008, "to_year": 2018, "icon": "car", "subtitle": "..."}` |

## 3. Chi tiết 14 loại cảnh & Asset Slot tương ứng

1. **`satellite_zoom_hook`**
   - Trường: `map_region` (`vietnam`, `hcmc`, `hanoi`, `danang`, `korea`, `seoul`, `east_asia`, `southeast_asia`, `london`, `europe`, `usa`, `los_angeles`, `india_asia`, `singapore`, `world_eurasia`, hoặc `{"lat": 10.77, "lon": 106.70, "zoom": 12}`), `icon`, `big_number`, `sub_number`, `focus_x`, `focus_y`.
   - Slot thay thế: `<id>_map` (`assets/maps/<id>_map.jpg`), `<id>_hero` (`assets/media/<id>_hero.png`).
2. **`title_card_slam`**
   - Trường: `title_lines` (mảng 2–4 dòng ngắn), `highlight_line` (chỉ số dòng bọc nền neon/đỏ), `big_number`, `subtext`, `bg_query`, `bg_bw`, `bg_blur`, `bg_scrim`.
   - Slot thay thế: `<id>_bg` (`assets/media/<id>_bg.jpg` hoặc `.mp4`).
3. **`shutter_grid`**
   - Trường: `cols` (3), `rows` (4), `big_number`, `headline`, `subtext`, `tile_images` / `tile_queries`.
   - Slot thay thế: `<id>_tile1` .. `<id>_tile4` (`assets/media/<id>_tile1.jpg` ...).
4. **`geo_route_map`**
   - Trường: `map_region`, `vehicle` (`airplane`, `cargo_ship`, `car`, `truck`), `origin: {x, y, label}`, `destination: {x, y, label}`, `polaroids: [{caption, x, y, query, image}]` (tối đa 2).
   - Slot thay thế: `<id>_map`, `<id>_pol1`, `<id>_pol2`.
5. **`news_receipt`**
   - Trường: `outlet`, `date`, `news_headline` (tự động quét bút dạ quang), `news_body`, `circle_text` (tự động khoanh đỏ vẽ tay), `hero_query`.
   - Slot thay thế: `<id>_hero` (ảnh chụp minh hoạ trong bài báo).
6. **`dossier_stamp`**
   - Trường: `doc_header`, `doc_code`, `clauses: [{label, value, highlight}]` (tối đa 5), `stamp`, `stamp_at`, `stamp_tone` (`"danger"` hoặc `"positive"`).
   - Mặc định dùng nền mặt bàn gỗ `stage: "wood"`.
7. **`bar_chart`**
   - Trường: `unit`, `callout`, `bars: [{label, value, display, highlight, danger}]`.
8. **`line_chart`**
   - Trường: `unit`, `callout`, `points: [{label, value, display, note}]`.
9. **`tier_table`**
   - Trường: `callout`, `rows: [{name, price, note, highlight, danger}]` (tối đa 5).
10. **`flow_network`**
    - Trường: `nodes: [{title, sub, icon, highlight, danger}]` (2–4 nút).
11. **`stack_tower`**
    - Trường: `icon` (mặc định `"crate"`, có thể dùng `"cash_stack"`, `"gold_bar"`, `"gym_card"`), `columns: [{label, count (1..8), value, highlight}]`.
12. **`split_compare`**
    - Trường: `left: {title, value, sub, tone, icon}`, `right: {title, value, sub, tone, icon}`, `divider_badge` (`"VS"`, `"CHUYỂN DỊCH"`), `left_query`, `right_query`.
    - Slot thay thế: `<id>_left`, `<id>_right`.
13. **`sticker_collage`**
    - Trường: `icon` hoặc `hero_image`/`hero_query`, `tags` (tối đa 4 nhãn băng keo bay quanh), `big_number`, `subtext`.
    - Slot thay thế: `<id>_hero`.
14. **`kinetic_equation`**
    - Trường: `items: [{title, sub, operator ("+"/"="), icon, result}]` (hoặc bỏ `items` để dùng dạng thẻ `big_number`/`cta` đơn), `cta_badge`.

## 4. Danh sách 18 icon vector sắc nét tích hợp sẵn (`icon` / `vehicle`)
`cargo_ship`, `airplane`, `car`, `truck`, `gold_bar`, `diamond`, `cash_stack`, `dollar_coin`, `crate`, `vault`, `bank`, `factory`, `padlock`, `gavel`, `calendar`, `document`, `folder`, `gym_card`.
