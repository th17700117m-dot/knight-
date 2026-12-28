"""배경 그림을 만들어 art/*.png 로 저장한다. 실행: python3 tools/gen_scenes.py
지하철은 scene_subway.py, 병원은 scene_hospital.py, 30일의 실험실은 scene_lab.py 가 그린다.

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


def thrown_car():
    s = Scene(134, 48, seed=2)
    car(s, 2, 46, "#5c4640")
    s.save("car.png", 0.12, base=0.9, cut=0)


if __name__ == "__main__":
    import scene_city
    import scene_props
    import scene_hospital
    import scene_kit
    import scene_lab
    import scene_subway
    scene_city.build()
    scene_props.build()
    scene_subway.build()
    scene_hospital.build()
    scene_lab.build()
    scene_kit.hanging()
    thrown_car()
