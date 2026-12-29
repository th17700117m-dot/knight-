"""메뉴 배경, 시작 연출, 제목, 아이콘 그림을 그려서 art/menu_*.png, art/icon.* 로 저장한다. 실행: python3 tools/gen_menu.py [이름...]
배경 그림은 모두 800x440이고 왼쪽 위가 논리 화면의 (-80, -40)이다."""
import math
import random
import struct
import sys
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pixel import ART, blotch, noise, rgb

W, H, OX, OY = 800, 440, 80, 40
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
INK = (7, 9, 11, 255)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    return xx, yy


def shade(c, k):
    c = np.array(rgb(c) if isinstance(c, str) else c[:3], float) * k
    return tuple(int(v) for v in np.clip(c, 0, 255)) + (255,)


def bands(v, n):
    """0~1 값을 n단계로 끊고 바둑판 도트로 잇는다"""
    xx, yy = grid(v.shape[1], v.shape[0])
    return np.clip(np.floor(v * n + BAYER[yy % 4, xx % 4] * 0.999), 0, n).astype(int)


class Cv:
    """논리 좌표로 그리는 도트 판. 번짐 없이 찍는다"""

    def __init__(self, w=W, h=H, ox=OX, oy=OY):
        self.im = Image.new("RGBA", (w, h))
        self.ox, self.oy = ox, oy
        self.d = ImageDraw.Draw(self.im)
        self.d.fontmode = "1"

    def rect(self, x, y, w, h, c):
        x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
        if w > 0 and h > 0:
            self.d.rectangle([x + self.ox, y + self.oy, x + self.ox + w - 1, y + self.oy + h - 1], fill=shade(c, 1) if isinstance(c, str) else c)

    def poly(self, pts, c):
        self.d.polygon([(round(x + self.ox), round(y + self.oy)) for x, y in pts], fill=shade(c, 1) if isinstance(c, str) else c)

    def line(self, a, b, c, w=1):
        self.d.line([(round(a[0] + self.ox), round(a[1] + self.oy)), (round(b[0] + self.ox), round(b[1] + self.oy))], fill=shade(c, 1) if isinstance(c, str) else c, width=w)

    def oval(self, x, y, rx, ry, c):
        self.d.ellipse([round(x - rx + self.ox), round(y - ry + self.oy), round(x + rx + self.ox), round(y + ry + self.oy)], fill=shade(c, 1) if isinstance(c, str) else c)

    def arr(self):
        return np.array(self.im)

    def put(self, a):
        self.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        self.d = ImageDraw.Draw(self.im)
        self.d.fontmode = "1"


def edge(m):
    """도형 바로 바깥 한 줄"""
    o = np.zeros_like(m)
    o[1:] |= m[:-1]
    o[:-1] |= m[1:]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    return o & ~m


def save(im, name):
    im.save(ART / name)
    print(name, im.size)


# --- 하늘 --------------------------------------------------------------

def ramp(cols, idx):
    return np.array([rgb(c) for c in cols], np.uint8)[np.clip(idx, 0, len(cols) - 1)]


def sky():
    xx, yy = grid(W, H)
    v = np.clip((yy - 10) / 270.0, 0, 1) ** 1.25
    v = v + 0.30 * np.exp(-(((xx - 385) / 190.0) ** 2 + ((yy - 215) / 95.0) ** 2)) - 0.10 * blotch(xx, yy * 2.4, 90, 4)
    cols = ["#07090d", "#0a0e13", "#0d1319", "#11191f", "#162126", "#1d292c", "#263231", "#333a35", "#454238", "#5a4a39", "#6f5239"]
    a = ramp(cols, bands(np.clip(v, 0, 1) * 0.92, 10))
    save(Image.fromarray(a, "RGB"), "menu_sky.png")


def loop_noise(w, h, sx, sy, seed):
    """좌우가 이어지는 부드러운 잡음"""
    xx, yy = grid(w, h)
    n = w // sx
    x, y = xx / sx, yy / sy
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    q = lambda i, j: noise((x0 + i) % n, y0 + j, seed)
    return (q(0, 0) * (1 - fx) + q(1, 0) * fx) * (1 - fy) + (q(0, 1) * (1 - fx) + q(1, 1) * fx) * fy


def clouds():
    w, h = 1024, 210
    v = loop_noise(w, h, 128, 34, 3) * 0.5 + loop_noise(w, h, 64, 17, 5) * 0.26 + loop_noise(w, h, 32, 9, 9) * 0.15 + loop_noise(w, h, 8, 3, 11) * 0.09
    xx, yy = grid(w, h)
    for i, (lo, cols, name) in enumerate([(0.50, ["#0b1015", "#10171d", "#182128", "#232d32"], "menu_cloud1.png"), (0.55, ["#06090c", "#0a0f13", "#10171b"], "menu_cloud2.png")]):
        u = np.roll(v, 311 * i, 1)[::-1] if i else v
        d = u - np.clip((yy - 90) / 120.0, 0, 1) * 0.30 - lo
        lit = np.clip((u - np.roll(u, 3, 0)) * 12 + 0.35, 0, 1)  # 아랫배가 불빛을 받는다
        a = np.dstack([ramp(cols, bands(lit, len(cols) - 1)), ((d + BAYER[yy % 4, xx % 4] * 0.03) > 0.02) * 255]).astype(np.uint8)
        save(Image.fromarray(a, "RGBA"), name)


# --- 폐허 --------------------------------------------------------------

def block(cv, r, x, w, top, base, c, lit, lights, fine=1.0, sign=None):
    """부서진 건물 하나. lit: 불 켜진 창의 비율"""
    c = shade(c, r.uniform(0.86, 1.14))
    s = Cv(w + 60, int(base - top) + 70, 30, 60)
    h = int(base - top)
    side = int(w * r.uniform(0.18, 0.32))
    s.rect(0, 0, w, h, c)
    s.rect(w - side, 0, side, h, shade(c, 0.72))
    s.rect(0, 0, 1, h, shade(c, 1.5))
    s.rect(w - side, 0, 1, h, shade(c, 1.22))
    gx, gy, ww, wh = r.choice([(7, 9, 4, 5), (9, 10, 6, 5), (6, 8, 3, 4), (8, 12, 5, 7)])
    wide = r.random() < 0.3
    for y in range(6, h, gy):
        s.rect(0, y + wh + 1, w, 1, shade(c, 1.16))
        s.rect(0, y + wh + 2, w, 1, shade(c, 0.78))
        for wx in range(4, w - side - ww, gx):
            q = r.random()
            if wide and q > lit:
                s.rect(wx, y, gx, wh, shade(c, 0.42 if q < 0.8 else 0.55))
                continue
            s.rect(wx, y, ww, wh, shade(c, 0.4))
            if q < lit:
                lc = r.choice(["#d9963e", "#b8752c", "#e0ae5c", "#8fa3a0"])
                s.rect(wx, y, ww, wh, lc)
                s.rect(wx, y, ww, 1, shade(lc, 0.6))
                if r.random() < 0.5:
                    s.rect(wx + r.randint(0, ww - 2), y + 2, 2, wh - 2, shade(lc, 0.35))
                lights.append((x + wx, top + y, ww, wh))
            elif q < 0.5:
                s.rect(wx, y, ww, 1, shade(c, 0.28))
                s.rect(wx + r.randint(0, ww - 1), y + 1, 1, wh - 1, shade(c, 0.66))
            elif q < 0.62:  # 찢어진 커튼과 판자
                s.line((wx, y + r.randint(0, 2)), (wx + ww - 1, y + r.randint(1, wh - 1)), shade(c, 1.05))
            if r.random() < 0.10:
                s.rect(wx + r.randint(0, ww - 1), y + wh + 1, 1, r.randint(3, 9), shade(c, 0.6))
        for wx in range(w - side + 4, w - 3, gx):
            s.rect(wx, y, max(2, ww - 2), wh, shade(c, 0.36 if r.random() < 0.8 else 0.5))
    if r.random() < 0.6:  # 옥상 물건
        k = r.randint(6, max(7, w - 24))
        s.rect(k, -9, 14, 9, shade(c, 0.8))
        s.rect(k, -9, 14, 1, shade(c, 1.4))
        s.rect(k + 3, -6, 4, 6, shade(c, 0.4))
    for _ in range(r.randint(1, 3)):  # 포탄 자리
        hx, hy = r.randint(4, w - 4), r.randint(10, max(11, h - 24))
        rx, ry = r.randint(5, 12) * fine, r.randint(5, 11) * fine
        ring = [(math.cos(a / 14 * math.tau), math.sin(a / 14 * math.tau), r.uniform(0.7, 1.2)) for a in range(14)]
        s.poly([(hx + a * (rx + 2) * q, hy + b * (ry + 2) * q) for a, b, q in ring], shade(c, 1.35))
        s.poly([(hx + a * rx * q, hy + b * ry * q) for a, b, q in ring], shade(c, 0.26))
        for k in range(-1, 2):
            s.line((hx - rx * 0.8, hy + k * 5), (hx + r.uniform(-0.2, 0.8) * rx, hy + k * 5 + r.randint(-1, 2)), shade(c, 0.8))
    if sign:
        word, col, sx, sy = sign
        f = ImageFont.truetype(str(ART.parent / "tools" / "fonts" / "Galmuri7.ttf"), 8)
        for i, ch in enumerate(word):
            s.rect(sx, sy + i * 10, 11, 10, shade(col, 0.42))
            s.d.text((sx + 2 + s.ox, sy + 1 + i * 10 + s.oy), ch, font=f, fill=shade(col, 1.0))
        s.rect(sx - 1, sy - 1, 13, 1, shade(c, 1.4))
    # 무너진 꼭대기
    a = s.arr()
    slope, u, y = r.choice([0, 0, r.uniform(0.3, 0.8), -r.uniform(0.3, 0.8)]), 0, 0
    cut = np.zeros(w + 60, int)
    start = r.randint(0, w // 2)
    for px in range(w):
        if u <= 0:
            u, y = r.randint(2, 6), r.randint(0, 7)
        u -= 1
        q = px - start if slope > 0 else (w - start) - px
        cut[px + 30] = y + max(0, q) * abs(slope)
    yy = np.arange(a.shape[0])[:, None] - 60
    gone = (yy < cut[None]) & (cut[None] > 3)
    a[gone] = 0
    solid = a[..., 3] > 0
    lip = solid & ~np.roll(solid, 1, 0) & (yy >= 0)
    a[lip, :3] = shade(c, 1.65)[:3]
    s.put(a)
    for _ in range(int(w / 9)):  # 드러난 철근
        px = r.randint(1, w - 2)
        t = cut[px + 30]
        if t > 3:
            e = (px + r.randint(-3, 3), t - r.randint(4, 14))
            s.line((px, t), e, shade(c, 0.95))
            if r.random() < 0.4:
                s.line(e, (e[0] + r.randint(3, 7), e[1] + r.randint(-2, 3)), shade(c, 0.95))
    cv.im.alpha_composite(s.im, (max(0, int(x + cv.ox - 30)), max(0, int(top + cv.oy - 60)))) if x + cv.ox - 30 >= 0 else cv.im.alpha_composite(s.im.crop((int(30 - x - cv.ox), 0, *s.im.size)), (0, max(0, int(top + cv.oy - 60))))


def finish(cv, name, haze, y0, y1, most, seed, dirt=0.22):
    """얼룩과 아래쪽 안개. 안개도 계단으로 끊는다"""
    a = cv.arr().astype(float)
    xx, yy = grid(a.shape[1], a.shape[0])
    a[..., :3] *= (1 - dirt * (blotch(xx, yy * 0.6, 22, seed) > 0.55) - dirt * 0.6 * (blotch(xx, yy, 9, seed + 1) > 0.66))[..., None]
    a[..., :3] *= (0.95 + 0.1 * noise(xx, yy, seed))[..., None]
    z = bands(np.clip((yy - cv.oy - y0) / (y1 - y0), 0, 1), 8)[..., None] / 8.0 * most
    a[..., :3] = a[..., :3] * (1 - z) + np.array(rgb(haze), float) * z
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), name)


def far():
    r = random.Random(31)
    cv = Cv()
    # 언덕 위의 송신탑
    hill = [(-80, 262)] + [(x, 214 - 44 * math.exp(-((x - 232) / 74.0) ** 2) - 5 * math.sin(x * 0.05) - r.randint(0, 3)) for x in range(-80, 721, 5)] + [(720, 262)]
    cv.poly(hill, "#1a2324")
    c = "#202b2d"
    cv.poly([(228, 172), (230, 96), (235, 96), (237, 172)], c)
    cv.poly([(223, 104), (242, 104), (239, 114), (226, 114)], shade(c, 1.15))
    cv.rect(222, 101, 21, 3, shade(c, 1.4))
    cv.rect(226, 94, 12, 7, shade(c, 0.8))
    cv.line((232, 94), (236, 52), shade(c, 1.1))
    cv.line((233, 94), (237, 60), shade(c, 0.9))
    for k in range(5):
        cv.line((231, 90 - k * 7), (236 , 87 - k * 7), shade(c, 1.2))
    lights, x = [], -78
    while x < 715:
        w = r.randint(30, 62)
        t = r.randint(118, 196)
        if 196 < x + w / 2 < 262:
            t = r.randint(184, 204)
        block(cv, r, x, w, t, 262, "#222d30", 0.022, lights, 0.7)
        x += w + r.choice([-6, 0, 3, 9])
    cv.rect(-80, 258, 800, 142, "#30332e")
    finish(cv, "menu_far.png", "#3d3c33", 130, 262, 0.62, 5, 0.12)


def mid():
    r = random.Random(77)
    cv = Cv()
    lights, x, i = [], -84, 0
    signs = {1: ("약국", "#3f9a70", 1, 34), 4: ("여관", "#b8502c", 1, 40), 6: ("식당", "#b8502c", 1, 30), 9: ("의원", "#3f9a70", 2, 44)}
    spots = []
    while x < 712:
        w = r.randint(50, 84)
        t = r.randint(120, 176)
        if 236 < x + w / 2 < 350:  # 주인공 뒤는 트여 있다
            t = r.randint(182, 206)
        sg = signs.get(i)
        block(cv, r, x, w, t, 262, "#1c2426" if i % 2 else "#24282a", 0.03, lights, 1.0, sg)
        if sg:
            spots.append((x + sg[2], t + sg[3], 11, 20))
        x += w + r.choice([-3, 4, 12, 20])
        i += 1
    finish(cv, "menu_mid.png", "#2b2c29", 176, 262, 0.5, 9)
    print("WINDOWS :=", [(int(a), int(b), c, d) for a, b, c, d in lights])
    print("SIGNS :=", spots)


CARS = [(-40, 262, "#4a2a22", 0), (96, 259, "#33474c", 0), (196, 268, "#50504a", 1), (366, 261, "#5a3524", 0), (452, 270, "#2f3f3c", 1), (566, 262, "#55564f", 0), (650, 269, "#4a2a22", 1)]


def wreck(cv, x, y, c, big):
    k = 0.86 if big else 0.7
    p = lambda pts, col: cv.poly([(x + a * k, y + b * k) for a, b in pts], col)
    p([(-22, 0), (-23, -7), (-14, -9), (-9, -16), (8, -16), (14, -9), (22, -7), (23, 0)], INK)
    p([(-21, -1), (-22, -6), (-13, -8), (14, -8), (21, -6), (22, -1)], shade(c, 1.0))
    p([(-12, -9), (-8, -15), (7, -15), (12, -9)], shade(c, 0.8))
    p([(-10, -9), (-7, -14), (-2, -14), (-2, -9)], shade(c, 0.22))
    p([(0, -9), (0, -14), (6, -14), (10, -9)], shade(c, 0.22))
    p([(-21, -7), (-13, -8), (14, -8), (21, -7)], shade(c, 1.6))
    p([(-8, -15), (7, -15)], shade(c, 1.5))
    p([(-21, -2), (22, -2), (22, -1), (-21, -1)], shade(c, 0.5))
    for w in (-13, 13):
        cv.oval(x + w * k, y - 1, 4 * k, 4 * k, INK)
        cv.oval(x + w * k, y - 1, 1.5 * k, 1.5 * k, "#4a4c4a")


def street():
    r = random.Random(12)
    cv = Cv()
    cv.rect(-80, 246, 800, 6, "#2e302d")  # 건너편 인도
    cv.rect(-80, 246, 800, 1, "#4a4a43")
    cv.rect(-80, 251, 800, 1, "#121516")
    cv.rect(-80, 252, 800, 70, "#1a1f20")
    a = cv.arr().astype(float)
    xx, yy = grid(W, H)
    road = (yy - OY >= 252) & (a[..., 3] > 0)
    wet = blotch(xx * 0.5, yy * 2.2, 17, 8)  # 젖은 자리에 하늘빛이 비친다
    glow = np.exp(-((xx - 330) / 210.0) ** 2)
    a[road & (wet > 0.56), :3] = rgb("#262d2d")
    m = road & (wet > 0.64)
    a[m, :3] = (np.array(rgb("#39423f"), float)[None] * (0.75 + 0.55 * glow[m])[:, None])
    a[road & (noise(xx, yy, 3) > 0.965), :3] = rgb("#101415")
    a[road & (noise(xx, yy, 4) > 0.985), :3] = rgb("#4a504c")
    cv.put(a)
    for x in range(-80, 720, 44):  # 지워진 차선
        cv.rect(x, 273, r.randint(12, 24), 1, "#6a6450")
    for x in range(292, 352, 9):
        cv.poly([(x, 253), (x + 5, 253), (x + 1, 290), (x - 6, 290)], "#363b38")
    for _ in range(140):  # 돌무더기
        x, y = r.randint(-80, 719), r.choice([r.randint(243, 250), r.randint(252, 290)])
        c = r.choice(["#3a3b37", "#2a2c2a", "#474640"])
        cv.rect(x, y, r.randint(1, 4), r.randint(1, 2), c)
    for x in (-20, 152, 268, 424, 540, 676):  # 가로등
        lean = r.choice([-4, 0, 0, 3])
        cv.line((x, 250), (x + lean, 210), INK, 2)
        cv.line((x, 250), (x + lean, 210), "#4a4e4b")
        cv.line((x + lean, 210), (x + lean + 9, 208), "#4a4e4b")
    for car in CARS:
        wreck(cv, *car)
    for _ in range(9):  # 핏자국
        x, y = r.randint(-60, 700), r.randint(256, 288)
        cv.oval(x, y, r.randint(3, 9), 1, "#3a1214")
    a = cv.arr().astype(float)  # 아래쪽 멀리: 안개에 조금 잠긴다
    z = bands(np.clip((292 - (yy - OY)) / 50.0, 0, 1), 5)[..., None] / 5.0 * 0.34
    a[..., :3] = a[..., :3] * (1 - z) * 0.9 + np.array(rgb("#30332f"), float) * z
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), "menu_street.png")


# --- 무리 --------------------------------------------------------------

def walkers():
    """멀리 걷는 좀비. 가로 8동작, 세로 6종. 한 칸 16x18, 발은 (7, 16)"""
    out = Image.new("RGBA", (16 * 8, 18 * 6))
    looks = [("#6d7a6c", "#8a8672", "#39424a", "#2a221e"), ("#7a8574", "#6a3030", "#33383a", "#1c1a1a"), ("#6d7a6c", "#8a5228", "#4a4238", "#a08038"),
        ("#7a8574", "#4c6a72", "#2c3236", "#3a2a20"), ("#66735f", "#77756c", "#544a40", "#52504a"), ("#7a8574", "#3c4a34", "#33383a", "#2a221e")]
    for v, (skin, top, leg, hair) in enumerate(looks):
        for f in range(8):
            cv = Cv(16, 18, 7, 16)
            p = f / 8 * math.tau
            bob = int(abs(math.sin(p)) < 0.5)
            lean = v % 3 // 2
            for side, k in ((-1, 0.6), (1, 1.0)):
                fx = round(math.sin(p) * 2.2 * side)
                lift = round(max(0, math.cos(p) * side))
                cv.line((0, -5 - bob), (fx, -1 - lift), shade(leg, k))
                cv.rect(fx, -1 - lift, 2, 1, "#1a1614")
            y = -10 - bob
            cv.rect(lean - 1, y, 3, 3, shade(top, 0.9))
            cv.rect(-1, y + 3, 3, 2, shade(top, 0.75))
            cv.rect(lean + 1, y, 1, 3, shade(top, 1.2))
            hang = v % 2 * 2 + round(math.sin(p + v) * 0.6)
            cv.line((lean + 1, y + 1), (lean + 4, y + 1 + hang), shade(skin, 0.95))
            cv.rect(lean, y + 2, 1, 1, "#5a1a1a")
            cv.rect(lean, y - 3, 2, 3, skin)
            cv.rect(lean - 1, y - 4, 3, 1, hair)
            cv.rect(lean - 1, y - 3, 1, 2, hair)
            a = cv.arr()
            a[edge(a[..., 3] > 0)] = (9, 12, 13, 255)
            out.paste(Image.fromarray(a, "RGBA"), (f * 16, v * 18))
    save(out, "menu_walkers.png")


# --- 옥상 --------------------------------------------------------------

def roof():
    r = random.Random(5)
    cv = Cv()
    top = 292
    cv.rect(-80, top + 14, 800, 110, "#23282a")
    a = cv.arr().astype(float)
    xx, yy = grid(W, H)
    lx, ly = xx - OX, yy - OY
    f = a[..., 3] > 0
    depth = (ly - top - 14)
    # 멀어질수록 촘촘해지는 방수포 이음매
    for k, y in enumerate([4, 10, 18, 29, 43, 61, 84]):
        a[f & (depth == y), :3] = rgb("#15191b")
        a[f & (depth == y + 1), :3] = rgb("#33393a")
    vx = (lx - 290) / (30 + np.maximum(depth, 0) * 0.75)
    seam = np.abs(vx - np.round(vx)) * (30 + np.maximum(depth, 0) * 0.75) < 0.5
    a[f & seam, :3] = rgb("#171b1d")
    wet = blotch(xx * 0.45, yy * 1.9, 19, 21)
    a[f & (wet > 0.68), :3] = rgb("#1b2123")
    a[f & (wet > 0.70), :3] = rgb("#303b3c")
    core = f & (wet > 0.70) & (noise(xx // 9, yy, 14) > 0.62)
    a[core, :3] = rgb("#46524f")
    a[f & (noise(xx, yy, 8) > 0.975), :3] = rgb("#12161a")
    a[f & (noise(xx, yy, 9) > 0.988), :3] = rgb("#4a524f")
    cv.put(a)
    # 난간 턱
    cv.rect(-80, top, 800, 5, "#565a55")
    cv.rect(-80, top, 800, 1, "#8a8a7c")
    cv.rect(-80, top + 5, 800, 10, "#33383a")
    cv.rect(-80, top + 5, 800, 1, "#16191b")
    cv.rect(-80, top + 14, 800, 1, "#0d1011")
    for x in range(-80, 720, 1):
        if r.random() < 0.10:
            cv.rect(x, top + 1, r.randint(1, 5), r.randint(1, 3), r.choice(["#474b47", "#6a6c62"]))
        if r.random() < 0.12:
            cv.rect(x, top + 6, 1, r.randint(2, 8), r.choice(["#24292b", "#2a2f30"]))
    for x, w in ((118, 26), (400, 34), (586, 18)):  # 부서져 나간 턱
        pts = [(x, top - 1), (x + 3, top + 6), (x + w * 0.3, top + 4), (x + w * 0.5, top + 9), (x + w * 0.8, top + 5), (x + w, top - 1)]
        a = cv.arr()
        m = Image.new("L", (W, H))
        ImageDraw.Draw(m).polygon([(px + OX, py + OY) for px, py in pts], fill=255)
        a[np.array(m) > 0] = 0
        cv.put(a)
        for p, q in zip(pts[1:], pts[2:]):
            cv.line(p, q, "#7a7b6e")
        for k in range(3):
            bx = x + w * (0.25 + k * 0.25)
            cv.line((bx, top + 6), (bx + r.randint(-3, 4), top - r.randint(4, 12)), "#4a2f22")
        for k in range(16):
            cv.rect(x + r.randint(-14, w + 14), top + 15 + r.randint(0, 5), r.randint(2, 5), r.randint(1, 3), r.choice(["#4a4e4b", "#34393a", "#5e6059"]))
    # 물탱크
    x, y = 566, 316
    for lx2 in (-22, 0, 20):
        cv.rect(x + lx2, y - 26, 3, 26, INK)
        cv.rect(x + lx2 + 1, y - 26, 1, 26, "#4b4f4c")
    cv.poly([(x - 27, y - 26), (x - 27, y - 66), (x - 22, y - 72), (x + 20, y - 72), (x + 26, y - 66), (x + 26, y - 26)], INK)
    cv.poly([(x - 26, y - 27), (x - 26, y - 65), (x - 21, y - 71), (x + 19, y - 71), (x + 25, y - 65), (x + 25, y - 27)], "#3f5254")
    cv.rect(x - 26, y - 64, 12, 37, "#2c3b3e")
    cv.rect(x + 16, y - 65, 8, 38, "#55696a")
    cv.rect(x + 24, y - 64, 1, 37, "#87968f")
    for k in (0, 13, 26):
        cv.rect(x - 26, y - 62 + k, 51, 1, "#233033")
        cv.rect(x - 26, y - 61 + k, 51, 1, "#5d7272")
    for k in range(16):
        px = x + r.randint(-24, 23)
        cv.rect(px, y - 62 + r.randint(0, 20), 1, r.randint(4, 14), "#5e3b27")
    # 안테나
    x, y = 470, 306
    cv.line((x, y), (x + 3, y - 92), INK, 3)
    cv.line((x, y), (x + 3, y - 92), "#5a5e5a")
    for k in range(6):
        w = 17 - k * 2
        cv.line((x + 3 - w, y - 90 + k * 6), (x + 3 + w, y - 86 + k * 6), "#565b57")
    # 실외기
    for x, y, w in ((208, 322, 34), (-34, 326, 40)):
        cv.rect(x - 1, y - 27, w + 2, 28, INK)
        cv.rect(x, y - 26, w, 26, "#5c625f")
        cv.rect(x, y - 26, w, 1, "#90938a")
        cv.rect(x, y - 25, 3, 24, "#434947")
        cv.oval(x + 14, y - 13, 9, 9, "#232829")
        cv.oval(x + 14, y - 13, 7, 7, "#363c3c")
        for k in range(4):
            an = k * math.pi / 4 + 0.3
            cv.line((x + 14 - math.cos(an) * 7, y - 13 - math.sin(an) * 7), (x + 14 + math.cos(an) * 7, y - 13 + math.sin(an) * 7), "#1a1e1f")
        cv.rect(x + 26, y - 21, w - 29, 2, "#3c4240")
        cv.rect(x + 26, y - 17, w - 29, 2, "#3c4240")
        cv.rect(x + 6, y - 3, 1, 3, "#6e4028")
    # 모래주머니
    for k, (bx, by) in enumerate([(150, 318), (170, 319), (160, 311), (180, 312)]):
        cv.oval(bx, by, 11, 5, INK)
        cv.oval(bx, by, 10, 4, "#5a523f")
        cv.rect(bx - 7, by - 3, 13, 1, "#827759")
        cv.rect(bx - 6, by + 2, 12, 2, "#3b3629")
    # 탄피와 핏자국
    for k in range(18):
        cv.rect(r.randint(300, 372), r.randint(312, 336), 2, 1, "#8f7434")
    for k in range(26):
        cv.rect(342 + r.gauss(0, 15), 325 + r.gauss(0, 4), r.randint(1, 5), 1, r.choice(["#4a1416", "#5e1a1a", "#3a1012"]))
    save(cv.im, "menu_roof.png")


# --- 주인공 ------------------------------------------------------------

COAT = ["#0e1712", "#17251b", "#223425", "#2f4731", "#456144", "#7d936c"]
GREY = ["#14181b", "#20262a", "#2f373b", "#434c50", "#6c7673"]
HAIR = ["#17110e", "#271c16", "#3a2a1f", "#52402f"]
CW, CH, CX, FOOT = 210, 236, 122, 226


def bend(x, y):
    """두 발에 고르게 서서 어깨만 아주 조금 기운 자세"""
    up = np.clip((-y - 112) / 54, 0, 1)  # 허리 0, 어깨 1
    return x, y + x * 0.025 * up


def tube(pts):
    """(x, y, 반폭)을 이은 팔다리의 윤곽"""
    left, right = [], []
    for i, (x, y, w) in enumerate(pts):
        ax, ay, _ = pts[max(0, i - 1)]
        bx, by, _ = pts[min(len(pts) - 1, i + 1)]
        n = math.hypot(bx - ax, by - ay)
        nx, ny = (by - ay) / n * w, -(bx - ax) / n * w
        left.append((x - nx, y - ny))
        right.append((x + nx, y + ny))
    return left + right[::-1]


class Part:
    """부위 하나씩: 모양을 칠하고, 그늘과 빛을 딱 끊어 얹고, 어두운 윤곽을 두른다"""

    def __init__(self, a, pts, cols, tone=2, shadow=0.0, light=0, line=True, seed=1, at=None):
        self.at = at or (lambda x, y: (x, y))
        m = Image.new("L", (CW, CH))
        ImageDraw.Draw(m).polygon(self.spots(pts), fill=255)
        self.m = np.array(m) > 0
        self.a, self.cols = a, [rgb(c) for c in cols]
        if line:
            a[edge(self.m)] = INK
        a[self.m] = self.cols[tone] + (255,)
        xx, yy = grid(CW, CH)
        lo = np.where(self.m, xx, 9999).min(1)[:, None]
        hi = np.where(self.m, xx, -1).max(1)[:, None]
        u = (xx - lo) / np.maximum(1, hi - lo)
        jag = (blotch(xx * 0.0 + 3, yy, 5, seed) - 0.5) * 0.16
        self.u = u
        if shadow:
            self.tint(u < shadow + jag, tone - 1)
            self.tint(u < shadow * 0.42 + jag, tone - 2)
        if light:
            self.tint((hi - xx) < light + (blotch(xx * 0.0 + 7, yy, 6, seed) > 0.55), tone + 1)
            self.tint((hi - xx) < 1, tone + 2)

    def spots(self, pts):
        return [(round(float(x) + CX), round(float(y) + FOOT)) for x, y in (self.at(*q) for q in pts)]

    def tint(self, m, k):
        self.a[m & self.m] = self.cols[max(0, min(k, len(self.cols) - 1))] + (255,)

    def poly(self, pts, k):
        m = Image.new("L", (CW, CH))
        ImageDraw.Draw(m).polygon(self.spots(pts), fill=255)
        self.tint(np.array(m) > 0, k)
        return self

    def fold(self, ridges, gather=None, seed=1):
        """천의 주름. 솟은 줄기 [점들, 폭, 높이]를 쌓아 오른쪽 위에서 오는 빛을 받는 기울기로 자락과 같은 다섯 단계를 고른다"""
        xx, yy = grid(CW, CH)
        h = np.zeros((CH, CW))
        for pts, wide, tall in ridges:
            pts = [(x + CX, y + FOOT) for x, y in (self.at(*q) for q in pts)]
            n = len(pts) - 1
            best, along = np.full((CH, CW), 1e9), np.zeros((CH, CW))
            for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
                t = np.clip(((xx - ax) * (bx - ax) + (yy - ay) * (by - ay)) / max(1e-6, (bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
                d = np.hypot(xx - ax - t * (bx - ax), yy - ay - t * (by - ay))
                near = d < best
                best, along = np.where(near, d, best), np.where(near, (i + t) / n, along)
            thin = np.sin(np.clip(along * 0.86 + 0.14, 0, 1) * np.pi) ** 0.6  # 끝으로 갈수록 가늘어진다
            h += 1.2 * tall * thin * np.exp(-(best / (wide * (0.45 + 0.55 * thin))) ** 2)
        if gather is not None:
            h += gather(xx - CX, yy - FOOT)
        dy, dx = np.gradient(h)
        v = -dx * 0.85 + dy * 0.6 - np.clip(0.30 - self.u, 0, 1) * 1.1 + np.clip(self.u - 0.8, 0, 1) * 0.9
        v += (blotch(xx, yy, 7, seed) - 0.5) * 0.16
        k = np.select([v < -0.52, v < -0.17, v < 0.22, v < 0.52], [0, 1, 2, 3], 4)
        for q in range(5):
            self.tint(k == q, q)
        self.tint(~np.roll(self.m, -1, 1), 4)
        return self

    def stitch(self, pts, k, gap=3):
        """박음질: 띄엄띄엄 찍힌 실"""
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / gap))
            for i in range(n):
                t0, t1 = i / n, (i + 0.4) / n
                self.line([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)], k)
        return self

    def line(self, pts, k, w=1):
        m = Image.new("L", (CW, CH))
        ImageDraw.Draw(m).line(self.spots(pts), fill=255, width=w)
        self.tint(np.array(m) > 0, k)
        return self


def cloth(a, u0, u1, ph, seed):
    """바람에 날리는 코트 자락. 천 위의 자리(u, v)를 화면으로 옮기고, 주름의 기울기로 명암 단계를 고른다"""
    n, k = 520, 520
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k))
    q = u0 + (u1 - u0) * u  # 허리에서의 자리 -1~1
    free = v ** 1.25
    out = -0.5 + q * 0.5  # 왼쪽 끝일수록 더 날린다
    wave = np.sin(ph - v * 3.6 + q * 2.3 + seed) * 5.2 * free + np.sin(2 * ph - v * 6.0 + q * 4.0 + seed * 2) * 1.8 * free
    x = q * (19 + 15 * v) + free * (30 * out - 7) + wave
    y = -113 + v * (76 + 3 * np.sin(q * 9 + seed)) - free * (9 * (-out)) * (1 + 0.45 * np.sin(ph - 2.6 + q * 2.0)) + 1.6 * free * np.cos(ph - v * 3.6 + q * 3)
    fold = np.sin(q * 11 + v * (2.4 - q * 2.0) + seed * 3 + 0.9 * np.sin(ph - v * 3.0)) * (0.35 + 0.65 * v) + 0.75 * np.cos(ph - v * 3.6 + q * 2.3 + seed) * free
    t = np.select([fold < -0.95, fold < -0.25, fold < 0.75, fold < 1.25], [0, 1, 2, 3], 4)
    t = np.where((v > 0.955), np.maximum(0, t - 1), t)  # 밑단 박음질
    t = np.where((v > 0.94) & (v < 0.955), t + 1, t)
    # 해진 밑단
    rag = v > 1 - 0.05 * (noise((u * 26).astype(int), 0, int(seed * 10)) > 0.55) - 0.07 * (noise((u * 11).astype(int), 1, int(seed * 10)) > 0.75)
    x, y = bend(x, y)
    px, py = np.round(x + CX).astype(int), np.round(y + FOOT).astype(int)
    ok = (px >= 1) & (px < CW - 1) & (py >= 0) & (py < CH) & ~rag
    m = np.zeros((CH, CW), bool)
    tone = np.zeros((CH, CW), int)
    m[py[ok], px[ok]] = True
    tone[py[ok], px[ok]] = t[ok]
    a[edge(m)] = INK
    a[m] = np.array([rgb(c) + (255,) for c in COAT], np.uint8)[np.clip(tone, 0, 5)][m]
    rim = m & ~np.roll(m, -1, 1)
    a[rim] = rgb(COAT[4]) + (255,)


def hero_frame(ph):
    a = np.zeros((CH, CW, 4), np.uint8)
    boots = HAIR + ["#7a6248"]
    # 두 다리: 어깨너비로 벌려 굳게 섰다. 둘 다 뒤에서 본 모습이고 발끝만 조금 바깥을 본다
    for side in (-1, 1):
        at = lambda x, y, side=side: (x * side, y)
        leg = Part(a, tube([(side * x, y, w) for x, y, w in ((10, -96, 10.5), (12, -70, 10), (13, -52, 8.8), (14.5, -38, 9.4), (14.5, -20, 7))]), GREY, 2, 0.4, 2, seed=5 + side)
        leg.line([(side * 6, -44), (side * 17, -41)], 1).line([(side * 8, -31), (side * 21, -34)], 1).line([(side * 9, -27), (side * 21, -30)], 3)
        boot = Part(a, [(6, -26), (23, -26), (23, -12), (26, -7), (27, 0), (5, 0), (5, -5), (6, -11)], boots, 2, 0.4, 2, seed=8, at=at)
        boot.poly([(4, -3), (28, -3), (28, 1), (4, 1)], 0).line([(6, -25), (23, -25)], 3).line([(7, -19), (23, -20)], 1).line([(6, -12), (23, -12)], 1)
        boot.line([(14, -24), (14, -6)], 0).line([(7, -5), (25, -5)], 1)
    # 자락 (뒤트임을 사이에 두고 두 장)
    cloth(a, 0.02, 1.0, ph + 0.5, 0.7)
    cloth(a, -1.0, 0.10, ph, 0.0)
    # 팔짱: 어깨에서 팔꿈치까지만 보이고, 아래팔은 몸 앞으로 접혀 들어간다
    for side in (-1, 1):
        at = lambda x, y, side=side: (x * side, y)
        arm = Part(a, [(18, -173), (27, -169), (33, -161), (37, -149), (40, -137), (41, -129), (39, -123), (34, -120), (27, -121), (16, -125), (16, -150)], COAT, 2, 0.4 if side < 0 else 0.2, 1 if side < 0 else 3, seed=3 + side, at=at)
        arm.fold([  # 어깨에서 늘어진 주름은 비스듬히 감기고, 팔꿈치에서는 접힌 곳으로 모인다
            ([(24, -168), (31, -160), (35, -149)], 2.6, 1.9), ([(22, -162), (28, -152), (32, -142)], 2.2, 1.9), ([(20, -154), (24, -145), (26, -138)], 2.0, 1.8),
            ([(39, -146), (33, -143), (27, -139)], 1.8, 1.9), ([(41, -139), (35, -137), (28, -136)], 1.7, 2.0), ([(41, -132), (35, -132), (29, -134)], 1.8, 1.9),
            ([(39, -125), (34, -127), (28, -131)], 1.8, 1.8), ([(33, -121), (29, -125), (23, -130)], 1.8, 1.7), ([(26, -122), (22, -126), (17, -131)], 1.8, 1.6)], seed=7 + side)
        arm.poly([(16, -139), (23, -138), (27, -133), (24, -127), (18, -123), (15, -123)], 1).line([(20, -137), (25, -132), (23, -126)], 0)  # 앞으로 접혀 그늘진 아래팔
        arm.line([(23, -140), (28, -135), (31, -133)], 0)
        arm.poly([(38, -139), (41, -138), (41, -128), (38, -126), (35, -128), (35, -136)], 1).line([(35, -136), (38, -139), (41, -138)], 0).line([(35, -128), (38, -126)], 0)  # 팔꿈치에 덧댄 천
        arm.stitch([(36, -135), (39, -137)], 4, 2).stitch([(36, -134), (36, -129), (39, -128)], 4, 2).line([(38, -134), (39, -131)], 2)
        arm.stitch([(22, -170), (29, -165), (34, -157)], 3)
    # 등
    b = Part(a, [(-10, -178), (10, -178), (20, -174), (28, -168), (30, -160), (25, -146), (21, -130), (20, -112), (-20, -112), (-21, -130), (-25, -146), (-30, -160), (-28, -168), (-20, -174)], COAT, 2, 0.3, 3, seed=6, at=bend)
    gather = lambda x, y: 1.5 * np.sin(x * 0.95 + np.sin(y * 0.16) * 1.3) * np.clip((y + 131) / 13, 0, 1) + 2.2 * np.exp(-((y + 118.5 + np.sin(x * 0.4)) / 2.2) ** 2)
    ridges = []
    for q in (-1, 1):  # 팔짱을 껴서 겨드랑이와 어깨로 팽팽하게 당겨진 주름
        ridges += [([(q * 27, -152), (q * 17, -151), (q * 5, -154)], 2.0, 2.0), ([(q * 26, -147), (q * 16, -144), (q * 4, -146)], 2.2, 2.3), ([(q * 24, -142), (q * 16, -137), (q * 7, -136)], 2.1, 2.2),
                   ([(q * 22, -136), (q * 16, -129), (q * 10, -124)], 2.0, 2.0), ([(q * 21, -130), (q * 17, -122), (q * 14, -115)], 1.8, 1.8),
                   ([(q * 29, -163), (q * 20, -166), (q * 9, -164)], 2.0, 1.7), ([(q * 26, -169), (q * 17, -171), (q * 8, -169)], 1.8, 1.4)]
    ridges += [([(9, -173), (17, -166), (20, -160)], 1.6, 1.8), ([(2, -165), (-4, -160), (-6, -157)], 1.6, 1.6), ([(14, -161), (18, -156)], 1.5, 1.5), ([(-9, -153), (-14, -157), (-20, -158)], 1.6, 1.6)]  # 멜빵에 눌린 곳
    b.fold(ridges, gather, 6)
    for x, y, r in ((-23, -170, 4), (21, -171, 5), (17, -140, 3), (-19, -128, 3)):  # 비에 젖어 짙은 자리
        xx, yy = grid(CW, CH)
        wet = np.hypot((xx - CX - x) / 1.7, yy - FOOT - y) < r * (0.7 + 0.6 * blotch(xx, yy, 3, x + 40))
        now = b.a.copy()
        for q in range(1, 5):
            b.tint(wet & (now[..., :3] == b.cols[q]).all(-1), q - 1)
    yoke = [(-29, -160), (-15, -156), (0, -154), (15, -156), (29, -160)]  # 어깨 덧댐: 이음매 아래로 그늘, 위로 박음질
    b.line(yoke, 0).line([(x, y + 1) for x, y in yoke], 1).stitch([(x, y - 2) for x, y in yoke], 4)
    b.line([(0, -153), (0, -112)], 0).line([(1, -153), (1, -112)], 3).stitch([(3, -152), (3, -113)], 3, 4)
    for x, y, long in ((-25, -167, 3), (-20, -173, 4), (18, -174, 5), (25, -168, 3), (22, -163, 2)):  # 빗물이 맺혀 반짝이는 점
        b.line([(x, y), (x + long, y + (1 if x > 0 else -1))], 5)
    for x, y in ((-24, -151), (14, -148), (18, -133), (-17, -139)):
        b.line([(x, y), (x, y + 2)], 5)
    b.line([(19, -127), (15, -123)], 0).stitch([(20, -125), (16, -121)], 5, 2).stitch([(18, -129), (14, -125)], 5, 2)  # 찢어져 꿰맨 자리
    # 멜빵과 등에 멘 주머니
    hide = ["#0f0d0b", "#1d1914", "#312a20", "#4e4432", "#6e6146"]
    st = Part(a, [(14, -177), (19, -175), (-17, -114), (-21, -117)], hide, 2, 0.0, 1, seed=2, at=bend)
    st.stitch([(15, -175), (-18, -117)], 4, 3).line([(17, -174), (-17, -115)], 1).line([(6, -164), (11, -161)], 0).line([(4, -161), (9, -158)], 0)
    st.poly([(6, -163), (10, -161), (9, -159), (5, -161)], 4)  # 길이를 줄이는 쇠고리
    canvas = ["#121410", "#1f231a", "#30352a", "#474d3a", "#6d7257"]
    pk = Part(a, [(-13, -147), (9, -147), (11, -144), (12, -121), (8, -117), (-12, -117), (-16, -121), (-15, -144)], canvas, 2, 0.26, 2, seed=9, at=bend)
    pk.fold([([(-13, -134), (-9, -127), (-10, -120)], 2.0, 1.9), ([(-4, -134), (-3, -126), (-6, -119)], 2.0, 1.7), ([(8, -134), (5, -126), (6, -119)], 2.0, 1.9), ([(-12, -119), (-2, -120), (9, -119)], 1.8, 1.6)], seed=9)
    flap = Part(a, [(-15, -147), (11, -147), (13, -144), (12, -135), (6, -132), (-9, -132), (-16, -135), (-17, -144)], canvas, 3, 0.2, 2, seed=5, at=bend)
    flap.fold([([(-16, -141), (-8, -143), (1, -141)], 2.0, 1.4), ([(12, -140), (5, -138), (0, -139)], 1.8, 1.5), ([(-13, -135), (-6, -136), (0, -135)], 1.6, 1.4)], lambda x, y: 0.28 * (y + 140) * (y < -143), seed=5)
    flap.stitch([(-15, -143), (-14, -136), (-8, -134), (5, -134), (11, -136), (11, -143)], 4).line([(-15, -146), (11, -146)], 4).line([(8, -146), (11, -145)], 4)
    for x in (-10, 5):  # 덮개를 잠그는 가죽끈 둘
        q = Part(a, [(x, -140), (x + 3, -140), (x + 3, -126), (x, -126)], hide, 3, 0.0, 1, seed=x + 20, at=bend)
        q.line([(x, -133), (x + 3, -133)], 0).line([(x, -131), (x + 3, -131)], 4).line([(x + 1, -128), (x + 2, -128)], 0)
    pk.line([(-14, -121), (-12, -118), (8, -118), (11, -121)], 1).stitch([(-13, -120), (9, -120)], 4)
    pk.line([(-14, -122), (-13, -120)], 4).line([(10, -123), (11, -121)], 4)  # 닳은 귀퉁이
    # 허리띠
    belt = Part(a, [(-21, -114), (21, -114), (21, -107), (-21, -107)], hide, 2, 0.2, 2, seed=2, at=bend)
    belt.line([(-21, -113), (21, -113)], 3).line([(-21, -107), (21, -107)], 0).stitch([(-20, -111), (20, -111)], 4).stitch([(-20, -109), (20, -109)], 1, 4)
    belt.poly([(-3, -114), (3, -114), (3, -107), (-3, -107)], 1).line([(-3, -114), (-3, -107)], 0).line([(3, -114), (3, -107)], 4)  # 띠를 잡아 주는 고리
    pouch = ["#12100c", "#241f17", "#3a3325", "#574c36", "#7c6e4e"]
    for x in (-19, 8):
        p = Part(a, [(x, -115), (x + 10, -115), (x + 11, -104), (x + 9, -102), (x + 1, -102), (x - 1, -104)], pouch, 2, 0.3, 1, seed=x + 30, at=bend)
        p.fold([([(x + 3, -108), (x + 4, -103)], 1.4, 1.3), ([(x + 8, -108), (x + 7, -103)], 1.4, 1.3)], seed=x + 30)
        c = Part(a, [(x - 1, -116), (x + 11, -116), (x + 11, -110), (x + 7, -108), (x + 3, -108), (x - 1, -110)], pouch, 3, 0.25, 1, seed=x + 31, at=bend)
        c.line([(x - 1, -116), (x + 11, -116)], 4).stitch([(x, -111), (x + 3, -109), (x + 7, -109), (x + 10, -111)], 4, 2).line([(x + 5, -111), (x + 5, -110)], 4).line([(x + 6, -111), (x + 6, -110)], 0)
    # 머리: 똑바로 뒤통수만 보인다. 길을 내려다보느라 조금 숙이고 왼쪽으로 살짝 기울었다
    tilt = lambda x, y: (x + 1.5 + (y + 182) * 0.05, y + 1.0 - x * 0.05)
    skin = ["#2a1e1a", "#4a342a", "#6a4c3c", "#805e4a", "#9a7560"]
    Part(a, [(-8, -190), (8, -190), (9, -174), (-9, -174)], skin, 1, 0.4, 1, at=tilt)
    for side in (-1, 1):  # 두 귀
        Part(a, [(side * 10, -201), (side * 12.9 - 0.5, -201), (side * 12.9 - 0.5, -197), (side * 10, -196)], skin, 2 if side < 0 else 3, 0.0, 0, at=tilt)
    h = Part(a, [(-12, -204), (-11, -209), (-8, -213), (-3, -215), (3, -215), (8, -213), (11, -209), (12, -204), (12, -197), (10, -191), (7, -186), (-7, -186), (-10, -191), (-12, -197)], HAIR, 1, 0.34, 2, seed=12, at=tilt)
    for k in range(18):  # 가마에서 아래로 흐르는 머리칼
        x = -11 + k * 1.3
        h.line([(x * 0.55, -212 + (k * 5) % 5), (x, -203 + (k * 7) % 6)], 2 if k % 3 else 0)
        h.line([(x, -199 + (k * 3) % 5), (x * 0.8, -188 + (k * 5) % 3)], 0 if k % 2 else 2)
    h.poly([(2, -214), (7, -212), (10, -207), (6, -209)], 3)
    # 방독면을 당겨 맨 끈: 뒤통수의 판에서 네 갈래로 나간다
    strap = ["#050606", "#101315", "#1d2224", "#3a4244", "#606a68"]
    for sx in (-1, 1):
        for pts in ([(sx * 12, -208), (0, -202), (0, -199), (sx * 12, -205)], [(sx * 11, -192), (0, -198), (0, -195), (sx * 10, -189)]):
            Part(a, pts, strap, 2, 0.0, 0, line=False, at=tilt).line([pts[0], pts[1]], 3).line([pts[3], pts[2]], 0)
    pad = Part(a, [(-4, -204), (4, -204), (5, -201), (5, -196), (3, -193), (-3, -193), (-5, -196), (-5, -201)], strap, 2, 0.3, 1, at=tilt)
    pad.line([(-3, -199), (3, -199)], 0).line([(-3, -198), (3, -198)], 3)
    c = Part(a, [(-13, -185), (-6, -182), (6, -182), (13, -185), (15, -176), (12, -171), (-12, -171), (-15, -176)], COAT, 2, 0.3, 2, seed=1, at=lambda x, y: (x + 1, y + x * 0.06))
    c.fold([([(-14, -180), (-5, -177), (5, -178)], 1.7, 1.6), ([(14, -181), (6, -176), (-2, -174)], 1.6, 1.6), ([(-12, -173), (-4, -173), (3, -172)], 1.4, 1.3), ([(13, -174), (9, -177), (8, -181)], 1.4, 1.4)], seed=4)
    c.line([(-12, -184), (-6, -181), (6, -181), (12, -184)], 4).stitch([(-12, -182), (-6, -179), (6, -179), (12, -182)], 4).line([(-13, -172), (13, -172)], 0).stitch([(-13, -174), (13, -174)], 4)
    c.line([(0, -180), (0, -173)], 0).line([(1, -180), (1, -173)], 3)
    for x, y in ((-9, -183), (-3, -181), (5, -181), (10, -183)):  # 해진 깃
        c.line([(x, y), (x + 1, y + 1)], 0)
    return a


def hero():
    n = 10
    out = np.zeros((CH, CW * n, 4), np.uint8)
    rim = np.zeros((CH, CW * n, 4), np.uint8)
    for f in range(n):
        a = hero_frame(f / n * math.tau)
        out[:, f * CW:(f + 1) * CW] = a
        m = a[..., 3] > 0
        inside = m & ~edge(~m)
        lip = inside & (~np.roll(inside, -1, 1) | ~np.roll(inside, 1, 0) | ~np.roll(inside, 1, 1))  # 번개가 칠 때 빛나는 테두리
        rim[:, f * CW:(f + 1) * CW][lip] = (196, 214, 214, 255)
    save(Image.fromarray(out, "RGBA"), "menu_hero.png")
    save(Image.fromarray(rim, "RGBA"), "menu_rim.png")


# --- 글자 뒤 그늘 --------------------------------------------------------

def veil():
    xx, yy = grid(W, H)
    x, y = xx - OX, yy - OY
    left = np.where(y > 222, np.clip((285 - x) / 60.0, 0, 1) * 0.84, np.clip((250 - x) / 150.0, 0, 1) * 0.80)
    low = np.clip((y - 250) / 80.0, 0, 1) * 0.62
    low *= np.clip(np.abs(x - 291) / 60.0, 0.12, 1)
    top = np.clip((30 - y) / 80.0, 0, 1) * 0.4
    v = 1 - (1 - left) * (1 - low) * (1 - top)
    k = bands(np.clip(v, 0, 1), 12) / 12.0
    a = np.zeros((H, W, 4), np.uint8)
    a[..., :3] = rgb("#06080a")
    a[..., 3] = k * 236
    save(Image.fromarray(a, "RGBA"), "menu_veil.png")


# --- 제목 --------------------------------------------------------------

def octo(d, x0, y0, x1, y1, c, v):
    d.polygon([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)], fill=v)


def title():
    """군용 상자에 찍은 글씨처럼 각진 제목. 칠이 벗겨지고 피가 흘렀다"""
    w, h, st, gw, top, base, xt = 214, 84, 9, 29, 6, 54, 19
    m = Image.new("L", (w, h))
    d = ImageDraw.Draw(m)

    def ring(x, y0, y1, c=6):
        octo(d, x, y0, x + gw - 1, y1, c, 255)
        octo(d, x + st, y0 + st, x + gw - 1 - st, y1 - st, 2, 0)

    x = 6
    md = (top + base) // 2
    octo(d, x, top, x + gw - 1, base, 6, 255)  # 3
    d.rectangle([x + 0, top + st, x + gw - 1 - st, md - 5], fill=0)
    d.rectangle([x + 0, md + 5, x + gw - 1 - st, base - st], fill=0)
    d.rectangle([x, md - 4, x + 6, md + 4], fill=0)
    d.polygon([(x + gw - 1, md - 3), (x + gw - 4, md), (x + gw - 1, md + 3)], fill=0)
    d.rectangle([x, top + st - 1, x + st - 2, top + st + 2], fill=255)
    d.rectangle([x, base - st - 2, x + st - 2, base - st + 1], fill=255)
    x += gw + 4
    ring(x, top, base)  # 0
    x += gw + 5
    ring(x, xt, base)  # d
    d.rectangle([x + gw - st, top, x + gw - 1, base], fill=255)
    x += gw + 4
    octo(d, x, xt, x + gw - 1, base, 6, 255)  # a
    d.rectangle([x, xt + st - 1, x + gw - 1 - st, xt + st + 3], fill=0)
    d.rectangle([x + st, xt + 20, x + gw - 1 - st, base - 7], fill=0)
    d.rectangle([x + gw - st, base - 8, x + gw - 1, base], fill=255)
    x += gw + 4
    octo(d, x, xt, x + gw - 1, base + 13, 6, 255)  # y
    d.rectangle([x, xt, x + 8, xt + 8], fill=255)
    d.rectangle([x + gw - st, xt, x + gw - 1, xt + 8], fill=255)
    d.rectangle([x + st, xt - 1, x + gw - 1 - st, base - st], fill=0)
    d.rectangle([x, base + 1, x + gw - 1 - st, base + 5], fill=0)
    d.polygon([(x, base - 5), (x + 5, base), (x, base)], fill=0)
    d.rectangle([x, base + 1, x + 5, base + 13], fill=0)
    x += gw + 4
    octo(d, x, xt, x + gw - 1, base, 6, 255)  # s
    d.rectangle([x + st, xt + 8, x + gw - 1, xt + 12], fill=0)
    d.rectangle([x, base - 12, x + gw - 1 - st, base - 8], fill=0)

    g = np.array(m) > 0
    xx, yy = grid(w, h)
    lip = g & edge(~g)
    chip = lip & (blotch(xx, yy, 5, 40) > 0.70)  # 모서리가 떨어져 나갔다
    chip |= g & (blotch(xx, yy, 6, 41) > 0.86) & edge(~(g & ~chip))
    crack = np.zeros_like(g)
    r = random.Random(4)
    for _ in range(9):
        px, py = r.randint(8, w - 12), r.randint(8, 50)
        for _ in range(r.randint(8, 18)):
            if 0 <= px < w and 0 <= py < h:
                crack[py, px] = True
            px += r.choice([0, 1, 1])
            py += r.choice([0, 1, 1, -1])
    g &= ~chip
    out = np.zeros((h, w, 4), np.uint8)
    sh = np.roll(np.roll(g, 2, 0), 2, 1)
    dark = edge(g) | edge(g | edge(g))
    out[sh] = (4, 5, 6, 210)
    out[dark] = (5, 6, 7, 255)
    bone = ["#5d5a4f", "#8a8574", "#b3ac97", "#cfc8b2", "#ebe5d2"]
    v = 0.62 + 0.42 * (blotch(xx, yy, 13, 2) - 0.5) + 0.3 * (blotch(xx, yy, 4, 3) - 0.5) - 0.12 * np.clip((yy - 24) / 36, 0, 1)
    t = 1 + bands(np.clip(v, 0, 1), 3)
    t[noise(xx // 2, yy, 6) > 0.965] = 1
    up = g & ~np.roll(g, 1, 0)
    dn = g & ~np.roll(g, -1, 0)
    t[up | (g & ~np.roll(g, 1, 1))] = 4
    t[dn | (g & ~np.roll(g, -1, 1))] = 0
    t[crack] = 0
    out[g] = np.dstack([ramp(bone, t), np.full((h, w), 255)]).astype(np.uint8)[g]
    # 스민 피: 오른쪽 아래에서 번지고, 아래로 흘러내린다
    soak = 0.95 * np.exp(-(((xx - 150) / 40.0) ** 2 + ((yy - 50) / 17.0) ** 2)) + 0.72 * np.exp(-(((xx - 52) / 17.0) ** 2 + ((yy - 10) / 12.0) ** 2)) + 0.55 * np.exp(-(((xx - 200) / 14.0) ** 2 + ((yy - 24) / 9.0) ** 2))
    soak += 0.55 * (blotch(xx, yy, 7, 30) - 0.5) + 0.25 * (blotch(xx, yy, 3, 31) - 0.5)
    red = ["#4a0d10", "#7c1519", "#a51f22", "#c23a34"]
    lv = np.select([soak > 0.80, soak > 0.62, soak > 0.5], [1, 2, 1], 0)
    m1 = g & (soak > 0.5)
    lv[up & m1] = 3
    lv[dn & m1] = 0
    out[m1] = np.dstack([ramp(red, lv), np.full((h, w), 255)]).astype(np.uint8)[m1]
    spray = g & (noise(xx, yy, 77) > 0.972) & (soak > 0.12)
    out[spray] = rgb(red[1]) + (255,)
    im = Image.fromarray(out, "RGBA")
    dd = ImageDraw.Draw(im)
    for px, ln, wd in [(113, 11, 2), (121, 19, 2), (127, 7, 1), (150, 9, 2), (163, 5, 1), (182, 12, 2), (190, 6, 1), (45, 9, 2), (52, 5, 1)]:
        col = np.where(g[:, px])[0]
        col = col[col < 62] if px > 60 else col[col < 16]
        if len(col) == 0:
            continue
        y = col.max() - 3
        dd.rectangle([px - 1, y + 4, px + wd, y + 4 + ln], fill=(5, 6, 7, 255))
        dd.rectangle([px, y - 4, px + wd - 1, y + 3 + ln], fill=shade(red[1], 1))
        dd.rectangle([px, y + 1 + ln, px + wd - 1, y + 3 + ln], fill=shade(red[2], 1))
        dd.point((px, y + 2 + ln), fill=shade(red[3], 1.1))
    save(im, "menu_title.png")


# --- 무전기 (시작 연출) ----------------------------------------------------

RED = ["#050304", "#0d0506", "#1a0809", "#2e0c0e", "#4a1214", "#721a1a", "#a32822", "#d84a34"]


def radio():
    """붉은 불빛 하나만 켜진 바닥과 무전기. 760x440, 왼쪽 위가 (-60, -40)"""
    w, h = 760, 440
    xx, yy = grid(w, h)
    x, y = xx - 60, yy - 40
    cx, cy = 322, 304
    dist = np.sqrt(((x - cx) / 250.0) ** 2 + ((y - cy) / np.where(y < cy, 150.0, 92.0)) ** 2)
    lum = np.clip(1.06 - dist, 0, 1) ** 1.05
    floor = y > 206
    dep = np.maximum(y - 206, 1)
    vx = (x - 320) / (22 + dep * 1.05)
    k = np.ones((h, w))
    tile = np.zeros((h, w), bool)
    for q in (3, 9, 18, 31, 49, 74, 108, 150):
        tile |= dep == q
    tile |= np.abs(vx - np.round(vx)) * (22 + dep * 1.05) < 0.6
    k = 0.8 + 0.34 * blotch(xx * 0.6, yy * 1.5, 12, 3) + 0.12 * (noise(xx, yy, 5) - 0.5)
    wet = blotch(xx * 0.4, yy * 1.7, 16, 15)
    k[wet > 0.62] *= 1.3
    k[(wet > 0.60) & (wet <= 0.62)] *= 0.6
    k[tile] *= 0.45
    # 뒤쪽 벽에 번진 붉은빛. 앞에 선 것은 그림자로만 보인다
    far = np.sqrt(((x - 322) / 330.0) ** 2 + ((y - 200) / 250.0) ** 2)
    wall = np.clip(1.0 - far, 0, 1) * (0.92 + 0.26 * blotch(xx, yy, 30, 40) + 0.14 * blotch(xx, yy, 7, 41))
    wall[(xx % 58 == 0) | (yy % 44 == 0)] *= 0.72
    drip = (noise(xx, 0, 42) > 0.9) & (blotch(xx, yy, 40, 43) > 0.5)
    wall[drip] *= 0.8
    lv = bands(np.clip(np.where(floor, lum * k, wall), 0, 1), 5)
    a = np.dstack([ramp(RED[:6], lv), np.full((h, w), 255)]).astype(np.uint8)
    cv = Cv(w, h, 60, 40)
    cv.im = Image.fromarray(a, "RGBA")
    cv.d = ImageDraw.Draw(cv.im)
    r = random.Random(8)
    for _ in range(60):  # 깨진 조각과 핏방울
        px, py = r.randint(120, 520), r.randint(236, 372)
        cv.rect(px, py, r.randint(2, 6), r.randint(1, 3), RED[1])
        cv.rect(px, py, r.randint(1, 4), 1, RED[r.randint(3, 5)])
    for i in range(26):  # 끌린 핏자국
        t = i / 26
        cv.oval(392 + t * 170 + r.gauss(0, 2), 306 + t * 34 + r.gauss(0, 2), 9 * (1 - t) + 2, 2, RED[2 if i % 3 else 1])
    # 본체: 옆으로 쓰러진 군용 무전기
    c, s = math.cos(-0.13), math.sin(-0.13)
    p = lambda px, py: (cx + px * c - py * s, cy + px * s + py * c)
    box = lambda x0, y0, x1, y1: [p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1)]
    cv.poly([(cx - 78, cy + 26), (cx + 84, cy + 8), (cx + 98, cy + 30), (cx - 40, cy + 46)], RED[0])  # 그림자
    cv.line(p(-64, -12), p(-128, -44), "#000000", 4)  # 안테나
    cv.line(p(-64, -13), p(-128, -45), RED[4], 2)
    cv.line(p(-64, -14), p(-100, -32), RED[6])
    cv.line(p(-128, -45), p(-150, -47), RED[3])
    cv.poly(box(-70, -30, 66, 30), "#000000")
    cv.poly(box(-68, -28, 64, 28), RED[3])
    cv.poly(box(-68, -28, 64, -24), RED[5])
    cv.poly(box(-68, 22, 64, 28), RED[2])
    cv.poly(box(-68, -28, -62, 28), RED[4])
    cv.poly(box(58, -28, 64, 28), RED[2])
    cv.poly(box(-58, -20, -6, 18), RED[1])  # 스피커
    for i in range(7):
        cv.poly(box(-55, -17 + i * 5, -9, -15 + i * 5), RED[0])
        cv.line(p(-55, -14 + i * 5), p(-9, -14 + i * 5), RED[4 if i % 2 else 5])
    cv.poly(box(0, -20, 40, -6), "#000000")  # 주파수 창
    cv.poly(box(2, -18, 38, -8), RED[5])
    for i in range(9):
        cv.line(p(4 + i * 4, -9), p(4 + i * 4, -12 - (i % 3 == 0) * 4), RED[1])
    cv.line(p(22, -18), p(22, -8), RED[7])
    for i, kx in enumerate((8, 27)):  # 손잡이
        q = p(kx, 9)
        cv.oval(q[0], q[1], 9, 9, "#000000")
        cv.oval(q[0], q[1], 7, 7, RED[2])
        cv.oval(q[0] - 1, q[1] - 2, 5, 4, RED[3])
        cv.line(q, (q[0] + 4 - i * 9, q[1] - 5), RED[6])
    for q in (p(-65, -25), p(60, -25), p(-65, 25), p(60, 25)):
        cv.rect(q[0], q[1], 2, 2, RED[6])
    cv.line(p(-60, 24), p(-20, 26), RED[1])
    cv.line(p(-30, -26), p(-12, -21), RED[1])
    cv.line(p(10, 24), p(34, 21), RED[5])
    q = p(50, -13)  # 불빛
    cv.oval(q[0], q[1], 6, 6, "#000000")
    cv.oval(q[0], q[1], 4, 4, "#ff4a30")
    cv.oval(q[0] - 1, q[1] - 1, 1, 1, "#ffd8b8")
    print("LED :=", (round(q[0]), round(q[1])))
    save(cv.im.convert("RGB"), "menu_radio.png")


def ghoul(tall, step, arm=0.0):
    """정면에서 본 좀비 그림자. tall: 키(도트), step: 어느 발이 앞인가, arm: 팔을 치켜든 정도"""
    w, h = int(tall * 1.15) + 12, int(tall * (1.12 + 0.28 * arm)) + 8
    s = tall / 100.0
    cx, by = w / 2, h - 4
    lay = Image.new("L", (w, h))
    body = ImageDraw.Draw(lay)
    pt = lambda x, y: (cx + x * s, by - y * s)
    tilt = 5 * step

    def limb(d, pts, ws):
        for (x0, y0), (x1, y1), w0, w1 in zip(pts, pts[1:], ws, ws[1:]):
            an = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
            ca, sa = math.cos(an), math.sin(an)
            d.polygon([pt(x0 + ca * w0, y0 + sa * w0), pt(x1 + ca * w1, y1 + sa * w1), pt(x1 - ca * w1, y1 - sa * w1), pt(x0 - ca * w0, y0 - sa * w0)], fill=255)
            d.ellipse([*pt(x1 - w1, y1 + w1), *pt(x1 + w1, y1 - w1)], fill=255)

    def hand(d, x, y, dx, dy, z):
        for i in range(4):
            a = math.atan2(dy, dx) + (i - 1.5) * 0.34
            k = (x + math.cos(a) * 4.5 * z, y + math.sin(a) * 4.5 * z)
            limb(d, [(x, y), k, (k[0] + math.cos(a - 0.35) * 3.6 * z, k[1] + math.sin(a - 0.35) * 3.6 * z)], [1.6 * z, 1.0 * z, 0.3])

    for side in (-1, 1):  # 다리: 앞발은 낮고 크게, 뒷발은 끌린다
        ahead = side == step
        fy = 0 if ahead else 4
        kx = side * (9 if ahead else 4)
        limb(body, [(side * 4.2, 46), (kx, 25), (side * (7 if ahead else 8), fy + 3)], [5.4, 4.0, 2.7])
        limb(body, [(side * (8 if ahead else 9) - 1, fy + 1.4), (side * (13 if ahead else 15), fy + 1.0)], [2.6, 1.8])
    # 몸통: 굽은 등, 한쪽으로 처진 어깨, 찢어진 옷자락
    ls, rs = 76 - 5 * step, 76 + 5 * step
    body.polygon([pt(*q) for q in [(-13.5, ls - 5), (-11, ls - 1), (-5, ls + 3), (-2.5, 82), (2.5, 82), (5, rs + 3), (11, rs - 1), (13.5, rs - 5), (11, 62), (8.5, 52), (11, 38), (8, 42), (6.5, 33), (4, 41), (1, 36), (-1, 42), (-4, 31), (-6, 40), (-10, 36), (-8, 51), (-11, 62)]], fill=255)
    hx, hy = tilt * 0.75, 90
    lean = 0.36 * step
    head = [(-5.4, 3), (-4.2, 7), (-0.6, 8.8), (3.4, 8), (5.4, 4), (5.0, 0), (3.6, -4), (2.6, -9), (-1, -10.5), (-3.2, -7), (-4.4, -3)]
    body.polygon([pt(hx + a * math.cos(lean) + b * math.sin(lean), hy + b * math.cos(lean) - a * math.sin(lean)) for a, b in head], fill=255)
    # 팔: 한쪽은 길게 늘어지고 한쪽은 앞으로 뻗다 만다
    limb(body, [(-11, ls - 4), (-17, 59), (-15 - step, 42)], [3.2, 2.4, 1.7])
    hand(body, -15 - step, 40, -0.25, -1, 1.15)
    if arm:
        limb(body, [(11, rs - 3), (25, 82), (21, 100)], [3.6, 3.2, 2.6])
        hand(body, 21, 102, -0.35, 1, 1.7)
    else:
        limb(body, [(11, rs - 4), (18, 61), (15, 47 + 4 * step)], [3.2, 2.5, 1.8])
        hand(body, 15, 45 + 4 * step, 0.1, -1, 1.15)
    m = np.array(lay) > 0
    xx, yy = grid(w, h)
    rag = blotch(xx, yy, max(2.0, 3 * s), 7) > 0.80
    m &= ~(rag & edge(~m))
    a = np.zeros((h, w, 4), np.uint8)
    a[m] = rgb("#040203") + (255,)
    # 발치의 붉은 불빛: 아래를 보는 가장자리만 받고 나머지는 그림자다
    up = (by - yy) / tall
    wd = max(1, round(tall / 110))
    under = m & ~np.roll(m, -wd, 0)
    sides = m & (~np.roll(m, 1, 1) | ~np.roll(m, -1, 1))
    v = blotch(xx * 1.7, yy * 0.55, max(2.5, 6 * s), 21)
    a[m & (v > 0.66) & (up < 0.62)] = rgb(RED[1]) + (255,)
    a[m & (v > 0.72) & (up < 0.40)] = rgb(RED[2]) + (255,)
    a[sides & (up < 0.5)] = rgb(RED[4]) + (255,)
    a[under] = rgb(RED[5]) + (255,)
    a[under & (up < 0.5)] = rgb(RED[6]) + (255,)
    # 눈만 희미하게 비친다
    e = max(1, round(s * 0.9))
    for ex in (-2.6, 2.4):
        px, py = pt(hx + ex, hy + 1 - ex * lean)
        a[int(py):int(py) + e, int(px):int(px) + e + (e > 1)] = rgb(RED[7]) + (255,)
    if s > 1.2:  # 벌어진 입의 이
        for i in range(-2, 3):
            px, py = pt(hx + i * 1.1 - lean * 5, hy - 5 - i * lean * 1.1 - (i % 2) * 0.4)
            a[int(py):int(py) + e, int(px):int(px) + max(1, e - 1)] = rgb(RED[5]) + (255,)
    return Image.fromarray(a, "RGBA")


def ghouls():
    """다가오는 다섯 걸음과 치켜든 팔. 칸마다 크기가 달라 자리표를 같이 찍는다"""
    ims = [ghoul(58, 1), ghoul(88, -1), ghoul(128, 1), ghoul(178, -1), ghoul(236, 1), ghoul(262, -1, 1.0)]
    w = sum(i.size[0] for i in ims)
    out = Image.new("RGBA", (w, max(i.size[1] for i in ims)))
    x, spots = 0, []
    for i in ims:
        out.paste(i, (x, 0))
        spots.append((x, 0, *i.size))
        x += i.size[0]
    print("GHOULS :=", spots)
    save(out, "menu_ghoul.png")


def claw():
    """화면을 덮치는 손. 손가락이 아래를 향한다"""
    w, h = 520, 420
    cv = Cv(w, h, 0, 0)
    r = random.Random(3)
    m = Image.new("L", (w, h))
    d = ImageDraw.Draw(m)
    tips = []

    def bone(pts, ws):
        for (x0, y0), (x1, y1), a, b in zip(pts, pts[1:], ws, ws[1:]):
            an = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
            ca, sa = math.cos(an), math.sin(an)
            d.polygon([(x0 + ca * a, y0 + sa * a), (x1 + ca * b, y1 + sa * b), (x1 - ca * b, y1 - sa * b), (x0 - ca * a, y0 - sa * a)], fill=255)
            d.ellipse([x1 - b, y1 - b, x1 + b, y1 + b], fill=255)

    bone([(400, 0), (330, 110), (290, 170)], [74, 58, 66])
    for i, (a, ln, wd) in enumerate([(2.75, 150, 19), (2.2, 205, 21), (1.85, 220, 22), (1.5, 200, 20), (0.95, 150, 18)]):
        x0, y0 = 285 + math.cos(a) * 48, 175 + math.sin(a) * 40
        p1 = (x0 + math.cos(a) * ln * 0.42, y0 + math.sin(a) * ln * 0.42)
        a2 = a - 0.18 + 0.08 * i
        p2 = (p1[0] + math.cos(a2) * ln * 0.33, p1[1] + math.sin(a2) * ln * 0.33)
        p3 = (p2[0] + math.cos(a2 - 0.2) * ln * 0.3, p2[1] + math.sin(a2 - 0.2) * ln * 0.3)
        bone([(x0, y0), p1, p2, p3], [wd, wd * 0.8, wd * 0.62, 2])
        tips.append((p1, p2, p3, wd))
    g = np.array(m) > 0
    xx, yy = grid(w, h)
    a = np.zeros((h, w, 4), np.uint8)
    a[g] = rgb(RED[0]) + (255,)
    v = blotch(xx, yy, 26, 5) * 0.6 + blotch(xx, yy, 9, 6) * 0.4
    a[g & (v > 0.52)] = rgb(RED[1]) + (255,)
    a[g & (v > 0.62)] = rgb(RED[2]) + (255,)
    a[g & (v > 0.68)] = rgb(RED[3]) + (255,)
    low = g & ~np.roll(g, -4, 0)
    a[low] = rgb(RED[4]) + (255,)
    a[g & ~np.roll(g, -2, 0)] = rgb(RED[6]) + (255,)
    a[g & ~np.roll(g, 2, 1)] = rgb(RED[4]) + (255,)
    cv.put(a)
    for p1, p2, p3, wd in tips:  # 마디와 부러진 손톱
        for q in (p1, p2):
            cv.line((q[0] - wd * 0.5, q[1] - 2), (q[0] + wd * 0.4, q[1] + 2), RED[4], 2)
            cv.line((q[0] - wd * 0.4, q[1] + 4), (q[0] + wd * 0.3, q[1] + 7), RED[0], 2)
        n = ((p2[0] + p3[0] * 2) / 3, (p2[1] + p3[1] * 2) / 3)
        cv.line(n, p3, RED[6], 4)
        cv.line(n, p3, RED[7], 1)
    save(cv.im, "menu_claw.png")


# --- 아이콘 ------------------------------------------------------------

ICON16 = """
.#############..
#rrrkkkkkkkrrr#.
#rrkhhhhhhhkrr#.
#rkhhhhhhhhhkr#.
#rkkggggggGgkk#.
#kkkkkgggkkkkk#.
#kcCCckgkcCCck#.
#kCWCCkgkCWCCk#.
#kcCCckgkcCCck#.
#rkkkkgggkkkkr#.
#rrkggkkkggGkr#.
#rrrkkfffkkkrr#.
#rrrrkkkkkkrrr#.
#rtttkfffktttr#.
#ttttkkkkkttttt.
.#############..
"""


def icon_art(n):
    """방독면 얼굴. n: 한 변의 도트 수 (32, 48, 64)"""
    s = n / 32.0
    im = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(im)

    def poly(pts, c):
        d.polygon([(round(x * s), round(y * s)) for x, y in pts], fill=rgb(c) + (255,))

    def both(pts, c):
        poly(pts, c)
        poly([(31.4 - x, y) for x, y in pts], c)

    def oval(x, y, rx, ry, c):
        d.ellipse([round((x - rx) * s), round((y - ry) * s), round((x + rx) * s), round((y + ry) * s)], fill=rgb(c) + (255,))

    N = 31.4
    poly([(3, 0), (N - 2, 0), (N, 2), (N, N - 3), (N - 3, N), (2, N), (0, N - 2), (0, 3)], "#0b0c0d")
    poly([(3, 1), (N - 2, 1), (N - 1, 2), (N - 1, N - 3), (N - 3, N - 1), (2, N - 1), (1, N - 2), (1, 3)], "#4d1518")
    poly([(3, 1), (N - 2, 1), (N - 1, 2), (N - 1, 9), (1, 14), (1, 3)], "#6e1c1e")
    # 어깨와 목깃
    poly([(1, N - 1), (3, 27), (9, 24.5), (22.4, 24.5), (28.4, 27), (N - 1, N - 1)], "#080b09")
    poly([(2, N - 1), (4, 28), (9, 25.6), (22.4, 25.6), (27.4, 28), (N - 2, N - 1)], "#2f4731")
    # 머리와 끈
    poly([(6, 14), (7, 7), (11, 3), (20.4, 3), (24.4, 7), (25.4, 14), (24.4, 22), (7, 22)], "#080908")
    poly([(7, 14), (8, 8), (11.5, 4), (19.9, 4), (23.4, 8), (24.4, 14)], "#3a2a1f")
    poly([(9, 8), (12, 5), (16, 4.6), (15, 8)], "#5a4632")
    poly([(13.7, 4), (17.7, 4), (17.7, 9), (13.7, 9)], "#1b2023")
    # 고무 얼굴
    poly([(5.6, 12), (9, 8.4), (22.4, 8.4), (25.8, 12), (25.4, 20), (21, 26.5), (10.4, 26.5), (6, 20)], "#080a0b")
    poly([(6.7, 12.4), (9.5, 9.4), (21.9, 9.4), (24.7, 12.4), (24.2, 19.6), (20.4, 25.4), (11, 25.4), (7.2, 19.6)], "#3c4648")
    poly([(6.7, 12.4), (9.5, 9.4), (13, 9.4), (10, 13), (10, 20), (12, 25.4), (11, 25.4), (7.2, 19.6)], "#2a3234")
    poly([(10, 9.4), (21.9, 9.4), (23, 10.6), (9, 10.6)], "#66736f")
    poly([(14.5, 11), (16.9, 11), (17.4, 18), (14, 18)], "#566260")
    # 눈
    for x in (10.6, 20.8):
        oval(x, 15, 4.6, 4.4, "#060808")
        oval(x, 15, 3.7, 3.5, "#1b7a74")
        oval(x + 0.3, 15.5, 2.8, 2.6, "#4fd0bf")
        d.rectangle([round((x - 2.4) * s), round(12.8 * s), round((x - 0.9) * s), round(13.9 * s)], fill=rgb("#e2fff4") + (255,))
    # 정화통
    oval(15.7, 23.4, 5.6, 5.4, "#060808")
    oval(15.7, 23.4, 4.6, 4.4, "#59645f")
    oval(16.0, 23.8, 4.0, 3.7, "#36403d")
    for i in range(3):
        y = 21.6 + i * 1.8
        d.rectangle([round(13.2 * s), round(y * s), round(18.4 * s), round(y * s + max(0, s - 1))], fill=rgb("#0c1010") + (255,))
    # 핏자국
    if n >= 32:
        for x, y, h in ((22, 9.4, 4), (23.2, 10.4, 6), (20.6, 9.4, 1.6)):
            d.rectangle([round(x * s), round(y * s), round(x * s + max(0, s * 0.8 - 1)), round((y + h) * s)], fill=rgb("#a51f22") + (255,))
    return im


def icon():
    key = {"#": "#0b0c0d", "r": "#6e1c1e", "k": "#070909", "h": "#4a3728", "g": "#56625f", "c": "#1f8a82", "C": "#4fd0bf", "W": "#e2fff4", "f": "#77827b", "G": "#7f8d88", "t": "#2f4731"}
    i16 = Image.new("RGBA", (16, 16))
    for y, row in enumerate(ICON16.strip().split("\n")):
        for x, ch in enumerate(row):
            if ch != ".":
                i16.putpixel((x, y), rgb(key[ch]) + (255,))
    i64 = icon_art(64)
    sizes = [i16, icon_art(32), icon_art(48), i64, i64.resize((128, 128), 0), i64.resize((256, 256), 0)]
    save(sizes[-1], "icon.png")
    blobs = []
    for im in sizes:  # 크기마다 따로 그린 그림을 그대로 담는다
        b = io.BytesIO()
        im.save(b, "PNG")
        blobs.append(b.getvalue())
    at = 6 + 16 * len(sizes)
    head = struct.pack("<HHH", 0, 1, len(sizes))
    for im, b in zip(sizes, blobs):
        head += struct.pack("<BBBBHHII", im.size[0] % 256, im.size[1] % 256, 0, 0, 1, 32, len(b), at)
        at += len(b)
    (ART / "icon.ico").write_bytes(head + b"".join(blobs))
    return sizes


ALL = [sky, clouds, far, mid, street, walkers, roof, hero, veil, title, radio, ghouls, claw, icon]

if __name__ == "__main__":
    for f in ALL:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
