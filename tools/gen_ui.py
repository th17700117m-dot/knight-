"""일시정지 창의 구겨진 서울 지도와 소품: art/pause_map.png, art/pause_props.png"""
import math

import numpy as np
from PIL import Image, ImageDraw

from pixel import ART, blotch, noise, rgb

W, H = 212, 176
RIVER = [(-6, 74), (20, 70), (46, 80), (72, 96), (100, 98), (124, 84), (150, 74), (176, 82), (220, 66)]


def smooth(pts, n=12):
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


def paper():
    yy, xx = np.mgrid[0:H, 0:W]
    base = np.array(rgb("#8a7a5c"), float)
    k = 0.8 + 0.22 * blotch(xx, yy, 34, 3) + 0.1 * np.round(blotch(xx, yy, 9, 5) * 3) / 3
    im = Image.fromarray(np.clip(base * k[..., None], 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    river = smooth(RIVER)
    d.line(river, fill=rgb("#4c5a58"), width=19)
    d.line(river, fill=rgb("#5f7572"), width=15)
    d.line([(x + 2, y - 3) for x, y in river], fill=rgb("#6f8681"), width=2)
    wet = np.array(Image.new("1", (W, H)))
    m = Image.new("1", (W, H))
    ImageDraw.Draw(m).line(river, fill=1, width=23)
    wet = np.array(m)
    streets = Image.new("L", (W, H))
    s = ImageDraw.Draw(streets)
    for i in range(-4, 17):  # 골목과 큰길
        x = i * 17 + 4 * math.sin(i * 2.1)
        s.line([(x, -4), (x + 26, H + 4)], fill=110 if i % 3 else 220, width=1 if i % 3 else 2)
    for i in range(12):
        y = i * 16 + 3 * math.sin(i * 1.7)
        s.line([(-4, y + 8), (W + 4, y - 12)], fill=110 if i % 4 else 220, width=1 if i % 4 else 2)
    px = np.array(im).astype(float)
    g = np.array(streets)
    px[(g == 110) & ~wet] *= 0.84
    px[(g == 220) & ~wet] = px[(g == 220) & ~wet] * 0.55 + np.array(rgb("#b8a67c")) * 0.45
    for n in range(150):  # 건물 자리
        x, y = int(noise(n, 1, 8) * W), int(noise(n, 2, 8) * H)
        w, h = 3 + int(noise(n, 3, 8) * 6), 3 + int(noise(n, 4, 8) * 5)
        if not wet[max(0, y - 1):y + h + 1, max(0, x - 1):x + w + 1].any():
            px[y:y + h, x:x + w] *= 0.8 if n % 4 else 0.62
    im = Image.fromarray(px.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1 in ((62, 74, 66, 116), (120, 68, 128, 104), (170, 64, 174, 98)):  # 다리. 가운데 것은 끊겼다
        d.line([(x0, y0), (x1, y1)], fill=rgb("#c9b98e"), width=3)
        d.line([(x0 + 2, y0), (x1 + 2, y1)], fill=rgb("#4a4234"), width=1)
    d.line(smooth(RIVER)[70:73], fill=rgb("#5f7572"), width=6)
    px = np.array(im).astype(float)
    # 접힌 자국과 구김: 한쪽은 밝고 한쪽은 어둡다
    for a, b, c in ((1, 0, 70), (1, 0.03, 144), (0.02, 1, 60), (-0.04, 1, 118)):
        v = a * xx + b * yy - c
        px[np.abs(v) < 0.6] *= 0.62
        px[(v > 0.6) & (v < 2.2)] *= 1.13
        px[(v < -0.6) & (v > -9)] *= 0.93
    for n in range(26):
        x, y, t, l = noise(n, 5, 2) * W, noise(n, 6, 2) * H, noise(n, 7, 2) * math.tau, 10 + noise(n, 8, 2) * 26
        for k in range(int(l)):
            qx, qy = int(x + math.cos(t) * k + 2 * math.sin(k * 0.2)), int(y + math.sin(t) * k)
            if 0 <= qx < W - 1 and 0 <= qy < H - 1:
                px[qy, qx] *= 0.82
                px[qy + 1, qx] *= 1.08
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    px *= np.clip(0.62 + np.round(edge / 5) * 0.13, 0, 1)[..., None]
    # 핏자국
    for cx, cy, r, sd in ((186, 146, 21, 4), (22, 30, 12, 9)):
        q = np.hypot(xx - cx, (yy - cy) * 1.2) / r + (blotch(xx, yy, 5, sd) - 0.5) * 0.9
        px[q < 0.8] = px[q < 0.8] * 0.35 + np.array(rgb("#5e1016")) * 0.6
        px[(q >= 0.8) & (q < 0.92)] = px[(q >= 0.8) & (q < 0.92)] * 0.3 + np.array(rgb("#3c0a10")) * 0.7
    tear = edge < 1.2 + 3.4 * noise(xx // 5, yy // 5, 12) ** 3
    out = np.dstack([np.clip(px, 0, 255).astype(np.uint8), np.where(tear, 0, 255).astype(np.uint8)])
    return Image.fromarray(out, "RGBA")


BIG = 4  # 화면이 커도 점이 또렷하게 크게 저장한다
RADIO, CAL = (128, 122), (152, 146)  # 반 점 크기로 그린다
CELL, GRID, SKEW = (19, 21), (9, 31), (0.05, 0.03)  # pause_map.gd 의 값과 같아야 한다
DIGITS = ["0110 1001 1001 1001 1001 1001 0110", "0010 0110 0010 0010 0010 0010 0111", "0110 1001 0001 0010 0100 1000 1111",
          "1110 0001 0001 0110 0001 0001 1110", "0010 0110 1010 1010 1111 0010 0010", "1111 1000 1110 0001 0001 1001 0110",
          "0110 1000 1000 1110 1001 1001 0110", "1111 0001 0010 0010 0100 0100 0100", "0110 1001 1001 0110 1001 1001 0110",
          "0110 1001 1001 0111 0001 0001 0110"]


def radio():
    """찌그러지고 칠이 벗겨진 야전 무전기"""
    im = Image.new("RGBA", RADIO)
    d = ImageDraw.Draw(im)
    o, dark, low, mid, top, bare = "#0b0b0e", "#23281f", "#30362a", "#414935", "#5d6749", "#8f9484"

    def screw(x, y, tilt):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=o)
        d.rectangle((x - 1, y - 1, x + 1, y + 1), fill="#7f8577")
        d.line([(x - 1, y - tilt), (x + 1, y + tilt)], fill="#2a2d28")
    # 마디마디 뽑은 안테나
    pts = [(103, 38), (107, 26), (111, 14), (115, 2)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        d.line([p, q], fill=o, width=7 - i)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        d.line([p, q], fill="#6d737c", width=4 - i)
        d.line([p, q], fill="#c3c8ce", width=1)
        d.rectangle((q[0] - 2, q[1] - 1, q[0] + 2, q[1]), fill="#9aa0a8")
    d.ellipse((112, 0, 118, 5), fill=o)
    d.ellipse((113, 1, 117, 4), fill="#a62a26")
    d.rectangle((97, 32, 109, 40), fill=o)
    d.rectangle((99, 34, 107, 40), fill="#4a4f55")
    d.line([(99, 34), (107, 34)], fill="#7a8088")
    # 천 손잡이
    d.line([(20, 37), (24, 27), (76, 27), (80, 37)], fill=o, width=8, joint="curve")
    d.line([(20, 37), (24, 27), (76, 27), (80, 37)], fill="#5a4a34", width=5, joint="curve")
    d.line([(24, 25), (76, 25)], fill="#7d6949")
    for x in range(26, 76, 5):
        d.point((x, 27), fill="#33291c")
        d.point((x + 1, 27), fill="#33291c")
    for x in (17, 77):
        d.rectangle((x - 2, 32, x + 8, 40), fill=o)
        d.rectangle((x, 34, x + 6, 40), fill="#747a72")
        d.line([(x, 34), (x + 6, 34)], fill="#a9afa5")
    # 몸통. 왼쪽 위와 오른쪽 아래 귀퉁이가 찌그러졌다
    shell = [(9, 40), (14, 37), (112, 37), (117, 42), (117, 100), (113, 104), (112, 109), (106, 112), (12, 112), (6, 107), (6, 58), (8, 54), (6, 49)]
    d.polygon(shell, fill=o)
    inner = [(10, 41), (15, 39), (111, 39), (115, 43), (115, 99), (111, 103), (110, 107), (105, 110), (13, 110), (8, 106), (8, 59), (10, 54), (8, 49)]
    d.polygon(inner, fill=mid)
    d.polygon([(10, 41), (15, 39), (111, 39), (115, 43), (112, 45), (12, 45)], fill=top)
    d.line([(15, 39), (111, 39)], fill="#7f8a66")
    d.polygon([(8, 98), (115, 98), (111, 103), (110, 107), (105, 110), (13, 110), (8, 106)], fill=low)
    d.line([(12, 109), (105, 109)], fill=dark)
    d.rectangle((111, 46, 115, 98), fill=low)
    d.line([(8, 59), (8, 98)], fill=top)
    d.line([(9, 47), (110, 47)], fill=low)
    d.line([(9, 97), (110, 97)], fill=dark)
    d.polygon([(8, 50), (13, 53), (10, 58)], fill=low)  # 움푹한 자국
    d.line([(13, 53), (10, 59)], fill=top)
    # 스피커: 테 안에 구멍 뚫린 철망
    d.rectangle((13, 51, 57, 94), fill=o)
    d.rectangle((14, 52, 56, 93), fill=low)
    d.line([(14, 93), (56, 93)], fill=top)
    d.rectangle((17, 55, 53, 90), fill="#1a1d17")
    for j, y in enumerate(range(56, 90, 3)):
        for x in range(18 + (j % 2) * 2, 53, 4):
            edge = math.hypot(x - 35, y - 72) > 15
            d.rectangle((x, y, x + 1, y), fill="#454b3d" if edge else "#6b7361")
            d.point((x, y + 1), fill="#08090a")
    d.polygon([(38, 74), (46, 70), (49, 79), (42, 84)], fill="#0a0a0c")  # 찢긴 곳
    d.line([(38, 74), (46, 70)], fill="#8b927f")
    d.line([(42, 84), (49, 79)], fill="#57604d")
    for x, y, t in ((16, 54, 1), (54, 54, 0), (16, 91, 0), (54, 91, 1)):
        d.point((x, y), fill="#a3a996")
    # 주파수 창
    d.rectangle((62, 50, 108, 72), fill=o)
    d.rectangle((63, 51, 107, 71), fill="#6f766a")
    d.line([(63, 51), (107, 51)], fill="#9ba291")
    d.rectangle((65, 53, 105, 69), fill=o)
    d.rectangle((66, 54, 104, 68), fill="#6a4c16")
    d.rectangle((69, 55, 101, 66), fill="#94691d")
    d.rectangle((76, 56, 95, 64), fill="#bd8a2a")
    for i, x in enumerate(range(68, 104, 3)):
        d.line([(x, 55), (x, 60 if i % 3 == 0 else 57)], fill="#2d1d08")
    for x, n in ((71, 8), (80, 9), (89, 1), (93, 0)):  # 눈금 숫자
        for r, bits in enumerate(DIGITS[n].split()[::2]):
            for c in (0, 1, 3):
                if bits[c] == "1":
                    d.point((x + min(c, 2), 62 + r), fill="#2d1d08")
    d.line([(66, 67), (104, 67)], fill="#4a330e")
    d.line([(90, 54), (90, 68)], fill="#e8402e")
    d.line([(91, 54), (91, 68)], fill="#8c1c18")
    d.line([(68, 66), (77, 55)], fill="#e6c375")  # 유리에 비친 빛
    d.line([(70, 66), (79, 55)], fill="#c79a45")
    # 다이얼 두 개. 둘레에 눈금
    for cx, turn in ((73, -2.2), (97, -0.7)):
        for k in range(9):
            a = math.pi * (0.75 + k * 1.5 / 8)
            d.point((round(cx + math.cos(a) * 11), round(85 + math.sin(a) * 11)), fill="#c9c4a4" if k % 4 else "#d8604a")
        d.ellipse((cx - 9, 77, cx + 9, 95), fill=o)
        d.ellipse((cx - 8, 77, cx + 8, 93), fill="#4b5057")
        for k in range(12):
            a = k / 12 * math.tau
            d.point((round(cx + math.cos(a) * 7), round(85 + math.sin(a) * 7)), fill="#1d2024")
        d.ellipse((cx - 5, 80, cx + 5, 90), fill="#7d838b")
        d.arc((cx - 5, 80, cx + 5, 90), 180, 300, fill="#c0c5cb")
        d.line([(cx, 85), (round(cx + math.cos(turn) * 6), round(85 + math.sin(turn) * 6))], fill="#f0e6c8", width=2)
    # 불빛과 스위치
    d.rectangle((106, 77, 110, 81), fill=o)
    d.rectangle((107, 78, 109, 80), fill="#5c1814")
    d.rectangle((106, 86, 110, 94), fill=o)
    d.rectangle((107, 87, 109, 90), fill="#b9bec4")
    for x, y, t in ((12, 43, 1), (110, 43, 0), (13, 104, 1), (104, 104, 0)):
        screw(x, y, t)
    # 칠이 벗겨져 드러난 쇠와 녹
    for x, y, w, h in ((26, 40, 7, 1), (29, 41, 3, 1), (90, 39, 5, 2), (8, 70, 1, 8), (9, 72, 1, 3), (113, 60, 2, 6), (40, 108, 9, 1), (43, 107, 4, 1), (74, 100, 3, 1), (109, 99, 4, 3), (59, 49, 2, 1)):
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=bare)
    for x, y, h in ((27, 42, 4), (31, 42, 2), (91, 41, 5), (94, 41, 3), (63, 73, 7), (107, 73, 3), (44, 109, 1), (22, 99, 6), (24, 99, 3), (110, 102, 4)):
        d.line([(x, y), (x, y + h)], fill="#7a4a2b")
        d.point((x, y), fill="#a8683a")
    for p, q in (((30, 101), (48, 104)), ((58, 80), (62, 92)), ((82, 103), (96, 101))):
        d.line([p, q], fill="#59634a")
        d.line([(p[0], p[1] + 1), (q[0], q[1] + 1)], fill=dark)
    # 손때처럼 문질러진 피
    rng = np.random.default_rng(4)
    for x, y, w in ((78, 99, 13), (76, 101, 17), (80, 103, 11), (47, 48, 6), (45, 50, 9)):
        for k in range(w):
            if rng.random() < 0.82:
                d.point((x + k, y + (k // 5) % 2), fill="#7a141a" if rng.random() < 0.6 else "#a02026")
    for x, y, h in ((82, 104, 6), (89, 103, 3), (49, 51, 7)):
        d.line([(x, y), (x, y + h)], fill="#7a141a")
    return im


def slope(x, y):
    """비스듬히 놓인 종이 위의 자리"""
    return x + y * SKEW[0], y + x * SKEW[1]


def stamp(a, x, y, text, col):
    for ch in str(text):
        for r, bits in enumerate(DIGITS[int(ch)].split()):
            for c, b in enumerate(bits):
                if b == "1":
                    a[y + r, x + c, :3] = rgb(col)
        x += 5


def calendar():
    """구겨진 30일 달력. 지난 날과 오늘 표시는 pause_map.gd 가 덧그린다"""
    w, h = CAL
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    v = (yy - 3 - (xx - 2) * SKEW[1])
    u = xx - 2 - v * SKEW[0]
    pw, ph = 140, 137
    m = (u >= 0) & (u < pw) & (v >= 0) & (v < ph)
    m &= ~((u > pw - 15) & (v > ph - 13) & (u - pw + 15 + v - ph + 13 > 13))  # 찢긴 귀퉁이
    m &= ~((v > ph - 2 - 3 * noise(xx.astype(int) // 4, xx.astype(int) * 0, 5)))
    k = 0.94 + 0.14 * (blotch(xx, yy, 14, 2) - 0.5)
    shades = np.digitize(k, [0.9, 0.95])  # 색은 네 가지로 끊는다
    px = np.array([rgb("#a69b7e"), rgb("#b7ac8f"), rgb("#c4ba9d")], float)[shades]
    for line, side in ((u - 48 + (v - 60) * 0.12, 1), (v - 66 - (u - 60) * 0.1, 1), (u - 104 - (v - 40) * 0.22, -1), (v - 108 + (u - 90) * 0.2, -1)):  # 접힌 자국
        px[np.abs(line) < 0.6] = rgb("#8f8569")
        px[(line * side > 0.6) & (line * side < 1.7)] = rgb("#d6cdb2")
        px[(line * side > -3.4) & (line * side < -0.6)] *= 0.95
    head = (v >= 4) & (v < 22) & (u >= 4) & (u < pw - 4)
    px[head] = np.where((blotch(xx, yy, 5, 9) > 0.62)[..., None], np.array(rgb("#8a4438")), np.array(rgb("#74302a")))[head]
    px[head & (v < 5)] = rgb("#a3574a")
    a = np.zeros((h, w, 4), np.uint8)
    a[..., :3] = np.clip(px, 0, 255)
    a[m, 3] = 255
    for c in range(8):  # 칸
        for y in range(GRID[1] - 3, GRID[1] - 3 + CELL[1] * 5 + 1):
            if y - GRID[1] + 3 > CELL[1] * 5 or (c > 2 and y > GRID[1] - 3 + CELL[1] * 5):
                continue
            x_, y_ = slope(GRID[0] - 4 + c * CELL[0], y)
            if noise(c * 9, y // 3, 3) > 0.12:
                a[round(y_) + 3, round(x_), :3] = rgb("#877d64")
    for r in range(6):
        for x in range(GRID[0] - 4, GRID[0] - 4 + CELL[0] * 7 + 1):
            x_, y_ = slope(x, GRID[1] - 3 + r * CELL[1])
            if noise(x // 3, r * 7, 8) > 0.12:
                a[round(y_) + 3, round(x_), :3] = rgb("#877d64")
    for n in range(1, 31):
        x, y = slope(GRID[0] + (n - 1) % 7 * CELL[0], GRID[1] + (n - 1) // 7 * CELL[1])
        stamp(a, round(x) + (3 if n < 10 else 0), round(y) + 3, n, "#7a2620" if (n - 1) % 7 == 0 else "#2f2a26")
    im = Image.fromarray(a, "RGBA")
    d = ImageDraw.Draw(im)
    for k in range(7):  # 머리띠의 요일 자리: 짧은 줄
        x, y = slope(GRID[0] + 2 + k * CELL[0], 11)
        d.line([(x, y + 3), (x + 6, y + 3)], fill="#d9c9a6")
        d.line([(x + 1, y + 5), (x + 5, y + 5)], fill="#b79a7e")
    # 30일: 파란 펜으로 두 번 두르고, 남은 칸에 구조 헬기를 그려 뒀다
    x, y = slope(GRID[0] + CELL[0], GRID[1] + 4 * CELL[1])
    x, y = round(x) + 4, round(y) + 6
    pen = "#234a86"
    d.ellipse((x - 9, y - 8, x + 9, y + 8), outline=pen)
    d.ellipse((x - 10, y - 7, x + 8, y + 9), outline=pen)
    d.line([(x + 12, y), (x + 21, y - 1)], fill=pen, width=1)
    d.line([(x + 18, y - 4), (x + 22, y - 1), (x + 18, y + 3)], fill=pen)
    hx, hy = x + 45, y + 1
    d.line([(hx - 16, hy - 9), (hx + 17, hy - 10)], fill=pen, width=2)
    d.line([(hx, hy - 9), (hx, hy - 5)], fill=pen, width=2)
    d.ellipse((hx - 11, hy - 5, hx + 9, hy + 6), outline=pen, width=2)
    d.line([(hx - 9, hy + 1), (hx - 2, hy + 1), (hx - 2, hy - 4)], fill=pen)
    d.line([(hx + 8, hy - 1), (hx + 25, hy - 4)], fill=pen, width=2)
    d.line([(hx + 24, hy - 8), (hx + 27, hy)], fill=pen, width=2)
    d.line([(hx - 11, hy + 9), (hx + 9, hy + 9)], fill=pen, width=2)
    d.line([(hx - 6, hy + 6), (hx - 6, hy + 9)], fill=pen)
    d.line([(hx + 4, hy + 6), (hx + 4, hy + 9)], fill=pen)
    # 핀 두 개와 핏자국
    for x, y in ((22, 5), (120, 8)):
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#0b0b0e")
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#8a9098")
        d.point((x - 1, y - 1), fill="#e4e7ea")
    a = np.array(im)
    q = np.hypot(xx - 128, yy - 118) / 24 + (blotch(xx, yy, 5, 7) - 0.5) * 0.9
    wet = (a[..., 3] > 0) & (q < 0.55)
    a[wet, :3] = (a[wet, :3] * 0.35 + np.array(rgb("#7a141a")) * 0.65).astype(np.uint8)
    solid = a[..., 3] > 0
    p = np.pad(solid, 1)
    edge = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~solid
    a[edge] = (*rgb("#0b0b0e"), 255)
    return Image.fromarray(a, "RGBA")


def cross(seed):
    """손가락으로 그은 핏빛 X"""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (24, 24))
    d = ImageDraw.Draw(im)
    j = lambda n=2: int(rng.integers(-n, n + 1))
    for p, q in (((4 + j(1), 4 + j()), (19 + j(1), 18 + j())), ((19 + j(1), 4 + j()), (4 + j(1), 19 + j()))):
        mid = ((p[0] + q[0]) // 2 + j(1), (p[1] + q[1]) // 2 + j(1))
        d.line([p, mid, q], fill="#6e0f17", width=4)
        d.line([p, mid, q], fill="#a81c24", width=2)
        d.ellipse((p[0] - 2, p[1] - 2, p[0] + 1, p[1] + 1), fill="#a81c24")
        d.point((p[0] - 1, p[1] - 1), fill="#d8574c")
    if seed % 2:
        d.line([(6, 19), (6, 22)], fill="#6e0f17")
    a = np.array(im)
    dry = (rng.random((24, 24)) < 0.1) & (a[..., 3] > 0)
    a[dry, 3] = 0
    return Image.fromarray(a, "RGBA")


def ring():
    """오늘을 두른 빨간 동그라미"""
    im = Image.new("RGBA", (28, 28))
    d = ImageDraw.Draw(im)
    d.ellipse((2, 4, 24, 23), outline="#c3202a", width=2)
    d.arc((4, 2, 26, 24), 200, 80, fill="#e2433c", width=2)
    d.line([(24, 8), (27, 3)], fill="#c3202a", width=2)
    return im


if __name__ == "__main__":
    paper().save(ART / "pause_map.png")
    out = Image.new("RGBA", (RADIO[0] + CAL[0], CAL[1] + 28))
    out.paste(radio(), (0, 0))
    out.paste(calendar(), (RADIO[0], 0))
    for i in range(6):
        out.paste(cross(i), (i * 24, CAL[1]))
    out.paste(ring(), (144, CAL[1]))
    out.resize((out.width * BIG, out.height * BIG), 0).save(ART / "pause_props.png")
