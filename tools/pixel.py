"""도트 그림을 그리는 작은 도구. 팔다리를 둥근 기둥으로 보고 빛을 계산해 몇 단계 색으로만 칠한다."""
import base64
import colorsys
import math
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / "art"
LIGHT = np.array([-0.30, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
OUTLINE = (14, 12, 20)
K = 1  # 게임 안의 1칸에 찍는 도트 수(가로, 세로). 자리와 크기는 모두 게임 칸으로 적는다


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
        self.px = np.zeros((h * K, w * K, 3), np.uint8)
        self.a = np.zeros((h * K, w * K), bool)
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
        x0 = max(0, int((min(p0[0], p1[0]) - m + self.ox) * K))
        x1 = min(self.w * K, int((max(p0[0], p1[0]) + m + self.ox) * K) + 2)
        y0 = max(0, int((min(p0[1], p1[1]) - m + self.oy) * K))
        y1 = min(self.h * K, int((max(p0[1], p1[1]) + m + self.oy) * K) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        x = (xx + 0.5) / K - self.ox
        y = (yy + 0.5) / K - self.oy
        d = p1 - p0
        length = max(1e-6, math.hypot(*d))
        raw = ((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / length ** 2
        t = np.clip(raw, 0, 1)
        cx, cy = p0[0] + d[0] * t, p0[1] + d[1] * t
        r = r0 + (r1 - r0) * t
        nx, ny = (x - cx) / r, (y - cy) / r
        dist = np.sqrt(nx ** 2 + ny ** 2)
        inside = dist <= 1.0
        nz = np.sqrt(np.clip(1 - dist ** 2, 0, 1))
        s = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        u = t * length
        v = (-(x - p0[0]) * d[1] + (y - p0[1]) * d[0]) / length
        self._paint(inside, s, u, v, length, mat, y0, y1, x0, x1, np.where(raw < 0, 9.0, (1 - dist) * r) if edge else None)

    def _paint(self, inside, s, u, v, length, mat, y0, y1, x0, x1, depth):
        level = 0.55 + s * 3.6
        level = level + (noise(np.floor(u * K), np.floor(v * K), mat.seed + 5) - 0.5) * 0.36
        cols = mat.ramp[np.clip(np.round(level), 0, 4).astype(int)]
        if mat.detail:
            for mask, sub, shift in mat.detail(u, v, length, mat.seed):
                r = np.array(sub) if sub is not None else mat.ramp
                c2 = r[np.clip(np.round(level + shift), 0, len(r) - 1).astype(int)]
                cols = np.where(mask[..., None], c2, cols)
        region = self.a[y0:y1, x0:x1]
        if depth is not None:
            # 이미 그려진 몸 위에 겹치는 가장자리는 어둡게 눌러서 부위를 나눈다
            rim = inside & region & (depth < 0.55)
            cols = np.where(rim[..., None], mat.ramp[0] * 0.75, cols)
        view = self.px[y0:y1, x0:x1]
        view[inside] = cols[inside].astype(np.uint8)
        region |= inside

    def poly(self, pts, mat, light=0.55):
        """평평한 조각(판, 옷자락)"""
        pts = [self.at(p) for p in pts]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1 = max(0, int((min(xs) + self.ox) * K) - 1), min(self.w * K, int((max(xs) + self.ox) * K) + 2)
        y0, y1 = max(0, int((min(ys) + self.oy) * K) - 1), min(self.h * K, int((max(ys) + self.oy) * K) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        x, y = (xx + 0.5) / K - self.ox, (yy + 0.5) / K - self.oy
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
        self._block(x, y, col, max(1, round(w * K)), max(1, round(h * K)))

    def _block(self, x, y, col, w, h):
        x0, y0 = int(math.floor((x + self.ox) * K)), int(math.floor((y + self.oy) * K))
        c = rgb(col) if isinstance(col, str) else col
        ya, yb, xa, xb = max(0, y0), min(self.h * K, y0 + h), max(0, x0), min(self.w * K, x0 + w)
        if ya < yb and xa < xb:
            self.px[ya:yb, xa:xb] = c
            self.a[ya:yb, xa:xb] = True

    def line(self, p0, p1, col, w=1):
        n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1])) * K) + 1
        s = max(1, int(w * K * 0.75))
        for i in range(n + 1):
            k = i / max(1, n)
            self._block(*self.at((p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k)), col, s, s)

    def steel(self, rim):
        """무기에만 닿은 테두리의 색"""
        out = np.zeros_like(self.px) + np.array(OUTLINE, np.uint8)
        total, n, body = np.zeros(self.px.shape), np.zeros(self.a.shape), np.zeros(self.a.shape, bool)
        h, w = self.a.shape
        tool, skin, col = np.pad(self.tool & self.a, 1), np.pad(self.a & ~self.tool, 1), np.pad(self.px.astype(float), ((1, 1), (1, 1), (0, 0)))
        for y, x in ((0, 1), (2, 1), (1, 0), (1, 2)):
            s = (slice(y, y + h), slice(x, x + w))
            total += col[s] * tool[s][..., None]
            n += tool[s]
            body |= skin[s]
        on = rim & (n > 0) & ~body
        out[on] = np.minimum(total[on] / n[on][:, None] * 0.36 + 14, 92).astype(np.uint8)
        return out

    def image(self, outline=True):
        a = self.a.copy()
        px = self.px.copy()
        if outline:
            p = np.pad(a, 1)
            near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            rim = near & ~a
            px[rim] = OUTLINE
            if hasattr(self, "tool"):  # 손에 든 무기의 테두리는 무기 색의 짙은 색으로: 가는 날이 검은 선에 묻히지 않는다
                px[rim] = self.steel(rim)[rim]
            a |= rim
        return Image.fromarray(np.dstack([px, a.astype(np.uint8) * 255]), "RGBA")


PAGE = 4096  # 그림 묶음 한 장의 폭
TABLE = {}  # 그림 이름: [한 줄의 칸 수, 줄 수, 밑에 까는 그림, 칸마다 (x, y, 폭, 높이, 칸 안의 자리 x, y)]


def fit(im):
    """둘레의 빈 곳을 잘라 낸다"""
    b = im.getbbox()
    return (im.crop(b), b[0], b[1]) if b else (None, 0, 0)


def over(im, base):
    """base 위에 겹치면 im이 되는 그림. 같은 점은 비운다"""
    a, b = np.asarray(im).copy(), np.asarray(base)
    a[(a == b).all(-1)] = 0
    return Image.fromarray(a, "RGBA")


def pack(groups, path):
    """groups: {이름: (줄들, 밑에 까는 이름)}. 빈 곳을 잘라 한 장에 빽빽하게 넣고 자리를 적어 둔다"""
    cells, spots = {}, {}
    for name, (rows, _) in groups.items():
        for j, row in enumerate(rows):
            for i, im in enumerate(row):
                cut, x, y = fit(im)
                key = (cut.size, cut.tobytes()) if cut else None
                spots[name, j, i] = (key, x, y)
                if cut:
                    cells[key] = cut
    width = min(PAGE, max(256, max(c.width for c in cells.values()) + 2, 1 << math.ceil(math.log2(math.sqrt(sum((c.width + 2) * (c.height + 2) for c in cells.values())) * 1.02))))
    x = y = tall = 1
    at = {}
    for key, c in sorted(cells.items(), key=lambda q: (-q[1].height, -q[1].width)):
        if x + c.width + 1 > width:
            x, y, tall = 1, y + tall + 2, 0
        at[key] = (x, y)
        tall = max(tall, c.height)
        x += c.width + 2
    out = Image.new("RGBA", (width, y + tall + 1))
    for key, c in cells.items():
        out.paste(c, at[key])
    ART.mkdir(exist_ok=True)
    out.save(ART / path, compress_level=4)
    for name, (rows, under) in groups.items():
        cols, nums = max(len(r) for r in rows), []
        for j in range(len(rows)):
            for i in range(cols):
                key, ox, oy = spots.get((name, j, i), (None, 0, 0))
                nums += [*at[key], *cells[key].size, ox, oy] if key else [0] * 6
        TABLE[name] = [cols, len(rows), under, nums]


def sheet(rows, path):
    pack({path[:-4]: (rows, "")}, path)


def write_table(path, name, note):
    """자리표를 GDScript로 적는다. 숫자가 많아 두 바이트씩 묶어 base64로 넣는다"""
    out = ["class_name " + name, "extends RefCounted", "## " + note, "", "const K := %d  ## 게임 1칸에 들어가는 도트 수" % K,
           "## 이름: [한 줄의 칸 수, 줄 수, 밑에 까는 그림, 칸마다 (x, y, 폭, 높이, 칸 안의 자리 x, y)]", "const DATA := {"]
    for key, (cols, rows, under, nums) in TABLE.items():
        out.append('\t"%s": [%d, %d, "%s", "%s"],' % (key, cols, rows, under, base64.b64encode(np.array(nums, "<i4").astype("<i2").tobytes()).decode()))
    Path(path).write_text("\n".join(out + ["}", ""]))
