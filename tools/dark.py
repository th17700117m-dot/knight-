"""20일 보스 어둠: 비정상적으로 길고 마른 몸. 갈비뼈가 벌어져 속이 비었고 허리는 등뼈뿐이다. 아래팔은 뼈와 힘줄 세 가닥이 꼬여 있어, 두 팔을 모으면 드릴이 된다.
지하철의 전선이 등과 팔에 파고들어 있다. gen_sprites.py 가 부른다."""
import math

import numpy as np

from apes import bound, joint, lerp
from flat import Ink, curve, ring, tube
from giants import HOLE, Plate, dye, polar
from pixel import ramp
from sculpt import Skin, fibre

SIZE, FOOT = (384, 282), (184, 276)
HIDE = dye("#56505a", False, "skin", 3)
HIDE2 = dye("#56505a", True, "skin", 5)
MEAT = Skin(ramp("#7e2a30"), fibre(2.0, 0.24), 7)
MEAT2 = Skin(MEAT.ramp * 0.58, MEAT.detail, 9)
OSSA = Skin([[58, 50, 46], [104, 92, 76], [158, 144, 116], [204, 190, 158], [236, 228, 204]], None, 21, 0.5)
OSSA2 = Skin(OSSA.ramp * 0.56, None, 22, 0.4)
RAGS = dye("#2c2f3a", False, "wear", 13)
CABLE = Skin([[8, 8, 11], [18, 19, 24], [32, 34, 42], [58, 62, 74], [104, 110, 126]], None, 3, 0.1)
GUT = Skin(np.array([[44, 14, 24], [88, 34, 44], [130, 60, 70], [172, 98, 102], [210, 150, 144]], float), lambda u, v, s: [((u + 0.6) % 4.0 < 1.0, None, -1.2)], 7)
HAIR = Ink("#08080c", "#121218", "#1f2028", "#3c3e4c")

BIG = 1.1  # 머리 크기

REST = dict(
    hip=(-22.0, -96.0), feet=[(6.0, 0.0), (-46.0, 0.0)], lift=(0.0, 0.0),
    lean=0.3, bend=0.34,        # 등이 기운 각도, 등이 굽은 정도
    neck=1.12, nod=0.06, jaw=0.8,  # 목이 뻗는 방향(0 위, 양수 앞), 머리 끄덕임, 벌린 입
    arm=(-0.04, 1.02), arm2=(-1.3, 0.32),  # 위팔, 아래팔 각도 (0 아래, 양수 앞). 팔꿈치는 뒤로만 접힌다: 아래팔 각도가 늘 더 크다
    grip=0.45, grip2=0.35,       # 손가락 굽힘
    open=0.25, drill=0.0, turn=0.0, beat=0.0,
    shift=(0.0, 0.0))            # 몸 전체를 옮긴다. 땅 밑으로 내려간 만큼은 잘린다


def spike(c, a, b, r, ink=OSSA, bend=0.0):
    d = math.atan2(b[0] - a[0], b[1] - a[1]) + math.pi / 2
    return c.part(tube([a, polar(lerp(a, b, 0.55), d, bend), b], [r, r * 0.7, 0.3], 6), ink)


def braid(c, pts, wide, turns, phase, near, strands=3, thick=1.9):
    """뼈와 힘줄 가닥이 서로 감기며 뻗는다. 뒤로 도는 자리부터 그린다"""
    line = curve(pts, 10)
    n = len(line) - 1
    jobs = []
    step = 3
    for j in range(strands):
        bone = j % 3 == 0
        for i in range(0, n, step):
            q, w, z = [], [], 0.0
            for k in range(i, min(n, i + step + 1) + 1):
                k = min(k, n)
                t = k / n
                a, b = line[max(0, k - 1)], line[min(n, k + 1)]
                d = max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1]))
                h = math.tau * turns * t + phase + j * math.tau / strands
                r = wide(t) * math.sin(h)
                z += math.cos(h)
                q.append((line[k][0] - (b[1] - a[1]) / d * r, line[k][1] + (b[0] - a[0]) / d * r))
                w.append(max(0.5, thick * (0.72 if bone else 1.0) * (0.55 + 0.45 * min(1.0, wide(t) / max(0.1, wide(0.3))))))
            jobs.append((z, q, w, bone))
    for z, q, w, bone in sorted(jobs, key=lambda e: e[0]):
        deep = z < 0 or not near
        c.part(tube(q, w, 3, True), (OSSA2 if deep else OSSA) if bone else (MEAT2 if deep else MEAT), rim=z > -1)


def rest_on(p, floor, slide=0.6):
    """바닥을 뚫지 않고 그 위에 눕는다"""
    over = max(0.0, p[1] - floor)
    return (p[0] + over * slide, p[1] - over)


def claw(c, w, b, curl, near, size=1.0, floor=999.0):
    """세 갈래로 갈라진 팔 끝: 손가락뼈가 길게 자라 칼처럼 휘었다. 바닥에 닿으면 마디가 꺾여 눕는다"""
    ink, bone = (HIDE, OSSA) if near else (HIDE2, OSSA2)
    for k in (2, 0, 3, 1):
        a = b + (k - 1.3) * 0.24
        long = (18, 24, 21, 12)[k] * size
        p = [polar(w, b + math.pi / 2, (k - 1.3) * 2.4)]
        for l, t in ((0.5, 0.2), (0.45, 0.75)):
            p.append(rest_on(polar(p[-1], a - curl * t, long * l), floor - 4.0 + k * 0.7))
        tip = rest_on(polar(p[-1], a - curl * 1.35, long * 0.95), floor - 1.0)
        c.part(tube([lerp(p[-2], p[-1], 0.6), p[-1], tip], [1.5, 1.9, 0.3], 5), bone)
        c.part(tube(p, [2.0, 1.7, 1.7], 5, True), ink)
        c.part(ring([(p[1][0] - 1.6, p[1][1]), (p[1][0], p[1][1] - 1.6), (p[1][0] + 1.6, p[1][1]), (p[1][0], p[1][1] + 1.6)], 3), bone, rim=False)
    c.part(ring([polar(polar(w, b, f), b + math.pi / 2, s) for f, s in ((-5, 2.8), (0, 4.6), (4, 4.6), (6, 0), (4, -4.4), (0, -4.2), (-5, -2.6))], 4), ink)


def arm(c, s, a, b, curl, near, q):
    """뼈만 남은 위팔, 팔꿈치 아래는 가죽이 터져 세 가닥으로 풀렸다"""
    ink, bone = (HIDE, OSSA) if near else (HIDE2, OSSA2)
    e = polar(s, a, 54)
    w = polar(e, b, 60)
    floor = 999.0 if q["shift"][1] > 2 else 0.0
    if w[1] > floor - 9:  # 바닥에 손을 짚는다
        w = rest_on(w, floor - 9, 0.4)
        b = math.atan2(w[0] - e[0], w[1] - e[1])
    if near is not None:
        braid(c, [polar(e, b, 2), lerp(e, w, 0.5), polar(w, b, -2)], lambda t: 1.4 + 3.6 * math.sin(math.pi * min(1, t * 1.02)), 1.6, 0.6 + (0 if near else 1.7), near)
    claw(c, w, b, curl, near, 1.0, floor)
    # 팔꿈치: 살을 뚫고 나온 뼈
    spike(c, polar(e, a, -4), polar(polar(e, a, 7), a - 1.2, 8), 2.8, bone)
    t = c.part(tube([s, lerp(s, e, 0.25), lerp(s, e, 0.7), e, polar(e, b, 9)], [5.2, 4.6, 2.6, 3.9, 2.0], 7, True), ink, lump=0.7, forms=[(*lerp(s, e, 0.25), 6, 2.0), (*e, 5, 1.6)])
    c.part(tube([lerp(s, e, 0.34), lerp(s, e, 0.55), lerp(s, e, 0.8)], [1.0, 2.2, 0.8], 5, True), MEAT if near else MEAT2)
    c.part(tube([lerp(s, e, 0.42), lerp(s, e, 0.74)], [0.9, 0.8], 3), bone, rim=False)
    # 팔꿈치 아래 찢긴 가죽
    for k in range(4):
        p = polar(polar(e, b, 6), b + math.pi / 2, -3.6 + k * 2.4)
        c.part([polar(p, b + math.pi / 2, -1.7), polar(p, b, 5 + 4 * (k % 2)), polar(p, b + math.pi / 2, 1.7), polar(p, b, -4)], ink, rim=False)
    # 파고든 전선
    if near:
        d = a + math.pi / 2
        path = [polar(polar(s, a, f), d, v) for f, v in ((4, -6), (10, 5), (18, -5), (26, 4.5), (33, -4))]
        c.part(tube(path, [1.0] * 5, 5), CABLE)
    return e, w


def leg(c, hip, foot, lift, near):
    ink, bone, meat = (HIDE, OSSA, MEAT) if near else (HIDE2, OSSA2, MEAT2)
    ankle = (foot[0] - 5, foot[1] - 9)
    knee, ankle = joint(hip, ankle, 52, 54, -1)
    x, y = ankle
    toe = 0.42 + lift

    def f(u, v):
        return (x + u * math.cos(toe) - v * math.sin(toe), y + u * math.sin(toe) + v * math.cos(toe))
    for k in (2, 1, 0):  # 발가락뼈로 디딘 긴 발
        t = f(15 - k * 2.6, 1.0 + k * 0.6)
        c.part(tube([f(9 - k * 1.8, 1 + k * 0.3), t, (t[0] + 5.5, min(foot[1] - 0.4, t[1] + 2.0))], [1.8, 1.6, 0.4], 4), bone if k != 1 else ink)
    c.part(tube([f(-4, -1), f(0, 0), f(7, 0.4), f(12, 0.8)], [1.8, 2.6, 2.3, 1.7], 5, True), ink)
    c.part(tube([hip, lerp(hip, knee, 0.3), lerp(hip, knee, 0.75), knee, lerp(knee, ankle, 0.22), lerp(knee, ankle, 0.7), ankle], [5.8, 5.4, 3.0, 4.2, 3.2, 1.9, 2.2], 7, True), ink, lump=0.6,
           forms=[(knee[0] + 1, knee[1] - 1, 5, 2.4), (*lerp(hip, knee, 0.25), 7, 2)])
    c.part(tube([lerp(hip, knee, 0.24), lerp(hip, knee, 0.5), lerp(hip, knee, 0.82)], [1.0, 3.0, 0.9], 6, True), meat)
    c.part(tube([lerp(knee, ankle, 0.16), lerp(knee, ankle, 0.4), lerp(knee, ankle, 0.86)], [1.0, 1.7, 0.8], 5, True), bone)
    c.part(ring([(knee[0] - 2.6, knee[1] - 1), (knee[0] + 1, knee[1] - 3.4), (knee[0] + 4, knee[1] - 0.6), (knee[0] + 1.6, knee[1] + 3), (knee[0] - 1.6, knee[1] + 2.4)], 4), bone)


def drill(c, a, b, turn):
    """두 팔이 하나로 꼬인 드릴. a 손목께, b 끝. 바깥으로 뼈 날이 나선으로 돈다"""
    d = math.atan2(b[0] - a[0], b[1] - a[1])
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    n = d + math.pi / 2

    def at(f, v):
        return polar(polar(a, d, long * f), n, v)

    def r(t):
        return 1.0 + 13.5 * min(1.0, 0.55 + t * 3) * (1 - t) ** 0.85 if t < 1 else 0.0
    core = [at(t / 16, r(t / 16)) for t in range(17)] + [at(t / 16, -r(t / 16)) for t in range(16, -1, -1)]
    c.part(core, MEAT2, round_=14.0)
    laps = 5.0
    for i in range(-2, int(laps) + 1):  # 비스듬히 도는 앞쪽 반 바퀴. 힘줄 사이마다 넓은 뼈 날
        t0 = (i + turn % 1.0) / laps
        for ink, off, w in ((MEAT, 0.62, 2.7), (MEAT, 0.34, 2.2), (OSSA, 0.0, 3.6)):
            q, ws = [], []
            for k in range(9):
                u = k / 8
                t = t0 + (off + u * 1.5) / laps
                if 0.0 <= t <= 0.99:
                    q.append(at(t, -r(t) * 1.1 * math.cos(u * math.pi)))
                    ws.append(max(0.5, w * (0.35 + 0.65 * math.sin(math.pi * (0.1 + 0.8 * u))) * (1 - t * 0.6)))
            if len(q) > 2:
                c.part(tube(q, ws, 4), ink)
                if ink is OSSA:  # 바깥으로 삐져나온 날
                    for e, w2, k2 in ((q[-1], q[-2], 1), (q[0], q[1], -1)):
                        if r(0.5) > 2 and len(q) == 9:
                            spike(c, lerp(w2, e, 0.4), polar(polar(e, n, 6.0 * k2), d, 5.0), 2.0)
    spike(c, at(0.84, 0), at(1.14, 0), 2.8)
    for k in range(4):  # 밑동에서 서로 깍지 낀 손가락뼈
        c.part(tube([at(-0.04, -8 + k * 5), at(0.07, -10 + k * 6), at(0.17, -7 + k * 5.4)], [1.8, 1.8, 0.5], 5), OSSA)


def trunk_(q):
    """등뼈를 따라 k(0 골반, 1 목), 앞으로 f인 자리"""
    hip, lean, bend = q["hip"], q["lean"], q["bend"]
    waist = polar(hip, math.pi - lean + bend * 0.9, 26)
    chest = polar(waist, math.pi - lean - bend * 0.2, 24)
    top = polar(chest, math.pi - lean - bend * 1.1, 20)
    spine = curve([hip, waist, chest, top], 8)

    def on(k, f):
        t = max(0.0, min(1.0, k)) * (len(spine) - 1)
        i = min(int(t), len(spine) - 2)
        a, b = spine[i], spine[i + 1]
        d = max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1]))
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        x, y = lerp(a, b, t - i)
        o = (k - max(0.0, min(1.0, k))) * 62
        return (x + ux * o - uy * f, y + uy * o + ux * f)
    return on


def grab(q, near, far):
    """두 손목을 정한 자리에 놓는다. 팔꿈치는 늘 뒤로 접힌다"""
    on, out = trunk_(q), {}
    for key, s, hand in (("arm", on(0.93, 3), near), ("arm2", on(0.95, 4), far)):
        e, w = joint(s, hand, 54, 60, 1)
        a, b = math.atan2(e[0] - s[0], e[1] - s[1]), math.atan2(w[0] - e[0], w[1] - e[1])
        out[key] = (a, b if b > a - 0.01 else b + math.tau)
    return P(q, **out)


def draw(q):
    c = Plate(*SIZE, *FOOT)
    q = P(q)
    dx, dy = q["shift"]
    q["hip"] = (q["hip"][0] + dx, q["hip"][1] + dy)
    q["feet"] = [(x + dx, y + dy) for x, y in q["feet"]]
    hip, lean, beat = q["hip"], q["lean"], q["beat"]
    up = math.pi - lean
    on = trunk_(q)
    g = q["open"] * 6 + math.sin(beat) * 0.8
    sh, sh2 = on(0.93, 3), on(0.95, 4)
    joined = q["drill"] > 0.5
    if joined:  # 두 팔이 한 점에서 만나 꼬인다
        a, b = q["arm"]
        hand = polar(polar(sh, a, 40), b, 26)
    # 먼 팔
    if joined:
        e = joint(sh2, hand, 40, 34, 1)[0]
        c.part(tube([sh2, e, hand], [5.0, 4.0, 3.4], 7, True), HIDE2)
        spike(c, e, polar(e, q["arm"][0] - 1.4, 9), 2.6, OSSA2)
    else:
        arm(c, sh2, *q["arm2"], q["grip2"], False, q)
    leg(c, (hip[0] + 3, hip[1] + 2), q["feet"][1], q["lift"][1], False)
    # 등에서 뽑혀 나온 전선. 끝은 구리선이 드러났다
    for k, (t, l, s) in enumerate(((0.98, 46, 0.0), (0.72, 58, 1.7), (0.46, 34, 3.1))):
        o = on(t, -7)
        w = math.sin(beat + s) * 3
        p = [o, (o[0] - 12 - k * 2, o[1] - 6 + k * 3), (o[0] - 22 - k * 3 + w * 0.5, o[1] + l * 0.45), (o[0] - 18 - k * 4 + w, o[1] + l)]
        c.part(tube(p, [1.5, 1.4, 1.3, 1.2], 7), CABLE)
        for i in range(3):
            c.fill(tube([p[-1], (p[-1][0] - 2 + i * 2, p[-1][1] + 5 - i % 2)], [0.6, 0.5], 2), "#b8703a")
    # 갈비뼈 안쪽: 빈 속과 매달린 장기
    c.part(ring([on(1.0, -4), on(0.92, 8 + g), on(0.74, 14 + g), on(0.55, 13 + g), on(0.44, 5), on(0.5, -5), on(0.75, -7)], 5), HOLE)
    for k in range(5):  # 먼 쪽 갈비
        t = 0.5 + k * 0.105
        w = (10, 14, 16, 15, 11)[k] + g * 1.3
        c.part(tube([on(t + 0.03, 0), on(t + 0.02, w * 0.7), on(t - 0.07, w + 2)], [1.2, 1.3, 0.5], 5), OSSA2)
    c.part(ring([on(0.88, 3), on(0.8, 8), on(0.68, 9), on(0.6, 5), on(0.66, 0), on(0.8, -1)], 5), MEAT, lump=1.6)  # 검붉은 심장
    # 배: 등뼈만 남고 창자 두 가닥이 걸려 있다
    s = math.sin(beat + 1)
    for off, l in ((5, 17), (1, 11)):
        c.part(tube([on(0.5, off + 2), on(0.36, off + 8), (hip[0] + off + 9 + s, hip[1] - 6 + l * 0.5), (hip[0] + off + 5 + s * 1.5, hip[1] + l), (hip[0] + off - 1 + s, hip[1] + l - 7), (hip[0] + 2, hip[1] - 2)], [2.0, 2.4, 2.5, 2.3, 2.2, 1.6], 7, True), GUT)
    # 등뼈
    for k in range(9):
        t = 0.02 + k * 0.115
        a, b = on(t, 0), on(t + 0.09, 0)
        l = 4.5 + max(0, k - 2) * 1.9 - max(0, k - 6) * 2.5
        spike(c, on(t + 0.03, -2.4), on(t - 0.03 - l * 0.004, -4 - l), 1.9, OSSA, -0.8)
        c.part(tube([a, lerp(a, b, 0.5), b], [2.8, 3.8, 2.8], 4, True), OSSA)
    c.part(tube([on(0.06, 4.0), on(0.26, 2.8), on(0.5, 5)], [1.7, 1.2, 1.8], 6), MEAT)  # 허리에 남은 힘줄
    # 골반과 넝마
    x, y = hip
    c.part(ring([on(0.14, -4), on(0.1, 6), (x + 10, y + 1), (x + 8, y + 8), (x, y + 10), (x - 8, y + 6), (x - 10, y - 2)], 4), HIDE, forms=[(x + 5, y - 1, 6, 3)])
    c.part(tube([(x - 8, y - 4), (x, y - 8), (x + 9, y - 3)], [1.6, 2.4, 1.8], 5), OSSA)
    rag = 2.4 * math.sin(beat + 0.4)
    c.part([(x - 10, y + 2), (x - 4, y + 5), (x + 4, y + 5), (x + 10, y + 1), (x + 12 + rag * 0.4, y + 13), (x + 8 + rag, y + 24), (x + 6 + rag * 0.6, y + 15), (x + 1 + rag, y + 31), (x - 2 + rag * 0.6, y + 17), (x - 7 + rag, y + 25), (x - 9 + rag * 0.5, y + 12)], RAGS)
    leg(c, (hip[0] - 1, hip[1] + 4), q["feet"][0], q["lift"][0], True)
    # 등가죽: 어깨에서 옆구리까지만 남아 찢겼다
    back = c.part(ring([on(1.08, -3), on(0.98, -9), on(0.8, -10.5), on(0.6, -8), on(0.42, -5), on(0.5, -1), on(0.58, 1), on(0.66, -1), on(0.74, 3), on(0.84, 1), on(0.94, 6), on(1.05, 5)], 5), HIDE, lump=1.4, forms=[(*on(0.9, -3), 9, 3)])
    for k in range(4):
        c.crease([on(0.58 + k * 0.1, -8.4), on(0.56 + k * 0.1, -3)], back, 1.4)
    c.bits(on, back, [(0.7, -5, 3), (0.9, -1, 2)])
    # 가까운 쪽 갈비: 앞이 뜯겨 바깥으로 벌어졌다
    for k in range(5):
        t = 0.5 + k * 0.105
        w = (11, 15, 17, 16, 12)[k] + g * 0.6
        c.part(tube([on(t + 0.05, -5), on(t + 0.055, w * 0.4), on(t + 0.0, w * 0.85), on(t - 0.06 + 0.02 * (k - 2) * g * 0.3, w + 3 + g * 0.8)], [1.5, 2.0, 1.6, 0.4], 6), OSSA)
    head(c, on, q)
    if joined:
        e = joint(sh, hand, 40, 34, 1)[0]
        spike(c, e, polar(e, q["arm"][0] - 1.5, 11), 3.0)
        t = q["arm"][1]
        grow = max(0.25, min(1.0, q["drill"] * 2 - 1))
        drill(c, polar(hand, t, -4), polar(hand, t, 78 * grow), q["turn"])
        c.part(tube([sh, lerp(sh, e, 0.4), e, lerp(e, hand, 0.5), polar(hand, t, 6)], [5.8, 5.2, 4.8, 4.2, 3.0], 7, True), HIDE, lump=0.7)
        c.part(tube([lerp(sh, e, 0.35), lerp(sh, e, 0.6), lerp(sh, e, 0.9)], [1, 2.4, 0.8], 5, True), MEAT)
        e2 = e
    else:
        arm(c, sh, *q["arm"], q["grip"], True, q)
    c.part(tube([on(1.0, -6), on(0.98, 2), sh], [3.0, 5.2, 5.6], 5, True), HIDE)  # 솟은 어깨
    spike(c, on(0.98, -2), on(1.12, -11), 2.4)
    im = c.image("#0d0a10")
    im.paste((0, 0, 0, 0), (0, FOOT[1] + 1, SIZE[0], SIZE[1]))
    k, eyes = skull(on, q), eye_at(on, q)
    trunk = [on(t, f) for t in (0.08, 0.5, 0.95) for f in (-9, 13)]
    low = [(hip[0] - 7, hip[1]), (hip[0] + 7, hip[1]), *[(x + o, y) for x, y in q["feet"] for o in (-7, 9)]]
    hits = [(k[0] - 12, k[1] - 13, k[0] + 18, k[1] + 14), *[(min(x for x, _ in v), min(y for _, y in v), max(x for x, _ in v), max(y for _, y in v)) for v in (trunk, low)]]
    hits = [(a, min(b, -1.0), e, max(min(f, 0.0), min(b, -1.0) + 1)) for a, b, e, f in hits]  # 땅 밑은 안 맞는다
    return im, hits, eyes


def neck_(on, q):
    a = on(1.0, 0)
    d = math.pi - q["neck"]
    m = polar(a, d + 0.25, 12)
    return a, m, polar(m, d - 0.3, 13)


def skull(on, q):
    return neck_(on, q)[2]


def frame(on, q):
    x, y = skull(on, q)
    t = q["nod"]
    ct, st = math.cos(t), math.sin(t)
    return lambda u, v: (x + (u * ct - v * st) * BIG, y + (u * st + v * ct) * BIG)


def eye_at(on, q):
    """붉은 눈의 자리. 불이 꺼지면 여기에만 빛이 남는다"""
    h = frame(on, q)
    return h(9.0, -3.0), h(14.0, -2.8)


def head(c, on, q):
    h = frame(on, q)
    j = 13.0 * q["jaw"]

    def hh(*p):
        return [h(*e) for e in p]
    a, m, e = neck_(on, q)
    n = c.part(tube([a, m, h(-3, 1)], [5.2, 3.4, 3.8], 7), MEAT)
    for k in range(4):  # 목뼈
        p = curve([a, m, h(-3, 1)], 4)[k * 2 + 1]
        spike(c, (p[0] - 1, p[1] - 2), (p[0] - 5, p[1] - 8), 1.8)
    # 목구멍
    c.fill(hh((-9, -3), (0, 2), (9, 3), (16, 2), (15, 7 + j), (7, 10 + j), (-1, 6 + j * 0.7), (-7, 1)), "#1a0308")
    if j > 6:
        c.part(tube(hh((0, 4 + j * 0.3), (7, 5 + j * 0.6), (13, 3 + j * 0.72), (19, 7 + j * 0.9)), [2.4, 2.4, 1.7, 0.4], 6, True), GUT)
    # 아래턱: 귀밑까지 찢겨 덜렁거린다. 끝이 뾰족하다
    c.part(ring(hh((-9, -2), (-6, -2.4), (-2, 3 + j * 0.45), (5, 7 + j * 0.95), (13, 6 + j), (16.6, 6.4 + j), (15.4, 10 + j), (8, 11.6 + j), (1, 9.6 + j * 0.8), (-6, 3.6 + j * 0.3)), 4), HIDE)
    c.part(tube(hh((-6, 0), (-1, 5 + j * 0.5), (5, 8.4 + j * 0.95)), [1.2, 1.7, 0.7], 5), MEAT)
    for x, g, l in ((3.4, 0.9, 4.0), (6.4, 0.98, 6.4), (9.6, 1.0, 4.4), (12.6, 1.0, 7.4), (15.2, 1.0, 4.6)):
        y = 7.6 + j * g
        c.part(hh((x - 1.1, y), (x - 0.5, y - l), (x + 1.1, y)), OSSA, rim=False)
    # 머리통: 뒤로 길게 늘어났고 얼굴 가죽이 말라붙었다
    f = c.part(ring(hh((-17, 1), (-21, -5), (-15, -11.6), (-2, -13.6), (7, -11.6), (13, -8.4), (15.6, -4.4), (17.4, 0.4), (16.4, 3), (8, 3.6), (1, 2.0), (-5, -1.6), (-10, 1)), 5), HIDE, forms=[(*h(-4, -7), 10, 3), (*h(10, -8), 5, 2)])
    # 이마의 가죽이 갈라져 드러난 뼈와 광대
    o = c.part(ring(hh((1, -12.6), (7, -11), (12, -8), (12.4, -6.2), (7, -6.6), (3, -8.6)), 4), OSSA)
    o |= c.part(tube(hh((1, 0), (6, 0.8), (12, 0.6)), [0.8, 1.6, 0.9], 5), OSSA, rim=False)
    for u, v, r in ((8.6, -3.0, 4.0), (14.2, -2.8, 2.2)):  # 뻥 뚫린 눈구멍, 맨 안에 붉은 눈
        c.fill(ring(hh((u - r, v - 0.4), (u, v - r * 0.9), (u + r, v), (u, v + r * 0.85)), 4), "#0c0306", f | o)
    c.dots(hh((8, -3.6), (9, -3.6), (10, -3.6), (8, -2.6), (9, -2.6), (10, -2.6), (9, -4.6), (9, -1.6)), "#a01410")
    c.dots(hh((9, -3.6), (9, -2.6), (10, -2.6), (14, -2.8)), "#ff3a20")
    c.dots(hh((9, -2.9)), "#ffd8a0")
    c.fill(hh((16.2, -0.8), (17.4, 1), (16, 1.6), (15.2, 0.6)), "#16060a", f | o)
    # 찢긴 입가: 귀까지 이어진 붉은 살, 성기고 긴 송곳니
    c.part(tube(hh((-9, -2.6), (-4, 0.2), (2, 2.8), (9, 4), (16, 3.2)), [0.8, 1.5, 1.4, 1.2, 0.8], 5), MEAT)
    for x, l in ((-1.6, 3.4), (1.6, 5.0), (4.8, 6.0), (8.0, 4.4), (11.2, 8.0), (14.2, 5.4)):
        y = 3.6 - max(0, 2 - x) * 0.5
        c.part(hh((x - 1.2, y), (x + 0.2, y + l), (x + 1.2, y)), OSSA, rim=False)
    # 젖어 늘어진 머리카락
    for k, (u, v, l) in enumerate(((-19, -4, 26), (-15, -9, 44), (-10, -11.6, 33), (-5, -12.8, 22), (1, -13.2, 9))):
        p = h(u, v)
        w = math.sin(q["beat"] + k * 0.8) * 1.6
        b = -1 if k < 3 else 1
        e1, e2 = (p[0] - 3 + k * 0.6, p[1] + l * 0.4), (p[0] - 3 + k * 0.5 + w, p[1] + l)
        c.part(tube([p, (p[0] - 3.4, p[1] + 3), e1, e2], [1.4, 2.4, 1.7, 0.4], 6), HAIR)


def P(base=None, **k):
    return {**(base or REST), **k}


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


def blend(a, b, t):
    if isinstance(a, dict):
        return {k: blend(a[k], b[k], t) for k in a}
    if isinstance(a, (tuple, list)):
        return tuple(blend(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


# --- 동작 ---------------------------------------------------------------------

SETS = {}


def stride(n, long, lift, hang, base, bob, sway, fore, aft, swing=0.36):
    """fore, aft: 팔이 앞으로 왔을 때와 뒤로 젖혀졌을 때. 두 팔이 번갈아 오간다"""
    out = []
    for i in range(n):
        t = i / n
        a = t * math.tau
        feet, toes = [], []
        mid = sum(x for x, _ in base["feet"]) / 2 + 4
        for x, off in ((mid + 3, 0.0), (mid - 3, hang)):  # 두 발이 같은 자리를 번갈아 지난다
            u = (t + off) % 1.0
            if u < swing:
                k = u / swing
                feet.append((x - long / 2 + long * soft(k), -lift * math.sin(k * math.pi)))
                toes.append(0.7 * math.sin(k * math.pi) * (1 - k * 1.4))
            else:
                feet.append((x + long / 2 - long * (u - swing) / (1 - swing), 0.0))
                toes.append(0.0)
        q = P(base, feet=feet, lift=tuple(toes), beat=a)
        q["hip"] = (base["hip"][0] + 1.5 * math.cos(a * 2), base["hip"][1] + bob * math.sin(a * 2 + 0.4))
        q["lean"] = base["lean"] + sway * 0.5 * math.sin(a * 2 + 1.0)
        q["bend"] = base["bend"] + sway * 0.4 * math.sin(a * 2 + 0.2)
        q["nod"] = base["nod"] - sway * 0.8 * math.sin(a * 2 + 0.3)
        q["neck"] = base["neck"] + sway * 0.6 * math.sin(a + 0.8)
        q["jaw"] = base["jaw"] + 0.1 * math.sin(a * 2 + 1.5)
        # 긴 팔은 어깨가 먼저 가고 아래팔이 한 박자 늦게 끌려온다
        for key, half in (("arm", 0.0), ("arm2", math.pi)):
            u, v = (0.5 + 0.5 * math.cos(a + half - e) for e in (0.0, 0.55))
            q[key] = (aft[0] + (fore[0] - aft[0]) * u, aft[1] + (fore[1] - aft[1]) * v)
        q["grip"] = base["grip"] + 0.2 * math.sin(a - 0.9)
        q["grip2"] = base["grip2"] - 0.2 * math.sin(a - 0.9)
        out.append(q)
    return out


def poses():
    out, sets = [], {"gaits": 1}

    def add(name, key, n, at):
        sets[name], sets[key] = len(out), n
        out.extend(at(i) if callable(at) else at[i] for i in range(n))
    out += stride(24, 58, 13, 0.5, REST, 2.4, 0.07, REST["arm"], REST["arm2"])
    sets["walk"] = 24
    # 네 발 질주: 긴 팔로 앞을 찍어 몸을 끌어당기고, 뒷발이 손 밑까지 따라와 찬다
    low = P(hip=(-38.0, -74.0), lean=1.12, bend=0.3, neck=1.5, nod=0.0, jaw=1.1, grip=0.3, grip2=0.3, open=0.7)
    run = []
    for i in range(24):
        t = i / 24
        w, z, v = (math.cos((t - k) * math.tau) for k in (0.2, 0.93, 0.32))  # w 손에 실린다, z 길게 편다, v 머리가 늦게 따라온다
        air = 10.0 * max(0.0, z) ** 2
        feet = [bound(t, k, 0.32, x, 40, 30, 0.0) for k, x in ((0.47, -26), (0.58, -20))]
        q = P(low, hip=(-38.0 - 9 * z, -74.0 - 11 * w - air), lean=1.12 + 0.3 * w, bend=0.34 - 0.26 * z, neck=1.5 - 0.1 * w, nod=0.02 + 0.16 * v, jaw=1.0 + 0.3 * z, beat=t * math.tau, open=0.7 + 0.4 * z,
              feet=feet, lift=tuple(0.9 if y < -1 else 0.0 for _, y in feet))
        run.append(grab(q, bound(t, 0.0, 0.3, 66, 34, 40, -10.0), bound(t, 0.12, 0.3, 74, 34, 34, -10.0)))
    add("run", "step", 24, run)
    # 바닥에 바싹 엎드려 긴 팔을 멀리 뻗어 땅을 움켜쥐고, 엉덩이를 들어 뒤로 잔뜩 당긴다
    flat_ = P(hip=(-32.0, -60.0), lean=1.35, bend=0.4, neck=1.5, nod=0.1, jaw=0.5, feet=[(-14.0, 0.0), (-52.0, 0.0)])
    reach_ = grab(P(flat_, hip=(-34.0, -76.0), lean=0.9), (78.0, -78.0), (90.0, -30.0))
    claw_ = grab(P(flat_, lean=1.2), (92.0, -10.0), (98.0, -10.0))
    pull = grab(P(flat_, hip=(-58.0, -78.0), lean=1.5, bend=0.35, neck=1.45, nod=-0.1, jaw=1.2, open=0.8, feet=[(-24.0, 0.0), (-60.0, 0.0)]), (76.0, -10.0), (84.0, -10.0))
    add("ready", "readies", 16, way((0, REST), (4, reach_), (6, claw_), (12, pull), (15, P(pull, hip=(-62.0, -76.0), jaw=1.3))))
    # 뛰어올라 두 팔을 모은다. 마지막엔 머리를 아래로 하고 드릴 끝이 발밑(원점)에 온다
    clasp = dict(arm=(0.7, 1.15), arm2=(0.65, 1.2))
    crouch = P(hip=(-24.0, -52.0), lean=0.85, bend=0.6, neck=1.4, nod=0.2, jaw=0.4, arm=(-1.0, 1.05), arm2=(-0.7, 1.15), grip=0.9, grip2=0.9)
    fly = P(hip=(-20.0, -112.0), lean=0.5, bend=0.4, neck=1.2, nod=0.2, jaw=1.1, feet=[(-14.0, -32.0), (-44.0, -20.0)], lift=(0.7, 0.9), **clasp)
    tuck = P(fly, hip=(-24.0, -150.0), lean=1.5, bend=0.5, neck=1.8, nod=0.6, drill=0.55, arm=(0.95, 0.75), feet=[(-34.0, -84.0), (-60.0, -92.0)], lift=(1.2, 1.4))
    plunge = P(tuck, hip=(-22.0, -214.0), lean=2.72, bend=0.15, neck=2.55, nod=1.05, jaw=1.1, open=0.7, drill=1.0, arm=(0.32, -0.16), feet=[(-56.0, -196.0), (-78.0, -210.0)], lift=(1.8, 2.0))
    add("leap", "leaps", 14, way((0, REST), (3, crouch), (4, crouch), (7, fly), (10, tuck), (13, plunge)))
    add("dive", "dives", 6, lambda i: P(plunge, turn=i / 6 * 1.0, beat=i / 6 * math.tau, feet=[(-56.0 + math.sin(i / 6 * math.tau), -196.0), (-78.0, -210.0 + 1.5 * math.cos(i / 6 * math.tau))]))
    # 박혔다: 드릴이 바닥에 묻혀 몸을 버둥거리다가 팔을 뽑아낸다
    hit = P(plunge, shift=(0.0, 36.0), hip=(-26.0, -202.0), bend=0.5, feet=[(-60.0, -170.0), (-84.0, -182.0)])
    sag = P(hip=(-64.0, -92.0), lean=1.75, bend=0.3, neck=1.7, nod=0.4, jaw=0.7, arm=(0.62, 0.06), drill=1.0, feet=[(-62.0, 0.0), (-98.0, 0.0)], shift=(0.0, 14.0))
    heave = P(sag, hip=(-70.0, -84.0), lean=1.45, bend=0.55, nod=-0.1, jaw=1.2, shift=(0.0, 8.0))
    free = P(hip=(-58.0, -90.0), lean=0.7, bend=0.4, neck=1.3, nod=-0.2, jaw=1.1, arm=(0.9, 1.3), arm2=(1.2, 1.5), feet=[(-34.0, 0.0), (-84.0, 0.0)])

    def stuck(i):
        q = way((0, plunge), (1, hit), (3, P(hit, shift=(0.0, 40.0))), (8, sag), (11, heave), (13, sag), (16, heave), (18, P(heave, hip=(-76.0, -86.0), drill=0.55)), (19, free), (23, P(REST, shift=(-20.0, 0.0))))(i)
        return P(q, turn=min(i, 3) / 6, lean=q["lean"] + 0.03 * math.sin(i * 2.6) * (3 < i < 18))
    add("stuck", "stucks", 24, stuck)
    # 땅파기: 팔을 모아 드릴을 바닥에 대고 머리부터 파고들어 사라진다
    join_ = P(hip=(-30.0, -84.0), lean=0.8, bend=0.5, neck=1.4, nod=0.25, jaw=0.7, drill=0.55, arm=(1.25, 0.9), feet=[(-4.0, 0.0), (-62.0, 0.0)])
    lift_ = P(join_, hip=(-34.0, -94.0), lean=0.45, drill=1.0, arm=(1.9, 1.1), nod=0.0, jaw=1.2)
    stab = P(join_, hip=(-30.0, -78.0), lean=1.25, drill=1.0, arm=(0.95, 0.12), neck=1.7, nod=0.35, jaw=0.9)
    head_ = P(plunge, hip=(0.0, -196.0), shift=(18.0, 70.0), feet=[(-40.0, -172.0), (-60.0, -186.0)])

    def bore(i):
        q = way((0, REST), (3, join_), (6, lift_), (8, stab), (12, P(stab, hip=(-24.0, -72.0), lean=1.45, shift=(2.0, 12.0))), (16, P(head_, shift=(10.0, 104.0))), (19, P(head_, shift=(18.0, 224.0))))(i)
        return P(q, turn=i * 0.37, beat=i * 1.1)
    add("bore", "bores", 20, bore)
    # 솟구치기: 드릴부터 튀어나와 허리까지 솟고, 팔을 갈라 바닥을 짚고 빠져나온다
    reach = P(hip=(-6.0, -96.0), lean=0.05, bend=0.1, neck=0.5, nod=-0.6, jaw=1.3, open=1.0, drill=1.0, arm=(2.55, 3.05), feet=[(-2.0, 4.0), (-16.0, 6.0)], lift=(0.9, 0.9))
    split = P(reach, drill=0.0, arm=(1.2, 1.8), arm2=(-1.7, -1.0), grip=0.1, grip2=0.1, neck=0.9, nod=-0.2, shift=(0.0, 58.0))
    brace = P(split, hip=(-10.0, -96.0), lean=0.5, arm=(0.2, 0.75), arm2=(-0.9, 0.0), neck=1.4, nod=0.0, jaw=0.9, shift=(0.0, 44.0))
    step_ = P(REST, hip=(-20.0, -72.0), lean=0.85, arm=(0.05, 0.8), arm2=(-0.9, 0.5), feet=[(14.0, 0.0), (-40.0, 22.0)], jaw=0.9)

    def erupt(i):
        q = way((0, P(reach, shift=(0.0, 214.0))), (4, P(reach, shift=(0.0, 58.0))), (7, P(reach, shift=(0.0, 52.0))), (10, split), (13, brace), (17, step_), (21, REST))(i)
        return P(q, turn=i * 0.4, beat=i * 0.7)
    add("erupt", "erupts", 22, erupt)
    # 비명: 몸을 말았다가 긴 두 팔을 활짝 벌리고 고개를 젖힌다
    curl = P(hip=(-22.0, -84.0), lean=1.0, bend=0.6, neck=1.9, nod=0.7, jaw=0.1, arm=(0.75, 1.9), arm2=(0.9, 2.1), grip=1.0, grip2=1.0, open=0.0)
    wide = P(hip=(-8.0, -100.0), lean=0.02, bend=0.1, neck=0.5, nod=-0.4, jaw=1.3, arm=(1.72, 2.05), arm2=(-2.1, -1.65), grip=-0.2, grip2=-0.2, open=1.3, feet=[(14.0, 0.0), (-36.0, 0.0)])

    def cry(i):
        q = way((0, REST), (6, curl), (8, P(curl, hip=(-23.0, -82.0))), (12, wide), (23, wide))(i)
        if i > 11:
            w = math.sin(i * 2.5)
            q = P(q, lean=q["lean"] + 0.03 * w, nod=q["nod"] + 0.07 * w, jaw=1.22 + 0.12 * w, beat=i * 1.3, open=1.2 + 0.2 * w,
                  arm=(q["arm"][0] + 0.03 * w, q["arm"][1] + 0.05 * math.sin(i * 2.5 - 1)), arm2=(q["arm2"][0] - 0.03 * w, q["arm2"][1] - 0.05 * math.sin(i * 2.5 - 1)))
        return q
    add("roar", "roars", 24, cry)
    # 가까이 붙으면 긴 팔을 채찍처럼 휘두른다
    cock = P(hip=(-30.0, -92.0), lean=0.3, bend=0.3, neck=1.3, jaw=0.9, arm=(2.05, 3.7), arm2=(-0.3, 0.7), grip=0.0)
    lash = P(hip=(-10.0, -88.0), lean=0.85, bend=0.4, neck=1.5, nod=0.0, jaw=1.2, arm=(0.95, 1.3), arm2=(-1.1, 0.1), grip=0.1)
    past = P(lash, hip=(-8.0, -86.0), lean=0.95, arm=(0.1, 0.45), grip=0.5)
    add("slash", "slashes", 14, way((0, REST), (4, cock), (5, cock), (7, lash), (9, past), (13, REST)))
    # 죽음: 비명을 지르며 젖혀지고, 드러난 허리뼈가 부러져 윗몸이 앞으로 꺾이고, 다리가 뒤늦게 무너진다
    shock = P(hip=(-18.0, -98.0), lean=-0.15, bend=0.0, neck=0.4, nod=-0.7, jaw=1.4, arm=(0.9, 1.9), arm2=(-1.7, -0.9), grip=0.0, grip2=0.0, open=1.3)
    snap = P(hip=(-24.0, -96.0), lean=1.75, bend=0.9, neck=2.2, nod=0.8, jaw=1.1, arm=(-0.35, 1.1), arm2=(-0.1, 1.2), open=1.0)
    dangle = P(snap, lean=2.1, neck=2.5, nod=1.1, arm=(-0.6, 1.2), arm2=(-0.4, 1.3))
    kneel = P(dangle, hip=(-26.0, -52.0), lean=1.85, bend=0.4, neck=1.9, nod=0.6, arm=(0.9, 1.3), arm2=(1.1, 1.4), feet=[(-34.0, 0.0), (-70.0, 0.0)])
    down = P(hip=(-34.0, -13.0), lean=1.62, bend=0.12, neck=1.62, nod=0.16, jaw=0.55, arm=(1.35, 1.52), arm2=(1.45, 1.56), grip=0.2, grip2=0.2, open=0.4, feet=[(-112.0, 0.0), (-126.0, 0.0)])
    add("die", "dies", 28, way((0, REST), (3, shock), (7, P(shock, nod=-0.8, lean=-0.2)), (10, snap), (13, dangle), (15, P(dangle, hip=(-25.0, -90.0))), (20, kneel), (23, down), (25, P(down, hip=(-34.0, -16.0), nod=0.0)), (27, down)))
    sets["lie"] = len(out) - 1
    # 멈추기: 두 손톱을 바닥에 박아 긁으며 몸이 앞으로 쏠리고, 뒷발이 따라붙어 다시 일어선다
    dig_ = grab(P(flat_, hip=(-34.0, -78.0), lean=1.1, bend=0.5, nod=0.2, jaw=1.1, feet=[(-20.0, -14.0), (-46.0, -8.0)], lift=(0.7, 0.5)), (92.0, -10.0), (100.0, -10.0))
    over = grab(P(flat_, hip=(-22.0, -92.0), lean=1.4, bend=0.55, nod=0.25, jaw=1.2, feet=[(0.0, -20.0), (-30.0, -14.0)], lift=(0.8, 0.7)), (88.0, -10.0), (96.0, -10.0))
    sit = grab(P(flat_, hip=(-28.0, -64.0), lean=0.8, bend=0.5, nod=0.0, jaw=1.0, feet=[(6.0, 0.0), (-40.0, 0.0)]), (56.0, -10.0), (64.0, -10.0))
    add("skid", "skids", 16, way((0, dig_), (3, over), (7, sit), (9, sit), (15, REST)))
    sets.update(attack=sets["slash"], kinds=1, wind=5, hit=9, cycles=[58 / 0.64, 196.0])
    SETS.update(sets)
    return out


def bake(G):
    made = G.many([(draw, (q,)) for q in poses()])
    G.SETS["boss20"] = dict(SETS)
    G.HIT["boss20"] = [[[G.box(*r) for r in hits] for _, hits, _ in made]]
    G.EYES["boss20"] = [eyes for _, _, eyes in made]
    G.sheet([[im for im, _, _ in made]], "boss20.png")
