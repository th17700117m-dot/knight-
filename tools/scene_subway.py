"""지하철 승강장 배경. gen_scenes.py 가 부른다. 먼 굴, 멈춘 전동차, 가까운 승강장 세 장과 깜빡이는 등이 켜진 모습.

왼쪽부터 매점과 의자, 스크린도어, 역 이름판과 자판기, 무너진 천장, 불 꺼진 선로, 막힌 계단.
"""
import math

import numpy as np

from gen_scenes import DEPTH, OFF, WORLD, barrel, bags, sandbags, shade
from pixel import blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (BIG, COLD, G, HUGE, INK, RED, TINY, TOP, W, WARM, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha,
                       sheet_body, shoe, silhouettes, slumped, surface, tape)
from PIL import Image

TILE = "#76837c"
STEEL = "#5c666c"
LINE = "#2f7f86"  # 노선 색


def glass(s, pts, c=(120, 160, 168), a=46):
    s.d.polygon([(x + s.off, y - s.y0) for x, y in pts], fill=(*c, a))


def pane(s, x, y, w, h, broken):
    """스크린도어 유리 한 장. 깨지면 가장자리만 남는다"""
    r = s.r
    s.hole(x, y, w, h)
    if not broken:
        glass(s, [(x, y), (x + w - 1, y), (x + w - 1, y + h - 1), (x, y + h - 1)], (70, 98, 104), 70)
        glass(s, [(x + w * 0.2, y + h - 1), (x + w * 0.45, y + h - 1), (x + w - 1, y + h * 0.3), (x + w - 1, y)], (150, 186, 190), 38)
        for _ in range(r.randint(1, 2)):
            cx, cy = x + r.randint(5, w - 5), y + r.randint(12, h - 30)
            for k in range(7):  # 거미줄 금
                t = k / 7 * math.tau + r.random()
                n = r.randint(5, 14)
                a, b = cx + math.cos(t) * n, cy + math.sin(t) * n
                if x < a < x + w - 1 and y < b < y + h - 1:
                    s.line(cx, cy, a, b, "#9ab4b8")
    else:
        for _ in range(9):
            side = r.randint(0, 3)
            u, v, n = r.uniform(0, w - 8), r.uniform(0, h - 12), r.randint(7, 26)
            pts = [[(x + u, y), (x + u + 9, y), (x + u + r.randint(0, 8), y + n)],
                   [(x + u, y + h - 1), (x + u + 9, y + h - 1), (x + u + r.randint(0, 8), y + h - 1 - n)],
                   [(x, y + v), (x, y + v + 14), (x + n * 0.5, y + v + 9)],
                   [(x + w - 1, y + v), (x + w - 1, y + v + 14), (x + w - 1 - n * 0.5, y + v + 3)]][side]
            glass(s, pts, (116, 152, 160), 120)
            s.line(*pts[0], *pts[2], "#a8c4c8")


def car(s, x, w, lit, seed):
    """전동차 한 칸. 창 안에 손잡이와 의자, 서 있는 그림자가 보인다"""
    r = s.r
    y = 58
    body = "#66727a"
    s.poly([(x + 3, y), (x + 14, y - 9), (x + w - 14, y - 9), (x + w - 3, y)], "#3c464c")
    s.line(x + 14, y - 9, x + w - 14, y - 9, "#6c7880")
    for k in range(x + 40, x + w - 60, 110):  # 지붕 위 냉방기
        s.box(k, y - 16, 54, 8, "#4a5258")
        for q in range(4, 50, 5):
            s.rect(k + q, y - 14, 3, 4, "#262c30")
    s.rect(x, y, w, 150, body)
    for k in range(0, 150):
        s.rect(x, y + k, w, 1, shade(body, 1.18 - 0.5 * k / 150 - (0.12 if k % 6 == 5 and k > 84 else 0)))
    s.rect(x, y, w, 2, shade(body, 1.5))
    s.rect(x, y + 20, w, 5, LINE)
    s.rect(x, y + 25, w, 1, shade(LINE, 0.5))
    s.rect(x, y + 80, w, 7, LINE)
    s.rect(x, y + 88, w, 2, "#b4a878")
    s.rect(x, y, 3, 150, "#2a3034")
    s.rect(x + w - 3, y, 3, 150, "#20262a")
    inside = "#b9b387" if lit else "#1a2226"
    dark = "#1e1c16" if lit else "#080b0d"

    def window(a, b, ww, hh, q):
        s.rect(a - 2, b - 2, ww + 4, hh + 4, "#22292d")
        s.rect(a - 2, b - 2, ww + 4, 1, "#8c989e")
        for k in range(hh):
            s.rect(a, b + k, ww, 1, shade(inside, 1.0 - 0.5 * k / hh))
        s.rect(a, b + 1, ww, 1, shade(inside, 1.5))
        s.rect(a, b + 5, ww, 1, shade(inside, 0.55))
        for k in range(4, ww - 3, 9):  # 손잡이
            s.rect(a + k, b + 6, 1, 5, shade(inside, 0.45))
            s.rect(a + k - 1, b + 11, 3, 3, shade(inside, 0.45))
            s.rect(a + k, b + 12, 1, 1, shade(inside, 0.9))
        if hh > 32 or ww > 30:
            s.rect(a, b + hh - 5, ww, 5, "#5c3a3c" if lit else "#1c1618")
        if q < 0.5:
            for k in range(r.randint(1, 3)):
                silhouettes(s, a + r.randint(6, ww - 6), b + hh, dark, r.random() < 0.4, r.randint(24, 31))
        if q > 0.72:  # 깨진 창
            s.poly(blob(r, a + ww * 0.55, b + hh * 0.5, ww * 0.3, hh * 0.36, 11), "#05070a")
            for k in range(7):
                t = r.random() * math.tau
                s.line(a + ww * 0.55 + math.cos(t) * ww * 0.3, b + hh * 0.5 + math.sin(t) * hh * 0.32, a + ww * 0.55 + math.cos(t) * ww * 0.44, b + hh * 0.5 + math.sin(t) * hh * 0.46, "#a0b4ba")
        s.line(a + 3, b + hh - 3, a + ww * 0.35, b + 2, shade(inside, 1.35))
        if 0.3 < q < 0.8:
            s.hand(a + r.randint(5, max(6, ww - 10)), b + r.randint(14, 20), "#6a1a1e")

    k, i = x + 16, 0
    while k + 104 < x + w:
        s.rect(k, y + 14, 40, 136, "#2a3136")  # 문
        ajar = (i + seed) % 3 == 1
        gap = 9 if ajar else 0
        s.rect(k + 1, y + 16, 38, 134, dark if not lit else "#6c6648")
        if ajar:
            silhouettes(s, k + 20, y + 142, "#0b0c0c", 1, 70)
            if not lit:
                s.rect(k + 18, y + 75, 1, 1, "#d8503c")
                s.rect(k + 21, y + 75, 1, 1, "#d8503c")
        for u in (0, 1):
            dx = k + 1 + u * 20 + (gap if u else -gap)
            dw = 18
            a, b = max(k + 1, dx), min(k + 39, dx + dw)
            for q in range(134):
                s.rect(a, y + 16 + q, b - a, 1, shade("#7c888e", 1.05 - 0.45 * q / 134))
            s.rect(a, y + 16, 1, 134, "#a0acb2")
            if b - a > 11:
                window(a + 3, y + 28, b - a - 6, 44, 0.6 if u else 0.1)
        s.rect(k + 8, y + 9, 24, 3, "#c8862c" if (i + seed) % 2 else "#39302a")
        window(k + 50, y + 32, 48, 36, r.random())
        s.rect(k + 60, y + 74, 14, 3, "#a8a48c")
        k += 108
        i += 1
    for _ in range(int(w / 5)):
        a, b = x + r.randint(3, w - 8), y + r.randint(2, 146)
        s.rect(a, b, r.randint(1, 5), 1, r.choice(["#4c3a30", "#3a444a", "#7c583e", "#8a969c"]))
    for _ in range(5):
        s.splat(x + r.randint(20, w - 20), y + r.randint(50, 130), r.randint(7, 15), "#4c1418")
    for _ in range(3):  # 낙서
        a, b = x + r.randint(30, w - 60), y + r.randint(98, 118)
        c = r.choice(["#8a3a30", "#9a8a4a", "#4a7a78"])
        for q in range(9):
            s.line(a + q * 3, b + r.randint(0, 12), a + q * 3 + r.randint(1, 7), b + r.randint(0, 12), c)


def far():
    """굴의 안쪽 벽"""
    w, h = 1500, 460
    s = Room(w, h, 0, -TOP, 4)
    s.im.paste(surface(w, h, "#2a3336", 24, 12, 7, lost=0.01, under="#1c2022"), (0, 0))
    r = s.r
    for x in range(20, w, 92):  # 굴을 받치는 갈비뼈
        s.rect(x, -TOP, 13, h, "#262d31")
        s.rect(x, -TOP, 2, h, "#48545a")
        s.rect(x + 11, -TOP, 2, h, "#13181a")
        for y in range(-90, 210, 30):
            s.rect(x + 5, y, 2, 2, "#5a666c")
        if x % 3 == 0:  # 대피 자리
            s.rect(x + 34, 96, 26, 100, "#07090a")
            s.rect(x + 34, 96, 26, 2, "#4c585e")
            s.rect(x + 35, 98, 2, 98, "#101416")
    for y, c in ((60, "#3e464a"), (67, "#4a3c30"), (73, "#33393c"), (84, "#3c3438")):
        for x in range(0, w, 4):
            sag = abs(math.sin(x / 46 * math.pi)) * 5
            s.rect(x, y + sag, 4, 3, c)
            s.rect(x, y + sag, 4, 1, shade(c, 1.5))
    for x in range(66, w, 184):  # 굴 안의 작은 등
        s.box(x, 104, 9, 5, "#4a5458")
        s.rect(x + 1, 107, 7, 2, "#f0c070" if x % 5 else "#4a3a28")
    for _ in range(30):
        s.rect(r.randint(0, w), r.randint(40, 150), 1, r.randint(10, 50), "#1a2022")
    s.rect(0, 190, w, 180, "#0a0d0f")
    s.rect(0, 190, w, 2, "#3c464a")
    xx, yy = grid(w, h)
    L = np.zeros((h, w, 3)) + np.array([0.66, 0.74, 0.76])
    for x in range(66, w, 184):
        if x % 5:
            d = np.hypot(xx - x - 4, yy - 208) / 110
            L += (0.9 * np.clip(1 - d, 0, 1) ** 1.6)[..., None] * np.array(WARM)
    save_alpha(s, "subway_far.png", light=L)


def train():
    w, h = 1910, 460
    s = Room(w, h, 0, -TOP, 7)
    r = s.r
    # 선로
    s.rect(0, 178, w, 190, "#15191b")
    for _ in range(2600):
        a, b = r.randint(0, w), r.randint(178, 214)
        s.rect(a, b, r.choice([1, 2, 3]), 1, shade("#3a3c3c", r.uniform(0.4, 1.2)))
    for x in range(0, w, 17):
        s.poly([(x + 3, 182), (x + 11, 182), (x + 8, 212), (x - 2, 212)], "#2a2420")
        s.rect(x + 3, 182, 8, 1, "#4a4038")
    for y in (184, 197):
        s.rect(0, y, w, 1, "#a09888")
        s.rect(0, y + 1, w, 2, "#4c4640")
    car(s, -150, 474, False, 0)
    car(s, 330, 474, True, 1)
    car(s, 810, 474, False, 2)
    s.rect(324, 70, 6, 130, "#0a0c0e")
    s.rect(804, 70, 6, 130, "#0a0c0e")
    # 맨 앞 운전실
    x, y = 1284, 58
    s.poly([(x, y - 9), (x + 34, y - 6), (x + 56, y + 24), (x + 64, y + 78), (x + 64, y + 142), (x, y + 150)], "#59656c")
    s.poly([(x + 6, y + 8), (x + 32, y + 9), (x + 49, y + 32), (x + 54, y + 66), (x + 6, y + 66)], "#0a0e11")
    s.line(x + 34, y - 6, x + 56, y + 24, "#90a0a8")
    s.line(x + 56, y + 24, x + 64, y + 78, "#90a0a8")
    for k in range(9):
        t = k / 9 * math.tau
        s.line(x + 28, y + 36, x + 28 + math.cos(t) * 17, y + 36 + math.sin(t) * 19, "#7c9298")
    s.splat(x + 28, y + 40, 12, "#5a1418")
    s.rect(x, y + 80, 64, 7, LINE)
    s.box(x + 46, y + 96, 15, 10, "#3a4248")
    s.rect(x + 49, y + 98, 11, 6, "#ffe9b0")
    s.rect(x + 40, y + 124, 26, 18, "#2a3034")
    # 선로 위에 떨어진 것들
    for a, c in ((1420, "#5a4a3c"), (1530, "#4a5058"), (1700, "#5a4a3c")):
        s.poly(blob(r, a, 196, 26, 9), shade(c, 0.6))
        s.poly(blob(r, a + 4, 191, 17, 7), c)
        s.bars(a, 186, 3)
    sheet_body(s, 1590, 194, 60, "#6c706c")
    xx, yy = grid(w, h)
    L = np.zeros((h, w, 3)) + np.array([0.4, 0.47, 0.5])
    for x, y0, rr, p, col in ((570, 100, 300, 0.85, (1.0, 0.92, 0.66)), (1360, 160, 170, 1.2, WARM), (140, 110, 170, 0.25, COLD), (1040, 110, 180, 0.3, COLD)):
        d = np.hypot(xx - x, (yy - TOP - y0) * 1.2) / rr
        L += (p * np.clip(1 - d, 0, 1) ** 1.4)[..., None] * np.array(col)
    save_alpha(s, "subway_mid.png", light=L)


def ceiling(s, em):
    r = s.r
    xx, yy = grid(W, TOP + 36)
    a = np.array(rgb("#30383a"), float) * (0.82 + 0.22 * noise(xx // 2, yy, 3) + 0.1 * blotch(xx, yy, 14, 4))[..., None]
    a *= (0.45 + 0.55 * np.clip((yy - 40) / 90, 0, 1))[..., None]
    s.im.paste(Image.fromarray(np.dstack([a, np.full(xx.shape, 255.0)]).astype(np.uint8), "RGBA"), (0, 0))
    for x in range(-OFF, WORLD + 100, 62):  # 들보
        s.rect(x, -TOP, 11, TOP + 30, "#3b4447")
        s.rect(x, -TOP, 1, TOP + 30, "#58646a")
        s.rect(x + 11, -TOP, 3, TOP + 30, "#15191b")
        s.rect(x + 3, 22, 2, 2, "#6a767a")
        s.rect(x + 7, 22, 2, 2, "#6a767a")
    for y, h, c in ((-60, 9, "#3c464a"), (-34, 7, "#4a3a2e"), (-4, 12, "#48525a"), (13, 5, "#6a4a34"), (21, 4, "#3e4a48")):  # 배관
        for k in range(h):
            s.rect(-OFF, y + k, W, 1, shade(c, [1.5, 1.15, 1.0, 0.9, 0.8, 0.7, 0.62, 0.56, 0.5, 0.46, 0.42, 0.4][min(11, k * 12 // h)]))
        for x in range(-60 + y % 40, WORLD + 60, 118):
            s.rect(x, y - 1, 5, h + 2, shade(c, 0.75))
            s.rect(x, y - 1, 1, h + 2, shade(c, 1.4))
            s.rust(x, y + h, 6, 2)
    for _ in range(26):  # 새는 물자국
        s.rect(r.randint(-40, WORLD + 60), 0, r.randint(2, 7), r.randint(8, 34), "#262c2c")
    s.rect(-OFF, 31, W, 5, "#4c585a")
    s.rect(-OFF, 31, W, 1, "#7c8a8c")
    s.rect(-OFF, 36, W, 3, "#101416")


def wall(s, x, w, seed, band=True, lost=0.03):
    s.im.paste(surface(w, G - 36, TILE, 12, 8, seed, lost=lost), (x + OFF, TOP + 36))
    if band:
        s.rect(x, 82, w, 5, LINE)
        s.rect(x, 82, w, 1, shade(LINE, 1.4))
        s.rect(x, 88, w, 1, "#a8a48c")
        for _ in range(w // 14):
            s.rect(x + s.r.randint(0, w - 9), 82, s.r.randint(2, 9), 7, shade(TILE, 0.6))
    s.rect(x, G - 9, w, 9, "#3a4442")
    s.rect(x, G - 9, w, 1, "#74807c")


def pillar(s, x, no):
    with s.bit(x - 22, 36, x + 22, 216, (5, 0)) as p:
        p.im.paste(surface(32, 172, "#7c8a86", 8, 8, 40 + no, False, 0.03), (int(x - 16 + p.off), 36 - p.y0))
        p.rect(x - 16, 36, 2, 172, "#a4b0aa")
        p.rect(x + 9, 36, 7, 172, "#4c5654")
        p.box(x - 19, 36, 38, 8, "#525e5e")
        p.box(x - 19, 200, 38, 12, "#444e4e")
        for k in range(0, 26, 8):
            p.poly([(x - 16, 168 + k), (x + 15, 160 + k), (x + 15, 164 + k), (x - 16, 172 + k)], "#a88a30")
        p.box(x - 11, 96, 22, 22, "#24505a")
        p.text(x - 9 + (5 if no < 10 else 0), 101, "%d-%d" % (no, no % 4 + 1), "#d4d8c8", TINY)
        if no % 2:  # 붙여 놓은 종이
            for k in range(4):
                a, b = x - 12 + (k % 2) * 13, 124 + (k // 2) * 17 + k
                p.rect(a, b, 10, 13, ["#a8a48c", "#8c8874", "#b0a08c", "#98988c"][k])
                p.oval(a + 5, b + 4, 2, 2, "#4c443c")
                p.rect(a + 2, b + 8, 6, 1, "#5c5648")
                p.rect(a + 2, b + 10, 4, 1, "#5c5648")
        else:
            p.splat(x, 140, 10, "#561519")
            p.hand(x - 4, 146)


def bench(s, x, w):
    with s.bit(x, 170, x + w, 214) as b:
        for k in range(0, w - 8, 21):  # 철제 좌석
            b.poly([(x + k, 172), (x + k + 18, 172), (x + k + 19, 189), (x + k + 1, 189)], "#5a6a70")
            for q in range(3, 17, 4):
                b.rect(x + k + q, 175, 2, 11, "#36444a")
            b.rect(x + k, 172, 18, 1, "#90a2a8")
            b.poly([(x + k - 1, 190), (x + k + 19, 190), (x + k + 20, 194), (x + k - 2, 194)], "#748890")
        b.rect(x, 194, w - 4, 3, "#2c3438")
        for k in (5, w - 14):
            b.rect(x + k, 197, 3, 14, "#48545a")
            b.rect(x + k - 4, 210, 11, 2, "#38444a")


def kiosk(s, em, x):
    """무너지다 만 매점"""
    r = s.r
    w = 138
    with s.bit(x - 6, 92, x + w + 6, 214, (6, 2)) as b:
        b.box(x, 96, w, 114, "#4c4438")
        b.rect(x + 5, 122, w - 10, 48, "#14130f")
        for j in range(3):  # 안쪽 선반과 남은 물건
            y = 134 + j * 13
            b.rect(x + 7, y, w - 14, 2, "#6a5a44")
            for k in range(x + 9, x + w - 12, 4):
                if r.random() < 0.62 - j * 0.12:
                    n = r.randint(5, 9)
                    c = r.choice(["#8c4436", "#4c7c68", "#a4904c", "#546c94", "#8c8c80", "#7c4c6c"])
                    b.rect(k, y - n, 3, n, c)
                    b.rect(k, y - n, 3, 1, shade(c, 1.5))
        b.rect(x + 56, 142, 28, 28, "#0c0b0a")
        b.poly([(x + 60, 170), (x + 61, 156), (x + 66, 150), (x + 74, 151), (x + 79, 157), (x + 80, 170)], "#1f1b1a")  # 안에 숨은 것
        b.oval(x + 70, 147, 5, 6, "#1f1b1a")
        b.box(x - 3, 170, w + 6, 8, "#7c6c54")
        b.box(x, 178, w, 32, "#5a4a3c")
        for k in range(4, w - 20, 27):  # 앞에 꽂힌 잡지
            b.rect(x + k, 182, 23, 22, "#2a241e")
            for q in range(2):
                c = r.choice(["#8a4a3c", "#4a6a7c", "#8c8050", "#6c5a74", "#a09c88"])
                b.rect(x + k + 1 + q * 11, 184 + q, 10, 14, c)
                b.rect(x + k + 2 + q * 11, 186 + q, 8, 2, shade(c, 1.6))
                b.oval(x + k + 6 + q * 11, 193 + q, 2, 2, shade(c, 0.6))
        b.box(x - 4, 96, w + 8, 21, "#7c2c28")
        b.rect(x - 2, 98, w + 4, 2, "#b04c40")
        b.text(x + 14, 101, "HJ 매점", "#f0e2c0")
        b.poly([(x + 88, 98), (x + 116, 98), (x + 108, 106), (x + 112, 115), (x + 90, 115), (x + 96, 107)], "#241414")
        for k in range(0, w + 8, 10):  # 차양
            n = r.randint(6, 12)
            c = "#8a3a30" if k // 10 % 2 else "#9c9480"
            b.poly([(x - 4 + k, 117), (x + 5 + k, 117), (x + 4 + k, 117 + n), (x - 4 + k, 117 + n - 1)], c)
        b.poly([(x + 98, 118), (x + 134, 124), (x + 132, 169), (x + 99, 162)], "#565c60")  # 떨어지다 걸린 셔터
        for k in range(0, 44, 5):
            b.line(x + 98, 121 + k, x + 133, 127 + k, "#343a3e")
            b.line(x + 98, 120 + k, x + 133, 126 + k, "#7c8488")
    s.splat(x + 40, 188, 11, "#5a1519")
    for k in range(16):  # 쏟아진 물건
        c = r.choice(["#8c4436", "#4c7c68", "#a4904c", "#546c94", "#a8a898"])
        s.rect(x + r.randint(-6, w + 14), 209 + r.randint(0, 9), r.randint(2, 5), 2, c)


def route_map(s, x, y):
    with s.bit(x, y, x + 96, y + 52) as b:
        b.box(x, y, 96, 52, "#3a464a")
        b.rect(x + 3, y + 3, 90, 46, "#a4a694")
        b.rect(x + 3, y + 3, 90, 8, LINE)
        b.text(x + 6, y + 3, "노선도", "#dfe4d4", TINY)
        lines = [("#2f7f86", [(8, 22), (30, 22), (44, 32), (88, 32)]), ("#a8502c", [(14, 44), (30, 38), (56, 38), (70, 18), (88, 18)]), ("#6c7a34", [(22, 14), (22, 34), (40, 45), (84, 45)])]
        for c, pts in lines:
            for p, q in zip(pts, pts[1:]):
                b.line(x + p[0], y + p[1], x + q[0], y + q[1], c, 2)
                for t in (0, 0.34, 0.67):
                    b.rect(x + p[0] + (q[0] - p[0]) * t - 1, y + p[1] + (q[1] - p[1]) * t - 1, 3, 3, "#ecebdc")
                    b.rect(x + p[0] + (q[0] - p[0]) * t, y + p[1] + (q[1] - p[1]) * t, 1, 1, "#22282a")
        b.oval(x + 44, y + 32, 3, 3, "#c03028")
        for px, py in ((34, 14), (58, 26), (48, 40), (72, 24), (64, 49)):
            b.rect(x + px, y + py, 8, 1, "#5c6058")
        b.poly([(x + 93, y + 3), (x + 70, y + 3), (x + 93, y + 20)], "#6c6c60")
    s.splat(x + 26, y + 34, 8, "#5c1418")


def vending(s, em, x, c, lit, on=None):
    r = s.r
    with s.bit(x, 124, x + 46, 212, (5, 1)) as b:
        b.box(x, 126, 46, 85, c)
        b.rect(x + 1, 127, 2, 83, shade(c, 1.45))
        b.rect(x + 41, 127, 4, 83, shade(c, 0.6))
        b.rect(x + 4, 130, 30, 48, "#0c1114")
        for j in range(4):
            b.rect(x + 4, 141 + j * 12, 30, 1, "#4a5458")
            for k in range(6):
                if r.random() < 0.7:
                    q = r.choice(["#8c3c30", "#3c7860", "#a08c40", "#4c6494", "#a0a094"])
                    b.rect(x + 5 + k * 5, 133 + j * 12, 3, 8, q)
                    b.rect(x + 5 + k * 5, 135 + j * 12, 3, 2, shade(q, 1.6))
        b.rect(x + 36, 136, 6, 12, "#23292c")
        b.rect(x + 37, 138, 4, 2, "#58b088" if lit else "#3a4442")
        b.rect(x + 37, 152, 4, 7, "#9a9c90")
        b.rect(x + 5, 185, 28, 12, "#0a0c0e")
        b.rect(x + 5, 185, 28, 2, "#4a5054")
        b.rect(x + 3, 200, 34, 7, shade(c, 0.7))
        b.line(x + 6, 176, x + 24, 131, "#6a8488")
        if not lit:  # 부서진 앞유리
            b.poly(blob(r, x + 20, 158, 9, 13, 10), "#050708")
            for k in range(7):
                t = k / 7 * math.tau
                b.line(x + 20 + math.cos(t) * 9, 158 + math.sin(t) * 12, x + 20 + math.cos(t) * 14, 158 + math.sin(t) * 19, "#8aa4a8")
    if lit:
        em(on).rect(x + 4, 129, 30, 2, "#d8f4ea")


def poster(s, x, y, kind):
    """지어낸 광고"""
    with s.bit(x, y, x + 46, y + 68) as b:
        b.box(x, y, 46, 68, "#3a4246")
        c = ["#7a4438", "#3c5a6c", "#7c7040"][kind]
        for k in range(62):
            b.rect(x + 3, y + 3 + k, 40, 1, shade(c, 1.15 - k * 0.007))
        if kind == 0:  # 라면
            b.poly([(x + 8, y + 32), (x + 38, y + 32), (x + 32, y + 48), (x + 14, y + 48)], "#a83c2c")
            b.oval(x + 23, y + 32, 15, 4, "#d0a050")
            for k in range(6):
                b.line(x + 12 + k * 4, y + 31, x + 15 + k * 4, y + 34, "#f0d488")
            b.oval(x + 28, y + 31, 4, 2, "#f0ead0")
            b.rect(x + 27, y + 30, 2, 2, "#e08c28")
            for k in range(3):
                b.line(x + 15 + k * 7, y + 26, x + 17 + k * 7, y + 18, "#b89c8c")
            b.text(x + 8, y + 52, "SY라면", "#f0e0b8", TINY)
        elif kind == 1:  # 산과 바다
            b.oval(x + 32, y + 16, 6, 6, "#d0c090")
            b.poly([(x + 3, y + 40), (x + 14, y + 20), (x + 24, y + 36), (x + 31, y + 27), (x + 43, y + 42)], "#24404a")
            b.rect(x + 3, y + 40, 40, 11, "#34687c")
            for k in range(7):
                b.rect(x + 5 + k * 5, y + 42 + k % 3 * 3, 4, 1, "#7ca4ac")
            b.text(x + 6, y + 53, "떠나자", "#e4e4d0", TINY)
        else:  # 사람 얼굴이 긁혀 나간 광고
            b.poly([(x + 8, y + 50), (x + 13, y + 37), (x + 33, y + 37), (x + 38, y + 50)], "#2c3440")
            b.oval(x + 23, y + 26, 9, 11, "#b09478")
            b.poly([(x + 13, y + 24), (x + 15, y + 13), (x + 30, y + 12), (x + 34, y + 25), (x + 28, y + 18)], "#2a2220")
            for k in range(9):
                b.line(x + 12 + k * 2, y + 18 + k % 3 * 2, x + 18 + k * 2, y + 34 - k % 4, "#201c1a")
            b.text(x + 5, y + 53, "TH 학원", "#ece0b0", TINY)
        b.line(x + 6, y + 60, x + 22, y + 5, shade(c, 1.5))
        if kind != 1:
            b.poly([(x + 43, y + 3), (x + 24, y + 3), (x + 34, y + 12), (x + 43, y + 28)], "#8c8a7c")
            b.poly([(x + 24, y + 3), (x + 34, y + 12), (x + 25, y + 14)], "#c0bcaa")


def sign(s, em, x, y, w, label, arrow="", lit=False, on=None, sub=""):
    with s.bit(x, y - 14, x + w, y + 20, None) as b:
        for k in (8, w - 10):
            b.rect(x + k, y - 12, 2, 12, "#48545a")
        b.box(x, y, w, 20, "#1f4a54" if not arrow else "#8a7428")
        b.rect(x + 2, y + 16, w - 4, 2, "#c8c4a8" if not arrow else "#2a2618")
        if not lit:
            b.text(x + 7, y + 3, label, "#c4c8b8" if not arrow else "#1e1c16")
            b.text(x + 9 + BIG.getlength(label), y + 6, sub, "#8c988c", TINY)
        if arrow:
            a = x + w - 17
            b.poly([(a, y + 8), (a + 6, y + 8), (a + 6, y + 4), (a + 12, y + 9), (a + 6, y + 14), (a + 6, y + 10), (a, y + 10)], "#1e1c16")


def doors(s, em, x0, x1):
    """스크린도어. 유리 너머로 멈춘 전동차가 보인다"""
    r = s.r
    s.rect(x0, 36, x1 - x0, G - 36, "#3a444a")
    s.rect(x0, 40, x1 - x0, 12, "#28343a")
    # 위쪽 상자
    s.rect(x0, 54, x1 - x0, 32, "#667278")
    s.rect(x0, 54, x1 - x0, 1, "#a4b0b4")
    s.rect(x0, 84, x1 - x0, 2, "#2a3236")
    for x in range(x0, x1, 58):
        s.rect(x, 54, 1, 32, "#39444a")
        s.rect(x + 4, 57, 2, 2, "#8c989c")
        s.rect(x + 4, 79, 2, 2, "#8c989c")
    s.rust(x0 + 10, 86, x1 - x0 - 20, 14, "#54382a")
    x, i = x0 + 3, 0
    while x + 30 < x1:
        ww = 34 if i % 3 else 40
        door = i % 3 == 0
        c = "#76848a" if door else "#56636a"
        s.rect(x - 2, 88, ww + 4, G - 88, c)
        s.rect(x - 2, 88, 1, G - 88, shade(c, 1.5))
        s.rect(x + ww + 1, 88, 1, G - 88, shade(c, 0.5))
        broken = i in (1, 3, 4, 8)
        if door:
            for u in (0, 1):
                gap = 7 if i == 3 else 0
                a = x + u * 20 + (gap if u else 0)
                pw = 18 - gap
                s.rect(a, 90, 19 - gap, 118, "#6c7a80")
                pane(s, a + 2, 94, pw - 3, 88, broken)
                s.rect(a + 1, 186, pw, 3, "#a88a30")
            if i == 3:
                s.hole(x + 13, 91, 13, 117)
        else:
            pane(s, x + 1, 92, ww - 2, 92, broken)
            s.box(x + 1, 187, ww - 2, 18, "#49565c")
            s.rect(x + 6, 191, 10, 7, "#a88a30" if i % 2 else "#8a3c30")
        for _ in range(r.randint(0, 2)):
            s.hand(x + r.randint(4, ww - 10), r.randint(110, 158), "#661a1e")
        x += ww + 5
        i += 1
    s.rect(x0, G - 3, x1 - x0, 3, "#252d31")
    s.rect(x0, 88, 3, G - 88, "#7c8a90")
    s.splat(x0 + 95, 150, 14, "#5e161a")
    # 전광판 (글자는 backdrop.gd 가 그린다)
    with s.bit(x0 + 104, 56, x0 + 212, 80, None) as b:
        b.box(x0 + 104, 56, 108, 24, "#23292c")
        b.rect(x0 + 107, 59, 102, 18, "#090807")
        for k in range(x0 + 108, x0 + 208, 2):
            for q in range(60, 77, 2):
                b.rect(k, q, 1, 1, "#1c1410")
    s.text(x0 + 32, 62, "승강문 3", "#d8dcd0")
    s.text(x0 + 238, 62, "은솔숲 방면", "#d8dcd0")


def collapse(s, x0, x1):
    """무너진 천장. 위층의 들보와 어둠이 보인다"""
    r = s.r
    mid = (x0 + x1) / 2
    hole = [(x0 + 34, 38), (x0 + 48, 20), (x0 + 42, -6), (x0 + 58, -30), (x0 + 74, -70), (x0 + 90, -101), (x1 - 70, -101), (x1 - 62, -66), (x1 - 44, -36), (x1 - 50, -8), (x1 - 34, 14), (x1 - 40, 40), (x1 - 66, 58), (x1 - 94, 50), (x1 - 122, 66), (x1 - 160, 52), (x0 + 118, 64), (x0 + 82, 50), (x0 + 58, 56)]
    s.poly([(a + (4 if a > mid else -4), b + 3) for a, b in hole], "#5a5a54")
    s.poly([(a + (2 if a > mid else -2), b + 1) for a, b in hole], "#8a8a80")
    s.poly(hole, "#0b0d0f")
    for y, c in ((-52, "#23282a"), (-16, "#2e3436"), (20, "#373d3e")):  # 안쪽 들보
        a = 34 + (y + 60) * -0.1
        s.rect(x0 + 60 + a * 0.3, y, x1 - x0 - 120, 9, c)
        s.rect(x0 + 60 + a * 0.3, y, x1 - x0 - 120, 1, shade(c, 1.6))
        s.rect(x0 + 60 + a * 0.3, y + 9, x1 - x0 - 120, 4, "#060708")
    for k in range(9):
        a = x0 + 70 + k * 23
        s.rect(a, -90, 5, 160 if k % 3 == 0 else 106, "#1c2123")
        s.rect(a, -90, 1, 130, "#394144")
    s.bars(x0 + 60, 48, 7)
    for a, b in ((x0 + 88, 48), (x0 + 124, 62), (x0 + 165, 50), (x1 - 124, 62), (x1 - 92, 48), (x1 - 60, 52)):
        s.bars(a, b, 5)
    s.poly([(x1 - 118, 24), (x1 - 56, 34), (x1 - 66, 74), (x1 - 104, 66)], "#59605e")  # 매달린 판
    s.line(x1 - 118, 24, x1 - 56, 34, "#949c98")
    s.line(x1 - 66, 74, x1 - 104, 66, "#2c3232", 2)
    s.bars(x1 - 86, 68, 5)
    # 벽의 상처
    s.poly(blob(r, mid - 26, 112, 58, 34, 20), "#2a2622")
    s.poly(blob(r, mid - 26, 114, 52, 29, 20), "#171614")
    for j in range(5):
        for k in range(-5, 5):
            if r.random() < 0.8 and abs(k * 10 + 4) + abs(j - 2) * 12 < 50:
                s.rect(mid - 26 + k * 10 + (j % 2) * 5, 92 + j * 9, 9, 7, shade("#5a3a30", r.uniform(0.6, 1.05)))
    # 쏟아진 더미
    for _ in range(330):
        q = r.random()
        a = x0 + 34 + q * (x1 - x0 - 70)
        top = (math.sin(q * math.pi) ** 0.9) * 62 * (0.72 + 0.28 * math.sin(q * 15 + 1))
        b = 212 - r.random() ** 0.75 * top
        n = r.randint(3, 13)
        c = shade(r.choice(["#6c706a", "#5c5e5a", "#54504a", TILE]), (0.45 + 0.65 * (212 - b) / 62) * r.uniform(0.8, 1.15))
        pts = [(a - n, b + r.randint(1, 4)), (a - n * 0.3, b - n * 0.6), (a + n, b - r.randint(0, 4)), (a + n * 0.6, b + n * 0.6)]
        s.poly([(u + 1, v + 1) for u, v in pts], "#121416")
        s.poly(pts, c)
        s.line(*pts[0], *pts[1], shade(c, 1.35))
        s.line(*pts[1], *pts[2], shade(c, 1.35))
    with s.bit(mid - 60, 110, mid + 80, 206) as b:  # 비스듬히 박힌 들보
        b.poly([(mid - 20, 200), (mid - 4, 204), (mid + 66, 126), (mid + 54, 118)], "#5a5f5c")
        b.line(mid - 20, 200, mid + 54, 118, "#a0a69e", 2)
        b.line(mid - 4, 204, mid + 66, 126, "#30363a", 3)
        b.bars(mid + 60, 120, 1)
    for _ in range(12):
        a = x0 + r.uniform(0.2, 0.8) * (x1 - x0)
        s.line(a, 176, a + r.randint(-12, 12), 176 - r.randint(6, 26), "#7a4a36")
    s.poly([(x0 + 66, 210), (x0 + 72, 200), (x0 + 84, 199), (x0 + 90, 210)], "#7e7a6c")  # 깔린 손
    for k in range(4):
        s.rect(x0 + 72 + k * 4, 194 + abs(k - 1), 2, 8, "#7e7a6c")
    s.splat(x0 + 80, 208, 9, "#5a1418", False)


def edge(s, em, x0, x1):
    """스크린도어가 없는 끝자락. 불 꺼진 선로가 그대로 드러난다"""
    r = s.r
    s.hole(x0, 58, x1 - x0, 138)
    s.rect(x0, 36, x1 - x0, 22, "#3e494d")
    s.rect(x0, 56, x1 - x0, 3, "#161b1d")
    s.rust(x0, 59, x1 - x0, 9, "#3a2a24")
    s.rect(x0, 196, x1 - x0, 14, "#59615c")
    s.rect(x0, 196, x1 - x0, 1, "#98a098")
    s.rect(x0, 201, x1 - x0, 7, "#94792c")
    for x in range(x0, x1, 5):
        s.rect(x, 202, 2, 2, "#c0a248")
        s.rect(x + 2, 205, 2, 2, "#c0a248")
    for _ in range(9):
        a = r.randint(x0, x1 - 20)
        s.rect(a, 200, r.randint(6, 22), 9, "#4a4c46")
    s.splat(x0 + 190, 200, 13, "#5a1418", True)
    with s.bit(x0 + 14, 150, x0 + 110, 212) as b:  # 쓰러진 난간과 공사 가림막
        for k in range(4):
            b.rect(x0 + 18 + k * 28, 156 + (k == 3) * 16, 3, 54 - (k == 3) * 16, "#8a7a3c")
        b.line(x0 + 18, 158, x0 + 104, 160, "#a8964c", 3)
        b.line(x0 + 18, 178, x0 + 84, 180, "#a8964c", 3)
        b.line(x0 + 80, 180, x0 + 108, 200, "#a8964c", 3)
    tape(s, x0 + 104, 160, x0 + 300, 172)
    with s.bit(x1 - 48, 88, x1 - 26, 198) as b:  # 신호등
        b.rect(x1 - 38, 128, 4, 70, "#3c464a")
        b.box(x1 - 46, 92, 20, 38, "#262c30")
        for k in range(3):
            b.oval(x1 - 36, 98 + k * 12, 4, 4, ["#4a2420", "#4a4020", "#1e3c2c"][k])
    em("sig").oval(x1 - 36, 98, 4, 4, "#ff4a34")
    em("sig").oval(x1 - 37, 97, 1, 1, "#ffd0b0")


def stairs(s, em, x0, x1):
    """막힌 출구 계단"""
    r = s.r
    # 뚫린 벽 안쪽
    s.rect(x0 + 40, 58, 236, 152, "#1a2022")
    s.poly([(x0 + 40, 58), (x0 + 276, 58), (x0 + 276, 72), (x0 + 40, 120)], "#242b2d")
    n = 14
    for k in range(n):
        y = 210 - k * 9
        a = x0 + 52 + k * 15
        c = shade("#6e7770", 0.95 - k * 0.035)
        s.rect(a, y - 9, x0 + 276 - a, 9, shade(c, 0.6))
        s.rect(a, y - 9, x0 + 276 - a, 3, c)
        s.rect(a, y - 9, x0 + 276 - a, 1, shade(c, 1.35))
        s.rect(a, y - 6, 2, 6, shade(c, 0.4))
        s.rect(a + 2, y - 8, 8, 1, "#a08430")
    s.rect(x0 + 34, 52, 248, 7, "#58656a")
    s.rect(x0 + 34, 52, 248, 1, "#94a2a6")
    s.rect(x0 + 34, 52, 7, 158, "#55626a")
    s.rect(x0 + 276, 52, 7, 158, "#3c474c")
    s.rect(x0 + 34, 52, 1, 158, "#94a2a6")
    with s.bit(x0 + 44, 60, x0 + 280, 204, (3, 4)) as b:  # 손잡이
        b.line(x0 + 56, 176, x0 + 270, 47 + 16, "#8c9a9c", 3)
        for k in range(5):
            a = x0 + 62 + k * 46
            b.line(a, 173 - k * 25, a, 202 - k * 27, "#6a787c", 2)
    # 책상과 의자로 막은 더미
    with s.bit(x0 + 96, 104, x0 + 272, 212) as b:
        def desk(a, c, t, w=58):
            b.poly([(a, c), (a + w, c + t), (a + w, c + t + 5), (a, c + 5)], "#7c6248")
            b.line(a, c, a + w, c + t, "#b0906c")
            b.line(a + 4, c + 5, a + 2 - t * 0.4, c + 34, "#5c666a", 2)
            b.line(a + w - 5, c + t + 5, a + w - 7 - t * 0.4, c + t + 34, "#5c666a", 2)
            b.rect(a + 14, c + 6 + t * 0.4, 26, 11, "#54606a")

        def chair(a, c, f):
            b.line(a, c, a + 5 * f, c + 22, "#6a7478", 2)
            b.poly([(a - 2, c), (a + 9, c - 3), (a + 12, c + 11), (a + 1, c + 14)], "#7c4a34")
            b.poly([(a + 5 * f, c + 20), (a + 5 * f + 17, c + 17), (a + 5 * f + 18, c + 21), (a + 5 * f, c + 24)], "#7c4a34")
            b.line(a + 5 * f + 15, c + 20, a + 5 * f + 18, c + 36, "#6a7478", 2)
        desk(x0 + 104, 176, 0)
        desk(x0 + 168, 174, 3, 66)
        desk(x0 + 134, 140, -7, 62)
        chair(x0 + 202, 128, 1)
        chair(x0 + 112, 146, -1)
        desk(x0 + 176, 112, 9, 54)
        for k in range(3):
            b.poly([(x0 + 100 + k * 40, 192 - k * 19), (x0 + 172 + k * 30, 168 - k * 17), (x0 + 173 + k * 30, 173 - k * 17), (x0 + 101 + k * 40, 197 - k * 19)], shade("#84684a", 1.0 - k * 0.1))
    s.splat(x0 + 170, 158, 15, "#5c1519")
    s.hand(x0 + 150, 166)
    s.hand(x0 + 186, 122)
    # 보관함
    with s.bit(x0 + 296, 114, x0 + 398, 212, (4, 1)) as b:
        for i in range(4):
            for j in range(3):
                a, c = x0 + 298 + i * 25, 116 + j * 32
                col = shade("#566a70", r.uniform(0.85, 1.1))
                b.box(a, c, 24, 31, col)
                if (i, j) in ((1, 1), (3, 0), (2, 2)):  # 열린 문
                    b.rect(a + 2, c + 2, 20, 27, "#0a0d0f")
                    b.poly([(a + 2, c + 2), (a - 7, c + 6), (a - 7, c + 32), (a + 2, c + 28)], shade(col, 1.2))
                    if j == 1:
                        bag(b, a + 5, c + 29, "#7a4a3a", 1)
                else:
                    b.text(a + 4, c + 3, str(i * 3 + j + 11), "#a8b0a4", TINY)
                    b.rect(a + 18, c + 15, 2, 5, "#b0b4a8")
                    b.rect(a + 5, c + 24, 13, 1, shade(col, 0.6))
                    b.rect(a + 5, c + 26, 13, 1, shade(col, 0.6))


def tube(s, em, x, state, on=None):
    """천장 형광등. state: on, off, broken"""
    with s.bit(x - 32, 36, x + 32, 74, None) as b:
        if state == "broken":
            b.line(x - 22, 38, x - 20, 46, "#4c585c")
            b.poly([(x - 30, 46), (x - 28, 41), (x + 24, 66), (x + 21, 71)], "#66747a")
            b.poly([(x - 26, 48), (x - 25, 46), (x + 18, 67), (x + 17, 69)], "#a4b4b4")
            b.line(x + 23, 38, x + 25, 52, "#20262a")
        else:
            for k in (-22, 21):
                b.rect(x + k, 37, 1, 10, "#5c6a6e")
            b.poly([(x - 30, 50), (x - 25, 45), (x + 25, 45), (x + 30, 50)], "#6c7a80")
            b.rect(x - 28, 50, 56, 3, "#7c8a8a")
    if state == "on":
        em(on).rect(x - 28, 50, 56, 3, "#e8fff4")
        em(on).rect(x - 28, 50, 4, 3, "#a8c8bc")
        em(on).rect(x + 24, 50, 4, 3, "#a8c8bc")


def platform():
    fl = floor_tiles(W, 150, ["#575f5c"], 30, 51)
    st = Stage(31, fl)
    s, em, f = st.s, st.em, st.f
    r = s.r
    ceiling(s, em)
    wall(s, 28, 320, 21)
    wall(s, 700, 330, 23, lost=0.045)
    wall(s, 1030, 330, 25, band=False, lost=0.09)
    wall(s, 1690, 410, 27)

    # 매점, 노선도, 의자
    kiosk(s, em, 58)
    route_map(s, 214, 104)
    bench(s, 214, 90)
    with s.bit(270, 170, 330, 216) as b:
        slumped(b, 312, 211, "#5a6a54", "#46485a", "#2a201c", -1)
    em().rect(180, 121, 5, 3, "#ffe0a0")
    st.light(150, 140, 74, 0.8, WARM)
    sign(s, em, 208, 56, 104, "새벽골", sub="승강장")

    doors(s, em, 345, 690)

    # 역 이름판과 자판기
    with s.bit(770, 98, 934, 132) as b:
        b.box(770, 98, 164, 34, "#8c988e")
        b.rect(773, 101, 158, 28, "#b4b8a4")
        b.rect(773, 118, 158, 6, LINE)
        b.oval(852, 121, 5, 5, "#d8dccc")
        b.oval(852, 121, 3, 3, "#a03028")
        b.text(834, 102, "새벽골", "#1c2426")
        b.text(778, 107, "무영", "#4c5450", TINY)
        b.text(902, 107, "은솔숲", "#4c5450", TINY)
        b.poly([(916, 101), (931, 101), (931, 129), (921, 129), (925, 116)], "#4a4c44")
    s.splat(800, 116, 10, "#64161a")
    s.hand(882, 126, "#64161a")
    vending(s, em, 722, "#7c3430", True)
    vending(s, em, 772, "#34566c", False)
    poster(s, 836, 140, 0)
    poster(s, 890, 138, 2)
    with s.bit(946, 150, 990, 212, (4, 1)) as b:  # 소화전
        b.box(948, 152, 40, 58, "#8a2c28")
        b.rect(952, 156, 32, 34, "#2a1816")
        for k in range(4):
            b.rect(955 + k * 7, 160, 5, 24, "#b0a07c")
            b.rect(955 + k * 7, 160, 5, 1, "#e0d0a4")
        b.text(955, 194, "소화전", "#e8d8bc", TINY)
        b.poly([(970, 182), (978, 182), (982, 208), (974, 209)], "#b0a07c")
    em().rect(966, 146, 5, 3, "#ff5a40")
    st.light(968, 147, 46, 0.7, RED)

    collapse(s, 1028, 1350)
    edge(s, em, 1366, 1690)
    stairs(s, em, 1706, 2100)
    sign(s, em, 1738, 34, 118, "나가는 곳 2", ">")
    st.light(1797, 44, 84, 0.7, (1.0, 0.86, 0.4))

    for x, no in ((340, 3), (697, 4), (1022, 5), (1356, 6), (1698, 7)):
        pillar(s, x, no)
    # 등
    for x, state, on in ((140, "on", None), (390, "on", None), (640, "on", "a"), (890, "on", None), (1140, "broken", None), (1390, "off", None), (1640, "on", "b"), (1890, "on", None)):
        tube(s, em, x, state, on)
        if state == "on":
            st.light(x, 54, 158, 1.0 if not on else 1.05, COLD, on)
    st.light(745, 150, 70, 0.6, COLD)
    st.light(1200, 30, 150, 1.1, (0.62, 0.74, 1.0))
    st.light(1190, 150, 130, 0.55, (0.62, 0.74, 1.0), floor=False)
    st.light(1652, 98, 80, 1.0, RED, "sig")
    st.light(520, 120, 150, 0.35, (1.0, 0.92, 0.66))  # 전동차 안의 불빛
    st.light(1420, 160, 120, 0.4, WARM)

    # 앞에 놓인 것
    with s.bit(560, 176, 700, 222) as b:
        bag(b, 566, 214, "#4a5a4c", 0)
        bag(b, 640, 213, "#6a4a3c", 2)
        bag(b, 590, 215, "#54485a", 1)
    with s.bit(900, 196, 960, 222) as b:
        sheet_body(b, 902, 216, 54)
    with s.bit(1690, 186, 1740, 222) as b:
        bag(b, 1716, 215, "#5a4438", 0)
    with s.bit(1984, 180, 2090, 224) as b:
        for k, c in enumerate(("#4c5a48", "#6a3c30")):
            b.box(2004 + k * 26, 190, 20, 28, c)
            b.rect(2006 + k * 26, 190, 2, 28, shade(c, 1.35))
            for q in (8, 18):
                b.rect(2004 + k * 26, 190 + q, 20, 2, shade(c, 0.6))
    with s.bit(40, 186, 118, 222) as b:
        for j in range(2):
            for i in range(4 - j):
                c = shade("#5a5444", r.uniform(0.85, 1.1))
                a, y = 44 + i * 17 + j * 8, 217 - j * 8
                b.oval(a + 8, y - 4, 9, 4, shade(c, 0.6))
                b.oval(a + 8, y - 5, 8, 4, c)
                b.rect(a + 3, y - 8, 9, 1, shade(c, 1.3))
    for x, y, c, d in ((308, 220, "#6a6a60", 1), (324, 216, "#6a6a60", -1), (668, 226, "#5a3030", 1), (1110, 226, "#4a5058", 1), (1500, 218, "#6a5a48", -1), (1760, 222, "#5a5a58", 1)):
        shoe(s, x, y, c, d)

    # 바닥
    f.rect(-OFF, G, W, 1, "#8a948e")
    f.rect(-OFF, G + 1, W, 5, "#39413f")
    f.rect(28, G + 8, 2080, 8, "#8a7230")  # 노란 점자 바닥
    for x in range(28, 2100, 5):
        f.rect(x, G + 9, 2, 2, "#b49a48")
        f.rect(x + 2, G + 12, 2, 2, "#b49a48")
        if x % 25 == 3:
            f.rect(x, G + 8, 1, 8, "#5a4a24")
    for _ in range(34):
        f.rect(r.randint(28, 2060), G + 8, r.randint(6, 40), 8, r.choice(["#4a4c44", "#50524a", "#3c403c"]))
    for _ in range(60):
        f.crack(r.randint(30, 2080), G + r.randint(18, 98), r.randint(5, 14), "#22282a", 0.5)
    for _ in range(420):
        f.rect(r.randint(-60, 2090), G + r.randint(2, 104), r.choice([1, 1, 2, 3]), 1, r.choice(["#6c7672", "#2a3030", "#7c7864", "#8c8c80"]))
    for _ in range(150):  # 무너진 곳 둘레의 조각
        x, y = 1190 + r.gauss(0, 100), G + abs(r.gauss(0, 26)) + 3
        n = r.randint(1, 5)
        f.poly([(x, y), (x + n, y - n), (x + n * 2, y)], shade("#7c817a", r.uniform(0.6, 1.1)))
        f.rect(x, y + 1, n * 2, 1, "#1c2022")
    for x in (1366, 480, 1600):  # 유리 조각
        for _ in range(36):
            f.rect(x + r.gauss(60, 60), G + 5 + abs(r.gauss(0, 16)), r.choice([1, 1, 2]), 1, r.choice(["#8cacb0", "#b4d0d0", "#54707a"]))
    drag(f, 430, G + 34, 86, 0.5)
    drag(f, 1500, G + 74, 70, -0.6)
    for _ in range(26):
        f.splat(r.randint(60, 2060), G + r.randint(12, 100), r.randint(5, 13), "#481318", False)
    for _ in range(26):  # 종이와 표
        x, y = r.randint(50, 2060), G + r.randint(18, 100)
        c = r.choice(["#8a8876", "#7c8080", "#8c7c6c"])
        f.poly([(x, y), (x + 8, y - 1), (x + 10, y + 3), (x + 2, y + 4)], c)
        f.rect(x + 3, y + 1, 4, 1, shade(c, 0.6))
    # 무너진 곳 앞은 물이 고였다
    xx, yy = grid(W, 150)
    d = np.hypot((xx - OFF - 1200) / 190, (yy - 62) / 34) + 0.35 * (blotch(xx, yy * 3, 30, 4) - 0.5)
    st.wet = np.clip((1.0 - d) * 5, 0, 1)
    left_wall(s, "#4c5856", "#5a5a4c", "폐쇄")
    st.save("subway", (0.34, 0.4, 0.44), {"a": (480, 320), "b": (1480, 320)}, wet=(0.56, 74, 23))


def build():
    far()
    train()
    platform()


if __name__ == "__main__":
    build()
