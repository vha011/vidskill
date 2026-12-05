#!/usr/bin/env python3
"""Tìm & tải video stock 16:9 miễn phí từ Internet (Pexels, Pixabay, Wikimedia Commons Video)
và khớp/cắt đoạn thông minh từ thư mục clip quay thật của người dùng.

Không cần thư viện ngoài (chỉ dùng Python stdlib + ffprobe).
Đọc tùy chọn PEXELS_API_KEY / PIXABAY_API_KEY từ biến môi trường hoặc file .env ở thư mục dự án / repo / <ROOT>.
"""
import json
import os
import re
import subprocess
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
UA = "HoplitePromoMontage/2.0 (https://github.com/; tourism-montage-engine)"

STOP_WORDS = {
    "the", "and", "for", "with", "from", "into", "over", "near", "city", "vietnam",
    "shot", "view", "clip", "video", "wide", "close", "aerial", "drone", "cinematic",
    "cua", "tai", "nhung", "mot", "cac", "thanh", "pho", "va", "voi", "trong", "tren",
}


def strip_accents(text):
    s = unicodedata.normalize("NFD", str(text or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower()


def tokenize(text):
    raw = re.findall(r"[a-z0-9]{2,}", strip_accents(text))
    return {w for w in raw if w not in STOP_WORDS}


def load_env_keys(*search_dirs):
    """Đọc PEXELS_API_KEY và PIXABAY_API_KEY từ os.environ hoặc .env."""
    keys = {
        "PEXELS_API_KEY": os.environ.get("PEXELS_API_KEY", "").strip(),
        "PIXABAY_API_KEY": os.environ.get("PIXABAY_API_KEY", "").strip(),
    }
    for d in search_dirs:
        if not d:
            continue
        p = os.path.join(d, ".env")
        if not os.path.isfile(p):
            continue
        try:
            for line in open(p, encoding="utf-8", errors="ignore"):
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k in keys and not keys[k] and v:
                    keys[k] = v
        except OSError:
            pass
    return keys


def ffprobe_info(path):
    """Trả về (width, height, duration) của file media."""
    r = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height:format=duration",
            "-of", "json", path,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return 0, 0, 0.0
    try:
        data = json.loads(r.stdout)
        st = (data.get("streams") or [{}])[0]
        w = int(st.get("width") or 0)
        h = int(st.get("height") or 0)
        dur = float((data.get("format") or {}).get("duration") or 0.0)
        return w, h, dur
    except Exception:
        return 0, 0, 0.0


def _http_get(url, headers=None, timeout=20):
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _download(url, dst, headers=None, timeout=45):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".part"
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as f:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            f.write(chunk)
    w, h, dur = ffprobe_info(tmp)
    if w < 480 or h < 270 or dur < 0.8:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False
    os.replace(tmp, dst)
    return True


# ---------------------------------------------------------------- Online Stock Video

def search_pexels_video(query, api_key, used_urls=None):
    if not api_key or not query:
        return None
    used = used_urls if used_urls is not None else set()
    q = urllib.parse.urlencode({"query": query, "orientation": "landscape", "per_page": 8})
    url = f"https://api.pexels.com/videos/search?{q}"
    try:
        data = json.loads(_http_get(url, headers={"Authorization": api_key}).decode("utf-8"))
    except Exception:
        return None
    for vid in data.get("videos", []):
        if int(vid.get("width") or 0) < int(vid.get("height") or 1):
            continue
        files = [
            f for f in vid.get("video_files", [])
            if f.get("file_type") == "video/mp4" and int(f.get("width") or 0) >= 1280
            and int(f.get("width") or 0) > int(f.get("height") or 0)
        ]
        files.sort(key=lambda f: abs(int(f.get("width") or 0) - 1920))
        if not files:
            continue
        link = files[0].get("link")
        if not link or link in used:
            continue
        user = (vid.get("user") or {}).get("name") or "Pexels"
        page = vid.get("url") or ""
        return {
            "url": link,
            "ext": ".mp4",
            "origin": "Pexels Video",
            "credit": f"Pexels Video by {user} (Free License) {page}".strip(),
        }
    return None


def search_pixabay_video(query, api_key, used_urls=None):
    if not api_key or not query:
        return None
    used = used_urls if used_urls is not None else set()
    q = urllib.parse.urlencode({"key": api_key, "q": query[:100], "per_page": 8, "safesearch": "true"})
    url = f"https://pixabay.com/api/videos/?{q}"
    try:
        data = json.loads(_http_get(url).decode("utf-8"))
    except Exception:
        return None
    for hit in data.get("hits", []):
        vids = hit.get("videos") or {}
        chosen = vids.get("medium") or vids.get("large") or vids.get("small")
        if not chosen or not chosen.get("url"):
            continue
        if int(chosen.get("width") or 0) < int(chosen.get("height") or 1):
            continue
        link = chosen["url"]
        if link in used:
            continue
        user = hit.get("user") or "Pixabay"
        page = hit.get("pageURL") or ""
        return {
            "url": link,
            "ext": ".mp4",
            "origin": "Pixabay Video",
            "credit": f"Pixabay Video by {user} (Pixabay License) {page}".strip(),
        }
    return None


def search_commons_video(query, used_urls=None):
    """Tìm video thật (WebM/MP4) trên Wikimedia Commons — không cần API key."""
    if not query:
        return None
    used = used_urls if used_urls is not None else set()
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:video",
        "gsrlimit": 8,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    try:
        data = json.loads(_http_get(url, timeout=18).decode("utf-8"))
    except Exception:
        return None
    pages = list((data.get("query") or {}).get("pages", {}).values())
    for pg in pages:
        infos = pg.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = str(info.get("mime") or "")
        if not mime.startswith("video/"):
            continue
        w, h = int(info.get("width") or 0), int(info.get("height") or 0)
        size = int(info.get("size") or 0)
        if w < 640 or w <= h or size > 65 * 1024 * 1024:
            continue
        link = info.get("url")
        if not link or link in used:
            continue
        meta = info.get("extmetadata") or {}
        lic = (meta.get("LicenseShortName") or {}).get("value") or "CC"
        author = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value") or "").strip()[:60]
        ext = os.path.splitext(urllib.parse.urlparse(link).path)[1].lower()
        if ext not in VIDEO_EXT:
            ext = ".webm"
        return {
            "url": link,
            "ext": ext,
            "origin": "Wikimedia Video",
            "credit": f"{pg.get('title', '')} — {author} ({lic}) {info.get('descriptionurl', '')}".strip(),
        }
    return None


def fetch_stock_video(query, cache_dir, shot_num, keys, used_urls=None):
    """Thử lần lượt Pexels -> Pixabay -> Wikimedia Commons Video."""
    if not query:
        return None
    used = used_urls if used_urls is not None else set()
    os.makedirs(cache_dir, exist_ok=True)
    for fn in (
        lambda: search_pexels_video(query, keys.get("PEXELS_API_KEY", ""), used),
        lambda: search_pixabay_video(query, keys.get("PIXABAY_API_KEY", ""), used),
        lambda: search_commons_video(query, used),
    ):
        cand = fn()
        if not cand:
            continue
        dst = os.path.join(cache_dir, f"stock_{shot_num:02d}{cand['ext']}")
        try:
            if _download(cand["url"], dst):
                used.add(cand["url"])
                return {
                    "file": dst,
                    "origin": cand["origin"],
                    "credit": cand["credit"],
                }
        except Exception:
            continue
    return None


# ---------------------------------------------------------------- Smart Folder Matcher

class FolderPool:
    """Quản lý thư mục clip raw của người dùng:
    1) Khớp số thứ tự `01_*.mp4` (ưu tiên cao nhất, giữ tương thích cũ)
    2) Khớp theo từ khóa tên file / thư mục con với tags, địa danh, photo, video_query
    3) Nếu bật auto_fill: tự chia cắt nhiều đoạn (subclip offset) không trùng nhau từ các clip dài
    """

    def __init__(self, folders, auto_fill=False):
        self.auto_fill = auto_fill
        self.files = []
        self.numbered = {}
        seen = set()
        for folder in folders:
            if not folder or not os.path.isdir(folder):
                continue
            for root_dir, _, names in os.walk(folder):
                for name in sorted(names):
                    low = name.lower()
                    if not low.endswith(VIDEO_EXT + IMAGE_EXT):
                        continue
                    p = os.path.abspath(os.path.join(root_dir, name))
                    if p in seen or os.path.getsize(p) == 0:
                        continue
                    seen.add(p)
                    m = re.match(r"^0*(\d+)(?:_.*)?\.[a-z0-9]+$", name, re.I)
                    if m and os.path.abspath(root_dir) == os.path.abspath(folder):
                        num = int(m.group(1))
                        self.numbered.setdefault(num, p)
                    is_vid = low.endswith(VIDEO_EXT)
                    _, _, dur = ffprobe_info(p) if is_vid else (0, 0, 0.0)
                    rel = os.path.relpath(p, folder)
                    self.files.append({
                        "path": p,
                        "name": name,
                        "tokens": tokenize(os.path.splitext(rel)[0]),
                        "is_video": is_vid,
                        "dur": dur,
                        "next_offset": 0.35,
                        "uses": 0,
                    })

    def _claim(self, entry, shot_dur=2.5):
        offset = entry["next_offset"]
        if entry["is_video"] and entry["dur"] > 0:
            if offset + 1.2 > entry["dur"]:
                offset = max(0.0, (entry["uses"] * 1.3) % max(0.5, entry["dur"] - 1.2))
            entry["next_offset"] = offset + max(2.2, shot_dur + 0.6)
        entry["uses"] += 1
        return entry["path"], round(offset, 2)

    def pick(self, shot_num, shot_dict, shot_dur=2.5):
        if shot_num in self.numbered:
            return self.numbered[shot_num], None, "footage/"

        q_parts = [
            shot_dict.get("tags", ""),
            shot_dict.get("place_vi", ""),
            shot_dict.get("place_en", ""),
            shot_dict.get("video_query", ""),
            shot_dict.get("photo", ""),
            shot_dict.get("prompt", ""),
        ]
        q_tokens = tokenize(" ".join(str(x) for x in q_parts if x))
        best, best_score = None, 0.0
        for e in self.files:
            overlap = len(q_tokens & e["tokens"])
            if overlap <= 0:
                continue
            has_room = (not e["is_video"]) or (e["dur"] <= 0) or (e["next_offset"] + 1.2 < e["dur"])
            score = overlap * 3.0 + (2.0 if e["is_video"] else 0.0) - e["uses"] * 1.4 + (1.0 if has_room else -2.0)
            if score > best_score:
                best_score = score
                best = e
        if best is not None and best_score >= 2.0:
            p, off = self._claim(best, shot_dur)
            return p, off, f"folder-match ({best['name']})"

        if self.auto_fill:
            vids = [e for e in self.files if e["is_video"]]
            pool = vids if vids else self.files
            if pool:
                pool_sorted = sorted(pool, key=lambda x: (x["uses"], x["next_offset"]))
                chosen = pool_sorted[0]
                p, off = self._claim(chosen, shot_dur)
                return p, off, f"folder-slice ({chosen['name']}@{off}s)"

        return None, None, ""
