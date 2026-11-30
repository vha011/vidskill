"""Capture a Vidskill Studio window to PNG without external deps.

Uses PrintWindow with PW_RENDERFULLCONTENT so the WebView2 (hardware
composited) surface is included, then writes the raw DIB to a BMP via ctypes
and converts to PNG with a tiny hand-rolled encoder if Pillow is absent.

Usage:  python tools/shot.py <out.png> [width] [height] [title-substring]
"""
import ctypes
import ctypes.wintypes as wt
import struct
import sys
import time
import zlib

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

user32.SetProcessDPIAware()
PW_RENDERFULLCONTENT = 0x00000002
SW_RESTORE = 9
SWP_SHOWWINDOW = 0x0040


class RECT(ctypes.Structure):
    _fields_ = [("Left", wt.LONG), ("Top", wt.LONG),
                ("Right", wt.LONG), ("Bottom", wt.LONG)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


def find_window(needle):
    hits = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if needle.lower() in buf.value.lower():
            hits.append((hwnd, buf.value))
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return hits


def png_write(path, width, height, bgra_topdown):
    """Encode BGRA rows (top-down) as a 24-bit PNG."""
    rows = []
    stride = width * 4
    for y in range(height):
        line = bgra_topdown[y * stride:(y + 1) * stride]
        # BGRA -> RGB
        rgb = bytearray(width * 3)
        rgb[0::3] = line[2::4]
        rgb[1::3] = line[1::4]
        rgb[2::3] = line[0::4]
        rows.append(b"\x00" + bytes(rgb))
    raw = b"".join(rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", ihdr))
        f.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        f.write(chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.png"
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 900
    needle = sys.argv[4] if len(sys.argv) > 4 else "Vidskill Studio"

    hits = find_window(needle)
    if not hits:
        print("WINDOW_NOT_FOUND")
        return 1
    hwnd, title = hits[0]
    print(f"found hwnd={hwnd} title={title!r}")

    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetWindowPos(hwnd, None, 30, 20, w, h, SWP_SHOWWINDOW)
    user32.SetForegroundWindow(hwnd)
    time.sleep(2.5)

    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    cw, ch = r.Right - r.Left, r.Bottom - r.Top
    print(f"rect={cw}x{ch}")

    hdc = user32.GetWindowDC(hwnd)
    mem_dc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, cw, ch)
    gdi32.SelectObject(mem_dc, bmp)

    ok = user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT)
    print(f"PrintWindow={bool(ok)}")

    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = cw
    bi.bmiHeader.biHeight = -ch  # negative => top-down rows
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = 0  # BI_RGB

    buf = ctypes.create_string_buffer(cw * ch * 4)
    got = gdi32.GetDIBits(mem_dc, bmp, 0, ch, buf, ctypes.byref(bi), 0)
    print(f"GetDIBits rows={got}")

    png_write(out, cw, ch, buf.raw)

    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem_dc)
    user32.ReleaseDC(hwnd, hdc)
    print(f"saved {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
