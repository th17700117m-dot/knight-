"""거인이 주먹으로 내리찍은 바닥(art/stomp.png).

위 3줄: 주먹에 눌려 꺼진 자리. 가로 4칸은 벌어지는 차례, 세로 3칸은 모양 (칸 136x60, 가운데가 찍힌 자리)
그 아래 2줄: 바닥을 훑고 나가는 흙먼지 14칸 (칸 136x60, 왼쪽 끝 아래가 찍힌 자리. 반대쪽은 뒤집어 쓴다)
맨 아래 6줄: 튀는 돌조각 6가지, 16방향 (칸 16x16)"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

from pixel import blotch, noise

W, H, S = 136, 60, 3
FLAT = 0.4
R = 46.0  # Data.SLAM_RADIUS


def crater(look):
    """판이 가운데로 기울어 꺼지고, 둘레의 판은 들려 턱이 생긴다. 금은 가장자리에서 짧게 뻗다가 가늘어진다"""
    r = random.Random(7 + look * 31)
    seeds = [(0.0, 0.0)]
    for rad, n in ((13, 5), (27, 8), (41, 11), (58, 13), (80, 15)):
        off = r.random()
        seeds += [(rad * r.uniform(0.84, 1.16), (i + off + r.uniform(-0.32, 0.32)) / n * math.tau) for i in range(n)]
    pts = np.array([(math.cos(a) * d, math.sin(a) * d) for d, a in seeds])
    high = np.array([r.uniform(0.3, 1.0) for _ in seeds])
    yy, xx = np.mgrid[0:H, 0:W]
    x, y = xx + 0.5 - W / 2, (yy + 0.5 - H / 2) / FLAT
    d = np.hypot(x, y)
    ang = np.arctan2(y, x)
    gap = np.stack([np.hypot(x - p[0], y - p[1]) for p in pts])
    order = np.argsort(gap, 0)
    a, b = order[0], order[1]
    two = np.sort(gap, 0)
    edge = (two[1] ** 2 - two[0] ** 2) / (2 * np.maximum(1, np.hypot(*(pts[a] - pts[b]).transpose(2, 0, 1))))
    rough = blotch(xx, yy * 2, 5.0, look + 3)
    grit = noise(xx, yy, look + 9)
    rays = [((i + r.uniform(-0.35, 0.35)) / 8 * math.tau, r.uniform(54, 64)) for i in range(8)]
    out = []
    for step in range(4):
        k = (0.45, 0.8, 1.0, 1.0)[step]
        im = np.zeros((H, W, 4), np.uint8)
        # 꺼진 웅덩이: 위쪽 벽은 그늘, 아래쪽 벽은 빛
        core = R * 0.62 * k * (0.86 + 0.3 * rough)
        pit = d < core
        deep = np.clip(1 - d / np.maximum(core, 1), 0, 1)
        wall = -y / np.maximum(core, 1)  # 위(1)에서 아래(-1)
        for on, col in ((pit, (18, 16, 20, 150)), (pit & (wall > 0.25), (10, 9, 13, 205)), (pit & (wall < -0.35), (120, 112, 104, 120)), (pit & (deep > 0.55), (8, 7, 11, 215))):
            im[on] = col
        # 판마다 기울기가 달라 밝기가 다르다
        home = np.hypot(pts[a][..., 0], pts[a][..., 1])  # 판 하나가 통째로 들리거나 안 들린다
        shelf = ~pit & (home < R * 0.86 * k)
        t = high[a]
        im[shelf & (t > 0.72)] = (178, 170, 158, 84)
        im[shelf & (t < 0.5)] = (14, 12, 16, 88)
        # 잔돌과 가루
        im[(d < R * 0.9 * k) & (grit > 0.93)] = (150, 142, 132, 230)
        im[(d < R * 0.9 * k) & (grit < 0.05)] = (40, 36, 38, 235)
        reach = np.full_like(d, R * k)
        for q, far in rays:
            off = np.abs((ang - q + math.pi) % math.tau - math.pi) * d
            reach = np.maximum(reach, np.where(off < 9, far * k, 0))
        half = np.where(d < reach, np.clip(1.9 * (1 - d / np.maximum(reach, 1)) + 0.75, 0.75, 2.4), 0)
        m = (edge < half) & (d > 5)
        keep, todo = np.zeros_like(m), [(i, j) for i in range(H // 2 - 6, H // 2 + 6) for j in range(W // 2 - 14, W // 2 + 14) if m[i, j]]
        while todo:  # 한가운데와 이어진 금만 남긴다
            i, j = todo.pop()
            if 0 <= i < H and 0 <= j < W and m[i, j] and not keep[i, j]:
                keep[i, j] = True
                todo += [(i + u, j + v) for u in (-1, 0, 1) for v in (-1, 0, 1)]
        m = keep
        lip = np.zeros_like(m)
        lip[1:] = m[:-1]
        lip2 = np.zeros_like(m)
        lip2[2:] = m[:-2]
        near = home < R * 0.98 * k
        im[lip & ~m & near] = (196, 186, 170, 205)
        im[lip2 & ~lip & ~m & (d < R * 0.7 * k)] = (112, 104, 98, 190)  # 들린 판의 단면
        im[m] = (9, 8, 12, 245)
        out.append(Image.fromarray(im, "RGBA"))
    return out


RAMP = [(58, 52, 50), (84, 76, 70), (114, 104, 94), (146, 134, 120), (178, 165, 146)]


def dust(n=14):
    """낮게 깔려 옆으로 구르는 먼지. 앞머리는 말려 올라가고 뒤는 얇게 끌린다. 투명해지지 않고 구멍이 나며 흩어진다"""
    r = random.Random(5)
    puffs = [dict(at=r.uniform(0.0, 0.16), far=r.uniform(12, 112) if i % 3 else r.uniform(88, 118), up=r.uniform(0.2, 1.0), r=r.uniform(5, 9.5), turn=r.uniform(0, 9)) for i in range(26)]
    yy, xx = np.mgrid[0:H, 0:W]
    X, Y = xx + 0.5, H - 6 - (yy + 0.5)
    out = []
    for f in range(n):
        t = (f + 0.6) / n
        tone = np.full((H, W), -9.0)
        body = np.zeros((H, W))
        for p in puffs:
            u = max(0.0, (t - p["at"]) / (1 - p["at"]))
            if u <= 0:
                continue
            go = 1 - (1 - u) ** 2.6
            head = p["far"] / 118
            cx = 6 + p["far"] * go
            rad = p["r"] * (0.55 + 0.75 * u ** 0.5) * (1.15 if head > 0.7 else 0.9) * (1 - 0.35 * u ** 3)
            cy = rad * 0.4 + p["up"] * (15 * u ** 0.6) * (0.5 + 0.6 * head)
            dx, dy = (X - cx) / (rad * 1.25), (Y - cy) / rad
            q = np.hypot(dx, dy) + (blotch(xx + p["turn"] * 9 - cx, yy + p["turn"] * 5, 4.0, 3) - 0.5) * 0.7
            on = q < 1
            shade = 1.9 + 1.9 * dy - 0.9 * dx + (blotch(xx - cx, yy + cy, 3.0, 8) - 0.5) * 1.6 - (1 - u) * 0.3
            tone = np.where(on & (shade > tone), shade, tone)
            body = np.maximum(body, np.where(on, 1 - q, 0))
        hole = blotch(xx - 40 * t, yy + 14 * t, 5.0, 21) * 0.6 + blotch(xx, yy, 2.4, 22) * 0.4
        lim = max(0.0, t - 0.34) / 0.66
        on = (body > 0) & (hole > lim * 1.02) & (Y > -3) & (body > lim * 0.22)
        idx = np.clip(np.round(tone), 0, 4).astype(int)
        im = np.zeros((H, W, 4), np.uint8)
        im[..., :3] = np.array(RAMP)[idx]
        im[..., 3] = np.where(on, 255, 0)
        # 아랫단은 그늘져 바닥에 붙는다
        im[on & (Y < 1.5), :3] = RAMP[0]
        out.append(Image.fromarray(im, "RGBA"))
    return out


def stone(kind):
    """모난 돌조각. 깨진 면이 셋: 윗면은 밝고, 앞면은 중간, 아래는 어둡다. 회색으로 그려 두고 바닥 색을 곱한다"""
    r = random.Random(70 + kind)
    size = (6.4, 5.2, 4.4, 3.4, 2.7, 2.0)[kind]
    n = 6
    body = [(math.cos(i / n * math.tau + r.uniform(-0.3, 0.3)) * size * r.uniform(0.72, 1.08), math.sin(i / n * math.tau + r.uniform(-0.3, 0.3)) * size * r.uniform(0.5, 0.8)) for i in range(n)]
    ridge = r.uniform(-0.25, 0.2) * size
    out = []
    from PIL import ImageDraw
    for f in range(16):
        q = f / 16 * math.tau
        cs, sn = math.cos(q), math.sin(q)
        big = Image.new("L", (64, 64))
        ImageDraw.Draw(big).polygon([((x * cs - y * sn + 8) * 4, (x * sn + y * cs + 8) * 4) for x, y in body], fill=255)
        m = np.asarray(big, float).reshape(16, 4, 16, 4).mean((1, 3)) > 110
        yy, xx = np.mgrid[0:16, 0:16]
        px, py = xx + 0.5 - 8, yy + 0.5 - 8
        v = -px * sn + py * cs - ridge  # 몸에 붙은 모서리
        u = px * cs + py * sn
        lean = -cs  # 모서리 위쪽 면이 얼마나 하늘을 보나
        tone = np.where(v < 0, 178 - 40 * lean * -1 * 0.6, 128 + 36 * lean * 0.6)
        tone = np.where((v >= 0) & (u > size * 0.2), tone - 26, tone)
        tone = tone + (noise(np.floor(u), np.floor(v), kind) - 0.5) * 34
        im = np.zeros((16, 16, 4), np.uint8)
        im[..., :3] = np.clip(np.round(tone / 18) * 18, 40, 240)[..., None]
        im[..., 3] = m * 255
        pad = np.pad(m, 1)
        rim = m & ~(pad[2:, 1:-1] & pad[:-2, 1:-1] & pad[1:-1, 2:] & pad[1:-1, :-2])
        top = m & ~pad[:-2, 1:-1]
        low = m & ~pad[2:, 1:-1]
        if size > 2.5:
            im[rim, :3] = 62
        im[top, :3] = 222 if size > 2.5 else 190
        im[low, :3] = 44
        out.append(Image.fromarray(im, "RGBA"))
    return out


page = Image.new("RGBA", (W * 7, H * 5 + 16 * 6))
for look in range(3):
    for i, im in enumerate(crater(look)):
        page.paste(im, (i * W, look * H))
for i, im in enumerate(dust()):
    page.paste(im, (i % 7 * W, (3 + i // 7) * H))
for k in range(6):
    for i, im in enumerate(stone(k)):
        page.paste(im, (i * 16, H * 5 + k * 16))
page.save(Path(__file__).parent.parent / "art/stomp.png")
