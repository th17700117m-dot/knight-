"""썬더 캐논이 모으는 전기공 -> art/orb.png. python3 tools/gen_orb.py
칸 64x64. 가로는 이어져 도는 8칸, 세로는 모은 정도 6단계와 다 모인 순간의 번쩍임. 색은 번개(scripts/bolt.gd)와 같다"""
import math
import random

import numpy as np
from PIL import Image

C, LOOPS, STAGES = 64, 8, 6
OUT = (9, 18, 52)
TONES = [(22, 46, 120), (28, 63, 156), (45, 105, 214), (84, 166, 246), (159, 228, 255), (255, 255, 255)]
SIZE = [3.0, 4.6, 6.2, 7.8, 9.2, 10.4]
yy, xx = np.mgrid[0:C, 0:C] - C / 2 + 0.5
rr, aa = np.hypot(xx, yy), np.arctan2(yy, xx)


def put(im, x, y, c, over=True):
    x, y = int(math.floor(x)), int(math.floor(y))
    if 0 <= x < C and 0 <= y < C and (over or im[y, x, 3] == 0):
        im[y, x] = (*c, 255)


def branch(im, pts, wide):
    """굵은 뿌리에서 가는 끝으로. 하늘색 살에 흰 심"""
    spots = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
        spots += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    for i, (x, y) in enumerate(spots):
        k = i / max(1, len(spots))
        if wide > 1 and k < 0.6:
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                put(im, x + dx, y + dy, TONES[3] if k < 0.35 else TONES[2])
    for i, (x, y) in enumerate(spots):
        k = i / max(1, len(spots))
        put(im, x, y, TONES[5] if k < 0.55 else TONES[4] if k < 0.85 else TONES[3])


def jag(rng, a, b, bend, steps):
    out = [a]
    nx, ny = -(b[1] - a[1]), b[0] - a[0]
    for i in range(1, steps):
        k = i / steps
        s = rng.uniform(-bend, bend)
        out.append((a[0] + (b[0] - a[0]) * k + nx * s, a[1] + (b[1] - a[1]) * k + ny * s))
    return out + [b]


def orb(stage, f, flash=False):
    im = np.zeros((C, C, 4), np.uint8)
    t = f / LOOPS * 2 * math.pi
    R = SIZE[stage]
    wild = 0.03 + 0.011 * stage
    rng = random.Random(stage * 100 + f)
    mid = C / 2
    # 빨려드는 알갱이: 휘어 돌며 들어온다. 뒤에 어두운 꼬리가 남는다
    for i in range(3 + stage * 2):
        own = random.Random(stage * 31 + i)
        a0, ph = own.uniform(0, 6.283), own.random()
        for tail in range(3, -1, -1):
            k = (f / LOOPS + ph) % 1.0 - tail * 0.045
            if k < 0:
                continue
            far = R * 0.95 + (6 + 2.4 * stage) * (1 - k) ** 1.5
            a = a0 + 1.9 * k
            put(im, mid + math.cos(a) * far, mid + math.sin(a) * far, TONES[[5, 4, 3, 2][tail]] if k > 0.25 else TONES[2])
    # 일렁이는 덩어리
    edge = R * (1 + wild * (np.sin(3 * aa + t + stage) + 0.8 * np.sin(5 * aa - 2 * t) + 0.9 * np.sin(9 * aa + 3 * t)))
    body = rr < edge
    grown = body.copy()
    grown[1:] |= body[:-1]; grown[:-1] |= body[1:]; grown[:, 1:] |= body[:, :-1]; grown[:, :-1] |= body[:, 1:]
    im[grown & ~body] = (*OUT, 255)
    q = rr / np.maximum(edge, 0.1)
    swirl = np.sin(2 * aa + 6.0 * q - 2 * t) * 0.6 + np.sin(3 * aa + 9.0 * q - t + 1.3) * 0.4  # 안에서 도는 결
    lit = 0.99 - 0.9 * q + swirl * 0.3 * np.clip(q * 2.6, 0, 1) - 0.05 * (xx + yy) / R + 0.02 * stage * (1 - q)
    level = np.digitize(lit, [0.14, 0.30, 0.48, 0.66, 0.84])
    if flash:
        level = np.where(q > 0.86, 3, np.where(q > 0.72, 4, 5))
    for n, c in enumerate(TONES):
        im[body & (level == n)] = (*c, 255)
    # 겉을 타고 기는 번개와 밖으로 튀는 가지
    for i in range(1 + stage // 2 if not flash else 7):
        a = rng.uniform(0, 6.283)
        root = (mid + math.cos(a) * R * 0.55, mid + math.sin(a) * R * 0.55)
        long = R + rng.uniform(3, 5 + 1.7 * stage) + (4 if flash else 0)
        b = a + rng.uniform(-0.55, 0.55)
        tip = (mid + math.cos(b) * long, mid + math.sin(b) * long)
        pts = jag(rng, root, tip, 0.28, 4)
        branch(im, pts, 2 if stage > 1 else 1)
        if stage > 2:
            c = b + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9)
            branch(im, jag(rng, pts[2], (pts[2][0] + math.cos(c) * (2 + stage), pts[2][1] + math.sin(c) * (2 + stage)), 0.3, 2), 1)
    for i in range(stage // 2):
        a, turn = rng.uniform(0, 6.283), rng.choice((-1, 1))
        pts = []
        for n in range(5):
            far = R * rng.uniform(0.78, 1.12)
            pts.append((mid + math.cos(a + turn * n * 0.3) * far, mid + math.sin(a + turn * n * 0.3) * far))
        branch(im, pts, 1)
    return im


sheet = np.zeros((C * (STAGES + 1), C * LOOPS, 4), np.uint8)
for s in range(STAGES + 1):
    for f in range(LOOPS):
        sheet[s * C:(s + 1) * C, f * C:(f + 1) * C] = orb(min(s, STAGES - 1), f, s == STAGES)
Image.fromarray(sheet).save("art/orb.png")
