"""30일 의사 세 단계. flat.py의 붓으로 평평한 색면만 써서 그린다. gen_sprites.py 가 부른다.
뼈대(Man)와 자세는 gen_sprites.py 의 것을 그대로 쓴다. 게임의 총 자리와 맞는 상자가 거기서 나온다."""
import math

import numpy as np
from PIL import Image, ImageDraw

import flat
from flat import Ink, Sheet, ring
from hands import dorsal
from pixel import noise, ramp, rgb
from sculpt import Clay, Skin, fibre, of, rot, weave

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

class Page(Clay):
    """작은 몸에 맞춘 종이. 안쪽 선은 이미 그린 몸과 겹치는 가장자리에만 긋는다"""
    turned = None

    def turn(self, a, about):
        """이 뒤로 그리는 것을 about을 중심으로 시계 방향으로 돌린다"""
        self.turned = (math.cos(a), math.sin(a), *about)

    def p(self, q):
        if self.turned:
            c, s, ax, ay = self.turned
            x, y = q[0] - ax, q[1] - ay
            q = (x * c - y * s + ax, x * s + y * c + ay)
        return super().p(q)

    def local(self, x, y):
        if not self.turned:
            return x, y
        c, s, ax, ay = self.turned
        x, y = x - ax, y - ay
        return x * c + y * s + ax, -x * s + y * c + ay

    def mask(self, *polys):
        k = 4
        im = Image.new("L", (self.w * k, self.h * k))
        d = ImageDraw.Draw(im)
        for poly in polys:
            d.polygon([(x * k, y * k) for x, y in map(self.p, poly)], fill=255)
        return np.array(im).reshape(self.h, k, self.w, k).mean((1, 3)) >= 120

    def lay(self, m, ink, dark=None, light=None, seam=True, axis=None):
        """덩어리 하나를 색면으로 깐다. dark, light는 그 안의 그림자와 밝은 면"""
        push = [(m & dark, -0.8)] if dark is not None else []
        return self.model(m, axis or [(0, 0), (0, 1)], ink, seam, push=push)

    def shape(self, poly, ink, dark=(), light=(), seam=True):
        """윤곽 하나와 그 안의 그림자 면들, 밝은 면들"""
        return self.lay(self.mask(poly), ink, self.mask(*dark) if dark else None, self.mask(*light) if light else None, seam, poly)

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
        way = flat.Outline(pts)
        way.axis = [q[:2] for q in rows]
        return self.lay(m, ink, None, lit, seam, way)

    def stamp(self, rows, colors, at):
        """글자로 찍은 도트 그림. at: 왼쪽 위 도트의 자리"""
        if self.turned:  # 돌린 자리의 도트마다 원래 그림의 어느 칸인지 거꾸로 찾는다
            c, s, *_ = self.turned
            w, h = len(rows[0]), len(rows)
            mx, my = self.p((at[0] + w / 2, at[1] + h / 2))
            for y in range(max(0, int(my) - 14), min(self.h, int(my) + 15)):
                for x in range(max(0, int(mx) - 14), min(self.w, int(mx) + 15)):
                    dx, dy = x + 0.5 - mx, y + 0.5 - my
                    i, j = math.floor(dx * c + dy * s + w / 2), math.floor(-dx * s + dy * c + h / 2)
                    if 0 <= i < w and 0 <= j < h and rows[j][i] != ".":
                        self.px[y, x] = rgb(colors[rows[j][i]])
                        self.a[y, x] = True
            return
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
    """옆모습 발톱 손"""
    ink = of(ink)
    far = Skin(ink.ramp * 0.74, ink.detail, ink.seed)
    for kind, poly in dorsal(w, b, h, bend, nail, spread):
        if kind in ("knuckle", "joint"):
            c.dots(poly, ink.ramp[-1], 1, None)
            continue
        c.shape(poly, bone if kind == "nail" else far if kind == "far" else ink)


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


def sleeve(c, s, a, b, ink, near):
    """빈손인 팔. a, b: 위팔과 아래팔 각도 (0 아래, 양수 앞)"""
    e = polar(s, a, 8.6)
    w = polar(e, b, 7.6)
    c.limb([(s[0], s[1] + 0.6), e, mid(e, w, 0.86)], [3.1, 2.6, 2.1], ink, 0.36, 1 if near else 0)
    c.shape(disc(*polar(e, b, 8.6), 2.1), GLOVE if near else SCRUB)


def doctor_cell(G, legs, lean, back, sway, turn=None, jolt=0.0, roll=None):
    """turn 이 있으면 반쪽으로 변하는 중이다 (0~1). jolt: 경련으로 튀는 정도. roll: 구르는 중 (돈 각도, 고개, 두 팔)"""
    c = Page(72, 72, 36, 69) if roll is None else Page(130, 130, 65, 65)
    m = G.Man(None, G.plan(), legs, lean, roll[1] if roll else 0)
    if roll:
        o = ((m.hip[0] * 1.2 + m.neck[0] * 0.8) / 2, (m.hip[1] * 1.2 + m.neck[1] * 0.8) / 2)
        c.ox, c.oy = 65 - o[0], 65 - o[1]
        c.turn(math.radians(roll[0]), o)
        sleeve(c, (m.shoulder[0] + 1.5, m.shoulder[1]), *roll[2][1], COAT2, False)
    if turn is not None:
        swell_back(c, m, turn, jolt)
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
    if turn is None:
        c.stamp(HEAD1, FACE, (k[0] - 5.6, k[1] - 6.8))
    else:
        clutch(c, m, turn, jolt)
    if roll:
        sleeve(c, (m.shoulder[0] - 0.8, m.shoulder[1] + 1.0), *roll[2][0], COAT, True)
    return c.image(), m.hit()


def swell_back(c, m, t, jolt):
    """등이 부풀어 가운을 찢고 나온다. 살덩이와 뼈가시, 늘어진 괴물 팔"""
    (x, y), s = m.hip, m.shoulder
    grow = max(0.0, min(1.0, (t - 0.12) / 0.78))
    if grow <= 0:
        return
    if t > 0.5:
        k = (t - 0.5) / 0.5
        torn_arm(c, (s[0] - 3, s[1] + 2), -0.5 - 0.5 * k + jolt * 0.12, 0.1 + jolt * 0.2, 7 + 7 * k, 7 + 8 * k, [3 + 2.6 * k, 3 + 2.0 * k, 2.6 + 1.6 * k, 2.8 + 2.0 * k, 2.4 + 1.2 * k, 2.0 + 1.0 * k], HIDE, 3.4 + 3.0 * k)
    big = 2.5 + 8.5 * grow + jolt * 0.9
    spots = [(mid(s, m.hip, 0.02), 0.9), (mid(s, m.hip, 0.4), 1.05), (mid(s, m.hip, 0.8), 0.62)]
    for (px, py), w in spots:  # 뼈가시가 먼저 살을 뚫고 나온다
        if t > 0.36:
            far = big * w + 6.5 * min(1.0, (t - 0.36) / 0.4)
            q = (px - 3.4 - far * 0.94, py - far * 0.36)
            c.shape([(px - 4 - big * w * 0.4, py - 2.4), q, (px - 4 - big * w * 0.4, py + 2.0)], BONE)
    hump = [(s[0] + 1, s[1] - 2.6 - big * 0.16), (s[0] - 4 - big * 0.62, s[1] - 1.6 - big * 0.2), (s[0] - 4.4 - big * 0.96, s[1] + 3.2), (mid(s, m.hip, 0.5)[0] - 4.6 - big * 0.9, mid(s, m.hip, 0.5)[1] + 1), (x - 4 - big * 0.45, y - 2), (x - 2, y + 1)]
    h = c.shape(ring(hump, 4), HIDE if t > 0.3 else MEAT, dark=[[(x - 20, y - 6), (x, y - 8), (x, y + 3), (x - 20, y + 3)]])
    c.spatter(h, [(s[0] - 4 - big * 0.6, s[1] + 3, 1.6 + 1.6 * grow), (mid(s, m.hip, 0.6)[0] - 4 - big * 0.4, mid(s, m.hip, 0.6)[1], 1.2 + 1.4 * grow)], 5, (hexed(MEAT.base), hexed(MEAT.light)))
    if t > 0.25:  # 찢어진 가운 자락이 펄럭인다
        for i, (u, v) in enumerate(((0.15, -1.0), (0.55, 0.3), (0.95, 1.2))):
            p = mid(s, m.hip, u)
            w = 4 + 4 * grow
            c.shape([(p[0] - 3.6, p[1] - 1.6), (p[0] - 4.6 - w, p[1] + v + 2 * jolt * (-1) ** i), (p[0] - 3.4, p[1] + 2.4)], COAT2)


def clutch(c, m, t, jolt):
    """가슴을 움켜쥔 팔과 머리. 얼굴 뒤쪽 절반이 벗겨져 나간다"""
    s, k = m.shoulder, m.skull
    rip = t > 0.66
    if t > 0.3:  # 가운 등판이 갈라져 속살이 비친다
        a, b = (s[0] - 3.2, s[1] + 0.6), (mid(s, m.hip, 0.9)[0] - 3.4, mid(s, m.hip, 0.9)[1])
        pts = [mid(a, b, i / 5) for i in range(6)]
        line = [(p[0] + (1.2 if i % 2 else -0.6), p[1]) for i, p in enumerate(pts)]
        c.line(line, MEAT.line, 4 if t > 0.5 else 3)
        c.line(line, MEAT.base, 3 if t > 0.5 else 1)
        if t > 0.5:
            c.line([(p[0] - 1, p[1]) for p in line], MEAT.light, 1)
    if rip:
        c.stamp(HEAD2, FACE2, (k[0] - 9.6, k[1] - 9.2))
    else:
        c.stamp(HEAD1, FACE, (k[0] - 5.6, k[1] - 6.8))
        if t > 0.34:  # 뒤통수부터 살이 터진다
            c.line([(k[0] - 4.6, k[1] - 3.4), (k[0] - 3.4, k[1] + 0.4), (k[0] - 4.0, k[1] + 3.4)], BLOOD, 2)
            c.dots([(k[0] - 4.4, k[1] - 1.0), (k[0] - 3.6, k[1] + 2.0)], WET, 1)
    up = max(0.0, min(1.0, (t - 0.2) / 0.3)) if t < 0.72 else 1.0 - (t - 0.72) / 0.28
    grip = mid((s[0] + 4.2, s[1] + 5.4), (k[0] + 2.4, k[1] + 1.4), up)  # 가슴에서 얼굴로
    e = (s[0] + 6.4 + 1.6 * up, s[1] + 8.0 - 3.4 * up + jolt)
    c.limb([(s[0] - 0.6, s[1] + 1.8), e, mid(e, grip, 0.84)], [3.0, 2.6, 2.1], COAT, 0.36, 1)
    hand = c.shape(disc(*grip, 2.2), GLOVE, dark=[[(grip[0] - 3, grip[1] + 0.4), (grip[0] + 3, grip[1] + 0.4), (grip[0] + 3, grip[1] + 3), (grip[0] - 3, grip[1] + 3)]])
    if t > 0.4:
        c.dots([(grip[0] - 0.6, grip[1]), (grip[0] + 0.8, grip[1] + 1)], BLOOD, 1, hand)


def turning(G, i, n):
    """의사가 반쪽으로 변하는 칸: 움찔, 웅크림, 경련, 등이 터지기 직전까지"""
    t = i / (n - 1)
    jolt = math.sin(i * 2.5) * min(1.0, t * 1.6)
    bow = 0.06 + 0.5 * min(1.0, t / 0.34) - (0.62 * max(0.0, (t - 0.7) / 0.3)) + 0.05 * jolt
    return doctor_cell(G, G.STAND, bow, 0.1 + 0.3 * t, jolt * 0.8, t, jolt)


TURNS = 20
IDLES = 16  # 총을 겨누고 서서 숨 쉬는 칸


def roll_cell(G, k):
    """구르기: 주인공과 같은 자세로 손을 짚고, 어깨와 등으로 구르고, 한쪽 무릎으로 받쳐 일어선다. k: 구른 정도(0~1)"""
    for a, b in zip(G.ROLL, G.ROLL[1:]):
        if k <= b[0]:
            _, turn, lean, nod, legs, arms = G.mix(a, b, (k - a[0]) / (b[0] - a[0]))
            break
    # 가운은 곧게 선 몸에 맞춰 그린다. 숙인 만큼은 몸 전체를 돌리고 팔다리는 그만큼 더 굽힌다
    turn += math.degrees(lean) * (1 - 0.5 * math.sin(math.radians(turn) / 2))
    legs, arms = [(a + lean, q) for a, q in legs], [(a + lean, q + lean) for a, q in arms]
    im, _ = doctor_cell(G, legs, 0.0, 0.35 + 0.5 * math.sin(k * math.pi), 0.0, roll=(turn, nod, arms))
    x0, _, x1, y1 = im.getbbox()
    out = Image.new("RGBA", (72, 72))
    out.paste(im, (36 - round((x0 + x1) / 2), 70 - y1))
    return out


def doctor(G):
    W = G.WALK
    cells = []
    for i in range(W + 1):
        still = i == W
        sway = 0.0 if still else 0.9 * math.sin(i / W * math.tau * 2 - 0.9)
        cells.append((G.STAND, 0.04, 0.12, 0.9 * math.sin(-0.9)) if still else (G.walk(i * 8 / W, 0.6, 0.9), 0.1, 0.35, sway))
    made = [doctor_cell(G, *q) for q in cells]
    G.HIT["final1"] = [[h for _, h in made]]
    G.SETS["final1"] = {"walk": W, "gaits": 1, "cycles": [58.0], "stand": W, "roll": W + 1, "rolls": 16, "lie": W, "turn": W + 17, "turns": TURNS, "idle": W + 17 + TURNS, "idles": IDLES}
    calm = [doctor_cell(G, G.STAND, 0.045 + 0.022 * math.sin(i / IDLES * math.tau), 0.12, 0.9 * math.sin(i / IDLES * math.tau - 0.9))[0] for i in range(IDLES)]
    G.sheet([[im for im, _ in made] + [roll_cell(G, k / 15) for k in range(16)] + [im for im, _ in (turning(G, i, TURNS) for i in range(TURNS))] + calm], "final1.png")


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


def whip(c, s, path):
    """늘어난 괴물 팔: 어깨에서 손끝까지 가늘어지는 한 줄기. 살이 찢겨 힘줄이 드러나고 뼈마디가 튀어나온다"""
    pts = [s, *path]
    fine = []
    for i in range(len(pts) - 1):  # 부드럽게 잇는다
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for k in range(5):
            t = k / 5
            fine.append(tuple(0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3) for a, b, d, e in zip(p0, p1, p2, p3)))
    fine.append(pts[-1])
    n = len(fine) - 1
    ws = [6.2 - 3.0 * (i / n) + 0.9 * math.sin(i * 1.3) * (1 - i / n) for i in range(n + 1)]
    q, w = fine[-2], fine[-1]
    claw(c, w, math.atan2(w[0] - q[0], w[1] - q[1]), 7.4, HIDE, 0.3, 1.1)
    for i in range(3, n - 1, 4):  # 뼈마디
        u, v = fine[i], fine[i + 1]
        d = math.atan2(v[1] - u[1], v[0] - u[0])
        nx, ny = math.sin(d), -math.cos(d)
        if ny > 0:
            nx, ny = -nx, -ny
        c.shape([(u[0] - 2, u[1]), (u[0] + nx * (ws[i] + 3.6) - 1.5, u[1] + ny * (ws[i] + 3.6)), (u[0] + 2.4, u[1])], BONE, seam=False)
    m = c.limb(fine, ws, HIDE, 0.34, 1)
    for i in range(1, n):  # 벗겨진 살: 군데군데 끊긴다
        if i % 5 == 0:
            continue
        u, v = fine[i], fine[i + 1]
        c.line([u, v], MEAT.line, 3, m)
        c.line([u, v], MEAT.base, 2, m)
        if i % 5 in (2, 3):
            c.line([(u[0], u[1] - 1), (v[0], v[1] - 1)], MEAT.light, 1, m)
    c.spatter(m, [(*fine[2], 1.8), (*fine[n // 2], 1.6), (*fine[n - 3], 1.6)], 9, (hexed(MEAT.base), hexed(MEAT.light)))


def scalpel(c, p, d, long=11):
    """수술칼: 가는 손잡이와 휜 날"""
    e, t = polar(p, d, long * 0.55), polar(p, d, long)
    c.line([p, e], STEEL.shade, 2)
    c.line([p, e], STEEL.light, 1)
    n = polar((0, 0), d + math.pi / 2, 1.4)
    c.shape([(e[0] - n[0] * 0.6, e[1] - n[1] * 0.6), t, (e[0] + n[0], e[1] + n[1])], STEEL, seam=False)


def vial(c, p, d):
    """마개 달린 유리병. 탁한 녹슨 빛 약이 찰랑인다"""
    e = polar(p, d, 6)
    c.limb([p, e], [2.6, 2.6], Ink("#2a1a14", "#7a4a26", "#b87838", "#e8b878"), 0.36, 1)
    c.line([polar(p, d, -2.6), polar(p, d, -0.6)], "#c8ccd0", 2)
    c.dots([(e[0] - 1, e[1] - 1)], "#f4e4c4", 1)


def syringe(c, p, d, left):
    """주사기. left: 남은 약(0~1)"""
    a, e, t = polar(p, d, -3), polar(p, d, 5.5), polar(p, d, 10)
    c.line([e, t], "#dfe5ea", 1)
    c.limb([a, e], [1.7, 1.7], Ink("#23262e", "#7d8894", "#b4c0c8", "#e4ecf0"), 0.36, 1)
    if left > 0.05:
        c.line([e, polar(e, d, -7.5 * left)], "#b01c34", 2)
    k = polar(a, d, -4.5 * left - 0.5)
    c.line([a, k], STEEL.base, 1)
    n = polar((0, 0), d + math.pi / 2, 2.0)
    c.line([(k[0] - n[0], k[1] - n[1]), (k[0] + n[0], k[1] + n[1])], STEEL.light, 1)


def half_cell(G, legs, a, b, lean, hold="saw", path=None, nod=0.0, left=1.0, jut=0.0):
    """hold: 사람 손에 든 것, path: 늘어난 팔이 지나는 자리(발끝 기준), nod: 고개, left: 주사기에 남은 약, jut: 등뼈가 더 솟은 만큼"""
    c = Page(*HALF, *HALF_FOOT)
    m = G.Man(None, G.plan(1.22, chest=8.6, waist=6.2), legs, lean, 0.05)
    (x, y), s, n = m.hip, m.shoulder, m.neck
    if path:
        whip(c, (s[0] - 3, s[1] + 1), path)
    else:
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
        l += jut * 5.0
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
    k = (m.skull[0] + math.sin(nod) * 4.0, m.skull[1] + (1 - math.cos(nod)) * 6.0)
    c.shape([(n[0] - 3.4, n[1] - 4), (n[0] + 2.8, n[1] - 4), (n[0] + 3, n[1] + 1.4), (n[0] - 3.8, n[1] + 1.4)], Ink("#4a2c2a", "#5c2f3a", "#936655", "#936655"), dark=[[(n[0] - 5, n[1] - 5), (n[0] + 0.2, n[1] - 5), (n[0] + 0.2, n[1] + 2), (n[0] - 5, n[1] + 2)]], seam=False)
    c.stamp(HEAD2, FACE2, (k[0] - 7.6, k[1] - 9.4))
    # 톱을 쥔 사람 팔
    q = (s[0] + 1, s[1] + 1)
    e = polar(q, a[0], 9.5 * 1.22)
    w = polar(e, a[1], 9.5 * 1.22)
    t = polar(w, a[1], 1.6)
    c.limb([q, mid(q, e), e, w], [3.6, 3.1, 2.8, 2.3], COAT, 0.36, 1, 6)
    if hold == "saw":
        saw(c, t, a[1])
    else:  # 톱은 허리에 걸어 둔다
        pass
    if hold == "scalpel":
        for q in (-0.42, 0.0, 0.42):
            scalpel(c, polar(t, a[1], 0.6), a[1] + q)
    elif hold == "vial":
        vial(c, polar(t, a[1], 1.0), a[1])
    elif hold == "syringe":
        syringe(c, t, a[1] + 1.35, left)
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


HALF, HALF_FOOT = (330, 136), (112, 132)  # 늘어난 팔을 다 뻗어도 잘리지 않는 칸


HALF_SETS = {}


def half_poses(G):
    """한 칸 = (다리, 사람 팔, 괴물 팔, 숙임, 덧붙이는 것)"""
    from apes import fall, film, snap
    W = G.WALK
    out = []
    P = lambda legs, a, b, lean, nod=0.0, left=1.0, jut=0.0: dict(legs=legs, a=a, b=b, lean=lean, nod=nod, left=left, jut=jut)

    def add(name, many, frames, **more):
        HALF_SETS[name] = len(out)
        if many:
            HALF_SETS[many] = len(frames)
        out.extend({**p, **more} for p in frames)
    REST = [(0.2, 0.3), (-0.25, 0.25)]
    WIDE = [(0.55, 0.55), (-0.5, 0.35)]
    rest = P(REST, (0.4, 0.9), (-0.72, -0.3), 0.22)
    ready = P([(0.4, 0.5), (-0.4, 0.4)], (2.7, 3.0), (-1.6, -2.2), 0.0)
    slash = P([(0.7, 0.6), (-0.6, 0.3)], (1.3, 1.5), (1.0, 1.4), 0.45)
    walk = []
    for i in range(W):
        ph = i / W * math.tau
        walk.append(P(G.walk(i * 8 / W, 0.5, 0.8, 0.25), (0.4 + 0.15 * math.sin(ph), 0.9), (-0.72 + 0.12 * math.cos(ph), -0.3 + 0.1 * math.sin(ph)), 0.22 + 0.03 * math.sin(ph * 2), 0.1 * math.sin(ph * 2)))
    add("walk", "", walk)
    HALF_SETS["walk"] = W
    end = dict(slash, a=(0.6, 0.5), b=(0.3, 0.8), lean=0.5)
    add("attack", "", film((0, rest), (4, ready), (6, dict(ready, lean=-0.08)), (8, slash, fall), (10, end), (13, rest)))
    # 메스: 가운 안에서 세 자루를 뽑아 어깨 너머로 당겼다가, 허리를 틀어 뿌린다
    pull = P(REST, (-0.2, 1.5), (-0.5, 0.1), 0.14, 0.2)
    cock = P([(0.35, 0.4), (-0.45, 0.35)], (2.3, 3.6), (0.7, 1.1), -0.12)
    loose = P(WIDE, (1.75, 1.6), (-0.9, -1.3), 0.42)
    after = P(WIDE, (0.7, 0.5), (-1.0, -0.9), 0.5, 0.2)
    add("fan", "fans", film((0, rest), (3, pull), (4, pull), (8, cock), (10, dict(cock, lean=-0.18)), (12, loose, fall), (14, after), (17, rest)))
    for p in out[-18:]:
        p["hold"] = ""
    for i in range(3, 12):
        out[HALF_SETS["fan"] + i]["hold"] = "scalpel"
    # 약병: 밑에서 위로 크게 던져 올린다
    lob = P(WIDE, (2.4, 2.7), (-1.0, -0.7), -0.1, -0.2)
    add("vial", "vials", film((0, rest), (3, pull), (4, pull), (8, P([(0.3, 0.4), (-0.4, 0.4)], (-0.9, -0.4), (0.8, 1.0), 0.3, 0.2)), (9, P([(0.3, 0.5), (-0.4, 0.45)], (-1.05, -0.6), (0.9, 1.1), 0.34, 0.2)), (12, lob, fall), (14, dict(lob, a=(2.8, 3.1))), (17, rest)))
    for i, p in enumerate(out[-18:]):
        p["hold"] = "vial" if 3 <= i < 12 else ""
    # 늘어나는 팔: 몸 뒤로 감아올렸다가 바닥을 훑고, 끌어당긴다
    curl = [(-26, -92), (-46, -80), (-50, -58), (-34, -50), (-24, -62)]
    far = [(20, -40), (52, -13), (92, -7), (132, -8), (172, -12)]
    over = [(22, -46), (54, -20), (86, -9), (112, -12), (134, -22)]
    home = [(-8, -46), (-12, -36), (-16, -28), (-18, -22), (-20, -16)]
    keys = [(0, home, rest), (6, curl, P([(0.45, 0.6), (-0.4, 0.5)], (0.9, 1.3), (0, 0), -0.14)), (9, [(x - 5, y - 4) for x, y in curl], P([(0.5, 0.8), (-0.4, 0.7)], (0.9, 1.3), (0, 0), -0.2)),
            (12, far, P([(0.95, 1.0), (-0.65, 0.4)], (-0.5, 0.2), (0, 0), 0.6, 0.1), fall), (14, [(x * 1.03, y) for x, y in far], P([(0.95, 1.0), (-0.65, 0.4)], (-0.6, 0.1), (0, 0), 0.62, 0.1)),
            (17, over, P([(0.8, 0.8), (-0.6, 0.4)], (0.0, 0.6), (0, 0), 0.45)), (21, home, rest)]
    body = film(*[(i, p, *f) for i, _, p, *f in keys])
    arm = film(*[(i, dict(path=tuple(q)), *f) for i, q, _, *f in keys])
    add("whip", "whips", [{**p, "path": [tuple(q) for q in w["path"]]} for p, w in zip(body, arm)], hold="saw")
    # 주사: 약을 꺼내 제 목에 꽂고 밀어 넣는다. 등뼈가 솟고 몸이 부푼다
    up = P(REST, (1.7, 2.9), (0.3, 0.9), -0.05, -0.2)
    stab = P(REST, (1.25, 3.5), (0.5, 1.2), 0.12, 0.3)
    done = dict(stab, left=0.0, lean=0.2, b=(0.9, 1.7), jut=0.5)
    burst = P(WIDE, (-0.7, -0.4), (-1.1, -1.6), -0.22, -0.4, 0.0, 1.0)
    add("inject", "injects", film((0, rest), (3, pull), (4, pull), (8, up), (10, stab, fall), (11, stab), (17, done), (18, done), (21, burst, snap), (25, dict(burst, lean=-0.2)), (28, dict(rest, jut=0.6))))
    for i, p in enumerate(out[-29:]):
        p["hold"] = "syringe" if 3 <= i < 20 else ""
        if 11 <= i < 21:  # 부들부들 떤다
            p["lean"] += 0.035 * (1 if i % 2 else -1)
            p["b"] = (p["b"][0] + 0.12 * (1 if i % 2 else -1), p["b"][1])
    # 머리를 맞아 약을 놓치고 비틀거린다
    ouch = P([(0.5, 0.4), (-0.15, 0.6)], (2.0, 2.5), (-1.3, -1.8), -0.42, -0.6)
    bow = P([(0.3, 0.7), (-0.4, 0.6)], (0.9, 2.2), (0.2, 0.5), 0.5, 0.6)
    add("reel", "reels", film((0, dict(ouch, lean=-0.2)), (2, ouch, snap), (6, bow), (10, dict(bow, lean=0.55)), (14, rest)), hold="")
    run = []
    for i in range(16):  # 돌진: 큰 팔로 땅을 긁으며 톱을 뒤로 끈다
        ph = i / 16 * math.tau
        run.append(P(G.walk(i / 2, 0.95, 1.5, 0.3), (-0.9 + 0.12 * math.sin(ph * 2), -1.2), (0.95 + 0.4 * math.sin(ph), 0.35 + 0.5 * math.sin(ph)), 0.62 + 0.04 * math.sin(ph * 2)))
    add("run", "", run)
    sink = P([(0.95, 1.5), (0.1, 1.4)], (-0.8, -0.9), (-0.9, -1.1), 0.6)
    fly = P([(0.9, 1.4), (-0.3, 1.2)], (2.7, 3.1), (2.5, 3.0), 0.1)
    drop_ = P([(0.75, 0.9), (-0.2, 1.0)], (2.2, 2.6), (2.2, 2.7), 0.35)
    land = P([(1.05, 1.6), (-0.4, 1.4)], (0.9, 0.9), (1.0, 0.7), 0.75)
    add("leap", "leaps", film((0, rest), (4, sink), (5, dict(sink, lean=0.66)), (8, fly, snap), (12, drop_), (14, land, fall), (16, dict(land, lean=0.82)), (20, rest)))
    howl = dict(burst, jut=0.6)
    add("roar", "roars", film((0, rest), (5, P([(0.4, 0.8), (-0.3, 0.7)], (0.8, 1.6), (0.3, 1.0), 0.5, 0.5)), (8, howl, snap), (15, dict(howl, lean=-0.16)), (19, rest)), hold="saw")
    idle = []
    for i in range(16):
        q = math.sin(i / 16 * math.tau)
        idle.append(P(REST, (0.4 + 0.05 * q, 0.9 + 0.04 * q), (-0.72 - 0.05 * q, -0.3 - 0.08 * math.sin(i / 16 * math.tau - 0.8)), 0.21 + 0.02 * q, 0.06 * math.sin(i / 16 * math.tau - 1.0), 1.0, 0.1 * q))
    add("idle", "idles", idle)
    HALF_SETS["lie"] = len(out) - 1
    return out


def half(G):
    made = G.many([(half_cell, (G, *[p.get(k, d) for k, d in (("legs", None), ("a", None), ("b", None), ("lean", 0), ("hold", "saw"), ("path", None), ("nod", 0.0), ("left", 1.0), ("jut", 0.0))])) for p in half_poses(G)])
    G.SETS["final2"] = {**HALF_SETS, "gaits": 1, "kinds": 1, "cycles": [62.0], "wind": 7, "hit": 7}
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
