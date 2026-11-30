#!/usr/bin/env python3
"""Gọi Muse qua muse2api (chạy trên máy / mạng nội bộ, pool tài khoản) để tạo ẢNH và CLIP, thay Kie.ai.

Cấu hình trong <repo>/.env (mẫu .env.example, không commit):
  MUSE_HOST=127.0.0.1        máy chạy muse2api
  MUSE_PORT=18610            cổng muse2api (mặc định của muse2api)
  MUSE_API_KEY=m2a_...       khóa MUSE2API_KEY đã đặt khi chạy muse2api
  MUSE_IMAGE_MODEL=muse-image
  MUSE_VIDEO_MODEL=          để trống nếu muse2api không cần model cho video
  (hoặc MUSE_BASE_URL=http://host:port/v1 thay cho HOST+PORT)

  python muse.py check                                   kiểm tra kết nối & trạng thái pool muse2api
  python muse.py image "<prompt>" -o assets/img/x.jpg [--size 16:9]
  python muse.py video "<prompt>" -o output/01_clip.mp4 [--duration 6] [--size 16:9] [--first-frame img.jpg]
  python muse.py batch <file-prompt.txt> <thư-mục-ra> --kind video|image [--duration 6] [--size 16:9]
                       [--first-frame-dir dir] [--plan assets/broll_plan.json]
                       [--concurrency 3] [--retries 1] [--no-slug]
      File prompt "1. ...\\n\\n2. ..." (như broll-prompts.txt) → 01_<noi_dung>.mp4 / 01_<noi_dung>.jpg…
      Chạy song song theo pool (--concurrency), bỏ qua số thứ tự đã có file (chạy lại an toàn để tiếp tục),
      ghi manifest.json vào thư mục đích. Clip ra dùng ngay:
      broll.py ingest <dự-án> <thư-mục-ra>.
Video muse2api: thời lượng 5, 6, 8 hoặc 10 s; khung 16:9 hoặc 9:16.
"""
import argparse
import base64
import concurrent.futures
import json
import os
import platform
import re
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROOT = os.path.dirname(REPO)
DURATIONS = (5, 6, 8, 10)
_PRINT_LOCK = threading.Lock()


class MuseAPIError(RuntimeError):
    """Lỗi gọi muse2api (cho phép batch ghi nhận lỗi từng clip mà không dừng cả lô)."""


def _log(msg):
    with _PRINT_LOCK:
        print(msg, flush=True)


def load_env():
    path = os.path.join(REPO, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$", line)
            if m and m.group(1) not in os.environ:
                os.environ[m.group(1)] = m.group(2).strip('"').strip("'")


def base_url():
    if os.environ.get("MUSE_BASE_URL"):
        return os.environ["MUSE_BASE_URL"].rstrip("/")
    return f"http://{os.environ.get('MUSE_HOST', '127.0.0.1')}:{os.environ.get('MUSE_PORT', '18610')}/v1"


def root_url():
    u = base_url()
    return u[:-3] if u.endswith("/v1") else u.rsplit("/v1", 1)[0]


def _muse_dir():
    return os.environ.get("MUSE_DIR") or os.path.join(ROOT, "muse2api")


def _is_local_server():
    host = (urllib.parse.urlparse(root_url()).hostname or "").lower()
    return host in ("127.0.0.1", "localhost", "::1")


def _auto_load_local_api_key():
    """Nếu đang gọi muse2api cục bộ mà chưa đặt MUSE_API_KEY, tự đọc data/api_key."""
    if os.environ.get("MUSE_API_KEY") or not _is_local_server():
        return
    kf = os.path.join(_muse_dir(), "data", "api_key")
    if os.path.isfile(kf):
        key = open(kf, encoding="utf-8").read().strip()
        if key:
            os.environ["MUSE_API_KEY"] = key


def _health_ok(timeout=2):
    try:
        with urllib.request.urlopen(root_url() + "/healthz", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_server_running(wait_s=20):
    """Nếu muse2api cục bộ chưa chạy, tự khởi động nền từ <ROOT>/muse2api/.venv."""
    _auto_load_local_api_key()
    if _health_ok():
        return
    if not _is_local_server() or os.environ.get("MUSE_AUTOSTART", "1") == "0":
        return
    mdir = _muse_dir()
    is_win = platform.system() == "Windows"
    py = os.path.join(mdir, ".venv", "Scripts", "python.exe") if is_win else os.path.join(mdir, ".venv", "bin", "python")
    if not os.path.isfile(py):
        return
    os.makedirs(os.path.join(mdir, "data"), exist_ok=True)
    log_path = os.path.join(mdir, "data", "muse2api-autostart.log")
    _log(f"muse2api chưa chạy — đang tự bật nền từ {mdir}...")
    logf = open(log_path, "ab")
    kw = {"cwd": mdir, "stdout": logf, "stderr": subprocess.STDOUT, "stdin": subprocess.DEVNULL}
    if is_win:
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kw["start_new_session"] = True
    subprocess.Popen([py, "-m", "muse2api"], **kw)
    deadline = time.time() + wait_s
    while time.time() < deadline:
        time.sleep(0.5)
        if _health_ok(timeout=2):
            _auto_load_local_api_key()
            _log(f"  [OK] muse2api đã tự bật tại {root_url()}")
            return
    _log(f"  [CẢNH BÁO] Đã bật muse2api nhưng chưa thấy /healthz sau {wait_s}s (xem {log_path})")


def call(method, path, body=None, timeout=900):
    url = path if path.startswith("http") else base_url() + path
    headers = {"Content-Type": "application/json", "User-Agent": "vidskill/1.0"}
    if os.environ.get("MUSE_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['MUSE_API_KEY']}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        raise MuseAPIError(
            f"muse2api lỗi HTTP {e.code} tại {url}: {e.read().decode(errors='replace')[:400]}"
        ) from e
    except urllib.error.URLError as e:
        raise MuseAPIError(
            f"Không kết nối được muse2api tại {url} ({e.reason}). Kiểm tra MUSE_HOST/MUSE_PORT và muse2api đang chạy."
        ) from e
    return json.loads(raw)


def download(url, dest):
    if url.startswith("/"):
        url = root_url() + url
    headers = {"User-Agent": "vidskill/1.0"}
    if os.environ.get("MUSE_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['MUSE_API_KEY']}"
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=900) as r:
        with open(tmp, "wb") as f:
            f.write(r.read())
    os.replace(tmp, dest)


def slugify_content(text, max_words=6, max_len=36):
    """Tạo đoạn tên file ngắn gọn, không dấu từ nội dung video/prompt."""
    if not text:
        return ""
    # Bỏ phần kỹ thuật phía sau như "Sound design: ..." hoặc câu dài
    head = re.split(r"(?:Sound design:|Audio:|Negative:|No text|No music|\.\s)", text, maxsplit=1, flags=re.I)[0]
    head = head.replace("đ", "d").replace("Đ", "d")
    head = unicodedata.normalize("NFKD", head)
    head = "".join(ch for ch in head if not unicodedata.combining(ch))
    words = re.findall(r"[a-zA-Z0-9]+", head.lower())
    if not words:
        return ""
    out = []
    total = 0
    for w in words[:max_words]:
        add = len(w) + (1 if out else 0)
        if out and total + add > max_len:
            break
        out.append(w)
        total += add
    return "_".join(out)[:max_len].strip("_")


def build_filename(n, content_text, ext, use_slug=True):
    slug = slugify_content(content_text) if use_slug else ""
    return f"{n:02d}_{slug}.{ext}" if slug else f"{n:02d}.{ext}"


def find_existing(out_dir, n, ext):
    """Tìm file đã tồn tại theo số thứ tự (01.mp4 hoặc 01_noi_dung.mp4)."""
    if not os.path.isdir(out_dir):
        return None
    pat = re.compile(rf"^0*{n}(?:_.*)?\.{re.escape(ext)}$", re.I)
    for name in sorted(os.listdir(out_dir)):
        if pat.match(name):
            full = os.path.join(out_dir, name)
            if os.path.isfile(full) and os.path.getsize(full) > 0:
                return full
    return None


def find_first_frame(first_frame_dir, n):
    if not first_frame_dir or not os.path.isdir(first_frame_dir):
        return None
    pat = re.compile(rf"^0*{n}(?:_.*)?\.(?:jpg|jpeg|png|webp)$", re.I)
    for name in sorted(os.listdir(first_frame_dir)):
        if pat.match(name):
            full = os.path.join(first_frame_dir, name)
            if os.path.isfile(full):
                return full
    return None


def gen_image(prompt, dest, size="16:9"):
    res = call("POST", "/images/generations", {
        "model": os.environ.get("MUSE_IMAGE_MODEL", "muse-image"), "prompt": prompt,
        "size": size, "response_format": "b64_json"})
    item = res["data"][0]
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    if item.get("b64_json"):
        open(dest, "wb").write(base64.b64decode(item["b64_json"]))
    else:
        download(item["url"], dest)
    return dest, None


def data_uri(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".").replace("jpg", "jpeg")
    return f"data:image/{ext};base64," + base64.b64encode(open(path, "rb").read()).decode()


def gen_video(prompt, dest, duration=6, size="16:9", first_frame=None, poll_interval=10, max_wait=1800):
    duration = min((d for d in DURATIONS if d >= duration), default=DURATIONS[-1])
    body = {"prompt": prompt, "duration": duration, "size": size}
    if os.environ.get("MUSE_VIDEO_MODEL"):
        body["model"] = os.environ["MUSE_VIDEO_MODEL"]
    if first_frame:
        # muse2api VideoCreateRequest nhận trường `image` (data URL hoặc http(s) URL)
        body["image"] = data_uri(first_frame)
    task = call("POST", "/videos", body)
    tid = task.get("id") or task.get("task_id")
    if not tid:
        raise MuseAPIError(f"muse2api không trả id task: {json.dumps(task)[:300]}")
    waited = 0
    while waited < max_wait:
        time.sleep(poll_interval)
        waited += poll_interval
        st = call("GET", f"/videos/{tid}")
        status = st.get("status")
        if status in ("succeeded", "completed"):
            url = (st.get("result") or {}).get("url") or (st.get("data") or [{}])[0].get("url")
            if not url:
                raise MuseAPIError(f"Task {tid} succeeded nhưng thiếu result.url: {json.dumps(st)[:300]}")
            download(url, dest)
            return dest, tid
        if status in ("failed", "error", "cancelled"):
            raise MuseAPIError(f"Muse tạo clip thất bại ({tid}): {json.dumps(st)[:300]}")
    raise MuseAPIError(f"Quá {max_wait // 60} phút chưa xong task {tid}")


def read_prompts(path):
    raw = open(path, encoding="utf-8").read().strip()
    out = []
    for p in re.split(r"\n\s*\n", raw):
        m = re.match(r"^\s*(\d+)\.\s+(.*)$", p.strip(), re.S)
        if m:
            out.append((int(m.group(1)), " ".join(m.group(2).split())))
    return out


def load_plan_labels(plan_path):
    if not plan_path or not os.path.exists(plan_path):
        return {}
    data = json.load(open(plan_path, encoding="utf-8"))
    return {int(s["n"]): s.get("narration", "") for s in data.get("slots", []) if "n" in s}


def _save_manifest(out_dir, records):
    path = os.path.join(out_dir, "manifest.json")
    ordered = sorted(records.values(), key=lambda r: r["n"])
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "items": ordered},
                  f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def cmd_batch(a):
    ensure_server_running()
    items = read_prompts(a.prompts)
    if not items:
        sys.exit(f"Không đọc được prompt nào (định dạng '1. ...') trong {a.prompts}")
    os.makedirs(a.out, exist_ok=True)
    ext = "mp4" if a.kind == "video" else "jpg"
    plan_labels = load_plan_labels(a.plan)

    records = {}
    todo = []
    for n, p in items:
        existing = find_existing(a.out, n, ext)
        if existing:
            records[n] = {
                "n": n, "filename": os.path.basename(existing), "status": "skipped_existing",
                "task_id": None, "elapsed_s": 0, "error": None, "prompt_preview": p[:120],
            }
            continue
        label_src = plan_labels.get(n) or p
        fname = build_filename(n, label_src, ext, use_slug=not a.no_slug)
        dest = os.path.join(a.out, fname)
        todo.append((n, p, dest, fname))

    workers = max(1, min(a.concurrency, len(todo) or 1))
    _log(f"{len(todo)}/{len(items)} {'clip' if a.kind == 'video' else 'ảnh'} cần tạo qua {base_url()} (song song: {workers})")
    if not todo:
        _save_manifest(a.out, records)
        return

    manifest_lock = threading.Lock()
    failures = []

    def run_one(idx, n, p, dest, fname):
        if idx > 0 and workers > 1:
            time.sleep(min(idx * 0.5, 3.0))
        t0 = time.time()
        last_err = None
        tid = None
        for attempt in range(a.retries + 1):
            try:
                if a.kind == "video":
                    ff = find_first_frame(a.first_frame_dir, n)
                    _, tid = gen_video(p, dest, a.duration, a.size, ff)
                else:
                    _, tid = gen_image(p, dest, a.size)
                elapsed = round(time.time() - t0, 1)
                _log(f"  [OK] #{n:02d} -> {fname} ({elapsed:.0f}s)")
                rec = {
                    "n": n, "filename": fname, "status": "ok", "task_id": tid,
                    "elapsed_s": elapsed, "error": None, "prompt_preview": p[:120],
                }
                with manifest_lock:
                    records[n] = rec
                    _save_manifest(a.out, records)
                return
            except Exception as exc:
                last_err = str(exc)
                if attempt < a.retries:
                    _log(f"  [RETRY {attempt + 1}/{a.retries}] #{n:02d} ({fname}): {last_err[:160]}")
                    time.sleep(5)
        elapsed = round(time.time() - t0, 1)
        _log(f"  [FAIL] #{n:02d} ({fname}): {last_err}")
        rec = {
            "n": n, "filename": fname, "status": "failed", "task_id": tid,
            "elapsed_s": elapsed, "error": last_err, "prompt_preview": p[:120],
        }
        with manifest_lock:
            records[n] = rec
            failures.append((n, last_err))
            _save_manifest(a.out, records)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_one, idx, n, p, dest, fname) for idx, (n, p, dest, fname) in enumerate(todo)]
        concurrent.futures.wait(futs)

    _save_manifest(a.out, records)
    ok_count = sum(1 for r in records.values() if r["status"] in ("ok", "skipped_existing"))
    _log(f"Hoàn tất: {ok_count}/{len(items)} file trong {a.out} (manifest.json đã lưu)")
    if failures:
        _log(f"Có {len(failures)} mục lỗi: {[n for n, _ in sorted(failures)]} — chạy lại cùng lệnh để thử lại riêng các mục này.")
        sys.exit(1)


def cmd_check(a):
    ensure_server_running()
    try:
        ready = call("GET", root_url() + "/readyz", timeout=15)
        res = call("GET", "/models", timeout=15)
        ids = [m.get("id") for m in res.get("data", [])]
        pool_info = ready.get("accounts") or ready.get("pool") or {}
        print(f"OK {base_url()}")
        print(f"  readyz: {json.dumps(ready, ensure_ascii=False)}")
        if pool_info:
            print(f"  pool:   {json.dumps(pool_info, ensure_ascii=False)}")
        print(f"  models: {', '.join(i for i in ids if i) or '(không liệt kê)'}")
    except MuseAPIError as e:
        print(e)
        sys.exit(1)


def cmd_image(a):
    ensure_server_running()
    try:
        dest, _ = gen_image(a.prompt, a.out, a.size)
        print(dest)
    except MuseAPIError as e:
        sys.exit(str(e))


def cmd_video(a):
    ensure_server_running()
    try:
        dest, tid = gen_video(a.prompt, a.out, a.duration, a.size, a.first_frame)
        print(f"{dest} (task={tid})")
    except MuseAPIError as e:
        sys.exit(str(e))


def main():
    load_env()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)

    p = sub.add_parser("image")
    p.add_argument("prompt")
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--size", default="16:9")
    p.set_defaults(fn=cmd_image)

    p = sub.add_parser("video")
    p.add_argument("prompt")
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--duration", type=int, default=6)
    p.add_argument("--size", default="16:9")
    p.add_argument("--first-frame")
    p.set_defaults(fn=cmd_video)

    p = sub.add_parser("batch")
    p.add_argument("prompts")
    p.add_argument("out")
    p.add_argument("--kind", choices=["video", "image"], default="video")
    p.add_argument("--duration", type=int, default=6)
    p.add_argument("--size", default="16:9")
    p.add_argument("--first-frame-dir")
    p.add_argument("--plan", help="Đường dẫn broll_plan.json để đặt tên file theo nội dung lời đọc")
    p.add_argument("--concurrency", type=int, default=3, help="Số clip gửi song song vào pool muse2api (mặc định 3)")
    p.add_argument("--retries", type=int, default=1, help="Số lần thử lại khi 1 clip lỗi (mặc định 1)")
    p.add_argument("--no-slug", action="store_true", help="Chỉ đặt tên 01.mp4 thay vì 01_noi_dung.mp4")
    p.set_defaults(fn=cmd_batch)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
