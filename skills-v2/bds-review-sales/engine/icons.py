"""Icon SVG cho preset bds-review-sales.

POI: icon nét 24×24 (vẽ màu vàng trong ô đen trên bản đồ).
BENEFIT: icon lớn kiểu 3D bạc hà như video mẫu (bắt tay, bản đồ, đồng đô...).
"""

POI = {
    "school": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/><path d="M22 9v6"/>',
    "kindergarten": '<circle cx="12" cy="6" r="3"/><path d="M5 21v-3a7 7 0 0 1 14 0v3"/><path d="M9 14h6"/>',
    "culture": '<path d="M3 21h18M4 10l8-6 8 6"/><path d="M6 10v11M18 10v11M10 21v-6h4v6"/>',
    "market": '<path d="M3 9l2-5h14l2 5"/><path d="M3 9h18v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0z"/><path d="M5 13v8h14v-8"/>',
    "gov": '<path d="M3 21h18M5 21V10M19 21V10M9 21v-8M15 21v-8"/><path d="M2 10l10-6 10 6z"/>',
    "hospital": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 7v10M7 12h10"/>',
    "airport": '<path d="M21 15l-8-4V5a1.5 1.5 0 0 0-3 0v6l-8 4v2l8-2v4l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-4l8 2z"/>',
    "factory": '<path d="M2 21V10l6 4V10l6 4V6l8 4v11z"/><path d="M6 17h2M11 17h2M16 17h2"/>',
    "bridge": '<path d="M2 18h20M4 18v-6M20 18v-6M2 12c4 0 6-5 10-5s6 5 10 5"/><path d="M8 18v-4M12 18v-6M16 18v-4"/>',
    "park": '<path d="M12 22v-6"/><path d="M12 2l6 9h-3l4 5H5l4-5H6z"/>',
    "temple": '<path d="M2 21h20M4 21v-7h16v7M3 14l9-5 9 5"/><path d="M6 9l6-6 6 6M10 21v-4h4v4"/>',
    "shop": '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l3 12h11l2-8H6"/>',
    "bus": '<rect x="4" y="3" width="16" height="15" rx="2"/><path d="M4 11h16M8 21v-3M16 21v-3"/>',
    "center": '<path d="M3 21h18M5 21V8l5-3v16M10 21V3l9 4v14"/><path d="M13 9h3M13 13h3M13 17h3"/>',
    "river": '<path d="M2 7c3-2 5 2 8 0s5-2 8 0 4 0 4 0M2 12c3-2 5 2 8 0s5-2 8 0 4 0 4 0M2 17c3-2 5 2 8 0s5-2 8 0 4 0 4 0"/>',
    "road": '<path d="M7 21L10 3M17 21L14 3M12 5v2M12 11v2M12 17v2"/>',
    "pin": '<path d="M12 22s7-7 7-12a7 7 0 0 0-14 0c0 5 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
}

# Loại địa điểm (cột "Loại" trong bảng nhập) -> icon POI
TYPE_ICON = {
    "truong": "school", "truong-hoc": "school", "mam-non": "kindergarten", "nha-tre": "kindergarten",
    "nha-van-hoa": "culture", "cho": "market", "uy-ban": "gov", "ubnd": "gov", "cong-an": "gov",
    "benh-vien": "hospital", "tram-y-te": "hospital", "san-bay": "airport", "kcn": "factory",
    "khu-cong-nghiep": "factory", "cau": "bridge", "cong-vien": "park", "chua": "temple", "nha-tho": "temple",
    "sieu-thi": "shop", "tttm": "shop", "ben-xe": "bus", "ga": "bus", "metro": "bus", "trung-tam": "center", "tp": "center",
    "thanh-pho": "center", "song": "river", "ho": "river", "kenh": "river", "bien": "river",
    "duong": "road", "quoc-lo": "road", "tinh-lo": "road", "huong-lo": "road", "cao-toc": "road",
}


def poi_svg(name, color="#ffd21a"):
    body = POI.get(name) or POI["pin"]
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


_GRAD = ('<defs><linearGradient id="{id}" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#8dffd8"/><stop offset=".55" stop-color="#2fe3a6"/>'
         '<stop offset="1" stop-color="#0fae78"/></linearGradient>'
         '<filter id="{id}s" x="-30%" y="-30%" width="160%" height="160%">'
         '<feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#00ffb0" flood-opacity=".35"/></filter></defs>')

BENEFIT = {
    "handshake": ('<g filter="url(#{id}s)">'
                  '<rect x="8" y="58" width="58" height="40" rx="8" transform="rotate(-28 37 78)" fill="#f4fffb"/>'
                  '<rect x="134" y="58" width="58" height="40" rx="8" transform="rotate(28 163 78)" fill="url(#{id})"/>'
                  '<path d="M48 96l38-30c10-8 22-8 32 0l34 28-12 14-26-20-30 26c-8 7-20 7-26-1z" fill="url(#{id})"/>'
                  '<path d="M70 108l18 16c6 5 14 5 20 0l40-34" fill="none" stroke="#f4fffb" stroke-width="12" stroke-linecap="round"/>'
                  '</g>'),
    "map": ('<g filter="url(#{id}s)">'
            '<path d="M30 40l46-16 48 16 46-16v120l-46 16-48-16-46 16z" fill="#f4fffb"/>'
            '<path d="M76 24l48 16v120l-48-16z" fill="url(#{id})"/>'
            '<path d="M42 130c18-10 30-6 40-26s30-18 34-40 22-26 34-24" fill="none" stroke="#2fe3a6" stroke-width="7" stroke-dasharray="10 9" stroke-linecap="round"/>'
            '</g>'),
    "dollar": ('<g filter="url(#{id}s)"><circle cx="100" cy="96" r="72" fill="url(#{id})"/>'
               '<circle cx="100" cy="96" r="58" fill="none" stroke="#eafff7" stroke-width="5" opacity=".6"/>'
               '<text x="100" y="124" text-anchor="middle" font-family="BeVietnamPro,Inter" font-weight="800" font-size="86" fill="#fff">$</text></g>'),
    "house": ('<g filter="url(#{id}s)"><path d="M30 92l70-60 70 60" fill="none" stroke="url(#{id})" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>'
              '<path d="M50 86v76h100V86L100 44z" fill="url(#{id})"/><rect x="86" y="112" width="28" height="50" rx="4" fill="#f4fffb"/></g>'),
    "key": ('<g filter="url(#{id}s)"><circle cx="70" cy="96" r="42" fill="url(#{id})"/><circle cx="62" cy="96" r="14" fill="#06140f"/>'
            '<path d="M108 88h70v18h-14v20h-18v-20h-38z" fill="#f4fffb"/></g>'),
    "bank": ('<g filter="url(#{id}s)"><path d="M24 70l76-42 76 42z" fill="url(#{id})"/>'
             '<path d="M40 78h20v64H40zM90 78h20v64H90zM140 78h20v64h-20z" fill="#f4fffb"/><rect x="24" y="146" width="152" height="18" rx="4" fill="url(#{id})"/></g>'),
    "chart": ('<g filter="url(#{id}s)"><rect x="30" y="110" width="30" height="50" rx="5" fill="#f4fffb"/>'
              '<rect x="80" y="80" width="30" height="80" rx="5" fill="url(#{id})"/><rect x="130" y="44" width="30" height="116" rx="5" fill="url(#{id})"/>'
              '<path d="M30 88l50-34 30 18 56-44" fill="none" stroke="#f4fffb" stroke-width="9" stroke-linecap="round"/></g>'),
    "shield": ('<g filter="url(#{id}s)"><path d="M100 22l66 24v48c0 40-28 68-66 82-38-14-66-42-66-82V46z" fill="url(#{id})"/>'
               '<path d="M70 98l22 22 40-44" fill="none" stroke="#f4fffb" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/></g>'),
    "doc": ('<g filter="url(#{id}s)"><path d="M48 24h76l32 32v116H48z" fill="#f4fffb"/><path d="M124 24v32h32z" fill="url(#{id})"/>'
            '<path d="M70 92h62M70 116h62M70 140h40" stroke="#2fe3a6" stroke-width="10" stroke-linecap="round"/></g>'),
    "tree": ('<g filter="url(#{id}s)"><circle cx="100" cy="78" r="50" fill="url(#{id})"/><circle cx="66" cy="104" r="34" fill="url(#{id})"/>'
             '<circle cx="136" cy="104" r="34" fill="url(#{id})"/><rect x="92" y="118" width="16" height="56" rx="4" fill="#f4fffb"/></g>'),
}

BENEFIT_ALIAS = {"bat-tay": "handshake", "ban-do": "map", "tien": "dollar", "ngan-hang": "bank", "nha": "house",
                 "chia-khoa": "key", "tang-gia": "chart", "sinh-loi": "chart", "phap-ly": "doc", "so-hong": "doc",
                 "an-ninh": "shield", "xanh": "tree", "cay": "tree"}


def benefit_svg(name, uid):
    name = BENEFIT_ALIAS.get(name, name)
    body = BENEFIT.get(name) or BENEFIT["house"]
    return (f'<svg viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg">{_GRAD.format(id=uid)}'
            f'{body.format(id=uid)}</svg>')
