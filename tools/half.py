"""30일 보스의 두 번째 모습, 반반 좀비. gen_sprites.py 가 부른다.

앞쪽 반은 아직 의사다: 안경 낀 얼굴, 방탄조끼, 가운, 톱을 쥔 팔, 바지와 군화.
뒤쪽 반은 이미 괴물이다: 머리보다 높이 솟은 어깨, 땅에 끌리는 팔, 등을 뚫은 뼈, 무릎이 꺾인 맨다리.
두 반은 깨끗이 나뉘지 않는다. 가슴이 세로로 벌어져 갈비뼈가 맞물리고, 살 가닥이 가운을 물고 늘어난다.
살과 뼈와 가운의 색은 마지막 모습(monster.py)의 것을 그대로 쓴다."""
import math

import numpy as np

from apes import joint, lerp
from flat import Ink, curve, ring, tube
from giants import HOLE, STEEL, Plate, dye, polar
from hands import profile
from monster import COAT, COAT2, GUT, HAIR, OSSA, OSSA2, PALE, PALE2, RAW, RAW2, SLACK, spike
from sculpt import Skin

SIZE, FOOT = (360, 206), (172, 200)
SKIN = Ink("#4a2c2a", "#936655", "#c79b82", "#e2bfa4")
SKIN_ = Ink("#3a2322", "#6f4a40", "#936655", "#b08a74")
VEST = dye("#363b32", False, "wear", 15)
SCRUB = dye("#4f7b77", False, "wear", 16)
GLOVE = Ink("#26403f", "#5d8583", "#92b8b2", "#bcd8d0")
BOOT = Ink("#120f10", "#251f1e", "#3d3431", "#5c4f48")
MASK = dye("#8fbab4", False, "wear", 4)

REST = dict(
    hip=(-2.0, -53.0), lean=0.42, nod=0.0, jaw=0.2,
    feet=[(-17.0, 0.0), (25.0, 0.0)],  # 괴물 발, 사람 발
    arm=(-0.98, -0.12, 0.6),            # 괴물 팔: 위팔, 아래팔, 손가락 굽힘
    hand=(0.42, 1.12),                 # 사람 팔: 위팔, 아래팔
    hold="saw", left=1.0, path=None,
    rift=0.0,                          # 가슴이 벌어진 정도
    jut=0.0,                           # 등뼈가 더 솟은 정도
    beat=0.0)


def P(base=None, **k):
    return {**(base or REST), **k}


def spine_(q):
    """등뼈. on(k, f): 허리 0에서 목 1까지, 앞으로 f"""
    hip, lean = q["hip"], q["lean"]
    neck = polar(hip, math.pi - lean, 52.0)
    bow = polar(lerp(hip, neck, 0.6), math.pi - lean + math.pi / 2, -4.0)
    pts = curve([hip, bow, neck], 8)

    def on(k, f):
        t = max(0.0, min(1.0, k)) * (len(pts) - 1)
        i = min(int(t), len(pts) - 2)
        a, b = pts[i], pts[i + 1]
        d = max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1]))
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        x, y = lerp(a, b, t - i)
        o = (k - max(0.0, min(1.0, k))) * 50.0
        return (x + ux * o - uy * f, y + uy * o + ux * f)
    return on


# --- 사람 쪽 ---------------------------------------------------------------

def man_leg(c, hip, foot):
    ankle = (foot[0] - 2.0, foot[1] - 6.5)
    knee, ankle = joint(hip, ankle, 25, 25, -1)
    x, y = ankle
    t = min(0.6, -foot[1] * 0.05)

    def f(u, v):
        return (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t))
    m = c.part(ring([f(-3.6, -7), f(3.2, -7), f(3.6, -1.4), f(8.4, 0.8), f(10.6, 3.4), f(10.4, 6.3), f(-4.4, 6.3), f(-4.6, 1)], 3), BOOT)
    c.fill([f(-4.8, 5), f(10.8, 5), f(10.8, 6.6), f(-4.8, 6.6)], "#0d0b0c", m)
    for k in range(3):  # 끈
        c.dots([f(2.6 + k * 1.4, -4 + k * 2.0), f(3.6 + k * 1.4, -4 + k * 2.0)], "#8a8076", 1, m)
    t = c.part(tube([hip, lerp(hip, knee, 0.5), knee, lerp(knee, ankle, 0.45), (ankle[0], ankle[1] - 2)], [7.0, 6.2, 5.2, 4.8, 4.4], 7, True), SLACK, forms=[(knee[0] + 1.5, knee[1], 4, 1.6)])
    c.crease([(knee[0] - 4, knee[1] + 1.4), (knee[0], knee[1] + 2.6), (knee[0] + 4, knee[1] + 0.6)], t, 1.5)
    c.crease([(ankle[0] - 4, ankle[1] - 5), (ankle[0] + 1, ankle[1] - 3.4), (ankle[0] + 4, ankle[1] - 5)], t, 1.4)
    c.bits(None, t, [(*lerp(hip, knee, 0.66), 3)])


def saw(c, p, d):
    """절단용 톱: 두꺼운 등, 이가 촘촘한 날, 고리 손잡이"""
    n = d + math.pi / 2

    def at(f, s):
        return polar(polar(p, d, f), n, s)
    c.part(ring([at(-5, 3), at(1, 4.6), at(4, 2), at(4, -4), at(-1, -5.6), at(-6, -2)], 3), Ink("#1c1210", "#3e281e", "#6a4730", "#946a48"))
    c.fill(ring([at(-2.6, 1), at(0.6, 1.6), at(1.4, -2), at(-2, -2.6)], 3), "#120c0c")
    blade = Ink("#23262e", "#7c838f", "#b4bcc6", "#eef3f6")
    m = c.part([at(3, 3.6), at(33, 4.2), at(36, 1.6), at(35, -3.2)] + [at(33 - i * 1.5, -5.4 if i % 2 else -2.6) for i in range(20)] + [at(3, -2.8)], blade, round_=4.0)
    c.part([at(2, 2.6), at(33, 3.2), at(33, 5.4), at(2, 5.0)], Ink("#15161c", "#2c2f38", "#4a4e59", "#7a808c"))
    c.wound(*at(23, -1), 3.2, m, 1.2, 3, 3, True)
    c.wound(*at(13, -2), 2.0, m, 1.2, 5, 3, True)


def scalpel(c, p, d):
    e, t = polar(p, d, 9), polar(p, d, 17)
    c.part(tube([p, e], [1.1, 1.0], 3), Ink("#23262e", "#6a717d", "#a3abb6", "#dfe5ea"))
    n = polar((0, 0), d + math.pi / 2, 1.9)
    c.part([(e[0] - n[0] * 0.6, e[1] - n[1] * 0.6), polar(polar(e, d, 4), d - math.pi / 2, 1.6), t, (e[0] + n[0], e[1] + n[1])], STEEL)
    c.line([polar(e, d, 1.5), polar(t, d, -1.5)], "#eef4f6", 1)


def vial(c, p, d):
    """둥근 약병. 탁한 녹슨 빛 약이 찰랑인다"""
    e = polar(p, d, 7.5)
    m = c.part(ring([polar(e, a / 9 * math.tau, 5.4) for a in range(9)], 3), Ink("#2a1a14", "#7a4a26", "#b87838", "#e8b878"))
    c.fill(ring([polar((e[0], e[1] - 1.4), a / 7 * math.tau, 3.0) for a in range(7)], 3), "#4c2c1c", m)
    c.part(tube([polar(p, d, -1), polar(p, d, 3)], [2.0, 2.0], 2), Ink("#23262e", "#7d8894", "#b4c0c8", "#e4ecf0"))
    c.dots([(e[0] - 2.6, e[1] - 2.6), (e[0] - 1.6, e[1] - 3.4), (e[0] - 2.6, e[1] - 1.6)], "#f8ecd0", 1)


def syringe(c, p, d, left):
    a, e, t = polar(p, d, -4), polar(p, d, 9), polar(p, d, 17)
    c.part(tube([e, t], [0.8, 0.5], 2), STEEL)
    m = c.part(tube([a, e], [3.0, 3.0], 3), Skin([[52, 62, 66], [92, 108, 110], [138, 156, 154], [184, 200, 194], [226, 236, 228]], None, 3, 0.2))
    if left > 0.05:
        c.fill(tube([e, polar(e, d, -12 * left)], [1.8, 1.8], 2), "#b01c34", m)
    k = polar(a, d, -8 * left - 1)
    c.part(tube([a, k], [1.0, 1.0], 2), STEEL)
    c.part(tube([polar(k, d + 1.57, -3.4), polar(k, d + 1.57, 3.4)], [1.1, 1.1], 2), STEEL)


def man_arm(c, on, q):
    a, b = q["hand"]
    s = on(0.86, 10)
    e = polar(s, a, 18)
    w = polar(e, b, 18)
    hold = q["hold"]
    if hold == "saw":
        saw(c, polar(w, b, 4), b + 0.12)
    elif hold == "scalpel":
        for r in (0.46, 0.0, -0.46):
            scalpel(c, polar(w, b, 4), b + r)
    elif hold == "vial":
        vial(c, polar(w, b, 4), b)
    elif hold == "syringe":
        syringe(c, polar(w, b, 3), b + 1.35, q["left"])
    for kind, poly in profile(w, b, 5.4, 1.2 if hold else 0.5, 0.0, 3, 0.0):  # 수술 장갑
        c.part(poly, GLOVE)
    t = c.part(tube([s, lerp(s, e, 0.5), e, lerp(e, w, 0.5), w], [6.2, 5.6, 5.0, 4.6, 4.3], 7, True), COAT)
    c.crease([polar(e, a + 1.57, 4.6), polar(e, b, 1.5), polar(e, a - 1.57, 3.4)], t, 1.5)
    c.crease([polar(lerp(s, e, 0.6), a + 1.57, 3), polar(lerp(s, e, 0.75), a, 0)], t, 1.2)
    c.bits(None, t, [(*lerp(e, w, 0.62), 4), (*lerp(e, w, 0.2), 2)])


# --- 괴물 쪽 ---------------------------------------------------------------

def beast_leg(c, hip, foot):
    """뒤꿈치를 든 맨다리. 넓적다리는 부풀고 정강이는 벗겨졌다"""
    x, y = foot[0], foot[1]
    lift = min(0.8, -y * 0.05)
    ankle = (x - 5.0, y - 13.0)
    knee, ankle = joint(hip, ankle, 27, 25, -1)
    ball = (x + 5, y - 3.4)
    for k in (2, 1, 0):  # 갈라진 발가락과 발톱
        a = (x + 5 - k * 3.6, y - 4.6 + k * 0.5)
        b = (x + 14 - k * 4.2, y - 3.4 + lift * 5)
        c.part([(b[0] - 2, b[1] - 2.2), (b[0] + 6.0, y - 0.4 + lift * 7), (b[0] - 2, b[1] + 3.0)], OSSA)
        c.part(tube([a, lerp(a, b, 0.6), b], [3.6, 3.2, 2.5], 5, True), PALE)
    c.part(tube([ankle, lerp(ankle, ball, 0.5), ball], [4.4, 4.8, 4.4], 5, True), PALE)
    spike(c, (ankle[0] - 1, ankle[1]), (ankle[0] - 9, ankle[1] - 4), 2.2)
    t = c.part(tube([hip, lerp(hip, knee, 0.45), knee, lerp(knee, ankle, 0.3), lerp(knee, ankle, 0.75), ankle], [13.0, 12.0, 8.0, 7.6, 4.8, 4.2], 8, True), PALE,
               forms=[(*lerp(hip, knee, 0.4), 10, 4), (knee[0] + 2, knee[1], 5, 2.6)], lump=1.6)
    c.part(tube([lerp(knee, ankle, 0.02), lerp(knee, ankle, 0.36), lerp(knee, ankle, 0.86)], [3.4, 5.0, 1.8], 6, True), RAW)
    c.part(tube([lerp(knee, ankle, 0.16), lerp(knee, ankle, 0.72)], [1.5, 1.2], 3), OSSA)
    c.bits(None, t, [(*lerp(hip, knee, 0.55), 5)])


def beast_arm(c, on, q):
    """땅에 끌리는 팔. path 가 있으면 그 자리를 지나도록 늘어난다"""
    a, b, curl = q["arm"]
    s = on(0.98, -17)
    if q["path"]:
        pts = [s] + [tuple(p) for p in q["path"]]
        line = curve(pts, 8)
        n = len(line)
        d = math.atan2(line[-1][0] - line[-4][0], line[-1][1] - line[-4][1])
        claws(c, line[-1], d, 11.0, curl)
        c.part(tube(line, [11.0 - 5.6 * (i / n) ** 0.6 + 1.2 * math.sin(i * 0.9) for i in range(n)], 1, True), RAW, lump=1.0)
        for i in range(3, n - 3, 4):  # 늘어난 살 사이로 마디마다 뼈가 비친다
            k = 1 - i / n * 0.5
            u = math.atan2(line[i + 1][0] - line[i - 1][0], line[i + 1][1] - line[i - 1][1])
            c.part(tube([polar(line[i], u + 1.57, 5.0 * k), polar(line[i], u, 1.2), polar(line[i], u - 1.57, 5.0 * k)], [1.1, 1.9 * k, 1.1], 4), OSSA)
            if i % 8 == 3:
                spike(c, polar(line[i], u + 1.57, 4 * k), polar(polar(line[i], u, -4), u + 1.57, 13 * k), 2.0)
        e, w = line[n // 2], line[-1]
    else:
        e = polar(s, a, 42)
        w = polar(e, b, 44)
        if w[1] > -10:  # 바닥을 짚는다
            w = (w[0] + (w[1] + 10) * 0.4, -10.0)
            b = math.atan2(w[0] - e[0], w[1] - e[1])
        claws(c, w, b, 11.0, curl)
        spike(c, polar(e, a, -3), polar(polar(e, a - 0.6, 6), a - 1.1, 15), 3.6)
        t = c.part(tube([s, lerp(s, e, 0.5), e, lerp(e, w, 0.28), lerp(e, w, 0.7), w], [12.5, 11.0, 8.4, 11.2, 8.0, 6.2], 8, True), RAW,
                   forms=[(*lerp(s, e, 0.42), 9, 4), (*polar(lerp(e, w, 0.3), b + 1.57, 2), 9, 4), (*e, 6, 2)], lump=1.4)
        # 아래팔뼈가 살을 가르고 드러났다
        c.part(tube([lerp(e, w, 0.12), lerp(e, w, 0.45), lerp(e, w, 0.84)], [1.8, 2.6, 1.6], 5, True), HOLE)
        c.part(tube([lerp(e, w, 0.14), lerp(e, w, 0.8)], [1.6, 1.3], 4), OSSA)
        for k in (0.34, 0.56):  # 뼈를 묶고 남은 살 가닥
            p = lerp(e, w, k)
            c.part(tube([polar(p, b + 1.57, 6.5), polar(p, b, 1.0), polar(p, b - 1.57, 6)], [1.2, 1.7, 1.2], 4), RAW)
        # 팔꿈치와 손목에 남은 가죽
        c.part(ring([polar(polar(e, a, -7), a + 1.57, 8), polar(e, a + 1.57, 9), polar(polar(e, b, 6), b + 1.57, 9), polar(polar(e, b, 3), b, 2), polar(polar(e, b, 6), b - 1.57, 6), polar(e, a - 1.57, 7), polar(polar(e, a, -6), a - 1.57, 7), polar(polar(e, a, -10), a, 0)], 4), PALE, forms=[(*e, 7, 3)])
        c.part(tube([polar(w, b, -7), polar(w, b, -1)], [6.8, 6.6], 3, True), PALE)
    return s


def claws(c, w, b, h, curl):
    """칼 같은 뼈 손가락 넷"""
    n = b + math.pi / 2

    def at(f, s):
        return polar(polar(w, b, h * f), n, h * s)
    for k in (3, 2, 1, 0):
        t = b + 0.42 - k * 0.26
        long = h * (1.5, 1.7, 1.5, 1.1)[k]
        p0 = at(0.9, 0.5 - k * 0.3)
        p1 = polar(p0, t - curl * 0.2, long * 0.5)
        p2 = polar(p1, t - curl * 0.9, long * 0.42)
        p3 = polar(p2, t - curl * 1.5, long * 0.95)
        p1, p2, p3 = [(x, min(y, -1.5)) for x, y in (p1, p2, p3)]
        c.part(tube([lerp(p1, p2, 0.7), p2, lerp(p2, p3, 0.5), p3], [2.0, 3.1, 2.2, 0.4], 5), OSSA)
        c.part(tube([p0, p1, p2], [3.8, 3.4, 2.7], 5, True), PALE if k < 2 else PALE2, forms=[(*p1, 3.5, 1.8)])
    # 엄지
    p0 = at(0.35, -0.5)
    p1 = polar(p0, b - 0.9, h * 0.7)
    p2 = polar(p1, b - 0.3, h * 0.9)
    p1, p2 = [(x, min(y, -1.5)) for x, y in (p1, p2)]
    c.part(tube([lerp(p0, p1, 0.8), p1, p2], [2.0, 2.6, 0.4], 5), OSSA)
    c.part(tube([p0, p1], [3.6, 2.8], 4, True), PALE)
    m = c.part(ring([at(-0.3, 0.56), at(0.4, 0.72), at(1.06, 0.72), at(1.16, 0.0), at(1.0, -0.62), at(0.3, -0.62), at(-0.3, -0.5)], 4), PALE, forms=[(*at(0.6, 0.1), 7, 3)])
    for k in range(3):
        c.crease([at(0.2, 0.3 - k * 0.3), at(0.9, 0.5 - k * 0.34)], m, 1.2, 0.8)


# --- 몸통과 머리 -------------------------------------------------------------

def draw(q):
    c = Plate(*SIZE, *FOOT)
    q = P(q)
    hip, beat, rift, jut = q["hip"], q["beat"], q["rift"], q["jut"]
    on = spine_(q)
    x, y = hip
    wave = math.sin(beat)
    rag = 2.2 * math.sin(beat - 0.7)
    # 먼 쪽 가운 자락과 사람 다리
    c.part([on(0.2, 2), (x + 10, y - 4), (x + 15, y + 8), (x + 17 + rag * 0.6, y + 24), (x + 9 + rag, y + 21), (x + 4 + rag, y + 27), (x - 2, y + 14)], COAT2)
    man_leg(c, (x + 9, y + 2), q["feet"][1])
    # 사람 쪽 몸통: 수술복, 조끼, 벌어진 가운
    c.part(ring([on(1.0, -2), on(1.02, 9), on(0.84, 17), on(0.5, 19), on(0.14, 16), on(-0.1, 15), on(-0.14, 0), on(0.4, -4)], 4), SCRUB)
    v = c.part(ring([on(0.9, 2), on(0.9, 15), on(0.72, 19.5), on(0.4, 20), on(0.16, 17.5), on(0.14, 0), on(0.5, -2)], 3), VEST, forms=[(*on(0.62, 9), 7, 2)])
    for k in range(3):  # 탄창 주머니
        a, b = 0.2 + 0.01 * k, 0.42
        u = 7.4 + k * 4.2
        o = c.part([on(b, u), on(b, u + 3.6), on(a, u + 3.4), on(a, u - 0.2)], Ink("#14160f", "#2c3026", "#4a5044", "#666d5c"))
        c.crease([on(b - 0.06, u), on(b - 0.06, u + 3.4)], o, 1.6)
    c.crease([on(0.56, 8), on(0.56, 19)], v, 1.6)
    c.wound(*on(0.66, 15), 3.0, v, 1.2, 4, 4, True)
    # 뒤로 찢겨 늘어진 자락
    c.part([on(0.5, -14), on(0.2, -14), (x - 15, y + 2), (x - 24 + rag, y + 12), (x - 20 + rag, y + 14), (x - 25 + rag * 1.3, y + 26), (x - 17 + rag, y + 20), (x - 14 + rag, y + 31), (x - 9 + rag * 0.8, y + 18), (x - 5, y + 22), (x - 3, y + 4)], COAT2)
    beast_leg(c, (x - 7, y + 4), q["feet"][0])
    # 등뼈 가시
    for i in range(6):
        t = 0.06 + i * 0.17
        r = 17 + 5 * math.sin(t * 3.0) + i * 0.8
        long = (9, 13, 17, 20, 17, 12)[i] * (1 + 0.55 * jut)
        spike(c, on(t, -r + 3), on(t - 0.12 + 0.05 * i, -r - long), 3.4 - 0.2 * abs(i - 3), OSSA, -2.0)
    # 괴물 쪽 몸통: 엉덩이에서 머리 위 어깨까지 솟은 한 덩어리
    big = 1.0 + 0.05 * wave + 0.12 * jut
    mass = c.part(ring([on(-0.16, 3), on(-0.18, -10), on(0.02, -15 * big), on(0.3, -18 * big), on(0.6, -24 * big), on(0.92, -29 * big), on(1.2, -25 * big), on(1.32, -13), on(1.2, -4), on(1.0, -2 - rift * 4), on(0.76, 0 - rift * 6), on(0.5, -1 - rift * 5), on(0.24, -1), on(0.02, 1)], 5), PALE,
                  lump=3.0, round_=16.0, forms=[(*on(1.0, -16), 14, 7), (*on(0.55, -12), 11, 4), (*on(0.1, -7), 10, 4)])
    # 벌어진 가슴: 속이 검고, 갈비뼈가 이빨처럼 맞물린다
    hole = c.part(ring([on(1.02, 0 + rift), on(0.94, 4 + rift * 5), on(0.7, 6 + rift * 8), on(0.44, 4.5 + rift * 5), on(0.3, 0), on(0.42, -7 - rift * 3), on(0.66, -11 - rift * 4), on(0.9, -7 - rift * 2)], 4), HOLE)
    c.part(ring([on(0.92, -4), on(0.7, -9 - rift * 3), on(0.46, -5), on(0.4, 0), on(0.5, 2), on(0.62, -3), on(0.8, -3)], 4), RAW)
    c.part(ring([on(0.78, 0), on(0.7, 4.5), on(0.58, 3.6), on(0.56, -0.6), on(0.68, -2)], 4), GUT)  # 뛰는 심장
    for i in range(5):
        t = 0.4 + i * 0.125
        w = (2, 5, 6.8, 6, 4)[i]
        c.part(tube([on(t + 0.05, -11 - w * 0.2), on(t + 0.05, -4 - rift * 4), on(t, 3 + w * 0.2 - rift * 3), on(t - 0.05, w + 1 - rift * 2)], [1.5, 2.3, 2.0, 0.5], 6), OSSA)  # 괴물 쪽 갈비
        c.part(tube([on(t - 0.03, 9.5 + rift * 4), on(t - 0.05, 6 + rift * 5), on(t - 0.075, 2.4 + rift * 4)], [1.0, 1.7, 0.4], 5), OSSA2)  # 사람 쪽 갈비
    # 찢긴 가죽의 말린 가장자리
    lip = [on(1.08, -2), on(0.98, -8 - rift * 2), on(0.7, -13 - rift * 4), on(0.44, -9 - rift * 3), on(0.26, 0), on(0.32, -5), on(0.48, -13 - rift * 3), on(0.72, -17 - rift * 4), on(1.0, -12)]
    c.part(curve(lip, 3), PALE, lump=0.8, forms=[(*on(0.7, -15), 5, 3)])
    # 앞자락: 어깨에서 무릎까지 한 장으로 떨어지고, 괴물 쪽 가장자리는 톱니처럼 뜯겼다
    k = c.part([on(1.06, 3), on(1.03, 10), on(0.9, 15), on(0.7, 15.5), on(0.46, 16), on(0.2, 15), on(0.0, 15), (x + 21, y + 6), (x + 25 + rag * 0.5, y + 22), (x + 20 + rag * 0.8, y + 20), (x + 18 + rag, y + 31), (x + 13 + rag, y + 25), (x + 9 + rag, y + 33), (x + 5 + rag, y + 26), (x + 1 + rag, y + 30), (x + 2, y + 14), (x - 3, y + 8), (x + 3, y + 3),
                on(0.06, 1), on(0.14, 6), on(0.24, 3.5), on(0.32, 9), on(0.42, 6.4 + rift * 3), on(0.5, 10.5 + rift * 3), on(0.6, 8 + rift * 4), on(0.7, 11.5 + rift * 3), on(0.8, 8 + rift * 3), on(0.9, 9.5), on(0.96, 5)], COAT, round_=9.0)
    c.crease(curve([on(0.4, 12), on(0.16, 10), (x + 14, y + 4), (x + 19, y + 18)], 5), k, 1.6)
    c.crease(curve([on(0.12, 6), (x + 9, y + 4), (x + 11, y + 24)], 5), k, 1.5)
    c.crease(curve([(x + 4, y + 4), (x + 5, y + 10), (x + 5, y + 24)], 5), k, 1.3)
    c.crease([(x + 10, y + 5.4), (x + 18, y + 4.4)], k, 2.2)  # 주머니
    c.crease([(x + 10, y + 5.4), (x + 11, y + 14), (x + 19, y + 13)], k, 1.2)
    c.bits(None, k, [(x + 15, y + 19, 3), (*on(0.36, 13), 3)])
    # 가운을 물고 늘어난 살 가닥
    for t, f, g, w in ((0.97, -7, 10, 1.7), (0.37, -4, 13, 1.9), (0.17, -4, 11, 2.2)):
        a, b = on(t, f), on(t - 0.03, g + rift * 4)
        m = lerp(a, b, 0.5)
        c.part(tube([a, (m[0], m[1] + 1.6), b], [w * 1.7, w * 0.8, w * 1.6], 6), RAW)
    c.bits(on, mass, [(0.12, -9, 5), (1.12, -16, 4), (0.34, -14, 3)])
    head(c, on, q)
    man_arm(c, on, q)
    s = beast_arm(c, on, q)
    # 어깨를 덮은 살과 거기 걸린 가운 어깨깃
    a = q["arm"][0] if not q["path"] else 0.4
    c.part(ring([on(1.34, -14), on(1.2, -28 * big), on(0.96, -32 * big), on(0.74, -27), on(0.72, -15), on(0.86, -7), on(1.14, -5)], 5), PALE, lump=2.2, round_=14.0, forms=[(*on(1.02, -18), 11, 6)])
    sh = on(1.02, -18)
    c.part(ring([polar(sh, 2.7, 11), polar(sh, -2.7, 13), polar(sh, -1.9, 14), polar(sh, -1.3, 13), polar(sh, -1.0, 15), polar(sh, -0.7, 9), polar(sh, -0.35, 13), polar(sh, 0.05, 8), polar(sh, 0.5, 11), polar(sh, 1.0, 6), polar(sh, 1.9, 7)], 2), COAT, round_=8.0)
    for r, l in ((-2.55, 21), (-2.95, 25), (2.95, 19)):
        spike(c, polar(sh, r, 7), polar(sh, r - 0.12, l * (1 + 0.4 * jut)), 3.2, OSSA, 1.4)
    im = c.image("#0d0a10")
    im.paste((0, 0, 0, 0), (0, FOOT[1] + 1, SIZE[0], SIZE[1]))
    k = skull(on, q)
    hits = [(k[0] - 9, k[1] - 11, k[0] + 11, k[1] + 11), (on(0.9, -26)[0], k[1] + 11, max(on(0.6, 13)[0], x + 10), y + 6), (min(q["feet"][0][0], x) - 9, y + 6, max(q["feet"][1][0], x) + 9, 0)]
    hits = [(min(a, e - 1), min(b, -1.0), e, max(min(f, 0.0), min(b, -1.0) + 1)) for a, b, e, f in hits]
    return im, hits


def skull(on, q):
    return polar(on(1.06, 7), math.pi - q["lean"] * 0.5 - q["nod"] - 0.35, 14)


def head(c, on, q):
    """앞은 의사의 얼굴, 뒤는 벗겨진 뼈와 두 번째 입. 콧날부터 뒤통수까지 비스듬히 찢겼다"""
    x, y = skull(on, q)
    t = q["lean"] * 0.35 + q["nod"] * 0.7 - 0.1
    k, j = 1.42, 6.0 * q["jaw"]
    ct, st = math.cos(t), math.sin(t)

    def hh(*pts):
        return [(x + (u * ct - v * st) * k, y + (u * st + v * ct) * k) for u, v in pts]
    n = c.part(tube([on(0.92, 3), on(1.06, 4), hh((-2, 5))[0]], [7.4, 6.0, 5.0], 6), RAW)
    for f in (0, 3):
        c.crease([on(0.96, f), on(1.08, f + 1), hh((-3 + f * 0.7, 5))[0]], n, 1.6)
    c.part([on(1.02, 1), on(1.1, 8), on(0.98, 13), on(0.86, 10), on(0.94, 5)], COAT)  # 깃
    # 뒤통수의 두 번째 입: 턱뼈가 뒤로 벌어졌다
    c.part(ring(hh((-3, -6), (-8.6, -7.4), (-11.6, -3), (-10.6, 2.6), (-12.4, 6.4 + j * 0.4), (-7.4, 8.6 + j * 0.5), (-3, 7.6), (-1, 1)), 4), RAW)
    c.fill(hh((-10.6, -1.4), (-5, -0.6), (-3.6, 3), (-5.6, 6 + j * 0.4), (-10.4, 5 + j * 0.4), (-8, 2)), "#1a050a")
    for i in range(4):
        c.part(hh((-10.8 + i * 1.9, -2.0 + i * 0.2), (-10.6 + i * 1.7, 2.0 - (i == 2) * 1.0), (-9.0 + i * 1.9, -1.6 + i * 0.2)), OSSA, rim=False)
        c.part(hh((-11.0 + i * 1.9, 6.4 + j * 0.4), (-9.6 + i * 1.7, 3.0 + j * 0.4), (-9.2 + i * 1.9, 6.8 + j * 0.4)), OSSA, rim=False)
    # 아래턱과 목에 내린 마스크
    c.fill(hh((0, 2.6), (7, 3.2), (6.6, 5 + j), (0, 6 + j)), "#26060c")
    c.part(ring(hh((-3.6, 2), (-1.6, 3.4), (0.6, 5.6 + j * 0.8), (6.6, 5.0 + j), (7.2, 7.4 + j), (5.6, 9.6 + j), (0.6, 9.4 + j), (-3.4, 6.4 + j * 0.6)), 3), SKIN_)
    for i in range(4):
        c.part(hh((2.0 + i * 1.3, 6.2 + j), (2.5 + i * 1.3, 4.6 + j), (3.1 + i * 1.3, 6.2 + j)), OSSA, rim=False)
    c.part(hh((-1, 8.4 + j), (3, 8.0 + j), (7.0, 8.0 + j), (6.6, 11.6 + j), (3, 13.4 + j), (-0.6, 11.6 + j)), MASK)
    # 사람의 얼굴
    f = c.part(ring(hh((-3, -7.4), (1.6, -8.8), (5.6, -6.6), (6.4, -3.4), (8.6, 0.4), (7.2, 1.8), (7.4, 3.8), (2.4, 4.4), (-1.0, 3.6), (-2.6, 1.0), (-1.4, -2)), 4), SKIN)
    c.crease(hh((1.4, 1.6), (2.6, 3.0), (2.2, 4.2)), f, 1.6)
    c.crease(hh((3.2, 3.2), (7.0, 2.8)), f, 2.0, 0.0)
    for i in range(3):
        c.part(hh((3.2 + i * 1.3, 3.4), (3.7 + i * 1.3, 4.8), (4.3 + i * 1.3, 3.4)), OSSA, rim=False)
    # 둥근 안경: 한쪽 알은 살아서 빛나고 테가 휘었다
    c.fill(ring(hh((2.0, -2.6), (3.8, -4.4), (6.2, -3.6), (6.6, -1.2), (4.6, 0.4), (2.4, -0.4)), 4), "#14141a", f)
    c.fill(ring(hh((2.8, -2.4), (4.0, -3.5), (5.6, -2.9), (5.8, -1.4), (4.4, -0.4), (3.0, -1.0)), 4), "#a9c6cc", f)
    c.dots(hh((3.6, -2.8), (4.4, -2.8), (3.6, -2.0)), "#f4fbfa")
    c.line(hh((2.2, -2.2), (-2.4, -1.8)), "#3a3b45", 1)
    # 찢긴 금: 이마에서 턱까지 속살이 드러난다
    c.part(tube(hh((0.6, -9), (-1.2, -5.6), (-0.4, -2.4), (-2.6, 0.6), (-1.0, 4.0), (-2.4, 6.4)), [1.0, 1.9, 1.4, 2.1, 1.6, 0.8], 4), RAW)
    for a, b in (((-1, -4.4), (1.8, -5.0)), ((-1.6, -0.4), (1.2, 0.4)), ((-1.4, 3.0), (1.4, 2.4))):  # 얼굴을 물고 늘어난 살
        c.part(tube(hh(a, b), [1.1, 0.4], 3), RAW, rim=False)
    # 괴물 쪽 눈: 두개골 옆에서 뜬 붉은 눈
    c.fill(ring(hh((-7.0, -4.6), (-5.0, -5.8), (-3.0, -4.6), (-3.4, -2.8), (-5.6, -2.4)), 3), "#14060c")
    c.dots(hh((-5.2, -4.2), (-4.4, -4.2), (-5.2, -3.4), (-4.4, -3.4)), "#e02a1c")
    c.dots(hh((-4.4, -4.2)), "#ffd0a0")
    # 앞머리와 정수리의 잿빛 머리. 뒤쪽은 벗겨지고 몇 가닥만 붙어 있다
    c.part(ring(hh((4.6, -7.4), (2.0, -10.4), (-3.4, -10.8), (-7.6, -9.0), (-7.0, -6.8), (-3.6, -7.0), (-0.6, -6.4), (1.6, -6.8), (3.0, -5.8)), 3), HAIR)
    for a, b in (((-7.6, -8), (-12.4, -5)), ((-7, -7.4), (-10.6, -2.6)), ((-5, -9.6), (-10.4, -9.4))):
        c.fill(hh(a, b, (a[0] + 1.6, a[1] + 1.2)), HAIR.base)


if __name__ == "__main__":
    import sys
    draw(REST)[0].save(sys.argv[1])
