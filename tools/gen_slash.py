"""흑도의 검기(art/slash.png). 먹처럼 검은 심에 짙은 붉은 날, 뒤로 찢어진 잔상이 흩어지는 초승달 4장면. 아랫두 줄은 뒤에 남는 찢어진 잔상 (칸 72x96, 날의 한가운데가 (60, 48))."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

W, H, N = 72, 96, 4
INK, WINE, RED, HOT = (16, 10, 20), (92, 12, 30), (206, 30, 44), (255, 190, 170)


def cell(i):
    r = random.Random(7 + i)
    out = np.zeros((H, W, 4), np.uint8)
    R, cx = 46.0, 60 - 46.0
    waves = [(r.uniform(0.15, 0.5), r.uniform(0, 6.3), r.uniform(0.6, 1.6)) for _ in range(4)]
    for y in range(H):
        v = (y + 0.5 - H / 2) / 43.0
        if abs(v) >= 1:
            continue
        edge = cx + math.sqrt(max(0.0, R * R - (y + 0.5 - H / 2) ** 2))
        thick = 13.0 * (1 - abs(v) ** 1.6)
        torn = sum(a * math.sin(y * f * 1.0 + p) for f, p, a in waves) * (1 - abs(v)) * 1.6
        back = edge - thick - torn
        for x in range(W):
            d = edge - (x + 0.5)  # 날에서 뒤로 들어간 깊이
            if d < 0 or x + 0.5 < back:
                continue
            k = d / max(1.0, edge - back)
            col = HOT if d < 1.2 and abs(v) < 0.82 else RED if d < 1.2 + 2.6 * (1 - abs(v)) else WINE if d < 2.4 + 4.0 * (1 - abs(v)) else INK
            if k > 0.8 and r.random() < (k - 0.8) * 2.6:
                continue
            out[y, x] = (*col, 255)
    for _ in range(11):  # 뒤로 찢겨 나간 먹 자국
        v = r.uniform(-0.8, 0.8)
        y = int(H / 2 + v * 43)
        edge = cx + math.sqrt(max(0.0, R * R - (y - H / 2) ** 2))
        x0 = edge - 13 * (1 - abs(v) ** 1.6) - r.uniform(-2, 4)
        n = int(r.uniform(6, 24) * (1 - abs(v) * 0.6))
        for j in range(n):
            x, yy = int(x0 - j), int(round(y + v * j * 0.28))
            if j > n * 0.6 and j % 3 == 0:
                continue
            for w in range(2 if j < n * 0.45 else 1):
                if 0 <= x < W and 0 <= yy + w < H and out[yy + w, x, 3] == 0:
                    out[yy + w, x] = (*(WINE if w == 0 and j < n * 0.7 else INK), 255)
    return Image.fromarray(out, "RGBA")


def echo(i, age):
    """검기가 지나간 자리에 남은 잔상. 초승달이 가로 결을 따라 찢겨 가늘어지고, 두 번째는 조각만 남는다"""
    r = random.Random(90 + i * 3 + age)
    out = np.zeros((H, W, 4), np.uint8)
    R, cx = 46.0, 60 - 46.0
    y = 6 + r.randint(0, 2)
    while y < H - 6:
        tall = r.choice((1, 1, 2, 3) if age == 0 else (1, 1, 1, 2))
        v = (y + tall / 2 - H / 2) / 43.0
        if abs(v) < 0.96 and r.random() < (0.86 if age == 0 else 0.6):
            edge = cx + math.sqrt(max(0.0, R * R - (y - H / 2) ** 2)) - r.uniform(0, 5 + age * 6)
            long = (r.uniform(8, 24) if age == 0 else r.uniform(4, 13)) * (1.1 - abs(v))
            for j in range(int(long)):
                x = int(edge - j)
                k = j / long
                for w in range(tall if 0.12 < k < 0.6 else 1):
                    yy = int(y + w + v * j * 0.2)
                    if 0 <= x < W and 0 <= yy < H:
                        col = (RED if age == 0 else WINE) if k < 0.22 else WINE if k < (0.62 if age == 0 else 0.4) and w == 0 else INK
                        out[yy, x] = (*col, 255)
        y += tall + (r.randint(0, 2) if age == 0 else r.randint(2, 5))
    return Image.fromarray(out, "RGBA")


page = Image.new("RGBA", (W * N, H * 3))
for i in range(N):
    page.paste(cell(i), (i * W, 0))
    page.paste(echo(i, 0), (i * W, H))
    page.paste(echo(i, 1), (i * W, H * 2))
page.save(Path(__file__).parent.parent / "art/slash.png")
