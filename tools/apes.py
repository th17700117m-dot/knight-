"""동물원에서 나온 놈들: 변이 고릴라(10일 보스)와 원숭이 세 종. gen_sprites.py 가 부른다.
손끝과 발끝의 자리를 정하면 팔꿈치와 무릎은 알아서 접힌다."""
import math

import numpy as np
from PIL import Image

from pixel import K, Canvas, Mat, blotch, noise, ramp

FLESH = ramp("#7a2a30")
RAW = "#8c3a3c"
BONE = "#cfc3a2"
TAU = math.tau


def lerp(a, b, k):
    if isinstance(a, dict):
        return {key: lerp(a.get(key, b.get(key)), b.get(key, a.get(key)), k) for key in {**a, **b}}
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def ease(t):
    return t * t * (3 - 2 * t)


def through(keys, n, soft=True):
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(keys) - 1)
        j = min(int(t), len(keys) - 2)
        out.append(lerp(keys[j], keys[j + 1], ease(t - j) if soft else t - j))
    return out


def fur(bald=0.0, blood=0.0):
    """털 결. bald: 털이 빠져 살이 드러난 정도"""
    skin = ramp("#7c6c62")

    def f(u, v, n, seed):
        row = np.floor((v + u * 0.22) * 1.9)
        q = noise(row, np.floor(u / 2.3 + noise(row, 3, seed) * 4), seed + 2)
        out = [(q > 0.8, None, 0.7), (q < 0.24, None, -0.9)]
        if bald:
            b = blotch(u + 17, v + 33, 7.0, seed + 3)
            out += [(b > 1 - bald, skin, 0), (b > 1 - bald * 0.62, FLESH, 0), ((b > 1 - bald) & (b < 1 - bald + 0.035), None, -1.6)]
        if blood:
            out.append((blotch(u + 3, v + 9, 3.6, seed + 21) > 1 - blood, ramp("#5a1218"), 0))
        return out
    return f


def muscle(u, v, n, seed):
    """껍질이 벗겨져 드러난 근육 결과 힘줄"""
    q = (v + (blotch(u, v, 6, seed) - 0.5) * 2.0) % 2.3
    vein = np.abs(v - np.sin(u * 0.5 + seed) * 2.6) < 0.35
    return [(q < 0.5, None, -1.2), ((q > 1.3) & (q < 1.7), None, 0.8), (vein, ramp("#5c3a66"), 0), (blotch(u, v, 3.0, seed + 7) > 0.78, ramp("#c8a890"), -0.4)]


def joint(a, b, l0, l1, side):
    """a에서 b까지 뻗을 때 접히는 자리. side: 접히는 쪽"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1e-3, math.hypot(dx, dy))
    r = min(d, (l0 + l1) * 0.995)
    b = (a[0] + dx / d * r, a[1] + dy / d * r)
    k = (l0 * l0 - l1 * l1 + r * r) / (2 * r)
    h = math.sqrt(max(0.0, l0 * l0 - k * k))
    return (a[0] + dx / d * k - dy / d * h * side, a[1] + dy / d * k + dx / d * h * side), b


def tufts(c, p, q, r, m, n, seed, out=(-1, -1), long=4.0):
    """몸 가장자리로 삐져나온 털"""
    for i in range(n):
        k = (i + 0.5) / n
        x, y = p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k
        w = float(noise(i, seed, 9))
        x, y = x + out[0] * r * 0.8, y + out[1] * r * 0.8
        c.limb((x, y), (x + (out[0] * 0.7 - 0.5) * long * (0.6 + w * 0.8), y + (out[1] * 0.7 + 0.35) * long * (0.6 + w * 0.8)), r * 0.16 + 0.5, 0.3, m, False)


# --- 변이 고릴라 -------------------------------------------------------------

ARM, LEG = (31.0, 31.0), (20.0, 19.0)
G_SETS = {"walk": 0, "run": 24, "beat": 48, "beats": 20, "lift": 68, "lifts": 14, "toss": 82, "tosses": 10, "raise": 92, "raises": 10,
          "smash": 102, "smashes": 12, "roar": 114, "roars": 16, "lie": 130}
G_CELLS = 131


def step(ph, reach, lift, x, y):
    """발이나 주먹이 땅을 짚었다가 들려서 앞으로 가는 길. 땅에 있는 시간이 더 길다"""
    q = (ph / TAU) % 1.0
    if q < 0.6:
        return (x + reach * (1 - 2 * q / 0.6), y)
    q = (q - 0.6) / 0.4
    return (x + reach * (-1 + 2 * ease(q)), y - lift * math.sin(q * math.pi))


def gorilla_poses():
    out = []
    for i in range(24):  # 주먹으로 땅을 짚고 걷는다
        ph = i / 24 * TAU
        bob = math.sin(ph * 2)
        out.append(dict(hip=(-23, -38 + bob), sh=(20 + 0.8 * math.sin(ph), -66 - 1.6 * bob), head=(20, 7 + 1.2 * math.sin(ph * 2 + 1)), tilt=0.1, jaw=0.15 + 0.1 * math.sin(ph),
                        hn=step(ph, 17, 11, 25, -15), hf=step(ph + math.pi, 17, 11, 27, -13),
                        fn=step(ph + math.pi * 1.1, 13, 7, -21, -4), ff=step(ph + 0.1 * math.pi, 13, 7, -17, -4)))
    for i in range(24):  # 앞주먹을 같이 던지며 달려든다
        ph = i / 24 * TAU
        s, k = math.sin(ph), math.cos(ph)
        out.append(dict(hip=(-22 - 2 * k, -37 - 6 * s), sh=(21 + 3 * k, -61 + 7 * s), head=(23, 9 - 3 * s), tilt=0.05 - 0.12 * s, jaw=0.9,
                        hn=step(ph, 27, 16, 26, -15), hf=step(ph + 0.5, 27, 16, 29, -13),
                        fn=step(ph + math.pi, 22, 12, -13, -4), ff=step(ph + math.pi + 0.5, 22, 12, -9, -4)))
    stand = dict(hip=(-9, -39), sh=(1, -93), head=(12, -12), tilt=-0.1, jaw=0.8, hn=(26, -56), hf=(30, -58), fn=(-17, -4), ff=(7, -4))
    for i in range(20):  # 일어서서 가슴을 번갈아 두드린다
        q = i / 20 * TAU * 2
        a, b = max(0, math.sin(q)), max(0, -math.sin(q))
        out.append(dict(stand, sh=(1 + 0.8 * math.sin(q * 2), -93 + 1.2 * abs(math.cos(q))), jaw=0.9 + 0.25 * math.sin(q * 2), tilt=-0.28,
                        hn=(16 + 20 * a, -74 - 10 * a), hf=(18 + 20 * b, -76 - 10 * b), near_in=1))
    low = dict(hip=(-16, -33), sh=(16, -62), head=(18, 4), tilt=0.25, jaw=0.3, hn=(41, -17), hf=(45, -16), fn=(-22, -4), ff=(6, -4))
    up = dict(hip=(-9, -39), sh=(-1, -92), head=(11, -10), tilt=-0.25, jaw=1.0, hn=(4, -146), hf=(16, -148), fn=(-19, -4), ff=(9, -4))
    back = lerp(up, dict(up, sh=(-9, -90), hn=(-16, -143), hf=(-4, -147)), 1.0)
    out += through([low, low, lerp(low, up, 0.55), up, back], 14)
    fling = dict(hip=(-6, -36), sh=(14, -84), head=(16, -4), tilt=0.15, jaw=1.1, hn=(60, -104), hf=(64, -108), fn=(-21, -4), ff=(16, -4))
    down = dict(hip=(-14, -36), sh=(21, -68), head=(20, 4), tilt=0.2, jaw=0.5, hn=(52, -30), hf=(55, -36), fn=(-22, -4), ff=(10, -4))
    walk0 = out[0]
    out += through([back, fling, down, lerp(down, walk0, 0.6)], 10)
    high = dict(hip=(-10, -40), sh=(0, -95), head=(12, -11), tilt=-0.3, jaw=1.0, hn=(10, -150), hf=(20, -152), fn=(-20, -4), ff=(6, -4))
    out += through([walk0, lerp(walk0, high, 0.6), high, dict(high, sh=(-3, -97))], 10)
    slam = dict(hip=(-19, -34), sh=(24, -56), head=(20, 6), tilt=0.3, jaw=1.1, hn=(44, -15), hf=(49, -14), fn=(-26, -4), ff=(-10, -4))
    out += through([lerp(high, slam, 0.55), slam], 3) + [slam, dict(slam, sh=(24, -54))] + through([slam, slam, lerp(slam, walk0, 0.8)], 7)
    howl = dict(hip=(-23, -37), sh=(17, -69), head=(19, -9), tilt=-0.55, jaw=1.35, hn=(30, -15), hf=(34, -13), fn=(-23, -4), ff=(-13, -4))
    out += through([walk0, lerp(walk0, dict(howl, sh=(19, -60), head=(20, 8), tilt=0.3), 1.0), howl], 6)
    out += [dict(howl, jaw=1.35 + 0.1 * math.sin(i * 1.9), sh=(17 + 0.5 * math.sin(i * 2.4), -69), tilt=-0.55 + 0.04 * math.sin(i * 1.3)) for i in range(10)]
    out.append(dict(hip=(-23, -30), sh=(22, -40), head=(24, 6), tilt=0.5, jaw=0.9, hn=(50, -14), hf=(56, -10), fn=(-40, -2), ff=(-46, 6), lie=True))
    assert len(out) == G_CELLS, len(out)
    return out


def gorilla_cell(pose):
    c = Canvas(230, 180, 105, 174)
    coat = Mat("#403e4a", fur(0.27, 0.07), spread=0.62, seed=11)
    far = Mat("#302e3a", fur(0.16, 0.05), spread=0.55, seed=23)
    silver = Mat("#73757f", fur(0.2, 0.08), spread=0.5, seed=31)
    skin, dark = Mat("#5d5250", spread=0.7, seed=3), Mat("#403a3e", spread=0.7, seed=5)
    raw = Mat(RAW, muscle, spread=0.75, seed=4)
    steel, rust = Mat("#7d828c", spread=0.9), Mat("#7a5238", spread=0.8)
    hip, sh = pose["hip"], pose["sh"]
    if pose.get("lie"):
        c.turned = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    a = math.atan2(sh[1] - hip[1], sh[0] - hip[0])
    ax, ay = math.cos(a), math.sin(a)        # 엉덩이에서 어깨로
    nx, ny = ay, -ax                          # 등 쪽

    def on(k, off):
        return (hip[0] + (sh[0] - hip[0]) * k + nx * off, hip[1] + (sh[1] - hip[1]) * k + ny * off)

    def leg(foot, m, s):
        at = (hip[0] + 3 * s, hip[1] + 4)
        knee, foot = joint(at, foot, *LEG, -1)
        c.limb(at, knee, 13.5, 9.5, m)
        c.limb(knee, foot, 9.0, 5.6, m)
        for k in range(3):  # 발가락
            c.limb((foot[0] + 7, foot[1] + 0.6 + k * 0.4), (foot[0] + 14 - k * 2.6, foot[1] + 2.0), 2.1, 1.5, dark if s < 0 else skin)
        c.limb((foot[0] - 4, foot[1] + 0.4), (foot[0] + 8, foot[1] + 0.6), 3.6, 3.0, dark if s < 0 else skin)
        tufts(c, knee, foot, 7.0, m, 4, 40, (-1, 0), 4.0)
        return knee

    def fist(w, e, m, r):
        b = math.atan2(w[1] - e[1], w[0] - e[0])
        if w[1] > -20:  # 땅을 짚으면 손마디가 아래로 선다
            b += (math.pi / 2 - b) * 0.75
        px, py = w[0] + math.cos(b) * r * 0.5, w[1] + math.sin(b) * r * 0.5
        c.limb(w, (px, py), r * 0.95, r, m)
        for k in range(4):  # 옆에서 본 주먹: 겹친 손마디
            q = (k - 1.5) / 1.5
            kx, ky = px + math.cos(b) * r * 0.62 - math.sin(b) * q * r * 0.62, py + math.sin(b) * r * 0.62 + math.cos(b) * q * r * 0.62
            c.limb((kx, ky), (kx + math.cos(b) * r * 0.3, ky + math.sin(b) * r * 0.3), r * 0.34, r * 0.28, m)

    def arm(hand, m, side, near):
        at = on(0.96, -3 if near else 1)
        at = (at[0] + (0 if near else 5), at[1] + (3 if near else 0))
        turn = 1 if hand[1] > at[1] - 20 else -1
        if pose.get("near_in"):
            turn = 1
        elbow, w = joint(at, (hand[0], hand[1]), *ARM, turn)
        g = 1.0 if near else 0.8
        if near:  # 비정상으로 부푼 팔: 가죽이 터져 근육이 드러났다
            c.limb(at, elbow, 15.5, 12.0, m)
            tufts(c, at, elbow, 12.0, m, 5, 60, (-0.8, 0.2), 5.0)
            mid = (elbow[0] * 0.7 + w[0] * 0.3, elbow[1] * 0.7 + w[1] * 0.3)
            c.limb(elbow, w, 13.5, 9.0, raw)
            c.limb(elbow, mid, 14.2, 14.6, raw)
            for q, r in ((0.12, 5.2), (0.34, 6.4), (0.6, 4.4)):  # 혹
                bx, by = elbow[0] + (w[0] - elbow[0]) * q, elbow[1] + (w[1] - elbow[1]) * q
                lx, ly = -(w[1] - elbow[1]) / 31, (w[0] - elbow[0]) / 31
                c.limb((bx - lx * 9, by - ly * 9), (bx - lx * 11, by - ly * 11), r, r * 0.8, Mat("#a5605a", muscle, seed=8))
                c.dot(bx - lx * 12 - 1, by - ly * 12 - 1, "#e8c070", 1.6, 1.4)
            for q in (0.0, 0.16):  # 팔꿈치를 뚫고 나온 뼈
                bx, by = elbow[0] + (at[0] - elbow[0]) * q, elbow[1] + (at[1] - elbow[1]) * q
                c.limb((bx - 8, by - 1), (bx - 19 + q * 20, by - 7), 2.6, 0.4, Mat(BONE))
            fist(w, elbow, skin, 9.6)
        else:
            c.limb(at, elbow, 12.5 , 10.0, m)
            c.limb(elbow, w, 10.5, 7.0, m)
            tufts(c, elbow, w, 9.0, m, 5, 70, (-1, 0), 4.0)
            fist(w, elbow, dark, 7.6)
            k = 0.86  # 끊어진 족쇄
            s = (elbow[0] + (w[0] - elbow[0]) * k, elbow[1] + (w[1] - elbow[1]) * k)
            t = (elbow[0] + (w[0] - elbow[0]) * (k - 0.13), elbow[1] + (w[1] - elbow[1]) * (k - 0.13))
            c.limb(t, s, 7.9, 7.6, rust)
            links((s[0] - 5, s[1] + 2), 4, 0.35)

    def links(p, n, sway):
        for i in range(n):
            q = (p[0] - sway * i, p[1] + i * 3.6)
            if q[1] > -1.5:
                q = (p[0] - sway * i - (q[1] + 1.5), -1.5)
            c.limb((q[0], q[1] - 1), (q[0], q[1] + 1.2), 1.9 if i % 2 else 1.3, 1.9 if i % 2 else 1.3, steel if i % 2 else rust)
            c.dot(q[0] - 0.4, q[1] - 0.4, "#1a1a22", 0.9, 1.2)

    arm(pose["hf"], far, 1, False)
    leg(pose["ff"], far, -1)
    # 몸통: 엉덩이보다 어깨가 훨씬 크고 등이 솟았다
    c.limb(on(0.0, 0), on(0.55, 1), 19.0, 23.0, silver)
    c.limb(on(0.35, -5), on(0.8, -4), 17.0, 19.5, coat)
    c.limb(on(0.5, 6), on(0.95, 4), 20.0, 23.0, coat)
    tufts(c, on(-0.1, 2), on(0.62, 7), 18.5, silver, 15, 80, (nx, ny), 5.0)
    tufts(c, on(0.6, 8), on(1.05, 6), 20.0, coat, 10, 90, (nx, ny), 5.0)
    # 썩어 벌어진 옆구리와 갈비뼈
    p = on(0.42, -6)
    c.limb((p[0] - ax * 7, p[1] - ay * 7), (p[0] + ax * 8, p[1] + ay * 8), 8.5, 9.0, Mat("#5a161c", spread=0.8, seed=6))
    for k in range(5):
        q = on(0.24 + k * 0.095, -6)
        c.line((q[0] + nx * 8 - ax * 1.5, q[1] + ny * 8 - ay * 1.5), (q[0] - nx * 8 + ax * 1.5, q[1] - ny * 8 + ay * 1.5), BONE, 1.7)
        c.line((q[0] + nx * 8 - ax * 0.4, q[1] + ny * 8 - ay * 0.4), (q[0] - nx * 8 + ax * 2.6, q[1] - ny * 8 + ay * 2.6), "#7a6e58", 0.7)
    # 등에 박힌 우리 철창 조각
    for k, long, lean in ((0.5, 27, -0.25), (0.62, 21, 0.1)):
        q = on(k, 17)
        tip = (q[0] + nx * long + ax * long * lean, q[1] + ny * long + ay * long * lean)
        c.limb(q, tip, 1.9, 1.9, rust)
        c.limb((tip[0] - 0.4, tip[1]), tip, 2.2, 2.0, steel)
        c.limb((q[0] - 2, q[1]), (q[0] + 2, q[1] + 1), 3.0, 2.4, Mat("#5a161c"))
    q0, q1 = on(0.45, 33), on(0.70, 31)
    c.limb(q0, q1, 1.6, 1.6, rust)
    leg(pose["fn"], coat, 1)

    # 머리
    hx, hy = sh[0] + pose["head"][0], sh[1] + pose["head"][1]
    t = pose["tilt"]
    ct, st = math.cos(t), math.sin(t)

    def h(x, y):
        return (hx + x * ct - y * st, hy + x * st + y * ct)
    jaw = pose["jaw"]
    neck = on(1.0, 2)
    c.limb(neck, h(-2, 1), 17.0, 11.0, coat)
    c.limb(h(-9, 9), h(-3, 13), 4.4, 4.0, steel)      # 목줄
    c.limb(h(-12, -8), h(-9, 9), 3.0, 4.0, steel)
    links(h(-3, 16), 6, 0.6 + 0.6 * math.sin(t))
    c.limb(h(-8, -5), h(-3, -13), 8.0, 4.6, coat)       # 솟은 정수리
    tufts(c, h(-10, -9), h(-3, -16), 3.0, coat, 5, 7, (-0.7, -0.7), 4.0)
    c.limb(h(-4, -1), h(2, -4), 10.5, 8.6, coat)
    c.limb(h(1, 7.5), h(7.5, 9.0 + 6.5 * jaw), 6.0, 4.6, dark)  # 아래턱
    if jaw > 0.25:
        c.limb(h(2, 5), h(8, 5.2 + 3.4 * jaw), 3.0 + jaw, 2.4 + 1.6 * jaw, Mat("#3a0c12"))
        c.limb(h(3, 6 + 3 * jaw), h(7.4, 6.4 + 4.2 * jaw), 1.4, 1.1, Mat("#8a3238"))
    c.limb(h(2.5, -2), h(5.5, 0.5), 7.0, 6.4, skin)       # 납작한 얼굴
    c.limb(h(5.5, 3.0), h(8.0, 3.4), 4.6, 4.2, skin)     # 윗입술
    c.limb(h(8.6, -0.8), h(10.6, 0.6), 2.0, 2.3, dark)    # 넓적한 코
    c.dot(*h(10.6, 0.2), "#0c0a10", 1.8, 1.4)
    c.limb(h(0.5, 3.6), h(6, 5.0), 2.6, 2.2, Mat("#6a1a20"))   # 찢어진 뺨 사이로 드러난 이
    for k in range(6):
        p = h(0.4 + k * 1.8, 4.6 + k * 0.3)
        c.limb(p, h(0.5 + k * 1.8, 7.2 + k * 0.25), 0.85, 0.6, Mat(BONE), False)
    c.limb(h(9.8, 6.0), h(10.2, 11.6), 1.6, 0.4, Mat("#e8dcb8"))   # 송곳니
    c.limb(h(8.0, 10.0 + 5.6 * jaw), h(8.4, 5.2 + 5.2 * jaw), 1.4, 0.4, Mat("#d8cca8"))
    c.limb(h(4.2, -3.6), h(7.4, -3.2), 2.0, 1.7, Mat("#140a10"), False)
    c.limb(h(0.5, -7.0), h(8.6, -6.2), 3.4, 3.0, dark)   # 튀어나온 눈두덩
    c.dot(*h(5.0, -4.0), "#ff5a2a", 2.4, 1.7)
    c.dot(*h(6.0, -3.8), "#ffe0a0", 1.0, 0.9)
    c.limb(h(-6, -11.5), h(-1, -11.5), 3.4, 2.8, Mat("#a89a80", spread=0.55, seed=9))  # 벗겨진 머리뼈
    c.line(h(-6, -13), h(-2, -10), "#5a4a3a", 0.8)
    c.limb(h(-6.5, -2), h(-6.2, 0.4), 2.5, 2.1, dark)       # 귀
    arm(pose["hn"], coat, 1, True)
    im = c.image()
    legs = min(0, hip[1] + 8)
    if pose.get("lie"):
        low = Image.new("RGBA", im.size)
        low.paste(im, (0, 175 * K - im.getbbox()[3]))
        im = low
    top = min(hip[1], sh[1]) - 24
    left, right = min(hip[0] - 18, sh[0] - 20), max(hip[0] + 18, sh[0] + 20)
    (x0, y0), (x1, y1) = h(-8, -14), h(13, 12)
    return im, [(min(x0, x1) - 1, min(y0, y1) - 1, max(x0, x1) + 2, max(y0, y1) + 2), (left, top, right, legs), (hip[0] - 20, legs, hip[0] + 24, 0)]


# --- 원숭이 -------------------------------------------------------------------

MONKEYS = [
    dict(seed=5, kind="macaque", fur="#786a5a", face="#b4544c", s=1.0, arm=(8.6, 8.2), leg=(7.4, 7.6), fat=1.05, tail=4),   # 일본원숭이
    dict(seed=9, kind="baboon", fur="#80764e", face="#4c4452", s=1.14, arm=(9.4, 9.2), leg=(8.4, 8.6), fat=1.08, tail=17),  # 개코원숭이
    dict(seed=14, kind="chimp", fur="#3c3a44", face="#a88a78", s=1.16, arm=(11.0, 10.8), leg=(7.8, 7.6), fat=1.06, tail=0),  # 침팬지
]
M_SETS = {"run": 0, "hang": 24, "hangs": 16, "crouch": 40, "crouches": 6, "leap": 46, "leaps": 12, "land": 58, "lands": 6, "grab": 64, "grabs": 8,
          "bite": 72, "wind": 5, "hit": 6, "hurt": 83, "hurts": 5, "tumble": 88, "tumbles": 14, "lie": 101, "walk": 24, "gaits": 1, "cycles": [54.0]}
M_CELLS = 102


def monkey_poses(b):
    out = []
    s = b["s"]
    up = (b["arm"][0] + b["arm"][1]) / 16.8 * 0.5 + 0.5

    def at(x, y):
        return (x * s, y * s * up)
    for i in range(24):  # 네 발로 뛴다: 뒷발로 차고 앞손으로 받는다
        ph = i / 24 * TAU
        q, r = math.sin(ph), math.cos(ph)
        g = lambda o, x, reach: step(ph + o, reach * s, 6 * s, x * s, -1.4)
        out.append(dict(hip=at(-8 + 1.4 * q, -14.5 - 2.6 * r), sh=at(8 + 1.8 * q, -16 + 2.4 * r), head=at(6, -4 - 1.0 * r), tilt=0.05 - 0.14 * r, jaw=0.35, tail=0.5 * r,
                        hn=g(0.0, 9, 9), hf=g(0.6, 11, 9), fn=g(math.pi, -6, 10), ff=g(math.pi + 0.6, -4, 10)))
    for i in range(16):  # 한 손으로 매달려 흔들린다. 매달린 손이 발끝 자리(0, 0)다
        q = math.sin(i / 16 * TAU)
        reach = (b["arm"][0] + b["arm"][1]) * 0.97
        sx, sy = 3.4 * q * s, reach
        out.append(dict(hip=(sx + 4 * q * s - 3 * s, sy + 14 * s), sh=(sx, sy + 1 * s), head=(5 * s, 0.5 * s), tilt=0.25 + 0.1 * q, jaw=0.5 + 0.3 * q, tail=0.3 * q, hang=True,
                        hn=(0, 0), hf=(sx + 6 * s, sy + 13 * s), fn=(sx + 4 * s + 4 * q * s, sy + 24 * s), ff=(sx - 1 * s + 6 * q * s, sy + 26 * s)))
    stand = dict(hip=at(-8, -14), sh=at(8, -16), head=at(6, -4), tilt=0.0, jaw=0.3, tail=0.0, hn=at(9, 0), hf=at(12, 0), fn=at(-8, 0), ff=at(-4, 0))
    stand = {k: ((v[0], -1.4) if k in ("hn", "hf", "fn", "ff") else v) for k, v in stand.items()}
    low = dict(stand, hip=at(-9, -9), sh=at(6, -10), head=at(7, -2), tilt=0.05, jaw=1.0, tail=0.9)
    out += through([stand, low, dict(low, hip=at(-10, -8.5))], 6)
    fly = dict(hip=at(-9, -13), sh=at(5, -20), head=at(6, -4), tilt=-0.2, jaw=1.2, tail=-0.5, hn=at(20, -26), hf=at(21, -19), fn=at(-19, -6), ff=at(-17, -2))
    reach = dict(fly, hip=at(-6, -16), sh=at(6, -18), hn=at(21, -17), hf=at(22, -13), fn=at(4, -3), ff=at(8, -5), tilt=0.05)
    out += through([fly, dict(fly, tilt=-0.1), reach], 12)
    out += through([dict(low, jaw=0.4), dict(low, sh=at(8, -11)), stand], 6)
    pick = dict(stand, hip=at(-7, -13), sh=at(7, -11), head=at(7, 0), tilt=0.45, hn=at(17, -1.5), tail=0.4)
    keep = dict(stand, sh=at(5, -19), hn=at(12, -15), tilt=0.0)
    out += through([stand, pick, pick, keep], 8)
    rear = dict(hip=at(-7, -12), sh=at(1, -23), head=at(5, -4), tilt=-0.3, jaw=1.2, tail=0.2, hn=at(2, -36), hf=at(7, -34), fn=(-9 * s, -1.4), ff=(-3 * s, -1.4))
    claw = dict(hip=at(-4, -13), sh=at(9, -17), head=at(7, -3), tilt=0.15, jaw=0.5, tail=-0.4, hn=at(22, -10), hf=at(19, -7), fn=(-10 * s, -1.4), ff=(0, -1.4))
    out += through([stand, rear, rear], 5) + through([lerp(rear, claw, 0.6), claw, claw, lerp(claw, stand, 0.7)], 6)
    ouch = dict(hip=at(-7, -13), sh=at(3, -19), head=at(3, -5), tilt=-0.5, jaw=1.2, tail=0.7, hn=at(12, -20), hf=at(13, -8), fn=(-10 * s, -1.4), ff=(-5 * s, -1.4))
    out += [lerp(stand, ouch, k) for k in (0.75, 1.0, 0.82, 0.55, 0.27)]
    ball = dict(hip=(-6 * s, 4 * s), sh=(5 * s, -2 * s), head=(4 * s, -3 * s), tilt=0.2, jaw=0.9, tail=0.2, hn=(16 * s, 4 * s), hf=(12 * s, 9 * s), fn=(-15 * s, 12 * s), ff=(-9 * s, 14 * s))
    n = M_SETS["tumbles"]
    out += [dict(ball, turn=-math.pi * (1.0 if i == n - 1 else 2 * i / (n - 1) * 1.5), hn=(16 * s, (4 - 3 * math.sin(i)) * s)) for i in range(n - 1)]
    out.append(dict(ball, hip=(-7 * s, 0), sh=(6 * s, 1 * s), head=(7 * s, 2 * s), tilt=0.1, hn=(15 * s, 9 * s), hf=(20 * s, -5 * s), fn=(-15 * s, 11 * s), ff=(-20 * s, 3 * s), turn=math.pi))
    assert len(out) == M_CELLS, len(out)
    return out


def monkey_cell(b, pose):
    c = Canvas(88, 96, 44, 72) if not pose.get("hang") else Canvas(88, 96, 44, 72)
    s, f, seed = b["s"], b["fat"] * b["s"], b["seed"]
    coat, far = Mat(b["fur"], fur(0.3, 0.2), spread=0.75, seed=seed), Mat(b["fur"], fur(0.16, 0.1), spread=0.5, seed=seed + 3)
    far.ramp = (far.ramp * 0.72).astype(int)
    skin, bare = Mat(b["face"], spread=0.6), Mat("#6a5850" if b["kind"] != "chimp" else "#7a685e", spread=0.6)
    if "turn" in pose:
        c.turned = (math.cos(pose["turn"]), math.sin(pose["turn"]), 0.0, 0.0, 0.0, -18 * s)
    elif pose.get("hang"):  # 매달린 손이 그림의 기준점보다 위에 온다
        c.turned = (1.0, 0.0, 0.0, 0.0, 0.0, -60.0)
    hip, sh = pose["hip"], pose["sh"]

    def limb4(root, end, l, side, m, r0, r1, foot):
        mid, end = joint(root, end, l[0], l[1], side)
        c.limb(root, mid, r0 * f, r0 * f * 0.8, m)
        c.limb(mid, end, r0 * f * 0.78, r1 * f, m)
        b_ = math.atan2(end[1] - mid[1], end[0] - mid[0])
        flat = foot and end[1] > -3 and "turn" not in pose and not pose.get("hang")
        dx, dy = (1.0, 0.12) if flat else (math.cos(b_), math.sin(b_))
        for k in (-0.5, 0.1, 0.7):  # 길고 굽은 손가락
            c.limb(end, (end[0] + dx * 3.4 * s - dy * k * 2.4 * s, end[1] + dy * 3.4 * s + dx * k * 2.4 * s), 1.15 * s, 0.7 * s, bare)
        return mid, end

    hold = pose.get("hang")
    limb4((sh[0] + 1, sh[1] + 1), pose["hf"], b["arm"], 1, far, 2.7, 1.7, True)
    limb4((hip[0] + 1, hip[1]), pose["ff"], b["leg"], -1, far, 3.5, 1.8, True)
    if b["tail"]:
        p, a = (hip[0] - 3 * s, hip[1] - 2 * s), -2.2 + pose["tail"] * 0.5
        for k in range(6):
            q = (p[0] + math.sin(a) * b["tail"] * s / 6, p[1] + math.cos(a) * b["tail"] * s / 6)
            c.limb(p, q, (1.7 - k * 0.12) * s, (1.6 - k * 0.12) * s, coat)
            p, a = q, a + (0.34 if b["kind"] == "baboon" else 0.1) + pose["tail"] * 0.12
    c.limb(hip, ((hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2), 5.2 * f, 5.0 * f, coat)
    c.limb(((hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2), sh, 5.0 * f, 6.0 * f, coat)
    if b["kind"] != "chimp":  # 붉은 엉덩이
        c.limb((hip[0] - 4.2 * f, hip[1] + 0.6), (hip[0] - 4.4 * f, hip[1] + 2.6), 2.0 * s, 1.7 * s, Mat("#b8504e"))
    ax, ay = sh[0] - hip[0], sh[1] - hip[1]
    d = max(1.0, math.hypot(ax, ay))
    ax, ay = ax / d, ay / d
    m = (hip[0] * 0.55 + sh[0] * 0.45, hip[1] * 0.55 + sh[1] * 0.45)
    c.limb((m[0] - ax * 2, m[1] - ay * 2 + 1), (m[0] + ax * 3, m[1] + ay * 3 + 1), 3.0 * f, 3.0 * f, Mat("#611820"))
    for k in range(4):
        q = (m[0] + ax * (k * 2.0 - 2.6) * s, m[1] + ay * (k * 2.0 - 2.6) * s + 1)
        c.line((q[0] + ay * 2.6 * f, q[1] - ax * 2.6 * f), (q[0] - ay * 2.6 * f, q[1] + ax * 2.6 * f), BONE, 0.9)
    tufts(c, hip, sh, 5.0 * f, coat, 6, seed, (ay, -ax), 2.8 * s)

    hx, hy = sh[0] + pose["head"][0], sh[1] + pose["head"][1]
    ct, st = math.cos(pose["tilt"]), math.sin(pose["tilt"])
    r = 1.0 * s

    def h(x, y):
        return (hx + (x * ct - y * st) * r, hy + (x * st + y * ct) * r)
    jaw = pose["jaw"]
    c.limb(sh, h(-1, 1), 4.6 * f, 4.0 * f, coat)
    kind = b["kind"]
    c.limb(h(-1.4, -1.4), h(1.2, -1.8), 5.2 * r, 4.7 * r, coat)
    if kind == "baboon":  # 갈기와 긴 주둥이
        tufts(c, h(-5, -4), h(-5, 5), 3.0 * r, Mat("#9a905e", fur(), seed=4), 7, 3, (-1, 0.2), 5.0 * s)
        c.limb(h(2, 3.4), h(9.4, 3.8 + 3.4 * jaw), 1.9 * r, 1.5 * r, Mat("#3a343e"))
        c.limb(h(2.4, 2.4), h(8.4, 2.6 + 1.7 * jaw), 1.3 * r, (0.7 + 0.8 * jaw) * r, Mat("#4a0e16"), False)
        c.limb(h(1.8, 0), h(10.4, 1.0), 3.0 * r, 2.3 * r, skin)
        c.line(h(3.4, -1.0), h(9.6, -0.4), "#b0545a", 1.0 * r)
        c.dot(*h(11.6, 0), "#120e14", 1.2, 1.2)
        teeth, x0, x1 = 3.0, 4.0, 10.2
    else:
        c.limb(h(1.6, 2.8), h(4.6, 3.4 + 2.4 * jaw), 2.4 * r, 1.8 * r, bare if kind == "chimp" else skin)
        c.limb(h(2.6, 2.0), h(5.2, 2.2 + 1.4 * jaw), 1.4 * r, (0.8 + 0.8 * jaw) * r, Mat("#4a0e16"), False)
        c.limb(h(1.4, -1.6), h(3.0, -0.6), 3.6 * r, 3.2 * r, skin)
        c.limb(h(3.4, 0.4), h(5.6 if kind == "macaque" else 6.4, 1.0), 2.4 * r, 2.0 * r, skin)
        c.dot(*h(6.6 if kind == "macaque" else 7.6, -0.4), "#1c1014", 0.9, 0.8)
        teeth, x0, x1 = 2.4, 3.6, 6.4
        if kind == "macaque":  # 볼털
            tufts(c, h(-1.6, -1), h(-0.6, 4.4), 2.4 * r, coat, 5, 8, (-0.6, 0.5), 3.6 * s)
        else:
            c.limb(h(-2.4, -1.4), h(-2.2, 0.4), 2.3 * r, 2.1 * r, skin)
            c.dot(*h(-2.6, -0.6), "#5a4038", 1.2, 1.4)
    n = 3 if kind != "baboon" else 5
    for k in range(n):
        c.dot(*h(x0 + (x1 - x0) * k / (n - 1), teeth), "#e0d6b8", 0.8, 1.0)
    c.limb(h(x1 - 0.4, teeth - 0.2), h(x1 - 0.2, teeth + 2.8), 0.8 * r, 0.3, Mat("#e8dfc4"), False)
    c.limb(h(0.8, -3.6), h(5.0, -3.0), 1.3 * r, 1.1 * r, coat)
    c.limb(h(2.6, -1.9), h(4.2, -1.8), 1.2 * r, 0.9 * r, Mat("#1a0e14"), False)
    c.dot(*h(3.2, -2.4), "#ffb030", 1.7, 1.3)
    c.dot(*h(4.0, -2.2), "#fff0c0", 0.7, 0.7)
    c.limb(h(-3.4, -4.6), h(-1.8, -5.4), 1.3 * r, 1.0 * r, Mat("#5e1c24", spread=0.6))  # 머리 상처
    limb4((hip[0] - 0.6, hip[1] + 0.6), pose["fn"], b["leg"], -1, coat, 3.9, 2.0, True)
    side = 1 if not hold else -1
    _, wrist = limb4((sh[0] - 1, sh[1] + 0.6), pose["hn"], b["arm"], side, coat, 3.1, 1.9, True)
    im = c.image()
    if "turn" in pose:
        low = Image.new("RGBA", im.size)
        low.paste(im, (0, 73 * K - im.getbbox()[3]))
        im = low
    off = c.at((0, 0)) if c.turned else (0, 0)
    hx, hy = hx + off[0], hy + off[1]
    x0, x1 = min(hip[0], sh[0]) - 5 * f + off[0], max(hip[0], sh[0]) + 5 * f + off[0]
    y0, y1 = min(hip[1], sh[1]) - 5.5 * f + off[1], max(hip[1], sh[1]) + 5 * f + off[1]
    far_ = 10.5 if kind == "baboon" else 7.5
    boxes = [(hx - 5.5 * r, hy - 7 * r, hx + far_ * r, hy + 5 * r), (x0, y0, x1, y1), (x0, y1, x1, max(y1 + 3, 0.0 if not hold else y1 + 12))]
    return im, boxes, (wrist[0] + off[0], wrist[1] + off[1])


# --- 묶어서 내보내기 ----------------------------------------------------------

def job(k):
    kind, *rest = _JOBS[k]
    return gorilla_cell(*rest) if kind == "g" else monkey_cell(*rest)


_JOBS = []


def draw_all(jobs):
    import multiprocessing
    import os
    _JOBS[:] = jobs
    with multiprocessing.get_context("fork").Pool(os.cpu_count()) as pool:
        return pool.map(job, range(len(jobs)), 4)


def gorilla(G):
    cells = draw_all([("g", p) for p in gorilla_poses()])
    G.SETS["boss10"] = {**G_SETS, "gaits": 1, "cycles": [56.0, 96.0]}
    G.SETS["boss10"].update(walk=24, step=24)
    G.HIT.setdefault("boss10", []).append([[G.box(*r) for r in hits] for _, hits in cells])
    G.sheet([[im for im, _ in cells]], "boss10.png")


def monkeys(G):
    rows = []
    G.SETS["monkey"] = dict(M_SETS)
    for b in MONKEYS:
        cells = draw_all([("m", b, p) for p in monkey_poses(b)])
        rows.append([im for im, _, _ in cells])
        G.HIT.setdefault("monkey", []).append([[G.box(*r) for r in hits] for _, hits, _ in cells])
        G.HANDS.setdefault("monkey", []).append([(round(x, 1), round(y, 1), 0) for _, _, (x, y) in cells])
    G.sheet(rows, "monkey.png")
