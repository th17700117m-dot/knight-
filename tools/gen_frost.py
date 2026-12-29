"""바닥에서 얼음 가시가 솟는 그림(art/frost.png). 240x120 한 칸, 12장 x 2크기(반지름 105, 78). 바닥 가운데는 (120, 78).

가시마다 왼쪽 면은 밝고 오른쪽 면은 어둡다. 0~3 바깥으로 번지며 솟고, 4~8 서 있고(빛이 스친다), 9~11 금이 가 부서져 내린다."""
import math

import numpy as np
from PIL import Image

W, H, N = 240, 120, 12
CX, CY = 120, 78
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)
INK = [rgb(c) for c in ("#173a5e", "#2f6fa2", "#5fb0d8", "#a9e0f4", "#ecfcff")]
Y, X = np.mgrid[0:H, 0:W] + 0.5


def spike(px, x, y, lean, long, fat, tone, crack=0.0, r=None):
    """(x, y)에서 lean 만큼 기운 뾰족한 결정. 뿌리는 바닥에 묻힌다"""
    ux, uy = math.sin(lean), -math.cos(lean)
    u, v = (X - x) * ux + (Y - y) * uy, (X - x) * -uy + (Y - y) * ux
    q = u / long
    half = fat * np.where(q < 0.62, 0.72 + 0.45 * q, np.clip(1 - q, 0, 1) / 0.38)
    m = (u > -1.5) & (q < 1) & (np.abs(v) < half)
    if crack > 0:  # 금이 가며 토막이 빠진다
        cut = np.floor(u / 4 + v * 0.35)
        m &= np.mod(cut * 7 + 3, 5) >= crack * 5
    pad = np.pad(m, 1)
    rim = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~m & (Y < y + 1.5)
    px[rim, :3], px[rim, 3] = INK[0], 255
    side = v < half * (0.1 - 0.35 * q)
    t = np.where(side, 3, 1)
    t = np.where(side & (v < -half + 1.3), 4, t)
    t = np.where(~side & (v > half - 1.2), 2, t)
    t = np.where(q < 0.16, np.maximum(t - 1, 0), t)
    if tone:
        band = np.abs(u - tone * long) < 1.6
        t = np.where(band, 4, t)
    px[m, :3], px[m, 3] = np.array(INK)[t][m], 255


def cell(k, big):
    r = np.random.default_rng(5)
    px = np.zeros((H, W, 4), np.uint8)
    seeds = []
    for i in range(34):
        a = i * 2.39996 + r.uniform(-0.3, 0.3)
        far = 0.16 + 0.8 * math.sqrt((i + 0.5) / 34)
        seeds.append((far, a, r.uniform(0.65, 1.25), r.uniform(-0.2, 0.2), r.random(), i))
    # 바닥의 서리: 가지를 치며 번진 살얼음
    grow = min(1.0, (k + 1) / 4)
    fade = max(0, k - 8) / 3
    x, y = (X - CX) / (105 * big), (Y - CY) / (105 * big * 0.4)
    d, a = np.hypot(x, y), np.arctan2(y, x)
    rim = grow * (0.86 + 0.07 * np.sin(a * 9) + 0.06 * np.sin(a * 17 + 1) + 0.04 * np.sin(a * 31))
    arms = np.abs(np.sin(a * 10 + 1.4 * np.sin(d * 9))) < 0.1 + 0.1 * (1 - d)
    twig = np.abs(np.sin(d * 34 + np.abs(np.sin(a * 10)) * 5)) < 0.22
    dots = (np.floor(X) + np.floor(Y)) % 2 == 0
    m = d < rim
    ice = m & (arms | (twig & dots)) & (d > 0.08)
    px[m & dots, :3], px[m & dots, 3] = INK[1], int(90 * (1 - fade))
    px[ice, :3], px[ice, 3] = np.where(d[ice][:, None] > rim[ice][:, None] * 0.75, INK[3], INK[2]), int(220 * (1 - fade * 0.8))
    for far, a, size, tilt, o, i in sorted(seeds, key=lambda s: s[0] * math.sin(s[1])):
        t = k - far * 2.6
        if t < 0:
            continue
        up = [0.45, 0.9, 1.12][int(t)] if t < 3 else 1.0
        crack = 0.0
        if k >= 9:
            crack = (k - 8) * 0.26 + o * 0.22
            up *= 1 - 0.16 * (k - 8)
        if crack > 0.95:
            continue
        sx, sy = CX + math.cos(a) * far * 105 * big, CY + math.sin(a) * far * 105 * big * 0.4
        long = (11 + 15 * size) * up * (0.8 + 0.35 * far) * (0.86 + 0.14 * big)
        shine = ((k - 4) * 0.3 + o * 0.5) if 4 <= k <= 8 else 0
        lean = math.cos(a) * 0.62 * far + tilt
        spike(px, sx - 3, sy + 0.6, lean - 0.42, long * 0.5, 2.0 + size * 0.7, 0, crack)
        spike(px, sx, sy, lean, long, 2.6 + size * 1.2, shine if shine < 1 else 0, crack)
        if i % 2:
            spike(px, sx + 3.4, sy + 1, lean + 0.5, long * 0.42, 1.9 + size * 0.6, 0, crack)
    if k >= 9:  # 떨어진 조각
        for i in range(60):
            a, far = r.random() * math.tau, math.sqrt(r.random())
            sx, sy = int(CX + math.cos(a) * far * 100 * big), int(CY + math.sin(a) * far * 40 * big + (k - 11) * r.uniform(0, 7))
            if 1 < sx < W - 3 and 1 < sy < H - 2:
                px[sy, sx:sx + 1 + i % 2, :3], px[sy, sx:sx + 1 + i % 2, 3] = INK[2 + i % 3], 255
                px[sy + 1, sx, :3], px[sy + 1, sx, 3] = INK[1], 255
    return px


page = np.zeros((H * 2, W * N, 4), np.uint8)
for row, big in enumerate((1.0, 0.743)):
    for k in range(N):
        page[row * H:row * H + H, k * W:k * W + W] = cell(k, big)
Image.fromarray(page).save("art/frost.png")
o = Image.new("RGBA", (W * 4, H * 4), (50, 48, 58, 255))
for i, (row, k) in enumerate([(0, k) for k in range(12)] + [(1, 1), (1, 3), (1, 6), (1, 10)]):
    o.alpha_composite(Image.fromarray(cell(k, (1.0, 0.743)[row])), (i % 4 * W, i // 4 * H))
o.resize((o.width * 2, o.height * 2), 0).save("/tmp/v.png")
