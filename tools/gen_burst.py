"""부푼 좀비가 터지는 모습(art/burst.png). 위: 몸이 찢겨 살과 피와 고름이 튀는 12칸(176x144) x 4줄(두 모양, 작은 두 모양). 아래: 바닥에 번지는 얼룩 3모양 x 네 크기(176x72).

알갱이를 날려 지나온 길을 거리장으로 칠한다. 재질(피, 살, 고름, 뼈)마다 다섯 색이고, 위에서 빛을 받아 아래가 어둡다."""
import math

import numpy as np
from PIL import Image

from pixel import blotch

W, H, N = 176, 144, 12
OX, OY = W / 2, 92.0  # 몸 한가운데
hexed = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)
RAMP = {
    "blood": ["#24050b", "#4e0a14", "#7e121c", "#a8242c", "#d4564e"],
    "meat": ["#2e0a10", "#611822", "#94303a", "#bf5450", "#e29884"],
    "pus": ["#3c2a14", "#77561f", "#ab8632", "#d2b45a", "#f0e2a0"],
    "bone": ["#33251f", "#7c6a54", "#b8a684", "#dccfae", "#f6eed6"],
}
GY, GX = np.mgrid[0:H, 0:W] + 0.5


def burst(look, big=1.0):
    X, Y = (GX - OX) / big + OX, (GY - OY) / big + OY
    r = np.random.default_rng(71 + look)
    lean = [(r.random() * math.tau, r.uniform(0.6, 1.0)) for _ in range(4)]  # 많이 찢어진 쪽

    def way():
        if r.random() < 0.3:
            return r.random() * math.tau
        a, _ = lean[int(r.integers(4))]
        return a + r.normal(0, 0.42)
    ph = r.random(6) * math.tau
    amp = r.uniform(0.5, 1.3, 6)
    ragged = lambda a: sum(amp[i] * np.sin(a * n + ph[i]) * (6.5 / (1 + i * 0.6)) for i, n in enumerate((1, 2, 3, 5, 8, 13))) * 0.5
    flakes = []  # (재질, 각도, 빠르기, 굵기, 꼬리, 늦음)
    for i in range(15):  # 굵은 핏줄기: 고르지 않게 몰린다
        a = way()
        flakes.append(("blood", a, r.uniform(34, 74) * (1 + 0.25 * math.cos(a * 2)), r.uniform(2.4, 4.6), r.uniform(0.3, 0.46), 0.0))
    for i in range(30):
        flakes.append(("blood", r.random() * math.tau, r.uniform(20, 84), r.uniform(0.9, 2.0), r.uniform(0.12, 0.3), r.uniform(0, 0.05)))
    for i in range(12):  # 살점
        flakes.append(("meat", way(), r.uniform(18, 62), r.uniform(2.6, 4.8), 0.05, 0.0))
    for i in range(14):  # 고름은 안쪽에서 늦게, 끈적하게
        flakes.append(("pus", way(), r.uniform(14, 52), r.uniform(1.4, 3.0), r.uniform(0.2, 0.42), 0.05))
    for i in range(9):
        flakes.append(("bone", way(), r.uniform(30, 80), r.uniform(1.0, 1.6), 0.07, 0.03))
    out = []
    for f in range(N):
        t = (f + 0.6) / N
        px = np.zeros((H, W, 4), np.uint8)
        for kind in ("blood", "pus", "meat", "bone"):
            field = np.full((H, W), -9.0)
            for mat, a, v, size, tail, late in flakes:
                if mat != kind:
                    continue
                q1 = max(0.0, t - late)
                q0 = max(0.0, q1 - tail * (1 - 0.55 * t))
                go = lambda q: (OX + math.cos(a) * v * (1 - (1 - min(q, 1)) ** 2.6), OY + math.sin(a) * v * 0.86 * (1 - (1 - min(q, 1)) ** 2.6) + 74 * q * q - 8 * q)
                (x0, y0), (x1, y1) = go(q0), go(q1)
                dx, dy = x1 - x0, y1 - y0
                w = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
                fat = size * (0.3 + 0.7 * w) * (1.25 - 0.95 * t if kind in ("blood", "pus") else 1.05 - 0.45 * t)
                d = fat - np.hypot(X - x0 - dx * w, Y - y0 - dy * w)
                field = np.maximum(field, d)
            if kind in ("blood", "meat") and f < 4:  # 갓 터진 덩어리: 가장자리가 해지고 속이 비어 간다
                rr = np.hypot((X - OX) / 1.05, Y - OY)
                a = np.arctan2(Y - OY, X - OX)
                rag = ragged(a)
                far = [19, 28, 34, 37][f] + rag * [0.5, 1.1, 1.6, 2.0][f] - (4 if kind == "meat" else 0)
                hollow = [-9, 6, 19, 30][f] + rag * 0.8
                wall = np.minimum(far - rr, rr - hollow)
                if kind == "meat":  # 껍질은 조각조각 갈라진다
                    wall = np.where(np.sin(a * 4 + ph[2]) + 0.8 * np.sin(a * 7 + ph[3]) + 0.5 * np.sin(a * 11 + ph[4]) > [-2, -0.5, 0.1, 0.7][f], wall, -9)
                else:
                    wall = np.where(np.sin(a * 3 + ph[1]) + 0.8 * np.sin(a * 8 + ph[0]) > [-3, -3, -1.0, 0.15][f], wall, -9)
                field = np.maximum(field, np.minimum(wall, 6) * 0.8)
            rough = blotch(X + look * 40, Y + f * 3, 3.0, 3 if kind == "blood" else 8) - 0.5
            field = np.where(field > -1.5, field + rough * (1.9 if kind != "bone" else 0.5), field)
            field -= np.clip((Y - OY - 20 - 14 * np.abs(np.sin(X * 0.7))) * 0.5, 0, 9) + max(0.0, t - 0.62) * 3.2  # 바닥에 닿은 것은 사라진다
            m = field > 0
            if not m.any():
                continue
            up = np.pad(field, ((1, 0), (0, 0)))[:-1]
            left = np.pad(field, ((0, 0), (1, 0)))[:, :-1]
            slope = np.clip(field - up, -1, 1) * 0.95 + np.clip(field - left, -1, 1) * 0.45
            tone = 1.7 + slope * 1.25 + np.clip(field, 0, 3) * 0.22 + rough * 1.1 - 0.35 * t
            tone = np.clip(tone.astype(int), 0, 4)
            if kind in ("meat", "pus", "bone"):  # 덩어리는 어두운 테로 피에서 떨어져 보인다
                rim = np.pad(m, 1)
                rim = (rim[:-2, 1:-1] | rim[2:, 1:-1] | rim[1:-1, :-2] | rim[1:-1, 2:]) & ~m
                px[rim, :3], px[rim, 3] = hexed(RAMP["blood"][0]), 255
            px[m, :3] = np.array([hexed(c) for c in RAMP[kind]])[tone][m]
            px[m, 3] = 255
        # 처음 두 칸: 찢어진 틈으로 고름과 뼈가 비친다
        if f == 0:
            core = np.hypot((X - OX) / 1.1, Y - OY)
            a = np.arctan2(Y - OY, X - OX)
            tear = np.abs(blotch(X + look * 31, Y, 7.0, 4) - 0.5) < 0.05
            m = tear & (core < 17)
            px[m, :3], px[m, 3] = hexed(RAMP["pus"][4]), 255
            m = tear & (core < 17) & (core > 9)
            px[m, :3] = hexed(RAMP["pus"][3])
        out.append(px)
    return out


def splat(look, big):
    """바닥에 납작하게 퍼진 얼룩: 가운데는 고이고, 바깥은 방사형 줄기와 방울"""
    h, w = 72, 176
    r = np.random.default_rng(9 + look)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    x, y = (x - w / 2) / big, (y - h / 2) / 0.42 / big
    rr, a = np.hypot(x, y), np.arctan2(y, x)
    field = 26 + 9 * np.sin(a * 2 + look * 1.7) + 6 * np.sin(a * 3 + look * 2.9) + 4 * np.sin(a * 7 + look) + 3 * np.sin(a * 12 + 1) - rr
    for i in range(26):  # 뻗은 줄기 끝에 방울이 맺힌다
        t, far = r.random() * math.tau, r.uniform(38, 80)
        ux, uy = math.cos(t), math.sin(t)
        along = np.clip(x * ux + y * uy, 0, far)
        d = np.hypot(x - ux * along, y - uy * along)
        field = np.maximum(field, (3.2 * (1 - along / far) ** 0.7 + 0.6) * (r.random() < 0.7) - d)
        field = np.maximum(field, r.uniform(1.6, 4.6) - np.hypot(x - ux * far, y - uy * far))
    field += (blotch(x, y * 0.6, 5, look) - 0.5) * 5
    m = field > 0
    pool = field + (blotch(x + 60, y, 9, look + 2) - 0.5) * 12
    tone = np.where(pool > 17, 2, np.where(pool > 3, 1, 0))
    px = np.zeros((h, w, 4), np.uint8)
    ink = np.array([hexed(c) for c in ("#2a070c", "#43090f", "#5c0e16", "#8a2a2c")])
    wet = (pool > 21) & ((blotch(x, y * 2.2, 4, look + 5)) > 0.66)  # 젖은 윤기
    tone = np.where(wet, 3, tone)
    px[m, :3], px[m, 3] = ink[tone][m], 235
    for i in range(11):  # 고름과 살 찌꺼기
        q, far = r.random() * math.tau, r.uniform(4, 46)
        cx, cy, s = math.cos(q) * far, math.sin(q) * far, r.uniform(1.0, 2.4)
        d = s - np.hypot(x - cx, (y - cy) * 0.75 + (x - cx) * 0.3)
        kind = "pus" if i % 3 else "meat"
        px[d > -1.0, :3], px[d > -1.0, 3] = hexed("#24050b"), 235
        px[d > 0, :3] = hexed(RAMP[kind][0])
        px[(d > 0) & (y < cy), :3] = hexed(RAMP[kind][1])
        px[(d > s * 0.45) & (y < cy), :3] = hexed(RAMP[kind][2])
    return px


page = np.zeros((H * 4 + 72, W * N, 4), np.uint8)
for row in range(4):  # 2모양 x (보통, 작은 것)
    for f, px in enumerate(burst(row % 2, 1.0 if row < 2 else 0.72)):
        px[0], px[-1], px[:, 0], px[:, -1] = 0, 0, 0, 0
        page[row * H:row * H + H, f * W:f * W + W] = px
for look in range(3):  # 번져 나가는 네 크기
    for k, big in enumerate((0.4, 0.58, 0.78, 1.0)):
        page[H * 4:, (look * 4 + k) * W:(look * 4 + k) * W + W] = splat(look, big)
Image.fromarray(page).save("art/burst.png")
o = Image.new("RGBA", (W * 12, H * 4 + 72), (70, 74, 84, 255))
o.alpha_composite(Image.fromarray(page))
o.save("/tmp/v.png")
