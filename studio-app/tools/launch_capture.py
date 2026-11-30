"""Launch Vidskill Studio, capture its window, then close it.

Single-process flow avoids stale handles from separate tool calls:
  python tools/launch_capture.py <out.png> [w] [h] [wait-seconds]
"""
import ctypes
import ctypes.wintypes as wt
import os
import struct
import subprocess
import sys
import time
import zlib

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
user32.SetProcessDPIAware()

EXE = os.path.join(os.path.dirname(__file__), "..", "src-tauri", "target",
                   "release", "vidskill-studio.exe")
PW_RENDERFULLCONTENT = 2
SW_RESTORE = 9
SWP_SHOWWINDOW = 0x0040


class RECT(ctypes.Structure):
    _fields_ = [("L", ctypes.c_long), ("T", ctypes.c_long),
                ("R", ctypes.c_long), ("B", ctypes.c_long)]


class BIH(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
                ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class BI(ctypes.Structure):
    # bmiColors must be present but a DIB rarely needs more than one slot for
    # 32bpp BI_RGB; keeping it single-DWORD prevents header-size overflow.
    _fields_ = [("bmiHeader", BIH), ("bmiColors", wt.DWORD * 1)]


PROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

# 64-bit handles must be declared explicitly or ctypes truncates them to int32.
gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateCompatibleBitmap.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = wt.HBITMAP
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.SelectObject.restype = wt.HGDIOBJ
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wt.HDC]
gdi32.GetDIBits.argtypes = [wt.HDC, wt.HBITMAP, ctypes.c_uint, ctypes.c_uint,
                            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
gdi32.GetDIBits.restype = ctypes.c_int
user32.GetWindowDC.argtypes = [wt.HWND]
user32.GetWindowDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.PrintWindow.argtypes = [wt.HWND, wt.HDC, ctypes.c_uint]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
user32.SetWindowPos.argtypes = [wt.HWND, ctypes.c_void_p, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                ctypes.c_uint]
user32.SetWindowPos.restype = wt.BOOL
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]


def windows_of(pid):
    out = []

    def cb(h, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid:
            out.append(h)
        return True

    user32.EnumWindows(PROC(cb), 0)
    return out


def title_of(h):
    n = user32.GetWindowTextLengthW(h)
    if n <= 0:
        return ""
    b = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(h, b, n + 1)
    return b.value


def png_write(path, w, h, bgra):
    stride = w * 4
    rows = []
    for y in range(h):
        line = bgra[y * stride:(y + 1) * stride]
        rgb = bytearray(w * 3)
        rgb[0::3] = line[2::4]
        rgb[1::3] = line[1::4]
        rgb[2::3] = line[0::4]
        rows.append(b"\x00" + bytes(rgb))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(b"".join(rows), 6)))
        f.write(chunk(b"IEND", b""))


def capture(hwnd, out, w, h):
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetWindowPos(hwnd, ctypes.c_void_p(0), 20, 10, w, h, SWP_SHOWWINDOW)
    user32.SetForegroundWindow(hwnd)
    time.sleep(3.0)

    r = RECT()
    ctypes.memset(ctypes.byref(r), 0, ctypes.sizeof(r))
    user32.GetWindowRect.restype = wt.BOOL
    okr = user32.GetWindowRect(hwnd, ctypes.byref(r))
    cw, ch = r.R - r.L, r.B - r.T
    print(f"GetWindowRect={bool(okr)} raw=({r.L},{r.T},{r.R},{r.B})")
    if not (0 < cw < 8000 and 0 < ch < 8000):
        cw, ch = w, h
        print(f"rect unusable, falling back to requested {cw}x{ch}")

    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, cw, ch)
    gdi32.SelectObject(mdc, bmp)
    ok = user32.PrintWindow(hwnd, mdc, PW_RENDERFULLCONTENT)

    bi = BI()
    ctypes.memset(ctypes.byref(bi), 0, ctypes.sizeof(bi))
    bi.bmiHeader.biSize = ctypes.sizeof(BIH)
    bi.bmiHeader.biWidth = cw
    bi.bmiHeader.biHeight = -ch
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = 0
    buf = ctypes.create_string_buffer(cw * ch * 4)
    gdi32.GetDIBits.restype = ctypes.c_int
    rows = gdi32.GetDIBits(mdc, bmp, 0, ctypes.c_uint(ch),
                           buf, ctypes.byref(bi), 0)

    png_write(out, cw, ch, buf.raw)
    print(f"PrintWindow={bool(ok)} rows={rows} size={cw}x{ch} -> {out}")

    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return True


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.png"
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 900
    wait = float(sys.argv[4]) if len(sys.argv) > 4 else 35.0

    env = dict(os.environ)
    for k in ("http_proxy", "https_proxy", "all_proxy",
              "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        env.pop(k, None)
    # Bật DevTools protocol của WebView2 để soi URL + network thật.
    env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = (
        "--remote-debugging-port=9222 --remote-allow-origins=*"
    )

    proc = subprocess.Popen([os.path.abspath(EXE)], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")

    deadline = time.time() + wait
    hwnd = None
    while time.time() < deadline:
        if proc.poll() is not None:
            print(f"process exited early code={proc.returncode}")
            print(proc.stdout.read()[:2000])
            return 1
        for cand in windows_of(proc.pid):
            t = title_of(cand)
            if "Vidskill" in t and user32.IsWindowVisible(cand):
                hwnd = cand
                print(f"window hwnd={cand} title={t!r}")
                break
        if hwnd:
            break
        time.sleep(0.4)

    if not hwnd:
        print("WINDOW_NOT_FOUND")
        proc.kill()
        return 1

    time.sleep(4.0)  # let the frontend finish first paint + invoke round-trips
    ok = capture(hwnd, out, w, h)
    time.sleep(0.5)
    proc.kill()
    try:
        log = proc.stdout.read()
    except Exception:
        log = ""
    if log:
        print("--- app log ---")
        print(log[:3000])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
