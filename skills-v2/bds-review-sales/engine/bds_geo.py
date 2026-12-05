#!/usr/bin/env python3
"""Phần bản đồ của preset bds-review-sales (chỉ dùng thư viện chuẩn + ffmpeg).

- Đọc tọa độ từ "lat, lon", link Google Maps (kể cả link rút gọn), độ-phút-giây.
- Tìm địa điểm / ranh giới / tên đường / sông qua Nominatim (OSM), luôn ưu tiên gần lô đất.
- Chỉ đường ô tô qua OSRM; sông qua Overpass (lỗi thì lấy hình học Nominatim).
- Tải ảnh vệ tinh Esri World Imagery thành các tầng zoom (L{z}.jpg) để làm cú zoom kiểu Google Earth.
Mọi kết quả mạng được cache ở ~/.cache/vidskill/bds để chạy lại không tải lại.
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = "vidskill-bds-review/1.0 (local video builder)"
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "vidskill", "bds")
ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}?blankTile=false"
CLARITY = "https://clarity.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}?blankTile=false"
TILE_SOURCES = [("esri-clarity", CLARITY), ("esri", ESRI)]
ESRI_CREDIT = "Ảnh vệ tinh: Esri, Maxar, Earthstar Geographics"
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
MAX_Z = 19
LAYER_COLS, LAYER_ROWS = 8, 12
W, H, SX, SY = 1080, 1920, 540.0, 960.0

# ---------------------------------------------------------------- toán bản đồ

def to_norm(lat, lon):
    s = math.sin(math.radians(max(-85.0, min(85.0, lat))))
    return (lon + 180.0) / 360.0, 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)


def dist_m(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def m_per_px(lat, z):
    return 156543.03392 * math.cos(math.radians(lat)) / (2 ** z)


def to_screen(view, ll):
    cx, cy = to_norm(*view["c"])
    x, y = to_norm(ll[0], ll[1])
    k = 256 * 2 ** view["z"]
    return SX + (x - cx) * k, SY + (y - cy) * k


def fit_view(points, box_w=760, box_h=1000, zmin=6.0, zmax=19.6):
    xs, ys = zip(*[to_norm(p[0], p[1]) for p in points])
    dx, dy = max(xs) - min(xs), max(ys) - min(ys)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    z = zmax
    if dx > 0 or dy > 0:
        z = math.log2(min(box_w / max(dx * 256, 1e-12), box_h / max(dy * 256, 1e-12)))
    lon = cx * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * cy))))
    return [lat, lon], round(max(zmin, min(zmax, z)), 2)


# ---------------------------------------------------------------- đọc tọa độ

def _dms(s):
    m = re.findall(r"(\d+)[°º]\s*(\d+)['′]\s*([\d.]+)[\"″]?\s*([NSEW])", s, re.I)
    if len(m) < 2:
        return None
    vals = []
    for d, mi, se, hemi in m[:2]:
        v = int(d) + int(mi) / 60 + float(se) / 3600
        vals.append(-v if hemi.upper() in "SW" else v)
    return vals if abs(vals[0]) <= 90 else [vals[1], vals[0]]


def _resolve_url(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.geturl() + " " + r.read(200000).decode("utf-8", "ignore")
    except Exception:
        return url


def parse_coords(v):
    """Trả [lat, lon] hoặc None. Nhận list, dict{lat,lon}, chuỗi 'lat, lon', DMS, link Google Maps."""
    if v is None:
        return None
    if isinstance(v, dict):
        if "lat" in v and "lon" in v:
            return [float(v["lat"]), float(v["lon"])]
        v = v.get("maps") or v.get("url") or v.get("coords")
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return [float(v[0]), float(v[1])]
    if not isinstance(v, str) or not v.strip():
        return None
    s = urllib.parse.unquote(v.strip())
    if s.lower().startswith("http"):
        if not re.search(r"@-?\d+\.\d+,-?\d+\.\d+|!3d-?\d+\.\d+|[?&](q|ll|query|destination)=-?\d", s):
            s = urllib.parse.unquote(_resolve_url(s))
        for pat in (r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", r"@(-?\d+\.\d+),(-?\d+\.\d+)",
                    r"[?&](?:q|ll|query|destination)=(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)",
                    r"center=(-?\d+\.\d+)%2C(-?\d+\.\d+)"):
            m = re.search(pat, s)
            if m:
                return [float(m.group(1)), float(m.group(2))]
    d = _dms(s)
    if d:
        return d
    m = re.search(r"(-?\d{1,2}\.\d{3,})\s*[,; ]\s*(-?\d{2,3}\.\d{3,})", s)
    if m:
        return [float(m.group(1)), float(m.group(2))]
    return None


# ---------------------------------------------------------------- mạng + cache

_last_call = {}


def _get(url, kind="", data=None, timeout=30, retries=2):
    gap = {"nominatim": 1.1, "osrm": 0.4, "overpass": 1.0}.get(kind, 0)
    err = None
    for attempt in range(retries + 1):
        if gap:
            wait = _last_call.get(kind, 0) + gap - time.time()
            if wait > 0:
                time.sleep(wait)
            _last_call[kind] = time.time()
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept-Language": "vi,en"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            err = e
        except Exception as e:  # mạng chập chờn
            err = e
        time.sleep(1.5 * (attempt + 1))
    print(f"  [mạng] lỗi {kind}: {err}")
    return None


def _cached(key, fetch):
    os.makedirs(os.path.join(CACHE, "json"), exist_ok=True)
    p = os.path.join(CACHE, "json", hashlib.sha1(key.encode("utf-8")).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    val = fetch()
    if val is not None:
        json.dump(val, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return val


_GENERIC = {"duong", "pho", "cau", "khu", "cong", "nghiep", "kcn", "truong", "hoc", "mam", "non", "tieu", "trung",
            "tam", "thanh", "thi", "xa", "phuong", "quan", "huyen", "tinh", "tp", "cho", "san", "bay", "song", "so",
            "nha", "van", "hoa", "uy", "ban", "nhan", "dan", "benh", "vien", "sieu", "ap", "the", "va", "lo", "huong",
            "quoc", "cu", "moi", "vietnam", "viet", "nam"}


def _fold(s):
    import unicodedata
    s = str(s or "").replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", s)


def name_matches(query, result):
    """Kết quả Nominatim phải chứa mọi từ đặc trưng của tên tìm (bỏ từ chung như 'đường', 'khu công nghiệp')."""
    want = [w for w in _fold(query) if w not in _GENERIC]
    if not want:
        want = _fold(query)
    got = set(_fold(result.get("name") or "") + _fold((result.get("display_name") or "").split(",")[0]))
    return all(w in got for w in want)


def nominatim(q, near, radius_km, geom=False, threshold=0.0002, limit=6, strict=True):
    """Tìm theo tên, ưu tiên kết quả trong bán kính radius_km quanh `near`. Trả list kết quả (gần trước)."""
    out = []
    for bounded in (1, 0):
        params = {"q": q, "format": "jsonv2", "limit": limit, "countrycodes": "vn", "accept-language": "vi"}
        if geom:
            params.update({"polygon_geojson": 1, "polygon_threshold": threshold})
        if near:
            d = max(0.02, radius_km / 111.0)
            params.update({"viewbox": f"{near[1]-d},{near[0]+d},{near[1]+d},{near[0]-d}", "bounded": bounded})
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)

        def fetch(url=url):
            raw = _get(url, "nominatim")
            return json.loads(raw) if raw else None
        res = _cached(url, fetch) or []
        for r in res:
            ll = [float(r["lat"]), float(r["lon"])]
            r["_ll"] = ll
            r["_km"] = dist_m(ll, near) / 1000 if near else 0
        out = [r for r in res if (not near or r["_km"] <= radius_km) and (not strict or name_matches(q, r))]
        if out or not near:
            break
    return out


def osrm_route(a, b):
    url = (f"https://router.project-osrm.org/route/v1/driving/{a[1]:.6f},{a[0]:.6f};{b[1]:.6f},{b[0]:.6f}"
           "?overview=full&geometries=geojson")

    def fetch():
        raw = _get(url, "osrm")
        if not raw:
            return None
        j = json.loads(raw)
        if j.get("code") != "Ok" or not j.get("routes"):
            return None
        r = j["routes"][0]
        return {"line": [[c[1], c[0]] for c in r["geometry"]["coordinates"]],
                "m": r["distance"], "s": r["duration"]}
    return _cached(url, fetch)


def overpass_river(name, near, radius_km=12):
    d = radius_km / 111.0
    bbox = f"{near[0]-d},{near[1]-d},{near[0]+d},{near[1]+d}"
    nm = re.sub(r"^(sông|song|kênh|rạch)\s+", "", name.strip(), flags=re.I)
    q = f'[out:json][timeout:25];way["waterway"~"river|canal"]["name"~"{nm}",i]({bbox});out geom;'

    def fetch():
        for host in OVERPASS:
            raw = _get(host, "overpass", data=urllib.parse.urlencode({"data": q}).encode(), timeout=40, retries=1)
            if raw:
                try:
                    els = json.loads(raw).get("elements", [])
                except ValueError:
                    continue
                lines = [[[p["lat"], p["lon"]] for p in e.get("geometry", [])] for e in els]
                return [ln for ln in lines if len(ln) > 1]
        return None
    return _cached("overpass:" + q, fetch) or []


def geom_lines(g):
    if not g:
        return []
    t, c = g.get("type"), g.get("coordinates")
    conv = lambda ring: [[p[1], p[0]] for p in ring]
    if t == "LineString":
        return [conv(c)]
    if t == "MultiLineString":
        return [conv(r) for r in c]
    if t == "Polygon":
        return [conv(r) for r in c]
    if t == "MultiPolygon":
        return [conv(r) for poly in c for r in poly]
    return []


def geom_polys(g):
    if not g:
        return []
    t, c = g.get("type"), g.get("coordinates")
    conv = lambda ring: [[p[1], p[0]] for p in ring]
    if t == "Polygon":
        return [conv(c[0])]
    if t == "MultiPolygon":
        return [conv(p[0]) for p in c]
    return []


def circle(ll, r_m, n=36):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append([ll[0] + (r_m * math.sin(a)) / 111320.0,
                    ll[1] + (r_m * math.cos(a)) / (111320.0 * math.cos(math.radians(ll[0])))])
    return out


# ---------------------------------------------------------------- giải quyết storyboard -> geo.json

def shape_id(spec):
    keys = ("query", "place", "radius_m", "allow_circle", "from", "to", "mode", "road", "river", "points")
    sub = {k: spec[k] for k in keys if k in spec}
    return hashlib.sha1(json.dumps(sub, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def resolve_point(ref, sb, geo):
    """ref: 'site' | key trong places | [lat,lon] | chuỗi tọa độ."""
    if ref in (None, "site", "lo-dat"):
        return geo["site"]
    if isinstance(ref, str) and ref in geo.get("places", {}):
        return geo["places"][ref]
    return parse_coords(ref)


def resolve_geo(sb, proj, log=print):
    site = parse_coords(sb.get("site"))
    if not site:
        raise SystemExit("[LỖI] Chưa có tọa độ lô đất: điền 'Vị trí lô đất' (link Google Maps hoặc 'vĩ độ, kinh độ').")
    geo = {"site": site, "places": {}, "shapes": {}, "warnings": [], "thumbs": {}}
    warn = lambda m: (geo["warnings"].append(m), log("  [CẢNH BÁO] " + m))

    for key, p in (sb.get("places") or {}).items():
        ll = parse_coords(p.get("coords") or p.get("maps") or ([p["lat"], p["lon"]] if "lat" in p else None))
        if not ll:
            q = p.get("query") or p.get("name")
            limit_km = float(p.get("max_km", 10))
            res = nominatim(q, site, limit_km) if q else []
            if res:
                ll = res[0]["_ll"]
                log(f"  + {p.get('name', key)}: {ll[0]:.5f},{ll[1]:.5f} (cách lô {res[0]['_km']:.1f} km) ← {res[0]['display_name'][:70]}")
            else:
                warn(f"Không tìm thấy '{q}' trong bán kính {limit_km:g} km quanh lô đất — đã bỏ địa điểm '{key}' (không dùng kết quả ở xa cho khớp tên). Anh bổ sung tọa độ hoặc khoảng cách thật cho địa điểm này trong bảng.")
                continue
        geo["places"][key] = ll

    for sc in sb.get("scenes", []):
        for a in sc.get("areas", []) or []:
            sid = shape_id(a)
            if sid in geo["shapes"]:
                continue
            polys = []
            if a.get("query"):
                res = nominatim(a["query"], site, float(a.get("max_km", 150)), geom=True,
                                threshold=float(a.get("threshold", 0.0004)))
                for r in res:
                    polys = geom_polys(r.get("geojson"))
                    if polys:
                        log(f"  + ranh giới '{a['query']}': {sum(len(p) for p in polys)} điểm")
                        break
            if not polys:
                if a.get("allow_circle"):
                    c = resolve_point(a.get("place"), sb, geo) if a.get("place") else None
                    if c is None and a.get("query"):
                        res = nominatim(a["query"], site, float(a.get("max_km", 150)))
                        c = res[0]["_ll"] if res else None
                    if c:
                        polys = [circle(c, float(a.get("radius_m", 600)))]
                        if a.get("query"):
                            warn(f"Không có ranh giới '{a['query']}' trên OSM, dùng vòng tròn {a.get('radius_m', 600)} m (allow_circle).")
                    elif a.get("query"):
                        warn(f"Bỏ vùng '{a['query']}' (không tìm thấy).")
                elif a.get("query"):
                    warn(f"Không có ranh giới thật cho '{a['query']}' trên OSM — không vẽ vòng tròn giả, chỉ hiện ghim/nhãn điểm.")
            if polys:
                geo["shapes"][sid] = {"polys": polys}
        for ln in sc.get("lines", []) or []:
            sid = shape_id(ln)
            if sid in geo["shapes"]:
                continue
            lines, meta = [], {}
            if ln.get("points"):
                lines = [[parse_coords(p) for p in ln["points"]]]
            elif ln.get("river"):
                lines = overpass_river(ln["river"], resolve_point(ln.get("near"), sb, geo) or site)
                if not lines:
                    res = nominatim(ln["river"], site, 40, geom=True, threshold=0.0003)
                    lines = geom_lines(res[0].get("geojson")) if res else []
                if not lines:
                    warn(f"Không lấy được đường sông '{ln['river']}'.")
            elif ln.get("road"):
                lim = float(ln.get("max_km", 6))
                res = nominatim(ln["road"], site, lim, geom=True, threshold=0.00005, limit=10)
                for r in res:
                    for x in geom_lines(r.get("geojson")):
                        # chỉ giữ đoạn đường trong bán kính, tránh kéo cả tuyến dài vài chục km
                        seg = []
                        for p in x:
                            if dist_m(p, site) <= lim * 1000:
                                seg.append(p)
                            elif len(seg) > 1:
                                lines.append(seg)
                                seg = []
                            else:
                                seg = []
                        if len(seg) > 1:
                            lines.append(seg)
                if not lines and not ln.get("to"):
                    warn(f"Không tìm thấy đường '{ln['road']}' gần lô đất (có thể OSM chưa có tên).")
            if not lines and not ln.get("points") and not ln.get("river") and ln.get("to"):
                a = resolve_point(ln.get("from", "site"), sb, geo)
                b = resolve_point(ln.get("to"), sb, geo)
                if a and b:
                    if ln.get("mode", "straight") == "drive":
                        r = osrm_route(a, b)
                        if r:
                            lines, meta = [r["line"]], {"m": r["m"], "s": r["s"]}
                        else:
                            warn(f"Không chỉ đường được tới '{ln.get('to')}', dùng đường thẳng.")
                    if not lines:
                        lines = [[a, b]]
                        meta = {"m": dist_m(a, b)}
                else:
                    warn(f"Thiếu điểm cho đường nối tới '{ln.get('to')}'.")
            if lines:
                geo["shapes"][sid] = {"lines": lines, **meta}
    return geo


# ---------------------------------------------------------------- tầng ảnh vệ tinh

def _tile_path(src, z, x, y):
    return os.path.join(CACHE, src, str(z), str(x), f"{y}.jpg")


def _valid_jpeg(raw):
    return bool(raw) and len(raw) >= 500 and raw[:2] == b"\xff\xd8" and raw[-2:] == b"\xff\xd9"


def _fetch_tile_src(src, url, z, x, y):
    p = _tile_path(src, z, x, y)
    nf = p + ".404"
    if os.path.exists(p):
        if os.path.getsize(p) >= 500:
            try:
                with open(p, "rb") as f:
                    raw = f.read()
                if _valid_jpeg(raw):
                    return p
            except OSError:
                pass
        try:
            os.remove(p)
        except OSError:
            pass
    if os.path.exists(nf):
        return None
    os.makedirs(os.path.dirname(p), exist_ok=True)
    u = url.format(z=z, x=x, y=y)
    for attempt in range(3):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                raw = r.read()
            if _valid_jpeg(raw):
                with open(p, "wb") as f:
                    f.write(raw)
                return p
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                open(nf, "wb").close()  # chỉ đánh dấu 404 thật, không khóa lỗi mạng tạm
                return None
        except Exception:
            pass
        time.sleep(1.2 * (attempt + 1))
    return None


def fetch_tile(z, x, y):
    for src, url in TILE_SOURCES:
        p = _fetch_tile_src(src, url, z, x, y)
        if p:
            return p
    return None


def _fetch_grid_consistent(coords):
    """Tải toàn bộ lưới ô từ cùng một nguồn và đủ 100% ô, tránh ghép lệch màu hoặc ô trống."""
    for src, url in TILE_SOURCES:
        with ThreadPoolExecutor(8) as ex:
            paths = list(ex.map(lambda t: _fetch_tile_src(src, url, *t), coords))
        if all(paths):
            return src, paths
    return None, None


def _filler():
    p = os.path.join(CACHE, "filler.jpg")
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x23301f:s=256x256",
                        "-frames:v", "1", p], check=True)
    return p


def stitch(paths, cols, rows, out, crop=None):
    tmp = out + "_tiles"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    fill = _filler()
    for i, p in enumerate(paths):
        shutil.copyfile(p or fill, os.path.join(tmp, f"{i:04d}.jpg"))
    vf = f"tile={cols}x{rows}" + (f",crop={crop}" if crop else "")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", os.path.join(tmp, "%04d.jpg"),
                    "-vf", vf, "-frames:v", "1", "-q:v", "3", out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def build_layers(proj, views, site, log=print):
    """views: list {c:[lat,lon], z}. Tạo assets/geo/L{z}.jpg, trả list mô tả tầng."""
    zs = [v["z"] for v in views] or [16]
    lo = max(3, int(math.floor(min(zs))) - 1)
    hi = min(MAX_Z, int(math.ceil(max(zs))))
    outdir = os.path.join(proj, "assets", "geo")
    os.makedirs(outdir, exist_ok=True)
    layers = []
    for L in range(lo, hi + 1):
        near = [v for v in views if L - 1 <= v["z"] <= L + 2] or [{"c": site}]
        cx = sum(to_norm(*v["c"])[0] for v in near) / len(near)
        cy = sum(to_norm(*v["c"])[1] for v in near) / len(near)
        n = 2 ** L
        x0 = int(math.floor(cx * n - LAYER_COLS / 2))
        y0 = int(math.floor(cy * n - LAYER_ROWS / 2))
        coords = [(L, x0 + i, y0 + j) for j in range(LAYER_ROWS) for i in range(LAYER_COLS)]
        src, paths = _fetch_grid_consistent(coords)
        if not paths:
            log(f"  - bỏ tầng z{L}: chưa tải đủ 100% ô ảnh vệ tinh đồng nhất")
            continue
        out = os.path.join(outdir, f"L{L}.jpg")
        stitch(paths, LAYER_COLS, LAYER_ROWS, out)
        layers.append({"L": L, "x0": x0, "y0": y0, "cols": LAYER_COLS, "rows": LAYER_ROWS,
                       "src": f"assets/geo/L{L}.jpg"})
        log(f"  + tầng z{L} ({src}): {len(paths)}/{len(paths)} ô")
    return layers


def make_thumb(proj, key, ll, z=17):
    """Ảnh vệ tinh cận cảnh của một địa điểm (dùng khi không có ảnh thật cho khung chú thích)."""
    n = 2 ** z
    fx, fy = to_norm(*ll)
    px, py = fx * n * 256, fy * n * 256
    x0, y0 = int(px // 256) - 1, int(py // 256) - 1
    coords = [(z, x0 + i, y0 + j) for j in range(3) for i in range(3)]
    _, paths = _fetch_grid_consistent(coords)
    if not paths:
        return None
    out = os.path.join(proj, "assets", "geo", f"thumb_{re.sub(r'[^a-z0-9_-]', '_', key.lower())}.jpg")
    cx, cy = int(px - x0 * 256), int(py - y0 * 256)
    cw, ch = 480, 320
    crop = f"{cw}:{ch}:{max(0, min(768 - cw, cx - cw // 2))}:{max(0, min(768 - ch, cy - ch // 2))}"
    stitch(paths, 3, 3, out, crop=crop)
    return os.path.relpath(out, proj).replace(os.sep, "/")
