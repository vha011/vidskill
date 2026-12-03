# Storyboard Spec — `stickman-stage-pan`

```json
{
  "slug": "dating-2026",
  "header_text": "Dating in 2026 be like",
  "header_emoji": "laugh",
  "show_subtitles": true,
  "characters": {
    "left": { "hair": "bun" },
    "right": { "hair": "none" }
  },
  "beats": [
    {
      "focus": "left",
      "speaker": "left",
      "left_emotion": "annoyed",
      "right_emotion": "confused",
      "left_action": "point_accuse",
      "text": "Em tưởng buổi hẹn đầu anh phải trả hết chứ?",
      "duration": 2.6
    },
    {
      "focus": "right",
      "speaker": "none",
      "right_emotion": "deadpan",
      "right_action": "walk_out_right",
      "punchline": true,
      "text": "",
      "duration": 2.4
    }
  ]
}
```

- `focus`: `left`, `right`, `both`.
- `show_subtitles`: mặc định `true` (hiển thị phụ đề karaoke in hoa 4 từ/nhịp, nổi màu từ đang đọc kèm bóng viền đen giống hệt `stickman-split-comedy`; đặt `false` nếu muốn ẩn phụ đề).
- `left_action` / `right_action`: `sit_talk`, `point_accuse`, `facepalm`, `lean_forward`, `slump_chair`, `stand_up`, `walk_out_right`, `walk_out_left`.
- `left_emotion` / `right_emotion`: `neutral`, `happy`, `smug`, `annoyed`, `eyeroll`, `deadpan`, `angry`, `shocked`, `confused`, `awkward`.
