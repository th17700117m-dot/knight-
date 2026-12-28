"""주인공, 좀비, 보스 그림을 만들어 art/*.png 로 저장한다. 실행: python3 tools/gen_sprites.py

사람은 머리 1 : 전체 약 7 비율이다. 칸 순서: 0~7 걷기, 8 공격 준비, 9 공격, 10 쓰러진 자세.
"""
import math

from PIL import Image

import numpy as np

from pixel import ART, Canvas, Mat, blotch, noise, ramp, sheet

FLESH = ramp("#8c2f35")
BLOOD = ramp("#6d1019")
BONE = ramp("#cfc3a2")
DARK = ramp("#1a1820")


# --- 무늬 -------------------------------------------------------------

def stains(amount=0.35, color=BLOOD, size=3.5):
    def f(u, v, n, seed):
        return [(blotch(u, v + 40, size, seed) > 1 - amount, color, -0.4)]
    return f


def torn(skin, amount=0.28):
    """해진 옷 사이로 살이 보인다"""
    def f(u, v, n, seed):
        b = blotch(u + 9, v + 30, 3.2, seed + 3)
        return [(b > 1 - amount, skin, 0), ((b > 1 - amount - 0.07) & (b <= 1 - amount), None, -2)] + stains(0.26)(u, v, n, seed)
    return f


def rotten(amount=0.26):
    def f(u, v, n, seed):
        b = blotch(u + 5, v + 20, 2.6, seed + 1)
        return [(blotch(u, v, 5, seed + 8) > 0.62, None, -0.9), (b > 1 - amount, FLESH, 0)]
    return f


def layers(*fs):
    return lambda u, v, n, seed: [x for f in fs for x in f(u, v, n, seed)]


def band(a, b, color, shift=0):
    return lambda u, v, n, seed: [((u >= n * a) & (u < n * b), color, shift)]


def seam(at=0.0, shift=-1.3):
    return lambda u, v, n, seed: [(np.abs(v - at) < 0.5, None, shift)]


def folds(step=4.0, shift=-0.8):
    """옷 주름"""
    return lambda u, v, n, seed: [((np.floor(u + v * 0.5) % step == 0) & (noise(np.floor(u), np.floor(v / 3), seed) > 0.35), None, shift)]


# --- 뼈대 -------------------------------------------------------------

BASE = dict(thigh=13.0, shin=13.0, torso=18.5, uarm=9.5, farm=9.5, neck=3.0, head=(4.2, 4.9),
            rthigh=(3.7, 2.8), rshin=(2.7, 1.9), chest=6.0, waist=4.7, rarm=(2.5, 2.0), rfarm=(2.0, 1.6), foot=5.0, hand=1.8)


def plan(k=1.0, **kw):
    p = {}
    for key, v in BASE.items():
        p[key] = tuple(x * k for x in v) if isinstance(v, tuple) else v * k
    p.update(kw)
    return p


def polar(p, a, r):
    """a=0 이면 아래, 양수면 앞(오른쪽)"""
    return (p[0] + math.sin(a) * r, p[1] + math.cos(a) * r)


def walk(i, stride=0.5, lift=0.75, base=0.12):
    p = i / 8 * math.tau
    legs = []
    for o in (0, math.pi):
        legs.append((math.sin(p + o) * stride + 0.04, base + max(0, math.cos(p + o)) * lift))
    return legs


HIT = {}  # 그림마다 칸별 [머리, 몸통, 다리] 네모 (x, y, w, h). 발끝이 (0, 0)


def box(x0, y0, x1, y1):
    return tuple(round(float(v), 1) for v in (x0, y0, x1 - x0, y1 - y0))


class Man:
    """자세 하나를 계산해 두고, 부위를 차례로 그린다"""

    def hit(self, wide=0.0, front=0.0):
        """총알이 맞는 네모 세 개. 그린 뼈대에서 바로 뽑으니 그림과 어긋나지 않는다"""
        p, (hx, hy), (nx, ny), (sx, sy) = self.p, self.hip, self.neck, self.skull
        rx, ry = p["head"]
        waist = hy + p["waist"] * 0.3
        chin = sy + ry * 1.02
        xs = [hx] + [q[0] for leg in self.legs for q in leg[:2]]
        r = p["rthigh"][0]
        mid = (self.shoulder[0] + hx) / 2
        half_w = max(p["chest"], abs(self.shoulder[0] - hx) / 2 + p["waist"]) + wide
        return [box(sx - rx, sy - ry * 1.15, sx + rx * 1.1, chin), box(mid - half_w, chin, mid + half_w + front, waist),
                box(min(xs) - r * 0.8, waist, max(xs) + r, 0)]

    def __init__(self, c, p, legs, lean=0.0, head_lean=0.0, crouch=0.0):
        self.c, self.p = c, p
        j = []
        for a, k in legs:
            a += crouch * 0.5
            k += crouch
            knee = polar((0, 0), a, p["thigh"])
            ankle = polar(knee, a - k, p["shin"])
            j.append((knee, ankle, a - k))
        low = max(x[1][1] for x in j) + p["rshin"][1]
        self.hip = (0.0, -low)
        self.legs = [((x[0][0], x[0][1] - low), (x[1][0], x[1][1] - low), x[2]) for x in j]
        self.neck = polar(self.hip, math.pi - lean, p["torso"])
        self.shoulder = polar(self.hip, math.pi - lean, p["torso"] * 0.88)
        self.skull = polar(self.neck, math.pi - lean - head_lean, p["neck"] + p["head"][1] * 0.8)

    def leg(self, i, pants, boot, shoe=True):
        c, p = self.c, self.p
        knee, ankle, a = self.legs[i]
        hip = (self.hip[0] + (0.6 if i == 0 else -0.6), self.hip[1])
        c.limb(hip, knee, *p["rthigh"], pants)
        c.limb(knee, ankle, *p["rshin"], pants)
        toe_a = min(0.0, a) * 0.6
        heel = (ankle[0] - p["foot"] * 0.22, ankle[1] + p["rshin"][1] * 0.1)
        toe = (ankle[0] + math.cos(toe_a) * p["foot"] * 0.85, ankle[1] - math.sin(toe_a) * p["foot"] * 0.5 + p["rshin"][1] * 0.15)
        if shoe:
            c.limb((ankle[0], ankle[1] - p["rshin"][1] * 2.2), ankle, p["rshin"][1] * 1.12, p["rshin"][1] * 1.12, boot)
        c.limb(heel, toe, p["rshin"][1] * 1.02, p["rshin"][1] * 0.8, boot)

    def body(self, shirt, pants=None):
        c, p = self.c, self.p
        if pants:
            c.limb((self.hip[0], self.hip[1] + 1), (self.hip[0], self.hip[1] - 2.5), p["waist"] * 0.96, p["waist"], pants)
        top = polar(self.hip, math.pi - math.atan2(self.neck[0] - self.hip[0], self.hip[1] - self.neck[1]), p["torso"] - p["chest"] * 0.8)
        c.limb(top, (self.hip[0], self.hip[1] - p["waist"] * 0.6), p["chest"], p["waist"], shirt)

    def arm(self, a, b, sleeve, hand, fore=None, off=0.0, claw=False):
        """a: 위팔 각도, b: 아래팔 각도"""
        c, p = self.c, self.p
        s = (self.shoulder[0] + off, self.shoulder[1] + 1.0)
        e = polar(s, a, p["uarm"])
        w = polar(e, b, p["farm"])
        c.limb(s, e, *p["rarm"], sleeve)
        c.limb(e, w, *p["rfarm"], fore or sleeve)
        tip = polar(w, b, p["hand"] * 0.9)
        c.limb(w, tip, p["hand"], p["hand"] * 0.85, hand)
        if claw:
            for k in (-0.5, 0.0, 0.5):
                q = polar(tip, b + k, p["hand"] * 1.7)
                c.line(tip, q, tuple(hand.ramp[1]))
        return w

    def head(self, skin, hair=None, hat=None):
        c, p = self.c, self.p
        x, y = self.skull
        rx, ry = p["head"]
        c.limb(self.neck, (x - rx * 0.15, y + ry * 0.4), rx * 0.52, rx * 0.5, skin)
        c.limb((x, y - ry * 0.2), (x + rx * 0.12, y + ry * 0.32), rx, rx * 0.8, skin)
        if hair:
            hair(c, x, y, rx, ry)


# --- 머리 -------------------------------------------------------------

def short_hair(col):
    m = Mat(col)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.25, y - ry * 0.55), (x + rx * 0.35, y - ry * 0.68), rx * 0.82, rx * 0.62, m, False)
        c.limb((x - rx * 0.62, y - ry * 0.4), (x - rx * 0.6, y + ry * 0.15), rx * 0.42, rx * 0.3, m, False)
    return f


def long_hair(col):
    m = Mat(col, folds(3, -1))

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.3, y - ry * 0.7), rx * 0.9, rx * 0.62, m, False)
        c.limb((x - rx * 0.6, y - ry * 0.4), (x - rx * 0.95, y + ry * 1.7), rx * 0.62, rx * 0.35, m, False)
    return f


def patchy(col):
    m = Mat(col)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.55, y - ry * 0.45), (x - rx * 0.1, y - ry * 0.75), rx * 0.5, rx * 0.4, m, False)
        c.dot(x + rx * 0.3, y - ry * 0.95, "#7a2028", 2, 1)
    return f


def undead_face(c, x, y, rx, ry, eye="#ffe06a", jaw=True):
    k = rx / 4.2
    n = max(1, round(k))
    c.dot(x + rx * 0.2, y - ry * 0.18, "#17101a", max(3, round(3 * k)), max(2, round(1.6 * k)))
    c.dot(x + rx * 0.45, y - ry * 0.14, eye, n, n)
    if jaw:
        c.dot(x + rx * 0.3, y + ry * 0.36, "#2a070c", max(3, round(2.6 * k)), max(2, round(1.8 * k)))
        c.dot(x + rx * 0.5, y + ry * 0.36, "#d8ceb0", n, n)
        c.dot(x + rx * 0.35, y + ry * 0.8, "#7c1820", max(2, round(2 * k)), n)


def living_face(c, x, y, rx, ry):
    c.dot(x + rx * 0.42, y - ry * 0.12, "#241c24", 1, 1)
    c.dot(x + rx * 0.2, y - ry * 0.34, "#4a3428", 3, 1)
    c.dot(x + rx * 0.98, y + ry * 0.08, "#b98563", 1, 1)
    c.dot(x + rx * 0.42, y + ry * 0.5, "#7c4a40", 2, 1)


# --- 주인공 -----------------------------------------------------------

JACKET = Mat("#50616b", layers(seam(1.2, -1.6), folds(5), band(0.86, 1.0, ramp("#2e2620"))), seed=3)
SLEEVE = Mat("#50616b", folds(4), seed=4)
JEANS = Mat("#39405a", layers(folds(5), band(0.0, 0.08, None, -1)), seed=5)
BOOTS = Mat("#3c2f28", seed=6)
SKIN = Mat("#c99470")
GLOVE = Mat("#2c2a30")


def hero_head(m):
    m.head(SKIN, short_hair("#3a2a22"))
    x, y = m.skull
    living_face(m.c, x, y, *m.p["head"])
    rx, ry = m.p["head"]
    m.c.dot(x - rx * 0.1, y + ry * 0.62, "#7d5a48", 4, 1)
    # 목에 두른 붉은 천: 어두운 화면에서 주인공을 바로 찾게 해 준다
    red = Mat("#a03028", folds(3))
    m.c.limb((m.neck[0] - 2, m.neck[1] + 1.5), (m.neck[0] + 2.4, m.neck[1] + 0.6), 2.3, 2.0, red)
    m.c.limb((m.neck[0] - 3, m.neck[1] + 1.5), (m.neck[0] - 6.5, m.neck[1] + 5.0), 1.5, 0.9, red)


def hero(path="hero.png", head=None, pack_color="#5d5136"):
    head = head or hero_head

    def frame(legs, lean, crouch=0.0):
        c = Canvas(72, 72, 36, 69)
        m = Man(c, plan(), legs, lean, -lean * 0.4, crouch)
        m.leg(1, JEANS, BOOTS)
        pack = Mat(pack_color, layers(band(0.3, 0.38, None, -2), folds(5)), seed=9)
        back = m.shoulder
        c.limb((back[0] - 6.2, back[1] + 1.5), (back[0] - 6.8, back[1] + 10), 3.4, 3.8, pack)
        m.leg(0, JEANS, BOOTS)
        m.body(JACKET, JEANS)
        c.line((back[0] - 4, back[1] - 1), (back[0] - 1.5, back[1] + 9), "#463c26")
        head(m)
        return c.image()

    stand = [(0.16, 0.12), (-0.14, 0.10)]
    rows = [
        [frame(walk(i, 0.52, 0.7), 0.05) for i in range(8)],
        [frame(walk(i, 0.85, 1.35, 0.25), 0.28) for i in range(8)],
        [frame(stand, 0.03), frame([(0.9, 1.3), (-0.1, 0.8)], 0.1)] + [roll_frame(k) for k in range(4)] + [frame(stand, 0.03), kneel(head)],
    ]
    sheet(rows, path)


def kneel(head):
    """쓰러지기 직전: 한쪽 무릎을 꿇고 고개를 숙인다"""
    c = Canvas(72, 72, 36, 69)
    m = Man(c, plan(), [(1.4, 1.45), (-0.05, 1.5)], 0.42, 0.45)
    m.arm(0.35, 0.5, SLEEVE, GLOVE, off=1.5)
    m.leg(1, JEANS, BOOTS)
    m.leg(0, JEANS, BOOTS)
    m.body(JACKET, JEANS)
    head(m)
    m.arm(0.75, 1.0, SLEEVE, GLOVE, off=-1.0)
    return c.image()


def survivor_head(m):
    m.head(Mat("#b9835f"), short_hair("#6b5a48"))
    x, y = m.skull
    rx, ry = m.p["head"]
    living_face(m.c, x, y, rx, ry)
    m.c.limb((x + rx * 0.1, y + ry * 0.75), (x + rx * 0.6, y + ry * 0.6), 2.0, 1.6, Mat("#6b5a48", folds(2)))
    cap = Mat("#56613c", folds(4))
    m.c.limb((x - rx * 0.5, y - ry * 0.75), (x + rx * 0.4, y - ry * 0.8), 3.2, 2.9, cap)
    m.c.limb((x + rx * 0.6, y - ry * 0.55), (x + rx * 1.7, y - ry * 0.4), 1.0, 0.7, cap)


def survivor():
    global JACKET, JEANS
    keep = JACKET, JEANS
    JACKET, JEANS = Mat("#8a5b30", layers(folds(5), band(0.45, 0.52, ramp("#3a2a1a"))), seed=31), Mat("#4a4a3c", folds(5), seed=32)
    hero("survivor.png", survivor_head, "#3f4a3a")
    JACKET, JEANS = keep


def flyer(path, body, wing_color, beak, eye, owl=False):
    row = []
    feather = Mat(body, folds(2, -1), spread=0.8, seed=14)
    far = Mat(wing_color, folds(2, -1))
    for i in range(8):
        c = Canvas(56, 48, 28, 28)
        up = math.cos(i / 8 * math.tau)

        def wing(m, k):
            for j in range(5):
                q = j / 4
                e = (-13 + q * 9, -12 * up - 2 + q * (4 + 5 * up) + k)
                c.limb((1 - q * 4, -1), e, 2.2, 0.9, m)
        wing(far, -2)
        if owl:
            c.limb((-3, 2), (-10, 6), 2.6, 1.8, feather)
            c.limb((-3, 1), (4, -1), 5.0, 5.0, feather)
            c.limb((2, 1), (4, 2), 3.0, 2.6, Mat("#c8b89a", folds(2, -1)))
            c.limb((7, -6), (8, -6), 5.0, 4.8, feather)
            c.limb((8.5, -5.6), (9, -5.6), 3.6, 3.4, Mat("#c8b89a"))
            c.poly([(3, -9), (3.5, -14), (6.5, -10.5)], feather)
            c.poly([(9, -10.5), (12, -14), (12.2, -9)], feather)
            for x in (7, 11):
                c.dot(x, -7, eye, 2, 2)
                c.dot(x + 1, -6, "#15131c")
            c.dot(9.6, -4.4, beak, 1, 3)
        else:
            c.limb((-3, 1), (-13, 3), 2.4, 1.6, feather)
            c.limb((-5, 0), (5, -1), 3.8, 3.4, feather)
            c.limb((5, -2), (9, -4), 3.0, 2.8, feather)
            c.limb((11, -3.6), (15.5, -2.4), 1.4, 0.6, Mat(beak))
            c.dot(9.5, -5, eye, 1, 1)
        c.line((-1, 4), (0, 7), "#8a7a5a")
        c.line((2, 4), (3, 7), "#8a7a5a")
        wing(feather, 0)
        row.append(c.image())
    sheet([row], path)


def boar():
    """0~7 달리기, 8 서기"""
    row = []
    coat = Mat("#5a4334", layers(folds(3, -0.7)), seed=21)
    dark = Mat("#3b2c24", folds(3, -0.6), spread=0.6, seed=22)
    for i in range(9):
        c = Canvas(72, 44, 36, 41)
        ph = i / 8 * math.tau
        hop = abs(math.sin(ph)) * 1.6 if i < 8 else 0
        fx, bx, y = 9.0, -11.0, -15 - hop

        def leg(x, off, m):
            a = math.sin(ph + off) * 0.7 if i < 8 else 0.05
            knee = polar((x, y + 3), a, 6)
            foot = polar(knee, a - (0.2 + max(0, math.cos(ph + off)) * 0.8 if i < 8 else 0.1), 6)
            foot = (foot[0], min(foot[1], -1.2))
            c.limb((x, y + 2), knee, 3.2, 1.9, m)
            c.limb(knee, foot, 1.8, 1.3, m)
            c.limb(foot, (foot[0] + 1.5, foot[1]), 1.3, 1.1, Mat("#201a18"))
        leg(fx - 1, 1.2, dark)
        leg(bx + 1, 4.0, dark)
        c.limb((bx - 6, y - 3), (bx - 10, y + 1), 0.9, 0.7, dark)
        c.limb((bx, y), (fx, y - 1), 7.0, 8.0, coat)
        for k in range(9):
            x = bx - 3 + k * 2.8
            c.line((x, y - 7), (x - 1.5, y - 11), "#2a201c")
        c.limb((fx + 4, y - 0.5), (fx + 12, y + 1.5), 6.2, 4.4, coat)
        c.limb((fx + 13, y + 2.5), (fx + 18, y + 3.5), 3.4, 2.6, coat)
        c.limb((fx + 20, y + 3.4), (fx + 20.4, y + 3.6), 2.2, 2.2, Mat("#8a5a50"))
        c.poly([(fx + 5, y - 5), (fx + 4, y - 11), (fx + 9, y - 6)], dark)
        c.dot(fx + 12, y - 1, "#e8d8a0", 2, 1)
        c.line((fx + 15, y + 5.5), (fx + 17.5, y + 0.5), "#f0e8d0")
        c.line((fx + 16, y + 5.5), (fx + 18.5, y + 0.5), "#d8ceb0")
        leg(fx + 1, 0.0, coat)
        leg(bx - 1, 2.8, coat)
        row.append(c.image())
    sheet([row], "boar.png")


def roll_frame(k):
    c = Canvas(72, 72, 36, 69)
    a = k * math.pi / 2
    o = (0, -13)

    def at(x, y):
        return (o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a))
    c.limb(at(-6, -2), at(3, -8), 6, 5.6, JACKET)
    c.limb(at(-5, 3), at(6, 6), 4, 3.4, JEANS)
    c.limb(at(6, 6), at(0, 10), 3, 2.4, JEANS)
    c.limb(at(0, 10), at(5, 11), 2.1, 1.8, BOOTS)
    c.limb(at(7, -4), at(8, -3), 4.3, 4.0, SKIN)
    c.limb(at(7.5, -7), at(10, -4), 3.2, 2.6, Mat("#3a2a22"), False)
    c.limb(at(2, -6), at(8, 4), 2.4, 2.0, SLEEVE)
    return c.image()


# --- 좀비 -------------------------------------------------------------

def zombie_rows(variants, path, size=(72, 72), origin=(36, 69), **style):
    rows = []
    for v in variants:
        s = {**style, **v}
        rows.append([zombie_frame(s, i, size, origin) for i in range(11)])
    HIT[path[:-4]] = [zombie_frame({**style, **variants[0]}, i, size, origin, True) for i in range(11)]
    sheet(rows, path)


def zombie_frame(s, i, size, origin, only_hit=False):
    c = Canvas(size[0], size[1], origin[0], origin[1])
    p = s.get("plan", plan())
    seed = s.get("seed", 1)
    skin = Mat(s["skin"], rotten(s.get("rot", 0.24)), seed=seed)
    shirt = Mat(s["shirt"], layers(s.get("shirt_detail", folds(5)), torn(skin.ramp, s.get("torn", 0.22))), seed=seed + 1)
    sleeve = Mat(s.get("sleeve", s["shirt"]), torn(skin.ramp, 0.25), seed=seed + 2)
    pants = Mat(s["pants"], layers(folds(5), torn(skin.ramp, 0.16)), seed=seed + 3)
    boot = Mat(s.get("boot", "#2a2426"), seed=seed + 4)
    lean, stride = s.get("lean", 0.2), s.get("stride", 0.36)
    ph = i / 8 * math.tau
    if i < 8:
        legs = walk(i, stride, s.get("lift", 0.45), s.get("knee", 0.16))
        arms = [(s.get("arm", 1.15) + 0.1 * math.sin(ph), s.get("fore", 1.5) + 0.12 * math.cos(ph)),
                (s.get("arm2", 0.75) + 0.12 * math.cos(ph), s.get("fore2", 1.25) + 0.15 * math.sin(ph))]
        head_lean = s.get("head_lean", 0.25) + 0.05 * math.sin(ph)
        lean += 0.03 * math.sin(ph * 2)
    elif i == 8:
        legs, arms, head_lean = [(0.35, 0.3), (-0.4, 0.15)], [(2.5, 2.9), (2.2, 2.7)], -0.15
        lean -= 0.25
    elif i == 9:
        legs, arms, head_lean = [(0.6, 0.5), (-0.5, 0.2)], [(1.35, 1.45), (1.1, 1.3)], 0.35
        lean += 0.22
    else:
        legs, arms, head_lean, lean = [(0.12, 0.2), (-0.2, 0.05)], [(0.5, 0.2), (-0.35, -0.6)], 0.1, 0.0
    m = Man(c, p, legs, lean, head_lean)
    if only_hit:
        return m.hit(s.get("wide", 0.0), s.get("front", 0.0))
    bare = s.get("bare_arm", False)
    fore = skin if bare or s.get("short", True) else sleeve
    m.arm(*arms[1], skin if bare else sleeve, skin, fore, 0.8, claw=True)
    m.leg(1, pants, boot)
    if s.get("before_body"):
        s["before_body"](m, seed)
    m.leg(0, pants, boot)
    m.body(shirt, pants)
    if s.get("on_body"):
        s["on_body"](m, seed, i)
    m.head(skin, s.get("hair"))
    if s.get("face", True):
        undead_face(c, *m.skull, *p["head"], eye=s.get("eye", "#ffe06a"), jaw=s.get("jaw", True))
    if s.get("on_head"):
        s["on_head"](m, seed, i)
    m.arm(*arms[0], skin if bare else sleeve, skin, fore, -0.6, claw=True)
    if s.get("on_top"):
        s["on_top"](m, seed, i)
    return c.image()


def ribs(m, seed, i, k=1.0):
    """뜯겨 나간 옆구리로 갈비뼈가 보인다"""
    x, y = (m.shoulder[0] + m.hip[0]) / 2 + 1, (m.shoulder[1] + m.hip[1]) / 2
    m.c.limb((x, y - 2.5 * k), (x - 0.5, y + 2.5 * k), 3.2 * k, 2.8 * k, Mat("#6a1a20"))
    for j in range(3):
        yy = y - 2.6 * k + j * 2.3 * k
        m.c.line((x - 2 * k, yy + 0.5), (x + 2.2 * k, yy), "#cfc3a2", max(1, int(k)))


def tie(m, seed, i):
    a, b = m.neck, m.hip
    x = a[0] + 3.2
    m.c.line((x, a[1] + 3), (x - 1.5, (a[1] + b[1]) / 2 + 2), "#7a2430", 2)
    m.c.line((a[0] + 1, a[1] + 2.5), (a[0] + 4, a[1] + 2), "#d8d4cc")


def vest(m, seed, i):
    v = Mat("#c06a28", layers(band(0.45, 0.6, ramp("#d8d6a8")), stains(0.3)), seed=seed)
    m.c.limb((m.shoulder[0] + 0.5, m.shoulder[1] + 2.5), (m.hip[0], m.hip[1] - 4), 6.3, 5.2, v)


def helmet(col):
    mt = Mat(col, stains(0.15))

    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.limb((x - rx * 0.35, y - ry * 0.6), (x + rx * 0.4, y - ry * 0.62), rx * 0.95, rx * 0.85, mt)
        m.c.line((x - rx * 0.5, y - ry * 0.15), (x + rx * 1.5, y - ry * 0.18), tuple(mt.ramp[1]))
    return f


def skirt(col):
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 4.5, y - 3), (x + 4.5, y - 3), (max(k[0][0], k[1][0]) + 4, y + 11), (min(k[0][0], k[1][0]) - 4, y + 12)], mt)
    return f


def gown_top(m, seed, i):
    x, y = m.hip
    k = m.legs[0][0], m.legs[1][0]
    mt = Mat("#8fa6a2", layers(folds(3), stains(0.35)), seed=seed)
    m.c.poly([(x - 5, y - 4), (x + 5, y - 4), (max(k[0][0], k[1][0]) + 3.5, y + 13), (min(k[0][0], k[1][0]) - 3.5, y + 11)], mt)


def belly(m, seed, i):
    k = 1.0 + (0.12 if i == 8 else 0.0)
    x, y = m.hip[0] + 3.0, m.hip[1] - 9
    hot = ramp("#e07a2c")

    def boils(u, v, n, s):
        b = blotch(u + 3, v + 20, 3.6, s + 2)
        return [(blotch(u, v, 5, s) > 0.6, None, -0.8), (b > 0.66, hot, 1.2), (b > 0.8, ramp("#ffc860"), 1.5)]
    m.c.limb((x - 1, y - 2), (x, y + 3), 9.6 * k, 10.4 * k, Mat("#6e4a40", boils, spread=0.5, seed=seed))


def plates(m, seed, i):
    """폭동 진압복: 가슴판, 어깨, 허벅지 판. 다리 안쪽은 비어 있다"""
    steel = Mat("#6d7686", layers(band(0.42, 0.5, None, -2), stains(0.16)), spread=0.7, seed=seed)
    m.c.limb((m.shoulder[0] + 0.8, m.shoulder[1] + 2.5), (m.hip[0] + 0.5, m.hip[1] - 4.5), 6.7, 5.3, steel)
    m.c.dot(m.shoulder[0] + 1, m.shoulder[1] + 5, "#c8ccd8", 5, 2)
    m.c.limb((m.shoulder[0] - 2, m.shoulder[1] - 0.5), (m.shoulder[0] - 1, m.shoulder[1] + 2.5), 3.3, 2.9, steel)


def visor(m, seed, i):
    steel = Mat("#59616f", stains(0.12), spread=0.7, seed=seed)
    x, y = m.skull
    rx, ry = m.p["head"]
    m.c.limb((x - 0.6, y - 1.4), (x, y + 1.2), rx * 1.14, rx * 1.0, steel)
    m.c.poly([(x + 0.4, y - 2.6), (x + rx * 1.35, y - 2.0), (x + rx * 1.25, y + 1.6), (x + 0.4, y + 1.6)], Mat("#24303c", spread=0.9))
    m.c.dot(x + 2, y - 1, "#ff5a40", 2, 1)
    m.c.line((x + 1, y - 2.4), (x + 3, y - 2.4), "#8fb0c0")


def sac(m, seed, i):
    """부풀어 오른 목 주머니"""
    k = 1.35 if i == 8 else 1.0
    g = Mat("#8fbf3c", lambda u, v, n, s: [(blotch(u, v + 9, 2.4, s) > 0.6, ramp("#d8f06a"), 1)], seed=seed)
    m.c.limb((m.neck[0] + 2.5, m.neck[1] - 1), (m.neck[0] + 3.2, m.neck[1] + 1.5), 3.4 * k, 2.8 * k, g)


def drool(m, seed, i):
    x, y = m.skull
    m.c.line((x + 3.6, y + 3), (x + 3.8, y + 7), "#a8d84a")


def zombies():
    grey = "#7d8a70"
    zombie_rows([
        dict(seed=11, skin=grey, shirt="#a7a596", pants="#34363f", hair=short_hair("#2b2422"), on_body=tie),
        dict(seed=23, skin="#8a8c78", shirt="#6d4a48", pants="#3b4258", hair=patchy("#3a3028"), on_body=ribs),
        dict(seed=37, skin="#84907c", shirt="#5c6b58", pants="#4a3f36", hair=None, on_body=vest, on_head=helmet("#c8a03a")),
        dict(seed=41, skin="#93907e", shirt="#6b5876", pants="#93907e", hair=long_hair("#4a3226"), before_body=skirt("#3c3350")),
        dict(seed=53, skin="#8c9a90", shirt="#8fa6a2", pants="#8c9a90", boot="#8c9a90", hair=patchy("#5a5048"), on_body=gown_top, bare_arm=True),
    ], "walker.png")
    zombie_rows([
        dict(seed=61, skin="#9a8b72", shirt="#7c3230", pants="#2c2e38", hair=short_hair("#1e1a1c")),
        dict(seed=67, skin="#948f7c", shirt="#3f5668", pants="#55504a", hair=patchy("#4a3a28"), bare_arm=True),
    ], "runner.png", plan=plan(0.97, chest=5.4, waist=4.0), lean=0.5, stride=0.85, lift=1.2, knee=0.35, head_lean=-0.25, arm=-0.3, fore=0.9, arm2=1.3, fore2=1.9)
    zombie_rows([dict(seed=71, skin="#93765e", shirt="#5c5044", pants="#3a342e", hair=None)], "bomber.png",
                plan=plan(1.0, rthigh=(4.6, 3.6), rshin=(3.3, 2.4)), lean=-0.05, stride=0.3, on_body=belly, wide=1.0, front=6.0, arm=0.6, fore=0.9, arm2=0.3, fore2=0.6)
    zombie_rows([dict(seed=83, skin="#6f9080", shirt="#3c3a4c", pants="#2f3040", hair=None)], "spitter.png",
                plan=plan(1.04, chest=5.0, waist=3.7, neck=5.0, uarm=11.5, farm=12.0, rarm=(2.0, 1.6), rfarm=(1.7, 1.3)),
                size=(76, 76), origin=(38, 73), lean=0.32, bare_arm=True, on_body=ribs, on_head=sac, on_top=drool, arm=0.5, fore=0.8, arm2=0.2, fore2=0.5, eye="#d0ff60")
    zombie_rows([dict(seed=97, skin="#76806c", shirt="#363b46", pants="#2c303a", boot="#1c1d24", hair=None)], "armor.png",
                plan=plan(1.05, rthigh=(3.9, 3.0)), size=(76, 76), origin=(38, 73), lean=0.1, stride=0.3, short=False, torn=0.05, on_body=plates, on_head=visor, face=False, arm=0.9, fore=1.35)


# --- 짐승 -------------------------------------------------------------

def dog():
    rows = []
    for seed, fur in ((5, "#5c4a40"), (8, "#46464e")):
        row = []
        for i in range(11):
            c = Canvas(72, 44, 36, 41)
            ph = i / 8 * math.tau
            hop = abs(math.sin(ph)) * 2.0 if i < 8 else (0 if i != 9 else 3)
            coat = Mat(fur, layers(rotten(0.26), folds(3, -0.6)), seed=seed)
            dark = Mat(fur, spread=0.5, seed=seed)
            dark.ramp = (dark.ramp * 0.72).astype(int)
            pitch = 0.10 * math.sin(ph) if i < 8 else (0.22 if i == 8 else -0.2 if i == 9 else 0)
            fx, bx = 11.0, -12.0
            fy, by = -18 - hop + pitch * 11, -17 - hop - pitch * 11

            def leg(x, y, off, front, m):
                a = math.sin(ph + off) * 0.75 if i < 8 else ((0.9 if front else -0.8) if i == 9 else (0.15 if front else 0.35))
                k = 0.3 + max(0, math.cos(ph + off)) * 0.9 if i < 8 else 0.35
                knee = polar((x, y), a, 8.5)
                foot = polar(knee, a - k if front else a + k * 0.9 - 0.55, 8.5)
                if foot[1] > -1.2:
                    foot = (foot[0], -1.2)
                c.limb((x, y), knee, 3.4 if not front else 2.8, 1.8, m)
                c.limb(knee, foot, 1.7, 1.1, m)
                c.limb(foot, (foot[0] + 2, foot[1]), 1.2, 1.0, m)
            leg(fx - 1, fy, 1.2, True, dark)
            leg(bx + 1, by, 4.0, False, dark)
            c.limb((bx - 3, by - 2), (bx - 12, by - 5 + 2 * math.sin(ph)), 1.6, 0.7, coat)
            c.limb((bx, by - 1), (0, (fy + by) / 2), 4.6, 4.2, coat)
            c.limb((0, (fy + by) / 2), (fx, fy - 0.5), 4.8, 6.2, coat)
            c.limb((1, (fy + by) / 2 + 0.5), (6, fy + 1), 3.0, 3.2, Mat("#6a1a20"))
            for j in range(4):
                c.line((0.5 + j * 2, fy - 2.5), (0 + j * 2, fy + 3), "#cfc3a2")
            nx, ny = fx + 8, fy - 7 + (3 if i == 9 else 0)
            c.limb((fx + 1, fy - 2), (nx, ny), 4.4, 3.4, coat)
            c.limb((nx, ny), (nx + 2, ny), 4.0, 3.6, coat)
            c.limb((nx + 2, ny + 0.6), (nx + 9, ny + 1.6), 2.5, 1.6, coat)
            c.limb((nx + 2, ny + 4), (nx + 7.5, ny + (6.5 if i in (8, 9) else 5)), 1.4, 0.9, coat)
            c.line((nx + 4, ny + 3.6), (nx + 9, ny + 3.4), "#d8ceb0")
            c.dot(nx + 9.5, ny + 0.6, "#120e14", 2, 2)
            c.poly([(nx - 2, ny - 2.5), (nx - 2.5, ny - 8), (nx + 2, ny - 3)], dark)
            c.dot(nx + 2.5, ny - 1.5, "#ff5a3a", 2, 1)
            leg(fx + 1, fy, 0.0, True, coat)
            leg(bx - 1, by, 2.8, False, coat)
            row.append(c.image())
            if seed == 5:
                HIT.setdefault("dog", []).append([box(nx - 3, ny - 5, nx + 10, ny + 6), box(bx - 4, min(fy, by) - 6, fx + 4, max(fy, by) + 5),
                                                  box(bx - 5, max(fy, by) + 5, fx + 5, 0)])
        rows.append(row)
    sheet(rows, "dog.png")


def bird():
    row = []
    feather = Mat("#3f3b4c", layers(folds(2, -1), rotten(0.12)), spread=0.8, seed=4)
    far = Mat("#2c2936", folds(2, -1))
    for i in range(11):
        c = Canvas(56, 48, 28, 28)
        up = math.cos(i / 8 * math.tau) if i < 8 else (0.9 if i == 8 else -0.2)
        dive = i == 9

        def wing(m, k):
            tip = (-10 if not dive else -18, -13 * up - 2 if not dive else -7)
            for j in range(5):
                q = j / 4
                e = (tip[0] - 4 + q * 9, tip[1] + q * (4 + 5 * up) + k)
                c.limb((2 - q * 4, -1), e, 2.2, 0.9, m)
        wing(far, -2)
        c.limb((-3, 1), (-14, 3), 2.6, 1.6, feather)
        c.limb((-5, 0), (5, -1), 4.2, 3.8, feather)
        c.limb((-1, 1.5), (2, 2), 2.0, 1.8, Mat("#6a1a20"))
        c.limb((5, -2), (9, -4), 3.2, 3.0, feather)
        c.limb((11, -3.6), (16, -2 if not dive else -1), 1.5, 0.6, Mat("#8a7a5a"))
        c.dot(9.5, -5, "#ff4a30", 2, 2)
        c.line((-1, 4), (1, 8), "#8a7a5a")
        c.line((2, 4), (4, 8), "#8a7a5a")
        wing(feather, 0)
        row.append(c.image())
        HIT.setdefault("bird", []).append([box(6, -8, 14, 0), box(-12, -6, 6, 6), box(-3, 6, 5, 8)])
    sheet([row], "bird.png")


# --- 보스 -------------------------------------------------------------

def giant():
    """10일: 차를 던지는 거구"""
    def scraps(m, seed, i):
        ribs(m, seed, i, 1.9)
        x, y = m.hip
        for k in range(3):
            m.c.line((x - 9 + k * 9, y - 8), (x - 6 + k * 9, y - 2), "#39343c", 2)
        chain = "#8a8f9c"
        a = m.shoulder
        for k in range(12):
            m.c.dot(a[0] - 9 + k * 1.7, a[1] + 2 + k * 2.0, chain if k % 2 else "#5a5e6a", 2, 2)
    zombie_rows([dict(seed=131, skin="#857a72", shirt="#6f655f", pants="#3a3944", hair=None)], "boss10.png",
                plan=dict(thigh=19, shin=19, torso=38, uarm=23, farm=24, neck=2, head=(6.6, 7.4), rthigh=(9, 7), rshin=(6.6, 5), chest=17, waist=12,
                          rarm=(8, 6.6), rfarm=(6.6, 7.4), foot=11, hand=6.5),
                size=(180, 160), origin=(90, 156), bare_arm=True, lean=0.28, stride=0.42, head_lean=0.25, on_body=scraps, arm=0.5, fore=0.8, arm2=0.1, fore2=0.5, rot=0.3, eye="#ff5a3a")


def shade():
    """20일: 어둠 속에서 덮치는 마르고 긴 놈"""
    def spikes(m, seed):
        for k in range(6):
            t = k / 5
            x = m.neck[0] + (m.hip[0] - m.neck[0]) * t - 6
            y = m.neck[1] + (m.hip[1] - m.neck[1]) * t
            m.c.limb((x, y), (x - 7 + abs(k - 2), y - 5), 1.8, 0.5, Mat("#8a8290"))

    def grin(m, seed, i):
        x, y = m.skull
        for k in range(6):
            m.c.dot(x + k * 1.2 - 0.5, y + 2.6 + (k % 2), "#e6dcc4", 1, 2)
        m.c.dot(x + 1.5, y - 2.6, "#ff3a34", 3, 2)
        m.c.dot(x + 4.5, y - 0.4, "#ff3a34", 2, 1)
    zombie_rows([dict(seed=151, skin="#4a4656", shirt="#4a4656", pants="#3a3646", boot="#3a3646", hair=None)], "boss20.png",
                plan=dict(thigh=26, shin=27, torso=33, uarm=27, farm=31, neck=7, head=(6.4, 8.2), rthigh=(5.4, 3.8), rshin=(3.6, 2.4), chest=9, waist=5.2,
                          rarm=(3.6, 2.8), rfarm=(2.8, 2.0), foot=10, hand=3.2),
                size=(180, 170), origin=(90, 166), bare_arm=True, lean=0.45, stride=0.5, lift=0.8, knee=0.4, head_lean=0.1, before_body=spikes,
                on_body=lambda m, s, i: ribs(m, s, i, 1.3), on_head=grin, face=False, arm=0.7, fore=0.5, arm2=0.4, fore2=0.2, rot=0.12, torn=0.0)


SUIT = Mat("#b0592a", layers(folds(5), band(0.62, 0.72, ramp("#d8d4a0"))), seed=171)
SUIT_LEG = Mat("#a35227", layers(folds(5), band(0.5, 0.62, ramp("#d8d4a0"))), seed=172)


def rescue_head(m):
    m.head(SKIN)
    x, y = m.skull
    rx, ry = m.p["head"]
    living_face(m.c, x, y, rx, ry)
    red = Mat("#a8322a", spread=0.7)
    m.c.limb((x - rx * 0.35, y - ry * 0.6), (x + rx * 0.4, y - ry * 0.62), rx * 1.02, rx * 0.9, red)
    m.c.line((x - rx * 0.6, y - ry * 0.14), (x + rx * 1.55, y - ry * 0.2), "#701c1a")
    m.c.dot(x + rx * 0.35, y - ry * 1.05, "#ece8d8", 3, 3)


def rescuer():
    """30일 1단계: 멀쩡해 보이는 구조대원 (팔은 총 그림에 붙어 있다)"""
    hits = []

    def frame(legs, lean):
        c = Canvas(72, 72, 36, 69)
        m = Man(c, plan(), legs, lean, 0)
        hits.append(m.hit())
        m.leg(1, SUIT_LEG, BOOTS)
        m.leg(0, SUIT_LEG, BOOTS)
        m.body(SUIT, SUIT_LEG)
        m.c.dot(m.shoulder[0] + 1, m.shoulder[1] + 4, "#ece8d8", 3, 3)
        rescue_head(m)
        return c.image()
    stand = [(0.16, 0.12), (-0.14, 0.10)]
    rolls = []
    global JACKET, SLEEVE, JEANS
    keep = JACKET, SLEEVE, JEANS
    JACKET, SLEEVE, JEANS = SUIT, SUIT, SUIT_LEG
    for k in range(4):
        rolls.append(roll_frame(k))
    JACKET, SLEEVE, JEANS = keep
    sheet([[frame(walk(i, 0.6, 0.9), 0.1) for i in range(8)], [frame(stand, 0.04)] + rolls + [frame(stand, 0.04)] * 3], "final1.png")
    HIT["final1"] = hits[:9]


def half():
    """30일 2단계: 앞쪽 절반은 사람, 뒤쪽 절반은 뒤틀린 살"""
    row = []
    meat = Mat("#8a5660", layers(rotten(0.4), folds(3)), seed=181)
    p = plan(1.22, chest=8.6, waist=6.2)
    big = plan(1.22, uarm=17, farm=19, rarm=(5.6, 4.8), rfarm=(4.8, 5.6), hand=4.6)
    for i in range(11):
        c = Canvas(112, 96, 56, 92)
        ph = i / 8 * math.tau
        lean = 0.22
        if i < 8:
            legs, a, b = walk(i, 0.5, 0.8, 0.25), (0.4 + 0.15 * math.sin(ph), 0.9), (-0.5 + 0.12 * math.cos(ph), 0.1)
        elif i == 8:
            legs, a, b, lean = [(0.4, 0.5), (-0.4, 0.4)], (2.7, 3.0), (-1.6, -2.2), 0.0
        elif i == 9:
            legs, a, b, lean = [(0.7, 0.6), (-0.6, 0.3)], (1.3, 1.5), (1.0, 1.4), 0.45
        else:
            legs, a, b, lean = [(0.12, 0.2), (-0.2, 0.05)], (0.5, 0.2), (-0.3, -0.5), 0.0
        m = Man(c, p, legs, lean, 0.05)
        HIT.setdefault("final2", []).append(m.hit(1.0))
        m.p = big
        m.arm(*b, meat, meat, meat, -3, claw=True)
        m.p = p
        m.leg(1, meat, meat, False)
        m.leg(0, SUIT_LEG, BOOTS)
        m.body(SUIT, SUIT_LEG)
        s, h = m.shoulder, m.hip
        c.limb((s[0] - 5, s[1] + 1), (h[0] - 4, h[1] - 4), 6.8, 4.6, meat)
        for k in range(4):
            c.limb((s[0] - 9, s[1] + k * 5), (s[0] - 15 + k, s[1] - 4 + k * 5), 1.8, 0.5, Mat("#cfc3a2"))
        rescue_head(m)
        x, y = m.skull
        rx, ry = p["head"]
        c.limb((x - rx * 0.6, y - ry * 0.9), (x - rx * 0.45, y + ry * 0.7), rx * 0.75, rx * 0.65, meat)
        c.dot(x - 1, y - 2, "#ff3a30", 3, 2)
        hand = m.arm(*a, SUIT, GLOVE, None, 1.0)
        d = a[1]
        # 마체테
        n = polar(hand, d + 0.9, 3)
        e = polar(hand, d + 1.1, 24)
        c.limb(n, e, 1.6, 2.2, Mat("#a8b0bc", stains(0.3), spread=0.8))
        row.append(c.image())
    sheet([row], "final2.png")


def monster():
    """30일 3단계: 사람의 흔적이 거의 없는 괴물"""
    def more(m, seed):
        meat = Mat("#7c3c44", rotten(0.45), seed=seed)
        s = m.shoulder
        for k in range(5):
            a = 2.3 + k * 0.42
            q = polar((s[0] - 6, s[1] + 6), a + math.pi * 0.35, 22 + (k % 2) * 7)
            m.c.limb((s[0] - 6, s[1] + 6), q, 3.6, 0.7, Mat("#cfc3a2") if k % 2 else meat)

    def mouth(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        g = 4 if i in (8, 9) else 1
        m.c.limb((x + 1, y + 3), (x + 9, y + 4 + g), 4 + g * 0.6, 3 + g * 0.5, Mat("#2a060c"))
        for k in range(6):
            m.c.line((x + k * 2, y + 1), (x + k * 2 + 0.4, y + 4), "#e6dcc4")
            m.c.line((x + k * 2, y + 7 + g), (x + k * 2 + 0.4, y + 5 + g), "#e6dcc4")
        for ex, ey, w in ((2, -5, 3), (6, -3, 3), (-2, -3, 2), (4, -8, 2)):
            m.c.dot(x + ex, y + ey, "#ff3428", w, 2)

    def flesh(m, seed, i):
        ribs(m, seed, i, 2.1)
        s, h = m.shoulder, m.hip
        m.c.limb((s[0] - 10, s[1] + 14), (h[0] - 8, h[1] - 10), 5, 4, Mat("#a35227", torn(FLESH, 0.4), seed=seed))
        m.c.dot(s[0] + 3, s[1] + 3, "#ff5a40", 4, 4)
        m.c.dot(h[0] + 6, h[1] - 12, "#ff5a40", 3, 3)
    zombie_rows([dict(seed=191, skin="#84585c", shirt="#7c4a50", pants="#5c3a40", boot="#5c3a40", hair=None)], "final3.png",
                plan=dict(thigh=23, shin=22, torso=44, uarm=30, farm=33, neck=3, head=(9, 9.5), rthigh=(10, 7.5), rshin=(7, 5), chest=19, waist=12,
                          rarm=(8.5, 7), rfarm=(7.5, 8.5), foot=13, hand=7.5),
                size=(230, 190), origin=(115, 186), bare_arm=True, lean=0.34, stride=0.5, lift=0.7, knee=0.35, head_lean=0.3, before_body=more, on_body=flesh, on_head=mouth, face=False,
                arm=0.6, fore=0.7, arm2=0.2, fore2=0.4, rot=0.42)


# --- 총을 든 팔 ---------------------------------------------------------
# 위(-90도)에서 아래(90도)까지 5도마다 한 칸씩 미리 그려 둔다. 어깨가 칸의 가운데다.

STEPS = 37
STEEL = Mat("#4a4e5c", spread=0.75)
LIGHT_STEEL = Mat("#8a90a0", spread=0.6)
BLACK = Mat("#2a2b34", spread=0.9)
WOOD = Mat("#7a4a2c", folds(3, -0.7))
OLIVE = Mat("#59603f")
WHITE = Mat("#b8bcc8")
RED = Mat("#a03426")
BRASS = Mat("#c09040")


class Hold:
    """u는 총구 쪽, v는 아래쪽"""

    def __init__(self, c, a, grip=(0.0, 0.0)):
        self.c, self.cos, self.sin, self.grip, self.push = c, math.cos(a), math.sin(a), grip, 0.0

    def at(self, u, v):
        """grip은 돌아가는 중심(어깨에서 잰 자리), push는 무기를 앞으로 내민 거리"""
        u += self.push
        return (self.grip[0] + u * self.cos - v * self.sin, self.grip[1] + u * self.sin + v * self.cos)

    def q(self, u0, v0, u1, v1, mat, light=0.4):
        self.c.poly([self.at(u0, v0), self.at(u1, v0), self.at(u1, v1), self.at(u0, v1)], mat, light)

    def bar(self, u0, v0, u1, v1, r, mat):
        self.c.limb(self.at(u0, v0), self.at(u1, v1), r, r, mat, False)

    def arm(self, u, v, sleeve, off=0.0):
        s = (off, 0.0)
        h = self.at(u, v)
        dx, dy = h[0] - s[0], h[1] - s[1]
        n = min(math.hypot(dx, dy), 18.8)
        bend = math.acos(max(-1, min(1, n / 19.0)))
        a = math.atan2(dy, dx)
        best = max((a + bend, a - bend), key=math.sin)  # 팔꿈치는 아래로
        e = (s[0] + math.cos(best) * 9.5, s[1] + math.sin(best) * 9.5)
        self.c.limb(s, e, 2.6, 2.1, sleeve)
        self.c.limb(e, h, 2.1, 1.7, sleeve)
        self.c.limb(h, h, 1.9, 1.9, GLOVE)


def g_pistol(h):
    h.q(15, -3, 24.5, 0.6, STEEL)
    h.q(15, 0.4, 18, 5, BLACK)


def g_smg(h):
    h.q(3, -1.2, 10, 0.4, BLACK)
    h.q(9, -3, 23, 1.2, STEEL)
    h.q(23, -1.4, 28, 0.4, LIGHT_STEEL)
    h.q(15, 1, 18, 9, BLACK)
    h.q(10, 1, 13, 5.5, BLACK)


def g_shotgun(h):
    h.q(1, -1.4, 9, 3.6, WOOD)
    h.q(8, -2.6, 17, 1.8, STEEL)
    h.q(16, -2.2, 38, 0, LIGHT_STEEL)
    h.q(18, 0, 29, 2.8, WOOD)


def g_rifle(h):
    h.q(1, -2, 8, 3, BLACK)
    h.q(7, -2.8, 21, 1.8, STEEL)
    h.q(10, -4.6, 17, -3, BLACK)
    h.q(20, -2, 29, 1.4, BLACK)
    h.q(28, -1.2, 36, 0.4, LIGHT_STEEL)
    h.q(15, 1.6, 18.6, 9, STEEL)
    h.q(9.5, 1.6, 12, 6, BLACK)


def g_sniper(h):
    h.q(0, -1.8, 10, 3.4, OLIVE)
    h.q(9, -2, 26, 1.6, OLIVE)
    h.q(25, -1.2, 45, 0.4, LIGHT_STEEL)
    h.q(42, -1.8, 46, 1.0, BLACK)
    h.q(10, -6.4, 21, -3.4, BLACK)
    h.q(13, -3.4, 14.4, -2, STEEL)
    h.q(15, 1.4, 18, 5, BLACK)


def g_rpg(h, loaded=True):
    h.q(-15, -3.4, 27, 0.8, OLIVE)
    h.q(-19, -4.6, -14, 2, BLACK)
    h.q(1, -4, 9, 1.4, WOOD)
    h.q(10, 0.6, 13, 6, BLACK)
    h.q(17, 0.6, 19.4, 5, BLACK)
    h.q(12, -7, 15, -3.6, STEEL)
    if loaded:
        h.bar(29, -1.3, 34, -1.3, 3.2, OLIVE)
        h.bar(35, -1.3, 38, -1.3, 1.6, RED)


def g_bow(h, loaded=True):
    pts = [h.at(17.5 - 9 * (k / 10) ** 2, k * 2.2) for k in range(-10, 11)]
    for a, b in zip(pts, pts[1:]):
        h.c.limb(a, b, 1.2, 1.2, WOOD, False)
    pull = 5 if loaded else 8.5
    h.c.line(pts[0], h.at(pull, 0), "#d8d8e0")
    h.c.line(pts[-1], h.at(pull, 0), "#d8d8e0")
    if loaded:
        h.c.line(h.at(pull, 0), h.at(25, 0), "#b08a5a")
        h.q(24, -1.4, 28, 1.4, LIGHT_STEEL)


def g_flame(h):
    h.q(3, -3, 15, 2.4, RED)
    h.bar(8, 5, 17, 5, 2.8, OLIVE)
    h.q(15, -1.6, 32, 0.4, LIGHT_STEEL)
    h.q(31, -2.8, 36, 1.6, BLACK)
    h.c.dot(*h.at(37, 1), "#ffb040", 2, 2)


def g_lmg(h):
    h.q(0, -2, 8, 3.4, BLACK)
    h.q(7, -3.6, 24, 2.4, STEEL)
    h.q(23, -2.4, 43, 0.2, LIGHT_STEEL)
    h.q(24, -3, 33, 1, BLACK)
    h.q(12, 2.2, 21, 10, OLIVE)
    h.q(12, 2, 20, 3.4, BRASS)
    h.q(36, 0, 37.4, 8, STEEL)
    h.q(12, -6, 18, -4.6, BLACK)


def g_laser(h):
    h.q(0, -2.6, 9, 3, WHITE)
    h.q(8, -4, 24, 2.6, WHITE)
    h.q(11, -2.2, 23, 0.8, Mat("#38b8e0", spread=0.8))
    h.q(24, -2.4, 36, 1, STEEL)
    for u in (26, 29, 32):
        h.q(u, -3.6, u + 1.4, 2, WHITE)
    h.q(35, -3.4, 38, 1.8, WHITE)
    h.q(12, 2.4, 15, 7, BLACK)


def g_tesla(h):
    h.q(0, -2.2, 9, 3.2, BLACK)
    h.q(8, -4, 20, 3, STEEL)
    h.q(10, 3, 13.4, 8, BLACK)
    h.q(19, -1.2, 34, 1.2, LIGHT_STEEL)
    for u in (20, 23.5, 27, 30.5):
        h.q(u, -4.2, u + 1.8, 4.2, BRASS)
    h.bar(36, 0, 36.2, 0, 3.4, Mat("#7ad8ff", spread=0.8))


def g_breaker(h):
    h.q(5, -2, 13, 3, WOOD)
    h.q(11, -5, 22, 3.4, STEEL)
    h.q(21, -5.4, 38, 1.8, LIGHT_STEEL)
    h.q(36, -6.4, 40, 2.8, BLACK)
    h.q(23, 1.8, 33, 4.6, WOOD)
    h.q(12, 3, 15.4, 8, BLACK)
    h.q(14, -3, 19, 0.6, BRASS)


def g_spear(h, butt=-8, tip=51):
    h.bar(butt, 0, tip - 9, 0, 1.1, WOOD)
    h.c.poly([h.at(tip - 10, -2.8), h.at(tip, 0), h.at(tip - 10, 2.8)], LIGHT_STEEL, 0.6)
    h.q(tip - 12, -1.8, tip - 10, 1.8, RED)


def g_hammer(h):
    h.bar(8, 0, 38, 0, 1.4, WOOD)
    h.q(33, -10, 45, 10, STEEL)
    h.q(33, -11.5, 45, -8, BLACK)
    h.q(33, 8, 45, 11.5, BLACK)


def g_knife(h):
    h.bar(13, 0, 18, 0, 1.3, BLACK)
    h.q(18, -2.6, 19.4, 2.2, STEEL)
    h.c.poly([h.at(19, -1.8), h.at(27, -1.4), h.at(31, 0.6), h.at(19, 1.4)], LIGHT_STEEL, 0.7)


def g_bat(h):
    h.bar(10, 0, 19, 0, 1.2, BLACK)
    h.bar(19, 0, 29, 0, 1.7, WOOD)
    h.bar(28, 0, 41, 0, 2.7, WOOD)


def g_katana(h):
    h.bar(9, 0, 19, 0, 1.2, BLACK)
    h.q(19, -2.8, 20.6, 2.8, BRASS)
    pts = [h.at(20 + k * 3.0, -(k / 10) ** 2 * 5) for k in range(11)]
    for a, b in zip(pts, pts[1:]):
        h.c.limb(a, b, 1.1, 1.1, LIGHT_STEEL, False)


def g_saw(h):
    h.q(22, -2.6, 44, 2.6, BLACK)
    h.q(22, -1.4, 43, 1.4, LIGHT_STEEL)
    for u in range(23, 45, 3):
        h.c.dot(*h.at(u, -3), "#c8ccd8")
        h.c.dot(*h.at(u + 1, 3), "#c8ccd8")
    h.q(9, -4.6, 23, 5, RED)
    h.q(11, -8, 20, -6.6, BLACK)
    h.q(18, -7, 20, -4, BLACK)
    h.q(12, -1, 17, 2, WHITE)


def g_shield(h):
    h.q(19, -23, 23.5, 27, STEEL)
    h.q(22, -21, 24.5, 25, LIGHT_STEEL)
    h.q(20, -17, 25, -9, Mat("#5a8aa8", spread=0.8))


def g_axe(h):
    h.bar(10, 0, 40, 0, 1.3, WOOD)
    h.c.poly([h.at(34, -2), h.at(41, -2), h.at(43, 8), h.at(32, 8)], LIGHT_STEEL, 0.6)
    h.q(33, -4, 41, 0, RED)


# 이름: (그리는 함수, 뒷손 자리, 앞손 자리)
GUNS = {
    "pistol": (g_pistol, (16, 3), (16, 3)), "smg": (g_smg, (18, 3), (11, 3)), "bow": (g_bow, (17, 0), (6, 0)),
    "shotgun": (g_shotgun, (18.5, 2), (9, 2)), "rifle": (g_rifle, (18.5, 2), (10.5, 3)), "flame": (g_flame, (18, 1), (6, 3)),
    "sniper": (g_sniper, (18, 2), (11, 3)), "rpg": (g_rpg, (18, 3), (11, 3)), "lmg": (g_lmg, (18.5, 1), (9, 3)), "laser": (g_laser, (18, 2), (13, 4)),
    "tesla": (g_tesla, (18, 2), (11.5, 4)), "breaker": (g_breaker, (18.5, 3), (13.5, 4)),
    "spear": (g_spear, (17, 0), (8, 0)), "hammer": (g_hammer, (18, 0), (11, 0)),
    "knife": (g_knife, (9, 5), (15, 0)), "bat": (g_bat, (16, 0), (12, 0)), "axe": (g_axe, (18, 0), (12, 0)),
    "katana": (g_katana, (17, 0), (12, 0)), "saw": (g_saw, (18, -6), (11, 3)), "shield": (g_shield, (18, 6), (18, -2)),
    "rpg_empty": (lambda h: g_rpg(h, False), (18, 3), (11, 3)), "bow_empty": (lambda h: g_bow(h, False), (17, 0), (12, 4)),
}
GUNS.update({"%s_%d" % (n, k): GUNS[n] for n in ("knife", "shield") for k in (1, 2)})


GRIP = (5, 9)  # 창을 쥔 허리 옆 자리. game.gd 의 Data.GRIP 과 같다
STAB = {"knife": (-7, -2, 3), "shield": (-7, -3, 0)}  # 평소, 내미는 중, 끝까지 내밀었을 때. 어깨는 그대로다


def spear():
    """허리 옆에 낮게 잡은 창. 앞손은 창을 받치고 뒷손이 밀어낸다. 줄마다 내민 정도가 다르다"""
    rows = []
    for push in (0, 8, 16):
        out = []
        for i in range(STEPS):
            c = Canvas(176, 176, 88, 88)
            h = Hold(c, math.radians(-90 + i * 5), GRIP)
            h.arm(9, 0, SLEEVE, 1.5)
            h.push = push
            g_spear(h, -16, 57)
            h.arm(-9, 0, SLEEVE, -0.5)
            out.append(c.image())
        rows.append(out)
    sheet(rows, "spear.png")


def arms():
    def stab(name, push):
        draw, back, front = GUNS[name]
        out = []
        for i in range(STEPS):
            c = Canvas(104, 104, 52, 52)
            h = Hold(c, math.radians(-90 + i * 5))
            h.push = push if name == "shield" else 0
            h.arm(*back, SLEEVE, 1.5)
            h.push = push
            draw(h)
            h.arm(*front, SLEEVE, -0.5)
            out.append(c.image())
        return out

    def row(name, sleeve):
        if name.split("_")[0] in STAB:
            base, _, k = name.partition("_")
            return stab(base, STAB[base][int(k or 0)])
        draw, back, front = GUNS[name]
        out = []
        for i in range(STEPS):
            c = Canvas(104, 104, 52, 52)
            h = Hold(c, math.radians(-90 + i * 5))
            h.arm(*back, sleeve, 1.5)
            draw(h)
            h.arm(*front, sleeve, -0.5)
            out.append(c.image())
        return out
    sheet([row(n, SLEEVE) for n in GUNS] + [row("rifle", SUIT)], "arms.png")


def i_wire(c):
    for x in (-26, 24):
        c.poly([(x, -14), (x + 3, -14), (x + 3, 16), (x, 16)], WOOD, 0.4)
    for y in (-8, 2, 11):
        c.limb((-26, y), (27, y), 0.6, 0.6, STEEL, False)
        for x in range(-20, 24, 8):
            c.line((x - 2, y - 3), (x + 2, y + 3), "#c8ccd8")
            c.line((x - 2, y + 3), (x + 2, y - 3), "#8a90a0")


def i_drone(c):
    for x in (-20, 20):
        c.poly([(x - 1.5, -9), (x + 1.5, -9), (x + 1.5, 0), (x - 1.5, 0)], BLACK, 0.4)
        c.line((x - 10, -10), (x + 10, -10), "#b8bcc8")
    c.poly([(-20, -3), (20, -3), (20, 0), (-20, 0)], BLACK, 0.4)
    c.poly([(2, 7), (24, 7), (24, 10), (2, 10)], LIGHT_STEEL, 0.4)
    c.poly([(-11, -8), (11, -8), (13, 1), (8, 8), (-8, 8), (-13, 1)], Mat("#4a6a80"), 0.5)
    c.dot(6, -2, "#ff5040", 3, 3)


def i_boots(c):
    for x, y in ((-20, -5), (-3, 0)):
        c.poly([(x, y - 15), (x + 11, y - 15), (x + 12, y + 3), (x + 23, y + 6), (x + 24, y + 13), (x, y + 13)], Mat("#5a4030"), 0.5)
        c.poly([(x - 1, y + 12), (x + 25, y + 12), (x + 25, y + 15), (x - 1, y + 15)], BLACK, 0.4)
        for k in range(4):
            c.line((x + 7, y - 12 + k * 4), (x + 12, y - 12 + k * 4), "#c8b89a")


def i_shield(c):
    c.poly([(-14, -24), (14, -24), (16, -20), (16, 20), (12, 25), (-12, 25), (-16, 20), (-16, -20)], STEEL, 0.5)
    c.poly([(-11, -18), (11, -18), (11, -8), (-11, -8)], Mat("#5a8aa8", spread=0.8), 0.6)
    c.poly([(-12, 0), (12, 0), (12, 5), (-12, 5)], WHITE, 0.5)


def pet_icon(path, i, size):
    im = Image.open(ART / path).convert("RGBA")
    w, h = size
    cols = im.width // w
    return im.crop((i % cols * w, i // cols * h, (i % cols + 1) * w, (i // cols + 1) * h))


def centered(im):
    """물건을 칸 가운데로 옮기고, 작은 건 두 배로 키운다"""
    im = im.crop(im.getbbox())
    if im.width <= 32 and im.height <= 28:
        im = im.resize((im.width * 2, im.height * 2), 0)
    out = Image.new("RGBA", (64, 56))
    out.paste(im, ((64 - im.width) // 2, (56 - im.height) // 2))
    return out


def i_kit(c):
    c.poly([(-7, -19), (7, -19), (7, -14), (-7, -14)], BLACK, 0.4)
    c.poly([(-23, -14), (23, -14), (23, 16), (-23, 16)], WHITE, 0.5)
    c.poly([(-3, -8), (3, -8), (3, 10), (-3, 10)], RED, 0.6)
    c.poly([(-9, -2), (9, -2), (9, 4), (-9, 4)], RED, 0.6)


def i_mag(c):
    c.poly([(-10, -20), (8, -20), (12, 20), (-6, 20)], STEEL, 0.5)
    c.poly([(-6, 17), (13, 17), (13, 22), (-6, 22)], BLACK, 0.4)
    c.poly([(-8, -25), (6, -25), (8, -20), (-8, -20)], BRASS, 0.6)
    for k in range(4):
        c.line((-6 + k, -12 + k * 8), (6 + k, -12 + k * 8), "#c09040")


def i_vest(c):
    c.poly([(-18, -22), (-8, -22), (-4, -13), (4, -13), (8, -22), (18, -22), (20, 22), (-20, 22)], OLIVE, 0.5)
    for x in (-15, -4, 7):
        c.poly([(x, 4), (x + 9, 4), (x + 9, 17), (x, 17)], Mat("#454b33"), 0.5)
    c.poly([(-15, -7), (15, -7), (15, -2), (-15, -2)], BLACK, 0.4)


def i_mine(c):
    c.poly([(-9, 1), (9, 1), (13, 5), (13, 9), (-13, 9), (-13, 5)], OLIVE, 0.5)
    c.poly([(-5, -3), (5, -3), (5, 1), (-5, 1)], STEEL, 0.5)
    c.dot(-1, -5, "#ff4030", 3, 2)


def i_bar(c, broken=False):
    for x in (-13, 9):
        c.poly([(x, -14 if not broken else -4), (x + 5, -14), (x + 5, 21), (x, 21)], WOOD, 0.4)
    c.poly([(-19, -9), (19, -12), (19, -5), (-19, -2)], Mat("#8a5a34"), 0.6)
    if not broken:
        c.poly([(-19, 0), (19, 3), (19, 10), (-19, 7)], Mat("#7a4a2c"), 0.6)
    for y in (-7, 5) if not broken else (-7,):
        for x in (-11, 11):
            c.dot(x, y, "#c8ccd8")
    for x in (-16, -5, 6, 16):
        c.line((x, -10), (x + 2, -17), "#b8bcc8")


def props():
    """밤마다 까는 것: 바리케이드, 부서져 가는 바리케이드, 지뢰"""
    out = []
    for f in (i_bar, lambda c: i_bar(c, True), i_mine):
        c = Canvas(40, 48, 20, 22 if f is not i_mine else 36)
        f(c)
        out.append(c.image())
    sheet([out], "props.png")


ICONS = {"medkit": i_kit, "mag": i_mag, "vest": i_vest, "mine": i_mine, "barricade": i_bar, "wire": i_wire, "turret": i_drone, "roll": i_boots}


def icons():
    """상점에 보이는 물건 그림. 팔 없이 물건만 그린다"""
    out = []
    names = [n for n in GUNS if "_" not in n]
    for n in names:
        long = n in ("bat", "axe", "katana", "spear", "hammer")
        c = Canvas(64, 56, 12 if long else 26 if n == "rpg" else 9, 42 if long else 28)
        if n == "shield":
            c = Canvas(64, 56, 32, 28)
            i_shield(c)
        else:
            GUNS[n][0](Hold(c, math.radians(-38 if long else 0)))
        out.append(centered(c.image()))
    for f in ICONS.values():
        c = Canvas(64, 56, 32, 28)
        f(c)
        out.append(centered(c.image()))
    pets = {"crow": (1, (56, 48)), "boar": (8, (72, 44)), "owl": (1, (56, 48)), "survivor": (16, (72, 72))}
    for n, (i, size) in pets.items():
        im = pet_icon(n + ".png", i, size)
        if n == "survivor":  # 얼굴이 보이게 윗몸만
            im = im.crop((20, 0, 56, 34)).crop(im.crop((20, 0, 56, 34)).getbbox())
        out.append(centered(im))
    sheet([out], "icons.png")
    return names + list(ICONS) + list(pets)


def write_hits():
    from pathlib import Path
    out = ["class_name Hitbox", "extends RefCounted", "## tools/gen_sprites.py 가 그림에서 뽑아 만든 파일. 손으로 고치지 않는다.",
           "## 칸마다 [머리, 몸통, 다리]. 발끝이 (0, 0)이고 오른쪽을 본다.", "", "const PARTS := {"]
    for name, frames in HIT.items():
        out.append('\t"%s": [' % name)
        for f in frames:
            out.append("\t\t[%s]," % ", ".join("Rect2(%s, %s, %s, %s)" % b for b in f))
        out.append("\t],")
    out += ["}", "const ARMS := [%s]" % ", ".join('"%s"' % n for n in [*GUNS, "rescuer"]),
            "const ICONS := [%s]" % ", ".join('"%s"' % n for n in icons()), ""]
    (Path(__file__).resolve().parent.parent / "scripts" / "hitbox.gd").write_text("\n".join(out))


if __name__ == "__main__":
    hero()
    survivor()
    flyer("crow.png", "#2f3040", "#1f1f2c", "#6a6a72", "#f0e8d0")
    flyer("owl.png", "#7a5c40", "#5a432e", "#d8a040", "#ffd050", True)
    boar()
    zombies()
    dog()
    bird()
    giant()
    shade()
    rescuer()
    half()
    monster()
    arms()
    spear()
    props()
    write_hits()
