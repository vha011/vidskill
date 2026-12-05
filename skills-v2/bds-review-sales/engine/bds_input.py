"""Bảng nhập liệu (INPUT.md hoặc .csv) -> storyboard.json cho preset bds-review-sales.

Người dùng / AI chỉ cần điền bảng. Mọi thứ còn lại (kịch bản, lời đọc, cảnh, bản đồ) do engine tự sinh.
Bảng được nhận diện theo tiêu đề cột, không phụ thuộc thứ tự bảng trong file.
"""
import csv
import io
import os
import re
import unicodedata

SCENE_IDS = ["mo-dau", "lo-dat", "dia-chi", "hanh-chinh", "khu-vuc", "quy-dat", "ha-tang", "mat-duong",
             "ket-noi", "kcn", "tien-ich", "song", "di-chuyen", "tong-ket", "loi-ich", "lien-he"]

GROUP = {  # loại địa điểm -> cảnh
    "ket-noi": {"duong", "quoc-lo", "tinh-lo", "huong-lo", "cao-toc", "cau", "ben-xe", "ga"},
    "kcn": {"kcn", "khu-cong-nghiep"},
    "tien-ich": {"truong", "truong-hoc", "mam-non", "nha-tre", "nha-van-hoa", "cho", "uy-ban", "ubnd", "cong-an",
                 "benh-vien", "tram-y-te", "sieu-thi", "tttm", "cong-vien", "chua", "nha-tho", "tien-ich"},
    "song": {"song", "ho", "kenh"},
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


def _col(row, *names):
    for n in names:
        for k, v in row.items():
            if k.startswith(n):
                v = re.sub(r"<!--.*?-->", "", v or "").strip()
                return "" if v in ("-", "—", "...", "…") else v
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
        elif any(k.startswith("canh") for k in keys):
            script += [r for r in t if _col(r, "canh")]
        elif any(k.startswith("anh") for k in keys):
            photos += [r for r in t if _col(r, "anh")]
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

def build_storyboard(path, proj):
    info, places_rows, ben_rows, photo_rows, script_rows = classify(read_tables(path))
    warnings = []
    I = lambda *n, default="": get(info, *n, default=default)

    site = I("vi tri lo dat", "vi tri", "toa do lo")
    if not site:
        warnings.append("Thiếu 'Vị trí lô đất' (link Google Maps hoặc 'vĩ độ, kinh độ'). Không làm được bản đồ.")

    def photo_ok(p):
        return p and os.path.isfile(os.path.join(proj, p))

    photos = []
    for r in photo_rows:
        src = _col(r, "anh")
        if photo_ok(src):
            photos.append({"src": src, "caption": _col(r, "chu")})
        elif src:
            warnings.append(f"Không thấy ảnh '{src}' trong thư mục dự án (bỏ qua).")

    sb = {
        "title": I("ten du an", default="Review bất động sản"),
        "voice": I("giong doc"),
        "mood": I("nhac", default="upbeat") or "upbeat",
        "captions": fold(I("phu de", default="khong")) in ("co", "yes", "bat", "on", "true"),
        "site": site,
        "site_label": I("nhan lo dat", default="VỊ TRÍ QUỸ ĐẤT").upper(),
        "plan": {},
        "places": {},
        "scenes": [],
    }

    # Sơ đồ phân lô
    def num(s, d):
        m = re.findall(r"\d+(?:[.,]\d+)?", str(s or ""))
        vals = [float(x.replace(",", ".")) for x in m]
        return sum(vals) / len(vals) if vals else d
    so_lo = int(num(I("so lo"), 0))
    if not so_lo:
        warnings.append("Thiếu 'Số lô' trong INPUT.md: không nêu số lô trong lời đọc và không vẽ sơ đồ phân lô — không tự mặc định số lô.")
    sb["plan"] = {"lots": so_lo, "rows": int(num(I("so day"), 2)), "frontage_m": num(I("mat tien (m)", "mat tien"), 5),
                  "depth_m": num(I("chieu sau"), 20), "angle": num(I("goc xoay"), 0),
                  "road_side": "right" if "phai" in fold(I("duong chinh nam ben", default="trai")) else "left"}
    if I("anh so do"):
        sb["plan"]["image"] = I("anh so do")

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
            if photo_ok(ph):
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
        sid = slugify(_col(r, "canh"))
        custom.setdefault(sid, {"say": [], "keys": []})
        custom[sid]["say"] += sentences(_col(r, "cau doc"))
        kw = _col(r, "tu khoa", "chu tren hinh")
        if kw:
            custom[sid]["keys"] += [k.strip() for k in re.split(r"[;\n]", kw) if k.strip()]

    scenes = []

    def add(sid, sc, say):
        c = custom.get(sid, {})
        sc["id"] = sid
        sc["say"] = c.get("say") or [_end(s) for s in say if s]
        if c.get("keys"):
            sc["keywords"] = c["keys"]
            if sc["type"] not in ("lot-card", "photos", "benefits"):
                sc["quotes"] = [{"text": _q(k), "pos": "bottom" if i % 2 == 0 else "top",
                                 "color": "white" if i % 2 == 0 else "yellow"} for i, k in enumerate(c["keys"][:2])]
        if sc["say"]:
            scenes.append(sc)

    gia, phap_ly = I("gia ban"), I("phap ly")
    add("mo-dau", {"type": "hook", "price": {"pre": I("chu truoc gia", default="GIÁ CHỈ HƠN:").upper(), "value": gia,
                                             "sub": phap_ly.upper()}},
        [f"Giá chỉ từ {_say_money(gia)}" + (f", {_lower_first(phap_ly)}" if phap_ly else ""),
         "Cơ hội sở hữu tài sản giá tốt ngay thời điểm này"] if gia else [])
    add("lo-dat", {"type": "site"}, [f"Đây là quỹ đất {so_lo} lô có vị trí cực đẹp" if so_lo else "Đây là quỹ đất có vị trí cực đẹp"])

    cu, moi = I("dia chi cu"), I("dia chi moi")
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
            [f"Nay là {moi}" + (f", khu vực giáp ranh {giap}" if giap else "")])
    tinh = I("tinh / thanh pho", "tinh", "thanh pho")
    if tinh:
        sc = {"type": "region", "areas": [{"query": tinh, "color": "green"}], "pois": ["giap-ranh"] if giap else []}
        add("khu-vuc", sc, [I("cau khu vuc", default=f"Thuộc {tinh}")])

    dt, mt, noi_khu = I("dien tich"), I("mat tien (chu)", "mat tien"), I("duong noi khu")
    rows = []
    if dt:
        rows.append(["Diện tích đa dạng:", dt])
    if mt:
        rows.append(["Mặt tiền từ:", mt if re.search(r"[a-zA-Zà-ỹ]", mt) else mt + " mét"])
    notes = [x.strip().upper() for x in re.split(r",|\n", noi_khu) if x.strip()]
    say = []
    if so_lo:
        say.append(f"Quỹ đất gồm {so_lo} lô" + (f", diện tích đa dạng từ {dt}" if dt else ""))
    elif dt:
        say.append(f"Diện tích đa dạng từ {dt}")
    if mt or noi_khu:
        say.append(", ".join(x for x in [f"Mặt tiền từ {rows[-1][1]}" if mt else "", _lower_first(noi_khu)] if x))
    add("quy-dat", {"type": "lot-card", "title": f"QUỸ ĐẤT GỒM {so_lo} LÔ" if so_lo else "QUỸ ĐẤT", "rows": rows, "notes": notes}, say)

    ha_tang = I("ha tang")
    if ha_tang:
        if photos:
            add("ha-tang", {"type": "photos", "photos": photos[:3]}, [f"Hạ tầng {_lower_first(ha_tang)}"])
        else:
            add("ha-tang", {"type": "site", "zoom": 19.2, "quotes": [{"text": _q(ha_tang), "pos": "bottom"}]},
                [f"Hạ tầng {_lower_first(ha_tang)}"])

    duong = I("duong truoc lo", "duong truoc")
    if duong:
        lab = re.sub(r"^đường\s+", "Đ. ", duong, flags=re.I).upper()
        sc = {"type": "road", "lines": [{"road": I("tim duong truoc lo") or duong, "style": "road", "label": lab}]}
        if photos:
            sc["photo"] = photos[-1]["src"]
        add("mat-duong", sc, [f"Nằm trên trục {_lower_first(duong)}" + (f", {_lower_first(I('lo gioi'))}" if I("lo gioi") else "")])

    # Kết nối
    if groups["ket-noi"]:
        lines, callouts, say = [], [], []
        styles = ["magenta", "orange", "cyan"]
        for i, k in enumerate(groups["ket-noi"]):
            p = P[k]
            if p["type"] == "cau":
                lines.append({"to": k, "mode": "drive", "style": "cyan"})
                callouts.append(k)
                say.append(p["say"] or f"Thuận tiện di chuyển qua {p['name']}" + (f", {p['dist']}" if p["dist"] else ""))
            else:
                tag = re.sub(r"^(đường|quốc lộ|tỉnh lộ|hương lộ)\s*", lambda m: {"quốc lộ": "QL. ", "tỉnh lộ": "TL. ", "hương lộ": "HL. "}.get(m.group(1).lower(), "Đ. "), p["name"], flags=re.I).upper()
                lines.append({"road": p["query"], "to": k, "mode": "drive", "style": styles[i % 2], "tag": tag})
                say.append(p["say"] or f"Kết nối nhanh ra {p['name']}" + (f", {p['dist']}" if p["dist"] else ""))
        add("ket-noi", {"type": "connect", "lines": lines, "callouts": callouts}, say)
    if groups["kcn"]:
        names = [P[k]["name"] for k in groups["kcn"]]
        cols = ["red", "purple", "blue"]
        sc = {"type": "connect", "areas": [{"query": P[k]["query"], "place": k, "color": cols[i % 3], "radius_m": 700}
                                           for i, k in enumerate(groups["kcn"])], "callouts": groups["kcn"][:3]}
        first = P[groups["kcn"][0]]
        far = f", chỉ khoảng {first['dist']}" if len(names) == 1 and first["dist"] else ""
        add("kcn", sc, [first["say"] or ("Dễ dàng tiếp cận các khu công nghiệp lớn như " + ", ".join(names) + far)])
    if groups["tien-ich"]:
        ks = groups["tien-ich"][:6]
        r = I("ban kinh tien ich", default="")
        names = ", ".join(P[k]["name"] for k in ks)
        lines = [{"to": ks[0], "style": "yellow", "label": r.upper()}] if r else []
        add("tien-ich", {"type": "nearby", "pois": ks, "lines": lines},
            [I("cau dan cu"),  # chỉ nói về dân cư/an ninh khi người dùng điền
             (f"Trong bán kính khoảng {r}, đầy đủ tiện ích như " if r else "Gần các tiện ích như ") + names])
    if groups["song"]:
        p = P[groups["song"][0]]
        add("song", {"type": "quote", "lines": [{"river": p["query"], "style": "river"}],
                     "quotes": [{"text": "“MANG LẠI KHÔNG GIAN SỐNG THOÁNG MÁT – TRONG LÀNH”", "pos": "bottom"},
                                {"text": "“…PHÙ HỢP ĐỂ AN CƯ HOẶC NGHỈ DƯỠNG”", "pos": "top", "color": "yellow"}]},
            [p["say"] or f"Đặc biệt, khu vực gần {p['name']} mang lại không gian sống thoáng mát, trong lành",
             "Phù hợp để an cư hoặc nghỉ dưỡng"])
    if groups["di-chuyen"]:
        lines, areas, pois, quotes, say = [], [], [], [], []
        for k in groups["di-chuyen"][:3]:
            p = P[k]
            if p["type"] == "san-bay":
                areas.append({"query": p["query"], "place": k, "color": "blue", "radius_m": 900})
                pois.append(k)
            else:
                lines.append({"to": k, "mode": "drive", "style": "yellow", "label": p["dist"].upper()})
                pois.append(k)
            if p["note"]:
                quotes.append({"text": _q(p["note"]), "pos": "bottom", "color": "red"})
            say.append(p["say"] or (f"Chỉ khoảng {p['dist']} đến {p['name']}" if p["dist"] else f"Gần {p['name']}"))
        add("di-chuyen", {"type": "travel", "lines": lines, "areas": areas, "pois": pois, "quotes": quotes[:1]}, say)
    allk = [k for k in P if k != "giap-ranh" and P[k]["type"] not in GROUP["song"]]
    if len(allk) >= 3:
        parts = [x for g, x in (("ket-noi", "kết nối thuận tiện"), ("kcn", "gần các khu công nghiệp"),
                                ("tien-ich", "tiện ích xung quanh"), ("song", "gần sông thoáng mát")) if groups[g]]
        adv = I("cau tong ket") or ("Với lợi thế " + ", ".join(parts or ["vị trí kết nối thuận tiện"]))
        add("tong-ket", {"type": "overview", "pois": allk[:8]}, [adv])

    # Lợi ích
    items, say = [], []
    for i, r in enumerate(ben_rows):
        ph = []
        for a, b in (("anh 1", "chu anh 1"), ("anh 2", "chu anh 2")):
            if photo_ok(_col(r, a)):
                ph.append({"src": _col(r, a), "caption": _col(r, b)})
        items.append({"icon": slugify(_col(r, "icon")) or "house", "title": _col(r, "tieu de").upper(), "photos": ph})
        say.append(_col(r, "cau doc") or _col(r, "tieu de"))
    if not items:
        nh = I("ngan hang ho tro")
        cyc = lambda i: [photos[i % len(photos)]] if photos else []
        items = [{"icon": "handshake", "title": "QUỸ ĐẤT LÀ LỰA CHỌN PHÙ HỢP ĐỂ", "photos": [
                    {"src": photos[0]["src"], "caption": "Xây Nhà Ở"}] if photos else []},
                 {"icon": "map", "title": "GIỮ ĐẤT SINH LỜI, ĐÓN ĐẦU TIỀM NĂNG TĂNG GIÁ", "photos": cyc(1)}]
        say = ["Quỹ đất là lựa chọn phù hợp để xây nhà ở hoặc nhà trọ",
               "Hoặc giữ đất sinh lời, đón đầu tiềm năng tăng giá trong thời gian tới"]
        if nh:
            items.append({"icon": "dollar", "title": f"NGÂN HÀNG HỖ TRỢ LÊN ĐẾN {nh.upper()} GIÁ TRỊ", "photos": cyc(2)})
            say.append(f"Ngân hàng hỗ trợ lên đến {nh} giá trị")
    add("loi-ich", {"type": "benefits", "items": items}, say)

    cta = [x.strip().upper() for x in re.split(r"/|\n", I("cau keu goi", default="Liên hệ ngay hôm nay / Để xem đất trực tiếp nhé")) if x.strip()]
    add("lien-he", {"type": "cta", "cta": {"line1": cta[0], "line2": cta[1] if len(cta) > 1 else "",
                                          "phone": I("so dien thoai")}},
        [I("cau lien he", default="Liên hệ ngay hôm nay để xem đất trực tiếp và giữ lô đẹp nhất nhé!")])

    sb["scenes"] = scenes
    known = set(SCENE_IDS)
    for sid in custom:
        if sid not in known:
            warnings.append(f"Bảng lời đọc có cảnh '{sid}' không hợp lệ. Dùng một trong: {', '.join(SCENE_IDS)}")
    return sb, warnings
