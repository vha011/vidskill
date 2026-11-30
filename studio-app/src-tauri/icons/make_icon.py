"""Sinh bộ icon cho Tauri từ một hình vẽ duy nhất (chạy 1 lần).

Chạy: ../../VieNeu-TTS/.venv/Scripts/python.exe make_icon.py  (từ studio-app/src-tauri/icons)
"""
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
S = 1024
ACCENT = (203, 247, 62)   # #cbf73e — cùng màu nhấn với giao diện app
BG = (15, 18, 23)         # #0f1217
INK = (15, 18, 23)


def rounded_mask(size: int, radius: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return m


def draw_icon() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Nền tối bo góc
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=BG)

    # Khung "card" sáng — gợi ý Vox card
    card = (int(S * 0.16), int(S * 0.22), int(S * 0.84), int(S * 0.78))
    d.rounded_rectangle(card, radius=int(S * 0.05), fill=ACCENT)

    # Hai vạch "phụ đề" bên dưới tam giác
    x0, x1 = int(S * 0.30), int(S * 0.70)
    y = int(S * 0.665)
    d.rounded_rectangle((x0, y, x1, y + int(S * 0.035)), radius=int(S * 0.018), fill=INK)

    # Tam giác play
    cx, cy = S // 2, int(S * 0.47)
    w, h = int(S * 0.15), int(S * 0.19)
    d.polygon([(cx - w, cy - h), (cx - w, cy + h), (cx + int(w * 1.5), cy)], fill=INK)

    # Viền mảnh màu nhấn quanh nền
    d.rounded_rectangle(
        (int(S * 0.02), int(S * 0.02), int(S * 0.98), int(S * 0.98)),
        radius=int(S * 0.21),
        outline=ACCENT,
        width=int(S * 0.012),
    )
    return img


def main() -> None:
    base = draw_icon()
    base.resize((512, 512), Image.LANCZOS).save(HERE / "icon.png")
    base.resize((256, 256), Image.LANCZOS).save(HERE / "128x128@2x.png")
    base.resize((128, 128), Image.LANCZOS).save(HERE / "128x128.png")
    base.resize((32, 32), Image.LANCZOS).save(HERE / "32x32.png")

    # .ico nhiều kích thước (Windows)
    base.save(
        HERE / "icon.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )

    # .icns cho macOS — Tauri cần nếu build đa nền tảng; bỏ qua nếu không có Pillow plugin
    try:
        base.save(HERE / "icon.icns")
    except Exception as exc:  # noqa: BLE001
        print("bỏ qua icns:", exc)

    print("đã tạo:", *[p.name for p in sorted(HERE.glob("icon*"))])


if __name__ == "__main__":
    main()
