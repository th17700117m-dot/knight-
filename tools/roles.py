"""한국 좀비들의 옷차림. 한눈에 누구였는지 알아보게 모자, 등에 멘 것, 옷의 모양을 저마다 다르게 한다. gen_sprites.py 가 부른다.
실제 회사, 구단, 학교의 상표는 쓰지 않는다. 글씨가 필요하면 TH, SY, HJ."""
import math

import numpy as np

from pixel import Mat, blotch, noise, ramp

G = None  # gen_sprites

FONT = {"T": "111010010010010", "H": "101101111101101", "S": "111100111001111", "Y": "101101010010010", "J": "001001001101111",
        "1": "010110010010111", "9": "111101111001111", "7": "111001010010010", "0": "111101101101111"}


def write(m, at, text, col, back=None):
    """3x5 글씨. at: 왼쪽 위"""
    x, y = at
    if back:
        for r in range(7):
            m.c.line((x - 1, y - 1 + r), (x + len(text) * 4 - 1, y - 1 + r), back)
    for i, ch in enumerate(text):
        for k, bit in enumerate(FONT[ch]):
            if bit == "1":
                m.c.dot(x + i * 4 + k % 3, y + k // 3, col)


def torso(m):
    s, h = m.shoulder, m.hip
    dx, dy = h[0] - s[0], h[1] - s[1]
    n = math.hypot(dx, dy)

    def on(k, f):
        """어깨에서 골반까지 k, 앞으로 f"""
        return (s[0] + dx * k + dy / n * f, s[1] + dy * k - dx / n * f)
    return on


# --- 무늬 -------------------------------------------------------------------

def rows(step, col, wide=1.0, off=0.0):
    r = None if col is None else ramp(col)
    return lambda u, v, n, seed: [((u + off) % step < wide, r, 0)]


def pins(step, col, wide=1.0):
    r = ramp(col)
    return lambda u, v, n, seed: [(np.floor(v + 40) % step < wide, r, 0)]


def flowers(*cols):
    rs = [ramp(c) for c in cols]

    def f(u, v, n, seed):
        a, b = np.floor((u + 40) / 3), np.floor((v + 40 + (np.floor((u + 40) / 3) % 2) * 1.5) / 3)
        q = noise(a, b, seed + 7)
        inside = ((u + 40) % 3 < 2) & ((v + 40 + (np.floor((u + 40) / 3) % 2) * 1.5) % 3 < 2)
        return [(inside & (q > i / len(rs) * 0.8) & (q <= (i + 1) / len(rs) * 0.8), r, 0.4) for i, r in enumerate(rs)]
    return f


def quilt(*cols):
    """누빔: 마름모로 박은 골이 어둡고 칸 한가운데가 볼록하다. 칸마다 꽃 한 송이"""
    rs = [ramp(c) for c in cols]

    def f(u, v, n, seed):
        a, b = (u + v + 80) % 5, (u - v + 80) % 5
        q = noise(np.floor((u + v + 80) / 5), np.floor((u - v + 80) / 5), seed + 5)
        mid = (np.abs(a - 2.6) < 1.1) & (np.abs(b - 2.6) < 1.1)
        out = [((a < 0.8) | (b < 0.8), None, -1.5), (((a >= 0.8) & (a < 1.7)) | ((b >= 0.8) & (b < 1.7)), None, 0.5)]
        return out + [(mid & (q > i / len(rs)) & (q <= (i + 1) / len(rs)), r, 0.4) for i, r in enumerate(rs)]
    return f


def granite(u, v, n, seed):
    """화강암 디지털 무늬: 흙색 바탕에 수풀, 침엽수, 나무줄기, 목탄색 네모 조각"""
    a, b = np.floor((u + 60) / 2), np.floor((v + 60) / 2)
    q = noise(a, b, seed + 9) * 0.55 + noise(np.floor(a / 2), np.floor(b / 2), seed + 6) * 0.45
    flat_ = lambda col: np.array([np.array(ramp(col)[k]) for k in (1, 2, 2, 3, 3)])
    return [(q > 0.6, flat_("#4c5c40"), 0), (q > 0.76, flat_("#26302a"), 0), (q < 0.32, flat_("#6e5540"), 0), (q < 0.2, flat_("#a89c74"), 0)]


def check(col):
    r = ramp(col)
    return lambda u, v, n, seed: [((np.floor((u + 40) / 1.0) + np.floor(v + 40)) % 2 < 1, r, 0)]


# --- 붙이는 것 ----------------------------------------------------------------

def many(*fs):
    def f(m, seed, i=0):
        for g in fs:
            g(m, seed, i)
    return f


def cloth(col, *detail, spread=0.62):
    return Mat(col, G.layers(*detail, G.folds(4), G.stains(0.16)), spread=spread)


def tail(col, long, open_=0.0, *detail):
    """허리 아래로 내려온 옷자락. open_: 앞이 트인 만큼 뒤로 물러난다"""
    def f(m, seed, i=0):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        t = long / 14.0
        front, back = max(k[0][0], k[1][0], x), min(k[0][0], k[1][0], x)
        m.c.poly([(x - 5, y - 4), (x + 5 - open_ * 3, y - 4), (x + (front - x) * t + 4.4 - open_ * 5, y + long * G.hem(m)), (x + (back - x) * t - 4.6, y + (long + 1) * G.hem(m))], cloth(col, *detail))
    return f


def jacket(col, inner, lapel=None):
    """앞이 벌어진 양복이나 겉옷: 안의 옷이 세모로 보인다"""
    def f(m, seed, i):
        on = torso(m)
        m.c.poly([on(-0.1, 1), on(-0.06, 5.6), on(0.5, 6.2), on(1.0, 5.4), on(0.98, 3.0), on(0.4, 1.6)], cloth(inner))
        m.c.line(on(-0.08, 0.6), on(0.42, 2.0), lapel or tuple(ramp(col)[3]))
        m.c.line(on(0.42, 2.0), on(1.0, 3.0), tuple(ramp(col)[0]))
    return f


def suit(m, seed, i):
    """정장: 흰 셔츠와 깃, 풀린 빨간 넥타이, 접힌 재킷 깃과 단추, 목에 건 사원증"""
    c, on = m.c, torso(m)
    c.poly([on(-0.16, -1.0), on(-0.12, 6.0), on(0.3, 7.0), on(0.98, 6.0), on(0.98, 3.6), on(0.5, 2.2), on(0.1, 0.2)], Mat("#dcdcd6", G.stains(0.1), spread=0.35, seed=seed))
    c.poly([on(-0.2, -1.6), on(-0.2, 3.8), on(-0.06, 4.4), on(-0.04, -0.4)], Mat("#eeeeea", spread=0.3))  # 깃
    c.line(on(-0.06, 4.0), on(0.1, 5.4), "#e02a34", 3)
    c.line(on(0.12, 5.6), on(0.72, 6.6), "#c8202c", 2)
    c.line(on(0.12, 6.4), on(0.72, 7.6), "#8a1420")
    c.poly([on(-0.1, -1.0), on(0.12, 0.6), on(0.5, 3.0), on(0.4, 0.6), on(0.2, 0.8), on(0.14, -1.2)], Mat("#56648c", spread=0.5))  # 접힌 재킷 깃
    c.line(on(0.5, 3.0), on(1.12, 3.8), "#1c2338")
    c.dot(*on(0.62, 2.0), "#d8c890")
    c.dot(*on(0.8, 2.2), "#d8c890")
    c.dot(*on(0.26, -3.4), "#d8d8d2", 3, 1)  # 가슴 주머니의 손수건


def in_hand(draw):
    """손에 쥔 물건. draw(c, x, y, b): 손 자리와 아래팔의 각도"""
    def f(m, seed, i):
        (x, y), b = m.grip
        draw(m.c, x, y, b)
    return f


def along_(x, y, b, u, v=0.0):
    """손에서 아래팔 쪽으로 u, 옆으로 v"""
    return (x + math.sin(b) * u + math.cos(b) * v, y + math.cos(b) * u - math.sin(b) * v)


def h_stick(c, x, y, b):  # 응원 막대: 주먹에서 위로 솟는다
    q = b + 1.2
    c.limb(along_(x, y, q, -2), along_(x, y, q, 15), 1.7, 2.3, Mat("#f0c828", G.band(0.62, 0.86, ramp("#c8202c")), spread=0.6))


def h_torch(c, x, y, b):  # 손전등: 앞을 비춘다
    c.limb(along_(x, y, b, -2), along_(x, y, b, 5), 1.2, 1.2, Mat("#22252e"))
    c.limb(along_(x, y, b, 5), along_(x, y, b, 7), 2.0, 2.3, Mat("#4a505c"))
    c.line(along_(x, y, b, 9, -2), along_(x, y, b, 9, 2), "#fff2b0")


def h_pole(c, x, y, b):  # 등산 지팡이: 땅을 짚는다
    c.line((x - 1.5, y - 5), (x + 5, min(-1.0, y + 26)), "#a8b0bc", 1.4)
    c.line((x - 1.5, y - 5), (x - 0.6, y - 0.5), "#22252c", 2.4)


def h_bag(c, x, y, b):  # 시장 봉지: 파가 삐져나왔다
    c.line((x, y + 1), (x - 1, y + 5), "#17181e", 1.4)
    for k in (-2, 0, 2):
        c.line((x + k * 0.6 + 2, y + 6), (x + k + 6, y - 5 - abs(k)), "#5aa04a", 1.4)
        c.line((x + k * 0.6 + 2, y + 7), (x + k * 0.8 + 3.4, y + 2), "#e8ecd0", 1.4)
    c.poly([(x - 3, y + 5), (x + 3, y + 5), (x + 5.4, y + 11), (x + 3.4, y + 16), (x - 4, y + 16), (x - 5.4, y + 10)], Mat("#24252e", G.folds(3), spread=0.9), 0.75)


def h_drip(c, x, y, b):  # 링거대: 바퀴 달린 막대를 잡고 끈다
    top, foot = (x + 1, y - 26), (x + 1, -1.4)
    c.line(top, foot, "#b8c0c8", 1.4)
    c.line((x - 5, -1.6), (x + 7, -1.6), "#8a929c", 1.4)
    c.dot(x - 5, -1, "#22252c", 2, 2)
    c.dot(x + 6, -1, "#22252c", 2, 2)
    c.line((x - 4, y - 26), (x + 5, y - 26), "#b8c0c8", 1.4)
    c.poly([(x - 6, y - 25), (x - 0.6, y - 25), (x - 0.6, y - 16), (x - 3.4, y - 14.4), (x - 6, y - 16)], Mat("#b8d8dc", G.band(0.5, 1.0, ramp("#c04a4a")), spread=0.45), 0.85)
    c.line((x - 3, y - 14), (x - 7, y - 4), "#c8d8d8")
    c.line((x - 7, y - 4), (x - 4, y + 1), "#c8d8d8")


def h_syringe(c, x, y, b):
    q = b + 0.5
    c.line(along_(x, y, q, -1), along_(x, y, q, 7), "#d8e4e8", 3)
    c.line(along_(x, y, q, 2), along_(x, y, q, 6), "#b03a5a", 2)
    c.line(along_(x, y, q, 7), along_(x, y, q, 13), "#a8b0b8")
    c.line(along_(x, y, q, -4), along_(x, y, q, -1), "#e8ecec", 1.4)
    c.line(along_(x, y, q, -4, -2), along_(x, y, q, -4, 2), "#e8ecec")


def h_baton(c, x, y, b):  # 붉은 신호봉
    q = b + 0.7
    c.limb(along_(x, y, q, -3), along_(x, y, q, 1), 1.2, 1.2, Mat("#22252e"))
    c.limb(along_(x, y, q, 2), along_(x, y, q, 14), 1.7, 1.5, Mat("#f04a2a", spread=0.6))
    c.line(along_(x, y, q, 3, -0.6), along_(x, y, q, 13, -0.6), "#ffc09a")


def h_box(c, x, y, b):  # 택배 상자
    c.poly([(x - 9, y - 8), (x + 4, y - 9), (x + 5, y + 3), (x - 8, y + 4)], Mat("#b8864e", G.stains(0.12), spread=0.55), 0.8)
    c.line((x - 8.6, y - 3), (x + 4.4, y - 4), "#e8d8a8", 1.6)
    c.dot(x - 6, y - 0, "#f0ece0", 5, 3)
    c.dot(x - 5, y + 1, "#4a4a50", 3, 1)


def h_flask(c, x, y, b):  # 보라 약품이 든 플라스크
    c.poly([(x - 1.2, y - 6), (x + 1.2, y - 6), (x + 1.2, y - 1), (x + 5, y + 6), (x - 5, y + 6), (x - 1.2, y - 1)], Mat("#b8d0d8", spread=0.4), 0.9)
    c.poly([(x - 2.6, y + 1.6), (x + 2.6, y + 1.6), (x + 4.4, y + 5.4), (x - 4.4, y + 5.4)], Mat("#a848d8", spread=0.5), 0.9)
    c.dot(x - 2, y - 6, "#e8f4f8", 4, 1)
    c.dot(x - 1, y + 3, "#f0c0ff", 1, 1)


def h_ladle(c, x, y, b):  # 국자
    q = b + 0.9
    c.line(along_(x, y, q, -3), along_(x, y, q, 11), "#a8b0bc", 1.6)
    e = along_(x, y, q, 13)
    c.limb((e[0] - 1.4, e[1]), (e[0] + 1.6, e[1]), 2.8, 2.8, Mat("#8a929e", spread=0.8))
    c.dot(e[0] - 1, e[1] - 1, "#e8f0f4", 2, 1)


def h_wand(c, x, y, b):  # 방역 분무기의 긴 노즐
    c.line(along_(x, y, b, -3), along_(x, y, b, 15), "#c8a030", 1.6)
    c.dot(*along_(x, y, b, 16), "#e8e8e0", 3, 3)
    c.dot(*along_(x, y, b, 19), "#c8b8e8", 1, 1)


def h_case(c, x, y, b):
    c.line((x - 2, y + 1), (x - 2, y + 4), "#2a1a12")
    c.line((x + 2, y + 1), (x + 2, y + 4), "#2a1a12")
    c.poly([(x - 6.4, y + 4), (x + 6.4, y + 4), (x + 6.4, y + 12.4), (x - 6.4, y + 12.4)], Mat("#7a4a2c", G.stains(0.1)), 0.7)
    c.line((x - 6, y + 7), (x + 6, y + 7), "#3a2216")
    c.dot(x - 3, y + 6.6, "#d8b860", 1, 2)
    c.dot(x + 3, y + 6.6, "#d8b860", 1, 2)


def h_soju(c, x, y, b):
    q = b + 1.0
    c.limb(along_(x, y, q, -1), along_(x, y, q, 5), 1.9, 1.9, Mat("#2f8a4a", spread=0.8))
    c.limb(along_(x, y, q, 6), along_(x, y, q, 9), 1.1, 0.8, Mat("#2f8a4a", spread=0.8))
    c.line(along_(x, y, q, 1, -1), along_(x, y, q, 3.4, -1), "#e8f0dc", 3)


HELD = [h_case, h_stick, h_torch, h_pole, h_bag, h_drip, h_syringe, h_baton, h_box, h_flask, h_ladle, h_wand, h_soju]


def rifle_back(m, seed, i=0):
    """등에 가로질러 멘 소총"""
    on = torso(m)
    a, b = on(1.15, -8.0), on(-0.75, -5.0)
    c = m.c
    c.line(a, b, "#1c1e22", 2.6)
    c.line(b, (b[0] + (b[0] - a[0]) * 0.16, b[1] + (b[1] - a[1]) * 0.16), "#30343c", 1.4)
    c.poly([on(1.3, -10.4), on(1.3, -6.4), on(0.86, -6.6), on(0.9, -9.6)], Mat("#262a26", spread=0.9))  # 개머리판
    c.poly([on(0.5, -9), on(0.44, -12.6), on(0.24, -12.2), on(0.32, -8.6)], Mat("#30342e", spread=0.8))  # 탄창


def head_tie(m, seed, i):
    """이마에 질끈 맨 넥타이. 매듭 밑으로 줄무늬 끝자락이 길게 늘어진다"""
    x, y = m.skull
    rx, ry = m.p["head"]
    for k in range(2):
        m.c.line((x - rx * 1.0, y - ry * 0.5 + k), (x + rx * 0.95, y - ry * 0.62 + k), "#2f4fa0" if k == 0 else "#1c2f66")
    a = (x - rx * 0.9, y - ry * 0.5)
    m.c.dot(a[0] - 2, a[1] - 1, "#4468c0", 3, 3)
    m.c.poly([(a[0] - 1.6, a[1] + 1), (a[0] + 0.6, a[1] + 1), (a[0] - 0.4, a[1] + 10), (a[0] - 2.4, a[1] + 13), (a[0] - 4.4, a[1] + 10)], Mat("#2f4fa0", pins(3, "#d8b840"), spread=0.5), 0.8)


def granny(m, seed, i):
    """조끼 주머니와 털깃, 목에 건 돋보기"""
    c, on = m.c, torso(m)
    for k in range(5):
        c.dot(*on(-0.18 + k * 0.03, -2.4 + k * 1.4), "#efe6d4" if k % 2 else "#c8b89c", 2, 1)  # 털깃
    for k in range(5):
        c.dot(*on(0.94, -4.6 + k * 2.2), "#d8c8ac" if k % 2 else "#a8947a", 2, 1)
    z = [on(0.5, -2.6), on(0.5, 1.2), on(0.82, 1.2), on(0.82, -2.6)]
    c.line(z[0], z[1], "#f0d8c0")
    c.line(z[1], z[2], "#5a1a2c")
    c.line(z[2], z[3], "#5a1a2c")
    c.line(z[3], z[0], "#5a1a2c")
    c.dot(*on(0.46, -0.6), "#3a8a5a", 2, 1)  # 주머니에 꽂은 상추 같은 천 조각
    c.line(on(0.0, 3.2), on(0.42, 4.8), "#d8b850")
    c.dot(*on(0.46, 4.2), "#dfe8ee", 2, 2)


def scrubs(m, seed, i):
    """청진기, 가디건 깃과 단추, 주머니의 볼펜"""
    c, on = m.c, torso(m)
    c.line(on(-0.14, -1.0), on(0.1, 3.4), "#20242e", 2)
    c.line(on(0.1, 3.4), on(0.5, 4.8), "#20242e")
    c.dot(*on(0.52, 4.4), "#c8d0d8", 2, 2)
    c.line(on(0.0, 0.6), on(0.96, 0.2), "#5a6c98")  # 가디건 앞단
    for k in range(3):
        c.dot(*on(0.3 + k * 0.24, -0.4), "#e8dcc0")
    a, b = on(0.6, -3.8), on(0.6, -1.4)
    c.line(a, b, "#16203c")
    c.line(on(0.94, -4.6), on(0.94, 0.0), "#5a6c98", 1)
    c.dot(*on(0.5, -3.2), "#e04040", 1, 2)
    c.dot(*on(0.5, -2.2), "#4a90d8", 1, 2)


def necktie(col, loose=2.0):
    def f(m, seed, i):
        on = torso(m)
        m.c.line(on(-0.06, 3.6), on(0.1, 5.4), col, 2)
        m.c.line(on(0.1, 5.4), on(0.62, 5.6 + loose), col, 2)
        m.c.dot(*on(0.66, 5.4 + loose), tuple(ramp(col)[1]), 2, 2)
    return f


def card(strap, face="#e8e8e0"):
    """목에 건 사원증"""
    def f(m, seed, i):
        on = torso(m)
        m.c.line(on(-0.1, 0.4), on(0.52, 3.4), strap)
        x, y = on(0.52, 2.2)
        m.c.poly([(x, y), (x + 4, y), (x + 4, y + 5), (x, y + 5)], Mat(face, spread=0.3), 0.7)
        m.c.dot(x + 1, y + 1, "#4a6a9a", 2, 2)
        m.c.dot(x + 1, y + 4, "#5a5a5a", 2, 1)
    return f


def glasses(col="#22242c"):
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.line((x - rx * 0.4, y - ry * 0.2), (x + rx * 0.2, y - ry * 0.2), col)
        for a, b in (((0.2, -0.36), (0.95, -0.36)), ((0.2, 0.12), (0.9, 0.12)), ((0.2, -0.36), (0.2, 0.12)), ((0.98, -0.3), (0.98, 0.1))):
            m.c.line((x + rx * a[0], y + ry * a[1]), (x + rx * b[0], y + ry * b[1]), col)
        m.c.dot(x + rx * 0.75, y - ry * 0.3, "#d8e8f0")
    return f


def cap(col, brim=None, badge=None, tall=1.0):
    """챙 모자"""
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        mt = Mat(col, G.stains(0.1), spread=0.5, seed=seed)
        m.c.limb((x - rx * 0.4, y - ry * 0.62), (x + rx * 0.4, y - ry * 0.66 * tall), rx * 0.92, rx * 0.8, mt, False)
        b = ramp(brim or col)
        for k in range(2):
            m.c.line((x + rx * 0.5, y - ry * 0.46 + k), (x + rx * 1.95, y - ry * 0.34 + k), tuple(b[3 - k * 2]))
        m.c.dot(x - rx * 0.1, y - ry * 1.12 * tall, tuple(b[1]), 1, 1)
        if badge:
            m.c.dot(x + rx * 0.6, y - ry * 0.98, badge, 2, 2)
    return f


def peaked(col, band_, badge):
    """제모: 위가 넓고 앞에 검은 챙이 있다"""
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        mt = Mat(col, G.stains(0.08), seed=seed)
        m.c.poly([(x - rx * 1.25, y - ry * 1.05), (x - rx * 0.6, y - ry * 1.5), (x + rx * 1.1, y - ry * 1.72), (x + rx * 1.45, y - ry * 1.25), (x + rx * 1.0, y - ry * 0.8), (x - rx * 0.95, y - ry * 0.6)], mt, 0.8)
        for k in range(2):
            m.c.line((x - rx * 0.95, y - ry * 0.72 + k), (x + rx * 0.95, y - ry * 0.82 + k), band_)
        m.c.line((x + rx * 0.8, y - ry * 0.44), (x + rx * 1.75, y - ry * 0.16), "#0e0f14", 2)
        m.c.line((x + rx * 1.0, y - ry * 0.46), (x + rx * 1.6, y - ry * 0.28), "#4a4e5a")
        m.c.dot(x + rx * 0.62, y - ry * 1.28, badge, 2, 3)
    return f


def sunhat(col, ribbon):
    """등산객의 넓은 챙 모자"""
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        mt = Mat(col, G.stains(0.14), seed=seed)
        m.c.limb((x - rx * 0.3, y - ry * 0.72), (x + rx * 0.35, y - ry * 0.76), rx * 0.86, rx * 0.8, mt, False)
        m.c.line((x - rx * 1.1, y - ry * 0.62), (x + rx * 1.1, y - ry * 0.66), ribbon)
        m.c.limb((x - rx * 1.8, y - ry * 0.18), (x + rx * 1.75, y - ry * 0.36), 0.9, 0.9, mt)
        m.c.line((x - rx * 0.4, y - ry * 0.1), (x - rx * 0.1, y + ry * 1.05), "#2a2a2e")  # 턱끈
    return f


def perm(col):
    """동글동글한 파마머리"""
    dark = Mat(col, G.strands, seed=5)

    def f(c, x, y, rx, ry):
        for a, b, r in ((-0.9, 0.25, 0.42), (-1.1, -0.2, 0.46), (-0.95, -0.72, 0.5), (-0.5, -1.05, 0.52), (0.05, -1.15, 0.5), (0.55, -1.0, 0.44), (-0.4, -0.5, 0.6), (0.2, -0.7, 0.5), (0.8, -0.68, 0.3)):
            c.limb((x + rx * a, y + ry * b), (x + rx * a, y + ry * b), rx * r, rx * r, dark)
    return f


def bun(col):
    """뒤로 묶어 올린 머리"""
    mt = Mat(col, G.strands, seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.4, y - ry * 0.7), rx * 0.9, rx * 0.6, mt, False)
        c.limb((x - rx * 0.6, y - ry * 0.4), (x - rx * 0.62, y + ry * 0.2), rx * 0.42, rx * 0.3, mt, False)
        c.limb((x - rx * 1.35, y - ry * 0.75), (x - rx * 1.3, y - ry * 0.7), rx * 0.48, rx * 0.48, mt)
    return f


def nurse_cap(m, seed, i):
    x, y = m.skull
    rx, ry = m.p["head"]
    m.c.poly([(x - rx * 0.7, y - ry * 1.0), (x - rx * 0.75, y - ry * 1.62), (x + rx * 0.75, y - ry * 1.8), (x + rx * 0.7, y - ry * 1.1)], Mat("#e6e8ea", G.stains(0.16), spread=0.4), 0.8)
    m.c.dot(x - rx * 0.1, y - ry * 1.55, "#c8323a", 1, 3)
    m.c.dot(x - rx * 0.1 - 1, y - ry * 1.55 + 1, "#c8323a", 3, 1)


def bandage(m, seed, i):
    """머리에 감은 붕대"""
    x, y = m.skull
    rx, ry = m.p["head"]
    mt = Mat("#d8d2c0", G.layers(rows(1.8, None, 0.5), G.stains(0.4)), spread=0.45, seed=seed)
    m.c.limb((x - rx * 0.45, y - ry * 0.62), (x + rx * 0.5, y - ry * 0.68), rx * 0.86, rx * 0.72, mt, False)
    m.c.line((x - rx * 0.8, y - ry * 0.3), (x - rx * 1.5, y + ry * 0.5), "#c8c0aa")


def headband(col, tails=0.0):
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        for k in range(2):
            m.c.line((x - rx * 0.98, y - ry * 0.52 + k), (x + rx * 0.92, y - ry * 0.62 + k), col if k == 0 else tuple(ramp(col)[1]))
        if tails:
            m.c.line((x - rx * 1.0, y - ry * 0.5), (x - rx * 1.6, y + ry * tails), col, 2)
    return f


def pack(col, flap, w=7.0, tall=0.95, strap=True):
    """등에 멘 배낭"""
    def f(m, seed, i=0):
        on = torso(m)
        mt = Mat(col, G.layers(G.folds(5), G.stains(0.14)), seed=seed)
        m.c.poly([on(-0.08, -4), on(-0.12, -4 - w * 0.8), on(0.1, -5 - w), on(tall * 0.9, -5 - w), on(tall, -4 - w * 0.7), on(tall, -3)], mt, 0.75)
        m.c.poly([on(0.42, -6 - w * 0.5), on(0.42, -5 - w), on(0.86, -5 - w), on(0.86, -6 - w * 0.5)], Mat(flap), 0.7)
        m.c.line(on(0.36, -4), on(0.36, -5 - w), tuple(ramp(col)[0]))
    return f


def straps(col):
    def f(m, seed, i):
        on = torso(m)
        m.c.line(on(-0.12, -2.4), on(0.12, 1.6), col, 2)
        m.c.line(on(0.12, 1.6), on(0.62, -3.0), col, 2)
    return f


def box_pack(col, label):
    """배달 기사의 커다란 네모 가방. 천 가방이라 등으로 깔고 누우면 납작하게 눌리고, 엎어지면 위로 푹 주저앉는다"""
    def f(m, seed, i=0):
        on = torso(m)
        tip = m.c.turned[1] if m.c.turned else 0.0  # 1 엎드림, -1 등으로 누움
        squash, sag = max(0.0, -tip), max(0.0, tip)
        deep = 12.5 - 7.0 * squash - 4.5 * sag
        slip = 0.1 * sag  # 엎어지면 목 쪽으로 흘러내린다
        top, low = -0.26 - 0.12 * squash - slip, 0.84 + 0.14 * squash - slip

        def q(k, v):
            """k: 가방 위(0)에서 아래(1), v: 등(0)에서 바깥(1)"""
            return on(top + (low - top) * k, -4.0 - deep * v)
        mt, lid = Mat(col, G.layers(G.folds(3, 0.8), G.stains(0.14)), seed=seed), Mat(col, G.stains(0.1), seed=seed + 3)
        tone = [tuple(t) for t in ramp(col)]
        belly = 1.0 + 0.1 * squash + 0.05 * sag  # 눌린 만큼 옆이 불룩하다
        m.c.poly([q(0.0, 0), q(0.0, 0.86), q(0.05, 1.0), q(0.5, belly), q(0.93, 1.0), q(1.0, 0.88), q(1.0, 0)], mt, 0.8)
        m.c.poly([q(-0.03, 0), q(-0.03, 0.9), q(0.03, 1.06), q(0.19, 1.05), q(0.17, 0)], lid, 1.0)  # 덮개
        m.c.line(q(0.2, 0.02), q(0.22, 0.98), tone[0])
        m.c.line(q(0.01, 0.1), q(0.01, 0.84), tone[4])
        m.c.line(q(0.86, 0.06), q(0.86, 0.92), "#c8ccb4")  # 밑단의 반사 띠
        m.c.line(q(0.92, 0.06), q(0.92, 0.9), tone[0])
        if deep > 9.5:
            m.c.poly([q(0.32, 0.2), q(0.32, 0.86), q(0.76, 0.86), q(0.76, 0.2)], Mat(label, spread=0.4), 0.8)
            x, y = q(0.4, 0.8)
            write(m, (x, y + 0.4), "TH", "#20242c")
        else:  # 구겨져서 이름표가 접혔다
            m.c.poly([q(0.34, 0.3), q(0.3, 0.8), q(0.72, 0.74), q(0.74, 0.34)], Mat(label, G.folds(3), spread=0.5, seed=seed), 0.8)
            m.c.line(q(0.28, 0.5), q(0.8, 0.6), tone[0])
            m.c.line(q(0.5, 0.06), q(0.62, 0.3), tone[1])
    return f


def vest(col, edge=None, stripes=None, long=0.92, detail=None):
    """소매 없는 조끼"""
    def f(m, seed, i):
        on = torso(m)
        mt = Mat(col, G.layers(*([detail] if detail else []), G.folds(4), G.stains(0.14)), seed=seed)
        m.c.poly([on(-0.16, -3.4), on(-0.14, 2.0), on(0.1, 4.2), on(0.4, 5.4), on(long, 5.0), on(long, -4.8), on(0.4, -5.6), on(0.0, -5.0)], mt, 0.75)
        if edge:
            m.c.line(on(-0.14, 2.0), on(0.4, 5.0), edge)
            m.c.line(on(0.4, 5.0), on(long, 4.6), edge)
            m.c.line(on(long - 0.04, -4.8), on(long - 0.04, 4.6), edge)
        for k in stripes or ():
            for j, c in enumerate(("#e8e4b8", "#a8a48a")):
                m.c.line(on(k + j * 0.055, -5), on(k + j * 0.055, 5), c)
    return f


def tag(at, col="#f0ece0", w=4, h=2, ink="#5a5a60"):
    def f(m, seed, i):
        x, y = torso(m)(*at)
        m.c.dot(x, y, col, w, h)
        m.c.dot(x + 1, y + h - 1, ink, w - 2, 1)
    return f


def word(at, text, col, back=None):
    def f(m, seed, i):
        write(m, torso(m)(*at), text, col, back)
    return f


def belt(col, buckle=None, wide=2, tools=False):
    def f(m, seed, i):
        on = torso(m)
        for k in range(wide):
            m.c.line(on(0.94 + k * 0.05, -4.8), on(0.94 + k * 0.05, 4.8), col if k else tuple(ramp(col)[3]))
        if buckle:
            m.c.dot(*on(0.95, 3), buckle, 2, 2)
        if tools:  # 못주머니와 망치
            x, y = on(1.0, -3.6)
            m.c.poly([(x, y), (x + 4.4, y), (x + 4, y + 5), (x + 0.4, y + 5)], Mat("#7a4e2a"), 0.8)
            m.c.line((x + 6, y), (x + 6, y + 6), "#a8713e")
            m.c.line((x + 5, y - 1), (x + 8, y - 1), "#8a909c", 2)
    return f


def towel(col):
    """목에 두른 수건"""
    def f(m, seed, i):
        on = torso(m)
        mt = Mat(col, G.stains(0.3), spread=0.4)
        m.c.limb(on(-0.12, -2.0), on(-0.1, 2.6), 1.7, 1.6, mt)
        m.c.limb(on(-0.06, 2.8), on(0.3, 4.6), 1.5, 1.3, mt)
    return f


def buttons(col, n=4, f0=3.4, two=False):
    def f(m, seed, i):
        on = torso(m)
        for k in range(n):
            m.c.dot(*on(0.1 + k * 0.2, f0), col)
            if two:
                m.c.dot(*on(0.1 + k * 0.2, f0 - 3.4), col)
    return f


def helmet(col, visor=None, peak=True):
    """안전모"""
    return G.helmet(col)


def moto_helmet(col, stripe):
    """오토바이 헬멧: 얼굴 가리개가 반쯤 깨졌다"""
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        mt = Mat(col, G.stains(0.12), seed=seed)
        m.c.limb((x - rx * 0.3, y - ry * 0.42), (x + rx * 0.2, y - ry * 0.5), rx * 1.24, rx * 1.12, mt)
        m.c.limb((x - rx * 0.7, y + ry * 0.2), (x - rx * 0.4, y + ry * 0.55), rx * 0.7, rx * 0.62, mt, False)
        m.c.limb((x - rx * 0.2, y + ry * 0.78), (x + rx * 0.9, y + ry * 0.74), 1.5, 1.3, mt)
        m.c.line((x - rx * 1.3, y - ry * 0.7), (x + rx * 0.7, y - ry * 0.95), stripe, 2)
        m.c.poly([(x + rx * 0.05, y - ry * 0.42), (x + rx * 1.3, y - ry * 0.46), (x + rx * 1.35, y - ry * 0.02), (x + rx * 0.9, y + ry * 0.12), (x + rx * 0.7, y - ry * 0.08), (x + rx * 0.05, y + ry * 0.02)], Mat("#2c3644", spread=0.8), 0.8)
        m.c.dot(x + rx * 0.4, y - ry * 0.2, "#ff9a4a", 2, 1)
        m.c.line((x + rx * 0.9, y - ry * 0.4), (x + rx * 1.2, y - ry * 0.4), "#9ab0c0")
    return f


def bike_helmet(col, stripe):
    """뒤가 뾰족하고 바람구멍이 난 자전거 헬멧과 넓은 고글"""
    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        mt = Mat(col, G.stains(0.08), seed=seed)
        m.c.poly([(x - rx * 1.7, y - ry * 0.3), (x - rx * 1.2, y - ry * 1.0), (x - rx * 0.2, y - ry * 1.5), (x + rx * 0.7, y - ry * 1.35), (x + rx * 1.25, y - ry * 0.6), (x + rx * 0.2, y - ry * 0.5), (x - rx * 0.9, y - ry * 0.3)], mt, 0.8)
        for k in range(3):
            a = -0.9 + k * 0.6
            m.c.line((x + rx * a, y - ry * (0.62 + 0.06 * k)), (x + rx * (a + 0.36), y - ry * (1.16 + 0.03 * k)), "#14161c", 1.4)
        m.c.line((x - rx * 1.2, y - ry * 0.38), (x + rx * 1.1, y - ry * 0.6), stripe)
        m.c.line((x + rx * 0.1, y - ry * 0.26), (x + rx * 1.1, y - ry * 0.26), "#20242e")
        m.c.line((x + rx * 0.2, y - ry * 0.08), (x + rx * 1.1, y - ry * 0.08), "#e0602a")
        m.c.line((x - rx * 0.4, y - ry * 0.1), (x - rx * 0.05, y + ry * 0.95), "#2a2a2e")
    return f


def sash(col, a=0.0):
    """도복의 띠: 넓은 띠를 두 번 감아 앞에서 묶었고, 두꺼운 두 끝이 걸음과 반대로 흔들린다"""
    dark, mid, lit = "#0c0d11", "#1c1d24", "#3d3f4b"

    def f(m, seed, i):
        on = torso(m)
        w = -max(-1.0, min(1.0, (m.legs[0][0][0] - m.legs[1][0][0]) * 0.09))  # 다리가 뻗는 반대쪽으로 끌린다
        # 한 덩어리로 채운 띠. 위는 빛을 받고, 감은 겹이 한 줄 보인다
        m.c.poly([on(0.78, -5.8), on(0.78, 5.8), on(1.02, 6.0), on(1.02, -6.0)], Mat(mid, spread=0.3), 0.4)
        m.c.line(on(0.78, -5.4), on(0.78, 5.4), lit)
        m.c.line(on(0.91, -5.6), on(0.91, 5.6), dark)
        x, y = on(0.9, 4.0)
        for dx, long, k in ((-2.6, 12.0, 0.7), (2.6, 9.0, 1.1)):  # 늘어진 두 끝
            q = [(x + dx * 0.4, y), (x + dx + w * 1.6 * k, y + long * 0.5), (x + dx * 1.3 + w * 4.2 * k, y + long)]
            m.c.line(q[0], q[1], dark, 3)
            m.c.line(q[1], q[2], dark, 3)
            m.c.line(q[0], q[1], mid)
            m.c.line(q[1], q[2], mid)
            m.c.dot(q[2][0] - 1, q[2][1] - 1, "#c8a24a", 3, 1)  # 단을 나타내는 금실
        m.c.poly([(x - 2.6, y - 2.4), (x + 2.4, y - 2.8), (x + 3.0, y + 2.0), (x - 2.0, y + 2.6)], Mat(mid, spread=0.3), 0.7)
        m.c.dot(x - 1, y - 2, lit, 3, 1)
    return f


def dobok(m, seed, i):
    """검은 깃이 달린 도복 윗옷"""
    on = torso(m)
    m.c.line(on(-0.12, 0.4), on(0.34, 5.2), "#16171c", 2)


def bib(num, col):
    """달리기 번호표"""
    def f(m, seed, i):
        x, y = torso(m)(0.34, -3.2)
        write(m, (x, y), num, col, "#e8e6da")
    return f


def stripe_side(col):
    def f(m, seed, i):
        on = torso(m)
        m.c.line(on(0.08, -4.6), on(0.9, -4.0), col)
    return f


def goggles(m, seed, i):
    x, y = m.skull
    rx, ry = m.p["head"]
    m.c.line((x - rx * 0.95, y - ry * 0.24), (x + rx * 0.1, y - ry * 0.28), "#2a2c34")
    m.c.poly([(x + rx * 0.05, y - ry * 0.5), (x + rx * 1.1, y - ry * 0.52), (x + rx * 1.16, y + ry * 0.12), (x + rx * 0.05, y + ry * 0.14)], Mat("#7fb0b8", spread=0.4), 0.9)
    m.c.line((x + rx * 0.05, y - ry * 0.54), (x + rx * 1.1, y - ry * 0.56), "#3a4450")
    m.c.dot(x + rx * 0.5, y - ry * 0.2, "#f0b0ff", 2, 1)
    m.c.dot(x + rx * 0.9, y - ry * 0.4, "#e8ffff")


def wild_hair(col):
    mt = Mat(col, None, seed=5)

    def f(c, x, y, rx, ry):
        G.short_hair(col)(c, x, y, rx, ry)
        for a, b in ((-1.2, -0.9), (-0.8, -1.5), (-0.2, -1.7), (0.4, -1.65), (-1.5, -0.3)):
            c.line((x + rx * a * 0.55, y + ry * b * 0.6), (x + rx * a, y + ry * b), tuple(mt.ramp[2]), 1.4)
    return f


def toque(m, seed, i):
    """조리모"""
    x, y = m.skull
    rx, ry = m.p["head"]
    mt = Mat("#dcdad0", G.layers(pins(3, "#aaa69a"), G.stains(0.2)), spread=0.4, seed=seed)
    m.c.poly([(x - rx * 0.95, y - ry * 0.5), (x - rx * 1.0, y - ry * 1.5), (x + rx * 0.75, y - ry * 1.7), (x + rx * 0.85, y - ry * 0.62)], mt, 0.8)
    for a, b, r in ((-1.0, -1.9, 0.62), (-0.2, -2.15, 0.7), (0.6, -2.0, 0.6)):
        m.c.limb((x + rx * a, y + ry * b), (x + rx * a, y + ry * (b + 0.12)), rx * r, rx * r, Mat("#e4e2d8", G.stains(0.2), spread=0.4, seed=seed + 2))


def apron(col):
    def f(m, seed, i):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 2, y - 5), (x + 5.4, y - 5), (max(k[0][0], k[1][0]) + 3.4, y + (9) * G.hem(m)), (max(k[0][0], k[1][0]) - 3, y + (10) * G.hem(m))], Mat(col, G.layers(G.folds(4), G.stains(0.42)), spread=0.4, seed=seed), 0.8)
        m.c.line((x - 5, y - 4.4), (x + 5, y - 4.4), "#a8a498")
    return f


def neck_mask(m, seed, i):
    """벗겨져 목에 걸린 방독면"""
    on = torso(m)
    rub = Mat("#2a2c32", spread=0.9)
    m.c.limb(on(0.12, 4.6), on(0.26, 5.6), 3.2, 2.6, rub)
    m.c.limb(on(0.08, 6.0), on(0.1, 6.4), 1.5, 1.5, Mat("#8fb8a8", spread=0.5))
    m.c.limb(on(0.36, 7.0), on(0.42, 8.2), 1.9, 1.8, Mat("#7a6a3a"))
    m.c.line(on(-0.1, -2), on(0.06, 3), "#1a1b20")


def drums(m, seed, i):
    """약품이 튀어 녹은 자국과 위험 표지"""
    x, y = torso(m)(0.44, -2.6)
    m.c.poly([(x, y + 5), (x + 3, y), (x + 6, y + 5)], Mat("#e0b428", spread=0.3), 0.9)
    m.c.dot(x + 2.6, y + 2, "#20201c", 1, 2)
    m.c.dot(x + 2.6, y + 4.4, "#20201c", 1, 1)


def hazmat_hood(m, seed, i):
    """찢어진 방호복 두건과 깨진 얼굴 가리개"""
    x, y = m.skull
    rx, ry = m.p["head"]
    mt = Mat("#d4d8d6", G.layers(G.folds(3), G.stains(0.28)), spread=0.42, seed=seed)
    m.c.limb((x - rx * 0.55, y - ry * 0.4), (x - rx * 0.5, y + ry * 0.9), rx * 1.0, rx * 1.0, mt)
    m.c.limb((x - rx * 0.4, y - ry * 0.65), (x + rx * 0.45, y - ry * 0.75), rx * 1.0, rx * 0.72, mt, False)
    m.c.poly([(x + rx * 0.3, y - ry * 0.75), (x + rx * 1.35, y - ry * 0.7), (x + rx * 1.45, y + ry * 0.1), (x + rx * 1.1, y - ry * 0.1), (x + rx * 0.95, y + ry * 0.35), (x + rx * 0.3, y - ry * 0.05)], Mat("#8ab8c4", spread=0.4), 0.85)
    m.c.line((x + rx * 0.4, y - ry * 0.78), (x + rx * 1.3, y - ry * 0.74), "#3a6a9a", 1.4)
    m.c.dot(x + rx * 0.55, y - ry * 0.3, "#f0b0ff", 2, 1)


def tape(m, seed, i):
    on = torso(m)
    m.c.line(on(-0.08, 4.0), on(1.0, 4.4), "#4a86b8", 1.4)
    write(m, on(0.3, -3.8), "HJ", "#4a86b8")


def sprayer(m, seed, i=0):
    """소독약 통"""
    on = torso(m)
    mt = Mat("#d8a020", G.layers(G.band(0.2, 0.28, None, -1.6), G.band(0.72, 0.8, None, -1.6), G.stains(0.1)), seed=seed)
    m.c.limb(on(-0.02, -8), on(0.72, -8), 4.0, 4.0, mt)
    m.c.line(on(-0.1, -8), on(-0.24, -8), "#2a2c32", 2)
    m.c.line(on(0.84, -8), on(1.2, -2), "#22242a")
    m.c.line(on(1.2, -2), on(1.1, 7), "#22242a")


def bottle(m, seed, i):
    """주머니에 꽂힌 초록 병"""
    x, y = torso(m)(0.86, -4.6)
    m.c.dot(x, y - 5, "#c8d0c8", 1, 1)
    m.c.dot(x, y - 4, "#2f8a4a", 1, 2)
    m.c.dot(x - 1, y - 2, "#2f8a4a", 3, 5)
    m.c.dot(x - 1, y, "#e4ecd8", 3, 2)
    m.c.dot(x - 1, y - 2, "#8ad0a0", 1, 2)


def drip(m, seed, i=0):
    """팔에 꽂힌 채 끌려오는 수액 봉지와 줄"""
    x, y = m.hip
    foot = min(m.legs[0][1][0], m.legs[1][1][0])
    e = (foot - 12, -1.6)
    m.c.line((x + 2, y - 8), (x - 6, y + 2), "#b8c8c8")
    m.c.line((x - 6, y + 2), (foot - 5, -2.4), "#b8c8c8")
    m.c.line((foot - 5, -2.4), e, "#b8c8c8")
    m.c.poly([(e[0] - 6, -4.4), (e[0], -3.8), (e[0], -0.6), (e[0] - 6, -0.6)], Mat("#a8c4c8", G.band(0.55, 1.0, ramp("#b84a48")), spread=0.45), 0.9)


def stick(col):
    """뒷주머니에 꽂은 응원 막대"""
    def f(m, seed, i=0):
        on = torso(m)
        m.c.limb(on(1.1, -3.6), on(0.2, -10.5), 1.8, 2.0, Mat(col, G.stains(0.1), spread=0.6))
        m.c.dot(*on(0.12, -11.4), "#f0e8d0", 2, 1)
    return f


def pole(m, seed, i=0):
    """배낭 옆에 꽂은 등산 지팡이"""
    on = torso(m)
    m.c.line(on(1.0, -7), on(-0.55, -11), "#8a909c", 1.4)
    m.c.dot(*on(-0.6, -11.8), "#2a2c30", 2, 3)
    m.c.limb(on(-0.24, -7), on(-0.24, -11), 1.9, 1.9, Mat("#4a78a8", spread=0.7))  # 말아 얹은 깔개


def flashlight(m, seed, i):
    """허리에 매단 손전등"""
    x, y = torso(m)(0.98, -3.4)
    m.c.dot(x, y, "#1c1e24", 2, 7)
    m.c.dot(x - 1, y + 6, "#3a3e48", 4, 3)
    m.c.dot(x, y + 8, "#f0e4a0", 2, 1)


def radio(m, seed, i):
    x, y = torso(m)(0.86, -3.4)
    m.c.dot(x, y, "#1a1c22", 3, 5)
    m.c.line((x, y), (x, y - 4), "#1a1c22")
    m.c.dot(x + 1, y + 1, "#6ac08a")


def armband(col):
    def f(m, seed, i):
        on = torso(m)
        m.c.dot(*on(0.12, -4.6), col, 3, 2)
    return f


def boot_socks(col):
    return Mat(col)


# --- 한국 소방관과 군인 ----------------------------------------------------------

def air_tank(m, seed, i=0):
    """등에 진 공기통. 통에 119가 세로로 적혀 있다"""
    on = torso(m)
    mt = Mat("#c8b428", G.layers(G.band(0.0, 0.1, None, -1.4), G.stains(0.12)), seed=seed)
    m.c.limb(on(-0.06, -8.6), on(0.86, -8.0), 3.7, 3.7, mt)
    m.c.limb(on(0.98, -8), on(1.04, -8), 1.6, 1.6, Mat("#8a909c"))
    m.c.line(on(1.04, -8), on(0.7, 3), "#1c1d22", 1.4)
    for k, ch in enumerate("119"):
        x, y = on(-0.06 + k * 0.29, -9.8)
        write(m, (x, y), ch, "#2a2016")


def fire_coat(m, seed, i):
    """황갈색 특수방화복: 형광 노랑과 은색을 겹친 띠"""
    c, on = m.c, torso(m)
    G.bare_back(m, seed)
    tan = Mat("#a8843e", G.layers(G.folds(4), G.stains(0.14)), spread=0.8, seed=seed)
    c.poly([on(-0.14, -3.6), on(-0.14, 4.4), on(0.1, 7.6), on(0.6, 8.2), on(1.26, 7.6), on(1.3, -4.4), on(0.7, -4.6)], tan, 0.8)
    for k in (0.42, 1.02):
        for j, col in enumerate(("#d8e838", "#d8e838", "#d0d4d8", "#d8e838")):
            c.line(on(k + j * 0.05, -4.4), on(k + j * 0.05, 7.8), col)
    c.line(on(-0.06, 5.4), on(1.24, 6.2), "#5a4420")
    c.limb((m.shoulder[0] - 1.6, m.shoulder[1] - 0.4), (m.shoulder[0] + 0.4, m.shoulder[1] + 2.4), 4.2, 3.8, Mat("#3a342c", spread=0.8, seed=seed))  # 어깨의 검은 덧댐
    c.line(on(-0.1, -2.6), on(0.8, -0.4), "#1c1d22", 2)  # 공기통 멜빵


def fire_helmet(m, seed, i):
    """소방 헬멧: 뒤로 긴 챙, 앞의 표장, 위로 젖힌 얼굴 가리개, 목덮개"""
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    shell = Mat("#b01c14", G.stains(0.06), spread=0.5, seed=seed)
    c.poly([(x - rx * 1.5, y - ry * 0.2), (x - rx * 0.3, y - ry * 0.2), (x - rx * 0.4, y + ry * 1.25), (x - rx * 1.6, y + ry * 1.1)], Mat("#a8843e", G.folds(3), spread=0.7), 0.7)
    c.limb((x + rx * 0.45, y + ry * 0.1), (x + rx * 0.55, y + ry * 0.5), rx * 0.86, rx * 0.74, Mat("#2c2e36", spread=0.9))
    c.poly([(x + rx * 0.1, y - ry * 0.3), (x + rx * 1.2, y - ry * 0.34), (x + rx * 1.2, y + ry * 0.14), (x + rx * 0.1, y + ry * 0.2)], Mat("#6f9cb0", spread=0.5), 0.9)
    c.dot(x + rx * 0.65, y - ry * 0.08, "#ff4a38", 2, 1)
    c.limb((x + rx * 1.2, y + ry * 0.55), (x + rx * 1.45, y + ry * 0.65), 1.6, 1.5, Mat("#6a6e78"))
    c.limb((x - rx * 0.25, y - ry * 0.68), (x + rx * 0.3, y - ry * 0.74), rx * 1.1, rx * 1.0, shell)
    c.line((x - rx * 0.9, y - ry * 1.42), (x + rx * 0.8, y - ry * 1.5), tuple(shell.ramp[4]), 1)  # 볏
    c.limb((x - rx * 1.75, y - ry * 0.14), (x + rx * 1.6, y - ry * 0.42), 0.95, 0.85, shell)
    c.line((x - rx * 1.1, y - ry * 0.5), (x + rx * 1.0, y - ry * 0.68), "#d8e838")
    c.dot(x + rx * 0.7, y - ry * 1.16, "#f0d860", 3, 3)


def army_vest(m, seed, i):
    """화강암 무늬 방탄복: 앞뒤 판, 가로 끈, 탄창 주머니"""
    c, on = m.c, torso(m)
    G.bare_back(m, seed)
    mt = Mat("#7e7c5c", G.layers(granite), spread=0.55, seed=seed)
    c.poly([on(-0.12, -2.6), on(-0.12, 3.4), on(0.06, 7.0), on(0.4, 8.0), on(0.86, 7.4), on(0.86, -3.0), on(0.3, -3.4)], mt, 0.85)
    for k in (0.3, 0.44):
        c.line(on(k, -3), on(k, 7.4), "#353a2e")
    for k in range(3):
        a, b = -2.2 + k * 3.4, 0.6 + k * 3.4
        c.poly([on(0.52, a), on(0.52, b), on(0.86, b), on(0.86, a)], Mat("#7c7a5c", G.layers(granite), seed=seed + k), 0.7)
        c.line(on(0.52, a), on(0.52, b), "#2a2e26")
        c.line(on(0.52, b), on(0.86, b), "#2a2e26")
    c.line(on(0.12, 3), on(0.12, 6), "#d8d8d0", 1.4)  # 이름표
    c.limb((m.shoulder[0] - 1.6, m.shoulder[1] - 0.6), (m.shoulder[0] + 0.6, m.shoulder[1] + 2.4), 4.0, 3.5, mt)
    c.dot(*on(0.1, -3.6), "#c8cabc", 3, 2)  # 팔의 부대 표지 자리
    c.dot(*on(0.1, -2.6), "#b83a3a", 1, 1)


def army_helmet(m, seed, i):
    """앞챙과 귀덮개가 있는 헬멧에 화강암 무늬 위장포"""
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    mt = Mat("#7e7c5c", G.layers(granite), spread=0.55, seed=seed)
    c.limb((x - rx * 0.3, y - ry * 0.56), (x + rx * 0.25, y - ry * 0.62), rx * 1.2, rx * 1.08, mt)
    c.poly([(x - rx * 1.45, y - ry * 0.4), (x - rx * 0.1, y - ry * 0.4), (x - rx * 0.2, y + ry * 0.3), (x - rx * 0.7, y + ry * 0.5), (x - rx * 1.5, y + ry * 0.36)], mt, 0.7)
    c.line((x + rx * 0.4, y - ry * 0.36), (x + rx * 1.6, y - ry * 0.3), "#3a4034", 1.4)
    c.line((x - rx * 1.4, y - ry * 0.62), (x + rx * 1.2, y - ry * 0.72), "#2c302a")  # 고무 띠
    c.line((x - rx * 0.4, y + ry * 0.4), (x + rx * 0.3, y + ry * 1.05), "#2c302a")  # 턱끈


# --- 명단 -------------------------------------------------------------------

NAMES = {
    "walker": ["회사원", "야구 응원객", "과잠 대학생", "아파트 경비원", "등산객", "시장 할머니", "편의점 직원", "입원 환자", "간호사", "지하철 역무원"],
    "runner": ["배달 기사", "축구 선수", "러닝 크루", "태권도 선수", "자전거 동호인", "택배 기사"],
    "spitter": ["연구원", "요리사", "화학 공장 작업자", "방역 요원", "술 취한 아저씨"],
}


def walkers():
    p, L, F = G.plan, G.layers, G.folds
    slim = G.SLIM
    clean = dict(torn=0.2, torn_leg=0.2)
    return [
        dict(clean, torn=0.18, torn_leg=0.2, seed=11, hold=h_case, arm=0.3, fore=0.5, gore=dict(torso=None, face="cheek", arm0="raw"), skin="#7d8a70", shirt="#3a4668", sleeve="#3a4668", short=False, pants="#3a4668", boot="#17161a", hair=G.short_hair("#1e1a1c"),
             on_body=suit, on_head=glasses(), before_body=tail("#343f5e", 8)),
        dict(clean, seed=23, hold=h_stick, arm=1.9, fore=2.3, arm2=1.2, fore2=1.6, gore=dict(torso=None, leg1="raw", face="skull"), skin="#8a8c78", shirt="#dcdcd4", shirt_detail=L(pins(3, "#5a6ea8"), F(6)), sleeve="#c83038", pants="#4a5c80", boot="#d0ccc0", foot="low", hair=G.short_hair("#3a3028"),
             on_body=word((0.3, -3.8), "TH", "#c83038"), on_head=cap("#a8161e", "#26305a", "#f0ece0"), before_body=many(tail("#dcdcd4", 5, 0, pins(3, "#5a6ea8"))), plan=p(1.0, waist=5.4)),
        dict(clean, seed=37, arm=0.75, fore=1.05, arm2=0.35, fore2=0.9, head_lean=0.45, gore=dict(torso=None, arm1="stub"), skin="#84907c", shirt="#24365e", sleeve="#d8d0b8", short=False, pants="#8a7a5e", boot="#e0dcd0", foot="low", hair=G.bob("#4a3020"),
             on_body=many(word((0.2, -4.2), "SY", "#e8dcc0"), belt("#d8d0b8", None, 2), straps("#3a3c44")), before_body=pack("#5a5e6a", "#444852", 6.0, 0.9)),
        dict(clean, seed=41, hold=h_torch, arm=0.95, fore=1.5, arm2=0.3, fore2=0.5, gore=dict(torso=None, leg0="bone"), skin="#93907e", shirt="#8fb0cc", sleeve="#8fb0cc", sleeve_detail=G.band(0.0, 0.16, ramp("#26304a")), short=False, pants="#26304a", boot="#17181e", hair=G.short_hair("#a8a6a0"),
             on_body=many(necktie("#26304a", 0.0), tag((0.2, -3.6), "#e0b840", 3, 3, "#a87a20"), belt("#14151a", "#c8ccd0", 2)), on_head=peaked("#26304a", "#c8ccd0", "#d8dce0"), before_body=tail("#8fb0cc", 3), plan=p(1.0, chest=5.8, waist=6.0)),
        dict(clean, seed=53, hold=h_pole, arm=0.7, fore=1.35, arm2=1.1, fore2=1.4, gore=dict(face="cheek", leg1="raw"), skin="#8c9a90", shirt="#a83262", sleeve="#a83262", sleeve_detail=G.band(0.0, 0.5, ramp("#3a3c48")), short=False, pants="#2c2e36", pants_detail=L(pins(9, "#a83262", 1.6), F(5)), boot="#7a6a50", hair=G.short_hair("#6a6660"),
             on_body=many(straps("#e0a030"), belt("#e0a030", None, 1)), on_head=sunhat("#b8a880", "#7a3a3a"), before_body=many(pole, pack("#2f7a5a", "#e0a030", 9.0, 1.02)), plan=p(0.98, chest=6.0, waist=5.4)),
        dict(clean, seed=211, hold=h_bag, arm=0.25, fore=0.5, arm2=0.9, fore2=1.3, gore=dict(torso=None, arm1="bone"), skin="#96917e", shirt="#7a5296", shirt_detail=L(pins(3, "#9a76b4"), F(5)), short=False, pants="#4a2a48", pants_detail=L(flowers("#d8567c", "#e0b850", "#4a9470"), F(5)), boot="#a84a5e", foot="low", hair=perm("#8f8c8a"),
             on_body=many(vest("#b03a5a", "#5a1a2c", detail=quilt("#e8c050", "#f0dcd4", "#b03a5a")), granny), plan=p(0.84, chest=5.6, waist=5.4, rthigh=(4.4, 3.4), rshin=(3.2, 2.0)), lean=0.42, head_lean=-0.1),
        dict(clean, seed=223, gore=dict(torso=None, arm1="raw", leg0="bone"), skin="#8d9482", shirt="#dcdcd8", pants="#3a4256", boot="#3a3a40", hair=G.ponytail("#2a2024"), plan=slim,
             on_body=many(vest("#2a9a8a", "#f0a030"), tag((0.24, 0.6)), word((0.46, -4.0), "HJ", "#f0ece0")), on_head=cap("#2a9a8a", "#f0a030")),
        dict(clean, seed=227, hold=h_drip, arm=0.9, fore=1.35, arm2=0.2, fore2=0.4, gore=dict(arm0="raw"), skin="#9a9684", shirt="#b8d0dc", shirt_detail=L(pins(3, "#6a94b8"), F(6)), sleeve="#b8d0dc", pants="#9a9684", boot="#8c8060", foot="bare", hair=None,
             on_head=bandage, before_body=many(tail("#b8d0dc", 13, 0, pins(3, "#6a94b8"))), on_body=buttons("#5a7a98", 3, 3.6)),
        dict(clean, seed=229, hold=h_syringe, arm=1.0, fore=1.75, arm2=1.3, fore2=1.5, gore=dict(torso=None, face="cheek", leg0="raw"), skin="#93937f", shirt="#2f3c60", shirt_detail=L(rows(2.0, "#3e4d76"), F(4)), sleeve="#2f3c60", sleeve_detail=L(rows(2.0, "#3e4d76"), F(4)), short=False, pants="#c4a0aa", pants_detail=L(F(4), G.stains(0.3)), boot="#d4d4d8", foot="low", hair=bun("#2a1e1c"), plan=slim,
             on_body=many(jacket("#2f3c60", "#d88a9c"), scrubs, card("#c83a50")), on_head=nurse_cap, before_body=tail("#d88a9c", 6, 0, pins(3, "#c87288"))),
        dict(clean, seed=233, hold=h_baton, arm=1.6, fore=2.1, arm2=0.5, fore2=0.8, gore=dict(torso=None, arm1="bone", face="skull"), skin="#90968a", shirt="#262d42", short=False, pants="#262d42", boot="#121318", hair=G.short_hair("#22201e"), glove="#dcdcd4",
             on_body=many(buttons("#e0b840", 4, 4.2, True), belt("#101116", "#e0b840", 2), radio, armband("#e0b840")), on_head=peaked("#262d42", "#b83038", "#e8c040"), before_body=tail("#222a3e", 5)),
    ]


def runners():
    p, L, F = G.plan, G.layers, G.folds
    fast, slim = p(0.97, chest=5.4, waist=4.0), G.FAST_SLIM
    clean = dict(torn=0.2, torn_leg=0.2)
    return [
        dict(clean, seed=61, gore=dict(leg0="raw"), skin="#9a8b72", shirt="#2a3038", sleeve="#3cb8a8", short=False, pants="#24262e", boot="#3a3c44", hair=None, glove="#1c1e24", plan=fast,
             on_body=many(vest("#3cb8a8", None, (0.6,)), straps("#1c1e24")), on_head=moto_helmet("#e4e4e0", "#3cb8a8"), before_body=box_pack("#3cb8a8", "#e8e8e0")),
        dict(clean, seed=67, arm=-0.8, fore=0.7, arm2=1.0, fore2=2.3, stride=1.0, lift=1.5, knee=0.4, gore=dict(torso=None, leg1="raw", arm1="raw"), skin="#948f7c", shirt="#c82c34", pants="#e0e0dc", shin="#948f7c", sock="#c82c34", boot="#e8e020", foot="low", hair=patchy_short(), plan=fast,
             on_body=many(word((0.24, -3.4), "7", "#f4f0e4"), stripe_side("#f4f0e4")), before_body=tail("#e0e0dc", 7)),
        dict(clean, seed=241, arm=-0.7, fore=0.9, arm2=0.5, fore2=2.1, lean=0.24, lift=1.4, gore=dict(torso=None, face="cheek", leg0="raw"), skin="#9c947e", shirt="#c8f040", pants="#22242c", shin="#9c947e", boot="#f06a3a", foot="low", hair=G.ponytail("#7a4a2a"), plan=slim, bare_arm=True,
             on_body=bib("19", "#22242c"), on_head=headband("#f05a8a"), before_body=tail("#22242c", 5)),
        dict(clean, seed=251, arm=0.9, fore=2.3, arm2=1.1, fore2=2.5, lean=0.3, lift=1.7, knee=0.5, gore=dict(torso=None, face="skull"), skin="#8e9484", shirt="#dcdcd4", short=False, pants="#dcdcd4", boot="#8a7a58", foot="bare", hair=G.short_hair("#1e1a20"), plan=p(0.97, chest=5.8, waist=4.8, rarm=(3.0, 2.8), rfarm=(2.6, 2.4), rthigh=(4.6, 3.6), rshin=(3.4, 3.0)),
             on_body=many(dobok, sash("#17181e")), before_body=tail("#d0d0c8", 8, 0)),
        dict(clean, seed=257, arm=1.0, fore=1.6, arm2=1.15, fore2=1.7, lean=0.78, head_lean=-0.5, gore=dict(arm0="raw", leg1="raw"), skin="#94907a", shirt="#f0c020", shirt_detail=L(G.band(0.3, 0.46, ramp("#e8e8e4")), G.band(0.46, 0.7, ramp("#1f58b0")), F(7)), sleeve="#1f58b0", pants="#17181e", shin="#94907a", boot="#e8e8e4", foot="low", hair=None, plan=slim,
             on_head=bike_helmet("#e4e4e0", "#1f58b0")),
        dict(clean, seed=263, hold=h_box, arm=0.8, fore=1.5, arm2=0.9, fore2=1.6, lean=0.36, gore=dict(torso=None, arm1="bone", leg1="raw"), skin="#948a74", shirt="#8a9098", pants="#3a3e48", boot="#6a5a44", foot="low", hair=G.short_hair("#2a2624"), glove="#c84a2a", plan=p(0.97, chest=6.0, waist=4.8),
             on_body=many(vest("#24407a", None, (0.62,)), belt("#1c1e24", None, 2, False), waist_bag, word((0.2, -4.0), "TH", "#f0a030")), on_head=cap("#24407a", "#f0a030")),
    ]


def patchy_short():
    return G.short_hair("#c8a050")


def waist_bag(m, seed, i):
    x, y = torso(m)(0.98, -2.0)
    m.c.poly([(x, y), (x + 6, y), (x + 5.4, y + 5), (x + 0.6, y + 5)], Mat("#22242c", spread=0.9), 0.8)
    m.c.dot(x + 1, y - 3, "#e8e6da", 4, 4)  # 꽂아 둔 송장 뭉치
    m.c.dot(x + 2, y - 2, "#6a6a6a", 2, 1)


def spitters():
    p, L, F, S = G.plan, G.layers, G.folds, G.sac
    melt = dict(face="melt")
    clean = dict(torn=0.2, torn_leg=0.2)
    long = dict(neck=5.0, uarm=11.5, farm=12.0, rarm=(2.0, 1.6), rfarm=(1.7, 1.3))
    return [
        dict(clean, seed=83, hold=h_flask, arm=0.8, fore=1.7, gore=dict(melt, torso="melt"), skin="#8a7f98", shirt="#dcdedc", short=False, pants="#3c4454", boot="#24242a", hair=wild_hair("#8a8890"), glove="#4a7ac8",
             on_body=many(S, jacket("#dcdedc", "#5a86a8"), tag((0.3, 2.0), "#3a6ab0", 2, 3)), on_head=goggles, before_body=tail("#ccd0ce", 15)),
        dict(clean, seed=337, hold=h_ladle, arm=0.6, fore=1.5, gore=dict(melt, arm1="raw"), skin="#8c8298", shirt="#dcdad0", short=False, pants="#5a5c64", pants_detail=check("#d0d0cc"), boot="#1c1c20", hair=None,
             on_body=many(S, buttons("#3a3a40", 3, 3.4, True), scarf("#c83038"), apron("#d8d4c8")), on_head=toque, plan=p(1.02, chest=6.4, waist=6.6, **long)),
        dict(clean, seed=347, gore=dict(melt, arm0="bone"), skin="#857a90", shirt="#d08a28", short=False, pants="#d08a28", boot="#3a3a30", hair=None, glove="#3a3c40",
             on_body=many(S, drums, neck_mask, belt("#3a3c40", None, 2)), on_head=G.helmet("#3a6ab8")),
        dict(clean, torn=0.2, seed=349, hold=h_wand, arm=0.6, fore=1.2, gore=dict(melt, torso="melt", leg0="raw"), skin="#90869e", shirt="#d4d8d6", short=False, pants="#d4d8d6", boot="#3f5a34", hair=None, glove="#4a86b8",
             on_body=many(S, tape), on_head=hazmat_hood, before_body=sprayer, plan=p(1.04, chest=6.0, waist=5.2, rthigh=(4.4, 3.4), rshin=(3.2, 2.6), **{**long, "rarm": (2.7, 2.3), "rfarm": (2.3, 2.0)})),
        dict(clean, seed=353, hold=h_soju, arm=0.5, fore=1.35, gore=dict(melt), skin="#a07a88", shirt="#d0cfc4", sleeve="#d0cfc4", pants="#4a4038", boot="#1e1a18", hair=side_hair("#4a4446"),
             on_body=many(S, belly, belt("#2a1e16", "#c8b060", 1)), on_head=head_tie, before_body=tail("#c4c2b6", 6), plan=p(1.0, chest=5.6, waist=6.4, **long)),
    ]


def scarf(col):
    def f(m, seed, i):
        on = torso(m)
        m.c.limb(on(-0.12, -1.6), on(-0.06, 3.0), 1.5, 1.5, Mat(col))
        m.c.poly([on(-0.04, 1.6), on(-0.02, 5.2), on(0.2, 4.4)], Mat(col), 0.7)
    return f


def side_hair(col):
    """정수리가 벗겨지고 옆머리만 남았다"""
    mt = Mat(col, G.strands, seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.7, y - ry * 0.35), (x - rx * 0.6, y + ry * 0.2), rx * 0.42, rx * 0.32, mt, False)
        c.line((x - rx * 0.6, y - ry * 1.1), (x + rx * 0.3, y - ry * 1.3), col)
    return f


def belly(m, seed, i):
    """단추가 터진 셔츠 사이로 나온 배"""
    on = torso(m)
    m.c.limb(on(0.62, 1.6), on(0.8, 1.8), 6.0, 5.6, Mat("#d0cfc4", G.layers(G.folds(4), G.stains(0.3)), seed=seed))
    m.c.poly([on(0.56, 5.4), on(0.6, 7.6), on(0.9, 7.4), on(0.94, 5.0), on(0.74, 4.0)], Mat("#a07a88", G.rotten(0.2), seed=seed), 0.7)


def armors():
    return [
        dict(seed=97, gore=dict(leg0="raw"), skin="#8a947c", shirt="#39455f", pants="#39455f", boot="#1c1d24", on_body=G.riot_vest, on_head=G.riot_helmet),
        dict(seed=101, gore=dict(arm1="raw"), skin="#94907a", shirt="#a8843e", sleeve="#a8843e", sleeve_detail=G.band(0.6, 0.86, ramp("#d8e838")), short=False, pants="#a8843e", pants_detail=G.band(0.6, 0.8, ramp("#d8e838")), boot="#1f1c1a", glove="#3a342c",
             on_body=fire_coat, on_head=fire_helmet, before_body=air_tank),
        dict(seed=103, gore=dict(face="cheek"), skin="#8a8c74", shirt="#7e7c5c", sleeve="#7e7c5c", sleeve_detail=granite, shirt_detail=granite, pants="#7e7c5c", pants_detail=granite, short=False, boot="#2a2622", face=True,
             on_body=army_vest, on_head=army_helmet, before_body=many(rifle_back, tail("#7e7c5c", 5, 0, granite)), glove="#3a3c34"),
    ]
