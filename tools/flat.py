"""평면 도트로 그리는 붓. 부위 하나를 한 덩어리 윤곽으로 채우고, 그림자는 딱 끊어지는 면으로만 넣는다.
둥근 입체 명암, 번짐, 잔줄은 쓰지 않는다. 남는 도트는 얼굴, 손가락, 상처에 쓴다."""
import math

import numpy as np
from PIL import Image, ImageDraw

from pixel import K, noise, rgb


class Ink:
    """재질 하나: 선, 그림자, 바탕, 밝은 면의 네 색"""

    def __init__(self, line, shade, base, light):
        self.line, self.shade, self.base, self.light = [np.array(rgb(c), np.uint8) for c in (line, shade, base, light)]


def curve(pts, n=7):
    """점들을 지나는 부드러운 선 (Catmull-Rom)"""
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(pts[-1])]


def ring(pts, n=6):
    """닫힌 부드러운 윤곽"""
    m = len(pts)
    out = []
    for i in range(m):
        p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def tube(pts, widths, n=8, cap=False):
    """뼈대 선을 따라 굵기가 변하는 팔다리. 관절에서 끊기지 않는 한 덩어리 윤곽이다. 굵기는 (앞쪽, 뒤쪽)으로 다르게 줄 수 있다"""
    rows = [(p[0], p[1], *(w if isinstance(w, tuple) else (w, w))) for p, w in zip(pts, widths)]
    line = curve(rows, n)
    left, right = [], []
    for i, (x, y, a, b) in enumerate(line):
        q, r = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        dx, dy = r[0] - q[0], r[1] - q[1]
        d = max(1e-6, math.hypot(dx, dy))
        left.append((x - dy / d * a, y + dx / d * a))
        right.append((x + dy / d * b, y - dx / d * b))
    if cap:  # 시작 쪽을 둥글게
        (x, y, a, b), q = line[0], line[1]
        k = math.atan2(q[1] - y, q[0] - x)
        for i in range(1, 6):
            t = k - math.pi / 2 - math.pi * i / 6
            right.insert(0, (x + math.cos(t) * a, y + math.sin(t) * a))
        # right는 뒤집어 붙으므로 시작점부터 이어진다
    out = Outline(left + right[::-1])
    out.axis = [q[:2] for q in line]
    return out


class Outline(list):
    """뼈대 선(axis)을 기억하는 윤곽. sculpt.py 가 무늬를 뼈를 따라 붙인다"""
    axis = None


class Sheet:
    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w * K, h * K, ox, oy
        self.px = np.zeros((self.h, self.w, 3), np.uint8)
        self.a = np.zeros((self.h, self.w), bool)

    def p(self, q):
        return ((q[0] + self.ox) * K, (q[1] + self.oy) * K)

    def mask(self, *polys):
        im = Image.new("1", (self.w, self.h))
        d = ImageDraw.Draw(im)
        for poly in polys:
            d.polygon([self.p(q) for q in poly], fill=1)
        return np.array(im)

    def part(self, polys, ink, shade=0.3, light=2, rim=True, tuft=0.0, seed=0, lit=(-0.35, -0.94)):
        """polys를 한 덩어리로 채운다. shade: 아래쪽 그림자가 차지하는 몫, light: 위쪽 밝은 테의 두께(도트), tuft: 털 뭉치처럼 들쭉날쭉한 정도"""
        if isinstance(polys[0][0], (int, float)):
            polys = [polys]
        m = self.mask(*polys)
        if not m.any():
            return m
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = max(0, ys.min() - 1), min(self.h, ys.max() + 2), max(0, xs.min() - 1), min(self.w, xs.max() + 2)
        s = m[y0:y1, x0:x1]
        # 빛이 오는 쪽과 반대쪽으로 가장자리까지 몇 도트인지 센다
        up, down = reach(s, lit), reach(s, (-lit[0], -lit[1]))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        teeth = 0.0
        if tuft:  # 털: 그림자 경계가 크고 작은 톱니로 끊긴다
            run = xx * -lit[1] + yy * lit[0]
            big, small = (run / 17.0 + seed * 0.37) % 1.0, (run / 7.0 + seed * 0.61) % 1.0
            teeth = tuft * (0.7 * big + 0.3 * small - 0.35)
        thick = up + down
        dark = (down < shade * thick + teeth) & (thick > 3)
        bright = (up <= light + (np.maximum(0, teeth) * 0.45 if tuft else 0)) & (thick > 6) & ~dark if light else np.zeros_like(s)
        col = np.where(dark[..., None], ink.shade, ink.base)
        col = np.where(bright[..., None], ink.light, col)
        view, a = self.px[y0:y1, x0:x1], self.a[y0:y1, x0:x1]
        view[s] = col[s]
        if rim:  # 이미 그린 몸과 겹치는 가장자리에만 선 한 도트
            pad = np.pad(s, 1)
            inner = s & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
            view[inner] = ink.line
        a |= s
        return m

    def fill(self, poly, col, on=None):
        """단색 면. on이 있으면 그 덩어리 안에만"""
        m = self.mask(poly)
        if on is not None:
            m &= on
        self.px[m] = rgb(col) if isinstance(col, str) else col
        self.a |= m

    def dots(self, pts, col, size=1, on=None):
        c = rgb(col) if isinstance(col, str) else col
        for q in pts:
            x, y = [int(math.floor(v)) for v in self.p(q)]
            y1, x1 = min(self.h, y + size), min(self.w, x + size)
            if x < 0 or y < 0 or x >= self.w or y >= self.h:
                continue
            if on is None:
                self.px[y:y1, x:x1] = c
                self.a[y:y1, x:x1] = True
            else:
                k = on[y:y1, x:x1]
                self.px[y:y1, x:x1][k] = c

    def line(self, pts, col, size=1, on=None):
        for a, b in zip(pts, pts[1:]):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * K) + 1
            self.dots([(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)], col, size, on)

    def tufts(self, pts, ink, long=4.0, wide=3.0, lean=0.5, seed=0, on_dark=False):
        """윤곽을 따라 삐죽삐죽 솟은 털 뭉치. pts는 바깥쪽이 왼편에 오도록 준다"""
        out = []
        run = 0.0
        n = 0
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dx, dy)
            run += d
            if run < wide or d < 1e-6:
                continue
            run = 0.0
            n += 1
            k = long * (0.55 + 0.75 * float(noise(n, seed, 3)))
            ux, uy = dx / d, dy / d
            tip = (b[0] + uy * k + ux * k * lean, b[1] - ux * k + uy * k * lean)
            out.append([(b[0] - ux * wide * 0.9 - uy, b[1] - uy * wide * 0.9 + ux), tip, (b[0] + ux * wide * 0.6 - uy, b[1] + uy * wide * 0.6 + ux)])
        for t in out:
            m = self.mask(t)
            self.px[m] = ink.shade if on_dark else ink.base
            self.a |= m

    def clumps(self, spots, col, on, size=3.0, lean=(-0.55, 1.0)):
        """털 뭉치 몇 개. 끝이 뾰족한 작은 면 셋이 한 뭉치다"""
        for x, y in spots:
            for k in (-1, 0, 1):
                a = x + k * size * 0.62
                n = size * (1.5 if k == 0 else 1.05)
                self.fill([(a - size * 0.3, y), (a + size * 0.3, y), (a + lean[0] * n, y + lean[1] * n)], col, on)

    def image(self, line="#0b0a10", rim=None):
        """바깥 윤곽은 어두운 선 한 도트. rim: 뒤쪽 위에서 비치는 빛 한 줄의 색"""
        p = np.pad(self.a, 1)
        near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        px = self.px.copy()
        if rim:
            open_ = np.zeros_like(self.a)
            open_[1:, 1:] = ~self.a[:-1, :-1]
            open_[1:, :] &= ~self.a[:-1, :]
            lit = open_ & self.a
            px[lit] = (px[lit] * 0.35 + np.array(rgb(rim)) * 0.65).astype(np.uint8)
        edge = near & ~self.a
        px[edge] = rgb(line)
        return Image.fromarray(np.dstack([px, ((self.a | edge) * 255).astype(np.uint8)]), "RGBA")


def reach(m, way):
    """각 도트에서 way 쪽으로 덩어리를 벗어날 때까지의 거리(도트)"""
    h, w = m.shape
    out = np.zeros((h, w), int)
    now = m.copy()
    n = 0
    while now.any() and n < 120:
        out[now] += 1
        n += 1
        dx, dy = round(way[0] * n), round(way[1] * n)
        moved = np.zeros_like(m)
        ys, xs = slice(max(0, -dy), min(h, h - dy)), slice(max(0, -dx), min(w, w - dx))
        yt, xt = slice(max(0, dy), min(h, h + dy)), slice(max(0, dx), min(w, w + dx))
        if ys.stop <= ys.start or xs.stop <= xs.start:
            break
        moved[ys, xs] = m[yt, xt]
        now = now & moved
    return out
