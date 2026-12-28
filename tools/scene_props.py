"""바닥에 놓는 바리케이드와 철조망. gen_scenes.py 가 부른다. 길의 깊이를 가로질러 놓인 것을 비스듬히 내려다본 모습이다."""
import math
import random

import numpy as np
from PIL import Image

from gen_scenes import DEPTH, Scene, shade
from pixel import ART, noise

TOP = 46  # 그림 위에서 거리 맨 안쪽 바닥까지


def finish(s, name):
    a = np.array(s.im).astype(float)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    a[..., :3] *= (0.9 + 0.2 * noise(xx, yy, 5))[..., None]
    solid = a[..., 3] > 0  # 검은 테두리
    out = a.copy()
    for ax, k in ((0, 1), (0, -1), (1, 1), (1, -1)):
        edge = np.roll(solid, k, ax) & ~solid
        out[edge] = (14, 12, 20, 255)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(ART / name)


def bag(s, x, y, r):
    c = shade(r.choice(["#7c6a4e", "#70604a", "#887254", "#6a5c46"]), r.uniform(0.85, 1.1))
    s.oval(x, y, 13, 6, "#14101a")
    s.oval(x, y, 12, 5, shade(c, 0.62))
    s.oval(x - 0.5, y - 1, 11, 4, c)
    s.rect(x + 10, y - 2, 4, 4, "#14101a")
    s.rect(x + 11, y - 1, 2, 2, shade(c, 1.1))
    s.line(x - 6, y - 4, x + 4, y - 4, shade(c, 1.35))
    s.line(x + 7, y - 2, x + 8, y + 2, shade(c, 0.5))
    if r.random() < 0.3:
        s.line(x - 3, y, x + 3, y + 1, shade(c, 0.72))


def log(s, x0, y0, x1, y1, w=5):
    """끝을 깎은 통나무"""
    n = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    for k in range(-1, n + 1):
        half = (w + 2) / 2 * min(1.0, (n - k) / 7 + 0.12)
        s.oval(x0 + ux * k, y0 + uy * k, half, half, "#14101a")
    for k in range(n):
        half = w / 2 * min(1.0, (n - k) / 7)
        x, y = x0 + ux * k, y0 + uy * k
        tip = n - k < 7
        s.oval(x, y, half, half, "#a88458" if tip else shade("#6a4a30", 0.92 + 0.12 * math.sin(k * 0.9)))
        if half > 1:
            s.rect(x - 1, y - half, 2, 1, "#c8a474" if tip else "#8e6a46")


def barricade():
    out = Scene(96 * 3, TOP + DEPTH + 14, seed=1)
    for hurt in range(3):
        r = random.Random(9)
        s = Scene(96, TOP + DEPTH + 14, seed=2)
        s.r = r
        rows = list(range(4, DEPTH + 4, 8))
        for j, d in enumerate(rows):
            x, y = 46 - (d - 50) * 0.08, TOP + d
            gone = hurt == 1 and j in (3, 4, 8) or hurt == 2 and j not in (0, 5, 6, 11)
            off = (j % 2) * 4
            for k in range(1 if gone else 3):
                for q in range([3, 2, 1][k]):
                    bag(s, x - 21 + off + q * 20 + k * 10 + r.uniform(-1.5, 1.5), y - 2 - k * 7 + r.uniform(-1, 1), r)
            if j % 3 == 1:  # 오른쪽을 겨눈 말뚝
                if hurt == 2 and j != 4:
                    log(s, x - 14, y + 1, x + 6, y - 14)
                    continue
                log(s, x + 14, y + 2, x - 14, y - 27)
                log(s, x - 20, y + 2, x + 30 - (hurt and j == 7) * 14, y - 27 + (hurt and j == 7) * 9)
                for k in range(-2, 3):
                    s.line(x - 2 + k, y - 15, x + 2 + k, y - 9, "#b0a284")
        pts = [(46 - (d - 50) * 0.08 + 20 + 4 * math.sin(d * 0.35), TOP + d - 21 + 3 * math.cos(d * 0.5)) for d in range(8, DEPTH - 4, 2)]
        if hurt < 2:  # 말뚝을 잇는 가시철사
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                if hurt and 20 < i < 30:
                    continue
                s.line(*p, *q, "#8a909e")
                if i % 4 == 0:
                    s.line(p[0] - 2, p[1] - 1, p[0] + 2, p[1] + 1, "#c4c8d4")
        for _ in range(3 + hurt * 3):
            s.splat(46 + r.randint(10, 26), TOP + r.randint(4, DEPTH), 5, "#4a1218", False)
        out.im.alpha_composite(s.im, (hurt * 96, 0))
    finish(out, "barricade.png")


def wire():
    """감아 놓은 철조망. 길을 가로질러 세 줄로 굴러간다"""
    w = 104
    s = Scene(w * 2, TOP + DEPTH + 14, seed=3)
    for v in range(2):
        r = random.Random(31 + v)
        s.r = r
        posts = [(r.randint(-34, -20), 8), (r.randint(8, 30), 26), (r.randint(-10, 6), 55), (r.randint(-36, -22), 82), (r.randint(18, 34), 96)]
        items = []
        for k, cx in enumerate((-27, 1, 28)):
            ph = r.uniform(0, 9)
            for d in np.arange(2 + k * 2, DEPTH + 2, 8.5):
                items.append((d, "coil", cx + 3.5 * math.sin(d * 0.07 + ph) + r.uniform(-1.2, 1.2), k))
        items += [(d, "post", x, 0) for x, d in posts]
        for d, kind, x, k in sorted(items, key=lambda q: q[0]):
            x += v * w + w / 2
            y = TOP + d
            if kind == "post":
                log(s, x - 7, y + 2, x + 5, y - 22, 4)
                log(s, x + 7, y + 2, x - 5, y - 22, 4)
                continue
            rx, ry = 12 + r.uniform(-1.5, 1.5), 8.5 + r.uniform(-1, 1)
            tilt = r.uniform(-0.25, 0.25)
            last = None
            for t in range(21):
                a = t / 20 * math.tau
                px, py = math.cos(a) * rx, math.sin(a) * ry
                p = (x + px + py * tilt, y - 9 + py + px * tilt * 0.4)
                if last:
                    front = math.sin(a) > 0
                    s.line(*last, *p, "#666b7a" if front else "#383b47")
                last = p
                if t % 5 == 2:
                    s.line(p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1, "#9096a4")
        for _ in range(3):  # 걸린 천 조각과 피
            x, y = v * w + w / 2 + r.randint(-34, 30), TOP + r.randint(6, DEPTH - 8)
            c = r.choice(["#6a3a38", "#4c5668", "#7a7260"])
            s.poly([(x, y - 12), (x + 8, y - 10), (x + 6, y - 4), (x + 9, y + 2), (x + 3, y - 1), (x + 1, y + 3)], c)
            s.splat(x + r.randint(-9, 9), y, 5, "#5a141a", False)
    finish(s, "wire.png")


def build():
    barricade()
    wire()


if __name__ == "__main__":
    build()
