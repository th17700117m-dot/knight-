"""배경 그림을 만들어 art/*.png 로 저장한다. 실행: python3 tools/gen_scenes.py

장소마다 far(가장 먼 곳), mid(중간), near(바로 뒤, 벽과 바닥 포함) 세 장. near 는 x=-100 에서 시작한다.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pixel import ART, blotch, noise, rgb

FONTS = Path(__file__).resolve().parent.parent / "fonts"
WORLD, DEPTH, WALL = 2000, 100, 34  # scripts/data.gd 와 같은 값
UP = 28  # 저장할 때 위에서 잘라 내는 높이. 벽을 줄이고 바닥을 넓힌다
GY = 210 + UP  # 210 이 data.gd 의 GROUND
LAMPS = list(range(140, WORLD, 250))
OFF = 100


def shade(c, k):
    c = rgb(c) if isinstance(c, str) else c
    return tuple(int(max(0, min(255, v * k))) for v in c[:3])


class Scene:
    def __init__(self, w, h=360 + UP, off=0, seed=1):
        self.im = Image.new("RGBA", (w, h))
        self.d = ImageDraw.Draw(self.im)
        self.d.fontmode = "1"
        self.off = off
        self.r = random.Random(seed)

    def rect(self, x, y, w, h, c):
        if w >= 1 and h >= 1:
            c = rgb(c) if isinstance(c, str) else c
            self.d.rectangle([int(x + self.off), int(y), int(x + self.off + w) - 1, int(y + h) - 1], fill=tuple(c) + ((255,) if len(c) == 3 else ()))

    def hole(self, x, y, w, h):
        self.d.rectangle([x + self.off, y, x + self.off + w - 1, y + h - 1], fill=(0, 0, 0, 0))

    def poly(self, pts, c):
        self.d.polygon([(x + self.off, y) for x, y in pts], fill=(rgb(c) if isinstance(c, str) else tuple(c)) + (255,))

    def line(self, x0, y0, x1, y1, c, w=1):
        self.d.line([x0 + self.off, y0, x1 + self.off, y1], fill=(rgb(c) if isinstance(c, str) else tuple(c)) + (255,), width=w)

    def oval(self, x, y, rx, ry, c):
        self.d.ellipse([x + self.off - rx, y - ry, x + self.off + rx, y + ry], fill=(rgb(c) if isinstance(c, str) else tuple(c)) + (255,))

    def text(self, x, y, s, c):
        f = ImageFont.truetype(str(FONTS / "Galmuri11-Bold.ttf"), 12)
        self.d.text((x + self.off, y), s, font=f, fill=(rgb(c) if isinstance(c, str) else tuple(c)) + (255,))

    def box(self, x, y, w, h, c, hi=1.35, lo=0.6):
        """윗변은 밝고 아랫변과 오른쪽은 어두운 상자"""
        self.rect(x, y, w, h, c)
        self.rect(x, y, w, 1, shade(c, hi))
        self.rect(x, y + h - 1, w, 1, shade(c, lo))
        self.rect(x + w - 1, y + 1, 1, h - 1, shade(c, lo + 0.15))

    def bricks(self, x, y, w, h, c, bw=10, bh=5):
        self.rect(x, y, w, h, shade(c, 0.62))
        for j in range(0, int(h), bh):
            o = (j // bh % 2) * bw // 2
            for i in range(-o, int(w), bw):
                a, b = max(0, i), min(w, i + bw - 1)
                if b > a:
                    self.rect(x + a, y + j, b - a, min(bh - 1, h - j), shade(c, self.r.uniform(0.86, 1.1)))

    def tiles(self, x, y, w, h, c, n=9):
        self.rect(x, y, w, h, shade(c, 0.6))
        for j in range(0, int(h), n):
            for i in range(0, int(w), n):
                if self.r.random() < 0.025:
                    self.rect(x + i, y + j, min(n, w - i), min(n, h - j), shade(c, 0.35))
                    continue
                k = self.r.uniform(0.92, 1.05)
                self.rect(x + i, y + j, min(n - 1, w - i), min(n - 1, h - j), shade(c, k))
                self.rect(x + i, y + j, min(n - 1, w - i), 1, shade(c, k * 1.14))

    def splat(self, x, y, size, c="#4a1016", drip=True):
        for _ in range(int(size * 2.2)):
            a, q = self.r.random() * math.tau, self.r.random() ** 1.5 * size
            s = self.r.choice([1, 1, 2, 3])
            self.rect(x + math.cos(a) * q, y + math.sin(a) * q * 0.7, s, s, shade(c, self.r.uniform(0.7, 1.15)))
        if drip:
            for _ in range(int(size / 3)):
                self.rect(x + self.r.uniform(-size, size) * 0.5, y, 1, self.r.uniform(size * 0.6, size * 2), shade(c, 0.85))

    def hand(self, x, y, c="#5a141a"):
        self.rect(x, y, 5, 5, c)
        for i, n in enumerate((3, 5, 5, 4)):
            self.rect(x - 1 + i * 2, y - n, 1, n, c)
        self.rect(x + 6, y + 1, 2, 1, c)
        self.rect(x + 1, y + 5, 1, self.r.randint(5, 16), c)

    def crack(self, x, y, n, c, down=0.5):
        for _ in range(n):
            nx, ny = x + self.r.uniform(-4, 4) + 1.5, y + self.r.uniform(-1, 5) * down
            self.line(x, y, nx, ny, c)
            x, y = nx, ny

    def save(self, name, grain=0.10, lights=None, base=1.0, dirt=0.22, cut=UP):
        """낟알과 때, 그리고 등 아래 밝은 자리를 입혀 저장한다"""
        a = np.array(self.im)
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        k = 1 + (noise(xx, yy, 3) - 0.5) * grain * 2
        k = k * (1 - dirt * np.clip(blotch(xx, yy, 26, 7) * 1.6 - 0.7, 0, 1))
        light = np.full((h, w), float(base), np.float32)
        for lx, ly, r, p in lights or []:
            x0, x1 = max(0, int(lx + self.off - r)), min(w, int(lx + self.off + r))
            d = np.hypot((xx[:, x0:x1] - lx - self.off), (yy[:, x0:x1] - ly) * 0.8) / r
            light[:, x0:x1] += p * np.clip(1 - d, 0, 1) ** 1.3
        # 빛을 계단으로 끊고 바둑판 무늬로 이어서 도트 느낌을 낸다
        dither = ((xx + yy) % 2) * 0.5
        light = np.floor(light * 10 + dither) / 10
        out = a[..., :3] * (k * light)[..., None]
        a[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
        ART.mkdir(exist_ok=True)
        Image.fromarray(a[cut:], "RGBA").save(ART / name)


# --- 소품 -------------------------------------------------------------

def car(s, x, y, c, burnt=False):
    """길이 130, 높이 44 쯤 되는 버려진 차. y는 바퀴가 닿는 바닥"""
    if burnt:
        c = "#2f2a2a"
    s.poly([(x + 28, y - 26), (x + 42, y - 44), (x + 86, y - 44), (x + 104, y - 26)], shade(c, 0.92))
    s.line(x + 42, y - 44, x + 86, y - 44, shade(c, 1.4))
    s.poly([(x + 33, y - 27), (x + 44, y - 41), (x + 62, y - 41), (x + 62, y - 27)], "#10131b")
    s.poly([(x + 66, y - 27), (x + 66, y - 41), (x + 84, y - 41), (x + 97, y - 27)], "#10131b")
    s.line(x + 40, y - 30, x + 50, y - 40, "#2c3442")
    s.line(x + 70, y - 31, x + 78, y - 40, "#2c3442")
    s.poly([(x, y - 10), (x + 2, y - 23), (x + 28, y - 27), (x + 104, y - 27), (x + 126, y - 22), (x + 130, y - 9), (x + 126, y - 6), (x + 3, y - 6)], c)
    s.line(x + 3, y - 23, x + 28, y - 27, shade(c, 1.4))
    s.line(x + 28, y - 27, x + 104, y - 27, shade(c, 1.4))
    s.rect(x + 2, y - 12, 126, 5, shade(c, 0.62))
    for dx in (31, 64, 97):
        s.line(x + dx, y - 26, x + dx, y - 11, shade(c, 0.55))
    s.rect(x + 56, y - 22, 5, 2, shade(c, 1.5))
    s.rect(x + 90, y - 22, 5, 2, shade(c, 1.5))
    s.rect(x + 1, y - 20, 4, 5, "#6a2020")
    s.rect(x + 124, y - 19, 4, 5, "#a8a48c")
    for wx in (26, 104):
        s.oval(x + wx, y - 9, 12, 12, shade(c, 0.4))
        s.oval(x + wx, y - 9, 10, 9, "#0c0c11")
        s.oval(x + wx, y - 9, 4, 4, "#4a4c56")
    for _ in range(26):
        s.rect(x + s.r.randint(6, 122), y - s.r.randint(7, 25), s.r.randint(1, 5), s.r.randint(1, 3), "#5a3524" if s.r.random() < 0.7 else shade(c, 0.5))


def barrel(s, x, y, c):
    s.box(x, y - 27, 18, 27, c)
    s.rect(x + 2, y - 27, 2, 27, shade(c, 1.3))
    for k in (8, 17):
        s.rect(x, y - 27 + k, 18, 2, shade(c, 0.6))


def bags(s, x, y, n=3):
    for i in range(n):
        bx = x + i * 13 + s.r.randint(-2, 2)
        h = s.r.randint(7, 10)
        c = s.r.choice(["#1c1d26", "#23242e", "#2a2620"])
        s.oval(bx, y - h + 1, 9, h, c)
        s.line(bx - 4, y - h * 2 + 4, bx + 2, y - h * 2 + 2, shade(c, 1.9))
        s.rect(bx - 1, y - h * 2 - 1, 3, 3, shade(c, 1.4))


def sandbags(s, x, y, rows, cols):
    for j in range(rows):
        for i in range(cols - j % 2):
            bx = x + i * 17 + (j % 2) * 8
            c = shade("#5c5240", s.r.uniform(0.85, 1.1))
            s.oval(bx + 8, y - 5 - j * 8, 9, 5, shade(c, 0.6))
            s.oval(bx + 8, y - 6 - j * 8, 8, 4, c)
            s.line(bx + 3, y - 9 - j * 8, bx + 12, y - 9 - j * 8, shade(c, 1.25))


def left_wall(s, c, plate):
    """왼쪽 끝의 벽. 여기서부터는 못 간다"""
    top, x = GY - 112, WALL - 6
    s.bricks(-OFF, top, OFF + x, 112 + DEPTH + 8, c, 16, 8)
    s.rect(x - 5, top, 5, 112 + DEPTH + 8, shade(c, 0.45))
    s.box(-OFF, top - 6, OFF + x + 4, 7, shade(c, 1.2))
    for i in range(-OFF, x, 7):
        s.line(i, top - 7, i + 5, top - 15, "#6a6f7c")
        s.line(i + 5, top - 7, i, top - 15, "#4a4e5a")
    s.box(-6, top + 26, x + 2, 40, plate)
    s.box(-10, top + 74, x - 2, 34, shade(plate, 0.8))
    for px, py in ((-3, 30), (x - 8, 30), (-3, 60), (x - 8, 60), (-6, 78), (x - 16, 102)):
        s.rect(px, top + py, 2, 2, shade(plate, 1.8))
    s.hand(4, top + 92)
    s.hand(14, top + 128)
    s.splat(12, top + 118, 13)


def wire_pole(s, x):
    s.box(x - 3, 20, 6, GY - 20, "#2b2a30")
    s.rect(x - 20, 34, 40, 4, "#2b2a30")
    s.rect(x - 14, 46, 28, 3, "#2b2a30")
    for k in (-18, -8, 7, 16):
        s.rect(x + k, 30, 3, 4, "#6a6a72")


def lamp_city(s, x):
    s.box(x - 2, GY - 128, 5, 128, "#2e303c")
    s.box(x - 5, GY - 8, 11, 10, "#2e303c")
    s.rect(x - 2, GY - 131, 26, 4, "#2e303c")
    s.box(x + 12, GY - 130, 18, 5, "#3c3e4a")
    s.rect(x + 14, GY - 125, 14, 2, "#ffe2a0")


# --- 1. 폐허 도시 -----------------------------------------------------

def skyline(s, w, base, lo, hi, c, win, seed, lit=0.13):
    r = random.Random(seed)
    x = -30
    while x < w:
        bw, bh = r.randint(44, 104), r.randint(lo, hi)
        y = base - bh
        col = shade(c, r.uniform(0.85, 1.15))
        s.rect(x, y, bw, 360 - y, col)
        s.rect(x, y, 2, 360 - y, shade(col, 1.35))
        s.rect(x, y, bw, 1, shade(col, 1.5))
        if r.random() < 0.4:  # 무너진 윗부분
            pts = [(x, y + 1)]
            k = x
            while k < x + bw:
                pts.append((k, y - r.randint(0, 16)))
                k += r.randint(5, 13)
            s.poly(pts + [(x + bw, y + 1)], col)
        elif r.random() < 0.6:
            s.rect(x + bw * 0.3, y - 10, 14, 10, col)
            s.rect(x + bw * 0.3 + 6, y - 26, 1, 16, col)
        for wy in range(int(y) + 7, 330, 9):
            for wx in range(int(x) + 6, int(x + bw) - 6, 8):
                q = r.random()
                s.rect(wx, wy, 4, 5, win if q < lit else shade(col, 0.68 if q < 0.8 else 1.2))
        if r.random() < 0.3:
            s.crack(x + bw / 2, y + 4, 14, shade(col, 0.4), 2.0)
        x += bw + r.choice([0, 0, 4, 12])


SHOPS = ["약국", "편의점", "분식", "PC방", "부동산", "세탁소", "철물점", "노래방", "정육점", "미용실", "치킨", "서점"]


def shop(s, x, w, i):
    r = s.r
    h = r.randint(128, 172)
    y = GY - h
    c = r.choice(["#5a3e38", "#4a4a54", "#545048", "#44505a", "#5c4c3c"])
    if i % 2 == 0:
        s.bricks(x, y, w, h, c)
    else:
        s.rect(x, y, w, h, c)
        for k in range(6):
            s.crack(x + r.randint(5, int(w) - 20), y + r.randint(5, h - 80), 7, shade(c, 0.6))
        for k in range(3):  # 떨어져 나간 벽
            bx, by = x + r.randint(4, int(w) - 30), y + r.randint(4, 40)
            s.bricks(bx, by, r.randint(10, 24), r.randint(8, 16), "#5a3a30", 6, 4)
    s.box(x - 2, y - 5, w + 4, 6, shade(c, 1.15))
    s.rect(x, y + h - 84, w, 3, shade(c, 0.55))
    # 위층 창문
    for wy in range(y + 10, GY - 100, 34):
        for wx in range(int(x) + 12, int(x + w) - 26, 36):
            q = r.random()
            s.box(wx - 2, wy - 2, 24, 25, shade(c, 0.7))
            s.rect(wx, wy, 20, 21, "#0d1018")
            if q < 0.16:
                s.rect(wx, wy, 20, 21, "#8a6a38")
                s.rect(wx + 7, wy + 7, 6, 14, "#2a1e16")
                s.rect(wx + 8, wy + 3, 4, 5, "#2a1e16")
            elif q < 0.45:  # 판자로 막은 창
                for k in range(3):
                    s.box(wx - 3, wy + 2 + k * 7, 26, 5, shade("#6a5038", r.uniform(0.8, 1.1)))
            elif q < 0.7:
                s.rect(wx, wy, 20, r.randint(6, 18), shade("#5a5a66", r.uniform(0.6, 1)))
            s.rect(wx + 9, wy, 1, 21, shade(c, 0.6))
            s.rect(wx + 1, wy + 1, 5, 1, "#3a4456")
            if r.random() < 0.3:
                s.box(wx + 1, wy + 24, 17, 10, "#6a6e74")
                for k in range(3):
                    s.rect(wx + 3, wy + 27 + k * 2, 9, 1, "#3c4048")
    # 1층
    fy = GY - 80
    sign = r.choice(["#7a2c2a", "#2c4a6a", "#2f5a40", "#6a5a28", "#4a3560"])
    s.box(x + 5, fy + 1, w - 10, 17, sign)
    s.text(x + w / 2 - 14, fy + 3, SHOPS[i % len(SHOPS)], "#d8d0b8")
    if r.random() < 0.5:
        s.rect(x + 8, fy + 3, r.randint(8, 24), 13, shade(sign, 0.45))
    dx = x + w - 40 if i % 2 else x + 10
    gx, gw = (x + 10, w - 56) if i % 2 else (x + 46, w - 56)
    s.box(dx - 2, fy + 20, 32, 60, "#24242c")
    s.rect(dx, fy + 22, 28, 58, "#15161d")
    if r.random() < 0.6:  # 반쯤 열린 문
        s.poly([(dx, fy + 22), (dx + 17, fy + 27), (dx + 17, fy + 80), (dx, fy + 80)], "#4a3a30")
        s.rect(dx + 13, fy + 52, 2, 3, "#a89858")
    else:
        for k in range(4):
            s.poly([(dx - 3, fy + 30 + k * 12), (dx + 31, fy + 26 + k * 12), (dx + 31, fy + 32 + k * 12), (dx - 3, fy + 36 + k * 12)], shade("#6a5038", r.uniform(0.8, 1.1)))
    s.box(gx - 2, fy + 20, gw + 4, 60, shade(c, 0.7))
    if i % 3 == 0:  # 셔터
        for k in range(0, 56, 4):
            s.rect(gx, fy + 22 + k, gw, 3, shade("#6a6c74", 0.85 + 0.2 * (k % 8 == 0)))
            s.rect(gx, fy + 25 + k, gw, 1, "#3a3c44")
        s.poly([(gx + gw * 0.3, fy + 80), (gx + gw * 0.4, fy + 62), (gx + gw * 0.7, fy + 66), (gx + gw * 0.75, fy + 80)], "#0c0d12")
        s.text(gx + 6, fy + 36, r.choice(["살려줘", "안에 있음", "도망쳐", "30일"]), "#8a2424")
    else:  # 깨진 진열창
        s.rect(gx, fy + 22, gw, 50, "#0e1119")
        for k in range(int(gw / 16)):
            s.rect(gx + 4 + k * 16, fy + 50 - (k * 7) % 12, 11, 22 + (k * 7) % 12, shade("#2c3038", r.uniform(0.7, 1.3)))
        s.rect(gx, fy + 44, gw, 2, "#262a34")
        for k in range(5):
            a = r.uniform(0, gw - 8)
            s.poly([(gx + a, fy + 22), (gx + a + r.randint(5, 14), fy + 22), (gx + a + r.randint(0, 8), fy + 22 + r.randint(8, 24))], "#33404e")
        s.box(gx - 2, fy + 72, gw + 4, 8, shade(c, 0.9))
        if r.random() < 0.6:
            s.poly([(gx - 5, fy + 20), (gx + gw + 5, fy + 20), (gx + gw + 9, fy + 31), (gx - 9, fy + 31)], shade(sign, 0.8))
            for k in range(0, int(gw) + 8, 12):
                s.rect(gx - 6 + k, fy + 21, 6, 10, shade("#a8a090", 0.7))
    for k in range(r.randint(1, 3)):  # 전단지
        px = x + r.randint(4, int(w) - 14)
        s.rect(px, fy + 34 + r.randint(0, 12), 8, 11, r.choice(["#a8a290", "#8a8470", "#9a7a6a"]))
    if r.random() < 0.5:
        s.splat(x + r.randint(10, int(w) - 20), GY - r.randint(18, 40), r.randint(8, 15))
    s.box(x + w - 5, y, 3, h, shade(c, 0.6))


def city():
    s = Scene(1160, seed=5)
    s.oval(500, 74, 17, 17, "#b8b09c")
    s.oval(494, 70, 5, 4, "#9c9484")
    s.oval(506, 80, 3, 3, "#9c9484")
    skyline(s, 1160, 250, 90, 175, "#1c2032", "#4a4650", 3, 0.05)
    s.save("city_far.png", 0.05, dirt=0.1)
    s = Scene(1550, seed=6)
    skyline(s, 1550, 262, 80, 165, "#252738", "#8a6c3c", 8, 0.07)
    s.save("city_mid.png", 0.08, dirt=0.15)

    s = Scene(WORLD + 200, off=OFF, seed=21)
    r = s.r
    x, i = 30, 0
    while x < WORLD + 100:
        w = r.randint(130, 190)
        if i % 4 == 3:  # 철망 골목
            w = 96
            for k in range(0, w, 6):
                s.line(x + k, GY - 60, x + k + 6, GY, "#3a3e4a")
                s.line(x + k + 6, GY - 60, x + k, GY, "#3a3e4a")
            for k in (0, 47, w - 4):
                s.box(x + k, GY - 66, 4, 66, "#4a4e5a")
            s.rect(x, GY - 62, w, 2, "#4a4e5a")
            bags(s, x + 20, GY + 1, 4)
        else:
            shop(s, x, w, i)
        x += w + 2
        i += 1
    for px in (250, 760, 1270, 1780):
        wire_pole(s, px)
    for a, b in ((250, 760), (760, 1270), (1270, 1780)):
        for k in (-16, 9):
            pts = [(a + k + (b - a) * t / 24, 32 + math.sin(t / 24 * math.pi) * (26 + k * 0.3)) for t in range(25)]
            for p, q in zip(pts, pts[1:]):
                s.line(*p, *q, "#17171d")
    # 바닥: 인도, 턱, 도로
    s.rect(-OFF, GY, WORLD + 200, 200, "#3a3a44")
    for k in range(-OFF, WORLD + 100, 22):
        s.line(k + 6, GY, k, GY + 17, "#2a2a33")
    s.rect(-OFF, GY, WORLD + 200, 1, "#5c5c68")
    s.rect(-OFF, GY + 9, WORLD + 200, 1, "#2e2e37")
    s.rect(-OFF, GY + 17, WORLD + 200, 3, "#62626c")
    s.rect(-OFF, GY + 20, WORLD + 200, 4, "#1c1c24")
    s.rect(-OFF, GY + 24, WORLD + 200, 140, "#272831")
    for k in range(-OFF, WORLD + 100, 84):
        s.poly([(k, GY + 62), (k + 40, GY + 62), (k + 38, GY + 65), (k - 2, GY + 65)], shade("#8a8260", r.uniform(0.6, 0.85)))
    for _ in range(100):
        s.crack(r.randint(0, WORLD), GY + r.randint(26, 102), r.randint(4, 10), "#17171e", 0.5)
    for _ in range(22):  # 물웅덩이
        px, py, pw = r.randint(60, WORLD), GY + r.randint(30, 100), r.randint(16, 46)
        s.oval(px, py, pw, 4, "#1c2130")
        s.oval(px - 3, py - 1, pw * 0.7, 2, "#2c3448")
        s.rect(px - pw * 0.4, py - 2, pw * 0.3, 1, "#58627c")
    for k in (420, 1150, 1700):
        s.oval(k, GY + 40, 16, 5, "#17171d")
        s.oval(k, GY + 39, 14, 4, "#3a3b44")
        for q in range(-10, 11, 5):
            s.rect(k + q, GY + 38, 3, 1, "#22232b")
    for _ in range(430):
        s.rect(r.randint(-60, WORLD + 60), GY + r.randint(2, 106), r.randint(1, 4), r.choice([1, 1, 2]), r.choice(["#4a4a54", "#5a5a62", "#1a1a20", "#6a6250"]))
    for _ in range(34):
        s.splat(r.randint(60, WORLD), GY + r.randint(8, 102), r.randint(4, 12), "#3a1218", False)
    for cx, c, b in ((330, "#5a6470", 0), (690, "#6a3a34", 1), (1080, "#4a5a4c", 0), (1550, "#6a6250", 0), (1810, "#3c4660", 1)):
        car(s, cx, GY + 5, c, b)
    for bx in (560, 940, 1330, 1640):
        barrel(s, bx, GY + 4, r.choice(["#6a3a28", "#3c5a50", "#5a5a30"]))
        barrel(s, bx + 20, GY + 6, r.choice(["#6a3a28", "#3c5a50", "#5a5a30"]))
    for bx in (250, 610, 1010, 1240, 1590, 1950):
        bags(s, bx, GY + 5, r.randint(2, 5))
    sandbags(s, 44, GY + 6, 3, 4)
    for x in LAMPS:
        lamp_city(s, x)
    ground_front(s, "#121218")
    left_wall(s, "#4c4c58", "#5a4a40")
    s.save("city_near.png", 0.12, [(x + 20, GY - 70, 150, 0.6) for x in LAMPS], 0.52)


def ground_front(s, c):
    s.rect(-OFF, GY + DEPTH + 8, WORLD + 200, 60, c)
    s.rect(-OFF, GY + DEPTH + 8, WORLD + 200, 2, shade(c, 2.4))


# --- 2. 지하철 --------------------------------------------------------

def subway():
    s = Scene(1160, seed=4)
    s.rect(0, 0, 1160, 360, "#14181b")
    for x in range(-20, 1160, 60):
        s.rect(x, 0, 34, 360, "#1b2124")
        s.rect(x, 0, 2, 360, "#2a3236")
        s.rect(x + 40, 60, 14, 120, "#0c0f11")
    for y, c in ((70, "#2c3034"), (80, "#23272a"), (96, "#33302a"), (104, "#1e2326")):
        s.rect(0, y, 1160, 4, c)
    s.save("subway_far.png", 0.08)

    s = Scene(1550, seed=7)  # 멈춘 열차
    r = s.r
    for car_x in (-60, 420, 900, 1380):
        w, y = 470, 88
        s.box(car_x, y, w, 160, "#5a666c")
        s.poly([(car_x + 6, y), (car_x + 20, y - 9), (car_x + w - 20, y - 9), (car_x + w - 6, y)], "#434d52")
        s.rect(car_x, y + 22, w, 60, "#4a555a")
        s.rect(car_x, y + 94, w, 9, "#8a3c30")
        s.rect(car_x, y + 105, w, 3, "#b0a890")
        for k in range(4):
            dx = car_x + 38 + k * 112
            s.box(dx, y + 14, 40, 146, "#3c464b")
            s.rect(dx + 19, y + 14, 2, 146, "#1a1f22")
            for q in (3, 23):
                s.rect(dx + q, y + 24, 14, 46, "#0c1013")
                s.line(dx + q + 2, y + 40, dx + q + 9, y + 26, "#2c383e")
            if k % 3 == 1:  # 벌어진 문
                s.rect(dx + 8, y + 16, 24, 144, "#08090b")
                s.oval(dx + 20, y + 58, 5, 6, "#241a1c")
                s.rect(dx + 14, y + 63, 12, 40, "#1c1618")
                s.rect(dx + 18, y + 57, 1, 1, "#ff5040")
                s.rect(dx + 21, y + 57, 1, 1, "#ff5040")
            wx = dx + 50
            s.box(wx, y + 26, 50, 40, "#2c3438")
            s.rect(wx + 3, y + 29, 44, 34, "#0d1215")
            s.line(wx + 8, y + 60, wx + 28, y + 30, "#26323a", 3)
            if r.random() < 0.5:
                s.crack(wx + 14, y + 34, 9, "#5a6a72", 1.4)
            if r.random() < 0.6:
                s.splat(wx + r.randint(10, 40), y + r.randint(36, 60), 12)
            if r.random() < 0.4:
                s.hand(wx + 24, y + 46)
        s.text(car_x + 90 + 60, y + 78, r.choice(["1013", "2047", "3305"]), "#b0a890")
        for _ in range(60):
            s.rect(car_x + r.randint(0, w), y + r.randint(0, 158), r.randint(2, 8), r.randint(1, 3), r.choice(["#4a3428", "#3a4246", "#6a4a34"]))
    s.save("subway_mid.png", 0.10, base=0.62)

    s = Scene(WORLD + 200, off=OFF, seed=31)
    r = s.r
    # 천장
    s.rect(-OFF, 0, WORLD + 200, 44, "#2a3032")
    for x in range(-OFF, WORLD + 100, 50):
        s.rect(x, 0, 6, 44, "#384044")
        s.rect(x + 6, 0, 1, 44, "#161a1c")
    for y, c in ((14, "#5a4634"), (22, "#4a5458"), (28, "#3c4448")):
        s.rect(-OFF, y, WORLD + 200, 5, c)
        s.rect(-OFF, y, WORLD + 200, 1, shade(c, 1.5))
        for x in range(-60, WORLD, 130):
            s.rect(x + y * 3, y - 1, 5, 7, shade(c, 0.7))
    s.rect(-OFF, 42, WORLD + 200, 3, "#16191b")
    for x in range(-40, WORLD + 100, 170):  # 늘어진 전선
        n = r.randint(12, 46)
        s.line(x, 44, x + r.randint(-6, 6), 44 + n, "#121416")
    pillars = list(range(15 + 250, WORLD + 100, 250))
    for a in range(0, WORLD + 100, 500):  # 기둥 사이 벽 (한 칸 걸러 열차가 보인다)
        s.tiles(a + 265, 44, 250, GY - 44, "#8a9688", 11)
        s.rect(a + 265, GY - 96, 250, 8, "#3c6a78")
        s.rect(a + 265, GY - 24, 250, 24, "#4a544e")
        s.box(a + 330, 92, 104, 28, "#2a4a58")
        s.text(a + 345, 99, r.choice(["격리병원역", "중앙시장역", "시청역"]), "#d8dcd0")
        for bx in (a + 296, a + 446):  # 광고판
            s.box(bx, 126, 50, 74, "#30363a")
            s.rect(bx + 3, 129, 44, 68, r.choice(["#6a3c38", "#38506a", "#5a6038", "#6a5a48"]))
            s.oval(bx + 25, 150, 9, 11, "#a88a74")
            s.poly([(bx + 9, 184), (bx + 16, 164), (bx + 34, 164), (bx + 41, 184)], "#2c2c38")
            s.rect(bx + 6, 187, 38, 3, "#c8c0a8")
            s.rect(bx + 6, 192, 24, 2, "#c8c0a8")
            if r.random() < 0.7:
                s.poly([(bx + 47, 129), (bx + 26, 129), (bx + 47, 160)], "#8a8a7c")
            s.crack(bx + 10, 134, 8, "#1a1c20", 1.6)
        s.text(a + 372, 150, "불 꺼라", "#7a1e20")
        s.splat(a + 385, 186, 20)
        s.hand(a + 360, 180)
        for q in range(3):
            s.crack(a + 280 + r.randint(0, 200), 60 + r.randint(0, 30), 10, "#4a544c", 1.4)
    # 바닥
    s.rect(-OFF, GY, WORLD + 200, 200, "#34393a")
    ys = [0, 10, 21, 34, 49, 66, 86, 110]
    for j, (a, b) in enumerate(zip(ys, ys[1:])):
        for x in range(-OFF - 20, WORLD + 120, 26):
            o = (j % 2) * 13
            s.rect(x + o, GY + a, 25, b - a - 1, shade("#5a6260", r.uniform(0.78, 1.0) if r.random() > 0.05 else 0.4))
            s.rect(x + o, GY + a, 25, 1, "#727c7a")
    s.rect(-OFF, GY + 2, WORLD + 200, 7, "#8a7430")
    for x in range(-OFF, WORLD + 100, 5):
        s.rect(x, GY + 3, 2, 2, "#b89c48")
        s.rect(x + 2, GY + 6, 2, 2, "#b89c48")
    for _ in range(14):
        s.rect(r.randint(0, WORLD), GY + 2, r.randint(8, 30), 7, "#4a4a40")
    for _ in range(50):
        s.crack(r.randint(0, WORLD), GY + r.randint(12, 102), r.randint(4, 9), "#1c2020", 0.5)
    for _ in range(12):
        px, py, pw = r.randint(60, WORLD), GY + r.randint(20, 100), r.randint(14, 40)
        s.oval(px, py, pw, 3, "#262e30")
        s.rect(px - pw * 0.5, py - 1, pw * 0.5, 1, "#6a7c80")
    for _ in range(260):
        s.rect(r.randint(-60, WORLD + 60), GY + r.randint(2, 106), r.randint(1, 5), r.choice([1, 1, 2]), r.choice(["#6a7270", "#2a2e2e", "#8a8470", "#a8a08c"]))
    for _ in range(34):
        s.splat(r.randint(60, WORLD), GY + r.randint(8, 102), r.randint(5, 13), "#401418", False)
    for x in pillars:
        s.tiles(x - 14, 44, 28, GY - 40, "#7a8682", 9)
        s.rect(x - 14, 44, 3, GY - 40, "#a8b4ae")
        s.rect(x + 10, 44, 4, GY - 40, "#3a4442")
        for k in range(0, 22, 6):
            s.poly([(x - 14, GY - 60 + k), (x + 14, GY - 66 + k), (x + 14, GY - 63 + k), (x - 14, GY - 57 + k)], "#b09030")
        s.box(x - 17, GY - 6, 34, 11, "#4a5452")
        s.splat(x, GY - 86, 9)
    for x in (120, 610, 1120, 1610):  # 자판기, 의자, 짐
        s.box(x + 100, GY - 74, 42, 77, "#7a2c2c" if x % 20 else "#2c4c7a")
        s.rect(x + 104, GY - 69, 26, 42, "#141a20")
        for k in range(12):
            if r.random() < 0.7:
                s.rect(x + 106 + (k % 4) * 6, GY - 66 + (k // 4) * 13, 4, 9, r.choice(["#8a4a3a", "#4a7a6a", "#a89a4a", "#5a6a9a"]))
        s.rect(x + 133, GY - 60, 6, 14, "#a8a890")
        s.rect(x + 106, GY - 18, 24, 9, "#0c0e10")
        s.box(x, GY - 21, 74, 5, "#6a5a48")
        s.box(x, GY - 38, 74, 5, "#6a5a48")
        s.box(x, GY - 29, 74, 4, "#5a4c3e")
        for k in (5, 65):
            s.rect(x + k, GY - 38, 4, 41, "#3a4044")
        bags(s, x + 88, GY + 5, 1)
        s.box(x + 20, GY - 13, 26, 16, r.choice(["#4a3c5a", "#5a4632", "#3a5048"]))
        s.rect(x + 29, GY - 17, 8, 4, "#2a2a30")
    for x in (420, 900, 1420, 1880):  # 넘어진 안내판과 수레
        s.poly([(x, GY + 6), (x + 6, GY - 2), (x + 62, GY - 2), (x + 56, GY + 6)], "#b0a030")
        s.poly([(x + 6, GY + 4), (x + 10, GY), (x + 56, GY), (x + 52, GY + 4)], "#1c2024")
        barrel(s, x + 76, GY + 4, "#4a5a40")
    sandbags(s, 44, GY + 6, 3, 4)
    for x in LAMPS:
        s.rect(x - 24, 44, 1, 12, "#5a6468")
        s.rect(x + 23, 44, 1, 12, "#5a6468")
        s.box(x - 30, 55, 60, 6, "#6a7478")
        s.rect(x - 26, 61, 52, 2, "#e8fff0")
    ground_front(s, "#0f1213")
    left_wall(s, "#525c5a", "#5a5a50")
    s.save("subway_near.png", 0.11, [(x, 120, 160, 0.62) for x in LAMPS], 0.42)


# --- 3. 격리 병원 -----------------------------------------------------

def bed(s, x, y, blood):
    s.box(x, y - 20, 84, 4, "#8a9698")
    s.box(x + 2, y - 30, 80, 10, "#a8b4b0")
    s.rect(x + 2, y - 30, 22, 7, "#c8d0cc")
    s.rect(x + 40, y - 30, 42, 14, "#6a8a8c")
    for k in range(5):
        s.rect(x + 44 + k * 8, y - 28, 1, 12, "#547072")
    s.box(x - 2, y - 46, 4, 44, "#7a8688")
    s.box(x + 82, y - 38, 4, 36, "#7a8688")
    s.rect(x - 2, y - 40, 3, 1, "#c0c8c8")
    for k in (4, 76):
        s.rect(x + k, y - 16, 3, 13, "#5a6668")
        s.oval(x + k + 1, y - 2, 3, 3, "#1a1e20")
    if blood:
        s.splat(x + 34, y - 26, 13)
        s.rect(x + 22, y - 29, 24, 5, "#5a1a20")


def iv(s, x, y):
    s.rect(x, y - 78, 2, 76, "#9aa4a6")
    s.rect(x - 8, y - 78, 18, 2, "#9aa4a6")
    s.box(x - 8, y - 74, 8, 14, "#8ab0a8")
    s.rect(x - 7, y - 66, 6, 5, "#8a3038")
    s.line(x - 4, y - 60, x + 5, y - 30, "#7a2c34")
    s.rect(x - 7, y - 3, 16, 2, "#5a6466")


def hospital():
    s = Scene(1160, seed=9)  # 창 너머 어두운 병실
    r = s.r
    s.rect(0, 0, 1160, 360, "#141c1e")
    for x in range(-10, 1160, 130):
        s.rect(x, 40, 5, 240, "#26343a")
        s.rect(x + 20, 90, 40, 74, "#26363c")
        s.rect(x + 23, 93, 16, 68, "#39505a")
        s.rect(x + 41, 93, 16, 68, "#39505a")
        for k in range(0, 44, 5):
            s.rect(x + 74 + k, 70, 3, 150, shade("#2f4a4a", 0.8 + (k % 10) * 0.05))
        if r.random() < 0.5:  # 커튼 뒤 그림자
            s.oval(x + 96, 122, 7, 9, "#141a1c")
            s.rect(x + 86, 130, 20, 70, "#141a1c")
    s.save("hospital_far.png", 0.07)
    s = Scene(1550, seed=12)
    s.save("hospital_mid.png")

    s = Scene(WORLD + 200, off=OFF, seed=41)
    r = s.r
    s.rect(-OFF, 0, WORLD + 200, GY, "#7a8c84")
    s.rect(-OFF, 0, WORLD + 200, 30, "#5c6866")
    for x in range(-OFF, WORLD + 100, 44):
        s.rect(x, 0, 1, 26, "#404a4a")
        if r.random() < 0.16:
            s.rect(x + 1, 0, 43, 26, "#141819")
            s.line(x + 20, 10, x + 22 + r.randint(-6, 6), 40 + r.randint(0, 24), "#24282a")
    s.rect(-OFF, 26, WORLD + 200, 4, "#4a5655")
    s.box(-OFF, 36, WORLD + 200, 5, "#8a5a44")
    s.box(-OFF, 44, WORLD + 200, 3, "#6a7a80")
    s.tiles(-OFF, GY - 62, WORLD + 200, 62, "#94a8a0", 10)
    s.box(-OFF, GY - 66, WORLD + 200, 5, "#4c6a66")
    s.rect(-OFF, GY - 5, WORLD + 200, 5, "#2e3a3a")
    for _ in range(46):  # 벗겨진 칠과 곰팡이
        px, py = r.randint(0, WORLD), r.randint(54, 160)
        for _ in range(9):
            s.rect(px + r.randint(-14, 14), py + r.randint(-9, 9), r.randint(3, 12), r.randint(2, 6), r.choice(["#6a7a70", "#58665e", "#94a294"]))
    for _ in range(30):
        s.crack(r.randint(0, WORLD), r.randint(50, 130), r.randint(5, 12), "#4a5852", 1.2)
    for _ in range(40):
        s.rect(r.randint(0, WORLD), 47, r.randint(1, 3), r.randint(8, 60), "#66766c")
    x, i = 60, 0
    while x < WORLD:
        kind = i % 4
        if kind in (0, 2):  # 안이 들여다보이는 창
            s.box(x, 74, 150, 86, "#4a5a5a")
            for k in (0, 1, 2):
                wx = x + 5 + k * 48
                s.hole(wx, 79, 44, 76)
                if r.random() < 0.45:
                    for q in range(0, 76, 4):
                        s.rect(wx, 79 + q, 44, 2, shade("#8a9a94", r.uniform(0.6, 0.9)))
                else:
                    s.line(wx + 6, 140, wx + 30, 82, "#5a7074")
                    s.line(wx + 11, 140, wx + 35, 82, "#4a5e62")
                if r.random() < 0.5:
                    s.hand(wx + r.randint(8, 30), 110 + r.randint(0, 20))
            s.box(x - 3, 160, 156, 5, "#6a7a78")
            w = 176
        elif kind == 1:  # 양쪽 문
            s.box(x, GY - 104, 84, 104, "#4a5654")
            for k in (0, 40):
                s.box(x + 3 + k, GY - 101, 38, 101, "#5c7a84")
                s.box(x + 11 + k, GY - 90, 22, 26, "#26343a")
                s.line(x + 14 + k, GY - 68, x + 28 + k, GY - 88, "#5a727a")
                s.rect(x + 3 + k, GY - 18, 38, 16, "#8a9498")
            s.rect(x + 37, GY - 52, 3, 12, "#c0c8c8")
            s.rect(x + 45, GY - 52, 3, 12, "#c0c8c8")
            for k in range(3):  # 출입 금지 띠
                yy = GY - 82 + k * 22
                s.poly([(x - 4, yy), (x + 88, yy + 10), (x + 88, yy + 15), (x - 4, yy + 5)], "#b89a30")
                for q in range(0, 88, 14):
                    s.poly([(x + q, yy + q * 0.11), (x + q + 6, yy + q * 0.11 + 1), (x + q + 4, yy + q * 0.11 + 5), (x + q - 2, yy + q * 0.11 + 4)], "#1c1c1c")
            s.box(x + 12, GY - 124, 62, 16, "#8a2c2c")
            s.text(x + 17, GY - 123, "격리 구역", "#e8dcc8")
            w = 112
        else:  # 안내판과 소화전
            s.box(x, 86, 56, 44, "#5a4a38")
            for k in range(7):
                s.rect(x + 4 + (k % 4) * 13, 90 + (k // 4) * 19, 10, 15, r.choice(["#c0bca8", "#a8a894", "#b09a80"]))
            s.box(x + 70, GY - 100, 30, 34, "#9a2c2c")
            s.rect(x + 74, GY - 96, 22, 26, "#2a1a1c")
            s.box(x + 81, GY - 92, 8, 20, "#c04038")
            s.text(x + 4, 140, r.choice(["나가지 마", "문 열지 마", "배고파"]), "#6a1a1c")
            w = 118
        x += w + r.randint(8, 22)
        i += 1
    for _ in range(14):
        s.splat(r.randint(80, WORLD), r.randint(150, GY - 14), r.randint(10, 20))
    for px in (330, 980, 1560):  # 벽을 끌고 간 핏자국
        for k in range(5):
            s.line(px, GY - 54 + k * 2, px + 90 + r.randint(-20, 20), GY - 46 + k * 3, "#5a181c")
        s.hand(px - 4, GY - 54)
    # 바닥
    s.rect(-OFF, GY, WORLD + 200, 200, "#4a5654")
    ys = [0, 9, 20, 33, 48, 66, 86, 110]
    for j, (a, b) in enumerate(zip(ys, ys[1:])):
        for k, x in enumerate(range(-OFF, WORLD + 120, 24)):
            c = "#7c8c88" if (j + k) % 2 else "#5e706c"
            s.rect(x, GY + a, 23, b - a - 1, shade(c, r.uniform(0.86, 1.0) if r.random() > 0.05 else 0.5))
            s.rect(x, GY + a, 23, 1, shade(c, 1.12))
    for x0, y0 in ((240, 48), (800, 78), (1290, 34), (1700, 84)):  # 끌린 핏자국
        for k in range(46):
            s.rect(x0 + k * 4, GY + y0 + math.sin(k / 7) * 5, 6, r.choice([3, 4, 5]), shade("#5a1a20", r.uniform(0.75, 1.1)))
    for _ in range(40):
        s.splat(r.randint(60, WORLD), GY + r.randint(8, 102), r.randint(5, 14), "#4c161c", False)
    for _ in range(56):
        s.crack(r.randint(0, WORLD), GY + r.randint(8, 102), r.randint(3, 8), "#2e3836", 0.5)
    for _ in range(96):  # 흩어진 차트와 약
        px, py = r.randint(50, WORLD), GY + r.randint(6, 102)
        if r.random() < 0.5:
            s.poly([(px, py), (px + 9, py - 1), (px + 11, py + 4), (px + 2, py + 5)], "#b0b4a4")
            s.rect(px + 3, py + 1, 5, 1, "#6a7068")
        else:
            s.rect(px, py, 2, 1, r.choice(["#d8d8d0", "#c08a50", "#6a9ac0"]))
    for k, x in enumerate((180, 520, 880, 1240, 1600, 1860)):
        bed(s, x, GY + 6, k % 2 == 0)
        iv(s, x + 100, GY + 4)
    for x in (400, 1080, 1480):  # 휠체어
        s.oval(x + 14, GY - 7, 13, 13, "#23292b")
        s.oval(x + 14, GY - 7, 11, 11, "#8a9694")
        s.oval(x + 14, GY - 7, 9, 9, "#3a4646")
        s.line(x + 14, GY - 18, x + 14, GY + 4, "#8a9694")
        s.line(x + 3, GY - 7, x + 25, GY - 7, "#8a9694")
        s.box(x + 4, GY - 24, 26, 5, "#2c3a50")
        s.box(x + 1, GY - 44, 5, 24, "#2c3a50")
        s.rect(x - 6, GY - 44, 9, 2, "#a8b0b0")
        s.line(x + 30, GY - 20, x + 36, GY - 2, "#a8b0b0")
        s.oval(x + 34, GY + 2, 4, 4, "#23292b")
    for x in (700, 1400, 1990):  # 격리 비닐
        for k in range(0, 60, 3):
            c = (160, 190, 186, 34 + (k * 7) % 40)
            layer = Image.new("RGBA", (3, GY - 47 + 6 - (k * 5) % 9), c)
            s.im.alpha_composite(layer, (x + k + OFF, 47))
        s.box(x - 3, 47, 4, GY - 44, "#5a6664")
        s.box(x - 3, 47, 66, 4, "#5a6664")
    sandbags(s, 44, GY + 6, 3, 4)
    for x in LAMPS:
        s.box(x - 34, 31, 68, 7, "#8a9a98")
        s.rect(x - 30, 38, 60, 2, "#f0fff8")
    ground_front(s, "#101617")
    left_wall(s, "#5c6a68", "#6a6a60")
    s.save("hospital_near.png", 0.09, [(x, 110, 165, 0.55) for x in LAMPS], 0.40)


def thrown_car():
    s = Scene(134, 48, seed=2)
    car(s, 2, 46, "#5c4640")
    s.save("car.png", 0.12, base=0.9, cut=0)


if __name__ == "__main__":
    import scene_city
    import scene_props
    scene_city.build()
    scene_props.build()
    subway()
    hospital()
    thrown_car()
