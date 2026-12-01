"""Line-art icon library for aigeek-blueprint.

Every icon is drawn in a normalized box (0..1 x 0..1) scaled to (w, h); ASPECT gives the
natural width/height ratio. Lines use `ink`, secondary detail uses `dim`.
"""
import math

ASPECT = dict(
    # sea
    ship=3.2, carrier=4.4, destroyer=4.0, submarine=5.0, amphib=4.2, cargo=4.2, oilrig=0.9,
    # air / space
    jet=1.0, airliner=1.0, helicopter=1.9, drone=1.0, missile=6.0, rocket=0.32, satellite=2.2, tictac=2.6,
    # land
    tank=2.3, truck=2.6, car=2.4, train=3.4,
    # places / infrastructure
    building=0.8, factory=1.5, warehouse=1.9, house=1.05, bank=1.15, powerplant=1.5, windturbine=0.6,
    bridge=3.6, radar=0.8, dish=1.0, tower=0.45,
    # people / things / data
    person=0.45, people=1.7, chip=1.0, server=0.6, phone=0.5, globe=1.0, document=0.77, camera=1.5,
    coin=1.0, chart=1.3, container=2.3, pin=0.72, flag=1.0, point=1.0,
)

# icons that read as "the same picture" — lint warns when one storyboard uses one shape for different things
FAMILY = dict(ship="hull", carrier="hull", destroyer="hull", amphib="hull", cargo="hull")


def draw_icon(d, kind, ox, oy, w, h, ink, dim, sw, detail=1.0):
    P = lambda x, y: (ox + x * w, oy + y * h)
    thin = max(1, sw // 2)

    def pl(pts, close=False, c=ink, wd=sw):
        q = [P(*p) for p in pts]
        d.line(q + ([q[0]] if close else []), fill=c, width=wd, joint="curve")

    def mir(pts): return [(1 - x, y) for x, y in pts]

    def dash(a, b, c=dim, n=None):
        A, B = P(*a), P(*b); L = math.dist(A, B); n = n or max(2, int(L / (9 * sw)))
        for k in range(0, n, 2):
            u0, u1 = k / n, (k + 1) / n
            d.line([(A[0] + (B[0] - A[0]) * u0, A[1] + (B[1] - A[1]) * u0),
                    (A[0] + (B[0] - A[0]) * u1, A[1] + (B[1] - A[1]) * u1)], fill=c, width=thin)

    def rect(x0, y0, x1, y1, c=ink, wd=sw): d.rectangle([P(x0, y0), P(x1, y1)], outline=c, width=wd)

    def rrect(x0, y0, x1, y1, r, c=ink, wd=sw):
        A, B = P(x0, y0), P(x1, y1); d.rounded_rectangle([A, B], radius=max(1, r * min(B[0] - A[0], B[1] - A[1])), outline=c, width=wd)

    def circ(x, y, rpx, c=ink, wd=sw):
        cx, cy = P(x, y); d.ellipse([cx - rpx, cy - rpx, cx + rpx, cy + rpx], outline=c, width=wd)

    def ell(x0, y0, x1, y1, c=ink, wd=sw): d.ellipse([P(x0, y0), P(x1, y1)], outline=c, width=wd)

    def arc(x0, y0, x1, y1, a0, a1, c=ink, wd=sw): d.arc([P(x0, y0), P(x1, y1)], a0, a1, fill=c, width=wd)

    def curve(fn, n=40, c=ink, wd=sw): pl([fn(i / n) for i in range(n + 1)], c=c, wd=wd)

    def wheel(x, y, r):
        rp = r * h; circ(x, y, rp); circ(x, y, rp * .35, c=dim, wd=thin)

    def hull(top, bot, bow=.06, stern=.04, rake=.0):
        pl([(0, top), (1, top - rake), (1 - bow, bot), (stern, bot)], True)

    def waterline(y): dash((-.02, y), (1.02, y))

    def hatch(x0, y0, x1, y1, n):
        if detail < .8: return
        for k in range(1, n):
            x = x0 + (x1 - x0) * k / n; pl([(x, y0), (x, y1)], c=dim, wd=thin)

    if kind == "ship":
        pl([(.01, .56), (.99, .56), (.93, .84), (.09, .84)], True)
        dash((.04, .63), (.96, .63)); dash((-.02, .76), (1.02, .76))
        rect(.33, .30, .58, .56); rect(.60, .40, .74, .56); rect(.16, .48, .22, .56)
        pl([(.19, .50), (.07, .46)]); pl([(.46, .30), (.46, .04)]); pl([(.42, .12), (.50, .12)])
        pl([(.67, .40), (.67, .18)]); rect(.36, .34, .42, .46)
        for k in range(9): circ(.2 + k * .075, .70, sw * 1.6, c=dim, wd=thin)
    elif kind == "carrier":
        pl([(0, .46), (1, .46)]); pl([(0, .46), (.03, .52), (.97, .52), (1, .46)], c=ink)
        pl([(.03, .52), (.07, .82), (.93, .82), (.97, .52)])
        waterline(.72); hatch(.1, .56, .9, .66, 14)
        rect(.64, .2, .74, .46); rect(.66, .26, .7, .32, c=dim, wd=thin); pl([(.69, .2), (.69, .02)]); pl([(.65, .08), (.73, .08)])
        pl([(.71, .13), (.76, .1)], c=dim, wd=thin)
        for k in range(6):  # parked jets as chevrons on deck
            x = .1 + k * .085; pl([(x, .44), (x + .03, .38), (x + .06, .44)], c=dim, wd=thin)
        pl([(.06, .5), (.55, .47)], c=dim, wd=thin)  # angled deck line
    elif kind == "destroyer":
        pl([(0, .5), (.12, .56), (.9, .56), (1, .52), (.95, .78), (.1, .78)], True)
        waterline(.7)
        pl([(.16, .56), (.16, .5), (.2, .48), (.24, .5), (.24, .56)]); pl([(.2, .49), (.06, .45)])
        hatch(.27, .52, .36, .56, 4); rect(.27, .52, .36, .56, c=dim, wd=thin)
        pl([(.38, .56), (.38, .36), (.46, .32), (.6, .32), (.6, .56)])
        pl([(.47, .32), (.5, .06), (.53, .32)]); pl([(.46, .16), (.54, .16)], c=dim, wd=thin)
        rect(.41, .38, .45, .44, c=dim, wd=thin); rect(.62, .4, .69, .56); rect(.72, .44, .86, .56)
        pl([(.88, .5), (.88, .32)], c=dim, wd=thin)
    elif kind == "submarine":
        rrect(.02, .42, .98, .78, .5); waterline(.2)
        pl([(.3, .42), (.31, .14), (.42, .14), (.44, .42)]); pl([(.27, .26), (.47, .26)], c=dim, wd=thin)
        pl([(.36, .14), (.36, .02)], c=dim, wd=thin)
        pl([(.95, .45), (1.0, .3)]); pl([(.95, .75), (1.0, .9)])
        hatch(.5, .48, .86, .56, 7)
        for k in range(10): circ(.1 + k * .08, .66, sw * 1.2, c=dim, wd=thin)
    elif kind == "amphib":
        pl([(0, .42), (1, .42)]); pl([(0, .42), (.04, .5), (.96, .5), (1, .42)])
        pl([(.04, .5), (.08, .82), (.9, .82), (.96, .5)])
        rect(.84, .56, .94, .76, c=dim, wd=thin)  # stern gate
        waterline(.72); rect(.55, .18, .7, .42); pl([(.6, .18), (.6, .03)]); pl([(.65, .18), (.65, .08)])
        for k in range(4): circ(.12 + k * .1, .37, sw * 2.6, c=dim, wd=thin)  # helo spots
        hatch(.12, .56, .8, .66, 10)
    elif kind == "cargo":
        pl([(0, .5), (1, .5), (.95, .82), (.06, .82)], True); waterline(.74)
        for r_ in range(3):
            for c_ in range(8):
                x = .07 + c_ * .085; y = .5 - (r_ + 1) * .1; rect(x, y, x + .08, y + .1, c=ink if r_ == 0 else dim, wd=thin if r_ else sw)
        rect(.8, .14, .9, .5); rect(.82, .18, .88, .24, c=dim, wd=thin); rect(.92, .26, .95, .5)
    elif kind == "oilrig":
        rect(.08, .44, .92, .52); waterline(.82)
        for x in (.14, .38, .62, .86): pl([(x, .52), (x, 1)])
        pl([(.14, .7), (.38, .9)], c=dim, wd=thin); pl([(.38, .7), (.14, .9)], c=dim, wd=thin)
        pl([(.62, .7), (.86, .9)], c=dim, wd=thin); pl([(.86, .7), (.62, .9)], c=dim, wd=thin)
        pl([(.3, .44), (.4, .04), (.5, .44)]); [pl([(.3 + .02 * k, .44 - .08 * k), (.5 - .02 * k, .44 - .08 * k)], c=dim, wd=thin) for k in range(1, 5)]
        rect(.6, .3, .82, .44); pl([(.82, .38), (1, .16)]); circ(1.0, .12, sw * 2.5, c=dim, wd=thin)
    elif kind == "jet":
        pl([(.5, .02), (.545, .14), (.555, .86), (.53, .97), (.47, .97), (.445, .86), (.455, .14)], True)
        wing = [(.455, .40), (.08, .62), (.08, .68), (.452, .62)]; pl(wing); pl(mir(wing))
        tail = [(.452, .80), (.26, .93), (.26, .97), (.45, .92)]; pl(tail); pl(mir(tail))
        pl([(.47, .74), (.42, .86)]); pl([(.53, .74), (.58, .86)])
        rect(.415, .30, .452, .40); rect(.548, .30, .585, .40)
        cx, cy = P(.5, .2); d.ellipse([cx - .022 * w, cy - .05 * h, cx + .022 * w, cy + .05 * h], outline=ink, width=sw)
        dash((.5, -.02), (.5, 1.02))
    elif kind == "airliner":
        pl([(.5, .0), (.54, .06), (.54, .9), (.5, 1), (.46, .9), (.46, .06)], True)
        wing = [(.46, .36), (.02, .56), (.02, .6), (.46, .5)]; pl(wing); pl(mir(wing))
        tail = [(.46, .84), (.3, .94), (.3, .97), (.46, .93)]; pl(tail); pl(mir(tail))
        for x in (.24, .76): ell(x - .035, .44, x + .035, .56)
        for k in range(10): circ(.5, .12 + k * .065, sw * .9, c=dim, wd=thin)
    elif kind == "helicopter":
        pl([(.2, .45), (.55, .4), (.62, .5), (.58, .7), (.3, .72), (.18, .62)], True)
        ell(.2, .47, .32, .62, c=dim, wd=thin)
        pl([(.6, .5), (.95, .48)]); pl([(.6, .58), (.95, .5)]); circ(.95, .45, h * .09)
        pl([(.42, .4), (.42, .3)]); pl([(.0, .29), (.84, .29)])
        pl([(.25, .72), (.24, .84)]); pl([(.52, .7), (.53, .84)]); pl([(.12, .86), (.62, .86)])
    elif kind == "drone":
        for a, b in (((.18, .18), (.82, .82)), ((.82, .18), (.18, .82))): pl([a, b])
        for x, y in ((.18, .18), (.82, .18), (.18, .82), (.82, .82)):
            circ(x, y, w * .15); circ(x, y, w * .03, c=dim, wd=thin)
        rrect(.38, .38, .62, .62, .3); circ(.5, .5, w * .05, c=dim, wd=thin)
    elif kind == "missile":
        pl([(.0, .5), (.08, .4), (.86, .4), (.86, .6), (.08, .6)], True)
        pl([(.86, .4), (1, .1), (1, .4)]); pl([(.86, .6), (1, .9), (1, .6)])
        pl([(.5, .4), (.58, .25), (.62, .4)]); pl([(.5, .6), (.58, .75), (.62, .6)])
        pl([(.2, .4), (.2, .6)], c=dim, wd=thin); pl([(.7, .4), (.7, .6)], c=dim, wd=thin)
        dash((1.02, .5), (1.2, .5), c=dim)
    elif kind == "rocket":
        pl([(.5, 0), (.75, .14), (.75, .82), (.25, .82), (.25, .14)], True)
        pl([(.25, .66), (0, .9), (.25, .82)]); pl([(.75, .66), (1, .9), (.75, .82)])
        pl([(.32, .82), (.26, .96), (.74, .96), (.68, .82)])
        for y in (.3, .5): pl([(.25, y), (.75, y)], c=dim, wd=thin)
        circ(.5, .22, w * .1, c=dim, wd=thin)
    elif kind == "satellite":
        rect(.4, .25, .6, .75); rect(.02, .35, .36, .65); rect(.64, .35, .98, .65)
        for k in range(1, 4):
            pl([(.02 + k * .085, .35), (.02 + k * .085, .65)], c=dim); pl([(.64 + k * .085, .35), (.64 + k * .085, .65)], c=dim)
        pl([(.36, .5), (.4, .5)]); pl([(.6, .5), (.64, .5)]); pl([(.5, .25), (.5, .1)])
        cx, cy = P(.5, .08); d.ellipse([cx - .04 * w, cy - .05 * h, cx + .04 * w, cy + .05 * h], outline=ink, width=sw)
    elif kind == "tictac":
        x0, y0 = P(0, 0); x1, y1 = P(1, 1); r = (y1 - y0) / 2
        d.rounded_rectangle([x0 + sw, y0 + sw, x1 - sw, y1 - sw], radius=r - sw, outline=ink, width=sw)
        i = .14 * (y1 - y0)
        d.rounded_rectangle([x0 + i, y0 + i, x1 - i, y1 - i], radius=r - i, outline=dim, width=thin)
        dash((-.03, .5), (1.03, .5))
        for k in range(5): pl([(.62 + k * .05, .22), (.58 + k * .05, .78)], c=dim, wd=thin)
    elif kind == "tank":
        rrect(.04, .6, .96, .92, .5)
        for k in range(6): wheel(.14 + k * .144, .76, .1)
        pl([(.08, .6), (.14, .44), (.86, .44), (.94, .6)])
        pl([(.3, .44), (.34, .26), (.64, .26), (.7, .44)]); pl([(.64, .33), (1.0, .3)]); pl([(.64, .37), (1.0, .34)])
        rect(.4, .18, .5, .26, c=dim, wd=thin)
    elif kind == "truck":
        rect(.0, .2, .66, .76); hatch(.0, .26, .66, .7, 8)
        pl([(.68, .76), (.68, .36), (.86, .36), (.98, .54), (.98, .76), (.68, .76)])
        pl([(.72, .4), (.84, .4), (.93, .54), (.72, .54)], True, c=dim, wd=thin)
        for x in (.12, .26, .54, .84): wheel(x, .82, .12)
    elif kind == "car":
        pl([(.02, .7), (.04, .52), (.24, .46), (.36, .26), (.68, .26), (.8, .46), (.97, .52), (.98, .7)], True)
        pl([(.38, .3), (.5, .3), (.5, .46), (.3, .46)], True, c=dim, wd=thin); pl([(.54, .3), (.66, .3), (.76, .46), (.54, .46)], True, c=dim, wd=thin)
        wheel(.22, .72, .16); wheel(.78, .72, .16)
    elif kind == "train":
        pl([(.0, .2), (.9, .2), (1, .45), (1, .8), (.0, .8)], True)
        for k in range(6): rect(.05 + k * .13, .3, .14 + k * .13, .48, c=dim, wd=thin)
        pl([(0, .58), (1, .58)], c=dim, wd=thin)
        for x in (.1, .2, .7, .8): wheel(x, .86, .08)
        pl([(-.02, .96), (1.02, .96)])
    elif kind == "radar":
        pl([(.25, 1), (.75, 1), (.6, .55), (.4, .55)], True); pl([(.29, .92), (.6, .58)], c=dim); pl([(.71, .92), (.4, .58)], c=dim)
        rect(.46, .3, .54, .55)
        d.arc([P(.12, -.04), P(.88, .4)], 0, 180, fill=ink, width=sw); pl([(.12, .18), (.88, .18)])
        pl([(.5, .18), (.5, .02)])
        for k, rr in enumerate((.12, .2, .28)):
            d.arc([P(.5 - rr, -rr * .8), P(.5 + rr, rr * .8)], 300, 350, fill=dim, width=thin)
    elif kind == "dish":
        arc(.05, -.1, .85, .7, 20, 200); pl([(.12, .5), (.8, .05)])
        pl([(.45, .3), (.62, .16)], c=dim, wd=thin); circ(.64, .14, w * .03)
        pl([(.45, .34), (.5, .7)]); pl([(.3, 1), (.5, .7), (.7, 1)]); pl([(.22, 1), (.78, 1)])
    elif kind == "tower":
        pl([(.1, 1), (.42, .1), (.58, .1), (.9, 1)])
        for k in range(1, 6):
            y = .1 + k * .15; xl = .42 - (.32 * (y - .1) / .9); pl([(xl, y), (1 - xl, y)], c=dim, wd=thin)
        pl([(.5, .1), (.5, 0)]); circ(.5, 0, w * .04)
        for rr in (.15, .25): arc(.5 - rr, -rr, .5 + rr, rr, 200, 340, c=dim, wd=thin)
    elif kind == "building":
        rect(.1, .12, .9, 1); pl([(.04, .12), (.96, .12)])
        for r_ in range(6):
            for c_ in range(4):
                x = .18 + c_ * .17; y = .2 + r_ * .11; rect(x, y, x + .1, y + .06, c=dim, wd=thin)
        rect(.42, .88, .58, 1)
    elif kind == "factory":
        pl([(0, 1), (0, .5), (.2, .3), (.2, .5), (.4, .3), (.4, .5), (.6, .3), (.6, .5), (1, .5), (1, 1)], True)
        rect(.72, .05, .8, .5); rect(.86, .15, .93, .5)
        for k in range(3): circ(.76 + k * .03, -.04 - k * .07, w * (.025 + k * .012), c=dim, wd=thin)
        for k in range(4): rect(.08 + k * .22, .66, .2 + k * .22, .8, c=dim, wd=thin)
    elif kind == "warehouse":
        pl([(0, 1), (0, .38), (.5, .08), (1, .38), (1, 1)], True)
        for k in range(3): rect(.1 + k * .3, .55, .3 + k * .3, 1); hatch(.1 + k * .3, .58, .3 + k * .3, .98, 1)
        for k in range(3):
            y = .62 + k * .1
            for j in range(3): pl([(.1 + j * .3, y), (.3 + j * .3, y)], c=dim, wd=thin)
    elif kind == "house":
        pl([(.08, .45), (.5, .05), (.92, .45)]); rect(.16, .42, .84, 1)
        rect(.42, .66, .58, 1); rect(.22, .54, .36, .68, c=dim, wd=thin); rect(.64, .54, .78, .68, c=dim, wd=thin)
        rect(.68, .12, .76, .3)
    elif kind == "bank":
        pl([(.02, .3), (.5, .02), (.98, .3)], True); pl([(.04, .34), (.96, .34)])
        for k in range(5): rect(.12 + k * .17, .38, .2 + k * .17, .84)
        pl([(.04, .88), (.96, .88)]); pl([(0, .96), (1, .96)])
        circ(.5, .2, w * .04, c=dim, wd=thin)
    elif kind == "powerplant":
        for x0 in (.0, .36):
            pl([(x0, 1), (x0 + .06, .55), (x0 + .03, .15)]); pl([(x0 + .3, 1), (x0 + .24, .55), (x0 + .27, .15)])
            pl([(x0 + .03, .15), (x0 + .27, .15)])
            for k in range(3): circ(x0 + .15 + k * .03, .06 - k * .07, w * (.03 + k * .015), c=dim, wd=thin)
        rect(.72, .55, 1, 1); rect(.8, .3, .86, .55); hatch(.72, .6, 1, .95, 4)
    elif kind == "windturbine":
        pl([(.46, 1), (.49, .3)]); pl([(.54, 1), (.51, .3)]); rect(.44, .24, .62, .32)
        cx, cy = .5, .28
        for a in (90, 210, 330):
            r_ = math.radians(a); ex = cx + math.cos(r_) * .48 / (w / h if w else 1) * (h / w) * (w / h)
            pl([(cx, cy), (cx + math.cos(r_) * .9, cy - math.sin(r_) * .27 * 1)])
        circ(cx, cy, w * .05)
    elif kind == "bridge":
        pl([(0, .7), (1, .7)]); pl([(0, .78), (1, .78)], c=dim, wd=thin)
        for x in (.28, .72): rect(x - .02, .05, x + .02, 1)
        curve(lambda u: (u * .28, .7 - .62 * (1 - (1 - u) ** 2) + .0)); curve(lambda u: (.28 + u * .44, .07 + .55 * (1 - (2 * u - 1) ** 2)))
        curve(lambda u: (.72 + u * .28, .07 + .63 * u ** 2))
        for k in range(1, 12):
            x = .28 + .44 * k / 12; y = .07 + .55 * (1 - (2 * (k / 12) - 1) ** 2); pl([(x, y), (x, .7)], c=dim, wd=thin)
        waterline(.92)
    elif kind == "person":
        cx, cy = P(.5, .14); rr = .3 * w; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=sw)
        pl([(.06, 1), (.1, .5), (.3, .33), (.7, .33), (.9, .5), (.94, 1)])
    elif kind == "people":
        for x, s, c in ((.3, .8, dim), (.7, .8, dim), (.5, 1.0, ink)):
            cx, cy = P(x, .3 + (1 - s) * .2); rr = .12 * w * s
            d.ellipse([cx - rr, cy - rr * 1.0, cx + rr, cy + rr], outline=c, width=sw)
            pl([(x - .2 * s, 1), (x - .17 * s, .7), (x - .07 * s, .56 + (1 - s) * .2), (x + .07 * s, .56 + (1 - s) * .2), (x + .17 * s, .7), (x + .2 * s, 1)], c=c)
    elif kind == "chip":
        rect(.15, .15, .85, .85); rect(.32, .32, .68, .68, c=dim)
        for k in range(6):
            u = .22 + k * .112
            pl([(u, .03), (u, .15)]); pl([(u, .85), (u, .97)]); pl([(.03, u), (.15, u)]); pl([(.85, u), (.97, u)])
    elif kind == "server":
        rect(.05, 0, .95, 1)
        for k in range(6):
            y = .06 + k * .155; rect(.12, y, .88, y + .12, c=dim, wd=thin); circ(.78, y + .06, w * .03); pl([(.18, y + .06), (.5, y + .06)], c=dim, wd=thin)
    elif kind == "phone":
        rrect(.05, 0, .95, 1, .18); rect(.14, .1, .86, .84, c=dim, wd=thin); pl([(.4, .05), (.6, .05)]); circ(.5, .92, w * .05)
    elif kind == "globe":
        cx, cy = P(.5, .5); rr = .47 * w
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=sw)
        for f in (.33, .66): d.ellipse([cx - rr * f, cy - rr, cx + rr * f, cy + rr], outline=dim, width=thin)
        for y in (.28, .5, .72):
            dx = .47 * math.sqrt(max(0, 1 - ((y - .5) / .47) ** 2)); pl([(.5 - dx, y), (.5 + dx, y)], c=dim, wd=thin)
    elif kind == "document":
        pl([(.05, .02), (.72, .02), (.95, .22), (.95, .98), (.05, .98)], True); pl([(.72, .02), (.72, .22), (.95, .22)])
        for k in range(8): pl([(.15, .32 + k * .08), (.85 - (k % 3) * .12, .32 + k * .08)], c=dim, wd=thin)
    elif kind == "camera":
        rect(.05, .25, .75, .9); rect(.75, .4, .95, .75); rect(.25, .1, .55, .25)
        cx, cy = P(.4, .575)
        for f in (.28, .19, .1): rr = f * h; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink if f > .2 else dim, width=sw)
    elif kind == "coin":
        for k in range(4):
            y = .62 - k * .14; ell(.1, y, .9, y + .3, c=ink if k == 3 else dim, wd=sw if k == 3 else thin)
            if k < 3: pl([(.1, y + .15), (.1, y + .29)], c=dim, wd=thin); pl([(.9, y + .15), (.9, y + .29)], c=dim, wd=thin)
        ell(.3, .25, .7, .35, c=dim, wd=thin)
    elif kind == "chart":
        pl([(.06, 0), (.06, .94), (1, .94)])
        for k, v in enumerate((.35, .5, .42, .68, .82)):
            x = .16 + k * .17; rect(x, .94 - v, x + .1, .94, c=dim, wd=thin)
        pl([(.21, .5), (.38, .38), (.55, .44), (.72, .2), (.89, .08)])
        for k in range(1, 4): pl([(.06, .94 - k * .22), (.1, .94 - k * .22)])
    elif kind == "container":
        rect(0, 0, 1, 1); hatch(0, .08, 1, .92, 14); rect(.03, .06, .97, .94, c=dim, wd=thin)
    elif kind == "pin":
        curve(lambda u: (.5 + .45 * math.cos(math.pi * (1 + 2 * u) * .5 + math.pi * .0) * 1, .35 - .32 * math.sin(math.pi * (1 + 2 * u) * .5)), n=6, c=dim, wd=0)
        A = [(.5 + .46 * math.cos(math.radians(a)), .36 - .33 * math.sin(math.radians(a))) for a in range(-30, 211, 10)]
        pl(A + [(.5, 1.0), A[0]]); circ(.5, .36, w * .16)
    elif kind == "flag":
        pl([(.08, 1), (.08, 0)]); pl([(.04, 1), (.2, 1)])
        curve(lambda u: (.08 + u * .9, .05 + .06 * math.sin(u * math.pi * 2)))
        curve(lambda u: (.08 + u * .9, .55 + .06 * math.sin(u * math.pi * 2)))
        pl([(.98, .05), (.98, .55)])
    elif kind == "point":
        cx, cy = P(.5, .5); rr = .3 * w
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=sw)
        pl([(.5, 0), (.5, .38)]); pl([(.5, .62), (.5, 1)]); pl([(0, .5), (.38, .5)]); pl([(.62, .5), (1, .5)])
        d.ellipse([cx - sw * 1.5, cy - sw * 1.5, cx + sw * 1.5, cy + sw * 1.5], fill=ink)
    else:
        raise KeyError(kind)
