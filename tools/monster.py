"""30일 보스의 마지막 모습: 네 다리로 기는 살덩어리에서 의사의 길게 늘어난 윗몸이 솟았다. gen_sprites.py 가 부른다.

먼저 보이는 것부터: 창백한 의사의 얼굴과 뼈 칼날, 갈라지는 가슴 입, 나머지(먼 팔, 등에서 뻗은 팔)는 어둡게 누른다.
색은 창백한 살, 검붉은 근육, 더러운 흰 가운 세 갈래뿐이다."""
import math

import numpy as np

from apes import joint, lerp
from flat import Ink, curve, ring, tube
from giants import BONE, HOLE, STEEL, Plate, dye, polar, side_of
from hands import profile
from sculpt import Skin

SIZE, FOOT = (320, 214), (142, 208)
PALE = dye("#8b8f76", False, "skin", 3)
PALE2 = dye("#7f836e", True, "skin", 5)
RAW = dye("#7c282c", False, "raw", 7)
RAW2 = dye("#7c282c", True, "raw", 9)
COAT = dye("#aeab9c", False, "wear", 11)
COAT2 = dye("#a8a598", True, "wear", 12)
SLACK = dye("#4a535c", False, "wear", 13, "#8b8f76")
SLACK2 = dye("#4a535c", True, "wear", 14, "#8b8f76")
HAIR = dye("#a9a9ac", False, "plain", 4)
GUT = Ink("#36101a", "#74303a", "#a4545c", "#c98480")
GUT_RAMP = np.array([[54, 16, 26], [104, 42, 52], [152, 74, 82], [190, 112, 114], [220, 160, 152]], float)
OSSA = Skin([[70, 58, 50], [122, 106, 84], [176, 160, 128], [214, 200, 166], [240, 232, 206]], None, 21, 0.5)
OSSA2 = Skin(OSSA.ramp * 0.6, None, 22, 0.4)

REST = dict(
    hip=(4.0, -47.0), rear=(-46.0, -41.0),  # 윗몸이 솟는 자리, 살덩어리의 뒤
    feet=[(20.0, 0.0), (34.0, 0.0), (-62.0, 0.0), (-44.0, 0.0)],  # 앞 가까운, 앞 먼, 뒤 가까운, 뒤 먼
    lean=0.3, nod=0.35, maw=0.0, jaw=0.25,
    blade=(-0.25, 1.15, 1.05),  # 위팔, 아래팔, 칼날 각도
    reach=(0.95, 1.35, 0.45),  # 먼 팔: 위팔, 아래팔, 손가락 굽힘
    beat=0.0)


def spike(c, a, b, r, ink=OSSA, bend=0.0):
    d = math.atan2(b[0] - a[0], b[1] - a[1]) + math.pi / 2
    m = polar(lerp(a, b, 0.55), d, bend)
    c.part(tube([a, m, b], [r, r * 0.72, 0.3], 6), ink)


def leg(c, hip, foot, near, front, torn):
    """늘어나 꺾인 사람 다리. 무릎이 몸보다 위로 솟는다"""
    skin = PALE if near else PALE2
    lift = -foot[1]
    ankle = (foot[0] - 2.5, foot[1] - 5.0)
    knee, ankle = joint(hip, ankle, 33, 40, -1 if front else 1)
    way = 1 if front else -1
    # 사람 발: 뒤꿈치, 발등, 발가락
    x, y = ankle
    tilt = min(0.7, lift * 0.06)

    def f(u, v):
        return (x + u * math.cos(tilt) - v * math.sin(tilt), y + u * math.sin(tilt) + v * math.cos(tilt))
    for k in (2, 1, 0):
        c.part(ring([f(9.5 - k * 2.2, 1.6 - k * 0.4), f(13.2 - k * 2.2, 2.2 - k * 0.4), f(13.6 - k * 2.2, 4.4), f(9.5 - k * 2.2, 4.6)], 3), skin)
        c.dots([f(13.0 - k * 2.2, 2.8)], "#d8ccac" if near else "#8a8270")
    c.part(ring([f(-3.4, -2), f(-4.6, 2.4), f(-3.4, 4.8), f(4, 4.8), f(11, 4.7), f(10.6, 1.8), f(4.4, -2.2), f(0, -3.4)], 4), skin)
    t = c.part(tube([hip, lerp(hip, knee, 0.45), knee, lerp(knee, ankle, 0.28), lerp(knee, ankle, 0.72), ankle], [10.5, 8.6, 5.6, (5.8, 4.8), 3.4, 3.2], 7, True), skin,
               forms=[(knee[0] + way * 1.5, knee[1] - 1, 4.5, 2.2), (*lerp(hip, knee, 0.4), 8, 2.0)], lump=0.8)
    if torn:  # 넓적다리에 남은 바지
        cloth = SLACK if near else SLACK2
        k0, k1 = 0.62, 0.84
        a, b = lerp(hip, knee, -0.05), lerp(hip, knee, k0)
        o = c.part(tube([a, lerp(hip, knee, 0.4), b], [11.2, 9.4, 7.8], 6, True), cloth)
        d = math.atan2(knee[0] - hip[0], knee[1] - hip[1])
        for i in range(5):  # 찢긴 끝단
            q = polar(b, d + math.pi / 2, -6.4 + i * 3.2)
            c.part([polar(q, d + math.pi / 2, -2), polar(q, d, 3.5 + 3 * (i % 2)), polar(q, d + math.pi / 2, 2), polar(q, d, -3)], cloth, rim=False)
    else:  # 종아리 가죽이 벗겨져 정강이뼈가 보인다
        ink = RAW if near else RAW2
        c.part(tube([lerp(knee, ankle, 0.1), lerp(knee, ankle, 0.34), lerp(knee, ankle, 0.74)], [3.4, 4.2, 1.6], 6, True), ink)
        c.part(tube([lerp(knee, ankle, 0.2), lerp(knee, ankle, 0.66)], [1.3, 1.1], 3), OSSA if near else OSSA2)
    if near:
        c.bits(None, t, [(*lerp(knee, ankle, 0.86), 2)])
    return knee


def victim(c, o, a, b, long, ink, sway):
    """살덩어리에서 뻗은 희생자의 팔"""
    a += sway
    b += sway * 1.8
    e = polar(o, a, long)
    w = polar(e, b, long * 0.9)
    for kind, poly in profile(w, b, 4.2, 0.35, 0.5, 3, 0.4):
        c.part(poly, OSSA2 if kind == "nail" else ink)
    c.part(tube([o, lerp(o, e, 0.5), e, lerp(e, w, 0.4), w], [3.8, 3.2, 2.6, 2.7, 1.8], 6), ink)


def syringe(c, o, a, long, tint):
    """등에 꽂힌 채 부러진 주사관"""
    e = polar(o, a, long)
    c.part(tube([o, lerp(o, e, 0.3)], [0.8, 0.8], 2), STEEL)
    m = c.part(tube([lerp(o, e, 0.28), lerp(o, e, 0.86)], [2.6, 2.6], 3), Skin([[52, 62, 66], [92, 108, 110], [138, 156, 154], [184, 200, 194], [226, 236, 228]], None, 3, 0.2))
    c.fill(tube([lerp(o, e, 0.32), lerp(o, e, 0.62)], [1.4, 1.4], 3), tint, m)
    c.part(tube([lerp(o, e, 0.86), e], [0.9, 0.9], 2), STEEL)
    n = a + math.pi / 2
    c.part(tube([polar(e, n, -2.6), polar(e, n, 2.6)], [0.9, 0.9], 2), STEEL)


def draw(q):
    """한 장. q는 REST 와 같은 값들. 돌려주는 것: 그림, [머리, 몸통, 다리] 네모"""
    c = Plate(*SIZE, *FOOT)
    hip, rear, lean, beat = q["hip"], q["rear"], q["lean"], q["beat"]
    maw = q["maw"]
    long = 62.0
    # 등이 굽은 윗몸의 뼈대
    neck = polar(hip, math.pi - lean, long)
    bow = polar(lerp(hip, neck, 0.62), math.pi - lean + math.pi / 2, -5.0)
    spine = curve([hip, lerp(lerp(hip, neck, 0.3), bow, 0.3), bow, neck], 8)

    def on(k, f):
        """허리에서 목까지 k, 배 쪽으로 f"""
        t = max(0.0, min(1.0, k)) * (len(spine) - 1)
        i = min(int(t), len(spine) - 2)
        a, b = spine[i], spine[i + 1]
        d = max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1]))
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        x, y = lerp(a, b, t - i)
        over_ = (k - max(0.0, min(1.0, k))) * long
        return (x + ux * over_ - uy * f, y + uy * over_ + ux * f)
    sh = on(0.86, 0)
    feet = q["feet"]
    mid = lerp(rear, hip, 0.5)

    def far_arm():
        a, b, curl = q["reach"]
        s = (sh[0] + 5, sh[1] + 1)
        e = polar(s, a, 31)
        w = polar(e, b, 35)
        for kind, poly in profile(w, b, 7.6, curl, 1.7, 3, 0.5):
            c.part(poly, OSSA2 if kind == "nail" else PALE2)
        spike(c, polar(e, a, -2), polar(polar(e, a - 0.5, 4), a - 1.0, 9), 2.2, OSSA2)
        t = c.part(tube([s, lerp(s, e, 0.45), e, lerp(e, w, 0.3), lerp(e, w, 0.75), w], [6.0, 5.4, 3.8, 4.8, 3.4, 2.9], 7, True), PALE2, lump=0.6)
        c.part(tube([lerp(e, w, 0.08), lerp(e, w, 0.36), lerp(e, w, 0.8)], [2.4, 3.4, 1.4], 5, True), RAW2)
        c.part(tube([polar(s, a, -3), s, lerp(s, e, 0.55)], [6.6, 7.2, 6.2], 5, True), COAT2)
        for i in range(3):
            p = polar(lerp(s, e, 0.52), a + math.pi / 2, -4.5 + i * 4.5)
            c.part([polar(p, a + math.pi / 2, -2.4), polar(p, a, 6 + 3 * (i % 2)), polar(p, a + math.pi / 2, 2.4), polar(p, a, -3)], COAT2, rim=False)

    far_arm()
    # 등에서 뻗은 팔들과 뒤쪽 다리
    for k, (t, a, b, l) in enumerate(((0.18, -2.5, -1.7, 15), (0.42, -3.0, -3.7, 17), (0.68, 2.95, 2.1, 14))):
        o = lerp(rear, hip, t)
        victim(c, (o[0], o[1] - 11), a, b, l, PALE2 if k != 1 else dye("#6e7a6c", True, "small", 6), 0.16 * math.sin(beat + k * 2.1))
    leg(c, (rear[0] + 6, rear[1] + 3), feet[3], False, False, True)
    leg(c, (hip[0] + 2, hip[1] + 6), feet[1], False, True, False)
    # 배 밑으로 늘어진 창자
    path = []
    for i, (t, l) in enumerate(((0.2, 0), (0.3, 13), (0.42, 3), (0.54, 19), (0.66, 5), (0.76, 12), (0.88, 0))):
        x, y = lerp(rear, hip, t)
        path.append((x + 2.0 * math.sin(beat + i * 0.9) * (l > 4), y + 14 + l + 0.8 * math.sin(beat + i)))
    for off, w in (((3, -4), 2.6), ((0, 0), 3.0)):  # 한 줄로 이어져 고리처럼 늘어졌다
        g = Skin(GUT_RAMP * (0.62 if off[0] else 1.0), lambda u, v, s: [((u + 0.6) % 4.6 < 1.0, None, -1.3)], 7)
        c.part(tube([(x + off[0], y + off[1]) for x, y in path], [w] * len(path), 8, True), g)
    # 살덩어리 하반신: 울퉁불퉁한 한 덩어리
    bx, by = rear
    hx, hy = hip
    puff = 1.0 * math.sin(beat)
    mass = c.part(ring([(hx + 11, hy - 1), (hx + 6, hy - 11), (hx - 6, hy - 14), (mid[0] + 4, mid[1] - 15 - puff), (mid[0] - 10, mid[1] - 18 - puff), (bx - 2, by - 17), (bx - 14, by - 9), (bx - 18, by + 3), (bx - 11, by + 14),
                        (bx + 4, by + 15), (mid[0] - 4, mid[1] + 15 + puff), (mid[0] + 10, mid[1] + 14 + puff), (hx, hy + 13), (hx + 10, hy + 8)], 5), PALE, lump=3.4, round_=15.0,
                  forms=[(bx - 4, by - 4, 13, 6), (mid[0] - 2, mid[1] - 5, 11, 5), (hx - 6, hy, 11, 5), (mid[0] + 9, mid[1] + 7, 8, 3)])
    # 가죽이 갈라져 속의 근육이 드러난 넓은 자리, 그 안에 파묻힌 얼굴
    o = c.part(ring([(mid[0] - 18, mid[1] - 9), (mid[0] - 6, mid[1] - 11), (mid[0] + 4, mid[1] - 6), (mid[0] + 12, mid[1] - 7), (mid[0] + 9, mid[1] + 2), (mid[0] + 2, mid[1] + 7), (mid[0] - 9, mid[1] + 5), (mid[0] - 19, mid[1] + 1)], 4), RAW)
    for k in range(4):  # 살 속의 갈비뼈
        x = mid[0] - 13 + k * 6.0
        c.part(tube([(x - 1, mid[1] - 8), (x + 2, mid[1] - 2), (x, mid[1] + 4)], [1.1, 1.4, 0.8], 5), OSSA, rim=True)
    c.bits(None, mass, [(bx - 9, by + 2, 4), (hx - 1, hy + 7, 3), (bx + 2, by + 9, 3)])
    for k in range(4):  # 엉덩이까지 이어지는 등뼈
        t = 0.02 + k * 0.17
        x, y = lerp(rear, hip, t)
        spike(c, (x, y - 14 - puff), (x - 8, y - 25 - puff + k), 2.4)
    # 등뼈 가시와 주사관
    for k in range(6):
        t = 0.1 + k * 0.155
        spike(c, on(t, -4 - 4 * math.sin(t * 3)), on(t - 0.12, -19 - 3 * math.sin(t * 3.1)), 2.1, OSSA, -1.4)
    a = math.pi - lean
    for t, d, l, tint in ((0.92, -1.05, 21, "#7a1a2a"), (0.72, -1.3, 23, "#6a5a2a"), (0.5, -1.5, 19, "#7a1a2a")):
        syringe(c, on(t, -7), -(math.pi - lean) - d - 1.0, l, tint)
    leg(c, (rear[0] + 1, rear[1] + 5), feet[2], True, False, False)
    leg(c, (hip[0] + 1, hip[1] + 7), feet[0], True, True, True)
    # 윗몸: 깡마르고 가죽이 벗겨졌다
    grow = maw * 3.0
    trunk = c.part(ring([on(-0.1, -7), on(0.12, -6), on(0.36, -6.5), on(0.62, -9.5), on(0.86, -10), on(1.02, -6), on(1.06, 2), on(0.98, 8 + grow), on(0.8, 12 + grow), on(0.6, 11 + grow), on(0.44, 7.5 + grow * 0.6), on(0.3, 5), on(0.1, 6), on(-0.1, 9)], 5), RAW)
    c.part(ring([on(-0.14, -8), on(0.04, -7), on(0.14, 0), on(0.06, 8), on(-0.12, 12)], 4), PALE, rim=False)
    for t in (0.16, 0.25, 0.34):  # 배의 등뼈가 비친다
        c.crease([on(t, -4), on(t + 0.02, 1), on(t, 5)], trunk, 1.3)
    chest(c, on, maw, trunk)
    coat(c, on, q)
    head(c, on, q)
    blade(c, on, q)
    im = c.image("#0d0a10")
    im.paste((0, 0, 0, 0), (0, FOOT[1] + 1, SIZE[0], SIZE[1]))  # 땅 밑은 자른다
    sk = skull(on, q)
    hits = [(sk[0] - 9, sk[1] - 11, sk[0] + 11, sk[1] + 11), (min(on(0.3, -9)[0], on(0.9, -10)[0]), sk[1] + 11, max(on(0.8, 13)[0], hip[0] + 10), hip[1] + 6), (rear[0] - 18, min(hip[1], rear[1]) - 12, max(feet[0][0], hip[0]) + 6, 0)]
    return im, hits


def chest(c, on, maw, trunk):
    """세로로 갈라진 가슴. 닫히면 갈비뼈가 맞물린 이음매이고, 벌리면 갈비뼈가 이빨이 된 입이다"""
    g = maw
    hole = ring([on(0.96, 2 + g), on(0.92, 8 + 9 * g), on(0.7, 11 + 13 * g), on(0.48, 9 + 9 * g), on(0.4, 4 + 2 * g), on(0.5, 0 - 3 * g), on(0.7, 0 - 5 * g), on(0.88, -1 - 3 * g)], 5)
    o = c.part(hole, HOLE)
    if g > 0.15:  # 목구멍과 혀처럼 늘어진 살
        c.part(ring([on(0.8, 1 - 2 * g), on(0.72, 5), on(0.6, 4), on(0.56, 0), on(0.66, -2 * g)], 4), RAW2)
        c.part(tube([on(0.62, 1), on(0.56, 7 + 5 * g), on(0.44, 12 + 9 * g), on(0.34, 11 + 12 * g)], [3.0, 2.6, 2.0, 0.6], 6, True), GUT)
    n = 5
    for k in range(n):
        t = 0.5 + k * 0.1
        far = 0.6 + 0.4 * math.sin((k + 0.6) / n * math.pi)
        # 먼 쪽 갈비: 앞으로 벌어져 위를 향한 이빨
        if g > 0.15:
            spike(c, on(t + 0.02 * (k - 2) * g, 8 + 8 * g * far), on(t + 0.04 * (k - 2) * g, 13 + 15 * g * far), 2.6, OSSA, 2.0 if k > 2 else -2.0)
        # 가까운 쪽 갈비: 등에서 휘어 나와 닫히면 가슴을 덮고, 벌리면 입가에 늘어선 이빨로 짧게 들린다
        a, b = on(t + 0.03, -7 + 0.4 * abs(k - 2)), on(t + 0.02 + 0.02 * g, 1 - 5 * g)
        m = on(t - 0.01 + 0.03 * (k - 2) * g, 7 - 7 * g)
        e = on(t - 0.05 + 0.05 * g + 0.05 * (k - 2) * g, 10.5 * far + 2 - 4.5 * g)
        c.part(tube([a, b, m, e], [1.3, 1.9, 1.7, 0.4], 6), OSSA)
    if g <= 0.15:
        c.bits(on, trunk, [(0.4, 5, 3)])
    # 갈라진 살의 말린 가장자리
    lip = [on(0.97, 0), on(0.99, 5 + 5 * g), on(0.93, 9 + 8 * g), on(0.94, 5 + 4 * g)]
    c.part(lip, PALE)


def coat(c, on, q):
    """찢긴 채 등에 걸린 의사 가운. 깃과 어깨가 남고 자락은 살덩어리 위로 흘러내린다"""
    s = 2.0 * math.sin(q["beat"] + 0.6)
    x, y = q["hip"]
    g = c.part([on(1.08, 1), on(1.06, -6), on(0.9, -12), on(0.66, -12.5), on(0.42, -10), on(0.2, -9.5), (x - 14, y - 12), (x - 23, y - 9 + s * 0.4), (x - 30 + s, y - 1), (x - 25 + s, y + 1), (x - 26 + s, y + 9), (x - 19 + s, y + 4), (x - 16, y + 13), (x - 11, y + 4),
                (x - 7, y + 8), (x - 5, y - 3), on(0.12, -3), on(0.24, -5), on(0.3, -2), on(0.42, -5), on(0.5, -2), on(0.6, -6), on(0.74, -4), on(0.86, -2), on(0.96, 5), on(1.06, 5)], COAT, round_=9.0)
    for pts in (((0.96, -9), (0.7, -8), (0.5, -9)), ((0.4, -8), (0.2, -7), (0.06, -10))):
        c.crease(curve([on(*p) for p in pts], 5), g, 1.4)
    c.crease(curve([(x - 11, y - 8), (x - 17, y), (x - 17, y + 7)], 5), g, 1.4)
    c.crease(curve([(x - 15, y - 9), (x - 22, y - 3), (x - 25, y + 3)], 5), g, 1.2)
    c.bits(on, g, [(0.8, -8, 4), (0.36, -7, 3)])
    c.bits(None, g, [(x - 20, y - 1, 4)])
    # 깃
    c.part([on(1.1, -3), on(1.12, 5), on(0.98, 9), on(0.9, 5), on(1.0, 1)], COAT)
    # 목에 걸린 청진기
    t = curve([on(1.08, 5), on(0.96, 10), on(0.8, 10.5), on(0.66, 7)], 6)
    c.part(tube(t, [0.8] * len(t), 1), Ink("#0c0c10", "#1a1b20", "#2c2e36", "#4c505c"))
    p = t[-1]
    c.part(ring([(p[0] - 2, p[1]), (p[0], p[1] - 2), (p[0] + 2, p[1]), (p[0], p[1] + 2)], 3), STEEL)


def skull(on, q):
    n = on(1.0, 0)
    return polar(on(1.12, 1), math.pi - q["lean"] - q["nod"] - 0.3, 14)


def head(c, on, q):
    x, y = skull(on, q)
    t = q["lean"] * 0.3 + q["nod"] * 0.5 - 0.15
    k = 1.32
    ct, st = math.cos(t), math.sin(t)
    j = 6.0 * q["jaw"]

    def h(u, v):
        return (x + (u * ct - v * st) * k, y + (u * st + v * ct) * k)

    def hh(*pts):
        return [h(*p) for p in pts]
    # 늘어난 목: 힘줄 세 가닥
    n = c.part(tube([on(0.94, 0), on(1.08, 1.5), h(-2.5, 4)], [7.0, 4.8, 4.0], 6), RAW)
    for f in (-1.6, 1.2):
        c.crease([on(0.98, f * 1.4), on(1.1, f + 1), h(-2.5 + f, 4)], n, 1.6)
    # 아래턱: 가죽이 벗겨진 뼈
    c.fill(hh((-1, 2.6), (7, 3), (6.6, 5 + j), (0, 6 + j)), "#26060c")
    jawbone = c.part(ring(hh((-4.4, 2), (-2.6, 2.4), (-0.6, 6.0 + j * 0.8), (3, 6.6 + j), (6.6, 5.8 + j), (7.4, 7.0 + j), (5.8, 9.2 + j), (1, 9.4 + j), (-2.8, 7.4 + j * 0.7)), 3), OSSA)
    for i in range(5):
        c.part(hh((1.2 + i * 1.25, 6.8 + j), (1.7 + i * 1.25, 4.4 + j - (1.2 if i in (1, 4) else 0)), (2.3 + i * 1.25, 6.8 + j)), OSSA, rim=False)
    # 머리통: 뒤는 의사의 살가죽과 잿빛 머리, 앞은 벗겨진 뼈
    f = c.part(ring(hh((-7.6, 0), (-7.2, -5.4), (-3.4, -8.8), (1.6, -8.8), (5.6, -6.4), (6.6, -2.8), (8.0, 0.4), (6.8, 1.6), (6.8, 3.6), (1.6, 4.2), (-1.4, 3.4), (-4, 4.6), (-6.8, 3.4)), 4), PALE)
    c.part(ring(hh((1.4, -8.2), (5.4, -6.4), (6.6, -2.8), (7.0, -0.4), (6.0, 0.6), (6.6, 3.4), (1.4, 4.0), (-1.2, 2.8), (0.6, 0.6), (0.0, -2.6), (1.6, -5.0)), 3), OSSA)  # 드러난 뼈
    c.crease(hh((1.4, -8.0), (1.4, -5.0), (0.0, -2.6), (0.6, 0.6), (-1.2, 2.8)), f, 2.2, 0.0)
    for i in range(5):  # 윗니
        c.part(hh((0.8 + i * 1.25, 3.0), (1.4 + i * 1.25, 5.4 + (1.6 if i in (1, 4) else 0)), (2.0 + i * 1.25, 3.0)), OSSA, rim=False)
    c.fill(hh((6.4, -0.6), (7.6, 0.6), (6.8, 1.6), (5.8, 0.8)), "#26080e", f)  # 코 구멍
    # 깊은 눈구멍 속 붉은 눈과 깨진 안경
    c.fill(ring(hh((1.6, -3.2), (3.4, -4.2), (5.4, -3.4), (5.6, -1.4), (3.8, -0.4), (1.8, -1.2)), 3), "#14060c", f)
    c.dots(hh((3.4, -2.4), (4.2, -2.4), (3.4, -1.8)), "#e02a1c")
    c.dots(hh((4.2, -2.4)), "#ffd0a0")
    rimmed = ring(hh((0.8, -2.2), (3.4, -5.0), (6.4, -2.4), (3.6, 0.6)), 4)
    c.line(rimmed[:17], "#8a8f98", 1)
    c.line(hh((0.8, -2.4), (-4.4, -1.6)), "#6c717c", 1)  # 안경다리
    c.dots(hh((5.4, -3.6), (4.6, -4.2)), "#e8f0f0")
    # 귀와 뺨의 근육
    c.part(ring(hh((-5.4, -2), (-3.6, -2.2), (-3.4, 0.6), (-4.8, 1.8)), 3), PALE)
    c.part(tube(hh((-3.6, 2.6), (-1.6, 3.4), (-0.6, 5.6 + j * 0.6)), [1.6, 1.8, 1.0], 4), RAW)
    # 뒤로 넘긴 잿빛 머리, 뒤통수로 몇 가닥 흩어진다
    c.part(ring(hh((1.8, -8.6), (-1.6, -10.2), (-6.4, -8.4), (-9.0, -3.6), (-8.6, 1.4), (-7.0, 3.0), (-6.4, -0.6), (-4.4, -3.6), (-1.0, -5.0), (1.0, -6.6)), 3), HAIR)
    for a, b in (((-8.4, 0), (-10.8, 4)), ((-7.8, 2), (-9.2, 7)), ((-8.6, -3), (-11.6, 0))):
        c.fill(hh(a, b, (a[0] + 1.4, a[1] + 1)), HAIR.base)
    # 귀에 매달린 수술 마스크
    c.fill(hh((-4.4, 1.6), (-3.8, 1.8), (-3.4, 6), (-4.2, 6)), "#6a8f8a")
    c.part(hh((-5.2, 5.6), (-1.8, 6.4), (-1.6, 10), (-3.6, 11.6), (-5.8, 10)), dye("#7fa8a2", False, "wear", 4))


def blade(c, on, q):
    """가까운 팔: 손 대신 아래팔뼈가 자라 휜 칼날"""
    a, b, d = q["blade"]
    s = on(0.86, -5)
    e = polar(s, a, 27)
    w = polar(e, b, 21)
    n = d + math.pi / 2

    def at(f, v):
        # 끝으로 갈수록 안쪽으로 휜다
        t = d - 0.62 * (max(0.0, f) / 62.0) ** 1.6
        p = polar(w, d - 0.31 * (max(0.0, f) / 62.0) ** 1.6, f)
        return polar(p, t + math.pi / 2, v)
    # 칼날: 등은 두껍고 배는 날카롭다. 이가 빠졌다
    back = [at(-6, 4.5), at(6, 6.5), at(20, 6.5), at(36, 5.4), at(50, 3.2), at(64, 0)]
    edge = [at(52, -2.8), at(44, -4.6), at(42, -3.2), at(37, -6.0), at(29, -7.2), at(27, -5.4), at(22, -7.8), at(12, -7.6), at(2, -5.6), at(-6, -3.6)]
    m = c.part(curve(back, 5) + edge, OSSA, round_=5.0)
    c.crease(curve([at(-2, 1.5), at(16, 2.0), at(34, 1.4), at(54, 0.2)], 6), m, 1.3, 0.6)  # 피홈
    for f, v in ((44, -2), (33, -4), (14, -5)):  # 날에 밴 피
        c.wound(*at(f, v), 2.6, m, 1.2, int(f), 3, True)
    for f in (4, 11, 18):  # 등에 돋은 가시
        spike(c, at(f, 5.5), at(f - 5, 12.5 - f * 0.15), 1.8)
    t = c.part(tube([s, lerp(s, e, 0.45), e, lerp(e, w, 0.35), w, at(7, 0)], [7.0, 6.4, 4.8, 6.2, 5.2, 2.2], 7, True), RAW, forms=[(*lerp(s, e, 0.4), 6, 2), (*lerp(e, w, 0.4), 6, 2)])
    for k in range(3):  # 칼날을 움켜쥔 채 굳은 손가락 자국
        p = at(2 + k * 4.0, 3.4)
        c.part(tube([p, at(4 + k * 4.0, -1), at(3 + k * 4.0, -5)], [1.7, 1.6, 1.0], 4), PALE)
    # 어깨와 위팔에 남은 가운 소매
    g = c.part(tube([polar(s, a, -5), s, lerp(s, e, 0.45), lerp(s, e, 0.72)], [6.6, 8.0, 7.6, 7.0], 6, True), COAT)
    for i in range(5):
        p = polar(lerp(s, e, 0.7), a + math.pi / 2, -6 + i * 3.0)
        c.part([polar(p, a + math.pi / 2, -2.4), polar(p, a, 4.5 + 4 * (i % 2)), polar(p, a + math.pi / 2, 2.4), polar(p, a, -4)], COAT, rim=False)
    c.crease(curve([polar(polar(s, a, 2), a + 1.57, 5), polar(s, a, 8), polar(polar(s, a, 13), a + 1.57, -5)], 5), g, 1.3)
    c.bits(None, g, [(*polar(s, a, 6), 4)])


# --- 동작 ---------------------------------------------------------------------

SETS = {}


def blend(a, b, t):
    if isinstance(a, dict):
        return {k: blend(a[k], b[k], t) for k in a}
    if isinstance(a, (tuple, list)):
        return tuple(blend(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


def soft(t):
    return t * t * (3 - 2 * t)


def way(*keys):
    """[(언제, 자세), ...]를 부드럽게 잇는다"""
    def at(i):
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if i <= b:
                return blend(p, q, soft((i - a) / (b - a)))
        return keys[-1][1]
    return at


def P(base=None, **k):
    return {**(base or REST), **k}


def crawl(n, long, swing, lift, order, base, bob, sway):
    """네 발로 긴다. 디딘 발은 바닥에 붙어 같은 빠르기로 뒤로 밀린다"""
    out = []
    for i in range(n):
        t = i / n
        a = t * math.tau
        feet = []
        for (x, _), off in zip(base["feet"], order):
            u = (t + off) % 1.0
            if u < swing:
                k = u / swing
                feet.append((x - long / 2 + long * soft(k), -lift * math.sin(k * math.pi)))
            else:
                feet.append((x + long / 2 - long * (u - swing) / (1 - swing), 0.0))
        q = P(base, feet=feet, beat=a)
        dy, dz = bob * math.sin(a * 2), bob * math.sin(a * 2 + 1.9)
        q["hip"] = (base["hip"][0] + 1.4 * math.cos(a), base["hip"][1] + dy)
        q["rear"] = (base["rear"][0] + 1.4 * math.cos(a + 0.5), base["rear"][1] + dz)
        q["lean"] = base["lean"] + sway * math.sin(a * 2 + 0.7)
        q["nod"] = base["nod"] - sway * 1.4 * math.sin(a * 2 + 0.2)
        q["blade"] = tuple(v + sway * f * math.sin(a + e) for v, f, e in zip(base["blade"], (1.2, 1.8, 2.2), (0.0, -0.5, -0.9)))
        q["reach"] = (base["reach"][0] + sway * 1.4 * math.sin(a + 2.4), base["reach"][1] + sway * 2.2 * math.sin(a + 1.8), base["reach"][2] + 0.12 * math.sin(a))
        q["jaw"] = max(0.0, base["jaw"] + 0.12 * math.sin(a * 2))
        out.append(q)
    return out


def poses():
    out, sets = [], {"gaits": 1}

    def add(name, count, at):
        sets[name], sets[count[0]] = len(out), count[1]
        out.extend(at(i) if callable(at) else at[i] for i in range(count[1]))
    add("crawl4", ("walk", 24), crawl(24, 38, 0.34, 11, (0.0, 0.5, 0.75, 0.25), REST, 1.6, 0.05))
    sets.pop("crawl4")
    # 돌진: 몸을 낮추고 칼날을 뒤로 끌며 앞발, 뒷발을 번갈아 박찬다
    low = P(hip=(8.0, -41.0), rear=(-44.0, -44.0), lean=0.86, nod=-0.35, maw=0.55, jaw=0.9, blade=(-0.75, -0.55, -0.95), reach=(1.55, 1.75, 0.15), feet=[(22.0, 0.0), (38.0, 0.0), (-58.0, 0.0), (-42.0, 0.0)])
    add("run", ("step", 16), crawl(16, 58, 0.5, 17, (0.0, 0.14, 0.52, 0.66), low, 4.4, 0.07))
    crouch = P(hip=(-4.0, -38.0), rear=(-50.0, -36.0), lean=0.62, nod=-0.2, maw=0.15, jaw=0.9, blade=(-0.95, -0.7, -1.1), reach=(0.9, 1.0, 0.8))
    scrape = P(crouch, hip=(-7.0, -36.0), maw=0.4, feet=[(26.0, -9.0), (34.0, 0.0), (-62.0, 0.0), (-44.0, 0.0)])
    add("ready", ("readies", 12), way((0, REST), (4, crouch), (7, scrape), (9, crouch), (11, P(crouch, hip=(-9.0, -36.0), maw=0.5))))
    # 땅 울리기: 앞몸을 번쩍 들었다가 앞발과 칼날을 한꺼번에 박는다
    up = P(hip=(-8.0, -66.0), rear=(-44.0, -38.0), feet=[(22.0, -34.0), (32.0, -46.0), (-62.0, 0.0), (-40.0, 0.0)], lean=-0.12, nod=-0.35, maw=0.35, jaw=1.0, blade=(2.35, 2.75, 3.0), reach=(2.3, 2.7, 0.1))
    down = P(hip=(12.0, -35.0), rear=(-44.0, -45.0), feet=[(34.0, 0.0), (48.0, 0.0), (-62.0, 0.0), (-44.0, 0.0)], lean=0.72, nod=0.1, maw=0.2, jaw=0.7, blade=(0.95, 0.7, 0.75), reach=(1.0, 0.75, 0.9))
    add("raise", ("raises", 12), way((0, REST), (3, crouch), (9, up), (11, P(up, hip=(-9.0, -68.0), lean=-0.18))))
    add("smash", ("smashes", 12), way((0, blend(up, down, 0.4)), (1, blend(up, down, 0.85)), (2, down), (3, P(down, hip=(12.0, -32.0), rear=(-44.0, -49.0))), (5, P(down, hip=(12.0, -36.0))), (7, down), (11, REST)))
    # 가슴 입을 벌리고 운다
    gasp = P(hip=(2.0, -45.0), lean=0.55, nod=0.6, maw=0.0, jaw=0.0, blade=(0.0, 1.0, 0.8), reach=(0.5, 0.9, 1.0))
    roar = P(hip=(4.0, -51.0), lean=0.0, nod=-0.55, maw=1.0, jaw=1.15, blade=(-0.95, -1.75, -1.95), reach=(1.75, 2.35, 0.1))

    def shout(i):
        q = way((0, REST), (3, gasp), (7, roar), (17, roar))(min(i, 17))
        if i > 6:  # 울부짖는 동안 온몸이 떨린다
            w = math.sin(i * 2.4)
            q = P(q, lean=q["lean"] + 0.035 * w, nod=q["nod"] + 0.06 * w, maw=0.92 + 0.08 * w, beat=i * 1.2)
        return q
    add("roar", ("roars", 18), shout)
    # 가까이 붙으면: 칼날로 내려베기, 먼 손으로 할퀴기
    cock = P(hip=(-2.0, -48.0), lean=0.02, nod=0.1, jaw=0.8, blade=(2.5, 2.9, 3.5), reach=(0.6, 1.2, 0.6))
    slash = P(hip=(10.0, -42.0), lean=0.62, nod=0.0, jaw=1.0, maw=0.2, blade=(1.1, 1.15, 1.25), reach=(0.3, 0.8, 0.9))
    past = P(slash, hip=(11.0, -40.0), lean=0.7, blade=(0.35, 0.45, 0.2))
    add("slash", ("slashes", 14), way((0, REST), (4, cock), (6, slash), (7, past), (9, past), (13, REST)))
    pull = P(hip=(0.0, -48.0), lean=0.12, nod=0.2, jaw=0.6, blade=(-0.4, 1.0, 0.9), reach=(2.2, 2.9, 0.1))
    claw = P(hip=(9.0, -43.0), lean=0.55, nod=0.0, jaw=1.1, maw=0.45, blade=(-0.6, 0.7, 0.6), reach=(1.05, 1.0, 1.0))
    add("claw", ("claws", 14), way((0, REST), (4, pull), (7, claw), (9, P(claw, reach=(0.8, 0.7, 1.1))), (13, REST)))
    # 변신: 웅크린 몸에서 뼈와 살이 솟으며 일어선다
    egg = P(hip=(0.0, -20.0), rear=(-30.0, -17.0), lean=1.25, nod=0.7, maw=0.0, jaw=0.0, blade=(-1.0, -1.4, -1.7), reach=(0.3, -0.6, 1.2), feet=[(16.0, 0.0), (24.0, 0.0), (-44.0, 0.0), (-34.0, 0.0)])
    half_ = P(egg, hip=(0.0, -34.0), rear=(-40.0, -28.0), lean=0.8, nod=0.3, blade=(-0.6, 0.6, 0.5), reach=(0.9, 0.9, 0.6), feet=[(24.0, 0.0), (32.0, 0.0), (-58.0, 0.0), (-40.0, 0.0)])

    def rise(i):
        q = way((0, egg), (6, P(egg, hip=(0.0, -23.0), lean=1.15)), (12, half_), (14, P(half_, lean=0.95)), (19, roar), (23, roar))(i)
        w = math.sin(i * 2.2)
        return P(q, lean=q["lean"] + 0.03 * w, beat=i * 1.1)
    add("rise", ("rises", 24), rise)
    # 죽음: 몸을 젖혀 울다가 앞다리가 꺾이고, 뒷다리가 미끄러지고, 윗몸이 앞으로 무너져 턱부터 닿는다
    shock = P(hip=(-3.0, -50.0), lean=-0.22, nod=-0.6, maw=0.9, jaw=1.2, blade=(-0.6, -0.9, -1.0), reach=(1.3, 2.2, 0.1))
    knees = P(hip=(12.0, -26.0), rear=(-42.0, -40.0), lean=0.45, nod=0.7, maw=0.6, jaw=0.8, blade=(0.1, 0.5, 0.75), reach=(0.6, 0.4, 0.6), feet=[(40.0, 0.0), (52.0, 0.0), (-62.0, 0.0), (-46.0, 0.0)])
    heave = P(knees, hip=(12.0, -28.0), lean=0.25, nod=-0.1, jaw=1.2, maw=0.8)
    drop = P(hip=(8.0, -17.0), rear=(-42.0, -24.0), lean=1.1, nod=0.35, maw=0.3, jaw=0.7, blade=(0.9, 1.2, 1.35), reach=(1.0, 1.3, 0.5), feet=[(56.0, 0.0), (66.0, 0.0), (-84.0, 0.0), (-72.0, 0.0)])
    flat_ = P(hip=(6.0, -13.0), rear=(-42.0, -14.0), lean=1.5, nod=0.12, maw=0.12, jaw=0.35, blade=(1.0, 1.42, 1.62), reach=(1.2, 1.5, 0.35), feet=[(62.0, 0.0), (70.0, 0.0), (-98.0, 0.0), (-88.0, 0.0)])
    add("die", ("dies", 24), way((0, REST), (3, shock), (6, P(shock, lean=-0.3)), (10, knees), (13, heave), (18, drop), (20, flat_), (21, P(flat_, hip=(6.0, -15.0), rear=(-42.0, -17.0), lean=1.42)), (23, flat_)))
    sets["lie"] = len(out) - 1
    # 옛 이름: 다른 곳에서 찾는다
    sets.update(attack=sets["slash"], kinds=2, wind=5, hit=9, cycles=[38 / 0.66, 58 / 0.5])
    SETS.update(sets)
    return out


def bake(G):
    made = G.many([(draw, (q,)) for q in poses()])
    G.SETS["final3"] = dict(SETS)
    G.HIT["final3"] = [[[G.box(*r) for r in hits] for _, hits in made]]
    G.sheet([[im for im, _ in made]], "final3.png")
