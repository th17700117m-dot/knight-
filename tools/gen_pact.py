"""계약(위험한 거래)의 그림(art/pact.png): 살아 있는 살점 카드, 목록의 핏자국, 계약마다의 표식.

자리표는 scripts/pact.gd 에 손으로 적는다.
  카드   150x71, 8칸을 4x2로        (0, 0)
  핏자국 300x20, 8칸을 2x4로        (0, 144)
  표식   64x64, 계약 6줄 x 6칸       (602, 0)
  족쇄와 쇠공 (0, 232), 가슴의 유리 조각 15x14 4칸 (70, 232), 눈빛 20x10 6칸 (140, 232), 방울 7x7 4칸씩 피, 불티, 유리 (270, 232)
  몸을 타는 번개 44x56 6칸            (0, 256)"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from pixel import blotch, noise, ramp, rgb

OUT = Path(__file__).resolve().parent.parent / "art" / "pact.png"
SHEET = Image.new("RGBA", (1000, 400))
TAU = math.tau


def tones(*cols):
    return np.array([rgb(c) for c in cols], float)


MEAT = tones("#1c0407", "#3c090f", "#64121a", "#8e2128", "#b53c3e", "#dc6e62")
BLOOD = tones("#160205", "#360509", "#5c0a11", "#86131b", "#b3232a", "#e8655a")
BONE = tones("#2a1a14", "#5e4a38", "#93805f", "#bfae87", "#e0d4ae", "#f8f2d8")
IRON = tones("#0d0e12", "#22252c", "#3f444e", "#646b77", "#949ca8", "#d3dae2")
GLASS = tones("#25040c", "#5e0c1c", "#9e1c2e", "#d8434c", "#ff8c84", "#ffe6dc")
BRASS = tones("#1e1206", "#4e3210", "#86591c", "#bd8832", "#e6bc60", "#fff0b4")
HOT = tones("#3a0604", "#8c1a08", "#d8480e", "#f88a20", "#ffcf58", "#fffbe0")
VIOLET = tones("#16040f", "#420c28", "#7c1a44", "#bc3560", "#f0708a", "#ffd8dc")
INK = (10, 4, 6)
L = np.array([-0.45, -0.72, 0.53])


class Board:
    """높이를 재서 빛을 여섯 단계로 끊어 칠하는 판"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.y, self.x = np.mgrid[0:h, 0:w] + 0.5
        self.px = np.zeros((h, w, 4), np.uint8)

    def fill(self, m, c):
        self.px[m] = (*[int(v) for v in c], 255)

    def clay(self, high, pal, bright=0.0, line=True, tall=1.0, wet=0.0, seed=0, over=None):
        """high > 0 인 자리를 불룩하게. over: [(자리, 색, 밝기 차이)]"""
        m = high > 0
        if not m.any():
            return m
        z = np.where(m, high, 0) * tall
        gy, gx = np.gradient(z)
        n = np.sqrt(gx ** 2 + gy ** 2 + 1)
        v = (-gx * L[0] - gy * L[1] + L[2]) / n
        k = 2.3 + (v - 0.5) * 4.6 + bright + (blotch(self.x, self.y, 3.2, seed + 3) - 0.5) * 0.9
        k = np.where((v > 0.9) & (wet > 0), k + wet, k)
        col = pal
        out = col[np.clip(np.round(k), 0, 5).astype(int)]
        for where, c, d in over or ():
            q = where & m
            out[q] = (pal if c is None else c)[np.clip(np.round(k + d), 0, 5).astype(int)][q]
        self.px[m, :3] = out[m]
        self.px[m, 3] = 255
        if line:
            p = np.pad(m, 1)
            near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            self.fill(near & ~m & (self.px[..., 3] >= 0), INK if line is True else line)
        return m

    def rod(self, pts):
        """[(x, y, r)...] 굵기가 변하는 막대의 높이"""
        best = np.full(self.x.shape, -1.0)
        for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = np.clip(((self.x - ax) * dx + (self.y - ay) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
            r = ar + (br - ar) * t
            d = np.hypot(self.x - ax - dx * t, self.y - ay - dy * t)
            best = np.maximum(best, np.where(d < r, np.sqrt(np.maximum(0.01, r * r - d * d)), -1))
        return best

    def poly(self, pts):
        c = np.zeros(self.x.shape, bool)
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            if ay != by:
                c ^= ((ay > self.y) != (by > self.y)) & (self.x < (bx - ax) * (self.y - ay) / (by - ay) + ax)
        return c

    def dome(self, m, edge=5.0):
        """자리를 가장자리만 둥글린 높이로"""
        from scipy import ndimage
        d = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
        q = np.minimum(d, edge)
        return np.where(m, np.sqrt(np.maximum(0.05, edge * edge - (edge - q) ** 2)), -1)

    def image(self):
        return Image.fromarray(self.px)


def blobs(b, spots):
    """뭉친 덩어리들의 높이. 가까이 붙으면 이어진다"""
    f = np.zeros(b.x.shape)
    for x, y, r in spots:
        d = ((b.x - x) ** 2 + (b.y - y) ** 2) / (r * r)
        f += np.maximum(0, 1 - d * 0.45) ** 2
    return np.where(f > 0.3, np.sqrt(np.maximum(0, f - 0.3)) * 7.0, -1)


def drop(b, x, y0, long, r):
    """벽을 타고 흐르는 핏줄기: 목은 가늘고 끝에 방울이 맺힌다"""
    return b.rod([(x, y0, r * 0.95), (x, y0 + long * 0.35, r * 0.62), (x, y0 + long * 0.8, r * 0.6), (x, y0 + long, r)])


def card(f):
    w, h = 150, 71
    b = Board(w, h)
    ph = f / 8 * TAU
    # 속: 결이 진 어두운 살. 글자가 놓이는 가운데는 더 어둡다
    q = b.y * 0.42 + 2.4 * np.sin(b.x * 0.06 + 0.5) + (blotch(b.x, b.y, 12, 3) - 0.5) * 5
    k = q - np.floor(q)
    edge = np.minimum(np.minimum(b.x, w - b.x) / 26, np.minimum(b.y, h - b.y) / 16).clip(0, 1)
    v = 2.5 - 1.5 * edge + (k < 0.3) * -0.7 + (k > 0.75) * 0.45 + (blotch(b.x, b.y, 6, 8) - 0.5) * 1.1 + 0.18 * math.sin(ph) * (1 - edge)
    deep = tones("#0c0204", "#160306", "#220509", "#33080d", "#4a0d13")
    b.px[..., :3] = deep[np.clip(np.round(v), 0, 4).astype(int)]
    b.px[..., 3] = 255
    # 핏줄: 가장자리에서 안으로 뻗고, 맥이 뛸 때 밝아진다
    web = np.abs(blotch(b.x, b.y, 15, 21) - 0.5) + (blotch(b.x, b.y, 2, 5) - 0.5) * 0.03
    on = (web < 0.02) & (edge < 0.85)
    wave = np.sin(ph - edge * 5)
    b.px[on & (wave <= 0.3), :3] = (74, 12, 18)
    b.px[on & (wave > 0.3), :3] = (132, 24, 30)
    # 살점 테두리
    rng = np.random.default_rng(4)
    spots = []
    for i in range(30):  # 아래
        spots.append((i * 5.3 - 2, h + 1.5 - rng.uniform(0, 2.4), rng.uniform(4.2, 7.0) * (1 + 0.10 * math.sin(ph + i * 1.7))))
    for s, x in ((1, -1.5), (-1, w + 1.5)):
        for i in range(12):
            spots.append((x + s * rng.uniform(0, 2.2), 6 + i * 6, rng.uniform(4.0, 6.8) * (1 + 0.11 * math.sin(ph + i * 2.1 + s))))
    for i in range(30):  # 위
        spots.append((i * 5.3 - 1, -2 + rng.uniform(0, 1.6), rng.uniform(4.0, 6.0) * (1 + 0.08 * math.sin(ph + i * 1.3))))
    for x, y in ((0, 0), (w, 0), (0, h), (w, h)):
        spots.append((x, y, 11.5 + 0.7 * math.sin(ph + x)))
    fat = blotch(b.x, b.y, 4.5, 31) > 0.72
    vein = np.abs(blotch(b.x, b.y, 7, 41) - 0.5) < 0.035
    b.clay(blobs(b, spots), MEAT, 0.1, wet=1.1, seed=2, over=[(fat, tones("#3a1a14", "#6c3a2c", "#a06a4c", "#c89468", "#e6bd8c", "#f8e0b8"), -0.3), (vein, None, -1.7)])
    # 안쪽으로 굽어 무는 이빨 같은 갈비뼈
    for s, x in ((1, 0), (-1, w)):
        for i, (y, n) in enumerate(((16, 12), (29, 15), (42, 13), (55, 10))):
            n += 1.3 * math.sin(ph + i * 1.4 + (0 if s > 0 else 2))
            bend = (2.6, 1.4, -1.2, -2.4)[i]
            b.clay(b.rod([(x - s * 1, y, 2.5), (x + s * n * 0.45, y + bend * 0.2, 2.1), (x + s * n * 0.8, y + bend * 0.7, 1.45), (x + s * n, y + bend * 1.3, 0.75)]), BONE, 0.3, seed=9 + i,
                   over=[((b.x < 5) if s > 0 else (b.x > w - 5), BLOOD, 0.4), (blotch(b.x, b.y, 3, 60 + i) > 0.74, BLOOD, 0.2)])
    # 위에서 흘러내리는 피
    runs = np.full(b.x.shape, -1.0)
    for i in range(16):
        x = 9 + i * 8.9 + rng.uniform(-2.4, 2.4)
        long = (4 + rng.uniform(0, 7)) * (1.0 if not 3 < i < 12 else 0.55)
        grow = (f / 8 + rng.random()) % 1.0
        runs = np.maximum(runs, drop(b, x, 1.0, long + 2.2 * math.sin(grow * math.pi), rng.uniform(1.3, 2.3)))
        if i in (1, 2, 13, 14) :  # 떨어지는 방울
            y = long + 4 + grow * 46
            if y < h - 6:
                runs = np.maximum(runs, b.rod([(x, y - 2.4 * grow - 0.5, 0.5), (x, y, 1.5)]))
    b.clay(runs, BLOOD, 0.5, wet=1.6, seed=5)
    b.px[np.minimum(b.x, w - b.x) + np.minimum(b.y, h - b.y) < 5.5] = 0  # 다른 카드처럼 귀를 깎는다
    return b.image()


def smear(f):
    """목록 줄에 깔리는 핏자국: 왼쪽은 흥건하고 오른쪽으로 갈수록 붓질처럼 갈라져 마른다. 맥박이 왼쪽에서 오른쪽으로 지나간다"""
    w, h = 300, 20
    b = Board(w, h)
    u = b.x / w
    hair = blotch(b.x * 0.10, b.y * 1.5, 2.2, 7)  # 가로로 쓸린 결
    top = 2.2 + (blotch(b.x, b.y * 0, 7, 11) - 0.5) * 3.2 + 3.4 * np.maximum(0, u - 0.5)
    low = 15.0 + (blotch(b.x, b.y * 0 + 9, 6, 13) - 0.5) * 3.0 - 3.0 * np.maximum(0, u - 0.5)
    m = (b.y > top) & (b.y < low) & (hair > np.clip((u - 0.42) * 1.15, 0, 0.66)) & (b.x > 1.5 + 3.4 * (blotch(b.x * 0, b.y, 3, 17)))
    spat = (blotch(b.x, b.y, 2.6, 23) > 0.80) & (u > 0.5) & (b.y > 2) & (b.y < 15)
    m |= spat
    inner = np.minimum(b.y - top, low - b.y)
    at = f / 8 * 1.5 - 0.2
    pulse = np.exp(-((u - at) / 0.13) ** 2)
    v = 1.25 + (blotch(b.x, b.y, 5, 29) - 0.5) * 1.3 + (hair - 0.5) * 1.1 + pulse * 1.5
    v = np.where(inner < 1.2, v + 1.5, v)
    v = np.where(inner > 3.5, v - 0.35, v)
    pal = tones("#1e0407", "#33070c", "#4b0b12", "#6e111a", "#971c25", "#c8403e")
    b.px[m, :3] = pal[np.clip(np.round(v), 0, 5).astype(int)][m]
    b.px[m, 3] = 255
    web = np.abs(blotch(b.x * 0.55, b.y, 7, 37) - 0.5) < 0.03  # 살아 있는 핏줄
    q = web & m & (inner > 1)
    b.px[q, :3] = pal[np.clip(np.round(2.0 + pulse * 3.2), 0, 5).astype(int)][q]
    runs = np.full(b.x.shape, -1.0)
    for i, (x, n, r) in enumerate(((12, 3.4, 1.5), (31, 1.6, 1.1), (68, 4.2, 1.4), (104, 2.2, 1.1), (151, 3.2, 1.3), (190, 1.4, 1.0))):
        g = (f / 8 + i * 0.37) % 1.0
        runs = np.maximum(runs, drop(b, x, 11.5, 2.0 + n * (0.55 + 0.45 * math.sin(g * math.pi)), r))
    b.clay(runs, BLOOD, 0.1, line=False, wet=1.6, seed=5)
    return b.image()


def heart(z=1.0, cx=32.0, cy=33.0):
    out = []
    for i in range(60):
        a = i / 60 * TAU
        out.append((cx + z * 1.28 * 16 * math.sin(a) ** 3, cy - z * 1.22 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))))
    return out


def sign_blood(b, t):
    """유리 심장: 피가 찬 유리 심장에 금이 가고, 조각이 떨어져 나간다"""
    m = b.poly(heart(1.0 + 0.05 * math.sin(t * math.pi)))
    face = np.floor(blotch(b.x, b.y, 13, 4) * 5) + np.floor((b.x * 0.6 + b.y) / 11)
    full = b.y > 27 + 1.6 * np.sin(b.x * 0.3 + t * 5) + 9 * t
    cracks = [[(34, 12), (29, 21), (35, 27), (28, 36), (33, 45), (30, 54)], [(29, 21), (19, 25), (13, 22)], [(35, 27), (45, 30), (52, 26)], [(28, 36), (20, 42)], [(33, 45), (41, 43), (45, 46)]]
    b.clay(b.dome(m, 9), GLASS, -0.2, wet=1.4, tall=0.9, seed=2, over=[(~full, tones("#1c0a12", "#3c1622", "#6a2c38", "#a05a60", "#d89a98", "#fff4ee"), -0.3), (face % 2 == 0, None, 0.5)])
    shine = b.poly([(19, 21), (25, 17), (27, 19), (20, 27), (17, 28)]) | b.poly([(15, 30), (18, 30), (21, 37), (19, 38)])
    b.fill(shine & m, (255, 240, 232))
    n = int(t * 5 + 0.01)
    for line in cracks[:n]:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            b.fill((b.rod([(ax + 1, ay + 0.6, 0.8), (bx + 1, by + 0.6, 0.8)]) > 0) & m, (255, 206, 196))
            b.fill((b.rod([(ax, ay, 0.9), (bx, by, 0.9)]) > 0) & m, (30, 4, 12))
    if t > 0.7:  # 떨어진 조각
        gone = b.poly([(45, 30), (52, 26), (56, 22), (52, 14), (44, 14), (35, 27)]) & m
        cut = b.px[gone].copy()
        b.px[gone] = 0
        ys, xs = np.nonzero(gone)
        k = int((t - 0.7) * 22)
        for y, x, c in zip(ys, xs, cut):
            yy, xx = y - k, x + k
            if 0 <= yy < b.h and 0 <= xx < b.w:
                b.px[yy, xx] = c


def sign_flesh(b, t):
    """허기: 벌어졌다 다물리는 이빨투성이 아가리"""
    gape = 10.5 * (1 - t) ** 1.3 + 6.6
    for side in (-1, 1):
        y = 33 + side * gape
        arc = [(6 + i * 5.2, y - side * 7.5 * (abs(i - 5) / 5) ** 2, 5.4 + 3.4 * (1 - (abs(i - 5) / 5) ** 2)) for i in range(11)]
        if side < 0:
            b.clay(b.dome(b.poly([(8, 33 - gape * 0.5), (56, 33 - gape * 0.5), (56, 33 + gape * 0.5), (8, 33 + gape * 0.5)]) & (gape > 3), 6), tones("#080102", "#120204", "#1e0407", "#2c060b", "#400a10", "#5c1018"), -0.4, seed=3)
            if gape > 6:
                b.clay(b.rod([(18, 36 + gape * 0.5, 4), (30, 34 + gape * 0.35, 6), (42, 33 + gape * 0.1, 4.6), (47, 31 - gape * 0.1, 2.5)]), MEAT, 0.7, wet=1.4, seed=8)
        b.clay(b.rod(arc), MEAT, 0.0, wet=1.2, seed=6 + side, over=[(blotch(b.x, b.y, 5, 50) > 0.7, None, -1.2)])
        for i in range(1, 10):
            x, yy, r = arc[i]
            n = (7.5, 10.5)[i % 2] * (0.72 if i in (1, 9) else 1.0)
            b.clay(b.rod([(x, yy - side * r * 0.5, 2.6), (x + 0.5, yy - side * (r * 0.5 + n * 0.55), 1.9), (x + 0.2, yy - side * (r * 0.5 + n), 0.7)]), BONE, 0.5, seed=i, over=[(side * (b.y - yy) > -r * 0.5 - 1.5, BLOOD, 1.0)])


def sign_bone(b, t):
    """족쇄: 벌어진 쇠고리가 철컥 닫히고 사슬이 팽팽해진다"""
    op = (1 - t) ** 1.5 * 0.95
    for i in range(4):  # 사슬
        x, y = 47 + i * 5.5, 45 + i * 4.6 + 2 * op * math.sin(i * 2)
        if i % 2:
            b.clay(b.rod([(x - 3.4, y - 2.8, 1.9), (x + 3.4, y + 2.8, 1.9)]), IRON, 0.2, seed=i)
        else:
            d = np.hypot((b.x - x) * 0.77 + (b.y - y) * 0.64, ((b.y - y) * 0.77 - (b.x - x) * 0.64) * 1.5)
            b.clay(np.where(np.abs(d - 4.2) < 1.7, np.sqrt(np.maximum(0.05, 2.9 - (d - 4.2) ** 2)), -1), IRON, 0.4, seed=i)
    for side in (-1, 1):  # 고리 반쪽 둘. 왼쪽 경첩을 중심으로 벌어진다
        pts = []
        for i in range(13):
            a = math.pi + side * (i / 12) * math.pi
            x, y = 16 * math.cos(a), 16 * math.sin(a)
            x += 16
            c, s = math.cos(side * op), -math.sin(side * op)
            x, y = x * c - y * s, x * s + y * c
            pts.append((11 + x, 31 + y, 5.0))
        rust = blotch(b.x, b.y, 4, 70 + side) > 0.68
        b.clay(np.minimum(b.rod(pts), 3.4), IRON, 0.2, wet=0.9, seed=12, over=[(rust, tones("#1c0d08", "#3e1e12", "#6a3620", "#95532e", "#be7a48", "#e6b078"), -0.3)])
        ex, ey, _ = pts[-1]
        b.clay(np.minimum(b.rod([(ex - 1, ey - side * 1, 4.4), (ex + 7, ey - side * 1, 4.0)]), 3), IRON, 0.5, seed=3)
    b.clay(b.rod([(11, 26, 4.2), (11, 36, 4.2)]), IRON, 0.5, wet=1, seed=5)
    for i in range(3):  # 안쪽으로 박힌 가시
        a = (-0.9, 0.0, 0.9)[i]
        if t > 0.5:
            x, y = 27 + 11 * math.cos(a + math.pi), 31 + 11 * math.sin(a + math.pi)
            b.clay(b.rod([(x, y, 1.8), (x + 5 * math.cos(a), y + 5 * math.sin(a), 0.6)]), IRON, 1.0, seed=i, over=[(b.x > x + 2, BLOOD, 1.2)])


def sign_frenzy(b, t):
    """광기: 핏발 선 눈이 번쩍 뜨이고 동공이 바늘처럼 오므라든다"""
    op = 1 - (1 - t) ** 2
    up = 2 + 14.5 * op
    lid = [(5 + i * 54 / 16, 33 - up * math.sin(i / 16 * math.pi) ** 0.8) for i in range(17)] + [(59 - i * 54 / 16, 33 + up * 0.8 * math.sin(i / 16 * math.pi) ** 0.8) for i in range(17)]
    big = [(32 + (x - 32) * 1.1, 33 + (y - 33) * 1.0 + (-7 if y < 33 else 6 if y > 33 else 0)) for x, y in lid]
    b.clay(b.dome(b.poly(big), 7), MEAT, -0.1, wet=1.1, seed=4, over=[(np.abs((b.y * 0.9 + 5 * np.sin(b.x * 0.09)) % 5 - 2.5) < 0.8, None, -1.0)])
    m = b.poly(lid)
    d = np.hypot(b.x - 32, b.y - 33)
    ball = np.where(m, np.sqrt(np.maximum(1, 30 ** 2 - d ** 2)) * 1.1, -1)
    rays_ = np.abs(((np.arctan2(b.y - 33, b.x - 32) / TAU * 17 + (blotch(b.x, b.y, 5, 9) - 0.5) * 1.6) % 1) - 0.5) < 0.10
    b.clay(ball, tones("#4a2a26", "#8a6254", "#c4a48c", "#e6d2b4", "#f6ead0", "#fffaf0"), 1.0, seed=7, over=[((d > 13) & rays_, BLOOD, 0.6), (d > 24, MEAT, 0.6)])
    b.fill(m & (d < 12.4), (38, 4, 6))
    iris = m & (d < 11.4)
    spin = np.arctan2(b.y - 33, b.x - 32)
    k = 2.2 + 1.6 * np.sin(spin * 9 + d * 0.5) + (11 - d) * 0.14 - (b.y < 29) * 1.2
    b.px[iris, :3] = HOT[np.clip(np.round(k), 0, 5).astype(int)][iris]
    w = 5.2 - 3.6 * op
    b.fill(m & (((b.x - 32) / w) ** 2 + ((b.y - 33) / 9.4) ** 2 < 1), (8, 2, 3))
    b.fill(m & (np.hypot(b.x - 27.5, b.y - 27.5) < 2.3), (255, 252, 240))
    b.fill(m & (np.hypot(b.x - 37, b.y - 39) < 1.3), (255, 214, 170))


def sign_jam(b, t):
    """폭주: 달아오른 탄창에서 탄환이 밀려 솟는다"""
    for i in range(5):  # 뒤의 불길
        a = -math.pi / 2 + (i - 2) * 0.38
        n = (16, 24, 30, 23, 15)[i] * (0.45 + 0.55 * t) * (1 + 0.12 * math.sin(i * 2 + t * 9))
        x, y = 32 + (i - 2) * 4.5, 27
        b.clay(b.rod([(x, y, 6), (x + math.cos(a) * n * 0.55 + 1.5 * math.sin(i + t * 8), y + math.sin(a) * n * 0.5, 4.2), (x + math.cos(a) * n, y + math.sin(a) * n * 0.86, 0.8)]), HOT, 0.6 + t, line=(70, 12, 6), seed=i)
    for i in range(3):  # 탄환 셋
        lift = 9 * t * (0.6, 1.0, 0.75)[i]
        x, y = 22 + i * 10, 25 - lift
        b.clay(np.minimum(b.rod([(x, y - 9, 1.0), (x, y - 5, 2.9), (x, y - 1, 3.9)]), 4), tones("#2c1208", "#5e2c14", "#94502a", "#c47c48", "#eab284", "#ffe8cc"), 0.3, seed=i)
        b.clay(np.minimum(b.rod([(x, y + 2, 4.3), (x, y + 18, 4.3)]), 4.2), BRASS, 0.3, wet=1, seed=i + 5)
    box = [(13, 30), (51, 30), (50, 52), (47, 60), (17, 60), (14, 52)]
    heat = 30 + 26 * t
    red = b.y < heat + 4 * np.sin(b.x * 0.35)
    b.clay(b.dome(b.poly(box), 5), IRON, 0.1, wet=0.8, seed=8, over=[(red, tones("#2a0806", "#5e120a", "#9c2810", "#dc5a1c", "#ff9c3c", "#ffe08c"), 0.1)])
    for i in range(3):
        b.clay(b.dome(b.poly([(18 + i * 10, 37), (26 + i * 10, 37), (26 + i * 10, 53), (18 + i * 10, 53)]), 2), tones("#08090c", "#14161a", "#22262c", "#343a42", "#4c545e", "#6c7682"), -0.6, seed=i)
        b.clay(np.minimum(b.rod([(22 + i * 10, 41, 2.2), (22 + i * 10, 50, 2.2)]), 2.2), BRASS, 0.2, seed=i, line=False)


def sign_over(b, t):
    """과부하: 전선이 꽂힌 심장이 터질 듯 부풀고 번개가 튄다"""
    z = 0.78 + 0.16 * t + 0.03 * math.sin(t * 20)
    for s in (-1, 1):  # 꽂힌 전선
        b.clay(b.rod([(32 + s * 9, 20, 2.3), (32 + s * 15, 9, 2.3), (32 + s * 25, 7, 2.3), (32 + s * 31, 14, 2.3)]), tones("#0a0a0e", "#1a1b22", "#2e3038", "#4a4d58", "#747886", "#b0b6c4"), 0.2, seed=4)
        b.clay(np.minimum(b.rod([(32 + s * 9, 22, 3.6), (32 + s * 11, 16, 3.6)]), 3), BRASS, 0.3, wet=1, seed=5)
    m = b.poly(heart(z, 32, 36))
    lines = np.abs(blotch(b.x, b.y, 8, 15) - 0.5) < 0.05
    b.clay(b.dome(m, 11), MEAT, 0.0, wet=1.4, seed=6, over=[(lines, HOT, 0.5 + 2.2 * t), (blotch(b.x, b.y, 6, 19) > 0.7, None, -0.8)])
    rng = np.random.default_rng(int(t * 10) + 3)
    for i in range(int(1 + 5 * t)):  # 살갗 위를 기는 번개
        a = rng.uniform(0, TAU)
        p = [(32 + 13 * math.cos(a), 36 + 12 * math.sin(a))]
        for k in range(4):
            a += rng.uniform(-0.8, 0.8)
            p.append((p[-1][0] + 5.4 * math.cos(a), p[-1][1] + 5.4 * math.sin(a)))
        for r, c in ((2.9, (96, 14, 38)), (2.0, (226, 70, 84)), (1.1, (255, 236, 220))):
            b.fill(b.rod([(x, y, r * (1 - j / 7)) for j, (x, y) in enumerate(p)]) > 0, c)


def iron(x0, y0):
    """바닥에 끌리는 쇠공 15x15, 발목 고리 9x7, 사슬 고리 둘 6x4, 5x3"""
    b = Board(17, 17)
    b.clay(b.rod([(8.5, 9, 6.6), (8.5, 9.01, 6.6)]), IRON, 0.0, wet=1, seed=3, over=[(blotch(b.x, b.y, 4, 33) > 0.66, tones("#1c0d08", "#3e1e12", "#6a3620", "#95532e", "#be7a48", "#e6b078"), -0.2)])
    SHEET.paste(b.image(), (x0, y0))
    b = Board(11, 8)
    b.clay(np.minimum(b.rod([(3.4, 3.6, 1.7), (7.6, 3.6, 1.7)]), 1.5), IRON, -0.3, seed=4)
    SHEET.paste(b.image(), (x0 + 20, y0))
    b = Board(8, 6)
    m = b.rod([(2.6, 3, 1.9), (5.4, 3, 1.9)])
    b.clay(m, IRON, 0.8, seed=1)
    b.fill(b.rod([(3.4, 3, 0.6), (4.8, 3, 0.6)]) > 0, INK)
    SHEET.paste(b.image(), (x0 + 34, y0))
    b = Board(8, 6)
    b.clay(b.rod([(2.4, 3, 1.1), (5.6, 3, 1.1)]), IRON, 0.6, seed=2)
    SHEET.paste(b.image(), (x0 + 44, y0))


def worn():
    """계약한 몸에 붙어 다니는 것들"""
    for i in range(4):  # 유리 심장의 조각이 가슴을 뚫고 나와 뛴다
        b = Board(15, 14)
        k = (0.0, 1.5, 0.8, -0.3)[i]
        b.clay(b.rod([(7.5, 9, 3.6), (7.5, 9.01, 3.6)]), tones("#120306", "#26060c", "#420a12", "#64101a", "#8a1c26", "#b83a3c"), 0.2 + k * 0.5, line=(20, 4, 8), seed=4)
        for n, (x0, y0, x1, y1, w) in enumerate(((6.5, 9, 3.2, 3.2, 1.7), (9.5, 9.5, 12.6, 5.0, 1.5), (7.8, 9.6, 8.6, 1.4, 1.9), (6.2, 10.4, 2.4, 9.6, 1.2))):  # 살을 뚫고 나온 유리 조각
            dx, dy = x1 - x0, y1 - y0
            d = math.hypot(dx, dy)
            nx, ny = -dy / d * w, dx / d * w
            b.clay(b.dome(b.poly([(x0 + nx, y0 + ny), (x0 + dx * 0.55 + nx * 0.8, y0 + dy * 0.55 + ny * 0.8), (x1, y1), (x0 + dx * 0.5 - nx, y0 + dy * 0.5 - ny), (x0 - nx, y0 - ny)]), 2), GLASS, 0.4 + k, wet=1.0, line=(48, 6, 16), seed=n)
        SHEET.paste(b.image(), (70 + i * 16, 232))
    for i in range(6):  # 뒤로 흐르는 핏빛 눈빛. 오른쪽 끝이 눈
        b = Board(20, 10)
        ph = i / 6 * TAU
        pts = [(16 - k * 3.1, 5 + 1.5 * math.sin(ph + k * 1.15) * k / 4, 2.5 * (1 - k / 5.2) + 0.25 * math.sin(ph * 2 + k)) for k in range(5)]
        b.clay(b.rod([(x, y, max(0.5, r)) for x, y, r in pts]), tones("#3c0408", "#720a12", "#b0141c", "#ea2c28", "#ff7a4e", "#ffe2b0"), 0.2, line=False, seed=i)
        b.fill(np.hypot(b.x - 16, b.y - 5) < 1.5, (255, 240, 206))
        SHEET.paste(b.image(), (140 + i * 21, 232))
    for r, pal in enumerate((BLOOD, HOT, GLASS)):
        for i in range(4):
            b = Board(7, 7)
            k = (2.6, 2.1, 1.5, 0.9)[i]
            if r == 2:
                a = i * 0.8
                b.clay(b.dome(b.poly([(3.5 + 3 * math.cos(a), 3.5 + 3 * math.sin(a)), (3.5 + 1.8 * math.cos(a + 2), 3.5 + 1.8 * math.sin(a + 2)), (3.5 + 2.6 * math.cos(a + 3.6), 3.5 + 2.6 * math.sin(a + 3.6))]), 2), pal, 1.2, line=False, seed=i)
            else:
                b.clay(b.rod([(3.5, 3.5, k), (3.5, 3.51, k)]), pal, 1.4 - 0.5 * i if r else 0.4, wet=1.4, line=False, seed=i)
            SHEET.paste(b.image(), (270 + i * 8, 232 + r * 8))
    rng = np.random.default_rng(12)
    for i in range(6):
        b = Board(44, 56)
        for n in range((3, 4, 4, 3, 2, 1)[i]):
            a = rng.uniform(0, TAU)
            p = [(22 + 9 * math.cos(a), 28 + 18 * math.sin(a))]
            a += rng.choice([-1, 1]) * 1.5
            for k in range(4):
                a += rng.uniform(-0.9, 0.9)
                p.append((p[-1][0] + 5 * math.cos(a), p[-1][1] + 5.6 * math.sin(a)))
            z = (1.0, 1.0, 0.85, 0.7, 0.55, 0.45)[i]
            for r, c in ((2.1, (92, 10, 34)), (1.45, (226, 52, 74)), (0.85, (255, 232, 214))):
                b.fill(b.rod([(x, y, max(0.5, r * z * (1 - j / 7))) for j, (x, y) in enumerate(p)]) > 0, c)
        SHEET.paste(b.image(), (i * 45, 256))


if __name__ == "__main__":
    for i in range(8):
        SHEET.paste(card(i), (i % 4 * 150, i // 4 * 71))
        SHEET.paste(smear(i), (i % 2 * 300, 144 + i // 2 * 20))
    for r, sign in enumerate((sign_blood, sign_flesh, sign_bone, sign_frenzy, sign_jam, sign_over)):
        for i in range(6):
            b = Board(64, 64)
            sign(b, i / 5)
            SHEET.paste(b.image(), (602 + i * 65, r * 65))
    iron(0, 232)
    worn()
    SHEET.save(OUT)
