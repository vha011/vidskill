# Storyboard Spec — `stickman-split-comedy`

```json
{
  "slug": "late-night-call",
  "hook_banner": "ĐÀN ÔNG LUÔN LÀ ĐÀN ÔNG",
  "hook_emoji": "laugh",
  "characters": {
    "wife": { "hair": "ponytail", "hair_color": "#E6C174", "body": "dress" },
    "husband": { "hair": "cap_orange", "body": "bare_white" },
    "secret": { "hair": "twin_buns", "hair_color": "#1E1F24", "body": "dress" }
  },
  "shots": [
    {
      "location": "A",
      "speaker": "wife",
      "cast": ["wife"],
      "emotion": "happy",
      "text": "Alo anh yêu, công tác ở công ty ổn không anh?",
      "duration": 3.0
    },
    {
      "location": "B",
      "speaker": "husband",
      "cast": ["husband", "secret"],
      "emotion": "worried",
      "companion_emotion": "smug",
      "text": "Chào thanh tra trưởng, cuộc họp đang rất căng thẳng!",
      "duration": 3.2,
      "punchline": true
    }
  ]
}
```

## Tuỳ chọn khoá thủ công (không bắt buộc)
Bỏ trống các trường dưới đây để `split_style.py plan` tự đổi mỗi video:
- `room`: 1 trong 12 phòng (`living_room`, `bedroom`, `cafe_booth`, `office_cubicle`, `kitchen_island`, `balcony_night`, `car_interior`, `restaurant_table`, `gym_corner`, `hospital_wait`, `barbershop`, `rooftop_bar`).
- `hand_prop`: `smartphone`, `coffee_mug`, `boba_cup`, `wine_glass`, `remote_control`, `newspaper`, `laptop`, `bouquet`, `shopping_bag`, `clipboard`, `dumbbell`, `car_keys`.
- `camera`: `medium_wide`, `medium_closeup`, `tight_reaction`, `dutch_tilt_subtle`, `over_shoulder_bias`, `low_hero_angle`, `slow_push_in`, `pull_back_reveal`.
- `transition`: `hard_cut`, `whip_pan_h`, `whip_pan_v`, `zoom_punch`, `split_reveal`, `iris_pop`, `flash_cut`, `slide_push`.
- `emotion`: `happy`, `happy_closed`, `worried`, `shocked`, `suspicious`, `smug`, `angry`, `blushing`, `deadpan`.
- `hook_emoji`: `laugh`, `shock`, `skull`, `fire`, `smile`.
