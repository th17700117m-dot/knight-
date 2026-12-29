"""반쪽이 던지는 것(art/half.png): 메스 16방향, 약병 16방향(24x24), 유리 조각 4개, 녹슨 빛 안개 4모양 x 8칸(48x40)."""
import math
import random

import numpy as np
from PIL import Image

import gen_things as T
from armory import Forge, spun
from pixel import blotch
from weapons import CHROME, DARK, SILVER, Stuff

RUSTY = Stuff("#8a4a20", "glass", spread=0.7, gloss=0.6)
MIST = [(104, 66, 58), (150, 100, 80), (192, 142, 108), (226, 190, 150)]


def scalpel(f):
    f.box(-8.2, -0.8, 1.6, 0.8, SILVER, 0.3)
    for u in (-6, -4.6, -3.2, -1.8):
        f.box(u, -0.8, u + 0.6, 0.8, DARK, 0, "flat", shadow=0)
    f.poly([(1.4, -1.0), (7.0, -0.9), (8.8, 0.2), (6.4, 1.6), (1.4, 0.9)], CHROME, "flat")
    f.stroke((3.0, 1.0), (6.2, 1.2), 0.4, "#7e1620")


def vial(f):
    f.box(-3.6, -2.2, 3.6, 2.2, RUSTY, 0.9)
    f.box(3.4, -1.3, 5.2, 1.3, SILVER, 0.3)
    f.box(-0.8, -2.2, 0.6, 2.2, Stuff("#b8b09c", "paint"), 0, "flat", shadow=0)
    f.stroke((-0.8, 0.2), (0.8, 0.2), 0.5, "#8a2a2c")


def mist(look, k):
    """느리게 부풀었다 해지는 안개 한 덩이. 가장자리는 갈고리처럼 말려 흩어진다"""
    W, H = 48, 40
    r = random.Random(look * 7 + 3)
    t = k / 7
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    f = np.full((H, W), -9.0)
    lit = np.zeros((H, W))
    for n in range(9):
        a = n / 9 * math.tau + r.uniform(-0.5, 0.5) + t * (0.9 if n % 2 else -0.6)
        far = r.uniform(3, 9) * (0.6 + 0.7 * t)
        size = r.uniform(5.0, 8.0) * (0.55 + 0.8 * math.sin(min(1, t * 1.15 + 0.12) * math.pi * 0.62))
        cx, cy = W / 2 + math.cos(a) * far * 1.3, 24 + math.sin(a) * far * 0.62 - 7 * t
        d = 1 - np.hypot(xx - cx, (yy - cy) * 1.2) / size
        lit = np.where(d > f, (-(xx - cx) * 0.45 - (yy - cy)) / size, lit)
        f = np.maximum(f, d)
    lump = blotch(xx + look * 23, yy + k * 2.2, 5.5, look) - 0.5
    fine = blotch(xx + look * 5, yy - k * 1.7, 2.6, look + 3) - 0.5
    f += lump * 0.7 + fine * 0.35
    solid = f > 0.05 + max(0, t - 0.35) * 0.95
    tone = np.clip((1.95 + lit * 1.35 + lump * 1.8 + fine * 0.8 - t * 0.5).astype(int), 0, 3)
    a = np.where(tone == 0, 120, np.where(tone == 1, 140, 165))
    a = np.where((f < 0.22 + max(0, t - 0.35)) & ((xx.astype(int) + yy.astype(int)) % 2 == 0), 0, a)  # 옅은 가장자리는 한 도트 걸러 비친다
    out = np.zeros((H, W, 4), np.uint8)
    out[solid, :3] = np.array(MIST)[tone][solid]
    out[solid, 3] = a[solid]
    out[:, (0, -1)] = 0
    out[(0, -1)] = 0
    return Image.fromarray(out)


page = Image.new("RGBA", (384, 48 + 160))
for row, draw in enumerate((scalpel, vial)):
    f = Forge()
    draw(f)
    for i, im in enumerate(spun(f, 0, 16, 24)):
        page.paste(T.inked(im), (((16 - i) % 16) * 24, row * 24))
for look in range(4):
    for k in range(8):
        page.paste(mist(look, k), (k * 48, 48 + look * 40))
page.save("art/half.png")
o = Image.new("RGBA", page.size, (70, 74, 84, 255))
o.alpha_composite(page)
o.resize((page.width * 4, page.height * 4), 0).save("/tmp/v.png")
