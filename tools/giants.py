"""거인 좀비 세 모습과 군체 좀비. flat.py의 붓으로 평평한 색면만 써서 그린다. 뼈대와 자세는 gen_sprites.py 의 것을 그대로 쓴다."""
import math

import numpy as np
from scipy import ndimage

from flat import Ink, curve, ring, tube
from hands import dorsal
from pixel import blotch, ramp
from sculpt import FLESH, RUSTY, Clay, Skin, fibre, rot, weave


def hexed(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in c)


def dye(base, far=False, kind="cloth", seed=0, bare=None):
    """바탕색 하나에서 다섯 단계를 뽑는다. kind: skin 은 썩은 살, cloth 는 해진 천(bare 가 비치는 살색), plain 은 무늬 없음. far: 뒤쪽 팔다리"""
    r = np.array(ramp(base), float)
    if far:
        r = r * 0.62 + np.array([4, 4, 9])
    see = None if bare is None else np.array(ramp(bare), float) * (0.62 if far else 1.0)
    return Skin(r, {"soft": soft, "skin": rot(), "clean": rot(6.0, 0.07, 0.72), "small": rot(3.0, 0.17), "raw": fibre(), "cloth": weave(skin=see), "wear": weave(5.0, see, 2.8, 0.13), "plain": None}[kind], seed, 0.2 if kind == "soft" else 0.36)


def soft(u, v, seed):
    """살이 매끈하게 이어지는 거인의 살갗: 넓은 멍과 때, 드문 핏줄"""
    web = np.abs(blotch(u + 3, v + 9, 9.0, seed + 12) - 0.5) + (blotch(u, v, 1.6, seed + 13) - 0.5) * 0.04
    b = blotch(u + 5, v + 20, 6.0, seed + 1)
    return [(blotch(u, v, 12.0, seed + 8) > 0.6, None, -0.5), (blotch(u + 40, v, 5.0, seed + 6) < 0.2, RUSTY, -0.2), (web < 0.02, None, -0.8), (b > 0.9, FLESH, -0.2)]


def lean_(u, v, seed):
    """기름기 없이 팽팽한 살갗. 옅은 멍만"""
    return [(blotch(u, v, 9.0, seed + 8) > 0.74, None, -0.5)]


MEAT = Ink("#2c0a10", "#5a161c", "#8a2a2e", "#b4524a")
MEAT2 = Ink("#1c070c", "#3a0e14", "#5a1a20", "#5a1a20")
RAW = Ink("#26080d", "#45101a", "#6d1a22", "#93302f")
BONE = Ink("#3a2c28", "#9a8a6c", "#cdbf9a", "#ece2c4")
STEEL = Ink("#15161c", "#40444e", "#6c717c", "#a4a9b2")
RUST = Ink("#1c1210", "#4c3022", "#7c5236", "#a87a4e")
HOLE = Ink("#12040a", "#1e080e", "#35101a", "#35101a")
BLOOD = "#a3222a"
DRY = "#6d1019"


def polar(p, a, r):
    """a=0 이면 아래, 양수면 앞(오른쪽)"""
    return (p[0] + math.sin(a) * r, p[1] + math.cos(a) * r)


def lerp(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def side_of(a, b):
    """팔다리가 뻗은 방향에 맞춘 빛의 방향. 긴 부위도 그림자가 길이를 따라 한 줄로 진다"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1e-6, math.hypot(dx, dy))
    nx, ny = dy / d, -dx / d
    if nx * -0.5 + ny * -0.85 < 0:
        nx, ny = -nx, -ny
    x, y = nx * 0.8 - 0.1, ny * 0.8 - 0.18
    d = math.hypot(x, y)
    return (x / d, y / d)


class Plate(Clay):
    """거인과 군체를 그리는 판"""

    def bits(self, at, on, spots, col=BLOOD):
        """벌어진 상처. spots: (x, y, 크기)"""
        for n, (x, y, r) in enumerate(spots):
            x, y = at(x, y) if at else (x, y)
            self.wound(x, y, r * 0.75, on, 1.3, n * 7 + r, 2 + r if col == BLOOD else 0, r > 2)

    def line(self, pts, col, size=1, on=None):
        """재질의 가장 어두운 색으로 긋는 선은 살과 천이 접힌 자리다"""
        if isinstance(col, np.ndarray) and size == 1:
            self.crease(pts, on, 1.5 if col.sum() < 150 else 1.0)
        else:
            super().line(pts, col, size, on)

    def melt(self, at, r, ink):
        """한 몸인 두 부위의 이음매에서 선을 지운다"""
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        x, y = self.p(at)
        near = (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 < r * r
        self.paint(near & self.a & (self.px == ink.line).all(-1))

    def tile(self, x, y, w, h, col, on=None):
        self.fill([(x, y), (x + w - 1, y), (x + w - 1, y + h - 1), (x, y + h - 1)], col, on)


def hand(c, w, b, h, ink, kind, near, curl=0.45):
    """거인마다 다른 손. 뚱뚱이는 살이 올라 마디가 옴폭하고, 보디빌더는 힘줄과 핏줄이 서고, 건설 거인은 해진 목장갑을 꼈다"""
    plump, long = {"fat": (1.2, 1.02), "buff": (1.04, 1.2), "mule": (1.12, 1.12)}[kind]
    if kind == "mule":
        ink = dye("#a89868", not near, "plain", 7)
    far = Skin(ink.ramp * 0.8, ink.detail, ink.seed)
    top, joints = None, []
    for what, poly in dorsal(w, b, h, curl, {"mule": 0.0, "fat": 0.2, "buff": 0.1}[kind], 0.0, plump, long):
        if what == "joint":
            c.crease([polar(poly[0], b + 1.57, h * 0.13), polar(poly[0], b + 1.57, -h * 0.13)], None, 1.3, 0.8)
        elif what == "knuckle":
            joints.append(poly[0])
        else:
            m = c.part(poly, BONE if what == "nail" else far if what == "far" else ink)
            top = m if what == "back" else top
    for k, p in enumerate(joints):
        if kind == "fat":  # 살에 묻힌 마디: 옴폭한 점
            c.crease([p, polar(p, b + 1.57, 1.0)], top, 1.4, 0.6)
        elif kind == "buff":  # 솟은 마디와 거기로 뻗은 힘줄
            c.crease([lerp(w, p, 0.3), lerp(w, p, 0.86)], top, 1.2, 0.9)
            c.lv[c.stroke([p, polar(p, b + 1.57, 1.0)]) & top] += 1.2
    if kind == "buff":
        c.paint(top)
        veins(c, top, [polar(w, b + 1.57, h * 0.3), polar(lerp(w, joints[1], 0.55), b + 1.57, -h * 0.16), polar(joints[1], b + 1.57, h * 0.2)], ink)
        if near:
            c.wound(*polar(lerp(w, joints[0], 0.8), b, 0), 1.0, top, 0.8, 3)
    elif kind == "fat":
        c.crease([polar(polar(w, b, h * 0.1), b + 1.57, h * 0.4), polar(polar(w, b, h * 0.22), b + 1.57, 0), polar(polar(w, b, h * 0.1), b + 1.57, -h * 0.4)], top, 1.6)
    else:  # 장갑 손목의 고무단
        q = [polar(polar(w, b, f * h), b + 1.57, v * h) for f, v in ((-0.3, 0.44), (0.12, 0.46), (0.12, -0.48), (-0.3, -0.46))]
        o = c.part(q, dye("#8c3226", not near, "plain"))
        for v in (-0.24, 0.0, 0.24):
            c.crease([polar(polar(w, b, -0.24 * h), b + 1.57, v * h), polar(polar(w, b, 0.08 * h), b + 1.57, v * h)], o, 1.0, 0.0)


# --- 거인 -------------------------------------------------------------

SKIN = {"fat": "#b09a86", "buff": "#a4705a", "mule": "#8f897a"}
LARD = Skin(ramp("#d8b456", 5, 0.6), lambda u, v, s: [(blotch(u, v, 1.7, s) > 0.6, None, 0.9), (blotch(u + 9, v, 2.2, s) < 0.32, None, -1.3)], 9)  # 노란 지방


def brute(s, m, arms, i, size, origin):
    """한 칸. m은 자세가 잡힌 뼈대, i는 옛 칸 번호(8, 9에서 입을 벌린다)"""
    c = Plate(*size, *origin)
    kind, p = s["flat"], m.p
    hip, neck = m.hip, m.neck
    dx, dy = neck[0] - hip[0], neck[1] - hip[1]
    sway = m.hip[0] - (m.legs[0][1][0] + m.legs[1][1][0]) / 2

    def on(k, f):
        """허리에서 목까지 k, 배 쪽으로 f"""
        d = math.hypot(dx, dy)
        return (hip[0] + dx * k - dy / d * f, hip[1] + dy * k + dx / d * f)
    bare = "soft" if kind != "mule" else "skin"
    skin, dark = dye(SKIN[kind], False, bare, 3), dye(SKIN[kind], True, bare, 5)
    if kind == "buff":
        skin, dark = [Skin(q.ramp, lean_, q.seed, 0.1) for q in (skin, dark)]
    pants = (dye("#46536b"), dye("#46536b", True)) if kind == "mule" else (skin, dark)
    if kind == "fat":
        c.wave = 1.6 * math.sin(sway * 0.5) + 0.8 * math.cos(i * math.tau / 8)
    arm(c, m, arms[1], dark, 3.0, kind, False, i == 8)
    leg(c, m, 1, pants[1], kind, False)
    if kind == "mule":
        rebar(c, on)
    leg(c, m, 0, pants[0], kind, True)
    {"fat": fat, "buff": buff, "mule": mule}[kind](c, m, on, skin, sway)
    head(c, m, skin, kind, i in (8, 9))
    arm(c, m, arms[0], skin, -2.0, kind, True, i == 8)
    return c.image()


def arm(c, m, ab, ink, off, kind, near, fist=False):
    p, (a, b) = m.p, ab
    s = (m.shoulder[0] + off, m.shoulder[1] + 1)
    e = polar(s, a, p["uarm"])
    w = polar(e, b, p["farm"])
    (r0, r1), (q0, q1) = p["rarm"], p["rfarm"]
    if near or math.cos(a) < 0.2:  # 살을 뚫고 나온 팔꿈치 뼈
        t = (a + b) / 2 - math.pi / 2 if math.sin(a) >= 0 else (a + b) / 2 + math.pi / 2
        n = polar(e, t, q0 * 0.7)
        c.part([polar(n, a, 2.4), polar(polar(e, t, q0 * 1.75), a, -4.5), polar(n, a, -3.2)], BONE, 0.4, 0)
    if near:  # 몸 앞에 놓인 팔: 얼룩을 비우고 한 단계 밝게, 둘레에는 그늘
        ink = Skin(ink.ramp * 1.07 + 5, rot(6.0, 0.07, 0.72) if kind == "mule" else lean_ if kind == "buff" else soft, 5, {"mule": 0.36, "buff": 0.1}.get(kind, 0.2))
        ink.ramp = ink.ramp.clip(0, 238)
    line = [polar(s, a, -r0 * 0.35), s, lerp(s, e, 0.45), e, lerp(e, w, 0.3), lerp(e, w, 0.75), w]
    k = 1.0
    side = side_of(s, w)
    # 굵기: 어깨 앞, 어깨, 알통, 팔꿈치, 팔뚝, 손목 위, 손목
    wide = {"buff": (0.9, 1.26, 1.14, 0.98, 1.16, 0.98, 0.9), "fat": (0.9, 1.1, (1.0, 1.42), 0.98, (1.24, 1.02), 1.16, 0.92)}.get(kind, (0.95, 1.22, 1.08, 1.02, 1.1, 1.08, 0.9))
    wide = [tuple(x * r for x in w_) if isinstance(w_, tuple) else w_ * r for w_, r in zip(wide, (r0, r0, r0, r1, q0, q1, q1))]
    if kind == "fat" and math.sin(a) < -0.2:
        wide = [x[::-1] if isinstance(x, tuple) else x for x in wide]
    if near:
        c.shadow(c.mask(tube(line, wide, cap=True)), 3)
    hand(c, w, b, p["hand"], ink, kind, near, 1.35 if fist else 0.42)
    t = c.part(tube(line, wide, cap=True), ink, 0.32, 2 if near else 0, lit=side, lump=1.0 if kind == "mule" else 0.3, forms=[(*polar(s, a, r0 * 0.1), r0 * 1.25, r0 * 0.7), (*polar(lerp(s, e, 0.68), a + 1.57, r0 * 0.35), r0 * 0.75, r0 * 0.6), (*polar(lerp(s, e, 0.62), a - 1.57, r0 * 0.5), r0 * 0.7, r0 * 0.5), (*polar(lerp(e, w, 0.28), b + 1.57, q0 * 0.4), q0, q0 * 0.5), (*polar(lerp(e, w, 0.3), b - 1.57, q0 * 0.4), q0, q0 * 0.5)] if kind == "buff" else [(*polar(s, a, r0 * 0.2), r0 * 1.5, r0 * 0.35), (*polar(lerp(s, e, 0.62), a + 1.57, r0 * 0.3), r0, r0 * 0.3), (*polar(lerp(e, w, 0.3), b - 1.57, q0 * 0.3), q0 * 1.2, q0 * 0.35)])
    if kind != "mule":
        c.melt(polar(w, b, 1.0), q1 * 0.8, ink)
    else:
        c.part([polar(polar(w, b, f), b + 1.57, v) for f, v in ((-1.6, q1 * 1.02), (1.4, q1 * 1.0), (1.4, -q1 * 1.0), (-1.6, -q1 * 1.02))], dye("#8c3226", not near, "plain"))

    def at(f, v):  # 팔꿈치에서 손목 쪽으로 f, 옆으로 v
        return (e[0] + math.sin(b) * f - math.cos(b) * v, e[1] + math.cos(b) * f + math.sin(b) * v)

    def up(f, v):
        return (s[0] + math.sin(a) * f - math.cos(a) * v, s[1] + math.cos(a) * f + math.sin(a) * v)
    n, f = p["uarm"], p["farm"]
    if kind == "buff":
        brawn(c, t, up, at, n, f, r0, q0, ink, near)
        return
    if kind == "fat":  # 팔꿈치와 손목에 접힌 살, 겨드랑이 밑으로 늘어진 살
        c.line(curve([at(-1, -q0 * 0.9), at(1.4, 0), at(0, q0 * 0.9)]), ink.line, 1, t)
        c.line(curve([at(f * 0.8, -q1 * 1.1), at(f * 0.86, 0), at(f * 0.8, q1 * 1.1)]), ink.line, 1, t)
        c.line(curve([up(n * 0.2, r0 * 0.5), up(n * 0.55, r0 * 0.95), up(n * 0.85, r0 * 0.5)]), ink.shade, 1, t)
        if near:
            lard(c, t, [at(f * 0.3, -3), at(f * 0.5, 1)], 3.4)
            c.dots([up(n * 0.4, -3), up(n * 0.56, 1), at(f * 0.66, 2)], ink.line, 1, t)
        return
    if near:
        c.bits(up, t, [(n * 0.62, 2, 3)])
        c.bits(at, t, [(f * 0.55, -1, 3)])
        c.line(curve([at(f * 0.2, 3), at(f * 0.5, 0.6), at(f * 0.92, 0)]), ink.shade, 1, t)  # 힘줄
        c.line([up(n * 0.45, -r0 * 0.7), up(n * 0.72, -r0 * 0.1)], ink.line, 1, t)  # 알통 밑 주름
    else:
        c.bits(at, t, [(f * 0.4, 0, 3)], DRY)


def leg(c, m, i, ink, kind, near):
    p = m.p
    knee, foot, a = m.legs[i]
    hip = (m.hip[0] + (1.5 if near else -1.5), m.hip[1])
    (r0, r1), (q0, q1) = p["rthigh"], p["rshin"]
    if kind == "fat" and near:
        ink = Skin(ink.ramp, soft, 13, 0.2)
    boot = kind == "mule"
    pitch = min(1.1, -min(0.0, a) * 0.62)
    ct, st = math.cos(pitch), math.sin(pitch)
    r = q1

    def f(x, y):
        return (foot[0] + x * ct - y * st, min(-0.2, foot[1] + x * st + y * ct))
    if boot:
        shoe = dye("#3d3634", not near)
        c.part(tube([lerp(foot, knee, 0.42), foot, f(0, r * 0.6)], [q1 * 1.18, q1 * 1.15, q1 * 1.1], 4), shoe, 0.3, 1, lit=(-0.9, -0.43))
        o = c.part(ring([f(-r * 1.15, -1), f(-r * 1.25, r), f(4, r), f(15, r), f(15.4, r - 3.5), f(11, r - 6.5), f(5, -2.5)], 4), shoe, 0.3, 1, rim=False)
        c.line([f(-r * 1.25, r - 1.6), f(15.4, r - 1.6)], shoe.line, 1, o)
        for k in range(3):  # 끈
            c.line([f(4.0 + k * 2.0, -3.6 + k * 1.6), f(6.4 + k * 2.0, -4.0 + k * 1.6)], "#8a8076" if near else "#4a4542", 1)
    else:
        for k in (2, 1, 0):  # 발가락과 발톱
            x = 14.5 - k * 3.0
            c.part([f(x + 0.6, r - 3.0), f(x + 4.2, r - 0.6), f(x + 0.6, r - 0.4)], BONE, 0, 0)
            c.part(ring([f(x - 4, r - 4.6 - k * 0.5), f(x, r - 4.2 - k * 0.5), f(x + 1.8, r - 2), f(x + 1, r), f(x - 4, r)], 4), ink, 0.35, 1 if near else 0)
        c.part(ring([f(-r * 0.9, -r * 0.5), f(-r * 1.25, r * 0.6), f(-r * 0.9, r), f(3, r), f(9, r), f(9.6, r - 4.2), f(5, -r * 0.5)], 4), ink, 0.3, 1 if near else 0)
    end = lerp(knee, foot, 0.68) if boot else foot
    t = c.part(tube([(hip[0], hip[1] - 5), hip, lerp(hip, knee, 0.55), knee, lerp(knee, end, 0.4), lerp(knee, end, 0.8), end],
                    [r0 * 0.9, r0, r0 * 0.96, r1 * 0.98, (q0 * 1.2, q0 * 0.92), q1 * 1.12, q1 * (1.2 if boot else 0.95)], cap=True), ink, 0.3, 2 if near else 0, lit=side_of(hip, foot), lump=1.0, forms=[] if boot else [(*lerp(hip, knee, 0.5), r0 * 0.9, r0 * 0.22), (knee[0] + r1 * 0.35, knee[1], r1 * 0.7, r1 * 0.35), (lerp(knee, foot, 0.4)[0] - q0 * 0.4, lerp(knee, foot, 0.4)[1], q0 * 1.1, q0 * 0.3)])

    def at(k, v):
        o, q, d = (hip, knee, k) if k < 1 else (knee, foot, k - 1)
        x, y = lerp(o, q, d)
        return (x + v, y)
    if not boot:
        c.melt(f(1, 0), q1 * 0.9, ink)
    if kind == "buff":
        quads(c, t, at, r0, r1, q0, q1, ink, near)
        trunks(c, hip, knee, r0, near)
        return
    if kind == "fat":
        for k in (0.93, 1.72):  # 무릎과 발목에 겹겹이 접힌 살
            r_ = r1 if k < 1 else q1 * 1.1
            c.line(curve([at(k, -r_ * 0.9), at(k + 0.06, 0), at(k - 0.02, r_ * 0.9)]), ink.line, 1, t)
        c.line(curve([at(1.08, -r1 * 0.6), at(1.13, 0), at(1.06, r1 * 0.8)]), ink.shade, 1, t)
        if near:
            lard(c, t, [at(1.3, -2), at(1.5, 1)], 3.0)
        shorts(c, hip, knee, r0, near)
        slipper(c, f, r, near)
        return
    if boot:  # 찢어진 무릎과 바짓단, 주름
        x, y = at(0.94, r1 * 0.3)
        o = c.part([(x - 4, y - 3), (x + 1, y - 4), (x + 4, y - 1), (x + 3, y + 3), (x - 1, y + 2), (x - 4, y + 4)], dye(SKIN["mule"], not near, "skin", 9), 0.4, 0)
        c.bits(None, o, [(x - 1, y - 1, 3)], BLOOD if near else DRY)
        for k, v in ((0.4, -r0 * 0.7), (0.62, -r0 * 0.5), (1.3, -q0 * 0.8)):
            c.line([at(k, v), at(k + 0.1, v + r0 * 0.62)], ink.line, 1, t)
        for k in range(5):
            x, y = lerp(knee, foot, 0.62)
            c.part([(x - 8 + k * 3.4, y - 1), (x - 4.4 + k * 3.4, y - 1), (x - 6.4 + k * 3.4, y + 3 + k % 2 * 2)], ink, 0, 0, rim=False)
    else:
        c.line([at(0.96, -r1 * 0.2), at(1.06, r1 * 0.45), at(1.0, r1 * 0.8)], ink.line, 1, t)  # 무릎 접힌 살
        c.line([at(1.62, -q1 * 0.9), at(1.68, q1 * 0.4)], ink.shade, 1, t)
    c.bits(at, t, [(1.4, -q0 * 0.3, 3)] if near else [(0.62, r0 * 0.2, 3)], BLOOD if near else DRY)


def lard(c, on, pts, w):
    """살이 찢어진 자리: 말린 살갗, 노란 지방층, 붉은 속"""
    q = curve(pts, 6) if len(pts) > 2 else [lerp(pts[0], pts[1], k / 5) for k in range(6)]
    for r, ink in ((w + 1.0, None), (w, LARD), (w * 0.42, RAW)):
        t = [max(0.5, r * math.sin((k + 0.7) / (len(q) + 0.4) * math.pi)) for k in range(len(q))]
        m = c.mask(tube(q, t, 3)) & on
        if ink is None:
            c.lv[m] -= 1.6
            c.paint(m)
        else:
            c.model(m, tube(q, t, 3), ink, False)


def flay(c, on, poly, near=True, seed=5):
    """살가죽이 벗겨져 근육 결이 드러난 자리. 가장자리의 살갗이 말려 있다"""
    m = c.mask(ring(poly, 4)) & on
    edge = ndimage.binary_dilation(m) & on & ~m
    raw = Skin(np.array(ramp("#8e2c30"), float) * (1.0 if near else 0.66), fibre(2.0, 0.2), seed)
    lv = c.lv.copy()
    c.model(m, ring(poly, 4), raw, False, flat=1.0)
    c.lv[m] += (lv[m] - 2.2) * 0.9
    c.paint(m)
    c.lv[edge] -= 1.5
    c.paint(edge)


def veins(c, on, pts, ink):
    """살갗 위로 불거진 핏줄"""
    q = curve(pts, 5)
    m = c.stroke(q) & on
    c.tone[m] = np.array(ramp("#7d5a66"), np.uint8)
    c.lv[m] = np.clip(c.lv[m] * 0.7 + 0.8, 1, 4)
    c.paint(m)
    low = np.zeros_like(m)
    low[1:] = m[:-1]
    low &= on & ~m
    c.lv[low] -= 1.2
    c.paint(low)


def belly(c, on, pts, ink, high=1.0):
    """근육 하나. 저마다 불룩하고, 빛 반대쪽 둘레에 깊은 골이 진다"""
    poly = ring(pts, 4)
    m = c.mask(poly) & on
    if m.sum() < 4:
        return m
    old = c.lv.copy()
    c.model(m, poly, Skin(ink.ramp, None, ink.seed, 0.0), False)
    c.lv[m] = (c.lv[m] - 2.0) * 1.25 * high + 2.0 + (old[m] - 2.2) * 0.5
    edge = m & ~ndimage.binary_erosion(m, border_value=0)
    out = np.pad(m, 1)
    dark = edge & (~out[2:, 1:-1] | ~out[1:-1, 2:])
    c.lv[dark] = np.minimum(c.lv[dark] - 1.2, 1.0)
    c.lv[edge & ~dark] += 0.5
    c.paint(m)
    return m


def cut(c, on, ink, *lines):
    """근육을 다시 가르는 결"""
    for pts in lines:
        c.crease(curve(pts, 5), on, 1.1, 0.5)


def brawn(c, t, up, at, n, f, r0, q0, ink, near):
    """팔: 세 갈래 어깨, 두 갈래 알통, 말굽 모양 세갈래근, 가닥가닥 갈라진 팔뚝. v 가 음수면 앞쪽"""
    r, q = r0, q0
    belly(c, t, [up(n * 0.3, r * 0.2), up(n * 0.4, r * 0.95), up(n * 0.66, r * 1.05), up(n * 0.9, r * 0.6), up(n * 0.78, r * 0.12)], ink)  # 세갈래근 긴 갈래
    belly(c, t, [up(n * 0.4, r * 0.0), up(n * 0.46, r * 0.42), up(n * 0.72, r * 0.42), up(n * 0.86, r * 0.1), up(n * 0.66, -r * 0.05)], ink, 1.05)
    belly(c, t, [up(n * 0.36, -r * 0.1), up(n * 0.36, -r * 0.9), up(n * 0.6, -r * 1.25), up(n * 0.86, -r * 0.8), up(n * 0.98, -r * 0.2), up(n * 0.7, -r * 0.02)], ink, 1.12)  # 알통
    belly(c, t, [up(-r * 0.9, r * 0.3), up(-r * 0.3, r * 1.2), up(n * 0.26, r * 0.95), up(n * 0.42, r * 0.3), up(n * 0.12, r * 0.28)], ink)  # 뒤 어깨
    belly(c, t, [up(-r * 0.9, -r * 0.4), up(-r * 0.3, -r * 1.2), up(n * 0.26, -r * 1.0), up(n * 0.42, -r * 0.35), up(n * 0.12, -r * 0.3)], ink)  # 앞 어깨
    belly(c, t, [up(-r * 1.0, -r * 0.35), up(-r * 1.0, r * 0.35), up(n * 0.16, r * 0.42), up(n * 0.52, r * 0.04), up(n * 0.16, -r * 0.42)], ink, 1.14)  # 가운데 어깨
    belly(c, t, [at(-q * 0.7, -q * 0.2), at(q * 0.1, -q * 1.1), at(f * 0.34, -q * 1.12), at(f * 0.66, -q * 0.45), at(f * 0.4, -q * 0.2)], ink, 1.1)  # 위팔노근
    belly(c, t, [at(q * 0.1, -q * 0.22), at(f * 0.3, -q * 0.3), at(f * 0.74, -q * 0.1), at(f * 0.66, q * 0.24), at(f * 0.2, q * 0.35)], ink)
    belly(c, t, [at(q * 0.0, q * 0.45), at(f * 0.2, q * 1.1), at(f * 0.44, q * 0.95), at(f * 0.76, q * 0.35), at(f * 0.4, q * 0.36)], ink)
    if near:  # 어깨에서 알통을 타고 팔뚝을 돌아 손목까지 이어지는 핏줄 한 줄기
        veins(c, t, [up(-r * 0.2, -r * 0.95), up(n * 0.24, -r * 0.66), up(n * 0.44, -r * 0.78), up(n * 0.6, -r * 0.42), up(n * 0.8, -r * 0.6), up(n * 1.0, -r * 0.3)], ink)
        veins(c, t, [at(0, -q * 0.5), at(f * 0.2, -q * 0.74), at(f * 0.36, -q * 0.24), at(f * 0.52, -q * 0.5), at(f * 0.7, -q * 0.1), at(f * 1.0, -q * 0.2)], ink)
        flay(c, t, [at(f * 0.1, q * 0.5), at(f * 0.12, q * 1.0), at(f * 0.36, q * 0.94), at(f * 0.46, q * 0.5)], True, 7)
    else:
        veins(c, t, [up(n * 0.4, -r * 0.7), up(n * 0.66, -r * 0.5), up(n * 0.95, -r * 0.4)], ink)
        veins(c, t, [at(f * 0.2, -q * 0.4), at(f * 0.5, -q * 0.1), at(f * 0.9, -q * 0.2)], ink)


def quads(c, t, at, r0, r1, q0, q1, ink, near):
    """다리: 네 갈래 허벅지, 뒤 허벅지, 다이아몬드 종아리, 정강이. v 가 양수면 앞쪽"""
    r, q = r0, q0
    belly(c, t, [at(0.3, -r * 0.4), at(0.36, -r * 0.98), at(0.7, -r * 0.92), at(0.98, -r1 * 0.6), at(0.8, -r1 * 0.4)], ink)  # 뒤 허벅지
    belly(c, t, [at(0.3, r * 0.3), at(0.36, r * 0.95), at(0.66, r * 0.86), at(0.86, r1 * 0.6), at(0.8, r1 * 0.2), at(0.5, r * 0.22)], ink, 1.08)  # 곧은 갈래
    belly(c, t, [at(0.3, -r * 0.34), at(0.34, r * 0.2), at(0.66, r * 0.22), at(0.92, r1 * 0.08), at(0.86, -r1 * 0.4), at(0.6, -r * 0.42)], ink, 1.1)  # 바깥 갈래
    belly(c, t, [at(0.74, r1 * 0.5), at(0.78, r1 * 1.1), at(0.94, r1 * 1.05), at(0.98, r1 * 0.5), at(0.88, r1 * 0.2)], ink, 1.12)  # 눈물 갈래
    belly(c, t, [at(0.94, r1 * 0.1), at(0.96, r1 * 0.8), at(1.06, r1 * 0.8), at(1.08, r1 * 0.2)], ink, 1.1)  # 무릎뼈
    belly(c, t, [at(1.06, -q * 0.1), at(1.08, -q * 1.0), at(1.3, -q * 1.25), at(1.52, -q * 0.8), at(1.56, -q * 0.36), at(1.36, -q * 0.16)], ink, 1.14)  # 종아리
    belly(c, t, [at(1.1, q * 0.04), at(1.36, -q * 0.08), at(1.62, -q * 0.26), at(1.76, q * 0.0), at(1.4, q * 0.38)], ink)
    belly(c, t, [at(1.1, q * 0.46), at(1.14, q * 0.92), at(1.44, q * 0.84), at(1.8, q1 * 0.7), at(1.5, q * 0.4)], ink)  # 정강이 옆
    veins(c, t, [at(0.4, r * 0.7), at(0.52, r * 0.4), at(0.62, r * 0.62), at(0.76, r * 0.3), at(0.9, r1 * 0.5)], ink)
    veins(c, t, [at(1.12, q * 0.1), at(1.24, q * 0.5), at(1.38, q * 0.1), at(1.56, q * 0.3), at(1.8, 0)], ink)
    if near:
        flay(c, t, [at(1.14, -q * 0.94), at(1.14, -q * 0.5), at(1.36, -q * 0.5), at(1.44, -q * 0.9)], True, 11)


def trunks(c, hip, knee, r0, near):
    """검붉은 반바지. 허벅지에 꽉 끼어 주름이 당겨지고 밑단이 터졌다"""
    ink = dye("#5e1822", not near, "plain", 3)
    d = (knee[0] - hip[0], knee[1] - hip[1])
    n = math.hypot(*d)
    ux, uy = d[0] / n, d[1] / n

    def q(k, v):
        return (hip[0] + d[0] * k + uy * v * r0, hip[1] + d[1] * k - ux * v * r0)
    g = c.part(tube([q(0.02, 0), q(0.12, 0), q(0.36, 0), q(0.66, 0)], [r0 * 0.7, r0 * 0.98, r0 * 1.09, r0 * 1.04], 5, True), ink, 0.3, 1)
    for v, k in ((-0.86, 0.62), (-0.45, 0.65), (0.0, 0.64), (0.44, 0.65), (0.8, 0.62)):  # 톱니처럼 뜯긴 밑단
        c.part([q(k - 0.05, v - 0.2), q(k - 0.05, v + 0.22), q(k + 0.1 + 0.03 * math.sin(v * 9), v)], ink, rim=False)
    cut(c, g, ink, [q(-0.1, -0.5), q(0.1, -0.1), q(0.16, 0.5)], [q(0.08, -0.7), q(0.2, -0.3), q(0.24, 0.2)], [q(0.46, -0.9), q(0.36, -0.3), q(0.44, 0.3)], [q(0.1, 0.7), q(0.3, 0.6), q(0.56, 0.75)])
    c.crease([q(0.57, -1.0), q(0.59, 0.0), q(0.57, 1.0)], g, 1.2, 0.8)
    if near:
        c.line([q(0.0, -0.15), q(0.6, -0.2)], "#8e3038", 1, g)
        c.wound(*q(0.4, 0.35), 1.6, g, 1.0, 5, 3)


def shorts(c, hip, knee, r0, near):
    """늘어난 체크무늬 반바지. 가랑이가 터졌다"""
    ink = dye("#5a6e8c", not near, bare=SKIN["fat"])
    b = lerp(hip, knee, 0.72)
    g = c.part(tube([(hip[0], hip[1] - 6), hip, lerp(hip, knee, 0.4), b], [r0 * 0.94, r0 * 1.05, r0 * 1.06, r0 * 0.98], 6, True), ink, 0.3, 1)
    ys, xs = np.nonzero(g)
    dx, dy = knee[0] - hip[0], knee[1] - hip[1]
    n = math.hypot(dx, dy)
    x, y = xs + 0.5 - c.ox - hip[0], ys + 0.5 - c.oy - hip[1]
    u, v = (x * dx + y * dy) / n, (x * dy - y * dx) / n
    k = ((u + 40) % 6 < 1) | ((v + 40) % 6 < 1)
    m = np.zeros_like(g)
    m[ys[k], xs[k]] = True
    c.lv[m] += 1.1
    c.paint(m)
    c.line([lerp(hip, knee, 0.3), lerp(hip, knee, 0.72)], ink.line, 1, g)


def slipper(c, f, r, near):
    """발등에 띠를 두른 슬리퍼"""
    ink = dye("#3a4a86", not near, "plain")
    o = c.part([f(2.6, r - 7.6), f(8.4, r - 5.2), f(9.6, r - 0.6), f(2.0, r - 0.6)], ink, 0.3, 1)
    c.line([f(5.4, r - 6.4), f(6.0, r - 1)], "#c8c8c0" if near else "#6a6c70", 1, o)
    c.line([f(-r * 1.25, r - 0.6), f(14.5, r - 0.6)], ink.line, 2)


def fat(c, m, on, skin, sway):
    """지방과 살로 채워진 몸: 겹겹이 접힌 뱃살이 허벅지 위로 늘어지고, 터진 티셔츠가 가슴에 걸려 있다"""
    w = getattr(c, "wave", 0.0)

    def low(k, f, y):
        q = on(k, f)
        return (q[0] + w * 0.35 * max(0, f) / 24, q[1] + y + w * max(0, f) / 24)
    body = c.part(ring([on(1.08, 2), on(1.06, -10), on(0.86, -20), on(0.6, -21), on(0.46, -23), on(0.2, -24), low(-0.02, -25, 1), low(-0.26, -21, 3), low(-0.4, -8, 5), low(-0.42, 8, 7), low(-0.3, 22, 7), low(-0.04, 31, 6), low(0.24, 32, 3), low(0.46, 27, 1), on(0.64, 23), on(0.84, 18), on(1.0, 10)]), skin, 0.26, 3, lump=1.0, round_=22.0,
                  forms=[(*low(0.06, 18, 3), 19, 8), (*on(0.66, 13), 11, 5), (*low(0.12, -16, 1), 11, 4), (*on(0.62, -14), 9, 3)])
    # 겹겹이 접힌 살: 가슴 밑, 윗배와 아랫배 사이, 옆구리
    c.line(curve([on(0.56, 4), low(0.47, 13, 2), low(0.5, 24, 0)]), skin.line, 1, body)
    c.line(curve([low(0.18, 4, 3), low(0.08, 17, 5), low(0.16, 30, 3)]), skin.line, 1, body)
    c.line(curve([low(0.13, 6, 4), low(0.03, 17, 5), low(0.1, 28, 4)]), skin.shade, 1, body)
    c.line(curve([low(-0.16, 0, 4), low(-0.22, 14, 6), low(-0.12, 27, 6)]), skin.line, 1, body)
    for a, b in (((0.34, -22), (0.28, -9)), ((0.12, -24), (0.05, -8)), ((-0.1, -23), (-0.16, -10))):
        c.line(curve([on(*a), on((a[0] + b[0]) / 2 - 0.05, (a[1] + b[1]) / 2), on(*b)]), skin.line, 1, body)
    x, y = low(0.0, 27, 4)  # 배꼽
    c.fill([(x - 1, y - 1), (x + 1.4, y - 1.4), (x + 1, y + 1.6), (x - 1, y + 1.4)], HOLE.shade, body)
    veins(c, body, [low(0.34, 26, 0), low(0.26, 18, 1), low(0.3, 12, 1), low(0.22, 6, 1)], skin)
    veins(c, body, [low(-0.06, 24, 6), low(-0.1, 15, 6), low(-0.04, 9, 6)], skin)
    # 벌어진 뱃살: 노란 지방층
    lard(c, body, [low(0.42, 17, 1), low(0.3, 21, 2), low(0.2, 20, 3), low(0.02, 24, 4), low(-0.08, 21, 5)], 3.4)
    lard(c, body, [on(0.3, -21), on(0.16, -17), on(0.08, -18), on(-0.1, -13)], 2.6)
    # 말려 올라간 티셔츠
    ink = dye("#3f7f88", False, "plain")
    g = c.part([on(1.1, 1), *curve([on(1.08, -10), on(0.87, -21), on(0.62, -22.4), on(0.44, -24)], 5), on(0.36, -18), on(0.44, -14), on(0.34, -9), on(0.46, -3), on(0.42, 2), on(0.55, 5), on(0.5, 11), on(0.6, 15), on(0.54, 21), *curve([on(0.66, 24.4), on(0.85, 19.4), on(1.02, 10)], 5)], ink, 0.26, 2,
               forms=[(*on(0.7, 13), 11, 5), (*on(0.64, -14), 9, 3)], lump=1.0, round_=20.0)
    for a, b in (((0.94, 4), (0.62, 13)), ((0.9, -4), (0.56, -6)), ((0.82, -16), (0.56, -13)), ((0.74, 20), (0.6, 11))):  # 팽팽하게 당겨진 주름
        c.line(curve([on(*a), on((a[0] + b[0]) / 2 + 0.03, (a[1] + b[1]) / 2), on(*b)]), ink.shade, 1, g)
    c.bits(on, g, [(0.9, 8, 4), (0.72, 17, 3), (0.62, -17, 3)], DRY)
    for q in ((0.84, 10), (0.78, 11)):
        c.line([on(*q), on(q[0] - 0.12, q[1] + 1)], BLOOD, 1, g)


def buff(c, m, on, skin, sway):
    """온몸이 근육인 거인: 솟은 등세모근, 두 겹 가슴, 톱니 옆구리, 벽돌 같은 배, 부챗살 등, 잘록한 허리. 윗옷은 없다"""
    body = c.part(ring([on(1.16, 4), on(1.2, -4), on(1.04, -15), on(0.78, -20.5), on(0.54, -17.5), on(0.3, -10.5), on(0.08, -8.4), on(-0.16, -10), on(-0.22, 0), on(-0.12, 9.6), on(0.08, 8.6), on(0.34, 10), on(0.52, 15), on(0.7, 20.5), on(0.88, 19), on(1.04, 11)]), skin, 0.28, 2, lump=0.3, round_=15.0,
                  forms=[(*on(0.76, 11), 11, 5), (*on(0.74, -12), 11, 4)])

    def b(*pts, high=1.0):
        return belly(c, body, [on(*q) for q in pts], skin, high)
    b((0.86, -17), (0.92, -7), (0.7, -3), (0.44, -4), (0.2, -7.6), (0.36, -14), (0.6, -19.6), high=1.05)  # 넓은등근
    b((0.3, -10.6), (0.32, -6), (0.02, -4), (-0.14, -6), (-0.12, -9.6))  # 허리 세움근
    b((1.02, -15), (1.0, -7), (0.84, -6), (0.76, -12), (0.84, -19), high=1.05)  # 어깨뼈 위
    b((1.18, 2), (1.22, -4), (1.06, -14), (0.94, -10), (0.9, -4), (1.02, 1), high=1.1)  # 등세모근
    b((0.44, -3), (0.46, 4), (0.3, 5), (0.08, 4.4), (-0.12, 3), (-0.1, -5), (0.16, -6))  # 배빗근
    for k in range(4):  # 앞톱니근
        x = 0.62 - k * 0.075
        b((x, -3.6 + k * 0.7), (x + 0.03, 1.8 + k * 0.5), (x - 0.03, 4.0 + k * 0.4), (x - 0.07, 0.6 + k * 0.5), high=1.1)
    for k, x in enumerate((0.5, 0.37, 0.24, 0.1)):  # 벽돌 같은 배
        w = 12.0 - k * 1.0
        b((x + 0.055, 5.6), (x + 0.06, w + 1.6), (x - 0.055, w + 0.8), (x - 0.06, 5.2), high=1.14)
    b((1.0, 5), (1.04, 11), (0.9, 18.6), (0.82, 19.6), (0.8, 9), (0.88, 3), high=1.12)  # 윗가슴
    b((0.86, 3), (0.82, 10), (0.84, 19.4), (0.7, 21), (0.57, 17), (0.54, 8), (0.66, 2.4), high=1.14)  # 가슴
    x, y = on(0.64, 17)
    c.dots([(x, y)], "#5a2a26", 2, body)
    # 반바지 허리춤
    red = dye("#5e1822", False, "plain", 3)
    g = c.part(ring([on(0.03, -9.6), on(-0.03, 0), on(0.01, 9.4), on(-0.12, 11), on(-0.22, 11.6), on(-0.27, 5), on(-0.29, -3), on(-0.24, -11), on(-0.1, -10.6)], 4), red, rim=False)
    c.crease([on(-0.05, -10.4), on(-0.11, 0), on(-0.07, 10.6)], g, 1.4, 0.9)
    c.crease([on(-0.14, 7), on(-0.22, 3), on(-0.26, 2)], g, 1.0)
    c.line([on(-0.06, 7), on(-0.2, 8)], "#c8b8a0", 1, g)
    c.line([on(-0.06, 8), on(-0.17, 10)], "#c8b8a0", 1, g)
    # 목에서 가슴과 배로 이어지는 굵은 핏줄
    veins(c, body, [on(1.1, 6), on(0.98, 8), on(0.9, 13), on(0.82, 11), on(0.72, 15)], skin)
    veins(c, body, [on(0.4, 3), on(0.28, 6.4), on(0.14, 4), on(0.02, 7), on(-0.1, 6)], skin)
    flay(c, body, [on(0.78, -18), on(0.8, -12), on(0.6, -10), on(0.5, -14), on(0.6, -18.6)], True, 4)
    c.wound(*on(0.74, 9), 1.9, body, 0.8, 7, 5)
    c.wound(*on(0.2, -1), 1.5, body, 1.2, 9, 3)


def rebar(c, on):
    """등에 꽂힌 철근 묶음"""
    for k, (t, a, n) in enumerate(((0.98, -0.75, 26), (0.9, -0.42, 32), (0.72, -0.95, 25), (0.62, -0.28, 26), (0.42, -1.25, 24))):
        o = on(t, -8)
        q = (o[0] + math.sin(a) * n * 0.9, o[1] - math.cos(a) * n)
        ink = STEEL if k % 2 else RUST
        c.part(tube([o, q], [1.05, 1.05], 2), ink, 0.45, 0)
        for j in range(1, 8):  # 마디
            c.dots([lerp(o, q, j / 7.5)], ink.line, 1)


def mule(c, m, on, skin, sway):
    """쇠사슬과 철근이 박힌 작업복"""
    c.part(ring([on(1.1, 2), on(1.06, -8), on(0.86, -16.5), on(0.5, -18), on(0.18, -15.5), on(-0.1, -13.5), on(-0.2, 0), on(-0.08, 13), on(0.2, 16.5), on(0.5, 17.5), on(0.8, 14.5), on(0.98, 9)]), skin, 0.28, 2, lump=1.2)
    x, y = m.hip
    # 허리춤
    c.part([on(0.04, -14.5), on(0.04, 14), on(-0.14, 14), (x + 6, y + 7), (x - 6, y + 7), on(-0.14, -14.5)], dye("#46536b"), 0.3, 0, rim=False)
    c.part([on(0.09, -15), on(0.09, 15), on(-0.02, 14.8), on(-0.02, -14.8)], dye("#332c2a"), 0.4, 1)
    vest = dye("#b0602a")
    g = c.part([on(1.08, 5), *curve([on(1.1, 0), on(1.07, -8), on(0.87, -17.5), on(0.5, -19), on(0.18, -16.5), on(0.04, -15)], 5), on(0.0, -9), on(0.07, -5), on(0.03, 0), on(0.16, 3), on(0.09, 8), on(0.2, 11), on(0.14, 16),
                *curve([on(0.22, 17.5), on(0.5, 18.5), on(0.8, 15.5), on(0.99, 9)], 5)], vest, 0.26, 2)
    for t in (0.68, 0.36):  # 반사띠
        lo = c.mask([on(t, -21), on(t - 0.035, 0), on(t, 21), on(t + 0.13, 21), on(t + 0.095, 0), on(t + 0.13, -21)]) & g
        c.px[lo] = (226, 208, 92)
        lo &= c.mask([on(t, -21), on(t - 0.035, 0), on(t, 21), on(t + 0.05, 21), on(t + 0.015, 0), on(t + 0.05, -21)])
        c.px[lo] = (150, 122, 44)
    for a, b in (((0.62, -17), (0.52, -9)), ((0.28, -16), (0.18, -8)), ((0.9, -13), (0.84, -6))):
        c.line([on(*a), on(*b)], vest.line, 1, g)
    # 찢긴 옆구리
    o = c.part([on(0.56, -8), on(0.5, -2), on(0.36, -1), on(0.24, 2), on(0.18, -5), on(0.26, -8), on(0.34, -13), on(0.46, -11)], MEAT, 0.3, 0)
    for t in (0.48, 0.36, 0.25):
        c.part(tube([on(t + 0.02, -10), on(t, -2.5)], [0.9, 0.7], 4), BONE, 0.4, 0, rim=False)
    c.bits(on, g, [(0.98, -6, 4), (0.2, 8, 4), (0.12, -13, 3)], DRY)
    c.bits(on, g, [(0.58, 10, 4), (0.8, 7, 3)])
    # 배를 뚫고 나온 철근
    q = on(0.5, 12)
    c.part(ring([(q[0] - 3, q[1]), (q[0], q[1] - 3), (q[0] + 4, q[1]), (q[0], q[1] + 4)], 3), MEAT, 0.4, 0)
    c.part(tube([q, (q[0] + 15, q[1] + 5)], [1.4, 1.4], 2), STEEL, 0.45, 0)
    # 살을 파고든 쇠사슬
    a, b = on(1.02, -11), on(0.1, 14)
    chain(c, [lerp(a, b, k / 12) for k in range(13)])
    chain(c, [(b[0] + 1 - sway * 0.03 * k * k, b[1] + k * 3.4) for k in range(1, 8)])


def chain(c, pts):
    """납작한 고리와 세운 고리를 번갈아"""
    for k, (x, y) in enumerate(pts):
        x, y = math.floor(x), math.floor(y)
        if k % 2:
            c.part([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1), (x - 1, y + 1)], STEEL, 0, 0)
        else:
            m = c.part([(x - 2, y - 1), (x - 1, y - 2), (x + 1, y - 2), (x + 2, y - 1), (x + 2, y + 1), (x + 1, y + 2), (x - 1, y + 2), (x - 2, y + 1)], STEEL, 0.35, 1)
            c.dots([(x, y)], "#0b0a10", 1, m)


def on_neck(m):
    return (m.shoulder[0] + 5, m.shoulder[1] - 3)


def head(c, m, skin, kind, roar):
    p = m.p
    sx, sy = m.skull
    k = p["head"][0] / 7.0
    lean = math.atan2(m.neck[0] - m.hip[0], m.hip[1] - m.neck[1])
    t = max(-0.35, min(0.4, (math.atan2(sx - m.neck[0], m.neck[1] - sy) - lean) * 0.25 + (lean - 0.2) * 0.35))
    ct, st = math.cos(t), math.sin(t)
    j = 3.0 if roar else 0.0

    def h(x, y):
        return (sx + (x * ct - y * st) * k, sy + (x * st + y * ct) * k)

    def hh(*pts):
        return [h(*q) for q in pts]
    # 목
    n = m.neck
    w = {"fat": 9.5, "buff": 8.4, "mule": 6.5}[kind]
    b = lerp(m.shoulder, n, 0.4)
    c.part(tube([b, n, h(-1.5, 3)], [w * 1.3, w, w * 0.9], 5), skin, 0.3, 0, rim=True, lit=(-0.9, -0.43))
    if kind == "fat":  # 턱 밑 살
        o = c.part(ring(hh((-8, 4), (-8, 11), (-1, 14.5 + j * 0.6), (7.4, 12.4 + j * 0.8), (9.6, 7.4 + j * 0.5), (2, 4)), 4), skin, 0.34, 0)
        c.line(curve(hh((-5, 10), (1, 12.4 + j * 0.6), (7, 10.2 + j * 0.7))), skin.line, 1, o)
    c.part(hh((-3, 4), (6.4, 4 + j * 0.6), (7.2, 6 + j), (5.6, 8.8 + j), (0, 9 + j), (-4, 6.6)), skin, 0.3, 0, rim=kind == "fat")  # 아래턱
    f = c.part(ring(hh((-7, 0.6), (-6.8, -5), (-3, -8.6), (2, -8.8), (6, -6), (7, -2.4), (8.8, 1.2), (7.2, 2.4), (7, 4), (2, 5.2), (-4, 5.4)), 4), skin, 0.24, 2, rim=False)
    # 찢어진 입: 피와 이빨
    c.fill(hh((1.0, 3.6), (7.4, 3.2), (7.2, 5.6 + j), (2, 6.2 + j)), "#33070d")
    c.dots(hh(*[(2.2 + x * 1.7, 4.0) for x in range(3)]), "#e0d4b0")
    c.dots(hh(*[(2.8 + x * 1.7, 5.4 + j) for x in range(3)]), "#b8a988")
    c.line(hh((4, 7 + j), (3.8, 10 + j)), BLOOD, 1)
    c.line(hh((6, 6.4 + j), (6, 8 + j)), BLOOD, 1)
    # 꺼진 눈과 눈두덩
    c.fill(hh((2.0, -3), (6.6, -3.2), (6.2, 0), (2.8, 0.4)), "#1a0f16")
    c.dots(hh((4.0, -1.8), (5.0, -1.8)), "#ff7a3a")
    c.dots(hh((5.0, -1.8)), "#ffe0a0")
    c.line(hh((1.2, -3.8), (4, -4.2), (7, -3.4)), skin.line, 1)
    c.line(hh((1.4, 1.6), (3.4, 2.2)), skin.shade, 1, f)
    e = c.part(hh((-3.6, -2.4), (-1.6, -2.6), (-1.2, 0.4), (-2.6, 1.8), (-3.8, 0.4)), skin, 0.35, 1)
    c.dots(hh((-2.4, -0.6)), skin.line, 1, e)
    if kind == "buff":  # 빡빡 깎은 머리: 정수리의 윤기, 불거진 핏줄, 한쪽이 벗겨진 뺨
        g = c.part(ring(hh((-7.6, 0), (-7.6, -5), (-3.6, -9.2), (2, -9.4), (6, -6.6), (6.6, -3.8), (2, -4), (-1.6, -3.4), (-4, 1)), 4), skin, 0.2, 1, rim=False)
        c.crease(hh((-7, 0.8), (-4.8, 1.6), (-3.6, 3.4)), None, 1.4)  # 뒷목의 접힌 살
        c.crease(hh((-7.2, -1.6), (-5.4, -0.8)), None, 1.2)
        c.lv[c.stroke(hh((-2.6, -7.8), (0.8, -8.2))) & g] = 4.4
        c.paint(g)
        veins(c, c.a, hh((-3, -1.6), (-2.4, -4), (-3.6, -5.6), (-2, -7.4)), skin)
        veins(c, c.a, hh((3.6, -4.4), (2.6, -6), (3.4, -7.8)), skin)
        c.line(hh((-0.6, -8), (0.6, -6.6), (0.2, -5.2)), "#6a2026", 1, g)
        flay(c, f, hh((0, 0.6), (5.6, 1.0), (6.6, 4), (1, 5)), True, 12)
        c.dots(hh(*[(2.2 + x * 1.7, 4.0) for x in range(3)]), "#e0d4b0")
        for x in (-3.4, -0.6, 1.8):  # 목에 선 힘줄
            c.crease([h(x - 1.4, 5.6), lerp(h(x, 6), m.shoulder, 0.45)], None, 1.2, 0.8)
        veins(c, c.a, [h(0.4, 6.4), lerp(h(1, 6), on_neck(m), 0.5), on_neck(m)], skin)
        return
    if kind == "fat":
        c.bits(h, f, [(-3, -6, 3)])
        c.line(hh((-1, -8), (0.4, -6.4), (0, -4.6)), "#5a1a20", 1, f)  # 머리의 흉터
        c.line(hh((-1.4, -6), (1.6, -6.8)), "#20181c", 1, f)
        for x in (-5.6, -4.2):  # 몇 올 남은 머리카락
            c.line(hh((x, -6.6), (x - 1.6, -2.4)), "#3a332e", 1)
        return
    hat = Ink("#4a3410", "#9c7a20", "#d2ac34", "#f0dc86")
    o = c.part(ring(hh((-8.6, -2.6), (-8.4, -7), (-4.4, -11.4), (2, -11.6), (6.4, -8), (7.4, -4)), 4) , hat, 0.28, 2)
    c.part(hh((-9, -4), (7, -4.8), (11.6, -3.6), (11.4, -2.2), (6, -2.6), (-8.8, -1.8)), hat, 0.4, 1)
    c.line(hh((-1, -11), (-0.6, -5.4)), hat.shade, 1, o)
    c.bits(h, o, [(3, -9, 3), (-6, -6, 2)])


# --- 군체 좀비 ---------------------------------------------------------

class Part:
    """덩어리에 붙은 한 사람의 옷차림. hair: (모양, 색), hat: army, riot, hood"""

    def __init__(self, skin, shirt, pants, hair=None, extra=None, hat=None, boot="#38302e", slim=False):
        self.hair, self.extra, self.hat, self.slim = hair, extra, hat, slim
        self.skin, self.shirt, self.pants, self.boot = dye(skin, False, "small", 1), dye(shirt, False, "wear", 2, skin), dye(pants, False, "wear", 3, skin), dye(boot, False, "plain")
        self.skin2, self.shirt2, self.pants2, self.boot2 = dye(skin, True, "small", 4), dye(shirt, True, "wear", 5, skin), dye(pants, True, "wear", 6, skin), dye(boot, True, "plain")


def small_hand(c, w, b, ink, h=2.4):
    """사람 크기의 손: 손등 하나에 갈라진 손가락 셋과 엄지"""
    for k, n in ((-0.55, 2.0), (0.0, 2.3), (0.55, 1.9)):
        q = polar(w, b + k * 0.5, h * 0.6)
        c.line([q, polar(q, b + k * 0.45 - 0.2, h * n - h * 0.6)], ink.light if k < 0 else ink.base, 1)
    c.part(tube([polar(w, b, -0.6), polar(w, b, h * 0.85)], [h * 0.55, h * 0.72], 3), ink, 0.35, 0)
    t = polar(w, b, h * 0.4)
    c.line([t, polar(t, b - 1.1, h * 1.1)], ink.base, 1)


def small_head(c, h, who, mouth=1.0):
    """사람 머리. h는 머리 안의 자리(오른쪽이 앞)를 판 위의 자리로 옮긴다"""
    def hh(*pts):
        return [h(*q) for q in pts]
    skin = who.skin
    style, col = who.hair or ("", "#000000")
    fur = dye(col)
    if style in ("long", "pony", "bob"):  # 뒤로 늘어진 머리
        n = {"long": 12, "pony": 9, "bob": 5.5}[style]
        c.part(hh((-1, -4), (-4.6, -3.4), (-6.4 if style == "pony" else -5.4, 1), (-6.6 if style == "pony" else -5.6, n - 2), (-4.6, n), (-3.4, n - 2), (-2.4, n - 0.6), (-1.4, 3)), fur, 0.4, 1)
    f = c.part(ring(hh((-4.2, 0), (-3.8, -4), (-0.4, -5.6), (3, -4.6), (4.2, -1.6), (5.2, 0.8), (4.3, 1.6), (4.3, 4.0), (2.6, 5.4), (-1, 4.6), (-3.6, 2.8)), 3), skin, 0.25, 1)
    c.fill(hh((1.2, 1.9), (4.4, 1.7), (4.2, 2.6 + mouth), (1.8, 3.0 + mouth)), "#33070d", f)
    c.dots(hh((2.4, 2.0), (4.0, 1.9)), "#e0d4b0", 1, f)
    c.dots(hh((3.2, 3.1 + mouth)), "#b8a988", 1, f)
    c.line(hh((2.6, 4 + mouth), (2.4, 6 + mouth)), BLOOD, 1)
    c.fill(hh((0.9, -1.8), (3.4, -2.0), (3.4, -0.2), (1.2, 0)), "#1a0f16", f)
    c.dots(hh((2.4, -1.0)), "#ffe06a")
    c.dots(hh((-1.6, 0.6), (-1.6, 1.4)), skin.line, 1, f)  # 귀
    if style == "patchy":
        c.fill(hh((-4.6, -1), (-4.2, -4.6), (-0.8, -6), (0.6, -4.2), (-1.4, -3.4), (-2.6, 0.4)), fur.base)
        c.line(hh((-4, -4.4), (-0.8, -5.8)), fur.light, 1)
        c.line(hh((-3.4, 1), (-3.8, 3)), fur.base, 1)
    elif style:
        c.part(hh((-4.8, 1), (-4.8, -3.6), (-2.4, -6.2), (1.6, -6.4), (4.4, -4.6), (4.4, -2.8), (1.8, -3.6), (0.2, -2.6), (-0.8, -0.4), (-2.6, 0), (-3, 2.4)), fur, 0.3, 1)
    if who.hat == "army":
        hat = dye("#59603f")
        c.part(ring(hh((-5.4, -0.6), (-5.2, -4), (-2, -7.2), (2, -7.2), (4.8, -4.4), (5.4, -2)), 3), hat, 0.3, 1)
        c.line(hh((-5, -1.6), (5.2, -2.4)), hat.line, 1)
        c.line(hh((-2.6, 0), (-0.6, 5)), hat.line, 1)  # 턱끈
    elif who.hat == "riot":
        hat = dye("#2e3850")
        c.part(ring(hh((-5.4, 3), (-5.6, -3), (-2, -7), (2, -7), (4.6, -4.4), (4.6, -2.6), (0, -2.4), (-1, 3)), 3), hat, 0.3, 1)
        c.fill(hh((0.2, -3), (5.6, -3), (6.2, 1), (5, 2.4), (0.6, 2)), "#7f93a8")  # 깨진 얼굴 가리개
        c.fill(hh((2.6, -1.4), (6, -1.8), (5.8, 1), (3.4, 2)), "#1a0f16")
        c.line(hh((1, -2.4), (2.6, 1)), "#c4d2dc", 1)
        c.dots(hh((4, -0.6)), "#ff5a3a", 2)
    elif who.hat == "hood":
        c.part(ring(hh((-5.4, 5), (-5.8, -2), (-3, -6.8), (1.6, -7), (3.8, -4.6), (1.4, -3), (0, 0), (0.4, 4), (-1.6, 6)), 3), who.shirt, 0.3, 1)


def rider(c, m, who, put, arms, leaf):
    """덩어리에서 돋아난 윗몸. put은 선 자세의 자리를 돌려 옮긴다. arms: (앞팔, 뒤팔), leaf: 붙은 자리에 두를 살"""
    p = m.p

    def limb(ab, near, off):
        a, b = ab
        s = (m.shoulder[0] + off, m.shoulder[1] + 1)
        e = polar(s, a, p["uarm"])
        w = polar(e, b, p["farm"])
        s, e, w = put(s), put(e), put(w)
        skin, cloth = (who.skin, who.shirt) if near else (who.skin2, who.shirt2)
        small_hand(c, w, math.atan2(w[0] - e[0], w[1] - e[1]), skin)
        side = side_of(s, w)
        k = 0.92 if who.slim else 1.05
        t = c.part(tube([lerp(s, e, 0.6), e, lerp(e, w, 0.4), w], [2.0 * k, 2.1 * k, 2.0 * k, 1.5], 5), skin, 0.36, 1, lit=side)
        c.bits(None, t, [(*lerp(e, w, 0.5), 2)], BLOOD if near else DRY)
        c.part(tube([lerp(s, e, -0.15), s, lerp(s, e, 0.5), lerp(s, e, 0.86)], [2.0 * k, 2.9 * k, 2.6 * k, 2.6 * k], 5, True), cloth, 0.34, 1, lit=side)
    limb(arms[1], False, 1.0)
    h, n = m.hip, m.neck
    dx, dy = n[0] - h[0], n[1] - h[1]
    r, w = p["chest"], p["waist"]

    def on(k, f):
        d = math.hypot(dx, dy)
        return put((h[0] + dx * k - dy / d * f, h[1] + dy * k + dx / d * f))
    t = c.part(ring([on(1.02, 1.5), on(0.98, -3), on(0.78, -r), on(0.35, -w - 0.4), on(-0.2, -w - 1), on(-0.25, w + 1), on(0.3, w), on(0.74, r - 0.4), on(0.95, 3.6)], 4), who.shirt, 0.3, 2)
    c.bits(on, t, [(0.35, -1, 3), (0.7, 2, 2)])
    c.line([on(0.3, -w), on(0.18, 0)], who.shirt.line, 1, t)
    if who.extra == "tie":
        c.line([on(0.95, 3), on(0.62, r - 2.2), on(0.3, w - 1)], "#7a2230", 2, t)
    elif who.extra == "vest":
        o = c.part([on(0.95, -2.5), on(0.95, 2.5), on(0.72, r + 0.4), on(0.1, w + 1), on(0.1, -w - 0.6), on(0.72, -r - 0.4)], who.pants, 0.3, 1)
        for v in (-3, 0.5, 4):  # 탄창 주머니
            c.fill([on(0.42, v - 1), on(0.42, v + 1.4), on(0.2, v + 1.4), on(0.2, v - 1)], who.pants.light, o)
            c.line([on(0.42, v - 1), on(0.42, v + 1.4)], who.pants.line, 1, o)
    # 목과 머리
    s = m.skull
    c.part(tube([put(lerp(h, n, 0.92)), put(s)], [2.6, 2.2], 3), who.skin, 0.4, 0, lit=(-0.9, -0.43))
    small_head(c, lambda x, y: put((s[0] + x, s[1] + y)), who)
    limb(arms[0], True, -0.6)
    # 붙은 자리: 찢긴 살이 옷 위로 기어오른다
    q = [on(-0.3, w + 3), on(0.02, w + 2.4)]
    for k in range(5):
        v = w + 1.4 - k * (2 * w + 2.8) / 4
        q += [on(0.24 if k % 2 == 0 else 0.02, v)]
    c.part(q + [on(0.02, -w - 2.4), on(-0.3, -w - 3)], leaf, 0.3, 1)


def fused(i, F, parts, make, q, wind, fling, swell, ache, o, joints):
    """여러 명이 엉겨 붙은 덩어리 한 장. 자세 값과 던지는 팔의 관절은 gen_sprites.py 가 준다"""
    c = Plate(200, 150, 90, 146)
    big = 1.0 + 0.2 * swell
    step = i < F["walk"]
    flesh, pale = dye("#8a4a4c", False, "skin", 7), dye("#a09a82", False, "skin", 8)

    def at(x, y):
        return (o[0] + x * big, o[1] + y * big)

    def leg(x0, ph, j, near):
        a = q + ph
        x = x0 + (5.5 * math.cos(a) if step else 0.0)
        lift = max(0.0, math.sin(a)) * 4.0 if step else 0.0
        hip = (o[0] + x0 * 0.72, o[1] + 10)
        foot = (x, -3.0 - lift)
        mid = ((hip[0] + foot[0]) / 2 + 4.5, (hip[1] + foot[1]) / 2 - 1.5 - lift * 0.4)
        who = parts[j]
        ink, shoe, skin = (who.pants, who.boot, who.skin) if near else (who.pants2, who.boot2, who.skin2)
        x, y = foot
        tip = lift * 0.35
        m = c.part([(x - 3.2, y - 2.6), (x - 3.4, y + 2.6 - tip * 0.6), (x + 7.4, y + 2.6), (x + 7.6, y + 1.0), (x + 5.4, y - 0.8), (x + 2.4, y - 2.8)], shoe, 0.0, 1)
        c.line([(x - 3.4, y + 2.6 - tip * 0.6), (x + 7.4, y + 2.6)], shoe.shade, 1, m)
        t = c.part(tube([lerp(hip, mid, -0.1), lerp(hip, mid, 0.5), mid, lerp(mid, foot, 0.5), (x - 0.4, y - 1.4)], [5.8, 5.3, 4.2, 3.9, 3.0], 6), ink, 0.32, 1 if near else 0, lit=side_of(hip, foot))
        # 찢어진 무릎
        k = c.part([(mid[0] - 1, mid[1] - 3), (mid[0] + 3, mid[1] - 2), (mid[0] + 2, mid[1] + 1), (mid[0] + 3, mid[1] + 3), (mid[0] - 1, mid[1] + 2)], skin, 0.4, 0) if j % 2 else t
        if j % 2 == 0:
            c.bits(None, k, [(mid[0] + 0.5, mid[1], 2)], BLOOD if near else DRY)
        u = lerp(hip, mid, 0.72)
        c.line([(u[0] - 5, u[1]), (u[0] - 1, u[1] + 1)], ink.line, 1, t)

    def ride(j, x, y, ang, arms, lean, hurt=RAW):
        m = make(parts[j].slim, lean)
        ct, st = math.cos(ang), math.sin(ang)
        tx, ty = at(x, y)

        def put(p):
            dx, dy = p[0] - m.hip[0], p[1] - m.hip[1]
            return (tx + dx * ct - dy * st, ty + dx * st + dy * ct)
        rider(c, m, parts[j], put, arms, hurt)

    def corpse(j, pts, wide, arm=None):
        """덩어리에 짓눌려 붙은 몸통. 둘레에 찢긴 살이 한 겹 비친다"""
        who = parts[j]
        line = [at(*p) for p in pts]
        c.part(tube(line, [w * big + 1.8 for w in wide], 6, True), RAW, 0.4, 0)
        if arm:
            a, b, d = [at(*p) for p in arm]
            small_hand(c, d, math.atan2(d[0] - b[0], d[1] - b[1]), who.skin, 2.6)
            c.part(tube([a, b, lerp(b, d, 0.5), d], [2.6, 2.3, 2.1, 1.6], 5), who.skin, 0.36, 1, lit=side_of(a, d))
        m = c.part(tube(line, [w * big for w in wide], 6, True), who.shirt, 0.3, 2)
        a, b = line[0], line[-1]
        for k in (0.3, 0.62):
            x, y = lerp(a, b, k)
            c.line(curve([(x - 2, y - 5), (x + 0.5, y), (x - 1, y + 5)], 4), who.shirt.shade, 1, m)
        c.bits(None, m, [(*lerp(a, b, 0.2), 4), (*lerp(a, b, 0.75), 3)], DRY)
        c.bits(None, m, [(*lerp(a, b, 0.45), 2)])
        return m

    def face(j, x, y, ang, k):
        """살에 파묻혀 비명을 지르는 얼굴"""
        who = parts[j]
        ct, st = math.cos(ang), math.sin(ang)
        tx, ty = at(x, y)

        def h(x, y):
            return (tx + (x * ct - y * st) * k, ty + (x * st + y * ct) * k)
        c.part([h(*p) for p in ((-7.4, -2), (-5, -7), (-1, -6.6), (1.4, -8.6), (5, -6), (7, -6.4), (7.4, 0), (6, 5), (6.6, 8), (1, 7.6), (-3, 9), (-5, 5), (-7.8, 4))], RAW, 0.35, 1)
        m = c.part(ring([h(*p) for p in ((-4.4, -1), (-3.6, -5), (0, -6), (3.6, -5), (4.4, -1), (3.6, 4), (1.6, 7), (-1.6, 7), (-3.6, 4))], 4), who.skin, 0.28, 1)
        for v in (-2.2, 2.0):  # 꺼진 눈 둘
            c.fill([h(v - 1.5, -2.6), h(v + 1.3, -2.6), h(v + 1.2, -0.4), h(v - 1.2, -0.2)], "#1a0a10", m)
            c.dots([h(v, -1.4)], "#ffe06a" if swell < 0.4 else "#ff8a4a")
            c.line([h(v - 1.6, -3.4), h(v + 1.6, -3.8 if v < 0 else -3.2)], who.skin.line, 1, m)
        c.line([h(0, -0.6), h(0.4, 1)], who.skin.shade, 1, m)
        c.fill([h(-1.9, 2.2), h(1.9, 2.0), h(1.5, 5.8), h(-1.3, 6)], "#2c060c", m)
        c.dots([h(-1.2, 2.2), h(0.2, 2.2), h(1.2, 2.2)], "#e0d4b0", 1, m)
        c.dots([h(-0.4, 5.4)], "#b8a988", 1, m)
        c.line([h(-4, -5), h(-3.2, -1), h(-4, 3)], BLOOD, 1, m)
    w = 0.12 * math.sin(q) + 0.3 * swell * math.sin(i * 1.9)
    w2 = 0.14 * math.cos(q + 0.8) + 0.3 * swell * math.cos(i * 2.3)
    leg(-24, 0.3, 2, False)
    leg(-6, 2.4, 3, False)
    leg(14, 4.4, 0, False)
    # 뒤쪽에 매달린 사람과 위로 솟은 사람
    ride(2, -17, -4, -1.15 + w - 0.15 * wind, [(0.5 + w2, 0.2), (-0.7 + w, -1.0)], -0.3)
    ride(1, -6, -13, -0.18 + w2 * 0.8 - 0.3 * wind + 0.35 * fling - 0.4 * ache, [(2.3 + w, 2.9 + w2), (1.6 - w, 2.4)], 0.1)
    # 살을 뚫고 나온 뼈
    for a, n in ((-2.5, 1.0), (-2.9, 0.8), (2.6, 0.8)):
        x, y = math.sin(a), math.cos(a)
        e = (o[0] + x * 17 * big, o[1] - 4 + y * 15 * big)
        c.part([(e[0] - y * 2.4, e[1] + x * 2.4), (e[0] + x * 11 * n, e[1] + y * 11 * n), (e[0] + y * 2.4, e[1] - x * 2.4)], BONE, 0.45, 0)
    # 살덩이는 울퉁불퉁한 한 덩어리
    mass = c.part(ring([at(*p) for p in ((-24, 1), (-23, -8), (-16, -13), (-9, -20), (2, -21), (10, -17), (17, -14), (23, -5), (24, 5), (19, 14), (9, 17), (1, 15), (-8, 18), (-17, 16), (-24, 10))], 5), flesh, 0.32, 3)
    for pts in (((-6, -18), (-2, -10), (-7, -3)), ((8, -14), (10, -6), (17, -4)), ((-2, 6), (3, 9), (2, 14))):  # 힘줄과 접힌 살
        c.line(curve([at(*p) for p in pts]), flesh.line, 1, mass)
    # 서로 다른 방향으로 짓눌려 붙은 몸통들
    corpse(2, ((-13, -9), (-5, -14), (4, -14)), (5.0, 6.6, 6.0))
    corpse(3, ((20, 8), (15, 0), (9, -5)), (5.6, 7.4, 6.0), ((18, 6), (24, 10 + w * 8), (22, 17 + w * 8)))
    corpse(4, ((-22, 9), (-17, 2), (-11, -4)), (6.0, 7.6, 6.4))
    corpse(1, ((-9, 13), (-1, 13.5), (7, 12)), (6.0, 6.4, 5.4))
    # 터진 등에서 드러난 갈비뼈
    c.part([at(*p) for p in ((-24, 4), (-21, -4), (-16, -3), (-13, -7), (-9, -3), (-10, 3), (-7, 8), (-13, 9), (-17, 12), (-21, 10))], HOLE, 0.4, 0)
    for k in range(4):
        y = -2.6 + k * 3.5
        c.part(tube([at(-22.5 + k * 1.2, y + 2.0), at(-16, y - 0.6), at(-8.4 - k * 0.3, y + 0.8)], [1.0, 1.3, 1.1], 5), BONE, 0.4, 0)
    leg(-15, 3.6, 4, True)
    leg(5, 1.2, 1, True)
    leg(20, 5.4, 2, True)
    # 다리 위로 늘어진 살과 갈라진 틈. 부풀수록 빛이 진해진다
    hem = c.part([at(-22, 8), at(-18, 6), at(20, 5), at(24, 7), at(22, 14), at(18, 12), at(15, 18), at(11, 13), at(5, 15), at(1, 20), at(-2, 14), at(-8, 15), at(-12, 20), at(-15, 14), at(-20, 16)], flesh, 0.35, 0)
    c.bits(at, hem, [(-16, 10, 4), (0, 9, 4), (16, 8, 3)], DRY)
    c.bits(at, hem, [(-4, 11, 3), (10, 8, 3)])
    face(4, -6, 2, -0.4 + w * 0.3, 1.0 * big ** 0.5)
    face(3, 6, 9.5, 0.42 - w * 0.3, 1.0 * big ** 0.5)
    for k in range(7):
        a = k * 0.9 + 0.4
        x, y = at(math.sin(a) * 15, 1 + math.cos(a) * 10)
        hot = swell > 0.25 + 0.08 * k
        t = [(x, y), (x + 2, y + 2), (x + 1, y + 4), (x + 2 + math.sin(a * 3) * 3, y + 7)]
        c.line(t, "#ff6a3a" if hot else "#33080e", 2 if hot and swell > 0.7 else 1)
        if hot and swell > 0.55:
            c.dots(t[1:3], "#ffd890")
    ride(0, 13, -4, 0.55 + w * 0.7 - 0.4 * wind + 0.5 * fling - 0.25 * ache, [(1.0 + w2, 1.4 + w), (0.4 - w, 0.9)], -0.2)
    # 던지는 팔: 세 사람의 팔이 이어진 긴 팔
    s, e, e2, g, a1 = joints
    hand(c, g, a1, 5.6, pale, 0.15 if fling > 0.5 else 0.95 if wind else 0.5, 0.8 if fling > 0.5 else 0.0)
    side = side_of(s, g)
    t = c.part(tube([lerp(e2, g, -0.1), lerp(e2, g, 0.45), g], [3.8, 3.9, 3.2], 6), pale, 0.34, 2, lit=side)
    c.melt(polar(g, a1, 0.8), 2.6, pale)
    c.bits(None, t, [(*lerp(e2, g, 0.6), 3)])
    cloth = parts[1].shirt
    t = c.part(tube([lerp(e, e2, -0.05), lerp(e, e2, 0.4), lerp(e, e2, 1.05)], [4.8, 5.0, 4.3], 6), cloth, 0.34, 2, lit=side)
    c.bits(None, t, [(*lerp(e, e2, 0.6), 3)], DRY)
    c.line([lerp(e, e2, 0.35), polar(lerp(e, e2, 0.5), a1 + 1.5, 3)], cloth.line, 1, t)
    root = [polar(s, math.atan2(e[0] - s[0], e[1] - s[1]), -4), s, lerp(s, e, 0.5), lerp(s, e, 1.08)]
    t = c.part(tube(root, [6.0, 7.0, 6.6, 5.0], 6, True), dye("#94383a", False, "raw", 4), 0.32, 2, lit=side)
    n = math.hypot(e[0] - s[0], e[1] - s[1])
    ux, uy = (e[0] - s[0]) / n, (e[1] - s[1]) / n
    for v in (-2.4, 1.8):  # 벗겨진 근육 결
        c.line(curve([(s[0] - uy * v, s[1] + ux * v), (s[0] + ux * n * 0.5 - uy * v * 1.2, s[1] + uy * n * 0.5 + ux * v * 1.2), (e[0] - uy * v * 0.6, e[1] + ux * v * 0.6)]), "#4a141a", 1, t)
    for x, b, r, who in ((e, e2, 5.2, parts[0]), (e2, g, 4.4, parts[4])):  # 이음매를 움켜쥔 손
        d = math.atan2(b[0] - x[0], b[1] - x[1])
        for k in range(4):
            f = polar(x, d, -3.0 + k * 2.3)
            c.part(tube([polar(f, d + math.pi / 2, r), polar(f, d + math.pi / 2, 0), polar(polar(f, d, 0.8), d + math.pi / 2, -r * (0.1, 0.45, 0.35, -0.1)[k])], [1.5, 1.5, 1.2], 4), who.skin, 0.4, 0, lit=(0.3, -0.95))
    return c.image()
