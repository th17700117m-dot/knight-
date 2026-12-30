"""실험실에서 살아 움직이는 것. 수조 속 실험체 셋과 벽을 뒤덮은 살덩이. art/lab_live.png 로 굽는다.

실험체: 가로로 흔들리는 모습 8칸씩, 눈을 감은 것 / 반쯤 뜬 것 / 뜬 것 세 묶음. 세로로 실험체 셋.
살덩이: 뛰는 모습 8칸. 아래줄. 자리는 scripts/backdrop.gd 와 같다.
"""
import math
import random

import numpy as np
from PIL import Image

from flat import curve, ring, tube
from pixel import ART, blotch, noise, ramp, rgb
from sculpt import Clay, Skin

CW, CH = 66, 122  # 실험체 한 칸
FW, FH = 196, 214  # 살덩이 한 칸
SWAY = 8

BLUE = np.array(ramp("#4f7486"), float)
MOSS = np.array(ramp("#5f7f5c"), float)
PLUM = np.array(ramp("#7c4a5c"), float)


def soaked(u, v, seed):
    """물에 불은 살: 비치는 핏줄, 멍, 벗겨진 살갗, 이끼"""
    web = np.abs(blotch(u + 3, v + 9, 8.0, seed + 12) - 0.5) + (blotch(u, v, 1.6, seed + 13) - 0.5) * 0.05
    b = blotch(u + 5, v + 20, 4.6, seed + 1) + (blotch(u, v, 1.7, seed + 4) - 0.5) * 0.16
    speck = noise(np.floor(u), np.floor(v), seed + 17)
    return [(u == u, None, -0.55), (blotch(u, v, 9, seed + 8) > 0.63, None, -0.4), (blotch(u + 40, v, 7, seed + 6) < 0.2, MOSS, -0.3),
            (blotch(u + 70, v + 9, 6, seed + 7) > 0.81, PLUM, -0.2), (web < 0.03, BLUE, -0.9),
            ((b > 0.85) & (b <= 0.9), None, 0.8), (b > 0.9, PLUM, -0.7), (speck > 0.965, None, -1.0), (speck < 0.018, None, 0.9)]


def slick(u, v, seed):
    """젖은 근육 결"""
    q = (v + (blotch(u, v, 9, seed + 2) - 0.5) * 6.0) / 2.4
    k = q - np.floor(q)
    return [(k < 0.34, None, -1.1), (blotch(u, v, 5, seed + 3) > 0.7, None, 0.8), (blotch(u, v, 4, seed + 9) < 0.24, None, -1.0)]


def strands(u, v, seed):
    q = v + (blotch(u, v, 8, seed) - 0.5) * 3
    return [(np.floor(q) % 2 == 0, None, -1.0)]


def rings(u, v, seed):
    """주름관의 마디"""
    return [(np.floor(u) % 4 == 0, None, -1.6), (np.floor(u) % 4 == 1, None, 0.6)]


PALE = Skin(ramp("#7d9f94", 5, 0.86), soaked, 3, 0.2)
DEEP = Skin(ramp("#4c716f", 5, 0.86), soaked, 9, 0.2)
RAW = Skin(ramp("#8c4450"), slick, 4)
HAIR = Skin(ramp("#1c3438"), strands, 2)
HOSE = Skin(ramp("#36565a"), rings, 0, 0.1)


def wave(t, a=0.0):
    return math.sin(t * math.tau + a)


def drowned(t, eye):
    """머리카락이 떠오른 사람. 손바닥을 유리에 대고 있다"""
    c = Clay(CW, CH, CW // 2, 0)
    dx = wave(t) * 1.2
    sway = wave(t, 1.2)
    hy = 35 + wave(t, 0.6) * 0.8
    r = random.Random(4)
    for k in range(11):  # 떠오른 머리카락
        a = -9 + k * 1.8
        n = 19 + r.random() * 12
        pts = [(dx + a * 0.8, hy - 5), (dx + a * 1.25 + wave(t, k * 0.5) * 2, hy - 5 - n * 0.45), (dx + a * 1.7 + wave(t, k * 0.5 - 1.1) * 4.6, hy - 5 - n)]
        c.part(tube(pts, [2.3, 1.7, 0.4], 5), HAIR, 0.3, 1)
    # 등에 꽂힌 관
    for a in (-7, 7):
        c.part(tube([(a * 2.4, -4), (a * 2.1 + sway, 20), (a * 1.1 + dx, 52)], [1.6, 1.5, 1.4]), HOSE, 0.4, 1)
    # 먼 다리와 가까운 다리. 발끝이 아래로 늘어졌다
    for q, k in ((-1, DEEP), (1, PALE)):
        x = q * 4.4
        c.part(tube([(x + dx, 76), (x * 1.4 + dx + sway, 92), (x * 1.1 + dx + sway * 2.4, 107), (x * 1.0 + dx + sway * 3, 116)], [5.0, 3.9, 2.8, 1.3], cap=True), k, 0.34, 1)
        c.part(ring([(x * 0.9 + dx + sway * 3 - 2, 112), (x * 0.9 + dx + sway * 3 + 2, 112), (x * 1.2 + dx + sway * 3 + 2.6, 118), (x * 1.3 + dx + sway * 3, 121), (x * 1.2 + dx + sway * 3 - 2.4, 118)], 3), k, 0.3, 1)
        c.line([(x * 1.4 + dx + sway - 1, 92), (x * 1.4 + dx + sway + 2, 93)], PALE.shade)
    # 늘어진 팔
    c.part(tube([(-10 + dx, 50), (-16 + dx + sway, 62), (-15 + dx + sway * 2, 76), (-17 + sway * 2.6, 85)], [3.6, 2.8, 2.2, 1.6], cap=True), DEEP, 0.34, 1)
    for k in range(4):
        c.line([(-18.5 + k * 1.5 + sway * 2.6, 84), (-20 + k * 2 + sway * 3, 90 - abs(k - 1.4))], PALE.base)
    m = c.part(ring([(-11 + dx, 48), (-4 + dx, 45), (4 + dx, 45), (11 + dx, 48), (10 + dx, 60), (7 + dx, 70), (8 + dx, 80), (0 + dx, 83), (-8 + dx, 80), (-7 + dx, 70), (-10 + dx, 60)]), PALE, 0.3, 1, round_=9.0, forms=[(dx - 5, 52, 5, 2), (dx + 5, 52, 5, 2), (dx, 76, 6, 1.6)])
    for k in range(5):  # 갈비뼈
        y = 54 + k * 3.4
        for q in (-1, 1):
            c.line(curve([(q * 1.6 + dx, y), (q * 5 + dx, y - 0.8), (q * 8.6 + dx, y + 1.8)], 4), PALE.shade, on=m)
    c.line([(dx, 49), (dx, 71)], PALE.shade, on=m)
    c.fill(ring([(-3 + dx, 72), (0 + dx, 70.5), (3 + dx, 73), (1 + dx, 78), (-2 + dx, 77)]), RAW.shade, on=m)  # 배의 꿰맨 자리
    for k in range(4):
        c.line([(-3.4 + dx, 71.5 + k * 1.9), (3.4 + dx, 72.5 + k * 1.9)], "#0d1c20", on=m)
    # 목과 얼굴
    c.part([(-3 + dx, 41), (3 + dx, 41), (3.6 + dx, 49), (-3.6 + dx, 49)], PALE, 0.4, 0)
    f = c.part(ring([(-7 + dx, hy - 5), (-3 + dx, hy - 10), (3 + dx, hy - 10), (7 + dx, hy - 5), (6.6 + dx, hy + 2), (3.6 + dx, hy + 9.6), (0 + dx, hy + 11), (-3.6 + dx, hy + 9.6), (-6.6 + dx, hy + 2)]), PALE, 0.3, 1)
    for q in (-1, 1):
        x = dx + q * 3.2
        c.fill(ring([(x - 2.4, hy - 0.6), (x, hy - 2.4), (x + 2.4, hy - 0.8), (x + 1.8, hy + 1.8), (x - 1.6, hy + 2)]), "#0a1a1e", on=f)
        if eye == 0:
            c.line([(x - 1.6, hy + 0.6), (x + 1.4, hy + 0.6)], PALE.shade)
        else:
            c.dots([(x - 1, hy), (x, hy), (x + (0 if eye == 1 else 1), hy)], "#e8f4d8")
            if eye == 2:
                c.dots([(x - 1, hy - 1), (x, hy - 1), (x + 0, hy + 1)], "#e8f4d8")
                c.dots([(x - 1, hy)], "#a02828")
        c.line([(x + q, hy + 3), (x + q * 0.4, hy + 6)], PALE.shade, on=f)
    gap = [1.6, 2.4, 4.2][eye]
    c.fill(ring([(dx - 2.2, hy + 5.4), (dx, hy + 4.8), (dx + 2.2, hy + 5.4), (dx + 1.6, hy + 5.4 + gap), (dx - 1.6, hy + 5.4 + gap)]), "#081214", on=f)
    if eye == 2:
        c.dots([(dx - 1.4, hy + 5.6), (dx + 0.6, hy + 5.6)], "#c8dcc4")
    # 유리에 댄 손
    push = [0, 0.6, 1.2][eye]
    c.part(tube([(10 + dx, 50), (18 + dx * 0.5, 58), (18, 48 - push), (17, 43 - push)], [3.7, 3.0, 2.3, 2.0], cap=True), PALE, 0.34, 1)
    hx, y = 17, 40 - push
    c.part(ring([(hx - 4.4, y - 2), (hx, y - 3.4), (hx + 4.4, y - 2), (hx + 3.6, y + 3), (hx, y + 4.6), (hx - 3.4, y + 3)]), PALE, 0.0, 3)
    for k, (a, n) in enumerate(((-0.62, 8), (-0.24, 10.5), (0.12, 10.5), (0.5, 8.4))):
        x0 = hx - 3.4 + k * 2.3
        c.line([(x0, y - 2), (x0 + math.sin(a) * n * 0.7, y - 2 - n * 0.9)], tuple(PALE.ramp[3].astype(int)) if k % 2 else tuple(PALE.ramp[2].astype(int)), 2)
    c.line([(hx - 4, y + 2), (hx - 8, y - 2)], tuple(PALE.ramp[3].astype(int)), 2)
    return c.image("#071519")


def unborn(t, eye):
    """머리만 거대하게 자란 태아. 탯줄 대신 관이 물려 있다"""
    c = Clay(CW, CH, CW // 2, 0)
    dy = wave(t) * 1.6
    s = wave(t, 1.0)
    # 위에서 내려온 관
    for k, a in enumerate((-9, -2, 6)):
        c.part(tube([(a * 1.5, -4), (a * 1.7 + s, 10), (a * 0.9, 24 + dy)], [1.7, 1.6, 2.2]), HOSE, 0.4, 1)
    # 등과 엉덩이
    back = tube([(5, 64 + dy), (17, 73 + dy), (18, 88 + dy), (7, 99 + dy), (-3, 98 + dy)], [6, 9, 10, 9, 5], cap=True)
    m = c.part(back, PALE, 0.34, 2)
    for k in range(8):  # 등뼈가 살 밖으로 비친다
        a = -0.95 + k * 0.33
        x, y = 8 + math.cos(a) * 17.5, 84 + dy + math.sin(a) * 15
        c.part(ring([(x - 2, y - 1.4), (x + 1.4, y - 2), (x + 2.8, y + 0.4), (x + 0.4, y + 2)], 3), PALE, 0.3, 1)
    # 웅크린 다리와 팔
    c.part(tube([(4, 97 + dy), (-8, 90 + dy), (-14, 83 + dy), (-7, 92 + dy + s), (-5, 103 + dy + s)], [5, 4.6, 3.8, 3, 1.6], cap=True), PALE, 0.34, 1)
    c.part(tube([(6, 72 + dy), (0, 81 + dy), (-10, 77 + dy + s), (-15, 72 + dy + s)], [3.6, 2.9, 2.2, 1.5], cap=True), DEEP, 0.34, 1)
    for k in range(3):
        c.line([(-15, 72 + dy + s), (-19 + k, 68 + dy + s + k * 2.4)], PALE.base)
    # 탯줄 자리의 관
    c.part(tube([(0, 88 + dy), (-14, 100 + dy + s), (-22, 110), (-22, 126)], [2.2, 2, 2, 2]), RAW, 0.4, 1)
    # 머리
    H = lambda q: (q[0] - 4, q[1] + 45 + dy)
    f = c.part([H(q) for q in ring([(-21, 4), (-23, -9), (-14, -22), (2, -26), (18, -20), (25, -6), (22, 9), (12, 18), (1, 20), (-8, 22), (-15, 16)])], PALE, 0.3, 2, round_=24.0, lump=1.6, forms=[(H((-10, -6))[0], H((-10, -6))[1], 13, 4), (H((8, -16))[0], H((8, -16))[1], 9, 2.5), (H((14, 4))[0], H((14, 4))[1], 8, 2)])
    r = random.Random(8)
    for a, b, n in ((6, -22, 9), (16, -14, 10), (-4, -23, 7), (20, -2, 8), (11, -8, 6)):  # 비치는 핏줄
        p = [H((a, b))]
        for _ in range(n):
            p.append((p[-1][0] - r.uniform(0.2, 2.6), p[-1][1] + r.uniform(0.6, 2.4)))
        c.line(p, "#4c6a74", on=f)
        c.line([p[n // 2], (p[n // 2][0] + 4, p[n // 2][1] + 5)], "#4c6a74", on=f)
    # 큰 눈 하나와 덜 자란 눈 하나
    e = c.part([H(q) for q in ring([(-17, 2), (-12, -5), (-4, -5), (1, 2), (-4, 8), (-12, 8)])], DEEP, 0.4, 1)
    if eye:
        up = -2 if eye == 1 else -4
        c.fill([H(q) for q in ring([(-15, 2), (-10, up), (-5, up), (-0.6, 2), (-5, 6), (-11, 6)])], "#d8dcb0", on=e)
        c.fill([H(q) for q in ring([(-12.4, 1.6), (-9.6, up * 0.8), (-6.4, 1.6), (-9.4, 5)])], "#b87c20", on=e)
        c.fill([H(q) for q in [(-10.4, -1.6), (-9, -1.6), (-8.8, 4), (-10.4, 4)]], "#0a0a08", on=e)
        c.dots([H((-12, -1))], "#fcfcec")
        for k in range(3):
            c.line([H((-1.4 - k, 2 + k)), H((-4 - k, 2.4 + k * 0.6))], "#a03838", on=e)
    else:
        c.line([H(q) for q in ((-16, 2), (-12, 4.4), (-5, 4.4), (0, 2))], "#0d2226", on=e)
        for k in range(4):
            c.line([H((-13 + k * 3, 4.6)), H((-13.6 + k * 3, 6.4))], "#1d4044")
    c.line([H((-20, -1)), H((-17.6, -2))], "#0d2226")
    # 입: 이가 너무 많다
    c.fill([H(q) for q in ring([(-15, 13), (-9, 11), (-3, 12.4), (0, 15), (-6, 17 + eye), (-12, 17)])], "#081214", on=f)
    for k in range(6):
        c.line([H((-13 + k * 2.3, 12.6)), H((-13 + k * 2.3, 14 + k % 2))], "#cfe0c4", on=f)
    return c.image("#071519")


def cluster(t, eye):
    """여러 사람이 하나로 엉겨 붙은 것. 눈이 온몸에 있다"""
    c = Clay(CW, CH, CW // 2, 0)
    s, b = wave(t), wave(t, 1.5)
    for k, a in enumerate((-16, -5, 9, 19)):
        c.part(tube([(a * 1.1, -4), (a + s * 1.4, 14 + k % 2 * 4), (a * 0.7, 34)], [1.8, 1.7, 2.6]), HOSE if k % 2 else RAW, 0.4, 1)
    # 늘어진 다리 여럿
    for x, n, q in ((-13, 112, DEEP), (12, 116, DEEP), (-4, 119, PALE), (5, 106, PALE)):
        c.part(tube([(x * 0.8, 80), (x + s, 94), (x * 0.9 + b * 2, n - 6), (x * 0.8 + b * 2.6, n)], [5.4, 4, 2.6, 1.2], cap=True), q, 0.34, 1)
    # 아래로 처진 팔
    c.part(tube([(-17, 52), (-25 + s, 66), (-22 + s * 2, 82)], [4, 3, 1.8], cap=True), DEEP, 0.34, 1)
    for k in range(3):
        c.line([(-22 + s * 2, 82), (-25 + k * 2.6 + s * 2.4, 89)], PALE.base)
    g = 0.8 * b
    m = c.part(ring([(-18 - g, 42), (-13, 31), (0, 28 - g), (14, 32), (20 + g, 44), (17, 58), (20 + g, 70), (13, 83), (0, 87), (-13, 84), (-19 - g, 72), (-15, 58)]), PALE, 0.3, 2, round_=18.0, lump=2.0, forms=[(-9, 42, 8, 3), (9, 46, 8, 3), (-10, 70, 9, 3), (12, 74, 8, 3)])
    c.fill(ring([(-3, 56), (5, 53), (12, 60), (9, 74), (0, 78), (-6, 68)]), RAW.shade, on=m)  # 벌어진 가슴
    c.fill(ring([(-1, 59), (5, 57), (9, 62), (7, 72), (1, 74), (-3, 67)]), "#2a1218", on=m)
    for k in range(5):
        c.line(curve([(-5, 58 + k * 4), (2, 56 + k * 4.2), (12, 60 + k * 3.6)], 4), "#b4c8a8" if k % 2 == 0 else "#7c9484", on=m)
    # 얼굴 둘: 하나는 위로, 하나는 옆으로 묻혀 있다
    for x, y, a, q in ((-8, 27, -0.35, 1.0), (11, 37, 0.7, 0.9)):
        ca, sa = math.cos(a), math.sin(a)
        R = lambda p: (x + (p[0] * ca - p[1] * sa) * q, y + (p[0] * sa + p[1] * ca) * q)
        f = c.part([R(p) for p in ring([(-7, -3), (-4, -10), (3, -10), (7, -4), (6, 4), (2.6, 10), (-2.6, 10), (-6, 4)])], PALE, 0.32, 1)
        for u in (-1, 1):
            c.fill([R(p) for p in ring([(u * 3 - 2, -1), (u * 3, -2.6), (u * 3 + 2, -1), (u * 3, 1.6)])], "#0a1a1e", on=f)
        c.fill([R(p) for p in ring([(-2, 4), (0, 2.8), (2, 4), (1.6, 8), (-1.6, 8)])], "#0a1417", on=f)
        c.line([R((-1.4, 4)), R((1.4, 4))], "#c4d8bc", on=f)
    r = random.Random(3)
    for k, (x, y, n) in enumerate(((-11, 48, 3.6), (-1, 45, 4.4), (12, 50, 3.2), (-12, 64, 4.6), (-9, 77, 3.2), (15, 66, 3.4), (4, 82, 3))):
        e = c.part(ring([(x - n, y), (x, y - n * 0.8), (x + n, y), (x, y + n * 0.8)], 5), RAW, 0.4, 0)
        open_ = eye - (k % 3 == 1) if eye == 1 else eye
        if open_ <= 0:
            c.line([(x - n + 1, y + 0.4), (x + n - 1, y + 0.4)], "#0d1518")
            continue
        h = n * (0.34 if open_ == 1 else 0.62)
        c.fill(ring([(x - n + 1, y), (x, y - h), (x + n - 1, y), (x, y + h)], 5), "#dce4c0", on=e)
        c.dots([(x - 1.4, y - 0.8)], "#8c2a20", 2)
        c.dots([(x - 1, y)], "#0a0808")
    return c.image("#071519")


BEINGS = [drowned, unborn, cluster]


def sunk(im):
    """액체에 잠긴 빛: 위는 밝고 아래로 갈수록 물빛에 묻힌다"""
    a = np.array(im).astype(float)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    v = 1.06 - 0.5 * np.clip((yy - 24) / 92, 0, 1) - 0.2 * np.abs(xx / CW * 2 - 1) ** 2
    v = np.floor(v * 10 + ((xx + yy) % 2) * 0.5) / 10
    glare = a[..., :3].min(-1) > 150  # 눈과 이는 그대로 빛난다
    v[glare] = 1.0
    murk = np.clip((yy - 40) / 100, 0, 1) * 0.42 + 0.06
    murk[glare] = 0
    a[..., :3] = a[..., :3] * v[..., None] * (1 - murk[..., None]) + np.array([14, 58, 64.0]) * murk[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


# --- 살덩이 -------------------------------------------------------------

FAT = np.array(ramp("#b08a62"), float)
CLOT = np.array(ramp("#4a0f1a"), float)
FILM = np.array(ramp("#a86a70"), float)


def growth(u, v, seed):
    """제멋대로 자란 살: 갈래로 뻗은 핏줄, 하얀 막, 누런 기름, 숨구멍, 검게 괸 피"""
    big = blotch(u, v, 15, seed + 8)
    web = np.abs(blotch(u + 3, v + 9, 13.0, seed + 12) - 0.5) + (blotch(u, v, 2.0, seed + 13) - 0.5) * 0.05
    web2 = np.abs(blotch(u + 31, v + 17, 7.0, seed + 14) - 0.5)
    fat = blotch(u + 60, v + 4, 5.0, seed + 5) + (blotch(u, v, 1.8, seed + 15) - 0.5) * 0.2
    b = blotch(u + 5, v + 20, 6.0, seed + 1)
    speck = noise(np.floor(u / 1.5), np.floor(v / 1.5), seed + 17)
    return [(u == u, None, -0.5), (big > 0.6, None, -0.4), (web2 < 0.022, FILM, -0.4), ((fat > 0.88), FAT, -0.3),
            ((fat > 0.84) & (fat <= 0.88), None, -1.5), (web < 0.018, CLOT, 1.4), ((web >= 0.018) & (web < 0.045), CLOT, -0.4),
            ((b > 0.84) & (b <= 0.88), None, 1.0), (b > 0.88, CLOT, -0.6), (speck > 0.97, None, -1.6), (speck < 0.015, None, 1.4)]


def cord(u, v, seed):
    """줄기: 비틀린 힘줄과 마디"""
    q = (v * 1.0 + u * 0.16 + (blotch(u, v, 8, seed) - 0.5) * 3) % 3.2
    return [(q < 0.9, None, -1.3), ((q > 1.8) & (q < 2.6), None, 0.6), (blotch(u, v, 7, seed + 3) > 0.7, CLOT, 0.0), (blotch(u + 9, v, 4, seed + 4) > 0.8, FILM, 0.3)]


def skinny(u, v, seed):
    return [(np.abs(blotch(u + 3, v + 9, 6.0, seed + 12) - 0.5) < 0.035, CLOT, 0.6), (blotch(u, v, 6, seed + 1) > 0.66, None, -0.9), (blotch(u + 40, v, 5, seed + 2) > 0.76, CLOT, 0.2)]


MEAT = Skin(ramp("#7e2d31"), growth, 3)
DARK = Skin(ramp("#5e2229"), growth, 11)
CORD = Skin(ramp("#6e2a2f"), cord, 5)
SAC = Skin(ramp("#c4602c", 5, 0.8), None, 0, 0.1)
SACS = ((13, -60, 12.5), (-38, -42, 10), (-2, -24, 8.5), (48, -20, 7.5), (-9, -124, 7), (5, -158, 5.6))
BONE = Skin(ramp("#9c8a70"))
ASH = Skin(ramp("#a08a80"), skinny, 4)


def meat(t):
    """천장까지 자란 살덩이. (0, 0) 은 바닥 한가운데"""
    c = Clay(FW, FH, FW // 2, FH - 4)
    beat = max(0.0, math.sin(t * math.tau)) ** 2 + 0.45 * max(0.0, math.sin(t * math.tau - 1.4)) ** 2
    s = wave(t)
    r = random.Random(12)

    def vein(pts, w, k=CORD):
        c.part(tube(pts, w), k, 0.4, 1)
    # 벽과 천장으로 퍼진 줄기
    vein([(-20, -110), (-46, -138), (-62, -170), (-88, -186), (-97, -205)], [9, 7, 5, 4, 3])
    vein([(18, -110), (40, -142), (52, -176), (78, -190), (92, -212)], [9, 7, 5, 4, 3])
    vein([(-40, -70), (-66, -92), (-76, -118), (-92, -128)], [7, 5, 3, 1])
    vein([(40, -66), (62, -84), (82, -88), (96, -106)], [7, 5, 3, 1])
    vein([(-50, -24), (-72, -30), (-86, -46), (-96, -44)], [7, 5, 3, 1])
    vein([(48, -26), (70, -40), (88, -38)], [7, 4.4, 1])
    vein([(-40, -6), (-70, -5), (-96, -1)], [7, 5, 1.5])
    vein([(40, -6), (66, -4), (94, -1)], [8, 5, 1.5])
    # 천장으로 올라가는 굵은 목
    vein([(0, -100), (-5, -150), (2, -190), (-2, -216)], [21 + beat, 15 + beat * 1.5, 17, 25], MEAT)
    for k, (a, b, n) in enumerate(((-13, -22, 8), (11, 24, 7), (3, 8, 5))):  # 목을 감은 줄기
        vein([(a, -92), (a * 1.2 + (4 if k % 2 else -3), -130), (a * 0.7, -166), (b, -214)], [n, n * 0.6, n * 0.6, n * 0.8], CORD)
    # 몸통 덩어리. 뒤에서 앞으로
    lobes = [(-34, -58, 30, 36, DARK), (36, -56, 30, 34, DARK), (-4, -92, 32, 26, MEAT), (-48, -24, 26, 25, MEAT), (50, -22, 24, 23, MEAT), (0, -44, 38, 42, MEAT), (-22, -12, 26, 13, MEAT), (26, -11, 27, 12, MEAT)]
    spots = []
    for k, (x, y, w, h, q) in enumerate(lobes):
        g = 1 + 0.035 * beat * (1 if k % 2 else 0.6)
        pts = [(x + math.cos(a / 9 * math.tau) * w * g * r.uniform(0.86, 1.08), min(-0.5, y + math.sin(a / 9 * math.tau) * h * g * r.uniform(0.88, 1.06))) for a in range(9)]
        # 불룩한 혹과 처진 주름으로 덩어리마다 굴곡을 준다
        q2 = random.Random(50 + k)
        bumps = [(x + math.cos(a) * w * d, y + math.sin(a) * h * d, q2.uniform(6, 13), q2.uniform(3, 7)) for a, d in ((q2.random() * math.tau, q2.uniform(0.15, 0.8)) for _ in range(int(w * 0.55)))]
        m = c.part(ring(pts), q, 0.34, 2, forms=bumps, lump=4.0, round_=20.0)
        for _ in range(int(w * 0.14)):  # 살결: 짧은 주름과 젖은 점
            a, d = r.random() * math.tau, r.random() ** 0.6 * 0.8
            u, v = x + math.cos(a) * w * d, y + math.sin(a) * h * d
            c.line(curve([(u, v), (u + r.uniform(3, 6), v + r.uniform(-1, 2)), (u + r.uniform(7, 10), v + r.uniform(1, 5))], 3), q.shade, on=m)
            if r.random() < 0.5:
                c.dots([(u + 2, v - 2), (u + 3, v - 2)], q.light, on=m)
        spots.append(m)
    body = np.logical_or.reduce(spots)
    for _ in range(13):  # 핏줄
        x, y = r.uniform(-52, 52), r.uniform(-94, -20)
        p = [(x, y)]
        for _ in range(8):
            p.append((p[-1][0] + r.uniform(-3.4, 3.4), p[-1][1] + r.uniform(0.5, 4)))
        c.line(p, "#8c3844" if r.random() < 0.5 else "#28101c", on=body)
    # 반쯤 삼켜진 사람: 팔 셋, 얼굴 둘
    lift = wave(t, 0.8)
    for pts, w in (([(-36, -76), (-50, -84), (-61, -78 + lift), (-60, -64 + lift * 1.6), (-58, -57 + lift * 2)], [5.4, 4.6, 3.6, 2.9, 2.2]),
                   ([(40, -44), (54, -50), (66, -58 - lift * 0.6), (64, -72 - lift * 1.4), (62, -81 - lift * 1.8)], [5.8, 4.8, 3.9, 3.0, 2.2]),
                   ([(20, -106), (31, -112), (40, -106), (39, -94 + lift), (37, -87 + lift * 1.4)], [4.6, 4, 3.2, 2.5, 1.9])):
        m = c.part(tube(pts, w, cap=True), ASH, 0.4, 1)
        (ux, uy), (vx, vy) = pts[0], pts[1]
        c.part(ring([(ux + math.cos(q) * w[0] * 1.5 + (vx - ux) * 0.2, uy + math.sin(q) * w[0] * 1.3 + (vy - uy) * 0.2) for q in np.arange(6) * math.tau / 6]), MEAT, 0.3, 1)  # 살이 덮은 뿌리
        c.line([pts[2], ((pts[2][0] + pts[3][0]) / 2 + 1, (pts[2][1] + pts[3][1]) / 2)], ASH.shade, on=m)
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        a = math.atan2(by - ay, bx - ax)
        c.part(ring([(bx + math.cos(a + q) * n, by + math.sin(a + q) * n) for q, n in ((-1.9, 2.4), (-0.7, 4.2), (0, 4.6), (0.7, 4.2), (1.9, 2.4))], 3), ASH, 0.3, 0)
        for j, q in enumerate((-0.75, -0.25, 0.22, 0.7)):  # 휘어 움켜쥐는 손가락
            n = (8, 10, 10, 8)[j]
            k1 = (bx + math.cos(a + q) * n * 0.62, by + math.sin(a + q) * n * 0.62)
            k2 = (k1[0] + math.cos(a + q * 0.2 + lift * 0.12) * n * 0.45, k1[1] + math.sin(a + q * 0.2 + lift * 0.12) * n * 0.45)
            c.line([(bx + math.cos(a + q) * 3, by + math.sin(a + q) * 3), k1, k2], ASH.light if j % 2 else ASH.base)
            c.dots([k1], ASH.shade)
    for x, y, a, z in ((-13, -74, -0.3, 1.15), (29, -29, 0.5, 1.0)):
        ca, sa = math.cos(a), math.sin(a)
        R = lambda p: (x + (p[0] * ca - p[1] * sa) * z, y + (p[0] * sa + p[1] * ca) * z)
        c.part([R(p) for p in ring([(-10, -4), (-6, -12), (5, -12), (10, -4), (8, 6), (3, 13), (-4, 13), (-9, 5)])], DARK, 0.3, 1)
        f = c.part([R(p) for p in ring([(-7, -4), (-4, -9), (4, -9), (7, -4), (6, 4), (2.6, 10.6), (-2.6, 10.6), (-6, 4)])], ASH, 0.32, 1)
        for u in (-1, 1):
            c.fill([R(p) for p in ring([(u * 3.1 - 2.2, -1), (u * 3.1, -3), (u * 3.1 + 2.2, -1), (u * 3.1, 1.8)])], "#120a0c", on=f)
            c.line([R((u * 4, 2)), R((u * 3.4, 6))], ASH.shade, on=f)
        o = 9 + beat * 1.4
        c.fill([R(p) for p in ring([(-2.4, 4.2), (0, 3), (2.4, 4.2), (2, o), (-2, o)])], "#12070a", on=f)
        c.line([R((-1.4, 4.2)), R((1.4, 4.2))], BONE.light, on=f)
        for q in (-8, -3, 3, 8):  # 얼굴을 덮은 살 가닥
            c.line([R((q, -11)), R((q * 0.8, -6)), R((q * 0.9, -2 if abs(q) > 5 else -5))], MEAT.base, 2, on=f)
    # 빛나는 주머니. 안에 무언가 웅크리고 있다
    for k, (x, y, n) in enumerate(SACS):
        n *= 1 + 0.07 * (beat if k % 2 == 0 else 0.6 * beat)
        c.part(ring([(x + math.cos(a / 8 * math.tau) * (n + 2.6), y + math.sin(a / 8 * math.tau) * (n * 1.12 + 2.6)) for a in range(8)]), DARK, 0.3, 1)
        m = c.part(ring([(x + math.cos(a / 8 * math.tau) * n, y + math.sin(a / 8 * math.tau) * n * 1.12) for a in range(8)]), SAC, 0.4, 1)
        c.fill(ring([(x - n * 0.5, y - n * 0.6), (x + n * 0.1, y - n * 0.75), (x + n * 0.4, y - n * 0.2), (x - n * 0.2, y)]), SAC.light, on=m)
        if n > 7:  # 웅크린 그림자
            c.fill(ring([(x - n * 0.3, y - n * 0.35), (x + n * 0.25, y - n * 0.45), (x + n * 0.55, y + n * 0.1), (x + n * 0.3, y + n * 0.65), (x - n * 0.25, y + n * 0.6), (x, y + n * 0.1)]), "#4a1610", on=m)
        for q in (-0.6, 0.2, 0.8):
            c.line(curve([(x + n * q, y - n * 1.1), (x + n * (q * 1.3 + 0.1), y), (x + n * q * 0.7, y + n * 1.1)], 4), "#6c2418", on=m)
        c.dots([(x - n * 0.5, y - n * 0.6), (x - n * 0.5 + 1, y - n * 0.6), (x - n * 0.62, y - n * 0.4)], "#fce0a0", on=m)
    for k in range(9):  # 늘어진 진액
        x = -58 + k * 14 + r.uniform(-3, 3)
        y = -r.uniform(26, 90)
        c.line([(x, y), (x, y + 5 + r.random() * 7 + s)], "#a8584c")
    return glowing(c.image("#0a0508"), beat)


def glowing(im, beat):
    """주머니에서 새는 빛으로 밝힌다. 빛에서 먼 살은 어둠에 묻히고, 살결은 얼룩덜룩하다"""
    a = np.array(im).astype(float)
    yy, xx = np.mgrid[0:FH, 0:FW]
    rgb_ = a[..., :3]
    sac = (rgb_[..., 0] > 165) & (rgb_[..., 2] < 110)
    v = np.full((FH, FW), 0.46) + 0.2 * np.clip((60 - yy) / 60, 0, 1)
    v += 0.16 * np.clip(1 - xx / 60, 0, 1) + 0.12 * np.clip((xx - 150) / 46, 0, 1)
    for x, y, n in SACS:
        d = np.hypot(xx - FW // 2 - x, yy - FH + 4 - y)
        v += (0.62 + 0.16 * beat) * np.clip(1 - d / (n * 3.6), 0, 1) ** 1.2
    v *= 0.8 + 0.4 * blotch(xx, yy, 7, 5) * 0.6 + 0.4 * blotch(xx, yy, 3, 6) * 0.4
    v = np.floor(np.clip(v, 0, 1.25) * 10 + ((xx + yy) % 2) * 0.5) / 10
    v[sac] = 1.0 + 0.1 * beat
    warm = np.clip(v - 0.62, 0, 0.6)[..., None] * np.array([26, 16, 4.0])
    a[..., :3] = rgb_ * v[..., None] + warm * ~sac[..., None]
    wet = (noise(xx // 2, yy, 31) > 0.988) & (a[..., 3] > 0) & (v > 0.7) & ~sac  # 젖은 윤기
    a[wet, :3] = a[wet, :3] * 0.5 + np.array([150, 96, 80.0])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def build():
    out = Image.new("RGBA", (max(CW * SWAY * 3, FW * SWAY), CH * 3 + FH))
    for j, f in enumerate(BEINGS):
        for e in range(3):
            for k in range(SWAY):
                out.paste(sunk(f(k / SWAY, e)), ((e * SWAY + k) * CW, j * CH))
    for k in range(SWAY):
        out.paste(meat(k / SWAY), (k * FW, CH * 3))
    out.save(ART / "lab_live.png")
    return out


if __name__ == "__main__":
    o = build()
    p = Image.new("RGBA", (CW * 9 + FW, FH), "#14444a")
    for j in range(3):
        for e in range(3):
            p.alpha_composite(o.crop(((e * 8 + e * 2) * CW, j * CH, (e * 8 + e * 2 + 1) * CW, j * CH + CH)), ((j * 3 + e) * CW, 40))
    p.paste("#20242c", (CW * 9, 0, *p.size))
    p.alpha_composite(o.crop((FW * 2, CH * 3, FW * 3, CH * 3 + FH)), (CW * 9, 0))
    p.resize((p.size[0] * 2, p.size[1] * 2), 0).save("/tmp/be.png")
