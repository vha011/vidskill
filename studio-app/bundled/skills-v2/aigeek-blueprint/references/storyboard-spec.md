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

## scenes (khuyên dùng: chỉ viết nội dung, engine tự dàn trang)
```json
"scenes": [
  {"id": "s2", "at": "b2", "intent": "subject", "title": "TÀU SÂN BAY", "icon": "carrier", "label": "LỚP NIMITZ",
   "specs": [{"label": "DÀI", "value": "333 M", "at": "b2~ba trăm"}], "parts": [{"text": "2 LÒ PHẢN ỨNG", "at": "b2~hai lò"}]}
]
```
Chung cho mọi cảnh: `id`, `at` (thời điểm cảnh bắt đầu; cảnh kéo dài đến cảnh kế), `intent`, `title` (tên cảnh cho thẻ chương / thanh giao diện), `layout` và `flip` (do `plan` ghi; tự ghi tay thì engine dùng đúng bố cục đó). Mọi phần tử con nhận `at`; bỏ trống thì rải đều trong cảnh.

| `intent` | Trường | `layout` |
|---|---|---|
| `title` | `title`, `sub`, `kicker`, `show` | title-left · title-center · title-plate |
| `subject` | `icon`, `label`, `specs` [{`label`, `value`, `at`}] (spec đầu là chiều dài, vẽ thành đường kích thước), `parts` [{`text`, `at`}], `show` | hero-dim · spec-sheet · exploded (≥ 2 specs+parts) · elevation · target |
| `compare` | `items` [{`icon`, `label`, `value`, `num`, `at`}] | side-by-side · scale-bars, lineup (cần `num` > 0, vẽ đúng tỉ lệ) · versus (đúng 2) · cards (2–4) |
| `group` | `items` [{`icon`, `label`, `at`}] (≤ 8) | row · grid · formation (máy bay bay đội hình) · arc · orbit |
| `facts` | `heading`, `lines` [chuỗi hoặc {`text`, `at`}], `icon` (tuỳ chọn), `show` | panel · ticker · split (≥ 4 dòng) · annotated (cần `icon`) · boxed |
| `route` | `points` [{`label`, `icon`?, `at`}], `label` (nhãn tuyến) | chain · zigzag · hub (≥ 4 điểm, điểm đầu là trung tâm) |
| `timeline` | `events` [{`date`, `text`, `at`}] | ruler · ladder · steps |
| `stat` | `label`, `value`, `max`, `from`, `unit`, `note`, `show` (lúc số bắt đầu chạy) | counter · gauge · bar |
| `recap` | `title` | toàn cảnh các cảnh trước |

Khi có `scenes`, engine tự tính kích thước tờ (`world`), toạ độ từng cảnh và một shot camera cho mỗi cảnh. Có thể thêm `items`/`marks`/`camera`/`overlays` đặt tay bên cạnh (radar, luận điểm, con dấu, màn kết…).

## style (chống trùng lặp giữa các video)
| Trục | Giá trị |
|---|---|
| `arrange` (xếp cảnh trên tờ) | snake · columns · zigzag · brick · spiral · ring |
| `transition` (chuyển cảnh) | glide · dip · zoom · whip |
| `chrome` (khung giao diện, chỉ với `scenes`) | none · sidebar · lower · strip · minimap |
| `chapter` (thẻ chương, chỉ với `scenes`) | none · card · corner |
| `camera` (nhịp) | glide · push · pull · snap |
| `title` (khối tiêu đề) | flap · type |
| `reveal` (cách vẽ ra) | wipe-lr · wipe-tb · center-out · dissolve · scan |
| `callout` | circle · square · bracket |
| `palette` | cyanotype · graphite · diazo · sepia · ozalid · nightops · arctic · teal · carbon · navy-gold |
| `grid` | mm · fine · dots · cross · iso |
| `frame` (khung tờ) | coord · double · ticks · minimal · none |
| `texture` | clean · aged · blotchy · grain |
| `type` (bộ font) | plex-barlow · plex-vietnam · roboto-barlow · inter-vietnam |
| `route` (nét tuyến) | dash · dot · long |
| `phosphor` (radar mặc định) | green · amber · cyan |

Trục nào thiếu thì engine tự chọn theo tên thư mục dự án + tiêu đề tờ. `python scripts/blueprint_style.py plan <storyboard.json> [--keep palette,layouts]` chọn giá trị ít dùng nhất trên mỗi trục và bố cục ít dùng nhất cho từng cảnh (không trùng cảnh liền trước, không trùng bố cục cùng loại ở video trước), không lặp tổ hợp cấu trúc + trình tự bố cục đã có, rồi ghi vào storyboard. Với storyboard đặt tay (không có `scenes`), `plan` in toạ độ gợi ý theo `arrange`.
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
| `counter` | `target` hoặc `pos`, `from`, `to`, `unit`, `label`, `dur`, `off`, `size` (px) |
| `stamp` | `text`, `target` hoặc `pos`, `size`, `rot` (tự rung và tách kênh màu khi dập) |
| `tag` | `text`, `target` hoặc `pos`, `align` (left · right · center), `accent`, `size` (px), `off` — thẻ chữ gõ ra |
| `rule` | `from`, `to`, `dur`, `width`, `dim`, `dashed` — nét kẻ mọc dần |
| `frame` | `target` hoặc `from`/`to` (góc trên trái / dưới phải) — dấu góc cắt kiểu bản vẽ |
| `rings` | `target` hoặc `pos`, `radii` [đơn vị thế giới] — vòng tròn đồng tâm nét đứt |
| `gauge` | `pos`, `r`, `value`, `max`, `from`, `unit`, `dur` — đồng hồ bán nguyệt |

Mọi mark đều có `at`; có thể thêm `until` để ẩn. Mark neo vào vật thể ẩn/hiện cùng vật thể đó; `callout`, `counter`, `lock` chỉ sống trong shot của chúng (callout hiện lại lúc `recall`). Mọi thẻ chữ của mark được kẹp trong vùng an toàn 28 px của khung hình.

## overlays
| type | Trường |
|---|---|
| `title_block` | `at`, `until`, `kicker`, `big` (chữ số lật kiểu split-flap), `fields` |
| `radar` | `at`, `until`, `title`, `range`, `phosphor` (green/amber/cyan), `period` (giây/vòng quét), `start_deg`, `caption`, `blips`: `[{"label", "keys": [[thời_điểm, bán_kính 0–1, góc_độ], ...], "jump": true, "no_trail": true, "until"}]`, `altitude`: `{"from", "to", "max", "at", "dur", "label"}` |
| `thesis` | `at`, `until`, `old`, `new`, `mark` |
| `end` | `at`, `dur`, `title`, `sub` |

Màn radar thay toàn bộ khung hình trong khoảng [at, until], có hiệu ứng tắt/bật CRT 0,25 s ở hai đầu.
