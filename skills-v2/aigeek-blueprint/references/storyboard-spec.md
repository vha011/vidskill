# storyboard.json — đặc tả

Mọi đường dẫn tính tương đối theo thư mục chứa storyboard. Toạ độ `[x, y]` là đơn vị thế giới (mặc định tờ rộng 5200×3600, lưới 100). Chạy `grid` để có ảnh toạ độ.

## Thời điểm (`at`, `until`, `show`, `hide`, `keys`…)
| Viết | Nghĩa |
|---|---|
| `12.5` | giây tuyệt đối |
| `"b3"` / `"b3.end"` | đầu / cuối câu `b3` trong `timing.json` |
| `"b3@0.4"` | 40 % thời lượng câu b3 |
| `"b3~radar"` | thời điểm ước lượng từ "radar" được đọc (theo vị trí ký tự trong câu) |
| `"b3.end+0.4"`, `"b5~vật thể-0.2"` | cộng hoặc trừ độ lệch |

Từ khoá sau `~` không được kết thúc bằng `-<số>` (ví dụ `F-18`), vì phần đó sẽ bị hiểu là độ lệch.

## Cấp cao nhất
```json
{"format": "16:9" | "9:16", "preset": "aigeek-blueprint",
 "style": {"palette": "...", "grid": "...", ...},   // do blueprint_style.py plan ghi, xem mục style
 "palette": "cyanotype",                      // kiểu cũ, chỉ dùng khi style không có palette
 "colors": {"accent": "#FF3B30"},            // tuỳ chọn ghi đè: bg bg2 ink dim accent panel text
 "timing": "assets/timing.json", "voice": "assets/vo.wav", "duration": "b10.end+5",
 "world": {"w": 5200, "h": 3600, "grid": 100}, "seed": 7,   // 9:16 mặc định w 3200, h 5200
 "sheet": {"title": "...", "fields": ["NHÃN: GIÁ TRỊ", ...]},   // khối tên bản vẽ góc dưới phải (chỉ hiện ở cảnh "all" khi nằm trọn trong khung)
 "maps": [{"src": "assets/map.jpg", "at": [x, y], "w": 2400, "edges": true, "strength": 0.7}],
 "bed": {"drone": 0.16, "pulse": 0.05, "root": 55, "pulse_every": 2.0},   // root/pulse_every bỏ trống thì đổi theo từng video
 "cameo_bar": true, "recall": "b10.end+0.2",
 "items": [...], "camera": [...], "marks": [...], "overlays": [...]}
```
`maps` in ảnh bản đồ hoặc mặt bằng lên tờ (lấy cạnh Canny, nhuộm màu `ink`). `recall` là thời điểm mọi chú thích và ký hiệu hiện lại cùng lúc để tạo cảnh tổng kết.

## style (chống trùng lặp giữa các video)
| Trục | Giá trị |
|---|---|
| `palette` | cyanotype · graphite · diazo · sepia · ozalid · nightops · arctic · teal · carbon · navy-gold |
| `grid` | mm · fine · dots · cross · iso |
| `frame` (khung tờ) | coord · double · ticks · minimal · none |
| `texture` | clean · aged · blotchy · grain |
| `type` (bộ font) | plex-barlow · plex-vietnam · roboto-barlow · inter-vietnam |
| `reveal` (cách vẽ ra) | wipe-lr · wipe-tb · center-out · dissolve · scan |
| `callout` | circle · square · bracket |
| `camera` (nhịp) | glide · push · pull · snap |
| `route` (nét tuyến) | dash · dot · long |
| `title` (khối tiêu đề) | flap · type |
| `phosphor` (radar mặc định) | green · amber · cyan |
| `layout` (gợi ý bố cục) | row · column · zigzag · diagonal · ring · grid |

Trục nào thiếu thì engine tự chọn theo tên thư mục dự án + tiêu đề tờ. Dùng `python scripts/blueprint_style.py plan <storyboard.json> [--scenes N] [--keep palette]` để chọn tổ hợp ít dùng nhất so với lịch sử và các storyboard cùng thư mục, không trùng tổ hợp cũ, và in toạ độ vùng đặt từng cảnh.

## items
Thuộc tính chung: `id`, `type`, `at`, `rot`, `show`, `hide`, `draw` (thời gian vẽ ra).

| type | Trường riêng |
|---|---|
| `icon` | `icon`: ship · destroyer · carrier · submarine · jet · airliner · helicopter · drone · missile · rocket · tank · tictac · radar · building · person · satellite · chip · globe · document · camera; `size` (rộng), `h`, `label`, `label_size`, `stroke` |
| `point` | điểm ngắm hoặc ghim bản đồ: `size`, `label` |
| `photo` | `src`, `w`, `crop` `[l,t,r,b]`, `caption`. Ảnh in kiểu duotone theo bảng màu, khi xuất hiện thì "hiện hình" |
| `note` | `lines` (dòng đầu là tiêu đề màu nhấn), `w`, `h`, `size`. Engine lưu hộp bao từng dòng để `underline`/`box`/`cloud` ôm đúng |
| `label` | chữ lớn in trên tờ: `lines`, `sizes`, `accent` |

Nhãn của icon và point luôn nằm ngang dưới vật thể, kể cả khi vật thể bị xoay.

**Neo (`target`, `from`, `to`, `points`)**: `"id"` (tâm), `"id:top|bottom|left|right|tl|tr|bl|br"`, `"id:u,v"` với u, v ∈ [−0.5, 0.5] trên thân vật thể (đã tính góc xoay), hoặc `[x, y]`.

## camera
`{"at": "b4", "focus": "id" | ["id", ...] | [x, y] | "all", "keep": ["id", ...], "frame": "focus", "fill": 0.62, "zoom": 1.4, "offset": [dx, dy], "move": 0.9, "drift": 1.07, "shake": 14, "flash": true}`

Mỗi mục camera là một **shot**. Vật thể được vẽ trong shot gồm: id trong `focus`, id trong `keep`, và vật thể có `show` rơi vào shot (tính cả 0,6 s trước khi shot bắt đầu). Mọi vật thể khác — kể cả của shot trước — mờ đi trong 0,3 s khi camera chuyển, nên zoom ra/vào không còn dính hình cảnh cũ. `"focus": "all"` hiện mọi vật thể đã xuất hiện (cảnh tổng kết).

Không ghi `zoom` thì engine tự tính để `focus` + vật thể xuất hiện trong shot + nhãn dưới icon chiếm khoảng `fill` khung hình (`"frame": "focus"` để chỉ tính `focus`). Độ đẩy `drift` tự giảm nếu sẽ làm vật thể chạm mép. `move`/`drift` mặc định theo `style.camera`. Camera luôn được giữ trong phạm vi tờ và luôn thẳng; `rot` chỉ dùng khi thật sự muốn nghiêng (không khuyến khích).

## marks
| type | Trường |
|---|---|
| `callout` | `target`, `text`, `n` (số trong vòng tròn), `off` `[dx, dy]` theo pixel màn hình, `life` (mặc định 7 s). Tự lật sang bên kia nếu sắp tràn mép |
| `dimension` | `from`, `to`, `offset` (đơn vị thế giới, âm = phía trên), `label`, `dur` |
| `lock` | `target`, `label`, `life` (mặc định 4 s) |
| `route` | `points` (≥ 2 neo), `bulge` (độ cong khi có 2 điểm), `dur`, `label`, `label_at` (vị trí nhãn dọc tuyến, 0–1, mặc định 0.5) |
| `cloud` | `target`, `line` (tuỳ chọn, cho note), `bumps`, `dur` |
| `underline` / `box` | `target` (note), `line` |
| `counter` | `target`, `from`, `to`, `unit`, `label`, `dur`, `off` |
| `stamp` | `text`, `target` hoặc `pos`, `size`, `rot` (tự rung và tách kênh màu khi dập) |

Mọi mark đều có `at`; có thể thêm `until` để ẩn. Mark neo vào vật thể ẩn/hiện cùng vật thể đó; `callout`, `counter`, `lock` chỉ sống trong shot của chúng (callout hiện lại lúc `recall`). Mọi thẻ chữ của mark được kẹp trong vùng an toàn 28 px của khung hình.

## overlays
| type | Trường |
|---|---|
| `title_block` | `at`, `until`, `kicker`, `big` (chữ số lật kiểu split-flap), `fields` |
| `radar` | `at`, `until`, `title`, `range`, `phosphor` (green/amber/cyan), `period` (giây/vòng quét), `start_deg`, `caption`, `blips`: `[{"label", "keys": [[thời_điểm, bán_kính 0–1, góc_độ], ...], "jump": true, "no_trail": true, "until"}]`, `altitude`: `{"from", "to", "max", "at", "dur", "label"}` |
| `thesis` | `at`, `until`, `old`, `new`, `mark` |
| `end` | `at`, `dur`, `title`, `sub` |

Màn radar thay toàn bộ khung hình trong khoảng [at, until], có hiệu ứng tắt/bật CRT 0,25 s ở hai đầu.
