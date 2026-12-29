"""폐허 도시 배경. gen_scenes.py 가 부른다. 하늘, 먼 도시, 가까운 폐허, 거리 네 장."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from gen_scenes import (DEPTH, FONTS, GY, LAMPS, OFF, UP, WORLD, Scene, bags, barrel, car, left_wall, sandbags, shade)
from pixel import ART, blotch, noise, rgb

FONT = ImageFont.truetype(str(FONTS / "Galmuri11-Bold.ttf"), 12)
H = 360 + UP
# 가게 여섯 가지: 이름, 종류, 간판 색, 불이 들어온 간판인가
STORES = [("태호 고깃집", "grill", "#8a3028", False), ("TH 편의점", "mart", "#2c5a82", True), ("희주 분식", "snack", "#a03c2c", False),
          ("서연 부동산", "estate", "#2c4a72", False), ("HJ 코인빨래방", "laundry", "#2c6a78", True), ("SY 노래방", "karaoke", "#8a2c58", True),
          ("태호 PC방", "pcbang", "#24705c", True), ("희주 오락실", "arcade", "#6a3a9a", True), ("SY 당구장", "billiard", "#2c5a3a", False),
          ("서연 미용실", "salon", "#9a4a68", False), ("HJ 약국", "pharmacy", "#2c8048", True), ("TH 철물점", "tools", "#7a5a2c", False)]
# 일곱 번째 가게부터는 건물 모양도 하나씩 정한다. w, h 크기, c 벽 색, wall 벽 재질, roof 옥상, wide 긴 창, hurt 상한 모습
LOOKS = {6: {"w": 150, "h": 184, "c": "#4a5866", "wall": "plain", "roof": 3, "wide": True, "hurt": "hole"},
         7: {"w": 162, "h": 112, "c": "#6e5468", "wall": "tile", "roof": 6, "wide": False, "hurt": ""},
         8: {"w": 142, "h": 148, "c": "#74483a", "wall": "brick", "roof": 2, "wide": False, "hurt": "burn"},
         9: {"w": 124, "h": 112, "c": "#7c7468", "wall": "plain", "roof": 4, "wide": False, "hurt": "ivy"},
         10: {"w": 150, "h": 184, "c": "#5c6c68", "wall": "tile", "roof": 5, "wide": False, "hurt": "hole"},
         11: {"w": 130, "h": 148, "c": "#6a6252", "wall": "brick", "roof": 0, "wide": True, "hurt": ""}}
POLES = [(262, -5), (770, 9), (1282, -3), (1792, 12)]  # 자리와 기울기
FIRE_X = 742  # 불타는 차 (scripts/backdrop.gd 와 같은 자리)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    return xx, yy


def store(a, name, cut=UP):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(ART / name) if not cut else Image.fromarray(np.clip(a[cut:], 0, 255).astype(np.uint8), "RGBA").save(ART / name)


def steps(v, n=12):
    """빛을 계단으로 끊고 바둑판 무늬로 잇는다"""
    yy, xx = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    return np.floor(v * n + ((xx + yy) % 2)[..., None] * 0.5) / n


# --- 벽 ---------------------------------------------------------------

def wall(w, h, c, kind, seed):
    """벽 재질. 벽돌, 타일, 칠한 콘크리트. 얼룩과 흘러내린 물때까지"""
    xx, yy = grid(w, h)
    k = np.ones((h, w))
    if kind == "brick":
        row = yy // 5
        bx = (xx + (row % 2) * 5) // 10
        k *= 0.84 + 0.3 * noise(bx, row, seed)
        k[(yy % 5 == 4) | ((xx + (row % 2) * 5) % 10 == 9)] = 0.66
        k[(yy % 5 == 0) & (k > 0.7)] *= 1.1
    elif kind == "tile":
        k *= 0.93 + 0.13 * noise(xx // 7, yy // 7, seed)
        k[(yy % 7 == 6) | (xx % 7 == 6)] *= 0.8
        k[noise(xx // 7, yy // 7, seed + 1) < 0.05] *= 0.6
    else:
        k *= 0.96 + 0.1 * noise(xx // 2, yy // 2, seed)
        k[(yy % 46 == 0)] *= 0.8
        k[(yy % 46 == 1)] *= 1.12
    col = np.array(rgb(c), float)[None, None] * k[..., None]
    peel = blotch(xx, yy, 21, seed + 3) * 0.7 + blotch(xx, yy, 7, seed + 4) * 0.3  # 벗겨진 칠
    if kind != "brick":
        under = np.array(rgb("#4a3a34"), float) * (0.8 + 0.3 * noise((xx + (yy // 4 % 2) * 4) // 8, yy // 4, seed))[..., None]
        m = peel > 0.71
        col[m] = under[m]
        edge = m & ~np.roll(m, 1, 0)
        col[edge] *= 0.5
        lip = ~m & np.roll(m, -1, 0)
        col[lip] *= 1.35
    col *= (1 - 0.42 * np.clip(blotch(xx, yy, 34, seed + 5) * 1.8 - 0.8, 0, 1))[..., None]
    streak = noise(xx, 0, seed + 6) ** 3 * (blotch(xx, yy, 60, seed + 7) > 0.42)  # 물때
    col *= (1 - 0.34 * streak * np.clip(1.2 - yy / h, 0.2, 1))[..., None]
    col *= (1 - 0.35 * np.clip((yy - h * 0.72) / (h * 0.28), 0, 1))[..., None]  # 아래로 갈수록 때가 낀다
    out = np.dstack([np.clip(col, 0, 255), np.full((h, w), 255.0)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def blob(r, x, y, rx, ry, n=22):
    return [(x + math.cos(a / n * math.tau) * rx * r.uniform(0.72, 1.15), y + math.sin(a / n * math.tau) * ry * r.uniform(0.72, 1.15)) for a in range(n)]


class Block:
    """건물 하나. 위로 옥상 물건이 솟을 자리(ROOF)를 남기고 그린다"""
    ROOF, SIDE = 46, 30

    def __init__(self, r, w, h, i, x=0, n=0):
        self.n, self.store = n, STORES[n % len(STORES)]
        self.look = LOOKS.get(n)
        if self.look:
            r = random.Random(900 + n)
            w, h = self.look["w"], self.look["h"]
        self.r, self.w, self.h, self.i, self.x = r, w, h, i, x
        self.c = r.choice(["#6a4a40", "#5a5c62", "#6a6252", "#4c5a62", "#74604c", "#5c5048", "#4f5a4e"])
        self.kind = r.choice(["brick", "brick", "tile", "plain", "plain"])
        if self.look:
            self.c, self.kind = self.look["c"], self.look["wall"]
        self.s = Scene(w + self.SIDE * 2, h + self.ROOF, off=self.SIDE, seed=r.randint(0, 9999))
        self.s.im.paste(wall(w, h, self.c, self.kind, r.randint(0, 9999)), (self.SIDE, self.ROOF))
        self.s.d = ImageDraw.Draw(self.s.im)
        self.s.d.fontmode = "1"
        self.screens = []  # 깜빡이는 오락기 화면
        self.glow = []  # (x, y, 반지름, 세기, 색) 건물 왼쪽 아래 기준

    def y(self, up):
        """땅에서 up 만큼 위"""
        return self.ROOF + self.h - up

    def build(self):
        r, s, w, h = self.r, self.s, self.w, self.h
        self.floors = (h - 74) // 36
        top = self.ROOF
        for f in range(self.floors + 1):  # 층마다 튀어나온 턱
            y = self.y(74 + f * 36)
            if y > top + 4:
                s.rect(-1, y - 3, w + 2, 3, shade(self.c, 1.18))
                s.rect(-1, y - 3, w + 2, 1, shade(self.c, 1.5))
                s.rect(0, y, w, 2, shade(self.c, 0.42))
        self.windows()
        hurt = self.look["hurt"] if self.look else None
        for _ in range(r.randint(1, 2) if hurt is None else 2 if hurt == "hole" else 0):
            self.wound()
        if hurt == "burn":
            self.burn()
        self.pipes()
        self.shop()
        self.roof()
        self.break_top()
        if hurt == "ivy":
            self.ivy()
        self.shade_side()
        return s.im

    def burn(self):
        """불이 났던 건물. 창마다 위로 그을음이 번졌다"""
        a = np.array(self.s.im).astype(float)
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        k = np.ones(a.shape[:2])
        for f in range(self.floors):
            for q in (0.24, 0.55, 0.83):
                cx, cy = self.s.off + self.w * q, self.y(74 + f * 36) - 30
                up = np.clip((cy + 14 - yy) / 40, 0, 1)
                d = np.abs(xx - cx) / (9 + 13 * up) + 0.5 * (blotch(xx, yy, 7, 5 + f) - 0.5)
                k *= 1 - 0.78 * np.clip(1.25 - d, 0, 1) * (yy < cy + 14) * np.clip(1.3 - up * 1.3, 0, 1)
        a[..., :3] = a[..., :3] * k[..., None]
        self.s.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        self.s.d = ImageDraw.Draw(self.s.im)
        self.s.d.fontmode = "1"

    def ivy(self):
        """몇 해째 돌보지 않아 담쟁이가 벽을 덮었다"""
        r, s = self.r, self.s
        solid = np.array(s.im)[..., 3] > 0
        for x0 in [r.randint(0, 34) for _ in range(9)] + [r.randint(self.w - 46, self.w - 2) for _ in range(11)]:
            x, y = float(x0), float(self.ROOF + r.randint(-3, 16))
            for k in range(r.randint(20, 66)):
                x += r.uniform(-1.2, 1.2)
                y += r.uniform(0.6, 1.6)
                if not (0 <= x < self.w and 0 <= y < self.y(82)) or not solid[int(y), int(x) + s.off]:
                    continue
                c = shade(r.choice(["#3c5432", "#4a6438", "#2e4428"]), r.uniform(0.8, 1.25))
                s.rect(x + r.randint(-2, 2), y, r.choice([2, 2, 3]), 2, c)
                if r.random() < 0.3:
                    s.rect(x + r.randint(-3, 3), y - 1, 1, 1, "#7c9452")

    def windows(self):
        r, s, w = self.r, self.s, self.w
        ww = r.choice([17, 21, 25])
        gap = r.choice([11, 15, 19])
        wide = r.random() < 0.25
        if self.look:
            wide = self.look["wide"]
        for f in range(self.floors):
            y = self.y(74 + f * 36) - 29
            if y < self.ROOF + 5:
                continue
            n = max(1, (w - 14) // (ww + gap))
            x0 = (w - n * (ww + gap) + gap) / 2
            if wide and f % 2 == 0:
                self.window(8, y, w - 16, 19)
                continue
            for k in range(n):
                self.window(x0 + k * (ww + gap), y, ww, 22)

    def window(self, x, y, w, h):
        r, s, c = self.r, self.s, self.c
        x, y = int(x), int(y)
        s.rect(x - 2, y - 2, w + 4, h + 4, shade(c, 0.5))
        s.rect(x - 3, y + h + 1, w + 6, 3, shade(c, 1.3))
        s.rect(x - 3, y + h + 4, w + 6, 1, shade(c, 0.4))
        for _ in range(r.randint(1, 3)):  # 창턱에서 흘러내린 때
            s.rect(x + r.randint(0, w - 1), y + h + 4, 1, r.randint(4, 13), shade(c, 0.55))
        s.rect(x, y, w, h, "#0a0d14")
        s.rect(x, y, w, 3, "#05070b")
        q = r.random()
        if q < 0.12:  # 아직 불이 켜진 방
            for k in range(h):
                s.rect(x, y + k, w, 1, shade("#b8803c", 0.55 + 0.5 * k / h))
            s.rect(x, y + 2, 4, h - 2, "#5a3c24")
            s.rect(x + w - 4, y + 2, 4, h - 2, "#5a3c24")
            if r.random() < 0.7:
                a = x + r.randint(5, max(6, w - 11))
                s.oval(a + 2, y + 9, 2, 3, "#1c120e")
                s.rect(a - 1, y + 12, 7, h - 12, "#1c120e")
            self.glow.append((x + w / 2, self.ROOF + self.h - y - h / 2, 44, 0.5, (1.0, 0.68, 0.34)))
        elif q < 0.32:  # 판자
            for k in range(3):
                t, yy = r.uniform(-3, 3), y + 3 + k * 7
                wood = shade("#6e5238", r.uniform(0.7, 1.1))
                s.poly([(x - 4, yy + t), (x + w + 3, yy - t), (x + w + 3, yy - t + 4), (x - 4, yy + t + 4)], wood)
                s.line(x - 4, yy + t, x + w + 3, yy - t, shade(wood, 1.35))
                s.rect(x - 2, yy + t + 1, 1, 1, "#1a1414")
        elif q < 0.52:  # 찢어진 커튼
            cc = r.choice(["#6a5a54", "#4c5a66", "#6a4a48", "#5a6050"])
            for k in range(0, w, 2):
                n = int(h * (0.45 + 0.5 * abs(math.sin(k * 0.5 + x))) * r.uniform(0.7, 1))
                s.rect(x + k, y, 2, n, shade(cc, 0.6 + 0.35 * (k // 2 % 2)))
        elif q < 0.86:  # 깨진 유리
            for _ in range(3):
                a = x + r.randint(0, w - 5)
                b = r.choice([y, y + h])
                s.poly([(a, b), (a + r.randint(4, 8), b), (a + r.randint(0, 5), b + (1 if b == y else -1) * r.randint(5, 13))], shade("#33465a", r.uniform(0.8, 1.2)))
            s.line(x + 2, y + h - 3, x + w // 2, y + 2, "#2a3a4a")
        if r.random() < 0.8:
            s.rect(x + w // 2, y, 1, h, shade(c, 0.75))
            s.rect(x, y + h // 2 - 2, w, 1, shade(c, 0.75))
        if r.random() < 0.22:  # 실외기
            s.box(x + 1, y + h + 3, 17, 11, "#747a80")
            s.oval(x + 7, y + h + 8, 4, 4, "#33383e")
            s.line(x + 4, y + h + 8, x + 10, y + h + 8, "#5a6066")
            s.rect(x + 13, y + h + 6, 3, 1, "#3c4248")
            s.rect(x + r.randint(3, 14), y + h + 14, 1, r.randint(8, 20), shade(c, 0.5))
        elif w >= 25 and r.random() < 0.3:  # 이불, 도움을 청하는 천
            s.poly([(x, y + h), (x + w, y + h), (x + w - 2, y + h + 13), (x + w * 0.5, y + h + 11), (x + 2, y + h + 15)], "#a89c88")
            s.text(x + 1, y + h + 1, "SOS", "#8a2420")

    def wound(self):
        """포탄에 뚫린 자리. 안쪽 방과 층바닥, 휘어진 철근이 드러난다"""
        r, s = self.r, self.s
        if self.floors < 1:
            return
        f = r.randint(0, self.floors - 1)
        x, y = r.randint(12, self.w - 12), self.y(74 + f * 36) - r.randint(6, 22)
        rx, ry = r.randint(13, 25), r.randint(11, 20)
        edge = blob(r, x, y, rx + 3, ry + 3)
        s.poly(edge, shade(self.c, 0.5))
        s.poly([(a, b - 1) for a, b in blob(r, x, y, rx + 1, ry + 1)], shade(self.c, 1.35))
        inner = blob(r, x, y, rx, ry)
        mask = Image.new("L", s.im.size)
        ImageDraw.Draw(mask).polygon([(a + s.off, b) for a, b in inner], fill=255)
        room = Scene(*s.im.size, off=s.off)
        room.rect(-30, 0, self.w + 60, s.im.size[1], "#12131b")
        slab = self.y(74 + f * 36)
        room.rect(x - 30, slab - 26, 60, 12, "#1d1c24")
        room.poly([(x - 34, slab + 2), (x - 22, slab - 7), (x + 22, slab - 7), (x + 34, slab + 2)], "#2c2830")
        room.rect(x - 34, slab, 70, 4, "#5a544e")
        room.rect(x - 12, slab - 19, 9, 12, "#201a1c")
        room.rect(x + 5, slab - 13, 13, 6, "#2a2020")
        s.im.paste(room.im, (0, 0), mask)
        for _ in range(r.randint(3, 6)):  # 철근
            a, b = r.choice(inner)
            k = 1 if a < x else -1
            s.line(a, b, a + k * r.randint(3, 7), b + r.randint(-2, 3), "#7a4a34")
            s.line(a + k * 5, b, a + k * r.randint(6, 10), b + r.randint(3, 9), "#5c3a2c")
        for _ in range(16):
            s.rect(x + r.randint(-rx - 8, rx + 8), y + r.randint(ry - 2, ry + 22), r.choice([1, 2, 2, 3]), r.choice([1, 2]), shade(self.c, r.uniform(0.5, 1.4)))
        for _ in range(4):
            a, b = r.choice(edge)
            s.crack(a, b, r.randint(4, 9), shade(self.c, 0.35), 1.6)

    def pipes(self):
        r, s = self.r, self.s
        x = r.choice([4, self.w - 9])
        col = r.choice(["#5a5450", "#6a4a38", "#4a545c"])
        end = r.choice([80, 80, 110])
        for y in range(self.ROOF + 2, self.y(end)):
            s.rect(x, y, 4, 1, col if y % 24 > 2 else shade(col, 1.35))
            s.rect(x, y, 1, 1, shade(col, 1.5))
            s.rect(x + 3, y, 1, 1, shade(col, 0.5))
        s.line(x + 2, self.y(end), x + (9 if x < 20 else -7), self.y(end) + 5, col, 3)  # 부러져 꺾인 끝
        for _ in range(r.randint(1, 3)):  # 벽을 타는 전선
            y = self.y(r.randint(78, 74 + self.floors * 36))
            pts = [(k, y + math.sin(k / self.w * math.pi) * 6 + (k % 3 == 0)) for k in range(0, self.w + 1, 8)]
            for p, q in zip(pts, pts[1:]):
                s.line(*p, *q, "#15151b")

    def shop(self):
        r, s, w = self.r, self.s, self.w
        fy = self.y(80)
        name, trade, sign, lit = self.store
        s.rect(0, fy, w, 80, shade(self.c, 0.5))
        # 1층 안쪽: 어둠 속에 진열대와 넘어진 물건
        left = self.i % 2 == 0
        gx, gw = (44, w - 54) if left else (10, w - 54)
        dx = 8 if left else w - 38
        s.rect(gx, fy + 22, gw, 50, "#0b0e15")
        for k in range(28):
            s.rect(gx, fy + 44 + k, gw, 1, shade("#1c2029", 0.6 + k * 0.025))
        self.inside(trade, gx, fy, gw)
        kind = {9: 3, 10: 1}.get(self.n, 0)  # 셔터를 내리다 만 곳, 판자로 반쯤 막은 곳
        if kind == 1:  # 반쯤 내리다 만 셔터에 피로 쓴 글씨
            for k in range(0, 34, 4):
                b = math.sin(k / 34 * math.pi) * 2
                tall = 3 if k < 32 else 2
                s.rect(gx + b, fy + 22 + k, gw - b * 1.5, tall, shade("#70747c", 0.75 + 0.18 * (k % 8 == 0)))
                s.rect(gx + b, fy + 25 + k, gw - b * 1.5, 1, "#33363e")
            s.poly([(gx + gw - 30, fy + 58), (gx + gw - 18, fy + 49), (gx + gw - 6, fy + 58)], "#0b0e15")
            s.line(gx + gw - 30, fy + 58, gx + gw - 18, fy + 49, "#9a9ea6")
            word = Image.new("L", (44, 16))
            wd = ImageDraw.Draw(word)
            wd.fontmode = "1"
            wd.text((2, 1), "도망쳐", font=FONT, fill=255)
            ink = np.array(word.resize((88, 32), Image.NEAREST)) > 0
            for v, u in zip(*np.where(ink)):
                if r.random() > 0.02:
                    s.rect(gx + 3 + u, fy + 23 + v, 1, 1, "#b0282a" if v % 7 else "#861c20")
            for u in (12, 27, 42, 55, 71):
                n = r.randint(5, 17)
                s.rect(gx + 3 + u, fy + 45, 1, n, "#8c2022")
                s.rect(gx + 3 + u, fy + 45 + n, 1, 2, "#b0282a")
        elif kind == 3:  # 판자로 반쯤 막은 가게
            for k in range(int(gw * 0.56), gw, 9):
                wood = shade("#66503a", r.uniform(0.65, 1.1))
                u = r.randint(-2, 6)
                s.rect(gx + k, fy + 21 + max(0, u), 8, 51 - max(0, u), wood)
                s.rect(gx + k, fy + 21 + max(0, u), 1, 51 - max(0, u), shade(wood, 1.3))
                for j in range(3):
                    s.rect(gx + k + 3, fy + 28 + j * 15 + r.randint(0, 5), 2, 1, shade(wood, 0.6))
            s.poly([(gx + gw * 0.45, fy + 52), (gx + gw + 2, fy + 34), (gx + gw + 2, fy + 41), (gx + gw * 0.45, fy + 59)], "#7a6044")
            s.line(gx + gw * 0.45, fy + 52, gx + gw + 2, fy + 34, "#9a7c58")
        else:  # 깨진 진열창
            for _ in range(3 if self.look else 6):
                a, up = r.uniform(0, gw - 14), r.random() < 0.55
                b, k = (fy + 22, 1) if up else (fy + 72, -1)
                pts = [(gx + a, b), (gx + a + r.randint(8, 18), b), (gx + a + r.randint(2, 12), b + k * r.randint(8, 26))]
                s.poly(pts, "#2e4152")
                s.line(*pts[0], *pts[2], "#7a94a8")
            if r.random() < 0.7:
                s.splat(gx + r.uniform(0.2, 0.8) * gw, fy + 52, 11, "#5a1418")
        s.box(gx - 3, fy + 71, gw + 6, 9, shade(self.c, 0.85))
        s.rect(gx - 2, fy + 20, 2, 52, shade(self.c, 0.95))
        s.rect(gx + gw, fy + 20, 2, 52, shade(self.c, 0.65))
        # 문
        s.rect(dx - 2, fy + 19, 34, 61, shade(self.c, 0.9))
        s.rect(dx, fy + 21, 30, 59, "#090b10")
        s.poly([(dx, fy + 79), (dx + 8, fy + 68), (dx + 22, fy + 68), (dx + 30, fy + 79)], "#1e2028")
        if r.random() < 0.6:  # 경첩 하나로 매달린 문짝
            s.poly([(dx + 1, fy + 22), (dx + 17, fy + 28), (dx + 14, fy + 79), (dx - 3, fy + 79)], "#5a4438")
            s.line(dx + 1, fy + 22, dx + 17, fy + 28, "#8a6c54")
            s.line(dx + 5, fy + 32, dx + 13, fy + 35, "#3a2a24", 2)
            s.rect(dx + 12, fy + 54, 2, 3, "#c0a860")
        else:
            for k in range(3):
                s.poly([(dx - 4, fy + 34 + k * 15), (dx + 33, fy + 28 + k * 15), (dx + 33, fy + 34 + k * 15), (dx - 4, fy + 40 + k * 15)], shade("#725840", r.uniform(0.75, 1.1)))
        # 간판. 가끔 한쪽이 떨어져 기운다
        im = Image.new("RGBA", (w - 6, 19))
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.rectangle([0, 0, w - 7, 18], fill=shade(sign, 0.5) + (255,))
        d.rectangle([1, 1, w - 8, 16], fill=shade(sign, 1.15 if lit else 0.85) + (255,))
        d.line([1, 1, w - 8, 1], fill=shade(sign, 1.7) + (255,))
        for _ in range(9):  # 녹과 긁힌 자국
            a = r.randint(1, w - 20)
            d.line([a, r.randint(3, 14), a + r.randint(3, 16), r.randint(3, 14)], fill=shade(sign, r.uniform(0.5, 0.8)) + (255,))
        tw = d.textlength(name, font=FONT)
        # 가로등과 전봇대에 가려지지 않는 자리에 글자를 쓴다
        spots = [(w - 6 - tw) * q for q in (0.5, 0.35, 0.65, 0.2, 0.8, 0.06, 0.94)]
        clear = [t for t in spots if all(not self.x + 3 + t - 8 < p < self.x + 3 + t + tw + 8 for p in LAMPS + [q for q, _ in POLES])]
        tx = (clear or spots)[0]
        d.text((tx + 1, 4), name, font=FONT, fill=(12, 10, 14, 255))
        d.text((tx, 3), name, font=FONT, fill=((255, 240, 200) if lit else (196, 188, 168)) + (255,))
        if r.random() < 0.6:
            a = 2 if tx > w / 2 - tw / 2 - 4 else w - 34
            d.polygon([(a, 1), (a + 24, 1), (a + 17, 9), (a + 21, 17), (a + 3, 17), (a + 8, 8)], fill=(16, 16, 22, 255))
        tilt = 0 if self.i % 3 else r.choice([-5, 5])
        if tilt:
            im = im.rotate(tilt, Image.NEAREST, expand=True)
        s.im.alpha_composite(im, (s.off + 3, max(0, fy + (1 if not tilt else -4))))
        if tilt:
            s.line(6, fy - 10, 9, fy + 2, "#15151b")
        if lit:
            col = tuple(min(1.0, v / 160) for v in shade(sign, 1.5))
            self.glow.append((w / 2, 70, 95, 0.75, col))
        # 찢어진 차양
        if kind == 0 and trade in ("snack", "grill", "mart", "tools"):
            for k in range(0, gw + 10, 9):
                n = r.randint(7, 14) if r.random() < 0.8 else 3
                cc = shade(sign, 0.8) if k // 9 % 2 else "#968c7a"
                sag = math.sin(k / gw * 3.1) * 3
                s.poly([(gx - 5 + k, fy + 20), (gx + 4 + k, fy + 20), (gx + 3 + k, fy + 20 + n + sag), (gx - 6 + k, fy + 19 + n + sag)], cc)
                s.rect(gx - 5 + k, fy + 20, 9, 1, shade(cc, 1.3))
        # 세로 간판
        if (self.n in (6, 8, 10) if self.look else r.random() < 0.75) and self.floors >= 2:
            word = {"grill": "고기", "mart": "편의점", "snack": "분식", "estate": "부동산", "laundry": "빨래방", "karaoke": "노래방",
                    "pcbang": "PC방", "arcade": "오락실", "billiard": "당구", "salon": "미용실", "pharmacy": "약", "tools": "철물"}[trade]
            vx = w - 4 if r.random() < 0.6 else -14
            vh = 14 * len(word) + 8
            vy = self.y(92 + vh)
            vc = sign
            s.rect(vx + (-4 if vx > 0 else 16), vy + 6, 5, 2, "#2a2a32")
            s.rect(vx + (-4 if vx > 0 else 16), vy + vh - 8, 5, 2, "#2a2a32")
            s.box(vx, vy, 18, vh, shade(vc, 0.9))
            s.rect(vx + 2, vy + 2, 14, vh - 4, shade(vc, 0.65))
            for k, ch in enumerate(word):
                s.text(vx + (9 - FONT.getlength(ch) / 2), vy + 3 + k * 14, ch, "#efe2c0")
            if lit:
                self.glow.append((vx + 9, 92 + vh / 2, 62, 0.8, tuple(min(1.0, v / 150) for v in rgb(vc))))
        if trade == "salon":  # 멈춘 이발소 등
            vx = dx - 8
            s.box(vx, fy + 26, 7, 30, "#8a8e96")
            for k in range(26):
                for q in range(5):
                    s.rect(vx + 1 + q, fy + 28 + k, 1, 1, ["#b8b4ac", "#a83038", "#b8b4ac", "#34549a"][(k + q) // 3 % 4])
            s.oval(vx + 3, fy + 25, 4, 3, "#a4a8b0")
        elif trade == "pharmacy":  # 초록 십자 등
            for u, v, a, b in ((0, 5, 15, 5), (5, 0, 5, 15)):
                s.rect(w - 24 + u - 1, fy - 24 + v - 1, a + 2, b + 2, "#10241a")
            for u, v, a, b in ((0, 5, 15, 5), (5, 0, 5, 15)):
                s.rect(w - 24 + u, fy - 24 + v, a, b, "#5ce88c")
            self.glow.append((w - 17, 97, 46, 0.7, (0.4, 1.0, 0.6)))
        elif trade == "arcade":  # 간판을 두른 알전구. 몇 개는 나갔다
            for k in range(6, w - 6, 8):
                for v in (-3, 20):
                    on = r.random() < 0.7
                    s.rect(k, fy + v, 3, 3, "#ffd870" if on else "#4a4438")
                    s.rect(k, fy + v, 1, 1, "#fff6d0" if on else "#5e5648")
        for _ in range(r.randint(2, 5)):  # 전단지
            a = r.choice([r.randint(1, 6), w - r.randint(8, 14)])
            b = fy + r.randint(26, 58)
            s.poly([(a, b), (a + 7, b + 1), (a + 6, b + 10), (a + 1, b + 9)], r.choice(["#b0a890", "#8c866e", "#a48470"]))
            s.rect(a + 2, b + 3, 4, 1, "#5a5448")
        # 아래에 쌓인 잔해
        for _ in range(26):
            a = abs(r.gauss(0, 0.35)) * w * 0.7
            a = a if r.random() < 0.5 else w - a
            s.poly([(a - r.randint(2, 6), self.y(0)), (a - 1, self.y(r.randint(3, 9))), (a + r.randint(2, 7), self.y(0))], shade(self.c, r.uniform(0.45, 1.1)))

    def inside(self, trade, x, fy, w):
        """가게마다 다른 안쪽. x에서 w만큼, fy + 22 부터 fy + 72 까지"""
        r, s = self.r, self.s
        floor = fy + 72
        if trade == "grill":  # 둥근 불판 탁자와 천장에서 내려온 환풍관
            for k in range(x + 14, x + w - 6, 30):
                s.rect(k - 2, fy + 22, 5, 17, "#6a6e76")
                s.rect(k - 2, fy + 22, 1, 17, "#9a9ea8")
                for q in range(0, 16, 4):
                    s.rect(k - 2, fy + 24 + q, 5, 1, "#44474f")
                s.poly([(k - 7, fy + 45), (k - 3, fy + 38), (k + 3, fy + 38), (k + 7, fy + 45)], "#7c808a")
                s.oval(k, floor - 15, 12, 3, "#4c3c30")
                s.oval(k, floor - 16, 11, 2, "#7a624c")
                s.oval(k, floor - 17, 5, 1, "#1a1412")
                s.rect(k - 3, floor - 17, 2, 1, "#e0602c")
                s.rect(k + 1, floor - 17, 1, 1, "#ff9440")
                s.rect(k - 1, floor - 13, 3, 13, "#3a3430")
                for q in (-12, 10):
                    s.rect(k + q, floor - 9, 5, 2, "#8a3a30")
                    s.rect(k + q + 2, floor - 7, 1, 7, "#3a3a42")
                self.glow.append((k, 80 - 55, 26, 0.55, (1.0, 0.45, 0.16)))
        elif trade == "mart":  # 불 켜진 냉장고와 넘어진 진열대
            s.rect(x, fy + 22, w, 2, "#b8dcec")
            for k in range(x + 2, x + w - 12, 16):
                s.box(k, fy + 28, 14, 44, "#3c4c5a")
                s.rect(k + 1, fy + 30, 12, 38, "#22384a")
                for j in range(4):
                    s.rect(k + 1, fy + 38 + j * 9, 12, 1, "#5c7488")
                    for m in range(4):
                        if r.random() < 0.6:
                            s.rect(k + 2 + m * 3, fy + 33 + j * 9, 2, 5, r.choice(["#a04838", "#48886c", "#b09848", "#5470a8", "#a8a8a0"]))
                s.line(k + 3, fy + 60, k + 9, fy + 34, "#4c6a80")
            self.glow.append((x + w / 2, 40, 60, 0.6, (0.62, 0.86, 1.0)))
        elif trade == "snack":  # 떡볶이 판과 어묵 통, 둥근 의자
            s.rect(x + 3, floor - 26, w - 6, 4, "#9a8c78")
            s.rect(x + 3, floor - 22, w - 6, 22, "#6a3a30")
            for k in range(x + 6, x + w - 8, 7):
                s.rect(k, floor - 20, 1, 18, "#50281f")
            s.box(x + 7, floor - 31, 22, 6, "#80848c")
            s.rect(x + 9, floor - 31, 18, 3, "#b03420")
            for q in range(5):
                s.rect(x + 10 + q * 3, floor - 32 + q % 2, 3, 2, "#e8b8a0")
            s.box(x + 34, floor - 35, 15, 10, "#80848c")
            for q in range(4):
                s.line(x + 36 + q * 3, floor - 41, x + 37 + q * 3, floor - 33, "#c8a878")
                s.rect(x + 36 + q * 3, floor - 39, 3, 4, "#d0a868")
            for k in range(x + 12, x + w - 6, 20):
                s.oval(k, floor - 11, 6, 2, "#c04c38")
                s.rect(k - 1, floor - 9, 2, 9, "#4a4c54")
            for q, t in enumerate(("김밥", "라면")):
                if 56 + q * 0 < w - 26:
                    s.rect(x + w - 30, fy + 25 + q * 13, 27, 12, "#c8bc98")
                    s.text(x + w - 28, fy + 25 + q * 13, t, "#8a2c20")
        elif trade == "estate":  # 유리에 빽빽하게 붙은 매물 종이
            s.rect(x + 8, floor - 18, w - 24, 4, "#5a4a3c")
            s.rect(x + 12, floor - 14, 3, 14, "#443830")
            for j in range(3):
                for k in range(x + 3, x + w - 11, 12):
                    if r.random() < 0.86:
                        u = r.randint(-1, 1)
                        c = r.choice(["#c4bca4", "#b0a88c", "#c8b070", "#a8b0b0"])
                        s.poly([(k, fy + 25 + j * 15 + u), (k + 10, fy + 25 + j * 15 - u), (k + 10, fy + 37 + j * 15 - u), (k, fy + 37 + j * 15 + u)], c)
                        s.rect(k + 1, fy + 27 + j * 15, 7, 2, "#8a3028" if r.random() < 0.5 else "#34507a")
                        for q in range(3):
                            s.rect(k + 1, fy + 31 + j * 15 + q * 2, r.randint(4, 8), 1, "#6c6654")
        elif trade == "laundry":  # 두 줄로 쌓인 둥근 세탁기
            s.rect(x, fy + 22, w, 2, "#d0f0f0")
            for j in range(2):
                for k in range(x + 2, x + w - 20, 22):
                    y = fy + 26 + j * 23
                    s.box(k, y, 20, 22, "#8c979c")
                    s.rect(k + 2, y + 2, 10, 3, "#3a444a")
                    s.rect(k + 14, y + 2, 3, 3, r.choice(["#e05038", "#58c070", "#3a444a"]))
                    s.oval(k + 10, y + 13, 7, 7, "#c0c8cc")
                    s.oval(k + 10, y + 13, 5, 5, "#16242e")
                    s.line(k + 7, y + 11, k + 10, y + 8, "#58788a")
                    if r.random() < 0.3:  # 열린 문에서 빨래가 늘어졌다
                        c = r.choice(["#9a4a44", "#5c6c8c", "#b0a48c"])
                        s.poly([(k + 7, y + 14), (k + 14, y + 14), (k + 16, y + 25), (k + 9, y + 23)], c)
            self.glow.append((x + w / 2, 42, 58, 0.55, (0.7, 0.95, 1.0)))
        elif trade == "pcbang":  # 책상 위 깨진 모니터와 넘어진 의자
            s.rect(x, fy + 22, w, 2, "#48d8c0")
            for k in range(x, x + w, 24):
                s.rect(k, fy + 24, 1, 48, "#141a24")
            s.rect(x, floor - 21, w, 3, "#4a4e5a")
            s.rect(x, floor - 21, w, 1, "#747a88")
            for j, k in enumerate(range(x + 3, x + w - 14, 19)):
                state = ("lit", "broken", "lit", "tilt", "broken")[j % 5]
                y = floor - 36
                if state == "tilt":
                    s.poly([(k, y + 8), (k + 14, y + 2), (k + 17, y + 11), (k + 3, y + 16)], "#23262e")
                    s.poly([(k + 2, y + 8), (k + 13, y + 4), (k + 15, y + 10), (k + 4, y + 14)], "#0d1118")
                    continue
                s.rect(k + 6, y + 11, 4, 4, "#2c2f38")
                s.box(k, y, 16, 12, "#23262e")
                if state == "lit":
                    c = ("#3c78d8", "#38a880")[j // 2 % 2]
                    s.rect(k + 2, y + 2, 12, 8, shade(c, 0.7))
                    s.rect(k + 2, y + 2, 12, 2, shade(c, 1.5))
                    for q in range(3):
                        s.rect(k + 3, y + 5 + q * 2 - (q > 1), r.randint(3, 9), 1, "#d8f0ff")
                    self.glow.append((k + 8, 80 - 36, 30, 0.6, tuple(v / 200 for v in rgb(c))))
                else:
                    s.rect(k + 2, y + 2, 12, 8, "#0c1016")
                    for q in (-3, -1, 2, 4):
                        s.line(k + 7, y + 5, k + 7 + q * 1.4, y + (2 if q % 2 else 9), "#8aa4b8")
                s.rect(k + 1, floor - 23, 13, 2, "#7c808c")  # 자판
            for k in range(x + 5, x + w - 8, 19):  # 의자 등받이
                c = r.choice(["#8a2c30", "#2c4a8a", "#3a3c46"])
                s.box(k, floor - 18, 11, 13, "#1a1c24")
                s.rect(k + 2, floor - 17, 7, 11, c)
                s.rect(k + 4, floor - 17, 3, 11, "#14161c")
                s.rect(k + 5, floor - 5, 1, 4, "#4a4e58")
                s.rect(k + 1, floor - 1, 9, 1, "#4a4e58")
            s.line(x + 40, floor - 20, x + 43, floor - 7, "#101218")
            s.rect(x + 39, floor - 7, 9, 2, "#7c808c")
        elif trade == "arcade":  # 줄지어 선 오락기. 화면은 backdrop.gd 가 깜빡인다
            for k in range(0, w, 8):
                for q in range(2):
                    s.rect(x + k, floor - 6 + q * 3, 8, 3, "#3a2c4a" if (k // 8 + q) % 2 else "#1c1826")
            for j, k in enumerate(range(x + 3, x + w - 18, 21)):
                c = ("#b03448", "#2c5cb0", "#c08a2c", "#3a8a54", "#8a3ca0")[j % 5]
                s.poly([(k, fy + 26), (k + 18, fy + 26), (k + 18, floor), (k, floor)], shade(c, 0.55))
                s.rect(k, fy + 26, 2, 46, shade(c, 1.1))
                s.rect(k + 1, fy + 26, 17, 6, shade(c, 1.5))
                s.rect(k + 3, fy + 28, r.randint(8, 13), 2, "#fff0c0")
                s.rect(k + 2, fy + 33, 14, 13, "#0a0a12")
                if j == 2:
                    for q in (-5, -2, 3, 5):
                        s.line(k + 9, fy + 39, k + 9 + q, fy + (34 if q % 2 else 44), "#9cb4c8")
                else:
                    s.rect(k + 3, fy + 34, 12, 11, "#1c2c58")
                    self.screens.append([k + 3, fy + 34 - fy, 12, 11])
                    for q in range(4):
                        s.rect(k + 4 + r.randint(0, 8), fy + 35 + q * 2, 2, 2, r.choice(["#ffe060", "#60ff90", "#ff6080", "#60d0ff"]))
                s.poly([(k - 1, fy + 50), (k + 2, fy + 46), (k + 17, fy + 46), (k + 19, fy + 50)], shade(c, 0.9))
                s.rect(k + 4, fy + 43, 1, 5, "#c8c8d0")
                s.rect(k + 3, fy + 42, 3, 2, "#ff4848")
                for q in range(3):
                    s.rect(k + 9 + q * 3, fy + 48, 2, 1, ("#ffe060", "#60d0ff", "#60ff90")[q])
                s.rect(k + 5, fy + 55, 8, 9, "#14141c")
                s.rect(k + 8, fy + 57, 2, 1, "#ff9030")
            self.glow.append((x + w / 2, 42, 72, 0.7, (0.75, 0.5, 1.0)))
        elif trade == "billiard":  # 찢어진 당구대와 갓등, 부러진 큐대
            s.rect(x, fy + 22, w, 50, "#141a16")
            for k in range(4):  # 큐대 걸이
                s.rect(x + 5 + k * 4, fy + 28, 1, 30 - k % 2 * 7, "#a07c48")
                s.rect(x + 5 + k * 4, fy + 28, 1, 3, "#d8ccb0")
            s.rect(x + 3, fy + 40, 18, 2, "#5a3c28")
            s.rect(x + w - 26, fy + 27, 21, 11, "#2c2018")  # 점수판
            for k in range(6):
                s.rect(x + w - 24 + k * 3, fy + 30, 2, 2, "#c84838")
                s.rect(x + w - 24 + k * 3 + (k > 2) * 1, fy + 34, 2, 2, "#d8b048")
            m = x + w * 0.52
            for q in (-13, 13):
                s.rect(m + q, fy + 22, 1, 8, "#4a4e54")
                s.poly([(m + q - 8, fy + 36), (m + q - 4, fy + 30), (m + q + 4, fy + 30), (m + q + 8, fy + 36)], "#3a8a58")
                s.rect(m + q - 6, fy + 36, 13, 1, "#fff0b0" if q < 0 else "#4a4a40")
            self.glow.append((m - 13, 80 - 50, 44, 0.85, (1.0, 0.9, 0.6)))
            s.poly([(m - 34, floor - 14), (m - 26, floor - 25), (m + 30, floor - 25), (m + 38, floor - 14)], "#5c3622")
            s.poly([(m - 29, floor - 15), (m - 23, floor - 23), (m + 27, floor - 23), (m + 33, floor - 15)], "#2c7c50")
            s.poly([(m + 6, floor - 22), (m + 14, floor - 21), (m + 9, floor - 16), (m + 2, floor - 17)], "#1a3c2a")
            s.rect(m - 34, floor - 14, 73, 5, "#74462c")
            s.rect(m - 34, floor - 14, 73, 1, "#a06c44")
            for q in (-31, 30):
                s.rect(m + q, floor - 9, 5, 9, "#4a2c1c")
            for a, b, c in ((-20, 19, "#f0ece0"), (-14, 21, "#d83c30"), (-3, 18, "#e8b838"), (18, 20, "#d83c30"), (24, 17, "#f0ece0")):
                s.rect(m + a, floor - b, 2, 2, c)
            s.line(m - 24, floor - 1, m + 4, floor - 6, "#b08850")
            s.line(m + 9, floor - 4, m + 22, floor - 1, "#b08850")
        elif trade == "salon":  # 금 간 거울, 미용 의자, 머리 말리는 기계
            s.rect(x, fy + 22, w, 50, "#1e1a24")
            for j, k in enumerate(range(x + 4, x + w - 18, 26)):
                s.box(k, fy + 25, 20, 25, "#a08068")
                s.rect(k + 2, fy + 27, 16, 21, "#46606e")
                s.poly([(k + 3, fy + 47), (k + 13, fy + 27), (k + 17, fy + 27), (k + 7, fy + 47)], "#6c8c9c")
                if j % 2 == 0:
                    for q in ((-6, -8), (5, -9), (7, 3), (-3, 9), (-7, 4)):
                        s.line(k + 10, fy + 37, k + 10 + q[0], fy + 37 + q[1], "#0e141a")
                for q in range(4):
                    s.rect(k, fy + 27 + q * 6, 2, 2, "#ffe8a8" if r.random() < 0.6 else "#5a5040")
                    s.rect(k + 18, fy + 27 + q * 6, 2, 2, "#ffe8a8" if r.random() < 0.6 else "#5a5040")
                s.rect(k - 1, fy + 51, 22, 2, "#8c8078")
                for q in range(3):
                    s.rect(k + 2 + q * 5, fy + 47, 2, 4, r.choice(["#c84878", "#48a0b0", "#d8c060"]))
                s.box(k + 3, floor - 17, 13, 9, "#8a2c44")  # 의자
                s.rect(k + 5, floor - 23, 9, 8, "#a83c58")
                s.rect(k + 8, floor - 8, 3, 6, "#7c808a")
                s.rect(k + 4, floor - 2, 11, 2, "#9a9ea8")
                self.glow.append((k + 10, 80 - 38, 26, 0.45, (1.0, 0.85, 0.65)))
            s.rect(x + w - 13, fy + 34, 2, 37, "#7c808a")
            s.oval(x + w - 17, fy + 33, 7, 6, "#a8acb4")
            s.oval(x + w - 17, fy + 35, 5, 4, "#22242c")
        elif trade == "pharmacy":  # 약장과 계산대, 쏟아진 약
            s.rect(x, fy + 22, w, 50, "#26343a")
            for j in range(5):
                y = fy + 27 + j * 8
                for k in range(x + 2, x + w - 5, 5):
                    if r.random() < 0.7:
                        c = r.choice(["#d8dcd4", "#c8d4d8", "#58a070", "#c85848", "#5880b0", "#d8b858"])
                        s.rect(k, y, 4, 5, c)
                        s.rect(k, y + 2, 4, 1, shade(c, 0.6))
                s.rect(x, y + 5, w, 1, "#7c9490")
            s.rect(x + 8, floor - 14, 44, 14, "#c0ccc8")
            s.rect(x + 8, floor - 14, 44, 2, "#e8f0ec")
            s.rect(x + 28, floor - 9, 7, 3, "#3ca064")
            s.rect(x + 30, floor - 11, 3, 7, "#3ca064")
            for _ in range(26):
                s.rect(x + r.randint(54, w - 4), floor - r.randint(1, 4), r.choice([1, 2]), 1, r.choice(["#e8e8e0", "#e0605c", "#f0d060"]))
            s.poly([(x + 60, floor - 1), (x + 62, floor - 8), (x + 72, floor - 6), (x + 71, floor)], "#d8dcd4")
            self.glow.append((x + w / 2, 26, 54, 0.75, (0.75, 1.0, 0.88)))
        elif trade == "tools":  # 벽에 걸린 연장과 페인트 통
            s.rect(x, fy + 22, w, 50, "#3a2e22")
            for k in range(x + 4, x + w - 8, 11):
                n = r.randint(12, 22)
                s.rect(k + 2, fy + 26, 2, n, "#8a6a40")
                s.rect(k, fy + 26 + n, 6, r.choice([3, 5]), "#8c929c")
            for k in range(x + 4, x + w - 10, 13):
                c = r.choice(["#a04838", "#4878a0", "#c0a040", "#8c929c"])
                s.box(k, floor - 11, 10, 11, "#8c929c")
                s.rect(k + 1, floor - 8, 8, 5, c)
        else:  # 노래방: 지하로 내려가는 계단과 네온 테두리
            s.rect(x, fy + 22, w, 50, "#120b16")
            for j in range(7):
                s.rect(x + 10 + j * 3, floor - 8 + j * 1.2 - 5, w - 20 - j * 6, 2, shade("#5a3048", 1.0 - j * 0.12))
            for q, c in ((3, "#ff4c94"), (6, "#48c8e8")):
                s.rect(x + q, fy + 22 + q, w - q * 2, 1, c)
                s.rect(x + q, fy + 22 + q, 1, 50 - q, c)
                s.rect(x + w - q - 1, fy + 22 + q, 1, 50 - q, c)
            m = x + w // 2  # 마이크 모양 네온
            s.oval(m, fy + 38, 5, 5, "#ff80b4")
            s.oval(m, fy + 38, 3, 3, "#2a1020")
            s.poly([(m - 3, fy + 42), (m + 3, fy + 42), (m + 1, fy + 55), (m - 1, fy + 55)], "#ff80b4")
            for a, b in ((-15, 34), (13, 31)):
                s.rect(m + a, fy + b, 1, 9, "#ffd860")
                s.rect(m + a, fy + b, 4, 1, "#ffd860")
                s.oval(m + a - 1, fy + b + 9, 2, 1, "#ffd860")
            self.glow.append((x + w / 2, 40, 74, 0.75, (1.0, 0.35, 0.68)))

    def roof(self):
        r, s, w = self.r, self.s, self.w
        y = self.ROOF
        s.rect(-2, y - 4, w + 4, 5, shade(self.c, 1.1))
        s.rect(-2, y - 4, w + 4, 1, shade(self.c, 1.6))
        s.rect(-2, y + 1, w + 4, 2, shade(self.c, 0.4))
        x = r.randint(14, max(15, w - 50))
        q = self.look["roof"] if self.look else self.i % 4
        if q == 0:  # 노란 물탱크
            for k in (2, 12, 23):
                s.rect(x + k, y - 12, 2, 9, "#3a3c44")
            s.box(x, y - 32, 28, 21, "#8a7434")
            s.rect(x + 3, y - 32, 4, 21, "#b09a4c")
            s.poly([(x, y - 32), (x + 5, y - 37), (x + 23, y - 37), (x + 28, y - 32)], "#9a8440")
            for k in range(4):
                s.rect(x + r.randint(1, 25), y - r.randint(14, 24), 1, r.randint(3, 8), "#5a4424")
        elif q == 1:  # 뼈대만 남은 광고판
            for k in range(0, 61, 20):
                s.line(x - 6 + k, y - 4, x - 6 + k, y - 40, "#33353f", 2)
            for k in (-40, -28, -16):
                s.line(x - 6, y + k, x + 54, y + k, "#33353f")
            for k in range(0, 60, 20):
                s.line(x - 6 + k, y - 4, x + 14 + k, y - 28, "#2a2c35")
            s.poly([(x + 14, y - 40), (x + 48, y - 40), (x + 44, y - 24), (x + 36, y - 27), (x + 30, y - 16), (x + 16, y - 20)], "#7c7468")
            s.poly([(x + 20, y - 38), (x + 32, y - 38), (x + 28, y - 22)], "#7a3a34")
        elif q == 2:  # 안테나와 환기구
            s.line(x + 8, y - 4, x + 10, y - 40, "#3c3e48")
            for k in range(4):
                s.line(x + 3 - k, y - 36 + k * 6, x + 16 + k, y - 38 + k * 6, "#3c3e48")
            s.box(x + 24, y - 16, 18, 12, "#5a5e66")
            for k in range(3):
                s.rect(x + 26, y - 13 + k * 3, 14, 1, "#2a2c34")
        elif q == 4:  # 살아남은 사람들이 치고 떠난 천막
            x = 16
            s.poly([(x, y - 4), (x + 21, y - 27), (x + 44, y - 4)], "#5a6248")
            s.poly([(x + 21, y - 27), (x + 44, y - 4), (x + 50, y - 7), (x + 28, y - 28)], "#3e4634")
            s.poly([(x + 14, y - 4), (x + 21, y - 21), (x + 27, y - 4)], "#14161a")
            s.line(x + 21, y - 27, x, y - 4, "#8a9270")
            s.line(x + 60, y - 4, x + 60, y - 34, "#5a5e66", 2)  # 구조를 청하는 깃발
            s.poly([(x + 61, y - 34), (x + 80, y - 31), (x + 76, y - 25), (x + 81, y - 19), (x + 61, y - 21)], "#a83c30")
        elif q == 5:  # 한쪽 다리가 꺾인 커다란 십자 간판
            for k in (6, 34):
                s.line(x + k, y - 3, x + k + 4, y - 14, "#33353f", 2)
            for a, b, u, v in ((8, 26, 30, 12), (17, 17, 12, 30)):
                s.rect(x + a - 1, y - b - 17, u + 2, v + 2, "#101a16")
            for a, b, u, v in ((8, 26, 30, 12), (17, 17, 12, 30)):
                s.rect(x + a, y - b - 16, u, v, "#3c7c58")
                s.rect(x + a, y - b - 16, u, 1, "#6cb488")
            s.d.polygon([(a + s.off, b) for a, b in ((x + 28, y - 42), (x + 39, y - 42), (x + 39, y - 33), (x + 33, y - 36))], fill=(0, 0, 0, 0))
            s.crack(x + 20, y - 30, 12, "#16301f", 1.0)
        elif q == 6:  # 기운 별 간판. 전구가 몇 개 남았다
            x = 30
            for k in (0, 74):
                s.line(x + k, y - 4, x + k + 3, y - 30, "#33353f", 2)
            s.poly([(x - 6, y - 36), (x + 84, y - 28), (x + 82, y - 10), (x - 7, y - 17)], "#4a2c6a")
            s.poly([(x - 4, y - 34), (x + 82, y - 26), (x + 80, y - 12), (x - 5, y - 19)], "#6a3a9a")
            for k in range(0, 84, 7):
                on = r.random() < 0.55
                s.rect(x - 4 + k, y - 36 + k * 0.09, 2, 2, "#ffd870" if on else "#3c3444")
                s.rect(x - 5 + k, y - 18 + k * 0.09, 2, 2, "#ffd870" if on else "#3c3444")
            for k in range(3):
                cx, cy = x + 14 + k * 26, y - 25 + k * 2
                pts = [(cx + math.cos(a * math.pi / 5 - math.pi / 2) * (7 if a % 2 == 0 else 3), cy + math.sin(a * math.pi / 5 - math.pi / 2) * (7 if a % 2 == 0 else 3)) for a in range(10)]
                s.poly(pts, "#ffd060" if k != 1 else "#5a4a50")
        else:  # 옥탑방과 빨랫줄
            s.box(x, y - 28, 34, 25, shade(self.c, 0.85))
            s.rect(x + 5, y - 22, 9, 18, "#0c0e14")
            s.rect(x + 20, y - 21, 9, 8, "#1a2230")
            s.line(x + 34, y - 22, x + 58, y - 18, "#2a2a32")
            for k, cc in ((38, "#8a7a6a"), (46, "#5a4a5a")):
                s.poly([(x + k, y - 21), (x + k + 6, y - 20), (x + k + 5, y - 9), (x + k + 1, y - 11)], cc)
        for k in range(0, w, 11):  # 난간
            if r.random() < 0.7:
                s.rect(k, y - 11, 1, 8, "#2e303a")
                s.line(k, y - 11, k + 11, y - 11 + r.choice([0, 0, 2]), "#2e303a")

    def break_top(self):
        """윗모서리가 부서져 나간다"""
        r, s, w = self.r, self.s, self.w
        n = r.choice([0, 1, 1, 2])
        for k in range(n):
            left = (r.random() < 0.5) if n == 1 else k == 0
            deep, wide = r.randint(18, 62), r.randint(24, max(25, int(w * 0.5)))
            pts, x = [], 0
            while x < wide:
                pts.append((x, self.ROOF + deep * (1 - x / wide) ** 1.3 + r.uniform(-4, 4)))
                x += r.randint(3, 8)
            line = pts + [(wide, self.ROOF - 5)]
            flip = (lambda p: p) if left else (lambda p: (w - 1 - p[0], p[1]))
            line = [flip(p) for p in line]
            edge = -Block.SIDE if left else w + Block.SIDE
            s.d.polygon([(a + s.off, b) for a, b in [(edge, -2)] + [(edge, line[0][1])] + line + [(line[-1][0], -2)]], fill=(0, 0, 0, 0))
            for (a, b), (c, e) in zip(line, line[1:]):
                s.line(a, b, c, e, shade(self.c, 1.55))
                s.line(a, b + 1, c, e + 1, shade("#6a4438", 0.9), 2)
                if r.random() < 0.5:
                    t = r.randint(5, 15)
                    s.line(a, b, a + (-1 if left else 1) * r.randint(1, 7), b - t, "#6a4434")
            for f in range(self.floors + 1):  # 드러난 층바닥
                y = self.y(74 + f * 36)
                if self.ROOF < y < self.ROOF + deep:
                    a = wide * (1 - ((y - self.ROOF) / deep) ** (1 / 1.3))
                    x0 = a - 11 if left else w - 1 - a
                    s.rect(x0, y - 3, 12, 4, "#5c5650")
                    s.rect(x0, y - 3, 12, 1, "#8a8278")

    def shade_side(self):
        """오른쪽으로 갈수록 어둡게, 왼쪽 모서리는 밝게"""
        a = np.array(self.s.im).astype(float)
        x = np.arange(a.shape[1]) - self.s.off
        k = np.interp(x, [-20, 0, 2, 4, self.w * 0.6, self.w - 4, self.w], [1, 1.25, 1.25, 1.04, 1.0, 0.72, 0.6])
        k[x > self.w + 1] = 1
        a[..., :3] *= k[None, :, None]
        self.s.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


# --- 먼 곳 ------------------------------------------------------------

def sky():
    w = 900
    xx, yy = grid(w, H)
    t = np.clip((yy - UP) / 230, 0, 1)[..., None]
    a = np.array(rgb("#070912"), float) * (1 - t) + np.array(rgb("#3a2a38"), float) * t
    a = a + np.array(rgb("#7a3c20"), float) * np.clip((yy - 130) / 130, 0, 1)[..., None] ** 2 * (0.35 + 0.5 * blotch(xx, yy * 0 + 3, 130, 9))[..., None]
    d = np.hypot(xx - 430, yy - 84)
    a += np.array([92, 96, 118.0]) * np.clip(1 - d / 150, 0, 1)[..., None] ** 2.2
    cloud = blotch(xx + yy * 0.4, yy * 3.4, 92, 1) * 0.55 + blotch(xx, yy * 3, 38, 2) * 0.3 + blotch(xx, yy * 2.4, 13, 3) * 0.15
    m = np.clip((cloud - 0.47) * 3.4, 0, 1)[..., None]
    lit = np.clip(1 - d / 210, 0, 1)[..., None]
    moon = d < 19
    crater = blotch(xx, yy, 7, 4)
    a[moon] = (np.array([206, 200, 180.0]) * (0.78 + 0.3 * crater + 0.14 * (1 - np.hypot(xx - 424, yy - 78) / 26))[..., None])[moon]
    a = a * (1 - m * 0.86) + (np.array([17, 18, 29.0]) + np.array([64, 66, 84.0]) * lit * (0.35 + cloud[..., None])) * m * 0.86
    rim = np.clip(cloud - np.roll(cloud, 3, 0), 0, 1)[..., None] * 9
    a += np.array([70, 72, 90.0]) * rim * lit * m
    a = steps(a / 255, 40) * 255
    store(np.dstack([a, np.full((H, w), 255.0)]), "city_sky.png")


def ruins(w, base, lo, hi, c, lit, seed, haze, name, detail):
    """안개 낀 폐허. 무너진 층, 드러난 철골, 기운 건물"""
    r = random.Random(seed)
    out = Image.new("RGBA", (w, H))
    x = -40
    k = 0
    while x < w:
        bw, bh = r.randint(46, 100), r.randint(lo, hi)
        pad = 40
        s = Scene(bw + pad * 2, bh + 80, off=pad, seed=r.randint(0, 9999))
        col = shade(c, r.uniform(0.78, 1.22))
        top = 60
        style = k % 5
        s.rect(0, top, bw, bh + 20, col)
        s.rect(0, top, 2, bh, shade(col, 1.45))
        s.rect(bw * 0.72, top, bw * 0.28 + 1, bh + 20, shade(col, 0.76))
        s.rect(0, top, bw, 1, shade(col, 1.6))
        gx, gy, ww, wh = r.choice([(8, 9, 4, 5), (6, 8, 3, 4), (11, 10, 7, 5), (7, 13, 3, 9)])
        for yy in range(top + 6, top + bh, gy):
            for xx in range(5, bw - 6, gx):
                q = r.random()
                if q < lit:
                    s.rect(xx, yy, ww, wh, r.choice(["#c8944c", "#a87038", "#8aa0b8"]))
                elif q < 0.9:
                    s.rect(xx, yy, ww, wh, shade(col, 0.55 if q < 0.6 else 0.75))
                    if detail and q < 0.3:
                        s.rect(xx, yy, ww, 1, shade(col, 0.35))
        if detail:
            for yy in range(top + 6 + wh + 1, top + bh, gy * 2):
                s.rect(0, yy, bw, 1, shade(col, 1.18))
        # 무너진 꼭대기
        pts, u = [], 0
        slope = r.uniform(-0.7, 0.7) * (style != 4)
        while u <= bw:
            pts.append((u, top + max(0, r.uniform(0, 12) + (u if slope > 0 else bw - u) * abs(slope))))
            u += r.randint(3, 9)
        s.d.polygon([(a + pad, b) for a, b in [(-2, 0)] + pts + [(bw + 2, pts[-1][1]), (bw + 2, 0)]], fill=(0, 0, 0, 0))
        for (a, b), (e, f) in zip(pts, pts[1:]):
            s.line(a, b, e, f, shade(col, 1.5))
            if r.random() < 0.45:  # 철골
                s.line(a, b, a + r.randint(-3, 3), b - r.randint(6, 22), shade(col, 0.9))
                if r.random() < 0.4:
                    s.line(a, b - 9, a + r.randint(6, 13), b - r.randint(6, 12), shade(col, 0.9))
        for _ in range(r.randint(1, 3)):  # 뚫린 자리
            hx, hy = r.randint(8, bw - 8), top + r.randint(20, bh - 20)
            s.poly(blob(r, hx, hy, r.randint(7, 15), r.randint(6, 16)), shade(col, 0.42))
            for q in range(3):
                s.line(hx - 9, hy - 8 + q * 8, hx + r.randint(2, 9), hy - 8 + q * 8, shade(col, 1.0))
        im = s.im
        if style == 2:  # 옆으로 기운 건물
            im = im.rotate(r.choice([-9, 7, 11]), Image.NEAREST, center=(pad + bw / 2, bh + 60))
        out.alpha_composite(im, (max(0, int(x)), max(0, base - bh - 60))) if x >= 0 else out.alpha_composite(im.crop((int(-x), 0, *im.size)), (0, max(0, base - bh - 60)))
        x += bw + r.choice([-8, 0, 5, 16, 26])
        k += 1
    a = np.array(out).astype(float)
    xx, yy = grid(w, H)
    a[..., :3] *= (0.92 + 0.16 * noise(xx, yy, seed))[..., None] * (1 - 0.25 * np.clip(blotch(xx, yy, 18, seed) * 1.6 - 0.7, 0, 1))[..., None]
    z = np.clip((yy - haze[1]) / haze[2], 0, 1)[..., None] * haze[3]  # 아래로 갈수록 안개에 잠긴다
    a[..., :3] = a[..., :3] * (1 - z) + np.array(rgb(haze[0]), float) * z
    a[..., :3] = steps(a[..., :3] / 255, 48) * 255
    a[base + 12:] = np.where(np.arange(H)[base + 12:, None, None] > 0, np.concatenate([np.array(rgb(haze[0]), float) * 0.9, [255]])[None, None], 0)
    store(a, name)


# --- 거리 -------------------------------------------------------------

def rubble(s, x, w, h, c, look=0):
    """건물이 통째로 무너진 자리"""
    r = s.r
    for _ in range(190):
        q = r.random()
        a = x + q * w
        top = math.sin(q * math.pi) ** 0.8 * h * (0.75 + 0.25 * math.sin(q * 17))
        b = GY - r.random() ** 0.7 * top
        n = r.randint(3, 12)
        cc = shade(r.choice([c, "#5a4a44", "#4a4a50"]), r.uniform(0.5, 1.1) * (0.7 + 0.4 * (GY - b) / h))
        pts = [(a - n, b + r.randint(1, 4)), (a - n * 0.3, b - n * 0.6), (a + n, b - r.randint(0, 4)), (a + n * 0.6, b + n * 0.6)]
        s.poly(pts, cc)
        s.line(*pts[0], *pts[1], shade(cc, 1.4))
        s.line(*pts[1], *pts[2], shade(cc, 1.4))
    for _ in range(9):
        a = x + r.uniform(0.15, 0.85) * w
        b = GY - math.sin((a - x) / w * math.pi) * h * 0.8
        s.line(a, b, a + r.randint(-9, 9), b - r.randint(8, 24), "#70483a", r.choice([1, 1, 2]))
    if look == 1:  # 혼자 남은 계단
        for k in range(6):
            s.rect(x + 44 + k * 11, GY - 26 - k * 11, 12, 4, "#6a6460")
            s.rect(x + 44 + k * 11, GY - 26 - k * 11, 12, 1, "#9a928c")
            s.rect(x + 53 + k * 11, GY - 36 - k * 11, 3, 13, "#4e4a48")
        s.line(x + 40, GY - 42, x + 100, GY - 102, "#70483a", 1)
        return
    if look == 2:  # 뼈대만 선 벽과 기운 철탑
        s.poly([(x + 92, GY), (x + 92, GY - 74), (x + 104, GY - 88), (x + 112, GY - 70), (x + 124, GY - 78), (x + 124, GY)], shade(c, 0.8))
        s.rect(x + 100, GY - 62, 14, 18, "#1a1820")
        for k in range(8):
            s.line(x + 18 + k * 5, GY - 20 - k * 12, x + 30 + k * 5, GY - 20 - k * 12, "#4a3a34")
            s.line(x + 18 + k * 5, GY - 20 - k * 12, x + 35 + k * 5, GY - 32 - k * 12, "#5a4438")
        s.line(x + 12, GY - 8, x + 56, GY - 114, "#6a5040", 2)
        s.line(x + 26, GY - 8, x + 68, GY - 114, "#4a3a34", 2)
        return
    a = x + w * 0.42  # 비스듬히 박힌 기둥
    s.poly([(a, GY - h * 0.5), (a + 9, GY - h * 0.55), (a + 38, GY - h - 26), (a + 29, GY - h - 28)], shade(c, 0.9))
    s.line(a, GY - h * 0.5, a + 29, GY - h - 28, shade(c, 1.4))


def truck(s, x, y):
    """뒷문이 열린 채 버려진 이삿짐 트럭"""
    c, r = "#6e7468", s.r
    s.box(x, y - 58, 86, 48, c)
    s.rect(x + 1, y - 57, 84, 2, shade(c, 1.35))
    for k in range(8, 84, 9):
        s.rect(x + k, y - 55, 1, 44, shade(c, 0.82))
    s.rect(x + 1, y - 26, 84, 6, "#8a4a34")
    s.text(x + 26, y - 48, "이삿짐", "#3a3e3a")
    s.poly([(x - 14, y - 55), (x, y - 58), (x, y - 11), (x - 14, y - 6)], shade(c, 0.7))
    s.line(x - 14, y - 55, x - 14, y - 6, shade(c, 1.2))
    s.poly([(x + 88, y - 10), (x + 88, y - 42), (x + 112, y - 42), (x + 121, y - 26), (x + 124, y - 24), (x + 124, y - 10)], "#4c6a80")
    s.line(x + 88, y - 42, x + 112, y - 42, "#7c9cb4")
    s.poly([(x + 98, y - 26), (x + 98, y - 39), (x + 110, y - 39), (x + 117, y - 26)], "#10141c")
    for q in ((-6, -5), (5, -6), (6, 4), (-4, 5)):
        s.line(x + 106, y - 32, x + 106 + q[0], y - 32 + q[1], "#8ca4b4")
    s.rect(x + 120, y - 19, 4, 5, "#c8c4a4")
    s.rect(x, y - 11, 124, 4, "#22242a")
    for wx in (20, 104):
        s.oval(x + wx, y - 8, 10, 10, "#1c1e24")
        s.oval(x + wx, y - 8, 9, 8, "#0c0c11")
        s.oval(x + wx, y - 8, 4, 4, "#565a64")
    for _ in range(34):
        s.rect(x + r.randint(2, 82), y - r.randint(12, 54), r.randint(1, 5), r.randint(1, 3), "#5a3524" if r.random() < 0.6 else shade(c, 0.6))
    s.splat(x + 62, y - 34, 9, "#5a1418")
    for bx, by, c in ((-34, 0, "#8a6a44"), (-24, 2, "#74583a"), (-30, -11, "#947450")):  # 쏟아진 상자
        s.box(x + bx, y + by - 12, 14, 11, c)
        s.rect(x + bx + 6, y + by - 12, 2, 11, shade(c, 1.35))


def flipped(s, x, y):
    """뒤집혀 다 타 버린 차"""
    t = Scene(150, 70, off=8, seed=5)
    car(t, 0, 54, "#3c4660", True)
    im = t.im.crop((0, 0, 150, 60)).transpose(Image.FLIP_TOP_BOTTOM).rotate(-4, Image.NEAREST)
    s.im.alpha_composite(im, (int(x) + s.off - 8, int(y) - 52))
    s.d = ImageDraw.Draw(s.im)
    s.d.fontmode = "1"


def scooter(s, x, y):
    """쓰러진 배달 오토바이"""
    for wx in (4, 40):
        s.oval(x + wx, y - 5, 7, 6, "#0c0c11")
        s.oval(x + wx, y - 5, 4, 3, "#5a5e68")
    s.poly([(x + 6, y - 6), (x + 14, y - 14), (x + 28, y - 13), (x + 40, y - 8), (x + 36, y - 3), (x + 10, y - 3)], "#a03830")
    s.line(x + 14, y - 14, x + 28, y - 13, "#d06a58")
    s.rect(x + 16, y - 16, 12, 3, "#1c1c24")
    s.line(x + 38, y - 9, x + 46, y - 17, "#8a8e98", 2)
    s.line(x + 43, y - 19, x + 49, y - 15, "#2a2c34", 2)
    s.box(x - 12, y - 17, 17, 15, "#c0a048")
    s.rect(x - 11, y - 16, 15, 2, "#e8cc74")


def claw(s, x, y):
    """인형 뽑기 기계. 유리가 나가고 인형이 쏟아졌다"""
    s.box(x, y - 46, 24, 46, "#b0486c")
    s.rect(x + 2, y - 45, 20, 5, "#f0a0c0")
    s.rect(x + 2, y - 39, 20, 21, "#182434")
    s.line(x + 11, y - 39, x + 11, y - 32, "#c8ccd4")
    s.line(x + 11, y - 32, x + 8, y - 28, "#c8ccd4")
    s.line(x + 11, y - 32, x + 14, y - 28, "#c8ccd4")
    for a, b, c in ((3, 23, "#d8a860"), (9, 22, "#e87890"), (15, 23, "#70b0d8"), (6, 26, "#a0d080")):
        s.oval(x + a + 2, y - b, 3, 3, c)
        s.rect(x + a + 1, y - b - 1, 1, 1, "#14141c")
    s.poly([(x + 2, y - 39), (x + 8, y - 39), (x + 3, y - 29)], "#6c8ca0")
    s.rect(x + 4, y - 14, 9, 8, "#1a1420")
    s.rect(x + 16, y - 15, 2, 3, "#ff4848")
    for a, c in ((-9, "#e87890"), (28, "#d8a860")):
        s.oval(x + a, y - 2, 4, 3, c)
        s.oval(x + a + 3, y - 5, 2, 2, c)


def lamp(s, x, broken):
    c = "#33353f"
    s.rect(x - 2, GY - 128, 4, 128, c)
    s.rect(x - 2, GY - 128, 1, 128, shade(c, 1.7))
    s.box(x - 5, GY - 12, 10, 14, c)
    s.box(x - 7, GY - 74, 5, 16, "#5a4a34")
    if broken:  # 꺾여서 매달린 등
        s.line(x, GY - 128, x + 12, GY - 122, c, 3)
        s.line(x + 12, GY - 122, x + 17, GY - 104, "#17171d")
        s.poly([(x + 13, GY - 105), (x + 21, GY - 102), (x + 16, GY - 88), (x + 9, GY - 91)], "#44464f")
        return
    s.line(x, GY - 128, x + 8, GY - 133, c, 3)
    s.line(x + 8, GY - 133, x + 26, GY - 131, c, 3)
    s.box(x + 14, GY - 132, 18, 5, "#4c4e5a")
    s.rect(x + 16, GY - 127, 14, 2, "#fff0c0")


def pole(s, x, lean):
    """전봇대. 조금씩 다르게 기운다"""
    top = 26
    c = "#3a3634"
    s.poly([(x - 3, GY), (x + 3, GY), (x + 2 + lean, top), (x - 2 + lean, top)], c)
    s.line(x - 3, GY, x - 2 + lean, top, shade(c, 1.6))
    for k, y in ((22, top + 9), (15, top + 20)):
        s.line(x + lean - k, y + lean * 0.1, x + lean + k, y - lean * 0.1, "#2c2826", 3)
        for q in (-k, -k // 2, k // 2, k):
            s.rect(x + lean + q - 1, y - 5, 3, 4, "#8a8478")
    s.box(x + lean * 0.7 + 3, top + 34, 12, 20, "#5a5e64")
    s.rect(x + lean * 0.7 + 5, top + 38, 2, 12, "#7c8088")
    for k in range(3):
        s.line(x + lean * 0.7 + 9, top + 34, x + lean + 8 + k * 5, top + 20, "#15151b")
    return x + lean, top


def ground(lit, glow):
    """젖은 아스팔트. 위쪽 거리가 웅덩이에 흐릿하게 비친다"""
    w = WORLD + OFF * 2
    n = H - GY
    xx, yy = grid(w, n)
    r = random.Random(77)
    a = np.zeros((n, w, 3))
    walk = yy < 19
    stone = 0.86 + 0.2 * noise((xx + (yy // 10) * 9) // 20, yy // 10, 5)
    a[walk] = (np.array(rgb("#46454d"), float) * stone[..., None])[walk]
    seam = walk & ((yy == 9) | ((xx + yy // 2 + (yy // 10) * 9) % 20 == 0))
    a[seam] *= 0.62
    grit = 0.88 + 0.2 * noise(xx, yy, 6) + 0.1 * noise(xx // 3, yy // 2, 7)
    a[~walk] = (np.array(rgb("#2a2b33"), float) * grit[..., None])[~walk]
    a[yy == 0] = rgb("#6a6872")
    a[(yy >= 17) & (yy < 20)] = rgb("#6e6c74")
    a[(yy >= 17) & (yy < 20) & (xx % 60 == 0)] = rgb("#38363e")
    a[(yy >= 20) & (yy < 24)] = rgb("#17171e")
    patch = blotch(xx, yy * 2.6, 60, 8)
    a[~walk & (patch > 0.68)] *= 0.8  # 덧댄 아스팔트
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    s = Scene(w, n, off=OFF, seed=78)
    s.im = im.convert("RGBA")
    s.d = ImageDraw.Draw(s.im)
    for k in range(-OFF, WORLD + OFF, 84):  # 지워진 차선
        for q in range(0, 40, 2):
            if r.random() < 0.72:
                s.rect(k + q, 62, 2, 3, shade("#8a8268", r.uniform(0.55, 0.8)))
    for x0 in (1010,):  # 건널목
        for k in range(7):
            x = x0 + k * 21
            for q in range(26, 104, 2):
                if r.random() < 0.72:
                    s.rect(x - (q - 26) * 0.32, q, 11, 2, shade("#8c8878", r.uniform(0.5, 0.68)))
    for _ in range(46):  # 가지 치는 금
        x, y = r.randint(0, WORLD), r.randint(26, 100)
        for _ in range(r.randint(1, 3)):
            s.crack(x, y, r.randint(6, 15), "#121218", 0.6)
        s.crack(x + 1, y + 1, 5, "#3a3b45", 0.6)
    for x, y in ((250, 78), (880, 48), (1390, 84), (1790, 52)):  # 꺼진 자리
        s.poly(blob(r, x, y, 25, 8), "#15151b")
        s.poly(blob(r, x + 1, y + 2, 20, 5), "#1f1a1b")
        for k in range(12):
            a0 = r.uniform(0, math.tau)
            s.poly([(x + math.cos(a0) * 24, y + math.sin(a0) * 8), (x + math.cos(a0) * 24 + 5, y + math.sin(a0) * 8 - 2), (x + math.cos(a0) * 24 + 4, y + math.sin(a0) * 8 + 2)], "#4a4b54")
    for x in (420, 1240, 1700):  # 맨홀
        s.oval(x, 42, 17, 5, "#141419")
        s.oval(x, 41, 15, 4, "#44454e")
        for q in range(-11, 12, 4):
            s.rect(x + q, 40, 2, 1, "#24252c")
            s.rect(x + q + 2, 42, 2, 1, "#24252c")
    for x in range(180, WORLD, 370):  # 배수구
        s.rect(x, 20, 24, 4, "#0a0a0e")
        for q in range(0, 24, 3):
            s.rect(x + q, 20, 1, 4, "#4c4d57")
    for _ in range(420):
        s.rect(r.randint(-60, WORLD + 60), r.randint(2, 106), r.choice([1, 1, 2, 3]), 1, r.choice(["#4e4e58", "#5e5e66", "#16161c", "#6a604c"]))
    for _ in range(36):  # 신문지, 나뭇잎, 유리
        x, y = r.randint(40, WORLD), r.randint(6, 104)
        if r.random() < 0.4:
            s.poly([(x, y), (x + 9, y - 1), (x + 11, y + 4), (x + 2, y + 5)], "#6e6a5e")
            s.rect(x + 3, y + 1, 5, 1, "#4a463e")
        else:
            for k in range(5):
                s.rect(x + r.randint(-6, 6), y + r.randint(-2, 2), 1, 1, "#8aa0b0")
    for _ in range(26):
        s.splat(r.randint(60, WORLD), r.randint(8, 102), r.randint(5, 13), "#3c1016", False)
    for x in (560, 1480):  # 끌린 핏자국
        for k in range(70):
            s.rect(x + k * 1.6, 70 + math.sin(k * 0.09) * 9 + r.uniform(-1, 1), 3, r.choice([1, 2]), shade("#40121a", r.uniform(0.7, 1.1)))
    a = np.array(s.im)[..., :3].astype(float)
    # 비친 모습
    src = np.clip(GY - 1 - (yy * 1.75).astype(int), 0, GY - 1)
    mirror = lit[src, xx]
    sm = Image.fromarray(np.clip(mirror, 0, 255).astype(np.uint8)).resize((w // 2, n // 6), Image.BILINEAR).resize((w, n), Image.BILINEAR)
    mirror = np.array(sm).astype(float)
    shift = ((noise(yy, yy * 0, 12) - 0.5) * 5).astype(int)
    mirror = mirror[yy, np.clip(xx + shift, 0, w - 1)]
    wet = np.clip((blotch(xx, yy * 3.4, 74, 13) * 0.7 + blotch(xx, yy * 3, 24, 14) * 0.3 - 0.5) * 7, 0, 1) * (yy > 24)
    puddle = wet > 0.75
    k = (0.16 * (yy > 24) + 0.62 * wet)[..., None]
    light = glow[GY:]
    a = a * light * (1 - 0.45 * wet[..., None]) + mirror * k
    rim = puddle & ~np.roll(puddle, 1, 0)
    a[rim] = a[rim] * 1.12 + 5
    return a


def street():
    w = WORLD + OFF * 2
    s = Scene(w, off=OFF, seed=21)
    r = s.r
    lights = []
    x, i, n = 26, 0, 0
    while x < WORLD + 90:
        if i % 5 == 3:  # 무너진 건물 사이로 도시가 보인다
            bw = 118
            rubble(s, x - 14, bw + 28, r.randint(34, 52), r.choice(["#5a5048", "#565860"]), i // 5)
            x += bw
            i += 1
            continue
        x += 14 if n == 6 else 0  # 앞 가게의 세로 간판이 가리지 않게
        bw = r.randint(120, 176)
        h = r.choice([112, 148, 148, 184, 184])
        b = Block(r, bw, min(h, 190), i, x, n)
        n += 1
        im = b.build()
        bw = b.w
        for q in b.screens:
            print("오락기", [int(x) + q[0], GY - UP - 80 + q[1], q[2], q[3]])  # backdrop.gd 의 GAMES
        s.im.alpha_composite(im, (max(0, int(x) + OFF - Block.SIDE), GY - b.h - Block.ROOF + 0)) if GY - b.h - Block.ROOF >= 0 else s.im.alpha_composite(im.crop((0, b.h + Block.ROOF - GY, *im.size)), (int(x) + OFF - Block.SIDE, 0))
        if b.store[3]:
            print("간판", [int(x) + 3, 210 - 80, bw - 6, 19])  # backdrop.gd 의 SIGNS
        for gx, gy, rr, p, col in b.glow:
            lights.append((x + gx, GY - gy, rr, p, col))
        x += bw + r.choice([0, 2, 7])
        i += 1
    s.d = ImageDraw.Draw(s.im)
    s.d.fontmode = "1"
    tops = [pole(s, x, k) for x, k in POLES]
    for (ax, ay), (bx, by) in zip(tops, tops[1:]):
        for k, sag in ((-20, 22), (-8, 34), (10, 27), (19, 41)):
            pts = [(ax + k + (bx - ax) * t / 32, ay + 5 + math.sin(t / 32 * math.pi) * sag) for t in range(33)]
            if k == 10:  # 끊어져 늘어진 줄
                pts = pts[:13] + [(pts[12][0] + 3, pts[12][1] + 22), (pts[12][0] + 1, pts[12][1] + 52)]
            for p, q in zip(pts, pts[1:]):
                s.line(*p, *q, "#121218")
    for cx, c, burnt in ((330, "#5a6470", 0), (FIRE_X - 60, "#6a3a34", 1)):
        car(s, cx, GY + 6, c, burnt)
    truck(s, 1220, GY + 7)
    flipped(s, 1926, GY + 6)
    claw(s, 1482, GY + 3)
    scooter(s, 1662, GY + 7)
    for bx in (560, 965):
        barrel(s, bx, GY + 4, r.choice(["#6a3a28", "#3c5a50", "#5a5a30"]))
        barrel(s, bx + 19, GY + 7, r.choice(["#6a3a28", "#3c5a50", "#5a5a30"]))
    for bx in (236, 620, 1030, 1526, 1782):
        bags(s, bx, GY + 6, r.randint(2, 5))
    for x in (505,):  # 넘어진 표지판
        s.line(x, GY + 5, x + 40, GY - 14, "#6a6e78", 3)
        s.poly([(x + 36, GY - 24), (x + 50, GY - 20), (x + 48, GY - 5), (x + 33, GY - 9)], "#a03028")
        s.poly([(x + 39, GY - 17), (x + 46, GY - 15), (x + 45, GY - 12), (x + 38, GY - 14)], "#d8d0c0")
    sandbags(s, 44, GY + 6, 3, 4)
    for j, x in enumerate(LAMPS):
        broken = j in (2, 5)
        lamp(s, x, broken)
        if not broken:
            lights.append((x + 23, GY - 118, 150, 0.95, (1.0, 0.8, 0.5)))
            lights.append((x + 23, GY + 30, 120, 0.7, (1.0, 0.8, 0.5)))
    lights.append((FIRE_X, GY - 20, 170, 1.0, (1.0, 0.5, 0.18)))
    lights.append((FIRE_X, GY + 26, 130, 0.7, (1.0, 0.48, 0.18)))
    # 빛
    xx, yy = grid(w, H)
    glow = np.zeros((H, w, 3)) + np.array([0.46, 0.5, 0.62])
    for lx, ly, rr, p, col in lights:
        x0, x1 = max(0, int(lx + OFF - rr)), min(w, int(lx + OFF + rr))
        if x1 <= x0:
            continue
        d = np.hypot(xx[:, x0:x1] - lx - OFF, (yy[:, x0:x1] - ly) * 0.85) / rr
        glow[:, x0:x1] += (p * np.clip(1 - d, 0, 1) ** 1.5)[..., None] * np.array(col)
    glow = steps(np.clip(glow, 0, 1.75), 14)
    a = np.array(s.im).astype(float)
    a[..., :3] *= glow * (0.95 + 0.1 * noise(xx, yy, 3))[..., None]
    base = np.clip(a[..., :3], 0, 255) * (a[..., 3:] / 255) + np.array(rgb("#2c2632"), float) * (1 - a[..., 3:] / 255)
    floor = ground(base, glow)
    over = a[GY:].copy()  # 바닥 위로 걸친 차, 자루
    m = over[..., 3:] / 255
    # 물건 밑 그림자
    sh = np.array(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(float)[..., None] / 255
    a[GY:, :, :3] = np.clip(floor, 0, 255) * (1 - 0.55 * sh) * (1 - m) + over[..., :3] * m
    a[GY:, :, 3] = 255
    out = Scene(w, off=OFF, seed=3)
    out.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    out.d = ImageDraw.Draw(out.im)
    out.d.fontmode = "1"
    out.rect(-OFF, GY + DEPTH + 8, w, 60, "#0c0c12")
    out.rect(-OFF, GY + DEPTH + 8, w, 2, "#2c2c36")
    left_wall(out, "#33333d", "#4a3d36")
    store(np.array(out.im).astype(float), "city_near.png")


def build():
    sky()
    ruins(1160, 262, 96, 190, "#2a2c40", 0.03, 5, ("#3a2c38", 120, 140, 0.85), "city_far.png", False)
    ruins(1550, 262, 66, 150, "#2c2e3c", 0.045, 11, ("#2c2632", 170, 95, 0.75), "city_mid.png", True)
    street()


if __name__ == "__main__":
    build()
