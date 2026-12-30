"""산성 침(art/acid.png): 바닥에 튀는 왕관, 남아서 마르는 웅덩이, 날아가는 덩어리.

방울들을 끈끈하게 이어 붙인 덩어리(메타볼)를 잘게 찍는다.
줄 0~1: 튀는 모습 10칸 x 2가지 (128x80, 바닥 가운데가 (64, 60)). 줄 2~4: 웅덩이 8칸 x 3가지 (96x44). 줄 5: 날아가는 덩어리 6칸 (48x24, 머리가 오른쪽)"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / "art"
LINE, DEEP, MID, LIT, SHINE = [np.array(c + (255,), np.uint8) for c in ((20, 9, 28), (58, 26, 82), (98, 46, 132), (150, 88, 186), (222, 196, 236))]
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
    tooth = [r.uniform(0.35, 1.0) * (1.25 if i % 4 == 0 else 0.8) for i in range(30)]
    out = []
    for k in range(10):
        t = 0.015 + k * 0.045
        balls = []
        crown = 7 + 34 * (1 - math.exp(-t * 9))
        high = 30 * math.sin(min(1.0, t / 0.27) * math.pi)
        for a, v, up, s in drops:
            x, y0 = 64 + math.cos(a) * (6 + v * t), 60 + math.sin(a) * (6 + v * t) * RATIO
            z = up * t - 0.5 * 760 * t * t
            if z > 0:
                vz = up - 760 * t
                long = 1 + min(1.3, abs(vz) / 150)
                balls.append((x, y0 - z, s * 0.86 * (1.15 - t), s * long * (1.15 - t)))
            else:  # 바닥에 납작하게 퍼진 방울
                balls.append((x, y0, s * 1.5 * max(0.2, 1.2 - t * 2), s * 0.42))
        if high > 1:  # 바깥으로 벌어지는 얇은 막. 끝은 들쭉날쭉한 혀로 찢어진다
            for i in range(30):
                a = i / 30 * math.tau
                tall = high * tooth[i] * (1.0 if math.sin(a) > -0.2 else 0.72)
                for j in range(5):
                    q = j / 4
                    far = crown * (0.62 + 0.2 * q)
                    balls.append((64 + math.cos(a) * far, 60 + math.sin(a) * far * RATIO - tall * q, 2.3 - 1.3 * q, 2.2 - 0.6 * q))
        out.append(paint(128, 80, balls))
    return out


def cloud(r, w, h, size):
    """이어진 얼룩 0~1"""
    gw, gh = w // size[0] + 3, h // size[1] + 3
    g = np.array([[r.random() for _ in range(gw)] for _ in range(gh)])
    y, x = np.mgrid[0:h, 0:w]
    fx, fy = (x % size[0]) / size[0], (y % size[1]) / size[1]
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    i, j = y // size[1], x // size[0]
    return (g[i, j] * (1 - fx) + g[i, j + 1] * fx) * (1 - fy) + (g[i + 1, j] * (1 - fx) + g[i + 1, j + 1] * fx) * fy


def puddle(seed):
    """바닥을 녹이며 납작하게 퍼진 웅덩이. 녹아 꺼진 자리가 먼저 있고, 그 안에 묽은 침이 고여 천장의 빛을 되비춘다"""
    r = random.Random(seed * 31 + 12)
    w, h = 96, 44
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    dx, dy = (xx - 48) / 36, (yy - 22) / (36 * FLOOR)
    d = np.hypot(dx, dy)
    big, mid, fine = cloud(r, w, h, (22, 9)), cloud(r, w, h, (9, 4)), cloud(r, w, h, (4, 2))
    land = d + (big - 0.5) * 0.62 + (mid - 0.5) * 0.3 + (fine - 0.5) * 0.12  # 1보다 작으면 녹은 자리
    deep = land + (cloud(r, w, h, (13, 6)) - 0.5) * 0.34
    spots = [(r.random() * 6.28, r.uniform(1.0, 1.22), r.uniform(1.3, 3.4)) for _ in range(10)]
    bubbles = [(r.uniform(-0.6, 0.6), r.uniform(-0.55, 0.55), r.randint(0, 7), r.choice((1, 1, 2, 2, 3))) for _ in range(13)]
    gleam = [(r.uniform(-0.62, 0.5), r.uniform(-0.62, 0.5), r.randint(5, 15), r.randint(0, 3)) for _ in range(11)]
    grit = np.random.RandomState(seed).rand(h, w)
    shift = lambda m, y, x: np.roll(m, (y, x), (0, 1))
    out = []
    for step in range(8):
        size = 0.7 if step == 0 else 0.93
        burn = land < size
        for at, far, s in spots:
            if step > 0:
                burn |= ((dx - math.cos(at) * far) * 36 / s) ** 2 + ((dy - math.sin(at) * far) * 36 * FLOOR / max(0.6, s * 0.42)) ** 2 < 1
        level = size - 0.1 - (0, 0, 0, 0, 0, 0.2, 0.4, 0.62)[step]  # 마르면서 깊은 곳에만 남는다
        wet = burn & (deep < level)
        im = np.zeros((h, w, 4), np.uint8)
        im[burn] = (14, 9, 17, 205)
        im[burn & (grit < 0.16)] = (44, 32, 48, 215)
        lip = shift(burn, 1, 0) & ~burn  # 녹은 자리의 아래쪽 턱에만 빛이 걸린다
        im[lip & (mid > 0.36)] = (104, 90, 108, 170)
        im[wet] = DEEP
        im[wet & (deep < level - 0.32)] = MID
        im[wet & ~shift(wet, 1, 0)] = LINE  # 위쪽은 턱의 그늘
        im[wet & shift(~wet, 2, 0) & shift(wet, 1, 0) & (fine > 0.35)] = LINE
        im[wet & ~shift(wet, -1, 0) & (mid > 0.42)] = MID  # 아래쪽 물 끝의 얇은 빛
        if step < 7:
            for gx, gy, long, when in gleam:  # 젖은 반사: 끊긴 가로줄이 일렁인다
                x0, y = int(48 + gx * 36) + (step + when) % 3, int(22 + gy * 36 * FLOOR)
                for j in range(long - (step + when) % 2 * 2):
                    if 0 <= x0 + j < w and 0 <= y < h and wet[y, x0 + j] and not (im[y, x0 + j] == LINE).all() and (j + when) % 7 != 5:
                        im[y, x0 + j] = SHINE if when == step % 4 and 1 < j < long * 0.45 else LIT
            for bx, by, when, s in bubbles:
                age = (step - when) % 4
                x, y = int(48 + bx * 34), int(22 + by * 34 * FLOOR)
                if age > 2 or not wet[y, x]:
                    continue
                if age == 2:  # 터지며 남는 고리
                    for u, v in ((-s, 0), (s, 0), (-s + 1, -1), (s - 1, -1), (0, 1)):
                        if wet[y + v, x + u]:
                            im[y + v, x + u] = LIT
                    continue
                z = max(1, s - (1 - age))
                for v in range(-z, z + 1):
                    for u in range(-z, z + 1):
                        q = math.hypot(u, v * 1.15)
                        if q <= z + 0.3 and wet[y, x]:
                            im[y + v, x + u] = LINE if q > z - 0.6 and z > 1 else LIT if u + v < 0 else MID
                im[y - (z > 1), x - (z > 1)] = SHINE
        if step >= 6:
            im[..., 3] = (im[..., 3] * (0.86, 0.6)[step - 6]).astype(np.uint8)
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
