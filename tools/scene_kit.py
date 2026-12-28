"""실내 배경 세 곳(지하철, 병원, 실험실)이 함께 쓰는 도구.

자리는 모두 게임 칸 그대로 적는다. 가까운 층은 x -100~2100, y -100~360 (위쪽 100칸은 넓은 화면에서 보이는 천장).
물건은 bit() 안에서 그려야 어두운 1도트 윤곽과 벽 그림자가 붙는다. 스스로 빛나는 것은 em 에 그린다.
깜빡이는 등은 on 에 이름을 붙여 두면, 그 등이 켜진 모습만 따로 오려 *_lit.png 에 담는다.
"""
import math
import random
from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from gen_scenes import DEPTH, FONTS, OFF, WORLD, Scene, shade
from pixel import ART, blotch, noise, rgb
from scene_city import grid, steps

TOP = 100  # 게임 칸 y=0 위로 더 그리는 높이
G = 210  # 바닥이 시작되는 높이
W = WORLD + OFF * 2
BIG = ImageFont.truetype(str(FONTS / "Galmuri11-Bold.ttf"), 12)
TINY = ImageFont.truetype(str(FONTS / "Galmuri7.ttf"), 8)
HUGE = ImageFont.truetype(str(FONTS / "Galmuri11-Bold.ttf"), 24)
INK = (11, 11, 16)
COLD = (0.72, 1.0, 0.92)
WARM = (1.0, 0.76, 0.46)
RED = (1.0, 0.2, 0.16)


class Room(Scene):
    def __init__(self, w=W, h=460, x0=-OFF, y0=-TOP, seed=1):
        super().__init__(w, h, -x0, seed)
        self.y0 = y0

    def swap(self, im, x0, y0):
        self.im, self.off, self.y0 = im, -x0, y0
        self.d = ImageDraw.Draw(im)
        self.d.fontmode = "1"

    def rect(self, x, y, w, h, c):
        super().rect(math.floor(x + self.off) - self.off, math.floor(y - self.y0), w, h, c)

    def hole(self, x, y, w, h):
        super().hole(x, y - self.y0, w, h)

    def poly(self, pts, c):
        super().poly([(x, y - self.y0) for x, y in pts], c)

    def line(self, x0, y0, x1, y1, c, w=1):
        super().line(x0, y0 - self.y0, x1, y1 - self.y0, c, w)

    def oval(self, x, y, rx, ry, c):
        super().oval(x, y - self.y0, rx, ry, c)

    def text(self, x, y, s, c, font=None):
        self.d.text((int(x + self.off), int(y - self.y0)), s, font=font or BIG, fill=(rgb(c) if isinstance(c, str) else tuple(c)) + (255,))

    def paste(self, im, x, y):
        """그림을 얹는다. 화면 밖으로 나간 부분은 잘라 낸다"""
        x, y = int(x + self.off), int(y - self.y0)
        cut = (max(0, -x), max(0, -y))
        if cut[0] < im.size[0] and cut[1] < im.size[1]:
            self.im.alpha_composite(im.crop((*cut, *im.size)), (max(0, x), max(0, y)))

    @contextmanager
    def bit(self, x0, y0, x1, y1, drop=(3, 3), edge=INK):
        """물건 하나. 다 그리고 나면 윤곽을 두르고 벽에 그림자를 떨어뜨려 얹는다"""
        x0, y0, x1, y1 = int(x0) - 4, int(y0) - 4, int(x1) + 4, int(y1) + 4
        keep = (self.im, -self.off, self.y0)
        self.swap(Image.new("RGBA", (x1 - x0, y1 - y0)), x0, y0)
        yield self
        a = np.array(self.im)
        self.swap(*keep)
        solid = a[..., 3] > 0
        if edge:
            near = np.zeros_like(solid)
            for ax, k in ((0, 1), (0, -1), (1, 1), (1, -1)):
                near |= np.roll(solid, k, ax)
            a[near & ~solid] = (*edge, 255)
            solid |= near
        if drop:
            shadow = np.zeros_like(a)
            shadow[solid] = (0, 0, 4, 110)
            self.paste(Image.fromarray(shadow, "RGBA"), x0 + drop[0], y0 + drop[1])
        self.paste(Image.fromarray(a, "RGBA"), x0, y0)

    def glyphs(self, x, y, w, rows, c, gap=3):
        """멀리서 본 잔글씨"""
        for j in range(rows):
            u = 0
            end = w * self.r.uniform(0.55, 1)
            while u < end:
                n = self.r.randint(1, 4)
                self.rect(x + u, y + j * gap, min(n, w - u), 1, c)
                u += n + 1

    def grime(self, x, y, w, h, n, c):
        for _ in range(n):
            self.rect(x + self.r.random() * w, y + self.r.random() * h, self.r.choice([1, 1, 2, 3]), 1, c)

    def rust(self, x, y, w, n=6, c="#5c3a28"):
        for _ in range(n):
            u = x + self.r.random() * w
            self.rect(u, y, 1, self.r.randint(3, 16), c)

    def bars(self, x, y, n, c="#6e4636"):
        """콘크리트에서 삐져나와 휜 철근"""
        for _ in range(n):
            a, b = x + self.r.uniform(-1, 1) * 3, y
            for k in range(self.r.randint(2, 5)):
                e, f = a + self.r.uniform(-5, 5), b + self.r.uniform(2, 7)
                self.line(a, b, e, f, shade(c, 1.1 - k * 0.12))
                a, b = e, f


def surface(w, h, c, tw, th, seed, shift=True, lost=0.03, under="#51483f", peel=0.72, dirt=1.0):
    """타일이나 판을 붙인 벽. 떨어져 나간 자리에는 밑의 시멘트가 드러난다. tw=0 이면 칠한 벽"""
    xx, yy = grid(w, h)
    k = np.ones((h, w))
    if tw:
        row = yy // th
        px = xx + (row % 2) * (tw // 2 if shift else 0)
        col_i = px // tw
        k *= 0.9 + 0.17 * noise(col_i, row, seed)
        k[(yy % th == 0) | (px % tw == 0)] *= 1.13
        k[(yy % th == th - 1) | (px % tw == tw - 1)] = 0.62
        gone = noise(col_i, row, seed + 1) < lost
        gone |= (blotch(col_i, row, 3.1, seed + 2) > 1 - lost * 4) & (noise(col_i, row, seed + 9) < 0.8)
    else:
        k *= 0.95 + 0.09 * noise(xx // 2, yy // 2, seed)
        gone = np.zeros((h, w), bool)
    a = np.array(rgb(c), float)[None, None] * k[..., None]
    base = np.array(rgb(under), float) * (0.78 + 0.26 * noise(xx // 2, yy, seed + 3) + 0.14 * (yy % 4 == 0))[..., None]
    if not tw:
        gone = blotch(xx, yy, 23, seed + 3) * 0.66 + blotch(xx, yy, 7, seed + 4) * 0.34 > peel
    a[gone] = base[gone]
    top = gone & ~np.roll(gone, 1, 0)
    a[top] *= 0.42
    low = ~gone & np.roll(gone, 1, 0)
    a[low] *= 1.22
    crackle = np.abs(blotch(xx, yy, 31, seed + 11) - 0.5) < 0.006  # 가는 금
    a[crackle & (blotch(xx, yy, 60, seed + 12) > 0.5)] *= 0.5
    a *= (1 - 0.42 * dirt * np.clip(blotch(xx, yy, 38, seed + 5) * 1.9 - 0.85, 0, 1))[..., None]
    a *= (1 - 0.25 * dirt * (blotch(xx, yy, 9, seed + 15) > 0.66) * (blotch(xx, yy, 44, seed + 5) > 0.45))[..., None]
    streak = noise(xx, 0, seed + 6) ** 3 * (blotch(xx, yy, 52, seed + 7) > 0.42)
    a *= (1 - 0.4 * dirt * streak * np.clip(1.15 - yy / h, 0.15, 1))[..., None]
    a *= (1 - 0.4 * np.clip((yy - h * 0.7) / (h * 0.3), 0, 1))[..., None]
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), np.full((h, w), 255.0)]).astype(np.uint8), "RGBA")


def floor_tiles(w, n, colors, tw, seed, lost=0.05):
    """앞으로 올수록 넓어지는 바닥 타일. 줄마다 어긋난 색"""
    xx, yy = grid(w, n)
    rows = [0, 6, 14, 24, 36, 50, 67, 87, 111, 140, 175]
    a = np.zeros((n, w, 3))
    for j, (p, q) in enumerate(zip(rows, rows[1:])):
        m = (yy >= p) & (yy < q)
        tile = (xx + (j % 2) * (tw // 2 if len(colors) == 1 else 0)) // tw
        base = np.array([rgb(c) for c in colors], float)[(tile + j) % len(colors)]
        k = 0.86 + 0.2 * noise(tile, j, seed)
        k[noise(tile, j, seed + 1) < lost] *= 0.55
        edge = (yy == q - 1) | ((xx + (j % 2) * (tw // 2 if len(colors) == 1 else 0)) % tw == tw - 1)
        k[edge] = 0.55
        k[(yy == p) & ~edge] *= 1.12
        a[m] = (base * k[..., None])[m]
    a *= (0.93 + 0.12 * noise(xx, yy, seed + 2))[..., None]
    a *= (1 - 0.4 * np.clip(blotch(xx, yy * 2.6, 48, seed + 3) * 1.9 - 0.85, 0, 1))[..., None]
    return a


class Stage:
    """가까운 층 한 장: 벽과 물건(s), 바닥(f), 빛나는 것(em), 등(lights)"""

    def __init__(self, seed, floor):
        self.s = Room(seed=seed)
        self.f = Room(W, 150, y0=G, seed=seed + 1)
        self.f.im.paste(Image.fromarray(np.clip(floor, 0, 255).astype(np.uint8)).convert("RGBA"))
        self.f.swap(self.f.im, -OFF, G)
        self.ems = {None: Room(seed=seed + 2)}
        self.lights = []
        self.wet = None

    def em(self, on=None):
        if on not in self.ems:
            self.ems[on] = Room(seed=5)
        return self.ems[on]

    def light(self, x, y, r, p, col=COLD, on=None, floor=True):
        self.lights.append((x, y, r, p, col, on))
        if floor:
            self.lights.append((x, G + 30, r * 0.8, p * 0.6, col, on))

    def field(self, on):
        xx, yy = grid(W, 460)
        L = np.zeros((460, W, 3))
        for lx, ly, r, p, col, o in self.lights:
            if o != on:
                continue
            x0, x1 = max(0, int(lx + OFF - r)), min(W, int(lx + OFF + r))
            if x1 > x0:
                d = np.hypot(xx[:, x0:x1] - lx - OFF, (yy[:, x0:x1] - TOP - ly) * 0.85) / r
                L[:, x0:x1] += (p * np.clip(1 - d, 0, 1) ** 1.5)[..., None] * np.array(col)
        return L

    def render(self, ambient, on=(), wet=(0.5, 74, 13), calm=0.8, back="#10141a", mirror_k=0.62):
        """on 에 든 이름의 등만 켠 모습"""
        xx, yy = grid(W, 460)
        L = np.zeros((460, W, 3)) + np.array(ambient)
        for o in (None, *on):
            if o not in self._fields:
                self._fields[o] = self.field(o)
            L = L + self._fields[o]
        L = steps(np.clip(L, 0, 1.7), 14)
        a = np.array(self.s.im).astype(float)
        a[..., :3] *= (0.95 + 0.1 * noise(xx, yy, 3))[..., None]
        band = np.clip((yy - TOP - 120) / 30, 0, 1)[..., None] * (1 - calm)  # 인물이 서는 높이는 대비를 눌러 둔다
        mean = np.array([74, 76, 78.0])
        a[..., :3] = a[..., :3] * (1 - band) + mean * band * 0.8
        a[..., :3] *= L
        for o in (None, *on):
            if o in self.ems:
                e = np.array(self.ems[o].im).astype(float)
                k = e[..., 3:] / 255
                a[..., :3] = a[..., :3] * (1 - k) + e[..., :3] * k
                a[..., 3:] = np.maximum(a[..., 3:], e[..., 3:])
        a[..., :3] = np.clip(a[..., :3], 0, 255)
        k = a[..., 3:] / 255
        lit = a[..., :3] * k + np.array(rgb(back), float) * (1 - k)
        g0 = TOP + G
        over = a[g0:].copy()
        m = over[..., 3:] / 255
        a[g0:, :, :3] = self.floor(lit, L[g0:], m, wet, mirror_k) * (1 - m) + over[..., :3] * m
        a[g0:, :, 3] = 255
        a[TOP + G + DEPTH + 8:, :, :3] = np.array([12, 12, 18.0])
        a[TOP + G + DEPTH + 8:TOP + G + DEPTH + 10, :, :3] = np.array([40, 42, 50.0])
        return np.clip(a, 0, 255).astype(np.uint8)

    def floor(self, lit, light, m, wet, mirror_k):
        n = 150
        xx, yy = grid(W, n)
        a = np.array(self.f.im)[..., :3].astype(float)
        src = np.clip(TOP + G - 1 - (yy * 1.75).astype(int), 0, None)
        mirror = lit[src, xx]
        mirror = np.array(Image.fromarray(np.clip(mirror, 0, 255).astype(np.uint8)).resize((W // 2, n // 6), Image.BILINEAR).resize((W, n), Image.BILINEAR)).astype(float)
        shift = ((noise(yy, yy * 0, 12) - 0.5) * 5).astype(int)
        mirror = mirror[yy, np.clip(xx + shift, 0, W - 1)]
        cut, size, seed = wet
        w = np.clip((blotch(xx, yy * 3.4, size, seed) * 0.7 + blotch(xx, yy * 3, 24, seed + 1) * 0.3 - cut) * 7, 0, 1) * (yy > 3)
        if self.wet is not None:
            w = np.maximum(w, self.wet)
        w = np.round(w * 3) / 3
        sh = np.array(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(float)[..., None] / 255
        a = a * light * (1 - 0.5 * w[..., None]) + mirror * (0.12 + mirror_k * w)[..., None]
        puddle = w > 0.6
        rim = puddle & ~np.roll(puddle, 1, 0)
        a[rim] = a[rim] * 1.15 + 6
        far = np.clip((yy - 96) / 14, 0, 1)[..., None]
        return np.clip(a, 0, 255) * (1 - 0.6 * np.round(sh * 4) / 4) * (1 - 0.35 * far)

    def save(self, name, ambient, patches=None, **kw):
        """patches: {등 이름: (왼쪽 x, 너비)}. 켜진 모습을 오려 차례로 가로로 잇는다"""
        self._fields = {}
        Image.fromarray(self.render(ambient, **kw), "RGBA").save(ART / f"{name}_near.png")
        if not patches:
            return
        out = Image.new("RGBA", (sum(w for _, w in patches.values()), 460))
        u = 0
        for on, (x, w) in patches.items():
            lit = Image.fromarray(self.render(ambient, on=(on,), **kw), "RGBA")
            out.paste(lit.crop((x + OFF, 0, x + OFF + w, 460)), (u, 0))
            u += w
        out.save(ART / f"{name}_lit.png")


def left_wall(s, c, plate, tag):
    """왼쪽 끝의 막힌 벽"""
    s.im.paste(surface(128, G + 208, c, 18, 9, 91, lost=0.02), (0, 0))
    s.rect(22, -TOP, 6, 420, shade(c, 0.42))
    s.rect(21, -TOP, 1, 420, shade(c, 1.35))
    with s.bit(-30, 96, 20, 206) as b:
        b.box(-10, 100, 27, 42, plate)
        b.box(-14, 152, 29, 36, shade(plate, 0.8))
        for x, y in ((-7, 103), (12, 103), (-7, 137), (12, 137), (-11, 155), (10, 184)):
            b.rect(x, y, 2, 2, shade(plate, 1.8))
        b.line(-10, 128, 16, 110, shade(plate, 0.55))
        b.text(1, 116, tag, "#a89c80", TINY)
    s.hand(4, 200)
    s.splat(10, 206, 12)


def silhouettes(s, x, y, c, kind=0, h=34):
    """창 너머에 서 있는 어두운 사람 꼴"""
    s.oval(x, y - h + 4, 3, 4, c)
    s.poly([(x - 5, y), (x - 6, y - h + 13), (x - 3, y - h + 8), (x + 3, y - h + 8), (x + 6, y - h + 13), (x + 5, y)], c)
    if kind:
        s.line(x - 5, y - h + 12, x - 11, y - h + 3, c, 2)
        s.rect(x - 13, y - h - 1, 3, 4, c)


def slumped(s, x, y, coat, pants, hair, side=1, skin="#7e7a6c"):
    """벽에 기대 주저앉은 사람. y 는 엉덩이가 닿는 바닥"""
    f = side
    P = lambda pts: [(x + a * f, y + b) for a, b in pts]
    s.poly(P([(-7, 0), (-8, -14), (-5, -22), (3, -22), (6, -13), (6, 0)]), coat)
    s.poly(P([(-7, 0), (-8, -14), (-5, -22), (-3, -22), (-4, 0)]), shade(coat, 0.7))
    s.line(*P([(-1, -21)])[0], *P([(1, -2)])[0], shade(coat, 0.55))
    s.poly(P([(0, -6), (17, -9), (19, -4), (2, 1)]), pants)  # 접은 다리와 뻗은 다리
    s.poly(P([(14, -9), (19, -8), (20, 1), (15, 1)]), shade(pants, 0.75))
    s.poly(P([(0, -3), (26, -3), (26, 2), (0, 2)]), shade(pants, 1.15))
    s.poly(P([(25, -6), (30, -7), (31, 2), (25, 2)]), "#26262c")
    s.poly(P([(4, -19), (8, -14), (11, -3), (7, -2), (3, -11)]), shade(coat, 1.2))  # 늘어진 팔
    s.poly(P([(7, -3), (12, -3), (13, 1), (8, 1)]), skin)
    s.poly(P([(-3, -23), (4, -23), (8, -27), (6, -32), (-1, -33), (-4, -28)]), skin)  # 숙인 머리
    s.poly(P([(-5, -25), (-5, -31), (-1, -35), (6, -34), (8, -31), (2, -30), (-1, -26)]), hair)
    s.rect(x + (5 if f > 0 else -6), y - 26, 2, 1, "#3a1a1a")


def bag(s, x, y, c, kind=0):
    """버려진 가방. 0 등가방, 1 손가방, 2 바퀴 달린 가방"""
    if kind == 0:
        s.poly([(x, y), (x - 1, y - 11), (x + 3, y - 17), (x + 12, y - 17), (x + 16, y - 11), (x + 15, y)], c)
        s.rect(x + 2, y - 8, 11, 7, shade(c, 0.7))
        s.rect(x + 2, y - 8, 11, 1, shade(c, 1.4))
        s.line(x + 4, y - 17, x + 7, y - 20, shade(c, 0.6))
        s.line(x + 7, y - 20, x + 11, y - 17, shade(c, 0.6))
        s.line(x + 1, y - 12, x + 14, y - 12, shade(c, 0.55))
        s.rect(x + 7, y - 12, 1, 3, "#b0a070")
    elif kind == 1:
        s.box(x, y - 10, 20, 10, c)
        s.line(x + 5, y - 10, x + 7, y - 15, shade(c, 0.7))
        s.line(x + 7, y - 15, x + 13, y - 15, shade(c, 0.7))
        s.line(x + 13, y - 15, x + 15, y - 10, shade(c, 0.7))
        s.rect(x + 9, y - 8, 3, 2, "#b0a070")
    else:
        s.box(x, y - 26, 18, 24, c)
        for k in (4, 9, 14):
            s.rect(x + k, y - 25, 1, 22, shade(c, 0.62))
        s.rect(x + 5, y - 33, 1, 7, "#7c8088")
        s.rect(x + 12, y - 33, 1, 7, "#7c8088")
        s.rect(x + 5, y - 34, 8, 2, "#4a4c54")
        s.rect(x + 1, y - 2, 4, 3, "#1a1a20")
        s.rect(x + 13, y - 2, 4, 3, "#1a1a20")


def drag(f, x, y, n, tilt, c="#4c1418"):
    """끌고 간 핏자국. 두 줄로 이어지다 끊긴다"""
    r = f.r
    v = tilt
    for k in range(n):
        v += r.uniform(-0.05, 0.05)
        x, y = x + 1.6, y + v * 0.5
        for q in (0, 5):
            if r.random() < 0.86 - 0.6 * k / n:
                f.rect(x, y + q + r.uniform(-0.6, 0.6), 3, r.choice([1, 2, 2]), shade(c, r.uniform(0.7, 1.1)))


def shoe(s, x, y, c, flip=1):
    s.poly([(x, y), (x, y - 4), (x + 3 * flip, y - 4), (x + 5 * flip, y - 2), (x + 8 * flip, y - 2), (x + 8 * flip, y)], c)
    s.line(x, y, x + 8 * flip, y, shade(c, 0.5))


def sheet_body(s, x, y, w=62, c="#8c908a", blood=True, feet=True):
    """천에 덮인 시체. y 는 닿는 면"""
    if feet:
        s.poly([(x + w - 3, y), (x + w - 2, y - 8), (x + w + 3, y - 9), (x + w + 4, y)], "#8a8272")
        s.rect(x + w, y - 5, 4, 3, "#b8ae90")
    top = [(x, y), (x + 1, y - 9), (x + 6, y - 13), (x + 12, y - 11), (x + 16, y - 9), (x + 24, y - 12), (x + 34, y - 11), (x + 46, y - 8), (x + w - 5, y - 10), (x + w, y - 6), (x + w - 1, y)]
    s.poly(top, c)
    for p, q in zip(top[1:], top[2:-1]):
        s.line(*p, *q, shade(c, 1.35))
    for a, b, e, f in ((8, -10, 10, -1), (17, -8, 15, 0), (27, -10, 31, -2), (40, -8, 38, 0), (50, -7, 54, -1)):
        s.line(x + a, y + b, x + e, y + f, shade(c, 0.66))
    s.poly([(x + 20, y - 4), (x + 34, y - 5), (x + 38, y), (x + 18, y)], shade(c, 0.8))
    if blood:
        s.splat(x + 10, y - 7, 5, "#5a171b", False)
        s.splat(x + 28, y - 6, 7, "#5a171b", False)


def tape(s, x0, y0, x1, y1, h=5):
    """노랑과 검정의 출입 금지 띠"""
    n = max(1, int(x1 - x0))
    for k in range(n):
        y = y0 + (y1 - y0) * k / n + math.sin(k / n * math.pi) * 3
        for j in range(h):
            s.rect(x0 + k, y + j, 1, 1, shade("#b8982c", 1.1 if j == 0 else 0.9) if (k + j) % 12 < 7 else "#1c1a1a")


def screen(s, x, y, w, h, c="#0c1216"):
    s.box(x - 2, y - 2, w + 4, h + 4, "#3c4248")
    s.rect(x, y, w, h, c)


def hanging():
    """흔들리거나 움직이는 작은 조각들. 자리는 scripts/backdrop.gd 의 BITS 와 같다"""
    s = Room(354, 176, 0, 0, 9)
    r = s.r
    # 격리 비닐 두 장 (0, 0) (76, 0) 72x164
    for u, seed in ((0, 1), (76, 2)):
        for x in range(72):
            fold = 0.5 + 0.5 * math.sin(x * 0.42 + seed) * math.cos(x * 0.13 + seed * 2)
            low = 160 - int(abs(math.sin(x * 0.21 + seed)) * 7) - (int(max(0, x - 50) * 2.2) if seed == 2 else 0)
            for y in range(low):
                a = 26 + fold * 44 + (18 if y > low - 4 else 0) + (10 if (x + y) % 2 else 0)
                c = (150, 178, 172) if fold < 0.86 else (214, 232, 224)
                s.d.point((u + x, y), fill=(*c, int(a if fold < 0.86 else 84)))
        s.rect(u, 0, 72, 3, "#7c8a86")
        for x in range(3, 72, 9):
            s.rect(u + x, 0, 2, 5, "#2c3634")
        for _ in range(26):  # 튄 피
            s.rect(u + 14 + r.gauss(18, 9), 74 + r.gauss(0, 16), r.choice([1, 2, 3]), r.choice([1, 2]), (104, 26, 30, 210))
        for k in range(5):
            s.rect(u + 18 + k * 6, 80 + r.randint(-9, 9), 1, r.randint(12, 44), (104, 26, 30, 190))
        s.hand(u + 40, 58, "#6c1c20")
    # 링거 (156, 0) 14x62
    with s.bit(158, 0, 168, 20, None) as b:
        b.rect(163, 0, 1, 3, "#a8b4b4")
        b.box(159, 3, 9, 15, "#9ab8b0")
        b.rect(160, 11, 7, 6, "#8c3038")
        b.rect(160, 5, 2, 5, "#d4e8e0")
    for y in range(20, 60):
        s.rect(163 + math.sin(y * 0.11) * 3, y, 1, 1, "#8c3038" if y % 9 < 6 else "#b8c8c4")
    # 문틈을 움켜쥔 손 (176, 0) 18x20. 손목은 왼쪽 어둠 속에 있다
    with s.bit(180, 4, 192, 18, None) as b:
        b.poly([(178, 8), (185, 6), (188, 9), (188, 15), (184, 17), (178, 15)], "#7c7a68")
        for k in range(4):
            b.rect(186, 5 + k * 3, 7 - (k == 3), 2, "#8c8a74")
            b.rect(192 - (k == 3), 5 + k * 3, 1, 2, "#3c1a1a")
        b.rect(180, 12, 6, 2, "#5a1a1c")
    # 굴을 지나가는 그림자 두 칸 (200, 0) 26x44, (228, 0) 26x44
    for k, u in enumerate((200, 228)):
        c = "#030405"
        s.oval(u + 15, 7, 3, 4, c)
        s.poly([(u + 9, 26), (u + 9, 13), (u + 14, 10), (u + 18, 13), (u + 16, 27)], c)
        s.line(u + 15, 14, u + 23, 17 + k * 3, c, 2)
        s.line(u + 11, 14, u + 4 + k * 4, 24, c, 2)
        f = 1 if k else -1
        s.line(u + 12, 26, u + 12 + 6 * f, 35, c, 3)
        s.line(u + 12 + 6 * f, 35, u + 10 + 9 * f, 43, c, 2)
        s.line(u + 13, 26, u + 13 - 5 * f, 35, c, 3)
        s.line(u + 13 - 5 * f, 35, u + 13 - 8 * f, 43, c, 2)
    # 사슬에 매달린 갈고리 (200, 50) 14x74
    for y in range(50, 104, 5):
        s.rect(206, y, 3, 4, "#4c585c")
        s.rect(207, y + 1, 1, 2, "#0c1011")
        s.rect(207, y + 3, 1, 3, "#84949a")
    for a in range(20):
        t = a / 19 * 4.2 - 0.2
        s.rect(206 + math.cos(t) * 5, 109 + math.sin(t) * 6, 2, 2, "#84949a" if a < 12 else "#5e1a1e")
    # 늘어진 전선 (216, 50) 14x74
    for y in range(50, 122):
        a = 222 + math.sin((y - 50) * 0.05) * 2
        s.rect(a, y, 2, 1, "#0c0e10")
        s.rect(a, y, 1, 1, "#2c3438")
    s.rect(222, 120, 1, 4, "#c08448")
    s.rect(225, 119, 1, 3, "#c08448")
    # 계단지고 바둑판으로 이어진 불빛 (256, 0) 96x96
    xx, yy = grid(96, 96)
    a = np.clip(1 - np.hypot(xx - 47.5, yy - 47.5) / 48, 0, 1) ** 1.7
    a = np.floor(a * 9 + ((xx + yy) % 2) * 0.5) / 9
    s.im.paste(Image.fromarray(np.dstack([np.full((96, 96, 3), 255), np.clip(a, 0, 1) * 255]).astype(np.uint8), "RGBA"), (256, 0))
    s.im.save(ART / "scene_bits.png")


def save_alpha(room, name, dirt=0.1, seed=3, light=None, x=0):
    """중간과 먼 층. 낟알을 입혀 저장한다"""
    a = np.array(room.im).astype(float)
    h, w = a.shape[:2]
    xx, yy = grid(w, h)
    k = (0.94 + 0.12 * noise(xx, yy, seed)) * (1 - dirt * np.clip(blotch(xx, yy, 26, seed) * 1.7 - 0.7, 0, 1))
    a[..., :3] *= k[..., None]
    if light is not None:
        a[..., :3] *= steps(np.clip(light, 0, 1.8), 14)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(ART / name)
