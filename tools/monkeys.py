"""원숭이 좀비 세 종(일본원숭이, 개코원숭이, 침팬지). 고릴라처럼 평평한 색면으로만 그린다. apes.py 가 부른다.
몸집이 작아 도트가 모자라므로 머리는 점 하나하나 찍은 그림을 돌려 쓴다. 작은 짐승용 붓 Small은 friends.py 도 쓴다."""
import math

import numpy as np
from PIL import Image

from apes import joint, lerp
from flat import Ink, Sheet, curve, reach, ring, tube
from pixel import rgb


class Small(Sheet):
    """작은 짐승용 붓: 선은 부위가 겹치는 곳에만 긋고, 그림자는 한 도트부터 들어간다"""

    def __init__(self, w, h, ox, oy):
        super().__init__(w, h, ox, oy)
        self.turned = None

    def turn(self, a, dx=0.0, dy=0.0, about=(0.0, 0.0)):
        """about을 중심으로 시계 방향으로 a만큼 돌린 뒤 (dx, dy)만큼 옮겨 그린다"""
        self.turned = (math.cos(a), math.sin(a), dx, dy, *about)

    def at(self, q):
        if self.turned is None:
            return q
        c, s, dx, dy, ax, ay = self.turned
        x, y = q[0] - ax, q[1] - ay
        return (x * c - y * s + ax + dx, x * s + y * c + ay + dy)

    def p(self, q):
        return super().p(self.at(q))

    def part(self, polys, ink, shade=0.34, light=1, line=True, fuzz=False, on=None, lit=(-0.5, -0.87)):
        """fuzz: 그림자 경계를 털처럼 두 도트씩 들쭉날쭉하게. on: 그 덩어리 안에만"""
        if isinstance(polys[0][0], (int, float)):
            polys = [polys]
        m = self.mask(*polys)
        if on is not None:
            m &= on
        if not m.any():
            return m
        ys, xs = np.nonzero(m)
        box = (slice(max(0, ys.min() - 1), ys.max() + 2), slice(max(0, xs.min() - 1), xs.max() + 2))
        s = m[box]
        up, down = reach(s, lit), reach(s, (-lit[0], -lit[1]))
        thick = up + down
        edge = shade * thick
        if fuzz:
            edge = edge + np.array([0, 1, 2, 1])[(np.arange(box[1].start, box[1].start + s.shape[1]) % 4)][None, :] - 0.6
        dark = (down <= np.maximum(1, edge)) & (thick > 3) if shade else np.zeros_like(s)
        bright = (up <= light) & (thick > 5) & ~dark if light else np.zeros_like(s)
        view, a = self.px[box], self.a[box]
        before = a & ~s
        view[s] = ink.base
        view[dark & s] = ink.shade
        view[bright & s] = ink.light
        if line:
            q = np.pad(before, 1)
            view[s & (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])] = ink.line
        a |= s
        return m

    def stamp(self, art, pal, at, pivot, tilt=0.0, k=1.0):
        """글자로 찍은 그림을 at에 놓는다. pivot: 그림 안에서 at에 오는 칸 (열, 줄). 돌릴 때는 도트마다 가장 가까운 칸을 고른다"""
        h, w = len(art), max(len(r) for r in art)
        cx, cy = self.p(at)
        cx, cy = math.floor(cx) + 0.5, math.floor(cy) + 0.5
        c, s = (self.turned[0], self.turned[1]) if self.turned else (1.0, 0.0)
        a = math.atan2(s, c) + tilt
        a = round(a / 0.2) * 0.2  # 잘게 떨리지 않게 한 도트가 넘어가는 만큼씩만 돌린다
        c, s = math.cos(a), math.sin(a)
        r = int(math.hypot(w, h) * k) + 2
        for y in range(max(0, int(cy) - r), min(self.h, int(cy) + r)):
            for x in range(max(0, int(cx) - r), min(self.w, int(cx) + r)):
                dx, dy = (x + 0.5 - cx) / k, (y + 0.5 - cy) / k
                u, v = math.floor(dx * c + dy * s + pivot[0] + 0.5), math.floor(-dx * s + dy * c + pivot[1] + 0.5)
                if 0 <= v < h and 0 <= u < len(art[v]) and art[v][u] in pal:
                    self.px[y, x] = rgb(pal[art[v][u]])
                    self.a[y, x] = True


GORE = {"r": "#a82a2c", "b": "#641219", "m": "#2a0a10", "t": "#ece2c0", "T": "#a89876", "k": "#0e0b12", "e": "#ffb428", "y": "#fff2b0", "o": "#cfc3a2", "p": "#d0584e"}
MEAT = Ink("#2c0a10", "#641219", "#a02a2c", "#d0584e")
RIB = "#d8ccaa"


def inks(line, shade, base, light):
    return Ink(line, shade, base, light), dict(d=shade, f=base, l=light, x=line)


def dim(cols, k=0.62):
    """먼 쪽 팔다리: 같은 색을 어둡게"""
    return Ink(*["#%02x%02x%02x" % tuple(int(v * k + 6) for v in rgb(c)) for c in cols])


COATS = {
    "macaque": ("#3a2f2a", "#75685a", "#a99b84", "#d2c6aa"),
    "baboon": ("#231d15", "#574a34", "#85754f", "#b3a072"),
    "chimp": ("#08080d", "#1d1c26", "#35333f", "#5a5766"),
}
SKINS = {
    "macaque": ("#4a141a", "#8c3234", "#c4514a", "#e58070"),
    "baboon": ("#17131b", "#2f2933", "#4c4450", "#6f6573"),
    "chimp": ("#33211e", "#77594c", "#ab8a74", "#cfb196"),
}
HAND = {
    "macaque": ("#33231f", "#6a4a42", "#96705f", "#b98f7a"),
    "baboon": SKINS["baboon"],
    "chimp": ("#241a1a", "#594640", "#85695c", "#a88a78"),
}

# 머리 그림: 오른쪽을 본다. d f l 털, D F L 얼굴 가죽, 나머지는 GORE
HEADS = {
    "macaque": dict(pivot=(7, 7), hinge=(8, 10), art=[
        ".....llllll.....",
        "...lllfffffl....",
        "..lfffrrbffff...",
        ".lffffbrrbfffx..",
        ".dffffffbffxFFL.",
        "ldFFdffffxFkkkF.",
        "dfFDxfffxFkeeykF",
        "dfxxffffxFFkkkFF",
        "lffffffldFDFFDFFF",
        ".dffffldxDFFFLkkF",
        "ldffffdlxDFDFFFFL",
        ".ddffdldxbDFFFFF.",
        "..dxddxd.btmtmtt.",
        "....d.d...tm...t.",
    ], jaw=[
        ".b..t.t.t",
        "DDbbrbrbt",
        ".DFFFFFF.",
        "..DDDDD..",
    ]),
    "baboon": dict(pivot=(7, 6), hinge=(9, 9), art=[
        "....lllll...........",
        "..lllfffflx.........",
        ".lffrbffffDDD.......",
        "lfffbrrffDFFFD......",
        "dffffbffxkkkkFD.....",
        "dFFffffxDkeeykpp....",
        "dFDxfffxDDkkkDrppp..",
        "dfxffffxDFDDDDDrrpLL",
        "ldffffdxFFLDDFDDDFFkk",
        ".dfffflxbFFFFFLFFFFkF",
        "lddffddxbDbFFFFFFFFFF",
        ".ddxfddx.btmtmtmtmttD",
        "..d.dx.d..t.......tt.",
        "...................t.",
    ], jaw=[
        ".b..t.t.t.t.t",
        "DDbbrbbrbrbbt",
        ".DFFFFFFFFFF.",
        "..DDDDDDDDD..",
    ]),
    "chimp": dict(pivot=(7, 7), hinge=(8, 10), art=[
        ".....lllll......",
        "...llffffffx....",
        "..lffffffrrbf...",
        ".lffffffbrrrDD..",
        ".DFFffffxbDFFFL.",
        "DFFFFfffxxDDDDDx",
        "FFDDFLffxFkkkkF.",
        "FFDbDFffDFkeeyF..",
        "DFFDFFffDFFkkkFx.",
        ".DFFFfffDFFFFDkkF.",
        ".dDDffffxDFFFFFFFL",
        "..dffffdxbDFFDFFFFL",
        "...dfffdxbtmtmtmtF.",
        "....dddx..tm....t..",
    ], jaw=[
        ".b..t.t.t.",
        "DDbbrbrbrt",
        ".DFFFFFFFF",
        "..DDFFFFD.",
        "....DDD...",
    ]),
}


def cell(b, pose):
    c = Small(88, 96, 44, 72)
    s, f, kind = b["s"], b["fat"] * b["s"], b["kind"]
    hang, turn = pose.get("hang"), "turn" in pose
    coat, fp = inks(*COATS[kind])
    skin, sp = inks(*SKINS[kind])
    hand, far, far_hand = Ink(*HAND[kind]), dim(COATS[kind]), dim(HAND[kind])
    pal = {**GORE, **fp, "D": sp["d"], "F": sp["f"], "L": sp["l"]}
    if turn:
        c.turn(pose["turn"], 0.0, -18 * s)
    elif hang:  # 매달린 손이 그림의 기준점보다 위에 온다
        c.turn(0.0, 0.0, -60.0)
    hip, sh = pose["hip"], pose["sh"]
    long = max(1.0, math.hypot(sh[0] - hip[0], sh[1] - hip[1]))
    ax, ay = (sh[0] - hip[0]) / long, (sh[1] - hip[1]) / long
    nx, ny = ay, -ax  # 등 쪽

    def on(k, off):
        return (hip[0] + ax * long * k + nx * off * f, hip[1] + ay * long * k + ny * off * f)

    def paw(mid, end, ink, foot):
        """손과 발. 땅을 짚으면 납작하게, 아니면 손가락 셋이 갈라진다"""
        x, y = end
        if end[1] > -3 and not turn and not hang:
            n = 7 if foot else 6
            m = c.part([(x - 2.4, y - 1.6), (x + 1.6, y - 2.0), (x + n - 1.2, y - 0.6), (x + n - 0.6, 0.6), (x - 2.4, 0.6)], ink, 0.3, 1)
            for k in (n - 3.2, n - 5.2):  # 갈라진 손가락
                c.dots([(x + k, y + 0.4), (x + k, y + 1.4)], ink.line, 1, m)
            return
        a = math.atan2(end[1] - mid[1], end[0] - mid[0])
        ux, uy = math.cos(a), math.sin(a)
        c.part([(x - ux * 1.4 + uy * 1.6, y - uy * 1.4 - ux * 1.6), (x + ux * 2 + uy * 2, y + uy * 2 - ux * 2), (x + ux * 2 - uy * 2, y + uy * 2 + ux * 2), (x - ux * 1.4 - uy * 1.6, y - uy * 1.4 + ux * 1.6)], ink, 0.3, 0)
        for k in (-1, 0, 1):
            r = 1.0 if hang and mid[1] > end[1] else 1.7  # 쥔 손은 손가락을 모은다
            p, q = (x + ux * 2 - uy * k * 1.9, y + uy * 2 + ux * k * 1.9), (x + ux * 5.0 - uy * k * 1.9 * r * 0.8, y + uy * 5.0 + ux * k * 1.9 * r * 0.8)
            c.line([p, q, (q[0] - uy * 0.9 + ux * 0.6, q[1] + ux * 0.9 + uy * 0.6)], ink.light if k == -1 else ink.base)

    def limb(root, end, l, side, ink, skin_, w, foot):
        mid, end = joint(root, end, l[0], l[1], side)
        pts = [lerp(root, mid, -0.12), lerp(root, mid, 0.3), mid, lerp(mid, end, 0.45), end]
        paw(mid, end, skin_, foot)
        m = c.part(tube(pts, [v * f for v in w], 6, True), ink, 0.36, 1, fuzz=ink is coat)
        return mid, end, m

    arm = (2.2, 3.0, 2.2, 2.0, 1.4) if kind != "chimp" else (2.6, 3.4, 2.5, 2.5, 1.6)
    leg = (3.0, 4.0, 2.4, 1.8, 1.3)
    limb((sh[0] + 1, sh[1] + 1), pose["hf"], b["arm"], 1, far, far_hand, arm, False)
    limb((hip[0] + 1, hip[1]), pose["ff"], b["leg"], -1, far, far_hand, leg, True)
    if b["tail"]:
        p, a = (hip[0] - 3 * s, hip[1] - 2 * s), -2.2 + pose["tail"] * 0.5
        pts = [p]
        for k in range(6):
            p = (p[0] + math.sin(a) * b["tail"] * s / 6, p[1] + math.cos(a) * b["tail"] * s / 6)
            pts.append(p)
            a += (0.34 if kind == "baboon" else 0.1) + pose["tail"] * 0.12
        c.part(tube(pts, [1.3, 1.2, 1.1, 1.0, 1.0, 1.4, 1.2] if kind == "baboon" else [1.8] * 7, 4), coat, 0.3, 0)
    # 몸통은 한 덩어리: 굽은 등, 홀쭉하게 말라붙은 배
    if kind == "macaque":
        back, belly = [(-0.32, 2.5), (-0.1, 5.4), (0.3, 6.2), (0.7, 6.2), (1.05, 5.6)], [(1.32, 1), (1.1, -5), (0.62, -5), (0.3, -2.8), (0, -4.4), (-0.28, -2.8)]
    elif kind == "baboon":
        back, belly = [(-0.3, 1.6), (-0.12, 4.2), (0.3, 5.0), (0.7, 6.6), (1.05, 6.6)], [(1.34, 1), (1.1, -6), (0.66, -5.6), (0.32, -2.2), (0, -3.6), (-0.26, -2.4)]
    else:
        back, belly = [(-0.3, 2.0), (-0.12, 4.8), (0.3, 6.0), (0.7, 7.0), (1.08, 6.2)], [(1.36, 1), (1.14, -5.6), (0.66, -5.8), (0.3, -3.8), (0, -4.6), (-0.28, -2.6)]
    m = c.part(ring([on(*q) for q in back + belly], 5), coat, 0.34, 1, fuzz=True)
    c.tufts(curve([on(*q) for q in back], 5), coat, 2.2 * s, 3.0, -1.4, b["seed"])
    if kind != "chimp":  # 붉은 엉덩이
        c.part(ring([on(-0.36, 2.6), on(-0.14, 2.6), on(-0.1, -1.0), on(-0.3, -2.2), on(-0.44, 0)], 3), Ink("#5c1a20", "#8e2c30", "#c84c48", "#ec8070"), 0.35, 1, line=False)
    # 옆구리가 뜯겨 드러난 갈비뼈
    hole = c.part([on(0.2, -0.5), on(0.28, 2.6), on(0.5, 3.4), on(0.78, 2.4), on(0.84, -1.2), on(0.7, -3.6), on(0.4, -2.8), on(0.24, -2.4)], Ink("#641219", "#2a0a10", "#641219", "#a02a2c"), 0.5, 1, line=False)
    for k in range(3):
        t = 0.33 + k * 0.17
        c.line([on(t, 2.6), on(t + 0.03, 0), on(t - 0.02, -2.8)], RIB, 1, hole)
    for k, o in ((0.05, 3.4), (0.1, 2.0), (0.98, 4.6), (-0.1, -1.6)):  # 튄 피
        c.dots([on(k, o)], "#a02a2c", 2, m)
    limb((hip[0] - 0.6, hip[1] + 0.6), pose["fn"], b["leg"], -1, coat, hand, leg, True)
    # 허벅지의 물린 자국: 뜯겨 나간 생살과 흘러내린 피
    knee, _ = joint((hip[0] - 0.6, hip[1] + 0.6), pose["fn"], *b["leg"], -1)
    x, y = [math.floor(v) + 0.5 for v in lerp(hip, knee, 0.4)]
    c.fill([(x - 2, y - 2), (x + 1, y - 2), (x + 2, y - 1), (x + 2, y + 1), (x + 1, y + 2), (x - 1, y + 2), (x - 2, y + 1)], "#641219")
    c.fill([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1), (x - 1, y + 1)], "#a02a2c")
    c.dots([(x, y - 1), (x + 1, y)], "#d0584e")
    c.dots([(x - 1, y + 3), (x - 1, y + 4), (x + 1, y + 3)], "#8c1a20")

    # 머리
    hx, hy = sh[0] + pose["head"][0], sh[1] + pose["head"][1]
    tilt, jaw = pose["tilt"], pose["jaw"]
    ct, st = math.cos(tilt), math.sin(tilt)

    def h(x, y):
        return (hx + x * ct - y * st, hy + x * st + y * ct)
    if kind == "baboon":  # 어깨까지 덮는 갈기
        mane = [h(-1, -6), h(-6, -7), on(0.62, 8.2), on(0.5, 4.4), on(0.66, 3.4), on(0.6, 0.4), on(0.8, -0.4), on(0.8, -4), on(1.02, -4.6), on(1.1, -8), h(-1, 9), h(1, 4)]
        c.part(mane, Ink("#30281b", "#75664a", "#ab9a70", "#d6c698"), 0.3, 2, fuzz=True)
        for q, r in ((on(0.86, 6), on(0.68, 5)), (on(0.94, 2.4), on(0.76, 1)), (on(1.02, -1.4), on(0.9, -3.4)), (on(1.1, 4), on(0.98, 2.8))):
            c.line([q, r], "#75664a")
    else:
        c.part(tube([on(0.86, 1), on(1.12, 1), h(-1, 1)], [(5.0 * f, 5.0 * f), (4.6 * f, 4.6 * f), (4.0 * s, 4.0 * s)], 5), coat, 0.3, 1, line=False, fuzz=True)
    d = HEADS[kind]
    px, py = d["hinge"][0] - d["pivot"][0], d["hinge"][1] - d["pivot"][1]
    wide = max(len(r) for r in d["jaw"])
    swing = 0.12 + 0.42 * max(0.0, jaw)
    if jaw > 0.25:  # 벌어진 입안
        c.fill([h(px, py - 1), h(px + wide - 1, py + 1), h(px + (wide - 1) * math.cos(swing), py + 2 + (wide - 1) * math.sin(swing)), h(px, py + 2.6)], GORE["b"])
        c.fill([h(px, py), h(px + 3.4, py + 1), h(px + 3, py + 2.6), h(px, py + 2)], GORE["m"])
    c.stamp(d["jaw"], pal, h(px, py + 1.6), (0, 1), tilt + swing)
    c.stamp(d["art"], pal, (hx, hy), d["pivot"], tilt)
    _, wrist, m = limb((sh[0] - 1, sh[1] + 0.6), pose["hn"], b["arm"], -1 if hang else 1, coat, hand, arm, False)
    c.dots([lerp(sh, wrist, 0.18)], "#a02a2c", 2, m)

    im = c.image()
    if turn:
        low = Image.new("RGBA", im.size)
        low.paste(im, (0, 73 - im.getbbox()[3]))
        im = low
    off = c.at((0, 0)) if c.turned else (0, 0)
    hx, hy = hx + off[0], hy + off[1]
    x0, x1 = min(hip[0], sh[0]) - 5 * f + off[0], max(hip[0], sh[0]) + 5 * f + off[0]
    y0, y1 = min(hip[1], sh[1]) - 5.5 * f + off[1], max(hip[1], sh[1]) + 5 * f + off[1]
    far_ = 10.5 if kind == "baboon" else 7.5
    boxes = [(hx - 5.5 * s, hy - 7 * s, hx + far_ * s, hy + 5 * s), (x0, y0, x1, y1), (x0, y1, x1, max(y1 + 3, 0.0 if not hang else y1 + 12))]
    return im, boxes, (wrist[0] + off[0], wrist[1] + off[1])
