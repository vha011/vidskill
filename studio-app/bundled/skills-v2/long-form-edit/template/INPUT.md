# INPUT — long-form-edit (YouTube 16:9)

Preset dựng video người nói dài 1920×1080 bằng `short-form-edit/engine/plan_tool.py --profile long` + `build_reel.py --aspect 16:9`.

## File đầu vào cần đặt trong dự án
1. `assets/raw.mp4` — Video người nói quay gốc (không ghi đè).
2. `DESIGN.md` — Beat sheet, bảng màu & thế giới hình ảnh xuyên suốt cả video.
3. `assets/shots.json` — Danh sách shot theo nhịp video dài (3–8 s/cảnh, `face` làm chủ đạo, xen `paper`, `broll-split`, `broll`, `zoom`).

## Thiết lập nhanh
- **Khung hình:** `16:9` (1920×1080, 30 fps)
- **Hồ sơ nhịp:** `--profile long`
- **Ngôn ngữ chép lời:** `vi` (hoặc `en`)
