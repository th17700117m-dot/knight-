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


HANDS = {}  # 무기를 쥘 앞손: 그림마다 줄마다 칸별 (x, y, 무기 각도). 각도는 오른쪽이 0, 아래가 양수
SETS = {}  # 그림마다 동작별 칸 차례. zombie.gd 의 frame() 이 읽는다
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
        self.grip = (tip, b)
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


def ponytail(col):
    m = Mat(col, folds(3, -1))

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.35, y - ry * 0.7), rx * 0.88, rx * 0.6, m, False)
        c.limb((x - rx * 0.95, y - ry * 0.55), (x - rx * 2.0, y + ry * 0.9), rx * 0.4, rx * 0.22, m, False)
    return f


def bob(col):
    m = Mat(col, folds(3, -1))

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.4, y - ry * 0.68), rx * 0.92, rx * 0.66, m, False)
        c.limb((x - rx * 0.62, y - ry * 0.4), (x - rx * 0.6, y + ry * 0.75), rx * 0.62, rx * 0.5, m, False)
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

GREEN = "#435237"
JACKET = Mat(GREEN, layers(seam(1.6, -1.6), folds(5)), seed=3)
TAIL = Mat(GREEN, layers(folds(4, -0.8), band(0.86, 1.0, None, -1)), seed=8)
TAIL_IN = Mat("#2f3a26", folds(4, -0.8), seed=9)
SLEEVE = Mat(GREEN, folds(4), seed=4)
JEANS = Mat("#3a3d42", layers(folds(5), band(0.0, 0.08, None, -1)), seed=5)
BOOTS = Mat("#2a2624", seed=6)
SKIN = Mat("#c99470")
GLOVE = Mat("#2c2a30")
RUBBER = Mat("#3a3e46", spread=0.9)
WEB = Mat("#2a2d28", spread=0.95)
EYE = "#a6f0dc"


def gas_mask(m):
    """얼굴을 덮는 군용 방독면. 뺨에 짧은 정화통이 붙고, 둥근 유리알만 희미하게 빛난다"""
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    m.head(SKIN, short_hair("#2c2420"))
    c.limb((x + rx * 0.35, y - ry * 0.1), (x + rx * 0.45, y + ry * 0.45), rx * 0.78, rx * 0.66, RUBBER)
    c.line((x - rx * 0.9, y - ry * 0.12), (x + rx * 0.1, y - ry * 0.18), "#17181d")  # 머리끈
    c.line((x - rx * 0.6, y + ry * 0.4), (x + rx * 0.1, y + ry * 0.3), "#17181d")
    c.dot(x + rx * 0.25, y - ry * 0.36, "#15161c", 4, 4)
    c.dot(x + rx * 0.25 + 1, y - ry * 0.36 + 1, EYE, 2, 2)
    c.dot(x + rx * 0.25 + 1, y - ry * 0.36 + 1, "#e8fff6")
    c.limb((x + rx * 0.55, y + ry * 0.62), (x + rx * 0.6, y + ry * 0.64), 1.9, 1.9, Mat("#80868e", spread=0.8))
    c.dot(x + rx * 0.55, y + ry * 0.6, "#23262c")


def coat_tail(m, back, sway, near):
    """무릎 위까지 오는 야상 자락. 다리를 따라 조금 벌어지고, 걸음마다 한 박자 늦게 흔들린다"""
    x, y = m.hip
    front, rear = max(m.legs[0][0][0], m.legs[1][0][0], x), min(m.legs[0][0][0], m.legs[1][0][0], x)
    hem = y + 10.5
    b = x - 5.6 + (rear - x) * 0.45 - back * 4.5 + sway
    f = x + 5.0 + (front - x) * 0.3
    up = back * 3.5
    if near:  # 앞이 트여 있어 앞다리가 나온다
        m.c.poly([(x - 5, y - 4), (x + 3.8, y - 4), ((x + f) / 2 + 0.6, hem - 2.5), (x - 0.5, hem - up * 0.4), (b, hem - up)], TAIL, 0.5)
        m.c.dot(x - 3.6, y + 3, "#2f3a26", 5, 1)  # 옆 주머니 덮개
    else:
        m.c.poly([(x - 4, y - 4), (x + 5, y - 4), (f, hem - 2), (x, hem - 1), (b + 2, hem - up - 1.5)], TAIL_IN, 0.3)


def coat_gear(m):
    """내린 후드, 어깨끈, 탄창 주머니가 달린 조끼, 허리띠"""
    c = m.c
    s, h, n = m.shoulder, m.hip, m.neck
    c.limb((n[0] - 4.2, n[1] + 1.2), (n[0] - 1.0, n[1] + 2.6), 2.9, 2.3, Mat("#46552f", folds(2, -0.9), seed=12))
    # 목에 두른 붉은 천: 어두운 화면에서 주인공을 바로 찾게 해 준다
    red = Mat("#a83028", folds(3))
    c.limb((n[0] - 2.0, n[1] + 0.8), (n[0] + 2.4, n[1] + 0.8), 1.8, 1.7, red)
    c.limb((n[0] + 1.6, n[1] + 1.8), (n[0] + 2.4, n[1] + 4.6), 1.5, 0.8, red)
    c.limb((s[0] + 1.2, s[1] + 5.2), (h[0] + 1.0, h[1] - 6.0), 5.7, 5.0, WEB)
    c.line((s[0] - 1.5, s[1] - 1.5), (s[0] - 2.5, s[1] + 5), "#23261f", 2)
    pouch = Mat("#6d6a4a", spread=0.8)
    for k in range(3):
        x, y = h[0] - 2.2 + k * 2.9, h[1] - 9.5
        c.poly([(x, y), (x + 2.2, y), (x + 2.2, y + 4.6), (x, y + 4.6)], pouch, 0.6)
    c.dot(s[0] + 2.4, s[1] + 3.6, "#c8ccc0", 2, 1)
    c.limb((h[0] - 4.2, h[1] - 2.2), (h[0] + 4.4, h[1] - 2.2), 1.2, 1.2, Mat("#4a3a28"))
    c.dot(h[0] + 1.8, h[1] - 3, "#c0a860", 2, 2)


def knee_pads(m):
    for i in (0,):
        k = m.legs[i][0]
        m.c.limb((k[0] + 0.7, k[1] - 1.2), (k[0] + 0.7, k[1] + 1.4), 2.5, 2.3, Mat("#23252a", spread=0.95))


class Look:
    """사람 하나의 옷차림. 자세는 같고 옷과 얼굴만 다르다"""

    def __init__(self, jacket, sleeve, pants, head, coat=False, extra=None, hand=GLOVE, cap="#2c2420"):
        self.jacket, self.sleeve, self.pants, self.head, self.coat = jacket, sleeve, pants, head, coat
        self.extra, self.hand, self.cap = extra, hand, cap


def person(look, legs, lean, crouch=0.0, back=0.0, sway=0.0, head_lean=None, arms=None):
    c = Canvas(72, 72, 36, 69)
    m = Man(c, plan(), legs, lean, -lean * 0.4 if head_lean is None else head_lean, crouch)
    if arms:
        m.arm(*arms[1], look.sleeve, look.hand, off=1.5)
    if look.coat:
        coat_tail(m, back, sway, False)
    m.leg(1, look.pants, BOOTS)
    m.leg(0, look.pants, BOOTS)
    if look.coat:
        knee_pads(m)
    m.body(look.jacket, look.pants)
    if look.coat:
        coat_tail(m, back, sway, True)
    if look.extra:
        look.extra(m)
    look.head(m)
    if arms:
        m.arm(*arms[0], look.sleeve, look.hand, off=-1.0)
    return c.image()


STAND = [(0.16, 0.12), (-0.14, 0.10)]
KNEEL = [(1.4, 1.45), (-0.05, 1.5)]


def hero():
    look = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=coat_gear)

    def sway(i, k):
        return k * math.sin(i / 8 * math.tau * 2 - 0.9)
    rows = [
        [person(look, walk(i, 0.52, 0.7), 0.05, back=0.12, sway=sway(i, 0.9)) for i in range(8)],
        [person(look, walk(i, 0.85, 1.35, 0.25), 0.28, back=0.75, sway=sway(i, 1.6)) for i in range(8)],
        [person(look, STAND, 0.03), person(look, [(0.9, 1.3), (-0.1, 0.8)], 0.1, back=0.5)] + [roll_frame(look, k) for k in range(4)]
        + [person(look, STAND, 0.03), person(look, KNEEL, 0.42, head_lean=0.45, arms=[(0.75, 1.0), (0.35, 0.5)])],
    ]
    sheet(rows, "hero.png")


# --- 다친 경찰 (동료) ---------------------------------------------------

NAVY = "#39456e"
COP_SLEEVE = Mat(NAVY, folds(4), seed=33)
COP_FORE = Mat(NAVY, layers(folds(4), band(0.15, 0.7, ramp("#b8b09c")), band(0.36, 0.5, ramp("#8a2a2c"))), seed=33)  # 다친 팔에 감은 붕대
COP = Look(Mat(NAVY, folds(5), seed=31), COP_SLEEVE, Mat("#272c40", folds(5), seed=32), None)
BANDAGE = Mat("#b8b09c", folds(2, -0.8), spread=0.5)


def cop_head(m):
    """수염이 거뭇한 중년. 이마에 붕대를 감고 근무모를 눌러썼다"""
    c = m.c
    m.head(Mat("#b9835f"), short_hair("#4a4644"))
    x, y = m.skull
    rx, ry = m.p["head"]
    living_face(c, x, y, rx, ry)
    c.limb((x + rx * 0.05, y + ry * 0.68), (x + rx * 0.62, y + ry * 0.62), 1.9, 1.5, Mat("#5a5048", folds(2, -0.6)))  # 수염
    c.dot(x + rx * 0.45, y + ry * 0.45, "#7c4a40", 2, 1)
    c.dot(x + rx * 0.15, y + ry * 0.12, "#8f3030", 1, 3)  # 뺨의 상처
    c.limb((x - rx * 0.8, y - ry * 0.3), (x + rx * 0.72, y - ry * 0.38), 1.1, 1.1, BANDAGE)
    c.dot(x - rx * 0.35, y - ry * 0.46, "#8a2a2c", 2, 2)
    cap = Mat("#2a3152", spread=0.85)
    c.limb((x - rx * 0.6, y - ry * 0.86), (x + rx * 0.45, y - ry * 0.92), 2.7, 2.8, cap)
    c.limb((x + rx * 0.5, y - ry * 0.6), (x + rx * 1.5, y - ry * 0.46), 1.0, 0.7, Mat("#16181f", spread=0.9))
    c.dot(x + rx * 0.55, y - ry * 1.2, "#e0c050", 2, 2)


def cop_gear(m):
    """검은 방탄조끼에 흰 글씨 자국, 어깨 견장과 무전기, 장비 벨트, 허벅지 붕대"""
    c = m.c
    s, h = m.shoulder, m.hip
    c.limb((s[0] + 0.4, s[1] + 4.4), (h[0] + 0.2, h[1] - 5.4), 6.4, 5.4, Mat("#1f222b", layers(band(0.66, 0.72, None, 1.6), stains(0.12)), spread=0.95, seed=34))
    for k in (0, 2, 3, 5, 7):  # 글씨처럼 보이는 흰 자국
        c.dot(s[0] - 3.0 + k, s[1] + 5.2, "#e4e6ea", 1, 3)
    c.dot(s[0] - 3.0, s[1] + 5.2, "#e4e6ea", 8, 1)
    c.limb((s[0] - 1.6, s[1] - 1.4), (s[0] + 1.6, s[1] - 1.6), 1.4, 1.3, Mat("#1f222b"))
    c.dot(s[0] - 1.6, s[1] - 2.4, "#d8b850", 3, 1)
    c.dot(s[0] + 3.4, s[1] + 0.6, "#0e1016", 2, 4)
    c.dot(s[0] + 3.4, s[1] + 0.6, "#e05a40")
    c.limb((h[0] - 4.2, h[1] - 0.8), (h[0] + 4.2, h[1] - 0.8), 1.4, 1.4, Mat("#15161c", spread=0.9))
    c.dot(h[0] + 2, h[1] - 1.6, "#c8ccd4", 2, 2)
    c.limb((h[0] - 3.6, h[1] + 1.0), (h[0] - 3.4, h[1] + 4.0), 1.8, 1.5, Mat("#15161c", spread=0.95))
    knee = m.legs[0][0]
    p0 = (h[0] + (knee[0] - h[0]) * 0.5, h[1] + (knee[1] - h[1]) * 0.5)
    p1 = (h[0] + (knee[0] - h[0]) * 0.8, h[1] + (knee[1] - h[1]) * 0.8)
    c.limb(p0, p1, 3.5, 3.3, BANDAGE)
    c.dot((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 1, "#8a2a2c", 2, 3)


COP.head, COP.extra = cop_head, cop_gear


def limp(i):
    """앞쪽 다리를 다쳤다. 그 다리는 뻣뻣하게 끌고, 딛는 순간 몸이 기운다"""
    p = i / 8 * math.tau
    legs = [(math.sin(p) * 0.26 + 0.06, 0.05 + max(0, math.cos(p)) * 0.12), (math.sin(p + math.pi) * 0.4 + 0.04, 0.14 + max(0, math.cos(p + math.pi)) * 0.7)]
    return legs, 0.1 + 0.09 * max(0.0, math.sin(p + 0.6))


def survivor():
    rows = [
        [person(COP, *limp(i)) for i in range(8)],
        [person(COP, *limp(i)) for i in range(8)],
        [person(COP, STAND, 0.05)] * 7 + [person(COP, KNEEL, 0.42, head_lean=0.45, arms=[(0.75, 1.0), (0.35, 0.5)])],
    ]
    sheet(rows, "survivor.png")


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


def roll_frame(look, k):
    c = Canvas(72, 72, 36, 69)
    a = k * math.pi / 2
    o = (0, -13)

    def at(x, y):
        return (o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a))
    if look.coat:  # 몸을 감으며 따라오는 자락
        c.poly([at(-7, -7), at(-3, 8), at(-8, 10), at(-11, 4), at(-11, -3)], TAIL, 0.4)
    c.limb(at(-6, -2), at(3, -8), 6, 5.6, look.jacket)
    c.limb(at(-5, 3), at(6, 6), 4, 3.4, look.pants)
    c.limb(at(6, 6), at(0, 10), 3, 2.4, look.pants)
    c.limb(at(0, 10), at(5, 11), 2.1, 1.8, BOOTS)
    c.limb(at(7, -4), at(8, -3), 4.3, 4.0, RUBBER if look.coat else SKIN)
    c.limb(at(7.5, -7), at(10, -4), 3.2, 2.6, Mat(look.cap), False)
    if look.coat:
        c.dot(*at(10, -1), EYE, 2, 2)
    c.limb(at(2, -6), at(8, 4), 2.4, 2.0, look.sleeve)
    return c.image()


# --- 좀비 -------------------------------------------------------------

WALK = 16  # 한 걸음새의 칸 수


def mix(a, b, k):
    """두 자세의 중간. 자세는 숫자와 묶음이 겹쳐 있는 튜플이다"""
    if a is None or b is None:
        return b if k > 0.5 else a
    if isinstance(a, (tuple, list)):
        return tuple(mix(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def keyed(keys, n):
    """몇 개의 자세 사이를 고르게 n칸으로 잇는다"""
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(keys) - 1)
        j = min(int(t), len(keys) - 2)
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


def gait(s, g, q):
    """걸음새 g의 한 순간(q: 0~1). 0 보통, 1 한쪽 다리를 끎, 2 비틀거림, 3 팔을 늘어뜨리고 고개가 꺾임"""
    ph = q * math.tau
    lean, stride, lift, knee = s.get("lean", 0.2), s.get("stride", 0.36), s.get("lift", 0.45), s.get("knee", 0.16)
    legs = [list(l) for l in walk(q * 8, stride * (0.8 if g == 2 else 1.0), lift, knee)]
    arms = [[s.get("arm", 1.15) + 0.1 * math.sin(ph), s.get("fore", 1.5) + 0.12 * math.cos(ph)],
            [s.get("arm2", 0.75) + 0.12 * math.cos(ph), s.get("fore2", 1.25) + 0.15 * math.sin(ph)]]
    head = s.get("head_lean", 0.25) + 0.05 * math.sin(ph)
    lean += 0.03 * math.sin(ph * 2)
    fast = s.get("fast", False)
    if g == 1:
        legs[1] = [math.sin(ph + math.pi) * stride * 0.6 - 0.06, 0.06 + (0.5 * max(0, -math.cos(ph)) if fast else 0.0)]
        dip = max(0.0, math.sin(ph + 0.6))
        lean += 0.13 * dip
        head -= 0.08 * dip
        arms[1] = [0.1 - 0.15 * math.sin(ph), 0.35]
    elif g == 2:
        lean += 0.15 * math.sin(ph)
        head -= 0.22 * math.sin(ph + 0.5)
        if fast:
            arms = [[2.0 + 0.7 * math.sin(ph), 2.5 + 0.6 * math.cos(ph)], [1.7 - 0.7 * math.sin(ph), 2.2 - 0.6 * math.cos(ph)]]
        else:
            arms[0] = [arms[0][0] + 0.3 * math.sin(ph + 0.8), arms[0][1] + 0.35 * math.sin(ph)]
            arms[1] = [arms[1][0] - 0.4 * math.sin(ph + 0.8), arms[1][1] - 0.3 * math.sin(ph)]
    elif g == 3:
        lean += 0.08
        head += 0.42
        if fast:
            arms = [[-0.9 + 0.12 * math.sin(ph), -0.55], [-1.15 - 0.12 * math.sin(ph), -0.8]]
        else:
            arms = [[0.05 + 0.16 * math.sin(ph - 0.5), 0.0 + 0.22 * math.sin(ph - 0.9)], [-0.1 - 0.16 * math.sin(ph - 0.5), -0.1 - 0.2 * math.sin(ph - 0.9)]]
    return (legs, arms, lean, head, 0.95)


def tread(s, g):
    """걸음새 한 바퀴에 땅을 딛은 발이 뒤로 가는 거리. 이만큼 나아가야 발이 안 미끄러진다"""
    far, last = 0.0, None
    for i in range(97):
        legs, _, lean, head, _ = gait(s, g, i / 96)
        m = Man(None, s.get("plan", plan()), legs, lean, head)
        down = 0 if m.legs[0][1][1] > m.legs[1][1][1] else 1
        if last:
            far += max(0.0, last[down] - m.legs[down][1][0])
        last = [m.legs[0][1][0], m.legs[1][1][0]]
    return round(far, 1)


def attacks(s):
    """[준비, 때림] 자세들: 할퀴기, 붙잡기, 물기"""
    lean, head = s.get("lean", 0.2), s.get("head_lean", 0.25)
    if s.get("sky"):
        return [(([(0.35, 0.3), (-0.4, 0.15)], [(-0.5, -0.2), (-0.8, -0.5)], -0.12, -0.45, 1.15),
                 ([(0.45, 0.6), (-0.35, 0.3)], [(-0.9, -0.7), (-1.2, -0.9)], 0.05, -0.3, -0.05))]
    return [
        (([(0.35, 0.3), (-0.4, 0.15)], [(2.6, 3.0), (1.3, 1.7)], lean - 0.25, -0.15, 1.15),
         ([(0.6, 0.5), (-0.5, 0.2)], [(1.25, 1.35), (0.3, 0.7)], lean + 0.24, 0.3, -0.05)),
        (([(0.25, 0.3), (-0.45, 0.2)], [(1.9, 1.0), (1.7, 0.8)], lean - 0.2, 0.05, 1.15),
         ([(0.65, 0.55), (-0.55, 0.2)], [(1.45, 1.6), (1.25, 1.45)], lean + 0.3, 0.15, -0.05)),
        (([(0.3, 0.35), (-0.35, 0.2)], [(0.9, 1.8), (0.6, 1.6)], lean - 0.18, -0.5, 1.15),
         ([(0.75, 0.7), (-0.6, 0.25)], [(1.1, 1.9), (0.9, 1.8)], lean + 0.42, 0.42, -0.05))]


def swollen(p, k):
    return {key: tuple(x * k for x in v) if isinstance(v, tuple) else v * k for key, v in p.items()}


def upright(s, path, gaits):
    """선 자세를 전부 늘어놓는다: [자세, 몸이 부푼 정도, 덧그림용 옛 칸 번호]"""
    out, sets = [], {"walk": WALK, "gaits": gaits, "cycles": [tread(s, g) for g in range(gaits)]}
    for g in range(gaits):
        out += [(gait(s, g, i / WALK), 0.0, i // 2) for i in range(WALK)]
    lean, head = s.get("lean", 0.2), s.get("head_lean", 0.25)
    arms = [(s.get("arm", 1.15), s.get("fore", 1.5)), (s.get("arm2", 0.75), s.get("fore2", 1.25))]
    stand = ([(0.2, 0.25), (-0.25, 0.12)], arms, lean, head, 0.95)
    sets["attack"] = len(out)
    if s.get("swell"):  # 터지는 놈은 때리지 않고 부푼다
        wide = ([(0.32, 0.2), (-0.4, 0.1)], [(1.5, 1.0), (1.3, 0.8)], -0.16, -0.55, 0.95)
        sets["kinds"], sets["swell"] = 1, 16
        out += [(mix(stand, wide, i / 15), i / 15, 0) for i in range(16)]
    else:
        all_ = attacks(s)
        sets["kinds"] = len(all_)
        for a, b in all_:
            out += [(mix(stand, a, 0.5), 0.0, 0), (mix(stand, a, 0.92), 0.0, 8), (mix(a, b, 0.16), 0.0, 8),
                    (b, 0.0, 9), (mix(b, stand, 0.12), 0.0, 9), (mix(b, stand, 0.55), 0.0, 0)]
    if gaits > 1:
        sets["hurt"] = len(out)
        back = ([(0.3, 0.2), (-0.45, 0.25)], [(0.7, 1.3), (0.4, 1.0)], lean - 0.22, head - 0.75, 1.1)
        curl = ([(0.35, 0.3), (-0.5, 0.45)], [(1.5, 1.7), (1.3, 1.6)], lean - 0.34, head + 0.35, 1.0)
        out += [(back, 0.0, 0), (mix(back, stand, 0.5), 0.0, 0), (curl, 0.0, 0), (mix(curl, stand, 0.5), 0.0, 0)]
        sets["idle"] = len(out)
        for i in range(8):
            q = math.sin(i / 8 * math.tau)
            w = math.cos(i / 8 * math.tau)
            out.append((([(0.2, 0.25 + 0.05 * q), (-0.25, 0.12 + 0.05 * q)], [(arms[0][0] + 0.1 * w, arms[0][1] + 0.12 * q), (arms[1][0] - 0.1 * w, arms[1][1] + 0.1 * q)],
                         lean + 0.04 * q, head - 0.07 * w, 0.95), 0.0, 0))
    sets["lie"] = len(out)
    out.append((([(0.12, 0.2), (-0.2, 0.05)], [(0.5, 0.2), (-0.35, -0.6)], 0.0, 0.1, 0.0), 0.0, 10))
    SETS[path[:-4]] = sets
    return out


def zombie_rows(variants, path, size=(72, 72), origin=(36, 69), low=False, gaits=1, losses=(), **style):
    """losses: 팔을 잃거나 가드를 올린 그림. [이름 뒤에 붙는 글자, 바뀌는 것]"""
    rows, lows, hurts, low_hurts = [], [], {}, {}
    name = path[:-4]
    for v in variants:
        s = {**style, **v}
        if name in ("walker", "armor"):
            s["held"] = []
            HANDS.setdefault(name, []).append(s["held"])
        poses = upright(s, path, gaits)
        made = [zombie_frame(s, f, size, origin) for f in poses]
        rows.append([im for im, _ in made])
        for key, more in losses:
            t = {**s, **more}
            if "held" in s:
                t["held"] = []
                HANDS.setdefault(name + key, []).append(t["held"])
            # 가드 자세는 걷거나 서 있을 때만 쓴다
            used = range(SETS[name]["attack"]) if more.get("guard") else range(len(poses))
            idle = range(SETS[name]["idle"], SETS[name]["idle"] + 8)
            blank = Image.new("RGBA", size)
            out = []
            for i, f in enumerate(poses):
                if i in used or i in idle:
                    out.append(zombie_frame(t, f, size, origin)[0])
                else:
                    out.append(blank)
                    t["held"].append((0, 0, 0))
            hurts.setdefault(key, []).append(out)
        HIT.setdefault(name, []).append([h for _, h in made])
        if low:
            made = zombie_low(s, name + "_low")
            lows.append([im for im, _ in made])
            HIT.setdefault(name + "_low", []).append([h for _, h in made if h])
            for key, more in losses:
                if "guard" not in more:
                    low_hurts.setdefault(key, []).append([im for im, _ in zombie_low({**s, **more}, name + "_low")])
    sheet(rows, path)
    for key, list_ in hurts.items():
        sheet(list_, name + key + ".png")
    for key, list_ in low_hurts.items():
        sheet(list_, name + "_low" + key + ".png")
    if low:
        sheet(lows, name + "_low.png")


def stump(m, off, sleeve):
    """팔이 떨어져 나간 어깨. 찢긴 소매 끝에 살과 뼈가 보인다"""
    s = (m.shoulder[0] + off, m.shoulder[1] + 1.0)
    r = m.p["rarm"][0]
    a, b = polar(s, 0.35, 2.4), polar(s, 0.35, 3.6)
    m.c.limb(s, a, r, r * 0.95, sleeve)
    m.c.limb(a, b, r * 0.85, r * 0.6, Mat("#8a1a22"), False)
    m.c.dot(b[0], b[1], "#d8ccb0")
    m.grip = (s, 0.0)


def fallen_arms(variants):
    """떨어져 나간 팔. 옷차림마다 한 줄, 15도마다 한 칸. 어깨 쪽이 뒤"""
    rows = []
    for s in variants:
        p = s.get("plan", plan())
        seed = s["seed"]
        skin = Mat(s["skin"], rotten(0.24), seed=seed)
        sleeve = Mat(s.get("sleeve", s["shirt"]), torn(skin.ramp, 0.25), seed=seed + 2)
        up = skin if s.get("bare_arm") else sleeve
        row = []
        for i in range(24):
            c = Canvas(40, 40, 20, 20)
            c.turn(math.radians(i * 15 - 180), (0.0, 0.0))
            a, e, w = (-p["uarm"], 1.5), (0.0, -1.0), (p["farm"] * 0.95, 1.5)
            c.limb(a, e, *p["rarm"], up)
            c.limb(e, w, *p["rfarm"], skin)
            tip = (w[0] + p["hand"], w[1] + 0.8)
            c.limb(w, tip, p["hand"], p["hand"] * 0.85, skin)
            for k in (-1.4, 0.0, 1.4):
                c.line(tip, (tip[0] + p["hand"] * 1.7, tip[1] + k), tuple(skin.ramp[1]))
            c.limb(a, (a[0] - 1.0, a[1]), p["rarm"][0] * 0.95, p["rarm"][0] * 0.6, Mat("#8a1a22"), False)
            c.dot(a[0] - 2.0, a[1], "#d8ccb0")
            row.append(c.image())
        rows.append(row)
    sheet(rows, "arms.png")


def zombie_draw(c, m, s, arms, i, look=None):
    """look을 주면 누운 자세: 머리만 그 각도로 돌려 앞을 보게 한다"""
    p = m.p
    seed = s.get("seed", 1)
    skin = Mat(s["skin"], rotten(s.get("rot", 0.24)), seed=seed)
    shirt = Mat(s["shirt"], layers(s.get("shirt_detail", folds(5)), torn(skin.ramp, s.get("torn", 0.22))), seed=seed + 1)
    sleeve = Mat(s.get("sleeve", s["shirt"]), torn(skin.ramp, 0.25), seed=seed + 2)
    pants = Mat(s["pants"], layers(folds(5), torn(skin.ramp, s.get("torn_leg", 0.16))), seed=seed + 3)
    boot = Mat(s.get("boot", "#2a2426"), seed=seed + 4)
    bare = s.get("bare_arm", False)
    fore = skin if bare or s.get("short", True) else sleeve
    lost = s.get("lost", 0)
    if s.get("guard"):  # 두 팔뚝을 얼굴 앞에 세워 막는다
        k = 0.05 * math.sin(i / 8 * math.tau)
        arms = [(1.05 + k, 2.8 - k), (1.45 - k, 3.15 + k)]
    if lost < 2:
        m.arm(*arms[1], skin if bare else sleeve, skin, fore, 0.8, claw=True)
    else:
        stump(m, 0.8, skin if bare else sleeve)
    m.leg(1, pants, boot)
    if s.get("before_body"):
        s["before_body"](m, seed)
    m.leg(0, pants, boot)
    m.body(shirt, pants)
    if s.get("on_body"):
        s["on_body"](m, seed, i)
    flat = c.turned
    if look is not None:
        c.limb(m.neck, m.skull, p["head"][0] * 0.5, p["head"][0] * 0.5, skin)
        c.turn(look, m.skull)
    m.head(skin, s.get("hair"))
    if s.get("face", True):
        undead_face(c, *m.skull, *p["head"], eye=s.get("eye", "#ffe06a"), jaw=s.get("jaw", True))
    if s.get("on_head"):
        s["on_head"](m, seed, i)
    c.turned = flat
    if lost < 1:
        m.arm(*arms[0], skin if bare else sleeve, skin, fore, -0.6, claw=True)
    else:
        stump(m, -0.6, skin if bare else sleeve)
    if s.get("on_top"):
        s["on_top"](m, seed, i)


def zombie_frame(s, f, size, origin):
    c = Canvas(size[0], size[1], origin[0], origin[1])
    (legs, arms, lean, head_lean, up), swell, i = f
    m = Man(c, swollen(s.get("plan", plan()), 1.0 + 0.2 * swell), legs, lean, head_lean)
    m.swell = swell
    zombie_draw(c, m, s, arms, i, -1.25 if s.get("sky") and i in (8, 9) else None)
    if "held" in s:
        (x, y), b = m.grip
        s["held"].append((round(x, 1), round(y, 1), round(math.pi / 2 - b - up, 2)))
    return c.image(), m.hit(s.get("wide", 0.0) + 5.0 * swell, s.get("front", 0.0) * (1.0 + swell))


LOW_SIZE, LOW_FOOT = (136, 84), (68, 80)


def zombie_low(s, name):
    """넘어지고, 기고, 쓰러져 죽는 자세들. 선 자세를 통째로 돌리고 머리만 앞을 보게 한다. [그림, 맞는 자리]"""
    trail = [(-0.05, 0.12), (0.12, 0.3)]
    sky = s.get("sky")

    def crawl(q):  # 두 팔을 번갈아 뻗어 몸을 끈다. 다친 다리는 끌려온다
        ph = q * math.tau
        k = math.sin(ph)

        def reach(q):
            f = (math.sin(q) + 1) / 2
            up = max(0.0, math.cos(q))  # 앞으로 뻗는 동안 손을 든다
            return (0.3 + 2.1 * f, 2.6 + 0.3 * f + 0.8 * up)
        return (1.47 - 0.04 * math.cos(ph * 2), [(-0.04 + 0.05 * k, 0.1), (0.22 - 0.16 * k, 0.5 - 0.3 * k)],
                [reach(ph), reach(ph + math.pi)], 0.12 + 0.07 * math.sin(ph * 2), -10)
    ready = (1.22, trail, [(2.9, 3.5), (1.3, 1.9)], -1.1 if sky else -0.1, -10)
    grab = (1.38, trail, [(2.35, 2.25), (2.0, 2.2)], -1.1 if sky else 0.1, -7)
    dead = (1.56, trail, [(2.5, 2.9), (0.5, 0.2)], 1.45, -10)
    # 무릎이 꺾이고, 손을 뻗으며 앞으로 엎어진다
    fall = keyed([(0.22, [(0.75, 1.25), (-0.1, 0.75)], [(1.3, 1.7), (0.9, 1.5)], 0.3, 0),
                  (0.62, [(0.95, 2.0), (0.35, 1.6)], [(1.7, 1.9), (1.4, 1.8)], 0.55, -2),
                  (1.12, [(0.4, 1.0), (0.1, 0.75)], [(1.75, 2.0), (1.5, 1.9)], 0.85, -6),
                  (1.55, trail, [(2.3, 2.6), (2.0, 2.5)], 1.05, -10)], 6)
    # 뒤로 젖혀져 등으로 떨어지고, 다리가 들렸다가 내려앉는다
    back = keyed([(-0.12, [(0.35, 0.3), (-0.45, 0.3)], [(1.0, 1.6), (0.7, 1.3)], -0.45, 0),
                  (-0.5, [(0.55, 0.6), (-0.2, 0.5)], [(1.9, 2.3), (1.6, 2.1)], -0.8, 0),
                  (-1.0, [(0.85, 0.9), (0.35, 0.8)], [(2.4, 2.8), (2.0, 2.6)], -1.2, 3),
                  (-1.5, [(0.95, 0.7), (0.6, 0.9)], [(2.6, 2.4), (2.3, 2.0)], -1.35, 6),
                  (-1.6, [(0.5, 0.75), (0.2, 0.6)], [(2.7, 2.9), (0.9, 0.3)], -1.7, 7),
                  (-1.56, [(0.16, 0.5), (-0.06, 0.1)], [(2.75, 3.2), (0.45, 0.1)], -1.62, 7)], 8)
    # 힘이 빠져 무릎을 꿇었다가 앞으로 고꾸라진다
    fold = keyed([(0.05, [(0.5, 1.0), (0.1, 0.8)], [(0.7, 0.9), (0.4, 0.6)], 0.4, 0),
                  (0.12, [(0.75, 2.1), (0.3, 1.9)], [(0.2, 0.3), (0.0, 0.1)], 0.7, 0),
                  (0.1, [(0.35, 1.95), (0.1, 1.75)], [(0.05, 0.1), (-0.1, -0.05)], 0.9, 0),
                  (0.45, [(0.2, 1.75), (0.0, 1.6)], [(0.1, 0.3), (-0.1, 0.1)], 1.0, -3),
                  (1.15, [(0.1, 0.9), (0.0, 0.8)], [(0.5, 0.9), (0.2, 0.5)], 1.3, -8),
                  (1.57, [(0.05, 0.2), (0.16, 0.4)], [(0.35, 0.2), (0.15, 0.4)], 1.5, -10)], 8)
    pull = crawl(0.0)
    sets, out = {"walk": WALK, "gaits": 1, "kinds": 1, "cycles": [26.0]}, []
    for key, list_ in (("fall", fall), ("crawl", [crawl(i / WALK) for i in range(WALK)]), ("attack", [mix(pull, ready, 0.6), ready, mix(ready, grab, 0.3), grab, mix(grab, pull, 0.3), mix(grab, pull, 0.7)]),
                       ("dead", [dead]), ("back", back), ("fold", fold)):
        sets[key] = len(out)
        out += [low_frame(s, f, key in ("back", "fold"), 0 if key != "attack" else [0, 8, 8, 9, 9, 0][i], key != "fall" or i > 3) for i, f in enumerate(list_)]
    sets["lie"] = sets["dead"]
    SETS[name] = sets
    return out


def low_frame(s, f, dying, old, flat):
    turn, legs, arms, look, hx = f
    c = Canvas(*LOW_SIZE, *LOW_FOOT)
    m = Man(c, s.get("plan", plan()), legs, 0.0, -0.12)
    c.turned = (math.cos(turn), math.sin(turn), m.hip[0], m.hip[1], float(hx), -30.0)
    m.swell = 0.0
    zombie_draw(c, m, s, arms, old, look)
    im = c.image()
    # 가장 낮은 곳을 바닥에 붙인다
    drop = LOW_FOOT[1] + 1 - im.getbbox()[3]
    out = Image.new("RGBA", LOW_SIZE)
    out.paste(im, (0, drop))
    if dying:
        return out, None
    p = m.p

    def around(pts, r):
        q = [c.at(v) for v in pts]
        return box(min(v[0] for v in q) - r, min(min(v[1] for v in q) - r + drop, -2), max(v[0] for v in q) + r, min(0, max(v[1] for v in q) + r + drop))
    head = around([m.skull], p["head"][1] * 1.05)
    body = around([m.shoulder, m.hip], p["chest"] * 0.95 + s.get("front", 0.0) * 0.6)
    leg = around([m.hip] + [q for l in m.legs for q in l[:2]], p["rshin"][0])
    if flat:  # 서로 겹치지 않게 앞에서부터 머리, 몸통, 다리로 나눈다
        cut = head[0]
        body = (body[0], body[1], round(cut - body[0], 1), body[3])
        leg = (leg[0], leg[1], round(body[0] - leg[0], 1), leg[3])
    return out, [head, body, leg]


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
    k = 1.0 + 0.62 * m.swell
    x, y = m.hip[0] + 3.0 + 3.0 * m.swell, m.hip[1] - 9 - 2.0 * m.swell
    hot = ramp("#b83c22")

    def boils(u, v, n, s):
        b = blotch(u + 3, v + 20, 3.6, s + 2)
        return [(blotch(u, v, 5, s) > 0.6, None, -0.8), (b > 0.66 - 0.22 * m.swell, hot, 1.2), (b > 0.8 - 0.22 * m.swell, ramp("#e86038"), 1.5)]
    m.c.limb((x - 1, y - 2), (x, y + 3), 9.6 * k, 10.4 * k, Mat("#6e4a40", boils, spread=0.5, seed=seed))


def torn_open(cloth, extra=None):
    """배가 부풀어 옷이 터진 모습. 가슴과 옆구리에 옷이 남는다"""
    mt = Mat(cloth, layers(folds(3), stains(0.3)))

    def f(m, seed, i):
        s, h, t = m.shoulder, m.hip, m.swell
        x, y = h[0] + 3.0 + 3.0 * t, h[1] - 9 - 2.0 * t
        r = 10 + 6 * t
        belly(m, seed, i)
        m.c.poly([(s[0] - 5.5, s[1] - 2), (s[0] + 5.5, s[1] - 1), (x + r * 0.72, y - r * 0.62), (x + r * 0.2, y - r * 0.5), (x - r * 0.35, y - r * 0.72), (x - r * 0.62, y + 2), (h[0] - 6, h[1])], mt)
        m.c.poly([(h[0] - 6.5, h[1] - 3), (x - r * 0.2, y + r * 0.72), (x + r * 0.55, y + r * 0.78), (h[0] + 6, h[1] + 3), (h[0] - 6, h[1] + 3)], mt)
        if extra:
            extra(m, x, y, r)
    return f


def loose_tie(m, x, y, r):
    s = m.shoulder
    m.c.line((s[0] + 4, s[1] - 1), (x + r * 0.55, y - r * 0.5), "#8a2028", 2)
    m.c.line((x + r * 0.55, y - r * 0.5), (x + r * 0.86, y + r * 0.1), "#8a2028", 2)


def straps(m, x, y, r):
    s = m.shoulder
    m.c.line((s[0] - 2, s[1] - 2), (x - r * 0.3, y + r * 0.6), "#d0a030", 2)
    m.c.dot(x - r * 0.3, y + r * 0.6, "#e8e0c0", 2, 2)


def gown_tail(col, long=12):
    """뒤로 늘어진 가운이나 외투 자락"""
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 5.5, y - 5), (x + 4, y - 4), (max(k[0][0], k[1][0]) + 1, y + long - 1), (min(k[0][0], k[1][0]) - 5, y + long + 1)], mt)
    return f


def coat_front(col, inner):
    """앞이 벌어진 가운: 안쪽 옷과 드러난 갈비뼈가 보인다"""
    mt = Mat(col, layers(folds(4), stains(0.32)))

    def f(m, seed, i):
        sac(m, seed, i)
        s, h = m.shoulder, m.hip
        m.c.poly([(s[0] - 5, s[1]), (s[0] + 0.5, s[1] + 1), (h[0] + 0.5, h[1] + 1), (h[0] - 5.5, h[1] + 1)], mt)
        if inner:
            m.c.line((s[0] + 1, s[1] + 2), (h[0] + 1, h[1]), inner)
    return f


def beard(hat):
    mt, wool = Mat("#6a6058", folds(1.5, -0.8)), Mat(hat, folds(2, -0.8), spread=0.7)

    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.limb((x + rx * 0.35, y + ry * 0.55), (x + rx * 0.5, y + ry * 1.25), rx * 0.55, rx * 0.35, mt)
        m.c.limb((x - rx * 0.4, y - ry * 0.55), (x + rx * 0.35, y - ry * 0.65), rx * 0.95, rx * 0.8, wool)
    return f


def bare_back(m, seed):
    """중갑은 앞만 막혀 있다. 등은 옷이 찢겨 맨살이 드러났다"""
    s, h = m.shoulder, m.hip
    m.c.limb((s[0] - 3.6, s[1] + 3), (h[0] - 2.6, h[1] - 6), 2.9, 2.3, Mat("#8a4a48", rotten(0.4), seed=seed + 5))


def riot_vest(m, seed, i):
    """감염된 진압 경찰"""
    c, s, h = m.c, m.shoulder, m.hip
    bare_back(m, seed)
    v = Mat("#3a4256", layers(band(0.30, 0.34, None, -2), band(0.62, 0.66, None, -2), stains(0.12)), spread=0.95, seed=seed)
    c.limb((s[0] + 2.4, s[1] + 2.6), (h[0] + 2.0, h[1] - 3.5), 6.0, 5.2, v)
    c.dot(s[0] + 1, s[1] + 5, "#dfe4ec", 6, 2)
    for k in range(3):
        c.dot(h[0] - 0.5 + k * 3, h[1] - 6.5, "#1b1f2b", 2, 3)
    c.limb((h[0] - 4, h[1] - 0.6), (h[0] + 4.4, h[1] - 0.6), 1.5, 1.5, Mat("#1b1f2b"))
    c.limb((s[0] - 1.6, s[1] - 0.6), (s[0] + 0.6, s[1] + 2.6), 4.3, 3.8, Mat("#434c62", band(0.6, 1.0, None, -1), spread=0.95, seed=seed))


def fire_coat(m, seed, i):
    """감염된 소방관. 두꺼운 방화복에 노란 반사띠"""
    c, s, h = m.c, m.shoulder, m.hip
    bare_back(m, seed)
    stripe = layers(band(0.36, 0.52, ramp("#e8d858")), band(0.82, 0.98, ramp("#e8d858")), stains(0.12))
    c.limb((s[0] + 2.2, s[1] + 2.4), (h[0] + 2.2, h[1] + 1.0), 6.1, 5.6, Mat("#b08040", stripe, spread=0.8, seed=seed))
    c.line((s[0] + 5.5, s[1] + 1), (h[0] + 5.5, h[1] + 2), "#4a3018")
    c.limb((s[0] - 1.6, s[1] - 0.4), (s[0] + 0.4, s[1] + 2.8), 4.2, 3.8, Mat("#b08040", band(0.5, 0.9, ramp("#e8d858")), spread=0.8, seed=seed))


def fire_helmet(m, seed, i):
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    red = Mat("#b83428", stains(0.08), spread=0.8, seed=seed)
    c.limb((x + rx * 0.45, y + ry * 0.1), (x + rx * 0.55, y + ry * 0.5), rx * 0.86, rx * 0.74, Mat("#2c2e36", spread=0.9))  # 호흡 마스크
    c.dot(x + rx * 0.5, y - ry * 0.12, "#8fb8c8", 4, 2)
    c.dot(x + rx * 0.8, y - ry * 0.02, "#ff4a38", 1, 1)
    c.limb((x + rx * 1.35, y + ry * 0.55), (x + rx * 1.5, y + ry * 0.65), 1.5, 1.5, Mat("#6a6e78"))
    c.limb((x - rx * 0.3, y - ry * 0.62), (x + rx * 0.3, y - ry * 0.66), rx * 1.12, rx * 1.0, red)
    c.limb((x - rx * 1.7, y - ry * 0.05), (x + rx * 1.5, y - ry * 0.42), 1.0, 0.9, red)
    c.dot(x + rx * 0.5, y - ry * 1.2, "#f0d860", 3, 4)


def army_vest(m, seed, i):
    """감염된 군인. 방탄판에 탄창 주머니"""
    c, s, h = m.c, m.shoulder, m.hip
    bare_back(m, seed)
    c.limb((s[0] + 2.4, s[1] + 2.6), (h[0] + 2.0, h[1] - 3.5), 6.0, 5.2, Mat("#6a6f48", layers(camo, band(0.5, 0.54, None, -2)), spread=0.85, seed=seed))
    for k in range(3):
        c.poly([(h[0] - 2.6 + k * 3.4, h[1] - 9), (h[0] + 0.2 + k * 3.4, h[1] - 9), (h[0] + 0.2 + k * 3.4, h[1] - 3.6), (h[0] - 2.6 + k * 3.4, h[1] - 3.6)], Mat("#4a4e34"), 0.55)
    c.limb((h[0] - 4, h[1] - 0.6), (h[0] + 4.4, h[1] - 0.6), 1.5, 1.5, Mat("#2c2a20"))
    c.limb((s[0] - 1.6, s[1] - 0.6), (s[0] + 0.6, s[1] + 2.6), 4.2, 3.7, Mat("#5c6240", camo, spread=0.85, seed=seed))


def camo(u, v, n, seed):
    return [(blotch(u, v + 20, 3.0, seed + 6) > 0.6, ramp("#3c4430"), 0), (blotch(u + 30, v, 2.6, seed + 7) > 0.68, ramp("#8a8258"), 0)]


def army_helmet(m, seed, i):
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    c.limb((x + rx * 0.2, y + ry * 0.25), (x + rx * 0.3, y + ry * 0.55), rx * 0.95, rx * 0.8, Mat("#3c4034", folds(2, -0.8)))  # 복면
    c.limb((x - rx * 0.3, y - ry * 0.55), (x + rx * 0.3, y - ry * 0.6), rx * 1.18, rx * 1.05, Mat("#6a6f48", camo, spread=0.85, seed=seed))
    c.limb((x - rx * 0.9, y - ry * 0.2), (x - rx * 0.8, y + ry * 0.25), 1.8, 1.6, Mat("#5c6240"))
    c.dot(x + rx * 0.2, y - ry * 0.16, "#14161a", 5, 3)
    c.dot(x + rx * 0.65, y - ry * 0.02, "#ff4a38", 2, 1)
    c.dot(x + rx * 0.15, y - ry * 0.95, "#22241c", 4, 3)


def riot_helmet(m, seed, i):
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    shell = Mat("#2e3444", stains(0.08), spread=1.0, seed=seed)
    c.limb((x - rx * 0.75, y + ry * 0.1), (x - rx * 0.85, y + ry * 0.8), 2.4, 2.0, shell)  # 목 가리개
    c.limb((x - rx * 0.25, y - ry * 0.45), (x + rx * 0.2, y - ry * 0.45), rx * 1.2, rx * 1.1, shell)
    c.dot(x - rx * 0.7, y - ry * 0.15, "#d8dde6", 5, 1)
    # 금이 간 투명한 얼굴 가리개. 안에서 눈이 붉게 비친다
    c.poly([(x + rx * 0.1, y - ry * 0.5), (x + rx * 1.35, y - ry * 0.42), (x + rx * 1.5, y + ry * 0.55), (x + rx * 0.9, y + ry * 1.0), (x + rx * 0.05, y + ry * 0.8)],
           Mat("#6f93a8", spread=0.55), 0.75)
    c.dot(x + rx * 0.45, y - ry * 0.05, "#ff4a38", 2, 1)
    c.line((x + rx * 1.2, y - ry * 0.35), (x + rx * 0.7, y + ry * 0.2), "#e6f4fa")
    c.line((x + rx * 0.7, y + ry * 0.2), (x + rx * 1.2, y + ry * 0.6), "#e6f4fa")
    c.dot(x + rx * 0.2, y + ry * 0.55, "#7c1820", 3, 1)
    c.line((x + rx * 0.0, y - ry * 0.55), (x + rx * 1.4, y - ry * 0.48), "#12141c")


def sac(m, seed, i):
    """드러난 갈비뼈와 부풀어 오른 목 주머니"""
    ribs(m, seed, i)
    k = 1.6 if i == 8 else 1.0
    g = Mat("#9a48c8", lambda u, v, n, s: [(blotch(u, v + 9, 2.4, s) > 0.6, ramp("#e09aff"), 1)], seed=seed)
    m.c.limb((m.neck[0] + 2.5, m.neck[1] - 1), (m.neck[0] + 3.2, m.neck[1] + 1.5), 3.4 * k, 2.8 * k, g)


def drool(m, seed, i):
    x, y = m.skull
    if i in (8, 9):  # 입을 벌리고 하늘을 본다
        m.c.limb((x - 0.5, y - 6), (x + 0.5, y - 9), 1.8, 1.3, Mat("#c070f0", spread=0.5))
        return
    m.c.line((x + 3.6, y + 3), (x + 3.8, y + 7), "#c070f0")


SLIM = plan(0.95, chest=5.0, waist=4.2, rarm=(2.1, 1.7), rfarm=(1.7, 1.4), rthigh=(3.7, 2.5), rshin=(2.3, 1.6))
FAST_SLIM = plan(0.94, chest=4.7, waist=3.9, rarm=(2.0, 1.6), rfarm=(1.6, 1.3), rthigh=(3.5, 2.4), rshin=(2.2, 1.6))


def dress(col):
    """허벅지까지 내려오는 치마"""
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed, i):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 4.4, y - 4), (x + 4.4, y - 4), (max(k[0][0], k[1][0]) + 3.6, y + 9), (min(k[0][0], k[1][0]) - 3.8, y + 8)], mt)
    return f


def hoodie(col):
    mt = Mat(col, layers(folds(3), stains(0.15)))

    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.limb((x - rx * 0.5, y - ry * 0.5), (x - rx * 0.6, y + ry * 0.8), rx * 0.85, rx * 0.8, mt)
        m.c.limb((x - rx * 0.4, y - ry * 0.65), (x + rx * 0.4, y - ry * 0.75), rx * 0.8, rx * 0.5, mt, False)
    return f


def zombies():
    grey = "#7d8a70"
    walkers = [
        dict(seed=11, skin=grey, shirt="#a7a596", pants="#34363f", hair=short_hair("#2b2422"), on_body=tie),
        dict(seed=23, skin="#8a8c78", shirt="#6d4a48", pants="#3b4258", hair=patchy("#3a3028"), on_body=ribs),
        dict(seed=37, skin="#84907c", shirt="#5c6b58", pants="#4a3f36", hair=None, on_body=vest, on_head=helmet("#c8a03a")),
        dict(seed=41, skin="#93907e", shirt="#6b5876", pants="#93907e", hair=long_hair("#4a3226"), before_body=skirt("#3c3350")),
        dict(seed=53, skin="#8c9a90", shirt="#8fa6a2", pants="#8c9a90", boot="#8c9a90", hair=patchy("#5a5048"), on_body=gown_top, bare_arm=True),
        dict(seed=211, skin="#96917e", shirt="#a8606a", pants="#3a4a66", hair=long_hair("#a07a44"), plan=SLIM),
        dict(seed=223, skin="#8d9482", shirt="#4d6a6a", pants="#8d9482", hair=ponytail("#2a2024"), plan=SLIM, on_body=dress("#4d6a6a"), bare_arm=True),
        dict(seed=227, skin="#9a9684", shirt="#7a6a4a", pants="#4a4640", hair=short_hair("#b0aca4"), on_body=ribs),
        dict(seed=229, skin="#87907c", shirt="#46527a", pants="#2e3038", hair=None, on_head=hoodie("#46527a")),
        dict(seed=233, skin="#90968a", shirt="#d0ccc4", pants="#c4c4c0", boot="#b0b0ac", hair=bob("#5a2c24"), plan=SLIM, on_body=ribs),
    ]
    zombie_rows(walkers, "walker.png", low=True, gaits=4, losses=[("_g2", dict(guard=True)), ("_g1", dict(guard=True, lost=1)), ("_a1", dict(lost=1)), ("_a0", dict(lost=2))])
    fallen_arms(walkers)
    zombie_rows([
        dict(seed=61, skin="#9a8b72", shirt="#7c3230", pants="#2c2e38", hair=short_hair("#1e1a1c")),
        dict(seed=67, skin="#948f7c", shirt="#3f5668", pants="#55504a", hair=patchy("#4a3a28"), bare_arm=True),
        dict(seed=241, skin="#9c947e", shirt="#a04a78", pants="#26262e", hair=ponytail("#7a4a2a"), plan=FAST_SLIM, bare_arm=True),
        dict(seed=251, skin="#8e9484", shirt="#3a7a70", pants="#5a5e6a", hair=bob("#1e1a20"), plan=FAST_SLIM),
        dict(seed=257, skin="#94907a", shirt="#94907a", pants="#6a3a2c", hair=short_hair("#5a3a20"), bare_arm=True, on_body=ribs),
        dict(seed=263, skin="#948a74", shirt="#2e5a9a", pants="#33343c", hair=None, on_head=helmet("#3a78c0")),
    ], "runner.png", low=True, gaits=4, fast=True, plan=plan(0.97, chest=5.4, waist=4.0), lean=0.5, stride=0.85, lift=1.2, knee=0.35, head_lean=-0.25, arm=-0.3, fore=0.9, arm2=1.3, fore2=1.9)
    zombie_rows([
        dict(seed=71, skin="#93765e", shirt="#5c5044", pants="#3a342e", hair=None, on_body=belly),
        dict(seed=311, skin="#96806a", shirt="#8fb0b4", pants="#8fb0b4", boot="#96806a", hair=patchy("#4a4038"), on_body=torn_open("#8fb0b4")),  # 환자복
        dict(seed=313, skin="#8e7a66", shirt="#2e3442", pants="#2e3442", hair=short_hair("#2a2422"), on_body=torn_open("#363d4e", loose_tie)),  # 정장
        dict(seed=317, skin="#947a60", shirt="#b06a2c", pants="#2f4468", boot="#5a4630", hair=None, on_head=helmet("#c8a03a"), on_body=torn_open("#34507c", straps)),  # 작업복
        dict(seed=331, skin="#987e6c", shirt="#8a3a5a", pants="#987e6c", hair=long_hair("#3a2620"), on_body=torn_open("#8a3a5a"), before_body=skirt("#7a3450")),
    ], "bomber.png", low=True, gaits=4, swell=True, size=(104, 100), origin=(46, 96),
                plan=plan(1.0, rthigh=(4.6, 3.6), rshin=(3.3, 2.4)), lean=-0.05, stride=0.3, wide=1.0, front=6.0, arm=0.6, fore=0.9, arm2=0.3, fore2=0.6)
    zombie_rows([
        dict(seed=83, skin="#8a7f98", shirt="#3c3a4c", pants="#2f3040", hair=None, bare_arm=True, on_body=sac),
        dict(seed=337, skin="#8c8298", shirt="#c8ccca", pants="#3c4454", hair=short_hair("#6a6664"), short=False, on_body=coat_front("#c8ccca", "#5a86a8"), before_body=gown_tail("#b8bcba", 14)),  # 의사 가운
        dict(seed=347, skin="#857a90", shirt="#5a4a38", pants="#3e3a34", hair=None, short=False, on_body=coat_front("#5a4a38", None), before_body=gown_tail("#4c3e30", 11), on_head=beard("#6a3a34")),  # 노숙자
        dict(seed=349, skin="#90869e", shirt="#a84a3c", pants="#3a4c70", hair=long_hair("#6a4a30"), on_body=sac),  # 평상복
        dict(seed=353, skin="#8a8096", shirt="#4c6a58", pants="#6a5e4c", hair=bob("#b8b4ac"), short=False, on_body=coat_front("#4c6a58", "#c0b490")),  # 뜨개옷 노인
    ], "spitter.png", low=True, gaits=4,
                plan=plan(1.04, chest=5.0, waist=3.7, neck=5.0, uarm=11.5, farm=12.0, rarm=(2.0, 1.6), rfarm=(1.7, 1.3)),
                size=(76, 76), origin=(38, 73), lean=0.32, on_top=drool, arm=0.5, fore=0.8, arm2=0.2, fore2=0.5, eye="#f0b0ff", sky=True)
    # 줄 차례는 data.gd 의 ARMOR_KINDS 와 같다
    zombie_rows([
        dict(seed=97, skin="#8a947c", shirt="#39455f", pants="#39455f", boot="#1c1d24", on_body=riot_vest, on_head=riot_helmet),
        dict(seed=101, skin="#94907a", shirt="#a87a3c", pants="#8a6a3a", boot="#1f1c1a", on_body=fire_coat, on_head=fire_helmet),
        dict(seed=103, skin="#8a8c74", shirt="#5c6240", pants="#5c6240", boot="#3a3024", on_body=army_vest, on_head=army_helmet),
    ], "armor.png",
                plan=plan(1.05, rthigh=(3.7, 2.7)), size=(76, 76), origin=(38, 73), lean=0.1, stride=0.3, torn=0.12, torn_leg=0.3, hair=None, face=False,
                arm=0.9, fore=1.35, front=1.5, low=True, gaits=4)


# --- 짐승 -------------------------------------------------------------

def saddle(col):
    """등만 검은 셰퍼드 무늬"""
    return lambda u, v, n, seed: [(v < 0.5 + noise(np.floor(u / 2), 0, seed) * 1.5, ramp(col), 0)]


def patches(col):
    return lambda u, v, n, seed: [(blotch(u + 11, v + 7, 5.0, seed + 4) > 0.55, ramp(col), 0)]


# leg: 다리 길이, body: 몸통 굵기, long: 몸길이, muzzle: 주둥이 [길이, 굵기], ear: 귀 모양, tail: 꼬리 길이
DOGS = [
    dict(seed=5, fur="#8a6440", mark=saddle("#2e2622"), leg=8.5, body=1.0, long=1.0, muzzle=(7.5, 2.5), ear="up", tail=10),  # 셰퍼드
    dict(seed=8, fur="#34323a", mark=None, leg=9.6, body=0.84, long=0.96, muzzle=(8.5, 2.1), ear="sharp", tail=2, chest="#8a5230"),  # 도베르만
    dict(seed=13, fur="#b09a80", mark=patches("#6a4a36"), leg=6.0, body=1.24, long=0.84, muzzle=(4.0, 3.4), ear="flop", tail=3),  # 불도그
    dict(seed=17, fur="#8c929c", mark=patches("#c8ccd0"), leg=8.5, body=1.08, long=1.0, muzzle=(7.0, 2.6), ear="up", tail=11),  # 늑대개
    dict(seed=19, fur="#b8884a", mark=None, leg=8.0, body=1.02, long=1.0, muzzle=(7.0, 2.8), ear="flop", tail=11),  # 리트리버
]


DOG_SETS = {"run": 0, "prowl": 16, "crouch": 32, "takeoff": 35, "air": 36, "land": 37, "skid": 38, "bite": 39, "hurt": 41, "tumble": 42, "lie": 49}


def dog_pose(i):
    """개의 자세 한 칸: 앞뒤 기울기, 몸 높이, 다리 각도 함수, 머리 [앞, 아래], 입, 뒤집힌 각도"""
    def still(front, back, bend=0.35):
        return lambda off, is_front: ((front if is_front else back) + 0.07 * math.sin(off * 3), bend)
    if i < 16:
        ph = i / 16 * math.tau
        return dict(pitch=0.13 * math.sin(ph), up=abs(math.sin(ph)) * 2.4, tail=2 * math.sin(ph), head=(0.8 * math.cos(ph), 0.8 * math.sin(ph + 0.6)),
                    leg=lambda off, front: (math.sin(ph + off) * 0.82, 0.3 + max(0, math.cos(ph + off)) * 0.95))
    if i < 32:  # 몸을 낮추고 노려보며 걷는다
        ph = i / 16 * math.tau
        return dict(pitch=0.12, up=-3.6 + 0.4 * math.sin(ph * 2), tail=-1, head=(3, 6 + 0.5 * math.sin(ph)),
                    leg=lambda off, front: (math.sin(ph + (off if front else off - 1.2)) * 0.36 + (0.2 if front else 0.0), 0.75 + max(0, math.cos(ph + off)) * 0.5))
    return [
        dict(pitch=0.16, up=-2.5, head=(1, 3), leg=still(0.35, 0.3, 0.8)), dict(pitch=0.26, up=-4.5, head=(1, 4), leg=still(0.55, 0.45, 1.1), jaw=1),
        dict(pitch=0.3, up=-6.0, head=(0, 4), leg=still(0.7, 0.6, 1.35), jaw=1),
        dict(pitch=-0.42, up=1.5, head=(1, 0), leg=still(1.15, -0.95, 0.5), jaw=1), dict(pitch=-0.12, up=3, head=(3, 2), leg=still(1.2, -1.15, 0.2), jaw=1),
        dict(pitch=0.34, up=0.5, head=(0, 1), leg=still(0.6, -0.4, 0.2)), dict(pitch=-0.2, up=-3.6, head=(-2, -1), leg=still(1.0, 0.75, 0.2), tail=4),
        dict(pitch=0.1, up=-1.5, head=(3, 1), leg=still(0.3, -0.35, 0.3), jaw=1.6), dict(pitch=0.18, up=-2.5, head=(5, 5), leg=still(0.45, -0.5, 0.3)),
        dict(pitch=-0.16, up=-0.5, head=(-4, -3), leg=still(0.5, 0.1, 0.5), jaw=1.3, tail=-3),
    ][i - 32] if i < 42 else dict(pitch=0.0, up=0.0, head=(-1, -1), leg=still(0.5 - 0.06 * (i - 42), 0.1 + 0.05 * (i - 42), 0.9), jaw=0.6, turn=-math.pi * 0.94 * ((i - 42) / 7) ** 0.8, tail=-2)


def dog():
    rows = []
    SETS["dog"] = {**DOG_SETS, "walk": WALK, "gaits": 2, "cycles": [62.0, 27.0]}
    for b in DOGS:
        row, hits = [], []
        seed, L, T = b["seed"], b["leg"], b["body"]
        for i in range(50):
            pose = dog_pose(i)
            c = Canvas(80, 52, 40, 49)
            hop, pitch, jaw = pose["up"], pose["pitch"], pose.get("jaw", 0)
            coat = Mat(b["fur"], layers(rotten(0.2), folds(3, -0.6), *([b["mark"]] if b["mark"] else [])), seed=seed)
            plain = Mat(b["fur"], layers(rotten(0.2), folds(3, -0.6)), seed=seed)
            dark = Mat(b["fur"], spread=0.5, seed=seed)
            dark.ramp = (dark.ramp * 0.72).astype(int)
            fx, bx = 11.0 * b["long"], -12.0 * b["long"]
            fy, by = -L * 2 - 1 - hop + pitch * 11, -L * 2 - hop - pitch * 11

            def leg(x, y, off, front, m):
                a, k = pose["leg"](off, front)
                knee = polar((x, y), a, L)
                foot = polar(knee, a - k if front else a + k * 0.9 - 0.55, L)
                if foot[1] > -1.2 and "turn" not in pose:
                    foot = (foot[0], -1.2)
                c.limb((x, y), knee, (3.4 if not front else 2.8) * T, 1.8 * T, m)
                c.limb(knee, foot, 1.7 * T, 1.1 * T, m)
                c.limb(foot, (foot[0] + 2, foot[1]), 1.2, 1.0, m)
            if "turn" in pose:  # 구르듯 뒤집힌다
                t = pose["turn"]
                c.turned = (math.cos(t), math.sin(t), 0.0, by, 0.0, by)
            leg(fx - 1, fy, 1.2, True, dark)
            leg(bx + 1, by, 4.0, False, dark)
            c.limb((bx - 3, by - 2), (bx - 2 - b["tail"], by - 2 - b["tail"] * 0.3 + pose.get("tail", 0)), 1.6, 0.7, coat)
            mid = (0, (fy + by) / 2)
            c.limb((bx, by - 1), mid, 4.6 * T, 4.2 * T, coat)
            c.limb(mid, (fx, fy - 0.5), 4.8 * T, 6.2 * T, coat)
            if b.get("chest"):
                c.limb((fx + 2, fy + 1), (fx + 3, fy + 3), 2.6, 2.2, Mat(b["chest"]))
            c.limb((1, mid[1] + 0.5), (6, fy + 1), 3.0 * T, 3.2 * T, Mat("#6a1a20"))
            for j in range(4):
                c.line((0.5 + j * 2, fy - 2.5), (0 + j * 2, fy + 3), "#cfc3a2")
            nx, ny = fx + 8 + pose["head"][0], fy - (7 if T < 1.2 else 4) + pose["head"][1]
            far, fat = b["muzzle"]
            c.limb((fx + 1, fy - 2), (nx, ny), 4.4 * T, 3.4 * T, coat)
            c.limb((nx, ny), (nx + 2, ny), 4.0 * T, 3.6 * T, plain)
            c.limb((nx + 2, ny + 0.6), (nx + 1.5 + far, ny + 1.6), fat, fat * 0.65, Mat(b["chest"]) if b.get("chest") else plain)
            c.limb((nx + 2, ny + 4), (nx + far, ny + 5 + 1.8 * jaw), 1.4, 0.9, plain)
            c.line((nx + 3, ny + 3.6), (nx + 1.5 + far, ny + 3.4), "#d8ceb0")
            c.dot(nx + 2 + far, ny + 0.6, "#120e14", 2, 2)
            if b["ear"] == "flop":
                c.limb((nx - 1.5, ny - 2.5), (nx - 2.5, ny + 2.5), 1.6, 1.3, dark)
            else:
                w = 4.5 if b["ear"] == "up" else 3.2
                c.poly([(nx - 2, ny - 2.5), (nx - 2.5, ny - (8 if w > 4 else 9.5)), (nx - 2 + w, ny - 3)], dark)
            c.dot(nx + 2.5, ny - 1.5, "#ff5a3a", 2, 1)
            leg(fx + 1, fy, 0.0, True, plain)
            leg(bx - 1, by, 2.8, False, plain)
            im = c.image()
            if "turn" in pose:
                drop = 50 - im.getbbox()[3]
                low = Image.new("RGBA", im.size)
                low.paste(im, (0, drop))
                im = low
            row.append(im)
            hits.append([box(nx - 3 * T, ny - 5, nx + 2.5 + far, ny + 6), box(bx - 4 * T, min(fy, by) - 6 * T, fx + 4 * T, max(fy, by) + 5 * T),
                         box(bx - 5, min(-4.0, max(fy, by) + 5 * T), fx + 5, 0)])
        rows.append(row)
        HIT.setdefault("dog", []).append(hits)
    sheet(rows, "dog.png")


# k: 크기, beak: 부리 [길이, 색], hook: 굽은 부리
BIRDS = [
    dict(seed=4, body="#463a5a", wing="#2f2740", head="#463a5a", k=1.12, beak=(5, "#8a7a5a"), plump=1.0),  # 까마귀
    dict(seed=6, body="#8a90a0", wing="#6a7080", head="#5a7a78", k=0.92, beak=(3, "#b09880"), plump=1.25, bars=True),  # 비둘기
    dict(seed=9, body="#6a4a30", wing="#4c3422", head="#d8d0c0", k=1.3, beak=(4.6, "#d8a030"), plump=1.0, hook=True),  # 독수리
    dict(seed=12, body="#8a5a52", wing="#5a3440", head="#b07a68", k=1.2, beak=(5, "#5a4a40"), plump=1.15, hook=True, bomb=True),  # 돌연변이: 발에 수류탄
    dict(seed=12, body="#8a5a52", wing="#5a3440", head="#b07a68", k=1.2, beak=(5, "#5a4a40"), plump=1.15, hook=True),  # 돌연변이: 떨군 뒤
]


BIRD_SETS = {"flap": 0, "glide": 16, "rear": 19, "dive": 21, "hurt": 23, "tumble": 25, "lie": 33}


def bird_pose(i):
    """새의 자세 한 칸: 날개 높이(-1~1), 몸이 기운 각도(양수면 머리가 아래), 접은 날개"""
    if i < 16:  # 내려칠 때는 빠르고 올릴 때는 느리다
        q = i / 16
        q = q / 0.4 * 0.5 if q < 0.4 else 0.5 + (q - 0.4) / 0.6 * 0.5
        return math.cos(q * math.tau), -0.08 + 0.09 * math.sin(q * math.tau), False
    if i < 25:
        return [(0.34, -0.2, False), (0.26, 0.0, False), (0.3, 0.22, False), (0.7, -0.45, False), (1.0, -0.7, False), (0, 0.55, True), (0, 0.8, True),
                (-0.7, -0.5, False), (0.8, 0.35, False)][i - 16]
    if i < 33:
        return 0.75 if i % 2 else 0.3, (i - 25) / 8 * math.tau, False
    return -0.25, math.pi * 1.04, False


def bird():
    rows = []
    SETS["bird"] = {**BIRD_SETS, "walk": WALK, "gaits": 1, "cycles": [40.0]}
    for b in BIRDS:
        k, fat = b["k"], b["plump"]
        row, hits = [], []
        feather = Mat(b["body"], layers(folds(2, -1), rotten(0.14)), spread=0.8, seed=b["seed"])
        near = Mat(b["body"], layers(folds(2, -1), *([band(0.55, 0.66, None, -2)] if b.get("bars") else []), rotten(0.12)), spread=0.8, seed=b["seed"])
        far = Mat(b["wing"], folds(2, -1))
        for i in range(34):
            c = Canvas(72, 72, 36, 38)
            up, tilt, dive = bird_pose(i)
            c.turned = (math.cos(tilt), math.sin(tilt), 0.0, 0.0, 0.0, 0.0)

            def wing(m, dy):
                tip = (-10 if not dive else -18, -13 * up - 2 if not dive else -7)
                for j in range(5):
                    q = j / 4
                    e = (tip[0] - 4 + q * 9, tip[1] + q * (4 + 5 * up) + dy)
                    c.limb(((2 - q * 4) * k, -k), (e[0] * k, e[1] * k), 2.2 * k, 0.9 * k, m)

            def limb(p0, p1, r0, r1, m):
                c.limb((p0[0] * k, p0[1] * k), (p1[0] * k, p1[1] * k), r0 * k, r1 * k, m)
            wing(far, -2)
            limb((-3, 1), (-14, 3), 2.6, 1.6, feather)
            limb((-5, 0), (5, -1), 4.2 * fat, 3.8 * fat, feather)
            limb((-1, 1.5), (2, 2), 2.0, 1.8, Mat("#6a1a20"))
            limb((5, -2), (9, -4), 3.2, 3.0, Mat(b["head"], folds(2, -0.6), seed=b["seed"]))
            n, col = b["beak"]
            limb((11, -3.6), (11 + n, -2), 1.5, 0.6 if not b.get("hook") else 1.1, Mat(col))
            if b.get("hook"):
                c.line(((11 + n) * k, -2 * k), ((11 + n) * k, 0.6 * k), "#8a6018", 2)
            c.dot(9.5 * k, -5 * k, "#ff4a30", 2, 2)
            for x in (-1, 2):
                c.line((x * k, 4 * k), ((x + 2) * k, 8 * k), "#8a7a5a")
            if b.get("bomb"):
                c.limb((1.6 * k, 9.5 * k), (1.6 * k, 11.5 * k), 3.4, 3.2, Mat("#5c7a3c", folds(2, -1), spread=0.8))
                c.dot(0.6 * k, 7.0 * k, "#d8d0c0", 3, 2)
                c.dot(3.4 * k, 7.6 * k, "#ff5040", 1, 1)
            wing(near, 0)
            row.append(c.image())
            if i == 33:
                row[-1] = Image.new("RGBA", (72, 72))
                im = c.image()
                row[-1].paste(im, (0, 40 - im.getbbox()[3]))
            (hx, hy), (tx, ty) = c.at((9.5 * k, -4 * k)), c.at((-3.5 * k, 0))
            hits.append([box(hx - 4.5 * k, hy - 4 * k, hx + 5 * k, hy + 4 * k), box(tx - 8.5 * k, ty - 6 * k * fat, tx + 8.5 * k, ty + 6 * k),
                         box(-3 * k, 6 * k, 5 * k, 8 * k)])
        rows.append(row)
        HIT.setdefault("bird", []).append(hits)
    sheet(rows, "bird.png")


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
    stand = STAND
    rolls = [roll_frame(Look(SUIT, SUIT, SUIT_LEG, None, cap="#a8322a"), k) for k in np.arange(0, 4, 0.5)]
    sheet([[frame(walk(i / 2, 0.6, 0.9), 0.1) for i in range(WALK)] + [frame(stand, 0.04)] + rolls], "final1.png")
    HIT["final1"] = [hits]
    SETS["final1"] = {"walk": WALK, "gaits": 1, "cycles": [58.0], "stand": WALK, "roll": WALK + 1, "lie": WALK}


def half():
    """30일 2단계: 앞쪽 절반은 사람, 뒤쪽 절반은 뒤틀린 살"""
    row = []
    meat = Mat("#8a5660", layers(rotten(0.4), folds(3)), seed=181)
    p = plan(1.22, chest=8.6, waist=6.2)
    big = plan(1.22, uarm=17, farm=19, rarm=(5.6, 4.8), rfarm=(4.8, 5.6), hand=4.6)
    ready = ([(0.4, 0.5), (-0.4, 0.4)], (2.7, 3.0), (-1.6, -2.2), 0.0)
    blow = ([(0.7, 0.6), (-0.6, 0.3)], (1.3, 1.5), (1.0, 1.4), 0.45)
    rest = ([(0.2, 0.3), (-0.25, 0.25)], (0.4, 0.9), (-0.5, 0.1), 0.22)
    poses = []
    for i in range(WALK):
        ph = i / WALK * math.tau
        poses.append((walk(i / 2, 0.5, 0.8, 0.25), (0.4 + 0.15 * math.sin(ph), 0.9), (-0.5 + 0.12 * math.cos(ph), 0.1), 0.22 + 0.03 * math.sin(ph * 2)))
    poses += [mix(rest, ready, 0.5), mix(rest, ready, 0.9), mix(ready, blow, 0.12), blow, mix(blow, rest, 0.12), mix(blow, rest, 0.55),
              ([(0.12, 0.2), (-0.2, 0.05)], (0.5, 0.2), (-0.3, -0.5), 0.0)]
    SETS["final2"] = {"walk": WALK, "gaits": 1, "kinds": 1, "cycles": [62.0], "attack": WALK, "lie": WALK + 6}
    for legs, a, b, lean in poses:
        c = Canvas(112, 96, 56, 92)
        m = Man(c, p, legs, lean, 0.05)
        HIT.setdefault("final2", [[]])[0].append(m.hit(1.0))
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
# 무기와 팔을 따로, 5도마다 한 바퀴 미리 그려 둔다. holds.gd 가 자세에 맞춰 이어 붙인다.

STEPS = 72
STEEL = Mat("#4a4e5c", spread=0.75)
LIGHT_STEEL = Mat("#8a90a0", spread=0.6)
BLACK = Mat("#2a2b34", spread=0.9)
WOOD = Mat("#7a4a2c", folds(3, -0.7))
OLIVE = Mat("#59603f")
WHITE = Mat("#b8bcc8")
RED = Mat("#a03426")
BRASS = Mat("#c09040")


HERO_ARM, COP_ARM = SLEEVE, (COP_SLEEVE, COP_FORE)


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
        upper, fore = sleeve if isinstance(sleeve, tuple) else (sleeve, sleeve)
        self.c.limb(s, e, 2.6, 2.1, upper)
        self.c.limb(e, h, 2.1, 1.7, fore)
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


# --- 진화한 무기: 이름 뒤에 2가 붙는다 ----------------------------------

GUN = Mat("#30333f", spread=0.8)
CHROME = Mat("#aab2c4", spread=0.7)
CYAN = Mat("#4fd0ff", spread=0.7)
BLUE_FIRE = Mat("#3c8cff", spread=0.8)
EMBER = Mat("#ff8a30", spread=0.8)
CAMO = Mat("#4a5238", camo, spread=0.9)
SAND = Mat("#8a7a56", spread=0.8)
VIOLET = Mat("#9a5cff", spread=0.8)
NIGHT = Mat("#23202e", spread=1.0)
NIGHT_EDGE = Mat("#8a5cd8", spread=0.7)


def g_pistol2(h):
    for u, v in ((2.5, -5.5), (-1.5, 2.0)):  # 두 손에 한 자루씩
        h.q(15 + u, -3 + v, 26 + u, 0.8 + v, CHROME if v > 0 else STEEL)
        h.q(16 + u, -3 + v, 24 + u, -2 + v, BLACK)
        h.q(15 + u, 0.6 + v, 18.4 + u, 5.4 + v, WOOD if v > 0 else BLACK)
        h.c.dot(*h.at(25 + u, -0.6 + v), "#ffcf4a")


def g_smg2(h):
    h.q(2, -2.4, 9, 0.6, GUN)
    h.q(8, -4, 24, 1.8, GUN)
    h.q(10, -5.4, 20, -3.8, RED)
    h.bar(24, -1.2, 29, -1.2, 2.5, LIGHT_STEEL)
    for u in (24, 26.4, 28.8):
        h.q(u, -3.2, u + 0.9, 0.8, BLACK)
    h.bar(15.5, 5.5, 16.5, 5.5, 4.4, STEEL)  # 드럼 탄창
    h.bar(15.5, 5.5, 16, 5.5, 1.8, BRASS)
    h.q(10, 1, 12.6, 6, BLACK)


def g_shotgun2(h):
    h.q(0, -1.8, 9, 4, BLACK)
    h.q(8, -3.4, 18, 2.4, GUN)
    h.q(17, -3.4, 41, -0.6, LIGHT_STEEL)
    h.q(17, -0.6, 40, 1.6, STEEL)
    h.q(19, 1.2, 30, 4, RED)
    h.q(38, -4.2, 42.5, 2.4, BLACK)
    h.q(10, -4.6, 16, -3.2, BRASS)


def g_rifle2(h):
    h.q(0, -2.2, 8, 3.2, GUN)
    h.q(7, -3.2, 22, 2, GUN)
    h.bar(11, -5.4, 18, -5.4, 1.5, BLACK)
    h.c.dot(*h.at(19, -5.4), "#ff5040", 2, 2)
    h.q(21, -2.6, 31, 0.6, OLIVE)
    h.q(30, -1.8, 40, 0, LIGHT_STEEL)
    h.bar(22, 3.4, 31, 3.4, 2.2, STEEL)  # 총열 아래 유탄 발사기
    h.bar(31.5, 3.4, 32.5, 3.4, 1.5, BLACK)
    h.q(14, 1.8, 18, 10, BRASS)
    h.q(9, 1.6, 11.6, 6, BLACK)


def g_flame2(h):
    h.q(2, -3.4, 16, 2.6, GUN)
    h.q(4, -2, 14, -0.6, BLUE_FIRE)
    h.bar(7, 5.6, 18, 5.6, 3.2, BLUE_FIRE)
    h.q(11, 2.6, 12.6, 8.8, STEEL)
    h.q(15, -2, 36, 0.6, CHROME)
    h.q(24, -3, 26, 1.6, BLACK)
    h.q(35, -4, 41, 2.6, BLACK)
    h.c.dot(*h.at(42, -1), "#8ad8ff", 3, 3)
    h.c.dot(*h.at(43, 0), "#f0fcff")


def g_sniper2(h):
    h.q(-2, -2, 10, 4, GUN)
    h.q(9, -3, 27, 2.4, SAND)
    h.q(26, -1.8, 47, 0.6, STEEL)
    h.q(45, -3.4, 50, 2.2, BLACK)
    h.q(9, -8, 23, -4, BLACK)
    h.q(22, -8.4, 24.4, -3.6, CYAN)
    h.q(12, -4.4, 14, -3, STEEL)
    h.q(14, 2, 19, 8, BLACK)
    h.q(31, 0.4, 32.6, 8, STEEL)
    h.q(34, 0.4, 35.4, 7, STEEL)


def g_rpg2(h, loaded=True):
    """네모난 조준 장치가 달린 현대식 2연장 발사기"""
    grey = Mat("#5a6258", spread=0.8)
    h.q(-15, -7, 28, 2.6, grey)
    h.q(-15, -2.6, 28, -1.6, BLACK)
    h.q(-18, -7.8, -13, 3.4, BLACK)
    h.q(26, -7.8, 30, 3.4, BLACK)
    h.q(8, -13, 20, -6.6, GUN)
    h.q(19, -12, 22, -7.6, CYAN)
    h.q(5, -11, 9, -8, BLACK)
    h.q(-8, -6, 4, -4.4, Mat("#c8a040", spread=0.6))
    h.q(9, 2.6, 12, 8, BLACK)
    h.q(17, 2.6, 19.4, 7.4, BLACK)
    for v, tip in ((-4.8, RED), (0.6, CYAN)):
        if loaded:
            h.bar(30, v, 33, v, 1.7, LIGHT_STEEL)
            h.bar(34, v, 35.5, v, 1.1, tip)
        else:
            h.c.dot(*h.at(29, v), "#0c0c12", 2, 2)


def g_bow2(h, loaded=True):
    pts = [h.at(19 - 11 * (k / 10) ** 2 + (2.5 if abs(k) > 8 else 0), k * 2.4) for k in range(-10, 11)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        h.c.limb(a, b, 1.6, 1.6, RED if 5 < k < 14 else NIGHT, False)
    for p in (pts[0], pts[-1]):
        h.c.dot(*p, "#ffb040", 2, 2)
    pull = 5 if loaded else 8.5
    h.c.line(pts[0], h.at(pull, 0), "#ffd890")
    h.c.line(pts[-1], h.at(pull, 0), "#ffd890")
    if loaded:
        h.c.line(h.at(pull, 0), h.at(25, 0), "#8a4a2a")
        h.bar(25, 0, 27, 0, 2.6, EMBER)
        h.c.dot(*h.at(28, -2), "#ffe090", 3, 3)
        h.c.dot(*h.at(24, -3), "#ff7a28", 2, 2)


def g_lmg2(h):
    h.q(-2, -3, 8, 4, GUN)
    h.q(7, -5, 23, 4, GUN)
    h.q(9, -8, 19, -6.4, STEEL)
    for v in (-3.4, -1.0, 1.4, 3.6):  # 도는 총열 묶음
        h.q(22, v - 0.9, 46, v + 0.9, LIGHT_STEEL if v < 0 else STEEL)
    for u in (24, 34, 43):
        h.q(u, -5, u + 2.4, 5, BLACK)
    h.q(9, 4, 20, 12, OLIVE)
    h.q(9, 4, 20, 5.6, BRASS)


def g_laser2(h):
    h.q(-1, -3.2, 9, 3.6, GUN)
    h.q(8, -5.4, 24, 4, WHITE)
    h.bar(12, -1, 21, -1, 2.4, VIOLET)
    h.q(23, -6, 41, -3, GUN)
    h.q(23, 1.6, 41, 4.4, GUN)
    h.bar(25, -0.8, 38, -0.8, 1.7, VIOLET)
    h.q(40, -6.6, 43, -2, WHITE)
    h.q(40, 0.8, 43, 5.2, WHITE)
    h.c.dot(*h.at(41, -0.8), "#f4e8ff", 2, 2)
    h.q(12, 4, 15, 8.4, BLACK)


def g_tesla2(h):
    h.q(-1, -2.8, 9, 3.6, GUN)
    h.q(8, -5, 21, 3.8, GUN)
    h.q(10, -3.4, 19, 0.4, CYAN)
    h.q(10, 3.4, 13.6, 8.6, BLACK)
    h.q(20, -1.4, 40, 1.4, CHROME)
    for u, s in ((21, 6.4), (25.5, 5.8), (30, 5.2), (34.5, 4.6)):
        h.q(u, -s, u + 2.4, s, BRASS)
    for v in (-5, 5):
        h.bar(38, v * 0.5, 44, v, 1.2, STEEL)
        h.c.dot(*h.at(45, v), "#e8fbff", 2, 2)
    h.bar(42, 0, 42.4, 0, 3.0, CYAN)


def g_breaker2(h):
    h.q(3, -2.4, 13, 4, GUN)
    h.q(11, -6.6, 24, 5, GUN)
    h.q(22, -7.4, 43, 3.4, STEEL)
    h.q(24, -5, 41, -3.4, EMBER)
    h.q(41, -8.6, 47, 4.6, BLACK)
    h.q(44, -9.4, 46, 5.4, RED)
    h.q(24, 3.4, 35, 6.4, RED)
    h.q(12, 4.4, 15.6, 9.4, BLACK)
    h.bar(16, -1, 17.5, -1, 3, BRASS)


def g_spear2(h, butt=-8, tip=51):
    h.bar(butt, 0, tip - 9, 0, 1.3, BLACK)
    h.c.poly([h.at(tip - 9, -2.4), h.at(tip + 2, 0), h.at(tip - 9, 2.4)], CHROME, 0.7)
    h.c.poly([h.at(tip - 19, 1), h.at(tip - 9, 1), h.at(tip - 6, 12), h.at(tip - 14, 14), h.at(tip - 22, 11)], LIGHT_STEEL, 0.6)
    h.c.poly([h.at(tip - 18, -1), h.at(tip - 11, -1), h.at(tip - 17, -9)], LIGHT_STEEL, 0.5)
    h.q(tip - 20, -2.2, tip - 8, 2.2, RED)


def g_hammer2(h):
    h.bar(8, 0, 38, 0, 1.6, BLACK)
    h.q(31, -13, 47, 13, STEEL)
    h.q(30, -15, 48, -9, GUN)
    h.q(30, 9, 48, 15, GUN)
    for v in (-6, -1, 4):  # 갈라진 틈에서 새는 빛
        h.q(33 + (v + 6) * 0.5, v, 43 + (v + 6) * 0.2, v + 1.6, EMBER)


def g_knife2(h):
    """카람빗: 손가락 고리와 낫처럼 굽은 날"""
    ring = [h.at(12 + 2.6 * math.cos(a), 0.6 + 2.6 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
    h.bar(14, 0, 19.5, -0.6, 1.8, RED)
    for a, b in zip(ring, ring[1:]):
        h.c.limb(a, b, 0.9, 0.9, STEEL, False)
    out = [(19, -3.2), (24, -4.6), (29, -3.6), (33, -0.4), (35, 5.2)]
    back = [(30.5, 1.6), (26.5, -0.4), (22.5, -0.6), (19, 0.8)]
    h.c.poly([h.at(*p) for p in out + back], CHROME, 0.75)
    h.c.line(h.at(20, -0.4), h.at(26, -1.0), "#5a5e6c")


def g_bat2(h):
    h.bar(10, 0, 19, 0, 1.3, RED)
    h.bar(19, 0, 28, 0, 1.9, WOOD)
    h.bar(27, 0, 40, 0, 3.0, WOOD)
    for u in range(25, 40, 4):  # 감은 철조망
        h.c.line(h.at(u, -3.4), h.at(u + 2.4, 3.4), "#c0c6d4")
        h.c.dot(*h.at(u, -4.4), "#e4e8f0")
        h.c.dot(*h.at(u + 2.4, 4.4), "#e4e8f0")
    h.c.dot(*h.at(38, 1), "#8a1a20", 3, 2)


def g_katana2(h):
    h.bar(8, 0, 19, 0, 1.3, Mat("#5a1a24", folds(2, -1), spread=0.8))
    h.q(19, -3.2, 20.8, 3.2, BRASS)
    pts = [h.at(20 + k * 3.1, -(k / 10) ** 2 * 5.5) for k in range(11)]
    for a, b in zip(pts, pts[1:]):
        h.c.limb(a, b, 1.7, 1.7, NIGHT, False)
    for a, b in zip(pts, pts[1:]):
        h.c.line((a[0] - 0.9 * h.sin, a[1] + 0.9 * h.cos), (b[0] - 0.9 * h.sin, b[1] + 0.9 * h.cos), "#e8e6f0")


def g_saw2(h):
    h.q(22, -4, 49, 4, BLACK)
    h.q(22, -2.4, 47, 2.4, CHROME)
    for u in range(23, 50, 3):
        h.c.dot(*h.at(u, -5), "#f0f2f8", 2, 1)
        h.c.dot(*h.at(u + 1, 4), "#f0f2f8", 2, 1)
    h.q(7, -6, 24, 6, GUN)
    h.q(9, -4, 21, -1, EMBER)
    h.q(10, -10, 21, -8, BLACK)
    h.q(19, -9, 21, -5, BLACK)
    h.bar(8, -7.5, 9, -11, 1.2, STEEL)


def g_shield2(h):
    """플라즈마 방패의 틀. 푸른 막은 게임에서 빛으로 그린다"""
    h.q(19, -7, 23, 9, GUN)
    h.q(18, -3, 21, 5, BLACK)
    for s in (-1, 1):
        h.c.poly([h.at(20, s * 6), h.at(23.5, s * 6), h.at(24.5, s * 25), h.at(21, s * 27)], STEEL, 0.6)
        h.q(20.5, min(s * 22, s * 28), 26, max(s * 22, s * 28), GUN)
        h.c.dot(*h.at(25, s * 25), "#9cf0ff", 2, 2)
    h.c.dot(*h.at(23, 1), "#9cf0ff", 2, 2)


def g_axe2(h):
    h.bar(8, 0, 44, 0, 1.6, BLACK)
    h.c.poly([h.at(33, 1), h.at(45, 1), h.at(49, 13), h.at(40, 15), h.at(29, 12)], CHROME, 0.6)
    h.c.poly([h.at(34, -1), h.at(44, -1), h.at(47, -10), h.at(39, -12), h.at(31, -9)], LIGHT_STEEL, 0.5)
    h.q(32, -2.6, 46, 2.6, RED)


# 이름: (그리는 함수, 뒷손 자리, 앞손 자리)
GUNS = {
    "pistol": (g_pistol, (16, 3), (16, 3)), "smg": (g_smg, (18, 3), (11, 3)), "bow": (g_bow, (17, 0), (6, 0)),
    "shotgun": (g_shotgun, (18.5, 2), (9, 2)), "rifle": (g_rifle, (18.5, 2), (10.5, 3)), "flame": (g_flame, (18, 1), (6, 3)),
    "sniper": (g_sniper, (18, 2), (11, 3)), "rpg": (g_rpg, (18, 3), (11, 3)), "lmg": (g_lmg, (18.5, 1), (9, 3)), "laser": (g_laser, (18, 2), (13, 4)),
    "tesla": (g_tesla, (18, 2), (11.5, 4)), "breaker": (g_breaker, (18.5, 3), (13.5, 4)),
    "spear": (g_spear, (9, 0), (-9, 0)), "hammer": (g_hammer, (23, 0), (11, 0)),
    "knife": (g_knife, (9, 5), (15, 0)), "bat": (g_bat, (16, 0), (12, 0)), "axe": (g_axe, (25, 0), (13, 0)),
    "katana": (g_katana, (17, 0), (12, 0)), "saw": (g_saw, (18, -6), (11, 3)), "shield": (g_shield, (18, 6), (18, -2)),
    "rpg_empty": (lambda h: g_rpg(h, False), (18, 3), (11, 3)), "bow_empty": (lambda h: g_bow(h, False), (17, 0), (12, 4)),
}
EVOLVED = {
    "pistol2": (g_pistol2, (20, -2), (14, 5)), "smg2": (g_smg2, (22, 3), (11, 3)), "bow2": (g_bow2, (18.5, 0), (6, 0)),
    "shotgun2": (g_shotgun2, (18.5, 3), (9, 3)), "rifle2": (g_rifle2, (18.7, 3.4), (10, 3)), "flame2": (g_flame2, (18, 1), (6, 3)),
    "sniper2": (g_sniper2, (18.5, 3), (15, 5)), "rpg2": (g_rpg2, (18, 5), (10.5, 5)), "lmg2": (g_lmg2, (18, -6.6), (6, 4)),
    "laser2": (g_laser2, (18.5, 3.4), (13, 5.4)), "tesla2": (g_tesla2, (18.5, 2), (11.5, 5)), "breaker2": (g_breaker2, (18.5, 4), (13.5, 5.4)),
    "spear2": (g_spear2, (9, 0), (-9, 0)), "hammer2": (g_hammer2, (23, 0), (11, 0)), "knife2": (g_knife2, (17.5, -6), (15, 0)),
    "bat2": (g_bat2, (16, 0), (12, 0)), "axe2": (g_axe2, (25, 0), (13, 0)), "katana2": (g_katana2, (17, 0), (12, 0)),
    "saw2": (g_saw2, (18, -8), (10, 3)), "shield2": (g_shield2, (18, 6), (18, -2)),
    "rpg2_empty": (lambda h: g_rpg2(h, False), (18, 5), (10.5, 5)), "bow2_empty": (lambda h: g_bow2(h, False), (18.5, 0), (12, 4)),
}
GUNS.update(EVOLVED)


ITEM_MID = 27.0  # 무기 그림의 가운데가 놓이는 u


def items():
    """팔 없는 무기. 줄은 무기, 칸은 5도씩 도는 각도"""
    rows = []
    for name, (draw, _, _) in GUNS.items():
        mid = 20.5 if name.startswith("spear") else ITEM_MID
        row = []
        for i in range(STEPS):
            a = math.radians(i * 5)
            c = Canvas(80, 80, 40, 40)
            h = Hold(c, a, (-mid * math.cos(a), -mid * math.sin(a)))
            if name.startswith("spear"):
                draw(h, -16, 57)
            else:
                draw(h)
            row.append(c.image())
        rows.append(row)
    sheet(rows, "items.png")


def limbs():
    """위팔, 아래팔+손. 소매마다 네 줄: 위팔 테두리, 아래팔 테두리, 위팔, 아래팔"""
    rows = []
    for sleeve in (HERO_ARM, COP_ARM, SUIT):
        upper, fore = sleeve if isinstance(sleeve, tuple) else (sleeve, sleeve)
        full, bare = [[], []], [[], []]
        for i in range(STEPS):
            a = math.radians(i * 5)
            e = (math.cos(a) * 9.5, math.sin(a) * 9.5)
            for k in range(2):
                c = Canvas(32, 32, 16, 16)
                if k == 0:
                    c.limb((0, 0), e, 2.6, 2.1, upper)
                else:
                    c.limb((0, 0), e, 2.1, 1.7, fore)
                    c.limb(e, e, 1.9, 1.9, GLOVE)
                full[k].append(c.image())
                bare[k].append(c.image(False))
        rows += full + bare
    sheet(rows, "limbs.png")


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


def i_shield(c, plasma=False):
    if plasma:  # 틀 사이에 켜진 푸른 육각 막
        glow = Mat("#3aa0d8", spread=0.9)
        c.poly([(-12, -21), (12, -21), (17, 0), (12, 21), (-12, 21), (-17, 0)], glow, 0.6)
        for y in range(-14, 18, 7):
            for x in range(-12, 13, 8):
                o = 4 if y // 7 % 2 else 0
                if abs(x + o) < 13:
                    c.dot(x + o, y, "#c8f6ff", 2, 1)
                    c.dot(x + o - 2, y + 2, "#7cd4f4", 1, 2)
        for s in (-1, 1):
            c.poly([(-14, s * 20), (14, s * 20), (12, s * 26), (-12, s * 26)], GUN, 0.5)
            c.dot(s * 9, 23 * s, "#9cf0ff", 2, 1)
        return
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


def held():
    """좀비가 들고 나오는 무기. 손잡이가 칸의 가운데고, 15도마다 한 칸씩 그려 둔다. 줄 차례는 data.gd 의 FOE_ARMS 와 같다"""
    def pan(h):
        h.bar(-3, 0, 9, 0, 1.1, BLACK)
        h.c.limb(h.at(15, 0), h.at(15.4, 0), 6.0, 6.0, Mat("#4a4c56", spread=0.9))
        h.c.limb(h.at(15, 0), h.at(15.4, 0), 4.2, 4.2, Mat("#30323a", spread=0.7), False)

    def crowbar(h):
        red = Mat("#b03a2c", spread=0.8)
        h.bar(-5, 0, 18, 0, 1.2, red)
        h.bar(18, 0, 21, 3, 1.2, red)
        h.bar(21, 3, 20, 5.5, 1.0, LIGHT_STEEL)

    def club(h):
        h.bar(-4, 0, 6, 0, 1.2, BLACK)
        h.bar(6, 0, 14, 0, 1.7, WOOD)
        h.bar(14, 0, 24, 0, 2.6, WOOD)
        for u in (15, 19, 23):
            h.c.line(h.at(u, -4), h.at(u, 4), "#c8ccd8")  # 박힌 못

    def baton(h):
        h.bar(-4, 0, 5, 0, 1.3, BLACK)
        h.bar(5, 0, 21, 0, 1.4, Mat("#3a3e4a", spread=1.0))
        h.bar(3, 0, 3, 4, 1.1, BLACK)

    def fireaxe(h):
        h.bar(-8, 0, 21, 0, 1.2, Mat("#b8944a"))
        h.c.poly([h.at(15, -2), h.at(21, -2), h.at(23, 8), h.at(13, 8)], RED, 0.6)
        h.c.poly([h.at(13, 7), h.at(23, 7), h.at(23.5, 9.5), h.at(12.5, 9.5)], LIGHT_STEEL, 0.7)
        h.c.poly([h.at(16, -2), h.at(20, -2), h.at(18, -7)], LIGHT_STEEL, 0.6)

    def dagger(h):
        h.bar(-3, 0, 3, 0, 1.3, OLIVE)
        h.q(3, -2.6, 4.4, 2.6, BLACK)
        h.c.poly([h.at(4, -1.6), h.at(12, -1.6), h.at(16, 0.8), h.at(4, 1.5)], LIGHT_STEEL, 0.7)
    rows = []
    for f in (pan, crowbar, club, baton, fireaxe, dagger):
        row = []
        for i in range(24):
            c = Canvas(60, 60, 30, 30)
            f(Hold(c, math.radians(-180 + i * 15)))
            row.append(c.image())
        rows.append(row)
    sheet(rows, "held.png")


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
        long = n.rstrip("2") in ("bat", "axe", "katana", "spear", "hammer")
        c = Canvas(64, 56, 12 if long else 26 if n.startswith("rpg") else 9, 42 if long else 28)
        if n.startswith("shield"):
            c = Canvas(64, 56, 32, 28)
            i_shield(c, n == "shield2")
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
           "## 그림의 줄(옷차림)마다, 칸마다 [머리, 몸통, 다리]. 발끝이 (0, 0)이고 오른쪽을 본다. 몸집이 같은 줄은 함께 쓴다.", ""]
    seen, parts = {}, []
    for name, rows in HIT.items():
        used = []
        for frames in rows:
            text = "\n".join("\t[%s]," % ", ".join("Rect2(%s, %s, %s, %s)" % b for b in f) for f in frames)
            if text not in seen:
                seen[text] = "_P%d" % len(seen)
                out.append("const %s := [\n%s\n]" % (seen[text], text))
            used.append(seen[text])
        parts.append('\t"%s": [%s],' % (name, ", ".join(used)))
    out += ["const PARTS := {", *parts, "}",
            "## 동작마다 몇 번째 칸부터인지. cycles: 걸음새 한 바퀴에 나아가는 거리(px)", "const SETS := {"]
    out += ['\t"%s": {%s},' % (name, ", ".join('"%s": %s' % (k, v) for k, v in s.items())) for name, s in SETS.items()]
    out += ["}", "## 좀비가 무기를 쥔 손: 줄마다, 칸마다 (x, y, 각도)", "const HANDS := {"]
    for name, rows in HANDS.items():
        out.append('\t"%s": [' % name)
        for frames in rows:
            out.append("\t\t[%s]," % ", ".join("Vector3(%s, %s, %s)" % f for f in frames))
        out.append("\t],")
    out += ["}", "const ITEMS := [%s]" % ", ".join('"%s"' % n for n in GUNS),
            "## 무기마다 두 손이 잡는 자리 [뒤쪽 팔, 앞쪽 팔]. x는 총구 쪽, y는 아래쪽", "const GRIPS := {%s}" % ", ".join('"%s": [Vector2(%s, %s), Vector2(%s, %s)]' % (n, *b, *f) for n, (_, b, f) in GUNS.items()),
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
    items()
    limbs()
    held()
    props()
    write_hits()
