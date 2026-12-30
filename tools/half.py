"""30일 보스의 두 번째 모습, 반반 좀비. gen_sprites.py 가 부른다.

앞쪽 반은 아직 의사다: 안경 낀 얼굴, 방탄조끼, 가운, 톱을 쥔 팔, 바지와 군화.
뒤쪽 반은 이미 괴물이다: 머리보다 높이 솟은 어깨, 땅에 끌리는 팔, 등을 뚫은 뼈, 무릎이 꺾인 맨다리.
두 반은 깨끗이 나뉘지 않는다. 가슴이 세로로 벌어져 갈비뼈가 맞물리고, 살 가닥이 가운을 물고 늘어난다.
살과 뼈와 가운의 색은 마지막 모습(monster.py)의 것을 그대로 쓴다."""
import math
from pathlib import Path

import numpy as np

from apes import joint, lerp
from flat import Ink, curve, ring, tube
from giants import HOLE, STEEL, Plate, dye, polar
from hands import profile
from monster import COAT, COAT2, GUT, HAIR, OSSA, OSSA2, PALE, PALE2, RAW, RAW2, SLACK, spike
from sculpt import Skin

SIZE, FOOT = (460, 272), (210, 266)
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


# --- 움직임 ----------------------------------------------------------------

SETS = {}


def shoulder(q):
    return spine_(P(q))(0.98, -17)


def grip(q, at, bend=-1, curl=None):
    """괴물 손목을 그 자리에 둔다. 팔꿈치는 bend 쪽으로 꺾인다"""
    s = shoulder(q)
    e, w = joint(s, at, 42, 44, bend)
    return P(q, arm=(math.atan2(e[0] - s[0], e[1] - s[1]), math.atan2(w[0] - e[0], w[1] - e[1]), q["arm"][2] if curl is None else curl))


def stride(n, i, long, swing, off, lift):
    """발 하나의 자리. 디딘 동안은 같은 빠르기로 뒤로 밀린다"""
    u = (i / n + off) % 1.0
    if u < swing:
        k = u / swing
        return (-long / 2 + long * soft(k), -lift * math.sin(k * math.pi) ** 0.8)
    return (long / 2 - long * (u - swing) / (1 - swing), 0.0)


def walking(n=24, long=40, swing=0.38):
    """괴물 발은 크게 들어 쿵 딛고, 사람 발은 바닥을 스치며 끌려온다. 큰 손은 손톱을 끌며 뒤따른다"""
    out = []
    for i in range(n):
        a = i / n * math.tau
        b, m = stride(n, i, long, swing, 0.0, 13), stride(n, i, long, swing, 0.5, 4)
        u = i / n
        thud = math.exp(-((u - swing) % 1.0) * 9)  # 괴물 발이 닿은 바로 뒤에 몸이 내려앉는다
        q = P(feet=[(b[0] - 6, b[1]), (m[0] + 9, m[1])], beat=a,
              hip=(-1.0 + 1.6 * math.sin(a), -51.5 + 1.6 * math.cos(a * 2 + 0.4) + 3.2 * thud),
              lean=0.44 + 0.05 * math.sin(a + 0.6) + 0.05 * thud, nod=-0.05 + 0.07 * math.sin(a * 2 - 0.6), jaw=0.2 + 0.25 * thud,
              hand=(0.4 - 0.2 * math.sin(a), 1.1 - 0.3 * math.sin(a - 0.5)))
        s = shoulder(q)
        w = stride(n, i, 34, 0.42, 0.46, 9)
        out.append(grip(q, (s[0] - 26 + w[0], -13.0 + w[1]), -1, 0.6 + 0.3 * math.sin(a)))
    return out


def gallop(n=16):
    """돌진. 큰 손으로 앞을 찍어 몸을 끌어당기고, 두 발로 박차며 난다"""
    keys = [
        (0, P(hip=(-10, -46), lean=1.02, nod=-0.5, jaw=0.7, feet=[(-52, -4), (-34, -9)], hand=(-0.7, -0.4)), (66, -14)),
        (3, P(hip=(-4, -52), lean=1.08, nod=-0.55, jaw=0.9, feet=[(-38, -22), (-20, -25)], hand=(-0.9, -0.6)), (44, -12)),
        (6, P(hip=(2, -57), lean=1.0, nod=-0.5, jaw=1.0, feet=[(2, -24), (18, -22)], hand=(-0.6, -0.1)), (8, -12)),
        (9, P(hip=(4, -50), lean=0.84, nod=-0.35, jaw=0.7, feet=[(22, -2), (30, -4)], hand=(-0.2, 0.5)), (-26, -24)),
        (11, P(hip=(2, -43), lean=0.8, nod=-0.3, jaw=0.5, feet=[(6, 0), (16, 0)], hand=(-0.2, 0.4)), (-10, -52)),
        (14, P(hip=(-4, -44), lean=0.92, nod=-0.42, jaw=0.6, feet=[(-26, 0), (-14, 0)], hand=(-0.5, 0.0)), (50, -44)),
        (16, P(hip=(-10, -46), lean=1.02, nod=-0.5, jaw=0.7, feet=[(-52, -4), (-34, -9)], hand=(-0.7, -0.4)), (66, -14))]
    body, fist = way(*[(i, q) for i, q, _ in keys]), way(*[(i, p) for i, _, p in keys])
    return [grip(P(body(i), beat=i / n * math.tau), fist(i), -1, 0.35 + 0.4 * (2 < i < 9)) for i in range(n)]


def soft(t):
    return t * t * (3 - 2 * t)


def snap(t):
    return 1 - (1 - t) ** 2.6


def fall(t):
    return t * t


def blend(a, b, t):
    if isinstance(a, dict):
        return {k: blend(a[k], b[k], t) for k in a}
    if isinstance(a, (tuple, list)):
        return tuple(blend(x, y, t) for x, y in zip(a, b))
    if a is None or isinstance(a, str):
        return a
    return a + (b - a) * t


def way(*keys):
    """[(언제, 자세[, 빠르기]), ...]를 잇는다. 빠르기는 그 자세에 이를 때의 것"""
    def at(i):
        for (a, p, *_), (b, q, *how) in zip(keys, keys[1:]):
            if i <= b:
                return blend(p, q, (how[0] if how else soft)((i - a) / (b - a)))
        return keys[-1][1]
    return at


def shake(q, i, k=1.0):
    w = 1 if i % 2 else -1
    return P(q, lean=q["lean"] + 0.03 * k * w, nod=q["nod"] + 0.05 * k * w, hip=(q["hip"][0] + 0.6 * k * w, q["hip"][1]), arm=(q["arm"][0] + 0.03 * k * w, q["arm"][1] - 0.05 * k * w, q["arm"][2]), beat=q["beat"] + i)


WAYS = {}  # 이름마다 (칸, 소수도 된다) -> 자세


def edge(q, kind):
    """휘두르는 끝이 지나는 자리 [안쪽, 바깥쪽]. saw: 톱날, claw: 큰 손의 손가락 셋"""
    q = P(q)
    on = spine_(q)
    if kind == "saw":
        a, b = q["hand"]
        w = polar(polar(on(0.86, 10), a, 18), b, 22)
        return [(polar(w, b + 0.12, 14), polar(w, b + 0.12, 38))]
    if q["path"]:
        line = curve([on(0.98, -17)] + [tuple(v) for v in q["path"]], 8)
        w, b = line[-1], math.atan2(line[-1][0] - line[-4][0], line[-1][1] - line[-4][1])
    else:
        a, b, _ = q["arm"]
        w = polar(polar(on(0.98, -17), a, 42), b, 44)
    return [(polar(w, b + t, 16), polar(w, b + t, n)) for t, n in ((0.42, 34), (0.08, 38), (-0.28, 34))]


def trails(path):
    """scripts/half_trail.gd: 휘두른 자국이 지날 자리. 칸 from 부터 to 까지 48 토막"""
    poses()
    out = []
    for name, kind, a, b in (("attack", "saw", 5.6, 9.2), ("swipe", "claw", 6.4, 10.2), ("whip", "claw", 14.1, 16.2)):
        rows = [edge(WAYS[name](a + (b - a) * i / 48), kind) for i in range(49)]
        if name == "whip":  # 등 뒤에서 머리 위로 크게 넘어온다. 칸 사이를 곧게 이으면 몸을 뚫는다
            first, last = edge(WAYS[name](14), kind), edge(WAYS[name](16), kind)
            mid = (6.0, -58.0)

            def turn(p, k):
                a0, a1 = [math.atan2(v[1] - mid[1], v[0] - mid[0]) for v in p]
                a0, a1 = a0 % math.tau, a1 % math.tau + math.tau
                r0, r1 = [math.hypot(v[0] - mid[0], v[1] - mid[1]) for v in p]
                t, r = a0 + (a1 - a0) * k, (r0 + (r1 - r0) * k) * (1 - 0.3 * math.sin(k * math.pi))
                return (mid[0] + math.cos(t) * r, mid[1] + math.sin(t) * r)
            rows = [[tuple(turn((f[j], l[j]), i / 25 * 0.86 if i <= 25 else 0.86 + (i - 25) / 23 * 0.14) for j in (0, 1)) for f, l in zip(first, last)] for i in range(49)]
        fingers = [[round(v, 1) for r in rows for p in r[k] for v in p] for k in range(len(rows[0]))]
        out.append('\t"%s": {"from": %s, "to": %s, "paths": %s},' % (name, a, b, fingers))
    path.write_text("class_name HalfTrail\n## tools/half.py 가 만든 반반 좀비의 휘두른 자국 길. 손으로 고치지 않는다. 토막마다 [안쪽 x, y, 바깥쪽 x, y]\n\nconst PATHS := {\n%s\n}\n" % "\n".join(out))


def poses():
    out = []
    SETS.clear()

    def add(name, count, at, hold=None):
        SETS[name] = len(out)
        WAYS[name] = at
        if count[0]:
            SETS[count[0]] = count[1]
        for i in range(count[1]):
            q = at(i) if callable(at) else at[i]
            out.append(P(q, hold=hold(i)) if hold else q)
    WIDE = [(-24.0, 0.0), (30.0, 0.0)]
    add("walk", ("", 24), walking())
    SETS["walk"] = 24
    # 톱 내려치기: 사람 팔로 톱을 등 뒤까지 넘겼다가 허리째 내리찍는다
    heft = P(hip=(-8, -50), lean=0.1, nod=0.1, jaw=0.5, feet=WIDE, arm=(-0.7, -0.05, 0.5), hand=(2.7, 3.7))
    chop = P(hip=(7, -45), lean=0.78, nod=-0.2, jaw=1.0, feet=[(-26, 0), (34, 0)], arm=(-1.5, -1.0, 0.2), hand=(1.05, 1.0))
    sunk = P(chop, hip=(8, -42), lean=0.9, hand=(0.35, 0.4))
    add("attack", ("", 14), way((0, REST), (4, heft), (6, P(heft, lean=0.02, hip=(-9, -49), hand=(2.8, 3.9))), (8, chop, fall), (9, sunk, snap), (11, P(sunk, lean=0.86)), (13, REST)))
    # 큰 손 올려 할퀴기: 뒤 바닥을 긁고 앞으로 퍼 올린다
    dig = grip(P(hip=(-7, -44), lean=0.52, nod=-0.1, jaw=0.4, feet=WIDE, hand=(0.7, 1.7)), (-74, -14), -1, 0.8)
    dig2 = grip(P(dig, hip=(-10, -42), lean=0.48), (-82, -16), -1, 0.9)
    rake = P(hip=(6, -48), lean=0.62, nod=-0.2, jaw=1.0, feet=[(-24, 0), (34, 0)], arm=(1.0, 1.35, 0.3), hand=(-0.7, -0.3))
    high = P(hip=(4, -53), lean=0.2, nod=-0.4, jaw=1.1, feet=[(-24, 0), (34, 0)], arm=(2.2, 2.7, 0.5), hand=(-0.9, -0.4))
    add("swipe", ("", 14), way((0, REST), (4, dig), (6, dig2), (8, rake, fall), (10, high, snap), (11, P(high, lean=0.16)), (13, REST)))
    # 메스: 가운 안에서 세 자루를 뽑아 손가락에 끼우고, 등이 보이도록 틀었다가 뿌린다
    pull = P(hip=(-3, -52), lean=0.5, nod=0.35, jaw=0.0, hand=(-0.35, 1.9), arm=(-0.9, -0.1, 0.6))
    show = P(hip=(-3, -53), lean=0.3, nod=-0.1, jaw=0.4, hand=(1.0, 2.4), arm=(-0.95, -0.2, 0.4))
    cock = P(hip=(-9, -48), lean=0.06, nod=0.1, jaw=0.6, feet=WIDE, hand=(2.5, 4.1), arm=(0.7, 1.0, 0.2))
    loose = P(hip=(6, -47), lean=0.72, nod=-0.25, jaw=1.0, feet=[(-26, 0), (34, 0)], hand=(1.55, 1.45), arm=(-1.5, -1.3, 0.1))
    after = P(loose, hip=(7, -45), lean=0.82, hand=(0.5, 0.2), arm=(-1.35, -0.9, 0.3))
    add("fan", ("fans", 24), way((0, REST), (4, pull), (6, P(pull, hand=(-0.4, 1.7))), (9, show), (13, cock), (14, P(cock, hip=(-10, -47), lean=0.02)), (16, loose, fall), (18, after, snap), (20, P(after, lean=0.78)), (23, REST)),
        lambda i: "scalpel" if 5 <= i < 16 else "" if i < 21 else "saw")
    # 약병: 허리 밑에서 크게 퍼 올려 던진다
    dip = P(hip=(-6, -43), lean=0.62, nod=-0.3, jaw=0.4, feet=WIDE, hand=(-1.0, -0.5), arm=(0.4, 0.7, 0.4))
    lob = P(hip=(3, -54), lean=0.08, nod=-0.35, jaw=1.0, feet=[(-24, 0), (31, 0)], hand=(2.2, 2.5), arm=(-1.3, -0.9, 0.1))
    add("vial", ("vials", 24), way((0, REST), (4, pull), (6, P(pull, hand=(-0.4, 1.7))), (9, show), (13, dip), (14, P(dip, hip=(-7, -41), lean=0.66)), (16, lob, fall), (18, P(lob, hip=(2, -55), lean=0.0, hand=(2.7, 3.1)), snap), (20, P(lob, lean=0.05, hand=(2.6, 3.0))), (23, REST)),
        lambda i: "vial" if 5 <= i < 16 else "" if i < 21 else "saw")
    # 늘어나는 팔: 관절이 빠지며 등 뒤로 감아올렸다가 바닥을 훑고, 질질 끌어당긴다
    s = shoulder(REST)
    home = [(s[0] - 16, s[1] + 10), (s[0] - 30, s[1] + 26), (s[0] - 35, s[1] + 48), (s[0] - 37, s[1] + 66), (s[0] - 39, s[1] + 84)]
    slack = [(-46, -78), (-62, -48), (-58, -18), (-76, -9), (-100, -10)]
    coil = [(-50, -128), (-84, -146), (-114, -128), (-122, -96), (-104, -74)]
    coil2 = [(-54, -132), (-92, -152), (-126, -132), (-136, -96), (-118, -70)]
    over = [(18, -122), (54, -108), (84, -78), (104, -44), (116, -16)]
    far = [(38, -54), (72, -20), (100, -10), (130, -9), (156, -10)]
    far2 = [(42, -46), (76, -14), (106, -9), (136, -9), (162, -9)]
    back = [(30, -58), (50, -26), (66, -12), (88, -10), (108, -12)]
    back2 = [(4, -66), (16, -40), (22, -18), (34, -11), (48, -11)]
    twist = P(hip=(-9, -47), lean=0.1, nod=0.0, jaw=0.7, feet=WIDE, hand=(0.9, 1.6))
    lash = P(hip=(7, -44), lean=0.84, nod=-0.3, jaw=1.1, feet=[(-27, 0), (35, 0)], hand=(-0.8, -0.4))
    body = way((0, REST), (5, P(REST, lean=0.3, jaw=0.5)), (11, twist), (14, P(twist, hip=(-11, -46), lean=0.04)), (15, blend(twist, lash, 0.6)), (16, lash), (18, P(lash, lean=0.9, hip=(8, -42))), (22, P(lash, lean=0.6, hip=(1, -48), hand=(0.0, 0.5))), (25, REST))
    arm = way((0, home), (5, slack), (11, coil), (14, coil2), (15, over), (16, far), (18, far2), (22, back), (24, back2), (25, home))
    add("whip", ("whips", 26), lambda i: P(body(i), path=[(x, min(y, -8.0)) for x, y in arm(i)], arm=(0.4, 0.0, 0.1 if i < 20 else 0.7), beat=i * 0.7))
    # 주사: 약을 꺼내 높이 들어 보이고, 제 목에 꽂아 밀어 넣는다. 가슴이 벌어지고 등뼈가 솟는다
    up = P(hip=(-2, -54), lean=0.2, nod=-0.4, jaw=0.7, hand=(1.7, 3.0), arm=(-0.8, 0.0, 0.5))
    stab = P(hip=(-1, -50), lean=0.4, nod=0.35, jaw=0.9, hand=(1.1, 3.75), arm=(-0.4, 0.5, 0.9))
    done = P(stab, hip=(-2, -43), lean=0.62, nod=0.3, jaw=1.1, left=0.0, arm=(0.1, 0.9, 1.0), rift=0.45, jut=0.35, feet=WIDE)
    burst = P(hip=(-4, -50), lean=0.06, nod=-0.45, jaw=1.1, rift=1.0, jut=1.0, arm=(-1.75, -1.1, 0.0), hand=(-0.9, -0.4), feet=WIDE, left=0.0)
    q1 = way((0, REST), (4, pull), (5, pull), (9, up), (10, P(up, nod=-0.45)), (12, stab, fall), (13, stab), (20, done), (23, burst, snap), (28, P(burst, lean=0.02)), (31, P(REST, jut=0.5, rift=0.3, left=0.0)))
    add("inject", ("injects", 32), lambda i: shake(q1(i), i, 1.0 if i < 23 else 0.7) if 13 <= i < 29 else q1(i), lambda i: "syringe" if 4 <= i < 22 else "" if i < 30 else "saw")
    # 머리를 맞아 약을 놓치고 비틀거린다
    ouch = P(hip=(-8, -50), lean=-0.12, nod=-0.7, jaw=1.2, hand=(2.2, 2.7), arm=(-1.5, -1.9, 0.0), feet=[(-34, 0), (18, -8)])
    bow = grip(P(hip=(-2, -40), lean=0.86, nod=0.5, jaw=0.6, hand=(0.7, 2.6), feet=[(-30, 0), (24, 0)]), (46, -12), -1, 0.4)
    add("reel", ("reels", 20), way((0, P(REST, lean=0.2, nod=-0.3)), (2, ouch, snap), (5, P(ouch, lean=-0.18, feet=[(-34, 0), (6, 0)])), (9, bow), (11, P(bow, hip=(-2, -37), lean=0.94)), (15, P(bow, lean=0.8, nod=0.2)), (19, REST)), lambda i: "" if i < 18 else "saw")
    # 돌진 준비: 큰 손으로 땅을 두 번 긁고 몸을 낮춘다
    low = grip(P(hip=(-8, -42), lean=0.9, nod=-0.5, jaw=0.5, feet=[(-32, 0), (20, 0)], hand=(-0.5, 0.2)), (50, -13), -1, 0.7)
    drag = grip(P(low, hip=(-10, -41), lean=0.94, jaw=0.8), (8, -13), -1, 0.9)
    lift = grip(P(low, hip=(-10, -43), lean=0.86), (34, -34), -1, 0.4)
    add("ready", ("readies", 16), way((0, REST), (4, low), (7, drag), (9, lift), (11, low, fall), (14, drag), (15, P(drag, hip=(-15, -39), lean=0.98))))
    add("run", ("step", 16), gallop())
    # 멈추기: 두 발과 손톱을 박고 미끄러진다
    brace = grip(P(hip=(-12, -42), lean=0.5, nod=-0.3, jaw=0.9, feet=[(4, 0), (34, 0)], hand=(-0.9, -0.7)), (62, -12), -1, 0.9)
    add("skid", ("skids", 14), way((0, P(gallop()[11], beat=0.0)), (3, brace, snap), (8, P(grip(P(brace, lean=0.42, hip=(-14, -40)), (56, -12), -1, 0.9))), (13, REST)))
    # 덮치기: 네 손발로 웅크렸다가 두 팔을 치켜들고 날아 두 팔로 내리찍는다
    sink = grip(P(hip=(-8, -30), lean=0.92, nod=-0.6, jaw=0.4, feet=[(-26, 0), (22, 0)], hand=(-0.7, -0.2)), (40, -12), -1, 0.7)
    add("sink", ("sinks", 9), way((0, REST), (5, sink), (8, P(sink, hip=(-10, -27), lean=0.98))))
    off = P(hip=(-4, -56), lean=0.6, nod=-0.6, jaw=1.0, feet=[(-34, 2), (-10, -4)], arm=(-1.2, -1.6, 0.0), hand=(-0.8, -1.2))
    fly = P(hip=(0, -56), lean=0.3, nod=-0.4, jaw=1.2, feet=[(-8, -26), (20, -30)], arm=(-2.6, -2.2, 0.0), hand=(2.7, 3.5), rift=0.3)
    dive = P(hip=(4, -58), lean=0.7, nod=-0.2, jaw=1.2, feet=[(-14, -20), (16, -26)], arm=(-3.3, -2.9, 0.1), hand=(2.5, 3.0), rift=0.4)
    add("air", ("airs", 12), way((0, off), (4, fly), (8, P(fly, lean=0.34, hip=(0, -57))), (11, dive)))
    slam = grip(P(hip=(2, -31), lean=1.0, nod=-0.3, jaw=1.1, feet=[(-34, 0), (30, 0)], hand=(0.55, 0.5)), (58, -12), 1, 0.2)
    add("land", ("lands", 14), way((0, slam), (1, P(slam, hip=(2, -26), lean=1.08), snap), (4, P(slam, hip=(1, -29))), (7, P(slam, hip=(1, -30), nod=-0.1)), (13, REST)))
    # 포효: 움츠렸다가 가슴을 벌리고 뼈를 세운다
    gasp = P(hip=(-2, -45), lean=0.7, nod=0.5, jaw=0.0, arm=(-0.4, 0.4, 0.9), hand=(0.2, 1.6))
    howl = P(burst, left=1.0)
    q2 = way((0, REST), (5, gasp), (8, howl, snap), (18, howl), (23, REST))
    add("roar", ("roars", 24), lambda i: shake(q2(i), i) if 8 <= i < 19 else q2(i))
    # 의사의 껍질을 찢고 일어선다. 웅크린 의사만 한 덩이에서 제 키까지 자란다
    egg = grip(P(hip=(-2, -22), lean=1.2, nod=0.7, jaw=0.0, feet=[(-16, 0), (16, 0)], hand=(-0.3, 1.0)), (6, -11), -1, 1.0)
    kneel = grip(P(hip=(-4, -34), lean=0.98, nod=0.2, jaw=0.6, rift=0.4, jut=0.4, feet=WIDE, hand=(0.2, 0.9)), (44, -12), -1, 0.4)
    q3 = way((0, egg), (4, P(egg, hip=(-2, -25), jut=0.2)), (9, kneel), (12, P(kneel, hip=(-4, -32), lean=1.04)), (17, P(howl, lean=0.12)), (19, howl))
    add("rise", ("rises", 20), lambda i: shake(q3(i), i, 0.8), lambda i: "")
    # 마지막: 무릎이 꺾이고 제 가슴을 움켜쥐다가, 등이 터지기 직전까지 부푼다
    hit_ = P(hip=(-6, -52), lean=-0.1, nod=-0.6, jaw=1.2, rift=0.6, jut=0.3, arm=(-1.4, -1.8, 0.0), hand=(1.9, 2.4), feet=[(-30, 0), (24, 0)])
    knees = grip(P(hip=(-2, -29), lean=0.8, nod=0.4, jaw=0.7, rift=0.6, jut=0.5, feet=[(-32, 0), (30, 0)], hand=(-0.2, 1.9)), (40, -12), -1, 0.5)
    swell = grip(P(knees, hip=(-3, -26), lean=1.05, nod=-0.3, jaw=1.2, rift=1.2, jut=1.3), (44, -11), -1, 0.3)
    q4 = way((0, REST), (3, hit_, snap), (5, P(hit_, lean=-0.16)), (10, knees, fall), (13, P(knees, lean=0.74)), (19, swell), (21, P(swell, jut=1.6, rift=1.5)))
    add("split", ("splits", 22), lambda i: shake(q4(i), i, 1.4) if i > 10 else q4(i), lambda i: "saw" if i < 3 else "")

    def breathe(i):
        a = i / 24 * math.tau
        t = math.sin(a)
        q = P(hip=(-2 + 0.5 * math.sin(a - 0.5), -52.6 + 0.9 * t), lean=0.42 - 0.025 * t, nod=0.05 * math.sin(a - 1.0), jaw=0.2 + 0.12 * math.sin(a - 0.4), hand=(0.42 + 0.05 * t, 1.12 + 0.07 * math.sin(a - 0.7)), beat=a)
        return P(q, arm=(-0.98 - 0.03 * t, -0.12 - 0.05 * math.sin(a - 0.8), 0.6 + 0.2 * math.sin(a - 1.2)))
    add("idle", ("idles", 24), breathe)
    SETS["lie"] = len(out) - 1
    SETS.update(gaits=1, kinds=1, wind=7, hit=7, cycles=[40 / 0.62, 150.0])
    return out


def bake(G):
    trails(Path(__file__).resolve().parent.parent / "scripts" / "half_trail.gd")
    made = G.many([(draw, (q,)) for q in poses()])
    G.SETS["final2"] = dict(SETS)
    G.HIT["final2"] = [[[G.box(*r) for r in hits] for _, hits in made]]
    G.sheet([[im for im, _ in made]], "final2.png")


if __name__ == "__main__":
    import sys
    draw(REST)[0].save(sys.argv[1])
