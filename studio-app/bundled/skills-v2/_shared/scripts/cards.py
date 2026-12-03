#!/usr/bin/env python3
"""Dựng video giải thích Vox v2 từ thư viện 106 card editkit + 8 custom card Vox v2 (114 card).

  python cards.py list  [--style vox-explainer] [--purpose stat] [--intent compare] [--tier tier1]
      Liệt kê card + slot + hình học bố cục (geometry) + intent.
  python cards.py plan  --intents hook,question,character,map,document,compare,chart,list,outro [--seed ten-video]
      Sinh gợi ý kịch bản hình ảnh CHỐNG LẶP (tự quét các video *-vox đã dựng, đổi theme,
      đổi hình thức thể hiện dù cùng thể loại nội dung, cấm 2 cảnh liền kề cùng hình học).
  python cards.py themes
      Liệt kê 6 bảng màu Vox v2.
  python cards.py build <thư-mục-dự-án> storyboard.json [--kit <ROOT>/editkit] [--theme vox-yellow]
      Ghép card + custom card + layering (backdrop ảnh/video + Tier-2 overlay) + Việt hóa chữ cứng
      + kiểm tra chống lặp (Variety Audit).

storyboard.json (v2):
  {
    "style": "vox-explainer",
    "theme": "vox-crimson",
    "lang": "vi",
    "beats": [
      {
        "card": "vox.custom.photo-sequence",
        "from": 4, "to": 5,
        "slots": {"kicker": "...", "headline": "...", "source": "..."},
        "images": {"img1": "assets/img/a.jpg", "img2": "assets/img/b.jpg", "img3": "assets/img/c.jpg"},
        "config": {"variant": "polaroid-cascade", "captions": ["JENSEN", "ALICE", "CHỤP CHUNG"], "count": 3}
      },
      {
        "backdrop": {"images": ["assets/img/x.jpg", "assets/img/y.jpg"]},
        "overlay": {"card": "vox-explainer.t2.lower-third.marker", "slots": {"tag": "CEO", "name": "...", "role": "..."}},
        "from": 10, "to": 11
      }
    ]
  }
"""
import argparse
import glob
import hashlib
import html as htmllib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CUSTOM_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "explained-vox-cards", "custom-cards"))

# 6 bảng màu Vox v2 (override :root variables trong tokens.css)
THEMES = {
    "vox-blue": {
        "desc": "Giấy báo kem + xanh AIS (mặc định herk)",
        "vars": {}
    },
    "vox-yellow": {
        "desc": "Vox cổ điển — giấy báo ấm + vàng nghệ #F4C430 + đỏ biên tập",
        "vars": {
            "--paper": "#f2ece0",
            "--paper-2": "#e7dec9",
            "--ink": "#17130e",
            "--yellow": "#f4c430",
            "--accent": "#f4c430",
            "--red": "#d93829",
            "--orange": "#ea580c",
        }
    },
    "vox-crimson": {
        "desc": "Điều tra / Bê bối — giấy kraft + đỏ báo chí #D93829 + cam gắt",
        "vars": {
            "--paper": "#ebe2ce",
            "--paper-2": "#dfd2b5",
            "--ink": "#181310",
            "--yellow": "#e04836",
            "--accent": "#e04836",
            "--red": "#b91c1c",
            "--orange": "#f26a1b",
        }
    },
    "vox-emerald": {
        "desc": "Tài chính / Kinh tế — giấy xám sáng + xanh ngọc #10B981 + hổ phách",
        "vars": {
            "--paper": "#eaece7",
            "--paper-2": "#dce0d7",
            "--ink": "#111714",
            "--yellow": "#10b981",
            "--accent": "#10b981",
            "--red": "#dc2626",
            "--orange": "#d97706",
        }
    },
    "vox-cobalt": {
        "desc": "Địa chính trị / Công nghệ — giấy lạnh + xanh cobalt #2563EB + đỏ son",
        "vars": {
            "--paper": "#eceff3",
            "--paper-2": "#dde3ec",
            "--ink": "#11141c",
            "--yellow": "#3b82f6",
            "--accent": "#3b82f6",
            "--red": "#e11d48",
            "--orange": "#f97316",
        }
    },
    "vox-noir": {
        "desc": "Phòng tin tối — nền than #161513 + chữ kem + vàng điện #F5C518",
        "vars": {
            "--paper": "#161513",
            "--paper-2": "#22201c",
            "--ink": "#f3ede0",
            "--bg": "#161513",
            "--fg": "#f3ede0",
            "--muted": "rgba(243, 237, 224, 0.62)",
            "--yellow": "#f5c518",
            "--accent": "#f5c518",
            "--red": "#ef4444",
            "--orange": "#f97316",
            "--grid-line": "rgba(243, 237, 224, 0.06)",
        }
    },
}

# Ánh xạ Intent -> danh sách card đa dạng hình học (cấm lặp cùng khuôn)
INTENT_POOLS = {
    "hook": [
        "vox-explainer.t1.stat.over-photo",
        "vox-explainer.t1.section.fullbleed",
        "vox-explainer.t1.section.collage",
        "vox.custom.photo-sequence",
        "vox-explainer.t1.section.crt",
        "vox-explainer.t1.section.tornstrip",
        "vox-explainer.t1.section.markerbox",
        "vox-explainer.t1.section.stamp",
    ],
    "question": [
        "vox-explainer.t1.section.highlight",
        "vox-explainer.t1.section.correction",
        "vox-explainer.t1.section.stacked",
        "vox-explainer.t1.section.bracket",
        "vox-explainer.t1.section.indexcard",
        "vox-explainer.t1.section.numeral",
    ],
    "character": [
        "vox.custom.photo-sequence",
        "vox.custom.evidence-board",
        "vox-explainer.t1.section.collage",
        "vox-explainer.t1.overview.filmstrip",
        "vox-explainer.t1.overview.timeline-3up",
        "vox-explainer.t1.section.cutout",
    ],
    "story": [
        "vox.custom.photo-sequence",
        "vox.custom.doc-highlight",
        "vox-explainer.t1.section.fullbleed",
        "vox-explainer.t1.section.split",
        "vox-explainer.t1.section.circle",
        "vox-explainer.t1.section.crt",
        "vox-explainer.t1.section.tornstrip",
        "vox-explainer.t1.section.indexcard",
        "vox-explainer.t1.overview.filmstrip",
    ],
    "investigation": [
        "vox.custom.doc-highlight",
        "vox.custom.evidence-board",
        "vox-explainer.t1.section.classified",
        "vox-explainer.t1.overview.dossier",
        "vox-explainer.t1.section.stamp",
        "vox-explainer.t1.stat.magnifier",
        "vox-explainer.t1.section.correction",
    ],
    "document": [
        "vox.custom.doc-highlight",
        "vox-explainer.t1.overview.dossier",
        "vox-explainer.t1.section.classified",
        "vox-explainer.t1.section.indexcard",
        "vox-explainer.t1.stat.receipt",
        "vox-explainer.t1.stat.footnote",
    ],
    "map": [
        "vox.custom.route-map",
        "vox-explainer.t1.overview.map-legend",
        "vox-explainer.t1.stat.map",
    ],
    "chart": [
        "vox.custom.stock-chart",
        "vox-explainer.t1.stat.column-chart",
        "vox-explainer.t1.stat.stacked-bars",
        "vox-explainer.t1.stat.trend-delta",
        "vox-explainer.t1.stat.timeline-point",
    ],
    "stat": [
        "vox-explainer.t1.stat.odometer",
        "vox-explainer.t1.stat.callout",
        "vox-explainer.t1.stat.ledger",
        "vox-explainer.t1.stat.receipt",
        "vox-explainer.t1.stat.trend-delta",
        "vox-explainer.t1.stat.column-chart",
        "vox-explainer.t1.stat.arc-gauge",
        "vox-explainer.t1.stat.dot-grid",
        "vox-explainer.t1.stat.multiplier",
        "vox-explainer.t1.stat.calendar",
        "vox-explainer.t1.stat.price-tag",
        "vox-explainer.t1.stat.rank-banner",
        "vox-explainer.t1.stat.annotated",
        "vox-explainer.t1.stat.ticker-tape",
        "vox-explainer.t1.stat.giant-left",
        "vox-explainer.t1.stat.circle",
    ],
    "compare": [
        "vox.custom.clash-quotes",
        "vox.custom.scale-duel",
        "vox-explainer.t1.section.correction",
        "vox-explainer.t1.stat.versus",
        "vox-explainer.t1.overview.matrix",
        "vox-explainer.t1.overview.compare",
    ],
    "list": [
        "vox.custom.mosaic-list",
        "vox-explainer.t1.overview.card-deck",
        "vox-explainer.t1.overview.dossier",
        "vox-explainer.t1.overview.quad",
        "vox-explainer.t1.overview.index-cards",
        "vox-explainer.t1.overview.board",
        "vox-explainer.t1.overview.checklist",
        "vox-explainer.t1.overview.numbered-list",
        "vox-explainer.t1.overview.agenda-bars",
        "vox-explainer.t1.overview.big-type",
        "vox-explainer.t1.overview.phases",
    ],
    "timeline": [
        "vox-explainer.t1.overview.timeline-3up",
        "vox-explainer.t1.overview.vertical-timeline",
        "vox-explainer.t1.overview.roadmap",
        "vox-explainer.t1.overview.stepper",
        "vox-explainer.t1.overview.filmstrip",
        "vox-explainer.t1.stat.timeline-point",
    ],
    "climax": [
        "vox.custom.stock-chart",
        "vox-explainer.t1.stat.odometer",
        "vox-explainer.t1.section.stamp",
        "vox-explainer.t1.section.fullbleed",
        "vox.custom.clash-quotes",
        "vox-explainer.t1.stat.rank-banner",
        "vox-explainer.t1.section.crt",
    ],
    "outro": [
        "vox-explainer.t1.section.ticker",
        "vox-explainer.t1.section.stacked",
        "vox-explainer.t1.section.bracket",
        "vox-explainer.t1.section.tornstrip",
        "vox-explainer.t1.stat.quote",
        "vox-explainer.t1.section.highlight",
    ],
}


def card_geometry(cid, card_meta=None):
    """Phân loại hình học bố cục để cấm 2 beat liền kề giống khuôn nhau."""
    if card_meta and card_meta.get("geometry"):
        return card_meta["geometry"]
    s = cid.lower()
    if "fullbleed" in s or "over-photo" in s:
        return "fullbleed"
    if "split" in s or "cutout" in s or "circle" in s:
        return "split-lr"
    if "collage" in s or "filmstrip" in s or "timeline-3up" in s:
        return "photo-multi"
    if "compare" in s or "versus" in s or "matrix" in s:
        return "columns"
    if "phases" in s or "agenda" in s or "board" in s or "checklist" in s or "numbered" in s or "toc" in s:
        return "rows"
    if "quad" in s or "grid6" in s or "card-deck" in s or "index-cards" in s:
        return "grid-tiles"
    if "dossier" in s or "classified" in s or "indexcard" in s or "receipt" in s or "ledger" in s:
        return "document"
    if "map" in s:
        return "map-geo"
    if "chart" in s or "bars" in s or "gauge" in s or "pie" in s or "dot-grid" in s or "delta" in s:
        return "chart-data"
    if "timeline" in s or "roadmap" in s or "stepper" in s:
        return "timeline"
    if "ticker" in s:
        return "ticker"
    if "crt" in s:
        return "crt-frame"
    if "stamp" in s or "correction" in s or "highlight" in s or "stacked" in s or "bracket" in s or "markerbox" in s or "tornstrip" in s:
        return "centered-typo"
    if ".stat." in s:
        return "stat-hero"
    return "other"


def find_kit(arg):
    env_root = os.environ.get("VIDSKILL_ROOT")
    candidates = [arg]
    if env_root:
        candidates.append(os.path.join(env_root, "editkit"))
    candidates += [
        os.path.join(HERE, "..", "..", "..", "editkit"),
        os.path.join(HERE, "..", "..", "..", "..", "editkit"),
        os.path.join(os.getcwd(), "editkit"),
        # Fallback bo cuc dev cu:
        os.path.join(HERE, "..", "..", "..", "..", "herk-edit-kit"),
        os.path.join(os.getcwd(), "herk-edit-kit"),
    ]
    for k in candidates:
        if k and os.path.exists(os.path.join(k, "style-library", "registry.json")):
            return os.path.abspath(k)
    sys.exit("Không tìm thấy editkit (cần style-library/registry.json). Dùng --kit <đường dẫn>.")


def load_style(kit, style):
    reg = json.load(open(os.path.join(kit, "style-library", "registry.json"), encoding="utf-8"))
    for s in reg["styles"]:
        if s["id"] == style:
            folder = os.path.join(kit, "style-library", s.get("folder", "").strip("/") or "")
            if not os.path.isdir(folder):
                folder = next(os.path.join(kit, "style-library", d) for d in os.listdir(os.path.join(kit, "style-library"))
                              if d.endswith(style))
            sj = json.load(open(os.path.join(folder, "style.json"), encoding="utf-8"))
            cards = {}
            for c in sj["cards"]:
                c["_base_dir"] = folder
                cards[c["id"]] = c
            # Nạp thêm Custom Vox v2 Cards nếu là vox-explainer
            cjson = os.path.join(CUSTOM_DIR, "custom-cards.json")
            if style == "vox-explainer" and os.path.exists(cjson):
                cj = json.load(open(cjson, encoding="utf-8"))
                for c in cj.get("cards", []):
                    c["_base_dir"] = CUSTOM_DIR
                    c["_custom"] = True
                    cards[c["id"]] = c
            return folder, cards
    sys.exit(f"Không có style '{style}'. Có: {', '.join(s['id'] for s in reg['styles'])}")


def scan_recent_usage(kit, exclude_proj=None):
    """Quét toàn bộ các dự án *-vox trước đó để đếm tần suất dùng card & theme (chống lặp giữa 100 video)."""
    card_counts = {}
    theme_counts = {}
    roots = [os.path.join(kit, "video-projects")]
    if exclude_proj:
        # Dự án nay nằm trong OUTPUT: quét cả các dự án anh em cùng thư mục OUTPUT.
        roots.append(os.path.dirname(os.path.abspath(exclude_proj)))
    sb_paths = []
    for vp in roots:
        if os.path.isdir(vp):
            sb_paths += glob.glob(os.path.join(vp, "*", "storyboard.json"))
    sb_paths = list(dict.fromkeys(sb_paths))
    if not sb_paths:
        return card_counts, theme_counts
    ex = os.path.abspath(exclude_proj) if exclude_proj else None
    for sb_path in sb_paths:
        if ex and os.path.abspath(os.path.dirname(sb_path)) == ex:
            continue
        try:
            sb = json.load(open(sb_path, encoding="utf-8"))
        except Exception:
            continue
        if sb.get("style", "vox-explainer") != "vox-explainer":
            continue
        th = sb.get("theme", "vox-blue")
        theme_counts[th] = theme_counts.get(th, 0) + 1
        for b in sb.get("beats", []):
            cid = b.get("card")
            if cid:
                card_counts[cid] = card_counts.get(cid, 0) + 1
            ov = b.get("overlay", {})
            if isinstance(ov, dict) and ov.get("card"):
                oc = ov["card"]
                card_counts[oc] = card_counts.get(oc, 0) + 1
    return card_counts, theme_counts


def cmd_themes(a):
    for k, v in THEMES.items():
        print(f"{k:16s} {v['desc']}")


def cmd_list(a):
    kit = find_kit(a.kit)
    _, cards = load_style(kit, a.style)
    intent_set = set(INTENT_POOLS.get(a.intent, [])) if a.intent else None
    for cid, c in cards.items():
        if a.purpose and c.get("purpose") != a.purpose:
            continue
        if a.tier and c.get("tier") != a.tier:
            continue
        if intent_set is not None and cid not in intent_set:
            continue
        slots = ", ".join(f'{s["name"]}:{s["type"]}' + (f'≤{s["maxChars"]}' if s.get("maxChars") else "")
                          for s in c.get("slots", []))
        d = c.get("duration", {})
        geo = card_geometry(cid, c)
        tag = "[v2]" if c.get("_custom") else "    "
        print(f'{tag} {cid:44s} {geo:14s} {d.get("min", "?")}-{d.get("max", "?")}s  {slots}')


def cmd_plan(a):
    kit = find_kit(a.kit)
    _, cards = load_style(kit, a.style)
    card_counts, theme_counts = scan_recent_usage(kit)

    seed_val = int(hashlib.md5((a.seed or str(random.random())).encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_val)

    # Chọn theme ít dùng nhất (có phá hòa ngẫu nhiên theo seed)
    theme_order = sorted(THEMES.keys(), key=lambda t: (theme_counts.get(t, 0), rng.random()))
    chosen_theme = a.theme if a.theme in THEMES else theme_order[0]

    intents = [x.strip() for x in a.intents.split(",") if x.strip()]
    used_in_video = set()
    prev_geo = None
    plan = []

    for idx, intent in enumerate(intents, 1):
        pool = [cid for cid in INTENT_POOLS.get(intent, []) if cid in cards]
        if not pool:
            pool = [cid for cid, c in cards.items() if c.get("tier") == "tier1"]
        # Ưu tiên: (chưa dùng trong video, khác geometry beat trước, ít dùng nhất trong lịch sử, ngẫu nhiên theo seed)
        scored = []
        for cid in pool:
            geo = card_geometry(cid, cards[cid])
            in_vid = 1 if cid in used_in_video else 0
            same_geo = 1 if (prev_geo and geo == prev_geo) else 0
            hist = card_counts.get(cid, 0)
            scored.append(((in_vid, same_geo, hist, rng.random()), cid, geo))
        scored.sort(key=lambda x: x[0])
        _, chosen, geo = scored[0]
        used_in_video.add(chosen)
        prev_geo = geo
        variants = cards[chosen].get("variants") or []
        variant = rng.choice(variants) if variants else None
        plan.append((idx, intent, chosen, geo, variant, card_counts.get(chosen, 0)))

    print(f"=== VOX v2 ANTI-REPETITION PLAN (seed={a.seed or 'random'}) ===")
    print(f"Theme đề xuất : {chosen_theme}  ({THEMES[chosen_theme]['desc']})")
    print(f"Lịch sử theme : {theme_counts or '(chưa có)'}\n")
    for idx, intent, cid, geo, var, hist in plan:
        vstr = f"  variant={var}" if var else ""
        print(f"  b{idx:02d} [{intent:13s}] -> {cid:42s} ({geo:14s}, lịch sử={hist}){vstr}")


def apply_theme(tokens, theme_name, dark_override=False):
    th = THEMES.get(theme_name)
    extra = []
    if th and th.get("vars"):
        extra.extend(f"  {k}: {v};" for k, v in th["vars"].items())
    if dark_override:
        extra.extend(f"  {k}: {v};" for k, v in THEMES["vox-noir"]["vars"].items())
    if extra:
        tokens = tokens + "\n:root {\n" + "\n".join(extra) + "\n}\n"
    return tokens


def localize_vi(body):
    """Việt hóa các nhãn tiếng Anh bị hardcode trong card gốc của herk và gỡ bỏ watermark VOX."""
    replacements = [
        (r">\s*PHASE\s+ONE\s*<", ">MỤC 01<"),
        (r">\s*PHASE\s+TWO\s*<", ">MỤC 02<"),
        (r">\s*PHASE\s+THREE\s*<", ">MỤC 03<"),
        (r">\s*PHASE\s+FOUR\s*<", ">MỤC 04<"),
        (r">\s*ARCHIVE\s*<", ">TƯ LIỆU<"),
        (r">\s*STEP\s+0?1\s*<", ">BƯỚC 01<"),
        (r">\s*STEP\s+0?2\s*<", ">BƯỚC 02<"),
        (r">\s*STEP\s+0?3\s*<", ">BƯỚC 03<"),
        (r">\s*STEP\s+0?4\s*<", ">BƯỚC 04<"),
        (r">\s*CHAPTER\s*<", ">CHƯƠNG<"),
        # Gỡ bỏ hoàn toàn chữ VOX mặc định trong card gốc của herk
        (r'(<[^>]*\bdata-slot="wordmark"[^>]*>)\s*VOX\s*(</[^>]+>)', r'\1\2'),
        (r">\s*VOX\s*<", "><"),
    ]
    for pat, rep in replacements:
        body = re.sub(pat, rep, body, flags=re.IGNORECASE)
    return body


# Giá trị mặc định hardcode sẵn trong một số template gốc (herk) có chứa chữ thương hiệu
# VOX. Khi storyboard KHÔNG điền slot đó, giá trị mặc định này lọt nguyên vào hình.
# Tẩy ở tầng ghép card theo danh sách literal mặc định dưới đây (KHÔNG sửa file template):
# chỉ áp dụng cho slot storyboard không điền — giá trị người dùng điền thật luôn giữ nguyên.
TEMPLATE_BRAND_DEFAULTS = {
    "A VOX EXPLAINER",
    "VOX",
    "VOX STYLE",
    "SENIOR CORRESPONDENT · VOX",
    "SENIOR POLICY CORRESPONDENT · VOX",
    "INVESTIGATIVE REPORTER · VOX",
    "CLIMATE & ENERGY REPORTER · VOX",
    "ECONOMICS CORRESPONDENT · VOX",
}


def _slot_plain_text(inner_html):
    txt = re.sub(r"<[^>]+>", "", inner_html)
    return re.sub(r"\s+", " ", htmllib.unescape(txt)).strip().upper()


def strip_template_brand_defaults(body, filled_names):
    """Xoá giá trị mặc định chứa chữ VOX của template khỏi các slot storyboard không điền."""
    pat = re.compile(r'(<(\w+)([^>]*\bdata-slot="([^"]+)"[^>]*)>)(.*?)(</\2>)', re.S)

    def _sub(m):
        if m.group(4) in filled_names:
            return m.group(0)
        if _slot_plain_text(m.group(5)) in TEMPLATE_BRAND_DEFAULTS:
            return m.group(1) + m.group(6)
        return m.group(0)

    return pat.sub(_sub, body)


def move_scale_zero_to_gsap(styles, body):
    # lint gsap_css_transform_conflict: CSS `transform: scaleX(0)` + tween scaleX → đặt trạng thái đầu bằng gsap.set
    sels = []

    def clean_selector(raw):
        # Selector is embedded into a JS string: CSS comments and newlines must never leak into it
        return " ".join(re.sub(r"/\*.*?\*/", "", raw, flags=re.S).split())

    styles = re.sub(r"([^{}]+)\{([^}]*?)(transform:\s*scale([XY])\(0\);?)([^}]*)\}",
                    lambda m: (sels.append((clean_selector(m.group(1)), m.group(4))) or
                               m.group(1) + "{" + m.group(2) + m.group(5) + "}"), styles)
    if sels:
        sets = "".join(f'gsap.set({json.dumps(s)},{{scale{ax}:0}});' for s, ax in sels)
        body = re.sub(r"<script>", "<script>" + sets, body, count=1)
    return styles, body


def card_parts(path):
    src = open(path, encoding="utf-8").read()
    styles = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", src, re.S))
    m = re.search(r'<div[^>]*data-composition-id="([^"]+)"', src)
    if not m:
        sys.exit(f"{path}: không thấy data-composition-id")
    cid = m.group(1)
    body = re.search(r"<body[^>]*>(.*)</body>", src, re.S).group(1)
    body = re.sub(r'<script[^>]*src="[^"]*gsap[^"]*"[^>]*>\s*</script>', "", body)
    return cid, styles, body


def fill_slot(body, name, value, is_image, grayscale=True):
    pat = re.compile(rf'(<(\w+)([^>]*\bdata-slot="{re.escape(name)}"[^>]*)>)(.*?)(</\2>)', re.S)
    m = pat.search(body)
    if not m:
        print(f"    cảnh báo: card không có slot '{name}'")
        return body
    if is_image:
        attrs = m.group(3)
        flt = "filter:grayscale(100%) contrast(1.08);" if grayscale else "filter:contrast(1.06);"
        # Dùng thẻ <img> với object-fit:cover để không bao giờ bị méo hình hay bị CSS halftone đè mất ảnh
        if 'style="' in attrs:
            attrs = attrs.replace('style="', 'style="overflow:hidden;background-image:none;', 1)
        else:
            attrs += ' style="overflow:hidden;background-image:none;"'
        img_tag = f'<img src="{value}" style="width:100%;height:100%;object-fit:cover;object-position:center;display:block;{flt}">'
        return body[:m.start()] + f"<{m.group(2)}{attrs}>" + img_tag + m.group(5) + body[m.end():]
    return body[:m.start()] + m.group(1) + value + m.group(5) + body[m.end():]


def build_backdrop_comp(new_id, dur, backdrop_cfg, tokens_css, proj, warns, label):
    """Tạo sub-composition nền đa ảnh chuyển động (Ken Burns / stop-motion) để chồng card Tier-2 lên trên."""
    imgs = backdrop_cfg.get("images") or ([] if not backdrop_cfg.get("image") else [backdrop_cfg["image"]])
    if not imgs:
        warns.append(f"{label}: backdrop thiếu danh sách images")
    for im in imgs:
        if not os.path.exists(os.path.join(proj, im)):
            warns.append(f"{label}: thiếu file ảnh backdrop {im}")
    grayscale = backdrop_cfg.get("grayscale", True)
    flt = "grayscale(1) contrast(1.12) brightness(0.76)" if grayscale else "contrast(1.06) brightness(0.82)"
    layers = []
    for i, im in enumerate(imgs):
        esc = htmllib.escape(im)
        layers.append(f'  <div class="bg-slide s{i}" style="background-image:url(\'{esc}\');"></div>')
    cfg_json = json.dumps({"count": len(imgs), "dur": dur})
    html_out = f"""<template id="{new_id}-template">
<style>
{tokens_css}
#{new_id} {{ position:absolute; inset:0; width:1920px; height:1080px; background:#141311; overflow:hidden; }}
#{new_id} .bg-slide {{ position:absolute; inset:-40px; background-size:cover; background-position:center; filter:{flt}; opacity:0; }}
#{new_id} .vig {{ position:absolute; inset:0; background:radial-gradient(120% 110% at 50% 45%, rgba(0,0,0,0.08) 35%, rgba(0,0,0,0.58) 100%); pointer-events:none; z-index:4; }}
#{new_id} .grain {{ position:absolute; inset:-40px; background:var(--tex-grain); background-size:180px 180px; mix-blend-mode:overlay; opacity:0.28; pointer-events:none; z-index:5; }}
</style>
<div id="{new_id}" data-composition-id="{new_id}" data-start="0" data-duration="{dur}" data-width="1920" data-height="1080">
{chr(10).join(layers)}
  <div class="vig"></div>
  <div class="grain"></div>
</div>
<script>
(function(){{
  const cfg = {cfg_json};
  const slides = Array.from(document.querySelectorAll("#{new_id} .bg-slide"));
  window.__timelines = window.__timelines || {{}};
  const tl = gsap.timeline({{ paused: true }});
  const step = cfg.dur / Math.max(1, slides.length);
  slides.forEach((s, i) => {{
    const t = i * step;
    const x0 = (i % 2 === 0) ? -18 : 18;
    if (i === 0) {{
      gsap.set(s, {{ autoAlpha: 1 }});
    }} else {{
      tl.fromTo(s, {{ autoAlpha: 0 }}, {{ autoAlpha: 1, duration: 0.35, ease: "steps(4)" }}, t);
    }}
    tl.fromTo(s, {{ scale: 1.03, x: x0 }},
                 {{ scale: 1.10, x: -x0, duration: step + 0.35, ease: "none" }}, t);
  }});
  tl.set({{}}, {{}}, cfg.dur);
  window.__timelines["{new_id}"] = tl;
}})();
</script>
</template>
"""
    return html_out


def compile_card_comp(card, b, new_id, dur, tokens_css, proj, warns, label, lang):
    cid, styles, body = card_parts(os.path.join(card["_base_dir"], card["file"]))
    styles, body = move_scale_zero_to_gsap(styles, body)
    if lang == "vi":
        body = localize_vi(body)
    slot_types = {s["name"]: s["type"] for s in card.get("slots", [])}
    grayscale = b.get("grayscale", True)
    wordmark_empty = True
    filled = set()
    for name, val in b.get("slots", {}).items():
        filled.add(name)
        if name == "config" or isinstance(val, (dict, list)):
            body = fill_slot(body, name, json.dumps(val, ensure_ascii=False), False)
            continue
        if slot_types.get(name) == "image":
            img = str(val)
            if not os.path.exists(os.path.join(proj, img)):
                warns.append(f"{label}.{name}: thiếu file ảnh {img} (fetch_assets.py hoặc ảnh AI)")
            body = fill_slot(body, name, htmllib.escape(img), True, grayscale=grayscale)
            continue
        sval = str(val)
        # Cấm/tự động gỡ chữ VOX trong wordmark hoặc slot chữ
        if name == "wordmark":
            if re.fullmatch(r"\s*vox\s*", sval, re.I) or not sval.strip():
                sval = ""
                wordmark_empty = True
            else:
                wordmark_empty = False
        elif re.search(r"\bVOX\b", sval, re.I):
            warns.append(f"{label}.{name}: phát hiện chữ 'VOX' — tự động xóa khỏi nội dung hiển thị")
            sval = re.sub(r"\bVOX\b", "", sval, flags=re.I).strip()
        mx = next((s.get("maxChars") for s in card.get("slots", []) if s["name"] == name), None)
        plain = re.sub(r"<[^>]+>", "", sval)
        if mx and len(plain) > mx:
            warns.append(f"{label}.{name}: {len(plain)} ký tự > {mx} (dễ tràn khung)")
        body = fill_slot(body, name, sval, False)
    if "config" in b:
        body = fill_slot(body, "config", json.dumps(b["config"], ensure_ascii=False), False)
    for name, img in b.get("images", {}).items():
        filled.add(name)
        if not os.path.exists(os.path.join(proj, img)):
            warns.append(f"{label}.{name}: thiếu file ảnh {img} (fetch_assets.py hoặc ảnh AI)")
        if slot_types.get(name) != "image":
            warns.append(f"{label}: slot ảnh '{name}' không có trong card {card['id']}")
        body = fill_slot(body, name, htmllib.escape(img), True, grayscale=grayscale)
    body = strip_template_brand_defaults(body, filled)
    styles_n = styles.replace(cid, new_id)
    body_n = body.replace(cid, new_id)
    # Luật chữ tiếng Việt an toàn cho MỌI card (dãn dòng chống đè dấu/mất dấu + ẩn watermark VOX)
    card_fixes = [
        f"#{new_id} .title, #{new_id} .headline, #{new_id} .l1, #{new_id} .l2, #{new_id} .l3, #{new_id} h1, #{new_id} h2 {{ line-height: 1.24 !important; overflow: visible !important; padding-top: 0.06em; padding-bottom: 0.06em; }}\n"
        f"#{new_id} .sub, #{new_id} .label, #{new_id} .intro, #{new_id} .desc, #{new_id} .footnote, #{new_id} p {{ line-height: 1.44 !important; overflow: visible !important; }}\n"
        f"#{new_id} .kicker {{ line-height: 1.35 !important; margin-bottom: 18px; }}"
    ]
    if wordmark_empty:
        card_fixes.append(f"#{new_id} .wordmark {{ display: none !important; }}")
        if card["id"] == "vox-explainer.t1.section.collage":
            card_fixes.append(f"#{new_id} .ycirc {{ display: none !important; }}")
    # Tự động vá các lỗi bố cục của card gốc herk (chống đè chữ, dãn dòng tiếng Việt)
    if card["id"] == "vox-explainer.t1.section.collage":
        card_fixes.append(
            f"#{new_id} .kicker {{ margin-bottom: 26px !important; }}\n"
            f"#{new_id} .l1 {{ font-size: 118px !important; line-height: 1.22 !important; margin-bottom: 14px !important; }}\n"
            f"#{new_id} .l2 {{ font-size: 118px !important; line-height: 1.22 !important; padding: 8px 28px !important; }}"
        )
    elif card["id"] == "vox-explainer.t1.stat.multiplier":
        card_fixes.append(
            f"#{new_id} .col-left {{ left: 110px !important; top: 46% !important; max-width: 920px !important; }}\n"
            f"#{new_id} .lockup {{ line-height: 1.12 !important; gap: 10px; }}\n"
            f"#{new_id} .stat, #{new_id} .times {{ font-size: clamp(150px, 12vw, 230px) !important; line-height: 1.12 !important; }}\n"
            f"#{new_id} .baseline-row {{ margin-top: 38px !important; }}\n"
            f"#{new_id} .label {{ left: auto !important; right: 110px !important; top: 50% !important; transform: translateY(-50%) !important; width: 620px !important; max-width: 620px !important; font-size: 46px !important; line-height: 1.42 !important; }}"
        )
    elif card["id"] == "vox-explainer.t1.section.indexcard":
        card_fixes.append(
            f"#{new_id} .card {{ display: flex !important; flex-direction: column !important; justify-content: center !important; padding: 110px 80px 70px 160px !important; box-sizing: border-box !important; height: auto !important; min-height: 700px !important; }}\n"
            f"#{new_id} .title {{ position: relative !important; left: auto !important; top: auto !important; width: 100% !important; font-size: 102px !important; line-height: 1.26 !important; margin-bottom: 30px !important; }}\n"
            f"#{new_id} .sub {{ position: relative !important; left: auto !important; top: auto !important; width: 100% !important; font-size: 32px !important; line-height: 1.48 !important; }}"
        )
    elif card["id"] == "vox-explainer.t1.overview.quad":
        card_fixes.append(
            f"#{new_id} .quad, #{new_id} .cell, #{new_id} .q {{ padding-bottom: 34px !important; gap: 12px !important; }}\n"
            f"#{new_id} [data-slot^='q'] {{ line-height: 1.32 !important; }}"
        )
    elif card["id"] == "vox-explainer.t2.lower-third.clapper":
        card_fixes.append(
            f"#{new_id} .wrap {{ width: max-content; min-width: 560px; max-width: 980px; }}\n"
            f"#{new_id} .board {{ padding: 18px 36px 20px 26px; }}"
        )
    elif card["id"] == "vox-explainer.t1.stat.calendar":
        card_fixes.append(
            f"#{new_id} .cal-wrap {{ top: 40%; }}\n"
            f"#{new_id} .cal {{ overflow: visible; }}\n"
            f"#{new_id} .rings {{ border-radius: 8px 8px 0 0; }}\n"
            f"#{new_id} .ring {{ margin-top: -28px; }}\n"
            f"#{new_id} .day-label, #{new_id} .cal-sub {{ display: none; }}\n"
            f"#{new_id} .label {{ bottom: 136px; text-align: center; }}\n"
            f"#{new_id} .source {{ bottom: 58px; }}"
        )
    elif card["id"] == "vox-explainer.t1.section.crt":
        card_fixes.append(
            f"#{new_id} .content {{ display: flex !important; flex-direction: column !important; align-items: center !important; justify-content: center !important; gap: 22px !important; text-align: center; padding: 0 72px !important; box-sizing: border-box; }}\n"
            f"#{new_id} .title {{ position: relative !important; margin: 0 auto !important; font-size: 92px !important; line-height: 1.28 !important; }}\n"
            f"#{new_id} .label {{ position: relative !important; padding: 8px 22px !important; line-height: 1.32 !important; }}"
        )
    if card_fixes:
        styles_n = styles_n + "\n" + "\n".join(card_fixes)
    body_n = re.sub(r'(<div[^>]*data-composition-id="%s"[^>]*?)(>)' % re.escape(new_id),
                    lambda m: (m.group(1) if "data-duration" in m.group(1) else m.group(1) + f' data-duration="{dur}"') + m.group(2),
                    body_n, count=1)
    return (f'<template id="{new_id}-template">\n<style>\n{tokens_css}\n{styles_n}\n</style>\n'
            f"{body_n.strip()}\n</template>\n")


def cmd_build(a):
    kit = find_kit(a.kit)
    proj = os.path.abspath(a.project)
    sb = json.load(open(a.storyboard, encoding="utf-8"))
    folder, cards = load_style(kit, sb.get("style", "vox-explainer"))
    raw_tokens = open(os.path.join(folder, "tokens.css"), encoding="utf-8").read()
    raw_tokens = re.sub(r"@import url\([^)]*\);", "", raw_tokens)
    raw_tokens = re.sub(r'--font-hand:\s*"Caveat"', '--font-hand: "Patrick Hand"', raw_tokens)

    theme_name = a.theme or sb.get("theme", "vox-blue")
    lang = sb.get("lang", "vi")
    tpath = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else None
    beats = sb["beats"]

    starts = []
    for k, b in enumerate(beats):
        if timing and "from" in b:
            starts.append(0.0 if k == 0 else max(0.0, timing["sentences"][b["from"] - 1]["start"] - 0.3))
        else:
            starts.append(sum(x.get("duration", 6) for x in beats[:k]))
    total = timing["total"] if timing else starts[-1] + beats[-1].get("duration", 6)
    os.makedirs(os.path.join(proj, "compositions"), exist_ok=True)

    hosts, drift_lines, warns = [], [], []
    used_geos, used_cards_here, used_images_here = [], [], {}

    for k, b in enumerate(beats):
        start = round(starts[k], 3)
        end = round(starts[k + 1] if k + 1 < len(beats) else total, 3)
        dur = round(end - start, 3)
        label = f"b{k+1:02d}"
        tokens_css = apply_theme(raw_tokens, theme_name, dark_override=bool(b.get("dark")))

        # Track duplicate images across beats
        beat_imgs = list(b.get("images", {}).values())
        if isinstance(b.get("backdrop"), dict):
            beat_imgs += b["backdrop"].get("images", [])
        for im in beat_imgs:
            if im in used_images_here:
                warns.append(f"{label}: ảnh '{im}' bị dùng trùng với {used_images_here[im]} (nên dùng ảnh riêng cho từng cảnh)")
            else:
                used_images_here[im] = label

        if "backdrop" in b and "card" not in b:
            # Layered media backdrop + optional Tier-2 overlay
            bg_id = f"{label}-backdrop"
            comp_bg = build_backdrop_comp(bg_id, dur, b["backdrop"], tokens_css, proj, warns, label)
            open(os.path.join(proj, "compositions", f"{label}.html"), "w", encoding="utf-8").write(comp_bg)
            hosts.append(f'  <div id="host{k+1:02d}" class="clip host" data-composition-id="{bg_id}" data-composition-src="compositions/{label}.html" '
                         f'data-start="{start}" data-duration="{dur}" data-track-index="1"></div>')
            geo = "overlay-media"
            card_label = "backdrop+" + (b.get("overlay", {}).get("card", "none"))
        else:
            card = cards.get(b["card"]) or sys.exit(f"Không có card {b['card']} (xem `cards.py list`)")
            rng = card.get("duration", {})
            if rng.get("max") and dur > rng["max"] + 2.5:
                warns.append(f"{label} dài {dur:.1f}s > card thiết kế {rng['max']}s: nên tách 2 card hoặc dùng vox.custom.photo-sequence")
            if dur >= 8.5 and len(beat_imgs) == 1 and not card.get("_custom"):
                warns.append(f"{label} dài {dur:.1f}s nhưng chỉ có 1 ảnh tĩnh: nên dùng vox.custom.photo-sequence (2-4 ảnh) hoặc thêm overlay")
            new_id = f"{label}-{re.sub(r'[^a-zA-Z0-9_-]', '-', b['card'].split('.')[-1])}"
            comp = compile_card_comp(card, b, new_id, dur, tokens_css, proj, warns, label, lang)
            open(os.path.join(proj, "compositions", f"{label}.html"), "w", encoding="utf-8").write(comp)
            hosts.append(f'  <div id="host{k+1:02d}" class="clip host" data-composition-id="{new_id}" data-composition-src="compositions/{label}.html" '
                         f'data-start="{start}" data-duration="{dur}" data-track-index="1"></div>')
            drift_lines.append(f'tl.fromTo("#host{k+1:02d}",{{scale:1}},{{scale:1.03,duration:{dur},ease:"none"}},{start});')
            geo = card_geometry(b["card"], card)
            card_label = b["card"]
            used_cards_here.append(b["card"])

        # Optional Tier-2 overlay on track 2
        if isinstance(b.get("overlay"), dict) and b["overlay"].get("card"):
            ov = b["overlay"]
            ov_card = cards.get(ov["card"]) or sys.exit(f"Không có card overlay {ov['card']}")
            ov_delay = round(float(ov.get("delay", 0.35)), 3)
            ov_start = round(start + ov_delay, 3)
            ov_dur = round(max(1.5, dur - ov_delay), 3)
            ov_id = f"{label}-ov"
            ov_comp = compile_card_comp(ov_card, ov, ov_id, ov_dur, tokens_css, proj, warns, f"{label}.overlay", lang)
            open(os.path.join(proj, "compositions", f"{label}-ov.html"), "w", encoding="utf-8").write(ov_comp)
            hosts.append(f'  <div id="ov{k+1:02d}" class="clip host" data-composition-id="{ov_id}" data-composition-src="compositions/{label}-ov.html" '
                         f'data-start="{ov_start}" data-duration="{ov_dur}" data-track-index="2"></div>')

        if used_geos and used_geos[-1] == geo:
            warns.append(f"{label} ({card_label}) có cùng hình học '{geo}' với beat liền trước ({beats[k-1].get('card', 'backdrop')})")
        used_geos.append(geo)
        print(f"  {label} {start:7.2f}s +{dur:5.2f}s  {card_label:42s} [{geo}]")

    # Cross-video repetition check
    hist_cards, _ = scan_recent_usage(kit, exclude_proj=proj)
    repeated_hist = [c for c in set(used_cards_here) if hist_cards.get(c, 0) >= 3]
    if repeated_hist:
        warns.append("Card lặp ≥3 video trước đó (nên chạy `cards.py plan` để đổi): " + ", ".join(repeated_hist))
    if len(used_cards_here) != len(set(used_cards_here)):
        warns.append("Có card bị lặp lại trong cùng 1 video!")

    mix = os.path.exists(os.path.join(proj, "assets", "mix.wav"))
    audio = (f'  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" '
             f'data-track-index="9" data-volume="1"></audio>' if mix else "  <!-- chưa có assets/mix.wav: chạy mix_audio.py -->")
    page = f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<script src="assets/gsap.min.js"></script>
<style>html,body{{margin:0;width:1920px;height:1080px;overflow:hidden;background:#000}}
#root{{position:relative;width:1920px;height:1080px;overflow:hidden}}.host{{position:absolute;inset:0;transform-origin:50% 50%}}</style>
</head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
{chr(10).join(hosts)}
{audio}
</div>
<script>
const tl=gsap.timeline({{paused:true}});
{chr(10).join(drift_lines)}
window.__timelines=window.__timelines||{{}};window.__timelines["root"]=tl;
</script></body></html>
"""
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(page)
    gs = os.path.join(proj, "assets", "gsap.min.js")
    if not os.path.exists(gs):
        src = os.path.join(HERE, "..", "gsap.min.js")
        os.makedirs(os.path.dirname(gs), exist_ok=True)
        open(gs, "wb").write(open(src, "rb").read())
    uniq_geo = len(set(used_geos))
    print(f"-> {os.path.join(proj, 'index.html')}  {len(beats)} beat, {total:.1f}s, theme={theme_name}, hình học đa dạng={uniq_geo}/{len(beats)}" + ("" if mix else "  (chưa có nhạc/giọng)"))
    for w in warns:
        print("  ! " + w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--style", default="vox-explainer")
    p.add_argument("--purpose")
    p.add_argument("--intent")
    p.add_argument("--tier")
    p.add_argument("--kit")
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("themes")
    p.set_defaults(fn=cmd_themes)

    p = sub.add_parser("plan")
    p.add_argument("--style", default="vox-explainer")
    p.add_argument("--intents", required=True, help="Danh sách intent cách nhau bởi dấu phẩy, VD: hook,question,character,map,document,compare,chart,list,outro")
    p.add_argument("--seed", default="")
    p.add_argument("--theme", default="")
    p.add_argument("--kit")
    p.set_defaults(fn=cmd_plan)

    p = sub.add_parser("build")
    p.add_argument("project")
    p.add_argument("storyboard")
    p.add_argument("--theme")
    p.add_argument("--kit")
    p.set_defaults(fn=cmd_build)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
