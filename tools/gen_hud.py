"""체력 바의 낡은 쇠틀과 그 안에 찬 피. art/hp_frame.png, art/hp_blood.png 로 저장한다. 실행: python3 tools/gen_hud.py
한 도트는 화면 논리 크기의 반 칸이고, 어떤 해상도에서도 또렷하게 4x4로 키워 둔다."""
import numpy as np
from PIL import Image

from pixel import ART, blotch, rgb

BIG = 4
WINDOW = 152  # 피가 차는 창의 가장 긴 폭 (논리 칸). 게임에서는 가운데를 잘라 줄여 쓴다
TALL = 19  # 틀 높이
BOX = 38  # 숫자가 들어가는 칸
METAL = [rgb(c) for c in ["#0a0b0d", "#1c1f23", "#2a2e34", "#383d45", "#4a515a", "#69727d", "#98a2ad"]]
RUST = [rgb(c) for c in ["#38200f", "#5e3418", "#8a5026"]]


def lean(xx, yy, x0, x1, y0, y1, base):
    """왼쪽으로 기운 네모. x는 base 줄에서 잰 값이고, 두 줄 올라갈 때 한 점씩 오른쪽으로 간다"""
    s = (base - yy) // 2
    return (xx - s >= x0) & (xx - s < x1) & (yy >= y0) & (yy < y1)


def inner(m):
    return m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)


def frame(window=WINDOW, box=BOX, splits=()):
    h = TALL * 2
    w = (window + box + 22) * 2
    yy, xx = np.mgrid[0:h, 0:w]
    base = h - 1
    end = (3 + window + (4 + box if box else 0) + 3) * 2
    body = lean(xx, yy, 1, end, 1, h - 1, base)
    out = np.zeros((h, w, 4), np.uint8)
    edge = body | np.roll(body, 1, 0) | np.roll(body, -1, 0) | np.roll(body, 1, 1) | np.roll(body, -1, 1)
    out[edge] = METAL[0] + (255,)
    grain = blotch(xx, yy * 3, 9, 4)
    tone = np.where(yy < 6, 4, np.where(yy > h - 7, 2, 3)) + (grain > 0.68).astype(int) - (grain < 0.3).astype(int)
    out[body] = np.concatenate([np.array(METAL)[np.clip(tone, 1, 5)], np.full((h, w, 1), 255)], 2)[body]
    lip = body & ~np.roll(body, 1, 0)
    out[lip] = METAL[5] + (255,)
    out[lip & (blotch(xx, yy, 7, 9) > 0.55)] = METAL[6] + (255,)
    out[body & ~np.roll(body, -1, 0)] = METAL[1] + (255,)
    out[body & ~np.roll(body, 1, 1) & ~lip] = METAL[5] + (255,)
    out[body & ~np.roll(body, -1, 1)] = METAL[1] + (255,)
    # 녹: 아래 모서리와 이음매에서 번진다
    rust = blotch(xx, yy, 6, 21) + (yy / h - 0.55) * 0.35
    solid = inner(body)
    out[solid & (rust > 0.74)] = RUST[0] + (255,)
    out[solid & (rust > 0.80)] = RUST[1] + (255,)
    out[solid & (rust > 0.86)] = RUST[2] + (255,)
    # 두 창: 피가 차는 곳과 숫자가 들어가는 곳
    top, low = 8, h - 8
    holes = [(3 * 2, (3 + window) * 2)] + ([((3 + window + 4) * 2, (3 + window + 4 + box) * 2)] if box else [])
    for i, (a, b) in enumerate(holes):
        hole = lean(xx, yy, a, b, top, low, base)
        ring = lean(xx, yy, a - 2, b + 2, top - 2, low + 2, base) & ~hole
        out[ring] = METAL[1] + (255,)
        out[ring & (yy >= low + 1)] = METAL[5] + (255,)  # 파인 턱은 아래가 빛을 받는다
        out[ring & (yy == low)] = METAL[0] + (255,)
        out[ring & (yy < top - 1)] = METAL[0] + (255,)
        if i == 0:
            out[hole] = 0
        else:
            out[hole] = rgb("#101215") + (255,)
            out[hole & (yy < top + 2)] = rgb("#08090a") + (255,)
            out[hole & (yy > low - 3) & (blotch(xx, yy, 5, 3) > 0.5)] = rgb("#171a1e") + (255,)
    # 나사
    for k in splits:  # 단계를 가르는 비스듬한 쇠막대. 가운데가 홈처럼 파였다
        x0 = round((3 + window * k) * 2)
        for a, b, tone in ((-4, 4, 0), (-3, 3, 5), (-2, 2, 3), (-1, 1, 1)):
            out[lean(xx, yy, x0 + a, x0 + b, top, low, base)] = METAL[tone] + (255,)
    mid = (3 + window + 1) * 2 + 1
    spots = [(mid, 10), (mid, 27)] if box else [(round((3 + window * k) * 2), y) for k in splits for y in (4, h - 5)]
    for x, y in spots:
        x += (base - y) // 2
        out[y - 1:y + 2, x - 1:x + 2] = METAL[1] + (255,)
        out[y - 1:y + 1, x - 1:x + 1] = METAL[5] + (255,)
        out[y - 1, x - 1] = METAL[6] + (255,)
    # 긁힌 자국: 틀에만 난다
    for x, y, long, dy in ((22, 3, 9, 0), (70, 35, 12, 0), (36, 34, 5, 1), (214, 3, 14, 1), (262, 35, 8, 0), (360, 34, 9, 1), (350, 3, 6, 0), (384, 2, 4, 1)):
        for k in range(long):
            if x + k >= w:
                break
            q = y + (k * dy) // max(1, long - 1)
            if solid[q, x + k] and out[q, x + k, 3]:
                out[q, x + k] = METAL[6 if k % 5 else 5] + (255,)
                out[q + 1, x + k] = METAL[1] + (255,) if solid[q + 1, x + k] else out[q + 1, x + k]
    return out


BOSS = 264  # 보스 체력 바에서 피가 차는 폭


def broken(k0, k1, seed):
    """단계가 끝난 구간: 비어서 금이 간 판과 뜯겨 나간 틀"""
    h, w = TALL * 2, (BOSS + 22) * 2
    yy, xx = np.mgrid[0:h, 0:w]
    base = h - 1
    a, b = round((3 + BOSS * k0) * 2) + 4, round((3 + BOSS * k1) * 2) - (4 if k1 < 1 else 0)
    hole = lean(xx, yy, a, b, 8, h - 8, base)
    out = np.zeros((h, w, 4), np.uint8)
    tone = blotch(xx, yy * 2, 11, seed)
    out[hole] = rgb("#1b1416") + (255,)
    out[hole & (tone > 0.55)] = rgb("#241a1c") + (255,)
    out[hole & (tone > 0.74)] = rgb("#3a1216") + (255,)  # 말라붙은 피
    out[hole & (yy < 10)] = METAL[0] + (255,)
    rng = np.random.default_rng(seed)
    dot = lambda x, y, c: out.__setitem__((y, x), c + (255,)) if 0 <= y < h and hole[y, min(x, w - 1)] else None
    for _ in range(4):  # 한 점에서 뻗는 금
        cx, cy = rng.uniform(a + 14, b - 10), rng.uniform(13, h - 13)
        for ang in rng.uniform(0, 6.28) + np.arange(5) * 1.26 + rng.uniform(-0.3, 0.3, 5):
            x, y, t = cx, cy, ang
            for i in range(int(rng.uniform(12, 34))):
                x += np.cos(t)
                y += np.sin(t) * 0.7
                t += rng.uniform(-0.35, 0.35)
                dot(int(x), int(y), METAL[0])
                dot(int(x), int(y) + 1, METAL[4])
    for _ in range(5):  # 틀이 떨어져 나간 자리
        up = rng.random() < 0.5
        cx, long, deep = int(rng.uniform(a + 8, b - 8)), int(rng.uniform(5, 11)), int(rng.uniform(3, 7))
        for i in range(-long, long):
            d = round(deep * (1 - abs(i) / long)) + int(rng.integers(0, 2))
            y0 = 0 if up else h - 1
            for j in range(d):
                y = y0 + j if up else y0 - j
                x = cx + i + (base - y) // 2
                if x < w:
                    out[y, x] = METAL[0] + (255,)
            y = y0 + d if up else y0 - d
            x = cx + i + (base - y) // 2
            if x < w and d:
                out[y, x] = METAL[5 if up else 1] + (255,)
    return out


def blood():
    """이어 붙여 흐르게 할 수 있는 피. 가로 주기 P"""
    P, n, h = 128, 4, 22
    yy, xx = np.mgrid[0:h, 0:P]
    a = xx / P * 2 * np.pi
    ridge = lambda k, s: np.sin(a * 2 + s) * k + np.sin(a * 5 + s * 2.3) * k * 0.6
    tone = np.full((h, P), 2)
    tone[yy < 7.5 + ridge(1.2, 0.4)] = 3
    tone[yy > 13.5 + ridge(1.7, 2.0)] = 1
    tone[yy > 18.5 + ridge(1.2, 4.1)] = 0
    # 엉긴 덩어리와 그 위의 빛
    rng = np.random.default_rng(6)
    for _ in range(9):
        cx, cy, r = rng.integers(0, P), rng.integers(8, 17), rng.uniform(1.6, 3.6)
        d = np.hypot((xx - cx + P / 2) % P - P / 2, (yy - cy) * 1.5) / r
        tone[d < 1.0] = np.maximum(tone[d < 1.0] - 1, 0)
        tone[(d < 0.95) & (yy < cy - r * 0.35)] = 3
    cols = np.array([rgb(c) for c in ["#4c0911", "#7a0f19", "#a51a24", "#c92f36", "#ee6f63"]])
    out = np.concatenate([cols[tone], np.full((h, P, 1), 255)], 2).astype(np.uint8)
    for x, y, long in ((6, 3, 14), (24, 2, 4), (47, 3, 9), (72, 2, 18), (94, 3, 3), (108, 3, 11)):
        out[y, x:x + long, :3] = cols[4]
        out[y + 1, x + 1:x + long // 2, :3] = cols[4]
    out[0, :, :3] = cols[1]
    return np.tile(out, (1, n, 1))


for name, a in (("hp_frame", frame()), ("hp_blood", blood()),
                ("boss_frame", frame(BOSS, 0)), ("boss_frame3", frame(BOSS, 0, (1 / 3, 2 / 3))),
                ("boss_broken1", broken(2 / 3, 1.0, 31)), ("boss_broken2", broken(1 / 3, 2 / 3, 47))):
    Image.fromarray(a, "RGBA").resize((a.shape[1] * BIG, a.shape[0] * BIG), 0).save(ART / f"{name}.png")
    print(name, a.shape)
