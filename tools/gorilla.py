"""10일 보스 변이 고릴라. flat.py의 붓으로 평평한 색면만 써서 그린다. apes.py 가 부른다."""
import math

from PIL import Image

import flat
from apes import ARM, LEG, joint, lerp
from flat import Ink, ring, tube
from hands import dorsal
from pixel import K, noise
from sculpt import Clay, Skin, fibre, of

FUR = Ink("#15151d", "#2e2e39", "#474753", "#6a6a76")
FAR = Ink("#0f0f16", "#20202a", "#30303b", "#3e3e4a")
SILVER = Ink("#1c1d24", "#5b5f69", "#8a8e97", "#b9bcc0")
HIDE = Ink("#1b161c", "#4a4145", "#70645f", "#94867a")
HIDE2 = Ink("#141118", "#2f292f", "#4a4144", "#62564f")
MEAT = Ink("#2c0a10", "#5a161c", "#882a2c", "#b4524a")
BONE = Ink("#3a2c28", "#8c7a62", "#c2b48f", "#e6dcbc")
RUST = Ink("#1c1210", "#4c3022", "#7c5236", "#a87a4e")
STEEL = Ink("#15161c", "#40444e", "#6c717c", "#a4a9b2")


BLOOD = ("#8c1a20", "#b02a2a")


def splats(c, m, spots, seed):
    """살이 드러나 피로 물든 얼룩. 네모난 덩어리로 찍는다"""
    for n, (x, y, r) in enumerate(spots):
        for k in range(int(r * 5)):
            a, q = noise(k, n, seed) * math.tau, float(noise(k, n, seed + 1)) ** 0.7 * r
            c.dots([(x + math.cos(a) * q * 0.8, y + math.sin(a) * q)], BLOOD[k % 5 == 0], 2 * K if q < r * 0.6 else K, m)


def cell(pose):
    c = Clay(230, 180, 105, 174)
    hip, sh = pose["hip"], pose["sh"]
    a = math.atan2(sh[1] - hip[1], sh[0] - hip[0])
    ax, ay = math.cos(a), math.sin(a)
    nx, ny = ay, -ax
    long = math.hypot(sh[0] - hip[0], sh[1] - hip[1])

    def on(k, off):
        return (hip[0] + ax * long * k + nx * off, hip[1] + ay * long * k + ny * off)

    def leg(foot, ink, skin, s):
        at = (hip[0] + 2 * s, hip[1] + 2)
        knee, foot = joint(at, foot, *LEG, -1)
        fx, fy = foot
        # 발: 발가락 넷이 갈라진 평평한 발
        g = min(0.0, fy + 4)  # 발바닥. 든 발은 발째로 뜬다
        sole = ring([(fx - 6, fy - 5), (fx - 8.5, fy - 1), (fx - 8, g - 0.6), (fx, g), (fx + 9, g), (fx + 9.5, g - 3.4), (fx + 5, fy - 3)], 4)
        m = c.part(sole, skin, 0.3, 1)
        for k in range(3):  # 발가락 하나하나
            x = fx + 13 - k * 3.6
            o = c.part(ring([(x - 3, g - 4.8 - k * 0.3), (x + 0.8, g - 4.2 - k * 0.3), (x + 2.2, g - 2.2), (x + 1.6, g), (x - 2.6, g)], 4), skin, 0.35, 1)
            c.fill([(x + 0.7, g - 3.0), (x + 2.2, g - 2.2), (x + 1.8, g - 1)], "#1a161a", o)
        t = tube([(at[0] - 2, at[1] - 8), at, lerp(at, knee, 0.6), knee, lerp(knee, foot, 0.55), (fx, fy - 1)], [(9, 8), (15, 13), (13, 12), (9.5, 9), (8, 6.5), (5.5, 5)], cap=True)
        m = c.part(t, ink, 0.32, 2 if s > 0 else 0, tuft=9, seed=5 + s)
        if s > 0:
            splats(c, m, [(*lerp(at, knee, 0.5), 5), (*lerp(knee, foot, 0.5), 5)], 9)
        if s > 0:
            back = [lerp(knee, foot, q / 6) for q in range(7)]
            pass

    def fist(w, e, skin, r):
        dark = Skin(of(skin).ramp * 0.74, None, 0)
        b = math.atan2(w[1] - e[1], w[0] - e[0])
        if w[1] > -20:
            b += (math.pi / 2 - b) * 0.8
        ux, uy = math.cos(b), math.sin(b)
        px, py = -uy, ux

        def q(f, s):
            return (w[0] + ux * f * r + px * s * r, w[1] + uy * f * r + py * s * r)
        turn = math.pi / 2 - b
        for kind, poly in dorsal(q(-0.35, 0), turn, r * 1.05, 1.4):
            if kind in ("knuckle", "joint"):
                c.dots(poly, skin.light, 2, None)
                continue
            c.part(poly, dark if kind == "far" else skin)

    def arm(hand, near):
        at = on(0.93, -5) if near else on(0.97, 0)
        roll = pose.get("roll", 0.0)
        at = (at[0] + roll, at[1] - abs(roll) * 0.25) if near else (at[0] + 7 - roll, at[1] + abs(roll) * 0.15)
        side = 1 if hand[1] > at[1] - 20 or pose.get("near_in") else -1
        if hand[1] < at[1] - 34:  # 머리 위로 들 때는 두 팔꿈치가 바깥으로 벌어진다
            side = -1 if near else 1
        elbow, w = joint(at, hand, *ARM, side)
        ink, skin = (FUR, HIDE) if near else (FAR, HIDE2)
        if near:
            sh_ = tube([(at[0] - ax * 4, at[1] - 9), at, lerp(at, elbow, 0.5), lerp(at, elbow, 0.92)], [(12, 12), (16, 16), (14.5, 14.5), (12, 12)], cap=True)
            fore = tube([lerp(at, elbow, 0.86), elbow, lerp(elbow, w, 0.3), lerp(elbow, w, 0.7), w], [(12, 12), (14, 15), (16, 15), (12, 11), (8, 8)])
            m = c.part(fore, MEAT, 0.32, 2)
            fx, fy = (w[0] - elbow[0]) / 31, (w[1] - elbow[1]) / 31
            sx, sy = -fy, fx
            # 힘줄 세 가닥과 부어오른 혹
            for s in (-7, -1, 6):
                c.line(flat.curve([(elbow[0] + fx * f + sx * (s + d), elbow[1] + fy * f + sy * (s + d)) for f, d in ((-6, 2), (6, 0), (16, 0.6), (27, 2 if s < 0 else -2))]), MEAT.shade if s != -1 else MEAT.light, 1, m)
            for f, s, r in ((9, -13, 4.2), (17, -12, 3.2)):
                x, y = elbow[0] + fx * f + sx * s, elbow[1] + fy * f + sy * s
                o = c.part(ring([(x + math.cos(t) * r, y + math.sin(t) * r * 0.86) for t in [i / 8 * math.tau for i in range(8)]]), MEAT, 0.34, 2)
                c.dots([(x - 1, y - 1.5)], "#c9a66a", 2, o)
            fist(w, elbow, skin, 9.5)
            m = c.part(sh_, ink, 0.32, 3, tuft=11, seed=2)
            splats(c, m, [(*lerp(at, elbow, 0.05), 5), (*lerp(at, elbow, 0.62), 7)], 4)
            ex, ey = lerp(at, elbow, 0.93)
            ux, uy = (elbow[0] - at[0]) / 31, (elbow[1] - at[1]) / 31
            for k in range(6):  # 팔꿈치에서 찢긴 가죽 끝
                s = -12 + k * 4.6
                c.part([(ex - uy * s, ey + ux * s), (ex - uy * (s + 2.6) + ux * (5 + 3 * (k % 2)), ey + ux * (s + 2.6) + uy * (5 + 3 * (k % 2))), (ex - uy * (s + 5), ey + ux * (s + 5))], ink, 0, 0, rim=False)
            for q, l in ((0.02, 13), (0.2, 9)):  # 뚫고 나온 뼈
                bx, by = elbow[0] - fx * 10 + ux * (q * -30), elbow[1] - fy * 10 + uy * (q * -30)
                c.part([(bx - ux * 3, by - uy * 3), (bx - fx * l, by - fy * l), (bx + ux * 3, by + uy * 3)], BONE, 0.45, 0)
        else:
            t = tube([(at[0], at[1] - 6), at, lerp(at, elbow, 0.55), elbow, lerp(elbow, w, 0.4), w], [(9, 10), (13, 13), (12, 12), (10, 10.5), (10, 10), (6.5, 6.5)])
            fist(w, elbow, skin, 8.0)
            c.part(t, ink, 0.34, 0, tuft=8, seed=9)
            s, e = lerp(elbow, w, 0.95), lerp(elbow, w, 0.76)  # 끊어진 족쇄
            c.part(tube([e, s], [8, 7.6]), RUST, 0.35, 2)
            links((s[0] - 5, s[1] + 3), 4, 0.4)

    def links(p, n, sway):
        for i in range(n):
            x, y = p[0] - sway * i, p[1] + i * 4.2
            if y > -3:
                x, y = x - (y + 3), -3
            if i % 2:
                c.part([(x - 0.9, y - 2.4), (x + 0.9, y - 2.4), (x + 0.9, y + 2.4), (x - 0.9, y + 2.4)], STEEL, 0.0, 0)
            else:
                m = c.part([(x - 2.2, y - 1.8), (x - 1, y - 2.8), (x + 1, y - 2.8), (x + 2.2, y - 1.8), (x + 2.2, y + 1.8), (x + 1, y + 2.8), (x - 1, y + 2.8), (x - 2.2, y + 1.8)], STEEL, 0.35, 1)
                c.line([(x, y - 1.2), (x, y + 1.2)], "#0b0a10", 1, m)

    arm(pose["hf"], False)
    leg(pose["ff"], FAR, HIDE2, -1)
    # 몸통은 한 덩어리: 굽은 등, 처진 배
    body = ring([on(-0.36, -8), on(-0.42, 6), on(-0.12, 19), on(0.28, 24), on(0.68, 28), on(1.02, 22), on(1.26, 8), on(1.2, -10), on(0.85, -20), on(0.4, -22), on(-0.05, -18)])
    back = [on(-0.4, 8), on(-0.24, 15), on(-0.1, 19.5), on(0.1, 22), on(0.28, 24), on(0.48, 26.5), on(0.68, 28), on(0.86, 26), on(1.02, 22)]
    c.tufts(flat.curve(back), SILVER, 2.6, 5.5, -2.0, 3)
    m = c.part(body, FUR, 0.3, 3, tuft=13, seed=1)
    # 등의 은빛 털: 톱니로 끊기는 한 면
    saddle = [on(-0.42, 6), on(-0.12, 19), on(0.28, 24.2), on(0.7, 28.2), on(0.8, 20)]
    zig = [on(0.78 - i * 0.075 - (0.09 if i % 2 else 0), (15 if i % 2 == 0 else 7) - i * 0.5) for i in range(14)]
    s = c.mask(ring([on(-0.44, 2), on(-0.12, 20), on(0.28, 25), on(0.7, 29), on(0.84, 21)], 4) , saddle + zig) & m
    lo = c.mask([on(-0.6, 1), on(-0.5, 10), on(-0.1, 14), on(0.3, 17), on(0.8, 20)] + zig) & s
    c.px[s] = SILVER.base
    c.px[lo] = SILVER.shade
    top = c.mask([on(-0.42, 7), on(-0.12, 19.4), on(0.28, 24.4), on(0.7, 28.4), on(0.78, 25), on(0.4, 22.5), on(0.0, 18.5), on(-0.3, 10)]) & s
    c.px[top] = SILVER.light
    # 옆구리: 찢어진 구멍 하나와 갈비뼈
    hole = ring([on(0.02, -2), on(0.14, 5), on(0.42, 6), on(0.62, 1), on(0.6, -9), on(0.36, -15), on(0.1, -12)], 5)
    h = c.part(hole, Ink("#1a060c", "#2c0a12", "#4a121a", "#4a121a"), 0.5, 0)
    for k in range(4):
        t = 0.13 + k * 0.125
        c.part(tube([on(t, 5), on(t + 0.05, -3), on(t + 0.01, -12 + abs(k - 1.5) * 1.2)], [1.5, 1.7, 0.9], 5), BONE, 0.4, 0)
    # 썩어 벗겨진 살점 두 군데
    for k, o, r in ((0.98, 10, 6.5), (0.76, 15, 4.0)):
        x, y = on(k, o)
        w = c.part(ring([(x + math.cos(t) * r * (1 + 0.3 * math.sin(t * 3 + k)), y + math.sin(t) * r * 0.62) for t in [i / 9 * math.tau for i in range(9)]], 3), MEAT, 0.4, 0)
    splats(c, m, [(*on(0.05, 8), 6), (*on(0.8, 12), 6), (*on(-0.25, 4), 5)], 2)
    # 등에 박힌 우리 철창
    for k, l, lean in ((0.46, 23, -0.3), (0.62, 18, 0.12)):
        q = on(k, 22)
        tip = (q[0] + (nx + ax * lean) * l, q[1] + (ny + ay * lean) * l)
        c.part(tube([q, tip], [1.3, 1.3], 2), STEEL, 0.45, 0)
        c.line([lerp(q, tip, 0.55), lerp(q, tip, 0.8)], RUST.base, 2)
        c.part([(q[0] - 3.5, q[1] - 0.5), (q[0], q[1] - 2), (q[0] + 3.5, q[1]), (q[0] + 1.5, q[1] + 2), (q[0] + 0.5, q[1] + 6), (q[0] - 1, q[1] + 2)], MEAT, 0.5, 0, rim=False)
    c.part(tube([on(0.36, 36), on(0.74, 34)], [1.2, 1.2], 2), STEEL, 0.45, 0)
    leg(pose["fn"], FUR, HIDE, 1)
    h = head(c, pose, sh, on, links)
    arm(pose["hn"], True)
    im = c.image(rim="#93a9c4")
    legs = min(0, hip[1] + 8)
    sink = pose.get("sink", 0.0)
    if sink:  # 무너지며 바닥에 닿는다
        low = Image.new("RGBA", im.size)
        low.paste(im, (0, round((175 * K - im.getbbox()[3]) * sink)))
        im = low
    top = min(hip[1], sh[1]) - 24
    left, right = min(hip[0] - 18, sh[0] - 20), max(hip[0] + 18, sh[0] + 20)
    (x0, y0), (x1, y1) = h(-8, -14), h(13, 12)
    return im, [(min(x0, x1) - 1, min(y0, y1) - 1, max(x0, x1) + 2, max(y0, y1) + 2), (left, top, right, legs), (hip[0] - 20, legs, hip[0] + 24, 0)]


def head(c, pose, sh, on, links):
    hx, hy = sh[0] + pose["head"][0], sh[1] + pose["head"][1]
    ct, st = math.cos(pose["tilt"]), math.sin(pose["tilt"])
    jaw = pose["jaw"]

    def h(x, y):
        return (hx + x * ct - y * st, hy + x * st + y * ct)

    def hh(*pts):
        return [h(*p) for p in pts]
    # 목과 어깨에서 이어지는 뒷머리
    c.part(ring([on(1.06, 21), h(-10, -13), h(-2, -8), h(-1, 9), h(-6, 14), on(1.12, -12), on(0.9, 0)]), FUR, 0.32, 3, tuft=9, seed=6, rim=False)
    # 끊어진 목줄
    c.part(hh((-15, 3), (-10, 0), (-1, 13), (-4, 17)), STEEL, 0.35, 2)
    links(h(-3, 18), 5, 0.6)
    # 아래턱과 입안
    if jaw > 0.2:
        c.fill(hh((0, 3), (12, 5), (11, 6 + 5 * jaw), (2, 7 + 5 * jaw)), "#2c0a12")
        c.fill(hh((3, 6 + 4 * jaw), (9, 5.5 + 4.5 * jaw), (10, 6.5 + 5 * jaw), (3, 8 + 5 * jaw)), "#7c2a32")
    d = 6.5 * jaw
    c.part(hh((-5, 3), (-1, 6), (3, 7.5 + d), (11, 5.5 + d), (12.5, 7.5 + d), (10, 12 + d), (3, 13 + d), (-4, 10)), HIDE2, 0.3, 1)
    for k, t in ((4.5, 2.4), (6.5, 2.0), (9.8, 4.6)):
        c.part(hh((k - 1, 7 + d), (k, 7 + d - t), (k + 1, 7 + d)), BONE, 0, 0, rim=False)
    # 머리: 정수리가 뾰족하게 솟고 이마가 눌렸다
    c.tufts(hh((-11, -2), (-11, -8), (-8, -14), (-3, -16)), FUR, 2.4, 4, -1.5, 8)
    c.part(ring(hh((-11, 3), (-11, -7), (-7, -14), (-2.5, -16), (2, -11.5), (7, -8), (6, 0), (0, 6), (-6, 7)), 4), FUR, 0.3, 3, tuft=10, seed=3)
    # 얼굴 가죽
    f = c.part(hh((0, -7), (9, -7.6), (9.6, -3.5), (12.5, 0), (13.2, 3), (12.4, 6), (8, 6.4), (3, 5.4), (-1, 2), (-1.6, -3)), HIDE, 0.22, 1)
    c.fill(hh((10.6, -1.6), (13.2, -0.2), (13.4, 2.0), (11, 1.8)), HIDE2.base, f)    # 코
    c.dots(hh((12, 0.8), (12.6, 0.8)), "#0b0a10", 2, f)
    c.line(hh((8.6, -2.4), (9.8, 0.2), (9.4, 2.4)), HIDE.shade, 1, f)
    # 찢어진 뺨: 이가 다 드러난다
    c.fill(hh((-1.5, 2.6), (5, 3.2), (12.6, 4.4), (12.4, 7.2), (6, 7.4), (0, 6)), "#5a1820")
    c.fill(hh((-0.4, 3.6), (12, 5), (11.8, 7), (0, 6)), "#e2d6b0")
    for k in range(5):  # 이 사이
        t = 1.4 + k * 2.1
        c.line(hh((t, 3.4 + k * 0.2), (t, 6.6 + k * 0.1)), "#3a1016", 1)
    c.part(hh((10.4, 4.6), (12.8, 4.8), (12.0, 11.6)), BONE, 0.4, 0)    # 송곳니
    # 눈: 깊은 그늘 속 불빛, 위로 두꺼운 눈두덩
    c.fill(hh((2.6, -4.6), (9.2, -5), (8.6, -1.8), (4, -1.6)), "#120a10")
    if pose.get("eyes", True):
        c.dots(hh((5.4, -3.6), (6.4, -3.6), (7.4, -3.6)), "#ff4a22", 2)
        c.dots(hh((6.6, -3.6)), "#ffd890", 2)
    else:  # 불빛이 꺼진 눈
        c.dots(hh((5.4, -3.4), (6.6, -3.4)), "#6a5a50", 2)
    c.part(hh((-1.5, -7.6), (3, -9.8), (10.2, -8.4), (10.8, -5.4), (8, -4.6), (2, -4.8)), HIDE2, 0.4, 1)
    # 이마의 찢긴 상처와 귀
    c.fill(hh((-5, -13), (-1, -12.6), (2.6, -9.6), (-1.5, -10.6)), MEAT.base)
    c.line(hh((-5, -13), (-1.5, -11.6), (2.6, -9.6)), MEAT.line, 1)
    e = c.part(hh((-7.5, -4.5), (-5, -5), (-4, -2.4), (-5.4, 0.4), (-7.6, -0.6)), HIDE, 0.3, 1)
    return h
