# INPUT — short-form-edit (Reel / Shorts 9:16)

Preset dựng video người nói quay thật thành Reel / YouTube Short 1080×1920 bằng `engine/plan_tool.py` + `engine/build_reel.py`.

## File đầu vào cần đặt trong dự án
1. `assets/raw.mp4` — Video người nói quay gốc (không ghi đè).
2. `DESIGN.md` — Tóm tắt hook (0–3s), bằng chứng, chuỗi ý, điểm chốt.
3. `assets/shots.json` — Danh sách shot (`face`, `split`, `broll-split`, `broll`, `paper`, `zoom`) kèm `emphasis`.

## Thiết lập nhanh
- **Khung hình:** `9:16` (1080×1920, 30 fps)
- **Ngôn ngữ chép lời:** `vi` (hoặc `en`)
- **Mục tiêu 3 giây đầu:** Nêu rõ lý do người xem cần xem đến cuối.
