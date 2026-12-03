---
name: explained-cartoon-story
description: Làm video hoạt hình giải thích kể chuyện 2D Modular Cutout 16:9 (kiểu OverSimplified / South Park / Business Drama) bằng SVG Character Rig + bối cảnh 2.5D tách lớp + lồng tiếng nhân vật cameo (đa giọng VieNeu-TTS) + màn hình đen chữ trắng punchline. Dùng cho chủ đề kinh tế, công nghệ, gián điệp, doanh nhân, địa chính trị cần nhịp nhanh và hook 5 giây đầu cực cuốn.
---

# explained-cartoon-story (16:9 · 1920×1080 · 30fps)

## Nhận diện thị giác
- **Nhân vật (Modular SVG Rig):** Đầu tròn lớn có đổ bóng radial 2.5D, thân bầu dục nhỏ, tay chân que đen, viền đen dày `3.5–4px`. Lắp ghép từ cấu hình JSON (`hair`, `outfit`, `skin`, `glasses`), đổi biểu cảm (`happy`, `neutral`, `shocked`, `smug`, `worried`, `suspicious`) và khẩu hình miệng (`closed`, `smile`, `talk`, `open`) tức thì bằng GSAP.
- **Bối cảnh 2.5D tách lớp:** Mỗi cảnh tách 3 lớp (`bg-far` blur nhẹ, `mg-stage` bàn ghế + nhân vật, `fg-fx` ánh sáng glow/vignette) để đẩy parallax và zoom camera mượt.
- **Black Punchline Card:** Cắt phựt sang nền đen `#050505` + chữ trắng nghiêng hiện từng từ ở đúng câu twist gây sốc.
- **UI & Data Viz:** Lower-third thanh dọc màu nhấn + gạch nối chấm bi so sánh 2 nhân vật; bộ đếm số đỏ/xanh; biểu đồ cột tối giản trên nền giấy kem `#EAE6DC`.

## Công thức Hook 40 giây đầu (5 bước)
1. **0–5s — Cú đấm nghịch lý (In-Media-Res):** Vào thẳng mâu thuẫn gây sốc nhất trên thumbnail (12–16 từ) + cắt sang **Black Punchline Card**.
2. **5–15s — Cú bẻ lái (The Twist):** Đưa người xem vào bối cảnh kịch tính cụ thể (địa điểm, nhân vật đối đầu).
3. **15–22s — Mini-skit Cameo đa giọng (3–5s):** Cắt ngang lời dẫn chuyện để nhân vật tự nói 1–2 câu ngắn bằng giọng VieNeu-TTS khác (`"voice"` riêng trong `script.json`).
4. **22–34s — Bằng chứng & Con số choáng:** Đẩy cao trào bằng biểu đồ so sánh hoặc con số tiền/thất bại cụ thể.
5. **34–42s — Câu hỏi khóa + Title Card:** Chốt câu hỏi giữ chân rồi mở Title Card dẫn vào Hồi 1.

## Đa giọng đọc Cameo trong `script.json`
`build_voiceover.py` hỗ trợ gán `"voice"` riêng cho từng câu và `"pause"` dạng số giây (ví dụ `0.35` cho đối đáp nhanh):
```json
{
  "voice": "Hải Đăng",
  "sentences": [
    {"text": "Lời người dẫn chuyện...", "pause": "sentence"},
    {"text": "Lời nhân vật A!", "voice": "Adam", "pause": 0.35},
    {"text": "Lời nhân vật B!", "voice": "Thiện Minh", "pause": "scene"}
  ]
}
```

## Âm thanh & QA
- Luôn chạy `build_voiceover.py` → `mix_audio.py` (chuẩn `-14 LUFS`, 4 hồi `hook/build/climax/resolve`).
- Không khung nào đứng yên > 3s: luôn giữ camera trôi chậm + nhún nhân vật + đổi khẩu hình khi thoại.
- Kiểm tra `npx hyperframes lint` đạt 0 errors trước khi render và chạy `qa_video.py` trước khi bàn giao.
