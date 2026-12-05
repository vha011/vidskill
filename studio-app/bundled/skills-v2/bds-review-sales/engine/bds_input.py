"""Bảng nhập liệu (INPUT.md hoặc .csv) -> storyboard.json cho preset bds-review-sales.

Nguyên tắc Strict Mode: CHỈ dùng thông tin người dùng cung cấp. Ô trống = bỏ phần đó,
TUYỆT ĐỐI không tự bịa số lô, kích thước, lợi ích hay câu quảng cáo không có nguồn.
"""
import csv
import io
import os
import re
import subprocess
import unicodedata

import bds_styles as ST

SCENE_IDS = ["mo-dau", "lo-dat", "vi-tri", "dia-chi", "hanh-chinh", "khu-vuc", "thong-so", "quy-dat",
             "tour", "ha-tang", "mat-duong", "ket-noi", "kcn", "tien-ich", "song", "di-chuyen",
             "tong-ket", "loi-ich", "lien-he"]

SCENE_ALIAS = {"vi-tri": "lo-dat", "thong-so": "quy-dat", "tour": "ha-tang"}

FLOW_ORDER = {
    "location-first": ["mo-dau", "lo-dat", "dia-chi", "hanh-chinh", "khu-vuc", "quy-dat", "ha-tang",
                       "mat-duong", "ket-noi", "kcn", "tien-ich", "song", "di-chuyen", "tong-ket",
                       "loi-ich", "lien-he"],
    "property-tour": ["mo-dau", "quy-dat", "ha-tang", "mat-duong", "lo-dat", "dia-chi", "hanh-chinh",
                      "khu-vuc", "tien-ich", "ket-noi", "song", "di-chuyen", "kcn", "tong-ket",
                      "loi-ich", "lien-he"],
    "investor-brief": ["mo-dau", "quy-dat", "mat-duong", "ket-noi", "kcn", "ha-tang", "lo-dat",
                       "dia-chi", "hanh-chinh", "khu-vuc", "tien-ich", "song", "di-chuyen", "tong-ket",
                       "loi-ich", "lien-he"],
    "quick-highlight": ["mo-dau", "ha-tang", "quy-dat", "lo-dat", "mat-duong", "tien-ich", "ket-noi",
                        "di-chuyen", "loi-ich", "lien-he"],
}

VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}

GROUP = {  # loại địa điểm -> cảnh
    "ket-noi": {"duong", "quoc-lo", "tinh-lo", "huong-lo", "cao-toc", "cau", "ben-xe", "ga", "metro"},
    "kcn": {"kcn", "khu-cong-nghiep"},
    "tien-ich": {"truong", "truong-hoc", "mam-non", "nha-tre", "nha-van-hoa", "cho", "uy-ban", "ubnd", "cong-an",
                 "benh-vien", "tram-y-te", "sieu-thi", "tttm", "cong-vien", "chua", "nha-tho", "tien-ich"},
    "song": {"song", "ho", "kenh", "bien"},
    "di-chuyen": {"trung-tam", "tp", "thanh-pho", "san-bay"},
}


def slugify(s):
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = s.replace("đ", "d")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def fold(s):
    s = str(s or "").replace("Đ", "D").replace("đ", "d")
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower().strip()


# ---------------------------------------------------------------- đọc bảng

def _split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def read_tables(path):
    """Trả list bảng; mỗi bảng = list dict theo tiêu đề cột (đã bỏ dấu, chữ thường)."""
    text = open(path, encoding="utf-8-sig").read()
    tables = []
    if path.lower().endswith(".csv"):
        # CSV: các bảng cách nhau bằng dòng trống, dòng đầu mỗi bảng là tiêu đề
        for block in re.split(r"\n\s*\n", text.strip()):
            rows = list(csv.reader(io.StringIO(block)))
            rows = [r for r in rows if any(c.strip() for c in r)]
            if len(rows) >= 2:
                head = [fold(h) for h in rows[0]]
                tables.append([dict(zip(head, [c.strip() for c in r])) for r in rows[1:]])
        return tables
    cur = None
    for line in text.splitlines():
        if line.strip().startswith("|"):
            cells = _split_row(line)
            if cur is None:
                cur = {"head": [fold(c) for c in cells], "rows": []}
            elif all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            else:
                cur["rows"].append(dict(zip(cur["head"], cells)))
        elif cur is not None:
            tables.append(cur["rows"])
            cur = None
    if cur is not None:
        tables.append(cur["rows"])
    return tables


def _is_placeholder(v):
    v = (v or "").strip()
    if not v or v in ("-", "—", "...", "…"):
        return True
    if re.fullmatch(r"\[[^\]]*\]|<[^>]*>", v):
        return True
    fv = fold(v)
    if fv.startswith(("trong =", "bo trong", "dien ", "vd:", "vi du:")):
        return True
    return False


def _col(row, *names):
    for n in names:
        for k, v in row.items():
            if k.startswith(n):
                v = re.sub(r"<!--.*?-->", "", v or "").strip()
                return "" if _is_placeholder(v) else v
    return ""


def classify(tables):
    info, places, benefits, photos, script = {}, [], [], [], []
    for t in tables:
        if not t:
            continue
        keys = set(t[0].keys())
        if any(k.startswith("muc") for k in keys) and any(k.startswith("noi dung") for k in keys):
            for r in t:
                k, v = _col(r, "muc"), _col(r, "noi dung")
                if k:
                    info[fold(k)] = v
        elif any(k.startswith("loai") for k in keys) and any(k.startswith("ten") for k in keys):
            places += [r for r in t if _col(r, "ten")]
        elif any(k.startswith("icon") for k in keys):
            benefits += [r for r in t if _col(r, "tieu de", "cau doc")]
        elif any(k.startswith("canh") for k in keys) and not any(k.startswith(("anh", "file", "media", "video", "hinh")) for k in keys):
            script += [r for r in t if _col(r, "canh")]
        elif any(k.startswith(("anh", "file", "media", "video", "hinh")) for k in keys):
            photos += [r for r in t if _col(r, "file", "anh", "media", "video", "hinh")]
    return info, places, benefits, photos, script


def get(info, *names, default=""):
    for n in names:
        n = fold(n)
        for k, v in info.items():
            if k.startswith(n) and v:
                return v
    return default


# ---------------------------------------------------------------- đọc cho TTS

ABBR = [
    (r"\bTP\.\s*HCM\b", "Thành phố Hồ Chí Minh"), (r"\bHCM\b", "Hồ Chí Minh"), (r"\bTP\.?\s", "thành phố "),
    (r"\bP\.\s*", "phường "), (r"\bQ\.\s*", "quận "), (r"\bTX\.\s*", "thị xã "), (r"\bTT\.\s*", "thị trấn "),
    (r"\bĐ\.\s*", "đường "), (r"\bTL\.?\s*(?=\d)", "tỉnh lộ "), (r"\bQL\.?\s*(?=\d)", "quốc lộ "),
    (r"\bHL\.?\s*(?=\d)", "hương lộ "), (r"\bĐT\.?\s*(?=\d)", "đường tỉnh "), (r"\bKCN\b", "khu công nghiệp"),
    (r"\bKDC\b", "khu dân cư"), (r"\bUBND\b", "ủy ban nhân dân"), (r"\bBĐS\b", "bất động sản"),
    (r"\bTTTM\b", "trung tâm thương mại"), (r"\bSHR\b", "sổ hồng riêng"),
    (r"\bPN\b", "phòng ngủ"), (r"\bWC\b", "nhà vệ sinh"), (r"\bPK\b", "phòng khách"),
]


def speakable(s):
    s = str(s)
    for pat, rep in ABBR:
        s = re.sub(pat, rep, s)
    s = re.sub(r"(\d)\s*(m²|m2)\b", r"\1 mét vuông", s)
    s = re.sub(r"(\d)\s*km\b", r"\1 ki lô mét", s)
    s = re.sub(r"(\d)\s*m\b", r"\1 mét", s)
    s = re.sub(r"(\d)\s*%", r"\1 phần trăm", s)
    s = re.sub(r"(\d)\s*[–—-]\s*(\d)", r"\1 đến \2", s)
    s = re.sub(r"\s+[–—]\s+(?=\d)", " đến ", s)
    s = re.sub(r"[“”\"«»]", "", s)
    s = re.sub(r"\s*/\s*", ", ", s)
    return re.sub(r"\s+", " ", s).strip()


def sentences(text):
    parts = re.split(r"(?<=[.!?…])\s+|\n+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def _end(s):
    s = s.strip().rstrip(",;")
    return s if s[-1:] in ".!?…" else s + "."


def _lower_first(s):
    return s[:1].lower() + s[1:] if s and not s[:2].isupper() else s


def _q(s):
    s = s.strip().strip("“”\"")
    return f"“{s.upper()}”"


def is_video_file(path):
    return os.path.splitext(str(path or "").lower())[1] in VIDEO_EXTS


def probe_duration(abs_path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", abs_path],
            capture_output=True, text=True, timeout=15,
        ).stdout.strip()
        return round(float(out), 2) if out else 0.0
    except Exception:
        return 0.0


def _parse_num(s):
    m = re.findall(r"\d+(?:[.,]\d+)?", str(s or ""))
    vals = [float(x.replace(",", ".")) for x in m]
    return sum(vals) / len(vals) if vals else None


def _parse_pair(s):
    """Tách '22 / 2' hoặc 'nhạc / phụ đề'."""
    parts = [x.strip() for x in re.split(r"/", str(s or ""))]
    return parts[0] if parts else "", parts[1] if len(parts) > 1 else ""


# ---------------------------------------------------------------- giá -> dạng chữ cho TTS

_VI_ONES = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _vi_under_1000(n):
    if n < 10:
        return _VI_ONES[n]
    if n < 20:
        return "mười" if n == 10 else "mười " + ("lăm" if n == 15 else _VI_ONES[n - 10])
    if n < 100:
        t, u = divmod(n, 10)
        s = _VI_ONES[t] + " mươi"
        if u == 0:
            return s
        if u == 1:
            return s + " mốt"
        if u == 5:
            return s + " lăm"
        return s + " " + _VI_ONES[u]
    h, r = divmod(n, 100)
    s = _VI_ONES[h] + " trăm"
    if r == 0:
        return s
    if r < 10:
        return s + " lẻ " + _VI_ONES[r]
    return s + " " + _vi_under_1000(r)


def _vi_amount(num):
    m = re.fullmatch(r"(\d+)(?:[.,](\d+))?", num)
    if not m or int(m.group(1)) > 999:
        return None
    words = _vi_under_1000(int(m.group(1)))
    if m.group(2):
        words += " phẩy " + " ".join(_VI_ONES[int(d)] for d in m.group(2))
    return words


def _say_money(value):
    """Giá dạng số ('19,5 tỷ') -> dạng chữ cho câu đọc ('mười chín phẩy năm
    tỷ đồng') để TTS đọc đúng; không nhận diện trọn vẹn thì giữ nguyên."""
    t = " ".join(str(value or "").split())
    if not t:
        return t
    low = fold(t)
    segs = re.findall(r"(\d+(?:[.,]\d+)?)\s*(ty|trieu|nghin)\b", low)
    rest = re.sub(r"\d+(?:[.,]\d+)?\s*(ty|trieu|nghin)\b", " ", low)
    rest = re.sub(r"\b(dong|d)\b", " ", rest).strip(" .,")
    if not segs or rest:
        return t
    unit_words = {"ty": "tỷ", "trieu": "triệu", "nghin": "nghìn"}
    parts = []
    for num, unit in segs:
        w = _vi_amount(num)
        if w is None:
            return t
        parts.append(f"{w} {unit_words[unit]}")
    return " ".join(parts) + " đồng"


# ---------------------------------------------------------------- bảng -> storyboard

def build_storyboard(path, proj, style_override="", hook_override="", camera_override="", flow_override=""):
    info, places_rows, ben_rows, photo_rows, script_rows = classify(read_tables(path))
    warnings = []
    I = lambda *n, default="": get(info, *n, default=default)

    site = I("vi tri bat dong san", "vi tri lo dat", "vi tri nha", "vi tri", "toa do")
    if not site:
        warnings.append("Thiếu 'Vị trí' (link Google Maps hoặc 'vĩ độ, kinh độ'). Không làm được bản đồ.")

    def media_ok(p):
        return bool(p) and os.path.isfile(os.path.join(proj, p))

    media = []
    for r in photo_rows:
        src = _col(r, "file", "anh", "media", "video", "hinh")
        if media_ok(src):
            kind = "video" if is_video_file(src) else "image"
            item = {
                "src": src,
                "kind": kind,
                "caption": _col(r, "chu", "mo ta", "tieu de"),
                "role": slugify(_col(r, "khu vuc", "canh", "vai tro", "vi tri")),
                "say": _col(r, "cau doc"),
            }
            trim_raw = _parse_num(_col(r, "tu giay", "bat dau", "start", "trim"))
            if trim_raw is not None:
                item["trim"] = max(0.0, trim_raw)
            if kind == "video":
                dur = probe_duration(os.path.join(proj, src))
                if dur > 0:
                    item["dur"] = dur
            media.append(item)
        elif src:
            warnings.append(f"Không thấy file tư liệu '{src}' trong thư mục dự án (bỏ qua).")

    so_lo_raw = I("so lo / so day", "so lo")
    so_lo_part, so_day_part = _parse_pair(so_lo_raw)
    so_lo_num = _parse_num(so_lo_part)
    so_lo = int(round(so_lo_num)) if so_lo_num and so_lo_num >= 1 else None
    so_day_num = _parse_num(I("so day") or so_day_part)
    so_day = int(round(so_day_num)) if so_day_num and so_day_num >= 1 else None

    nhac_raw = I("nhac / phu de", "nhac")
    nhac_part, pd_part = _parse_pair(nhac_raw)
    mood = (nhac_part or "upbeat").strip().lower()
    if not mood:
        mood = "upbeat"
    phu_de_raw = I("phu de") or pd_part or "khong"

    ket_cau = I("ket cau", "so tang")
    cong_nang = I("phong ngu", "cong nang", "so phong")
    huong = I("huong")
    hien_trang = I("hien trang", "noi that")
    dt_dat = I("dien tich dat", "dien tich")
    dt_sd = I("dien tich su dung", "dien tich san")
    kich_thuoc = I("kich thuoc")
    mt_raw = I("mat tien (m)", "mat tien (chu)", "mat tien")
    mt_num = _parse_num(I("mat tien (m)") or mt_raw)
    mt_text = I("mat tien (chu)")
    if not mt_text and mt_raw:
        m_disp = re.search(r"hiển thị\s*:\s*(.+)$", mt_raw, re.I)
        mt_text = m_disp.group(1).strip() if m_disp else mt_raw
    dep_num = _parse_num(I("chieu sau"))

    has_building = bool(ket_cau or cong_nang or dt_sd)
    has_multi_lots = bool(so_lo and so_lo > 1)
    prop_type = ST.resolve_property_type(
        slugify(I("loai hinh", "loai bds", "loai tai san")),
        has_multi_lots=has_multi_lots,
        has_building_specs=has_building,
    )
    pt_cfg = ST.PROPERTY_TYPES[prop_type]

    style_req = slugify(style_override or I("phong cach", "style", "theme"))
    hook_req = slugify(hook_override or I("kieu mo dau", "mo dau", "hook"))
    camera_req = slugify(camera_override or I("camera", "goc quay"))
    flow_req = slugify(flow_override or I("nhip kich ban", "bo cuc", "flow"))
    if style_req == "auto":
        style_req = ""
    if hook_req == "auto":
        hook_req = ""
    if camera_req == "auto":
        camera_req = ""
    if flow_req == "auto":
        flow_req = ""

    pres = ST.pick_presentation(
        prop_type, has_media=bool(media), proj=proj,
        style_req=style_req, hook_req=hook_req, camera_req=camera_req, flow_req=flow_req,
    )

    hero_media = next((m for m in media if m["role"] in ("mo-dau", "hook", "hero", "mat-tien")), None)
    if not hero_media and media:
        hero_media = media[0]
    road_media = next((m for m in media if m["role"] in ("mat-duong", "duong", "hem")), None)
    if not road_media and len(media) >= 2:
        road_media = media[-1]
    elif not road_media and media:
        road_media = media[0]
    tour_media = [m for m in media if m["role"] not in ("so-do",)]
    if not tour_media:
        tour_media = list(media)

    sb = {
        "title": I("ten du an", "tieu de", default=f"Review {pt_cfg['label']}"),
        "property_type": prop_type,
        "style": pres["style"],
        "hook": pres["hook"],
        "camera": pres["camera"],
        "flow": pres["flow"],
        "voice": I("giong doc"),
        "mood": mood,
        "captions": fold(phu_de_raw) in ("co", "yes", "bat", "on", "true"),
        "site": site,
        "site_label": I("nhan vi tri", "nhan lo dat", default=pt_cfg["site_label"]).upper(),
        "plan": {},
        "places": {},
        "scenes": [],
    }

    # Sơ đồ phân lô / ranh thửa: CHỈ tạo khi có số liệu thật (không bao giờ tự bịa 20 lô)
    plan_img = I("anh so do")
    if plan_img and not media_ok(plan_img):
        warnings.append(f"Không thấy ảnh sơ đồ '{plan_img}' (bỏ qua).")
        plan_img = ""
    angle_num = _parse_num(I("goc xoay")) or 0.0
    road_side = "right" if "phai" in fold(I("duong chinh nam ben", default="trai")) else "left"
    if plan_img:
        sb["plan"] = {"image": plan_img, "angle": angle_num, "road_side": road_side}
        if so_lo:
            sb["plan"]["lots"] = so_lo
        if mt_num:
            sb["plan"]["frontage_m"] = mt_num
        if dep_num:
            sb["plan"]["depth_m"] = dep_num
    elif prop_type == "quy-dat" and so_lo and so_lo > 1:
        sb["plan"] = {
            "lots": so_lo,
            "rows": so_day or (2 if so_lo >= 6 else 1),
            "frontage_m": mt_num or 5.0,
            "depth_m": dep_num or 20.0,
            "angle": angle_num,
            "road_side": road_side,
        }
    elif prop_type == "dat-le" and mt_num and dep_num:
        sb["plan"] = {
            "lots": 1,
            "rows": 1,
            "frontage_m": mt_num,
            "depth_m": dep_num,
            "angle": angle_num,
            "road_side": road_side,
        }

    # Địa điểm
    groups = {g: [] for g in GROUP}
    giap = I("giap ranh")
    for r in places_rows:
        name = _col(r, "ten")
        loai = slugify(_col(r, "loai")) or "tien-ich"
        key = slugify(name)[:40] or f"p{len(sb['places'])}"
        p = {"name": name, "type": loai, "dist": _col(r, "khoang cach"), "say": _col(r, "cau doc"),
             "note": _col(r, "chu tren hinh"), "query": _col(r, "ten tim") or name}
        coords = _col(r, "toa do")
        if coords:
            p["coords"] = coords
        ph = _col(r, "anh")
        if ph:
            if media_ok(ph):
                p["photo"] = ph
            else:
                warnings.append(f"Không thấy ảnh '{ph}' của '{name}' (sẽ dùng ảnh vệ tinh cận cảnh).")
        sb["places"][key] = p
        for g, types in GROUP.items():
            if loai in types:
                groups[g].append(key)
                break
        else:
            groups["tien-ich"].append(key)
    if giap and "giap-ranh" not in sb["places"]:
        sb["places"]["giap-ranh"] = {"name": giap, "type": "tp", "query": giap, "max_km": 80}

    P = sb["places"]
    custom = {}
    for r in script_rows:
        raw_sid = slugify(_col(r, "canh"))
        sid = SCENE_ALIAS.get(raw_sid, raw_sid)
        custom.setdefault(sid, {"say": [], "keys": []})
        custom[sid]["say"] += sentences(_col(r, "cau doc"))
        kw = _col(r, "tu khoa", "chu tren hinh")
        if kw:
            custom[sid]["keys"] += [k.strip() for k in re.split(r"[;\n]", kw) if k.strip()]

    scenes_map = {}

    def add(sid, sc, say):
        c = custom.get(sid, {})
        sc["id"] = sid
        sc["say"] = c.get("say") or [_end(s) for s in say if s]
        if c.get("keys"):
            sc["keywords"] = c["keys"]
            if sc["type"] not in ("lot-card", "spec-card", "photos", "media-tour", "benefits"):
                sc["quotes"] = [{"text": _q(k), "pos": "bottom" if i % 2 == 0 else "top",
                                 "color": "white" if i % 2 == 0 else "yellow"} for i, k in enumerate(c["keys"][:2])]
        if sc["say"]:
            scenes_map[sid] = sc

    gia, phap_ly = I("gia ban"), I("phap ly")
    cu = I("dia chi cu", "dia chi")
    moi = I("dia chi moi")
    short_addr = moi or cu

    pre_price = I("chu truoc gia", default="GIÁ BÁN:" if gia else "").upper()
    hook_say = []
    if gia:
        gia_say = _say_money(gia)
        lead = f"{sb['title']}, giá {gia_say}" if sb["title"] and not sb["title"].lower().startswith("review ") else f"Giá bán {gia_say}"
        if phap_ly:
            lead += f", {_lower_first(phap_ly)}"
        hook_say.append(lead)
    elif sb["title"] and not sb["title"].lower().startswith("review "):
        hook_say.append(sb["title"] + (f", {_lower_first(phap_ly)}" if phap_ly else ""))
    if hook_say:
        hook_mode = pres["hook"]
        price_obj = {"pre": pre_price, "value": gia or sb["title"].upper(), "sub": phap_ly.upper()}
        badge = pt_cfg["label"].upper()
        if hook_mode == "media-hero" and hero_media:
            add("mo-dau", {"type": "media-hook", "media": hero_media, "badge": badge,
                           "subtitle": short_addr, "price": price_obj}, hook_say)
        elif hook_mode == "split-showcase" and hero_media:
            add("mo-dau", {"type": "split-hook", "media": hero_media, "badge": badge,
                           "subtitle": short_addr, "price": price_obj}, hook_say)
        elif hook_mode == "minimal-card":
            add("mo-dau", {"type": "minimal-hook", "media": hero_media, "badge": badge,
                           "subtitle": short_addr, "price": price_obj, "dim": 0.48}, hook_say)
        else:
            add("mo-dau", {"type": "hook", "price": price_obj, "badge": badge}, hook_say)

    if so_lo and so_lo > 1:
        site_say = [f"Vị trí {pt_cfg['label']} gồm {so_lo} lô trên bản đồ vệ tinh"]
    elif short_addr:
        site_say = [f"Vị trí {pt_cfg['label']} tại {short_addr} trên bản đồ vệ tinh"]
    else:
        site_say = [f"Vị trí {pt_cfg['label']} trên bản đồ vệ tinh"]
    add("lo-dat", {"type": "site", "plan": bool(sb["plan"])}, site_say)

    big = [x.strip().upper() for x in re.split(r"/|\n", I("chu lon dia chi")) if x.strip()]
    if not big and cu:
        big = [re.sub(r"^(xã|phường|thị trấn|huyện|quận)\s+", "", x.strip(), flags=re.I).upper() for x in cu.split(",")][:2]
    if cu:
        area = [{"query": I("tim ranh gioi dia chi cu"), "color": "green"}] if I("tim ranh gioi dia chi cu") else []
        add("dia-chi", {"type": "area", "big_text": big, "areas": area, "zoom": 13.6}, [f"Tọa lạc tại {cu}"])
    if moi:
        q = I("tim ranh gioi dia chi moi") or moi
        lab = [x.strip().upper() for x in moi.split(",")][:2]
        add("hanh-chinh", {"type": "area", "areas": [{"query": q, "color": "purple", "label": lab}]},
            [f"Thuộc {moi}" + (f", giáp ranh {giap}" if giap else "")])
    tinh = I("tinh / thanh pho", "tinh", "thanh pho")
    if tinh:
        sc = {"type": "region", "areas": [{"query": tinh, "color": "green"}], "pois": ["giap-ranh"] if giap else []}
        add("khu-vuc", sc, [I("cau khu vuc", default=f"Thuộc {tinh}")])

    noi_khu = I("duong noi khu")
    rows = []
    kpis = []
    if so_lo and so_lo > 1:
        rows.append(["Quy mô:", f"{so_lo} lô"])
        kpis.append(["QUY MÔ", f"{so_lo} lô"])
    if dt_dat:
        lbl = "Diện tích đất:" if has_building else "Diện tích:"
        rows.append([lbl, dt_dat])
        kpis.append(["DIỆN TÍCH", dt_dat])
    if dt_sd:
        rows.append(["Diện tích sử dụng:", dt_sd])
        kpis.append(["SÀN SỬ DỤNG", dt_sd])
    if kich_thuoc:
        rows.append(["Kích thước:", kich_thuoc])
    elif mt_text:
        mt_disp = mt_text if re.search(r"[a-zA-Zà-ỹ]", mt_text) else mt_text + " mét"
        if dep_num and not so_lo:
            dep_str = f"{dep_num:g}".replace(".", ",")
            rows.append(["Kích thước:", f"{mt_disp} × {dep_str} m"])
        else:
            rows.append(["Mặt tiền:", mt_disp])
    if ket_cau:
        rows.append(["Kết cấu:", ket_cau])
        kpis.append(["KẾT CẤU", ket_cau])
    if cong_nang:
        rows.append(["Công năng:", cong_nang])
        kpis.append(["CÔNG NĂNG", cong_nang])
    if huong:
        rows.append(["Hướng:", huong])
    if hien_trang:
        rows.append(["Hiện trạng:", hien_trang])
    if phap_ly:
        rows.append(["Pháp lý:", phap_ly])
        if len(kpis) < 3:
            kpis.append(["PHÁP LÝ", phap_ly])
    notes = [x.strip().upper() for x in re.split(r",|\n", noi_khu) if x.strip()]

    spec_say = []
    if rows or notes:
        if so_lo and so_lo > 1:
            spec_say.append(f"Quỹ đất gồm {so_lo} lô" + (f", diện tích {dt_dat}" if dt_dat else ""))
        elif dt_dat or kich_thuoc or mt_text:
            parts = []
            if dt_dat:
                parts.append(f"diện tích {dt_dat}")
            if kich_thuoc:
                parts.append(f"kích thước {kich_thuoc}")
            elif mt_text:
                parts.append(f"mặt tiền {mt_text if re.search(r'[a-zA-Zà-ỹ]', mt_text) else mt_text + ' mét'}")
            spec_say.append(f"Thông số {pt_cfg['label']}: " + ", ".join(parts))
        detail_parts = []
        if ket_cau:
            detail_parts.append(f"kết cấu {_lower_first(ket_cau)}")
        if cong_nang:
            detail_parts.append(_lower_first(cong_nang))
        if dt_sd:
            detail_parts.append(f"diện tích sử dụng {dt_sd}")
        if huong:
            detail_parts.append(f"hướng {_lower_first(huong)}")
        if hien_trang:
            detail_parts.append(_lower_first(hien_trang))
        if noi_khu:
            detail_parts.append(_lower_first(noi_khu))
        if detail_parts:
            spec_say.append(", ".join(detail_parts[:4]))
            if len(detail_parts) > 4:
                spec_say.append(", ".join(detail_parts[4:]))
        card_title = f"QUỸ ĐẤT GỒM {so_lo} LÔ" if (so_lo and so_lo > 1) else pt_cfg["card_title"]
        spec_sc = {
            "type": "spec-card",
            "title": card_title,
            "rows": rows[:6],
            "kpis": kpis[:3],
            "notes": notes[:2],
            "show_plan": bool(sb["plan"]),
        }
        if not sb["plan"] and hero_media and hero_media["kind"] == "image":
            spec_sc["hero_image"] = hero_media["src"]
        add("quy-dat", spec_sc, spec_say)

    ha_tang = I("ha tang")
    if tour_media:
        has_vid = any(m["kind"] == "video" for m in tour_media)
        tour_layout = "full-bleed" if (has_vid or ST.get_style(pres["style"])["tour_layout"] == "full-bleed" or len(tour_media) > 3) else "collage"
        items_use = tour_media[:6] if tour_layout == "full-bleed" else tour_media[:3]
        tour_say = []
        for m in items_use:
            if m.get("say"):
                tour_say.append(m["say"])
            elif m.get("caption"):
                tour_say.append(m["caption"])
        if ha_tang and not any(fold(ha_tang[:15]) in fold(s) for s in tour_say):
            tour_say.append(f"Hạ tầng {_lower_first(ha_tang)}")
        if not tour_say:
            tour_say = [f"Hình ảnh thực tế {pt_cfg['label']}"]
        add("ha-tang", {"type": "media-tour", "items": items_use, "layout": tour_layout}, tour_say)
    elif ha_tang:
        add("ha-tang", {"type": "site", "zoom": 19.2, "plan": bool(sb["plan"]),
                        "quotes": [{"text": _q(ha_tang), "pos": "bottom"}]},
            [f"Hạ tầng {_lower_first(ha_tang)}"])

    duong = I("duong truoc nha", "duong truoc lo", "duong truoc")
    if duong:
        lab = re.sub(r"^đường\s+", "Đ. ", duong, flags=re.I).upper()
        sc = {"type": "road", "plan": bool(sb["plan"]),
              "lines": [{"road": I("tim duong truoc lo", "tim duong truoc nha") or duong, "style": "road", "label": lab}]}
        if road_media:
            sc["media"] = road_media
            if road_media["kind"] == "image":
                sc["photo"] = road_media["src"]
        add("mat-duong", sc, [f"Nằm trên trục {_lower_first(duong)}" + (f", {_lower_first(I('lo gioi'))}" if I("lo gioi") else "")])

    # Kết nối
    if groups["ket-noi"]:
        lines, callouts, say = [], [], []
        styles = ["magenta", "orange", "cyan"]
        for i, k in enumerate(groups["ket-noi"]):
            p = P[k]
            if p["type"] in ("cau", "ben-xe", "ga", "metro"):
                lines.append({"to": k, "mode": "drive", "style": "cyan"})
                callouts.append(k)
                say.append(p["say"] or f"Kết nối tới {p['name']}" + (f", {p['dist']}" if p["dist"] else ""))
            else:
                tag = re.sub(r"^(đường|quốc lộ|tỉnh lộ|hương lộ)\s*", lambda m: {"quốc lộ": "QL. ", "tỉnh lộ": "TL. ", "hương lộ": "HL. "}.get(m.group(1).lower(), "Đ. "), p["name"], flags=re.I).upper()
                lines.append({"road": p["query"], "to": k, "mode": "drive", "style": styles[i % 2], "tag": tag})
                say.append(p["say"] or f"Kết nối ra {p['name']}" + (f", {p['dist']}" if p["dist"] else ""))
        add("ket-noi", {"type": "connect", "lines": lines, "callouts": callouts}, say)
    if groups["kcn"]:
        names = [P[k]["name"] for k in groups["kcn"]]
        cols = ["red", "purple", "blue"]
        sc = {"type": "connect",
              "areas": [{"query": P[k]["query"], "place": k, "color": cols[i % 3]} for i, k in enumerate(groups["kcn"])],
              "pois": groups["kcn"][:4],
              "callouts": groups["kcn"][:3]}
        first = P[groups["kcn"][0]]
        far = f", khoảng {first['dist']}" if len(names) == 1 and first["dist"] else ""
        add("kcn", sc, [first["say"] or ("Gần khu công nghiệp " + ", ".join(names) + far)])
    if groups["tien-ich"]:
        ks = groups["tien-ich"][:6]
        r = I("ban kinh tien ich", default="")
        names = ", ".join(P[k]["name"] for k in ks)
        lines = [{"to": ks[0], "style": "yellow", "label": r.upper()}] if r else []
        add("tien-ich", {"type": "nearby", "pois": ks, "lines": lines},
            [I("cau dan cu"),  # chỉ nói về dân cư/an ninh khi người dùng điền
             (f"Trong bán kính {r} có " if r else "Gần các tiện ích như ") + names])
    if groups["song"]:
        p = P[groups["song"][0]]
        quotes = [{"text": _q(p["note"]), "pos": "bottom", "color": "yellow"}] if p.get("note") else []
        say_song = p["say"] or (f"Gần {p['name']}" + (f", cách {p['dist']}" if p["dist"] else ""))
        add("song", {"type": "quote", "lines": [{"river": p["query"], "style": "river"}], "quotes": quotes}, [say_song])
    if groups["di-chuyen"]:
        lines, areas, pois, quotes, say = [], [], [], [], []
        for k in groups["di-chuyen"][:3]:
            p = P[k]
            if p["type"] == "san-bay":
                areas.append({"query": p["query"], "place": k, "color": "blue"})
                pois.append(k)
            else:
                lines.append({"to": k, "mode": "drive", "style": "yellow", "label": p["dist"].upper()})
                pois.append(k)
            if p["note"]:
                quotes.append({"text": _q(p["note"]), "pos": "bottom", "color": "red"})
            say.append(p["say"] or (f"Khoảng {p['dist']} đến {p['name']}" if p["dist"] else f"Kết nối tới {p['name']}"))
        add("di-chuyen", {"type": "travel", "lines": lines, "areas": areas, "pois": pois, "quotes": quotes[:1]}, say)
    allk = [k for k in P if k != "giap-ranh" and P[k]["type"] not in GROUP["song"]]
    if len(allk) >= 3:
        parts = [x for g, x in (("ket-noi", "các trục đường kết nối"), ("kcn", "khu công nghiệp"),
                                ("tien-ich", "tiện ích lân cận"), ("song", "khu vực sông hồ")) if groups[g]]
        adv = I("cau tong ket") or (f"Tổng quan vị trí {pt_cfg['label']} cùng " + ", ".join(parts or ["các điểm lân cận"]))
        add("tong-ket", {"type": "overview", "pois": allk[:8]}, [adv])

    # Điểm nổi bật / Lợi ích (STRICT: không tự bịa lợi ích hay gán nhãn giả lên ảnh)
    items, say = [], []
    for r in ben_rows:
        ph = []
        for a, b in (("anh 1", "chu anh 1"), ("anh 2", "chu anh 2")):
            src = _col(r, a)
            if media_ok(src):
                ph.append({"src": src, "kind": "video" if is_video_file(src) else "image", "caption": _col(r, b)})
        items.append({"icon": slugify(_col(r, "icon")) or "house", "title": _col(r, "tieu de").upper(), "photos": ph})
        say.append(_col(r, "cau doc") or _col(r, "tieu de"))
    if not items:
        nh = I("ngan hang ho tro")
        if nh:
            items.append({"icon": "bank", "title": f"NGÂN HÀNG HỖ TRỢ VAY ĐẾN {nh.upper()}", "photos": []})
            say.append(f"Ngân hàng hỗ trợ vay lên đến {nh}")
    if items:
        add("loi-ich", {"type": "benefits", "items": items}, say)

    default_cta_text = f"Liên hệ ngay / Để {pt_cfg['cta_action']}"
    cta = [x.strip().upper() for x in re.split(r"/|\n", I("cau keu goi", default=default_cta_text)) if x.strip()]
    default_cta_say = f"Liên hệ ngay để nhận thông tin chi tiết và {pt_cfg['cta_action']}."
    add("lien-he", {"type": "cta", "plan": bool(sb["plan"]),
                    "cta": {"line1": cta[0], "line2": cta[1] if len(cta) > 1 else "",
                            "phone": I("so dien thoai")}},
        [I("cau lien he", default=default_cta_say)])

    order = FLOW_ORDER.get(pres["flow"], FLOW_ORDER["location-first"])
    ordered = [scenes_map[sid] for sid in order if sid in scenes_map]
    if pres["flow"] != "quick-highlight":
        for sid, sc in scenes_map.items():
            if sid not in order:
                ordered.append(sc)
    sb["scenes"] = ordered
    known = set(SCENE_IDS)
    for sid in custom:
        if sid not in known:
            warnings.append(f"Bảng lời đọc có cảnh '{sid}' không hợp lệ. Dùng một trong: {', '.join(SCENE_IDS)}")
    return sb, warnings
