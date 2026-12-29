"""총구 화염, 탄피, 총알 꼬리. python3 tools/gen_muzzle.py -> art/muzzle.png
0~2줄: 화염 48x32, 크기 3줄 x 모양 4 x 장면 2. 총구는 칸의 (4, 16), 오른쪽을 본다
96~  : 탄피 16x16, 종류 2줄 x 돌린 모습 16칸
128~ : 총알 32x8, 종류 5줄 (보통, 불, 전기, 슬러그, 대물). 머리가 (28, 4)"""
import math
import numpy as np
from PIL import Image
rng = np.random.default_rng(12)
W = 48 * 8
sheet = np.zeros((128 + 8 * 5, W, 4), np.uint8)


def paint(x, y, tone, ramp):
    h, w = tone.shape
    for i, c in enumerate(ramp):
        m = tone == i + 1
        sheet[y:y + h, x:x + w][m] = [int(c[j:j + 2], 16) for j in (1, 3, 5)] + [255]


def spike(X, Y, a, long, wide):
    u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
    k = np.clip(u / long, 0, 1)
    return np.where((u > -1) & (u < long), wide * (1 - k) ** 0.8 * (0.55 + 1.2 * np.sqrt(np.clip(k, 0, 1)) * (1 - k)) - np.abs(v), -9)


Y, X = np.mgrid[0:32, 0:48] + 0.5
X, Y = X - 4, Y - 16
FIRE = ["#a83a18", "#f07c1e", "#ffd050", "#fffbe0"]
for s, (long, wide) in enumerate(((13, 3.4), (22, 5.0), (36, 7.5))):
    for shape in range(4):
        side = rng.uniform(0.45, 0.8)
        arms = [(0.0, 1.0, 1.0), (side, 0.55, 0.6), (-side * rng.uniform(0.8, 1.2), 0.5, 0.6)]
        if shape % 2:
            arms += [(rng.uniform(0.1, 0.3) * (1 if shape == 1 else -1), 0.8, 0.6)]
        if shape > 1:
            arms += [(1.35, 0.32, 0.5), (-1.35, 0.32, 0.5)]
        for f in range(2):
            k = 1.0 if f == 0 else 0.72
            field = np.maximum.reduce([spike(X - (f * 2), Y, a, long * l * k, wide * w * (1.0 if f == 0 else 0.62)) for a, l, w in arms])
            if f == 0:
                field = np.maximum(field, wide * 0.72 - np.hypot(X - wide * 0.5, Y))
            field = field + rng.normal(0, 0.16, field.shape)
            tone = np.where(field > wide * 0.42, 4, np.where(field > wide * 0.2, 3, np.where(field > 0.55, 2, np.where(field > 0.0, 1, 0))))
            paint((shape * 2 + f) * 48, s * 32, tone, FIRE if f == 0 else ["#7a2c18", "#c85a1a", "#f0a030", "#ffe08a"])

Y, X = np.mgrid[0:16, 0:16] - 7.5
for kind, (long, r) in enumerate(((2.2, 1.0), (3.3, 1.0))):
    for t in range(16):
        a = t / 16 * math.tau
        u, v = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a)
        m = (np.abs(u) <= long) & (np.abs(v) <= r)
        p = np.pad(m, 1)
        line = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m
        light = np.where(Y * abs(math.cos(a)) + X * abs(math.sin(a)) * 0.6 < -0.2, 4, 3)  # 위쪽이 밝다
        tone = np.where(line, 1, np.where(m, np.where(u < -long + 1.1, 2, light), 0))
        paint(t * 16, 96 + kind * 16, tone, ["#2a1a10", "#8c5a1e", "#c8902e", "#ffe28a"])

Y, X = np.mgrid[0:8, 0:32] + 0.5
X, Y = X - 28, Y - 4
for row, (long, r, ramp) in enumerate(((17, 1.05, ["#a85a1c", "#f0a83a", "#ffe08a", "#fffdf0"]), (20, 1.3, ["#8a2410", "#e04a1a", "#ffa030", "#fff0b0"]), (16, 0.9, ["#1c5a9a", "#3aa8f0", "#9ce8ff", "#f4fdff"]),
                                       (22, 2.6, ["#7a3a14", "#d87a24", "#ffc860", "#fff6d0"]), (27, 1.9, ["#6a5640", "#c8a060", "#ffe6a8", "#ffffff"]))):
    k = np.clip(-X / long, 0, 1)
    wide = np.where(X > 0, np.sqrt(np.clip(r * r - X * X, 0, None)) + 0.1, r * (1 - k) ** 0.7)
    thin = (np.abs(Y + 0.5) < 0.3) & (k > 0.5)  # 꼬리 끝은 한 줄로 가늘어진다
    m = ((np.abs(Y) <= np.maximum(wide, np.where(k < 0.5, 0.5, 0))) | thin) & (X > -long) & (X < r)
    tone = np.where(m, np.where(k > 0.72, 1, np.where(k > 0.42, 2, np.where((k > 0.16) | (np.abs(Y) > r * 0.6 + 0.3), 3, 4))), 0)
    paint(0, 128 + row * 8, tone, ramp)
Image.fromarray(sheet).save("art/muzzle.png")
im = Image.fromarray(sheet)
bg = Image.new("RGBA", im.size, (70, 82, 88, 255)); bg.alpha_composite(im); bg.resize((W * 4, sheet.shape[0] * 4), 0).convert("RGB").save("/tmp/c.png")
