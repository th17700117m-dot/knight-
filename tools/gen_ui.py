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


def radio():
    im = Image.new("RGBA", (62, 56))
    d = ImageDraw.Draw(im)
    o = "#0b0b0e"
    d.line([(50, 18), (57, 1)], fill=o, width=3)
    d.line([(50, 18), (57, 1)], fill="#8b9098", width=1)
    d.rectangle((2, 16, 56, 52), fill=o)
    d.rectangle((3, 17, 55, 51), fill="#3a4033")
    d.rectangle((3, 17, 55, 19), fill="#59614c")
    d.rectangle((3, 48, 55, 51), fill="#272c23")
    for y in range(24, 45, 3):  # 스피커
        d.line([(7, y), (27, y)], fill="#14160f", width=1)
        d.line([(7, y + 1), (27, y + 1)], fill="#4c5441", width=1)
    d.rectangle((31, 23, 52, 32), fill=o)
    d.rectangle((32, 24, 51, 31), fill="#5a4a1e")
    for x in range(34, 51, 3):
        d.line([(x, 28 if x % 2 else 26), (x, 30)], fill="#d8b454")
    d.line([(44, 24), (44, 31)], fill="#e04030")
    for x in (36, 47):
        d.ellipse((x - 4, 36, x + 4, 44), fill=o)
        d.ellipse((x - 3, 37, x + 3, 43), fill="#7c828a")
        d.line([(x, 40), (x + 2, 38)], fill=o)
    for x, y in ((6, 20), (30, 47), (12, 47), (53, 46)):
        d.line([(x, y), (x + 3, y)], fill="#7a5236")
    d.point([(20, 22), (21, 23), (22, 23), (40, 47), (41, 46)], fill="#8c1a20")
    return im


def memo():
    im = Image.new("RGBA", (62, 56))
    a = np.zeros((56, 62, 4), np.uint8)
    yy, xx = np.mgrid[0:56, 0:62]
    u, v = xx - 4 - (yy * 0.1), yy - 4
    m = (u > 0) & (u < 48) & (v > 0) & (v < 44) & ~((u > 40) & (v > 36) & (u + v > 82))
    k = 0.9 + 0.12 * blotch(xx, yy, 8, 2)
    a[m, :3] = np.clip(np.array(rgb("#b5ab92")) * k[..., None], 0, 255)[m].astype(np.uint8)
    a[m, 3] = 255
    a[m & (np.abs(u - 24 - v * 0.05) < 0.6), :3] = rgb("#8d846e")
    for r in range(6):  # 흘려 쓴 글씨. 끝으로 갈수록 무너진다
        for x in range(5, 42 - (r * 7) % 11):
            if noise(x // 4, r, 6) > 0.2:
                y = int(8 + r * 6 + math.sin(x * 1.9 + r) * (1.0 + r * 0.25))
                ok = m[y, x + 5]
                if ok:
                    a[y, x + 5, :3] = rgb("#3a3430") if r < 4 else rgb("#6e141a")
    q = np.hypot(xx - 42, yy - 34) / 11 + (blotch(xx, yy, 4, 7) - 0.5)
    b = m & (q < 0.75)
    a[b, :3] = (a[b, :3] * 0.3 + np.array(rgb("#7a141a")) * 0.7).astype(np.uint8)
    p = np.pad(m, 1)
    edge = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m
    a[edge] = (*rgb("#0b0b0e"), 255)
    return Image.fromarray(a, "RGBA")


if __name__ == "__main__":
    paper().save(ART / "pause_map.png")
    out = Image.new("RGBA", (124, 56))
    out.paste(radio(), (0, 0))
    out.paste(memo(), (62, 0))
    out.save(ART / "pause_props.png")
