"""지진 망치가 내리꽂힌 바닥(art/quake.png). 가로 5칸은 금이 뻗어 나가는 차례, 세로 3칸은 모양 (칸 264x104, 가운데가 찍힌 자리).

바닥이 판으로 쪼개진다. 찍힌 자리에 가까울수록 잘게 부서져 꺼지고, 금은 끝으로 갈수록 가늘다. 속은 어둡고 아래쪽 단면만 밝아 깊이가 보인다."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

W, H, STEPS, LOOKS = 264, 104, 5, 3
FLAT = 0.38
S = 3


def sheet_row(look):
    r = random.Random(41 + look * 13)
    # 판의 가운데들: 찍힌 자리에 가까울수록 잘게 부서진다
    seeds = []
    for rad, n in ((12, 3), (32, 6), (54, 9), (76, 12), (112, 14), (150, 16)):
        off = r.random()
        seeds += [(rad * r.uniform(0.82, 1.2), (i + off + r.uniform(-0.3, 0.3)) / n * math.tau) for i in range(n)]
    pts = np.array([(math.cos(a) * d, math.sin(a) * d) for d, a in seeds])
    tilt = np.array([r.uniform(0, math.tau) for _ in seeds])
    drop = np.array([r.uniform(0.3, 1.0) for _ in seeds])
    rays = [((i + r.uniform(-0.3, 0.3)) / 9 * math.tau, r.uniform(92, 122)) for i in range(9)]  # 금이 멀리 뻗는 쪽
    yy, xx = np.mgrid[0:H * S, 0:W * S]
    x, y = (xx + 0.5) / S - W / 2, ((yy + 0.5) / S - H / 2) / FLAT
    d = np.hypot(x, y)
    ang = np.arctan2(y, x)
    gap = np.stack([np.hypot(x - p[0], y - p[1]) for p in pts])
    first = gap.argmin(0)
    two = np.partition(gap, 1, 0)
    edge = np.zeros_like(d)
    q = np.argpartition(gap, 1, 0)[1]
    q = np.where(q == first, np.argpartition(gap, 1, 0)[0], q)
    edge = (two[1] ** 2 - two[0] ** 2) / (2 * np.maximum(1, np.hypot(*(pts[first] - pts[q]).transpose(2, 0, 1))))  # 금까지의 거리
    lean = np.abs((pts[first] - pts[q])[..., 1]) / np.maximum(1, np.hypot(*(pts[first] - pts[q]).transpose(2, 0, 1)))
    reach = np.full_like(d, 56.0)
    for a, far in rays:
        off = np.abs((ang - a + math.pi) % math.tau - math.pi) * d
        reach = np.maximum(reach, np.where(off < 15, far, 0))
    out = []
    for step in range(STEPS):
        k = (step + 1) / STEPS
        end = reach * k
        half = 2.5 * np.clip(1 - d / np.maximum(1, end), 0, 1) ** 0.7 * (1 + lean * 0.9)
        half = np.where(d < end, np.maximum(half, 0.75 + lean * 0.9), 0)
        m = (edge < half).reshape(H, S, W, S).mean((1, 3)) > 0.42
        keep, todo = np.zeros_like(m), [(H // 2 + i, W // 2 + j) for i in range(-6, 7) for j in range(-14, 15) if m[H // 2 + i, W // 2 + j]]
        while todo:  # 찍힌 자리와 이어진 금만 남긴다
            i, j = todo.pop()
            if 0 <= i < H and 0 <= j < W and m[i, j] and not keep[i, j]:
                keep[i, j] = True
                todo += [(i + u, j + v) for u in (-1, 0, 1) for v in (-1, 0, 1)]
        m = keep
        small = lambda v: v.reshape(H, S, W, S)[:, 1, :, 1]
        dd, who, xs, ys = small(d), small(first), small(x), small(y)
        im = np.zeros((H, W, 4), np.uint8)
        # 기운 판: 꺼진 쪽은 어둡고 들린 쪽은 밝다
        slope = ((xs - pts[who][..., 0]) * np.cos(tilt[who]) + (ys - pts[who][..., 1]) * np.sin(tilt[who])) / 14.0
        fall = np.clip(1 - dd / (50 * k), 0, 1) * drop[who]
        dark = np.clip(np.round((slope * 0.6 + 0.75) * fall * 4) / 4, 0, 1)
        im[..., :3] = (10, 9, 13)
        im[..., 3] = (dark * 215).astype(np.uint8)
        lit = (slope < -0.45) & (fall > 0.12)
        im[lit] = (170, 160, 150, 84)
        up = np.zeros_like(m)
        up[1:] = m[:-1]
        im[m] = (8, 7, 11, 240)
        im[~m & up] = (142, 132, 122, 190)  # 아래쪽 턱은 빛을 받는다
        out.append(Image.fromarray(im, "RGBA"))
    return out


page = Image.new("RGBA", (W * STEPS, H * LOOKS))
for look in range(LOOKS):
    for i, im in enumerate(sheet_row(look)):
        page.paste(im, (i * W, look * H))
page.save(Path(__file__).parent.parent / "art/quake.png")
