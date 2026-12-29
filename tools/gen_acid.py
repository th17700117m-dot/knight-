"""산성 침(art/acid.png): 바닥에 튀는 왕관, 남아서 마르는 웅덩이, 날아가는 덩어리.

방울들을 끈끈하게 이어 붙인 덩어리(메타볼)를 잘게 찍는다.
줄 0~1: 튀는 모습 10칸 x 2가지 (128x80, 바닥 가운데가 (64, 60)). 줄 2~4: 웅덩이 8칸 x 3가지 (96x44). 줄 5: 날아가는 덩어리 6칸 (48x24, 머리가 오른쪽)"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / "art"
LINE, DEEP, MID, LIT, SHINE = [np.array(c + (255,), np.uint8) for c in ((38, 12, 58), (92, 32, 142), (146, 62, 206), (192, 116, 240), (240, 216, 255))]
RATIO = 0.42
FLOOR = 0.54  # 웅덩이는 실제로 다치는 범위만큼 넓다


def paint(w, h, balls, dry=0.0):
    """balls: (x, y, 가로 반지름, 세로 반지름). 겹치면 서로 들러붙는다"""
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    f = np.zeros((h, w))
    top = np.zeros((h, w))
    for x, y, a, b in balls:
        if a < 0.35 or b < 0.35:
            continue
        d = ((xx - x) / a) ** 2 + ((yy - y) / b) ** 2
        g = np.clip(1.6 - d * 0.6, 0, None) ** 2
        f += g
        top += g * ((yy - y) / b + 0.5 * (xx - x) / a)
    on = f > 1.0
    out = np.zeros((h, w, 4), np.uint8)
    n = top / np.maximum(f, 1e-6)
    out[on] = MID
    out[on & (n > 0.34)] = DEEP
    out[on & (n < -0.3)] = LIT
    out[on & (n < -0.62) & (f > 1.12)] = SHINE
    pad = np.pad(on, 1)
    rim = on & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    out[rim & (f < 9)] = LINE
    # 한두 점짜리 방울은 선만 남지 않게 밝은 색으로
    lone = rim & ~(np.pad(on & ~rim, 1)[:-2, 1:-1] | np.pad(on & ~rim, 1)[2:, 1:-1] | np.pad(on & ~rim, 1)[1:-1, :-2] | np.pad(on & ~rim, 1)[1:-1, 2:])
    out[lone] = MID
    return out


def splash(seed):
    r = random.Random(seed)
    drops = []
    for i in range(30):
        a = i / 30 * math.tau + r.uniform(-0.1, 0.1)
        drops.append((a, r.uniform(34, 74), r.uniform(95, 205) * (1.12 if i % 3 == 0 else 0.7), r.uniform(1.5, 3.4)))
    out = []
    for k in range(10):
        t = 0.015 + k * 0.045
        balls = []
        crown = 7 + 34 * (1 - math.exp(-t * 9))
        high = 26 * math.sin(min(1.0, t / 0.26) * math.pi)
        for a, v, up, s in drops:
            x, y0 = 64 + math.cos(a) * (6 + v * t), 60 + math.sin(a) * (6 + v * t) * RATIO
            z = up * t - 0.5 * 760 * t * t
            if z > 0:
                vz = up - 760 * t
                long = 1 + min(1.1, abs(vz) / 170)
                balls.append((x, y0 - z, s * (1.15 - t), s * long * (1.15 - t)))
                if t < 0.17:  # 아직 바닥에서 이어진 가는 줄기
                    for j in (0.25, 0.5, 0.75):
                        balls.append((64 + math.cos(a) * (6 + v * t) * (0.85 + 0.15 * j), y0 - z * j, s * 0.62, s * 0.9))
            else:
                balls.append((x, y0, s * 1.2 * max(0.2, 1.3 - t * 2), s * 0.5))
        if high > 1:  # 벽처럼 솟은 얇은 막
            for i in range(26):
                a = i / 26 * math.tau
                balls.append((64 + math.cos(a) * crown * 0.72, 60 + math.sin(a) * crown * 0.72 * RATIO - high * 0.28, 2.4, 1.8 + high * 0.17))
        out.append(paint(128, 80, balls))
    return out


def puddle(seed):
    r = random.Random(seed * 31 + 5)
    waves = [(r.randint(2, 7), r.random() * 6.28, r.uniform(0.03, 0.085)) for _ in range(5)]
    arms = [(r.random() * 6.28, r.uniform(0.1, 0.2), r.uniform(0.08, 0.2)) for _ in range(6)]
    spots = [(r.random() * 6.28, r.uniform(1.0, 1.16), r.uniform(1.0, 2.4)) for _ in range(8)]
    bubbles = [(r.uniform(-0.62, 0.62), r.uniform(-0.6, 0.6), r.randint(0, 7), r.uniform(1.4, 2.8)) for _ in range(12)]
    out = []
    yy, xx = np.mgrid[0:44, 0:96] + 0.5
    dx, dy = (xx - 48) / 36, (yy - 22) / (36 * FLOOR)
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    edge = 0.8 + sum(k * np.sin(n * a + f) for n, f, k in waves)
    for at, wide, far in arms:
        off = np.abs((a - at + math.pi) % math.tau - math.pi)
        edge += far * np.clip(1 - off / wide, 0, 1) ** 1.5
    grain = np.random.RandomState(seed).rand(44, 96)
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(grain, (1, 1), (0, 1))) / 4
    for step in range(8):
        size = 0.72 if step == 0 else 1.0 if step < 5 else (0.86, 0.66, 0.42)[step - 5]
        k = d / (edge * size)
        if step >= 5:
            k = k + (grain - 0.5) * 0.9 * (step - 4) / 3  # 가장자리부터 얼룩덜룩하게 마른다
        on = k < 1
        for at, far, s in spots:
            on |= ((dx - math.cos(at) * far) * 36 / s) ** 2 + ((dy - math.sin(at) * far) * 36 * FLOOR / (s * 0.5)) ** 2 < 1 if step in (1, 2, 3, 4) else np.zeros_like(on)
        im = np.zeros((44, 96, 4), np.uint8)
        im[on] = DEEP
        im[on & (k < 0.8)] = MID
        up = np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1)
        im[on & ~up] = LINE
        # 위쪽 테에 맺힌 빛과 물결 한 줄
        lip = on & up & ~(np.roll(on, 2, 0) & np.roll(on, 3, 0))
        im[lip] = LIT
        wave = on & (np.abs(k - 0.5 - 0.05 * np.sin(a * 3 + step)) < 0.05) & (dy < 0.1) & (dx < 0.35)
        im[wave] = LIT
        for bx, by, when, s in bubbles:
            age = (step - when) % 4
            if step >= 7 or age > 2:
                continue
            x, y = 48 + bx * 34 * size, 22 + by * 34 * FLOOR * size
            e = np.hypot((xx - x) / s, (yy - y) / (s * 0.8))
            if age < 2:
                im[(e < 1) & on] = LIT if age else MID
                im[(e < 1) & (e > 0.62) & on] = LINE
                im[(np.hypot(xx - x + 0.6, yy - y + 0.6) < 0.75) & on] = SHINE
            else:
                im[(np.abs(e - 1.15) < 0.24) & on] = LIT
        if step >= 5:
            im[..., 3] = (im[..., 3] * (0.9, 0.75, 0.5)[step - 5]).astype(np.uint8)
        out.append(im)
    return out


def glob(i):
    p = i / 6 * math.tau
    balls = [(35 + 0.6 * math.sin(p), 12, 6.4 + 0.5 * math.cos(p), 6.0 - 0.5 * math.cos(p))]
    for j in range(1, 7):
        balls.append((35 - j * 4.6, 12 + math.sin(p + j * 1.2) * 0.5 * j ** 0.7, 4.6 - j * 0.52, 4.4 - j * 0.6))
    balls.append((5 + 2 * math.sin(p), 12 + 2 * math.cos(p), 1.4, 1.2))
    balls.append((24 + 2 * math.cos(p), 5 + math.sin(p), 1.3, 1.2))
    return paint(48, 24, balls)


if __name__ == "__main__":
    page = np.zeros((160 + 132 + 24, 1280, 4), np.uint8)
    for s in range(2):
        for i, im in enumerate(splash(s + 3)):
            page[s * 80:s * 80 + 80, i * 128:i * 128 + 128] = im
    for s in range(3):
        for i, im in enumerate(puddle(s)):
            page[160 + s * 44:204 + s * 44, i * 96:i * 96 + 96] = im
    for i in range(6):
        page[292:316, i * 48:i * 48 + 48] = glob(i)
    im = Image.fromarray(page.copy(), "RGBA")
    im.save(ART / "acid.png")
    b = Image.new("RGBA", im.size, (66, 68, 80, 255))
    b.alpha_composite(im)
    b.crop((0, 0, 960, 316)).resize((1920, 632), 0).save("/tmp/c.png")
