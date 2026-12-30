"""30일의 지하 실험실. 불 꺼진 배양 홀이 벽 너머로 깊이 이어지고, 구역마다 빛의 색이 다르다.

수술실(누런 수술등), 배양 수조(청록), 살덩이(붉은 주머니), 관찰실(푸른 화면). 나머지 구간은 scene_lab.py 의 물건을 쓴다.
far(먼 홀), mid(가까운 홀의 그림자), near(벽과 바닥). 수조의 액체와 관찰실 안은 lab_room.png 에 따로 두고 backdrop.gd 가 뒤에서 그린다.
"""
import math
import random

import numpy as np
from PIL import Image

import lab_beings
import lab_works
import people
from flat import curve, ring, tube
from gen_scenes import OFF, WORLD, shade
from pixel import ART, blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (G, TINY, TOP, W, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha, sheet_body, shoe, surface)
from lab_beings import ASH, CORD, DARK, MEAT
from scene_lab import fridge, radio_desk, zone
from sculpt import Clay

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


def rooms():
    out = Image.new("RGBA", (TW, TB - TT))
    out.paste(liquid(), (0, 0))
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
    for k, (a, q) in enumerate(((62, 86), (72, 74), (62, 62), (75, 51), (64, 41))):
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
    lx, ly = x + 82, y + 24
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
    for p in ([(0, 0), (30, 0), (18, 9), (12, 24), (6, 14), (0, 34)], [(w, 0), (w - 13, 0), (w - 9, 8), (w - 7, 22), (w - 4, 13), (w, 40)]):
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
    """관찰실. 금 간 유리 너머에서 자동 수술대가 아직 돈다"""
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
    c = Clay(300, 200, 150, 170)
    for k in range(15):  # 벽을 타고 뻗은 뿌리. 끝은 실처럼 가늘고 군데군데 갈라진다
        a = -math.pi * k / 14
        x, y, t = math.cos(a) * 52, 150 + math.sin(a) * 80, a
        pts = [(x, y - G)]
        for q in range(r.randint(5, 8)):
            t += r.uniform(-0.5, 0.5)
            x, y = x + math.cos(t) * 9, min(y + math.sin(t) * 9 + 0.6, 205)
            pts.append((x, y - G))
        n = r.uniform(2.6, 4.4)
        c.part(tube(pts, [n * (1 - q / len(pts)) + 0.5 for q in range(len(pts))], 5, cap=True), CORD)
        if len(pts) > 5:
            u, v = pts[3]
            e = t + r.choice((-1, 1)) * 0.9
            c.part(tube([(u, v), (u + math.cos(e) * 9, v + math.sin(e) * 8), (u + math.cos(e + 0.4) * 18, min(v + math.sin(e + 0.4) * 15, -4))], [1.8, 1.2, 0.4], 4, cap=True), CORD)
    im = c.image()
    s.paste(im, FLESH - 150, G - 170)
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


def rake(s, x, y, long, lean, n, deep):
    """손톱 n개로 쇠를 긁어내린 자국. 가운데가 가장 깊고 끝은 실처럼 빠진다. 까진 칠이 밀려 끝에 뭉친다"""
    r = s.r
    bend, wob = r.uniform(-0.12, 0.12), r.uniform(0, 6)
    for k in range(n):
        mine = long * (0.72, 1.0, 0.92, 0.6)[k] * r.uniform(0.85, 1.15)
        d = deep * (0.75, 1.0, 0.95, 0.55)[k]
        a, b = x + k * r.uniform(3.2, 4.4), y + (3, 0, 1, 5)[k] + r.uniform(-1, 1)
        skip = r.uniform(0.3, 0.8) if r.random() < 0.45 else 9  # 손톱이 튄 자리
        for q in range(int(mine)):
            t = q / mine
            if abs(t - skip) < 0.035:
                continue
            u = a + lean * q + bend * q * t + 0.7 * math.sin(q * 0.23 + wob + k * 0.4)
            w = math.sin(min(1.0, t * 1.25 + 0.08) * math.pi) ** 0.7 * 2.5 * d
            v = b + q
            if w > 1.7:  # 파인 골: 그늘, 드러난 쇠, 빛 받는 모서리
                s.rect(u - 1, v, 1, 1, "#34393b")
                s.rect(u, v, 2, 1, "#15181a")
                s.rect(u + 2, v, 1, 1, "#d6d8cc" if (q + k) % 7 else "#8c9088")
            elif w > 0.9:
                s.rect(u, v, 1, 1, "#1f2426")
                s.rect(u + 1, v, 1, 1, "#aeb2a8")
            else:
                s.rect(u, v, 1, 1, "#7f8580" if t < 0.5 else "#6d7370")
            if w > 1.7 and r.random() < 0.13:  # 들떠 말린 칠
                f = r.choice((-3, 3))
                s.rect(u + f, v, 2, 1, "#8d928c")
                s.rect(u + f, v + 1, 2, 1, "#2b3032")
        u = a + lean * mine + bend * mine + 0.7 * math.sin(mine * 0.23 + wob + k * 0.4)
        v = b + mine
        if d > 0.7:  # 밀려 내려온 쇳밥과 녹물
            s.rect(u - 1, v, 3, 1, "#8d8a7c")
            s.rect(u, v + 1, 2, 1, "#3c2a20")
            s.rect(u, v + 2, 1, r.randint(3, 9), "#5a3826")
        if d > 0.68 and r.random() < 0.6:  # 벗겨진 손끝의 피
            e = int(mine * r.uniform(0.35, 0.6))
            for q in range(e, int(mine) + r.randint(3, 12)):
                z = min(q, mine)
                u = a + lean * z + bend * z * z / mine + 0.7 * math.sin(z * 0.23 + wob + k * 0.4)
                s.rect(u, b + q, 1 + (q % 5 < 3 and q < mine), 1, "#5e161b" if q % 3 else "#7c2226")
        if k == 1 and deep >= 0.9:  # 박힌 채 부러진 손톱
            u = a + lean * mine * 0.62 + bend * mine * 0.38
            s.rect(u - 1, b + mine * 0.62, 3, 4, "#14100f")
            s.rect(u, b + mine * 0.62, 2, 3, "#cbb894")
            s.rect(u, b + mine * 0.62 + 2, 2, 1, "#7c2226")


def gate(st, x):
    """지상으로 가는 방폭문. 안쪽에서 긁고 두드린 자국뿐이다"""
    s, r = st.s, st.s.r
    y, w = 64, 120
    with s.bit(x - 8, y - 10, x + w + 8, G + 3, (6, 4)) as b:
        b.box(x - 6, y - 8, w + 12, G - y + 10, "#43484e")
        for k in range(0, w + 12, 12):  # 문틀의 띠
            b.poly([(x - 6 + k, y - 1), (x - 1 + k, y - 7), (x + 5 + k, y - 7), (x + k, y - 1)], "#a88430")
        b.rect(x - 6, y - 1, w + 12, 1, "#14171b")
        for u in (0, 1):
            a = x + u * (w // 2)
            b.rect(a, y, w // 2, G - y, "#6a6e6c")
            b.rect(a, y, 2, G - y, "#a0a49c")
            b.rect(a + w // 2 - 2, y, 2, G - y, "#262a2e")
            for j, (q, n) in enumerate(((6, 38), (52, 40), (100, 38))):  # 두꺼운 보강판
                b.box(a + 6, y + q, w // 2 - 12, n, "#5a5e5e")
                b.rect(a + 8, y + q + 2, w // 2 - 16, n - 4, "#4c5052")
                b.line(a + 9, y + q + n - 5, a + w // 2 - 11, y + q + 4, "#686c6a", 3)
                b.line(a + 9, y + q + n - 3, a + w // 2 - 11, y + q + 6, "#303438")
                for c, d in ((8, 2), (w // 2 - 10, 2), (8, n - 4), (w // 2 - 10, n - 4)):
                    b.rect(a + c, y + q + d, 2, 2, "#b0b4a8")
        for _ in range(60):  # 녹
            a, q = r.randint(x, x + w - 8), r.randint(y + 2, G - 6)
            b.rect(a, q, r.randint(2, 8), r.randint(1, 3), r.choice(["#6e4028", "#54301f", "#8c5834"]))
            if r.random() < 0.3:
                b.rect(a + 1, q + 2, 1, r.randint(4, 16), "#4c2e20")
        # 손잡이 바퀴
        cx, cy = x + w // 2, y + 72
        for q, c in ((19, "#1a1d21"), (18, "#8c5430"), (15, "#5c3420"), (13, "#33373a")):
            b.oval(cx, cy, q, q, c)
        for k in range(4):
            t = k / 4 * math.pi + 0.3
            b.line(cx - math.cos(t) * 16, cy - math.sin(t) * 16, cx + math.cos(t) * 16, cy + math.sin(t) * 16, "#9c6038", 3)
        b.oval(cx, cy, 5, 5, "#a86c40")
        b.oval(cx - 1, cy - 1, 2, 2, "#d8a070")
    for k, (a, q) in enumerate(((22, 60), (91, 34), (100, 98), (37, 122))):  # 주먹과 어깨로 받은 자리
        s.oval(x + a, y + q, 7, 6, "#3a3f41")
        s.oval(x + a + 1, y + q + 1, 6, 5, "#54595a")
        s.line(x + a - 5, y + q + 5, x + a + 4, y + q + 6, "#8a8f8a")
    # 손톱자국: 문이 맞물리는 틈으로 몰린다
    for a, q, long, lean, n, deep in ((40, 8, 34, 0.22, 4, 0.7), (69, 14, 40, -0.2, 4, 0.9), (39, 96, 38, 0.3, 4, 1.0), (68, 98, 34, -0.26, 4, 1.0), (47, 118, 24, 0.1, 3, 0.7),
                                      (10, 56, 44, -0.12, 4, 0.8), (94, 52, 50, 0.1, 4, 0.9), (84, 112, 27, 0.16, 3, 0.6), (21, 104, 34, -0.24, 4, 0.8), (106, 16, 24, 0.08, 3, 0.5)):
        rake(s, x + a, y + q, long, lean, n, deep)
    for a, q in ((36, 84), (70, 60), (90, 92), (22, 106), (104, 40)):
        s.hand(x + a, y + q, r.choice(["#6c1c20", "#541619"]))
    s.splat(x + 58, y + 116, 17, "#4c1418")
    with s.bit(x + 26, 40, x + 94, 56) as b:
        b.box(x + 28, 40, 64, 14, "#1c4434")
        b.text(x + 43, 42, "지하 2층", "#9cf0b8", TINY)
    st.em().rect(x + 32, 45, 6, 4, "#70e89c")
    st.light(x + 60, 50, 74, 0.5, (0.4, 1.0, 0.62))
    st.light(x + 60, 126, 110, 0.62, (0.72, 0.92, 0.86))


def camp(st, x):
    """구조를 기다리던 사람들의 자리. 서른 날을 센 금, 가족사진, 다 타 가는 초"""
    s, r = st.s, st.s.r
    for k in range(6):
        a, y = x + 6 + (k % 3) * 24, 76 + (k // 3) * 22
        for q in range(4):
            s.line(a + q * 4, y + r.randint(-1, 1), a + q * 4 + r.randint(-1, 1), y + 14, "#c4c4b4")
        s.line(a - 3, y + 11, a + 16, y + 3, "#c4c4b4" if k < 5 else "#a03028")
    s.text(x + 82, 82, "살려", "#8c2a28", TINY)
    s.text(x + 82, 92, "주세요", "#8c2a28", TINY)
    for a, y, c in ((86, 108, "#8c8468"), (98, 112, "#786c5c"), (76, 118, "#948c74")):  # 붙여 둔 사진
        with s.bit(x + a, y, x + a + 11, y + 13, (1, 2)) as b:
            b.rect(x + a, y, 11, 13, "#c8c0a8")
            b.rect(x + a + 1, y + 1, 9, 8, c)
            b.oval(x + a + 4, y + 5, 1, 2, "#3c2c28")
            b.oval(x + a + 7, y + 5, 1, 1, "#3c2c28")
    with s.bit(x - 4, 190, x + 124, 216) as b:  # 깔아 둔 종이 상자와 담요
        b.poly([(x, 214), (x + 6, 207), (x + 118, 207), (x + 122, 214)], "#5c4a34")
        b.rect(x + 6, 207, 112, 1, "#8c7450")
        b.poly([(x + 66, 213), (x + 70, 205), (x + 96, 203), (x + 112, 208), (x + 114, 213)], "#4c4450")
        b.line(x + 72, 207, x + 96, 205, "#7c7080")
    people.put(s, x + 20, 212, "man", "slump")
    people.put(s, x + 82, 213, "woman", "knee")
    people.put(s, x + 118, 214, "old", "hug", -1)
    with s.bit(x + 48, 196, x + 68, 216, (2, 1)) as b:  # 초 셋
        for a, n in ((50, 7), (56, 11), (62, 5)):
            b.rect(x + a, 214 - n, 4, n, "#c8bc98")
            b.rect(x + a, 214 - n, 1, n, "#f0e8c8")
            b.rect(x + a + 1, 212 - n, 1, 2, "#2c2420")
        b.rect(x + 48, 213, 20, 2, "#948868")
    st.light(x + 58, 184, 112, 1.25, (1.0, 0.68, 0.34))


FAN = (371, 130)  # 배기 팬의 가운데


def vent(st):
    """지상까지 뚫린 배기 굴뚝과 큰 팬. 날개와 거기 낀 팔은 backdrop.gd 가 움직인다"""
    s, r = st.s, st.s.r
    cx, cy = FAN
    x, y, w = cx - 62, 62, 124
    with s.bit(x - 4, y - 4, x + w + 4, G + 3, (6, 4)) as b:
        b.box(x, y, w, G - y + 1, "#4c5456")
        for u, v, m, n in ((x + 3, y + 3, w - 6, 3), (x + 3, y + 3, 3, 130), (x + w - 6, y + 3, 3, 130)):
            b.rect(u, v, m, n, "#6a7472")
        for k in range(8):  # 볼트로 조인 네 귀
            for u in (x + 5, x + w - 8):
                b.rect(u, y + 8 + k * 17, 3, 3, "#23292b")
                b.rect(u, y + 8 + k * 17, 2, 1, "#a8b0a8")
        for u, v, q in ((x + 14, y + 14, 1), (x + w - 14, y + 14, 1), (x + 13, y + 121, 1), (x + w - 13, y + 121, 1)):
            b.oval(u, v, 5, 5, "#2a3032")
            b.oval(u, v, 4, 4, "#788280")
            b.rect(u - 3, v, 7, 1, "#2a3032")
        for k in range(-20, w, 12):  # 아래 경고 띠
            b.poly([(max(x, x + k), G - 10), (max(x, min(x + w, x + k + 6)), G - 10), (max(x, min(x + w, x + k + 11)), G - 3), (max(x, min(x + w, x + k + 5)), G - 3)], "#a88430")
        b.rect(x, G - 11, w, 1, "#1c2022")
        for _ in range(54):
            a, q = r.randint(x, x + w - 6), r.choice([r.randint(y, y + 20), r.randint(G - 30, G - 4), r.randint(y, G - 4)])
            b.rect(a, q, r.randint(2, 7), r.randint(1, 3), r.choice(["#6e4028", "#54301f", "#8c5834"]))
            if r.random() < 0.35:
                b.rect(a + 1, q + 2, 1, r.randint(4, 15), "#4c2e20")
        b.oval(cx, cy, 59, 59, "#15191b")  # 굴뚝 테
        b.oval(cx, cy, 58, 58, "#7c8682")
        b.oval(cx + 1, cy + 1, 57, 57, "#59625f")
        b.oval(cx, cy, 54, 54, "#14181a")
        for k in range(20):
            t = k / 20 * math.tau
            b.rect(cx + math.cos(t) * 56 - 1, cy + math.sin(t) * 56 - 1, 2, 2, "#23292b")
            b.rect(cx + math.cos(t) * 56 - 1, cy + math.sin(t) * 56 - 1, 1, 1, "#b4bcb0")
    for k in range(46):  # 테로 튄 피. 도는 쪽으로 쏠렸다
        t, q = r.uniform(0.1, 1.9), 52 + abs(r.gauss(0, 9))
        a, e = cx + math.cos(t) * q, cy + math.sin(t) * q
        if e < G - 2:
            s.rect(a, e, r.choice([1, 2, 3]), r.choice([1, 2]), r.choice(["#5e161b", "#47121a", "#7c2226"]))
    for a, n in ((24, 13), (31, 21), (37, 10), (45, 17)):
        s.rect(cx + a, cy + 44 - (a - 24) // 2, 2, n, "#541419")
        s.rect(cx + a, cy + 44 - (a - 24) // 2 + n, 1, 4, "#541419")
    s.d.ellipse((cx + OFF - 52, cy + TOP - 52, cx + OFF + 52, cy + TOP + 52), fill=(0, 0, 0, 0))
    # 앞 철망. 오른쪽 아래는 안에서 밀려 뜯겼다
    for q, c in ((50, "#1c2123"), (37, "#1c2123"), (24, "#1c2123")):
        for k in range(int(q * 7)):
            t = k / int(q * 7) * math.tau
            if 0.2 < t < 1.42 and q < 50:
                continue
            a, e = cx + math.cos(t) * q, cy + math.sin(t) * q
            s.rect(a, e, 2, 2, c)
            s.rect(a, e, 1, 1, "#727d7a" if t > 3 else "#3f4847")
    for k in range(10):
        t = k / 10 * math.tau + 0.1
        n = 52 if not 0.2 < t < 1.42 else 27
        s.line(cx + math.cos(t) * 14, cy + math.sin(t) * 14, cx + math.cos(t) * n, cy + math.sin(t) * n, "#1c2123", 2)
        s.line(cx + math.cos(t) * 14, cy + math.sin(t) * 14 - 1, cx + math.cos(t) * n, cy + math.sin(t) * n - 1, "#5f6967")
    for t, u in ((0.2, 0.9), (0.5, -0.4), (1.1, 0.5), (1.42, -0.7)):  # 휘어 나온 철망 끝
        a, e = cx + math.cos(t) * 37, cy + math.sin(t) * 37
        g, h = a + math.cos(t + u) * 9, e + math.sin(t + u) * 9
        s.line(a, e, g, h, "#1c2123", 3)
        s.line(a, e, g, h, "#8f9a94")
        s.rect(g, h, 2, 1, "#d0d6cc")
    with s.bit(cx - 24, 42, cx + 24, 58) as b:
        b.box(cx - 24, 43, 48, 14, "#3a3428")
        b.text(cx - 15, 45, "배기구", "#d8b868", TINY)
    st.light(cx + 6, cy, 104, 0.78, (0.92, 0.98, 0.76))
    st.light(cx + 20, G + 24, 74, 0.42, (0.92, 0.98, 0.76))


def cells(st, x):
    """격리실 둘. 하나는 잠겨 있고, 하나는 안에서 찢겼다"""
    s, r = st.s, st.s.r
    y = 72
    for u in (0, 1):
        a = x + u * 54
        w = 46
        if u:  # 찢긴 문 너머의 푹신한 벽
            s.rect(a, y, w, G - y, "#14100f")
            s.im.paste(surface(w - 6, G - y - 14, "#8c8468", 11, 13, 41, lost=0.12, dirt=1.6, under="#3a2c24"), (int(a + 3 + OFF), y + 4 + TOP))
            for q in range(6):  # 벽을 긁은 자국
                s.line(a + 10 + q * 5, y + 30 + q % 3 * 8, a + 6 + q * 5, y + 62 + q % 2 * 12, "#3a241e", 2)
            s.splat(a + 24, y + 74, 14, "#5a1a1c")
            s.poly([(a, G), (a + 6, G - 14), (a + w - 6, G - 14), (a + w, G)], "#4c4840")
            s.poly(blob(r, a + 24, G - 6, 17, 4, 16), "#48161a")
            cable(s, a + 9, y + 5, a + 12, y + 70, 0, "#50565a", 2)  # 끊긴 사슬
            for q in range(0, 64, 6):
                s.rect(a + 8 + q % 4, y + 6 + q, 3, 3, "#889094")
                s.rect(a + 9 + q % 4, y + 7 + q, 1, 1, "#14100f")
        with s.bit(a - 5, y - 6, a + w + 6, G + 3, (4, 3)) as b:
            for p, q, m, n in ((a - 4, y - 5, w + 8, 6), (a - 4, y, 5, G - y + 1), (a + w - 1, y, 5, G - y + 1)):
                b.box(p, q, m, n, "#4c5458")
            if u == 0:
                b.box(a, y, w, G - y, "#5a6262")
                for q in (4, 58, 104):
                    b.box(a + 4, y + q, w - 8, 28 if q != 58 else 40, "#4a5254")
                b.rect(a + 9, y + 13, w - 18, 11, "#04060a")  # 들여다보는 구멍
                b.rect(a + 9, y + 12, w - 18, 1, "#9ca4a0")
                for q in range(3):
                    b.rect(a + 14 + q * 8, y + 13, 1, 11, "#6c7676")
                b.box(a + w - 12, y + 66, 7, 18, "#8c8c7c")
                b.box(a + 3, y + 88, w - 6, 8, "#7c5a30")  # 가로지른 빗장
                for _ in range(24):
                    b.rect(a + r.randint(0, w - 7), y + r.randint(2, 130), r.randint(2, 6), r.randint(1, 2), r.choice(["#6e4028", "#54301f"]))
            else:  # 바깥으로 말려 찢긴 철판
                for pts in ([(0, 0), (w, 0), (w, 18), (34, 12), (26, 24), (16, 10), (8, 26), (0, 20)], [(0, 40), (9, 58), (4, 78), (13, 96), (3, 112), (8, 138), (0, 138)], [(w, 30), (w - 11, 48), (w - 5, 70), (w - 14, 92), (w - 4, 110), (w - 9, 138), (w, 138)]):
                    b.poly([(a + p, y + q) for p, q in pts], "#5a6262")
                    for p, q in zip(pts, pts[1:]):
                        b.line(a + p[0], y + p[1], a + q[0], y + q[1], "#b4bcb4")
        with s.bit(a + 8, 50, a + 38, 64) as b:
            b.box(a + 8, 51, 30, 12, "#6c5424" if u else "#2c3c48")
            b.text(a + 12, 52, "격리%d" % (u + 1), "#f0d890" if u else "#a8c4d0", TINY)
    st.em().rect(x + 38, y + 70, 3, 3, "#ff4030")
    st.light(x + 40, y + 70, 40, 0.4, BLOOD)
    st.light(x + 80, 108, 70, 0.7, (1.0, 0.82, 0.54))
    st.light(x + 20, 110, 64, 0.4, (0.7, 0.86, 1.0))


def servers(st, x):
    """아직 돌아가는 서버 두 대. 등은 backdrop.gd 가 깜빡인다"""
    s, r = st.s, st.s.r
    for u in (0, 1):
        a, y = x + u * 40, 78 + u * 4
        with s.bit(a, y, a + 38, G + 3, (5, 3)) as b:
            b.box(a, y, 37, G - y + 1, "#30363e")
            b.rect(a, y, 1, G - y, "#6c7884")
            b.rect(a + 4, y + 5, 29, G - y - 12, "#0c1015")
            for j in range(12):
                q = y + 7 + j * 10
                if u and j in (4, 5):  # 뽑혀 나간 칸
                    for k in range(5):
                        b.line(a + 7 + k * 5, q, a + 5 + k * 6, q + r.randint(6, 16), r.choice(["#8c3c34", "#3c6c8c", "#8c7c3c"]))
                    continue
                b.box(a + 5, q, 27, 8, "#3a424a")
                for k in range(5):
                    b.rect(a + 14 + k * 3, q + 3, 2, 3, "#12161a")
    for k in range(4):
        cable(s, x + 10 + k * 17, 36, x + 8 + k * 18, 80, 0, "#101418", 2)
    st.light(x + 38, 130, 84, 0.6, (0.4, 0.9, 1.0))


def morgue(st, x):
    """보관실. 서랍 열둘 가운데 하나는 뽑혀 있고 하나는 안에서 밀려 열렸다"""
    s, r = st.s, st.s.r
    y, w, h = 66, 162, 114
    with s.bit(x - 6, y - 6, x + w + 6, G + 3, (6, 4)) as b:
        b.box(x - 5, y - 5, w + 10, G - y + 7, "#4a5258")
        b.rect(x - 1, y - 1, w + 2, h + 2, "#14181c")
        for j in range(3):
            for i in range(4):
                a, q = x + 1 + i * 41, y + 1 + j * 38
                if (i, j) == (2, 1):  # 밀려 열린 문. 안이 캄캄하다
                    b.rect(a, q, 37, 35, "#050709")
                    b.poly([(a, q), (a + 9, q + 4), (a + 9, q + 37), (a, q + 35)], "#5c666a")
                    b.line(a, q, a + 9, q + 4, "#b4c0c0")
                    b.line(a + 9, q + 4, a + 9, q + 37, "#8c989a")
                    continue
                b.box(a, q, 38, 35, "#7c888a")
                b.rect(a + 2, q + 2, 34, 31, "#6a7678")
                b.rect(a + 2, q + 2, 34, 1, "#a4b0b0")
                b.box(a + 11, q + 14, 16, 5, "#aab4b2")
                b.rect(a + 13, q + 17, 12, 1, "#2c3438")
                b.rect(a + 13, q + 6, 12, 5, "#c0baa0")
                b.glyphs(a + 15, q + 7, 8, 1, "#4c4438")
                if r.random() < 0.5:
                    b.rect(a + r.randint(4, 30), q + 33, 1, r.randint(4, 14), "#5a1a1c")
                for _ in range(4):
                    b.rect(a + r.randint(2, 28), q + r.randint(3, 30), r.randint(2, 7), 1, r.choice(["#54605f", "#6e4028"]))
        b.rect(x - 1, y + h + 2, w + 2, 24, "#363e44")
        for k in range(26):
            b.rect(x + 3 + k * 6, y + h + 8, 3, 12, "#191e22")
    s.hand(x + 90, y + 58, "#6c1c20")
    s.hand(x + 104, y + 94, "#6c1c20")
    s.splat(x + 98, y + 80, 12, "#541619")
    # 뽑힌 서랍: 천을 덮은 몸. 발목에 꼬리표
    with s.bit(x - 20, y + 82, x + 62, G + 8, (5, 3)) as b:
        q = y + 108
        for a in (-10, 46):
            b.rect(x + a, q + 5, 3, G - q, "#586268")
            b.rect(x + a, q + 5, 1, G - q, "#9ca8a8")
        b.box(x - 16, q, 74, 6, "#8c9898")
        b.poly([(x - 13, q), (x - 11, q - 9), (x - 3, q - 13), (x + 6, q - 9), (x + 18, q - 13), (x + 32, q - 11), (x + 44, q - 8), (x + 49, q - 11), (x + 54, q)], "#a8aca0")
        for p, m in (((-11, -9), (-3, -13)), ((-3, -13), (6, -9)), ((6, -9), (18, -13)), ((18, -13), (32, -11)), ((32, -11), (44, -8))):
            b.line(x + p[0], q + p[1], x + m[0], q + m[1], "#dce0d0")
        for a in (0, 12, 26, 38):
            b.line(x + a, q - 9, x + a + 3, q - 1, "#74786e")
        b.poly([(x + 2, q), (x + 4, q + 13), (x + 9, q + 8), (x + 13, q + 17), (x + 20, q + 10), (x + 24, q)], "#94988c")
        b.oval(x + 14, q - 7, 7, 4, "#6c1e20")
        b.oval(x + 13, q - 7, 4, 2, "#8c2c2a")
        b.line(x + 28, q - 2, x + 32, q + 13, "#b0a890", 3)  # 천 밖으로 떨어진 팔
        for k in range(3):
            b.line(x + 31 + k, q + 13, x + 30 + k * 2, q + 18, "#c8c0a4")
    zone(s, x, 41, "5", "보관실", 46)


def overgrown(st, x):
    """보관장 오른쪽 문을 뚫고 나온 살 줄기. 유리가 별 모양으로 깨지고, 줄기 끝이 바닥을 더듬는다"""
    s, em = st.s, st.em()
    r = random.Random(77)
    cx, cy = x + 72, 150
    hole = blob(r, cx, cy, 18, 27, 18)
    em.poly(hole, "#08161e")
    for k in range(len(hole) - 1):  # 구멍 둘레에 남은 유리 조각: 두께가 보인다
        (ax, ay), (bx, by) = hole[k], hole[k + 1]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        n = r.uniform(0.12, 0.4)
        tip = (mx + (cx - mx) * n, my + (cy - my) * n)
        em.poly([(ax, ay), (bx, by), tip], "#5f97a8")
        em.poly([(ax, ay), (mx, my), tip], "#a8d8e4")
        em.line(ax, ay, *tip, "#e4fbff")
    c = Clay(150, 130, 60, 60)
    V = lambda pts, w, ink=CORD, **kw: c.part(tube(pts, w, 6, cap=True), ink, **kw)
    floor = 57
    for k in range(12):  # 유리 위로 번진 실뿌리
        t, x0, y0 = r.uniform(-3.0, 0.3), 0.0, 0.0
        pts = [(0, 0)]
        for _ in range(r.randint(4, 6)):
            t += r.uniform(-0.6, 0.6)
            x0, y0 = x0 + math.cos(t) * 8, y0 + math.sin(t) * 8
            pts.append((x0, y0))
        V(pts, [2.4 * (1 - q / len(pts)) + 0.3 for q in range(len(pts))])
    # (뒤에서 앞으로) 휘어 내려와 바닥에서 말리는 줄기. 끝으로 갈수록 가늘다
    stems = [
        ([(4, -14), (18, -24), (31, -17), (33, -2), (28, 9)], [6, 5.4, 4, 2.6, 1]),
        ([(-6, -10), (-20, -22), (-34, -20), (-41, -9), (-36, -1), (-31, -7)], [5.6, 4.8, 3.8, 2.8, 1.8, 0.8]),
        ([(8, 6), (24, 12), (32, 28), (29, 46), (40, floor - 3), (54, floor - 2), (62, floor - 7)], [8, 7, 5.6, 4.6, 3.6, 2.4, 0.9]),
        ([(-8, 8), (-22, 16), (-29, 32), (-27, 48), (-38, floor - 3), (-51, floor - 2), (-55, floor - 8), (-50, floor - 11)], [7.4, 6.4, 5, 4.2, 3.4, 2.4, 1.6, 0.7]),
        ([(0, 10), (6, 26), (2, 42), (10, floor - 4), (22, floor - 1), (30, floor - 3)], [9, 7.6, 6, 4.6, 3, 1]),
    ]
    for k, (pts, w) in enumerate(stems):
        m = V(pts, [q * 0.74 for q in w])
        c.shadow(m, 2, 1.1)
    c.part(blob(r, 0, 0, 14, 22, 12), MEAT, forms=[(-5, -7, 8, 4), (6, 2, 9, 5), (-4, 9, 7, 4)], lump=4.0)
    c.wound(3, -4, 4.5, seed=3, drip=8)
    # 살에 박힌 눈
    for ex, ey, n in ((-6, -9, 4.2), (7, 9, 3.2)):
        e = c.part(ring([(ex - n - 1, ey), (ex, ey - n), (ex + n + 1, ey), (ex, ey + n)], 5), DARK)
        c.fill(ring([(ex - n + 0.4, ey), (ex, ey - n * 0.6), (ex + n - 0.4, ey), (ex, ey + n * 0.6)], 5), "#d8cc9c", on=e)
        c.dots([(ex - 1, ey), (ex, ey), (ex - 1, ey - 1), (ex, ey - 1)], "#a4481c")
        c.dots([(ex, ey)], "#100608")
    im = np.array(c.image()).astype(float)
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    chill = np.clip(1 - np.hypot(xx - 60, yy - 56) / 46, 0, 1)[..., None]  # 보관장의 찬 빛
    im[..., :3] = im[..., :3] * (0.6 + 0.2 * chill) + np.array([6, 22, 30.0]) * chill
    fr = (noise(xx, yy, 9) > 0.93) & (np.hypot(xx - 60, yy - 60) < 30) & (im[..., 3] > 0)  # 서리
    im[fr, :3] = im[fr, :3] * 0.45 + np.array([92, 124, 136.0])
    em.paste(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGBA"), cx - 60, cy - 60)
    for k in range(11):  # 바닥에 흩어진 유리
        a, b, n = cx + r.uniform(-44, 52), 206 + r.uniform(-1, 3), r.randint(1, 3)
        em.poly([(a, b), (a + n, b - n), (a + n + 1, b)], ("#8cc4d4", "#d4f4fc", "#4c8494")[k % 3])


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
    torn(s, 1890, 44, 210, 160)
    rib(s, 1874)
    theatre(st)
    for k, x in enumerate(TANKS):
        tank(st, x, k + 1)
    rib(s, 720)
    grown(st)
    observatory(st)
    rib(s, 1038 - 8, 18)
    rib(s, 1322)
    beacon(st, 906, 40)
    beacon(st, 572)
    beacon(st, 1950, 40)
    gate(st, 34)
    camp(st, 172)
    vent(st)
    cells(st, 452)
    servers(st, 1346)
    fridge(st, 1434)
    overgrown(st, 1434)
    morgue(st, 1556)
    radio_desk(st, 1744)
    with s.bit(1604, 34, 1672, 60, None) as b:  # 한쪽이 떨어져 비스듬히 매달린 등
        b.line(1612, 34, 1612, 44, "#5c6a6e")
        b.line(1664, 34, 1664, 50, "#5c6a6e")
        b.poly([(1606, 44), (1670, 50), (1670, 55), (1606, 49)], "#6c7a80")
    st.em().line(1609, 50, 1667, 56, "#28343a", 2)
    st.em("b").line(1609, 50, 1667, 56, "#ecfcf8", 2)
    st.light(1638, 74, 170, 1.05, (0.74, 0.96, 0.94), "b")
    st.light(1640, 130, 90, 0.3, (0.6, 0.8, 0.9))
    st.light(1800, 130, 110, 0.55, (1.0, 0.66, 0.34))
    # 오른쪽 끝: 좀비가 넘어오는 뜯긴 벽
    with s.bit(1908, 150, 1990, G + 6, (4, 2)) as b:
        sheet_body(b, 1916, 182, 60, "#7c8480")
        b.box(1908, 182, 78, 4, "#8c9898")
        for a in (1912, 1978):
            b.rect(a, 186, 3, 22, "#58646a")
            b.oval(a + 1, 210, 3, 3, "#14181c")
        b.rect(1912, 199, 68, 2, "#58646a")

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
    drag(f, 366, G + 4, 40, 1.2, "#561a1c")
    drag(f, 1530, G + 12, 64, 0.4, "#4c1418")
    f.poly(blob(r, 226, G + 8, 40, 5, 20), "#38121a")
    f.poly(blob(r, 1640, G + 10, 30, 5, 20), "#3c1216")
    for k in range(19):  # 주인 없는 신발
        shoe(s, 286 + (k * 37) % 40, 219 + (k * 5) % 7, ["#5c4438", "#74746c", "#7c3834", "#3c485c", "#8c866c"][k % 5], 1 if k % 3 else -1)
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
    for cx, cy, a, b in ((BROKEN, 34, 175, 40), (FLESH + 60, 62, 150, 22), (640, 70, 90, 18), (380, 40, 110, 20), (1500, 50, 130, 24), (1960, 40, 120, 30)):
        d = np.hypot((xx - OFF - cx) / a, (yy - cy) / b) + 0.55 * (blotch(xx, yy * 3, 26, 4) - 0.5)
        wet = np.maximum(wet, np.clip((1.0 - d) * 5, 0, 1))
    st.wet = wet
    left_wall(s, "#3c4248", "#4c4a48", "폐쇄")
    st.behind = back
    st.save("lab", (0.3, 0.33, 0.43), {"lit": (OPER[0] - 40, 220), "b": (1485, 310)}, wet=(0.56, 74, 43), mirror_k=0.8, calm=1.0)


def build():
    live = lab_beings.build()
    works = lab_works.build()
    room = rooms()
    a, b = far(), mid()
    # 젖은 바닥에 비칠 뒤쪽 그림. 화면이 가운데 있을 때의 자리로 겹친다
    back = Image.new("RGBA", (W, 460), "#06090d")
    for im, k in ((a, 0.6), (b, 0.25)):
        back.alpha_composite(im, (int((TANKS[1] - 320) * k - 70 + OFF), 0))
    for k, x in enumerate(TANKS):
        if x != BROKEN:
            back.paste(room, (x - TW // 2 + OFF, TT + TOP))
            back.alpha_composite(live.crop((0, k * lab_beings.CH, lab_beings.CW, (k + 1) * lab_beings.CH)), (x - TW // 2 + OFF, TT + TOP))
    D = lab_works.D
    for k in (0, 9):
        back.alpha_composite(works.crop((k * D, 0, k * D + D, D)), (FAN[0] - D // 2 + OFF, FAN[1] - D // 2 + TOP))
    back.paste(works.crop((0, D, EYES[2], D + EYES[3])), (EYES[0] + OFF, EYES[1] + TOP))
    near(np.array(back)[..., :3].astype(float))
    return back


if __name__ == "__main__":
    build()
