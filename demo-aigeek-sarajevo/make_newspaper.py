"""Generate an authentic 1914 broadsheet newspaper front page with tracked headline bbox."""
import os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = r"d:\Downloads\git\vidskill\demo-aigeek-sarajevo\assets\photo_newspaper.jpg"
SERIF = r"C:\Windows\Fonts\timesbd.ttf"
SERIF_REG = r"C:\Windows\Fonts\times.ttf"
MONO = r"d:\Downloads\git\vidskill\skills-v2\_shared\fonts\IBMPlexMono-Bold.ttf"

W, H = 1400, 1050
rng = np.random.default_rng(42)

# Aged newsprint base with subtle paper grain
base = np.zeros((H, W, 3), dtype=np.float32) + np.array([224, 214, 192], dtype=np.float32)
noise = rng.normal(0, 7, (H, W, 1)).astype(np.float32)
base = np.clip(base + noise, 0, 255).astype(np.uint8)
im = Image.fromarray(base)
d = ImageDraw.Draw(im)

INK = (30, 26, 22)
MID = (70, 62, 54)

# Outer border & masthead
d.rectangle([38, 34, W-38, H-34], outline=INK, width=5)
d.rectangle([48, 44, W-48, H-44], outline=INK, width=2)

f_mast = ImageFont.truetype(SERIF, 78)
mast = "THỜI BÁO VIÊN"
mw = f_mast.getbbox(mast)[2]
d.text(((W - mw) // 2, 62), mast, font=f_mast, fill=INK)

d.line([(68, 162), (W-68, 162)], fill=INK, width=4)
f_sub = ImageFont.truetype(MONO, 24)
d.text((76, 174), "SỐ ĐẶC BIỆT  ·  CHỦ NHẬT 28 THÁNG 6, 1914", font=f_sub, fill=MID)
d.text((W-360, 174), "GIÁ: 4 HELLER", font=f_sub, fill=MID)
d.line([(68, 212), (W-68, 212)], fill=INK, width=2)

# Main dramatic headline
f_h1 = ImageFont.truetype(SERIF, 74)
h1 = "THÁI TỬ BỊ ÁM SÁT"
h1w = f_h1.getbbox(h1)[2]
d.text(((W - h1w) // 2, 238), h1, font=f_h1, fill=INK)

f_h2 = ImageFont.truetype(SERIF, 43)
h2 = "CHÂU ÂU ĐỨNG TRƯỚC BỜ VỰC CHIẾN TRANH"
h2w = f_h2.getbbox(h2)[2]
h2x = (W - h2w) // 2
h2y = 340
d.text((h2x, h2y), h2, font=f_h2, fill=INK)
h2_bb = f_h2.getbbox(h2)

d.line([(68, 422), (W-68, 422)], fill=INK, width=3)

# 3 newspaper columns with authentic period typography
col_w = (W - 136 - 60) // 3
f_ch = ImageFont.truetype(SERIF, 22)
f_body = ImageFont.truetype(SERIF_REG, 22)

cols = [
    ("TIN KHẨN TỪ SARAJEVO", [
        "Vào khoảng 10 giờ 45 sáng nay,",
        "đoàn xe hộ tống Thái tử Áo-Hung",
        "Franz Ferdinand đã bị tấn công",
        "ngay tại giao lộ cầu Latin.",
        "",
        "Trước đó ít phút, một quả bom",
        "đã phát nổ gần đoàn xe nhưng",
        "không trúng mục tiêu chính.",
        "",
        "Tuy nhiên, do nhầm lẫn trong",
        "lệnh đổi lộ trình tới bệnh viện,",
        "chiếc xe mui trần đã rẽ sai phố",
        "và chết máy ngay trước đám đông.",
    ]),
    ("HAI PHÁT SÚNG ĐỊNH MỆNH", [
        "Một thanh niên 19 tuổi bước ra",
        "từ vỉa hè phố Franz Joseph và",
        "nổ liền hai phát súng ở cự ly",
        "chưa đầy hai mét.",
        "",
        "Thái tử và phu nhân Sophie đều",
        "bị thương nặng và không qua khỏi",
        "trên đường đưa về dinh thống đốc.",
        "",
        "Cảnh sát Sarajevo đã khống chế",
        "nghi phạm tại chỗ. Cuộc điều tra",
        "khẩn cấp đang hướng mũi nhọn",
        "về phía biên giới Serbia.",
    ]),
    ("BÁO ĐỘNG TOÀN ĐẾ QUỐC", [
        "Tại thủ đô Viên, triều đình đã",
        "triệu tập cuộc họp khẩn ngay",
        "trong đêm. Bộ Tổng tham mưu",
        "đặt quân đội vào trạng thái sẵn",
        "sàng chiến đấu mức cao nhất.",
        "",
        "Các nhà ngoại giao cảnh báo",
        "chuỗi liên minh quân sự chằng",
        "chịt tại châu Âu có thể bị kích",
        "hoạt chỉ trong vài tuần tới.",
        "",
        "Một tia lửa nhỏ ở Balkan đang",
        "đe dọa thiêu rụi cả lục địa.",
    ]),
]

for ci, (head, lines) in enumerate(cols):
    cx = 68 + ci * (col_w + 30)
    if ci > 0:
        d.line([(cx - 15, 444), (cx - 15, H - 64)], fill=MID, width=2)
    d.text((cx, 446), head, font=f_ch, fill=INK)
    d.line([(cx, 484), (cx + col_w, 484)], fill=INK, width=2)
    y = 502
    for ln in lines:
        if ln:
            d.text((cx, y), ln, font=f_body, fill=INK)
        y += 33

# Subtle vignette & slight fold crease
arr = np.array(im, dtype=np.float32)
yy, xx = np.ogrid[:H, :W]
vig = 1.0 - 0.14 * np.clip(((xx - W/2)/(W*0.6))**2 + ((yy - H/2)/(H*0.6))**2, 0, 1)
arr *= vig[..., None]
im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
im.save(OUT, quality=92)
print("Saved:", OUT, "headline2_bbox_norm:", [round((h2x+h2_bb[0])/W, 4), round((h2y+h2_bb[1])/H, 4), round((h2x+h2_bb[2])/W, 4), round((h2y+h2_bb[3])/H, 4)])
