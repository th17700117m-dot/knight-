"""거인 좀비 세 모습과 혼합 좀비. flat.py의 붓으로 평평한 색면만 써서 그린다. 뼈대와 자세는 gen_sprites.py 의 것을 그대로 쓴다."""
import math

import numpy as np

from flat import Ink, Sheet, curve, ring, tube
from pixel import ramp


def hexed(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in c)


def dye(base, far=False, spread=0.5):
    """바탕색 하나에서 네 단계를 뽑는다. far: 뒤쪽 팔다리"""
    r = np.array(ramp(base, 5, spread), float)
    r = np.array([r[0] * 0.5, r[1] * 0.92, r[2], r[3]])
    if far:
        r = r * 0.62 + np.array([4, 4, 9])
        r[3] = r[2]
    return Ink(*[hexed(c) for c in r])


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


class Plate(Sheet):
    """이미 그린 몸과 맞닿는 가장자리에만 선 한 도트를 넣는 판. 바깥 윤곽은 image()가 한 번만 두른다"""

    def part(self, polys, ink, shade=0.3, light=2, rim=True, **kw):
        old = self.a.copy()
        m = super().part(polys, ink, shade, light, False, **kw)
        if rim:
            q = np.pad(old & ~m, 1)
            self.px[m & (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])] = ink.line
        return m

    def bits(self, at, on, spots, col=BLOOD):
        """피 얼룩: 크기가 다른 네모 몇 개를 붙인 덩어리. spots: (x, y, 크기)"""
        for n, (x, y, r) in enumerate(spots):
            x, y = at(x, y) if at else (x, y)
            x, y = math.floor(x), math.floor(y)
            t = (len(spots) * 3 + r + n * 5) % 4
            for dx, dy, w, h in ((0, 0, 2, 2), (-1, -1, 2, 1), (1, 1, 2, 2), (0, 2, 1, 2), (-2, 1, 1, 1), (3, -1, 1, 1))[t % 2:(3 if r < 3 else 3 + r) + t % 2]:
                if t > 1:
                    dx, w, h = 1 - dx - w // 2, h, w
                self.tile(x + dx * r // 2, y + dy * r // 2, max(1, w * r // 2), max(1, h * r // 2), col, on)

    def melt(self, at, r, ink):
        """한 몸인 두 부위의 이음매에서 선을 지운다"""
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        x, y = self.p(at)
        near = (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 < r * r
        self.px[near & self.a & (self.px == ink.line).all(-1)] = ink.base

    def tile(self, x, y, w, h, col, on=None):
        self.fill([(x, y), (x + w - 1, y), (x + w - 1, y + h - 1), (x, y + h - 1)], col, on)


def hand(c, w, b, h, ink, spread=0.0, claw=True, fingers=4):
    """옆에서 본 큰 손. 손가락이 하나씩 갈라져 안쪽으로 굽고 엄지는 따로 떨어진다"""
    ux, uy = math.sin(b), math.cos(b)
    vx, vy = -math.cos(b), math.sin(b)  # 손바닥 쪽

    def q(f, s):
        return (w[0] + (ux * f + vx * s) * h, w[1] + (uy * f + vy * s) * h)
    far = Ink("#000000", "#000000", "#000000", "#000000")
    far.line, far.shade, far.base, far.light = ink.line, ink.shade, ink.shade, ink.base
    step = 1.36 / (fingers - 1)

    def finger(k, n, dark):
        s = -0.72 + step * k
        out = spread * (k - 1.2) * 0.3
        if claw:
            t = q(2.25 * n, s + 0.56 + out * 1.6)
            c.part([q(2.0 * n, s + 0.24 + out * 1.4), q(2.2 * n, s + 0.04 + out * 1.4), (t[0] + (ux * 0.3 + vx * 0.42) * h, t[1] + (uy * 0.3 + vy * 0.42) * h)], BONE, 0, 0)
        c.part(tube([q(0.75, s), q(1.5 * n, s - 0.04 + out), q(2.2 * n, s + 0.3 + out * 1.5)], [0.25 * h, 0.27 * h, 0.2 * h], 5), dark, 0.3, 0)
    for k in range(fingers - 1, -1, -1):
        finger(k, (1.0, 1.1, 1.04, 0.9)[k % 4], far if k == fingers - 1 else ink)
    m = c.part(ring([q(-0.35, -0.6), q(0.35, -0.86), q(1.0, -0.88), q(1.12, 0), q(1.0, 0.8), q(0.3, 0.8), q(-0.35, 0.55)], 4), ink, 0.28, 1, lit=side_of(w, q(1, 0)))
    for k in range(1, fingers):  # 손등의 마디
        c.line([q(0.78, -0.72 + step * (k - 0.5)), q(1.1, -0.72 + step * (k - 0.5))], ink.line, 1, m)
    c.part(tube([q(0.2, 0.62), q(0.75, 1.08 + spread * 0.4), q(1.2, 1.2 + spread * 0.5)], [0.3 * h, 0.27 * h, 0.17 * h], 5), ink, 0.3, 0)


# --- 거인 -------------------------------------------------------------

SKIN = {"fat": "#9f9c84", "lank": "#94383a", "mule": "#8f897a"}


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
    skin, dark = dye(SKIN[kind]), dye(SKIN[kind], True)
    pants = (dye("#46536b"), dye("#46536b", True)) if kind == "mule" else (skin, dark)
    arm(c, m, arms[1], dark, 3.0, kind, False)
    leg(c, m, 1, pants[1], kind, False)
    if kind == "mule":
        rebar(c, on)
    leg(c, m, 0, pants[0], kind, True)
    {"fat": fat, "lank": lank, "mule": mule}[kind](c, m, on, skin, sway)
    head(c, m, skin, kind, i in (8, 9))
    arm(c, m, arms[0], skin, -2.0, kind, True)
    return c.image()


def arm(c, m, ab, ink, off, kind, near):
    p, (a, b) = m.p, ab
    s = (m.shoulder[0] + off, m.shoulder[1] + 1)
    e = polar(s, a, p["uarm"])
    w = polar(e, b, p["farm"])
    (r0, r1), (q0, q1) = p["rarm"], p["rfarm"]
    hand(c, w, b, p["hand"], ink, claw=True)
    if near or math.cos(a) < 0.2:  # 살을 뚫고 나온 팔꿈치 뼈
        t = (a + b) / 2 - math.pi / 2 if math.sin(a) >= 0 else (a + b) / 2 + math.pi / 2
        n = polar(e, t, q0 * 0.7)
        c.part([polar(n, a, 2.4), polar(polar(e, t, q0 * 1.75), a, -4.5), polar(n, a, -3.2)], BONE, 0.4, 0)
    line = [polar(s, a, -r0 * 0.35), s, lerp(s, e, 0.45), e, lerp(e, w, 0.3), lerp(e, w, 0.75), w]
    k = 1.0 if kind != "lank" else 0.96
    side = side_of(s, w)
    t = c.part(tube(line, [r0 * 0.95 * k, r0 * 1.22 * k, r0 * 1.08 * k, r1 * 1.02, q0 * 1.1, q1 * 1.08, q1 * 0.9], cap=True), ink, 0.32, 2 if near else 0, lit=side)
    c.melt(polar(w, b, 1.0), q1 * 0.8, ink)

    def at(f, v):  # 팔꿈치에서 손목 쪽으로 f, 옆으로 v
        return (e[0] + math.sin(b) * f - math.cos(b) * v, e[1] + math.cos(b) * f + math.sin(b) * v)

    def up(f, v):
        return (s[0] + math.sin(a) * f - math.cos(a) * v, s[1] + math.cos(a) * f + math.sin(a) * v)
    n, f = p["uarm"], p["farm"]
    if kind == "lank":  # 근육이 갈라진 결
        for v0, v1, v2 in ((-2.6, -1.6, -0.8), (1.6, 1.8, 1.0)):
            c.line(curve([at(f * 0.02, v0), at(f * 0.4, v1), at(f * 0.9, v2)]), ink.line if v0 > 0 else ink.shade, 1, t)
        c.line(curve([up(-2, -2.5), up(n * 0.35, -0.5), up(n * 0.95, 0.5)]), ink.line, 1, t)
        c.line(curve([up(1, 2), up(n * 0.4, 2.6), up(n * 0.8, 2.4)]), ink.shade, 1, t)
        if near:
            c.fill([at(f * 0.6, -1), at(f * 0.95, -1.4), at(f * 0.95, 0.4), at(f * 0.65, 0.6)], BONE.base, t)
            c.line([at(f * 0.6, 0.8), at(f * 0.95, 0.8)], ink.line, 1, t)
        return
    if near:
        c.bits(up, t, [(n * 0.1, -3, 3), (n * 0.62, 2, 3)])
        c.bits(at, t, [(f * 0.32, -2, 3), (f * 0.8, 1, 2)])
        c.line(curve([at(f * 0.2, 3), at(f * 0.5, 0.6), at(f * 0.92, 0)]), ink.shade, 1, t)  # 힘줄
        c.line([up(n * 0.45, -r0 * 0.7), up(n * 0.72, -r0 * 0.1)], ink.line, 1, t)  # 알통 밑 주름
    else:
        c.bits(at, t, [(f * 0.4, 0, 3)], DRY)


def leg(c, m, i, ink, kind, near):
    p = m.p
    knee, foot, a = m.legs[i]
    hip = (m.hip[0] + (1.5 if near else -1.5), m.hip[1])
    (r0, r1), (q0, q1) = p["rthigh"], p["rshin"]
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
                    [r0 * 0.9, r0, r0 * 0.96, r1 * 0.98, (q0 * 1.2, q0 * 0.92), q1 * 1.12, q1 * (1.2 if boot else 0.95)], cap=True), ink, 0.3, 2 if near else 0, lit=side_of(hip, foot))

    def at(k, v):
        o, q, d = (hip, knee, k) if k < 1 else (knee, foot, k - 1)
        x, y = lerp(o, q, d)
        return (x + v, y)
    if not boot:
        c.melt(f(1, 0), q1 * 0.9, ink)
    if kind == "lank":
        for v in (-2.5, 2.0):
            c.line(curve([at(0.15, v), at(0.55, v * 1.3), at(0.92, v * 0.6)]), ink.line, 1, t)
        c.line(curve([at(1.15, -1.5), at(1.45, -1), at(1.85, -0.5)]), ink.line, 1, t)
        c.part(ring([at(1.0, r1 * 0.75 + x) if not y else (at(1.0, r1 * 0.75 + x)[0], knee[1] + y) for x, y in ((-3, 0), (0, -3), (2, 0), (0, 3))], 3), BONE if near else dye("#cdbf9a", True), 0.4, 0)
        return
    if boot:  # 찢어진 무릎과 바짓단, 주름
        x, y = at(0.94, r1 * 0.3)
        o = c.part([(x - 4, y - 3), (x + 1, y - 4), (x + 4, y - 1), (x + 3, y + 3), (x - 1, y + 2), (x - 4, y + 4)], dye(SKIN["mule"], not near), 0.4, 0)
        c.bits(None, o, [(x - 1, y - 1, 3)], BLOOD if near else DRY)
        for k, v in ((0.4, -r0 * 0.7), (0.62, -r0 * 0.5), (1.3, -q0 * 0.8)):
            c.line([at(k, v), at(k + 0.1, v + r0 * 0.62)], ink.line, 1, t)
        for k in range(5):
            x, y = lerp(knee, foot, 0.62)
            c.part([(x - 8 + k * 3.4, y - 1), (x - 4.4 + k * 3.4, y - 1), (x - 6.4 + k * 3.4, y + 3 + k % 2 * 2)], ink, 0, 0, rim=False)
    else:
        c.line([at(0.96, -r1 * 0.2), at(1.06, r1 * 0.45), at(1.0, r1 * 0.8)], ink.line, 1, t)  # 무릎 접힌 살
        c.line([at(1.62, -q1 * 0.9), at(1.68, q1 * 0.4)], ink.shade, 1, t)
    c.bits(at, t, [(0.62, r0 * 0.2, 3), (1.4, -q0 * 0.3, 3)], BLOOD if near else DRY)


def fat(c, m, on, skin, sway):
    """환자복이 찢어진 비대한 몸. 꿰맨 배와 터진 옆구리"""
    hang = 1.5 + 0.8 * math.sin(sway * 0.4)

    def low(k, f, y):
        q = on(k, f)
        return (q[0], q[1] + y)
    body = c.part(ring([on(1.12, 1), on(1.08, -8), on(0.86, -17), on(0.45, -19), on(0.08, -18), on(-0.2, -14), low(-0.26, -2, 1), low(-0.1, 12, 6 + hang), low(0.06, 20, 5 + hang), low(0.32, 23, 3 + hang), on(0.62, 18), on(0.9, 12)]), skin, 0.26, 3)
    # 처진 뱃살 접힌 선과 길게 꿰맨 자국
    c.line(curve([low(0.0, 3, 3), low(-0.04, 11, 3 + hang), low(0.08, 18, 2 + hang)]), skin.line, 1, body)
    seam = curve([on(0.72, 13), low(0.45, 17, 1), low(0.16, 17, 2 + hang)], 8)
    c.line(seam, "#5a1a20", 1, body)
    for k in range(1, len(seam) - 1, 3):
        x, y = seam[k]
        c.line([(x - 2, y + 1), (x + 2, y - 1)], "#20181c", 1, body)
    # 환자복: 등에서 엉덩이까지 덮고 앞이 사선으로 찢겼다
    cloth = dye("#7f9c9a")
    torn = [on(0.98, 7), on(0.82, 5), on(0.8, 8), on(0.64, 3), on(0.58, 6), on(0.46, -1), on(0.36, 3), on(0.26, -2), on(0.12, 2), low(-0.1, -1, 0)]
    hem = [low(-0.32, 1, 2), low(-0.3, -3, 7), low(-0.36, -5, 1), low(-0.34, -9, 8), low(-0.38, -12, 2), low(-0.34, -17, 6)]
    g = c.part([on(1.1, -1), *torn, *hem, on(-0.1, -19), *curve([on(0.08, -19.5), on(0.45, -20.5), on(0.86, -18), on(1.08, -8)], 5)], cloth, 0.24, 2)
    for a, b in (((0.8, -16), (0.62, -7)), ((0.5, -18), (0.34, -8)), ((0.16, -18), (-0.02, -9)), ((-0.1, -14), (-0.24, -10))):  # 주름
        c.line(curve([on(*a), on((a[0] + b[0]) / 2 - 0.05, (a[1] + b[1]) / 2), on(*b)]), cloth.shade, 1, g)
    c.dots([on(0.9 - (k % 5) * 0.22 - (k // 5) * 0.09, -15 + (k // 5) * 5) for k in range(15)], "#55757a", 2, g)  # 옷의 무늬
    c.bits(on, g, [(0.92, -9, 4), (0.62, -13, 5), (0.3, -5, 4), (-0.06, -13, 5)], DRY)
    c.bits(on, g, [(0.66, -11, 3), (-0.02, -11, 2)])
    # 터진 옆구리로 밀려 나온 창자
    x, y = low(0.2, 5, 1)
    c.part([(x - 6, y - 7), (x - 1, y - 9), (x + 3, y - 6), (x + 7, y - 7), (x + 6, y - 1), (x + 8, y + 4), (x + 2, y + 6), (x - 2, y + 5), (x - 7, y + 6), (x - 5, y)], MEAT, 0.3, 0)
    c.fill([(x - 4, y - 5), (x + 4, y - 5), (x + 4, y + 2), (x - 3, y + 3)], HOLE.shade)
    gut = Ink("#4a1622", "#8a3a48", "#bd6a74", "#dc9a98")
    for k, (px, py, l) in enumerate(((-2, -2, 11), (2, -2, 15), (5, -3, 9))):
        t = curve([(x + px, y + py), (x + px + 1.5, y + py + l * 0.5), (x + px - 0.5 + k, y + py + l + hang)], 5)
        o = c.part(tube(t, [1.9] * len(t), 2), gut, 0.4, 0, lit=(-0.95, -0.3))
        for j in range(2, len(t), 3):
            c.line([(t[j][0] - 2, t[j][1]), (t[j][0] + 1, t[j][1])], gut.shade, 1, o)


def lank(c, m, on, skin, sway):
    """살가죽이 벗겨진 몸. 갈비뼈와 등뼈가 드러난다"""
    for k in range(8):  # 등을 뚫고 나온 등뼈
        t = 0.02 + k * 0.135
        b = -9 - 4.6 * math.sin(max(0.0, t - 0.1) / 0.95 * math.pi) ** 0.8
        c.part([on(t - 0.05, b + 3), on(t - 0.11, b - 5.2), on(t + 0.05, b + 2)], BONE, 0.35, 0)
    body = c.part(ring([on(1.1, 3), on(1.05, -6), on(0.86, -12.5), on(0.52, -12.5), on(0.2, -9), on(-0.12, -10), on(-0.2, 0), on(-0.12, 9), on(0.18, 7.5), on(0.42, 9.5), on(0.68, 14), on(0.94, 10)]), skin, 0.3, 2)
    # 뼈가 드러난 가슴속
    c.part(ring([on(0.97, -4), on(0.82, -10), on(0.5, -10), on(0.36, -5), on(0.36, 5), on(0.52, 10), on(0.8, 10), on(0.94, 5)], 5), HOLE, 0.4, 0)
    o = c.part(ring([on(0.72, 1), on(0.72, 7), on(0.56, 7), on(0.52, 3)], 4), Ink("#3a0a10", "#8a1c22", "#c23a34", "#e8705a"), 0.35, 1)  # 심장
    c.line([on(0.74, 4), on(0.84, 3)], "#c23a34", 1)
    for k in range(5):
        t = 0.42 + k * 0.118
        w = 11 - abs(k - 2.4) * 0.9
        c.part(tube([on(t + 0.05, -w - 0.5), on(t + 0.07, -4), on(t - 0.0, 4), on(t - 0.07, w)], [1.4, 1.5, 1.3, 1.0], 5), BONE, 0.4, 0)
    for v in (-5.5, -1, 3.5):  # 배 근육
        c.line([on(0.32, v), on(0.08, v + 0.6)], skin.line, 1, body)
    for t in (0.24, 0.13):
        c.line([on(t, -7), on(t, 7)], skin.shade, 1, body)
    # 허리에 남은 옷자락
    rag = dye("#3b3946")
    x, y = m.hip
    r = c.part([on(0.08, -10.5), on(0.06, 9.5), (x + 11, y + 6), (x + 8, y + 5), (x + 7, y + 13), (x + 3, y + 7), (x, y + 15 + sway * 0.1), (x - 3, y + 8), (x - 6, y + 14), (x - 8, y + 6), (x - 11, y + 9)], rag, 0.35, 2)
    c.line([(x - 5, y), (x - 4, y + 7)], rag.line, 1, r)
    c.line([(x + 3, y), (x + 4, y + 5)], rag.line, 1, r)
    c.bits(None, r, [(x - 2, y + 2, 4), (x + 6, y - 1, 3)], DRY)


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
    c.part(ring([on(1.1, 2), on(1.06, -8), on(0.86, -16.5), on(0.5, -18), on(0.18, -15.5), on(-0.1, -13.5), on(-0.2, 0), on(-0.08, 13), on(0.2, 16.5), on(0.5, 17.5), on(0.8, 14.5), on(0.98, 9)]), skin, 0.28, 2)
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
    w = {"fat": 7.5, "lank": 4.2, "mule": 6.5}[kind]
    b = lerp(m.shoulder, n, 0.4)
    c.part(tube([b, n, h(-1.5, 3)], [w * 1.3, w, w * 0.9], 5), skin, 0.3, 0, rim=kind != "lank", lit=(-0.9, -0.43))
    if kind == "lank":
        c.line([n, h(1, 6)], skin.line, 1)
        # 뒤통수에는 근육이 남고 앞은 맨 해골
        c.part(ring(hh((-7, 0), (-6.6, -5.6), (-2, -8.8), (2, -8), (2, 4), (-3, 6), (-6, 4)), 4), skin, 0.3, 1)
        c.line(hh((-5, -5), (-3, -1), (-4, 3)), skin.line, 1)
        c.part(hh((-1, 5), (2, 6 + j * 0.5), (5.6, 5.2 + j), (6.6, 6 + j), (5.4, 9.4 + j), (1, 9.6 + j), (-2, 7)), BONE, 0.35, 0)
        if roar:
            c.fill(hh((1.4, 4), (6, 4), (5.6, 5 + j), (2, 5.6 + j)), HOLE.shade)
        f = c.part(ring(hh((-3.4, -6.4), (0, -9), (4, -8), (7, -4.6), (6.8, -0.6), (6.2, 1.6), (6.6, 4.4), (1.6, 5), (0, 2), (-3, -1)), 4), BONE, 0.24, 2)
        c.fill(hh((1.6, -3.4), (5.6, -3.4), (5.8, 0), (4, 1), (1.6, 0.2)), "#1a0810", f)
        c.dots(hh((3.4, -2.2), (4.4, -2.2), (3.4, -1.2), (4.4, -1.2)), "#ff6a30")
        c.dots(hh((4.4, -2.2)), "#ffe0a0")
        c.fill(hh((6.0, 0.4), (7, 1), (6.6, 2.4), (5.6, 2.2)), "#2a1016", f)
        for x in range(5):  # 이 사이
            c.line(hh((1.8 + x * 1.15, 3.2), (1.8 + x * 1.15, 4.6)), BONE.line, 1, f)
            c.dots(hh((1.8 + x * 1.0, 5.8 + j)), BONE.line, 1)
        c.line(hh((-2, -7), (0, -5), (-0.6, -3)), BONE.shade, 1, f)  # 금
        return
    if kind == "fat":  # 턱 밑 살
        c.part(ring(hh((-5, 5), (-4, 10), (1, 12 + j * 0.6), (6.4, 10.4 + j * 0.8), (7.2, 6 + j * 0.5), (2, 5)), 4), skin, 0.34, 0)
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


# --- 혼합 좀비 ---------------------------------------------------------

class Part:
    """덩어리에 붙은 한 사람의 옷차림. hair: (모양, 색), hat: army, riot, hood"""

    def __init__(self, skin, shirt, pants, hair=None, extra=None, hat=None, boot="#38302e", slim=False):
        self.hair, self.extra, self.hat, self.slim = hair, extra, hat, slim
        self.skin, self.shirt, self.pants, self.boot = dye(skin), dye(shirt), dye(pants), dye(boot)
        self.skin2, self.shirt2, self.pants2, self.boot2 = dye(skin, True), dye(shirt, True), dye(pants, True), dye(boot, True)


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
    flesh, pale = dye("#8a4a4c"), dye("#a09a82")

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
        c.bits(None, k, [(mid[0] + 0.5, mid[1], 2)], BLOOD if near else DRY)
        c.bits(None, t, [(*lerp(mid, foot, 0.55), 2)], BLOOD if near else DRY)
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
    hand(c, g, a1, 5.2, pale, 0.9 if fling > 0.5 else 0.0)
    side = side_of(s, g)
    t = c.part(tube([lerp(e2, g, -0.1), lerp(e2, g, 0.45), g], [3.8, 3.9, 3.2], 6), pale, 0.34, 2, lit=side)
    c.melt(polar(g, a1, 0.8), 2.6, pale)
    c.bits(None, t, [(*lerp(e2, g, 0.6), 3)])
    cloth = parts[1].shirt
    t = c.part(tube([lerp(e, e2, -0.05), lerp(e, e2, 0.4), lerp(e, e2, 1.05)], [4.8, 5.0, 4.3], 6), cloth, 0.34, 2, lit=side)
    c.bits(None, t, [(*lerp(e, e2, 0.6), 3)], DRY)
    c.line([lerp(e, e2, 0.35), polar(lerp(e, e2, 0.5), a1 + 1.5, 3)], cloth.line, 1, t)
    root = [polar(s, math.atan2(e[0] - s[0], e[1] - s[1]), -4), s, lerp(s, e, 0.5), lerp(s, e, 1.08)]
    t = c.part(tube(root, [6.0, 7.0, 6.6, 5.0], 6, True), dye("#94383a"), 0.32, 2, lit=side)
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
