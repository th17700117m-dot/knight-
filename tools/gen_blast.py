"""불덩이(art/blast.png). 폭발 화살, 유탄, 수류탄의 불덩이.

윗줄 둘은 작은 불덩이 12장면(칸 96x96), 다음 줄은 바닥에서 타는 불꽃 넷 x 8장면(칸 16x26, 밑이 (8, 25)), 그 밑은 큰 불덩이(칸 144x144).

불규칙한 덩어리를 문턱값으로 잘라 색 네 단계로만 칠한다. 번지는 빛은 없다."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

from pixel import blotch

ART = Path(__file__).resolve().parent.parent / "art"
N, C = 12, 96
FIRE = [(255, 250, 214), (255, 206, 84), (255, 138, 36), (206, 58, 24), (98, 30, 26)]
SMOKE = [(92, 82, 82), (62, 56, 60), (38, 35, 42)]


def ball(i, C=96, seed=11):
    """i: 장면. 0에서 부풀고, 4쯤부터 검은 연기로 바뀌어 위로 흩어진다"""
    k = i / (N - 1)
    r = random.Random(seed)
    big = C / 96
    yy, xx = np.mgrid[0:C, 0:C]
    grow = 1 - (1 - min(1, k * 2.6)) ** 2
    rise = 16 * k ** 1.4 * big
    heat = np.full((C, C), -9.0)
    for n in range(round(13 * big)):  # 크고 작은 덩이가 저마다 다른 때에 부푼다
        a = n / round(13 * big) * math.tau + r.uniform(-0.3, 0.3)
        far = (r.uniform(9, 23) if n else 0) * (0.35 + 0.65 * grow) * (1 + 0.25 * k) * big
        size = (r.uniform(9, 14) * big ** 0.6 if n else 18 * big) * (0.45 + 0.62 * grow) * (1 - 0.35 * max(0, k - 0.5))
        cx, cy = C / 2 + math.cos(a) * far, C / 2 + 8 + math.sin(a) * far * 0.8 - rise * r.uniform(0.5, 1.3)
        heat = np.maximum(heat, 1 - np.hypot(xx - cx, yy - cy) / size)
    lump = blotch(xx, yy + rise * 1.5 + i * 3, 9 * big, 4) * 0.6 + blotch(xx + 40, yy + i * 4, 4, 9) * 0.4 - 0.5
    # 네모지거나 한쪽으로 쏠리지 않게 둥근 테두리로 다듬는다
    far = np.hypot(xx - C / 2, (yy - C / 2 - 6 * big + rise * 0.8) * 1.08) / ((20 + 13 * grow + 5 * k) * big)
    f = np.maximum(heat, 0.55 - far * 0.6) + lump * 0.7 - np.maximum(0, far - 0.78) * 2.2
    solid = f > (0.0 if k < 0.45 else (k - 0.45) * 1.25)
    glow = f * 1.25 + (1.05 - k * 3.1) + lump * 0.4
    out = np.zeros((C, C, 4), np.uint8)
    for at, tone in ((-9, SMOKE[2]), (-0.9, SMOKE[1]), (-0.55, SMOKE[0]), (-0.3, FIRE[4]), (-0.08, FIRE[3]), (0.22, FIRE[2]), (0.62, FIRE[1]), (1.05, FIRE[0])):
        on = solid & (glow > at)
        out[on, :3] = tone
    out[solid, 3] = 255
    p = np.pad(solid, 1)
    rim = solid & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    out[rim, :3] = (out[rim, :3] * 0.45).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def tongue(look, i):
    im = Image.new("RGBA", (16, 26))
    p = im.load()
    tall = (21, 16, 12, 8)[look]
    wide = (4.6, 4.0, 3.2, 2.4)[look]
    ph = i / 8 * math.tau + look * 1.7
    h = tall * (0.86 + 0.14 * math.sin(ph))
    for y in range(26):
        up = 25 - y
        k = up / h
        if k > 1:
            continue
        cx = 7.5 + math.sin(ph + k * 3.4) * 2.4 * k
        w = wide * (1 - k) ** 0.75 * (1 + 0.35 * math.sin(k * 7 + ph * 2)) + 0.35
        for x in range(16):
            d = abs(x - cx) / max(0.5, w)
            if d <= 1:
                q = d * 0.75 + k * 0.7
                p[x, y] = (FIRE[0] if q < 0.34 else FIRE[1] if q < 0.64 else FIRE[2] if q < 0.98 else FIRE[3]) + (255,)
    top = 25 - int(h) - 2 - i % 3
    if top > 0 and i % 4 < 2:
        p[8 + (i % 3) - 1, top] = FIRE[2] + (255,)
    return im


page = Image.new("RGBA", (864, C * 2 + 26 + 288))
for i in range(N):
    page.paste(ball(i), (i % 6 * C, i // 6 * C))
for look in range(4):
    for i in range(8):
        page.paste(tongue(look, i), ((look * 8 + i) * 16, C * 2))
for i in range(N):
    page.paste(ball(i, 144, 23), (i % 6 * 144, C * 2 + 26 + i // 6 * 144))
page.save(ART / "blast.png")
