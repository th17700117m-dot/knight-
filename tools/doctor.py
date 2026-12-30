"""30일 의사의 첫 단계. flat.py의 붓으로 평평한 색면만 써서 그린다. gen_sprites.py 가 부른다.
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


def hexed(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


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
