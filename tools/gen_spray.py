"""자잘한 효과 그림(art/spray.png): 부스러기, 연기 덩이, 꼬리, 부딪힌 불꽃, 도는 칼, 보호막, 버티기, 차 조각, 달군 자국, 손에 든 장전 물건.

색이 정해지지 않은 것(부스러기, 연기, 보호막, 버티기)은 회색 네 톤으로 굽고 게임이 색을 곱한다. 자리표는 scripts/spray.gd 와 같다."""
import math

import numpy as np
from PIL import Image

from pixel import blotch

W, H = 640, 872
page = np.zeros((H, W, 4), np.uint8)
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)
GREY = ["#5a5a5a", "#a4a4a4", "#d8d8d8", "#ffffff"]


def put(x, y, tone, ramp, alpha=255):
    """tone: -1 이면 빈칸"""
    h, w = tone.shape
    m = tone >= 0
    ink = np.array([rgb(c) for c in ramp])
    cell = page[y:y + h, x:x + w]
    cell[m, :3] = ink[np.clip(tone, 0, len(ramp) - 1)][m]
    cell[m, 3] = alpha[m] if isinstance(alpha, np.ndarray) else alpha


def grid(w, h):
    y, x = np.mgrid[0:h, 0:w] + 0.5
    return x, y


def grain(size, look):
    """모난 부스러기. 왼쪽 위가 밝고 오른쪽 아래가 어둡다"""
    r = np.random.default_rng(size * 31 + look)
    x, y = grid(8, 8)
    x, y = x - 4 + (0.5 if size % 2 else 0), y - 4 + (0.5 if size % 2 else 0)
    a, d = np.arctan2(y, x), np.hypot(x, y)
    n = int(r.integers(3, 6))
    rim = size * 0.56 * (1 + 0.24 * np.cos(a * n + r.random() * 6) + 0.16 * np.cos(a * 2 + r.random() * 6))
    m = d < rim
    lit = -x * 0.6 - y
    tone = np.where(lit > size * 0.2, 3, np.where(lit > -size * 0.16, 2, np.where(lit > -size * 0.42, 1, 0)))
    if size <= 2:
        tone = np.where(lit > 0, 3, 1)
    return np.where(m, tone, -1)


def smoke(size, look):
    """작은 연기 덩이: 가장자리가 해지고 군데군데 비친다"""
    x, y = grid(12, 12)
    x, y = x - 6, y - 6
    edge = blotch(x + look * 17 + size * 5, y + look * 9, 2.4, look) - 0.5
    f = size * 0.55 + edge * size * 0.75 - np.hypot(x, y * 1.12)
    lit = -x * 0.5 - y + edge * 3
    tone = np.where(lit > size * 0.22, 3, np.where(lit > -size * 0.2, 2, 1))
    m = (f > 0.55) | ((f > 0) & ((np.floor(x) + np.floor(y)) % 2 == 0))
    return np.where(m, tone, -1)


def tail(kind, k):
    """오른쪽 끝(x=64)이 앞. 64x12"""
    x, y = grid(64, 12)
    b, y = 64 - x, y - 6
    n = blotch(b + k * 23, y * 1.4 + kind * 40, 3.2, k) - 0.5
    t = np.full(x.shape, -1)
    if kind == 0:  # 슬러그: 납덩이가 밀어낸 공기 고리가 뒤로 갈수록 벌어지며 끊긴다
        for i in range(4):
            at = 2.0 + i * 12 + k * 3
            q = at / 50
            ry, thick = 3.2 + 2.6 * q ** 0.8, 3.4 - 1.9 * q
            bow = at + 3.4 * (y / ry) ** 2  # 가운데가 앞서고 두 끝이 뒤로 처진 초승달
            fat = thick * np.sqrt(np.clip(1 - (y / ry) ** 2, 0, 1))
            m = (b > bow) & (b < bow + fat) & (np.abs(y) < ry)
            worn = q > 0.62
            m &= ~(worn & (blotch(x + k * 7, y * 2 + i * 9, 2.0, i) < 0.42))
            t = np.where(m, np.where(b < bow + 1.2, 3 - int(q * 2.4), max(0, 2 - int(q * 2.4))), t)
        for row, off, long in ((-3, 1, 15), (2, 3, 13)):  # 옆구리를 스치는 바람
            seg = (b.astype(int) + row * 3 + k * 3) % 8
            t = np.where((np.floor(y) == row) & (b > off) & (b < off + long) & (seg < 5) & (t < 0), np.where(b < off + 6, 2, 1), t)
    elif kind in (6, 7, 9, 10):  # 불꽃 꼴: 속이 희고 끝이 갈라진다
        long, wide = {6: (19, 3.6), 7: (19, 3.4), 9: (52, 5.4), 10: (52, 5.2)}[kind]
        long += [0, 3, -2, 1][k]
        q = b / long
        if kind >= 9:  # 총구에서 나와 갈수록 굵어진다
            q = (64 - b) / long
            half = 1.0 + (wide - 1.0) * q ** 0.8
            wave = np.sin(x * 0.42 - k * 1.57) * q * 0.9
        else:
            half = wide * (0.72 + 0.5 * np.sin(np.clip(q * 2.3, 0, math.pi))) * np.clip(1 - q, 0, 1) ** 0.75
            wave = np.sin(b * 0.7 + k * 1.57) * q * 0.9
        f = half - np.abs(y - wave) + n * 2.6 * q
        f = np.where((q > 1) | (q < 0), -9, f)
        t = np.where(f > 0, np.where(f > half * 0.72 * (1 if kind >= 9 else 1 + q), 3, np.where(f > half * 0.42, 2, np.where(f > half * 0.14, 1, 0))), -1)
        if kind < 9:
            t = np.where((t == 3) & (q > 0.55), 2, t)
    elif kind == 1:  # 산탄: 짧은 재 한 줄
        t = np.where((np.abs(y - 0.5) < 0.6) & (b > 2) & (b < 13 - k) & ~((b.astype(int) + k) % 5 == 3), np.where(b < 6, 2, np.where(b < 10, 1, 0)), t)
    elif kind in (2, 3):  # 못: 세 갈래로 갈라지는 바람
        for row, off, long in ((-3, 5, 26), (0, 0, 44), (3, 7, 24)):
            row = row if kind == 3 else round(row * 0.7)
            seg = (b.astype(int) + row * 5 + k * 3) % 13
            on = (np.floor(y) == row) & (b > off) & (b < off + long) & (seg < 9 - 6 * (b - off) / long)
            t = np.where(on, np.where(b < off + long * 0.3, 3, np.where(b < off + long * 0.65, 2, 1)), t)
    elif kind == 4:  # 화살: 가는 바람이 끊기며 흐른다
        bend = np.round(np.sin(b * 0.16 + k * 1.57) * np.clip(b / 40, 0, 1) * 1.2)
        seg = (b.astype(int) + k * 4) % 12
        on = (np.floor(y) == bend) & (b < 46) & (seg < 9 - b * 0.12)
        t = np.where(on, np.where(b < 14, 3, np.where(b < 30, 2, 1)), t)
    elif kind == 5:  # 탄두 화살: 피어 흩어지는 연기
        f = 1.6 + 2.6 * np.clip(b / 40, 0, 1) ** 0.6 - np.abs(y - np.sin(b * 0.22 + k * 1.57) * b * 0.03) + n * (3.0 + b * 0.12) - np.clip(b - 30, 0, 40) * 0.16
        lit = -y + n * 4
        t = np.where((f > 0) & (b < 60), np.where(lit > 1.4, 3, np.where(lit > -0.6, 2, 1)), t)
    elif kind == 8:  # 메스
        seg = (b.astype(int) + k * 2) % 7
        on = (np.floor(y) == 0) & (b < 24) & (seg < 5 - b * 0.12)
        t = np.where(on, np.where(b < 8, 3, np.where(b < 16, 2, 1)), t)
    return t


FIRE = ["#8a2412", "#e0561c", "#ffb03c", "#fff4bc"]
ICE = ["#1f4f86", "#3c98d4", "#93d8f4", "#f2fcff"]
SMOKE = ["#4a464c", "#77727a", "#a29ca2", "#ccc6c8"]
WIND = ["#5f6874", "#8d98a4", "#c4ced6", "#eef3f8"]
TAILS = [WIND, ["#4c3e34", "#7a624c", "#a88c6c", "#a88c6c"], WIND, WIND, WIND, SMOKE, FIRE, ICE, WIND, FIRE, ICE]


def star(look, k):
    """쇠끼리 부딪힌 자리: 길이가 제각각인 모난 불꽃 가시가 뻗었다 끝부터 끊긴다"""
    r = np.random.default_rng(40 + look)
    x, y = grid(48, 48)
    x, y = x - 24, y - 24
    d, a = np.hypot(x, y), np.arctan2(y, x)
    t = np.full(x.shape, -1)
    q = k / 5
    for i in range(11):
        way = i / 11 * math.tau + r.uniform(-0.2, 0.2)
        far = r.uniform(8, 13) if i % 2 else r.uniform(16, 23)
        fat = r.uniform(1.6, 2.6)
        u, v = x * math.cos(way) + y * math.sin(way), -x * math.sin(way) + y * math.cos(way)
        head, back = far * (0.45 + 0.55 * min(1, q * 2.2)), far * max(0.0, q - 0.24) * 1.25
        s = (u - back) / max(1e-3, head - back)
        half = fat * (1 - q * 0.55) * np.clip(np.minimum(s * 3.0 + 0.35, (1 - s) * 1.5), 0, 1)
        m = (s >= 0) & (s <= 1) & (np.abs(v) < half + 0.25)
        tone = np.where(np.abs(v) < half * 0.45, 3, np.where(s < 0.55, 2, 1)) - (1 if q > 0.6 else 0)
        t = np.where(m, np.maximum(t, np.maximum(tone, 0)), t)
    if k < 3:  # 한가운데 번쩍임은 각진 덩어리
        rim = [6.5, 5.0, 2.6][k] * (1 + 0.3 * np.cos(a * 5 + look) + 0.18 * np.cos(a * 9))
        t = np.where(d < rim, 3, np.where((d < rim + 1.4) & (t < 2), 2, t))
    return t


def crush(look, k):
    """납덩이가 찌그러지며 박힌다. 오른쪽으로 날아온 것: 세로로 선 압력 고리와 뒤로 튀는 납 조각"""
    r = np.random.default_rng(70 + look)
    x, y = grid(48, 48)
    x, y = x - 24, y - 24
    q = (k + 0.6) / 6
    t = np.full(x.shape, -1)
    n = blotch(x + look * 30, y + k, 3.0, look) - 0.5
    ry, rx = 4 + 17 * q ** 0.6, 1.6 + 6.5 * q ** 0.8
    d = np.hypot(x / rx, y / ry)
    t = np.where((np.abs(d - 1) < (0.42 - 0.3 * q) + n * 0.3 * (1 + q)) & (n > -0.5 + q * 0.62), np.where(x < 0, 3 - (k > 3), 2 - (k > 2)), t)
    if k < 3:  # 납작해진 납
        t = np.where((np.hypot((x + 1) / (3.4 - 0.5 * k), y / (5.0 + 1.6 * k)) < 1 + n * 0.5), np.where(x < -1.5, 3, np.where(y < 1, 2, 1)), t)
    for i in range(11):  # 조각
        a = math.pi + r.uniform(-1.25, 1.25)
        far = r.uniform(9, 23) * q ** 0.62
        size = r.uniform(1.0, 2.4) * (1 - 0.55 * q)
        cx, cy = math.cos(a) * far, math.sin(a) * far * 0.95 + 7 * q * q
        u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
        m = np.abs(u) / (size * 1.7) + np.abs(v) / size < 1
        t = np.where(m, np.where(v * math.cos(a) > 0.1, 3, 1 + i % 2), t)
    return t


def flare(k):
    """섬광탄: 눈부신 흰 덩어리에서 길고 짧은 빛살이 뻗고, 빛살만 남았다가 토막 난다. 128x128 다섯 칸"""
    r = np.random.default_rng(3)
    x, y = grid(128, 128)
    x, y = x - 64, y - 64
    d, a = np.hypot(x, y), np.arctan2(y, x)
    t = np.full(x.shape, -1)
    for i in range(22):
        way = i / 22 * math.tau + r.uniform(-0.09, 0.09)
        far = r.uniform(26, 40) if i % 2 else r.uniform(46, 63)
        fat = r.uniform(2.4, 4.6)
        u, v = x * math.cos(way) + y * math.sin(way), -x * math.sin(way) + y * math.cos(way)
        head, back = far * [0.62, 1.0, 1.0, 1.0, 1.0][k], far * [0, 0, 0.3, 0.55, 0.78][k]
        s = (u - back) / (head - back)
        half = fat * [1.0, 1.0, 0.8, 0.55, 0.35][k] * np.clip(np.minimum(s * 4 + 0.6, (1 - s) * 1.25), 0, 1)
        m = (s >= 0) & (s <= 1) & (np.abs(v) < half + 0.2)
        if k >= 3:
            m &= np.mod(np.floor(u / 5) + i, 3) != 0
        t = np.where(m, np.maximum(t, np.where(np.abs(v) < half * 0.55, 3, np.where(s < 0.6, 2, 1)) - (k == 4)), t)
    if k < 3:
        rim = [25, 21, 9][k] * (1 + 0.16 * np.cos(a * 7 + 1) + 0.1 * np.cos(a * 13))
        t = np.where(d < rim, 3, np.where((d < rim + 2.4) & (t < 3), 2, np.where((d < rim + 4) & (t < 2), 1, t)))
    return t


def burning(k):
    """공중에서 타는 조명탄: 흰 심지에서 붉은 불꽃이 갈라져 이글거린다. 32x32 여섯 칸"""
    r = np.random.default_rng(20 + k)
    x, y = grid(32, 32)
    x, y = x - 16, y - 16
    d, a = np.hypot(x, y), np.arctan2(y, x)
    t = np.full(x.shape, -1)
    turn = k * 0.7
    rim = 6.4 + 1.6 * np.cos(a * 6 + turn) + 1.2 * np.cos(a * 11 - turn * 2) + 1.4 * np.clip(-y, 0, 6) / 6
    for i, (size, tone) in enumerate(((1.0, 0), (0.78, 1), (0.52, 2), (0.3, 3))):
        t = np.where(d < rim * size, tone, t)
    for i in range(7):
        way = i / 7 * math.tau + r.uniform(-0.3, 0.3)
        far = r.uniform(9, 15)
        u, v = x * math.cos(way) + y * math.sin(way), -x * math.sin(way) + y * math.cos(way)
        m = (u > 6) & (u < far) & (np.abs(v) < 0.7) & (np.floor(u) % 4 != i % 4)
        t = np.where(m & (t < 0), np.where(u < 10, 2, 1), t)
    return t


def whirl(k):
    """도는 카람빗이 남기는 초승달 둘. 앞은 굵고 뒤는 가늘게 끊긴다"""
    x, y = grid(40, 40)
    x, y = x - 20, y - 20
    d, a = np.hypot(x, y), np.arctan2(y, x)
    t = np.full(x.shape, -1)
    for side, long, big in ((0, 2.5, 1.0), (math.pi, 1.9, 0.7)):
        back = np.mod(k / 8 * math.tau + side - a, math.tau) / long  # 0: 날 끝, 1: 꼬리 끝
        half = 2.3 * big * np.clip(1 - back, 0, 1) ** 0.8 * np.clip(back * 9 + 0.3, 0, 1)
        off = d - (14.5 - back * 2.2)
        m = (back < 1) & (np.abs(off) < half) & ~((back > 0.6) & (np.sin(a * 23 + d) > 0.2))
        tone = np.where(off > half * 0.25, 3, np.where(off > -half * 0.4, 2, 1)) - (back > 0.55)
        t = np.where(m, np.maximum(t, np.maximum(tone, 0)), t)
    return t


def oval(w, h, rx, ry):
    """타원까지의 거리(안쪽이 양수)와 각도"""
    x, y = grid(w, h)
    x, y = x - w / 2, y - h / 2
    d = np.hypot(x / rx, y / ry)
    g = np.hypot(x / rx / rx, y / ry / ry) / np.maximum(d, 1e-6)
    return (1 - d) / np.maximum(g, 1e-6), np.arctan2(y / ry, x / rx), x, y


def dome(k):
    """보호막: 육각 결이 흐르는 얇은 막. 테두리는 굵기가 달라지고 빛 두 줄기가 돈다"""
    f, a, x, y = oval(56, 84, 24, 39)
    turn = k / 8 * math.tau / 2
    run = np.minimum(np.mod(a - turn, math.pi), 9)  # 두 줄기
    edge = 1.15 + 0.75 * (run < 0.75)
    m = (f > 0) & (f < edge)
    tone = np.where(m, np.where(run < 0.5, 3, np.where(run < 0.95, 2, 1)), -1)
    alpha = np.where(m, np.where(tone == 3, 255, np.where(tone == 2, 225, 165)), 0)
    # 안쪽의 육각 결. 가장자리에 가까울수록 또렷하다
    u, v = np.floor(x) + 200, np.floor(y) + 200
    row = np.floor(v / 5).astype(int)
    p = np.mod(u + row * 5, 10)
    cell = ((np.mod(v, 5) == 0) & (p >= 2) & (p <= 6)) | ((np.mod(v, 5) > 0) & (p == np.where(np.mod(v, 5) < 3, 1, 0) + 0)) & (np.mod(v, 5) < 5)
    inner = (f >= edge) & (f < 11)
    glint = np.mod(y * 0.09 + x * 0.05 - k / 8, 1.0) < 0.3
    hexes = inner & cell & (f < np.where(glint, 11, 6))
    tone = np.where(hexes, np.where(glint, 3, 1), tone)
    alpha = np.where(hexes, np.where(glint, 120, 84) * np.clip(1.15 - f / 13, 0, 1), alpha)
    film = (f >= edge) & ~hexes
    tone = np.where(film, 1, tone)
    alpha = np.where(film, np.where(f < 4, 46, 20), alpha)
    return tone, alpha.astype(np.uint8)


def shatter(k):
    """깨진 막: 조각나 밖으로 밀려나며 작아진다"""
    q = k / 5
    f, a, x, y = oval(80, 104, 24 + 11 * q ** 0.6, 39 + 9 * q ** 0.6)
    n = 17
    s = a / math.tau * n + 0.6 * np.sin(a * 3)
    part = np.floor(s).astype(int) % n
    w = np.abs(np.mod(s, 1.0) - 0.5)
    size = np.array([0.5, 0.36, 0.44, 0.3, 0.48, 0.4, 0.34][:7])[part % 7] * (1 - q * 0.9)
    m = (np.abs(f - 1.5) < (2.4 - 1.5 * q) * np.clip(1.2 - w / np.maximum(size, 0.01) * 0.9, 0, 1)) & (w < size)
    tone = np.where(m, np.where(f < 1.3, 3, np.where(part % 3 == 0, 2, 1)) - (q > 0.55), -1)
    return np.where(m, np.maximum(tone, 0), -1)


def stance(k):
    """방어 태세: 몸 앞을 막는 두툼한 판 셋과 등 뒤의 작은 판 둘. 빛이 위에서 아래로 훑는다"""
    f, a, x, y = oval(72, 88, 29, 39)
    tone, alpha = np.full(x.shape, -1), np.zeros(x.shape)
    for n, (mid, half, fat) in enumerate(((-0.7, 0.29, 6.2), (0.0, 0.33, 7.0), (0.7, 0.29, 6.2), (math.pi - 0.45, 0.24, 4.0), (math.pi + 0.45, 0.24, 4.0))):
        off = (np.mod(a - mid + math.pi, math.tau) - math.pi) / half
        cut = np.clip((np.abs(off) - 0.74) / 0.26, 0, 1) * fat * 0.55  # 모서리를 비스듬히 자른다
        m = (np.abs(off) < 1) & (f > cut) & (f < fat - cut * 0.5)
        pad = np.pad(m, 1)
        rim = m & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        lit = np.abs(np.mod(y / 88 + 0.5 - k / 6 + f * 0.01, 1.0) - 0.5) < 0.07
        ridge = np.abs(f - fat * 0.55) < 0.6
        t = np.where(rim, np.where(f < fat * 0.45, 3, 1), np.where(ridge, 0, np.where(f < fat * 0.55, 2, 1)))
        t = np.where(lit & m, np.minimum(3, t + 1), t)
        tone = np.where(m, t, tone)
        alpha = np.where(m, np.where(rim | lit, 240, np.where(t == 2, 150, 110)) * (1.0 if n < 3 else 0.6), alpha)
    return tone, alpha.astype(np.uint8)


def junk(kind, turn):
    """차 조각: 0 문짝 1 바퀴 2 보닛. 16방향, 32x32"""
    x, y = grid(32, 32)
    x, y = x - 16, y - 16
    a = turn / 16 * math.tau
    u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
    lx, ly = -math.sin(a - 0.5), -math.cos(a - 0.5)  # 빛은 늘 위에서
    out = np.zeros((32, 32, 4), np.uint8)

    def fill(m, c):
        out[m, :3], out[m, 3] = rgb(c), 255
    rust = blotch(u + 40 + kind * 30, v + 20, 3.0, kind) > 0.62
    if kind == 1:
        d, w = np.hypot(u, v), np.arctan2(v, u)
        fill(d < 7.6, "#0c0c10")
        fill(d < 6.7, "#1d1d23")
        fill((d < 6.7) & (d > 5.4) & (np.sin(w * 12) > 0.1), "#34343c")
        fill((d < 6.3) & (d > 4.6) & (x * 0.5 + y < -3.6), "#4a4a54")
        fill(d < 4.3, "#23242a")
        fill(d < 3.6, "#8a8d94")
        fill((d < 3.6) & (x * 0.5 + y > 1.0), "#5c5f68")
        fill((d < 3.0) & (d > 1.4) & (np.sin(w * 5) > 0.55), "#23242a")
        fill(d < 1.1, "#c4c8ce")
        return out
    if kind == 0:  # 문짝: 유리가 깨진 창틀, 손잡이, 찌그러진 아래
        body = (np.abs(u) < 9.4 + (v > 2) * 0.8) & (v > -7.6 + np.clip(-u - 5, 0, 9) * 0.9) & (v < 7.0 + np.sin(u * 0.8) * 0.6)
        ramp = ["#2b1a17", "#5c3a30", "#86584a", "#ab7a64"]
    else:  # 보닛: 휘어 들린 강판
        bow = v + (u / 12.0) ** 2 * 2.6
        body = (np.abs(u) < 12.6) & (np.abs(bow) < 4.0 - (np.abs(u) > 10) * 1.0)
        ramp = ["#2b1a17", "#643f33", "#90604f", "#b88670"]
    pad = np.pad(body, 1)
    rim = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~body
    fill(rim, "#0e0a0c")
    shade = u * lx + v * ly
    fill(body, ramp[2])
    fill(body & (shade < -2.2), ramp[1])
    fill(body & (shade > 3.0), ramp[3])
    fill(body & rust, "#6e3a20")
    fill(body & (blotch(u + 40 + kind * 30, v + 20, 3.0, kind) > 0.72), "#a05a2c")
    if kind == 0:
        pane = (np.abs(u + 0.4) < 6.6) & (v > -5.4 + np.clip(-u - 3, 0, 9) * 0.9) & (v < -0.6)
        fill(pane, "#12161c")
        fill(pane & (np.abs(u * 0.7 + v + 3) < 0.8), "#5f7a88")
        fill(pane & (v > -2.2 + np.abs(np.sin(u * 1.3)) * 1.6), "#35505e")
        fill(body & (np.abs(v - 0.4) < 0.6), ramp[0])
        fill((np.abs(u - 5) < 2.0) & (np.abs(v - 2.4) < 0.7), "#c4c6ca")
        fill(body & (np.abs(v - 4.8 - np.sin(u) * 0.3) < 0.5), ramp[1])
    else:
        fill(body & (np.abs(bow) < 0.5) & (np.abs(u) < 9), ramp[1])
        fill(body & (np.abs(np.abs(u) - 7) < 0.6) & (np.abs(bow) < 2.4), ramp[1])
        fill(body & (np.hypot(u - 3, (v - 1) * 1.6) < 1.8), "#1a1416")
    return out


def brand(size, k):
    """광선에 녹은 자국: 하얗게 끓다가 붉게 식고 검은 딱지가 남는다. 48x16"""
    x, y = grid(48, 16)
    x, y = x - 24, (y - 8) * 2.3
    n = blotch(x + size * 50, y * 0.7, 3.4, 3) - 0.5
    r = [8.0, 13.0][size]
    d = np.hypot(x, y) - n * r * 0.75
    crack = np.abs(n + 0.02 * np.sin(x)) < 0.05
    out = np.zeros((16, 48, 4), np.uint8)

    def fill(m, c, al=255):
        out[m, :3], out[m, 3] = rgb(c), al
    fill((d < r * 1.35) & ((np.floor(x) + np.floor(y / 2.3)) % 2 == 0), "#120d12", 150)
    fill(d < r * 1.1, "#120d12", 225)
    fill(d < r * 0.85, "#2a1a1e", 240)
    hot = [["#7a1c10", "#e85a1c", "#ffc658", "#fffbe0"], ["#6a180e", "#c83c14", "#ff8c2c", "#ffd878"], ["#4a120e", "#96260f", "#d8501a", "#f08a30"], ["#34100e", "#5e180e", "#962a12", None]]
    if k < 4:
        for m, c in zip((d < r * (0.85 - 0.12 * k), d < r * (0.66 - 0.13 * k), d < r * (0.46 - 0.12 * k), d < r * (0.26 - 0.08 * k)), hot[k]):
            if c:
                fill(m, c)
        if k >= 2:  # 식은 딱지가 갈라져 속불이 보인다
            fill((d < r * 0.8) & ~crack & (n > -0.08), "#1e1418")
    else:
        fill((d < r * 0.8) & crack, "#0a070a")
        fill((d < r * 0.7) & (n > 0.18), "#3a2a2c")
    return out


PROPS = {
    "cross": ["..KKK..", "..KRK..", "KKKRKKK", "KRRRRRK", "KKKRKKK", "..KRK..", "..KKK.."],
    "tape": [".KKKKKKK.", "KwwLwLwwK", "KwwwRwwwK", "KwLRRRLwK", "KwwwRwwwK", "KwwLwLwwK", ".KKKKKKK."],
    "shell": ["..KKKKKKKK..", ".KrRRRRKyYK.", ".KrRRRRKyYK.", ".KdrrrrKoyK.", "..KKKKKKKK.."],
    "box": [".KKKKKKKKK.", "KLLLLLLLLLK", "KLgggKgggGK", "KgggKyKggGK", "KggKyoyKgGK", "KgggKyKggGK", "KgggGKGGGGK", "KGGGGGGGGGK", ".KKKKKKKKK."],
    "mag": [".KKKKK.", "KoyoyoK", "KwsssdK", "KwsdsdK", "KwsssdK", "KwsdsdK", "KwsssdK", "KwsdsdK", "KwsssdK", "KdddddK", ".KKKKK."],
    "cash": ["..KKKKKKKK.", ".KLgLggLgLK", "KLGGwGGwGGK", "KgGwLwwLwGK", "KgGGwGGwGGK", "KgdgdgdgdK.", ".KKKKKKKK.."],
    "holster": [".KKKKKK.", ".KbBbbK.", "KKKKKKKK", "KBbbbbdK", "KBBbbbdK", "KyyyoooK", "KBbbbbdK", "KBbbbbdK", "KKKKKKKK", "KBbbbddK", ".KBbbdK.", ".KBbbdK.", "..KKKK.."],
}
INK = {"K": "#120e14", "r": "#8a2420", "R": "#c03c30", "d": "#4a2420", "y": "#e0bc60", "Y": "#f6e2a0", "o": "#a07c34", "L": "#8c946a", "g": "#626a48", "G": "#454c34",
       "w": "#8c92a2", "s": "#5a6070", "b": "#5e3e26", "B": "#87603c"}
INK_AID = {**INK, "w": "#f2ece0", "L": "#c8bca8", "R": "#d83a34", "r": "#f4f0e6"}
INK_CASH = {**INK, "L": "#a8e0a8", "g": "#5fae6c", "G": "#2f7a42", "d": "#1c4a2a", "w": "#c8f0c0"}
INK2 = {**INK, "d": "#363c4a"}

for s in range(2, 7):
    for look in range(8):
        put(((s - 2) * 8 + look) * 8, 0, grain(s, look), GREY)
for s in range(3, 9):
    for look in range(8):
        put(((s - 3) * 8 + look) * 12, 8, smoke(s, look), GREY)
for kind, ramp in enumerate(TAILS):
    for k in range(4):
        put(k * 64, 20 + kind * 12, tail(kind, k), ramp)
for look in range(2):
    for k in range(6):
        put((look * 6 + k) * 48, 152, star(look, k), ["#b8481c", "#f08a28", "#ffd060", "#fffbe8"])
for look in range(2):
    for k in range(6):
        put((look * 6 + k) * 48, 824, crush(look, k), ["#4a5262", "#7e8898", "#bcc6d2", "#ffffff"])
for k in range(6):
    put(k * 32, 792, burning(k), ["#7c1410", "#e03a20", "#ffa060", "#fff4e0"])
for k in range(5):
    put(k * 128, 664, flare(k), ["#6f7a86", "#c0ccd4", "#f2f0d8", "#ffffff"])
for k in range(8):
    put(k * 40, 200, whirl(k), ["#5a6678", "#8ea0b4", "#cfdce8", "#ffffff"])
    t, al = dome(k)
    put(k * 56, 240, t, GREY, al)
for k in range(6):
    put(k * 80, 324, shatter(k), GREY)
    t, al = stance(k)
    put(k * 72, 428, t, ["#5a5a5a", "#8c8c8c", "#c8c8c8", "#ffffff"], al)
for kind in range(3):
    for t in range(16):
        page[516 + kind * 32:548 + kind * 32, t * 32:t * 32 + 32] = junk(kind, t)
for size in range(2):
    for k in range(5):
        page[612 + size * 16:628 + size * 16, k * 48:k * 48 + 48] = brand(size, k)
for i, (name, rows) in enumerate(PROPS.items()):
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                page[644 + y, i * 16 + x] = [*rgb((INK2 if name == "mag" else INK_CASH if name == "cash" else INK_AID if name in ("cross", "tape") else INK)[c]), 255]
Image.fromarray(page).save("art/spray.png")
o = Image.new("RGBA", (W, H), (70, 74, 84, 255))
o.alpha_composite(Image.fromarray(page))
o.resize((W * 3, H * 3), 0).save("/tmp/v.png")
