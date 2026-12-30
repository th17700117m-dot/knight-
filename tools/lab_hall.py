"""30일의 지하 실험실. 불 꺼진 배양 홀이 벽 너머로 깊이 이어지고, 구역마다 빛의 색이 다르다.

수술실(누런 수술등), 배양 수조(청록), 살덩이(붉은 주머니), 관찰실(푸른 화면). 나머지 구간은 scene_lab.py 의 물건을 쓴다.
far(먼 홀), mid(가까운 홀의 그림자), near(벽과 바닥). 수조의 액체와 관찰실 안은 lab_room.png 에 따로 두고 backdrop.gd 가 뒤에서 그린다.
"""
import math
import random

import numpy as np
from PIL import Image

import lab_beings
from gen_scenes import OFF, WORLD, shade
from pixel import ART, blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (G, TINY, TOP, W, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha, shoe, surface)
from scene_lab import bench, biohazard, dead, fridge, radio_desk, zone

TANKS = [776, 862, 992]  # 가운데 것은 안에서 깨졌다
BROKEN = 862
TW, TT, TB = 66, 60, 182  # 수조 유리의 너비, 위, 아래
FLESH = 1112
EYES = (1178, 60, 124, 70)  # 관찰실 창
HALL = (738, 44, 302, 160)  # 벽이 뜯겨 홀이 보이는 자리
OPER = (596, 50, 122, 160)
TEAL = (0.3, 1.0, 0.86)
AMBER = (1.0, 0.8, 0.5)
BLOOD = (1.0, 0.24, 0.16)
BLUE = (0.42, 0.68, 1.0)
CREAM = (1.0, 0.9, 0.7)


# --- 먼 홀 ---------------------------------------------------------------

def pod(s, x, y, w, h, k, r, on=True):
    """멀리 늘어선 수조 하나. (x, y) 는 바닥 가운데. k: 멀수록 흐린 정도"""
    cap, body = shade("#1a2c34", k), shade("#0e1a20", k)
    s.rect(x - w / 2 - 1, y - h, w + 2, max(2, h * 0.09), cap)
    s.rect(x - w / 2 - 1, y - h, w + 2, 1, shade("#3c5c66", k))
    s.rect(x - w / 2 - 2, y - h * 0.16, w + 4, h * 0.16, cap)
    s.rect(x - w / 2 - 2, y - h * 0.16, w + 4, 1, shade("#3c5c66", k))
    top, n = y - h * 0.91, h * 0.75
    for q in range(int(n)):
        t = q / n
        c = shade("#2f9c92", k * (1.05 - 0.62 * t)) if on else body
        s.rect(x - w / 2, top + q, w, 1, c)
    if on:
        a = r.random() * 6
        s.rect(x - w / 2, top, 1, n, shade("#5cc8b4", k * 0.9))
        s.rect(x + w / 2 - 2, top, 2, n, shade("#134a4c", k))
        d = shade("#07181c", k * 1.4)  # 안에 떠 있는 몸
        s.oval(x + math.sin(a), top + n * 0.24, max(1, w * 0.15), max(1, w * 0.18), d)
        s.poly([(x - w * 0.24, top + n * 0.4), (x + w * 0.24, top + n * 0.38), (x + w * 0.14, top + n * 0.68), (x + w * 0.1, top + n * 0.95), (x - w * 0.12, top + n * 0.93), (x - w * 0.14, top + n * 0.66)], d)
        s.line(x - w * 0.2, top + n * 0.42, x - w * 0.32, top + n * 0.72, d, max(1, int(w * 0.09)))
        s.line(x, y - h, x + math.sin(a), top + n * 0.2, d)
    elif r.random() < 0.6:  # 깨져 나간 유리
        s.line(x - w * 0.4, top + 2, x - w * 0.1, top + n * 0.4, shade("#2c4c54", k))
        s.line(x + w * 0.4, top + n * 0.9, x + w * 0.1, top + n * 0.6, shade("#2c4c54", k))


def far():
    """끝이 안 보이는 배양 홀. 두 층으로 늘어선 수조와 돌지 않는 환풍기"""
    w, h = 1500, 460
    xx, yy = grid(w, h)
    t = np.clip((yy - TOP - 30) / 170, 0, 1)[..., None]
    a = np.array(rgb("#070b12"), float) * (1 - t) + np.array(rgb("#1a3a40"), float) * t
    a *= (0.7 + 0.6 * blotch(xx, yy * 2, 60, 3))[..., None]
    a = np.floor(a / 4 + ((xx + yy) % 2)[..., None] * 0.5) * 4
    s = Room(w, h, 0, -TOP, 5)
    s.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"))
    r = s.r
    for x in range(20, w, 150):  # 안쪽 벽의 기둥과 붉은 비상등
        s.rect(x, 20, 9, 170, "#0a1218")
        s.rect(x, 20, 1, 170, "#1c323a")
    for x in range(95, w, 300):  # 커다란 환풍기. 너머가 붉다
        for q, c in ((27, "#0a1016"), (25, "#2a3a40"), (23, "#0a0e14"), (22, "#3a1216"), (18, "#5c1a1a"), (12, "#84281e")):
            s.oval(x, 66, q, q, c)
        for k in range(5):
            b = k / 5 * math.tau + x
            s.poly([(x, 66), (x + math.cos(b) * 22, 66 + math.sin(b) * 22), (x + math.cos(b + 0.62) * 22, 66 + math.sin(b + 0.62) * 22)], "#0a0c12")
        s.oval(x, 66, 5, 5, "#1a2228")
        for k in range(-20, 21, 8):
            s.rect(x + k, 42, 1, 48, "#141c22")
    for x in range(8, w, 17):  # 위층의 작은 수조들
        if x % 300 in range(60, 130):
            continue
        pod(s, x, 118, 9, 28, 0.86, r, r.random() < 0.72)
    s.rect(0, 118, w, 4, "#0a1116")
    s.rect(0, 118, w, 1, "#36545c")
    for x in range(0, w, 6):
        s.rect(x, 109, 1, 9, "#152329")
    s.rect(0, 109, w, 1, "#2c464e")
    for x in range(12, w, 27):  # 아래층
        pod(s, x + r.randint(-2, 2), 176, 14, 46, 1.2, r, r.random() < 0.76)
    for q in range(60):  # 홀 바닥에 번진 빛
        s.rect(0, 176 + q, w, 1, shade("#1c4c4c", 0.9 - q * 0.013) if q % 3 else shade("#10292d", 0.9))
    save_alpha(s, "lab_far.png", 0.3)
    return s.im


def mid():
    """홀 안쪽의 그림자: 구부정한 기둥, 매달린 자루, 서 있는 무언가"""
    w, h = 1910, 460
    s = Room(w, h, 0, -TOP, 6)
    r = s.r
    ink, rim = "#080d13", "#2c5c5c"
    for x in range(40, w, 118):
        k = r.random()
        if k < 0.42:  # 큰 수조. 꺼졌거나 희미하다
            pod(s, x, 200, 34, 112, 0.92 if k < 0.26 else 0.8, r, k < 0.26)
            s.line(x, 88, x + 4, -20, "#0c141a", 5)
        elif k < 0.72:  # 천장에서 늘어진 자루들
            for q in range(r.randint(1, 3)):
                a, y = x + q * 20 - 14, r.randint(62, 92)
                s.line(a, -30, a, y, "#121c22")
                s.poly([(a - 2, y), (a + 3, y), (a + 8, y + 12), (a + 7, y + 42), (a + 2, y + 52), (a - 5, y + 48), (a - 8, y + 26), (a - 6, y + 10)], ink)
                s.line(a - 2, y, a - 7, y + 11, rim)
                s.line(a - 7, y + 11, a - 8, y + 30, rim)
                s.rect(a - 3, y + 20, 8, 1, "#16262c")
        else:
            s.rect(x - 9, -100, 18, 310, ink)
            s.rect(x - 9, -100, 1, 310, rim)
            for y in range(-90, 200, 22):
                s.rect(x - 6, y, 2, 2, "#1c343a")
    for x in range(120, w, 236):  # 수조 사이에 서서 이쪽을 보는 것
        x += r.randint(-20, 20)
        y = 196
        n = r.uniform(0.9, 1.15)
        P = lambda pts: [(x + a * n, y + b * n) for a, b in pts]
        s.poly(P([(-6, 0), (-7, -28), (-10, -44), (-9, -55), (-3, -59), (4, -59), (9, -54), (10, -40), (7, -26), (6, 0), (2, 0), (0, -24), (-2, 0)]), ink)
        s.poly(P([(-9, -54), (-13, -36), (-14, -14), (-11, -12), (-9, -34)]), ink)
        s.poly(P([(9, -54), (13, -38), (15, -10), (11, -9), (9, -34)]), ink)
        s.oval(x + 2 * n, y - 64 * n, 5 * n, 6 * n, ink)
        s.line(x - 9 * n, y - 54 * n, x - 13 * n, y - 36 * n, rim)
        for q in (0, 4):
            s.rect(x + q, y - 65 * n, 1, 1, "#e8c868")
    s.rect(0, 196, w, 60, "#0a1014")
    s.rect(0, 196, w, 1, "#1f3c40")
    save_alpha(s, "lab_mid.png", 0.1)
    return s.im


# --- 뒤에서 그리는 것 -------------------------------------------------------

def liquid():
    """수조 속 액체. 위에서 내려온 빛이 계단지며 어두워진다"""
    w, h = TW, TB - TT
    xx, yy = grid(w, h)
    t = yy / h
    edge = np.abs(xx - w / 2 + 0.5) / (w / 2)
    v = 1.08 - 0.72 * t - 0.42 * edge ** 3
    v += 0.16 * np.clip(1 - np.abs(xx - w / 2 - (yy - 10) * 0.05) / (8 + yy * 0.2), 0, 1) * (1 - t)  # 빛줄기
    v += 0.1 * (blotch(xx, yy * 2, 17, 4) - 0.5)
    v = np.floor(v * 9 + ((xx + yy) % 2) * 0.5) / 9
    ramp = np.array([rgb(c) for c in ("#05161b", "#0a2a30", "#124349", "#1c6263", "#2c8580", "#49aa9a", "#7accb0")], float)
    q = np.clip(v, 0, 1.1) / 1.1 * 5.4
    i = np.clip(q.astype(int), 0, 5)
    a = ramp[i] + (ramp[i + 1] - ramp[i]) * (q - i)[..., None]
    return Image.fromarray(np.dstack([a, np.full((h, w), 255.0)]).astype(np.uint8), "RGBA")


def watchers(n):
    """관찰실 안. n: 0 비었다, 1 셋이 멀리 서 있다, 2 둘이 다가왔다, 3 하나가 유리에 붙었다"""
    w, h = EYES[2], EYES[3]
    xx, yy = grid(w, h)
    d = np.hypot(xx - 74, (yy - 8) * 1.2)
    v = np.clip(1 - d / 92, 0, 1)
    v = np.floor(v * 9 + ((xx + yy) % 2) * 0.5) / 9
    a = np.array(rgb("#080c14"), float) + (np.array(rgb("#3f6a94"), float) - np.array(rgb("#080c14"), float)) * v[..., None]
    s = Room(w, h, 0, 0, 5)
    s.im.paste(Image.fromarray(a.astype(np.uint8)).convert("RGBA"))
    s.rect(54, 4, 40, 2, "#a8d0ec")  # 안쪽 등
    s.rect(0, 58, w, 12, "#0a1018")
    s.rect(0, 58, w, 1, "#28425c")
    s.rect(8, 16, 26, 42, "#0e1622")  # 약장과 문
    s.rect(8, 16, 26, 1, "#34526e")
    for j in range(3):
        s.rect(10, 24 + j * 11, 22, 1, "#24384c")
        for k in range(5):
            s.rect(11 + k * 4, 20 + j * 11, 2, 4, "#1c3044")
    s.rect(98, 18, 20, 40, "#060a10")
    s.rect(98, 18, 20, 1, "#2c4662")
    s.splat(84, 30, 9, "#20161e")
    ink = "#04060b"

    def man(x, y, k, lean=0, hands=False):
        P = lambda pts: [(x + (p + lean * -q * 0.02) * k, y + q * k) for p, q in pts]
        s.poly(P([(-7, 0), (-7, -26), (-11, -42), (-9, -52), (-3, -55), (4, -55), (10, -51), (11, -40), (7, -26), (7, 0)]), ink)
        s.poly(P([(-6, -58), (-5, -66), (0, -69), (5, -66), (6, -58), (3, -53), (-3, -53)]), ink)
        if not hands:
            s.poly(P([(-9, -51), (-14, -34), (-14, -12), (-11, -12), (-8, -34)]), ink)
            s.poly(P([(9, -51), (14, -34), (15, -10), (11, -10), (8, -34)]), ink)
        s.line(*P([(-9, -52)])[0], *P([(-3, -55)])[0], "#4a7296")
        s.line(*P([(-5, -66)])[0], *P([(1, -69)])[0], "#4a7296")
        for q in (-2.4, 2.4):
            s.rect(*P([(q, -62)])[0], 1 if k < 1.2 else 2, 1, "#d8ecf4")
    if n == 1:
        for x, k, e in ((52, 0.74, 0), (72, 0.8, 1), (92, 0.7, -1)):
            man(x, 60, k, e)
    elif n == 2:
        man(48, 74, 1.02, 2)
        man(94, 70, 0.92, -2)
    elif n == 3:
        man(70, 96, 1.36, 1, True)
        for x, q in ((44, 1), (98, -1)):  # 유리에 댄 두 손
            s.line(70 - q * 14, 34, x, 40, ink, 6)
            s.oval(x, 33, 5, 5, "#24384a")
            for k in range(4):
                s.line(x - 4 + k * 2.6, 31, x - 6 + k * 4, 21 + abs(k - 1.5) * 2, "#24384a", 2)
            s.oval(x, 33, 3, 3, "#486a84")
        s.oval(70, 18, 3, 4, "#000000")
    return s.im


def rooms():
    out = Image.new("RGBA", (EYES[2] * 4 + TW, max(EYES[3], TB - TT)))
    for n in range(4):
        out.paste(watchers(n), (n * EYES[2], 0))
    out.paste(liquid(), (EYES[2] * 4, 0))
    out.save(ART / "lab_room.png")
    return out


# --- 가까운 벽 -------------------------------------------------------------

def pipe(s, x0, x1, y, h, c, seam=74, off=0):
    """녹슨 굵은 관. 이음매와 새어 흐른 자국까지"""
    r = s.r
    for k in range(h):
        t = k / h
        s.rect(x0, y + k, x1 - x0, 1, shade(c, (1.0, 1.5, 1.15, 0.95, 0.72, 0.5, 0.36)[min(6, int(t * 7))]))
    s.rect(x0, y - 1, x1 - x0, 1, "#07090d")
    s.rect(x0, y + h, x1 - x0, 1, "#07090d")
    for x in range(int(x0) + off, int(x1), seam):
        s.rect(x - 1, y - 2, 8, h + 4, "#07090d")
        for k in range(h + 2):
            s.rect(x, y - 1 + k, 6, 1, shade(c, 1.35 - 1.0 * k / (h + 2)))
        for q in range(1, h, 4):
            s.rect(x + 2, y + q, 2, 1, shade(c, 0.4))
    for _ in range(int((x1 - x0) / 26)):  # 벗겨진 칠과 녹
        a, q = r.uniform(x0, x1 - 16), r.randint(1, max(2, h - 4))
        n = r.randint(4, 15)
        s.rect(a, y + q, n, 2, "#6e4028")
        s.rect(a + 2, y + q + 1, n * 0.6, 1, "#8c5834")
        if r.random() < 0.5:
            s.rect(a + 3, y + h, 1, r.randint(4, 20), "#3c2620")


def cable(s, x0, y0, x1, y1, sag, c="#0b0e13", w=2):
    n = max(4, int(abs(x1 - x0) / 3))
    p = [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n + math.sin(k / n * math.pi) * sag) for k in range(n + 1)]
    for a, b in zip(p, p[1:]):
        s.line(*a, *b, "#05070a", w + 1)
    for a, b in zip(p, p[1:]):
        s.line(a[0], a[1] - 1, b[0], b[1] - 1, shade(c, 2.6))


def wall(s):
    """물이 스민 콘크리트와 아래쪽 타일. 곳곳이 뜯겨 철근과 벽돌이 드러났다"""
    s.im.paste(surface(W, G - 41, "#646a72", 66, 54, 101, shift=False, lost=0.0, dirt=1.35, under="#4a3a36"), (0, TOP + 41))
    s.im.paste(surface(W, 58, "#4e6a68", 11, 9, 77, lost=0.07, dirt=1.4, under="#3c332e"), (0, TOP + 152))
    r = s.r
    s.rect(-OFF, 150, W, 2, "#262d32")
    s.rect(-OFF, 149, W, 1, "#8a9696")
    for x in range(-OFF, W, 22):  # 노랑과 검정 띠. 거의 지워졌다
        for q in range(4):
            if r.random() < 0.7:
                s.rect(x + q, 144 + q, r.randint(7, 11), 1, "#8a6c30")
    s.rect(-OFF, G - 5, W, 5, "#2a3134")
    s.rect(-OFF, G - 5, W, 1, "#647272")
    for _ in range(46):
        s.crack(r.randint(20, WORLD), r.randint(50, 150), r.randint(5, 14), "#23282e", 0.9)
    for _ in range(22):  # 뜯긴 자리
        x, y = r.randint(20, WORLD), r.randint(60, 128)
        n = r.randint(9, 20)
        s.poly(blob(r, x, y, n + 2, n * 0.7 + 2, 14), "#23262c")
        s.im.alpha_composite(Image.new("RGBA", (1, 1)), (0, 0))
        q = blob(r, x, y + 1, n, n * 0.62, 14)
        s.poly(q, "#5c4038")
        for j in range(int(-n * 0.6), int(n * 0.6), 5):
            m = math.sqrt(max(0, 1 - (j / (n * 0.66)) ** 2)) * n * 0.86
            s.rect(x - m, y + j, m * 2, 1, "#33262a")
            for i in range(int(-m), int(m), 10):
                s.rect(x + i + (j // 5 % 2) * 5, y + j, 1, 5, "#33262a")
        s.bars(x, y - n * 0.4, 2)
    for _ in range(60):  # 흘러내린 물때
        x, y = r.randint(0, WORLD), r.randint(42, 90)
        n = r.randint(18, 70)
        for k in range(n):
            if r.random() < 0.9 - k / n * 0.7:
                s.rect(x + (k % 13 == 0), y + k, 1 + (k < n * 0.4), 1, "#39423f" if x % 3 else "#4c382e")


def ceiling(s):
    s.rect(-OFF, -TOP, W, TOP + 42, "#0c0f15")
    r = s.r
    for x in range(-90, WORLD + 100, 62):  # 천장 보
        s.rect(x, -TOP, 14, 140, "#171c24")
        s.rect(x, -TOP, 1, 140, "#2c3640")
    pipe(s, -OFF, WORLD + 100, -74, 28, "#4c5258", 92, 30)
    pipe(s, -OFF, WORLD + 100, -30, 16, "#5a3e34", 66, 12)
    pipe(s, -OFF, WORLD + 100, 2, 20, "#48565c", 86, 44)
    pipe(s, -OFF, WORLD + 100, 26, 7, "#6a5234", 58, 20)
    s.rect(-OFF, 38, W, 5, "#06080c")
    s.rect(-OFF, 37, W, 1, "#3c464e")
    for x in range(-60, WORLD, 97):
        cable(s, x, 34 + r.randint(-6, 0), x + r.randint(60, 120), 36, r.randint(6, 20), r.choice(["#0e1218", "#281418", "#0f1c26"]))


def rib(s, x, w=20, top=-TOP):
    """굵은 철골 기둥. 대못과 녹, 아래는 휘었다"""
    with s.bit(x, top, x + w, G + 3, (6, 3)) as b:
        b.rect(x, top, w, G - top + 2, "#4a4e54")
        b.rect(x, top, 2, G - top, "#8a9292")
        b.rect(x + 5, top, w - 10, G - top, "#2c3036")
        b.rect(x + 5, top, 1, G - top, "#15181d")
        b.rect(x + w - 5, top, 1, G - top, "#6c7476")
        b.rect(x + w - 1, top, 1, G - top, "#1c1f24")
        for y in range(top + 6, G, 17):
            for a in (2, w - 4):
                b.rect(x + a, y, 2, 2, "#8c9494")
                b.rect(x + a + 1, y + 1, 1, 1, "#1c1f24")
        for y in range(-80, G, 58):
            b.box(x - 2, y, w + 4, 8, "#565a5e")
        for _ in range(26):
            y = b.r.randint(top, G - 6)
            b.rect(x + b.r.randint(0, w - 6), y, b.r.randint(2, 6), b.r.randint(1, 3), b.r.choice(["#6e4028", "#54301f", "#8c5834"]))
        b.rect(x - 4, G - 6, w + 8, 8, "#3a3e44")
        b.rect(x - 4, G - 6, w + 8, 1, "#7c8486")


def torn(s, x, y, w, h):
    """벽이 뜯겨 나간 구멍. 가장자리에 콘크리트 살과 철근이 남는다"""
    r = random.Random(21)
    top = [(x + k * 7, y + r.randint(0, 9)) for k in range(int(w / 7) + 1)]
    for k, (a, b) in enumerate(zip(top, top[1:])):
        s.poly([(a[0], y - 8), (b[0], y - 8), (b[0], b[1] + 5), (a[0], a[1] + 5)], "#2a2c32")
        s.poly([(a[0], y - 8), (b[0], y - 8), (b[0], b[1] + 2), (a[0], a[1] + 2)], "#75706c")
    for k in range(int(a[0])):
        pass
    mask = [(x, y + h)] + top + [(x + w, y + h)]
    lay = Image.new("L", s.im.size)
    from PIL import ImageDraw
    ImageDraw.Draw(lay).polygon([(p + s.off, q - s.y0) for p, q in mask], fill=255)
    im = np.array(s.im)
    im[np.array(lay) > 0] = 0
    s.im.paste(Image.fromarray(im, "RGBA"), (0, 0))
    for k in range(9):
        a = x + 12 + k * (w - 20) / 9 + r.randint(-6, 6)
        s.bars(a, y + 5, 1, "#7c5038")
    # 홀 쪽 난간
    s.rect(x, G - 24, w, 2, "#2c3a40")
    s.rect(x, G - 24, w, 1, "#5c7478")
    s.rect(x, G - 13, w, 1, "#26343a")
    for a in range(int(x) + 8, int(x + w), 26):
        s.rect(a, G - 24, 2, 24, "#202c32")
    s.rect(x, G - 5, w, 5, "#1a2226")
    s.rect(x, G - 5, w, 1, "#4c6064")


def tank(st, x, no):
    """천장까지 닿는 배양 수조. 유리 안은 비워 두고 뒤에서 그린다"""
    s, em, r = st.s, st.em(), st.s.r
    broken = x == BROKEN
    a, w = x - TW // 2, TW
    # 위 뚜껑과 관
    with s.bit(a - 8, -TOP, a + w + 8, TT + 8, (6, 4)) as b:
        for q, n, c in ((-20, 9, "#5a3e34"), (-4, 12, "#3c4a50"), (16, 7, "#4c5258")):
            for k in range(n):
                b.rect(x + q + k, -TOP, 1, TOP + 40, shade(c, (1.5, 1.2, 1.0, 0.75, 0.5)[min(4, k * 5 // n)]))
            b.rect(x + q - 2, 28, n + 4, 5, shade(c, 1.2))
            b.rect(x + q - 2, 32, n + 4, 1, shade(c, 0.4))
        for y0, y1, e, c in ((36, 46, 2, "#4a565c"), (46, 60, 6, "#5c686c")):
            for k in range(-e, w + e):
                t = (k + e) / (w + e * 2)
                b.rect(a + k, y0, 1, y1 - y0 + round(math.sin(t * math.pi) * 4), shade(c, (0.5, 1.0, 1.5, 1.2, 1.0, 0.85, 0.7, 0.5, 0.36)[int(t * 9)]))
        for k in range(8):
            b.rect(a - 1 + k * 9, 52, 3, 3, "#20282c")
            b.rect(a - 1 + k * 9, 52, 2, 1, "#a4b0b0")
        b.rect(a - 5, 48, w + 10, 1, "#99a6a6")
        for _ in range(12):
            b.rect(a + r.randint(-4, w - 4), r.randint(38, 58), r.randint(2, 7), r.randint(1, 3), r.choice(["#6e4028", "#54301f"]))
    # 유리
    s.hole(a, TT, w, TB - TT)
    if broken:
        s.rect(a, TT, w, TB - TT, (8, 20, 24, 214))
    for k in range(w):  # 둥근 뚜껑 아랫변
        t = k / w
        s.rect(a + k, TT, 1, round(math.sin(t * math.pi) * 4) + 1, "#0b1114")
    if not broken:
        for q, n, c in ((0, 2, (6, 24, 28, 230)), (2, 3, (150, 236, 214, 150)), (6, 1, (150, 236, 214, 90)), (w - 9, 1, (150, 236, 214, 70)), (w - 5, 2, (120, 210, 196, 120)), (w - 2, 2, (6, 24, 28, 230))):
            s.rect(a + q, TT + 6, n, TB - TT - 8, c)
        for q in range(7):  # 비스듬한 반사
            s.rect(a + 12 + q, TT + 14 + (6 - q) * 5, 2, 10, (190, 250, 232, 58))
        for _ in range(26):  # 안쪽에 낀 때
            s.rect(a + r.randint(4, w - 8), TB - r.randint(2, 18), r.randint(2, 6), 1, (18, 54, 48, 200))
        if no == 2:  # 금이 가기 시작했다
            s.crack(a + 40, TT + 66, 9, "#c8f4e4", 1.0)
            s.crack(a + 40, TT + 66, 7, "#8cd0c0", -0.8)
    else:
        jag = [(0, 0), (0, 74), (6, 58), (10, 66), (14, 36), (19, 46), (23, 20), (30, 31), (35, 12), (41, 26), (46, 15), (52, 44), (56, 34), (60, 62), (66, 78), (66, 0)]
        for p, q in zip(jag[1:], jag[2:-1]):  # 위에 남은 유리
            s.line(a + p[0], TT + 6 + p[1], a + q[0], TT + 6 + q[1], "#9fe0d0")
            s.line(a + p[0], TT + 7 + p[1], a + q[0], TT + 7 + q[1], "#3c7470")
        low = [(0, 122), (0, 92), (7, 101), (12, 88), (18, 106), (28, 111), (38, 108), (45, 114), (54, 100), (59, 106), (66, 90), (66, 122)]
        s.poly([(a + p, TT + q) for p, q in low], "#0f3a3c")
        for p, q in zip(low[1:], low[2:-1]):
            s.line(a + p[0], TT + p[1], a + q[0], TT + q[1], "#b4f0e0")
            s.line(a + p[0], TT + 1 + p[1], a + q[0], TT + 1 + q[1], "#58a098")
        s.rect(a + 2, TB - 9, w - 4, 7, "#1c5c58")  # 남은 액체
        s.rect(a + 2, TB - 9, w - 4, 1, "#6cc4b0")
        for q, n in ((-13, 44), (-4, 66), (7, 38), (15, 56)):  # 끊긴 관
            cable(s, x + q, TT + 4, x + q + r.randint(-7, 7), TT + n, 0, "#1c3034", 3)
            s.rect(x + q - 1, TT + n, 3, 2, "#a4524c")
        s.hand(a + 47, TB - 28, "#7c2c2e")
        s.hand(a + 12, TB - 44, "#5c2024")
    # 받침
    with s.bit(a - 9, TB - 4, a + w + 9, G + 6, (6, 2)) as b:
        for y0, y1, e, c in ((TB, TB + 7, 4, "#5c686c"), (TB + 7, G + 4, 8, "#414c52")):
            for k in range(-e, w + e):
                t = (k + e) / (w + e * 2)
                d = round(math.sin(t * math.pi) * 4)
                b.rect(a + k, y0 - 3 + d, 1, y1 - y0, shade(c, (0.5, 1.0, 1.5, 1.2, 1.0, 0.85, 0.7, 0.5, 0.36)[int(t * 9)]))
        for _ in range(16):
            b.rect(a + r.randint(-6, w - 2), r.randint(TB + 4, G), r.randint(2, 7), r.randint(1, 3), r.choice(["#6e4028", "#54301f"]))
        b.rect(x - 15, TB + 12, 30, 12, "#0c1215")
        b.rect(x - 15, TB + 12, 30, 1, "#04070a")
    e = em
    if broken:
        e.text(x - 12, TB + 13, "이탈", "#ff5038", TINY)
    else:
        for k in range(26):
            v = {6: -2, 7: 4, 8: -3, 17: -2, 18: 4, 19: -3}.get(k, 0)
            e.rect(x - 13 + k, TB + 18 + v, 1, 1 if v == 0 else 2, "#5cf0c0")
        for k in range(w):  # 뚜껑 밑의 등
            t = k / w
            e.rect(a + k, TT + round(math.sin(t * math.pi) * 4) + 1, 1, 1, "#c8fff0" if 0.12 < t < 0.88 else "#4c9c90")
    for k, c in enumerate(("#ff4838", "#ffb040") if broken else ("#4cf0a0", "#207050")):
        e.rect(x + 20 + k * 4, TB + 14, 2, 2, c)
    s.text(x - 30, TB + 14, "T%d" % no, "#a8b8b4", TINY)
    if not broken:
        st.light(x, 122, 120, 0.62, TEAL)
        st.light(x, G + 22, 92, 0.6, TEAL)
    else:
        st.light(x, 172, 46, 0.4, TEAL)


def theatre(st):
    """수술실. 등 하나만 남아 결박대가 있는 수술대를 비춘다"""
    s, em, r = st.s, st.em, st.s.r
    x, y, w, h = OPER
    s.im.paste(surface(w, h - 26, "#7c8c84", 8, 8, 55, lost=0.05, dirt=1.5, under="#40342e"), (x + OFF, y + TOP))
    s.poly([(x, y), (x + 14, y + 8), (x + 14, G - 24), (x, G)], "#39433f")  # 왼쪽 옆벽
    for q in range(1, 9):
        s.line(x, y + q * 17, x + 14, y + 8 + q * 14.6, "#28302e")
    s.line(x + 14, y + 8, x + 14, G - 24, "#1c2222")
    s.poly([(x, G), (x + 14, G - 26), (x + w, G - 26), (x + w, G)], "#4a5450")  # 안쪽 바닥
    for q in range(8):
        s.line(x + 14 + q * 14, G - 26, x + q * 18 - 4, G, "#333c3a")
    for q in (G - 18, G - 9):
        s.rect(x + 6, q, w - 6, 1, "#333c3a")
    s.poly(blob(r, x + 66, G - 9, 40, 7, 22), "#3c1216")
    s.poly(blob(r, x + 62, G - 9, 22, 4, 16), "#5a1a1c")
    # 엑스레이 판독등: 사람 뼈가 아니다
    with s.bit(x + 20, y + 16, x + 52, y + 56) as b:
        b.box(x + 20, y + 16, 31, 39, "#59645f")
        b.rect(x + 22, y + 18, 27, 34, "#16242c")
    e = em()
    e.rect(x + 22, y + 18, 27, 34, "#1f4c66")
    e.rect(x + 23, y + 19, 25, 32, "#173848")
    c = "#9cd4e8"
    e.oval(x + 33, y + 25, 4, 4, c)
    e.rect(x + 31, y + 25, 2, 2, "#173848")
    e.rect(x + 34, y + 25, 2, 2, "#173848")
    for q in range(18):
        e.rect(x + 34 + math.sin(q * 0.4) * 1.6, y + 30 + q, 2, 1, c if q % 2 else "#4c88a4")
    for q in range(5):
        e.line(x + 34, y + 32 + q * 2, x + 27 + q % 2, y + 35 + q * 2, "#78b0c8")
        e.line(x + 35, y + 32 + q * 2, x + 42 - q % 2, y + 35 + q * 2, "#78b0c8")
    for q in range(3):  # 너무 긴 손가락
        e.line(x + 42, y + 34, x + 46 - q * 2, y + 48 + q, "#78b0c8")
    st.light(x + 36, y + 36, 46, 0.35, BLUE)
    # 벽을 타고 올라간 손자국
    for k, (a, q) in enumerate(((64, 74), (73, 60), (66, 45), (77, 31), (70, 17))):
        s.hand(x + a, y + q, shade("#7c2024", 1 - k * 0.06))
    s.splat(x + 98, y + 66, 13, "#5e1a1c")
    # 수액 걸이
    s.line(x + 103, y + 38, x + 103, G - 12, "#a0a8a0")
    s.line(x + 97, y + 38, x + 109, y + 38, "#a0a8a0")
    with s.bit(x + 104, y + 40, x + 113, y + 58, None) as b:
        b.box(x + 105, y + 41, 8, 14, "#7ca094")
        b.rect(x + 106, y + 49, 6, 5, "#8c2c30")
    # 수술대
    tx, ty = x + 22, G - 42
    with s.bit(tx - 6, ty - 26, tx + 86, G - 4, (4, 3)) as b:
        b.rect(tx + 32, ty + 8, 10, 24, "#6c7674")
        b.rect(tx + 32, ty + 8, 2, 24, "#b4beb8")
        b.rect(tx + 38, ty + 8, 1, 24, "#3c4444")
        b.poly([(tx + 18, G - 8), (tx + 24, G - 14), (tx + 50, G - 14), (tx + 56, G - 8)], "#4c5654")
        b.rect(tx + 18, G - 9, 38, 1, "#98a29c")
        b.box(tx, ty + 3, 78, 6, "#8c9690")
        b.rect(tx + 2, ty - 3, 74, 6, "#565046")  # 매트. 가운데가 검게 젖었다
        b.rect(tx + 2, ty - 3, 74, 1, "#a09478")
        b.poly([(tx + 18, ty - 3), (tx + 56, ty - 3), (tx + 60, ty + 3), (tx + 14, ty + 3)], "#541618")
        b.rect(tx + 22, ty - 3, 30, 1, "#94302c")
        for q in (24, 37, 47):
            b.rect(tx + q, ty + 3, 2, 7 + q % 9, "#6c1c1e")
        b.poly([(tx + 58, ty - 3), (tx + 60, ty - 9), (tx + 74, ty - 9), (tx + 76, ty - 3)], "#948a72")  # 베개
        b.rect(tx + 60, ty - 9, 14, 1, "#c8bc9c")
        # 결박대: 하나는 채워진 채, 나머지는 뜯겼다
        for q, n in ((8, 17), (30, 22), (64, 14)):
            b.rect(tx + q, ty - 4, 5, 8, "#5c3c24")
            b.rect(tx + q, ty - 4, 5, 1, "#a87848")
            b.poly([(tx + q, ty + 4), (tx + q + 5, ty + 4), (tx + q + 6, ty + n), (tx + q + 2, ty + n + 3)], "#4c3020")
            b.rect(tx + q + 1, ty + 8, 4, 4, "#c0b078")
            b.rect(tx + q + 2, ty + 9, 2, 2, "#2c1c14")
        b.line(tx + 70, ty - 4, tx + 80, ty - 16, "#5c3c24", 3)  # 뜯겨 솟은 끈
        b.line(tx + 80, ty - 16, tx + 78, ty - 22, "#5c3c24", 2)
    with s.bit(x + 92, G - 42, x + 120, G - 4) as b:  # 도구 쟁반
        b.box(x + 94, G - 38, 26, 3, "#aab4ac")
        b.rect(x + 97, G - 35, 2, 28, "#6c7674")
        b.rect(x + 115, G - 35, 2, 28, "#6c7674")
        b.rect(x + 97, G - 18, 20, 2, "#6c7674")
        for q, n in ((97, 6), (101, 4), (105, 7), (111, 5)):
            b.line(x + q, G - 39, x + q + 3, G - 39 - n, "#d4dcd0")
        b.rect(x + 108, G - 41, 8, 3, "#7c2024")
    # 수술등
    lx, ly = x + 62, y + 24
    with s.bit(lx - 34, 36, lx + 28, ly + 14, (5, 6)) as b:
        b.line(lx + 24, 36, lx + 20, ly - 14, "#8c9690", 3)
        b.line(lx + 20, ly - 14, lx, ly - 8, "#8c9690", 3)
        b.oval(lx + 20, ly - 14, 3, 3, "#c0c8bc")
        b.poly([(lx - 27, ly + 7), (lx - 20, ly - 5), (lx + 14, ly - 9), (lx + 25, ly + 3)], "#6c7672")
        b.line(lx - 20, ly - 5, lx + 14, ly - 9, "#c8d0c4")
        b.poly([(lx - 27, ly + 7), (lx + 25, ly + 3), (lx + 22, ly + 7), (lx - 23, ly + 10)], "#2a302e")
    on = em("lit")
    for q in (-19, -5, 9):
        on.oval(lx + q + 2, ly + 7 - q * 0.06, 5, 2, "#fff2c0")
        on.rect(lx + q, ly + 7 - q * 0.06, 4, 1, "#ffffff")
    st.light(lx, G - 44, 74, 1.05, CREAM, "lit")
    st.light(lx, ly + 34, 60, 0.6, CREAM, "lit")
    # 창틀과 남은 유리
    with s.bit(x - 6, y - 8, x + w + 6, G + 2, (0, 0)) as b:
        for a, q, m, n in ((x - 5, y - 6, w + 10, 7), (x - 5, y, 6, G - y), (x + w - 1, y, 6, G - y)):
            b.box(a, q, m, n, "#4c5458")
    for p in ([(0, 0), (30, 0), (18, 9), (12, 24), (6, 14), (0, 34)], [(w, 0), (w - 36, 0), (w - 26, 8), (w - 19, 26), (w - 11, 13), (w, 46)]):
        q = Image.new("RGBA", s.im.size)
        from PIL import ImageDraw
        ImageDraw.Draw(q).polygon([(x + a + s.off, y + 1 + b - s.y0) for a, b in p], fill=(150, 176, 170, 60))
        s.im.alpha_composite(q)
        for a, b in zip(p[1:], p[2:]):
            s.line(x + a[0], y + 1 + a[1], x + b[0], y + 1 + b[1], "#c4d4cc")
    with s.bit(x + 24, 28, x + 92, 46) as b:
        b.box(x + 26, 30, 62, 14, "#5a2420")
        b.text(x + 37, 32, "처치실 2", "#e0b8a0", TINY)


def observatory(st):
    """관찰실. 금 간 유리 너머가 캄캄하다"""
    s, em, r = st.s, st.em(), st.s.r
    x, y, w, h = EYES
    with s.bit(x - 9, y - 9, x + w + 9, y + h + 9, (6, 5)) as b:
        b.box(x - 8, y - 8, w + 16, h + 16, "#4a525c")
        b.box(x - 4, y - 4, w + 8, h + 8, "#2a3038")
        for a in range(-6, w + 8, 18):
            for q in (y - 7, y + h + 5):
                b.rect(x + a, q, 2, 2, "#98a4ac")
        for _ in range(20):
            b.rect(x + r.randint(-8, w), r.choice([y - 7, y + h + 4]), r.randint(3, 9), 2, "#6e4028")
    s.hole(x, y, w, h)
    s.rect(x + w // 2 - 1, y, 3, h, "#2a3038")
    s.rect(x + w // 2 - 1, y, 1, h, "#66727c")
    for q in range(12):  # 비스듬한 반사
        s.rect(x + 8 + q, y + 4 + (11 - q) * 4, 3, 9, (150, 190, 220, 34))
        s.rect(x + 86 + q, y + 8 + (11 - q) * 4, 2, 9, (150, 190, 220, 34))
    for q in range(9):  # 부딪친 자리에서 퍼진 금
        t = q / 9 * math.tau + 0.3
        a, b = x + 92, y + 30
        for k in range(r.randint(2, 5)):
            c, d = a + math.cos(t) * 7 + r.uniform(-2, 2), b + math.sin(t) * 7 + r.uniform(-2, 2)
            s.line(a, b, c, d, "#b4d4e4" if k < 2 else "#6c8ca0")
            a, b = c, d
    s.oval(x + 92, y + 30, 3, 2, "#e0f4fc")
    for a, q in ((20, 40), (36, 47), (108, 50)):
        s.hand(x + a, y + q, "#6c2024")
    # 제어대와 옛 화면들
    dy = 168
    with s.bit(x - 10, 134, x + w + 12, G + 4, (6, 3)) as b:
        b.poly([(x - 6, dy), (x, dy - 9), (x + w, dy - 9), (x + w + 8, dy)], "#66727a")
        b.rect(x, dy - 9, w, 1, "#aab8bc")
        b.rect(x - 6, dy, w + 14, 4, "#3c464e")
        b.rect(x - 2, dy + 4, w + 6, G - dy - 2, "#2c343c")
        for q in range(4):
            b.box(x + 2 + q * 31, dy + 8, 27, 26, "#38424a")
            for k in range(4):
                b.rect(x + 6 + q * 31, dy + 14 + k * 4, 19, 1, "#161b20")
        for q in range(34):
            b.rect(x + 40 + (q % 17) * 3, dy - 6 + q // 17 * 3, 2, 2, r.choice(["#a4b0ac", "#8c9894", "#a04838", "#b0a068"]))
        for q, n in ((2, 34), (96, 32)):  # 뚱뚱한 화면
            b.box(x + q, dy - 34, n, 27, "#59625c")
            b.rect(x + q, dy - 34, n, 1, "#a0aa9c")
            b.rect(x + q + 3, dy - 31, n - 9, 20, "#080c0e")
            for k in range(3):
                b.rect(x + q + n - 4, dy - 28 + k * 5, 2, 2, "#23282a")
            b.rect(x + q + 6, dy - 7, n - 12, 3, "#3c443e")
    e = em
    for q in range(18):  # 켜져 있는 화면 하나
        e.rect(x + 6, dy - 30 + q, 23, 1, "#0f3040" if q % 2 else "#143c50")
    for u in range(20):
        e.rect(x + 7 + u, dy - 16 - (u / 20) ** 3 * 12, 1, 2, "#ff6048")
    e.rect(x + 7, dy - 29, 11, 1, "#7cc8e0")
    e.rect(x + 7, dy - 27, 7, 1, "#4c90a8")
    for k in range(8):
        a, q = x + 110, dy - 21
        t = k / 8 * math.tau
        s.line(a, q, a + math.cos(t) * 10, q + math.sin(t) * 8, "#5c7078")
    st.light(x + 18, dy - 20, 60, 0.6, BLUE)
    st.light(x + w / 2, y + 26, 100, 0.42, BLUE)
    with s.bit(x + 22, 30, x + 96, 48) as b:
        b.box(x + 30, 32, 62, 14, "#24384c")
        b.text(x + 44, 34, "관찰실", "#b4d4e8", TINY)


def grown(st):
    """살덩이가 파고든 자리. 벽이 갈라지고 붉은 뿌리가 옆으로 뻗는다. 살덩이 자체는 backdrop.gd 가 그린다"""
    s, r = st.s, st.s.r
    for _ in range(26):
        a = r.random() * math.tau
        x, y = FLESH + math.cos(a) * r.uniform(30, 80), 118 + math.sin(a) * r.uniform(30, 74)
        s.crack(x, min(y, 200), r.randint(6, 14), "#15131a", 0.8 if y > 118 else -0.6)
    for k in range(15):  # 가는 뿌리
        a = -math.pi * k / 14
        x, y = FLESH + math.cos(a) * 58, 150 + math.sin(a) * 84
        n = r.randint(12, 26)
        t = a
        for q in range(n):
            e, f = x + math.cos(t) * 3.4, y + math.sin(t) * 3.4 + 0.4
            if f > 206:
                break
            s.line(x, y, e, f, "#1c0a10", max(1, 5 - q * 5 // n))
            s.line(x, y - 1, e, f - 1, shade("#7a2c30", 1.1 - q / n * 0.4), max(1, 3 - q * 4 // n))
            x, y, t = e, f, t + r.uniform(-0.42, 0.42)
    st.light(FLESH, 132, 128, 0.72, BLOOD)
    st.light(FLESH, G + 24, 120, 0.36, BLOOD, floor=False)
    st.light(FLESH + 10, 146, 52, 0.5, (1.0, 0.56, 0.24))


def beacon(st, x, y=52):
    s = st.s
    with s.bit(x - 9, y - 10, x + 9, y + 8) as b:
        b.box(x - 8, y - 9, 16, 5, "#565e62")
        b.rect(x - 5, y - 4, 10, 8, "#6c1c18")
        for q in (-5, -1, 3):
            b.rect(x + q, y - 4, 1, 10, "#2c3236")
        b.rect(x - 6, y + 5, 12, 2, "#2c3236")
    st.em().rect(x - 3, y - 3, 6, 6, "#ff4028")
    st.em().rect(x - 1, y - 2, 2, 3, "#ffc8a0")
    st.light(x, y + 14, 96, 0.6, BLOOD)


def feet(f, x, y, n, c="#1c5c5c"):
    """수조에서 걸어 나온 젖은 맨발자국"""
    for k in range(n):
        a, b = x + k * 13, y + (k % 2) * 6 + k * 2.2
        if k > n * 0.6 and k % 3 == 0:
            continue
        f.oval(a, b, 3, 1, shade(c, 1 - k / n * 0.4))
        f.rect(a + 4, b - 1, 2, 1, c)
        f.rect(a + 4, b + 1, 2, 1, c)
        f.rect(a + 6, b, 1, 1, c)


def near(back):
    st = Stage(61, floor_tiles(W, 150, ["#59635f", "#525c5a"], 46, 121, 0.09))
    s, em, f, r = st.s, st.em, st.f, st.s.r
    wall(s)
    ceiling(s)
    torn(s, *HALL)
    theatre(st)
    for k, x in enumerate(TANKS):
        tank(st, x, k + 1)
    rib(s, 720)
    grown(st)
    observatory(st)
    rib(s, 1038 - 8, 18)
    rib(s, 1322)
    beacon(st, 906, 40)
    beacon(st, 560)
    zone(s, 1530, 48, "5", "백신 연구", 68)
    fridge(st, 1430)
    bench(st, 1542)
    radio_desk(st, 1744)
    dead(s, 190, 211, 0, "#6a4a40", "#3c4454", "#241c1a", 1)
    dead(s, 254, 212, 1, "#4c6478", "#5a5040", "#5c4430", 1)
    dead(s, 324, 213, 4, "#7a6a48", "#343c44", "#1c1a1e", -1)
    st.light(1640, 56, 150, 0.8, (0.74, 0.92, 1.0), "b")
    st.light(230, 150, 130, 0.45, (0.6, 0.72, 0.9))

    # 바닥
    f.rect(-OFF, G, W, 1, "#5c6864")
    for _ in range(130):
        f.crack(r.randint(30, 2080), G + r.randint(8, 98), r.randint(5, 16), "#171b1c", 0.5)
    for _ in range(26):  # 들린 타일
        x, y = r.randint(40, 2060), G + r.randint(10, 96)
        f.poly([(x, y), (x + 13, y - 2), (x + 17, y + 4), (x + 3, y + 6)], "#6c7672")
        f.line(x + 3, y + 6, x + 17, y + 4, "#141819")
        f.line(x, y, x + 13, y - 2, "#98a29c")
    for x in (660, 1240, 1860):  # 배수구
        f.oval(x, G + 56, 17, 6, "#0a0d0e")
        f.oval(x, G + 55, 15, 4, "#3e4848")
        for k in range(-11, 12, 4):
            f.rect(x + k, G + 52, 2, 7, "#0a0d0e")
    drag(f, 640, G + 6, 46, 0.7, "#5c181c")
    drag(f, 980, G + 40, 74, -0.36, "#4c1418")
    f.poly(blob(r, FLESH - 6, G + 7, 78, 9, 30), "#1e0a0e")
    f.poly(blob(r, FLESH + 6, G + 6, 56, 6, 26), "#32121a")
    for k in range(16):  # 바닥으로 기어 나온 뿌리
        x, y, t = FLESH + r.uniform(-60, 60), G + r.uniform(2, 8), r.uniform(-0.2, 0.7) + (math.pi if k % 2 else 0)
        for q in range(r.randint(8, 24)):
            e, g = x + math.cos(t) * 4, y + abs(math.sin(t)) * 1.5
            f.line(x, y, e, g, "#1a080c", max(1, 4 - q // 5))
            f.line(x, y - 1, e, g - 1, "#4c2024", max(1, 2 - q // 7))
            x, y, t = e, g, t + r.uniform(-0.35, 0.35)
    feet(f, BROKEN - 6, G + 18, 13)
    for _ in range(90):  # 깨진 수조의 유리
        x, y = BROKEN + r.gauss(0, 34), G + 3 + abs(r.gauss(0, 15))
        f.rect(x, y, r.choice([1, 2, 3, 4]), r.choice([1, 1, 2]), r.choice(["#6cb0a4", "#b8f0e0", "#3c7470"]))
    for _ in range(46):
        f.splat(r.randint(60, 2060), G + r.randint(8, 100), r.randint(4, 13), "#42141a", False)
    for _ in range(70):  # 흩어진 서류
        x, y = r.randint(40, 2070), G + r.randint(6, 102)
        c = r.choice(["#7c7c6c", "#74786c", "#847a60"])
        f.poly([(x, y), (x + 9, y - 1), (x + 11, y + 4), (x + 2, y + 5)], c)
        f.rect(x + 3, y + 1, 5, 1, shade(c, 0.6))
        f.rect(x + 3, y + 3, 4, 1, shade(c, 0.6))
    xx, yy = grid(W, 150)  # 수조에서 쏟아진 물이 홀 앞을 덮었다
    wet = np.zeros((150, W))
    for cx, cy, a, b in ((BROKEN, 34, 175, 40), (FLESH + 60, 62, 150, 22), (640, 70, 90, 18)):
        d = np.hypot((xx - OFF - cx) / a, (yy - cy) / b) + 0.55 * (blotch(xx, yy * 3, 26, 4) - 0.5)
        wet = np.maximum(wet, np.clip((1.0 - d) * 5, 0, 1))
    st.wet = wet
    left_wall(s, "#3c4248", "#4c4a48", "폐쇄")
    st.behind = back
    st.save("lab", (0.3, 0.33, 0.43), {"lit": (OPER[0] - 40, 220), "b": (1485, 310)}, wet=(0.56, 74, 43), mirror_k=0.8, calm=1.0)


def build():
    live = lab_beings.build()
    room = rooms()
    a, b = far(), mid()
    # 젖은 바닥에 비칠 뒤쪽 그림. 화면이 가운데 있을 때의 자리로 겹친다
    back = Image.new("RGBA", (W, 460), "#06090d")
    for im, k in ((a, 0.6), (b, 0.25)):
        back.alpha_composite(im, (int((TANKS[1] - 320) * k - 70 + OFF), 0))
    for k, x in enumerate(TANKS):
        if x != BROKEN:
            back.paste(room.crop((EYES[2] * 4, 0, EYES[2] * 4 + TW, TB - TT)), (x - TW // 2 + OFF, TT + TOP))
            back.alpha_composite(live.crop((0, k * lab_beings.CH, lab_beings.CW, (k + 1) * lab_beings.CH)), (x - TW // 2 + OFF, TT + TOP))
    back.paste(room.crop((0, 0, EYES[2], EYES[3])), (EYES[0] + OFF, EYES[1] + TOP))
    near(np.array(back)[..., :3].astype(float))
    return back


if __name__ == "__main__":
    build()
