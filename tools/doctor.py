"""30일 의사 세 단계. flat.py의 붓으로 평평한 색면만 써서 그린다. gen_sprites.py 가 부른다.
뼈대(Man)와 자세는 gen_sprites.py 의 것을 그대로 쓴다. 게임의 총 자리와 맞는 상자가 거기서 나온다."""
import math

import numpy as np
from PIL import Image, ImageDraw

import flat
from flat import Ink, Sheet, ring
from pixel import noise, rgb

COAT = Ink("#4c5254", "#8b9290", "#c6cac2", "#eceee6")
COAT2 = Ink("#33383c", "#5c6264", "#858b8a", "#a2a8a4")
SLACKS = Ink("#1a2028", "#313c46", "#4a5964", "#66767f")
SLACKS2 = Ink("#141920", "#242d36", "#36424c", "#465560")
BOOT = Ink("#120f10", "#251f1e", "#3d3431", "#5c4f48")
VEST = Ink("#0f110f", "#1f221e", "#30352d", "#4a5044")
SCRUB = Ink("#233c3c", "#3f6664", "#5f8f8a", "#83b0a8")
GLOVE = Ink("#26403f", "#5d8583", "#92b8b2", "#bcd8d0")
STEEL = Ink("#23262e", "#6a717d", "#a3abb6", "#dfe5ea")
GRIP = Ink("#0f1014", "#22242b", "#383b45", "#565a66")
MEAT = Ink("#2a0a12", "#5c1a22", "#8c2f34", "#b9524c")
HIDE = Ink("#2c121a", "#5c2f3a", "#8a4e56", "#b27a78")
HIDE2 = Ink("#1f0d14", "#42212b", "#643740", "#7e4c52")
BONE = Ink("#3a2c28", "#8c7a62", "#c8baa0", "#ece2c6")
BLOOD, WET = "#7c141c", "#a8222a"


# --- 붓 ----------------------------------------------------------------

class Page(Sheet):
    """작은 몸에 맞춘 종이. 안쪽 선은 이미 그린 몸과 겹치는 가장자리에만 긋는다"""

    def mask(self, *polys):
        k = 4
        im = Image.new("L", (self.w * k, self.h * k))
        d = ImageDraw.Draw(im)
        for poly in polys:
            d.polygon([(x * k, y * k) for x, y in map(self.p, poly)], fill=255)
        return np.array(im).reshape(self.h, k, self.w, k).mean((1, 3)) >= 120

    def lay(self, m, ink, dark=None, light=None, seam=True):
        """덩어리 하나를 색면으로 깐다. dark, light는 그 안의 그림자와 밝은 면"""
        self.px[m] = ink.base
        if dark is not None:
            self.px[m & dark] = ink.shade
        if light is not None:
            self.px[m & light] = ink.light
        if seam:
            p, q = np.pad(m, 1), np.pad(self.a & ~m, 1)
            out = np.zeros_like(m)
            for y, x in ((0, 1), (2, 1), (1, 0), (1, 2)):
                s = (slice(y, y + self.h), slice(x, x + self.w))
                out |= q[s] & ~p[s]
            self.px[m & out] = ink.line
        self.a |= m
        return m

    def shape(self, poly, ink, dark=(), light=(), seam=True):
        """윤곽 하나와 그 안의 그림자 면들, 밝은 면들"""
        return self.lay(self.mask(poly), ink, self.mask(*dark) if dark else None, self.mask(*light) if light else None, seam)

    def limb(self, pts, widths, ink, dark=0.36, light=1, n=7, seam=True, cap=True):
        """관절에서 끊기지 않는 팔다리 한 덩어리. 그림자는 빛 반대쪽을 따라가는 띠 하나다"""
        rows = flat.curve([(*p, w) for p, w in zip(pts, widths)], n)
        way = []
        for i in range(len(rows)):
            q, r = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 1)]
            d = max(1e-6, math.hypot(r[0] - q[0], r[1] - q[1]))
            way.append((-(r[1] - q[1]) / d, (r[0] - q[0]) / d))
        dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
        s = 1 if -dy * -0.5 + dx * -0.86 > 0 else -1  # 빛이 닿는 쪽

        def strip(lo, hi):
            a = [(x + s * u * w * lo, y + s * v * w * lo) for (x, y, w), (u, v) in zip(rows, way)]
            b = [(x + s * u * w * hi, y + s * v * w * hi) for (x, y, w), (u, v) in zip(rows, way)]
            return [[a[i], a[i + 1], b[i + 1], b[i]] for i in range(len(a) - 1)]
        balls = [disc(x, y, w) for x, y, w in ([rows[0], rows[-1]] if cap else [])] + [disc(x, y, w * 0.98) for x, y, w in rows[1:-1:2]]
        m = self.mask(*strip(-1, 1), *balls)
        lit = None
        if light:
            u, v = (sum(w[k] for w in way) / len(way) * s for k in (0, 1))
            lit = m & ~shift(m, round(-u * light), round(-v * light))
        return self.lay(m, ink, self.mask(*strip(-1.3, -1 + 2 * dark)) if dark else None, lit, seam)

    def stamp(self, rows, colors, at):
        """글자로 찍은 도트 그림. at: 왼쪽 위 도트의 자리"""
        x0, y0 = [int(math.floor(v)) for v in self.p(at)]
        for j, row in enumerate(rows):
            for i, k in enumerate(row):
                x, y = x0 + i, y0 + j
                if k != "." and 0 <= x < self.w and 0 <= y < self.h:
                    self.px[y, x] = rgb(colors[k])
                    self.a[y, x] = True

    def spatter(self, m, spots, seed, col=(BLOOD, WET)):
        """네모난 덩어리로 튄 피. (x, y, 크기)"""
        for n, (x, y, r) in enumerate(spots):
            self.fill([(x - r, y - r * 0.6), (x + r * 0.7, y - r * 0.8), (x + r, y + r * 0.5), (x - r * 0.5, y + r)], col[0], m)
            for k in range(int(r * 2) + 1):
                a, q = float(noise(k, n, seed)) * math.tau, r * (0.9 + 0.8 * float(noise(k, n, seed + 1)))
                self.dots([(x + math.cos(a) * q, y + math.sin(a) * q)], col[k % 3 == 0], 1, m)


def disc(x, y, r, n=10):
    return [(x + math.cos(i / n * math.tau) * r, y + math.sin(i / n * math.tau) * r) for i in range(n)]


def shift(m, dx, dy):
    """덩어리를 (dx, dy)만큼 옮긴 것"""
    p = np.pad(m, 6)
    h, w = m.shape
    return p[6 - dy:6 - dy + h, 6 - dx:6 - dx + w]


def polar(p, a, r):
    """a=0 이면 아래, 양수면 앞(오른쪽)"""
    return (p[0] + math.sin(a) * r, p[1] + math.cos(a) * r)


def mid(a, b, k=0.5):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def shoe(c, ankle, a, ink, k=1.0):
    """목이 있는 신발. 밑창은 어두운 한 줄"""
    t = min(0.0, a) * 0.6
    u, v = math.cos(t), -math.sin(t)

    def q(x, y):
        x, y = x * k, y * k
        return (ankle[0] + x * u - y * v, ankle[1] + x * v + y * u)
    m = c.shape([q(-2.5, -4.6), q(2.1, -4.6), q(2.4, -1.6), q(5.2, -0.6), q(5.9, 1.9), q(-2.8, 1.9)], ink, light=[[q(-2.5, -4.6), q(2.1, -4.6), q(2.1, -3.6), q(-2.5, -3.6)], [q(2.2, -1.6), q(5.2, -0.8), q(5.2, 0.1), q(2.2, -0.6)]])
    c.fill([q(-3, 0.95), q(6.2, 0.95), q(6.2, 2.2), q(-3, 2.2)], "#0d0b0c", m)


def claw(c, w, b, h, ink, spread=0.0, nail=1.0, fingers=4, bend=0.42, bone=BONE):
    """옆에서 본 발톱 손. 손가락은 저마다 한 덩어리이고 안쪽으로 굽는다"""
    side = b + math.pi / 2  # 손등 쪽

    def at(f, s):
        return polar(polar(w, b, h * f), side, h * s)
    roots = np.linspace(-0.42, 0.62, fingers)
    order = list(range(fingers))[::-1]
    for i in order:
        s = roots[i]
        a = b + 0.2 * s + (spread + (0.3 if h > 9 else 0.0)) * (s + 0.1)
        p0 = at(0.62, s * 0.8)
        long = h * (1.0 + 0.16 * math.sin((i + 0.6) / fingers * math.pi))
        p1 = polar(p0, a + 0.22, long * 0.62)
        p2 = polar(p1, a - bend, long * 0.52)
        p3 = polar(p2, a - bend * 2.2, long * 0.34)
        tip = polar(p3, a - bend * 2.9, h * 0.72 * nail)
        r = h * (0.2 if fingers > 3 else 0.25)
        u = polar((0, 0), a - bend * 2.4 + math.pi / 2, r * 0.95)
        c.shape([(p3[0] + u[0], p3[1] + u[1]), tip, (p3[0] - u[0], p3[1] - u[1]), polar(p3, a - bend * 2.4 + math.pi, r)], bone,
                dark=[[p3, tip, (p3[0] - u[0], p3[1] - u[1])]])
        c.limb([p0, p1, p2, p3], [r * 1.1, r * 1.15, r, r * 0.8], ink, 0.34, 1 if h > 4 else 0, 5)
    c.shape(ring([at(-0.25, -0.42), at(0.35, -0.62), at(0.85, -0.5), at(0.95, 0.1), at(0.82, 0.66), at(0.3, 0.6), at(-0.25, 0.4)], 4), ink,
            dark=[[at(-0.3, -0.7), at(1.1, -0.7), at(1.1, -0.2), at(-0.3, -0.1)]])
    t0 = at(0.2, -0.5)  # 엄지
    t1 = polar(t0, b - 0.75, h * 0.5)
    t2 = polar(t1, b - 0.2, h * 0.36)
    c.shape([polar(t2, b - 0.1 + math.pi / 2, h * 0.16), polar(t2, b + 0.15, h * 0.55 * nail), polar(t2, b - 0.1 - math.pi / 2, h * 0.16)], bone)
    c.limb([t0, t1, t2], [h * 0.26, h * 0.21, h * 0.16], ink, 0.34, 0, 5)


# --- 1단계: 의사 ----------------------------------------------------------

FACE = {"H": "#c4c4c6", "h": "#94949a", "d": "#5e5f69", "D": "#3a3b45", "S": "#e2bfa4", "s": "#c79b82", "k": "#936655", "K": "#5e3c38",
        "o": "#14141a", "W": "#f4fbfa", "w": "#a9c6cc", "g": "#6d8f9a", "M": "#a9d0ca", "m": "#76a8a4", "n": "#47716f", "b": "#8c1a22"}
# 뒤로 빗어 넘긴 잿빛 머리, 둥근 안경, 턱에 내린 수술 마스크. 입은 굳게 다물었다
HEAD1 = [
    "...HHHHHh....",
    ".HHHhhhhHh...",
    "HHhhHHhhhSS..",
    "HhhhhhhdsSSs.",
    "hhHhhhdssSSs.",
    "hhhhhdssKKKK.",
    "dhhdDooooWWo.",
    "dhhkSssoWwgoS",
    "Dhhkssksooo.S",
    ".DdskksssssSs",
    "..DskMsKKKKs.",
    "...kkmMMMMm..",
    "....knmmmMn..",
    ".....knnnn...",
]


def coat(c, m, back, sway):
    """어깨에서 자락까지 한 덩어리인 가운. 앞이 벌어져 조끼가 보인다"""
    (x, y), s, n = m.hip, m.shoulder, m.neck
    rear, front = min(m.legs[0][0][0], m.legs[1][0][0], x), max(m.legs[0][0][0], m.legs[1][0][0], x)
    hem = y + 15.0
    b, f = x - 6.0 + (rear - x) * 0.6 - back * 5 + sway, x + 5.0 + (front - x) * 0.35
    low, end = hem - back * 4, x + 1.6 + (f - x) * 0.25
    body = [(n[0] - 2.2, n[1] - 0.4), (s[0] - 4.8, s[1] - 1.4), (s[0] - 6.2, s[1] + 1.6), (mid(s, m.hip)[0] - 5.9, mid(s, m.hip)[1]), (x - 5.4, y - 3), (x - 5.9, y + 1), (b, low),
            (mid((b, low), (end, hem))[0], hem - back * 1.6), (end, hem), (x + 2.4, y + 1), (x + 1.6, y - 4), (s[0] + 0.8, s[1] + 5), (n[0] + 1.8, n[1] + 1.6)]
    k = c.shape(body, COAT, dark=[
        [(x + 0.2, y - 2), (x + 3, y - 2), (end + 1, hem + 1), (end - 2.6, hem + 1)],  # 앞자락 안쪽
        [(x - 3.8, y + 2), (x - 2.4, y + 2), (mid((b, 0), (end, 0), 0.52)[0], hem + 1), (mid((b, 0), (end, 0), 0.2)[0], hem + 1)],  # 주름 한 갈래
        [(s[0] - 1.6, s[1] + 5), (s[0] + 1.4, s[1] + 5), (x + 2.2, y - 2), (x - 0.4, y - 2)],
    ], light=[[(s[0] - 5, s[1] - 2), (s[0] - 1.5, s[1] - 2), (s[0] - 2.6, s[1] + 1.4), (s[0] - 5.6, s[1] + 2.6), (x - 4.4, y - 4), (x - 6.4, y - 3), (s[0] - 7, s[1] + 2)]])
    c.line([(x - 5.4, y - 1), (x + 1.2, y - 0.6)], COAT.shade, 1, k)  # 허리 솔기
    c.line([(x - 3.6, y + 3.4), (x - 0.6, y + 3.6)], COAT.line, 1, k)  # 주머니
    # 옆구리로 흘러내린 피와 자락에 튄 피
    p = (s[0] - 3.4, s[1] + 4.6)
    c.spatter(k, [(p[0], p[1] + 1.4, 2.4), (p[0] + 1.4, p[1] + 5, 1.2)], 21)
    for u, n0, n1 in ((-1.4, 2, 7), (0.6, 3, 10), (1.6, 5, 8)):
        c.line([(p[0] + u, p[1] + n0), (p[0] + u, p[1] + n1)], BLOOD, 1, k)
    for t, u, r in ((0.1, 1.2, 2), (0.34, 3.6, 1), (0.42, 0.8, 2), (0.68, 2.6, 1), (0.82, 1.0, 1), (0.2, 5.0, 1), (0.6, 5.6, 2)):
        e = mid((b, low), (end, hem), t)
        c.dots([(e[0] + 0.6, e[1] - u - 1)], BLOOD if r > 1 else WET, r, k)
    return k


def doctor_cell(G, legs, lean, back, sway):
    c = Page(72, 72, 36, 69)
    m = G.Man(None, G.plan(), legs, lean, 0)
    (x, y), s, n = m.hip, m.shoulder, m.neck
    front = max(m.legs[0][0][0], m.legs[1][0][0], x)
    rear = min(m.legs[0][0][0], m.legs[1][0][0], x)
    f, b = x + 5.0 + (front - x) * 0.35, x - 5.0 + (rear - x) * 0.6 - back * 5 + sway
    # 먼 쪽 자락
    c.shape([(x - 4, y - 3), (x + 5, y - 3), (f + 0.4, y + 12.6), (x, y + 13.6), (b + 1, y + 13.4 - back * 4)], COAT2, dark=[[(x - 6, y + 2), (x + 2, y + 2), (x + 1, y + 15), (b, y + 15)]])
    for i, ink in ((1, SLACKS2), (0, SLACKS)):
        knee, ankle, a = m.legs[i]
        shoe(c, ankle, a, BOOT)
        c.limb([(x + (0.6 if i == 0 else -0.6), y), knee, mid(knee, ankle, 0.82)], [3.7, 2.9, 2.2], ink, 0.4, 1 if i == 0 else 0)
        c.line([(knee[0] - 1, knee[1] + 1), (knee[0] + 1, knee[1] + 1.4)], ink.line, 1)
    # 조끼와 수술복이 드러난 앞쪽
    c.shape([(s[0] - 2, s[1] - 1.4), (s[0] + 3.6, s[1] - 0.6), (s[0] + 5.8, s[1] + 2.6), (x + 5.2, y - 5), (x + 4.8, y + 1.6), (x - 2, y + 1.6)], SCRUB, dark=[[(x - 2, y - 2), (x + 7, y - 2), (x + 7, y + 3), (x - 2, y + 3)]])
    v = c.shape([(s[0] - 1, s[1] + 2.2), (s[0] + 5.2, s[1] + 1.4), (s[0] + 6.8, s[1] + 4), (x + 6.4, y - 3.4), (x - 1, y - 3)], VEST, dark=[[(x - 1, y - 7), (x + 8, y - 7), (x + 8, y - 2), (x - 1, y - 2)]],
                light=[[(s[0] + 3, s[1] + 1), (s[0] + 7, s[1] + 1), (s[0] + 7, s[1] + 3), (s[0] + 3, s[1] + 2.4)]])
    for k in (0, 1):  # 탄창 주머니
        q = (x + 1.6 + k * 2.6, y - 8.6)
        c.fill([q, (q[0] + 2, q[1]), (q[0] + 2, q[1] + 4), (q[0], q[1] + 4)], "#4a5044", v)
        c.line([(q[0], q[1] + 1.2), (q[0] + 1.4, q[1] + 1.2)], "#1f221e", 1, v)
    coat(c, m, back, sway)
    # 목과 깃, 청진기
    c.shape([(n[0] - 1.8, n[1] - 3.4), (n[0] + 2.2, n[1] - 3.4), (n[0] + 2.4, n[1] + 1.2), (n[0] - 1.6, n[1] + 0.8)], Ink("#4a2c2a", "#936655", "#936655", "#936655"), seam=False)
    g = c.shape([(n[0] - 2.8, n[1] - 1.0), (n[0] - 0.6, n[1] - 0.2), (n[0] + 2.4, n[1] + 0.8), (s[0] + 3.0, s[1] + 3.8), (s[0] + 0.4, s[1] + 3.0), (s[0] - 2.6, s[1] + 0.2)], COAT, light=[[(n[0] - 4, n[1] - 2), (n[0] + 4, n[1]), (s[0] + 4, s[1] + 2.4), (s[0] - 3, s[1] + 0.4)]])
    c.line([(n[0] + 1.8, n[1] + 1.4), (s[0] + 3.4, s[1] + 4.4), (s[0] + 3.2, s[1] + 6.6)], "#14161a", 1)
    c.dots([(s[0] + 3, s[1] + 7)], "#c8ced6", 2)
    k = m.skull
    c.stamp(HEAD1, FACE, (k[0] - 5.6, k[1] - 6.8))
    return c.image(), m.hit()


def ball_cell(k):
    """몸을 말고 구르는 칸. k는 네 번에 한 바퀴"""
    c = Page(72, 72, 36, 69)
    a = k * math.pi / 2

    def at(x, y):
        return (x * math.cos(a) - y * math.sin(a), -13 + x * math.sin(a) + y * math.cos(a))

    def ats(*p):
        return [at(*q) for q in p]
    c.shape(ats((-7, -7), (-3, 8), (-8, 10), (-11.5, 4), (-11, -3)), COAT2)  # 따라 감기는 자락
    c.shape(ats((-2, 7.6), (3, 8.2), (6.4, 9.6), (6.4, 12), (-2.4, 12)), BOOT)
    c.limb(ats((-6, 3), (6, 6), (1, 9.4)), [4.2, 3.6, 2.6], SLACKS, 0.36, 1)
    c.shape(ring(ats((5, -8.6), (9.4, -8.6), (12, -5), (11.6, -1), (8, 1), (4.6, -1.6)), 4), Ink("#4a2c2a", "#936655", "#c79b82", "#e2bfa4"))
    c.shape(ats((3.6, -5), (4, -9), (8, -10.4), (11, -8.4), (8, -6.4), (6.6, -1.6), (4.6, -1.6)), Ink("#2c2d36", "#5e5f69", "#94949a", "#c4c4c6"), light=[ats((5, -11), (11, -10), (10, -8.4), (5, -8.8))])
    c.dots(ats((10.4, -4.4), (11, -4.4)), "#f4fbfa")
    c.dots(ats((9.4, -4.4), (10.4, -3.2)), "#14141a")
    m = c.shape(ring(ats((-11, 1), (-10.4, -6), (-5, -11), (2, -13), (6, -9), (5, -4), (0, 1), (-5, 5), (-9, 5)), 4), COAT, dark=[ats((-12, 3), (-6, -1), (0, -3), (6, -6), (6, 1), (-6, 7))])
    c.spatter(m, [(*at(-5, -4), 1.8), (*at(0, -9), 1.0)], 3)
    c.limb(ats((1, -7), (5, 1), (9, 4)), [2.7, 2.4, 1.9], COAT, 0.36, 1)
    c.shape(disc(*at(9.6, 4.6), 2.0), GLOVE)
    return c.image()


def doctor(G):
    W = G.WALK
    cells = []
    for i in range(W + 1):
        still = i == W
        sway = 0.0 if still else 0.9 * math.sin(i / W * math.tau * 2 - 0.9)
        cells.append((G.STAND, 0.04, 0.12, 0.9 * math.sin(-0.9)) if still else (G.walk(i * 8 / W, 0.6, 0.9), 0.1, 0.35, sway))
    made = [doctor_cell(G, *q) for q in cells]
    G.HIT["final1"] = [[h for _, h in made]]
    G.SETS["final1"] = {"walk": W, "gaits": 1, "cycles": [58.0], "stand": W, "roll": W + 1, "rolls": 16, "lie": W}
    G.sheet([[im for im, _ in made] + [ball_cell(k / 4) for k in range(16)]], "final1.png")


def sleeves(steps):
    """총을 든 의사의 팔. gen_sprites.limbs 의 네 줄(위팔 테두리, 아래팔 테두리, 위팔, 아래팔)과 같은 차례다"""
    full, bare = [[], []], [[], []]
    for i in range(steps):
        a = math.radians(i * 5)
        e = (math.cos(a) * 9.5, math.sin(a) * 9.5)
        for k in range(2):
            c = Page(32, 32, 16, 16)
            if k == 0:
                c.limb([(0, 0), e], [2.8, 2.3], COAT, 0.36, 1)
            else:
                c.limb([(0, 0), mid((0, 0), e, 0.84)], [2.3, 2.0], COAT, 0.36, 1)
                c.shape(disc(*e, 2.1), GLOVE, dark=[[(e[0] - 3, e[1] + 0.4), (e[0] + 3, e[1] + 0.4), (e[0] + 3, e[1] + 3), (e[0] - 3, e[1] + 3)]])
            full[k].append(c.image("#0e0c14"))
            bare[k].append(Image.fromarray(np.dstack([c.px, (c.a * 255).astype(np.uint8)]), "RGBA"))
    return full + bare


# --- 2단계: 정확히 반 --------------------------------------------------------

FACE2 = {**FACE, "R": "#b27a78", "r": "#8a4e56", "q": "#5c2f3a", "Q": "#2c121a", "B": "#ece2c6", "v": "#c8baa0", "F": "#ff3a22", "Y": "#ffd890", "x": "#5c0f18", "X": "#a8222a", "u": "#8c2f34"}
# 왼쪽은 살이 벗겨져 이가 드러난 괴물, 오른쪽은 안경을 쓴 의사
HEAD2 = [
    "..B..............",
    "..vB.............",
    "...vBqq.HHHh.....",
    "..qRvrrQhhHHh....",
    ".qRRrrrQxhhhHSS..",
    ".rRrruurQhhhsSSs.",
    "qRrruXurxhhdssSs.",
    "rrrquurQXhdsKKKKs",
    "rrQQQQrrQxoooWWos",
    "rqQFFYQrxQsoWwwoS",
    "rrQQFFQqQXsoWwgoSS",
    "qrrQQQruxQssooos.S",
    ".qrruruqQxsskssss",
    ".qBvBvBQxXssKKKk.",
    "..QvQvQvQxskkss..",
    "..qBuBuBxQsssss..",
    "...qqrrqQxkkk....",
]


def saw(c, hand, d):
    """절단용 톱: 쇠 손잡이, 두꺼운 등, 굵은 톱니"""
    n, e = polar(hand, d + 1.0, 3), polar(hand, d + 1.1, 25)
    ux, uy = (e[0] - n[0]) / 22, (e[1] - n[1]) / 22
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy

    def at(u, v):
        return n[0] + ux * u + vx * v, n[1] + uy * u + vy * v
    for k in range(6):
        c.shape([at(1 + k * 3.6, 2.8), at(4.2 + k * 3.6, 2.8), at(2 + k * 3.6, 5.8)], STEEL, seam=False)
    m = c.shape([at(-1, -2), at(22, -2), at(23.4, 0.4), at(21.4, 3.4), at(-1, 3.8)], STEEL, dark=[[at(-1, 1.6), at(23, 1.6), at(23, 4.4), at(-1, 4.4)]], light=[[at(-2, -3), at(24, -3), at(24, -1.0), at(-2, -1.0)]])
    for u, w in ((7, 2.4), (15.5, 3.2)):  # 날에 말라붙은 피
        c.fill([at(u - w, 5), at(u - w * 0.5, 0.2), at(u + w * 0.6, -0.8), at(u + w, 5)], BLOOD, m)
        c.dots([at(u, 1.4), at(u + 1, 2.4)], WET, 1, m)
    c.dots([at(2, 0), at(20, 0)], STEEL.line, 1, m)
    c.limb([at(-6, -0.6), at(0.4, 0.8)], [2, 2], GRIP, 0.36, 1)


def torn_arm(c, s, a, b, up, fore, ws, ink, hand, fingers=4):
    """부풀어 오른 괴물 팔: 어깨에서 손목까지 한 덩어리. 살이 갈라져 근육이 보이고 팔꿈치에서 뼈가 나온다"""
    e = polar(s, a, up)
    while math.cos(b) > 0 and e[1] + math.cos(b) * (fore + hand * 2.9) > -1:  # 손이 바닥을 뚫지 않게
        b += 0.04 if b > -0.1 else -0.04
    w = polar(e, b, fore)
    side = 1 if math.sin(b - a) >= 0 else -1
    tip = polar(polar(e, a, ws[2] * 0.7), a - side * 1.0, ws[2] * 2.0)
    u = polar((0, 0), a - side * 1.0 + math.pi / 2, ws[2] * 0.5)
    k = polar(e, a - side * 1.0, ws[2] * 0.3)
    claw(c, w, b, hand, ink, 0.14, 1.0, fingers)
    c.shape([(k[0] + u[0], k[1] + u[1]), tip, (k[0] - u[0], k[1] - u[1])], BONE, dark=[[k, tip, (k[0] - u[0], k[1] - u[1])]])
    m = c.limb([s, mid(s, e), e, mid(e, w, 0.36), mid(e, w, 0.75), w], ws, ink, 0.34, 1)
    # 살가죽이 벗겨진 자리: 가장자리는 톱니로 찢기고 속은 근육 결이다
    for p, q, r, f0, f1, v0, v1 in ((e, w, ws[3], 0.06, 0.8, -0.5, 0.45),):
        long, d = math.hypot(q[0] - p[0], q[1] - p[1]), math.atan2(q[1] - p[1], q[0] - p[0])
        ux, uy = math.cos(d), math.sin(d)
        z = 1 if ux > 0 else -1  # 빛 받는 쪽이 늘 위로 오게

        def at(f, v):
            return (p[0] + ux * f * long - uy * v * r * z, p[1] + uy * f * long + ux * v * r * z)

        def edge(k):
            top = [at(f0 + (f1 - f0) * i / 6, v0 + (0.32 if i % 2 else 0) + 0.5 * abs(i / 6 - 0.5) + k) for i in range(7)]
            low = [at(f0 + (f1 - f0) * i / 6, v1 - (0.3 if i % 2 == 0 else 0) - 0.4 * abs(i / 6 - 0.4) - k) for i in range(7)]
            return top + low[::-1]
        c.fill(edge(-1.0 / r), MEAT.line, m)
        o = c.mask(edge(0.4 / r)) & m
        c.px[o] = MEAT.base
        c.line([at(f0, 0.12), at(f1, 0.0)], MEAT.shade, 1, o)
        if r > 7:
            c.line([at(f0 + 0.06, -0.2), at(f1 - 0.1, -0.24)], MEAT.light, 1, o)
            c.line([at(f0 + 0.1, 0.3), at(f1 - 0.2, 0.22)], MEAT.shade, 1, o)
    return m


def half_cell(G, legs, a, b, lean):
    c = Page(*HALF, *HALF_FOOT)
    m = G.Man(None, G.plan(1.22, chest=8.6, waist=6.2), legs, lean, 0.05)
    (x, y), s, n = m.hip, m.shoulder, m.neck
    torn_arm(c, (s[0] - 3, s[1] + 1), *b, 17, 19, [5.4, 5.8, 5.2, 6.4, 5.6, 4.4], HIDE, 6.8, 3)
    # 먼 쪽은 괴물 다리, 가까운 쪽은 사람 다리
    knee, ankle, t = m.legs[1]
    foot(c, ankle, t, HIDE2, 1.0)
    k = c.limb([(x - 1.6, y), mid((x - 1, y), knee, 0.6), knee, mid(knee, ankle, 0.4), ankle], [5.6, 5.0, 3.9, 3.8, 2.3], HIDE2, 0.36, 0)
    c.spatter(k, [(*mid((x, y), knee, 0.6), 1.8), (*mid(knee, ankle, 0.4), 1.6)], 5, (hexed(MEAT.base), hexed(MEAT.light)))
    knee, ankle, t = m.legs[0]
    shoe(c, ankle, t, BOOT, 1.2)
    c.limb([(x + 0.8, y), knee, mid(knee, ankle, 0.8)], [4.6, 3.5, 2.7], SLACKS, 0.4, 1)
    c.line([(knee[0] - 1.4, knee[1] + 1), (knee[0] + 1.6, knee[1] + 1.6)], SLACKS.line, 1)
    # 앞쪽 반: 조끼 위에 걸친 가운
    c.shape([(s[0] - 2, s[1] - 2), (s[0] + 4.6, s[1] - 0.6), (s[0] + 7.6, s[1] + 4), (x + 6.8, y - 6), (x + 6, y + 2), (x - 2, y + 2)], SCRUB, dark=[[(x - 2, y - 3), (x + 8, y - 3), (x + 8, y + 3), (x - 2, y + 3)]])
    v = c.shape([(s[0], s[1] + 2.6), (s[0] + 6.6, s[1] + 2), (s[0] + 8.6, s[1] + 5), (x + 7.8, y - 4), (x, y - 3.6)], VEST, dark=[[(x - 1, y - 8), (x + 9, y - 8), (x + 9, y - 2), (x - 1, y - 2)]])
    for q in ((x + 3.2, y - 10), (x + 5.8, y - 9.8)):
        c.fill([q, (q[0] + 2, q[1]), (q[0] + 2, q[1] + 4.6), (q[0], q[1] + 4.6)], "#4a5044", v)
    hem = y + 15
    kx = m.legs[0][0][0]
    w = c.shape([(s[0] - 1, s[1] - 3.4), (n[0] + 2, n[1] + 0.6), (s[0] + 4.4, s[1] + 0.6), (s[0] + 3.0, s[1] + 6), (x + 3.4, y - 4), (x + 5.6, y + 1), (kx + 3.6, hem - 1), (kx + 0.8, hem - 3.4), (kx - 0.6, hem + 1.4), (x - 0.4, hem - 3.4), (x - 1.6, y + 4), (x - 2, y - 6)], COAT,
                dark=[[(x - 2, y + 2), (x + 1.4, y + 2), (kx + 0.4, hem + 2), (x - 2, hem + 2)], [(s[0] + 1.6, s[1] + 5), (s[0] + 4, s[1] + 5), (x + 4, y - 3), (x + 1.8, y - 3)]])
    c.spatter(w, [(x + 1.8, y + 5, 1.8), (kx + 1.6, hem - 5, 1.2)], 7)
    # 뒤쪽 반: 가운을 찢고 부풀어 오른 살덩이
    lump = ring([(s[0] + 0.4, s[1] - 4.4), (s[0] - 6, s[1] - 6), (s[0] - 12, s[1] - 1), (mid(s, m.hip)[0] - 12.6, mid(s, m.hip)[1] - 1), (x - 10.4, y - 3), (x - 5, y + 3.6), (x - 0.4, y + 3), (x + 0.6, y - 5), (mid(s, m.hip)[0] + 1.0, mid(s, m.hip)[1])], 5)
    for q, l, t in ((0.0, 9, 2.62), (0.24, 10, 2.36), (0.48, 9, 2.12), (0.72, 7.5, 1.9)):  # 등을 뚫고 나온 뼈
        o = (mid(s, m.hip, q)[0] - 9.4, mid(s, m.hip, q)[1] - 1)
        e = polar(o, -t, l)
        u = polar((0, 0), -t + math.pi / 2, 2.0)
        c.shape([(o[0] + u[0], o[1] + u[1]), e, (o[0] - u[0], o[1] - u[1])], BONE, dark=[[o, e, (o[0] + u[0], o[1] + u[1])]])
    top, low = (s[0] + 0.4, s[1] - 4.4), (x + 0.2, y + 3)
    h = c.shape(lump, HIDE, dark=[[(x - 14, y - 6), (x - 7, y - 5), (x + 3, y - 7), (x + 3, y + 6), (x - 14, y + 6)]],
                light=[[(s[0] - 13, s[1] + 2), (s[0] - 7, s[1] - 7), (s[0] - 1, s[1] - 7), (s[0] - 2, s[1] - 4.4), (s[0] - 6.4, s[1] - 4), (s[0] - 10.6, s[1] + 1.4)]])
    o = mid(s, m.hip, 0.5)
    hole = [(o[0] - 8.6, o[1] - 5), (o[0] - 4, o[1] - 7), (o[0] - 0.6, o[1] - 5), (o[0] - 0.4, o[1] + 5), (o[0] - 4, o[1] + 7.4), (o[0] - 7.8, o[1] + 4)]
    c.fill(hole, MEAT.line, h)
    c.fill([(p[0] + (o[0] - 4 - p[0]) * 0.22, p[1] + (o[1] - p[1]) * 0.16) for p in hole], MEAT.shade, h)
    for k in range(4):  # 드러난 갈비뼈
        yy = o[1] - 4.6 + k * 3.1
        c.line([(o[0] - 7.6 + abs(k - 1.5) * 0.5, yy), (o[0] - 4, yy + 1.0), (o[0] - 0.8, yy + 0.6)], "#ece2c6", 1, h)
        c.line([(o[0] - 7.0 + abs(k - 1.5) * 0.5, yy + 1), (o[0] - 4, yy + 2.0), (o[0] - 1.6, yy + 1.6)], "#8c7a62", 1, h)
    c.spatter(h, [(s[0] - 5, s[1] - 1.8, 1.8), (x - 6, y - 0.6, 1.8)], 11, (hexed(MEAT.base), hexed(MEAT.light)))
    for k in range(8):  # 갈라진 금: 살이 가운을 물고 뻗는다
        q = mid(top, low, k / 7)
        q = (q[0] + (0.8 if k % 2 else -0.4), q[1])
        c.dots([(q[0] - 1, q[1] - 1)], "#2a0a12", 2)
        c.dots([(q[0] - 1, q[1] + 1), (q[0], q[1] + 1)], "#5c1a22", 1)
        if k % 2:
            c.line([q, (q[0] + 2.4 + (k * 5 % 3), q[1] + (1 if k % 4 == 1 else -1))], "#a8222a", 1)
    k = m.skull
    c.shape([(n[0] - 3.4, n[1] - 4), (n[0] + 2.8, n[1] - 4), (n[0] + 3, n[1] + 1.4), (n[0] - 3.8, n[1] + 1.4)], Ink("#4a2c2a", "#5c2f3a", "#936655", "#936655"), dark=[[(n[0] - 5, n[1] - 5), (n[0] + 0.2, n[1] - 5), (n[0] + 0.2, n[1] + 2), (n[0] - 5, n[1] + 2)]], seam=False)
    c.stamp(HEAD2, FACE2, (k[0] - 7.6, k[1] - 9.4))
    # 톱을 쥔 사람 팔
    q = (s[0] + 1, s[1] + 1)
    e = polar(q, a[0], 9.5 * 1.22)
    w = polar(e, a[1], 9.5 * 1.22)
    t = polar(w, a[1], 1.6)
    c.limb([q, mid(q, e), e, w], [3.6, 3.1, 2.8, 2.3], COAT, 0.36, 1, 6)
    saw(c, t, a[1])
    g = c.limb([w, polar(w, a[1], 3)], [2.3, 2.4], GLOVE, 0.4, 0)
    for r in (-0.6, 0.6):
        f = polar(polar(w, a[1], 2.4), a[1] + math.pi / 2, r * 1.6)
        c.line([f, polar(f, a[1], 2.4)], GLOVE.line, 1, g)
    return c.image(), m.hit(1.0)


def hexed(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def foot(c, ankle, a, ink, k=1.0, bone=BONE):
    """맨발: 뒤꿈치와 발가락 셋"""
    t = min(0.0, a) * 0.6
    u, v = math.cos(t), -math.sin(t)

    def q(x, y):
        x, y = x * k, y * k
        return (ankle[0] + x * u - y * v, min(ankle[1] + x * v + y * u, 0.8))  # 발끝이 바닥을 뚫지 않게
    for i in range(3):
        x = 7.2 - i * 1.7
        c.shape([q(x - 0.4, 0.2), q(x + 2.6, 2.2), q(x - 0.6, 2.2)], bone)
        c.shape([q(x - 3, -1.0), q(x - 0.4, -0.7), q(x + 0.6, 0.6), q(x + 0.2, 2.3), q(x - 3, 2.3)], ink, dark=[[q(x - 3, 1.2), q(x + 1, 1.2), q(x + 1, 3), q(x - 3, 3)]])
    c.shape([q(-2.2, -3), q(1.8, -3), q(5, -0.6), q(4.2, 2.3), q(-3.4, 2.3), q(-3.8, 0.4)], ink, dark=[[q(-4, 1.1), q(6, 1.1), q(6, 3), q(-4, 3)]])


HALF, HALF_FOOT = (152, 112), (76, 108)  # 팔과 톱을 다 뻗어도 잘리지 않는 칸


def half(G):
    W = G.WALK
    ready = ([(0.4, 0.5), (-0.4, 0.4)], (2.7, 3.0), (-1.6, -2.2), 0.0)
    slash = ([(0.7, 0.6), (-0.6, 0.3)], (1.3, 1.5), (1.0, 1.4), 0.45)
    rest = ([(0.2, 0.3), (-0.25, 0.25)], (0.4, 0.9), (-0.72, -0.3), 0.22)
    poses = []
    for i in range(W):
        ph = i / W * math.tau
        poses.append((G.walk(i * 8 / W, 0.5, 0.8, 0.25), (0.4 + 0.15 * math.sin(ph), 0.9), (-0.72 + 0.12 * math.cos(ph), -0.3 + 0.1 * math.sin(ph)), 0.22 + 0.03 * math.sin(ph * 2)))
    poses += [p for p, _ in G.blow(rest, ready, slash)] + [([(0.12, 0.2), (-0.2, 0.05)], (0.5, 0.2), (-0.3, -0.5), 0.0)]
    G.SETS["final2"] = {"walk": W, "gaits": 1, "kinds": 1, "cycles": [62.0], "attack": W, "wind": G.WIND, "hit": G.HIT_N, "lie": W + G.WIND + G.HIT_N}
    made = G.many([(half_cell, (G, *p)) for p in poses])
    G.HIT["final2"] = [[h for _, h in made]]
    G.sheet([[im for im, _ in made]], "final2.png")


# --- 3단계: 괴물 ----------------------------------------------------------

GUT = Ink("#34101a", "#6e2a36", "#a04a54", "#c87a78")
DEAD = Ink("#24201e", "#565046", "#837a6a", "#a89e88")
RAW = Ink("#22060c", "#4a1018", "#74222a", "#a03c3c")

GRAVE = {**FACE2, "B": "#a8957c", "v": "#7f6c5e", "u": "#5c4640", "Q": "#1c060c", "q": "#5c1a22"}
# 살 속에 묻힌 해골 같은 얼굴
BURIED = [
    "...QQQQQ...",
    ".QQvvvvvQQ.",
    ".QvBBBBvvQ.",
    "QvBBvvBBvuQ",
    "QvQQQvQQvuQ",
    "QvQQQvQQQuQ",
    "QuvQvvQQvuQ",
    ".QvvQQvvuQ.",
    ".QuBQBQBuQ.",
    ".xQQQQQQux.",
    "..QvQvQvQ..",
    "..xQuuuQx..",
    "...xQQQx...",
]


def spike(c, o, q, e, r, ink=BONE):
    """휘어 솟은 뼈 하나"""
    c.limb([o, q, e], [r, r * 0.72, 0.4], ink, 0.4, 0, 6)


def monster_head(c, k, g):
    """가죽이 벗겨진 머리뼈, 깊은 눈구멍 속 붉은 눈, 가슴까지 찢어진 턱. g: 턱을 더 벌린 만큼"""
    def h(*pts):
        return [(k[0] + x, k[1] + y) for x, y in pts]
    end = 22 + g
    # 뒤통수의 근육과 몇 가닥 남은 잿빛 머리
    m = c.shape(ring(h((-14, 0), (-13, -9), (-6, -15), (3, -14), (5, 0), (0, 8), (-9, 9)), 5), MEAT, dark=[h((-16, 0), (-8, 2), (6, 0), (6, 12), (-16, 12))], light=[h((-14, -8), (-7, -17), (3, -16), (2, -12.6), (-6, -12.6), (-11, -7))])
    for q in (((-11, -4), (-6, -7), (-1, -8)), ((-11, 1), (-6, -2), (0, -3)), ((-8, 5), (-4, 2), (1, 1))):
        c.line(h(*q), MEAT.line, 1, m)
    for x, y, n in ((-12, -7, 9), (-13.4, -3, 10), (-10, -11, 6)):
        c.line(h((x, y), (x - 2, y + n * 0.6), (x - 2.4, y + n)), "#94949a", 1)
        c.line(h((x + 1, y), (x - 1, y + n * 0.6)), "#5e5f69", 1)
    # 찢어진 입 속
    c.shape(h((-5, 2), (14, 3), (12, end - 5), (8, end), (1, end - 3), (-5, 12)), Ink("#12030a", "#1c060c", "#2c0a12", "#2c0a12"), dark=[h((3, 3), (15, 3), (13, end), (4, end))])
    c.limb(h((-1, 9), (3, 15 + g * 0.6), (7, 19 + g), (11, 25 + g)), [2.8, 2.4, 1.8, 0.7], GUT, 0.36, 1)  # 늘어진 혀
    for u, n in ((-3.4, 12), (-0.6, 8), (2.2, 13)):  # 찢어진 볼의 살 가닥
        c.line(h((u, 2), (u + 0.8, n + g * 0.6)), MEAT.base, 1)
        c.line(h((u + 1, 2), (u + 1.6, n - 3 + g * 0.6)), MEAT.shade, 1)
    # 아래턱
    c.limb(h((-5, 6), (-3.4, 14 + g * 0.5), (1.6, 20 + g)), [3.2, 2.9, 2.6], HIDE, 0.36, 1)
    for t, n in ((0.05, 5), (0.3, 7), (0.55, 4.4), (0.78, 7.4), (1.0, 5)):
        x, y = 1.4 + 11 * t, 19.6 + g + 1.2 * t
        c.shape(h((x - 1.3, y + 1), (x - 0.5 + t, y - n), (x + 1.4, y + 1)), BONE, dark=[h((x + 0.3, y + 1), (x + 0.2, y - n), (x + 2, y + 1))])
    c.shape(h((-1, 18.4 + g), (5, 19.6 + g), (13, 19 + g), (14, 21 + g), (11, 24.4 + g), (3, 25 + g), (-1.6, 22.6 + g)), BONE, dark=[h((-3, 22.4 + g), (15, 21.6 + g), (15, 27 + g), (-3, 27 + g))])
    # 윗니와 머리뼈
    for x, n, w in ((3, 6.4, 1.3), (5.8, 4.2, 1.1), (8.6, 8.0, 1.5), (11.4, 4.6, 1.1), (14.4, 7.4, 1.4)):
        c.shape(h((x - w, 2.4), (x + 0.4, 3 + n), (x + w, 2.4)), BONE, dark=[h((x + 0.4, 2), (x + 0.6, 4 + n), (x + 3, 2))])
    s = c.shape(h((-5, -13), (1, -15), (7, -12.6), (11, -8.4), (12.6, -5), (16.6, -1), (17, 3.4), (12, 4.6), (4, 4.4), (-2, 5.4), (-4.4, 1), (-2.6, -4), (-6, -8)), BONE,
                dark=[h((-6, 2), (6, 0.6), (18, 0.6), (18, 8), (-6, 8)), h((-7, -9), (-3.6, -9), (-1, -3.6), (-3, 2), (-6, 2))])
    c.line(h((-1, -14), (0.4, -11), (-1, -8.6), (0.6, -6.4)), BONE.line, 1, s)  # 금
    c.line(h((0.4, -11), (3, -10)), BONE.line, 1, s)
    c.fill(h((1.4, -6.4), (4, -7.4), (12.4, -4.4), (11.4, -0.8), (6.6, 0.6), (2.4, -1.4)), "#1a060a", s)  # 앞으로 내리꽂힌 눈구멍
    c.fill(h((14, -1.2), (16, 0.2), (15.4, 2), (13.6, 1.2)), "#1a060a", s)
    c.fill(h((5.4, -3.8), (10.6, -3), (10, -1), (6, -1)), "#d8201a", s)
    c.dots(h((7.4, -3), (8.4, -3), (7.4, -2), (8.4, -2)), "#ffb040")
    c.dots(h((8, -2.6)), "#fff0c0")
    c.line(h((2.6, 0.6), (2, 5)), BLOOD, 1, s)
    c.line(h((4.4, 1), (4.6, 4)), WET, 1, s)


def monster_cell(G, f, s_):
    c = Page(240, 200, 115, 196)
    (legs, arms, lean, head_lean, _), _, old = f
    m = G.Man(None, s_["plan"], legs, lean, head_lean)
    hip, s, n = m.hip, m.shoulder, m.neck
    x, y = hip
    long = math.hypot(n[0] - x, n[1] - y)
    ax, ay = (n[0] - x) / long, (n[1] - y) / long
    beat = math.sin(legs[0][0] * 3)

    def on(k, off):
        """허리에서 목으로 k, 등 쪽으로 off"""
        return (x + ax * long * k + ay * off, y + ay * long * k - ax * off)

    def ons(*p):
        return [on(*q) for q in p]
    ws = [12.5, 13.5, 10, 12, 10, 6.6]
    torn_arm(c, (s[0] + 6, s[1] + 2), *arms[1], 29, 33, [w * 0.9 for w in ws], HIDE2, 11, 3)

    def leg(i, ink):
        knee, ankle, a = m.legs[i]
        at = (x + (2 if i == 0 else -2), y - 2)
        foot(c, (ankle[0], ankle[1] - 1.4), a, ink, 2.2)
        k = c.limb([at, mid(at, knee, 0.5), knee, mid(knee, ankle, 0.35), mid(knee, ankle, 0.8), ankle], [13, 13.4, 9, 9.4, 6, 5], ink, 0.38, 1 if i == 0 else 0)
        if i == 0:
            c.spatter(k, [(*mid(at, knee, 0.45), 3.4), (*mid(knee, ankle, 0.35), 2.4)], 31, (hexed(MEAT.base), hexed(MEAT.light)))
            c.line([(knee[0] - 4, knee[1] + 2), (knee[0] + 1, knee[1] + 4), (knee[0] + 4, knee[1] + 2)], ink.line, 1, k)
    leg(1, HIDE2)
    # 등을 찢고 나온 뼈와 희생자의 팔
    for i, (k, l, t) in enumerate(((1.02, 24, 0.5), (0.82, 34, 0.24), (0.6, 27, 0.05), (0.38, 33, -0.16), (0.14, 21, -0.3))):
        o = on(k, 22)
        a = math.atan2(-ax, ay) + t * 0.9  # 등 바깥쪽
        q = (o[0] + math.cos(a) * l * 0.55, o[1] + math.sin(a) * l * 0.55)
        e = (q[0] + math.cos(a + 0.75) * l * 0.55, q[1] + math.sin(a + 0.75) * l * 0.55)
        spike(c, o, q, e, 3.5 if i % 2 else 2.9)
        c.shape([(o[0] + math.cos(a) * 11 + math.cos(a + 1.57) * 2.4, o[1] + math.sin(a) * 11 + math.sin(a + 1.57) * 2.4), (o[0] + math.cos(a + 1.57) * 6, o[1] + math.sin(a + 1.57) * 6), (o[0] - math.cos(a + 1.57) * 6, o[1] - math.sin(a + 1.57) * 6), (o[0] + math.cos(a) * 13 - math.cos(a + 1.57) * 2, o[1] + math.sin(a) * 13 - math.sin(a + 1.57) * 2)], MEAT)
    for k, b in ((0.52, -1.25), (0.24, -0.85)):
        o = on(k, 19)
        b += 0.1 * beat
        e, w = polar(o, b, 17), None
        w = polar(e, b - 0.75, 11)
        claw(c, w, b - 0.8, 4.4, DEAD, 0.35, 0.25, 3)
        c.limb([o, e, w], [3.2, 2.5, 1.9], DEAD, 0.38, 1)
    leg(0, HIDE)
    # 몸통은 한 덩어리: 솟은 등과 꺼진 배
    b = c.shape(ring(ons((-0.26, -8), (-0.3, 9), (-0.04, 20), (0.28, 27), (0.62, 33), (0.98, 32), (1.26, 19), (1.24, 2), (1.02, -13), (0.7, -19), (0.36, -16), (0.04, -13)), 6), HIDE,
                dark=[ons((-0.4, 4), (0.0, 3), (0.4, 0), (0.8, -5), (1.2, -8), (1.2, -24), (-0.4, -24))])
    zig = ons(*[(1.1 - i * 0.085, 19 if i % 2 else 10 + i * 0.4) for i in range(15)])
    raw = c.mask(ons((1.3, 14), (1.2, 40), (0.6, 42), (0.0, 34), (-0.44, 14)) + zig[::-1]) & b
    c.px[raw] = MEAT.base
    edge = c.mask(ring(ons((-0.34, 5), (-0.04, 16), (0.28, 23), (0.62, 28.6), (0.98, 27.6), (1.2, 17), (0.5, -4)), 6))
    c.px[raw & ~edge] = MEAT.light
    for i in range(7):  # 드러난 등 근육의 결
        c.line(ons((1.04 - i * 0.17, 29 - i * 1.9), (0.96 - i * 0.17, 20 - i * 1.2)), MEAT.line, 1, raw & edge)
    # 벌어진 가슴: 바깥으로 꺾인 갈비뼈와 뛰는 심장
    hole = ring(ons((0.2, -3), (0.44, 2.4), (0.78, 1), (0.92, -6), (0.76, -15), (0.4, -14), (0.2, -9)), 5)
    o = c.shape(hole, Ink("#14040a", "#22080e", "#3a0e16", "#3a0e16"), dark=[ons((0.5, 6), (1.0, 6), (1.0, -20), (0.5, -20))])
    p = on(0.52, -5.6)
    c.shape(ring([(p[0] + math.cos(t) * (4.6 + beat * 0.5), p[1] + math.sin(t) * (5.4 + beat * 0.5)) for t in [i / 7 * math.tau for i in range(7)]], 3), Ink("#4a0c12", "#8c1a20", "#c8362c", "#f07850"),
            dark=[[(p[0] - 8, p[1] + 1.4), (p[0] + 8, p[1] - 0.4), (p[0] + 8, p[1] + 8), (p[0] - 8, p[1] + 8)]], light=[[(p[0] - 3, p[1] - 4), (p[0], p[1] - 4), (p[0] - 1, p[1] - 1.4), (p[0] - 3, p[1] - 1.6)]])
    for i in range(4):
        t = 0.28 + i * 0.165
        spike(c, on(t, 2.6), on(t + 0.09, -8), on(t - 0.02, -20 + abs(i - 1.5) * 1.6), 2.1)
    # 살에 묻힌 얼굴 둘, 찢어진 가운 조각
    for (k, off), e in (((0.68, 16), 0), ((0.36, 11), 1)):
        p = on(k, off)
        c.stamp(BURIED if not e else [r[::-1] for r in BURIED], GRAVE, (p[0] - 5, p[1] - 6))
    p = on(1.0, 26)
    r = c.shape([(p[0] - 4, p[1] - 4), (p[0] + 8, p[1] - 5), (p[0] + 7, p[1] + 5), (p[0] + 3, p[1] + 3), (p[0] + 1, p[1] + 12), (p[0] - 3, p[1] + 7), (p[0] - 7, p[1] + 10), (p[0] - 8, p[1] + 1)], COAT, dark=[[(p[0] - 9, p[1] + 4), (p[0] + 9, p[1] + 1), (p[0] + 9, p[1] + 14), (p[0] - 9, p[1] + 14)]])
    c.spatter(r, [(p[0], p[1] + 1, 2.6)], 8)
    for i, (u, l) in enumerate(((1, 13), (5.6, 21), (9.6, 10))):  # 배에서 늘어진 창자
        sw = 1.8 * math.sin(legs[0][0] * 2.4 + i)
        c.limb([(x + u, y - 6), (x + u + 1.6, y + l * 0.4), (x + u + sw, y + l * 0.7), (x + u + 1 + sw * 1.4, y + l)], [2.6, 2.3, 2.0, 1.2], GUT, 0.38, 1)
    r = c.shape([(x - 15, y - 9), (x - 4, y - 8), (x + 1, y - 2), (x - 2, y + 7), (x - 5, y + 3), (x - 6, y + 17 + beat), (x - 10, y + 10), (x - 13, y + 20 + beat), (x - 16, y + 6)], COAT, dark=[[(x - 11, y - 3), (x - 7, y - 3), (x - 7, y + 20), (x - 11, y + 12)], [(x - 4, y - 2), (x + 3, y - 4), (x, y + 9), (x - 4, y + 4)]])
    c.spatter(r, [(x - 12, y + 1, 2.6), (x - 5, y - 3, 2.0), (x - 13, y + 11, 1.4)], 12)
    # 목에서 이어지는 힘줄, 머리, 앞팔
    q = m.skull
    c.shape(ring(ons((0.9, -8), (1.0, 14)) + [(q[0] - 10, q[1] - 5), (q[0] - 2, q[1] + 2), (q[0] - 1, q[1] + 11)], 5), MEAT, dark=[[(q[0] - 14, q[1] + 6), (q[0] + 4, q[1] + 3), (q[0] + 4, q[1] + 24), (q[0] - 14, q[1] + 24)]])
    monster_head(c, (q[0] + 2, q[1] - 2), 5.0 if old in (8, 9) else 0.0)
    a = torn_arm(c, (s[0] - 4, s[1] + 3), *arms[0], 30, 33, ws, HIDE, 12.5, 3)
    c.spatter(a, [(s[0] - 5, s[1] - 2, 3.4), (*polar((s[0] - 4, s[1] + 3), arms[0][0], 24), 2.4)], 17, (hexed(MEAT.base), hexed(MEAT.light)))
    return c.image(), m.hit()


def monster(G):
    s = dict(plan=G.plan(thigh=24, shin=23, torso=44, uarm=30, farm=33, neck=5, head=(8, 9), rthigh=(9.6, 6.0), rshin=(6.4, 3.6), chest=17, waist=10, foot=14, hand=7.6),
             lean=0.42, stride=0.5, lift=0.7, knee=0.4, head_lean=0.12, arm=0.6, fore=0.8, arm2=0.2, fore2=0.5)
    made = G.many([(monster_cell, (G, f, s)) for f in G.upright(s, "final3.png", 1)])
    G.HIT["final3"] = [[h for _, h in made]]
    G.sheet([[im for im, _ in made]], "final3.png")
