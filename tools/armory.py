"""무기와 장비를 크게 그리는 도구. 한 번 크게 그려서 상점 그림(두 배 해상도)과 게임 그림(5도씩 돌린 칸)을 함께 뽑는다.
u는 총구 쪽, v는 아래쪽이고 자리는 게임 안의 1픽셀 단위다."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pixel import K, OUTLINE, blotch, noise, ramp, rgb

S = 8  # 1픽셀을 이만큼 크게 그린다


class Stuff:
    """재질: 색과 결"""

    def __init__(self, base, kind="metal", spread=0.7, gloss=1.0, second=None):
        self.ramp = np.array(ramp(base, 6, spread), float)
        self.kind, self.gloss = kind, gloss
        self.second = np.array(ramp(second, 6, spread), float) if second else None


GUNMETAL = Stuff("#4b5160", gloss=1.1)
DARK = Stuff("#2c2f3a", spread=0.85)
CHROME = Stuff("#a6aebf", spread=0.6, gloss=1.5)
SILVER = Stuff("#7f8798", spread=0.62, gloss=1.3)
RUBBER = Stuff("#2b2c35", "grip", spread=0.8, gloss=0.5)
POLY = Stuff("#383c48", "poly", spread=0.75, gloss=0.6)
WALNUT = Stuff("#7c4526", "wood", spread=0.72, gloss=0.8)
ASH = Stuff("#a8713e", "wood", spread=0.6, gloss=0.7)
OLIVE = Stuff("#5c6440", "paint", spread=0.68, gloss=0.8)
SAND = Stuff("#94825a", "paint", spread=0.65, gloss=0.8)
REDP = Stuff("#a8352a", "paint", spread=0.7)
WHITE = Stuff("#b4bac8", "paint", spread=0.55)
BRASS = Stuff("#c4923e", spread=0.68, gloss=1.4)
COPPER = Stuff("#b4683a", spread=0.68, gloss=1.4)
CYAN = Stuff("#38a8dc", "glass", spread=0.8)
VIOLET = Stuff("#8a50e8", "glass", spread=0.85)
EMBER = Stuff("#f08028", "glass", spread=0.85)
LEATHER = Stuff("#5e4330", "poly", spread=0.7, gloss=0.6)
CLOTH = Stuff("#59613f", "cloth", spread=0.6, gloss=0.3)
CAMO = Stuff("#5a6042", "camo", spread=0.65, gloss=0.4, second="#38402c")
NIGHT = Stuff("#2a2636", spread=1.0, gloss=1.3)
BLOOD = "#7e1620"


class Forge:
    def __init__(self, box=(-24, -30, 64, 30), seed=1):
        self.u0, self.v0 = box[0], box[1]
        self.w, self.h = int((box[2] - box[0]) * S), int((box[3] - box[1]) * S)
        self.px = np.zeros((self.h, self.w, 3))
        self.a = np.zeros((self.h, self.w), bool)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        self.uu, self.vv = xx / S + self.u0, yy / S + self.v0
        self.seed = seed

    # --- 모양 ---------------------------------------------------------

    def _p(self, p):
        return ((p[0] - self.u0) * S, (p[1] - self.v0) * S)

    def mask(self, pts=None, box=None, r=0.0):
        im = Image.new("L", (self.w, self.h))
        d = ImageDraw.Draw(im)
        if box:
            a, b = self._p(box[:2]), self._p(box[2:])
            d.rounded_rectangle([a[0], a[1], b[0] - 1, b[1] - 1], r * S, fill=255)
        else:
            d.polygon([self._p(p) for p in pts], fill=255)
        return np.asarray(im) > 0

    def box(self, u0, v0, u1, v1, mat, r=0.4, shade="cyl", **k):
        self.paint(self.mask(box=(u0, v0, u1, v1), r=r), mat, shade, **k)

    def poly(self, pts, mat, shade="flat", **k):
        self.paint(self.mask(pts), mat, shade, **k)

    def tube(self, u0, v0, u1, v1, r, mat, r1=None, **k):
        """굵기가 r에서 r1로 변하는 둥근 막대"""
        r1 = r if r1 is None else r1
        du, dv = u1 - u0, v1 - v0
        n = max(1e-6, math.hypot(du, dv))
        t = np.clip(((self.uu - u0) * du + (self.vv - v0) * dv) / n ** 2, 0, 1)
        q = ((self.uu - u0 - du * t) * -dv + (self.vv - v0 - dv * t) * du) / n
        far = np.hypot(self.uu - u0 - du * t, self.vv - v0 - dv * t)
        rr = r + (r1 - r) * t
        if du < 0:
            q = -q
        self.paint(far <= rr, mat, "given", t=np.clip(q / rr * 0.5 + 0.5, 0, 1), along=t * n, **k)

    # --- 칠하기 -------------------------------------------------------

    def paint(self, m, mat, shade="cyl", t=None, along=None, wear=1.0, shadow=0.6, lift=0.0):
        if not m.any():
            return
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = max(0, ys.min() - 12), ys.max() + 14, max(0, xs.min() - 12), xs.max() + 14
        win = np.s_[y0:y1, x0:x1]
        m = m[win]
        uu, vv = self.uu[win], self.vv[win]
        if t is None:  # 세로줄마다 위에서 아래로 0~1
            k = np.arange(m.shape[0])[:, None]
            top = np.where(m.any(0), m.argmax(0), 0)
            bot = np.where(m.any(0), m.shape[0] - 1 - m[::-1].argmax(0), 1)
            t = np.clip((k - top) / np.maximum(1, bot - top), 0, 1)
        else:
            t = t[win]
        # 둥근 명암 없이 딱 끊어지는 세 단계와 위쪽 밝은 줄 하나로만 칠한다
        if shade in ("cyl", "given"):
            level = np.where(t < 0.68, 3.0, 2.0)
            level = np.where((t > 0.08) & (t < 0.2) if shade == "cyl" else (t > 0.1) & (t < 0.24), 4.0, level)
        else:
            level = np.full(t.shape, 3.0)

        def moved(dy, dx):
            out = np.zeros_like(m)
            out[max(0, dy):m.shape[0] + min(0, dy), max(0, dx):m.shape[1] + min(0, dx)] = m[max(0, -dy):m.shape[0] + min(0, -dy), max(0, -dx):m.shape[1] + min(0, -dx)]
            return out
        lit = m & ~moved(5, 0)
        dim = m & ~moved(-5, 0)
        if shade == "flat":
            level = np.where(lit, 4.0, level)
        level = np.where(dim, 1.0, level) + np.round(lift)
        n = self.seed
        self.seed += 1
        a, b = (uu, vv) if along is None else (along[win], vv)
        col2 = None
        if mat.kind == "metal":
            level = level + (lit & (blotch(uu, vv, 1.6, n + 3) > 0.66)) * (wear > 0)
        elif mat.kind == "wood":  # 나뭇결 몇 줄
            level = level - (np.sin((vv * 3.0 + blotch(uu, vv, 9, n) * 5) * 2.0) > 0.82)
        elif mat.kind == "grip":
            level = level + ((np.floor(uu * 1.1 + vv * 1.1) + np.floor(uu * 1.1 - vv * 1.1)) % 2)
        elif mat.kind == "paint" and wear > 0:
            level = np.where(lit & (blotch(uu, vv, 1.3, n + 3) > 0.6), 5.0, level)
            level = level - (blotch(uu, vv * 1.6, 1.9, n + 5) > 0.84)
        elif mat.kind == "camo":
            col2 = blotch(uu, vv, 3.2, n) > 0.54
        elif mat.kind == "glass":
            level = level + 1 + (np.sin(uu * 1.1 + vv * 1.9) > 0.5)
        col = self._ramp(mat.ramp, level)
        if col2 is not None:
            col = np.where(col2[..., None], self._ramp(mat.second, level), col)
        px, al = self.px[win], self.a[win]
        px[m] = col[m]
        al |= m

    @staticmethod
    def _ramp(r, level):
        return r[np.clip(np.round(level), 0, len(r) - 1).astype(int)]

    def flat(self, m, col, k=1.0, add=False):
        """이미 그린 자리 위에만 덧칠한다. 옅은 덧칠은 그림을 뿌옇게 만들 뿐이라 버리고, 나머지는 한 가지 색으로 덮는다"""
        if not add:
            if k < 0.45:
                return
            k = 1.0
        m = m & self.a
        c = np.array(rgb(col), float)
        self.px[m] = np.minimum(255, self.px[m] + c * k) if add else self.px[m] * (1 - k) + c * k

    # --- 자잘한 부품 --------------------------------------------------

    def slot(self, u0, v0, u1, v1, r=0.25):
        """파인 홈: 안은 검고 아래 턱이 빛난다"""
        self.flat(self.mask(box=(u0, v0 + 0.3, u1, v1 + 0.3), r=r), "#c8d0e0", 0.35)
        self.flat(self.mask(box=(u0, v0, u1, v1), r=r), "#0b0c12", 0.9)

    def ticks(self, u0, u1, step, v0, v1, w=0.32, lean=0.0):
        u = u0
        while u < u1:
            self.flat(self.mask([(u + w, v0), (u + 2 * w, v0), (u + 2 * w + lean, v1), (u + w + lean, v1)]), "#dfe6f4", 0.3)
            self.flat(self.mask([(u, v0), (u + w, v0), (u + w + lean, v1), (u + lean, v1)]), "#08090e", 0.6)
            u += step

    def seam(self, *pts, w=0.28, k=0.7):
        for a, b in zip(pts, pts[1:]):
            self.stroke(a, b, w, "#08090e", k)

    def stroke(self, a, b, w, col, k=1.0, free=False):
        im = Image.new("L", (self.w, self.h))
        ImageDraw.Draw(im).line([self._p(a), self._p(b)], fill=255, width=max(1, round(w * S)))
        m = np.asarray(im) > 0
        if free:
            self.a |= m
        self.flat(m, col, k)

    def screw(self, u, v, r=0.65):
        d = np.hypot(self.uu - u, self.vv - v)
        self.flat(d < r + 0.25, "#0a0b10", 0.75)
        self.flat(d < r, "#8f98aa", 1.0)
        self.flat((d < r) & (self.uu + self.vv < u + v - 0.2), "#d6deec", 0.7)
        self.stroke((u - r * 0.6, v + r * 0.4), (u + r * 0.6, v - r * 0.4), 0.22, "#1a1c24")

    def rail(self, u0, u1, v, h=1.0):
        self.box(u0, v, u1, v + h, DARK, 0.1, "flat")
        u = u0 + 0.4
        while u < u1 - 0.8:
            self.box(u, v - 0.55, u + 0.75, v + 0.3, GUNMETAL, 0.1, "flat", shadow=0)
            u += 1.35

    def disc(self, u, v, r, mat, **k):
        d = np.hypot(self.uu - u, self.vv - v)
        self.paint(d <= r, mat, "given", t=np.clip((self.vv - v) / r * 0.5 + 0.5, 0, 1), **k)

    def ring(self, u, v, r, w, mat):
        d = np.hypot(self.uu - u, self.vv - v)
        self.paint((d <= r) & (d >= r - w), mat, "given", t=np.clip((self.vv - v) / r * 0.5 + 0.5, 0, 1))

    def lens(self, u, v, r, col, squash=1.0):
        d = np.hypot((self.uu - u) / squash, self.vv - v)
        self.a |= d < r + 0.35
        self.flat(d < r + 0.35, "#0a0b10")
        c = np.array(ramp(col, 5, 0.8), float)
        for i, q in enumerate((1.0, 0.78, 0.55, 0.3)):
            self.flat(d < r * q, "#%02x%02x%02x" % tuple(int(x) for x in c[i + 1]))
        self.flat(np.hypot((self.uu - u + r * 0.35 * squash) / squash, self.vv - v + r * 0.4) < r * 0.24, "#ffffff")

    def light(self, u, v, r, col):
        """켜진 불빛: 안은 희고 둘레로 번진다"""
        d = np.hypot(self.uu - u, self.vv - v)
        self.a |= d < r
        self.flat(d < r, col)
        self.flat(d < r * 0.55, "#ffffff", 0.75)
        soft = np.clip(1 - (d - r) / (r * 2.6), 0, 1) ** 2 * (d >= r) * self.a
        self.px = np.minimum(255, self.px + soft[..., None] * np.array(rgb(col)) * 0.75)

    def splat(self, u, v, r, seed=3):
        m = np.hypot(self.uu - u, (self.vv - v) * 1.2) < r * (0.45 + 0.8 * blotch(self.uu, self.vv, 1.1, seed))
        self.flat(m, BLOOD, 0.85)
        self.flat(m & ~np.roll(m, 3, 0), "#c43440", 0.6)

    def scratch(self, u0, v0, u1, v1, n=6, seed=5):
        for i in range(n):
            a = [float(noise(i, j, seed)) for j in range(4)]
            u, v = u0 + (u1 - u0) * a[0], v0 + (v1 - v0) * a[1]
            self.stroke((u, v), (u + 1.2 + 2.4 * a[2], v + (a[3] - 0.5) * 1.2), 0.14, "#e8eef8", 0.5)

    # --- 뽑기 ---------------------------------------------------------

    def rgba(self):
        return Image.fromarray(np.dstack([np.clip(self.px, 0, 255).astype(np.uint8), self.a.astype(np.uint8) * 255]), "RGBA")


def _step(m, dx, dy):
    """자리를 (dx, dy)만큼 옮긴 것"""
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


class Fine(Forge):
    """상점 그림용. 같은 물건을 아홉 단계 색으로 더 꼼꼼히 칠한다. dot은 다 줄였을 때 도트 하나가 되는 크기"""
    TONES = 9

    def __init__(self, box=(-24, -30, 64, 30), seed=1, dot=5.0):
        super().__init__(box, seed)
        self.dot = dot

    def tones(self, r):
        """여섯 색 사이를 이어 아홉 색으로. 어두운 쪽은 푸르게, 밝은 쪽은 누렇게 기운다"""
        at = np.linspace(0, len(r) - 1, self.TONES)
        out = np.stack([np.interp(at, range(len(r)), r[:, i]) for i in range(3)], 1)
        k = np.linspace(-1, 1, self.TONES)[:, None]
        return np.clip(out + np.maximum(0, -k) * np.array([-5, -1, 9]) + np.maximum(0, k) * np.array([12, 7, -5]), 0, 255)

    def paint(self, m, mat, shade="cyl", t=None, along=None, wear=1.0, shadow=0.6, lift=0.0):
        if not m.any():
            return
        e = max(1, round(self.dot))
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = max(0, ys.min() - e * 3), ys.max() + e * 3, max(0, xs.min() - e * 3), xs.max() + e * 3
        win = np.s_[y0:y1, x0:x1]
        m = m[win]
        uu, vv = self.uu[win], self.vv[win]
        q = self.dot / S  # 도트 하나의 u 크기
        n = self.seed
        self.seed += 1
        size = np.sqrt(m.sum()) / e
        px, al = self.px[win], self.a[win]
        if shadow and size > 2.5:  # 먼저 그린 부품에 지는 그림자
            under = (_step(m, e, e) | _step(m, 0, e)) & ~m & al
            px[under] *= 0.56
        if t is None:
            k = np.arange(m.shape[0])[:, None]
            top = np.where(m.any(0), m.argmax(0), 0)
            bot = np.where(m.any(0), m.shape[0] - 1 - m[::-1].argmax(0), 1)
            t = np.clip((k - top) / np.maximum(1, bot - top), 0, 1)
        else:
            t = t[win]
        big = size > 4.5
        if shade in ("cyl", "given"):  # 둥근 것: 위쪽에 밝은 띠, 아래로 갈수록 어둡고 맨 밑에 바닥에서 되비친 빛
            level = np.select([t < 0.1, t < 0.3, t < 0.5, t < 0.7, t < 0.9], [5.0, 6.0, 5.0, 4.0, 3.0], 2.0)
            level = np.where((t >= 0.9) & big, 3.0, level)
        else:  # 납작한 것: 왼쪽 위가 밝고 오른쪽 아래가 어둡다
            a = ((uu - uu[m].min()) / max(1.0, np.ptp(uu[m])) * 0.45 + t * 0.55)
            a = a + (blotch(uu, vv, 5 * q, n + 11) - 0.5) * 0.22
            level = np.select([a < 0.3, a < 0.68], [5.0, 4.0], 3.0)
        lit = m & ~_step(m, 0, e)
        left = m & ~_step(m, e, 0)
        dim = m & ~_step(m, 0, -e)
        right = m & ~_step(m, -e, 0)
        b = blotch(uu, vv, 3 * q, n + 3)
        kind = mat.kind
        if kind == "metal":
            if big:  # 비스듬히 스치는 빛
                sweep = np.mod(uu + vv * 0.7 + n * 3.1, 24 * q)
                level = level + (sweep < 2 * q) * 1.0 * (mat.gloss > 0.9)
            level = level - (blotch(uu, vv * 2.4, 4 * q, n + 5) > 0.72) * (wear > 0)
        elif kind == "wood":
            g = (vv if along is None else (t[...] * 3.0)) / q + blotch(uu, vv, 12 * q, n) * 7
            level = level - (np.mod(g, 4.0) < 1.1) + (np.mod(g + 2.0, 8.0) < 0.9)
        elif kind == "grip":
            c = np.floor(uu / q).astype(int) + np.floor(vv / q).astype(int)
            level = level + np.where(c % 2 == 0, 0.0, -1.0) * (b > 0.35)
        elif kind == "poly":
            level = level + (b > 0.68) * 1.0 - (blotch(uu, vv, 4 * q, n + 7) > 0.7)
        elif kind == "paint":
            level = level - (blotch(uu, vv * 1.6, 3 * q, n + 5) > 0.76) * (wear > 0)
        elif kind == "cloth":
            fold = blotch(uu * 1.0 + vv * 0.5, vv * 0.6, 7 * q, n)
            level = level + (fold > 0.62) * 1.0 - (fold < 0.36)
            level = level - (np.mod(np.floor(uu / q) + np.floor(vv / q) * 2, 5) == 0) * (b > 0.5)
        elif kind == "glass":
            level = level + 1 + (np.mod(uu * 0.8 + vv, 9 * q) < 3 * q) + (np.mod(uu * 0.8 + vv, 9 * q) < 1.3 * q)
        level = np.where(left & (size > 3), np.maximum(level, 5), level)
        level = np.where(right & (size > 3), np.minimum(level, 3), level)
        level = np.where(lit, 6.0 + (mat.gloss > 0.9), level)
        level = np.where(dim & ~lit, 2.0, level)
        if wear > 0 and kind in ("metal", "paint", "poly") and size > 3:  # 모서리가 닳아 밝다
            level = np.where((lit | left | right) & (b > 0.68), 7.0, level)
        level = level + np.round(lift)
        col = self._ramp(self.tones(mat.ramp), level)
        if kind == "camo":
            two = blotch(uu, vv, 6 * q, n) > 0.54
            col = np.where(two[..., None], self._ramp(self.tones(mat.second), level), col)
        if wear > 0 and big and kind in ("paint", "metal") and mat is not NIGHT:  # 칠이 벗겨진 자리와 녹
            chip = m & (blotch(uu, vv, 2.2 * q, n + 21) > 0.86) & ~lit
            col[chip] = (np.array(rgb("#7a4a30")) if kind == "paint" else np.array(rgb("#6a4c40")))
            edge = _step(chip, 0, e) & m & ~chip
            col[edge] = np.minimum(255, col[edge] * 1.25 + 8)
        px[m] = col[m]
        al |= m

    def flat(self, m, col, k=1.0, add=False):
        super().flat(m, col, k, add)

    def stroke(self, a, b, w, col, k=1.0, free=False):
        """가는 줄은 도트 하나보다 얇으면 줄이면서 사라지므로 그만큼 굵힌다"""
        super().stroke(a, b, max(w, self.dot / S * 0.95) if k >= 0.45 else w, col, k, free)

    def stitch(self, *pts, col="#c8b48a"):
        """실밥: 한 땀씩 끊어진 줄"""
        q = self.dot / S
        for a, b in zip(pts, pts[1:]):
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            c = max(1, int(d / (q * 3)))
            for i in range(c):
                x, y = (a[j] + (b[j] - a[j]) * (i + 0.2) / c for j in (0, 1))
                x1, y1 = (a[j] + (b[j] - a[j]) * (i + 0.75) / c for j in (0, 1))
                self.stroke((x, y), (x1, y1), 0.1, col)


def palette(im, n=44, near=260):
    """큰 그림에 칠한 색 가운데 많이 쓴 것들"""
    a = np.asarray(im)
    px = a[a[..., 3] > 128][:, :3].astype(np.uint32)
    cols, count = np.unique((px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2], return_counts=True)
    cols = cols[np.argsort(-count)][:600]
    out = []
    for c in np.stack([cols >> 16 & 255, cols >> 8 & 255, cols & 255], 1).astype(np.int32):
        if all(((c - o) ** 2).sum() > near for o in out):  # 거의 같은 색은 하나로 친다
            out.append(c)
            if len(out) == n:
                break
    return np.array(out)


def snap(c, solid, pal):
    """섞여 흐려진 도트를 원래 칠한 색 가운데 가장 가까운 것으로 되돌린다"""
    out = c.copy()
    px = c[solid].astype(np.int32)
    if len(px):
        d = px[:, None] - pal[None]
        light = d.sum(2) / 3.0
        out[solid] = pal[(light ** 2 + 5.0 * ((d - light[..., None]) ** 2).sum(2)).argmin(1)].astype(np.uint8)  # 밝기보다 색감이 맞는 것을 고른다
    return out


def shrink(im, size, colors=40, outline=1, pal=None):
    """줄여서 도트로 만든다. 색은 큰 그림에 칠한 것만 쓴다"""
    a = np.asarray(im, float)
    al = a[..., 3:4] / 255.0
    pre = np.dstack([a[..., :3] * al, a[..., 3:4]]).astype(np.float32)
    small = np.dstack([np.asarray(Image.fromarray(pre[..., i]).resize(size, Image.BOX)) for i in range(4)])
    solid = small[..., 3] > 105
    c = small[..., :3] / np.maximum(1e-3, small[..., 3:4] / 255.0)
    c = snap(np.clip(c, 0, 255).astype(np.uint8), solid, pal if pal is not None else palette(im))
    c[~solid] = 0
    alpha = solid.copy()
    for _ in range(outline):
        p = np.pad(alpha, 1)
        rim = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~alpha
        c[rim] = OUTLINE
        alpha |= rim
    c[~alpha] = 0
    return Image.fromarray(np.dstack([c, alpha.astype(np.uint8) * 255]), "RGBA")


def spun(f, mid, steps=72, cell=80):
    """5도씩 돌린 게임 그림. mid는 칸의 가운데에 놓이는 u"""
    im = f.rgba()
    big = Image.new("RGBA", (cell * S, cell * S))
    big.paste(im, (round((cell / 2 - mid + f.u0) * S), round((cell / 2 + f.v0) * S)))
    # 정사각형 안쪽만 돌리면 잘리지 않는다
    pal = palette(im)
    pre = big.resize((cell * 4, cell * 4), Image.BOX)
    return [shrink(pre.rotate(-i * 360.0 / steps, Image.BICUBIC), (cell, cell), outline=0, pal=pal) for i in range(steps)]


def spread(f, tilt=0.0, size=(64, 56), k=K, fit=0.96):
    """상점 칸에 맞춰 줄일 몫. 작은 물건도 칸의 넉넉한 자리를 채운다"""
    im = f.rgba()
    im = im.crop(im.getbbox())
    if tilt:
        im = im.rotate(tilt, Image.NEAREST, expand=True)
        im = im.crop(im.getbbox())
    return min((size[0] * k * fit - 2) / im.width, (size[1] * k * fit - 2) / im.height, k * 4.2 / S)


def framed(f, tilt=0.0, size=(64, 56), k=K, fit=0.96):
    """상점 그림. 칸에 꽉 차게 맞추고 k배 해상도로 뽑는다"""
    im = f.rgba()
    im = im.crop(im.getbbox())
    if tilt:
        im = im.rotate(tilt, Image.BICUBIC, expand=True)
        im = im.crop(im.getbbox())
    w, h = size[0] * k, size[1] * k
    z = min((w * fit - 2) / im.width, (h * fit - 2) / im.height, k * 4.2 / S)
    dw, dh = max(1, round(im.width * z)), max(1, round(im.height * z))
    out = Image.new("RGBA", (w, h))
    small = shrink(ImageOps_pad(im), (dw + 2, dh + 2), pal=palette(im, 96, 60))
    out.paste(small, ((w - dw - 2) // 2, (h - dh - 2) // 2))
    return out


def ImageOps_pad(im):
    p = max(2, round(im.width / 60))
    out = Image.new("RGBA", (im.width + p * 2, im.height + p * 2))
    out.paste(im, (p, p))
    return out
