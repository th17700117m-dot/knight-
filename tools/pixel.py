"""도트 그림을 그리는 작은 도구. 팔다리를 둥근 기둥으로 보고 빛을 계산해 몇 단계 색으로만 칠한다."""
import colorsys
import math
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / "art"
LIGHT = np.array([-0.30, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
OUTLINE = (14, 12, 20)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(base, n=5, spread=0.62):
    """그림자는 푸르게, 밝은 곳은 따뜻하게 기운 색 단계"""
    r, g, b = [c / 255 for c in rgb(base)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    out = []
    for i in range(n):
        k = i / (n - 1) * 2 - 1
        li = max(0.02, min(0.97, l * (1 + spread * k)))
        c = np.array(colorsys.hls_to_rgb(h, li, max(0, s * (1 - 0.12 * k))))
        tint = np.array([0.16, 0.18, 0.34]) if k < 0 else np.array([1.0, 0.92, 0.74])
        c = c * (1 - 0.16 * abs(k)) + tint * 0.16 * abs(k) * (0.6 if k < 0 else 1)
        out.append(tuple(int(max(0, min(1, v)) * 255) for v in c))
    return out


def noise(x, y, seed=0):
    """자리마다 정해진 0~1 값"""
    n = (np.asarray(x).astype(np.int64) * 374761393 + np.asarray(y).astype(np.int64) * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def blotch(x, y, size, seed=0):
    """덩어리진 얼룩용 부드러운 잡음"""
    x = np.asarray(x, float) / size
    y = np.asarray(y, float) / size
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = noise(x0, y0, seed) * (1 - fx) + noise(x0 + 1, y0, seed) * fx
    b = noise(x0, y0 + 1, seed) * (1 - fx) + noise(x0 + 1, y0 + 1, seed) * fx
    return a * (1 - fy) + b * fy


class Mat:
    """재질: 기본 색 단계 + 위에 덧칠하는 무늬(detail)"""

    def __init__(self, base, detail=None, spread=0.62, seed=0):
        self.ramp = np.array(ramp(base, 5, spread))
        self.detail = detail
        self.seed = seed


class Canvas:
    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.px = np.zeros((h, w, 3), np.uint8)
        self.a = np.zeros((h, w), bool)
        self.turned = None

    def turn(self, angle=0.0, about=(0.0, 0.0)):
        """이 뒤로 그리는 것을 about(지금 자리)을 중심으로 시계 방향으로 돌린다. 누운 자세에 쓴다"""
        x, y = self.at(about)
        self.turned = (math.cos(angle), math.sin(angle), about[0], about[1], x, y)

    def at(self, p):
        if self.turned is None:
            return p
        c, s, ax, ay, x, y = self.turned
        dx, dy = p[0] - ax, p[1] - ay
        return (x + dx * c - dy * s, y + dx * s + dy * c)

    def limb(self, p0, p1, r0, r1, mat, edge=True):
        """p0에서 p1까지 굵기가 r0에서 r1로 변하는 팔다리"""
        p0, p1 = np.array(self.at(p0), float), np.array(self.at(p1), float)
        m = max(r0, r1) + 1
        x0 = max(0, int(min(p0[0], p1[0]) - m + self.ox))
        x1 = min(self.w, int(max(p0[0], p1[0]) + m + self.ox) + 2)
        y0 = max(0, int(min(p0[1], p1[1]) - m + self.oy))
        y1 = min(self.h, int(max(p0[1], p1[1]) + m + self.oy) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        x = xx + 0.5 - self.ox
        y = yy + 0.5 - self.oy
        d = p1 - p0
        length = max(1e-6, math.hypot(*d))
        t = np.clip(((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / length ** 2, 0, 1)
        cx, cy = p0[0] + d[0] * t, p0[1] + d[1] * t
        r = r0 + (r1 - r0) * t
        nx, ny = (x - cx) / r, (y - cy) / r
        dist = np.sqrt(nx ** 2 + ny ** 2)
        inside = dist <= 1.0
        nz = np.sqrt(np.clip(1 - dist ** 2, 0, 1))
        s = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        u = t * length
        v = (-(x - p0[0]) * d[1] + (y - p0[1]) * d[0]) / length
        self._paint(inside, s, u, v, length, mat, y0, y1, x0, x1, (1 - dist) * r if edge else None)

    def _paint(self, inside, s, u, v, length, mat, y0, y1, x0, x1, depth):
        level = 0.55 + s * 3.6
        level = level + (noise(np.floor(u), np.floor(v), mat.seed + 5) - 0.5) * 0.5
        cols = mat.ramp[np.clip(np.round(level), 0, 4).astype(int)]
        if mat.detail:
            for mask, sub, shift in mat.detail(u, v, length, mat.seed):
                r = np.array(sub) if sub is not None else mat.ramp
                c2 = r[np.clip(np.round(level + shift), 0, len(r) - 1).astype(int)]
                cols = np.where(mask[..., None], c2, cols)
        region = self.a[y0:y1, x0:x1]
        if depth is not None:
            # 이미 그려진 몸 위에 겹치는 가장자리는 어둡게 눌러서 부위를 나눈다
            rim = inside & region & (depth < 0.85)
            cols = np.where(rim[..., None], mat.ramp[0] * 0.75, cols)
        view = self.px[y0:y1, x0:x1]
        view[inside] = cols[inside].astype(np.uint8)
        region |= inside

    def poly(self, pts, mat, light=0.55):
        """평평한 조각(판, 옷자락)"""
        pts = [self.at(p) for p in pts]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1 = max(0, int(min(xs) + self.ox) - 1), min(self.w, int(max(xs) + self.ox) + 2)
        y0, y1 = max(0, int(min(ys) + self.oy) - 1), min(self.h, int(max(ys) + self.oy) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        x, y = xx + 0.5 - self.ox, yy + 0.5 - self.oy
        inside = np.zeros(x.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                cross = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
                inside ^= cross
            j = i
        h = max(1.0, max(ys) - min(ys))
        s = light - 0.35 * (y - min(ys)) / h
        self._paint(inside, s, y - min(ys), x - min(xs), h, mat, y0, y1, x0, x1, None)

    def dot(self, x, y, col, w=1, h=1):
        x, y = self.at((x, y))
        x0, y0 = int(math.floor(x + self.ox)), int(math.floor(y + self.oy))
        c = rgb(col) if isinstance(col, str) else col
        for yy in range(y0, y0 + h):
            for xx in range(x0, x0 + w):
                if 0 <= xx < self.w and 0 <= yy < self.h:
                    self.px[yy, xx] = c
                    self.a[yy, xx] = True

    def line(self, p0, p1, col, w=1):
        n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))) + 1
        for i in range(n + 1):
            k = i / max(1, n)
            self.dot(p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k, col, w, w)

    def image(self, outline=True):
        a = self.a.copy()
        px = self.px.copy()
        if outline:
            p = np.pad(a, 1)
            near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            rim = near & ~a
            px[rim] = OUTLINE
            a |= rim
        return Image.fromarray(np.dstack([px, a.astype(np.uint8) * 255]), "RGBA")


def sheet(rows, path):
    w, h = rows[0][0].size
    out = Image.new("RGBA", (w * max(len(r) for r in rows), h * len(rows)))
    for j, r in enumerate(rows):
        for i, im in enumerate(r):
            out.paste(im, (i * w, j * h))
    ART.mkdir(exist_ok=True)
    out.save(ART / path)
