"""던지는 물건, 날아가는 탄두, 흙먼지(art/things.png). 물건마다 16방향이라 돌아도 도트가 흐트러지지 않는다.

위 13줄: 물건(칸 48x48, 가로 16방향, 오른쪽을 보는 그림이 0번)
그 아래: 흙먼지 덩이 4가지 x 8칸 (칸 40x32), 작게 솟는 바닥 조각 재질 2 x 모양 4 x 5칸 (칸 24x22, 발은 (12, 18))"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

import gen_ridge
from armory import *
from pixel import blotch

CELL = 48


def frag(f):
    """세열 수류탄: 올리브색 둥근 몸통, 노란 띠, 신관과 안전 손잡이"""
    f.disc(0, 0, 3.7, OLIVE)
    f.box(-3.3, -0.9, 3.3, -0.1, SAND, 0.1, "flat", shadow=0)
    f.stroke((-2.9, 1.6), (2.9, 1.6), 0.4, "#2c3220")
    f.box(-1.3, -5.6, 1.3, -3.2, SILVER, 0.2)
    f.poly([(0.6, -5.9), (2.6, -5.4), (4.6, -1.4), (3.8, -1.0), (1.6, -4.6)], CHROME, "flat")
    f.ring(-2.2, -5.0, 1.2, 0.5, BRASS)


def molotov(f):
    """소주병처럼 생긴 초록빛 없는 갈색 병, 반쯤 찬 기름, 불붙은 천"""
    amber = Stuff("#7a4420", "glass", spread=0.85)
    f.box(-3.1, -2.2, 3.1, 7.4, amber, 1.0)
    f.poly([(-3.0, -2.0), (3.0, -2.0), (1.4, -5.0), (-1.4, -5.0)], amber, "cyl")
    f.box(-1.3, -8.0, 1.3, -4.8, amber, 0.2)
    f.box(-2.6, 1.4, 2.6, 6.9, Stuff("#c07a2c", "glass", spread=0.7), 0.6, shadow=0)
    f.box(-2.9, 0.6, 2.9, 3.8, Stuff("#c8bfa4", "cloth", spread=0.5), 0.1, "flat", shadow=0)
    f.poly([(-1.6, -8.4), (1.8, -8.2), (3.0, -10.6), (0.2, -10.0), (-2.4, -11.4)], Stuff("#a89a84", "cloth"), "flat")
    f.poly([(-3.0, -9.6), (-1.6, -13.6), (-0.4, -11.4), (0.8, -15.6), (2.4, -11.6), (4.0, -13.2), (3.4, -9.4), (0, -8.6)], EMBER, "flat")
    f.poly([(-1.4, -9.4), (0.4, -13.0), (1.9, -9.6)], Stuff("#ffe08a", "glass"), "flat")


def lure(f):
    """유인 장치: 테이프로 묶은 확성기와 깜빡이는 빨간 등"""
    f.box(-5.6, -3.6, 3.0, 4.6, POLY, 0.6)
    f.box(-5.8, -1.0, 3.2, 0.6, SAND, 0.1, "flat", shadow=0)
    f.poly([(2.6, -2.0), (6.6, -4.8), (6.6, 5.2), (2.6, 2.8)], Stuff("#b8892c", "paint"), "cyl")
    f.box(6.2, -5.2, 7.2, 5.6, DARK, 0.3)
    f.disc(-3.4, -4.2, 1.2, REDP, shadow=0)
    f.stroke((-1.0, -3.6), (0.6, -9.4), 0.6, "#8a92a4", free=True)
    f.screw(-4.4, 3.2, 0.6)


def cryo(f):
    """빙결 수류탄: 서리 낀 은색 통과 푸른 띠"""
    f.box(-2.9, -4.4, 2.9, 5.6, CHROME, 0.8)
    f.box(-3.0, -1.6, 3.0, 1.4, CYAN, 0.1, shadow=0)
    f.box(-3.2, 4.6, 3.2, 6.0, DARK, 0.3)
    f.box(-1.4, -6.6, 1.4, -4.2, DARK, 0.2)
    f.poly([(0.6, -6.8), (2.8, -6.2), (4.2, -1.4), (3.4, -1.2), (1.4, -5.4)], SILVER, "flat")
    for u, v in ((-2.6, 2.6), (-1.2, 3.4), (0.8, 2.8), (2.0, 3.6), (-2.2, -3.2), (0.4, -3.6)):
        f.disc(u, v, 0.7, Stuff("#eefaff", "cloth", spread=0.3), shadow=0)


def stun(f):
    """섬광탄: 구멍 뚫린 쇠통"""
    f.box(-2.5, -4.6, 2.5, 5.0, DARK, 0.5)
    for v in (-3.0, -0.4, 2.2):
        for u in (-1.3, 1.0):
            f.disc(u, v, 0.75, SILVER, shadow=0)
            f.disc(u, v, 0.4, NIGHT, shadow=0)
    f.box(-2.9, -5.6, 2.9, -4.2, CHROME, 0.2)
    f.box(-2.9, 4.2, 2.9, 5.6, CHROME, 0.2)
    f.box(-1.2, -7.4, 1.2, -5.4, SILVER, 0.2)
    f.poly([(0.4, -7.6), (2.6, -7.0), (3.8, -2.2), (3.0, -2.0), (1.2, -6.2)], CHROME, "flat")


def round40(f):
    """40mm 유탄: 놋쇠 탄피와 둥근 탄두"""
    f.box(-4.6, -2.5, -0.4, 2.5, BRASS, 0.2)
    f.box(-5.0, -2.8, -4.0, 2.8, BRASS, 0.1)
    f.poly([(-0.6, -2.5), (2.2, -2.5), (4.0, -1.7), (4.9, 0), (4.0, 1.7), (2.2, 2.5), (-0.6, 2.5)], OLIVE, "cyl")
    f.box(-0.4, -2.6, 0.4, 2.6, DARK, 0.1, shadow=0)
    f.box(1.4, -2.5, 2.1, 2.5, SAND, 0.1, shadow=0)


def warhead(f):
    """발사관에서 튀어나온 탄두. 꼬리 날개가 펴져 있다"""
    f.tube(-13, 0, -2, 0, 1.0, SILVER)
    f.poly([(-13.4, -0.8), (-10.0, -0.8), (-13.0, -4.2), (-14.8, -4.2)], DARK, "flat")
    f.poly([(-13.4, 0.8), (-10.0, 0.8), (-13.0, 4.2), (-14.8, 4.2)], DARK, "flat")
    f.poly([(-3, -0.9), (0.4, -3.4), (4, -3.4), (9.4, -0.7), (9.4, 0.7), (4, 3.4), (0.4, 3.4), (-3, 0.9)], OLIVE, "cyl")
    f.box(2.4, -3.5, 3.4, 3.5, SAND, 0.1, "cyl", shadow=0)
    f.tube(9.0, 0, 11.4, 0, 0.8, REDP, 0.3)


def missile(tip):
    def draw(f):
        f.poly([(-10.6, -1.2), (-5.4, -1.2), (-8.6, -4.8), (-11.4, -4.8)], DARK, "flat")
        f.poly([(-10.6, 1.2), (-5.4, 1.2), (-8.6, 4.8), (-11.4, 4.8)], DARK, "flat")
        f.poly([(0.4, -1.2), (3.8, -1.2), (1.6, -3.6), (0.2, -3.6)], GUNMETAL, "flat")
        f.poly([(0.4, 1.2), (3.8, 1.2), (1.6, 3.6), (0.2, 3.6)], GUNMETAL, "flat")
        f.tube(-11, 0, 6.6, 0, 1.75, WHITE)
        f.box(-11.6, -1.5, -10.4, 1.5, DARK, 0.2)
        f.box(-4.6, -1.8, -3.4, 1.8, REDP if tip is REDP else CYAN, 0.1, shadow=0)
        f.tube(6.6, 0, 10.4, 0, 1.6, tip, 0.35, wear=0)
    return draw


def bomb(f):
    """공습 폭탄: 뭉툭한 몸통, 노란 띠, 네모 꼬리 날개"""
    z = 0.82
    P = lambda *pts: [(u * z, v * z) for u, v in pts]
    B = lambda u0, v0, u1, v1, mat, r=0.2, *k, **w: f.box(u0 * z, v0 * z, u1 * z, v1 * z, mat, r, *k, **w)
    f.poly(P((-19, -5.6), (-9, -2.4), (-9, 2.4), (-19, 5.6)), DARK, "flat")
    B(-20.4, -6.0, -15.6, 6.0, GUNMETAL, 0.3)
    f.poly(P((-13, -2.2), (-6, -5.4), (6, -5.8), (13, -4.2), (18, -1.6), (18, 1.6), (13, 4.2), (6, 5.8), (-6, 5.4), (-13, 2.2)), OLIVE, "cyl")
    B(8.6, -5.4, 10.6, 5.4, SAND, 0.1, "cyl", shadow=0)
    B(17.6, -1.4, 19.8, 1.4, SILVER, 0.3)
    B(-1.8, -6.9, 0.0, -5.0, DARK)
    B(3.6, -6.9, 5.4, -5.0, DARK)
    f.scratch(-6, -3, 10, 3, 6)


def slug(turn):
    """슬러그탄: 앞이 뭉툭하고 옆에 비스듬한 홈이 파인 납덩이. turn: 도는 정도 0~2"""
    def draw(f):
        f.poly([(-5.4, -3.2), (2.6, -3.2), (5.0, -2.2), (6.2, 0), (5.0, 2.2), (2.6, 3.2), (-5.4, 3.2)], SILVER, "cyl")
        for i in range(4):
            u = -5.6 + (i * 2.4 + turn * 0.8)
            if u < 1.8:
                f.stroke((u, -3.0), (u + 1.3, 3.0), 0.5, "#343a4a")
        f.box(-6.8, -2.6, -5.0, 2.6, Stuff("#b8b0a0", "cloth"), 0.2)
    return draw


def buck(f):
    f.disc(0, 0, 1.35, SILVER)


def bottle_bomb(f):
    """새가 매달고 다니는 수류탄: 테이프로 감은 낡은 것"""
    f.disc(0, 0, 3.7, Stuff("#6a5a3a", "paint"))
    for u in (-1.9, 0, 1.9):
        f.stroke((u, -3.2), (u, 3.2), 0.4, "#2c2418")
    for v in (-1.4, 1.2):
        f.stroke((-3.4, v), (3.4, v), 0.4, "#2c2418")
    f.box(-1.2, -5.6, 1.2, -3.2, SILVER, 0.2)
    f.disc(0.0, -5.9, 1.0, REDP, shadow=0)
    f.stroke((1.2, -5.0), (3.2, -7.4), 0.5, "#8a92a4", free=True)


THINGS = [frag, molotov, lure, cryo, stun, round40, warhead, missile(REDP), missile(CYAN), bomb, slug(0), buck, bottle_bomb, slug(1), slug(2)]


DUST = [(58, 52, 50), (88, 80, 74), (120, 110, 100), (154, 143, 130)]


def cloud(look, k):
    """납작하게 부푸는 흙먼지: 둥근 덩이 여럿을 문턱값으로 잘라 네 단계로 칠한다. 끝에는 구멍이 뚫리며 흩어진다"""
    W, H = 40, 32
    r = random.Random(look * 9 + 2)
    t = k / 7
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    f = np.full((H, W), -9.0)
    lit = np.zeros((H, W))
    for n in range(6):
        a = n / 6 * math.tau + r.uniform(-0.4, 0.4)
        far = r.uniform(3, 6.5) * (0.7 + 0.9 * t)
        size = r.uniform(4.4, 6.6) * (0.75 + 0.75 * min(1, t * 2)) * (1 - 0.45 * max(0, t - 0.45))
        cx, cy = W / 2 + math.cos(a) * far * 1.4, 19 + math.sin(a) * far * 0.55 - 5 * t
        d = 1 - np.hypot((xx - cx), (yy - cy) * 1.25) / size
        lit = np.where(d > f, (-(xx - cx) * 0.5 - (yy - cy)) / size, lit)
        f = np.maximum(f, d)
    lump = blotch(xx + look * 17, yy + k * 1.5, 4.5, look) - 0.5
    f += lump * 0.45
    solid = f > max(0, t - 0.4) * 1.15
    tone = np.clip((1.6 + lit * 1.5 + lump * 1.4 - t * 0.7).astype(int), 0, 3)
    out = np.zeros((H, W, 4), np.uint8)
    out[solid, :3] = np.array(DUST)[tone][solid]
    out[solid, 3] = 235
    out[:, (0, -1)] = 0
    out[(0, -1)] = 0
    return Image.fromarray(out)


def chunk(mat, look, k):
    """작은 바닥 조각이 삐죽 솟았다 가라앉는다"""
    gen_ridge.W, gen_ridge.H, gen_ridge.FX, gen_ridge.FY = 24, 22, 12, 18
    a = np.zeros((22, 24, 4), np.uint8)
    r = random.Random(look * 5 + 1)
    up = (0.45, 0.9, 1.0, 0.75, 0.35)[k]
    gen_ridge.slab(a, gen_ridge.MATS[mat], random.Random(look), 11 + r.uniform(-1, 1), r.uniform(12, 16), r.uniform(7, 10), r.uniform(0.2, 0.6) + max(0, k - 2) * 0.12, up)
    r = random.Random(look + 40)
    for i in range(16):
        u = r.uniform(-1, 1)
        x, y = int(12 + u * 8), int(19 - (1 - u * u) * 3 * up * r.random())
        a[min(21, y), x] = (*gen_ridge.SOIL[r.randrange(1, 4)], 255)
        a[min(21, y + 1), x] = (*gen_ridge.SOIL[0], 255)
    a[:, (0, -1)] = 0
    return Image.fromarray(a)


def inked(im):
    """어두운 외곽선 한 도트"""
    a = np.array(im)
    on = a[..., 3] > 0
    p = np.pad(on, 1)
    rim = ~on & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    a[rim] = (16, 14, 18, 255)
    return Image.fromarray(a)


BILL = {"o": (20, 44, 30), "d": (44, 92, 58), "m": (78, 142, 92), "l": (126, 188, 128), "w": (190, 226, 176), "b": (206, 184, 128), "k": (150, 122, 78)}
BILLS = [  # 띠로 묶은 다발, 구겨진 몇 장, 반으로 접힌 다발
    [".oooooooooo...", "olllbbllllllo.", "olmwbbmmwmmmdo", "olmmbbmwwwmmdo", "ommmbbmmwmmddo", "odddkkddddddmo", ".oommkkmmmmmdo", "...oooooooooo."],
    ["....ooooo.....", "..oollllloo...", ".olmmwmmmllo..", "olmmwwwmmmdooo", ".oddmwmmddollo", "..oodddoolmmdo", "....ooolmmwdo.", "......ooooo..."],
    ["..ooooooo.....", ".olllllllooo..", "olmmbbmmmlllo.", "ommmbbmwmmmmdo", "odmmkkmmwmmdo.", ".oodkkdddddo..", "...ooomdoo....", ".....ooo......"],
]


def bill(k):
    im = Image.new("RGBA", (16, 10))
    for y, row in enumerate(BILLS[k]):
        for x, c in enumerate(row):
            if c != ".":
                im.putpixel((x + 1, y + 1), (*BILL[c], 255))
    return im


if __name__ == "__main__":
    page = Image.new("RGBA", (CELL * 16, CELL * len(THINGS) + 128 + 8 * 22))
    for row, draw in enumerate(THINGS):
        f = Forge()
        draw(f)
        for i, im in enumerate(spun(f, 0, 16, CELL)):
            page.paste(im if row == 11 else inked(im), (((16 - i) % 16) * CELL, row * CELL))
    y = CELL * len(THINGS)
    for look in range(4):
        for k in range(8):
            page.paste(cloud(look, k), (k * 40, y + look * 32))
    for m in range(2):
        for look in range(4):
            for k in range(5):
                page.paste(chunk(m, look, k), (k * 24, y + 128 + (m * 4 + look) * 22))
    for k in range(3):
        page.paste(bill(k), (160 + k * 16, y + 128))
    page.save(Path(__file__).resolve().parent.parent / "art" / "things.png")
