"""탄피와 예광탄(art/casing.png).

위 10줄: 탄피 종류마다 16방향 x 기울기 3가지(옆모습, 비스듬히, 뒷면) = 48칸 (칸 16x16)
그 아래: 구경별 예광탄 5줄 (칸 56x8, 머리가 x=48)

크기는 실제 탄피의 비율을 따른다(출처는 아래 표). 진짜 크기로는 한 도트도 안 되는 것이 있어 길이는 2.0 + 0.07 x mm 로 늘린다.

| 총 | 탄 | 탄피 길이 mm | 바닥 지름 mm | 목 지름 mm | 출처 |
|---|---|---|---|---|---|
| 권총, 쌍권총, 기관단총 | 9x19mm | 19.15 | 9.93 | 9.65 | en.wikipedia.org/wiki/9x19mm_Parabellum |
| 돌격소총, 유탄 소총, 의사 총 | 5.56x45mm | 44.70 | 9.58 | 6.43 | en.wikipedia.org/wiki/5.56x45mm_NATO |
| 경기관총, 미니건 | 7.62x51mm | 51.2 | 11.9 | 8.8 | en.wikipedia.org/wiki/7.62x51mm_NATO |
| 저격총 | .338 | 69.20 | 14.91 | 9.46 | en.wikipedia.org/wiki/.338_Lapua_Magnum |
| 대물 저격총 | .50 (12.7x99mm) | 99.31 | 20.42 | 14.22 | en.wikipedia.org/wiki/.50_BMG |
| 샷건, 슬러그 샷건 | 12게이지 70mm | 70 | 약 20 | 같음 | modernfirearms.net/en/cartridge/12-gauge-2 |
| 브레이커 | 못을 쏘는 큰 화약통 (게임 속 물건) | | | | |"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

BRASS = [(74, 46, 22), (128, 84, 34), (184, 132, 52), (226, 180, 88), (252, 228, 156)]
STEEL = [(38, 40, 48), (68, 72, 82), (106, 112, 124), (152, 158, 170), (206, 212, 222)]
RED = [(64, 14, 18), (112, 22, 26), (162, 34, 34), (204, 58, 48), (238, 116, 92)]
NAVY = [(18, 24, 44), (30, 42, 78), (46, 66, 118), (74, 100, 160), (128, 156, 208)]
COPPER = [(66, 28, 18), (112, 50, 30), (160, 82, 48), (204, 124, 78), (240, 184, 134)]


def size(mm):
    return 2.0 + 0.07 * mm


def neck(length, wide, thin, ink=BRASS):
    """병목 탄피: 몸통, 어깨, 목"""
    L, r, t = size(length), wide * 0.1 + 0.05, thin * 0.1

    def f(u):
        if u < 0.09:
            return r, ink
        if u < 0.17:
            return r * 0.78, ink  # 뽑는 홈
        if u < 0.72:
            return r * (1 - 0.06 * u), ink
        if u < 0.82:
            return r + (t - r) * (u - 0.72) / 0.1, ink
        return t, ink
    return L, f


def pipe(length, wide, ink, head=0.0, metal=BRASS):
    L, r = size(length), wide * 0.1 + 0.05

    def f(u):
        if u < 0.08:
            return r * 1.08, metal
        return r, metal if u < head else ink
    return L, f


KINDS = [
    pipe(19.15, 9.93, BRASS), neck(44.7, 9.58, 6.43), neck(51.2, 11.9, 8.8), neck(69.2, 14.91, 9.46), neck(99.31, 20.42, 14.22),
    pipe(70, 19.5, RED, 0.3), pipe(70, 19.5, NAVY, 0.3), pipe(58, 25, COPPER, 0.24, STEEL), pipe(84, 27, COPPER, 0.24, STEEL), pipe(6, 13, STEEL, 1.0, STEEL),
]


def draw(kind, turn, tilt):
    L, f = KINDS[kind]
    a = turn / 16 * math.tau
    long = (1.0, 0.62, 0.16)[tilt]
    cs, sn = math.cos(a), math.sin(a)
    S = 5
    n = 16 * S
    yy, xx = np.mgrid[0:n, 0:n]
    x, y = (xx + 0.5) / S - 8, (yy + 0.5) / S - 8
    u = (x * cs + y * sn) / (L * long) + 0.5
    v = -x * sn + y * cs
    col = np.zeros((n, n, 3))
    on = np.zeros((n, n), bool)
    face = f(0.0)[0]
    up = -cs if abs(cs) > 0.05 else 0.4  # 화면 위쪽이 밝다
    for i in range(n):
        for j in range(n):
            q = u[i, j]
            if 0 <= q <= 1:
                r, ink = f(q)
                if abs(v[i, j]) <= r:
                    k = v[i, j] * up / r  # 1 이면 빛을 받는 쪽
                    t = 4 if 0.25 < k < 0.7 else 3 if k > -0.1 else 2 if k > -0.6 else 1
                    if q > 0.94 and kind < 9:
                        t = 0 if tilt == 0 else 1
                    if 0.09 < q < 0.17 and kind in (1, 2, 3, 4):
                        t = max(0, t - 2)
                    col[i, j], on[i, j] = ink[t], True
    if tilt:  # 뒷면의 둥근 바닥과 뇌관
        bx, by = -cs * L * long / 2, -sn * L * long / 2
        w = 0.55 if tilt == 1 else 1.0
        du, dv = (x - bx) * cs + (y - by) * sn, -(x - bx) * sn + (y - by) * cs
        d = np.hypot(du / w, dv) / face
        ink = f(0.0)[1]
        for lo, hi, t in ((0.0, 0.36, 4), (0.36, 0.55, 1), (0.55, 0.86, 3), (0.86, 1.05, 2)):
            m = (d >= lo) & (d < hi)
            col[m], on[m] = ink[t], True
    im = np.zeros((16, 16, 4), np.uint8)
    for i in range(16):
        for j in range(16):
            m = on[i * S:(i + 1) * S, j * S:(j + 1) * S]
            if m.mean() > 0.42:
                c = col[i * S:(i + 1) * S, j * S:(j + 1) * S][m]
                val, cnt = np.unique(c, axis=0, return_counts=True)
                im[i, j, :3] = val[cnt.argmax()]
                im[i, j, 3] = 255
    return Image.fromarray(im, "RGBA")


def tracer(row):
    """머리는 희고 꼬리로 갈수록 붉어지며 가늘어진다. 구경이 클수록 길고 굵다"""
    long, half, tones = [
        (14, 0, ["fff4c8", "ffd878", "d8923c", "8a4c24"]), (22, 0, ["fffbe6", "ffe08a", "f0a844", "a85c28"]),
        (30, 1, ["fff6d8", "ffc85c", "f07c2c", "a83c1c"]), (38, 0, ["ffffff", "e4ecf4", "a8b4c4", "5c6474"]), (22, 0, ["ffe2dc", "ff9a80", "d8482c", "7c2018"])][row]
    im = np.zeros((8, 56, 4), np.uint8)
    for i in range(long):
        k = i / long
        c = tones[min(3, int(k * 4.2))]
        rgb = tuple(int(c[q:q + 2], 16) for q in (0, 2, 4))
        a = 255 if k < 0.55 else int(255 * (1 - (k - 0.55) / 0.5))
        x = 48 - i
        im[4, x] = (*rgb, a)
        if half and k < 0.5:
            im[3, x] = (*rgb, a)
        if i < (3 if row != 3 else 5):
            im[3, x] = (*rgb, 255)
    im[4, 49] = (255, 255, 255, 255)
    return Image.fromarray(im, "RGBA")


if __name__ == "__main__":
    page = Image.new("RGBA", (768, 200))
    for k in range(len(KINDS)):
        for tilt in range(3):
            for i in range(16):
                page.paste(draw(k, i, tilt), ((tilt * 16 + i) * 16, k * 16))
    for r in range(5):
        page.paste(tracer(r), (0, 160 + r * 8))
    page.save(Path(__file__).parent.parent / "art/casing.png")
