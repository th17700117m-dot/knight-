"""흑도의 검기가 지나간 바닥(art/gash.png). 가로 440의 긴 칼자국 하나. 세로로 6단계 x 모양 2.

가운데가 굵고 두 끝은 실처럼 가늘다. 속은 먹처럼 검고, 위쪽 안벽에는 식어 가는 검붉은 결, 아래쪽 턱에는 들린 바닥의 단면이 보인다.
곁에는 갈라져 나온 짧은 자국과 튄 조각이 있다. 뒤 단계로 갈수록 식고, 결을 따라 끊기며 끝에서부터 아문다."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

W, H, STEPS, LOOKS = 440, 28, 6, 2
MID = 13
VOID, INK, WINE, RED, HOT = (6, 4, 9), (20, 12, 24), (74, 10, 26), (178, 26, 40), (255, 176, 150)
LIP, EDGE, CHIP = (92, 84, 88), (134, 124, 124), (52, 46, 52)


def noise(r, n, size):
    """이어진 잡음 -1~1"""
    p = [r.uniform(-1, 1) for _ in range(n // size + 3)]
    out = []
    for x in range(n):
        i, f = x // size, (x % size) / size
        f = f * f * (3 - 2 * f)
        out.append(p[i] * (1 - f) + p[i + 1] * f)
    return out


def rows(look):
    r = random.Random(311 + look * 7)
    bend, up, low, fine = noise(r, W, 70), noise(r, W, 9), noise(r, W, 7), noise(r, W, 3)
    side = []  # 곁가지 [x, 위/아래, 길이, 굵기]
    x = 46
    while x < W - 46:
        side.append((x, r.choice((-1, 1)), r.uniform(12, 30), r.uniform(1.4, 2.8)))
        x += r.randint(20, 44)
    chips = [(r.randint(24, W - 24), r.choice((-1, 1)) * r.uniform(5.5, 10.5), r.randint(1, 3)) for _ in range(46)]
    grain = [[r.random() for _ in range(W)] for _ in range(H)]
    heal = [abs(v) for v in noise(r, W, 14)]
    out = []
    for step in range(STEPS):
        shut = [0, 0, 0, 0.3, 0.58, 0.82][step]
        a = np.zeros((H, W, 4), np.uint8)

        def put(x, y, c, alpha=255):
            if 0 <= x < W and 0 <= y < H:
                a[y, x] = (*c, alpha)
        top, bot = {}, {}
        for x in range(W):
            q = min(x, W - 1 - x) / (W / 2)
            wide = min(1.0, q * 2.3) ** 0.75  # 끝에서 빠르게 굵어진다
            wide = max(0.0, wide * (1 - shut * 0.55) - shut * (0.25 + 0.95 * heal[x]) * (1.35 - q * 0.6))
            if wide <= 0.02:
                continue
            c = MID + bend[x] * 1.3
            t, b = c - wide * (2.5 + up[x] * 1.1 + fine[x] * 0.5), c + wide * (2.7 + low[x] * 1.2 + fine[-x] * 0.5)
            top[x], bot[x] = round(t), max(round(t), round(b))
        for x, way, long, thick in side:  # 진행 방향으로 비스듬히 찢긴 곁가지
            long *= 1 - shut
            for j in range(int(long)):
                k = j / long
                xx = x + j
                if xx not in top:
                    continue
                y = (bot[x] if way > 0 else top[x]) if x in top else MID
                y += way * (1 + k * long * 0.2)
                for w in range(max(1, round(thick * (1 - k)))):
                    put(xx, int(round(y)) + way * w, VOID if k < 0.75 else INK)
        for x in top:
            t, b = top[x], bot[x]
            n = b - t + 1
            for y in range(t, b + 1):
                v = (y - t) / max(1, n - 1)
                col = VOID if v > 0.42 or n < 3 else INK
                if n >= 3 and step < 4:
                    warm = [1.0, 0.62, 0.34, 0.16][step]
                    if y == t + 1 and grain[y][x // 2] < warm + 0.25:
                        col = [HOT if grain[3][x // 3] < 0.55 else RED, RED, WINE, WINE][step]
                    elif y == t + 2 and n >= 5 and grain[y][x // 2] < warm:
                        col = [RED, WINE, WINE, INK][step]
                    elif step == 0 and y == b - 1 and n >= 5 and grain[y][x // 3] < 0.5:
                        col = WINE
                put(x, y, col)
            if n >= 2:  # 들린 턱: 아래쪽만 빛을 받는다
                if grain[b % H][x // 2] < 0.86:
                    put(x, b + 1, EDGE if n >= 5 and grain[5][x // 3] < 0.4 else LIP, 235)
                if n >= 4 and grain[7][x // 4] < 0.45:
                    put(x, b + 2, CHIP, 200)
                if n >= 4 and grain[9][x // 3] < 0.5:
                    put(x, t - 1, INK, 200)
        if step < 5:
            for i, (x, dy, s) in enumerate(chips):  # 튀어 나간 조각
                if i / len(chips) < shut or x not in top:
                    continue
                y = round(MID + dy)
                shape = [[(0, 0)], [(0, 0), (1, 0), (1, 1)], [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1)]][s - 1]
                for u, v in shape:
                    put(x + u, y + v, CHIP if v or s == 1 else LIP)
                if s > 1:
                    put(x, y + 1 + (s > 2), VOID, 130)
        out.append(Image.fromarray(a, "RGBA"))
    return out


page = Image.new("RGBA", (W, H * STEPS * LOOKS))
for look in range(LOOKS):
    for i, im in enumerate(rows(look)):
        page.paste(im, (0, (look * STEPS + i) * H))
page.save(Path(__file__).parent.parent / "art/gash.png")
