---
name: explained-investigative
description: Phóng sự điều tra dọc 9:16 (v2 Data-Driven: 6 bảng màu, 10 layout điều tra chống lặp 100+ video, Polaroid nối dây đỏ có ghim, tháp so sánh tỷ lệ thật, hồ sơ đóng mộc, phụ đề Karaoke).
---

# explained-investigative (v2 — Data-Driven · Chống lặp 100+ video)

Dọc **9:16 (1080×1920, 30 fps)**. Không dùng template HTML 5-beat tĩnh; luôn dựng qua **`engine/build_investigative.py`** để 100 video cùng prompt đều khác nhau về bảng màu và cấu trúc beat.

## Quy trình bắt buộc (v2)
1. **Lập kế hoạch chống lặp (`plan`)**:
   ```powershell
   python skills-v2/explained-investigative/engine/build_investigative.py plan --intents hook,compare,evidence,doc,outro --seed <slug> --json
   ```
2. **Luật hiển thị**:
   - Không vẽ đường đứt lơ lửng không nối 2 vật thể.
   - Không vẽ khối hóa đơn đỏ (`.receipt`) trang trí vô nghĩa ở cảnh kết; dùng `outro.verdict-board` hoặc `outro.case-summary`.
3. **Biên dịch, Lint, Render, Đóng gói & QA**:
   ```powershell
   python skills-v2/explained-investigative/engine/build_investigative.py build <thư-mục-dự-án>
   ```
   Sau đó `npx hyperframes lint` (0 lỗi) → `render` → `package_output.py` → `qa_video.py`.
