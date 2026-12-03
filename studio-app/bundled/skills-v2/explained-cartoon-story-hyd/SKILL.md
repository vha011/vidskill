---
name: explained-cartoon-story-hyd
description: Phiên bản Data-Driven v3.5 (80 Bối cảnh + 30 Asset/Props mix tự do + 6 Atmosphere + 1-click run_hyd.py) tối ưu cho model Hydrogen. Chống lặp 100%, mỗi video là 1 thế giới hình ảnh riêng, tự động đóng gói trọn bộ vào thư mục riêng output/<slug>/.
---

# explained-cartoon-story-hyd (v3.5 · 80 Bối Cảnh + Mix Asset · 16:9 · 1920×1080)

> **LUẬT BẮT BUỘC KHI DÙNG PRESET NÀY:**
> 1. **KHÔNG lặp bối cảnh:** Mỗi cảnh kể chuyện **ƯU TIÊN dùng `"type": "studio-scene"`** để chọn đúng bối cảnh khớp chủ đề trong kho **80 bối cảnh** bên dưới + **mix thêm 1–3 `"props"`** + **`"atmosphere"`** (hoặc dùng `"bg_image": "assets/img/..."` chèn ảnh thật).
> 2. **CẤM kể chuyện kiểu đọc báo liệt kê** (*"Vấn đề thứ nhất là...", "Vấn đề thứ hai là...", "Tóm lại..."*). Phải viết câu ngắn **≤ 14 từ**, mở bằng nghịch lý/câu hỏi gây tò mò, có nhân vật đối thoại cameo (đa giọng), nhịp nghỉ nhanh `0.38s / 0.68s`.
> 3. **CHẠY ĐÚNG 1 LỆNH `run_hyd.py <slug>`:** Tuyệt đối không chạy rời để tránh quên đóng gói vào thư mục riêng `<ROOT>\output\<slug>\`.

---

## 1. Cách dùng `"type": "studio-scene"` (trộn 80 Bối cảnh × 30 Props × 6 Atmosphere)
```json
{
  "type": "studio-scene",
  "bg": "refinery-night",
  "atmosphere": "smoke",
  "camera": "pan-right",
  "props": [
    { "id": "oil-barrel", "x": 1460, "y": 790, "scale": 1.2 },
    { "id": "warning-sign", "x": 1660, "y": 790, "scale": 0.9 }
  ],
  "left": { "cast": "ceo", "expr": "smug" },
  "right": { "cast": "trader", "flip": true, "expr": "shocked" },
  "tag_title": "NHÀ MÁY LỌC DẦU",
  "tag_sub": "CÔNG SUẤT 171K THÙNG/NGÀY",
  "hud_label": "VỐN MỞ RỘNG",
  "hud_value": "$1.5 TỶ",
  "beats": [
    { "text": "Lời thoại ngắn dưới 14 từ.", "voice": "Adam", "pause": 0.28, "focus": "left", "bubble": "“Lời trên bong bóng”" }
  ]
}
```
*(Nếu dùng 1 nhân vật ở giữa thì dùng `"char": {"cast": "..."}`; nếu muốn ảnh thật thì thêm `"bg_image": "assets/img/anh1.jpg"`).*

---

## 2. Kho 80 Bối cảnh (`"bg"`) — Chia 8 nhóm × 10 cảnh
1. **Công nghiệp & Năng lượng (10):** `refinery-day`, `refinery-night`, `offshore-rig`, `seaport-cranes`, `container-ship`, `power-plant`, `solar-farm`, `wind-turbines`, `factory-assembly`, `construction-site`.
2. **Tài chính & Doanh nghiệp (10):** `wallstreet-floor`, `bank-vault`, `boardroom-glass`, `office-ceo`, `office-open`, `office-night`, `startup-garage`, `stock-ticker-wall`, `crypto-mining`, `warehouse-boxes`.
3. **Chính trị & Quyền lực (10):** `whitehouse-ext`, `oval-office`, `capitol-hall`, `courtroom`, `un-assembly`, `press-conference`, `kremlin-night`, `beijing-hall`, `embassy-gate`, `war-room`.
4. **Công nghệ, AI & Khoa học (10):** `server-room`, `chip-cleanroom`, `ai-lab`, `rocket-launchpad`, `space-mars`, `mission-control`, `cyber-darkweb`, `smartphone-store`, `ev-showroom`, `robotics-lab`.
5. **Đời sống, Phố xá & Thương mại (10):** `city-skyline-day`, `city-skyline-night`, `street-shops`, `shopping-mall`, `coffee-shop`, `restaurant-vip`, `hotel-rain`, `airport-terminal`, `airplane-cabin`, `highway-traffic`.
6. **Truyền thông & Điều tra (10):** `tv-newsroom`, `podcast-studio`, `corkboard-intel`, `archive-library`, `police-interrog`, `cctv-control`, `newspaper-press`, `blueprint-desk`, `paper-grid`, `black-stage`.
7. **Địa lý, Thiên nhiên & Vận tải (10):** `world-map-dark`, `world-map-paper`, `vietnam-coast`, `strait-shipping`, `oil-pipeline`, `mountain-border`, `arctic-ice`, `bridge-city`, `train-station`, `cargo-yard`.
8. **Sự kiện, Lịch sử & Ẩn dụ (10):** `stage-keynote`, `red-carpet`, `protest-crowd`, `ghost-town`, `gold-reserve`, `chessboard-power`, `clockwork-time`, `scale-arena`, `spotlight-void`, `fire-crisis`.

### 30 Asset/Props mix tự do (`"props"`)
`oil-barrel`, `coin-gold`, `money-stack`, `briefcase`, `laptop`, `server-rack`, `shipping-container`, `rocket-model`, `ai-chip`, `warning-sign`, `cctv-cam`, `megaphone`, `gavel`, `contract-doc`, `receipt-long`, `trophy`, `globe`, `radar-dish`, `drone`, `gold-bar`, `ev-car`, `tanker-truck`, `fire-flame`, `chart-up`, `chart-down`, `stamp-approved`, `stamp-rejected`, `microscope`, `medicine-bottle`, `crane-hook`.

### 6 Lớp thời tiết / ánh sáng (`"atmosphere"`)
`clear` | `night` | `sunset` | `rain` | `smoke` | `alert-red`.

---

## 3. Các cảnh đồ họa xen kẽ (phối hợp cùng `studio-scene` để đổi nhịp!)
* `split-vs` (chia đôi 2 phe + `VS`), `map-route` (bản đồ 3 ghim nối tuyến), `scale-balance` (cân tiểu ly nghiêng), `breaking-news` (bản tin `LIVE`), `podcast-studio` (phòng thu `ON AIR`), `stage-podium` (sân khấu họp báo), `timeline-strip` (dòng thời gian 3–4 mốc năm), `paper-chart` (biểu đồ 2 cột), `corkboard` (hồ sơ tùy chỉnh `caption`/`evidence_title`), `black-card` (màn đen punchline).
* **5 Visual Themes (`"theme"`):** `midnight-thriller`, `editorial-warm`, `wallstreet-neon`, `daylight-satire`, `geopolitics-slate`.

## 4. Kho nhân vật Caricature dựng sẵn (`"cast"`) & Hành động di chuyển (`"action"`)
* **15 Chính trị gia:** `trump`, `biden`, `obama`, `putin`, `xi`, `kim`, `zelensky`, `macron`, `netanyahu`, `modi`, `melania`, `kamala`, `elon`, `vance`, `merkel`.
* **Công nghệ & Phổ thông:** `jensen`, `trader`, `ceo`, `politician`, `security`, `robot`.
* **5 Biểu cảm (`expr`):** `neutral` | `happy` | `smug` | `shocked` | `angry`.
* **8 Hành động di chuyển (`"action"` — BẮT BUỘC dùng trong các cảnh kể chuyện để nhân vật sống động, không đứng đơ!):**
  * `walk-in-left` / `walk-in-right`: đi bộ từ ngoài mép vào khung hình (đánh chân + vung tay + nhún thân).
  * `walk-across`: đi bộ băng ngang màn hình.
  * `pace`: **đi qua đi lại** suy nghĩ / sốt ruột (tự quay đầu lật hướng giữa chừng).
  * `run-across`: chạy nước rút ngang màn hình (người nghiêng về trước, chân đánh nhanh).
  * `run-back`: **chạy tới rồi giật mình quay đầu chạy ngược lại** (cực hợp cảnh hoảng loạn / sập giá / phát hiện biến cố!).
  * `jump-shock`: giật nảy lên khỏi mặt đất khi nghe tin sốc.
  * `idle-sway` (mặc định): nhún thở nhẹ.
  * *Ví dụ:* `{"cast": "trader", "expr": "shocked", "action": "run-back"}` hoặc `{"cast": "elon", "action": "pace"}`.

---

## 5. Chạy trọn gói bằng 1 LỆNH DUY NHẤT (`run_hyd.py`)
1. Tạo thư mục dự án `<ROOT>\herk-edit-kit\video-projects\<slug>` (copy `assets/gsap.min.js`, `assets/fonts/*.ttf`, `assets/*.wav`, `meta.json`, `hyperframes.json`) và viết `storyboard.json`.
2. Chạy đúng 1 lệnh:
   ```powershell
   & "<ROOT>\VieNeu-TTS\.venv\Scripts\python.exe" skills-v2\explained-cartoon-story-hyd\engine\run_hyd.py <slug>
   ```
   Script tự động làm đủ 7 bước (giọng đa nhân vật → nhạc 4 hồi → biên dịch HTML → lint 0 lỗi → render thẳng vào `<ROOT>\output\<slug>\<slug>.mp4` → ảnh QA 2×2 → đóng gói trọn bộ file liên quan + `rerender.bat` vào `<ROOT>\output\<slug>\`).
