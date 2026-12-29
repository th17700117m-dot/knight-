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


def frame():
    h = TALL * 2
    w = (WINDOW + BOX + 22) * 2
    yy, xx = np.mgrid[0:h, 0:w]
    base = h - 1
    end = (3 + WINDOW + 4 + BOX + 3) * 2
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
    holes = [(3 * 2, (3 + WINDOW) * 2), ((3 + WINDOW + 4) * 2, (3 + WINDOW + 4 + BOX) * 2)]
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
    mid = (3 + WINDOW + 1) * 2 + 1
    for y in (10, 27):
        x = mid + (base - y) // 2
        out[y - 1:y + 2, x - 1:x + 2] = METAL[1] + (255,)
        out[y - 1:y + 1, x - 1:x + 1] = METAL[5] + (255,)
        out[y - 1, x - 1] = METAL[6] + (255,)
    # 긁힌 자국: 틀에만 난다
    for x, y, long, dy in ((22, 3, 9, 0), (70, 35, 12, 0), (36, 34, 5, 1), (214, 3, 14, 1), (262, 35, 8, 0), (360, 34, 9, 1), (350, 3, 6, 0), (384, 2, 4, 1)):
        for k in range(long):
            q = y + (k * dy) // max(1, long - 1)
            if solid[q, x + k] and out[q, x + k, 3]:
                out[q, x + k] = METAL[6 if k % 5 else 5] + (255,)
                out[q + 1, x + k] = METAL[1] + (255,) if solid[q + 1, x + k] else out[q + 1, x + k]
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


for name, a in (("hp_frame", frame()), ("hp_blood", blood())):
    Image.fromarray(a, "RGBA").resize((a.shape[1] * BIG, a.shape[0] * BIG), 0).save(ART / f"{name}.png")
    print(name, a.shape)
