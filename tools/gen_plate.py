"""창과 버튼의 낡은 금속판에 얹는 도트: art/plate.png, 죽었을 때의 글씨: art/died.png.
한 도트가 논리 반 칸이다. 자리는 scripts/plate.gd 의 값과 같아야 한다"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from pixel import ART, blotch, noise, rgb

TW, TH = 512, 256  # 판 전체에 까는 얼룩과 긁힘
W, H = TW, TH + 160


def ink(a, m, col, alpha):
    a[m] = (*rgb(col), alpha)


def sheet():
    r = random.Random(3)
    yy, xx = np.mgrid[0:TH, 0:TW]
    a = np.zeros((TH, TW, 4), np.uint8)

    def wrap(size, seed):  # 이어 붙여도 티가 안 나게
        fx, fy = np.clip((xx - TW + 40) / 40, 0, 1), np.clip((yy - TH + 40) / 40, 0, 1)
        q = blotch(xx, yy, size, seed) * (1 - fx) + blotch(xx - TW, yy, size, seed) * fx
        p = blotch(xx, yy - TH, size, seed) * (1 - fx) + blotch(xx - TW, yy - TH, size, seed) * fx
        return q * (1 - fy) + p * fy
    v = 0.6 * wrap(34, 1) + 0.4 * wrap(9, 2)
    ink(a, v < 0.38, "#000000", 24)
    ink(a, v < 0.29, "#000000", 42)
    ink(a, v > 0.62, "#dfe6f0", 8)
    ink(a, v > 0.70, "#dfe6f0", 13)

    def dot(x, y, col, alpha):
        a[int(y) % TH, int(x) % TW] = (*rgb(col), alpha)
    for _ in range(46):  # 긁힘: 파인 줄 아래로 밝은 쇠가 보인다
        x, y, n = r.random() * TW, r.random() * TH, r.randint(7, 34)
        t = r.choice([-0.35, -0.3, -0.12, 0.08, 0.3, 0.55])
        for side in range(r.choice([1, 1, 2, 3])):
            sx, sy = x + side * r.randint(2, 6), y + side * 3
            for k in range(n - side * 4):
                if k in (0, n - side * 4 - 1) or r.random() > 0.12:
                    dot(sx + k, sy + k * t, "#c8d0da", 58 if 2 < k < n - 5 else 30)
                    dot(sx + k, sy + k * t + 1, "#000000", 70)
    for _ in range(170):  # 콕콕 파인 자리
        x, y = r.randrange(TW), r.randrange(TH)
        dot(x, y, "#000000", 105)
        dot(x + 1, y, "#000000", 70)
        dot(x, y + 1, "#dfe6f0", 38)
    for _ in range(26):  # 점점이 슨 녹
        x, y = r.random() * TW, r.random() * TH
        for _ in range(r.randint(3, 9)):
            dot(x + r.gauss(0, 3), y + r.gauss(0, 1.6), r.choice(["#7a4322", "#5a2f1a", "#96592c"]), 150)
    return a


def flake(w, h, seed):
    """칠이 벗겨져 쇠가 드러나고 둘레로 녹이 슬었다"""
    yy, xx = np.mgrid[0:h, 0:w]
    q = np.hypot((xx - w / 2 + 0.5) / (w / 2), (yy - h / 2 + 0.5) / (h / 2)) + (blotch(xx, yy, 5, seed) - 0.5) * 1.1 + (noise(xx, yy, seed) - 0.5) * 0.2
    a = np.zeros((h, w, 4), np.uint8)
    ink(a, q < 0.86, "#4a2a1a", 215)
    ink(a, q < 0.74, "#7a4524", 235)
    m = q < 0.6
    ink(a, m, "#6d747d", 255)
    ink(a, m & (blotch(xx, yy, 4, seed + 1) > 0.55), "#8b939d", 255)
    ink(a, m & ~np.roll(m, 1, 0), "#23262b", 255)
    ink(a, m & ~np.roll(m, -1, 0), "#b4bcc6", 255)
    ink(a, m & (noise(xx, yy, seed + 2) > 0.9), "#7a4524", 255)
    return a


def drip(w, h, seed):
    """위에서 흘러내린 녹물"""
    r = random.Random(seed)
    a = np.zeros((h, w, 4), np.uint8)
    for k in range(4):
        x, n = r.randint(1, w - 3), int(h * (0.35 + 0.6 * r.random()))
        for y in range(n):
            f = 1 - y / n
            a[y, x] = (*rgb("#8a4d26" if y < n * 0.3 else "#6a3a1f"), int(60 + 130 * round(f * 3) / 3))
            if y < n * 0.55:
                a[y, x + 1] = (*rgb("#54301d"), int(50 + 100 * round(f * 3) / 3))
    for x in range(w):
        for y in range(1 + int(3 * noise(x, seed, 4))):
            a[y, x] = (*rgb("#7a4322"), 200)
    return a


def bolt(seed):
    a = np.zeros((12, 12, 4), np.uint8)
    yy, xx = np.mgrid[0:12, 0:12]
    x, y = xx - 5.5, yy - 5.5
    ink(a, np.hypot(x, y - 0.7) < 5.4, "#000000", 120)
    ink(a, np.hypot(x, y) < 5.0, "#0b0c0e", 255)
    hexa = np.maximum(np.abs(x), np.abs(x) * 0.5 + np.abs(y) * 0.87) < 4.1
    ink(a, hexa, "#5b626b", 255)
    ink(a, hexa & (y < -1.6), "#8d959f", 255)
    ink(a, hexa & (y > 1.6), "#3b4047", 255)
    ink(a, np.hypot(x, y) < 1.9, "#737b85", 255)
    ink(a, (np.hypot(x, y) < 1.9) & (y > 0), "#4c525a", 255)
    ink(a, hexa & (noise(xx, yy, seed) > 0.82), "#7a4322", 255)
    a[3, 4] = (*rgb("#c5ccd5"), 255)
    return a


def rivet():
    a = np.zeros((6, 6, 4), np.uint8)
    yy, xx = np.mgrid[0:6, 0:6]
    r = np.hypot(xx - 2.5, yy - 2.5)
    ink(a, r < 3.0, "#0b0c0e", 220)
    ink(a, r < 2.0, "#5b626b", 255)
    a[1, 2] = a[2, 1] = a[1, 1] = (*rgb("#9aa2ac"), 255)
    a[1, 1, 3] = 0
    a[1, 1] = (*rgb("#0b0c0e"), 220)
    a[2, 2] = (*rgb("#828a94"), 255)
    return a


def weld(w, seed):
    """비늘처럼 겹친 용접 자국"""
    h = 9
    yy, xx = np.mgrid[0:h, 0:w]
    a = np.zeros((h, w, 4), np.uint8)
    ink(a, (np.abs(yy - 4) < 4.6) & (noise(xx, yy, seed) > 0.35), "#15120f", 110)
    for k, x in enumerate(range(3, w - 4, 4)):
        q = np.hypot((xx - x) / 3.6, (yy - 4 - round(noise(k, seed, 1))) / 2.9)
        ink(a, q < 1, "#33373d", 255)
        ink(a, q < 0.78, "#5d646d", 255)
        ink(a, (q < 0.78) & (yy < 4), "#8c949e", 255)
        ink(a, (q < 0.9) & (xx > x + 1), "#24272c", 255)
    return a


def dent(w, h, seed):
    yy, xx = np.mgrid[0:h, 0:w]
    q = np.hypot((xx - w / 2 + 0.5) / (w / 2), (yy - h / 2 + 0.5) / (h / 2)) + (blotch(xx, yy, 6, seed) - 0.5) * 0.5
    a = np.zeros((h, w, 4), np.uint8)
    ink(a, q < 0.8, "#000000", 60)
    ink(a, (q < 0.8) & (yy < h * 0.45), "#000000", 110)
    ink(a, (q < 0.5) & (yy > h * 0.5), "#dfe6f0", 22)
    ink(a, (q >= 0.72) & (q < 0.86) & (yy > h * 0.55), "#dfe6f0", 70)
    return a


def splat(w, h, seed):
    r = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w), bool)
    cx, cy = w * 0.55, h * 0.4
    ang = np.arctan2(yy - cy, xx - cx)
    m |= np.hypot(xx - cx, yy - cy) < h * (0.13 + 0.2 * noise(np.floor((ang + math.pi) * 3), seed, 7))
    for _ in range(34):
        t, l = r.random() * math.tau, h * (0.2 + 0.75 * r.random() ** 1.5)
        q = 0.7 + 3.2 * r.random() ** 3
        m |= np.hypot(xx - cx - math.cos(t) * l * 1.25, yy - cy - math.sin(t) * l * 0.8) < q
    for _ in range(4):
        x = int(cx + r.uniform(-9, 9))
        m[int(cy):int(cy + h * r.uniform(0.25, 0.5)), x:x + r.choice([1, 2])] = True
    a = np.zeros((h, w, 4), np.uint8)
    ink(a, m, "#5e1014", 225)
    ink(a, m & ~np.roll(m, -1, 0), "#300609", 235)
    ink(a, m & (blotch(xx, yy, 5, seed) > 0.6), "#7c181c", 230)
    return a


def plate():
    a = np.zeros((H, W, 4), np.uint8)
    a[:TH] = sheet()

    def lay(x, y, p):
        a[TH + y:TH + y + p.shape[0], x:x + p.shape[1]] = p
    for i in range(8):
        lay(i * 32, 0, flake(30, 14, 11 + i))
        lay(i * 32, 16, flake(18, 9, 31 + i))
        lay(256 + i * 16, 0, drip(12, 40, 51 + i))
        lay(i * 32, 28, dent(28, 14, 71 + i))
    lay(384, 0, bolt(1))
    lay(400, 0, bolt(2))
    lay(416, 0, rivet())
    lay(384, 16, weld(60, 5))
    lay(384, 28, weld(60, 6))
    lay(0, 48, splat(128, 100, 5))
    lay(128, 48, splat(128, 100, 8))
    Image.fromarray(a, "RGBA").save(ART / "plate.png")


def died():
    """메인 화면 제목과 같은 각진 글씨. 금이 가고 피가 흘러내린다"""
    from gen_menu import bands, blotch, edge, grid, octo, ramp, shade
    gw, st, top, base = 32, 10, 5, 53
    w, h = 7 * (gw + 5) + 22, 84
    m = Image.new("L", (w, h))
    d = ImageDraw.Draw(m)
    x = 5
    for c in "YOU DIED":
        r = x + gw - 1
        if c == " ":
            x += 18
            continue
        mid = (top + base) // 2
        if c == "Y":
            d.polygon([(x, top), (x + st, top), (x + gw // 2, mid - 5), (r - st, top), (r, top), (r, top + 10), (x + gw // 2 + 5, mid + 5), (x + gw // 2 + 5, base), (x + gw // 2 - 5, base), (x + gw // 2 - 5, mid + 5), (x, top + 10)], fill=255)
        elif c in "OU":
            octo(d, x, top, r, base, 7, 255)
            octo(d, x + st, top + st, r - st, base - st, 3, 0)
            if c == "U":
                d.rectangle([x, top, x + st, top + 9], fill=255)
                d.rectangle([r - st, top, r, top + 9], fill=255)
                d.rectangle([x + st, top - 1, r - st, top + 20], fill=0)
        elif c == "D":
            octo(d, x, top, r, base, 9, 255)
            octo(d, x + st, top + st, r - st, base - st, 4, 0)
            for y0, y1 in ((top, top + st - 1), (base - st + 1, base)):
                d.rectangle([x, y0, x + st, y1], fill=255)
        elif c == "I":
            d.rectangle([x + 4, top, r - 4, top + 8], fill=255)
            d.rectangle([x + 4, base - 8, r - 4, base], fill=255)
            d.rectangle([x + gw // 2 - 5, top, x + gw // 2 + 4, base], fill=255)
        elif c == "E":
            d.rectangle([x, top, x + st - 1, base], fill=255)
            d.rectangle([x, top, r - 1, top + st - 1], fill=255)
            d.rectangle([x, base - st + 1, r - 1, base], fill=255)
            d.rectangle([x, mid - 4, r - 7, mid + 5], fill=255)
        x += gw + 5
    g = np.array(m) > 0
    xx, yy = grid(w, h)
    lip = g & edge(~g)
    chip = lip & (blotch(xx, yy, 5, 40) > 0.66)
    chip |= g & (blotch(xx, yy, 6, 47) > 0.84) & edge(~(g & ~chip))
    g &= ~chip
    crack = np.zeros_like(g)
    r = random.Random(9)
    for _ in range(13):
        px, py = r.randint(8, w - 12), r.randint(6, 40)
        for _ in range(r.randint(9, 22)):
            if 0 <= px < w and 0 <= py < h:
                crack[py, px] = True
            px += r.choice([0, 0, 1, 1, -1])
            py += r.choice([0, 1, 1])
    out = np.zeros((h, w, 4), np.uint8)
    out[np.roll(np.roll(g, 2, 0), 2, 1)] = (4, 3, 4, 210)
    out[edge(g) | edge(g | edge(g))] = (8, 4, 5, 255)
    red = ["#5c0c12", "#8f141b", "#bd1f26", "#d83133", "#f0705f"]
    v = 0.66 + 0.45 * (blotch(xx, yy, 13, 2) - 0.5) + 0.3 * (blotch(xx, yy, 4, 3) - 0.5) - 0.25 * np.clip((yy - 20) / 34, 0, 1)
    t = 1 + bands(np.clip(v, 0, 1), 3)
    t[noise(xx // 2, yy, 6) > 0.965] = 1
    up, dn = g & ~np.roll(g, 1, 0), g & ~np.roll(g, -1, 0)
    t[up | (g & ~np.roll(g, 1, 1))] = 4
    t[dn | (g & ~np.roll(g, -1, 1))] = 0
    out[g] = np.dstack([ramp(red, t), np.full((h, w), 255)]).astype(np.uint8)[g]
    out[crack & g] = (30, 5, 8, 255)
    im = Image.fromarray(out, "RGBA")
    dd = ImageDraw.Draw(im)
    for px in range(8, w - 6):  # 아랫변에서 흘러내린 피
        if noise(px, 3, 12) < 0.84:
            continue
        col = np.where(g[:, px])[0]
        if len(col) == 0:
            continue
        y, ln, wd = col.max(), 4 + int(20 * noise(px, 4, 12) ** 2), 1 + int(noise(px, 5, 12) > 0.5)
        dd.rectangle([px - 1, y + 1, px + wd, y + 2 + ln], fill=(8, 4, 5, 255))
        dd.rectangle([px, y - 2, px + wd - 1, y + ln], fill=shade("#8f141b", 1))
        dd.rectangle([px, y + ln - 1, px + wd - 1, y + ln + 1], fill=shade("#bd1f26", 1))
        dd.point((px, y + ln), fill=shade("#f0705f", 1))
    im.save(ART / "died.png")
    print(im.size)


if __name__ == "__main__":
    plate()
    died()
