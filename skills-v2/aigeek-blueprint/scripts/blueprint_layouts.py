#!/usr/bin/env python3
"""AI Geek Blueprint — scene layouts.

A storyboard can describe *what* each scene shows (`scenes`) instead of *where* things go.
expand() turns every scene into items, marks and a camera shot using one of several layouts
for its intent, places the scenes on the sheet with the video's arrangement, and sizes every
scene box to the visible frame so nothing lands outside it.

Scene intents and their layouts are listed in INTENTS; content fields per intent are in
references/storyboard-spec.md.
"""
import hashlib, math

Z0 = 1.4  # screen px per world unit when a scene box fills the view

INTENTS = {
    "title": ["title-left", "title-center", "title-plate"],
    "subject": ["hero-dim", "spec-sheet", "exploded", "elevation", "target"],
    "compare": ["side-by-side", "scale-bars", "lineup", "versus", "cards"],
    "group": ["row", "grid", "formation", "arc", "orbit"],
    "facts": ["panel", "ticker", "split", "annotated", "boxed"],
    "route": ["chain", "zigzag", "hub"],
    "timeline": ["ruler", "ladder", "steps"],
    "stat": ["counter", "gauge", "bar"],
    "recap": ["overview"],
}
ARRANGE = ["snake", "columns", "zigzag", "brick", "spiral", "ring"]
TOPVIEW = {"jet", "airliner", "drone"}  # drawn nose-up; rotate to fly sideways
# layouts whose left-to-right order carries meaning (time, sequence, reading order) are never mirrored
NOFLIP = {"side-by-side", "cards", "row", "panel", "ticker", "split", "boxed", "chain", "zigzag", "ruler", "ladder", "steps",
          "title-center", "title-plate", "counter", "gauge", "bar"}


def _nums(items): return [i.get("num") for i in items]

def usable(layout, sc):
    items = sc.get("items", []); n = len(items)
    if layout in ("scale-bars", "lineup"):
        return n >= 2 and all(isinstance(v, (int, float)) and v > 0 for v in _nums(items))
    if layout == "versus": return n == 2
    if layout == "cards": return 2 <= n <= 4
    if layout == "annotated": return bool(sc.get("icon"))
    if layout == "split": return len(sc.get("lines", [])) >= 4
    if layout == "hub": return len(sc.get("points", [])) >= 4
    if layout in ("exploded",): return len(sc.get("specs", [])) + len(sc.get("parts", [])) >= 2
    return True

def candidates(sc):
    lays = INTENTS.get(sc.get("intent", ""), [])
    return [l for l in lays if usable(l, sc)] or lays[:1]

def _h(*parts): return int(hashlib.md5("|".join(map(str, parts)).encode("utf-8")).hexdigest(), 16)

def default_layout(sc, key):
    c = candidates(sc)
    return c[_h(key) % len(c)] if c else None


# ---------------------------------------------------------------- arrangement of scene boxes
def cells(pattern, n):
    """Cell centres (in box units) for n scenes; compact so the sheet stays small."""
    if n <= 0: return []
    if pattern == "columns":
        rows = max(1, math.ceil(math.sqrt(n))); out = []
        for k in range(n):
            c, r = divmod(k, rows); out.append((c, r if c % 2 == 0 else rows - 1 - r))
        return out
    if pattern == "zigzag":
        return [(k * .62, k % 2) for k in range(n)]
    if pattern == "brick":
        cols = max(1, math.ceil(math.sqrt(n))); out = []
        for k in range(n):
            r, c = divmod(k, cols); out.append((c + .5 * (r % 2), r))
        return out
    if pattern == "spiral":
        out, x, y, dx, dy, seg, walked, turns = [(0, 0)], 0, 0, 1, 0, 1, 0, 0
        while len(out) < n:
            x, y = x + dx, y + dy; out.append((x, y)); walked += 1
            if walked == seg:
                walked = 0; dx, dy = -dy, dx; turns += 1
                if turns % 2 == 0: seg += 1
        return out
    if pattern == "ring":
        side = max(2, math.ceil((n + 4) / 4)); per = []
        per += [(c, 0) for c in range(side)]; per += [(side - 1, r) for r in range(1, side)]
        per += [(c, side - 1) for c in range(side - 2, -1, -1)]; per += [(0, r) for r in range(side - 2, 0, -1)]
        return per[:n]
    cols = max(1, math.ceil(math.sqrt(n))); out = []  # snake (default)
    for k in range(n):
        r, c = divmod(k, cols); out.append((c if r % 2 == 0 else cols - 1 - c, r))
    return out


# ---------------------------------------------------------------- scene builder
class B:
    def __init__(s, sid, ox, oy, bw, bh, flip, t0, t1, clock, aspect):
        s.sid, s.ox, s.oy, s.bw, s.bh, s.flip, s.t0, s.t1 = sid, ox, oy, bw, bh, flip, t0, t1
        s.clock, s.aspect = clock, aspect; s.items, s.marks = [], []
        m = min(bw, bh) * (1.0 if bw >= bh else 1.3); s.m = m  # portrait: larger type for phone screens
        s.h0, s.h1, s.h2, s.h3, s.ls, s.ns = m * .1, m * .072, m * .052, m * .036, m * .03, m * .028
        s.wide = bw >= bh

    def P(s, u, v): return [round(s.ox + (-u if s.flip else u) * s.bw, 1), round(s.oy + v * s.bh, 1)]
    def id(s, n): return f"{s.sid}.{n}"
    def al(s, a): return {"left": "right", "right": "left"}.get(a, a) if s.flip else a
    def px(s, world): return world * Z0  # world length -> screen px at the scene's zoom

    def when(s, ref, dflt): return dflt if ref is None else float(s.clock(ref))

    def times(s, els, start=1.0, end=1.2):
        n = len(els); a = s.t0 + start; span = max(.6, s.t1 - end - a)
        return [s.when(e.get("at") if isinstance(e, dict) else None, a + span * k / max(1, n)) for k, e in enumerate(els)]

    def life(s, t): return round(max(2.5, s.t1 - t + .2), 2)

    def icon(s, n, icon, u, v, mw, mh, at, label="", rot=0):
        asp = s.aspect.get(icon, 1.0)
        if label: mh -= (s.ls * 1.6 + 30) / s.bh  # caption hangs below the body
        side = rot % 180 == 90
        size = min(mw * s.bw * asp, mh * s.bh) if side else min(mw * s.bw, mh * s.bh * asp)
        it = dict(id=s.id(n), type="icon", icon=icon, at=s.P(u, v), size=round(max(40, size)), show=round(at, 3))
        if label: it.update(label=label, label_size=round(s.ls))
        if rot: it["rot"] = -rot if s.flip else rot
        s.items.append(it)
        w, h = (size / asp, size) if side else (size, size / asp)
        return it["id"], (w / s.bw, h / s.bh)

    def label(s, n, lines, sizes, u, v, at, align="center", accent=False, mw=.9):
        s.items.append(dict(id=s.id(n), type="label", lines=lines, sizes=[round(x) for x in sizes], at=s.P(u, v),
                            show=round(at, 3), align=s.al(align), max_w=round(mw * s.bw), accent=accent))
        return s.id(n)

    def note(s, n, lines, u, v, w, at, plain=False, size=None):
        s.items.append(dict(id=s.id(n), type="note", lines=lines, at=s.P(u, v), w=round(w * s.bw), max_w=round(w * s.bw),
                            size=round(size or s.ns), show=round(at, 3), plain=plain))
        return s.id(n)

    def point(s, n, u, v, at, label=""):
        it = dict(id=s.id(n), type="point", at=s.P(u, v), size=round(s.m * .07), show=round(at, 3))
        if label: it.update(label=label, label_size=round(s.ls))
        s.items.append(it); return it["id"]

    def mark(s, **m):
        if "at" in m: m["at"] = round(m["at"], 3)
        if "off" in m: m["off"] = [round(-m["off"][0] if s.flip else m["off"][0]), round(m["off"][1])]
        if "align" in m: m["align"] = s.al(m["align"])
        tg = m.get("target")
        if s.flip and isinstance(tg, str) and "," in tg:  # mirror the anchor on the body together with the offset
            iid, _, uv = tg.partition(":"); u, v = uv.split(","); m["target"] = f"{iid}:{-float(u):g},{v}"
        s.marks.append(m)

    def tag(s, text, u, v, at, align="center", accent=False, size=None, until=None):
        m = dict(type="tag", text=text, pos=s.P(u, v), at=at, align=align, accent=accent, size=round((size or 26) * (1 if s.wide else 1.15)))
        if until is not None: m["until"] = round(until, 3)
        s.mark(**m)


def spec_text(sp):
    k, v = str(sp.get("label", "")).strip(), str(sp.get("value", "")).strip()
    return f"{k}: {v}" if k and v else (k or v)


# ---------------------------------------------------------------- layouts per intent
def L_title(b, sc, lay):
    t = b.when(sc.get("show"), b.t0 + .2); title = sc.get("title", ""); sub = sc.get("sub", "")
    lines = [title] + ([sub] if sub else []); sizes = [b.h0 * 1.25] + ([b.h3] if sub else [])
    if lay == "title-left":
        b.label("t", lines, sizes, -.44, -.04, t, align="left", mw=.86)
        b.mark(type="rule", **{"from": b.P(-.44, .2), "to": b.P(.05, .2)}, at=t + .5, dur=.6)
        if sc.get("kicker"): b.tag(sc["kicker"], -.44, -.34, t + .2, align="left", accent=True)
    elif lay == "title-plate":
        b.label("t", lines, sizes, 0, 0, t, mw=.76)
        b.mark(type="frame", **{"from": b.P(-.43, -.34), "to": b.P(.43, .34)}, at=t)
        if sc.get("kicker"): b.tag(sc["kicker"], 0, -.25, t + .3, accent=True)
    else:
        b.label("t", lines, sizes, 0, .02, t, mw=.9)
        for v in (-.27, .3): b.mark(type="rule", **{"from": b.P(-.45, v), "to": b.P(.45, v)}, at=t + .3, dur=.7, dim=True)
        if sc.get("kicker"): b.tag(sc["kicker"], 0, -.36, t + .2, accent=True)


def L_subject(b, sc, lay):
    if not b.wide:  # portrait: a long hull is width-limited, so let it use the full width
        ic_ = b.icon; b.icon = lambda n, icon, u, v, mw, mh, at, label="", rot=0: ic_(n, icon, u, v, min(.9, mw * 1.4), mh, at, label, rot)
    icon = sc.get("icon", "ship"); lab = sc.get("label", ""); specs = list(sc.get("specs", [])); parts = list(sc.get("parts", []))
    t_ic = b.when(sc.get("show"), b.t0 + .3); ts = b.times(specs + parts, 1.2)
    st, pt = ts[:len(specs)], ts[len(specs):]
    if lay == "spec-sheet":
        if b.wide: ic, _ = b.icon("obj", icon, -.22, .0, .48, .62, t_ic, lab); nu, nv, nw = .27, 0, .4
        else: ic, _ = b.icon("obj", icon, 0, -.24, .86, .34, t_ic, lab); nu, nv, nw = 0, .24, .86
        lines = [lab or sc.get("title", "")] + [spec_text(x) for x in specs]
        nid = b.note("sheet", lines, nu, nv, nw, t_ic + .5)
        for i, t in enumerate(st): b.mark(type="box", target=nid, line=i + 1, at=t)
        for i, (p, t) in enumerate(zip(parts, pt)):
            u = -.3 + .6 * (i + .5) / len(parts)
            b.mark(type="callout", target=f"{ic}:{p.get('u', u)},{p.get('v', -.3)}", n=i + 1, text=p.get("text", ""),
                   off=[-120 if b.wide else 90 * (1 if i % 2 else -1), -110 - 60 * (i % 2)], at=t, life=b.life(t))
        return
    if lay == "exploded":
        b.label("name", [lab], [b.h2], 0, -.43, t_ic, mw=.8)
        ic, (w, h) = b.icon("obj", icon, 0, .04, .44, .42, t_ic)
        b.mark(type="frame", target=ic, at=t_ic + .3)
        ev = [spec_text(x) for x in specs] + [p.get("text", "") for p in parts]; n = len(ev)
        for k, (txt, t) in enumerate(zip(ev, st + pt)):
            u = -.36 + .72 * k / max(1, n - 1) if n > 1 else 0; up = k % 2 == 0
            dx = 1 if u >= 0 else -1
            b.mark(type="callout", target=f"{ic}:{u},{-.25 if up else .25}", n=k + 1, text=txt,
                   off=[dx * b.px(b.bw * (.06 + .1 * abs(u))), (-1 if up else 1) * b.px(b.bh * (h / 2 + .1 + .08 * (k // 2)))], at=t, life=b.life(t))
        return
    if lay == "elevation":
        b.label("name", [lab], [b.h2], -.46, -.42, t_ic, align="left", mw=.5)
        ic, (w, h) = b.icon("obj", icon, 0, -.02, .62, .4, t_ic)
        if specs: b.mark(type="dimension", **{"from": f"{ic}:bl", "to": f"{ic}:br"}, offset=round(.09 * b.bh), label=str(specs[0].get("value", "")), at=st[0])
        for i, (x, t) in enumerate(zip(specs[1:], st[1:])):
            if b.wide: b.tag(spec_text(x), .46, -.42 + i * .1, t, align="right", accent=True)
            else: b.tag(spec_text(x), -.46, -.31 + i * .08, t, align="left", accent=True)
        for i, (p, t) in enumerate(zip(parts, pt)):
            if i == 0: b.mark(type="lock", target=ic, label=p.get("text", ""), at=t, life=b.life(t))
            else: b.mark(type="callout", target=f"{ic}:{-.3 + .6 * i / len(parts)},-.3", n=i, text=p.get("text", ""), off=[130, -140], at=t, life=b.life(t))
        return
    if lay == "target":
        ic, (w, h) = b.icon("obj", icon, 0, -.02, .36, .34, t_ic, lab)
        b.mark(type="rings", target=ic, radii=[round(b.bh * r) for r in (.2, .3, .4)], at=t_ic + .4)
        corners = [(-.45, -.4, "left"), (.45, -.4, "right"), (-.45, .4, "left"), (.45, .4, "right")]
        rest = list(zip(specs, st))
        if rest:
            sp, t = rest.pop(0); b.mark(type="lock", target=ic, label=spec_text(sp), at=t, life=b.life(t))
        for (sp, t), (u, v, a) in zip(rest, corners): b.tag(spec_text(sp), u, v, t, align=a, accent=True)
        for i, (p, t) in enumerate(zip(parts, pt)):
            b.mark(type="callout", target=f"{ic}:{-.25 + .5 * i / max(1, len(parts) - 1)},-.3", n=i + 1, text=p.get("text", ""),
                   off=[220 * (1 if i % 2 else -1), b.px(b.bh * (h / 2 + .12))], at=t, life=b.life(t))
        return
    # hero-dim
    b.label("name", [lab], [b.h2], 0, -.42, t_ic, mw=.86)
    ic, (w, h) = b.icon("obj", icon, 0, -.02, .66, .36, t_ic)
    if specs:
        b.mark(type="dimension", **{"from": f"{ic}:bl", "to": f"{ic}:br"}, offset=round(.08 * b.bh), label=str(specs[0].get("value", "")), at=st[0])
    rest = list(zip(specs[1:], st[1:]))
    for i, (sp, t) in enumerate(rest):
        u = 0 if len(rest) == 1 else -.3 + .6 * i / (len(rest) - 1)
        b.tag(spec_text(sp), u, .4, t, accent=True)
    for i, (p, t) in enumerate(zip(parts, pt)):
        u = -.3 + .6 * (i + .5) / len(parts)
        b.mark(type="callout", target=f"{ic}:{p.get('u', u)},{p.get('v', -.3)}", n=i + 1, text=p.get("text", ""),
               off=[150 * (1 if u >= 0 else -1), -b.px(b.bh * (h / 2 + .06))], at=t, life=b.life(t))


def L_compare(b, sc, lay):
    its = sc.get("items", []); n = len(its); ts = b.times(its, .6, 1.5); ttl = sc.get("title", "")
    vals = [spec_text({"label": "", "value": i.get("value", "")}) for i in its]
    top = .0
    if ttl and lay not in ("versus",):
        b.label("ttl", [ttl], [b.h2], 0, -.43, b.t0 + .2, mw=.9); top = .1
    if lay == "scale-bars" or lay == "lineup":
        mx = max(i["num"] for i in its); rows = [-.32 + top / 2 + (.72 - top / 2) * (k + .5) / n for k in range(n)]
        rh = (.72 - top / 2) / n
        if lay == "scale-bars":
            for k, (it, t, v) in enumerate(zip(its, ts, rows)):
                b.icon(f"i{k}", it.get("icon", "ship"), -.34, v, .22, rh * .8, t)
                b.tag(it.get("label", ""), -.21, v - rh * .32, t, align="left", size=22)
                x1 = -.2 + .48 * it["num"] / mx
                b.mark(type="rule", **{"from": b.P(-.2, v + rh * .05), "to": b.P(x1, v + rh * .05)}, at=t + .3, dur=.8, width=10)
                b.tag(vals[k], x1 + .02, v + rh * .05, t + 1.0, align="left", accent=True)
            return
        datum = -.38
        b.mark(type="rule", **{"from": b.P(datum, -.4 + top), "to": b.P(datum, .44)}, at=b.t0 + .3, dur=.6, dim=True)
        asp = [b.aspect.get(i.get("icon", "ship"), 1) for i in its]
        w0 = min(.5, min(rh * .78 * b.bh * a / b.bw * mx / i["num"] for a, i in zip(asp, its)))
        for k, (it, t, v) in enumerate(zip(its, ts, rows)):
            w = w0 * it["num"] / mx
            b.icon(f"i{k}", it.get("icon", "ship"), datum + w / 2, v, w, rh * .9, t)
            b.tag(f"{it.get('label', '')} · {vals[k]}".strip(" ·"), datum + w + .03, v, t + .4, align="left", accent=True)
        return
    if lay == "versus" and n == 2:
        if b.wide:
            for k, u in enumerate((-.27, .27)):
                b.icon(f"i{k}", its[k].get("icon", "ship"), u, -.06, .38, .5, ts[k], its[k].get("label", ""))
                b.tag(vals[k], u, .38, ts[k] + .5, accent=True, size=34)
            b.label("vs", ["VS"], [b.h0], 0, -.06, ts[1] - .3, accent=True)
        else:
            for k, v in enumerate((-.3, .17)):
                b.icon(f"i{k}", its[k].get("icon", "ship"), 0, v, .8, .2, ts[k], its[k].get("label", ""))
                b.tag(vals[k], 0, v + .15, ts[k] + .5, accent=True, size=34)
            b.label("vs", ["VS"], [b.h1], .36, -.06, ts[1] - .3, accent=True)
        if ttl: b.tag(ttl, 0, -.44, b.t0 + .2)
        return
    if lay == "cards":
        cols = 2 if (n == 4 or not b.wide) else n; rows = math.ceil(n / cols)
        cw, chh = .92 / cols, (.86 - top) / rows
        for k, (it, t) in enumerate(zip(its, ts)):
            r, c = divmod(k, cols); cu = -.46 + cw * (c + .5); cv = -.43 + top + chh * (r + .5)
            b.mark(type="frame", **{"from": b.P(cu - cw * .46, cv - chh * .46), "to": b.P(cu + cw * .46, cv + chh * .46)}, at=t - .2)
            b.icon(f"i{k}", it.get("icon", "ship"), cu, cv - chh * .1, cw * .78, chh * .58, t, it.get("label", ""))
            b.tag(vals[k], cu, cv + chh * .36, t + .5, accent=True)
        return
    # side-by-side
    for k, (it, t) in enumerate(zip(its, ts)):
        if b.wide:
            u = -.5 + (k + .5) / n; b.icon(f"i{k}", it.get("icon", "ship"), u, -.04 + top / 2, .86 / n, .5 - top, t, it.get("label", ""))
            b.tag(vals[k], u, .38, t + .5, accent=True)
        else:
            v = -.42 + top + (.86 - top) * (k + .5) / n
            b.icon(f"i{k}", it.get("icon", "ship"), -.16, v, .6, (.86 - top) / n * .8, t, it.get("label", ""))
            b.tag(vals[k], .3, v, t + .5, accent=True)


def L_group(b, sc, lay):
    its = sc.get("items", []); n = max(1, len(its)); ts = b.times(its, .5, 1.5); ttl = sc.get("title", "")
    top = 0
    if ttl and lay != "orbit": b.label("ttl", [ttl], [b.h2], 0, -.43, b.t0 + .2, mw=.9); top = .1
    pos = []
    if lay == "grid":
        cols = math.ceil(math.sqrt(n * (b.bw / b.bh))) if b.wide else max(1, math.ceil(math.sqrt(n * .6)))
        cols = max(1, min(n, cols)); rows = math.ceil(n / cols)
        pos = []
        for k in range(n):  # last row centred instead of left-aligned
            r, c = divmod(k, cols); cnt = min(cols, n - r * cols)
            pos.append((-.46 + .92 * (c + .5 + (cols - cnt) / 2) / cols, -.42 + top + (.86 - top) * (r + .5) / rows, .86 / cols, (.82 - top) / rows))
    elif lay == "formation":
        lead = (.3, top / 2) if b.wide else (0, -.3 + top); rmax = max(1, n // 2)
        du, dv = min(.22, .62 / rmax), min(.2, (.34 - top / 2) / rmax)  # V spacing shrinks with more aircraft
        for k in range(n):
            r = (k + 1) // 2; sg = 1 if k % 2 else -1
            if b.wide: pos.append((lead[0] - du * r, lead[1] + sg * dv * r if k else lead[1], min(.2, du * .9), min(.26, dv * 1.1)))
            else: pos.append((lead[0] + sg * min(.22, .38 / rmax) * r if k else 0, lead[1] + min(.2, .6 / rmax) * r, .26, min(.18, .5 / rmax)))
    elif lay == "arc":
        for k in range(n):
            a = math.pi * (k + .5) / n
            pos.append((-.4 * math.cos(a), .3 - .55 * math.sin(a) + top / 2, .7 / max(2, n), .3))
    elif lay == "orbit":
        if ttl: b.label("hub", [ttl], [b.h3 * 1.2], 0, 0, b.t0 + .2, mw=.3)
        for k in range(n):
            a = -math.pi / 2 + 2 * math.pi * k / n
            pos.append((.34 * math.cos(a), .32 * math.sin(a), .22, .22))
    else:  # row
        for k in range(n):
            if b.wide: pos.append((-.5 + (k + .5) / n, top / 2, .88 / n, .6))
            else: pos.append((0, -.44 + top + (.88 - top) * (k + .5) / n, .7, (.84 - top) / n))
    for k, (it, t, (u, v, mw, mh)) in enumerate(zip(its, ts, pos)):
        ic = it.get("icon", "jet"); rot = 90 if (lay == "formation" and b.wide and ic in TOPVIEW) else 0
        iid, _ = b.icon(f"i{k}", ic, u, v, mw, mh, t, it.get("label", ""), rot=rot)
        if lay == "orbit" and ttl:
            b.mark(type="rule", **{"from": b.P(.09 * math.cos(math.atan2(v, u)), .09 * math.sin(math.atan2(v, u))), "to": b.P(u * .62, v * .62)},
                   at=t, dur=.5, dim=True, dashed=True)


def L_facts(b, sc, lay):
    head = sc.get("heading", sc.get("title", "")); lines = [l if isinstance(l, str) else l.get("text", "") for l in sc.get("lines", [])]
    raw = sc.get("lines", []); ts = b.times(raw, .9, 1.4); t0 = b.when(sc.get("show"), b.t0 + .3)
    if lay == "ticker":
        if head: b.label("h", [head], [b.h2], -.46, -.4, t0, align="left", mw=.9)
        n = max(1, len(lines)); step = min(.13, .7 / n)
        for k, (l, t) in enumerate(zip(lines, ts)): b.tag(l, -.46, -.24 + k * step, t, align="left", size=30)
        return
    if lay == "split" and len(lines) >= 4:
        if head: b.label("h", [head], [b.h2], 0, -.42, t0, mw=.9)
        h = math.ceil(len(lines) / 2)
        if b.wide:
            b.note("a", lines[:h], -.235, .06, .44, t0 + .3, plain=True); b.note("b", lines[h:], .235, .06, .44, ts[h] - .3, plain=True)
        else:
            b.note("a", lines[:h], 0, -.14, .9, t0 + .3, plain=True); b.note("b", lines[h:], 0, .24, .9, ts[h] - .3, plain=True)
        return
    if lay == "annotated" and sc.get("icon"):
        ic, (w, h) = b.icon("obj", sc["icon"], -.2 if b.wide else 0, 0 if b.wide else -.18, .5 if b.wide else .8, .6 if b.wide else .36, t0, sc.get("label", ""))
        if head: b.label("h", [head], [b.h2], 0, -.43, t0, mw=.9)
        n = len(lines)
        for k, (l, t) in enumerate(zip(lines, ts)):
            row = (k - (n - 1) / 2) * 62
            if b.wide: b.mark(type="callout", target=f"{ic}:{.1 + .3 * k / max(1, n - 1)},-.2", n=k + 1, text=l, off=[b.px(b.bw * .14), row], at=t, life=b.life(t))
            else:  # portrait: numbered markers on the body, the text as a numbered list underneath
                b.mark(type="callout", target=f"{ic}:{-.36 + .72 * k / max(1, n - 1)},-.2", n=k + 1, text="", off=[0, -b.px(b.bh * (h / 2 + .03))], at=t, life=b.life(t))
                b.tag(f"{k + 1}  {l}", -.44, .1 + .5 * k / max(4, n), t + .1, align="left", size=26)
        return
    nid = b.note("n", ([head] if head else []) + lines, 0, 0, .66 if b.wide else .9, t0)
    if lay == "boxed":
        b.mark(type="frame", target=nid, at=t0 + .3)
        if head: b.mark(type="underline", target=nid, line=0, at=t0 + .6)
    off = 1 if head else 0
    for k, (r, t) in enumerate(zip(raw, ts)):
        if isinstance(r, dict) and r.get("at") is not None: b.mark(type="box", target=nid, line=k + off, at=t)


def L_route(b, sc, lay):
    pts = sc.get("points", []); n = len(pts); ts = b.times(pts, .4, 1.5); ttl = sc.get("title", "")
    if ttl: b.label("ttl", [ttl], [b.h2], 0, -.43, b.t0 + .2, mw=.9)
    if lay == "hub" and n >= 4:
        pos = [(0, .04)] + [(.38 * math.cos(-math.pi / 2 + 2 * math.pi * k / (n - 1)) * (1 if b.wide else .8),
                             .04 + .32 * math.sin(-math.pi / 2 + 2 * math.pi * k / (n - 1))) for k in range(n - 1)]
    elif lay == "zigzag":
        pos = [((-.4 + .8 * k / max(1, n - 1), .04 + (.18 if k % 2 else -.18)) if b.wide else ((.22 if k % 2 else -.22), -.32 + .7 * k / max(1, n - 1))) for k in range(n)]
    else:
        pos = [((-.4 + .8 * k / max(1, n - 1), .06) if b.wide else (0, -.32 + .7 * k / max(1, n - 1))) for k in range(n)]
    ids = []
    for k, (p, t, (u, v)) in enumerate(zip(pts, ts, pos)):
        if p.get("icon"): ids.append(b.icon(f"p{k}", p["icon"], u, v, .16, .16, t, p.get("label", ""))[0])
        else: ids.append(b.point(f"p{k}", u, v, t, p.get("label", "")))
    pairs = [(0, k) for k in range(1, n)] if lay == "hub" else [(k - 1, k) for k in range(1, n)]
    for j, (a, c) in enumerate(pairs):
        m = dict(type="route", points=[ids[a], ids[c]], bulge=(.12 if j % 2 else -.12) if lay != "hub" else .06, at=ts[c] - .2, dur=.9)
        if j == 0 and sc.get("label"): m["label"] = sc["label"]
        b.mark(**m)


def L_timeline(b, sc, lay):
    ev = sc.get("events", []); n = max(1, len(ev)); ts = b.times(ev, .7, 1.4); ttl = sc.get("title", "")
    if ttl: b.label("ttl", [ttl], [b.h2], 0, -.43, b.t0 + .2, mw=.9)
    if lay == "ruler" and b.wide:
        b.mark(type="rule", **{"from": b.P(-.46, .04), "to": b.P(.46, .04)}, at=b.t0 + .3, dur=.8)
        for k, (e, t) in enumerate(zip(ev, ts)):
            u = -.4 + .8 * k / max(1, n - 1); up = k % 2 == 0
            b.point(f"e{k}", u, .04, t)
            b.tag(str(e.get("date", "")), u, .04 + (-.1 if up else .1), t + .1, accent=True, size=30)
            b.tag(e.get("text", ""), u, .04 + (-.21 if up else .21), t + .3, size=24)
        return
    if lay == "steps" and b.wide:
        prev = None
        for k, (e, t) in enumerate(zip(ev, ts)):
            u = -.42 + .62 * k / max(1, n - 1); v = .3 - .6 * k / max(1, n - 1)
            if prev: b.mark(type="rule", **{"from": b.P(*prev), "to": b.P(u, prev[1])}, at=t - .4, dur=.3); b.mark(type="rule", **{"from": b.P(u, prev[1]), "to": b.P(u, v)}, at=t - .1, dur=.2)
            b.point(f"e{k}", u, v, t); b.tag(str(e.get("date", "")), u, v - .08, t + .1, accent=True)
            b.tag(e.get("text", ""), u + .03, v + .07, t + .3, align="left", size=24); prev = (u, v)
        return
    x = -.4 if b.wide else -.42  # ladder (also the portrait form of ruler/steps)
    b.mark(type="rule", **{"from": b.P(x, -.36 + (.06 if ttl else 0)), "to": b.P(x, .44)}, at=b.t0 + .3, dur=.8)
    for k, (e, t) in enumerate(zip(ev, ts)):
        v = -.3 + (.06 if ttl else 0) + (.7 - (.06 if ttl else 0)) * k / max(1, n - 1)
        b.point(f"e{k}", x, v, t)
        b.tag(str(e.get("date", "")), x + .05, v, t + .1, align="left", accent=True, size=30)
        b.tag(e.get("text", ""), x + (.28 if b.wide else .3), v, t + .3, align="left", size=24)


def L_stat(b, sc, lay):
    t = b.when(sc.get("show"), b.t0 + .6); lab = sc.get("label", ""); v = float(sc.get("value", 0)); unit = sc.get("unit", "")
    mx = float(sc.get("max", v * 1.25 or 1)); fr = float(sc.get("from", 0))
    if lab: b.label("l", [lab], [b.h2], 0, -.34, b.t0 + .2, mw=.9)
    if lay == "gauge":
        b.mark(type="gauge", pos=b.P(0, .2), r=round(.36 * b.bh), value=v, max=mx, unit=unit, at=t, dur=1.6, **{"from": fr})
    elif lay == "bar":
        b.mark(type="rule", **{"from": b.P(-.42, .14), "to": b.P(.42, .14)}, at=b.t0 + .4, dur=.5, dim=True, width=14)
        b.mark(type="rule", **{"from": b.P(-.42, .14), "to": b.P(-.42 + .84 * v / mx, .14)}, at=t, dur=1.6, width=14)
        b.mark(type="counter", pos=b.P(0, -.06), **{"from": fr}, to=v, unit=unit, at=t, dur=1.6, size=64, off=[0, 0])
    else:
        b.mark(type="counter", pos=b.P(0, .04), **{"from": fr}, to=v, unit=unit, at=t, dur=1.6, size=96, off=[0, 0])
        b.mark(type="rule", **{"from": b.P(-.3, .22), "to": b.P(.3, .22)}, at=t + 1.6, dur=.4)
    if sc.get("note"): b.tag(sc["note"], 0, .42, t + 1.8, size=24)


BUILDERS = dict(title=L_title, subject=L_subject, compare=L_compare, group=L_group, facts=L_facts,
                route=L_route, timeline=L_timeline, stat=L_stat)


# ---------------------------------------------------------------- expand a storyboard
def box_size(view, W, H):
    vw, vh = view[2] - view[0], view[3] - view[1]
    return vw * .92 / Z0, vh * .92 / Z0

def expand(sb, style, clock, aspect, view, WH, t_end):
    W, H = WH; bw, bh = box_size(view, W, H); scenes = sb["scenes"]
    starts = [float(clock(sc.get("at", 0))) for sc in scenes]
    order = sorted(range(len(scenes)), key=lambda i: starts[i])
    content = [i for i in order if scenes[i].get("intent") != "recap"]
    cs = cells(style.get("arrange", "snake"), len(content))
    gx, gy = .24, .3
    cw, ch = bw * (1 + gx), bh * (1 + gy)
    xs = [c[0] * cw for c in cs] or [0]; ys = [c[1] * ch for c in cs] or [0]
    # margin must cover the whole screen around an edge box, including the side the chrome covers
    vx0, vy0, vx1, vy1 = view; vw, vh = vx1 - vx0, vy1 - vy0
    mx = bw / 2 + (max(vx0, W - vx1) + vw * .04) / Z0 + 120
    my = bh / 2 + (max(vy0, H - vy1) + vh * .04) / Z0 + 120
    grid = max(20, int(round(bh / 24 / 10) * 10))
    WW = int(math.ceil((max(xs) - min(xs) + 2 * mx) / grid) * grid); WH_ = int(math.ceil((max(ys) - min(ys) + 2 * my) / grid) * grid)
    WW, WH_ = max(WW, int(W / Z0 * 1.05)), max(WH_, int(H / Z0 * 1.05))
    centre = {i: (c[0] * cw - min(xs) + mx, c[1] * ch - min(ys) + my) for i, c in zip(content, cs)}
    items, marks, cams, overs, meta = [], [], [], [], []
    chapter = style.get("chapter", "none"); nn = len(content)
    for rank, i in enumerate(order):
        sc = scenes[i]; t0 = starts[i]; nxt = [starts[j] for j in order if starts[j] > t0]
        t1 = min(nxt) if nxt else t_end
        sid = str(sc.get("id", f"s{i + 1}"))
        if sc.get("intent") == "recap":
            cams.append(dict(at=t0, focus="all", fill=.9)); meta.append(dict(t0=t0, t1=t1, title=sc.get("title", ""), specs=[], box=None, n=0)); continue
        ox, oy = centre[i]; k = content.index(i) + 1
        lay = sc.get("layout") or default_layout(sc, f"{sid}|{sc.get('intent')}|{style.get('palette')}")
        if lay not in INTENTS.get(sc.get("intent", ""), []):
            raise SystemExit(f"[blueprint] scene {sid}: layout '{lay}' is not a {sc.get('intent')} layout (have: {', '.join(INTENTS.get(sc.get('intent', ''), []))})")
        cy, cbh = oy, bh
        if chapter == "corner":  # reserve a band at the top of the box for the scene number
            cy, cbh = oy + bh * .07, bh * .86
        noflip = lay in NOFLIP or (lay == "annotated" and bw < bh)  # portrait annotated ends in a list
        b = B(sid, ox, cy, bw, cbh, bool(sc.get("flip")) and not noflip, t0, t1, clock, aspect)
        body = dict(sc)
        if sc.get("intent") != "title" and (style.get("chrome", "none") != "none" or chapter == "corner"):
            body.pop("title", None)  # the chrome / corner band already names the scene
        BUILDERS[sc["intent"]](b, body, lay)
        title = sc.get("title") or sc.get("label") or sc.get("heading") or ""
        if chapter == "corner":
            hb = B(sid, ox, oy, bw, bh, False, t0, t1, clock, aspect)
            hb.label("num", [f"{k:02d}  {title}".strip() if style.get("chrome", "none") == "none" else f"{k:02d}"], [hb.h3 * 1.25], -.46, -.44, t0 + .15, align="left", mw=.92)
            hb.mark(type="rule", **{"from": hb.P(-.46, -.39), "to": hb.P(.46, -.39)}, at=t0 + .3, dur=.6, dim=True)
            b.items += hb.items; b.marks += hb.marks
        elif chapter == "card" and title and rank > 0:
            overs.append(dict(type="chapter", at=round(t0, 3), dur=1.1, num=f"{k:02d}", title=title))
        items += b.items; marks += b.marks
        box = [[round(ox - bw / 2, 1), round(oy - bh / 2, 1)], [round(ox + bw / 2, 1), round(oy + bh / 2, 1)]]
        cams.append(dict(at=round(t0, 3), focus=box, frame="focus", fill=.92, scene=len(meta)))
        specs = []
        if sc.get("intent") == "subject":
            sp = list(sc.get("specs", [])); specs = list(zip(map(spec_text, sp), b.times(sp + list(sc.get("parts", [])), 1.2)[:len(sp)]))
        elif sc.get("intent") == "compare":
            its = sc.get("items", []); specs = [(f"{i.get('label', '')}: {i.get('value', '')}".strip(": "), t + .5) for i, t in zip(its, b.times(its, .6, 1.5))]
        elif sc.get("intent") == "stat":
            specs = [(f"{sc.get('label', '')}: {sc.get('value', '')} {sc.get('unit', '')}".strip(), b.when(sc.get("show"), t0 + .6) + 1.6)]
        meta.append(dict(t0=t0, t1=t1, title=title, specs=specs, box=box, n=k, layout=lay))
    return dict(items=items, marks=marks, camera=cams, overlays=overs, meta=meta, total=nn,
                world=dict(w=WW, h=WH_, grid=grid))
