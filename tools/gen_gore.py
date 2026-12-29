"""피와 살점 그림. python3 tools/gen_gore.py -> art/gore.png
0~47줄 : 날아가는 핏방울 16x16, 크기 3줄 x 방향 16칸
48~     : 조각 16x16, 종류마다 한 줄, 모양 4 x 돌린 모습 4칸 (KINDS 순서). 옷, 가죽, 살갗은 회색으로 굽고 게임이 색을 입힌다
그 아래 : 바닥 핏자국 32x12 크기 3줄 x 8칸 (회색), 터지는 핏줄기 80x64 종류 9줄 x 6칸"""
import math
import numpy as np
from PIL import Image

from pixel import blotch

KINDS = ["meat", "bone", "skin", "cloth", "metal", "fur", "feather"]
W = 512
rng = np.random.default_rng(77)
sheet = np.zeros((48 + 16 * len(KINDS) + 36 + 64 * 9, W, 4), np.uint8)
BLOOD = ["#2a060d", "#560c16", "#84141f", "#ae2830", "#d8615c"]


def rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def put(x, y, mask, tone, ramp, alpha=255):
    """tone: 칸마다 ramp 의 몇 번째 색인가"""
    colours = np.array([rgb(c) for c in ramp], np.uint8)
    h, w = mask.shape
    cell = sheet[y:y + h, x:x + w]
    cell[mask, :3] = colours[np.clip(tone, 0, len(ramp) - 1)][mask]
    cell[mask, 3] = alpha


def grow(m):
    p = np.pad(m, 1)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def shade(m, ramp, flat=0.0):
    """왼쪽 위가 밝고 오른쪽 아래가 어두운 세 톤 + 검은 윤곽 (ramp[0])"""
    y, x = np.nonzero(m)
    cy, cx = y.mean(), x.mean()
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    lit = -(yy - cy) - (xx - cx) * 0.6 + rng.normal(0, 0.7, m.shape)
    tone = np.where(lit > 1.3, 3, np.where(lit > -1.3, 2, 1))
    line = grow(m) & ~m
    return m | line, np.where(line, 0, tone)


# 핏방울: 앞은 둥글고 뒤로 가늘게 끌린다
yy, xx = np.mgrid[0:16, 0:16] - 7.5
for s, (r, tail) in enumerate(((0.85, 2.6), (1.25, 5.0), (1.75, 7.6))):
    for a in range(16):
        t = a / 16 * math.tau
        u, v = xx * math.cos(t) + yy * math.sin(t), -xx * math.sin(t) + yy * math.cos(t)
        u = u - tail * 0.32
        q = np.clip(-u / tail, 0, 1)
        wide = r * (1 - q) ** 1.5 + 0.42 * (q < 0.96)  # 꼬리는 빠르게 가늘어져 한 도트로 끌린다
        m = np.where(u > 0, np.hypot(u, v) <= r + 0.25, (np.abs(v) <= wide) & (q < 1))
        if s == 2:  # 끝에서 한 알이 떨어져 나간다
            m &= ~((q > 0.62) & (q < 0.76))
        lit = -yy * 0.9 - xx * 0.35 - (-(math.sin(t) * tail * 0.32) * 0.9 - math.cos(t) * tail * 0.32 * 0.35)
        tone = np.where(q > 0.5, 1, np.where(lit > 0.5, 3, np.where(lit > -0.9, 2, 1)))
        tone = np.where((np.hypot(u + 0.3, v) < 0.75) & (r > 1.5) & (lit > 0.2), 4, tone)
        put(a * 16, s * 16, m, tone, BLOOD)


def blob(rx, ry, rough):
    a = np.arctan2(yy, xx)
    p = rng.random(4) * 6
    edge = 1 + rough * (np.sin(a * 2 + p[0]) * 0.5 + np.sin(a * 3 + p[1]) * 0.6 + np.sin(a * 5 + p[2]) * 0.4)
    return np.hypot(xx / rx, yy / ry) < edge


GREY = ["#1c1620", "#7c7c84", "#b0b0b8", "#e4e4ea"]
for k, kind in enumerate(KINDS):
    for shape in range(4):
        if kind == "meat":
            m = blob(2.4 + 0.5 * (shape % 3), 1.7 + 0.4 * (shape % 2), 0.32)
            m, tone = shade(m, 0)
            ramp = ["#22060c", "#6a1420", "#942634", "#c4544f"]
            if shape % 2:  # 살 밖으로 튀어나온 뼈
                for i in range(4):
                    y, x = 7 - i // 2, 9 + i
                    m[y:y + 2, x] = True
                    tone[y, x], tone[y + 1, x] = 5, 4
                ramp += ["#8c7c62", "#e6dabc"]
        elif kind == "bone":
            m = np.zeros((16, 16), bool)
            if shape == 0:  # 부러진 뼈
                m[7:9, 5:11] = True
                m[6:10, 4:6] = True
                m[7, 11] = True
            elif shape == 1:  # 갈비
                for i in range(8):
                    m[int(8.6 - 2.6 * math.sin(i / 7 * math.pi)), 4 + i] = True
                    m[int(9.4 - 2.6 * math.sin(i / 7 * math.pi)), 4 + i] = True
            elif shape == 2:
                m[7:9, 6:10] = True
                m[6, 8:10] = True
            else:  # 머리뼈 조각
                m = blob(3.0, 2.4, 0.2) & ~((np.hypot(xx - 0.8, yy - 1.8) < 1.5))
            m, tone = shade(m, 0)
            ramp = ["#2a1c1a", "#8c7c62", "#cfc3a2", "#f0e8cc"]
            low = m & (tone > 0) & (xx < -2)
            tone = np.where(low & (rng.random(m.shape) < 0.7), 4, tone)
            ramp.append("#9c1c28")
        elif kind == "metal":
            m = [blob(2.8, 1.5, 0.12), (np.abs(xx) < 2.2) & (np.abs(yy) < 1.8), blob(3.4, 2.4, 0.1) & (yy < 0.6), (np.abs(xx - yy * 0.6) < 1.2) & (np.abs(yy) < 2.6)][shape]
            m, tone = shade(m, 0)
            ramp = GREY
            tone = np.where(m & (tone == 3) & (rng.random(m.shape) < 0.25), 2, tone)
        elif kind == "cloth":
            m = blob(3.2, 2.2, 0.42) & ~((xx > 0.5) & (np.abs(yy - 0.5) < 0.6) & (shape % 2 == 0))
            m, tone = shade(m, 0)
            ramp = GREY
            tone = np.where((tone == 3) & (((xx + yy) % 3) < 1), 2, tone)  # 올이 풀린 천
        elif kind == "feather":
            c = yy + 0.25 * xx
            m = (np.abs(c) < 1.6 * np.clip(1 - (xx / 4.6) ** 2, 0, 1)) | (np.abs(c) < 0.5) & (np.abs(xx) < 5.5)
            m, tone = shade(m, 0)
            tone = np.where(m & (np.abs(c) < 0.5) & (tone > 0), 3, tone)
            ramp = GREY
        else:
            m = blob(2.4 + 0.4 * shape, 1.7, 0.3 if kind == "skin" else 0.5)
            m, tone = shade(m, 0)
            ramp = GREY
        if kind in ("cloth", "skin", "fur"):  # 한쪽 끝에 피가 배어 있다
            ramp = ramp + ["#9c1c28", "#6d1019"]
            tone = np.where(m & (tone > 0) & (xx + yy > 1.6), np.where(tone > 1, 4, 5), tone)
        for turn in range(4):
            put((shape * 4 + turn) * 16, 48 + k * 16, np.rot90(m, -turn), np.rot90(tone, -turn), ramp)

# 바닥 핏자국: 가운데는 흥건하고 가장자리에 튄 점과 갈래가 있다
top = 48 + 16 * len(KINDS)
Y, X = np.mgrid[0:12, 0:32] + 0.5
for s, (rx, ry) in enumerate(((2.6, 1.3), (5.5, 2.2), (10.5, 3.6))):
    for i in range(8):
        a = np.arctan2((Y - 6) / ry, (X - 16) / rx)
        d = np.hypot((X - 16) / rx, (Y - 6) / ry)
        p = rng.random(5) * 6
        edge = 0.85 + 0.2 * np.sin(a * 3 + p[0]) + 0.16 * np.sin(a * 5 + p[1]) + 0.12 * np.sin(a * 8 + p[2])
        m = d < edge
        for _ in range(3 + s * 3):
            t, far = rng.random() * math.tau, rng.uniform(1.05, 1.42)
            x, y = 16 + math.cos(t) * rx * far, 6 + math.sin(t) * ry * far
            wide = rng.integers(1, 2 + s)
            m |= (np.abs(X - x) <= wide / 2 + 0.2) & (np.abs(Y - y) <= 0.5)
        inner = d < edge * 0.62
        tone = np.where(inner, 2, 1)
        tone = np.where((np.abs(Y - 6 + ry * 0.35) < 0.5) & (np.abs(X - 16 + rx * 0.2) < rx * 0.3) & (s > 0), 3, tone)  # 젖은 윤기
        put(i * 32, top + s * 12, m, tone, ["#000000", "#9a9a9a", "#cccccc", "#ffffff"])

# 터지는 핏줄기: 알갱이를 날려 지나온 길을 칠한다. 0~2 옆으로, 3~4 위로(머리), 5~6 사방으로(폭발)
top += 36
Y, X = np.mgrid[0:64, 0:80] + 0.5
for kind in range(9):
    small = kind > 6  # 7~8 맞을 때마다 튀는 작은 것
    n = 9 if small else 26 if kind < 3 else 24 if kind < 5 else 44
    ox, oy = (16, 34) if kind < 3 or small else (40, 44) if kind < 5 else (40, 34)
    if small:
        ang = rng.normal(-0.12, 0.42, n)
        v = rng.uniform(0.3, 1.0, n) * 26
    elif kind < 3:
        ang = rng.normal(-0.12, 0.34, n)
        v = rng.uniform(0.25, 1.0, n) * 56 * np.cos(ang) ** 2
    elif kind < 5:
        ang = rng.normal(-math.pi / 2, 0.5, n)
        v = rng.uniform(0.3, 1.0, n) * 42
    else:
        ang = rng.random(n) * math.tau
        v = rng.uniform(0.35, 1.0, n) * 34
    size = rng.uniform(0.8, 2.3, n) * (0.62 if small else 1.25 if kind > 4 else 1.0)
    for f in range(6):
        k = (f + 1) / 6
        field = np.zeros((64, 80))
        for j in range(n):
            go = lambda q: (ox + math.cos(ang[j]) * v[j] * (1 - (1 - q) ** 2.2), oy + math.sin(ang[j]) * v[j] * (1 - (1 - q) ** 2.2) + 13 * q * q)
            x1, y1 = go(k)
            x0, y0 = go(max(0.0, k - 0.34 + 0.1 * k))
            dx, dy = x1 - x0, y1 - y0
            q = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
            r = size[j] * (0.35 + 0.65 * q) * (1.35 - 1.05 * k)
            field = np.maximum(field, r - np.hypot(X - x0 - dx * q, Y - y0 - dy * q))
        if f < 2:  # 처음엔 한 덩이로 터진다
            field = np.maximum(field, (2.6 if small else 5.5 if kind > 4 else 4.0) - f * 2 - np.hypot(X - ox, Y - oy))
        field += (field > 0) * (blotch(X - ox + kind * 40, Y + f * 2, 3.2, kind) - 0.55) * (1.5 if not small else 0.9)  # 줄기가 끊기고 뭉치며 울퉁불퉁하다
        m = field > 0
        lone = np.pad(m, 1)
        lone = lone[:-2, 1:-1].astype(int) + lone[2:, 1:-1] + lone[1:-1, :-2] + lone[1:-1, 2:]
        # 위쪽 가장자리는 빛을 받고 아래쪽은 검붉다. 방울 끝만 반짝인다
        under = np.pad(field, ((0, 1), (0, 0)))[1:]
        above = np.pad(field, ((1, 0), (0, 0)))[:-1]
        lit = field * 0.55 + (under - above) * 0.75 + rng.normal(0, 0.16, field.shape)
        tone = np.where(lit > 1.75, 4, np.where(lit > 0.95, 3, np.where(lit > 0.3, 2, np.where(lit > -0.25, 1, 0))))
        put(f * 80, top + kind * 64, m, tone, BLOOD)
Image.fromarray(sheet).save("art/gore.png")
Image.fromarray(sheet).resize((W * 3, sheet.shape[0] * 3), 0).save("/tmp/gore3.png")
print(sheet.shape)
