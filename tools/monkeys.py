"""원숭이 좀비 세 종(일본원숭이, 거미원숭이, 침팬지). 고릴라처럼 평평한 색면으로만 그린다. apes.py 가 부른다.
몸집이 작아 도트가 모자라므로 머리는 점 하나하나 찍은 그림을 돌려 쓴다. 작은 짐승용 붓 Small은 friends.py 도 쓴다."""
import math

import numpy as np
from PIL import Image

from apes import joint, lerp
from flat import Ink, Sheet, curve, reach, ring, tube
from sculpt import CAVE, OFFAL, RAW, Beast, hide, pelt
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


class Small2(Beast):
    stamp = Small.stamp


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
    "spider": ("#1c0e0a", "#4c2618", "#84452a", "#b9713f"),
    "chimp": ("#08080d", "#1d1c26", "#35333f", "#5a5766"),
}
SKINS = {
    "macaque": ("#4a141a", "#8c3234", "#c4514a", "#e58070"),
    "spider": ("#2a1c1a", "#6b4c44", "#a57f6e", "#d0ab94"),
    "chimp": ("#33211e", "#77594c", "#ab8a74", "#cfb196"),
}
HAND = {
    "macaque": ("#33231f", "#6a4a42", "#96705f", "#b98f7a"),
    "spider": ("#120c0c", "#2a1e1d", "#46332f", "#6b524a"),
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
    "spider": dict(pivot=(7, 7), hinge=(8, 9), art=[
        "....llll.......",
        "..llfflfll.....",
        ".lffffffrrl....",
        ".lfffffxbrrx...",
        "lfffffxDDFFFx..",
        "dfffFDxFkkkFk..",
        "dffFDFxFkeekyF.",
        "dfffDDxFFkkkFF.",
        ".dfffffxDFFFkLF",
        ".ddfffdxDDFFFFF",
        "..dffddxbtmtmt.",
        "...ddxdx.t..t..",
    ], jaw=[
        "b.t.t.t",
        "DbbrbrD",
        ".DFFFD.",
        "..DDD..",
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


def trim(kind, cols, rows):
    """머리를 줄인다: 정수리와 뒤통수에서 한 줄씩 뺀다. 얼굴은 그대로다"""
    d = HEADS[kind]
    d["art"] = ["".join(ch for i, ch in enumerate(r) if i not in cols) for j, r in enumerate(d["art"]) if j not in rows]
    px, py = d["pivot"]
    hx, hy = d["hinge"]
    move = lambda x, y: (x - sum(c < x for c in cols), y - sum(r < y for r in rows))
    d["pivot"], d["hinge"] = move(px, py), move(hx, hy)


trim("macaque", (3,), (2,))
trim("spider", (3,), (2,))
trim("chimp", (3, 7), (2,))


def cell(b, pose):
    c = Small2(88, 96, 44, 72)
    s, f, kind = b["s"], b["fat"] * b["s"], b["kind"]
    hang, turn = pose.get("hang"), "turn" in pose
    coat, fp = inks(*COATS[kind])
    skin, sp = inks(*SKINS[kind])
    hand, far, far_hand = hide(HAND[kind], None, 4), hide(dim(COATS[kind]), pelt(), b["seed"] + 3), dim(HAND[kind])
    coat = hide(COATS[kind], pelt(), b["seed"])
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
        m = c.part(tube(pts, [v * f for v in w], 6, True), ink, 0.36, 1, fuzz=ink is coat or ink is far)
        return mid, end, m

    arm = (2.2, 3.0, 2.2, 2.0, 1.4) if kind != "chimp" else (2.6, 3.4, 2.5, 2.5, 1.6)
    if kind == "spider":
        arm = (2.0, 2.4, 1.7, 1.6, 1.2)
    leg = (3.0, 4.0, 2.4, 1.8, 1.3) if kind != "spider" else (2.6, 3.2, 1.9, 1.6, 1.2)
    limb((sh[0] + 1, sh[1] + 1), pose["hf"], b["arm"], 1, far, far_hand, arm, False)
    limb((hip[0] + 1, hip[1]), pose["ff"], b["leg"], -1, far, far_hand, leg, True)
    if b["tail"]:
        p, a = (hip[0] - 3 * s, hip[1] - 2 * s), -2.2 + pose["tail"] * 0.5
        pts = [p]
        n = 10 if kind == "spider" else 6
        for k in range(n):  # 거미원숭이의 꼬리는 길게 치켜들고 끝이 안으로 말린다
            p = (p[0] + math.sin(a) * b["tail"] * s / n, p[1] + math.cos(a) * b["tail"] * s / n)
            pts.append(p)
            a += (-0.18 if k < 4 else 0.62) if kind == "spider" else 0.1
            a += pose["tail"] * 0.72 / n
        c.part(tube(pts, [1.6, 1.5, 1.4, 1.3, 1.2, 1.1, 1.1, 1.0, 1.0, 0.9, 0.9] if kind == "spider" else [1.8] * 7, 4), coat, 0.3, 0)
    # 몸통은 한 덩어리: 굽은 등, 홀쭉하게 말라붙은 배
    if kind == "macaque":
        back, belly = [(-0.32, 2.5), (-0.1, 5.4), (0.3, 6.2), (0.7, 6.2), (1.05, 5.6)], [(1.32, 1), (1.1, -5), (0.62, -5), (0.3, -2.8), (0, -4.4), (-0.28, -2.8)]
    elif kind == "spider":
        back, belly = [(-0.3, 1.8), (-0.12, 4.0), (0.3, 4.6), (0.7, 5.4), (1.05, 5.0)], [(1.3, 1), (1.1, -4.4), (0.66, -4.4), (0.32, -1.6), (0, -3.2), (-0.26, -2.2)]
    else:
        back, belly = [(-0.3, 2.0), (-0.12, 4.8), (0.3, 6.0), (0.7, 7.0), (1.08, 6.2)], [(1.36, 1), (1.14, -5.6), (0.66, -5.8), (0.3, -3.8), (0, -4.6), (-0.28, -2.6)]
    m = c.part(ring([on(*q) for q in back + belly], 5), coat, 0.34, 1, fuzz=True)
    c.tufts(curve([on(*q) for q in back], 5), coat, 2.2 * s, 3.0, -1.4, b["seed"])
    if kind == "macaque":  # 붉은 엉덩이
        c.part(ring([on(-0.36, 2.6), on(-0.14, 2.6), on(-0.1, -1.0), on(-0.3, -2.2), on(-0.44, 0)], 3), Ink("#5c1a20", "#8e2c30", "#c84c48", "#ec8070"), 0.35, 1, line=False)
    # 옆구리가 뜯겨 드러난 갈비뼈
    c.part([on(0.12, -0.6), on(0.22, 3.4), on(0.52, 4.4), on(0.84, 3.2), on(0.92, -1.4), on(0.74, -4.4), on(0.38, -3.6), on(0.16, -2.6)], RAW, line=False)
    c.part([on(0.24, -0.4), on(0.32, 2.4), on(0.52, 3.2), on(0.76, 2.2), on(0.82, -1.2), on(0.68, -3.2), on(0.42, -2.6), on(0.28, -2.0)], CAVE, line=False)
    for k in range(4):
        t = 0.32 + k * 0.14
        for j, col in enumerate(("#ece2c2", "#d8ccac", "#b8ab88", "#8f8468")):
            q0, q1 = 2.8 - j * 1.45, 2.8 - (j + 1) * 1.45
            c.line([on(t + 0.03 - 0.004 * q0 * q0, q0), on(t + 0.03 - 0.004 * q1 * q1, q1)], col, 1)
    if kind == "chimp" and not turn:  # 갈비뼈 밑의 찢긴 배에서 늘어진 창자
        w = 0.5 * math.sin(pose["tail"] * 3 + pose["fn"][0] * 0.2)
        c.part(tube([on(0.62, -1.6), on(0.36, -2.0), on(0.34, -3.6), on(0.6, -3.8), on(0.68 + 0.04 * w, -5.4)], [1.5, 1.5, 1.5, 1.4, 0.9], 6), OFFAL)
    for k, o in ((0.05, 3.4), (0.1, 2.0), (0.98, 4.6), (-0.1, -1.6)):  # 튄 피
        c.dots([on(k, o)], "#a02a2c", 2, m)
    k0, k1, _ = limb((hip[0] - 0.6, hip[1] + 0.6), pose["fn"], b["leg"], -1, coat, hand, leg, True)
    if kind == "macaque":  # 살이 떨어져 나간 정강이
        c.part(tube([lerp(k0, k1, 0.05), lerp(k0, k1, 0.4), lerp(k0, k1, 0.86)], [2.4 * f, 2.0 * f, 1.3 * f], 5, True), RAW)
        c.line([lerp(k0, k1, 0.22), lerp(k0, k1, 0.8)], "#d8ccac")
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
    elbow, wrist, m = limb((sh[0] - 1, sh[1] + 0.6), pose["hn"], b["arm"], -1 if hang else 1, coat, hand, arm, False)
    c.dots([lerp(sh, wrist, 0.18)], "#a02a2c", 2, m)
    if kind != "macaque":  # 가죽이 벗겨진 팔뚝
        c.part(tube([lerp(elbow, wrist, 0.0), lerp(elbow, wrist, 0.4), lerp(elbow, wrist, 0.85)], [2.2 * f, 2.3 * f, 1.4 * f], 5, True), RAW)
        if kind == "chimp":
            c.line([lerp(elbow, wrist, 0.25), lerp(elbow, wrist, 0.8)], "#d8ccac")

    im = c.image()
    if turn:
        low = Image.new("RGBA", im.size)
        low.paste(im, (0, 73 - im.getbbox()[3]))
        im = low
    off = c.at((0, 0)) if c.turned else (0, 0)
    hx, hy = hx + off[0], hy + off[1]
    x0, x1 = min(hip[0], sh[0]) - 5 * f + off[0], max(hip[0], sh[0]) + 5 * f + off[0]
    y0, y1 = min(hip[1], sh[1]) - 5.5 * f + off[1], max(hip[1], sh[1]) + 5 * f + off[1]
    far_ = 7.2
    boxes = [(hx - 5 * s, hy - 6 * s, hx + far_ * s, hy + 5 * s), (x0, y0, x1, y1), (x0, y1, x1, max(y1 + 3, 0.0 if not hang else y1 + 12))]
    return im, boxes, (wrist[0] + off[0], wrist[1] + off[1])
