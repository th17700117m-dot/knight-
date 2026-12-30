"""지하철 승강장 배경. gen_scenes.py 가 부른다. 먼 굴, 멈춘 전동차, 가까운 승강장 세 장과 깜빡이는 등이 켜진 모습.

왼쪽부터 매점과 의자, 스크린도어, 역 이름판과 자판기, 무너진 천장, 불 꺼진 선로, 막힌 계단.
"""
import math

import numpy as np

from gen_scenes import DEPTH, OFF, WORLD, barrel, bags, sandbags, shade
from pixel import blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (BIG, COLD, G, HUGE, INK, RED, TINY, TOP, W, WARM, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha,
                       shoe, surface, tape)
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
    inside = "#dcae62" if lit else "#1a2226"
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
        if q < 0.5 and ww > 30:  # 선반에 두고 내린 짐과 천장 광고
            s.rect(a, b + 15, ww, 1, shade(inside, 0.4))
            for k in range(r.randint(1, 2)):
                u = a + r.randint(3, ww - 14)
                s.rect(u, b + 10, 10, 5, shade(r.choice(["#7a4a3a", "#4a5a6a", "#5c5a3c"]), 0.9 if lit else 0.35))
                s.rect(u + 3, b + 9, 4, 1, shade(inside, 0.4))
        if lit and ww > 30:  # 천장 등, 봉, 의자 등받이
            s.rect(a + 4, b + 1, ww - 8, 2, "#fff0c0")
            s.rect(a + 3, b, 1, hh, "#f0d49c")
            s.rect(a + ww - 5, b, 1, hh, "#8c6c3c")
            for u in range(a + 6, a + ww - 10, 10):
                s.rect(u, b + hh - 9, 9, 9, "#8c3c34")
                s.rect(u, b + hh - 9, 9, 1, "#d07058")
                s.rect(u + 8, b + hh - 9, 1, 9, "#4c1c1c")
            for _ in range(5):
                s.rect(a + r.randint(4, ww - 8), b + r.randint(6, hh - 12), r.randint(2, 5), 1, "#7c2824")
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
            s.rect(k + 19, y + 24, 1, 118, shade(inside, 0.5))  # 안쪽 손잡이 기둥
            s.rect(k + 20, y + 24, 1, 118, shade(inside, 0.8))
            s.splat(k + 20, y + 120, 8, "#4c1418")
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
    tunnel(s, 1300, w)
    cab(s, 1284, 58)
    # 선로 위에 떨어진 것들
    for a, c in ((1420, "#5a4a3c"), (1530, "#4a5058"), (1700, "#5a4a3c")):
        s.poly(blob(r, a, 196, 26, 9), shade(c, 0.6))
        s.poly(blob(r, a + 4, 191, 17, 7), c)
        s.bars(a, 186, 3)
    xx, yy = grid(w, h)
    L = np.zeros((h, w, 3)) + np.array([0.4, 0.47, 0.5])
    for x, y0, rr, p, col in ((570, 100, 300, 1.15, (1.0, 0.86, 0.62)), (1360, 160, 170, 1.2, WARM), (140, 110, 170, 0.25, COLD), (1040, 110, 180, 0.3, COLD)):
        d = np.hypot(xx - x, (yy - TOP - y0) * 1.2) / rr
        L += (p * np.clip(1 - d, 0, 1) ** 1.4)[..., None] * np.array(col)
    save_alpha(s, "subway_mid.png", light=L)



def tunnel(s, x0, x1):
    """열차 앞쪽 굴의 벽. 콘크리트 조각판, 전선 받침, 대피 자리, 역 이름"""
    r = s.r
    s.im.paste(surface(x1 - x0, 134, "#4a5456", 46, 34, 33, shift=False, lost=0.0, dirt=1.2), (x0, TOP + 44))
    s.rect(x0, 44, x1 - x0, 14, "#1a2022")
    for x in range(x0 + 30, x1, 92):  # 전선 받침
        s.box(x, 62, 4, 48, "#5c686c")
        for k in range(4):
            s.rect(x - 4, 68 + k * 11, 12, 2, "#38444a")
            s.rect(x - 4, 68 + k * 11, 12, 1, "#7c8a8e")
    for k, c in enumerate(("#2c3436", "#5a3c30", "#2c3436", "#3c4a40")):
        for x in range(x0, x1, 2):
            sag = abs(math.sin((x - x0 - 32) / 92 * math.pi)) * 5
            s.rect(x, 65 + k * 11 + sag, 2, 3, c)
            s.rect(x, 65 + k * 11 + sag, 2, 1, shade(c, 1.7))
    s.rect(x0, 126, x1 - x0, 3, "#6c7678")  # 난간
    s.rect(x0, 129, x1 - x0, 1, "#1c2224")
    for x in range(x0 + 14, x1, 46):
        s.rect(x, 126, 2, 52, "#56625f")
    for x in (x0 + 150, x0 + 420):  # 대피 자리와 비상등
        s.rect(x, 96, 32, 82, "#0a0d0f")
        s.box(x - 3, 93, 38, 4, "#6c787a")
        s.rect(x - 3, 97, 3, 81, "#5a6668")
        s.rect(x + 32, 97, 3, 81, "#363f42")
        s.rect(x + 6, 116, 1, 62, "#66757a")  # 사다리
        s.rect(x + 18, 116, 1, 62, "#66757a")
        for k in range(7):
            s.rect(x + 6, 122 + k * 8, 13, 1, "#7c8a8e")
        s.box(x + 9, 84, 14, 8, "#2c5a40")
        s.rect(x + 11, 86, 10, 4, "#8ce0a8")
    x = x0 + 220
    s.box(x, 134, 84, 26, "#8c988e")  # 선로 쪽 역 이름
    s.rect(x + 2, 136, 80, 22, "#b4b8a4")
    s.rect(x + 2, 150, 80, 4, LINE)
    s.oval(x + 42, 152, 3, 3, "#e8e8dc")
    s.text(x + 27, 136, "희주역", "#1c2426")
    s.text(x + 3, 141, "태호역", "#5c6460", TINY)
    s.text(x + 58, 141, "서연역", "#5c6460", TINY)
    s.splat(x + 60, 146, 9, "#5a1418")
    for x, t in ((x0 + 108, "12"), (x0 + 330, "13"), (x0 + 520, "14")):  # 거리 표지
        s.box(x, 136, 16, 12, "#a89038")
        s.text(x + 3, 137, t, "#1e1c16", TINY)
    for x in range(x0 + 70, x1, 130):  # 물자국
        for k in range(9):
            s.rect(x + k * 2 + r.randint(-3, 3), 112, 1, r.randint(20, 62), "#262e2e")
    s.rect(x0, 172, x1 - x0, 6, "#2c3436")  # 물길
    s.rect(x0, 172, x1 - x0, 1, "#5c686a")


def cab(s, x, y):
    """맨 앞 운전실. 행선판, 와이퍼, 전조등, 찌그러진 문"""
    s.poly([(x, y - 9), (x + 40, y - 7), (x + 60, y + 14), (x + 68, y + 78), (x + 68, y + 142), (x, y + 150)], "#66727a")
    s.poly([(x + 60, y + 90), (x + 68, y + 78), (x + 68, y + 142), (x, y + 150), (x, y + 128), (x + 56, y + 122)], "#465258")
    s.line(x, y - 9, x + 40, y - 7, "#9caab0")
    s.line(x + 40, y - 7, x + 60, y + 14, "#90a0a8")
    s.line(x + 60, y + 14, x + 68, y + 78, "#90a0a8")
    # 기관사 문
    s.rect(x + 3, y + 10, 20, 128, "#2c363a")
    s.rect(x + 4, y + 11, 18, 126, "#747f86")
    s.rect(x + 7, y + 20, 12, 34, "#0a0e11")
    s.line(x + 8, y + 50, x + 13, y + 22, "#3c4c52")
    s.rect(x + 5, y + 66, 2, 12, "#c0c8c8")
    s.poly([(x + 8, y + 96), (x + 17, y + 92), (x + 20, y + 104), (x + 11, y + 109)], "#58646a")
    s.line(x + 8, y + 96, x + 17, y + 92, "#98a6ac")
    # 행선판
    s.poly([(x + 28, y - 3), (x + 44, y - 1), (x + 55, y + 11), (x + 28, y + 11)], "#14181a")
    s.text(x + 30, y, "회송", "#e08a34", TINY)
    # 앞 유리
    s.poly([(x + 27, y + 15), (x + 57, y + 15), (x + 61, y + 34), (x + 63, y + 68), (x + 27, y + 68)], "#22292d")
    s.poly([(x + 29, y + 17), (x + 55, y + 17), (x + 59, y + 35), (x + 61, y + 66), (x + 29, y + 66)], "#0a0e11")
    s.rect(x + 29, y + 60, 32, 6, "#1c2428")
    for k in range(4):
        s.rect(x + 32 + k * 5, y + 62, 2, 1, ["#8c3c30", "#4c7c5c", "#a08c40", "#5c686c"][k])
    for k in range(9):
        t = k / 9 * math.tau
        s.line(x + 45, y + 38, x + 45 + math.cos(t) * 13, y + 38 + math.sin(t) * 18, "#7c9298")
    s.line(x + 33, y + 68, x + 47, y + 44, "#2c363a", 2)
    s.line(x + 38, y + 60, x + 51, y + 36, "#8a989c")
    s.splat(x + 45, y + 42, 10, "#5a1418")
    s.poly([(x + 23, y + 80), (x + 68, y + 80), (x + 68, y + 87), (x + 23, y + 87)], LINE)
    s.rect(x + 23, y + 88, 45, 2, "#b4a878")
    s.text(x + 28, y + 91, "3031", "#c8ccc0", TINY)
    s.box(x + 48, y + 101, 18, 12, "#2c363a")
    s.rect(x + 50, y + 103, 8, 8, "#ffe9b0")
    s.rect(x + 51, y + 104, 3, 3, "#fffbe8")
    s.rect(x + 60, y + 104, 5, 6, "#7a2420")
    s.rect(x + 26, y + 126, 44, 14, "#2a3034")
    s.rect(x + 26, y + 126, 44, 1, "#6c787c")
    s.box(x + 66, y + 128, 9, 7, "#4a5458")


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
    r = s.r
    s.im.paste(surface(w, 40, "#3f6f70", 12, 8, seed + 60, lost=lost * 1.4, dirt=1.3), (x + OFF, TOP + G - 49))  # 허리 아래 옥색 타일
    s.rect(x, G - 51, w, 2, "#23302f")
    s.rect(x, G - 52, w, 1, "#9caaa0")
    xx, yy = grid(w, G - 45)
    a = np.array(s.im)
    part = a[TOP + 36:TOP + G - 9, x + OFF:x + OFF + w].astype(float)
    tile = part[..., :3].mean(-1) > 60
    gloss = tile & (yy % 8 == 1) & (noise((xx + yy // 8 % 2 * 6) // 12, yy // 8, seed + 5) > 0.72) & ((xx + yy // 8 % 2 * 6) % 12 > 1) & ((xx + yy // 8 % 2 * 6) % 12 < 6)
    part[gloss, :3] = part[gloss, :3] * 1.45 + 8  # 유약이 남은 타일
    v = blotch(xx, yy, 34, seed + 91) * 0.62 + blotch(xx, yy, 7, seed + 92) * 0.38 - np.minimum(yy, 150 - np.clip(yy - 90, 0, 60)) / 210
    for lim, k in ((0.36, 0.84), (0.45, 0.7), (0.54, 0.56)):
        part[v > lim, :3] = part[v > lim, :3] * k + np.array([8, 12, 9]) * (1 - k)
    a[TOP + 36:TOP + G - 9, x + OFF:x + OFF + w] = np.clip(part, 0, 255).astype(np.uint8)
    s.im.paste(Image.fromarray(a, "RGBA"), (0, 0))
    for _ in range(w // 9):  # 흘러내린 녹물과 석회
        u, y0, n = x + r.randint(0, w - 3), r.randint(38, 110), r.randint(14, 64)
        c = r.choice(["#5c4430", "#4a5450", "#7c867c", "#4c3a2c"])
        for k in range(n):
            if r.random() < 0.92 - k / n * 0.7:
                s.rect(u + (k % 17 == 0), y0 + k, 1 + (k < n * 0.35), 1, c)
    s.rect(x, G - 9, w, 9, "#2c3634")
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
                p.rect(a + 2, b + 2, 6, 2, ["#7a3430", "#3c4a50", "#3c4a50", "#7a3430"][k])
                p.rect(a + 2, b + 6, 6, 1, "#5c5648")
                p.rect(a + 2, b + 8, 5, 1, "#5c5648")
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
    """무너지다 만 매점. 왼쪽은 신문, 가운데는 과자와 껌, 오른쪽은 음료 냉장고"""
    r = s.r
    w = 138
    with s.bit(x - 6, 92, x + w + 6, 214, (6, 2)) as b:
        b.box(x, 96, w, 114, "#4c4438")
        b.rect(x + 5, 122, w - 10, 48, "#17150f")
        b.rect(x + 5, 122, w - 10, 3, "#0b0a08")
        for j in range(3):  # 안쪽 선반: 봉지 과자, 상자, 통조림
            y = 136 + j * 13
            b.rect(x + 7, y, 58, 2, "#7a6648")
            b.rect(x + 7, y + 2, 58, 1, "#2c2418")
            k = x + 9
            while k < x + 60:
                c = r.choice(["#94483a", "#4c7c68", "#ac964c", "#546c94", "#8c8c80", "#7c4c6c"])
                if r.random() < 0.16:
                    k += 6
                    continue
                if j == 0:  # 봉지
                    b.poly([(k, y), (k, y - 7), (k + 1, y - 9), (k + 6, y - 9), (k + 7, y - 7), (k + 7, y)], c)
                    b.rect(k, y - 9, 7, 1, shade(c, 1.6))
                    b.rect(k + 2, y - 6, 3, 3, shade(c, 1.7))
                    k += 9
                elif j == 1:  # 상자
                    n = r.randint(5, 8)
                    b.rect(k, y - n, 6, n, c)
                    b.rect(k, y - n, 6, 1, shade(c, 1.5))
                    b.rect(k + 1, y - n + 2, 4, 1, "#d8d0b0")
                    b.rect(k + 5, y - n, 1, n, shade(c, 0.6))
                    k += 7
                else:  # 통조림
                    b.rect(k, y - 6, 4, 6, "#8c9490")
                    b.rect(k, y - 5, 4, 3, c)
                    b.rect(k, y - 6, 1, 6, "#c0c8c0")
                    k += 5
            for q in range(5):  # 값표
                b.rect(x + 11 + q * 11, y, 5, 2, "#d0c48c")
        # 음료 냉장고
        b.box(x + 69, 126, 27, 44, "#5c666a")
        b.rect(x + 71, 128, 23, 40, "#121a1c")
        for j in range(4):
            y = 137 + j * 10
            b.rect(x + 71, y, 23, 1, "#6c787c")
            for k in range(7):
                if r.random() < 0.72:
                    c = r.choice(["#8c3c30", "#3c7860", "#a08c40", "#4c6494", "#a0a094"])
                    b.rect(x + 72 + k * 3, y - 6, 2, 6, c)
                    b.rect(x + 72 + k * 3, y - 7, 1, 1, "#c8ccbc")
        b.rect(x + 82, 128, 1, 40, "#48545a")
        b.line(x + 73, 160, x + 81, 131, "#8aa4a8")
        b.rect(x + 80, 146, 1, 8, "#b0bcbc")
        for k in range(5):  # 줄에 집게로 매단 과자
            c = ["#a4503c", "#ac964c", "#4c7c68", "#7c5474", "#546c94"][k]
            b.rect(x + 13 + k * 12, 122, 1, 3, "#8c8c80")
            b.rect(x + 11 + k * 12, 125, 5, 4, c)
        b.box(x - 3, 170, w + 6, 8, "#8a785c")
        b.rect(x - 2, 172, w + 4, 1, "#6a5a44")
        # 판매대 위: 계산기, 껌 상자, 라이터 통
        b.poly([(x + 36, 170), (x + 37, 162), (x + 41, 159), (x + 54, 159), (x + 55, 170)], "#4a5254")
        b.rect(x + 41, 160, 11, 4, "#1a2422")
        b.rect(x + 43, 161, 5, 1, "#5c9a7c")
        for q in range(8):
            b.rect(x + 40 + q % 4 * 3, 166 + q // 4 * 2, 2, 1, "#a8b0a8")
        for k, c in enumerate(("#4c8c70", "#b0a04c", "#a04c44")):
            b.box(x + 8 + k * 9, 164, 8, 6, c)
            b.rect(x + 9 + k * 9, 165, 6, 1, "#dcd8c0")
        b.box(x, 178, w, 32, "#5a4a3c")
        # 앞: 신문 꽂이와 잡지, 아이스크림통
        for k in range(3):
            b.rect(x + 5 + k * 17, 181, 15, 25, "#2a241e")
            c = ["#a8a494", "#989484", "#b0aa94"][k]
            b.poly([(x + 6 + k * 17, 183), (x + 18 + k * 17, 183), (x + 19 + k * 17, 204), (x + 6 + k * 17, 204)], c)
            b.rect(x + 7 + k * 17, 185, 10, 2, "#2c2a28")
            b.rect(x + 7 + k * 17, 189, 5, 6, "#6c6a60")
            for q in range(5):
                b.rect(x + 13 + k * 17, 189 + q * 2, 5, 1, "#7c7a6c")
            for q in range(3):
                b.rect(x + 7 + k * 17, 197 + q * 2, 11, 1, "#7c7a6c")
        for k in range(3):
            b.rect(x + 57 + k * 14, 181, 13, 25, "#2a241e")
            for q in range(2):
                c = r.choice(["#8a4a3c", "#4a6a7c", "#8c8050", "#6c5a74"])
                y = 183 + q * 11
                b.rect(x + 58 + k * 14, y, 11, 10, c)
                b.rect(x + 59 + k * 14, y + 1, 9, 2, shade(c, 1.7))
                b.rect(x + 60 + k * 14, y + 5, 5, 3, shade(c, 0.55))
        b.box(x + 101, 180, 33, 28, "#8c9c9c")
        b.rect(x + 102, 181, 31, 5, "#324044")
        b.line(x + 104, 185, x + 109, 181, "#8cacb0")
        b.rect(x + 102, 190, 31, 3, "#3c6c84")
        b.poly([(x + 112, 205), (x + 115, 194), (x + 121, 194), (x + 124, 205)], "#a05444")
        b.oval(x + 118, 194, 4, 3, "#c8c4b0")
        b.box(x - 4, 96, w + 8, 21, "#7c2c28")
        b.rect(x - 2, 98, w + 4, 2, "#b04c40")
        b.text(x + 14, 101, "HJ 매점", "#f0e2c0")
        b.poly([(x + 72, 103), (x + 70, 111), (x + 78, 111), (x + 77, 103)], "#d8ccac")  # 컵
        b.rect(x + 71, 105, 6, 3, "#a86c3c")
        b.poly([(x + 96, 98), (x + 116, 98), (x + 108, 106), (x + 112, 115), (x + 98, 115), (x + 102, 107)], "#241414")
        for k in range(0, w + 8, 10):  # 차양
            n = r.randint(6, 12)
            c = "#8a3a30" if k // 10 % 2 else "#9c9480"
            b.poly([(x - 4 + k, 117), (x + 5 + k, 117), (x + 4 + k, 117 + n), (x - 4 + k, 117 + n - 1)], c)
        b.poly([(x + 98, 118), (x + 134, 124), (x + 132, 169), (x + 99, 162)], "#565c60")  # 떨어지다 걸린 셔터
        for k in range(0, 44, 5):
            b.line(x + 98, 121 + k, x + 133, 127 + k, "#343a3e")
            b.line(x + 98, 120 + k, x + 133, 126 + k, "#7c8488")
        b.poly([(x + 108, 134), (x + 125, 137), (x + 124, 152), (x + 107, 149)], "#a8a48c")  # 셔터에 붙인 종이
        b.text(x + 109, 138, "휴업", "#6a2420", TINY)
    e = em()
    e.rect(x + 8, 125, 56, 1, "#ffd890")
    for k in (20, 52):  # 알전구
        e.rect(x + k, 122, 1, 5, "#3c3020")
        e.rect(x + k - 1, 127, 4, 4, "#ffcf70")
        e.rect(x + k, 128, 2, 2, "#fff6d0")
    e.rect(x + 71, 128, 23, 2, "#d8f8ff")  # 냉장고 안쪽 등
    for j in range(4):
        for q in range(23):
            if (q + j) % 2 and r.random() < 0.4:
                e.rect(x + 71 + q, 130 + j * 10, 1, 1, "#4c7c8c")
    e.text(x + 14, 101, "HJ 매점", "#ffe8b0")
    for k in range(5):  # 컵라면 탑과 매단 과자
        a = x + 6 + k * 11
        with s.bit(a, 150, a + 9, 170, None) as b:
            if k % 2 == 0:
                for q in range(2):
                    b.poly([(a, 157 + q * 7 - 7), (a + 8, 157 + q * 7 - 7), (a + 7, 163 + q * 7 - 7), (a + 1, 163 + q * 7 - 7)], ["#c84c34", "#d8a03c", "#4c8c70"][(k + q) % 3])
                    b.rect(a, 156 + q * 7 - 7, 9, 1, "#f0e8d0")
                    b.rect(a + 2, 159 + q * 7 - 7, 4, 2, "#f0dca0")
    s.splat(x + 28, 190, 9, "#5a1519")
    for k in range(20):  # 쏟아진 물건
        c = r.choice(["#8c4436", "#4c7c68", "#a4904c", "#546c94", "#a8a898"])
        s.rect(x + r.randint(-6, w + 14), 209 + r.randint(0, 9), r.randint(2, 5), 2, c)


def bins(s, x):
    """분리수거함 두 칸"""
    with s.bit(x, 168, x + 32, 214, (4, 1)) as b:
        for k, (c, t) in enumerate((("#4a6a7c", "캔"), ("#6c7460", "종이"))):
            a = x + k * 16
            b.box(a, 174, 15, 36, c)
            b.poly([(a, 174), (a + 2, 170), (a + 12, 170), (a + 14, 174)], shade(c, 1.25))
            b.rect(a + 3, 177, 9, 5 if k == 0 else 3, "#0c1012")
            b.rect(a + 1, 186, 13, 10, shade(c, 1.5))
            b.text(a + (4 if k == 0 else 1), 186, t, "#1c2426", TINY)
            b.rect(a + 2, 206, 11, 1, shade(c, 0.5))
        b.poly([(x + 20, 178), (x + 27, 175), (x + 30, 179), (x + 24, 181)], "#a8a48c")


def route_map(s, x, y):
    """벽에 붙은 안내판: 노선도. 태호, 희주, 서연이 이어진다"""
    with s.bit(x, y, x + 96, y + 60) as b:
        b.box(x, y, 96, 52, "#3a464a")
        b.rect(x + 3, y + 3, 90, 46, "#a4a694")
        b.rect(x + 3, y + 3, 90, 9, LINE)
        b.text(x + 6, y + 3, "노선도", "#dfe4d4", TINY)
        b.oval(x + 86, y + 7, 3, 3, "#dfe4d4")
        b.rect(x + 86, y + 6, 1, 3, LINE)
        for c, pts in (("#a8502c", [(8, 44), (28, 44), (38, 36), (62, 36), (72, 41), (90, 41)]), ("#6c7a34", [(16, 30), (16, 32), (30, 46), (88, 46)])):
            for p, q in zip(pts, pts[1:]):
                b.line(x + p[0], y + p[1], x + q[0], y + q[1], c, 2)
                for t in (0, 0.5):
                    b.rect(x + p[0] + (q[0] - p[0]) * t - 1, y + p[1] + (q[1] - p[1]) * t - 1, 3, 3, "#ecebdc")
        b.rect(x + 8, y + 25, 82, 3, LINE)
        for k, n in enumerate(("태호역", "희주역", "서연역")):
            a = x + 20 + k * 28
            b.oval(a, y + 26, 3, 3, "#22282a")
            b.oval(a, y + 26, 2, 2, "#c03028" if k == 1 else "#ecebdc")
            b.text(a - 12, y + 14, n, "#8a2420" if k == 1 else "#2c3230", TINY)
        b.poly([(x + 93, y + 49), (x + 93, y + 34), (x + 82, y + 49)], "#6c6c60")
        b.rect(x + 14, y + 52, 68, 6, "#7c8478")  # 점자 안내
        for k in range(16):
            b.rect(x + 17 + k * 4, y + 54 + k % 2 * 2, 1, 1, "#c8ccbc")
            b.rect(x + 19 + k * 4, y + 54, 1, 1, "#c8ccbc")
    s.splat(x + 70, y + 40, 7, "#5c1418")


def lightbox(s, e, x, y, w, h, k=1.18, tint=(0.94, 1.04, 1.0)):
    """이미 그린 판을 뒤에서 비춘다. 가장자리로 갈수록 어둡고 등 하나는 나갔다"""
    x0, y0 = int(x + s.off), int(y - s.y0)
    a = np.array(s.im.crop((x0, y0, x0 + w, y0 + h))).astype(float)
    xx, yy = grid(w, h)
    v = k * (0.74 + 0.3 * np.sin(np.clip(yy / h, 0, 1) * math.pi)) * (1 - 0.3 * np.clip(1 - np.abs(xx - w * 0.78) / (w * 0.13), 0, 1))
    v = np.floor(v * 12 + ((xx + yy) % 2) * 0.5) / 12
    a[..., :3] = np.clip(a[..., :3] * v[..., None] * np.array(tint), 0, 255)
    e.paste(Image.fromarray(a.astype(np.uint8), "RGBA"), x, y)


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
        e = em(on)
        for q in range(48):
            e.rect(x + 4, 130 + q, 30, 1, shade("#5c9cc0", 1.25 - q * 0.013))
        e.rect(x + 4, 129, 30, 2, "#f0ffff")
        for j in range(4):
            e.rect(x + 4, 142 + j * 12, 30, 1, "#d0e8f0")
            e.rect(x + 4, 143 + j * 12, 30, 1, "#24445c")
            for k in range(6):
                if (k * 5 + j * 3) % 7 != 2:
                    q = ["#e04c38", "#3ca878", "#f0b83c", "#4c70d0", "#f0f0e0", "#c84c94"][(k * 2 + j) % 6]
                    e.rect(x + 5 + k * 5, 134 + j * 12, 4, 8, shade(q, 0.62))
                    e.rect(x + 5 + k * 5, 134 + j * 12, 3, 8, q)
                    e.rect(x + 5 + k * 5, 134 + j * 12, 1, 8, shade(q, 1.4))
                    e.rect(x + 5 + k * 5, 137 + j * 12, 3, 2, "#fff8e0")
                    e.rect(x + 6 + k * 5, 144 + j * 12, 2, 1, "#ff4838" if (k + j) % 5 == 0 else "#58e8a0")
        e.line(x + 6, 176, x + 24, 131, "#b0dcec")
        e.line(x + 9, 176, x + 27, 131, "#84b8d0")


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
        else:  # 펼친 책과 연필
            b.poly([(x + 8, y + 26), (x + 22, y + 30), (x + 22, y + 48), (x + 8, y + 43)], "#c8c4ac")
            b.poly([(x + 38, y + 26), (x + 24, y + 30), (x + 24, y + 48), (x + 38, y + 43)], "#a8a490")
            for k in range(4):
                b.line(x + 10, y + 30 + k * 4, x + 20, y + 33 + k * 4, "#7c7a68")
                b.line(x + 26, y + 33 + k * 4, x + 36, y + 30 + k * 4, "#6c6a5c")
            b.line(x + 17, y + 24, x + 31, y + 10, "#c8862c", 3)
            b.line(x + 15, y + 26, x + 17, y + 24, "#e0ccaa", 2)
            b.line(x + 30, y + 11, x + 32, y + 9, "#a84c4c", 3)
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
        if not lit or lit:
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
            s.rect(x + 9, 88, 22, 9, "#1f4a54")  # 칸과 문 번호
            s.text(x + 13, 88, "3-%d" % (i // 3 + 1), "#d8dcd0", TINY)
            for u in (3, 24):  # 끼임 주의
                a = x + u + (6 if i == 3 and u == 24 else 0)
                if i != 3 or u == 3:
                    s.poly([(a + 5, 151), (a, 160), (a + 10, 160)], "#c4a02c")
                    s.rect(a + 5, 154, 1, 3, "#1c1a14")
                    s.rect(a + 5, 158, 1, 1, "#1c1a14")
            s.rect(x + 17, 128, 1, 16, "#a8b4b8")  # 손잡이
            s.rect(x + 22 + (4 if i == 3 else 0), 128, 1, 16, "#a8b4b8")
        else:
            pane(s, x + 1, 92, ww - 2, 92, broken)
            s.box(x + 1, 187, ww - 2, 18, "#49565c")
            s.box(x + 3, 170, ww - 6, 5, "#a83830")  # 비상문의 미는 막대
            s.rect(x + 4, 171, ww - 8, 1, "#d87060")
            s.rect(x + 2, 190, ww - 4, 11, "#b0b4a4")
            s.text(x + 5, 190, "비상문", "#8a2420", TINY)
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
    # 문 위의 한 줄 노선도와 방면
    s.rect(x0 + 15, 58, 86, 22, "#a8aea2")
    s.rect(x0 + 15, 58, 86, 1, "#d0d4c8")
    s.rect(x0 + 19, 74, 78, 2, LINE)
    for k, n in enumerate(("태호역", "희주역", "서연역")):
        a = x0 + 31 + k * 28
        s.oval(a, 74, 2, 2, "#22282a")
        s.rect(a - 1, 73, 3, 3, "#c03028" if k == 1 else "#e8e8dc")
        s.text(a - 12, 61, n, "#8a2420" if k == 1 else "#2c3230", TINY)
    s.rect(x0 + 226, 58, 100, 22, "#1f4a54")
    s.rect(x0 + 226, 58, 100, 1, "#5c8a92")
    s.oval(x0 + 239, 69, 7, 7, "#b8bcae")
    s.oval(x0 + 239, 69, 6, 6, LINE)
    s.text(x0 + 237, 64, "3", "#f0f0e0", TINY)
    s.text(x0 + 251, 62, "서연 방면", "#d8dcd0")
    s.poly([(x0 + 322, 69), (x0 + 316, 65), (x0 + 316, 73)], "#d8dcd0")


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
    with s.bit(x0 + 46, 176, x0 + 104, 214) as b:  # 천장에서 떨어진 안내판
        b.poly([(x0 + 50, 196), (x0 + 96, 182), (x0 + 101, 197), (x0 + 55, 211)], "#1f4a54")
        b.line(x0 + 50, 196, x0 + 96, 182, "#7c9a9c")
        b.poly([(x0 + 56, 200), (x0 + 82, 192), (x0 + 84, 197), (x0 + 58, 205)], "#a4a894")
        b.oval(x0 + 91, 192, 4, 4, "#c4a83c")


def edge(s, em, x0, x1):
    """스크린도어가 없는 끝자락. 불 꺼진 선로와 굴이 그대로 드러난다"""
    r = s.r
    s.hole(x0, 58, x1 - x0, 138)
    s.rect(x0, 36, x1 - x0, 22, "#3e494d")
    s.rect(x0, 36, x1 - x0, 1, "#6c7a7e")
    for x in range(x0 + 6, x1 - 6, 24):  # 천장 끝의 덮개판
        s.rect(x, 40, 22, 13, "#48555a")
        s.rect(x, 40, 22, 1, "#66757a")
        s.rect(x + 2, 43, 1, 1, "#8a989c")
        s.rect(x + 19, 43, 1, 1, "#8a989c")
    for x in (x0 + 54, x0 + 198):  # 떨어진 덮개판 자리와 전선
        s.rect(x, 40, 22, 13, "#0c1012")
        for k in range(3):
            s.line(x + 4 + k * 6, 50, x + 2 + k * 7, 68 + k * 5, ["#6a3a30", "#3c5a50", "#1c2022"][k])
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
    with s.bit(x0 + 14, 60, x0 + 58, 96, None) as b:  # 기관사용 거울과 감시 화면
        b.rect(x0 + 34, 58, 2, 8, "#48545a")
        b.box(x0 + 20, 66, 32, 23, "#3a4448")
        b.rect(x0 + 22, 68, 28, 18, "#0c1416")
        b.line(x0 + 24, 83, x0 + 32, 69, "#28383c")
        for k in range(6):
            a = k * 1.05
            b.line(x0 + 40, 78, x0 + 40 + math.cos(a) * 8, 78 + math.sin(a) * 6, "#6c8488")
    with s.bit(x0 + 14, 150, x0 + 110, 212) as b:  # 쓰러진 난간
        for k in range(4):
            b.rect(x0 + 18 + k * 28, 156 + (k == 3) * 16, 3, 54 - (k == 3) * 16, "#8a7a3c")
        b.line(x0 + 18, 158, x0 + 104, 160, "#a8964c", 3)
        b.line(x0 + 18, 178, x0 + 84, 180, "#a8964c", 3)
        b.line(x0 + 80, 180, x0 + 108, 200, "#a8964c", 3)
        b.box(x0 + 24, 163, 50, 13, "#b0b0a0")
        b.rect(x0 + 24, 163, 50, 2, "#a83830")
        b.text(x0 + 27, 166, "출입금지", "#8a2420", TINY)
    tape(s, x0 + 104, 160, x0 + 300, 172)
    with s.bit(x0 + 122, 172, x0 + 172, 214) as b:  # 비상 사다리 함
        b.box(x0 + 126, 178, 42, 32, "#8a7430")
        b.rect(x0 + 128, 180, 38, 1, "#c4aa54")
        b.text(x0 + 131, 183, "사다리", "#1e1c16", TINY)
        b.rect(x0 + 144, 196, 6, 4, "#3a3420")
        for k in range(6):
            b.poly([(x0 + 128 + k * 7, 208), (x0 + 131 + k * 7, 203), (x0 + 134 + k * 7, 203), (x0 + 131 + k * 7, 208)], "#24221a")
    with s.bit(x0 + 178, 150, x0 + 246, 214) as b:  # 작업 수레와 공구
        b.line(x0 + 236, 200, x0 + 243, 158, "#7c888c", 2)
        b.line(x0 + 228, 200, x0 + 235, 158, "#5c686c", 2)
        b.rect(x0 + 234, 156, 11, 3, "#a83830")
        b.box(x0 + 182, 197, 58, 5, "#5c6a70")
        for a in (x0 + 190, x0 + 231):
            b.oval(a, 206, 4, 4, "#16191b")
            b.oval(a, 206, 1, 1, "#8a9498")
        b.box(x0 + 186, 184, 25, 13, "#9a3c30")  # 공구함
        b.rect(x0 + 186, 188, 25, 1, "#5a201c")
        b.rect(x0 + 193, 181, 11, 2, "#b0b4a8")
        b.rect(x0 + 197, 187, 3, 3, "#c8c0a0")
        b.poly([(x0 + 213, 197), (x0 + 214, 190), (x0 + 219, 186), (x0 + 225, 187), (x0 + 229, 192), (x0 + 231, 197)], "#c4a02c")  # 안전모
        b.rect(x0 + 219, 187, 2, 8, "#ecd070")
        b.rect(x0 + 211, 196, 21, 2, "#94781c")
        b.line(x0 + 205, 183, x0 + 224, 172, "#8c9ca0", 2)
    with s.bit(x0 + 256, 186, x0 + 274, 214) as b:  # 고깔
        b.poly([(x0 + 258, 208), (x0 + 263, 188), (x0 + 267, 188), (x0 + 272, 208)], "#b4522c")
        b.poly([(x0 + 260, 200), (x0 + 262, 194), (x0 + 268, 194), (x0 + 270, 200)], "#c8c8b8")
        b.rect(x0 + 256, 208, 18, 3, "#8a3c20")
    with s.bit(x1 - 48, 88, x1 - 26, 198) as b:  # 신호등
        b.rect(x1 - 38, 128, 4, 70, "#3c464a")
        b.rect(x1 - 38, 128, 1, 70, "#7c888c")
        b.box(x1 - 46, 92, 20, 38, "#262c30")
        for k in range(3):
            b.oval(x1 - 36, 98 + k * 12, 4, 4, ["#4a2420", "#4a4020", "#1e3c2c"][k])
            b.rect(x1 - 41, 93 + k * 12, 11, 1, "#4c585e")
        b.box(x1 - 43, 142, 14, 10, "#b0b4a4")
        b.text(x1 - 41, 142, "12", "#22282a", TINY)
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
    # 위층에서 새어 드는 빛과 반쯤 내려온 셔터
    s.poly([(x0 + 238, 59), (x0 + 276, 59), (x0 + 276, 78), (x0 + 254, 84)], "#5a6c78")
    for k in range(5):
        s.line(x0 + 236, 60 + k * 3, x0 + 275, 60 + k * 3, "#8494a0" if k % 2 else "#3a464e")
    # 벽의 광고틀과 출구 번호
    with s.bit(x0 + 48, 74, x0 + 92, 122, (3, 2)) as b:
        b.box(x0 + 50, 76, 40, 44, "#a8902c")
        b.oval(x0 + 70, 92, 11, 11, "#1e1c16")
        b.text(x0 + 66, 86, "2", "#e4c44c")
        b.text(x0 + 55, 107, "출구", "#1e1c16", TINY)
        b.poly([(x0 + 85, 112), (x0 + 79, 108), (x0 + 79, 116)], "#1e1c16")
    with s.bit(x0 + 104, 72, x0 + 160, 104, (3, 2)) as b:  # 나가는 곳 안내
        b.box(x0 + 106, 74, 52, 28, "#3a464a")
        b.rect(x0 + 108, 76, 48, 24, "#a4a694")
        for k, t in enumerate(("시장", "공원")):
            b.rect(x0 + 111, 79 + k * 10, 7, 7, "#a8902c")
            b.text(x0 + 113, 78 + k * 10, str(k + 1), "#1e1c16", TINY)
            b.text(x0 + 122, 78 + k * 10, t, "#2c3230", TINY)
    # 책상, 의자, 냉장고로 막은 더미
    with s.bit(x0 + 92, 96, x0 + 274, 214) as b:
        def desk(a, c, t, w=58):
            for q, n in ((4, 0), (w - 6, t)):
                b.line(a + q, c + 5 + n, a + q - 2 - t * 0.4, c + 35 + n, "#7c888c", 2)
                b.line(a + q + 2, c + 5 + n, a + q - t * 0.4, c + 35 + n, "#3c464a")
            b.poly([(a + 10, c + 6 + t * 0.2), (a + w - 10, c + 6 + t * 0.8), (a + w - 10, c + 17 + t * 0.8), (a + 10, c + 17 + t * 0.2)], "#4a5860")
            b.poly([(a, c), (a + w, c + t), (a + w, c + t + 5), (a, c + 5)], "#8a6c4c")
            b.line(a, c, a + w, c + t, "#c09c74")
            b.line(a, c + 5, a + w, c + t + 5, "#4a3826")

        def chair(a, c, f, col="#8a5038"):
            b.line(a, c, a + 5 * f, c + 22, "#7c888c", 2)
            b.line(a + 5 * f, c + 22, a + 2 * f, c + 36, "#7c888c", 2)
            b.poly([(a - 2, c), (a + 9, c - 3), (a + 12, c + 11), (a + 1, c + 14)], col)
            b.line(a - 2, c, a + 9, c - 3, shade(col, 1.5))
            b.poly([(a + 5 * f, c + 20), (a + 5 * f + 17, c + 17), (a + 5 * f + 18, c + 21), (a + 5 * f, c + 24)], col)
            b.line(a + 5 * f, c + 20, a + 5 * f + 17, c + 17, shade(col, 1.5))
            b.line(a + 5 * f + 15, c + 20, a + 5 * f + 18, c + 36, "#7c888c", 2)
        # 옆으로 쓰러진 음료 냉장고
        b.box(x0 + 176, 178, 86, 32, "#7c3c34")
        b.rect(x0 + 180, 182, 58, 24, "#10181a")
        for k in range(5):
            b.rect(x0 + 191 + k * 11, 182, 1, 24, "#5c686c")
        b.line(x0 + 184, 204, x0 + 200, 183, "#6a8488")
        b.rect(x0 + 243, 184, 14, 20, "#a89c80")
        desk(x0 + 104, 176, 0, 66)
        chair(x0 + 114, 141, -1)
        desk(x0 + 142, 144, -5, 62)
        chair(x0 + 206, 110, 1, "#5a6c5c")
        desk(x0 + 200, 146, 4, 58)
        chair(x0 + 160, 111, -1)
        b.poly([(x0 + 128, 204), (x0 + 236, 136), (x0 + 239, 141), (x0 + 131, 209)], "#9a7a54")  # 엇질러 박은 널
        b.line(x0 + 128, 204, x0 + 236, 136, "#c8a478")
        b.poly([(x0 + 158, 132), (x0 + 252, 196), (x0 + 249, 201), (x0 + 155, 137)], "#8a6c4a")
        b.line(x0 + 158, 132, x0 + 252, 196, "#b8946c")
        for u, v in ((136, 201), (230, 142), (164, 138), (244, 193)):
            b.rect(x0 + u, v, 1, 1, "#d8dcd0")
        b.box(x0 + 174, 160, 38, 18, "#b0b0a0")
        b.rect(x0 + 174, 160, 38, 2, "#a83830")
        b.text(x0 + 184, 165, "폐쇄", "#8a2420", TINY)
    s.splat(x0 + 158, 186, 12, "#5c1519")
    s.hand(x0 + 122, 184)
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


def phone(s, em, x, y):
    """비상 전화와 심장충격기 함"""
    with s.bit(x, y - 40, x + 13, y + 26, (3, 1)) as b:
        b.box(x, y, 12, 24, "#a88a30")
        b.rect(x + 2, y + 3, 4, 14, "#22282a")
        b.rect(x + 8, y + 5, 2, 2, "#c03028")
        b.rect(x + 7, y + 10, 4, 5, "#d8d4bc")
        b.rect(x + 2, y + 20, 8, 1, "#5c4a18")


def rescue(s, x, y):
    """구호용품 보관함: 비상 마스크, 물, 손전등"""
    with s.bit(x, y, x + 34, y + 72, (4, 1)) as b:
        b.box(x, y, 34, 70, "#a8aca0")
        b.rect(x + 2, y + 2, 30, 10, "#a83830")
        b.text(x + 5, y + 3, "구호함", "#f0ead8", TINY)
        b.rect(x + 3, y + 15, 28, 45, "#141c1e")
        for j in range(3):
            b.rect(x + 3, y + 28 + j * 15, 28, 1, "#7c8a8e")
        for k in range(4):  # 마스크 봉지
            if k != 2:
                b.rect(x + 5 + k * 6, y + 19, 5, 9, "#b0803c")
                b.rect(x + 5 + k * 6, y + 21, 5, 2, "#e0c890")
        for k in range(5):  # 물병
            if k not in (1, 4):
                b.rect(x + 5 + k * 5, y + 35, 3, 8, "#6c9cac")
                b.rect(x + 5 + k * 5, y + 34, 3, 1, "#c8d8d8")
        b.rect(x + 6, y + 51, 9, 4, "#c4a02c")
        b.rect(x + 15, y + 50, 3, 6, "#d8dcd0")
        b.line(x + 6, y + 57, x + 18, y + 17, "#5c7478")
        b.rect(x + 4, y + 63, 26, 2, "#7c8478")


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
    lightbox(s, em(), 217, 107, 90, 46, 1.0)
    bench(s, 214, 90)
    bins(s, 306)
    em().rect(180, 121, 5, 3, "#ffe0a0")
    st.light(100, 146, 96, 1.5, WARM)
    st.light(142, 146, 40, 0.8, (0.6, 0.94, 1.0))
    st.light(262, 128, 66, 0.5, (0.6, 0.96, 1.0))
    sign(s, em, 208, 56, 104, "희주역", sub="승강장")
    lightbox(s, em(), 209, 57, 102, 18, 1.5)
    st.light(260, 66, 70, 0.4, (0.5, 0.95, 1.0))

    doors(s, em, 345, 690)

    # 역 이름판과 자판기
    with s.bit(770, 98, 934, 132) as b:
        b.box(770, 98, 164, 34, "#8c988e")
        b.rect(773, 101, 158, 28, "#b4b8a4")
        b.rect(773, 118, 158, 6, LINE)
        b.oval(852, 121, 5, 5, "#d8dccc")
        b.oval(852, 121, 3, 3, "#a03028")
        b.text(834, 102, "희주역", "#1c2426")
        b.text(786, 107, "태호역", "#4c5450", TINY)
        b.text(892, 107, "서연역", "#4c5450", TINY)
        for a, t in ((778, -1), (926, 1)):  # 앞뒤 역 화살표
            b.poly([(a + 3 * t, 111), (a - 2 * t, 107), (a - 2 * t, 115)], "#4c5450")
        for k in range(12):  # 역 번호와 로마자
            b.rect(841 + k * 2, 127, 1, 1, "#6c746c")
        b.poly([(922, 129), (931, 129), (931, 119), (926, 123)], "#4a4c44")
    s.splat(800, 116, 10, "#64161a")
    s.hand(882, 126, "#64161a")
    lightbox(s, em(), 773, 101, 158, 28, 1.3)
    st.light(852, 118, 120, 0.7, (0.7, 1.0, 0.94))
    vending(s, em, 722, "#7c3430", True)
    vending(s, em, 772, "#34566c", False)
    poster(s, 836, 140, 0)
    poster(s, 890, 138, 2)
    lightbox(s, em(), 839, 143, 40, 62, 1.35, (1.1, 0.98, 0.84))
    st.light(859, 172, 58, 0.7, (1.0, 0.62, 0.42))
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

    phone(s, em, 992, 150)
    collapse(s, 1028, 1350)
    edge(s, em, 1366, 1690)
    stairs(s, em, 1706, 2100)
    sign(s, em, 1738, 34, 118, "나가는 곳 2", ">")
    lightbox(s, em(), 1739, 35, 116, 18, 1.7, (1.1, 1.0, 0.7))
    st.light(1797, 44, 84, 0.7, (1.0, 0.86, 0.4))

    for x, no in ((340, 3), (697, 4), (1022, 5), (1356, 6), (1698, 7)):
        pillar(s, x, no)
    # 등
    for x, state, on in ((140, "off", None), (390, "on", None), (640, "on", "a"), (890, "on", None), (1140, "broken", None), (1390, "off", None), (1640, "on", "b"), (1890, "on", None)):
        tube(s, em, x, state, on)
        if state == "on":
            st.light(x, 54, 160, 0.92 if x != 890 else 0.6, COLD, on)
    st.light(742, 152, 90, 1.0, (0.55, 0.86, 1.0))
    st.light(1200, 30, 150, 1.1, (0.62, 0.74, 1.0))
    st.light(1190, 150, 130, 0.55, (0.62, 0.74, 1.0), floor=False)
    st.light(1652, 98, 80, 1.0, RED, "sig")
    st.light(540, 116, 190, 0.8, (1.0, 0.74, 0.4))  # 전동차 안의 불빛
    st.light(1440, 164, 130, 1.0, WARM)
    st.light(1560, 150, 110, 0.45, (1.0, 0.7, 0.4))
    st.light(2030, 40, 230, 0.9, (0.6, 0.76, 1.0))  # 계단 위로 새어 드는 달빛
    st.light(1750, 78, 60, 0.6, (1.0, 0.84, 0.4))

    # 앞에 놓인 것
    with s.bit(560, 176, 700, 222) as b:
        bag(b, 566, 214, "#4a5a4c", 0)
        bag(b, 640, 213, "#6a4a3c", 2)
        bag(b, 590, 215, "#54485a", 1)
    with s.bit(890, 186, 960, 222) as b:  # 쏟아진 물건 상자
        b.box(896, 196, 30, 20, "#7a6448")
        b.rect(909, 196, 4, 20, "#a08c60")
        b.poly([(896, 196), (890, 190), (904, 189), (909, 196)], "#94795a")
        b.poly([(913, 196), (918, 189), (932, 191), (926, 196)], "#94795a")
        for k, c in enumerate(("#8c4436", "#546c94", "#a4904c")):
            b.box(932 + k * 8, 210 - k % 2 * 2, 6, 6 + k % 2 * 2, c)
    with s.bit(1690, 186, 1740, 222) as b:
        bag(b, 1716, 215, "#5a4438", 0)
    rescue(s, 1962, 134)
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
    for x in (348, 470, 592):  # 문 앞의 타는 자리
        f.rect(x + 4, G + 18, 34, 10, "#8a7230")
        for a in range(x + 5, x + 37, 4):
            f.rect(a, G + 20, 2, 1, "#b49a48")
            f.rect(a, G + 24, 2, 1, "#b49a48")
        for u in (-9, 43):
            f.poly([(x + u, G + 26), (x + u + 7, G + 26), (x + u + 4, G + 19)], "#a8aca0")
            f.rect(x + u + 2, G + 27, 4, 7, "#a8aca0")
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
    back = np.array(Image.new("RGB", (W, 460), "#0e1418")).astype(float)  # 문 너머 불 켜진 전동차가 바닥에 비친다
    back[TOP + 88:TOP + 128, 396 + OFF:690 + OFF] = (190, 140, 72)
    st.behind = back
    st.save("subway", (0.28, 0.33, 0.38), {"a": (480, 320), "b": (1480, 320)}, wet=(0.52, 74, 23), mirror_k=0.74, calm=1.0)


def build():
    far()
    train()
    platform()


if __name__ == "__main__":
    build()
