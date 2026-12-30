"""불길 그림. python3 tools/gen_flame.py -> art/flame.png
한 칸 40x40 도트, 흰 그림자만 굽고 색은 게임이 입힌다. 겹쳐 뿜을 때 한 덩이로 보이도록 겹(연기, 빨강, 주황, 노랑)을 따로 둔다.
0~3줄: 뿜어져 나온 덩이의 겹, 4~6줄: 몸에 붙은 불꽃의 겹(빨강, 주황, 노랑). 가로는 나이 8 x 모양 4"""
import numpy as np
from PIL import Image
S, AGES, KINDS = 40, 8, 4
rng = np.random.default_rng(30)


def noise(scale):
    n = S // scale + 3
    g = rng.random((n, n))
    y, x = np.mgrid[0:S, 0:S] / scale
    i, j = y.astype(int), x.astype(int)
    f, h = y - i, x - j
    f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h)
    return (g[i, j] * (1 - h) + g[i, j + 1] * h) * (1 - f) + (g[i + 1, j] * (1 - h) + g[i + 1, j + 1] * h) * f


def clean(m):
    """홀로 떨어진 점을 지운다"""
    p = np.pad(m, 1)
    near = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    return m & (near >= 1) | (near >= 4)


out = np.zeros((S * 7, S * AGES * KINDS), bool)
yy, xx = np.mgrid[0:S, 0:S] - S / 2 + 0.5
for kind in range(KINDS):
    for age in range(AGES):
        k = age / (AGES - 1)
        n = noise(9) * 0.6 + noise(5) * 0.4 - 0.5
        d = np.hypot(xx, yy * (1.0 + 0.15 * (yy > 0))) + n * (5 + 13 * k)
        red = 4 + 12 * k ** 0.75
        if k > 0.75:
            red *= 1 - (k - 0.75) * 1.7
        hole = noise(4)
        cells = [
            (np.hypot(xx, yy + 6 * k) + n * 16 < 13.5 * min(1, max(0, (k - 0.35) / 0.4))) & (hole < 1.15 - 0.55 * k),
            (d < red) & (hole < 1.25 - 0.45 * k),
            d + 1 < red * (0.8 - 0.3 * k),
            d + 1 < red * (0.62 - 0.62 * k)]
        for row, m in enumerate(cells):
            out[row * S:(row + 1) * S, (kind * AGES + age) * S:(kind * AGES + age + 1) * S] = clean(m)
    # 몸에 붙은 불꽃: 아래가 넓고 끝이 갈라져 너울댄다. 여덟 칸이 이어져 돈다
    seed = rng.random(3) * 6
    for age in range(AGES):
        t = age / AGES * 2 * np.pi
        up = (S - 4 - (yy + S / 2)) / 26  # 0 뿌리, 1 끝
        sway = 2.6 * np.sin(up * 4 - t + seed[0]) * up
        split = np.abs(xx - sway) + 1.7 * np.sin(xx * 1.1 + t * 2 + seed[1]) * up
        wide = 7.5 * np.clip(1 - up, 0, 1) ** 0.75 * (0.88 + 0.16 * np.sin(t + seed[2]))
        for row, (w, top) in enumerate(((1.0, 1.0), (0.68, 0.72), (0.38, 0.42))):
            m = (split < wide * w) & (up > 0) & (up < top * (0.92 + 0.1 * np.sin(t * 2 + seed[1])))
            out[(4 + row) * S:(5 + row) * S, (kind * AGES + age) * S:(kind * AGES + age + 1) * S] = clean(m)
rgba = np.zeros((*out.shape, 4), np.uint8)
rgba[..., :3] = 255
rgba[..., 3] = out * 255
Image.fromarray(rgba).save("art/flame.png")

# 뿜는 불을 잇는 덩이 -> art/plume.png. 칸 48x48, 반지름 1~20 x 모양 4, 아랫줄은 꺼져 가며 구멍 난 것
P, SIZES = 48, 20
sheet = np.zeros((P * 2, P * SIZES * KINDS), bool)
yy, xx = np.mgrid[0:P, 0:P] - P / 2 + 0.5
for kind in range(KINDS):
    turn = rng.random(4) * 6.28
    a = np.arctan2(yy, xx)
    edge = 0.13 * np.sin(a * 3 + turn[0]) + 0.09 * np.sin(a * 5 + turn[1]) + 0.07 * np.sin(a * 8 + turn[2])
    holes = np.kron(rng.random((P // 3, P // 3)), np.ones((3, 3)))
    for size in range(1, SIZES + 1):
        m = np.hypot(xx, yy) < size * (1 + edge * min(1, size / 6)) + 0.2
        torn = m & (holes > 0.16 + 0.3 * np.hypot(xx, yy) / size)
        for row, q in enumerate((m, torn)):
            x = (kind * SIZES + size - 1) * P
            sheet[row * P:(row + 1) * P, x:x + P] = clean(q) if size > 2 else m
rgba = np.zeros((*sheet.shape, 4), np.uint8)
rgba[..., :3] = 255
rgba[..., 3] = sheet * 255
Image.fromarray(rgba).save("art/plume.png")
