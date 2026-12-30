"""총기 12종과 근접 무기 8종, 진화한 모습 20종. 손이 잡는 자리와 총구 자리는 gen_sprites.py 의 GUNS 와 data.gd 의 len 에 맞춰 둔다."""
import math

import numpy as np

from armory import *


def grip(f, u, v0, v1, w=3.0, lean=1.3, mat=RUBBER):
    f.poly([(u, v0), (u + w, v0), (u + w - lean, v1), (u - lean - 0.2, v1)], mat, lift=0.3)


def guard(f, u0, u1, v0, v1):
    f.stroke((u0, v0), (u0 + 0.3, v1), 0.55, "#23252e", free=True)
    f.stroke((u0 + 0.3, v1), (u1, v1), 0.55, "#23252e", free=True)
    f.stroke((u1, v1), (u1, v0), 0.55, "#3c404c", free=True)
    f.stroke(((u0 + u1) / 2, v0), ((u0 + u1) / 2 - 0.4, v1 - 0.8), 0.4, "#8a92a4", free=True)


def pistol(f):
    grip(f, 15.2, -0.2, 6.2, 3.1, 0.9)
    f.screw(16.4, 2.6, 0.4)
    guard(f, 18.2, 20.8, 0.2, 2.5)
    f.box(15, -0.8, 23.8, 1.0, DARK, 0.3, "flat")
    f.box(14.6, -3.5, 24.8, -0.4, GUNMETAL, 0.35)
    f.ticks(15.2, 17.6, 0.62, -3.1, -0.8)
    f.slot(18.6, -2.9, 21.2, -1.6)
    f.box(23.6, -4.0, 24.5, -3.3, DARK, 0.1, "flat")
    f.box(15.1, -4.0, 16.1, -3.3, DARK, 0.1, "flat")
    f.box(24.6, -2.7, 25.4, -1.2, DARK, 0.2)
    f.scratch(18, -3.2, 24, -1, 4)


def smg(f):
    f.box(1.6, -1.6, 3.0, 4.6, RUBBER, 0.5, "flat")
    f.box(2.4, -1.5, 9.6, -0.5, SILVER, 0.2)
    f.box(2.4, 2.0, 9.6, 2.8, SILVER, 0.2)
    grip(f, 10.2, 0.8, 6.8, 3.0, 1.0)
    guard(f, 13.2, 15.2, 1.0, 3.4)
    f.poly([(15.2, 0.6), (18.4, 0.6), (18.9, 10.4), (15.8, 10.4)], GUNMETAL)
    f.ticks(15.8, 18.4, 0.9, 2.2, 9.6)
    f.box(15.6, 9.7, 19.1, 10.7, DARK, 0.2, "flat")
    f.box(8.6, -3.6, 23.6, 1.5, GUNMETAL, 0.5)
    f.box(20.4, -2.9, 24.4, 1.0, DARK, 0.4)
    for u in (21, 22.3, 23.5):
        f.slot(u, -2.1, u + 0.6, 0.2)
    f.box(24, -2.0, 29, 0.2, SILVER, 0.3)
    f.box(27.2, -2.4, 29.4, 0.6, DARK, 0.3)
    f.rail(10.4, 19, -4.4, 0.9)
    f.slot(13.8, -2.6, 17.6, -1.3)
    f.box(12.4, -4.4, 13.2, -2.8, SILVER, 0.2)
    f.screw(10.2, -0.6, 0.45)
    f.screw(19.4, 0.3, 0.4)
    f.scratch(9, -3, 20, 1, 5)


def shotgun(f):
    f.poly([(0.6, -1.0), (9.4, -2.0), (10.6, 1.6), (7.6, 2.6), (1.0, 4.8)], WALNUT, "cyl")
    f.box(0.0, -1.2, 1.2, 4.9, RUBBER, 0.3, "flat")
    grip(f, 9.4, 0.4, 4.2, 3.0, 1.5, WALNUT)
    guard(f, 12.2, 15.0, 1.2, 3.3)
    f.box(16, -0.2, 34.4, 1.8, GUNMETAL, 0.4)
    f.box(16, -2.6, 39, -0.5, SILVER, 0.3)
    f.stroke((17, -2.7), (38, -2.7), 0.35, "#5c6474", free=True)
    f.box(37.4, -3.4, 38.2, -2.6, BRASS, 0.1, "flat")
    f.box(33.6, -2.6, 35.2, 2.0, DARK, 0.2)
    f.box(18.4, -0.5, 29.6, 3.2, WALNUT, 0.7)
    f.ticks(19.4, 28.8, 1.1, 0.2, 2.8, 0.4)
    f.box(8.4, -3.0, 17.2, 1.9, GUNMETAL, 0.6)
    f.slot(11.4, -1.9, 15.4, -0.5)
    f.box(12, -1.7, 14.6, -0.7, BRASS, 0.3, shadow=0)
    f.screw(9.9, 0.8, 0.42)
    f.screw(15.6, 1.0, 0.42)
    f.scratch(17, -2.4, 38, -0.8, 6)


def rifle(f):
    f.poly([(0.6, -2.4), (7.6, -2.4), (7.6, 1.2), (4.4, 1.6), (1.4, 4.2), (0.6, 4.2)], POLY)
    f.box(0, -2.6, 1.2, 4.3, RUBBER, 0.3, "flat")
    f.slot(3, -0.6, 6, 0.2)
    grip(f, 9.4, 1.0, 6.8, 2.9, 1.2)
    guard(f, 12.2, 14.4, 1.4, 3.5)
    f.poly([(15.2, 1.2), (18.8, 1.2), (20.0, 5.6), (20.6, 10), (17.2, 10.4), (16.4, 6)], GUNMETAL)
    f.ticks(16.2, 18.6, 1.0, 2.4, 9.2, 0.3, 1.6)
    f.box(27.6, -1.6, 36, 0.2, SILVER, 0.3)
    f.box(33.4, -2.3, 36.8, 0.9, DARK, 0.4)
    f.slot(34.2, -1.7, 34.8, 0.2)
    f.slot(35.4, -1.7, 36, 0.2)
    f.poly([(29.4, -1.5), (30.2, -4.6), (31, -4.6), (31.2, -1.5)], DARK)
    f.box(19.8, -2.9, 29.4, 1.8, POLY, 0.5)
    for u in (21.4, 23.6, 25.8, 27.6):
        f.slot(u, -1.0, u + 1.2, 0.3)
    f.box(7, -2.9, 20.4, 2.0, GUNMETAL, 0.4)
    f.rail(8.4, 28, -3.7, 0.9)
    f.slot(14.4, -1.7, 18.4, -0.5)
    f.box(17.2, -1.7, 18.2, -0.5, BRASS, 0.1, shadow=0)
    f.box(9.6, -6.4, 16.4, -4.2, DARK, 0.7)
    f.lens(16.4, -5.3, 0.9, "#ff5a40", 0.5)
    f.screw(9, 0.2, 0.42)
    f.screw(12.6, 0.8, 0.35)
    f.scratch(8, -2.5, 20, 1.6, 6)


def sniper(f):
    f.poly([(-0.4, -1.8), (9.4, -2.0), (10.6, 1.4), (7.4, 2.2), (4, 3.4), (0.4, 4.8), (-0.4, 4.4)], OLIVE)
    f.box(-1, -2.0, 0.4, 4.8, RUBBER, 0.3, "flat")
    f.box(2.4, -3.0, 7.6, -1.4, OLIVE, 0.6)
    grip(f, 9.6, 0.8, 5.6, 2.8, 1.5, OLIVE)
    guard(f, 12.0, 14.6, 1.2, 3.3)
    f.box(14.8, 1.0, 18.6, 5.4, DARK, 0.4, "flat")
    f.box(25, -1.5, 45, 0.5, SILVER, 0.3)
    f.ticks(26, 36, 1.5, -1.3, 0.3, 0.3)
    f.box(42.2, -2.3, 46.4, 1.3, DARK, 0.4)
    f.slot(43, -1.6, 43.8, 0.5)
    f.slot(44.8, -1.6, 45.6, 0.5)
    f.box(8.6, -2.3, 26.6, 1.7, OLIVE, 0.6)
    f.seam((19, 1.4), (26, 0.4))
    f.box(11, -2.7, 19.4, -0.7, GUNMETAL, 0.3)
    f.slot(13.6, -2.2, 16.8, -1.2)
    f.tube(18, -1.2, 19.4, 1.8, 0.4, SILVER)
    f.disc(19.6, 2.1, 0.8, DARK)
    f.box(12, -4.4, 13.6, -2.4, DARK, 0.2, "flat")
    f.box(17.4, -4.4, 19, -2.4, DARK, 0.2, "flat")
    f.box(8.6, -6.6, 13.2, -3.6, DARK, 0.6)
    f.box(12.6, -6.1, 18.6, -4.1, GUNMETAL, 0.4)
    f.box(18, -7.0, 22.4, -3.2, DARK, 0.6)
    f.box(14.6, -7.4, 16.4, -5.8, GUNMETAL, 0.2)
    f.lens(22.3, -5.1, 1.5, "#58a8e8", 0.4)
    f.stroke((29, 0.5), (27.6, 4.6), 0.5, "#30343e", free=True)
    f.scratch(26, -1.3, 42, 0.2, 5)


def flame(f):
    f.tube(6, 5.4, 16.6, 5.4, 2.9, OLIVE)
    f.box(7.8, 2.5, 8.8, 8.3, SILVER, 0.2)
    f.box(13.4, 2.5, 14.4, 8.3, SILVER, 0.2)
    f.box(9.6, 4.6, 12.6, 6.2, SAND, 0.1, "flat", shadow=0)
    f.stroke((17.4, 5.4), (19.4, 2.4), 0.8, "#1c1d26", free=True)
    f.box(1.6, -2.2, 5, 1.6, RUBBER, 0.6)
    f.box(3.6, -3.2, 16, 2.4, REDP, 0.8)
    f.slot(5.2, -1.8, 9.6, -0.8)
    f.disc(12.6, -0.4, 1.6, SILVER)
    f.disc(12.6, -0.4, 1.1, WHITE, shadow=0)
    f.stroke((12.6, -0.4), (13.3, -1.1), 0.25, "#a01c1c")
    grip(f, 16.4, 0.6, 5.6, 2.7, 0.8)
    f.box(15.4, -1.8, 32.4, 0.6, SILVER, 0.4)
    f.box(20, -2.6, 28, 1.2, DARK, 0.6)
    for u in np.arange(20.8, 27.4, 1.5):
        f.slot(u, -1.7, u + 0.7, 0.4)
    f.tube(17, 1.7, 31.6, 1.7, 0.4, COPPER)
    f.box(30.8, -3.1, 36.4, 1.9, DARK, 0.7)
    f.ticks(31.6, 35.4, 1.0, -2.6, 1.4)
    f.box(35.2, -2.4, 37, 1.2, COPPER, 0.3)
    f.light(37.8, -0.5, 0.9, "#ffa030")
    f.scratch(4, -2.8, 15, 2, 5)


REDWOOD = Stuff("#823820", "wood", spread=0.72, gloss=0.9)
AMMO_GREEN = Stuff("#465a2a", "paint", spread=0.72, gloss=0.8)


BLUED = Stuff("#3b404d", gloss=1.2)


def lmg(f):
    """구멍 뚫린 나무 개머리판, 나무 손잡이 둘, 초록 탄통, 길고 가는 총열과 높은 가늠쇠, 양각대. 한 칸이 게임의 한 도트에 가깝다"""
    f.poly([(-1.6, -2.6), (3, -2.5), (10.6, -1.7), (10.6, 1.4), (8.2, 1.9), (7.0, 3.6), (4.6, 4.0), (3.4, 4.0), (-1.6, 5.4)], REDWOOD)
    f.a[f.mask([(0.9, -0.3), (6.4, -0.1), (5.6, 1.9), (0.9, 2.6)])] = False  # 뚫린 구멍
    f.box(-2.4, -2.9, -1.0, 5.7, DARK, 0.3, "flat")
    f.poly([(10.8, 1.4), (13.6, 1.4), (13.1, 7.0), (10.4, 7.0)], REDWOOD, lift=0.3)  # 권총 손잡이
    guard(f, 13.8, 16.0, 1.4, 3.6)
    f.box(17.0, 1.6, 23.4, 9.0, AMMO_GREEN, 0.5, "flat")  # 탄통
    f.box(17.0, 1.6, 23.4, 2.7, DARK, 0.2, "flat")
    f.seam((17.4, 3.6), (23.0, 3.6))
    f.box(19.3, 4.8, 21.1, 7.6, OLIVE, 0.6, "flat")
    f.box(24, -1.4, 42.6, 0.1, BLUED, 0.3)  # 총열
    f.box(24, 0.9, 32.2, 2.0, DARK, 0.3)  # 가스관
    f.box(31.4, -1.6, 33.0, 2.1, DARK, 0.2)
    f.box(42.2, -1.9, 44.6, 0.6, DARK, 0.3)  # 소염기
    f.poly([(39.2, -1.2), (39.7, -5.4), (40.7, -5.4), (41.0, -1.2)], DARK)  # 가늠쇠
    f.stroke((32.2, 1.8), (30.6, 9.0), 0.75, "#2c303c", free=True)  # 양각대
    f.stroke((32.4, 1.8), (34.2, 8.6), 0.75, "#4a5060", free=True)
    f.box(29.2, 8.6, 31.6, 9.8, DARK, 0.2)
    f.box(33.2, 8.2, 35.6, 9.4, GUNMETAL, 0.2)
    f.box(9.8, -2.6, 25.2, 1.9, BLUED, 0.5)  # 몸통
    f.box(11.0, -3.6, 22.6, -1.6, DARK, 0.4)  # 덮개
    f.box(12.6, -4.7, 15.0, -3.4, DARK, 0.2)  # 가늠자
    f.slot(14.2, -0.7, 17.4, 0.2)
    f.stroke((23.6, -2.0), (24.6, -5.4), 0.6, "#2c303c", free=True)  # 운반 손잡이
    f.box(24.0, -6.7, 30.0, -5.0, REDWOOD, 0.7)
    f.screw(11.4, 0.6, 0.4)
    f.screw(23.4, 0.8, 0.4)
    f.scratch(11, -2, 24, 1.4, 5)


def rpg(f, loaded=True):
    f.tube(-14, -1.3, 26, -1.3, 2.2, OLIVE)
    f.poly([(-19.6, -5.0), (-14, -3.4), (-14, 0.8), (-19.6, 2.4)], DARK, "cyl")
    f.box(-19.9, -5.2, -18.8, 2.6, GUNMETAL, 0.2)
    f.box(0.6, -4.2, 9.6, 1.6, WALNUT, 0.9)
    f.box(1.6, -4.3, 2.4, 1.7, SILVER, 0.1)
    f.box(7.8, -4.3, 8.6, 1.7, SILVER, 0.1)
    f.box(25, -4.0, 27.6, 1.4, DARK, 0.4)
    f.box(-10, -3.7, -8.6, 1.1, GUNMETAL, 0.2)
    f.box(-4, -3.2, 0, -2.2, SAND, 0.1, "flat", shadow=0)
    grip(f, 10.4, 0.6, 6.6, 2.8, 0.9, WALNUT)
    guard(f, 13.2, 15.4, 0.8, 3)
    grip(f, 17.2, 0.6, 5.4, 2.4, 0.6)
    f.box(11.4, -7.4, 16.4, -4.6, DARK, 0.4)
    f.box(12.6, -5, 14, -3.2, GUNMETAL, 0.1, "flat")
    f.lens(16.4, -6, 1.1, "#70c8a0", 0.45)
    if loaded:
        f.tube(27, -1.3, 29.4, -1.3, 1.0, SILVER)
        f.poly([(28.6, -2.2), (31.4, -4.6), (34.6, -4.6), (38.6, -1.9), (38.6, -0.7), (34.6, 2.0), (31.4, 2.0), (28.6, -0.4)], OLIVE, "cyl")
        f.box(33.2, -4.7, 34.2, 2.1, SAND, 0.1, "cyl", shadow=0)
        f.tube(38, -1.3, 39.6, -1.3, 0.7, REDP, 0.3)
    f.scratch(-12, -3, 25, 0.4, 8)


def bow(f, loaded=True):
    pts = [(17.5 - 9 * (k / 20) ** 2, k * 1.1) for k in range(-20, 21)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        f.tube(*a, *b, 0.75 + 0.75 * (1 - abs(k - 20) / 20), ASH, shadow=0)
    f.tube(16.9, -3.4, 16.9, 3.4, 1.9, LEATHER)
    f.ticks(15.2, 18.6, 9, -3, 3)
    for v in (-2.4, -1.2, 0, 1.2, 2.4):
        f.stroke((15.1, v), (18.7, v + 0.5), 0.25, "#20140e", 0.6)
    for s in (-1, 1):
        f.tube(8.9, 21.2 * s, 8.3, 22.4 * s, 0.9, BRASS)
        f.tube(14.2, 12 * s, 13.6, 13.2 * s, 1.5, REDP, shadow=0)
    pull = 5 if loaded else 8.5
    for s in (-1, 1):
        f.stroke((8.6, 21.8 * s), (pull, 0), 0.32, "#e8e8f0", free=True)
    if loaded:
        f.tube(pull, 0, 32, 0, 0.4, ASH)
        f.poly([(30.6, -1.7), (35.4, 0), (30.6, 1.7), (31.6, 0)], CHROME)
        for s in (-1, 1):
            f.poly([(pull + 0.4, 0), (pull + 0.8, 1.7 * s), (pull + 4.8, 1.7 * s), (pull + 3.6, 0)], REDP, shadow=0)


def laser(f):
    f.poly([(0, -2.6), (8.4, -3.2), (8.4, 2.6), (3.4, 2.4), (0, 3.4)], WHITE)
    f.box(-0.6, -2.8, 0.8, 3.6, RUBBER, 0.3, "flat")
    f.slot(2.4, -1, 6.4, 0.4, 0.6)
    grip(f, 12.2, 2, 7.6, 2.9, 1.0)
    guard(f, 15, 17.4, 2.4, 4.4)
    f.box(23, -2.2, 36.6, 1.0, GUNMETAL, 0.4)
    f.box(24, -1.2, 35, 0, CYAN, 0.4, wear=0)
    for u in (25.2, 28.2, 31.2, 34.0):
        f.box(u, -4.0, u + 1.5, 2.6, WHITE, 0.4)
    f.box(35.6, -3.6, 38.6, 2.2, DARK, 0.5)
    f.lens(38.4, -0.7, 1.3, "#50d8ff", 0.45)
    f.poly([(7.6, -3.4), (10, -4.8), (22, -4.8), (24.4, -3), (24.4, 1.8), (22, 3), (7.6, 2.8)], WHITE, "cyl")
    f.box(10.4, -2.6, 21.4, 0.6, DARK, 0.8)
    f.box(11, -2.1, 20.8, 0.1, CYAN, 0.7, wear=0)
    f.stroke((11.6, -1.6), (18.6, -1.6), 0.35, "#e8fcff", 0.8)
    f.seam((8.8, -4.2), (8.8, 2.6))
    f.seam((22.6, -4), (22.6, 2.4))
    f.stroke((10, 1.7), (15, 1.7), 0.5, "#e09030")
    f.box(12, -6.2, 18, -4.8, DARK, 0.4)
    f.light(19.6, 1.8, 0.45, "#60e8ff")
    f.screw(9.8, -3.6, 0.35)
    f.screw(21.4, 1.9, 0.35)


def tesla(f):
    f.poly([(0, -2.2), (8.6, -2.6), (8.6, 2.6), (4, 2.8), (0, 3.8)], POLY)
    f.box(-0.6, -2.4, 0.8, 4, RUBBER, 0.3, "flat")
    grip(f, 10.4, 2.6, 8.4, 3, 1.0)
    guard(f, 13.4, 15.6, 3, 5)
    f.tube(19, 0, 35, 0, 1.1, SILVER)
    for u in (20, 23.4, 26.8, 30.2):  # 구리 코일
        f.box(u, -4.4, u + 2.2, 4.4, COPPER, 0.8)
        for k in (0.55, 1.1, 1.65):
            f.stroke((u + k, -4.2), (u + k, 4.2), 0.18, "#3a1808", 0.6)
        f.box(u + 2.2, -3.2, u + 2.8, 3.2, DARK, 0.2)
    f.box(7.6, -4.2, 20.2, 3.2, GUNMETAL, 0.7)
    f.box(9.4, -3.0, 13.4, -0.2, DARK, 0.3, "flat")
    for i in range(3):
        f.box(9.9 + i * 1.1, -2.6, 10.6 + i * 1.1, -0.6, CYAN, 0.1, wear=0, shadow=0)
    f.disc(16.8, -0.6, 2.1, DARK)
    f.lens(16.8, -0.6, 1.4, "#60d0ff")
    f.stroke((8.6, -4.4), (12, -6), 0.55, "#c03828", free=True)
    f.stroke((12, -6), (20.6, -4.6), 0.55, "#c03828", free=True)
    f.stroke((10, 2.2), (18, 2.2), 0.4, "#e0b030")
    f.tube(34.4, 0, 34.8, 0, 2.0, DARK)
    f.light(37, 0, 2.5, "#7ad8ff")
    f.scratch(8, -3.8, 20, 3, 5)


def breaker(f):
    f.poly([(3.4, -1.8), (12, -3.4), (12.6, 2.2), (8, 4.6), (3.4, 5.4)], WALNUT, "cyl")
    f.box(2.8, -2, 4.2, 5.6, RUBBER, 0.3, "flat")
    grip(f, 12.2, 2.6, 8.4, 3.2, 1.2, WALNUT)
    guard(f, 15.6, 18.4, 3, 5.4)
    f.box(20.4, -5.4, 38.4, 1.8, SILVER, 0.7)
    f.stroke((21, -5.4), (38, -5.4), 0.4, "#525a6a", free=True)
    f.box(22.4, 1.4, 33.6, 5.0, WALNUT, 1.0)
    f.ticks(23.6, 32.8, 1.3, 2, 4.4, 0.4)
    f.box(24.8, -5.9, 26, 2.2, DARK, 0.2)
    f.box(32.6, -5.9, 33.8, 2.2, DARK, 0.2)
    f.box(35.8, -6.6, 40.4, 3.0, GUNMETAL, 0.6)
    f.slot(36.8, -5.4, 37.8, 1.4)
    f.slot(38.6, -5.4, 39.6, 1.4)
    f.poly([(10.6, -4.8), (13, -5.4), (22, -5.4), (22, 3.4), (11.6, 3.4)], GUNMETAL, "cyl")
    f.box(13.4, -3.4, 20.2, 0.8, DARK, 1.6)
    f.box(14, -2.9, 19.6, 0.3, BRASS, 1.4)
    f.seam((16.8, -2.6), (16.8, 0))
    f.poly([(10.4, -4.6), (8.8, -7), (10.2, -7.2), (12.6, -5)], SILVER)
    f.screw(12, 1.6, 0.5)
    f.screw(20.8, 2.2, 0.5)
    f.scratch(22, -5, 38, 1.2, 7)


def spear(f, butt=-16, tip=57):
    f.tube(butt, 0, tip - 10, 0, 0.95, ASH)
    f.tube(butt - 0.6, 0, butt + 2.4, 0, 1.15, SILVER)
    for u in np.arange(tip - 34, tip - 22, 1.2):
        f.stroke((u, -1), (u + 0.7, 1), 0.45, "#4a2e1e", 0.8)
    f.poly([(tip - 11.4, -1.0), (tip - 9.4, -3.4), (tip - 5, -2.3), (tip + 0.4, 0), (tip - 5, 2.3), (tip - 9.4, 3.4), (tip - 11.4, 1.0)], CHROME)
    f.flat(f.mask([(tip - 11, 0), (tip, 0), (tip - 5, 2.1), (tip - 9.4, 3.2), (tip - 11, 1)]), "#3c4658", 0.45)
    f.seam((tip - 11, 0), (tip - 1, 0), k=0.45)
    f.box(tip - 14.4, -1.5, tip - 10.8, 1.5, DARK, 0.4)
    f.box(tip - 16.4, -1.9, tip - 14, 1.9, REDP, 0.5)
    for i in range(3):
        f.poly([(tip - 15.6 + i * 0.8, 1.6), (tip - 14.8 + i * 0.8, 1.6), (tip - 16.4 + i * 1.2, 4.6 - i * 0.5)], REDP, shadow=0)
    f.splat(tip - 6.4, 0.6, 1.1)


def hammer(f):
    f.tube(6, 0, 38, 0, 1.25, ASH)
    f.tube(6, 0, 16, 0, 1.55, RUBBER)
    f.box(30.4, -2.2, 34, 2.2, DARK, 0.5)
    f.box(33.2, -9.4, 45, 9.4, GUNMETAL, 0.8, "flat")
    f.seam((36, -8), (36, 8), k=0.4)
    f.seam((42, -8), (42, 8), k=0.4)
    f.box(32.4, -12, 45.8, -7.8, SILVER, 0.9)
    f.box(32.4, 7.8, 45.8, 12, SILVER, 0.9)
    f.screw(39, -4.6, 0.8)
    f.screw(39, 4.6, 0.8)
    f.box(37.2, -2, 41, 2, DARK, 0.4, "flat")
    f.scratch(34, -11, 45, 11, 12)
    f.splat(44, 10, 1.8)


def knife(f):
    f.tube(10.6, 0.2, 18, 0, 1.45, RUBBER)
    f.disc(10.4, 0.2, 1.5, SILVER)
    f.box(17.8, -2.9, 19.4, 2.7, GUNMETAL, 0.5)
    f.poly([(19.2, -1.9), (27, -1.9), (30, -0.8), (31.6, 0.9), (28, 1.7), (19.2, 1.7)], CHROME)
    f.flat(f.mask([(19.4, 0.4), (30.6, 0.4), (31.6, 0.9), (28, 1.7), (19.4, 1.7)]), "#eef4ff", 0.55)
    f.slot(20.4, -1.1, 26, -0.6)
    f.ticks(20, 23.4, 0.7, -2, -1.4, 0.25)
    f.splat(29, 0.6, 0.9)


def bat(f):
    f.tube(9.6, 0, 19, 0, 1.15, RUBBER)
    f.disc(9.4, 0, 1.7, ASH)
    f.tube(18.6, 0, 29, 0, 1.3, ASH, 2.4)
    f.tube(28.6, 0, 40.6, 0, 2.45, ASH, 3.0)
    f.stroke((19.4, -1.4), (19.4, 1.4), 0.5, "#30343e")
    f.flat(f.mask(box=(30.4, -1.2, 36, 0.8), r=0.5), "#3a2416", 0.65)
    f.stroke((31, -0.2), (35.4, -0.2), 0.35, "#d8b070", 0.8)
    f.scratch(28, -2, 41, 2, 6)
    f.splat(39.4, 0.8, 2.0)


def axe(f):
    f.poly([(9, -1.2), (12, -1.3), (28, -1.1), (40, -1.4), (40, 1.4), (28, 1.2), (13, 1.5), (9.4, 3.0), (8.4, 2.4)], ASH, "cyl")
    f.stroke((14, -0.9), (31, -0.8), 0.25, "#f0c890", 0.5)
    f.poly([(33.6, -3.0), (40.8, -3.0), (42.2, 2.4), (43.8, 9.6), (38, 11), (31.8, 9.6), (32.8, 3)], REDP)
    f.poly([(31.9, 8.0), (43.4, 8.0), (44, 10), (38, 11.6), (31.4, 10)], CHROME)
    f.poly([(35, -2.6), (39.4, -2.6), (38.4, -6.4), (37.2, -7.4), (36, -6.4)], SILVER)
    f.box(35.4, -1.6, 39.2, 1.6, DARK, 0.3, "flat")
    f.box(36.2, -1, 38.4, 1, ASH, 0.1, "flat", shadow=0)
    f.scratch(33, 3, 43, 10, 6)
    f.splat(36.4, 9.8, 1.7)


def _blade(f, start, tip, bend, width, mat, edge="#f4f8ff"):
    top, low = [], []
    n = 16
    for i in range(n + 1):
        q = i / n
        u = start + (tip - start) * q
        v = -bend * q * q
        w = width * (1 - max(0, (q - 0.86) / 0.14) ** 1.6)
        top.append((u, v - w * 0.5))
        low.append((u, v + w * 0.5))
    f.poly(top + low[::-1], mat)
    mid = [((a[0] + b[0]) / 2, a[1] * 0.42 + b[1] * 0.58) for a, b in zip(top, low)]
    f.flat(f.mask(mid + low[::-1]), edge, 0.5)
    for i, (a, b) in enumerate(zip(mid, mid[1:])):
        f.stroke((a[0], a[1] + (0.18 if i % 2 else -0.12)), (b[0], b[1] + (-0.12 if i % 2 else 0.18)), 0.2, "#5a6478", 0.6)


def _wrap(f, u0, u1, r, base, cord):
    f.tube(u0, 0, u1, 0, r, base)
    u = u0 + 0.6
    while u < u1 - 1:
        f.stroke((u, -r), (u + 1.5, r), 0.5, cord, 0.9)
        f.stroke((u, r), (u + 1.5, -r), 0.5, cord, 0.7)
        u += 1.8


def katana(f):
    _wrap(f, 8.4, 19.2, 1.3, DARK, "#8a2430")
    f.disc(8.2, 0, 1.4, BRASS)
    _blade(f, 20, 58, 8.8, 2.8, CHROME)
    f.box(20, -1.4, 22.4, 1.3, BRASS, 0.3)
    f.box(18.8, -3.1, 20.4, 3.1, BRASS, 0.7)
    f.slot(19.3, -2.2, 19.9, -1.2)
    f.slot(19.3, 1.2, 19.9, 2.2)
    f.splat(50, -6.6, 0.9)


SAWRED = Stuff("#c83a24", "paint", spread=0.75, gloss=1.2)
CREAM = Stuff("#d8cfb4", "paint", spread=0.6)
RUST = Stuff("#7a4a30", "paint", spread=0.9, gloss=0.5)
OLDIRON = Stuff("#5a5450", spread=0.9, gloss=0.7)


def saw(f):
    """벌목용 전기톱: 빨간 플라스틱 몸통, 가늘고 매끈한 톱날판, 잔 톱니"""
    tip = 54.0
    rim = [(20, -2.7), (tip - 3, -2.7), (tip - 0.8, -1.9), (tip, 0), (tip - 0.8, 1.9), (tip - 3, 2.7), (20, 2.7)]
    f.poly(rim, DARK)
    for u in np.arange(23, tip - 3, 1.9):  # 잔 톱니
        for s in (-1, 1):
            f.poly([(u, 2.5 * s), (u + 1.1, 2.5 * s), (u + (1.0 if s > 0 else 0.1), 3.7 * s)], CHROME, shadow=0)
    f.poly([(20, -1.7), (tip - 3.2, -1.7), (tip - 1.4, 0), (tip - 3.2, 1.7), (20, 1.7)], CHROME)
    f.flat(f.mask([(30, -0.9), (42, -0.9), (42, 0.9), (30, 0.9)]), "#c83a24", 0.85)
    f.slot(45, -0.4, 49, 0.4, 0.4)
    # 뒤 손잡이: 고리 모양
    f.ring(7.6, 1.6, 4.6, 1.5, RUBBER)
    f.poly([(11, -5.6), (22.6, -5.0), (25, -2.6), (25, 4.6), (22, 6.0), (10.4, 5.6), (9, 2.4), (9.4, -3.4)], SAWRED)
    f.poly([(11.6, -5.4), (17.6, -5.2), (16.4, -2.8), (10.4, -3.0)], CREAM, shadow=0)  # 공기 거르개 덮개
    f.disc(15.2, 1.6, 3.1, DARK)
    f.disc(15.2, 1.6, 2.5, CREAM, shadow=0)
    for i in range(5):
        a = i * math.tau / 5
        f.stroke((15.2 + 0.7 * math.cos(a), 1.6 + 0.7 * math.sin(a)), (15.2 + 2.0 * math.cos(a), 1.6 + 2.0 * math.sin(a)), 0.5, "#3a3430")
    f.box(20, -0.4, 24.4, 3.6, DARK, 0.8, "flat")
    f.screw(21.4, 1.6, 0.6)
    f.screw(23.4, 1.6, 0.6)
    # 몸을 감싸는 앞 손잡이와 손 보호대
    f.tube(12.4, -5, 14.2, -9.4, 0.8, RUBBER)
    f.tube(14.2, -9.4, 20, -9.4, 0.9, RUBBER)
    f.tube(20, -9.4, 21.2, -4.8, 0.8, RUBBER)
    f.poly([(22.4, -9.6), (24, -9.2), (24.8, -4.4), (23.0, -4.4)], RUBBER)
    f.splat(40, 1.6, 1.6)
    f.splat(50, -1.6, 1.4, 8)


def shield(f):
    f.box(18.6, -23.4, 24.4, 27.4, GUNMETAL, 1.4, "flat")
    f.box(22.2, -22, 25, 26, SILVER, 1.0, "flat")
    f.box(20.6, -18, 25.4, -8.6, CYAN, 0.5, "flat", wear=0)
    f.stroke((21.2, -10), (24.6, -17), 0.5, "#e8fbff", 0.6)
    f.box(19.6, 2, 25.2, 5, WHITE, 0.2, "flat")
    for v in (-20.6, -5, 23.6):
        f.screw(21, v, 0.6)
    f.scratch(19, -7, 25, 25, 14)


# --- 진화 -------------------------------------------------------------

def pistol2(f):
    for u, v, m in ((4.0, -2.2, DARK), (-0.5, 1.4, CHROME)):  # 비스듬히 겹쳐 든다. holds.gd 의 TWIN 과 같은 자리
        grip(f, 15.2 + u, -0.2 + v, 6.4 + v, 3.2, 0.9, WALNUT)
        f.disc(16.6 + u, 2.6 + v, 0.75, BRASS)
        guard(f, 18.4 + u, 21 + u, 0.2 + v, 2.6 + v)
        f.box(15 + u, -0.8 + v, 25.4 + u, 1 + v, SILVER if m is DARK else DARK, 0.3, "flat")
        f.box(14.6 + u, -3.6 + v, 26 + u, -0.4 + v, m, 0.4)
        f.ticks(15.2 + u, 17.8 + u, 0.62, -3.2 + v, -0.8 + v)
        f.slot(19 + u, -3 + v, 21.8 + u, -1.7 + v)
        f.stroke((22.4 + u, -1.2 + v), (25.4 + u, -1.2 + v), 0.3, "#ffcf5a")
        f.box(25.8 + u, -2.9 + v, 27.4 + u, -1.1 + v, BRASS, 0.3)
        f.box(24.6 + u, -4.2 + v, 25.4 + u, -3.4 + v, DARK, 0.1, "flat")


def smg2(f):
    f.poly([(1, -2.8), (8.6, -3), (8.6, 0.8), (3, 1.2), (1, 4.6)], POLY)
    f.box(0.4, -3, 1.8, 4.8, RUBBER, 0.3, "flat")
    grip(f, 10.2, 1, 7.2, 3, 1.0)
    guard(f, 13, 14.8, 1.4, 3.6)
    f.disc(17, 6, 5.0, GUNMETAL)
    f.disc(17, 6, 3.9, DARK, shadow=0)
    for i in range(10):
        a = i * math.tau / 10
        f.disc(17 + 2.9 * math.cos(a), 6 + 2.9 * math.sin(a), 0.62, BRASS, shadow=0)
    f.disc(17, 6, 1.4, SILVER)
    f.screw(17, 6, 0.5)
    f.tube(24, -1.2, 29.6, -1.2, 2.4, SILVER)
    for u in (24.8, 26.6, 28.4):
        f.slot(u, -2.6, u + 0.8, 0.2, 0.3)
    f.box(7.8, -4.2, 24.6, 1.9, GUNMETAL, 0.6)
    f.box(8.6, -2.2, 24.2, -1.3, REDP, 0.2, wear=0)
    f.slot(13.8, -0.8, 18, 0.6)
    f.rail(9.6, 21, -5, 0.9)
    f.box(11.2, -7.4, 15.8, -5.4, DARK, 0.6)
    f.lens(15.8, -6.4, 0.9, "#ff5040", 0.5)
    f.screw(9.4, 0.6, 0.42)
    f.screw(22.8, 0.6, 0.42)


def shotgun2(f):
    f.poly([(0, -1.6), (8.6, -2.8), (10.6, 2), (7, 3.2), (0.4, 5.2)], POLY)
    f.box(-0.8, -1.8, 0.8, 5.4, RUBBER, 0.3, "flat")
    for i in range(4):  # 개머리판에 꽂은 탄
        f.tube(2.4 + i * 1.6, -1, 2.4 + i * 1.6, 2, 0.62, REDP)
        f.tube(2.4 + i * 1.6, 1.8, 2.4 + i * 1.6, 2.6, 0.65, BRASS, shadow=0)
    grip(f, 9.4, 1.2, 6.2, 3.1, 1.4)
    guard(f, 12.4, 15.2, 2, 4)
    f.box(16.4, -0.6, 40, 2, GUNMETAL, 0.4)
    f.box(16.4, -3.7, 41, -0.8, SILVER, 0.4)
    f.box(18.4, -4.4, 37.4, -3.4, DARK, 0.2)
    for u in np.arange(19.4, 36.4, 2.0):
        f.slot(u, -4.2, u + 1.0, -3.6, 0.2)
    f.box(38, -4.6, 43, 2.8, DARK, 0.6)
    for v in (-3.4, -1.4, 0.6):
        f.slot(39.2, v, 41.8, v + 0.9)
    f.box(18.6, 0.4, 30.6, 4.4, REDP, 0.9)
    f.ticks(19.8, 29.6, 1.3, 1, 4, 0.45)
    f.box(7.8, -3.7, 18, 2.6, GUNMETAL, 0.6)
    f.slot(11, -2.4, 15.6, -0.6)
    f.box(11.5, -2.2, 14.9, -0.8, BRASS, 0.4, shadow=0)
    f.box(9.4, -5, 15.4, -3.6, BRASS, 0.3)
    f.screw(9.2, 1.4, 0.45)
    f.screw(16.8, 1.4, 0.45)
    f.scratch(17, -3.5, 40, 1.8, 7)


def rifle2(f):
    f.poly([(0, -2.6), (7.6, -2.8), (7.6, 1.4), (4, 1.8), (1, 4.4), (0, 4.4)], POLY)
    f.box(-0.8, -2.8, 0.6, 4.6, RUBBER, 0.3, "flat")
    f.box(2.4, -3.4, 6.8, -2.2, RUBBER, 0.4)
    grip(f, 9, 1.2, 7, 2.9, 1.2)
    guard(f, 11.8, 13.6, 1.6, 3.8)
    f.poly([(14.2, 1.4), (18, 1.4), (19.4, 6), (20, 10.8), (16.4, 11.2), (15.6, 6.4)], SAND)
    f.ticks(15.4, 18, 1.0, 2.8, 10, 0.3, 1.6)
    f.box(29.6, -1.9, 40, 0.1, SILVER, 0.3)
    f.box(36.8, -2.7, 40.8, 0.9, DARK, 0.4)
    f.slot(37.8, -2, 38.5, 0.2)
    f.slot(39.2, -2, 39.9, 0.2)
    f.tube(22.6, 3.8, 32, 3.8, 1.9, GUNMETAL)
    f.box(23.4, 1.8, 24.6, 5.8, DARK, 0.2)
    f.box(29.8, 1.6, 32.4, 6, DARK, 0.4)
    f.tube(32.4, 3.8, 33, 3.8, 1.1, BRASS)
    f.box(20.6, -3.2, 31.4, 1.8, OLIVE, 0.5)
    for u in (22.2, 24.8, 27.4):
        f.slot(u, -1.2, u + 1.6, 0.2)
    f.box(6.8, -3.2, 21.6, 2.2, GUNMETAL, 0.4)
    f.rail(8, 30, -4, 0.9)
    f.slot(14, -1.8, 18.2, -0.6)
    f.box(9.6, -7.4, 18.6, -4.8, DARK, 0.8)
    f.box(12.6, -8.2, 14.6, -7, GUNMETAL, 0.2)
    f.lens(18.6, -6.1, 1.2, "#ff5a40", 0.45)
    f.screw(8.8, 0.4, 0.42)
    f.scratch(8, -2.8, 21, 1.8, 6)


def flame2(f):
    for v in (4.6, 8.0):  # 백린 통 두 개
        f.tube(6, v, 17.4, v, 1.75, CHROME)
        f.box(9.4, v - 1.6, 14, v + 1.6, CYAN, 0.2, wear=0, shadow=0)
    f.box(7.2, 2.8, 8.4, 9.9, DARK, 0.3)
    f.box(15, 2.8, 16.2, 9.9, DARK, 0.3)
    f.stroke((18.6, 5.4), (21, 1.6), 0.9, "#22242e", free=True)
    f.box(0.6, -2.6, 4.4, 2, RUBBER, 0.6)
    f.box(2.6, -3.8, 17, 2.8, GUNMETAL, 0.8)
    f.box(4.4, -2.2, 11.4, -0.6, CYAN, 0.6, wear=0)
    f.disc(14.2, -0.6, 1.8, SILVER)
    f.disc(14.2, -0.6, 1.2, WHITE, shadow=0)
    f.stroke((14.2, -0.6), (15, -1.4), 0.28, "#1c50a0")
    grip(f, 16.8, 0.8, 6.2, 2.8, 0.8)
    f.box(16, -2.2, 37, 0.8, CHROME, 0.4)
    f.box(21, -3, 32, 1.6, DARK, 0.7)
    for u in np.arange(22, 31, 1.7):
        f.slot(u, -2, u + 0.8, 0.6)
    f.tube(18, 2.1, 36, 2.1, 0.45, COPPER)
    f.box(34.6, -4.2, 41, 2.8, DARK, 0.8)
    f.ticks(35.6, 40, 1.1, -3.6, 2.2)
    f.box(39.8, -3.2, 42, 1.8, CHROME, 0.4)
    f.light(43, -0.7, 1.4, "#58b0ff")


def sniper2(f):
    f.poly([(-2, -2.2), (9.6, -2.4), (9.6, 1.8), (5, 2.2), (2, 5), (-2, 5)], GUNMETAL)
    f.box(-3, -2.4, -1.2, 5.2, RUBBER, 0.4, "flat")
    f.box(1, -3.6, 7.6, -1.8, SAND, 0.6)
    f.slot(2, 0, 6, 1.2, 0.5)
    grip(f, 13.6, 1.6, 8, 3.1, 1.2)
    guard(f, 11, 13.6, 2, 4.2)
    f.box(18.2, 1.8, 23.4, 7.6, DARK, 0.5, "flat")
    f.ticks(19, 22.8, 1.1, 2.6, 7)
    f.box(26, -2.2, 47, 0.8, SILVER, 0.4)
    f.ticks(28, 42, 1.6, -1.9, 0.5, 0.35)
    f.box(44.6, -4, 50.4, 2.8, DARK, 0.6)
    f.slot(45.8, -3, 46.8, 1.8)
    f.slot(48, -3, 49, 1.8)
    f.box(8.6, -3.2, 28, 2.6, SAND, 0.6)
    f.seam((19.6, -2.8), (19.6, 2.4))
    f.slot(13, -2, 17.6, -0.7)
    f.box(14, -1.9, 16.9, -0.8, BRASS, 0.3, shadow=0)
    f.tube(18.6, -1.6, 20.4, 2.2, 0.5, SILVER)
    f.disc(20.7, 2.6, 1.0, DARK)
    f.rail(9.4, 27, -4, 0.9)
    f.box(7.6, -8.4, 13, -5, DARK, 0.7)
    f.box(12.4, -7.8, 19, -5.6, GUNMETAL, 0.4)
    f.box(18.4, -9, 24.2, -4.6, DARK, 0.7)
    f.box(14.4, -9.4, 16.8, -7.4, GUNMETAL, 0.3)
    f.lens(24.2, -6.8, 1.9, "#58d0ff", 0.4)
    for u, q in ((32, 30.6), (34.6, 36.4)):
        f.stroke((u, 0.8), (q, 8.6), 0.8, "#3c414e", free=True)
        f.box(q - 0.8, 8, q + 0.8, 9.2, RUBBER, 0.3)
    f.scratch(9, -2.8, 45, 1.8, 9)


def rpg2(f, loaded=True):
    grey = Stuff("#5e6758", "paint", spread=0.7)
    grip(f, 9.2, 2.4, 8.6, 2.9, 0.9)
    guard(f, 12, 14.4, 2.8, 4.8)
    grip(f, 17.2, 2.4, 7.8, 2.6, 0.5)
    f.box(-15.4, -7.4, 28, 2.8, grey, 0.7, "flat")
    f.box(-15, -6.9, 27.4, -3, grey, 0.7)
    f.box(-15, -1.6, 27.4, 2.3, grey, 0.7)
    for u in (-10, 0, 22):
        f.box(u, -7.7, u + 1.6, 3.1, DARK, 0.2)
        f.screw(u + 0.8, -2.3, 0.4)
    f.box(-18.4, -8.2, -13.4, 3.6, DARK, 0.7, "flat")
    f.box(25.8, -8.2, 30.2, 3.6, DARK, 0.7, "flat")
    for i in range(5):
        f.flat(f.mask([(-8 + i * 1.5, -2), (-7.2 + i * 1.5, -2), (-6.4 + i * 1.5, -0.2), (-7.2 + i * 1.5, -0.2)]), "#e0b030")
    f.box(4.6, -11.4, 9.6, -7.2, DARK, 0.5, "flat")
    f.box(8, -13.4, 20.6, -7, GUNMETAL, 0.8, "flat")
    f.box(9.6, -12.2, 15.8, -9, DARK, 0.3, "flat")
    f.stroke((10.4, -10.6), (15, -10.6), 0.3, "#40ff90")
    f.stroke((12.7, -11.8), (12.7, -9.4), 0.3, "#40ff90")
    f.lens(20.6, -10.2, 2.1, "#50c8ff", 0.4)
    f.light(17.8, -11.8, 0.5, "#ff5040")
    for v, tip in ((-4.9, REDP), (0.4, CYAN)):
        if loaded:
            f.tube(29.6, v, 34, v, 1.5, WHITE)
            f.tube(34, v, 36.6, v, 1.4, tip, 0.4, wear=0)
        else:
            f.disc(29.2, v, 1.6, DARK)
            f.flat(np.hypot(f.uu - 29.3, f.vv - v) < 1.2, "#06070b")
    f.scratch(-14, -7, 26, 2.4, 10)


def bow2(f, loaded=True):
    """도르래 활에 탄두를 끼운 화살"""
    for s in (-1, 1):
        pts = [(20.4 - 12.4 * (k / 14) ** 1.6, 9.6 + 15.4 * k / 14) for k in range(15)]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            f.tube(a[0], a[1] * s, b[0], b[1] * s, 0.8, REDP if k in (6, 7) else GUNMETAL, shadow=0)
        f.poly([(17.2, 2.4 * s), (19.8, 2.4 * s), (22.0, 6 * s), (21.6, 11.4 * s), (19.4, 11.4 * s), (19.6, 6 * s)], OLIVE)
        f.screw(20.4, 10.2 * s, 0.6)
        f.disc(8, 25 * s, 2.5, SILVER)
        f.disc(8, 25 * s, 1.4, DARK, shadow=0)
        f.disc(8, 25 * s, 0.6, REDP, shadow=0)
    f.stroke((9.6, -23.4), (9.6, 23.4), 0.25, "#6a7484", free=True)
    f.box(22.4, -9.4, 24.6, -7, DARK, 0.2, "flat")
    f.lens(23.6, -8.2, 0.8, "#ff5038")
    f.tube(18.4, -3.4, 18.4, 3.4, 1.6, RUBBER)
    pull = 5 if loaded else 5.6
    for s in (-1, 1):
        f.stroke((6, 25.4 * s), (pull, 0), 0.35, "#e8e8f0", free=True)
    if loaded:
        f.tube(pull, 0, 30, 0, 0.42, ASH)
        f.poly([(28.6, -0.9), (29.6, -1.8), (33, -1.8), (35, -0.8), (36, 0), (35, 0.8), (33, 1.8), (29.6, 1.8), (28.6, 0.9)], SILVER, "cyl")
        f.box(30.6, -1.8, 31.8, 1.8, REDP, 0.1, "cyl", shadow=0)
        f.tube(35, 0, 36.4, 0, 0.5, BRASS, shadow=0)
        for s in (-1, 1):
            f.poly([(pull + 0.4, 0), (pull + 0.8, 1.7 * s), (pull + 4.8, 1.7 * s), (pull + 3.6, 0)], REDP, shadow=0)


def lmg2(f, turn=0.0, belt=True):
    """개머리판 없이 두 손으로 밑에서 받쳐 드는 여섯 총열. turn은 총열이 돈 정도(0~1에 한 칸).
    게임 안에서는 등에 멘 탄약통까지 이어지는 탄띠를 따로 그리므로 belt를 뺀다"""
    if belt:
        pts = [(11, 5), (10.6, 10), (8, 14.4), (3, 16.6), (-3, 16), (-9, 13.4)]
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            far = math.hypot(u1 - u0, v1 - v0)
            n = max(1, round(far / 1.3))
            nu, nv = -(v1 - v0) / far, (u1 - u0) / far
            for i in range(n):
                u, v = u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * i / n
                f.tube(u - nu * 1.9, v - nv * 1.9, u + nu * 1.5, v + nv * 1.5, 0.5, BRASS, shadow=0.3)
                f.tube(u + nu * 1.5, v + nv * 1.5, u + nu * 2.5, v + nv * 2.5, 0.4, COPPER, 0.12, shadow=0)
    # 총열 묶음은 몸통과 같은 축, 같은 굵기로 돈다
    rods = []
    for i in range(6):
        w = (i + turn) * math.pi / 3
        rods.append((math.cos(w), 4.5 * math.sin(w)))
    f.box(24, -1.4, 56, 1.4, DARK, 0.3)
    for deep, v in sorted(rods):
        f.box(24, v - 1.0, 58, v + 1.0, SILVER if deep > 0.1 else GUNMETAL if deep > -0.6 else DARK, 0.35, shadow=0.8)
    for u, w in ((39, 2.0), (52.6, 2.8)):
        f.box(u, -6.0, u + w, 6.0, DARK, 0.8)
        for deep, v in rods:
            if deep > 0.1:
                f.screw(u + w / 2, v, 0.45)
    for deep, v in rods:
        f.flat(f.mask(box=(57.2, v - 0.55, 58.2, v + 0.55), r=0.2), "#05060a")
    # 손잡이 둘: 뒤는 몸통 뒤로 빠진 삽자루 손잡이와 방아쇠, 앞은 위에 달린 운반 손잡이
    f.tube(1, -3.4, -5, -3.4, 0.9, GUNMETAL)
    f.tube(1, 5.2, -5, 5.2, 0.9, GUNMETAL)
    f.box(-6.8, -4.6, -3.6, 6.4, RUBBER, 1.2)
    f.box(-3.2, -1.4, -1.6, 1.2, REDP, 0.3, "flat")
    f.poly([(7, -5.6), (9, -5.6), (9.6, -11.2), (7.8, -11.2)], GUNMETAL)
    f.poly([(16.4, -5.6), (18.4, -5.6), (17.6, -11.2), (15.8, -11.2)], GUNMETAL)
    f.box(7, -13, 18.4, -10, RUBBER, 1.2)
    # 총열을 물고 도는 이음매: 몸통, 고정 고리, 도는 원판이 한 축으로 이어진다
    f.box(25.6, -5.6, 28.4, 5.6, DARK, 0.5)
    f.box(23.4, -6.4, 26, 6.4, SILVER, 0.6)
    for deep, v in rods:
        if deep > 0.1:
            f.screw(24.7, v, 0.5)
    f.box(12, -6.4, 23.6, 6.4, GUNMETAL, 0.8)
    f.ticks(19.4, 22.8, 1.1, -5, 5, 0.4)
    f.box(0.4, -5.8, 13.4, 5.8, DARK, 2.2)
    f.ticks(2.8, 9.6, 1.3, -4.4, 0.4, 0.5)
    f.box(11.6, -6.6, 13.6, 6.6, SILVER, 0.5)
    for v in (-4.8, 0, 4.8):
        f.screw(12.6, v, 0.55)
    # 급탄구와 배출구
    f.box(8, 1.8, 14.2, 7.2, GUNMETAL, 0.7, "flat")
    f.slot(9, 3.4, 13.2, 5.4)
    f.box(15, -2.6, 19, 1.4, DARK, 0.4, "flat")
    f.slot(15.6, -1.8, 18.4, 0.5)
    f.stroke((14.2, -4.4), (18.8, -4.4), 0.7, "#e0a828")
    # 배터리와 전선
    f.box(1, -8, 5.8, -5.4, OLIVE, 0.6, "flat")
    f.light(4.6, -6.8, 0.55, "#ff5030")
    f.scratch(4, -5, 56, 4, 12)


def laser2(f):
    f.poly([(-1, -3.4), (8.6, -4.2), (8.6, 3.6), (3, 3.2), (-1, 4.4)], POLY)
    f.box(-1.8, -3.6, 0.2, 4.6, RUBBER, 0.4, "flat")
    grip(f, 12, 3.4, 9.2, 3, 1.0)
    guard(f, 15, 17.4, 3.8, 5.8)
    f.box(23, -1.9, 41, 0.5, VIOLET, 0.8, wear=0)
    f.stroke((24, -0.7), (40.6, -0.7), 0.7, "#f8f0ff")
    f.poly([(22, -6.4), (40, -6.4), (43.4, -4.4), (43.4, -2.4), (22, -2.6)], WHITE, "cyl")
    f.poly([(22, 1.2), (43.4, 1.0), (43.4, 3.2), (40, 5), (22, 5)], WHITE, "cyl")
    for u in (26, 31, 36):
        f.slot(u, -5.6, u + 3, -4.6)
        f.slot(u, 3, u + 3, 4)
        f.tube(u + 1.5, -2.8, u + 1.5, 1.4, 0.4, SILVER)
    f.poly([(7.8, -4.4), (10.4, -6.4), (22, -6.4), (24.4, -4.6), (24.4, 3.2), (22, 4.6), (7.8, 4)], GUNMETAL, "cyl")
    f.disc(16.4, -0.8, 4.0, DARK)
    f.lens(16.4, -0.8, 3.0, "#a060ff")
    for i in range(6):
        a = i * math.tau / 6 + 0.3
        f.screw(16.4 + 3.5 * math.cos(a), -0.8 + 3.5 * math.sin(a), 0.3)
    f.box(9.4, -7.8, 15.4, -6.2, DARK, 0.4)
    f.stroke((21.4, -4.4), (21.4, 2.6), 0.6, "#c890ff")
    f.light(43.6, -0.7, 1.1, "#b070ff")


def tesla2(f):
    f.poly([(-1, -2.8), (8.6, -3.4), (8.6, 3), (3.6, 3.2), (-1, 4.4)], POLY)
    f.box(-1.8, -3, 0, 4.6, RUBBER, 0.4, "flat")
    grip(f, 10.2, 3.2, 9.2, 3.2, 1.0)
    guard(f, 13.4, 15.8, 3.6, 5.6)
    f.tube(20, 0, 40, 0, 1.3, CHROME)
    for u, s in ((21, 6.8), (25.2, 6.2), (29.4, 5.6), (33.6, 5.0)):
        f.box(u, -s, u + 2.7, s, COPPER, 1.0)
        for k in (0.65, 1.35, 2.05):
            f.stroke((u + k, -s + 0.3), (u + k, s - 0.3), 0.2, "#3a1808", 0.6)
        f.box(u + 2.8, -s * 0.7, u + 3.5, s * 0.7, DARK, 0.3)
    f.box(7.6, -5.2, 21.2, 4, GUNMETAL, 0.8)
    f.box(9, -3.8, 19.6, 0.8, DARK, 0.6, "flat")
    f.box(9.6, -3.2, 19, 0.2, CYAN, 0.6, wear=0)
    f.stroke((10, -1.4), (12.6, -2.2), 0.35, "#f0ffff")
    f.stroke((12.6, -2.2), (14.4, -0.8), 0.35, "#f0ffff")
    f.stroke((14.4, -0.8), (18.4, -1.8), 0.35, "#f0ffff")
    f.stroke((9, 2.4), (19, 2.4), 0.6, "#e0b030")
    f.tube(37.6, 0, 39.4, 0, 2.4, DARK)
    for s in (-1, 1):  # 두 갈래 전극
        f.tube(38.6, 2.2 * s, 41.6, 5.2 * s, 0.8, SILVER)
        f.tube(41.6, 5.2 * s, 45, 4.0 * s, 0.75, SILVER, 0.4)
        f.light(45.4, 3.9 * s, 0.8, "#a0ecff")
    f.light(42.4, 0, 2.0, "#6ad0ff")


def breaker2(f):
    f.poly([(1.6, -2.4), (12, -4.6), (12.6, 3), (7, 5), (1.6, 6)], POLY)
    f.box(0.8, -2.6, 2.6, 6.2, RUBBER, 0.4, "flat")
    grip(f, 12, 3.8, 9.8, 3.4, 1.2)
    guard(f, 15.4, 18.6, 4.4, 6.8)
    f.box(22, -7.8, 43, 3.6, GUNMETAL, 0.8)
    f.box(23.6, -5.6, 41, -3.6, DARK, 0.7, "flat")
    f.box(24, -5.3, 40.6, -3.9, EMBER, 0.6, wear=0)
    f.stroke((25, -4.6), (39.6, -4.6), 0.3, "#fff0b0")
    f.box(24, 2.8, 36, 7.0, REDP, 1.0)
    f.ticks(25.4, 35, 1.4, 3.6, 6.4, 0.5)
    for u in (22.8, 31.2, 38.6):
        f.box(u, -8.4, u + 1.8, 4.2, DARK, 0.3)
    f.box(40.6, -9.2, 47.6, 5.0, DARK, 1.0)
    f.box(43.4, -9.6, 45.2, 5.4, REDP, 0.4)
    f.slot(41.6, -7.4, 42.6, 3.2)
    f.slot(46, -7.4, 47, 3.2)
    f.poly([(10.6, -5.8), (13, -7), (24, -7), (24, 5.2), (11.6, 5.2)], GUNMETAL, "cyl")
    f.disc(17.4, -0.8, 4.4, DARK)
    f.disc(17.4, -0.8, 3.7, SILVER, shadow=0)
    for i in range(5):
        a = i * math.tau / 5 - 0.6
        f.disc(17.4 + 2.2 * math.cos(a), -0.8 + 2.2 * math.sin(a), 0.95, BRASS)
    f.screw(17.4, -0.8, 0.6)
    f.poly([(10.4, -5.6), (8.4, -8.6), (10, -8.8), (12.8, -6)], SILVER)
    f.screw(12.6, 3.4, 0.5)
    f.screw(22.4, 3.4, 0.5)
    f.scratch(23, -7.4, 42, 3, 8)


def spear2(f, butt=-16, tip=57):
    f.tube(butt, 0, tip - 9, 0, 1.15, NIGHT)
    f.tube(butt - 1, 0, butt + 3, 0, 1.4, BRASS)
    for u in np.arange(-3, 14, 1.5):
        f.stroke((u, -1.2), (u + 0.8, 1.2), 0.5, "#8a2430", 0.9)
    f.poly([(tip - 11, 0.6), (tip - 7, 5.6), (tip - 6.4, 12), (tip - 10, 14.4), (tip - 15, 15), (tip - 20, 13.4), (tip - 22.6, 11), (tip - 19, 5.4), (tip - 19, 0.6)], CHROME)
    f.flat(f.mask([(tip - 6.4, 12), (tip - 10, 14.4), (tip - 15, 15), (tip - 20, 13.4), (tip - 22.6, 11), (tip - 20, 11), (tip - 14.6, 12.4), (tip - 9.6, 11.6)]), "#f6faff", 0.7)
    f.poly([(tip - 18, -0.6), (tip - 11, -0.6), (tip - 14, -4), (tip - 18.6, -9.6), (tip - 17.6, -4)], SILVER)
    f.poly([(tip - 9.6, -1.6), (tip - 7, -2.8), (tip + 2.2, 0), (tip - 7, 2.8), (tip - 9.6, 1.6)], CHROME)
    f.flat(f.mask([(tip - 9, 0), (tip + 2.2, 0), (tip - 7, 2.6), (tip - 9, 1.5)]), "#4a5468", 0.45)
    f.box(tip - 20.4, -2.1, tip - 9, 2.1, DARK, 0.5)
    f.box(tip - 19.4, -2.3, tip - 18, 2.3, BRASS, 0.3)
    f.box(tip - 11.4, -2.3, tip - 10, 2.3, BRASS, 0.3)
    f.screw(tip - 14.8, 0, 0.7)
    f.splat(tip - 13, 13, 1.7)


def knife2(f):
    f.tube(13.6, 0, 19.6, -0.8, 1.75, RUBBER)
    for u in (15, 16.6, 18.2):
        f.stroke((u, -1.8), (u + 0.5, 1.6), 0.35, "#b83040", 0.9)
    f.ring(11.6, 0.8, 3.3, 1.2, SILVER)
    out = [(19, -3.4), (24, -5.0), (29, -4.0), (33, -0.8), (35.2, 5.6)]
    back = [(31, 1.8), (27, -0.2), (23, -0.6), (19, 0.9)]
    f.poly(out + back, CHROME)
    f.flat(f.mask([(35.2, 5.6), (31, 1.8), (27, -0.2), (23, -0.6), (19, 0.9), (19, -0.4), (23.4, -1.8), (28, -1.4), (32, 0.8)]), "#f8fcff", 0.6)
    f.box(18.4, -3.6, 20, 1.6, DARK, 0.4)
    f.disc(23.4, -2.9, 0.6, DARK, shadow=0)
    f.disc(25.8, -2.9, 0.5, DARK, shadow=0)
    f.splat(33.4, 2.4, 1.0)


def bat2(f):
    f.tube(9.6, 0, 19, 0, 1.25, LEATHER)
    for u in np.arange(10.4, 18.6, 1.3):
        f.stroke((u, -1.2), (u + 0.8, 1.2), 0.35, "#b03038", 0.9)
    f.disc(9.4, 0, 1.9, ASH)
    f.tube(18.6, 0, 28, 0, 1.4, WALNUT, 2.8)
    f.tube(27.6, 0, 40, 0, 2.9, WALNUT, 3.3)
    for u in np.arange(23.6, 40, 2.6):  # 감은 철조망
        f.stroke((u, -3.6), (u + 2.2, 3.6), 0.5, "#6a7282", free=True)
        f.stroke((u + 0.1, -3.5), (u + 2.0, 2.6), 0.2, "#e4ecf8", 0.8)
        for s, q in ((-1, u), (1, u + 2.2)):
            f.stroke((q - 0.8, 3.0 * s), (q + 0.9, 5.2 * s), 0.35, "#c4ccdc", free=True)
            f.stroke((q + 0.8, 3.0 * s), (q - 0.7, 5.0 * s), 0.35, "#98a0b0", free=True)
    for u, v in ((30, -4.6), (36, 4.4), (41, -1.4), (41.2, 1.6)):
        f.tube(u, v * 0.6, u + (2.2 if abs(v) < 2 else 0), v * 1.1, 0.4, CHROME, 0.1)
    f.splat(38, 0.6, 2.3)
    f.splat(31, -1.4, 1.3, 9)


def katana2(f):
    _wrap(f, 7.4, 19.2, 1.4, NIGHT, "#c8a050")
    f.disc(7.2, 0, 1.6, NIGHT)
    _blade(f, 20, 61, 12.0, 3.2, Stuff("#17151c", spread=1.0, gloss=0.8), "#0b0a10")
    n = 20
    for i in range(n):  # 검은 칼날에 흰 날 끝
        q, w = i / n, (i + 1) / n
        a, b = (20 + 41 * q, -12.0 * q * q + 1.3), (20 + 41 * w, -12.0 * w * w + 1.3 * (1 if w < 0.92 else 0.3))
        f.stroke(a, b, 0.8, "#f4f2f8")
    f.box(20, -1.6, 22.6, 1.5, BRASS, 0.3)
    f.box(18.6, -3.5, 20.5, 3.5, NIGHT, 0.6)
    f.box(18.6, -3.7, 20.5, -2.5, BRASS, 0.4, shadow=0)
    f.box(18.6, 2.5, 20.5, 3.7, BRASS, 0.4, shadow=0)


def saw2(f):
    """대형 전기톱: 녹슨 철판을 덧댄 몸통, 드러난 엔진과 굵은 배기관, 넓은 톱날판과 갈고리 톱니"""
    tip = 62.0
    for u in np.arange(26, tip - 3, 4.6):  # 앞으로 휜 갈고리 톱니
        f.poly([(u, -4.4), (u + 3.2, -4.4), (u + 4.6, -8.2), (u + 1.6, -6.6)], CHROME)
        f.poly([(u + 1.2, 4.4), (u + 4.4, 4.4), (u + 0.4, 8.2), (u, 6.4)], CHROME)
    f.poly([(tip - 2.4, -3.6), (tip + 3.2, -3.4), (tip + 1, -0.4), (tip + 2.8, 1.8), (tip - 1.4, 3.8)], CHROME)
    f.poly([(20, -5.2), (tip - 4, -5.2), (tip - 0.8, -3.2), (tip, 0), (tip - 0.8, 3.2), (tip - 4, 5.2), (20, 5.2)], OLDIRON)
    f.poly([(20, -3.6), (tip - 5, -3.6), (tip - 2.4, 0), (tip - 5, 3.6), (20, 3.6)], RUST)
    f.box(30, -2.2, 38, 2.4, OLDIRON, 0.3, "flat")  # 덧대고 못 박은 철판
    f.box(43, -3.0, 50, 1.4, SILVER, 0.3, "flat")
    for q in ((31, -1.2), (37, -1.2), (31, 1.4), (37, 1.4), (44, -2), (49, -2), (49, 0.4)):
        f.screw(*q, 0.55)
    # 뒤 손잡이와 연료통
    f.box(3.4, -1.6, 8.6, 1.4, RUBBER, 1.0)
    f.box(3.4, -1.6, 5.8, 7.4, RUBBER, 1.0)
    f.box(6.6, 2.6, 24, 8.4, RUST, 1.4)
    f.flat(f.mask([(8, 4.4), (15, 4.4), (15, 5.8), (8, 5.8)]), "#d0a030", 0.85)
    f.box(8, -4.4, 25, 4.4, OLDIRON, 0.8)
    # 식힘판이 드러난 엔진
    f.box(11, -9.4, 18.4, -2.4, DARK, 0.5)
    for v in np.arange(-9.2, -2.6, 1.7):
        f.box(10.2, v, 19.2, v + 0.8, SILVER, 0.2, "flat")
    for i, (u, v) in enumerate(((9.6, -11.6), (6.8, -10.4))):  # 뒤로 꺾인 배기관
        f.tube(11.4, -4.4 + i * 2.4, u - 1, -5 + i * 2.6, 1.1, COPPER)
        f.tube(u - 1, -5 + i * 2.6, u - 3.2, v, 1.2, COPPER)
        f.disc(u - 3.3, v, 1.0, DARK, shadow=0)
    f.disc(20.6, 0.6, 3.4, DARK)
    f.disc(20.6, 0.6, 2.4, BRASS, shadow=0)
    f.screw(20.6, 0.6, 0.8)
    f.tube(18.6, -7.4, 20, -12, 0.9, OLDIRON)
    f.tube(20, -12, 25, -12, 1.0, RUBBER)
    f.tube(25, -12, 25.6, -4.6, 0.9, OLDIRON)
    f.splat(46, 3.6, 2.8)
    f.splat(56, -2.6, 2.4, 8)
    f.splat(28, 2, 1.6, 6)


def _hexes(f, u0, u1, v0, v1, step=3.2):
    m = np.zeros_like(f.a)
    for j, v in enumerate(np.arange(v0, v1, step * 0.86)):
        for u in np.arange(u0 + (step / 2 if j % 2 else 0), u1, step):
            d = np.maximum(np.abs(f.uu - u), np.abs(f.uu - u) * 0.5 + np.abs(f.vv - v) * 0.866)
            m |= (d < step * 0.52) & (d > step * 0.4)
    f.flat(m & (f.uu > u0) & (f.uu < u1) & (f.vv > v0) & (f.vv < v1), "#d8faff", 0.6)


def shield2(f):
    f.box(20.2, -21, 24.8, 25, CYAN, 1.0, "flat", wear=0)
    _hexes(f, 20.4, 24.8, -20, 24)
    f.box(18, -25, 25.6, -19.4, GUNMETAL, 1.1, "flat")
    f.box(18, 23.4, 25.6, 29, GUNMETAL, 1.1, "flat")
    f.box(18, -20, 20.4, 24, DARK, 0.6, "flat")
    for v in (-22, 26.4):
        f.light(22.6, v, 0.8, "#80ecff")
    f.box(17, -4, 19.4, 8, RUBBER, 0.8)


YELLOW = Stuff("#c89a26", "paint", spread=0.65)
TAPE = Stuff("#4a4c52", "cloth", spread=0.7, gloss=0.4)


def _tape(f, u0, u1, r, mat=TAPE):
    f.tube(u0, 0, u1, 0, r, mat)
    for u in np.arange(u0 + 0.8, u1, 1.7):
        f.stroke((u, -r), (u + 0.9, r), 0.25, "#15161c", 0.7)


def hammer2(f):
    """공사장 유압 장비를 떼어 만든 망치: 닳은 강철 머리, 뒤에 유압 실린더와 호스, 경고 줄무늬"""
    f.tube(4, 0, 40, 0, 1.5, GUNMETAL)
    _tape(f, 6, 18, 1.9)
    _tape(f, 24, 28, 1.8, Stuff("#8a2a24", "cloth", spread=0.65))
    f.disc(4, 0, 2.1, DARK)
    # 호스: 자루를 따라 머리로 들어간다
    for a, b in zip([(18, 2.4), (23, 3.6), (28, 3.4), (31, 5)], [(23, 3.6), (28, 3.4), (31, 5), (33, 8)]):
        f.tube(*a, *b, 0.75, RUBBER, shadow=0.3)
    f.box(17, 1.0, 19.4, 3.4, BRASS, 0.3)
    f.box(30.4, -3, 34, 3, DARK, 0.5)
    # 위쪽: 압력 실린더 (치는 순간 눌린다)
    f.box(35.4, -17.4, 43.6, -13, CHROME, 0.5, "flat")
    f.tube(39.5, -15.6, 39.5, -8, 1.5, CHROME)
    f.box(33.6, -19.6, 45.4, -16, DARK, 0.8, "flat")
    for u in (34.8, 44.2):
        f.tube(u, -17, u, -7, 0.8, SILVER)
    # 몸통: 노란 장비 칸
    f.box(32, -10, 47, 4, YELLOW, 0.9, "flat")
    for i in range(6):
        u = 31 + i * 3.6
        f.flat(f.mask([(u, 3.6), (u + 1.8, 3.6), (u + 4.4, -0.4), (u + 2.6, -0.4)]) & f.mask(box=(32.4, -0.4, 46.6, 3.6)), "#17171c", 0.9)
    f.slot(35, -8, 40.4, -4, 0.4)
    for i in range(3):
        f.stroke((35.8 + i * 1.7, -7.6), (35.8 + i * 1.7, -4.4), 0.4, "#6a7080")
    f.disc(43.4, -6, 1.7, SILVER)
    f.disc(43.4, -6, 1.1, WHITE, shadow=0)
    f.stroke((43.4, -6), (44.1, -6.7), 0.25, "#b02018")
    for u in (33.2, 45.8):
        f.screw(u, -9, 0.5)
    # 아래쪽: 바닥을 치는 닳은 강철 덩어리
    f.box(30.6, 4, 48.4, 14, GUNMETAL, 1.0, "flat")
    f.box(29.6, 11.6, 49.4, 17, SILVER, 1.4, "flat")
    f.scratch(30, 12, 48, 17, 16)
    f.scratch(31, 5, 47, 11, 7)
    for u in (32.6, 46.4):
        f.screw(u, 6, 0.8)
    f.splat(35, 15, 2.0)


def axe2(f):
    """제재소의 둥근 톱날을 반으로 잘라 쇠 파이프에 볼트로 박은 도끼"""
    f.tube(2, 0, 47, 0, 1.6, GUNMETAL)
    _tape(f, 4, 14, 2.0, Stuff("#6a2a24", "cloth", spread=0.65))
    _tape(f, 21, 25, 1.9)
    f.disc(2, 0, 2.1, DARK)
    R = 14.6
    c = (37, 1.6)
    pts = []
    n = 15
    for i in range(n):  # 톱니가 선 반달
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        pts += [(c[0] + math.cos(a0) * R, c[1] + math.sin(a0) * R), (c[0] + math.cos(a1 - 0.05) * (R + 2.2), c[1] + math.sin(a1 - 0.05) * (R + 2.2))]
    f.poly([(c[0] + R, -1)] + pts + [(c[0] - R, -1)], SILVER)
    d = np.hypot(f.uu - c[0], f.vv - c[1])
    for r in (5.4, 8.6, 11.6):
        f.flat((np.abs(d - r) < 0.18) & (f.vv > 2), "#3a404e", 0.6)
    f.flat((d > R - 1.4) & (f.vv > 2), "#eef4ff", 0.55)
    f.flat((blotch(f.uu, f.vv, 2.4, 77) > 0.62) & (f.vv > 2) & (d < R - 1.6), "#7a4426", 0.5)
    for u in (29, 43.4):
        f.slot(u, 6.4, u + 1.6, 9.4, 0.7)
    f.poly([(35, -1.6), (40.4, -1.6), (39.4, -7), (36.4, -13), (35.8, -7)], CHROME)
    f.box(25.6, -2.9, 48, 3.2, DARK, 0.7)
    f.box(33, -3.4, 41.6, 4.4, YELLOW, 0.5, "flat")
    for u in (28, 31, 37.2, 43.6, 46.4):
        f.screw(u, 0.2, 0.85)
    f.scratch(26, 4, 48, 14, 12)
    f.splat(31, 11.6, 2.4)
    f.splat(46, 9, 1.6, 8)


# --- 상점에만 크게 보이는 정면 그림 ------------------------------------

def shield_front(f):
    f.box(-15, -25, 15, 25, GUNMETAL, 4, "flat")
    f.box(-13.4, -23.4, 13.4, 23.4, DARK, 3, "flat")
    f.box(-12.6, -22.6, 12.6, 22.6, GUNMETAL, 3, "flat")
    f.box(-10.4, -19, 10.4, -8, CYAN, 1.4, "flat", wear=0)
    f.stroke((-7, -9), (-1, -18.4), 1.2, "#e8fbff", 0.45)
    f.stroke((-3.6, -9), (2, -17.6), 0.5, "#e8fbff", 0.45)
    f.box(-12, 0, 12, 6, WHITE, 0.6, "flat")
    f.box(-2.6, 9, 2.6, 19, DARK, 1, "flat")
    for x in (-11, 11):
        for y in (-21, -4, 10, 21):
            f.screw(x, y, 0.9)
    f.scratch(-12, -6, 12, 22, 22)
    f.poly([(-9, 13), (-6, 10.6), (-7, 15), (-4.4, 17)], DARK)
    f.splat(8, 15, 3.0)


def shield2_front(f):
    hexa = [(-12, -20), (12, -20), (17, 0), (12, 20), (-12, 20), (-17, 0)]
    f.poly(hexa, CYAN, "flat", wear=0)
    _hexes(f, -16, 16, -20, 20, 5.0)
    d = np.hypot(f.uu, f.vv * 0.8)
    f.flat(d < 9, "#f0ffff", 0.22)
    f.flat(d < 5, "#f0ffff", 0.3)
    for s in (-1, 1):
        f.poly([(-15, 19 * s), (15, 19 * s), (13, 26 * s), (-13, 26 * s)], GUNMETAL)
        f.poly([(-17.6, 2.4 * s), (-15.4, 2.4 * s), (-10.6, 20 * s), (-13.6, 20 * s)], DARK)
        f.poly([(17.6, 2.4 * s), (15.4, 2.4 * s), (10.6, 20 * s), (13.6, 20 * s)], DARK)
        f.light(0, 22.6 * s, 1.5, "#80ecff")
        for x in (-9, 9):
            f.screw(x, 22.6 * s, 0.9)


def _boot(f, x, y, hide, dark, far):
    """군화 한 짝: 발목을 덮는 목, 혀, 엇갈린 끈, 덧댄 앞코, 깊게 파인 밑창"""
    f.poly([(x + 9, y - 21), (x + 14.4, y - 21.6), (x + 15.4, y - 10), (x + 11, y - 8)], dark)  # 혀
    f.poly([(x, y - 20), (x + 11.4, y - 20), (x + 12.4, y - 7), (x + 15.4, y + 0.6), (x + 22, y + 3), (x + 27, y + 6.6), (x + 28, y + 12), (x - 0.6, y + 12), (x - 1.4, y + 3), (x + 0.6, y - 6)], hide)
    f.poly([(x + 1, y - 9), (x + 6.4, y - 9), (x + 7.4, y - 1), (x + 4, y + 3), (x - 1, y + 2)], dark, shadow=0)  # 발목을 감싼 덧댐
    f.poly([(x - 1.2, y + 3.4), (x + 6.6, y + 4), (x + 8, y + 12), (x - 0.6, y + 12)], dark, shadow=0)  # 뒤꿈치
    f.poly([(x + 18, y + 2.8), (x + 22.4, y + 3.2), (x + 27, y + 6.6), (x + 28, y + 12), (x + 17, y + 12), (x + 16.4, y + 7)], dark)  # 앞코
    f.poly([(x + 8.6, y - 19), (x + 11.4, y - 19), (x + 12.6, y - 7), (x + 16, y + 0.8), (x + 13, y + 2.4), (x + 9.4, y - 5)], dark, shadow=0)  # 끈 구멍이 뚫린 자리
    f.box(x - 1.4, y - 22, x + 12.4, y - 17, RUBBER, 2.0)  # 푹신한 목
    f.stitch((x + 0.6, y - 16), (x + 7.6, y - 16))
    f.stitch((x + 16.4, y + 3.4), (x + 15.4, y + 10.6))
    f.stitch((x + 7.4, y + 4.4), (x + 9.2, y + 10.8))
    f.box(x - 2, y + 11, x + 29, y + 13.6, Stuff("#6e6252", "poly", spread=0.6), 0.6, "flat")  # 중창
    f.box(x - 2.2, y + 13, x + 29.4, y + 17.6, RUBBER, 0.8, "flat")
    for u in np.arange(x - 0.4, x + 28, 4.2):
        f.flat(f.mask(box=(u, y + 15.4, u + 1.5, y + 18), r=0), "#08090d")
    f.flat(f.mask(box=(x + 8.4, y + 15.0, x + 12.4, y + 18), r=0), "#08090d")
    for k in range(6):  # 엇갈려 묶은 끈
        v = y - 15 + k * 3.1
        u = x + 9.2 + max(0, k - 2) * 1.0
        f.stroke((u, v), (u + 5.4, v + 2.6), 1.2, "#d6c49c")
        f.stroke((u + 5.4, v - 0.4), (u + 1, v + 2.4), 1.1, "#8e7c5a")
        f.disc(u - 0.4, v, 0.9, BRASS, shadow=0, wear=0)
    f.disc(x + 11.6, y - 17.4, 1.5, Stuff("#d6c49c", "poly"), wear=0)  # 매듭
    f.stroke((x + 11.6, y - 17), (x + 16.6, y - 13.6), 1.2, "#d6c49c", free=True)
    f.stroke((x + 11.6, y - 17), (x + 15, y - 19.4), 1.2, "#b8a47c", free=True)
    if not far:
        f.box(x + 0.4, y - 14, x + 6.6, y - 10.6, Stuff("#4a5236", "cloth"), 0.4, "flat")
        f.stroke((x + 1.4, y - 12.2), (x + 5.4, y - 12.2), 1.0, "#c8b878")
        for u, v, r in ((x + 21, y + 9.6, 2.0), (x + 4, y + 10, 1.8), (x + 13, y + 10.4, 1.5)):  # 마른 흙
            f.flat(np.hypot(f.uu - u, (f.vv - v) * 1.4) < r * (0.4 + blotch(f.uu, f.vv, 1.6, 9)), "#8a7656")


def boots(f):
    _boot(f, -24, -6, Stuff("#5a3e2a", "poly", spread=0.7, gloss=0.6), Stuff("#3e2a1e", "poly", spread=0.7, gloss=0.6), True)
    _boot(f, -6, 4, Stuff("#7a5638", "poly", spread=0.7, gloss=0.8), Stuff("#523722", "poly", spread=0.7, gloss=0.7), False)


def vest(f):
    """방탄판을 넣은 조끼: 어깨끈, 무전기, 줄줄이 꿰맨 끈, 탄창 주머니 셋"""
    web = Stuff("#3c4430", "cloth", spread=0.6, gloss=0.3)
    deep = Stuff("#4a5238", "cloth", spread=0.6, gloss=0.3)
    pale = Stuff("#727c56", "cloth", spread=0.6, gloss=0.4)
    f.poly([(-13, -20), (13, -20), (10, -8), (-10, -8)], Stuff("#23271c", "cloth"), "flat")  # 안쪽 등판
    f.poly([(-24, -3), (24, -3), (25, 17), (-25, 17)], web)  # 옆구리를 감는 띠
    for y in (2, 7, 12):
        for s in (-1, 1):
            f.box(min(20 * s, 25 * s), y, max(20 * s, 25 * s), y + 1.4, DARK, 0.1, "flat", shadow=0)
    f.poly([(-19, -26), (-9, -26), (-8, -15), (-5, -11.6), (5, -11.6), (8, -15), (9, -26), (19, -26), (18, -12), (21, -6), (21, 22), (17, 25), (-17, 25), (-21, 22), (-21, -6), (-18, -12)], CLOTH)
    f.stitch((-18, -5), (-14.6, -13), (-16, -23))
    f.stitch((18, -5), (14.6, -13), (16, -23))
    for s in (-1, 1):  # 어깨 받침과 조임쇠
        f.box(14 * s - 5.4, -27, 14 * s + 5.4, -19, pale, 1.4, "flat")
        f.box(13 * s - 3.4, -19.4, 13 * s + 3.4, -14.6, DARK, 0.6, "flat")
        f.box(13 * s - 1.8, -18, 13 * s + 1.8, -16, SILVER, 0.2, "flat", shadow=0)
    f.box(-7, -13, 7, -9.4, web, 0.8, "flat")  # 끌어내는 손잡이
    f.stitch((-6, -11.2), (6, -11.2))
    for y in (-6.4, -2.2, 2.0):  # 줄줄이 꿰맨 끈
        f.box(-17.4, y, 17.4, y + 2.4, deep, 0.2, "flat")
        for x in np.arange(-13.4, 17, 5.4):
            f.stroke((x, y), (x, y + 2.2), 1.0, "#22271a")
    f.box(-15, -7.6, -4.4, -1.4, Stuff("#8a7c56", "cloth", spread=0.5), 0.6, "flat")  # 이름표 자리
    f.stroke((-13, -4.8), (-6.6, -4.8), 1.1, "#4c4230")
    for i, x in enumerate((-19, -6, 7)):  # 탄창 주머니
        f.box(x + 2, 3.4, x + 10, 10, (GUNMETAL, SAND, GUNMETAL)[i], 0.8, "flat")
        f.ticks(x + 3.4, x + 9, 2.4, 4.4, 8, 0.6)
        f.box(x, 8, x + 12, 23, CLOTH, 1.0, "flat")
        f.box(x, 8, x + 12, 12.6, pale, 1.0, "flat")
        f.box(x + 4.4, 8, x + 7.6, 16, web, 0.4, "flat")
        f.box(x + 4, 13.4, x + 8, 16.4, DARK, 0.5, "flat")
        f.stitch((x + 1.6, 21.2), (x + 10.8, 21.2))
    f.box(9.4, -14, 15.6, -2, DARK, 0.8, "flat")  # 무전기
    f.box(13, -22, 14.6, -13, RUBBER, 0.4)
    f.box(10.6, -11.6, 14.4, -9.4, Stuff("#5a8a6a", "poly"), 0.2, "flat", wear=0, shadow=0)
    for v in (-7.4, -5.2):
        f.stroke((10.8, v), (14.2, v), 1.0, "#6a7080")
    f.stroke((9.6, -4), (4, 1), 1.1, "#16181e", free=True)


def mag(f):
    """휜 소총 탄창 둘을 엇갈려 묶은 것: 옆에 난 창으로 남은 탄이 보인다"""
    def one(x, y, mat, far=False):
        def side(t, w):  # 아래로 갈수록 앞으로 휜다
            return x + w + 9.0 * t * t, y - 17 + 38 * t
        n = 10
        left = [side(i / n, 0) for i in range(n + 1)]
        right = [side(i / n, 15) for i in range(n + 1)]
        for i, dy in enumerate((-2.6, 0.2)):  # 맨 위에 보이는 탄
            f.tube(x + 1.4 + i * 0.8, y - 18.4 + dy, x + 10, y - 18.4 + dy, 1.6, BRASS)
            f.tube(x + 10, y - 18.4 + dy, x + 16.6, y - 19 + dy, 1.4, COPPER, 0.5, shadow=0)
        f.poly(left + right[::-1], mat)
        f.poly([(a + 0.0, b) for a, b in left] + [(a + 3.0, b) for a, b in left[::-1]], DARK, shadow=0)
        for i in range(5):  # 세로로 눌러 넣은 골
            a, b = side(0.18 + i * 0.15, 5.2)
            f.slot(a, b, a + 7, b + 2.6, 0.6)
            f.box(a + 0.6, b + 0.2, a + 5.6, b + 1.9, BRASS, 0.5, shadow=0, wear=0)
            f.box(a + 5.2, b + 0.4, a + 6.8, b + 1.8, COPPER, 0.4, shadow=0, wear=0)
        a, b = side(1.0, 0)
        f.poly([(a - 1.6, b - 1), (a + 16.4, b - 2.6), (a + 17.2, b + 2.6), (a - 1, b + 4.4)], RUBBER)
        f.box(x - 1, y - 18.2, x + 15.4, y - 14, DARK, 0.4, "flat")
    one(-24, -3, Stuff("#3e4450", gloss=1.0), True)
    one(-4, 1, Stuff("#565e70", gloss=1.1))
    f.poly([(-21.6, -2.4), (14.6, 0.6), (15.6, 7.4), (-20.4, 4.4)], Stuff("#4a5236", "cloth"), "flat")  # 둘을 묶은 띠
    f.stitch((-20, -0.6), (14, 2.2))
    f.stitch((-19.4, 2.8), (14.6, 5.6))
    f.box(-6, -1.6, 0.6, 7.2, DARK, 0.6, "flat")
    f.box(-4.4, 0.6, -1, 5, SILVER, 0.3, "flat")
    f.light(8.6, 16, 1.1, "#ff6a40")


def medkit(f):
    f.box(-8, -21, 8, -13, RUBBER, 2.4, "flat")
    f.box(-5.4, -18.6, 5.4, -13, DARK, 1.4, "flat")
    f.flat(f.mask(box=(-5, -18, 5, -14), r=1), "#0c0d14")
    f.box(-25, -15, 25, 18, WHITE, 2.6, "flat")
    f.box(-25, -15, 25, -8, Stuff("#8c93a4", "paint", spread=0.55), 2.4, "flat")
    f.seam((-24.6, -8), (24.6, -8), w=0.6)
    for x in (-19, 14):
        f.box(x, -10.4, x + 5, -5, SILVER, 0.6, "flat")
        f.slot(x + 1.4, -7.8, x + 3.6, -6.8)
    f.box(-3.8, -5, 3.8, 14, REDP, 0.6, "flat")
    f.box(-9.6, 0.8, 9.6, 8.2, REDP, 0.6, "flat")
    f.flat(f.mask(box=(-3.4, 1.2, 3.4, 7.8), r=0), "#b03a30", 0.8)
    for x in (-22.6, 22.6):
        for y in (-12.4, 15.4):
            f.screw(x, y, 0.8)
    f.scratch(-24, -6, 24, 16, 14)
    f.splat(17, 11, 2.6)


def mine(f):
    """흙에 반쯤 묻힌 둥근 대인지뢰. 놓였을 때의 그림(gen_mine.py)과 같은 물건이다"""
    def oval(x, y, rx, ry, a=0.0, b=math.tau, n=22):
        return [(x + rx * math.cos(a + (b - a) * k / n), y + ry * math.sin(a + (b - a) * k / n)) for k in range(n + 1)]
    dirt = [Stuff(c, "cloth", spread=0.6, gloss=0.2) for c in ("#4a3a2e", "#6a5642", "#8a7256")]
    for k, (x, y, r) in enumerate(((-21, 6, 4.2), (-15, 1.5, 3.4), (21, 6, 4.4), (16, 1, 3.2), (24, 10, 3.4), (-24, 11, 3.2))):
        f.poly(oval(x, y, r * 1.3, r, n=9), dirt[k % 3], "flat")
    f.poly(oval(0, 0, 20, 9, math.pi, 0) + oval(0, 8, 20, 9.5, 0, math.pi), OLIVE, "flat")
    f.poly(oval(0, -0.5, 20, 9), OLIVE, "flat")
    f.stroke((-19.4, 3.4), (-10, 9.4), 0.8, "#2a2a1c")
    f.stroke((-10, 9.4), (10, 9.4), 0.8, "#2a2a1c")
    f.stroke((10, 9.4), (19.4, 3.4), 0.8, "#2a2a1c")
    f.poly(oval(0, -2.4, 13.6, 6), DARK, "flat")
    f.poly(oval(0, -3.8, 13, 5.6), GUNMETAL, "flat")
    f.tube(-11, -3.8, 11, -3.8, 1.3, DARK)
    f.tube(0, -8.6, 0, 1.0, 1.5, DARK)
    f.light(0.4, -4.4, 1.7, "#ff4030")
    for x, y in ((-16.4, 0.4), (16.4, 0.4), (-9, 6), (9, 6)):
        f.screw(x, y, 1.1)
    f.scratch(-18, 2, 18, 14, 12)
    for k, (x, y, r) in enumerate(((-18, 15, 4.0), (-10, 17.4, 3.6), (-1, 18.2, 3.8), (8, 17.4, 3.4), (17, 15, 4.2))):  # 앞에 쌓인 흙
        f.poly(oval(x, y, r * 1.5, r, n=9), dirt[(k + 1) % 3], "flat")
        f.stroke((x - 2, y - r * 0.5), (x, y - r * 0.7), 0.6, "#b09a78")


def barricade(f):
    """모래주머니 더미와 말뚝"""
    f.tube(-15, 14, -19, -20, 1.5, ASH)
    f.tube(15, 14, 20, -20, 1.5, ASH)
    f.tube(-17, 14, -10, -22, 1.4, WALNUT)
    f.tube(17, 14, 10, -22, 1.4, WALNUT)
    sack = [Stuff(c, "cloth", spread=0.55, gloss=0.5) for c in ("#a08a5e", "#8c7a54", "#b09a6c")]
    k = 0
    for row, n, y in ((0, 4, 16), (1, 5, 9.4), (2, 4, 2.8), (3, 3, -3.6)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 11.6
            f.tube(x - 3.4, y + math.sin(k * 2.1) * 0.6, x + 3.4, y + math.cos(k * 1.7) * 0.6, 3.7, sack[k % 3])
            f.stroke((x + 5.4, y - 2.4), (x + 5.4, y + 2.4), 0.45, "#4a3c24", 0.7)
            f.stroke((x + 6.4, y - 1), (x + 7.6, y - 2.2), 0.6, "#c8b080")
            k += 1
    for x in np.arange(-20, 20, 6.4):  # 위에 얹은 철조망
        f.ring(x + 3, -11.4, 4.4, 0.55, SILVER)
    f.stroke((-20, -11), (21, -11.8), 0.5, "#b0b8c8", free=True)


def wire(f):
    for s in (-1, 1):
        f.tube(-26 * s, 18, -20 * s, -18, 1.7, WALNUT)
        f.tube(-20 * s, 18, -27 * s, -16, 1.6, ASH)
    for k, y in enumerate((-9, 1, 11)):
        for x in np.arange(-22, 20, 5.2):
            f.ring(x + 2 + (k % 2) * 2, y, 6.2, 0.6, SILVER if (k + int(x)) % 2 else GUNMETAL)
        f.stroke((-25, y + 0.6), (25, y - 0.6), 0.55, "#c4ccdc", free=True)
        for x in np.arange(-20, 22, 6.6):
            f.stroke((x - 1.4, y - 1.8), (x + 1.4, y + 1.8), 0.45, "#eef4ff", free=True)
            f.stroke((x - 1.4, y + 1.8), (x + 1.4, y - 1.8), 0.45, "#9aa4b6", free=True)
    f.poly([(6, 5), (13, 3.6), (12, 9.4), (14, 14), (9, 12), (6.4, 15.6)], Stuff("#7a2a2a", "cloth"), "flat")
    f.splat(-9, 2, 2.2)


# --- 전투 드론 --------------------------------------------------------

def drone(f):
    """따라다니는 전투 드론(gen_drone.py)과 같은 물건: 올리브색 몸, 붉은 렌즈, 밑에 매단 기관총과 탄통"""
    for s in (-1, 1):
        x = 23 * s
        f.poly([(x - 10, -23.4), (x - 1, -24.6), (x - 1, -22), (x - 10, -21.6)], CHROME, "flat", shadow=0, wear=0)
        f.poly([(x + 10, -23.4), (x + 1, -24.6), (x + 1, -22), (x + 10, -21.6)], SILVER, "flat", shadow=0, wear=0)
        f.box(x - 1.6, -26, x + 1.6, -19, DARK, 0.6)
        f.tube(8 * s, -8, 22 * s, -13, 2.2, DARK)
        f.box(x - 4.4, -19.6, x + 4.4, -10, GUNMETAL, 1.4)
        f.box(x - 4.4, -14.4, x + 4.4, -12.6, Stuff("#d8a030", "paint"), 0.1, "flat", shadow=0)
        f.tube(9 * s, 4, 15 * s, 15, 1.4, DARK)
        f.tube(10 * s, 16.4, 20.4 * s, 16.4, 1.6, RUBBER)
    f.poly([(-16, -9), (-10, -15), (9, -15), (18, -8), (18, 0), (12, 6), (-12, 6), (-17, 0)], OLIVE, "cyl")
    f.poly([(-10, -17.4), (5, -17.4), (10, -11.4), (-13.4, -11.4)], GUNMETAL)
    f.ticks(-8, 3, 3.2, -16.2, -12.8, 1.0)
    f.box(-15.4, 0.6, 14, 2.8, DARK, 0.2, "flat")
    f.seam((-4.4, -11), (-4.4, 0.4), w=1.0)
    for v in (-8.2, -4.8):  # 노란 줄무늬
        f.stroke((-13.6, v), (-7.4, v), 1.3, "#e0a832")
    for x, y in ((-2, -8.8), (2, -1.4)):
        f.screw(x, y, 0.9)
    f.disc(11, -4.4, 6.0, DARK)
    f.ring(11, -4.4, 5.4, 1.2, SILVER)
    f.lens(11.6, -4.4, 3.8, "#ff4030")
    f.light(-14.4, -9.6, 1.4, "#60ff90")
    f.box(-4, 5, 4, 9, DARK, 0.6, "flat")  # 총을 매단 고리
    f.box(-5.4, 14, 7, 25, OLIVE, 0.8, "flat")  # 탄통
    f.stroke((-3, 18), (4.6, 18), 1.2, "#b9b06a")
    for i in range(4):  # 탄띠
        f.box(-4 + i * 2.6, 13.2 + (i % 2) * 0.7, -2.4 + i * 2.6, 17.4 + (i % 2) * 0.7, BRASS, 0.4, wear=0)
    f.box(-13, 7.6, 10, 14.4, GUNMETAL, 0.8)
    f.poly([(-5, 6), (4, 6), (6, 8.8), (-7, 8.8)], SILVER)
    f.slot(-1.6, 10, 6, 12.6)
    f.box(-16, 8.6, -12.4, 13.4, RUBBER, 0.6)
    f.box(10, 8.4, 24.4, 13, SILVER, 0.6)
    for x in (12, 15.6, 19.2):
        f.slot(x, 9.8, x + 1.8, 11.6)
    f.box(24, 9.4, 27, 12, DARK, 0.2)
    f.box(26.6, 8.2, 31, 13.2, GUNMETAL, 0.6)
    f.flat(f.mask(box=(29.6, 9.8, 31.2, 11.6), r=0), "#07080c")


WEAPONS = {}
for _n in ("pistol", "smg", "bow", "shotgun", "rifle", "flame", "sniper", "rpg", "lmg", "laser", "tesla", "breaker", "spear", "hammer", "knife", "bat", "axe", "katana", "saw", "shield"):
    WEAPONS[_n] = globals()[_n]
    WEAPONS[_n + "2"] = globals()[_n + "2"]
GEAR = {"medkit": medkit, "mag": mag, "vest": vest, "mine": mine, "barricade": barricade, "wire": wire, "turret": drone, "roll": boots}
LONG = ("bat", "axe", "katana", "spear", "hammer")


# --- 장전하며 떨어뜨리는 것 ----------------------------------------------
# 한가운데가 (0, 0)이고 누운 모습이다

def _clip(f, long, tall, mat, bend=0.0, windows=0):
    """탄창: 왼쪽이 총에 끼우는 쪽"""
    n = 8
    top = [(-long / 2 + long * i / n, -tall / 2 + bend * (i / n) ** 2) for i in range(n + 1)]
    f.poly(top + [(u, v + tall) for u, v in top[::-1]], mat, "flat")
    for i in range(windows):
        u = -long / 2 + long * (i + 1) / (windows + 1)
        f.slot(u - 0.35, -tall / 2 + 0.6 + bend * ((i + 1) / (windows + 1)) ** 2, u + 0.35, tall / 2 - 0.6 + bend * ((i + 1) / (windows + 1)) ** 2)
    f.poly([(top[-1][0] - 0.2, top[-1][1] - 0.4), (top[-1][0] + 1, top[-1][1] - 0.4), (top[-1][0] + 1, top[-1][1] + tall + 0.4), (top[-1][0] - 0.2, top[-1][1] + tall + 0.4)], DARK)


def _case(f, long, r, mat, rim=BRASS):
    """빈 탄피"""
    f.tube(-long / 2, 0, long / 2, 0, r, mat)
    f.box(-long / 2 - 0.4, -r - 0.25, -long / 2 + 0.6, r + 0.25, rim, 0.2)
    f.flat(f.mask(box=(long / 2 - 0.3, -r * 0.6, long / 2 + r, r * 0.6), r=0.3), "#0a0a0e")


def _cell(f, col, long=9.0):
    """방전된 전지"""
    f.box(-long / 2, -2.6, long / 2, 2.6, DARK, 0.9)
    f.box(-long / 2 + 1.6, -2.9, -long / 2 + 3, 2.9, SILVER, 0.3)
    f.box(long / 2 - 3, -2.9, long / 2 - 1.6, 2.9, SILVER, 0.3)
    f.box(-1.2, -1.2, 1.2, 1.2, col, 0.4, "flat")
    f.box(long / 2, -1, long / 2 + 1, 1, COPPER, 0.2)


def _tank(f):
    """화염방사기 밑에 달린 올리브색 연료통"""
    f.tube(-6.4, 0, 6.4, 0, 2.9, OLIVE)
    f.box(-3.6, -3.2, -2.4, 3.2, DARK, 0.3)
    f.box(2.4, -3.2, 3.6, 3.2, DARK, 0.3)
    f.box(6.6, -0.9, 8, 0.9, BRASS, 0.3)


def _phosphor(full):
    """백린 방사기 밑의 통 두 개. 다 쓴 통은 푸른빛이 꺼져 있다"""
    def draw(f):
        for v in (-1.75, 1.75):
            f.tube(-5.7, v, 5.7, v, 1.75, CHROME)
            f.box(-2.3, v - 1.6, 2.3, v + 1.6, CYAN if full else GUNMETAL, 0.2, wear=0, shadow=0)
        f.box(-4.5, -3.6, -3.3, 3.6, DARK, 0.3)
        f.box(3.3, -3.6, 4.5, 3.6, DARK, 0.3)
    return draw


def _drum(f):
    f.disc(0, 0, 4.6, DARK)
    f.ring(0, 0, 4.6, 0.9, GUNMETAL)
    f.disc(0, 0, 3.6, DARK, shadow=0)
    for i in range(10):
        a = i * math.tau / 10
        f.disc(2.8 * math.cos(a), 2.8 * math.sin(a), 0.62, BRASS, shadow=0)
    f.disc(0, 0, 1.3, SILVER)


def _ammo_box(f, mat):
    f.box(-6, -4, 6, 4, mat, 0.5, "flat")
    f.box(-6.4, -4.6, 6.4, -3, DARK, 0.3, "flat")
    f.slot(-3.4, -4.4, 3.4, -3.5)
    f.box(-3.6, -1, 1, 1.4, SAND, 0.1, "flat", shadow=0)


def _links(f):
    """끊어진 탄띠 고리"""
    for i in range(5):
        f.ring(-4 + i * 2, 0.5 * math.sin(i * 1.7), 1.2, 0.55, GUNMETAL)


def _tube(f):
    """유도탄 두 발을 묶었던 빈 통"""
    for v in (-2.7, 2.7):
        f.tube(-8, v, 8, v, 2.2, DARK)
        f.flat(f.mask(box=(6.8, v - 1.3, 8.6, v + 1.3), r=0.4), "#07070a")
    f.box(-5, -5, -3, 5, GUNMETAL, 0.2)
    f.box(3, -5, 5, 5, GUNMETAL, 0.2)


def _rocket(f):
    """발사관 앞에 끼우는 탄두. 왼쪽이 관에 들어가는 자루"""
    f.tube(-13, 0, 0, 0, 1.1, SILVER)
    f.box(-13.4, -1.7, -11.6, 1.7, DARK, 0.2)
    f.box(-7, -1.5, -6, 1.5, BRASS, 0.1)
    f.poly([(0, -0.9), (2.8, -3.3), (6, -3.3), (10, -0.6), (10, 0.6), (6, 3.3), (2.8, 3.3), (0, 0.9)], OLIVE, "cyl")
    f.box(4.8, -3.4, 5.8, 3.4, SAND, 0.1, "cyl", shadow=0)
    f.tube(9.6, 0, 11.6, 0, 0.8, REDP, 0.3)


def _missiles(f):
    """두 발이 한 묶음인 유도탄"""
    for v, tip in ((-2.7, REDP), (2.7, CYAN)):
        f.tube(-13, v, 6, v, 1.6, WHITE)
        f.box(-13.4, v - 2, -10.6, v + 2, DARK, 0.2)
        f.tube(6, v, 8.6, v, 1.4, tip, 0.4, wear=0)
    f.box(-6, -4.5, -4, 4.5, GUNMETAL, 0.2)


def _twin(m):
    """쌍권총 한 자루. 겨눈 그림(pistol2)과 같은 총이다"""
    def draw(f):
        u, v = -20.0, 1.0
        grip(f, 15.2 + u, -0.2 + v, 6.4 + v, 3.2, 0.9, WALNUT)
        f.disc(16.6 + u, 2.6 + v, 0.75, BRASS)
        guard(f, 18.4 + u, 21 + u, 0.2 + v, 2.6 + v)
        f.box(15 + u, -0.8 + v, 25.4 + u, 1 + v, SILVER if m is DARK else DARK, 0.3, "flat")
        f.box(14.6 + u, -3.6 + v, 26 + u, -0.4 + v, m, 0.4)
        f.ticks(15.2 + u, 17.8 + u, 0.62, -3.2 + v, -0.8 + v)
        f.slot(19 + u, -3 + v, 21.8 + u, -1.7 + v)
        f.stroke((22.4 + u, -1.2 + v), (25.4 + u, -1.2 + v), 0.3, "#ffcf5a")
        f.box(25.8 + u, -2.9 + v, 27.4 + u, -1.1 + v, BRASS, 0.3)
    return draw


DROPS = {
    "twin1": _twin(DARK), "twin2": _twin(CHROME),
    "rocket": _rocket, "rocket2": _missiles,
    "pistol": lambda f: _clip(f, 7.5, 2.8, GUNMETAL, 0, 3), "smg": lambda f: _clip(f, 11.5, 2.7, DARK, 0.4, 4), "smg2": _drum,
    "rifle": lambda f: _clip(f, 10, 3.7, GUNMETAL, 2.4, 3), "rifle2": lambda f: _clip(f, 10, 4.2, SAND, 2.6, 3),
    "shell": lambda f: _case(f, 5.4, 1.25, REDP), "slug": lambda f: _case(f, 6.4, 1.5, OLIVE), "long": lambda f: _case(f, 6.8, 0.95, BRASS), "huge": lambda f: _case(f, 9, 1.35, BRASS),
    "sniper": lambda f: _clip(f, 7, 4, DARK, 0, 2), "sniper2": lambda f: _clip(f, 9, 5.4, GUNMETAL, 0, 2),
    "breaker": lambda f: _case(f, 8.4, 1.9, COPPER), "breaker2": lambda f: _case(f, 10, 2.4, CHROME, REDP),
    "can": lambda f: _ammo_box(f, AMMO_GREEN), "links": _links, "flame": _tank, "flame2": _phosphor(False), "flame2_full": _phosphor(True), "tube": _tube,
    "cell": lambda f: _cell(f, CYAN), "cell2": lambda f: _cell(f, CYAN, 12),
}


# --- 실제 비율 -----------------------------------------------------------
# 주인공은 머리끝부터 발끝까지 61도트이고 키 175cm로 본다. 무기는 비슷한 실물의 길이와 높이(cm)에 맞춰 줄인다.
# 새 무기도 여기에 적는다. 권총과 칼은 실물 그대로면 알아볼 수 없어 1.3배로 둔다 (태호 결정)
PER_CM = 61.0 / 175.0
SMALL = 1.3
REAL = {  # 이름: (길이, 높이, 배율)
    "pistol": (20, 14, SMALL), "pistol2": (32, 24, SMALL), "smg": (65, 28, 1), "smg2": (74, 29, 1),
    "bow": (68, 133, 1), "bow2": (66, 146, 1), "shotgun": (100, 20, 1), "shotgun2": (106, 22, 1),
    "rifle": (85, 28, 1), "rifle2": (90, 32, 1), "flame": (100, 28, 1), "flame2": (112, 32, 1),
    "sniper": (118, 26, 1), "sniper2": (145, 33, 1), "rpg": (134, 29, 1), "rpg2": (118, 34, 1),
    "lmg": (130, 46, 1), "lmg2": (108, 48, 1), "laser": (95, 28, 1), "laser2": (108, 33, 1),
    "tesla": (95, 28, 1), "tesla2": (108, 33, 1), "breaker": (95, 28, 1), "breaker2": (98, 30, 1),
    "knife": (34, 8, SMALL), "knife2": (30, 16, SMALL), "bat": (85, 9, 1), "bat2": (85, 17, 1),
    "axe": (90, 28, 1), "axe2": (120, 48, 1), "katana": (115, 32, 1), "katana2": (122, 36, 1),
    "spear": (200, 16, 1), "spear2": (200, 40, 1), "hammer": (92, 32, 1), "hammer2": (105, 46, 1),
    "saw": (102, 32, 1), "saw2": (134, 46, 1), "shield": (14, 100, 1), "shield2": (18, 110, 1),
}
DRAWN = {}  # 그려 둔 크기 (길이, 높이)


def fit(name):
    """무기 그림을 줄이는 몫 (가로, 세로). 어깨(0, 0)를 기준으로 줄인다"""
    base = name.replace("_empty", "").split("_t")[0]
    if base not in DRAWN:
        ys, xs = np.nonzero(full(base).a)
        DRAWN[base] = ((xs.max() - xs.min() + 1) / S, (ys.max() - ys.min() + 1) / S)
    long, tall, k = REAL[base]
    return float(long * k * PER_CM / DRAWN[base][0]), float(tall * k * PER_CM / DRAWN[base][1])


def fitted(name, u, v):
    a, b = fit(name)
    return round(float(u * a) + SHIFT.get(name.replace("_empty", ""), 0.0), 1), round(float(v * b), 1)


SHIFT = {"lmg": 4.0}  # 줄인 뒤 앞으로 내미는 거리. 경기관총은 나무 개머리판이 몸에 가리지 않게 한다


def drawn(name):
    """무기 하나를 실제 비율로 그린 것. 크게 그린 뒤 줄인다"""
    f = full(name)
    a, b = fit(name)
    move = SHIFT.get(name.replace("_empty", ""), 0.0)
    xs = np.round(((np.arange(f.w) / S + f.u0 - move) / a - f.u0) * S).astype(int)
    ys = np.round(((np.arange(f.h) / S + f.v0) / b - f.v0) * S).astype(int)
    ok = ((ys >= 0) & (ys < f.h))[:, None] & ((xs >= 0) & (xs < f.w))[None]
    at = np.ix_(ys.clip(0, f.h - 1), xs.clip(0, f.w - 1))
    f.px, f.a = f.px[at], f.a[at] & ok
    return f


def full(name, dot=0.0):
    """무기 하나를 크게 그린 것. 이름 뒤의 _empty는 탄이 빠진 모습. dot을 주면 상점 그림처럼 꼼꼼히 칠한다"""
    f = Fine(seed=sum(map(ord, name)), dot=dot) if dot else Forge(seed=sum(map(ord, name)))
    base = name.replace("_empty", "")
    if name[-3:-1] == "_t":  # 총열이 조금씩 돈 모습
        lmg2(f, int(name[-1]) / 4, False)
        return f
    if name != base:
        WEAPONS[base](f, False)
    else:
        WEAPONS[base](f)
    return f


def shop_icon(name):
    """상점 그림. 먼저 한 번 그려 줄일 몫을 재고, 도트 크기에 맞춰 다시 꼼꼼히 그린다"""
    tilt = 0
    if name.startswith("shield") or name in GEAR:
        make = GEAR.get(name) or (shield2_front if name == "shield2" else shield_front)

        def draw(dot):
            f = Fine((-34, -30, 34, 30), 4, dot)
            make(f)
            return f
    else:
        tilt = 38 if name.split("2")[0] in LONG else 0 if name.startswith("bow") else 12 if name.startswith(("pistol", "knife", "smg")) else 20

        def draw(dot):
            return full(name, dot)
    return framed(draw(1 / spread(draw(5.0), tilt)), tilt)
