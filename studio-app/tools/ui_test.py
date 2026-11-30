"""Kiểm tra hành vi UI của Vidskill Studio qua Chrome DevTools Protocol.

Cách này đáng tin cậy hơn việc bấm chuột theo toạ độ: ta dùng chính
JavaScript của trang để tìm phần tử rồi kích hoạt sự kiện thật.

Usage: python tools/ui_test.py
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ws import WebSocket  # noqa: E402

EXE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..",
                                   "src-tauri", "target", "release",
                                   "vidskill-studio.exe"))
PORT = 9222


class Cdp:
    def __init__(self, ws_url):
        self.ws = WebSocket(ws_url)
        self._id = 0

    def call(self, method, params=None, timeout=20):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method,
                                 "params": params or {}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = json.loads(self.ws.recv_text())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})
        raise TimeoutError(method)

    def eval(self, expr, await_promise=False):
        r = self.call("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": await_promise,
        })
        res = r.get("result", {})
        if r.get("exceptionDetails"):
            return {"__error": str(r["exceptionDetails"].get("text"))}
        return res.get("value")

    def close(self):
        self.ws.close()


def targets():
    url = f"http://127.0.0.1:{PORT}/json/list"
    for _ in range(40):
        try:
            with urllib.request.urlopen(url, timeout=3) as f:
                return json.loads(f.read().decode())
        except Exception:
            time.sleep(0.5)
    return []


def wait_for_app(proc, timeout=45):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("app thoát sớm")
        ts = targets()
        for t in ts:
            if t.get("type") == "page" and "Vidskill" in (t.get("title") or ""):
                return t
        time.sleep(0.5)
    raise RuntimeError("không tìm thấy target WebView2")


def wait_ready(cdp, timeout=40):
    """Chờ React mount xong (có .app-shell trong DOM)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        ok = cdp.eval("!!document.querySelector('.app-shell')")
        if ok is True:
            return True
        time.sleep(0.5)
    return False


def main():
    env = dict(os.environ)
    for k in ("http_proxy", "https_proxy", "all_proxy",
              "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        env.pop(k, None)
    env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = f"--remote-debugging-port={PORT}"

    proc = subprocess.Popen([EXE], env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    results = []
    cdp = None
    try:
        t = wait_for_app(proc)
        print("target:", t["id"], t["url"])
        cdp = Cdp(t["webSocketDebuggerUrl"])
        cdp.call("Runtime.enable")

        if not wait_ready(cdp):
            print("FAIL: React chưa mount")
            return 1
        print("OK: React đã mount")

        # --- 1. Trạng thái ban đầu ---
        state = cdp.eval("""(() => ({
            presets: document.querySelectorAll('.preset-card').length,
            voices: document.querySelectorAll('.voice-card, .voice-row, .voice-item').length,
            videoCount: (document.querySelector('.panel-sub, .count')||{}).textContent || '',
            chatText: (document.querySelector('textarea')||{}).value || '',
        }))()""")
        print("state:", json.dumps(state, ensure_ascii=False))
        results.append(("UI render", state.get("presets", 0) > 0))

        # --- 2. Chọn preset rồi bấm nút "➜ Đưa vào chat" ---
        # Nút này bị disable cho tới khi có preset được chọn.
        picked = cdp.eval("""(() => {
            const card = document.querySelector('.preset-card');
            if (!card) return {ok:false, reason:'không thấy card'};
            card.click();
            return {ok:true, name: (card.textContent||'').slice(0,40)};
        })()""")
        time.sleep(1.0)
        pushed = cdp.eval("""(() => {
            const b = [...document.querySelectorAll('button')]
                .find(x => /Đưa vào chat/i.test(x.textContent || ''));
            if (!b) return {ok:false, reason:'không thấy nút'};
            if (b.disabled) return {ok:false, reason:'nút bị disable'};
            b.click();
            return {ok:true};
        })()""")
        time.sleep(1.2)
        chat_after = cdp.eval(
            "(document.querySelector('.composer textarea')||{}).value || ''")
        chat_log = cdp.eval("""(() => {
            const el = document.querySelector('.chat-log');
            return el ? el.textContent.slice(-160) : '';
        })()""")
        print("preset:", picked, "push:", pushed)
        print("chat textarea:", repr(chat_after[:130]))
        print("chat log:", repr(chat_log[:130]))
        results.append(("Preset đẩy câu lệnh vào chat",
                        bool(pushed.get("ok")) and chat_after.startswith("A,")))

        # --- 3. Đảo 2 panel ---
        def panel_order():
            return cdp.eval("""(() => {
                const kids = [...document.querySelector('.panels').children];
                const v = document.querySelector('.video-panel');
                const c = document.querySelector('.chat-panel');
                if (!v || !c) return null;
                return {video_index: kids.indexOf(v), chat_index: kids.indexOf(c)};
            })()""")

        before = panel_order()
        swapped = cdp.eval("""(() => {
            const b = [...document.querySelectorAll('button')]
                .find(x => /Đảo vị trí 2 panel/.test(x.title||''));
            if (!b) return {ok:false, reason:'không thấy nút đảo'};
            b.click(); return {ok:true};
        })()""")
        time.sleep(1.0)
        after = panel_order()
        # Trạng thái swap được lưu trong localStorage nên có thể đã bật sẵn
        # từ lần chạy trước — ta kiểm tra thứ tự panel *đảo ngược* so với ban đầu.
        flipped = (before and after
                   and before["video_index"] != after["video_index"])
        print("swap:", swapped, "before:", before, "after:", after)
        results.append(("Đảo được 2 panel", bool(swapped.get("ok")) and bool(flipped)))

        # --- 4. Chọn giọng ---
        voice = cdp.eval("""(() => {
            const b = [...document.querySelectorAll('button')]
                .find(x => /^\\s*Chọn\\s*$/.test(x.textContent||''));
            if (!b) return {ok:false};
            b.click(); return {ok:true};
        })()""")
        time.sleep(1.2)
        status = cdp.eval("""(() => {
            const bar = document.querySelector('.status-bar, footer');
            return bar ? bar.textContent : '';
        })()""")
        print("voice:", voice, "-> status:", repr(status))
        results.append(("Chọn giọng cập nhật trạng thái", "Giọng:" in status and "—" not in status.split("Giọng:")[-1][:12]))

        # --- 5. Tua ±5s và phát/dừng ---
        controls = cdp.eval("""(() => {
            const v = document.querySelector('video');
            return {hasVideo: !!v, readyState: v ? v.readyState : -1,
                    duration: v ? v.duration : 0, currentSrc: v ? v.currentSrc : ''};
        })()""")
        print("video element:", json.dumps(controls, ensure_ascii=False))
        results.append(("<video> đã tải metadata",
                        controls.get("readyState", -1) >= 1))

        # Bấm nút tua lùi 5s — đặt video ở giây 30 trước để thấy khác biệt.
        cdp.eval("(document.querySelector('video')||{}).currentTime = 30")
        time.sleep(0.8)
        t_before = cdp.eval("(document.querySelector('video')||{}).currentTime || 0")
        seek = cdp.eval("""(() => {
            const b = [...document.querySelectorAll('button')]
                .find(x => /Lùi 5s/.test(x.title||''));
            if (!b) return false; b.click(); return true;
        })()""")
        time.sleep(1.0)
        t_after = cdp.eval("(document.querySelector('video')||{}).currentTime || 0")
        print("seek:", seek, f"{t_before:.1f} -> {t_after:.1f}")
        results.append(("Tua ±5s hoạt động",
                        bool(seek) and abs((t_before - t_after) - 5.0) < 1.5))

        # Phát / dừng
        play = cdp.eval("""(() => {
            const b = [...document.querySelectorAll('button')]
                .find(x => /Space/.test(x.title||''));
            if (!b) return false; b.click(); return true;
        })()""")
        time.sleep(1.5)
        playing = cdp.eval("(document.querySelector('video')||{}).paused === false")
        cdp.eval("""(() => {
            const b = [...document.querySelectorAll('button')]
                .find(x => /Space/.test(x.title||''));
            if (b) b.click();
        })()""")
        time.sleep(0.8)
        paused = cdp.eval("(document.querySelector('video')||{}).paused === true")
        print("play:", play, "playing:", playing, "paused after stop:", paused)
        results.append(("Phát/Dừng video", bool(play) and playing and paused))

        # --- 6. Lọc giọng ---
        filt = cdp.eval("""(() => {
            const inp = [...document.querySelectorAll('input')]
                .find(i => /tìm|search|giọng/i.test((i.placeholder||'')+' '+(i.title||'')));
            if (!inp) return {ok:false};
            const setter = Object.getOwnPropertyDescriptor(
                window.HTMLInputElement.prototype, 'value').set;
            setter.call(inp, 'Anh');
            inp.dispatchEvent(new Event('input', {bubbles:true}));
            return {ok:true};
        })()""")
        time.sleep(1.0)
        filtered = cdp.eval("""(() => {
            const cards = [...document.querySelectorAll('button')]
                .filter(b => /^\\s*Chọn\\s*$/.test(b.textContent||''));
            return cards.length;
        })()""")
        print("filter:", filt, "-> số giọng còn lại:", filtered)
        results.append(("Lọc giọng hoạt động", bool(filt.get("ok")) and 0 < filtered < 25))

        # --- 7. Ảnh QA load được ---
        qa = cdp.eval("""(() => {
            const im = document.querySelector('img.qa-shot');
            if (!im) return {has:false};
            return {has:true, complete: im.complete, w: im.naturalWidth, h: im.naturalHeight};
        })()""")
        print("qa image:", json.dumps(qa, ensure_ascii=False))
        results.append(("Ảnh QA tải được", bool(qa.get("complete")) and qa.get("w", 0) > 0))

        # --- 8. Video src dùng đúng scheme ---
        vsrc = cdp.eval("(document.querySelector('video')||{}).currentSrc || ''")
        print("video src:", vsrc)
        results.append(("Video dùng URL media hợp lệ",
                        "vidskill.localhost" in vsrc or vsrc == ""))

        print("\n=== KẾT QUẢ ===")
        ok_all = True
        for name, ok in results:
            print(("  PASS  " if ok else "  FAIL  ") + name)
            ok_all = ok_all and ok
        print("TỔNG:", "PASS" if ok_all else "CÓ FAIL")
        return 0 if ok_all else 1

    finally:
        if cdp:
            cdp.close()
        proc.kill()


if __name__ == "__main__":
    sys.exit(main())
