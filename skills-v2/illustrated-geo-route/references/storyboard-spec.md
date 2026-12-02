# Storyboard Spec — `illustrated-geo-route`

```json
{
  "slug": "cho-dem-binh-dien",
  "title": "2.500 TẤN MỖI ĐÊM",
  "subtitle": "VÀO SÀI GÒN LÚC CẢ PHỐ NGỦ",
  "route_hubs": ["origin", "mid1", "mid2", "hub", "dest"],
  "branch_hubs": ["hub", "branch"],
  "beats": [
    {
      "focus": "overview",
      "zoom": 0.92,
      "show_title": true,
      "route_progress": 1.0,
      "stickers": [{ "hub": "hub", "icon": "produce_crate", "offset": [0, -110] }],
      "text": "Hơn hai nghìn năm trăm tấn hàng chui vào Sài Gòn lúc cả phố ngủ.",
      "duration": 3.4
    },
    {
      "focus": "vehicle",
      "animate_route": [0.05, 0.85],
      "show_mascot": true,
      "ribbon": "BÁO 2011",
      "text": "Mình đi theo một chiếc xe từ Cà Mau chạy xuyên đêm lên chợ Bình Điền.",
      "duration": 3.6
    }
  ]
}
```

- `lock_region` (tuỳ chọn): khoá cứng 1 trong 10 vùng bản đồ; bỏ trống để mỗi video đổi cả vùng bản đồ.
- `hub_labels` (tuỳ chọn): đổi tên hiển thị của 6 điểm `origin`, `mid1`, `mid2`, `hub`, `dest`, `branch`.
- `stickers`: danh sách `{ "hub", "icon", "offset": [dx, dy], "tag" }`.
