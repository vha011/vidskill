# INPUT — talking-head-edit

Preset dựng video người nói quay thật (16:9 / 9:16 hoặc cả hai) bằng `engine/build_talking_head.py`.

## File đầu vào cần đặt trong dự án
1. `assets/raw.mp4` — Video người nói quay gốc (không ghi đè).
2. `edit_plan.json` — Kế hoạch dựng 8 loại cảnh (`hook`, `split`, `stat`, `broll`, `floating_card`, `flowchart`, `word_swap`, `punch`). Mẫu chuẩn tại `skills-v2/talking-head-edit/examples/edit_plan.example.json`.

## Thiết lập nhanh
- **Khung hình (`aspect`):** `9:16` | `16:9` | `both`
- **Ngôn ngữ chép lời:** `vi` (hoặc `en`)
- **Phụ đề (`captions`):** `auto` (9:16 karaoke, 16:9 theo dòng)
- **Từ khóa nhấn màu (`emphasis`):** `{"từ sai": "red", "khái niệm": "teal", "kết quả": "green"}`
