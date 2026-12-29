"""바닥을 뒤집으며 밀려오는 물결의 돌(art/ridge.png). 칸 48x40, 발은 (24, 34).

가로 7칸: 0 금이 가며 들썩, 1 뚫고 나옴, 2~3 다 솟음, 4~6 무너져 가라앉음.
세로: 바닥 재질 2가지(아스팔트, 타일) x 모양 4가지. 오른쪽으로 밀려가는 모습이고 반대쪽은 뒤집어 쓴다"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

from pixel import blotch, noise

W, H, FX, FY = 48, 40, 24, 34
# 겉면(바닥이던 쪽), 부러진 단면, 흙, 윤곽
MATS = [
    {"top": [(44, 44, 52), (60, 60, 69), (80, 80, 90), (106, 106, 116), (140, 140, 148)], "cut": [(30, 28, 34), (52, 47, 50), (76, 68, 66), (100, 90, 84)], "line": (178, 164, 96)},
    {"top": [(78, 90, 92), (108, 121, 121), (138, 151, 148), (168, 180, 174), (206, 215, 207)], "cut": [(36, 34, 38), (64, 60, 60), (92, 86, 82), (122, 114, 106)], "line": (92, 106, 108)},
]
SOIL = [(26, 21, 21), (46, 37, 33), (70, 56, 47), (96, 78, 63)]
INK = (15, 14, 18)


def inside(poly, x, y):
    out = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        hit = (ay > y) != (by > y)
        out ^= hit & (x < (bx - ax) * (y - ay) / (by - ay + 1e-9) + ax)
    return out


def slab(a, mat, r, bx, size, wide, lean, up):
    """땅에서 들린 판 한 장: 넓은 겉면, 위쪽 부러진 단면, 뒤쪽 두께"""
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    ax = np.array([math.sin(lean), -math.cos(lean)])  # 솟는 방향
    sd = np.array([math.cos(lean), math.sin(lean) * 0.55])
    base = np.array([bx, FY + 3 + (1 - up) * size])
    jag = [r.uniform(-0.12, 0.16) for _ in range(4)]
    def at(u, v):
        return tuple(base + sd * u * wide * (0.62 + 0.38 * v / size) + ax * v)
    crest = [at(-0.5 + k / 3, size * (0.86 + jag[k])) for k in range(4)]
    face = [at(-0.5, 0)] + crest + [at(0.5, 0)]
    thick = np.array([-3.2, -1.6]) if lean > 0 else np.array([3.2, -1.6])
    back = [tuple(np.array(p) + thick) for p in face]
    m_face = inside(face, xx, yy)
    m_all = m_face.copy()
    for k in range(1, 5):
        t = thick * k / 4
        m_all |= inside([tuple(np.array(p) + t) for p in face], xx, yy)
    above = yy < FY + 1.5
    m_face &= above
    m_all &= above
    edge = np.zeros_like(m_all)
    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= np.roll(np.roll(m_all, i, 0), j, 1)
    a[edge & ~m_all & above] = (*INK, 255)
    seed = r.randrange(99)
    rough, grit = blotch(xx, yy, 4.0, seed), noise(xx, yy, seed)
    cut = np.clip((1.2 + rough * 2.2 + (grit > 0.8) - (grit < 0.15)).astype(int), 0, 3)
    a[m_all, :3] = np.array(mat["cut"])[cut][m_all]
    a[m_all, 3] = 255
    along = (xx - base[0]) * ax[0] + (yy - base[1]) * ax[1]
    across = (xx - base[0]) * sd[0] + (yy - base[1]) * sd[1]
    tone = 1.1 + along / size * 2.0 + (rough - 0.5) * 1.6 - across / wide * 1.2
    tone = np.clip((tone + (grit > 0.86) * 0.9 - (grit < 0.12) * 1.1).astype(int), 0, 4)
    a[m_face, :3] = np.array(mat["top"])[tone][m_face]
    # 타일 줄눈이나 닳은 차선
    joint = m_face & (np.abs(across - wide * 0.12) < 0.6) & (rough > 0.35)
    a[joint, :3] = mat["line"]
    # 갈라진 금
    cx = across - (np.sin(along * 0.7 + seed) * 1.6 - wide * 0.18)
    a[m_face & (np.abs(cx) < 0.55) & (along < size * 0.72), :3] = INK
    # 부러진 위 모서리는 빛을 받는다
    lip = m_face & ~np.roll(m_face, 1, 0)
    a[lip, :3] = mat["top"][4]


def soil(a, r, k, n):
    """밑동에 밀려 올라온 흙과 잔돌"""
    for i in range(n):
        u = max(-1, min(1, r.gauss(0, 0.42)))
        x = int(FX + u * 19 * (0.5 + 0.5 * k))
        top = (1 - u * u) * 6.5 * k * r.uniform(0.35, 1.0)
        s = r.choice((1, 2, 2, 3))
        y = int(FY + 1.5 - top + r.uniform(-1, 3.4))
        c = r.randrange(3)
        for dy in range(s):
            for dx in range(s + 1):
                if 0 <= x + dx < W and 0 <= y + dy < H and not (dx in (0, s) and dy == s - 1 and s > 1):
                    a[y + dy, x + dx] = (*SOIL[min(3, c + (1 if dy == 0 else 0))], 255)


def cell(mat, look, k):
    a = np.zeros((H, W, 4), np.uint8)
    r = random.Random(look * 77 + 5)
    up = (0.18, 0.7, 1.0, 1.0, 0.72, 0.42, 0.16)[k]
    n = 2 + look % 2
    order = [(-9 + 18 * i / max(1, n - 1) + r.uniform(-2, 2), r.uniform(17, 24), r.uniform(9, 14), r.uniform(0.18, 0.62)) for i in range(n)]
    order.append((r.uniform(-4, 5), r.uniform(9, 13), r.uniform(8, 11), r.uniform(-0.5, -0.2)))
    for i, (bx, size, wide, lean) in enumerate(order):
        fall = max(0, k - 3) * 0.16  # 가라앉으며 눕는다
        slab(a, mat, random.Random(look * 31 + i), FX + bx, size, wide, lean + math.copysign(fall, lean), up)
    soil(a, random.Random(look * 13 + 1), min(1.0, up + 0.25), 64)
    a[:, (0, W - 1)] = 0
    return a


if __name__ == "__main__":
    out = Image.new("RGBA", (W * 7, H * 8))
    for m in range(2):
        for look in range(4):
            for k in range(7):
                out.paste(Image.fromarray(cell(MATS[m], look, k)), (k * W, (m * 4 + look) * H))
    out.save(Path(__file__).resolve().parent.parent / "art" / "ridge.png")
