"""덩어리에 살과 뼈의 굴곡을 입히는 붓. 일반 좀비를 그리는 pixel.Canvas 와 같은 빛, 같은 다섯 단계 색을 큰 몸의 자유로운 윤곽에도 쓴다.

윤곽 안쪽을 불룩하게 부풀려 기울기마다 빛을 재고, 다섯 단계 색으로만 끊어 칠한다. 접힌 살과 근육 사이는 검은 선이 아니라 그 자리의 어두운 색이다."""
import math

import numpy as np
from PIL import Image
from scipy import ndimage

from flat import Ink, Sheet
from pixel import LIGHT, blotch, noise, ramp, rgb

FLESH = np.array(ramp("#8c2f35"), float)
FASCIA = np.array(ramp("#b99a86"), float)
GORE = np.array(ramp("#6d1019"), float)


class Skin(Ink):
    """다섯 단계 색과 무늬(detail)를 가진 재질. detail(u, v, seed) -> [(자리, 색 단계 또는 None, 밝기 차이)]"""

    def __init__(self, cols, detail=None, seed=0, grain=0.36):
        c = np.array(cols, float)
        self.ramp, self.detail, self.seed, self.grain = c, detail, seed, grain
        self.line, self.shade, self.base, self.light = [q.astype(np.uint8) for q in (c[0] * 0.75, c[1], c[2], c[4])]


def of(ink):
    """옛 네 색 재질도 다섯 단계로 편다"""
    if not hasattr(ink, "ramp"):
        a, b, c, d = [np.array(x, float) for x in (ink.line, ink.shade, ink.base, ink.light)]
        ink.ramp, ink.detail, ink.seed, ink.grain = np.array([a * 0.5 + b * 0.5, b, b * 0.45 + c * 0.55, c, d]), None, 0, 0.2
    return ink


RUSTY = np.array(ramp("#6e4a30"), float)


def rot(size=5.0, amount=0.17, bruise=0.62):
    """썩은 살: 온몸에 갈라진 핏줄, 때와 멍, 검게 마른 얼룩. 벌어진 상처는 가장자리가 말리고 속이 더 깊다"""
    def f(u, v, seed):
        b = blotch(u + 5, v + 20, size, seed + 1) + (blotch(u, v, 1.7, seed + 4) - 0.5) * 0.16
        t = 1 - amount
        w = size * 1.25
        web = np.abs(blotch(u + 3, v + 9, w, seed + 12) - 0.5) + (blotch(u, v, 1.6, seed + 13) - 0.5) * 0.05
        web2 = np.abs(blotch(u + 31, v + 17, w * 0.75, seed + 14) - 0.5)
        dirt = blotch(u + 40, v, 3.0, seed + 6)
        speck = noise(np.floor(u), np.floor(v), seed + 17)
        return [(blotch(u, v, size * 1.9, seed + 8) > bruise, None, -0.8), (dirt > 0.8, None, 0.6), (dirt < 0.24, RUSTY, -0.3),
                (web < 0.035, RUSTY, -0.7), (web2 < 0.028, None, -1.1), (speck > 0.955, None, -1.2), (speck < 0.02, None, 0.9),
                ((b > t - 0.07) & (b <= t), None, -1.4), (b > t, FLESH, 0.0), (b > t + 0.1, GORE, -0.6)]
    return f


def fibre(gap=2.6, tendon=0.16):
    """가죽이 벗겨진 근육: 뼈를 따라 흐르는 결, 힘줄처럼 하얀 막, 결 사이의 깊은 골"""
    def f(u, v, seed):
        q = (v + (blotch(u, v, 11, seed + 2) - 0.5) * 7.0) / gap
        k = q - np.floor(q)
        run = blotch(u * 0.32 + 3, np.floor(q) * 5.3, 2.6, seed + 5)  # 결은 끊겼다 이어진다
        white = blotch(u * 0.4 + 7, v * 1.3, 3.4, seed + 6)
        return [(blotch(u, v, 7, seed + 3) > 0.6, None, -0.8), ((k < 0.36) & (run > 0.42), None, -1.2), ((k > 0.5) & (run > 0.6), None, 0.7),
                ((white > 1 - tendon) & (k > 0.2), FASCIA, 0.2), (blotch(u, v, 4.0, seed + 9) > 0.84, GORE, -0.4)]
    return f


def weave(step=9.0, skin=None, size=4.0, amount=0.17):
    """천: 뼈를 가로지르는 주름, 해진 구멍으로 비치는 살"""
    def f(u, v, seed):
        q = (u + v * 0.5 + (blotch(u, v, 8, seed + 9) - 0.5) * 7) % step
        keep = blotch(u, v + 60, 5.0, seed) > 0.42
        dirt = blotch(u + 40, v + 11, 5.0, seed + 6) + (noise(np.floor(u), np.floor(v), seed + 17) - 0.5) * 0.22
        out = [(dirt > 0.7, RUSTY, 0.0), (dirt < 0.26, None, -0.9), ((q < 1.0) & keep, None, -1.1), ((q >= 1.0) & (q < 2.2) & keep, None, 0.6)]
        b = blotch(u + 9, v + 30, size, seed + 3) + (blotch(u, v, 1.6, seed + 5) - 0.5) * 0.14
        if skin is not None:
            out += [((b > 1 - amount - 0.07) & (b <= 1 - amount), None, -2.0), (b > 1 - amount, skin, 0.0)]
        out.append((blotch(u, v + 40, size, seed + 2) > 0.8, GORE, 0.2))
        return out
    return f


def tinted(im, a, k=0.3, floor=(15, 11, 13)):
    """a 바깥에 한 도트로 두른 선을 안쪽 색의 짙은 색으로 바꾼다"""
    px = np.array(im)
    ring_ = (px[..., 3] > 0) & ~a
    total, n = np.zeros((*a.shape, 3)), np.zeros(a.shape)
    inside = np.pad(a, 1)
    col = np.pad(px[..., :3].astype(float), ((1, 1), (1, 1), (0, 0)))
    h, w = a.shape
    for y, x in ((0, 1), (2, 1), (1, 0), (1, 2)):
        s = (slice(y, y + h), slice(x, x + w))
        total += col[s] * inside[s][..., None]
        n += inside[s]
    mean = total / np.maximum(1, n)[..., None]
    px[ring_, :3] = np.minimum(mean[ring_] * k * 0.75 + np.array(floor), 70).astype(np.uint8)
    return Image.fromarray(px, "RGBA")


class Clay(Sheet):
    """부위마다 굴곡을 재며 칠하는 판. 칠한 밝기를 기억해 두었다가 상처와 주름도 그 굴곡을 따른다"""

    def __init__(self, *a):
        super().__init__(*a)
        self.lv = np.full((self.h, self.w), 2.0)
        self.tone = np.zeros((self.h, self.w, 5, 3), np.uint8)

    def local(self, x, y):
        return x, y

    def grid(self, poly, x, y):
        """그림 자리를 부위 안의 자리(뼈를 따라 u, 옆으로 v)로"""
        ax = getattr(poly, "axis", None)
        if ax is None:
            a, b = poly[0], poly[len(poly) // 2]
            d = max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1]))
            ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
            return (x - a[0]) * ux + (y - a[1]) * uy, -(x - a[0]) * uy + (y - a[1]) * ux
        p = np.array(ax, float)[:, :2]
        q = p[1:] - p[:-1]
        n = np.maximum(1e-6, np.hypot(q[:, 0], q[:, 1]))
        far = np.concatenate([[0], np.cumsum(n)])
        best = np.full(x.shape, 1e9)
        u, v = np.zeros(x.shape), np.zeros(x.shape)
        for k in range(len(q)):
            dx, dy = x - p[k, 0], y - p[k, 1]
            t = np.clip((dx * q[k, 0] + dy * q[k, 1]) / n[k] ** 2, 0, 1)
            e = np.hypot(dx - q[k, 0] * t, dy - q[k, 1] * t)
            w = e < best
            best = np.where(w, e, best)
            u = np.where(w, far[k] + t * n[k], u)
            v = np.where(w, (-dx * q[k, 1] + dy * q[k, 0]) / n[k], v)
        return u, v

    def part(self, polys, ink, shade=0.3, light=2, rim=True, lit=None, forms=(), lump=0.0, round_=13.0, flat=0.0, **kw):
        """forms: 굴곡 [(x, y, 반지름, 높이)] 근육과 처진 살. lump: 울퉁불퉁한 정도. round_: 이보다 두꺼운 몸은 가운데가 평평하다"""
        if isinstance(polys[0][0], (int, float)):
            polys = [polys]
        return self.model(self.mask(*polys), polys[0], ink, rim, forms, lump, round_, flat)

    def model(self, m, poly, ink, rim=True, forms=(), lump=0.0, round_=13.0, flat=0.0, push=()):
        """push: [(자리, 밝기 차이)]"""
        ink = of(ink)
        if not m.any():
            return m
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = max(0, ys.min() - 1), min(self.h, ys.max() + 2), max(0, xs.min() - 1), min(self.w, xs.max() + 2)
        s = m[y0:y1, x0:x1]
        pad = np.pad(s, 4)
        d = ndimage.distance_transform_edt(pad)
        big = min(round_, d.max())
        r = np.minimum(ndimage.gaussian_filter(ndimage.maximum_filter(d, size=int(big) * 2 + 1), max(0.5, big * 0.4)), round_)
        r = np.maximum(r, d.clip(0, round_))
        t = np.clip(d / np.maximum(1.0, r), 0, 1)
        z = r * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * (1 - flat)
        yy, xx = np.mgrid[y0 - 4:y1 + 4, x0 - 4:x1 + 4]
        x, y = xx + 0.5 - self.ox, yy + 0.5 - self.oy
        u, v = self.grid(poly, *self.local(x, y))
        for fx, fy, fr, fh in forms:
            q = np.clip(1 - ((x - fx) ** 2 + (y - fy) ** 2) / fr ** 2, 0, 1)
            z += fh * q ** 0.75
        if lump:
            z += (blotch(u + 13, v + 31, 9.0, ink.seed + 21) - 0.5) * 2 * lump * np.minimum(1, t * 1.6)
        z = ndimage.gaussian_filter(z, 0.8)
        gy, gx = np.gradient(z)
        n = np.sqrt(gx ** 2 + gy ** 2 + 1)
        lum = (-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / n
        level = (0.4 + lum * 3.45)[4:-4, 4:-4]
        u, v = u[4:-4, 4:-4], v[4:-4, 4:-4]
        level = level + (noise(np.floor(u), np.floor(v), ink.seed + 5) - 0.5) * ink.grain
        for where, by in push:
            level = np.where(where[y0:y1, x0:x1], level + by, level)
        tone = np.broadcast_to(ink.ramp, (*s.shape, 5, 3)).copy()
        if ink.detail:
            for where, cols, shift in ink.detail(u, v, ink.seed):
                level = np.where(where, level + shift, level)
                if cols is not None:
                    tone[where] = cols
        old = self.a[y0:y1, x0:x1]
        if rim:
            q = np.pad(old & ~s, 1)
            edge = s & (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])
        self.lv[y0:y1, x0:x1][s] = level[s]
        self.tone[y0:y1, x0:x1][s] = tone[s].astype(np.uint8)
        old |= s
        self.paint(m)
        if rim:
            self.px[y0:y1, x0:x1][edge] = ink.line
        return m

    def paint(self, m):
        k = np.clip(np.round(self.lv[m]), 0, 4).astype(int)
        self.px[m] = self.tone[m][np.arange(len(k)), k]

    def image(self, line=None, rim=None):
        """바깥 윤곽은 새까만 선이 아니라 맞닿은 색을 짙게 누른 선"""
        im = super().image("#0b0a10", rim)
        return tinted(im, self.a)

    def shadow(self, m, wide=2, deep=1.3):
        """m 둘레의 몸에 드리운 그늘. 앞에 놓인 팔이 몸과 떨어져 보인다"""
        near = ndimage.binary_dilation(m, iterations=wide) & self.a & ~m
        self.lv[near] -= deep
        self.paint(near)

    def crease(self, pts, on=None, deep=1.7, lip=0.7):
        """접힌 살, 힘줄, 옷 주름: 그 자리의 색을 어둡게 누르고 바로 아래를 밝힌다"""
        m = self.stroke(pts)
        low = np.zeros_like(m)
        low[1:, :] = m[:-1, :]
        low &= ~m
        for q, by in ((m, -deep), (low, lip)):
            q &= self.a if on is None else on
            self.lv[q] += by
            self.paint(q)

    def stroke(self, pts):
        m = np.zeros((self.h, self.w), bool)
        for a, b in zip(pts, pts[1:]):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
            for i in range(n + 1):
                x, y = [int(math.floor(q)) for q in self.p((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))]
                if 0 <= x < self.w and 0 <= y < self.h:
                    m[y, x] = True
        return m

    def wound(self, x, y, r, on=None, tall=1.0, seed=0, drip=0, deep=True):
        """벌어진 상처: 말린 가장자리, 붉은 살, 깊은 속. drip: 아래로 흐른 피의 길이"""
        n = int(r * max(1, tall)) + 3
        cx, cy = [int(math.floor(q)) for q in self.p((x, y))]
        y0, y1, x0, x1 = max(0, cy - n), min(self.h, cy + n + 1), max(0, cx - n), min(self.w, cx + n + 1)
        if y0 >= y1 or x0 >= x1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(xx - cx, (yy - cy) / tall) + (blotch(xx - cx + 50, yy - cy + 50, 2.4, seed) - 0.5) * r * 1.3
        ok = (self.a if on is None else on)[y0:y1, x0:x1]
        full = np.zeros((self.h, self.w), bool)
        for q, cols, by in ((d <= r + 0.9, None, -1.0), (d <= r, FLESH, 0.9), *([(d <= r * 0.5, GORE, -1.0)] if deep else [])):
            full[:] = False
            full[y0:y1, x0:x1] = q & ok
            self.lv[full] += by
            if cols is not None:
                self.tone[full] = cols.astype(np.uint8)
            self.paint(full)
        for k in range(drip):
            full[:] = False
            if 0 <= cy + int(r * tall) + k < self.h and 0 <= cx < self.w:
                full[cy + int(r * tall) + k, cx + (1 if k > drip * 0.6 else 0)] = True
            full &= self.a if on is None else on
            self.tone[full] = GORE.astype(np.uint8)
            self.lv[full] = 3 - k * 2 // max(1, drip)
            self.paint(full)


def pelt(seed_step=0, bald=0.18):
    """죽은 짐승의 털: 짧은 결, 빠져서 살이 드러난 자리, 엉겨 붙은 때"""
    def f(u, v, seed):
        seed += seed_step
        hair = noise(np.floor(v + np.floor(u / 2.0)), np.floor(u / 2.2), seed + 3)
        b = blotch(u + 5, v + 20, 3.2, seed + 1) + (blotch(u, v, 1.6, seed + 4) - 0.5) * 0.18
        dirt = blotch(u + 40, v, 3.4, seed + 6)
        t = 1 - bald
        return [(hair > 0.76, None, 0.8), (hair < 0.2, None, -0.9), (blotch(u, v, 6, seed + 8) > 0.62, None, -0.7), (dirt < 0.2, RUSTY, -0.3),
                ((b > t - 0.07) & (b <= t), None, -1.5), (b > t, FLESH, 0.0), (b > t + 0.1, GORE, -0.5)]
    return f


RAW = Skin(ramp("#8a2c30"), fibre(1.9, 0.2), 5)
OSSEIN = Skin(ramp("#c9bb98", 5, 0.5), None, 6, 0.3)
OFFAL = Skin(ramp("#b0565f", 5, 0.55), lambda u, v, s: [((u + 0.6) % 2.6 < 0.8, None, -1.2)], 7)
CAVE = Skin(ramp("#4a1016", 5, 0.6), None, 8, 0.2)


def hide(cols, detail, seed=0):
    """옛 네 색 재질을 다섯 단계로 펴고 무늬를 준다"""
    old = of(Ink(*cols) if not isinstance(cols, Ink) else cols)
    return Skin(old.ramp, detail, seed)


class Beast(Clay):
    """작은 짐승용 판. monkeys.Small 과 쓰는 법이 같다"""

    def __init__(self, w, h, ox, oy):
        super().__init__(w, h, ox, oy)
        self.turned = None

    def turn(self, a, dx=0.0, dy=0.0, about=(0.0, 0.0)):
        self.turned = (math.cos(a), math.sin(a), dx, dy, *about)

    def at(self, q):
        if self.turned is None:
            return q
        c, s, dx, dy, ax, ay = self.turned
        x, y = q[0] - ax, q[1] - ay
        return (x * c - y * s + ax + dx, x * s + y * c + ay + dy)

    def local(self, x, y):
        if self.turned is None:
            return x, y
        c, s, dx, dy, ax, ay = self.turned
        x, y = x - ax - dx, y - ay - dy
        return x * c + y * s + ax, -x * s + y * c + ay

    def p(self, q):
        return super().p(self.at(q))

    def part(self, polys, ink, shade=0.34, light=1, line=True, fuzz=False, on=None, lit=None, flat=0.0, forms=()):
        if isinstance(polys[0][0], (int, float)):
            polys = [polys]
        m = self.mask(*polys)
        if on is not None:
            m &= on
        return self.model(m, polys[0], ink, line, [(*self.at(q[:2]), *q[2:]) for q in forms], 0.5 if fuzz else 0.0, 13.0, flat)
