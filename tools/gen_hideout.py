"""상점 뒤의 은신처: art/hideout_city.png, hideout_subway.png, hideout_hospital.png, hideout_bits.png
빛은 넣지 않고 물건의 색만 칠한다. 등불 빛은 scripts/hideout.gdshader 가 입힌다."""
import math
import random

import numpy as np
from PIL import Image

from gen_scenes import Scene, shade
from pixel import ART
from scene_city import wall

W, H, OX, OY = 880, 520, 120, 80  # scripts/ui.gd 의 FULL
FLOOR = 296


class Room(Scene):
    """화면 좌표(왼쪽 위가 0, 0)로 그리는 방"""

    def __init__(self, seed):
        super().__init__(W, H, OX, seed)

    def rect(self, x, y, w, h, c):
        super().rect(x, y + OY, w, h, c)

    def poly(self, pts, c):
        super().poly([(x, y + OY) for x, y in pts], c)

    def line(self, x0, y0, x1, y1, c, w=1):
        super().line(x0, y0 + OY, x1, y1 + OY, c, w)

    def oval(self, x, y, rx, ry, c):
        super().oval(x, y + OY, rx, ry, c)

    def paste(self, im, x, y):
        self.im.paste(im, (int(x + OX), int(y + OY)))

    def frame(self, x, y, w, h, c, edge="#0c0d11"):
        """어두운 윤곽을 두른 상자"""
        self.rect(x - 1, y - 1, w + 2, h + 2, edge)
        self.box(x, y, w, h, c)

    def plank(self, x0, y0, x1, y1, t, c):
        self.poly([(x0, y0 - 1), (x1, y1 - 1), (x1, y1 + t + 1), (x0, y0 + t + 1)], "#0c0d11")
        self.poly([(x0, y0), (x1, y1), (x1, y1 + t), (x0, y0 + t)], c)
        self.line(x0, y0, x1, y1, shade(c, 1.35))
        self.line(x0, y0 + t, x1, y1 + t, shade(c, 0.6))
        n = max(2, int(abs(x1 - x0) / 34))
        for k in range(n):  # 나뭇결
            a = (k + self.r.uniform(0.1, 0.6)) / n
            b = min(1, a + self.r.uniform(0.1, 0.25))
            v = t * self.r.uniform(0.3, 0.7)
            self.line(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a + v, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b + v, shade(c, 0.72))
        for k in (0.06, 0.94):
            self.rect(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + t / 2, 2, 2, "#1a1614")


def floor(s, c, n, seam):
    """바닥. 아래로 갈수록 판이 넓어 보이게 줄 사이를 벌린다"""
    s.rect(-OX, FLOOR, W, H, c)
    y, h = FLOOR, 5
    while y < 440:
        s.rect(-OX, y, W, 1, shade(c, seam))
        s.rect(-OX, y + 1, W, 1, shade(c, 1.14))
        y += h
        h += n
    for k in range(-26, 27):
        s.line(320 + k * 34, FLOOR, 320 + k * 74, 440, shade(c, seam))
    s.rect(-OX, FLOOR - 1, W, 2, "#0b0c10")
    for _ in range(90):  # 부스러기
        x, y = s.r.uniform(-OX, 760), s.r.uniform(FLOOR + 3, 380)
        s.rect(x, y, s.r.choice([1, 2, 3]), 1, shade(c, s.r.choice([0.55, 0.7, 1.4])))


def bottle(s, x, y, w, h, c):
    s.rect(x, y - h, w, h, "#0c0d11")
    s.rect(x + 1, y - h + 3, w - 2, h - 3, c)
    s.rect(x + 1, y - h + 3, 1, h - 3, shade(c, 1.45))
    s.rect(x + w - 2, y - h + 4, 1, h - 4, shade(c, 0.6))
    s.rect(x + w // 2 - 1, y - h, 2, 3, shade(c, 0.7))
    if h > 9:
        s.rect(x + 1, y - h // 2 - 1, w - 2, 3, "#a8a494")


def goods(s, x, w, y, room, colors, full):
    """선반 한 칸에 남은 물건"""
    r, at = s.r, x + 3
    while at < x + w - 8:
        if r.random() > full:
            at += r.randint(6, 20)
            continue
        c = r.choice(colors)
        q = r.random()
        if q < 0.4:
            n = r.randint(2, 4)
            for _ in range(n):
                if at > x + w - 9:
                    break
                bottle(s, at, y, 6, r.choice([11, 13, 14]) if room > 18 else 9, c)
                at += 7
        elif q < 0.75:
            a, b = r.randint(9, 18), r.randint(8, max(9, min(20, room - 6)))
            if at + a > x + w - 2:
                break
            s.frame(at, y - b, a, b - 0, c)
            s.rect(at + 2, y - b + 3, a - 5, 3, shade(c, 1.5))
            s.rect(at + 2, y - 4, a // 2, 1, shade(c, 0.55))
            at += a + 2
        else:  # 넘어진 깡통
            s.rect(at, y - 6, 10, 6, "#0c0d11")
            s.rect(at + 1, y - 5, 8, 4, c)
            s.rect(at + 1, y - 5, 8, 1, shade(c, 1.4))
            s.rect(at + 7, y - 5, 2, 4, "#8a8e94")
            at += 13
        at += r.randint(1, 5)


def rack(s, x, w, tops, colors, c, full=0.6):
    """기둥과 선반널. tops: 널마다의 높이"""
    s.rect(x - 1, tops[0] - 26, w + 2, FLOOR - tops[0] + 27, "#0c0d11")
    s.rect(x, tops[0] - 25, w, FLOOR - tops[0] + 25, shade(c, 0.32))
    for k in range(x + 6, x + w - 4, 7):  # 등판의 타공
        for y in range(tops[0] - 20, FLOOR - 8, 8):
            s.rect(k, y, 1, 1, shade(c, 0.2))
    last = tops[0] - 25
    for y in tops:
        s.rect(x + 2, y - 3, w - 4, 3, shade(c, 0.2))
        goods(s, x + 2, w - 4, y, y - last, colors, full)
        s.box(x, y, w, 4, c)
        s.rect(x, y + 4, w, 2, "#0c0d11")
        for k in range(x + 8, x + w - 14, 30):  # 값표
            if s.r.random() < 0.5:
                s.rect(k, y + 1, 9, 2, "#9a937e")
        last = y
    for k in (x, x + w - 3):
        s.box(k, tops[0] - 25, 3, FLOOR - tops[0] + 25, shade(c, 1.1))


def can(s, x, y, c):
    s.rect(x, y - 8, 7, 8, "#0c0d11")
    s.rect(x + 1, y - 7, 5, 6, c)
    s.rect(x + 1, y - 7, 5, 1, "#9ea2a6")
    s.rect(x + 1, y - 5, 1, 4, shade(c, 1.4))


def blanket(s, x, y, w, c):
    s.poly([(x - 1, y + 1), (x + 5, y - 8), (x + w * 0.4, y - 6), (x + w - 5, y - 9), (x + w + 1, y + 1)], "#0c0d11")
    s.poly([(x, y), (x + 6, y - 7), (x + w * 0.4, y - 5), (x + w - 6, y - 8), (x + w, y)], c)
    for k in range(3):
        a = x + 10 + k * w / 4
        s.line(a, y - 5, a + 5, y - 1, shade(c, 0.65))
        s.line(a + 1, y - 6, a + 7, y - 2, shade(c, 1.25))


def pack(s, x, y, c):
    """배낭"""
    s.poly([(x, y), (x - 1, y - 14), (x + 4, y - 22), (x + 15, y - 22), (x + 20, y - 14), (x + 19, y)], "#0c0d11")
    s.poly([(x + 1, y - 1), (x, y - 14), (x + 5, y - 21), (x + 14, y - 21), (x + 19, y - 14), (x + 18, y - 1)], c)
    s.rect(x + 4, y - 11, 11, 8, shade(c, 0.75))
    s.rect(x + 4, y - 11, 11, 2, shade(c, 1.35))
    s.rect(x + 5, y - 20, 9, 1, shade(c, 1.4))
    s.rect(x + 9, y - 10, 2, 3, "#a08c50")


def city():
    """셔터를 내린 편의점 안"""
    s = Room(11)
    r = s.r
    s.paste(wall(W, FLOOR + OY, "#565a5e", "plain", 5), -OX, -OY)
    s.rect(-OX, -OY, W, OY - 4, "#24272c")  # 천장
    for x in range(-OX, 760, 48):
        s.rect(x, -OY, 1, OY - 4, "#17191d")
    s.box(-OX, -4, W, 5, "#4c5157")
    # 셔터
    x0, x1 = 336, 548
    s.rect(x0 - 9, 6, x1 - x0 + 18, FLOOR - 6, "#0c0d11")
    s.box(x0 - 8, 7, x1 - x0 + 16, 17, "#3c4a5a")
    for k in range(5):
        s.rect(x0 + 10 + k * 44, 15, 26, 1, "#28323e")
    for y in range(26, FLOOR - 3, 8):
        dent = max(0.0, 1 - math.hypot((y - 232) / 46, 0)) * 5
        c = shade("#747c84", r.uniform(0.92, 1.04))
        s.rect(x0, y, x1 - x0, 7, c)
        s.rect(x0, y, x1 - x0, 2, shade(c, 1.28))
        s.rect(x0, y + 5, x1 - x0, 2, shade(c, 0.7))
        s.rect(x0, y + 7, x1 - x0, 1, "#17191d")
        if dent > 0.5:  # 밖에서 두드려 우그러진 자리
            a = x0 + 78 - dent * 5
            s.rect(a, y, dent * 11, 2, shade(c, 0.72))
            s.rect(a + 3, y + 3, dent * 11 - 4, 2, shade(c, 1.32))
    for _ in range(26):  # 녹
        x, y = r.randint(x0, x1 - 12), r.randint(28, FLOOR - 14)
        for k in range(r.randint(2, 6)):
            s.rect(x + r.randint(0, 8), y + k, r.randint(1, 4), 1, r.choice(["#6a4228", "#54341f", "#7c5230"]))
    for x, y in ((372, 204), (404, 262), (478, 226), (506, 180), (452, 84), (380, 60)):  # 총알 구멍으로 바깥 빛이 샌다
        s.rect(x - 1, y - 1, 4, 4, "#26282c")
        s.rect(x, y, 2, 2, "#d8dce0")
    for x in (x0 - 8, x1):
        s.box(x, 24, 8, FLOOR - 24, "#4a5058")
    s.plank(x0 - 14, 250, x1 + 12, 238, 8, "#6e5238")
    s.plank(x0 - 10, 118, x1 + 14, 132, 8, "#64492f")
    s.rect(x0, FLOOR - 4, x1 - x0, 3, "#9aa4b0")  # 문틈의 빛
    s.rect(x0 + 40, FLOOR - 4, 26, 3, "#17191d")
    s.rect(x0 + 118, FLOOR - 4, 14, 3, "#17191d")
    # 진열대와 꺼진 냉장고
    col = ["#8a4a34", "#4a6a84", "#8a7a3c", "#5a7a50", "#7c5a6a", "#8c8878"]
    rack(s, -112, 96, [30, 78, 126, 174, 222, 268], col, "#5a6068", 0.4)
    rack(s, 6, 148, [38, 84, 130, 176, 222, 268], col, "#6a7078", 0.5)
    s.frame(164, 12, 140, FLOOR - 14, "#3c444e")
    for k in range(2):
        x = 170 + k * 66
        s.rect(x - 1, 27, 63, 250, "#0c0d11")
        s.rect(x, 28, 61, 248, "#18222c")
        for y in (76, 124, 172, 220, 268):
            goods(s, x, 60, y, 30, ["#3c5c78", "#5c7a68", "#7a5040", "#80744a"], 0.42)
            s.rect(x, y, 61, 2, "#50606e")
            s.rect(x, y + 2, 61, 1, "#0c0d11")
        s.poly([(x + 8, 28), (x + 20, 28), (x + 2, 90), (x, 90), (x, 60)], "#26343f")
        s.box(x + 56 if k == 0 else x + 1, 130, 3, 34, "#8a9098")
    s.poly([(236, 210), (252, 196), (262, 214), (276, 206), (270, 232), (250, 238)], "#0a0e13")  # 깨진 문
    for a, b in (((252, 196), (246, 170)), ((262, 214), (284, 196)), ((250, 238), (244, 262)), ((270, 232), (290, 250))):
        s.line(*a, *b, "#8aa0ae")
    s.box(164, 12, 140, 13, "#4a6a88")
    # 계산대
    s.frame(566, 252, 190, 44, "#5c4c3c")
    s.box(560, 246, 200, 7, "#8a8274")
    for k in range(6):
        s.rect(576 + k * 30, 260, 1, 34, "#3a3028")
    s.frame(616, 222, 34, 24, "#3e444a")
    s.box(620, 212, 24, 12, "#2a3036")
    s.rect(623, 215, 17, 6, "#16201e")
    for k in range(8):
        s.rect(620 + k % 4 * 7, 230 + k // 4 * 6, 5, 3, "#7a7e82")
    # 계산대 뒤 담배 진열장은 비어 있다
    s.frame(570, 56, 180, 130, "#3a3630")
    for y in (86, 118, 150, 182):
        goods(s, 572, 176, y, 26, ["#7a6a54", "#5a5a60", "#6a4038"], 0.25)
        s.box(570, y, 180, 3, "#6a5a44")
    floor(s, "#4a4c4e", 3, 0.7)
    blanket(s, 446, 316, 80, "#50584a")
    can(s, 316, 322, "#8a4a34")
    can(s, 326, 325, "#5a6a7a")
    pack(s, 420, 315, "#4c5238")
    for x, y in ((214, 346), (246, 352), (300, 343)):
        can(s, x, y, r.choice(col))
    s.splat(300, 334, 9, "#4a1016", False)
    return s.im


def subway():
    """멈춘 전동차 안"""
    s = Room(23)
    r = s.r
    s.paste(wall(W, FLOOR + OY, "#6c7470", "plain", 9), -OX, -OY)
    s.rect(-OX, -OY, W, OY - 6, "#2a2e30")
    for x in range(-OX, 760, 90):  # 꺼진 형광등
        s.frame(x + 10, -40, 70, 7, "#5a6064")
    s.box(-OX, -7, W, 8, "#565e5e")
    s.rect(-OX, 1, W, 1, "#0c0d11")
    for x in range(-OX + 8, 760, 112):  # 광고틀
        s.frame(x, 6, 104, 22, "#4a504e")
        c = r.choice(["#5c4a3a", "#3c4e5c", "#4c5a48", "#5a3e3c", "#26282a"])
        s.rect(x + 3, 9, 98, 16, c)
        for k in range(3):
            s.rect(x + 8, 11 + k * 4, r.randint(18, 60), 2, shade(c, 1.45))
        if r.random() < 0.6:
            a = x + r.randint(40, 80)
            s.poly([(a, 8), (x + 101, 8), (x + 101, 25), (a + 9, 25), (a - 4, 17)], "#1b1d1e")

    def window(x, w):
        s.rect(x - 5, 39, w + 10, 126, "#0c0d11")
        s.box(x - 4, 40, w + 8, 124, "#8a9290")
        s.rect(x, 44, w, 116, "#0b0e13")
        for k in range(3):  # 창밖은 굴 벽과 전선
            s.rect(x, 72 + k * 9, w, 2, "#171b21")
        for k in range(int(w // 38) + 1):
            if x + 8 + k * 38 < x + w - 4:
                s.rect(x + 6 + k * 38, 44, 4, 116, "#13171c")
        s.rect(x, 62, w, 3, "#5a625f")
        a = x + w * 0.62
        s.poly([(a, 66), (a + 9, 66), (a - 26, 160), (a - 40, 160)], "#151b22")
        if r.random() < 0.8:
            cx, cy = x + r.uniform(0.25, 0.7) * w, r.uniform(90, 126)
            s.oval(cx, cy, 3, 3, "#05070a")
            for k in range(9):
                t = k / 9 * math.tau + r.uniform(-0.3, 0.3)
                q = r.uniform(8, 24)
                s.line(cx, cy, cx + math.cos(t) * q, min(158, max(68, cy + math.sin(t) * q)), "#6c7c86")
        if r.random() < 0.7:
            s.hand(x + r.uniform(0.15, 0.8) * w, 128, "#5a141a")

    def seat(x, w):
        s.rect(x - 1, 184, w + 2, FLOOR - 183, "#0c0d11")
        s.rect(x, 262, w, FLOOR - 263, "#3c4242")
        for k in range(int(x) + 8, int(x + w) - 4, 12):
            s.rect(k, 268, 7, 20, "#1c2020")
        n = max(1, round(w / 34))
        for k in range(n):
            a, b = x + w * k / n, w / n
            s.box(a, 186, b, 52, "#3e5e5c")
            s.rect(a + 2, 190, b - 5, 2, "#56807a")
            s.rect(a + 2, 226, b - 5, 8, "#2c4544")
            s.box(a, 238, b, 24, "#4a706c")
            s.rect(a + 2, 240, b - 5, 3, "#66928a")
            if r.random() < 0.45:  # 찢어진 자리
                u = a + r.uniform(4, b - 14)
                s.poly([(u, 206), (u + 8, 203), (u + 11, 214), (u + 3, 217)], "#b0a684")
                s.rect(u + 3, 208, 4, 1, "#7e7658")
        s.box(x - 4, 178, 3, FLOOR - 178, "#a0a6a4")
        s.box(x + w + 1, 178, 3, FLOOR - 178, "#a0a6a4")

    def door(x):
        s.rect(x - 7, 30, 104, FLOOR - 30, "#0c0d11")
        s.box(x - 6, 31, 102, 9, "#7a8280")
        for k in range(2):
            a = x + k * 46
            s.box(a, 40, 44, FLOOR - 41, "#7c8684")
            s.rect(a + 8, 58, 28, 92, "#0c0d11")
            s.rect(a + 9, 59, 26, 90, "#0d1116")
            s.rect(a + 9, 59, 26, 1, "#39434a")
            s.poly([(a + 26, 60), (a + 32, 60), (a + 16, 148), (a + 10, 148)], "#161c23")
            s.rect(a + 4, 200, 36, 1, "#5a6462")
            s.rect(a + 4, 201, 36, 1, "#98a2a0")
            s.rect(a + (37 if k == 0 else 4), 168, 3, 14, "#2c3232")
            for _ in range(5):
                s.line(a + r.randint(4, 34), r.randint(206, 284), a + r.randint(4, 38), r.randint(206, 284), "#606a68")
        s.rect(x + 44, 40, 2, FLOOR - 41, "#0c0d11")
        s.box(x + 22, 188, 46, 5, "#8a5a38")  # 손잡이 사이에 끼운 쇠막대
        s.line(x + 24, 196, x + 66, 182, "#9aa0a0", 3)

    for x, w in ((-108, 98), (112, 180), (438, 184), (742, 30)):
        window(x, w)
        seat(x - 2, w + 4)
    door(6)
    door(336)
    door(638)
    s.splat(384, 226, 10, "#5a1418")
    for x in range(-OX, 760, 22):  # 손잡이. 끈이 끊긴 것도 있다
        if r.random() < 0.8:
            s.rect(x, 2, 2, 10, "#8c8674")
            s.oval(x + 0.5, 16, 4, 4, "#a49c84")
            s.oval(x + 0.5, 16, 2, 2, "#22262a")
    for x in (104, 430, 632):
        s.rect(x - 2, -6, 6, FLOOR + 12, "#0c0d11")
        s.rect(x - 1, -6, 4, FLOOR + 11, "#a8aeac")
        s.rect(x, -6, 1, FLOOR + 11, "#dfe3e0")
    floor(s, "#50504c", 3, 0.72)
    s.rect(-OX, FLOOR + 1, W, 2, "#8a7a3a")
    blanket(s, 466, 316, 78, "#5a4a44")
    pack(s, 438, 314, "#3c4a56")
    for x, y in ((214, 348), (252, 341), (420, 318)):
        can(s, x, y, r.choice(["#8a4a34", "#5a6a7a", "#7a7440"]))
    for _ in range(9):  # 흩어진 신문지
        x, y = r.randint(180, 620), r.randint(306, 356)
        s.poly([(x, y), (x + 9, y - 2), (x + 13, y + 2), (x + 3, y + 4)], "#87826f")
        s.rect(x + 3, y, 6, 1, "#5a5648")
    return s.im


def hospital():
    """문을 막아 둔 약품 창고"""
    s = Room(37)
    r = s.r
    s.paste(wall(W, 200 + OY, "#66706e", "plain", 14), -OX, -OY)
    s.tiles(-OX, 150, W, FLOOR - 150, "#788682", 10)
    s.box(-OX, 147, W, 4, "#46605c")
    s.rect(-OX, -OY, W, OY - 5, "#262b2c")
    for y, c in ((-3, "#7a8482"), (8, "#6a4c3a")):  # 천장 배관
        s.rect(-OX, y - 1, W, 8, "#0c0d11")
        s.box(-OX, y, W, 6, c)
        s.rect(-OX, y + 1, W, 1, shade(c, 1.4))
        for x in range(-OX + 30, 760, 118):
            s.box(x, y - 1, 6, 8, shade(c, 0.8))
    # 겹문과 그 앞에 쌓은 것
    x0, x1 = 356, 544
    s.rect(x0 - 11, 45, x1 - x0 + 22, FLOOR - 45, "#0c0d11")
    s.box(x0 - 10, 46, x1 - x0 + 20, 10, "#56625e")
    for k in range(2):
        a, w = x0 + k * 95, 93
        s.box(a, 56, w, FLOOR - 57, "#667e78")
        s.rect(a + 26, 76, 41, 57, "#0c0d11")
        s.rect(a + 27, 77, 39, 55, "#1a2830")
        s.poly([(a + 48, 77), (a + 60, 77), (a + 40, 132), (a + 28, 132)], "#2a3c46")
        for q in range(3):  # 유리 속 철망
            s.rect(a + 27, 90 + q * 14, 39, 1, "#33474f")
            s.rect(a + 36 + q * 10, 77, 1, 55, "#33474f")
        s.box(a + 4, 230, w - 8, 44, "#7e8a86")
        s.rect(a + (w - 10 if k == 0 else 5), 168, 5, 26, "#a8aeac")
    s.rect(x0 + 93, 56, 2, FLOOR - 57, "#0c0d11")
    s.hand(406, 120, "#6a161c")
    s.hand(492, 112, "#6a161c")
    s.splat(424, 150, 12, "#4a1016")
    s.plank(x0 - 20, 146, x1 + 16, 162, 10, "#75583a")
    s.plank(x0 - 14, 196, x1 + 22, 180, 10, "#644a30")
    s.plank(x0 + 10, 100, x1 - 14, 92, 9, "#6e5238")
    # 넘어뜨린 캐비닛과 침대로 받쳤다
    s.frame(x0 + 4, 244, 104, 51, "#6a7276")
    for k in range(3):
        s.box(x0 + 7 + k * 33, 248, 31, 43, "#788286")
        s.rect(x0 + 18 + k * 33, 262, 9, 2, "#2c3236")
    s.line(x0 + 112, 286, x0 + 190, 214, "#0c0d11", 7)
    s.line(x0 + 112, 286, x0 + 190, 214, "#98a2a0", 4)
    for k in range(5):
        s.line(x0 + 122 + k * 15, 276 - k * 14, x0 + 138 + k * 14, 292 - k * 11, "#7c8684", 2)
    s.poly([(x0 + 128, 262), (x0 + 184, 210), (x0 + 192, 219), (x0 + 137, 272)], "#a09c8c")
    s.line(x0 + 128, 262, x0 + 184, 210, "#c4c0ae", 2)
    s.oval(x0 + 116, 291, 4, 4, "#1a1c1e")
    # 약장
    col = ["#6a8a86", "#8a7038", "#7a4438", "#8c9290", "#4a6a80", "#6a7a50"]
    rack(s, -112, 100, [44, 86, 128, 170, 212, 254, 288], col, "#7a8688", 0.55)
    rack(s, 4, 146, [44, 86, 128, 170, 212, 254, 288], col, "#8a9698", 0.62)
    rack(s, 160, 146, [44, 86, 128, 170, 212, 254, 288], col, "#8a9698", 0.5)
    s.frame(566, 60, 200, 92, "#56625e")
    for y in (90, 120, 150):
        goods(s, 568, 196, y, 26, col, 0.5)
        s.box(566, y, 200, 3, "#98a4a0")
    s.frame(640, 200, 90, 96, "#6a7276")
    # 수액 걸이
    s.rect(557, 164, 4, 132, "#0c0d11")
    s.rect(558, 164, 2, 132, "#b0b6b4")
    s.rect(549, 163, 20, 3, "#8c9492")
    s.rect(549, 167, 9, 17, "#0c0d11")
    s.rect(550, 168, 7, 15, "#9ab0a8")
    s.rect(550, 176, 7, 7, "#b8a04c")
    s.line(553, 184, 548, 230, "#8a9a94")
    s.rect(549, 293, 21, 3, "#8c9492")
    floor(s, "#56605e", 3, 0.7)
    blanket(s, 476, 316, 76, "#6a7a78")
    for x, y, a in ((418, 315, 26), (447, 317, 20)):  # 약 상자
        s.frame(x, y - 16, a, 16, "#8a7452")
        s.rect(x + a // 2 - 2, y - 16, 4, 16, "#a89a74")
        s.rect(x + 3, y - 6, 6, 2, "#4a3c28")
    for _ in range(22):
        x, y = r.randint(170, 620), r.randint(304, 356)
        s.rect(x, y, 2, 1, r.choice(["#c8ccc4", "#b06050", "#c0a850"]))
    for x, y in ((222, 346), (258, 350), (292, 342)):
        s.rect(x, y - 4, 12, 5, "#0c0d11")
        s.rect(x + 1, y - 3, 8, 3, "#7a5a34")
        s.rect(x + 1, y - 3, 8, 1, "#a8824c")
        s.rect(x + 9, y - 3, 2, 3, "#a8aca8")
    s.splat(330, 330, 8, "#4a1016", False)
    return s.im


# --- 등불과 쉬는 동료 ---------------------------------------------------

PAL = {".": None, "o": "#0c0b10", "k": "#23242c", "K": "#3a3c48", "w": "#6a6c78", "y": "#e8a23c", "b": "#5c4028", "B": "#7e5a38", "t": "#a88254",
       "c": "#c8b08a", "g": "#8a8f98", "G": "#5a5f68", "n": "#28324c", "N": "#3c4c70", "m": "#526692", "v": "#1e2026", "V": "#30343c", "s": "#a87c60", "S": "#c89a78",
       "r": "#8e2a28", "h": "#d0ccba", "H": "#a29c88", "e": "#3a2c22", "E": "#584434", "f": "#ffd98a", "F": "#ffb347", "x": "#4a3222"}

LAMP = """
.....oo.....
....o..o....
...o....o...
...oooooo...
..oGgggGGo..
..oooooooo..
...ohffHo...
..oHfffFHo..
..oFfffFFo..
..oFffhFFo..
..oFffhFFo..
..oHFffFHo..
...oHFFHo...
..oooooooo..
..oGgGGGGo..
.oGggGGGGGo.
.oooooooooo.
"""

CROW = """
.......oooo...
......okkKKo..
.....okkkykoo.
.....okkkkkGGo
....okKkkkoooo
...okKKkkko...
..okKwKKkko...
..okKKKkkko...
.okKwKKkkko...
.okKKKkkko....
.okkKKkkko....
okkkkkkko.....
okkoookko.....
okko.obo......
oko..obo......
.o...ooo......
"""

OWL = """
.oo......oo.
obBo....oBbo
obBBooooBBbo
obBccBBccBbo
obccccccccbo
obcoocyoocbo
obccccyoccbo
.obBccccBbo.
obBBtcctBBbo
obBtcttctBbo
obBBtcctBBbo
obBtcttctBbo
.obBtccttbo.
.obbBttBbbo.
..oobbbbo...
...oyooyo...
...ooo.ooo..
"""

BOAR = """
.................ox..ox...................
............oxoooxexxexxoo................
.........ooexeeexeeexeeexxoo..............
.......ooeeEEeeEEeEEeeeEeexxoo............
......oeEEEEEEEEEEEEEEEEEeeexxo...........
.....oeEBBEEEEEEBBEEEEEEEEEeeexoooo.......
....oeEBBBEEEEEBBBBEEEEEEEEEeeexeexoo.....
....oeEBEEEEEEBBBBEEEEEEEEEEEEeeeeEexo....
...oeEEEEEEEEEBBEEEEEEEEEEEEEEEeeEEEEeoo..
...oeEEEEEEEEEEEEEEEEEEEEEEEEEEEEEooEEEEo.
...oeEEEEEEEEEEEEEEEEEEEEEEeeEEEEEEEEEBBBo
...oeeEEEEEEEEEEEEEEEEEEEEeeeEEEEEEhEEBoBo
...oeeeEEEEEEEEEEEEEEEEEEeeeeeEEEEhhEEEBBo
....oeeeeEEEEeeeeeeeEEEEeeoeeeeeEEEhEeeoo.
.....ooeeeeeeeeooooeeeeeeoooooeeeeeeoooo..
.......oooooooo....ooooooo...ooooooo......
"""

ALLY = """
................oooooo................
...............onNNNNnoo..............
..............onNNmNNNNno.............
..............onnnnnnnnnnoo...........
..............ovvvvvvvvvvvvo..........
..............osSSSSSsso..............
..............osSoSSSoso..............
..............osSSSSSSso..............
..............oxsSSSSsxo..............
...............oxxxrxxo...............
..............ooosssso................
.............onNvooooovo..............
............onNNvvVVvvvno.............
...........onNNvvVVVVvvNno............
...........onNNvVVVVVvvNNno...........
..........onNmNvVVVVVvvnNNo...........
..........onNNnvVwwVVvvonNNo..........
..........onNNnvVwwVVvvoonNNo.........
..........onNNovvVVVvvvo.onNNo........
..........onNNovvVVVVvvo..onNNo.......
..........onNNnovvVVvvvooooonSso......
...........onNNnovvvvvvoonnnSSso......
...........oonNNNNsSsoonNNNNNnoo......
..........onnoonNNsSSsoNNmNNNNnno.....
..........onNNnnoooooonNNNNhhhNNno....
..........onNNNNNNnnnNNNNNhhrhhNNnnoo.
...........onNNNNNNNNNNNNnhhrrhnNNNNno
............oonnNNmNNNNNNNnhhhHonNNNNo
.........oooooooonnnnnnnnnnnoooooonnNo
......ooonnnnNNNNNNNNNNNNNNnnooooovvvo
.....oGVvnNNNNNNmmNNNNNNNNNNnnovVVVVvo
.....oGVvvnnnnnnnnnnnnnnnnnnnooovvvvvo
......ooooooooooooooooooooooo..oooooo.
"""


def sprite(art):
    rows = art.strip("\n").split("\n")
    w = max(map(len, rows))
    a = np.zeros((len(rows), w, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, q in enumerate(row):
            if PAL[q]:
                a[y, x] = [int(PAL[q][i:i + 2], 16) for i in (1, 3, 5)] + [255]
    return Image.fromarray(a, "RGBA")


def bits():
    """등불, 까마귀, 부엉이, 멧돼지, 생존자를 한 줄로. 자리는 scripts/hideout.gd 의 BITS"""
    out, x = Image.new("RGBA", (128, 40)), 0
    for art in (LAMP, CROW, OWL, BOAR, ALLY):
        im = sprite(art)
        out.paste(im, (x, 0))
        print((x, 0, *im.size))
        x += im.size[0] + 2
    return out


if __name__ == "__main__":
    for name, draw in (("city", city), ("subway", subway), ("hospital", hospital)):
        draw().convert("RGB").save(ART / f"hideout_{name}.png")
    bits().save(ART / "hideout_bits.png")
