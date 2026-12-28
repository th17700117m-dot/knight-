"""무기와 장비를 크게 그리는 도구. 한 번 크게 그려서 상점 그림(두 배 해상도)과 게임 그림(5도씩 돌린 칸)을 함께 뽑는다.
u는 총구 쪽, v는 아래쪽이고 자리는 게임 안의 1픽셀 단위다."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pixel import OUTLINE, blotch, noise, ramp, rgb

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
        g = mat.gloss
        if shade in ("cyl", "given"):
            level = 2.5 + 1.0 * np.cos((t - 0.24) * 3.4) - 1.5 * t + g * 1.25 * np.exp(-((t - 0.2) / 0.085) ** 2) + 0.55 * np.exp(-((t - 0.95) / 0.05) ** 2)
        else:
            level = 2.95 - 1.15 * t
        level = level + lift
        # 모서리: 위와 왼쪽은 빛을 받고 아래와 오른쪽은 어둡다
        def moved(dy, dx):
            out = np.zeros_like(m)
            out[max(0, dy):m.shape[0] + min(0, dy), max(0, dx):m.shape[1] + min(0, dx)] = m[max(0, -dy):m.shape[0] + min(0, -dy), max(0, -dx):m.shape[1] + min(0, -dx)]
            return out
        edge = 4
        lit = m & ~moved(edge, 1)
        dim = m & ~moved(-edge, -1)
        level = level + (1.0 if shade == "flat" else 0.45) * lit - 0.95 * dim
        n = self.seed
        self.seed += 1
        a, b = (uu, vv) if along is None else (along[win], vv)
        col2 = None
        if mat.kind == "metal":
            level = level + (noise(np.floor(uu / 7), np.floor(vv * 5), n) - 0.5) * 0.35 + (blotch(uu, vv, 3.5, n) - 0.5) * 0.45
            worn = lit & (blotch(uu, vv, 1.6, n + 3) > 0.62)
            level = level + worn * 1.3 * wear
        elif mat.kind == "wood":
            wave = np.sin((vv * 4.2 + blotch(uu, vv, 7, n) * 7 + uu * 0.05) * 2.3)
            level = level + wave * 0.45 + (noise(np.floor(uu / 2.2), np.floor(vv * 6), n) - 0.5) * 0.6
            level = level - 1.4 * (blotch(uu / 5, vv * 2.5, 1.0, n + 4) > 0.8)
        elif mat.kind == "grip":
            level = level + 0.75 * (((np.floor(uu * 1.7 + vv * 1.7) + np.floor(uu * 1.7 - vv * 1.7)) % 2) - 0.5)
        elif mat.kind == "poly":
            level = level + (noise(np.floor(uu * 4), np.floor(vv * 4), n) - 0.5) * 0.5
        elif mat.kind == "paint":
            level = level + (blotch(uu, vv, 4, n) - 0.5) * 0.6
            chip = lit & (blotch(uu, vv, 1.3, n + 3) > 0.6)
            level = np.where(chip, 4.6, level) if wear > 0 else level
            level = level - 1.2 * wear * (blotch(uu, vv * 1.6, 1.7, n + 5) > 0.83)
        elif mat.kind == "cloth":
            level = level + 0.35 * ((np.floor(uu * 2.5) + np.floor(vv * 2.5)) % 2 - 0.5) + (blotch(uu, vv, 5, n) - 0.5) * 0.9
        elif mat.kind == "camo":
            col2 = blotch(uu, vv, 3.2, n) > 0.54
            level = level + 0.3 * ((np.floor(uu * 2.5) + np.floor(vv * 2.5)) % 2 - 0.5)
        elif mat.kind == "glass":
            level = level + 0.9 + 0.8 * np.sin(uu * 1.1 + vv * 1.9 + blotch(uu, vv, 3, n) * 5) * 0.5
        col = self._ramp(mat.ramp, level)
        if col2 is not None:
            col = np.where(col2[..., None], self._ramp(mat.second, level), col)
        px, al = self.px[win], self.a[win]
        if shadow:  # 겹치는 자리에 드리운 그림자
            soft = Image.fromarray((np.roll(np.roll(m, 5, 0), 3, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
            dark = np.asarray(soft) / 255.0 * shadow * al * ~m
            px *= (1 - dark)[..., None]
        px[m] = col[m]
        al |= m

    @staticmethod
    def _ramp(r, level):
        level = np.clip(level, 0, len(r) - 1.001)
        i = np.floor(level).astype(int)
        f = (level - i)[..., None]
        return r[i] * (1 - f) + r[i + 1] * f

    def flat(self, m, col, k=1.0, add=False):
        """이미 그린 자리 위에만 덧칠한다"""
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


def shrink(im, size, colors=40, outline=1):
    """상자 평균으로 줄이고, 색 수를 줄여 도트로 만든다"""
    a = np.asarray(im, float)
    al = a[..., 3:4] / 255.0
    pre = np.dstack([a[..., :3] * al, a[..., 3:4]]).astype(np.float32)
    small = np.dstack([np.asarray(Image.fromarray(pre[..., i]).resize(size, Image.BOX)) for i in range(4)])
    solid = small[..., 3] > 105
    c = small[..., :3] / np.maximum(1e-3, small[..., 3:4] / 255.0)
    # 줄이면서 흐려진 명암을 살린다
    c = np.clip((c - 74) * 1.14 + 78, 0, 255).astype(np.uint8)
    c[~solid] = 0
    if colors:
        pal = Image.fromarray(c).quantize(colors, method=Image.MEDIANCUT, dither=0)
        c = np.asarray(pal.convert("RGB")).copy()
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
    pre = big.resize((cell * 4, cell * 4), Image.BOX)
    return [shrink(pre.rotate(-i * 360.0 / steps, Image.BICUBIC), (cell, cell), 0) for i in range(steps)]


def framed(f, tilt=0.0, size=(64, 56), k=2, fit=0.94):
    """상점 그림. 칸에 꽉 차게 맞추고 k배 해상도로 뽑는다"""
    im = f.rgba()
    im = im.crop(im.getbbox())
    if tilt:
        im = im.rotate(tilt, Image.BICUBIC, expand=True)
        im = im.crop(im.getbbox())
    w, h = size[0] * k, size[1] * k
    z = min((w * fit - 2) / im.width, (h * fit - 2) / im.height, k * 2.1 / S)
    dw, dh = max(1, round(im.width * z)), max(1, round(im.height * z))
    out = Image.new("RGBA", (w, h))
    small = shrink(ImageOps_pad(im), (dw + 2, dh + 2), 44)
    out.paste(small, ((w - dw - 2) // 2, (h - dh - 2) // 2))
    return out


def ImageOps_pad(im):
    p = max(2, round(im.width / 60))
    out = Image.new("RGBA", (im.width + p * 2, im.height + p * 2))
    out.paste(im, (p, p))
    return out
