"""폭발이 남긴 바닥 자국(art/scorch.png)과 못(art/nail.png).

자국은 크기 셋(가로 줄), 모양 넷(세로 칸). 납작한 타원으로 그을리고, 가운데는 깨져서 조금 파였다. 색은 비치는 검정이라 어느 바닥에나 얹힌다."""
import math
import random
from pathlib import Path

from PIL import Image

ART = Path(__file__).resolve().parent.parent / "art"
CELL = (140, 64)
WIDE = (52, 84, 124)  # 자국의 폭
LOOKS = 4


def scorch(size, look):
    r = random.Random(size * 10 + look * 77 + 3)
    im = Image.new("RGBA", CELL)
    p = im.load()
    cx, cy = CELL[0] // 2, CELL[1] // 2
    rx, ry = WIDE[size] / 2, WIDE[size] * 0.2
    waves = [(r.randint(3, 9), r.random() * 6.28, r.uniform(0.03, 0.09)) for _ in range(5)]
    rays = [(r.random() * 6.28, r.uniform(0.05, 0.13), r.uniform(1.05, 1.5)) for _ in range(9 + size * 3)]

    def edge(a):
        e = 0.8 + sum(k * math.sin(n * a + f) for n, f, k in waves)
        for at, wide, far in rays:  # 바깥으로 튄 그을음 줄기
            off = abs((a - at + math.pi) % math.tau - math.pi)
            if off < wide:
                e = max(e, 0.8 + (far - 0.8) * (1 - off / wide))
        return e
    for y in range(CELL[1]):
        for x in range(CELL[0]):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(dx, dy)
            k = d / edge(math.atan2(dy, dx))
            n = r.random()
            if k < 1:
                if k > 0.86 and n < 0.45 or k > 0.7 and n < 0.12:
                    continue
                a = 172 if k < 0.42 else 132 if k < 0.68 else 82
                p[x, y] = (12, 10, 12, a) if n > 0.06 else (46, 40, 38, a)  # 재
            elif k < 1.35 and n < 0.035:
                p[x, y] = (12, 10, 12, 100)
    # 패인 가운데: 위쪽 안벽은 어둡고 아래쪽 턱은 밝다
    hx, hy = rx * 0.36, ry * 0.42
    ring = [r.uniform(0.78, 1.12) for _ in range(14)]
    for y in range(CELL[1]):
        for x in range(CELL[0]):
            dx, dy = (x + 0.5 - cx) / hx, (y + 0.5 - cy) / hy
            a = (math.atan2(dy, dx) % math.tau) / math.tau * 14
            e = ring[int(a) % 14] * (1 - a % 1) + ring[(int(a) + 1) % 14] * (a % 1)
            d = math.hypot(dx, dy) / e
            if d < 0.72:
                p[x, y] = (8, 7, 10, 235) if dy < 0.25 else (22, 19, 22, 235)
            elif d < 1.0:
                p[x, y] = (26, 23, 26, 235) if dy < -0.1 else (84, 78, 78, 235) if d > 0.86 else (52, 47, 49, 235)
    # 금
    for _ in range(5 + size * 2):
        a = r.random() * math.tau
        x, y = cx + math.cos(a) * hx, cy + math.sin(a) * hy
        for i in range(int(rx * r.uniform(0.4, 0.85))):
            x += math.cos(a)
            y += math.sin(a) * 0.45
            if r.random() < 0.3:
                a += r.uniform(-0.7, 0.7)
            ix, iy = int(x), int(y)
            if 0 <= ix < CELL[0] and 0 <= iy < CELL[1] - 1:
                p[ix, iy] = (6, 5, 8, 220)
                if r.random() < 0.5 and p[ix, iy + 1][3] < 230:
                    p[ix, iy + 1] = (92, 86, 86, 110)
    # 튀어나온 바닥 조각
    for _ in range(7 + size * 5):
        a, d = r.random() * math.tau, r.uniform(0.4, 1.12)
        x, y = int(cx + math.cos(a) * rx * d), int(cy + math.sin(a) * ry * d)
        w, h = r.choice(((2, 1), (3, 2), (2, 2), (4, 2), (1, 1)))
        tone = r.choice(((112, 106, 106), (92, 87, 90), (74, 70, 74)))
        for i in range(w):
            for j in range(h + 1):
                if 0 <= x + i < CELL[0] and 0 <= y + j < CELL[1]:
                    p[x + i, y + j] = (10, 9, 12, 210) if j == h else tone + (255,) if j else tuple(min(255, c + 26) for c in tone) + (255,)
    return im


def nail(big):
    """칸 64x17, 못 끝이 (60, 8). big: 녹슨 대못"""
    im = Image.new("RGBA", (64, 17))
    p = im.load()
    long, half = (46, 2) if big else (36, 1)
    tones = (("d08a58", "9a5230", "6a3420", "42201a") if big else ("f4f8ff", "b4becc", "788496", "465062"))
    tones = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,) for h in tones]
    r = random.Random(4)
    x1, y = 60, 8
    x0 = x1 - long + 1
    for x in range(x0, x1 + 1):
        left = x1 - x
        h = min(half, left * (half + 1) // 9)  # 뾰족한 끝
        for j in range(-h, h + 1):
            c = tones[0 if j == -h and h else 2 if j == h and h else 1]
            if big and r.random() < 0.2:
                c = (124, 118, 116, 255) if r.random() < 0.5 else tones[3]
            p[x, y + j] = c
        if h == 0 and left > 0:
            p[x, y] = tones[0]
    for n in (5, 8, 11):  # 머리 밑의 미끄럼 홈
        p[x0 + n, y] = tones[3]
    tall = 6 if big else 4
    for x in range(x0 - 3, x0):  # 납작한 머리
        for j in range(-tall, tall + 1):
            if abs(j) == tall and x != x0 - 2:
                continue
            p[x, y + j] = tones[0 if x == x0 - 3 or j < -tall + 2 else 1 if x == x0 - 2 else 2]
    out = im.copy()
    o = out.load()
    for yy in range(17):
        for x in range(64):
            if p[x, yy][3] == 0 and any(0 <= x + i < 64 and 0 <= yy + j < 17 and p[x + i, yy + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, yy] = (14, 12, 20, 255)
    return out


page = Image.new("RGBA", (CELL[0] * LOOKS, CELL[1] * 3))
for s in range(3):
    for k in range(LOOKS):
        page.paste(scorch(s, k), (k * CELL[0], s * CELL[1]))
page.save(ART / "scorch.png")
page = Image.new("RGBA", (64, 34))
page.paste(nail(False), (0, 0))
page.paste(nail(True), (0, 17))
page.save(ART / "nail.png")
