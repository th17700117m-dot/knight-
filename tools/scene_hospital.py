"""격리 병원 배경. gen_scenes.py 가 부른다. 깨진 창밖의 밤, 창 너머 병동, 가까운 복도와 깜빡이는 등이 켜진 모습.

왼쪽부터 접수와 수납, 진료실, 간호사실, 격리 병실, 다인실, 응급 처치 수레, 막힌 승강기.
"""
import math

import numpy as np
from PIL import Image

from gen_scenes import OFF, WORLD, shade
from pixel import blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (G, TINY, TOP, W, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha, shoe, surface, tape)

PAINT = "#a4aa9c"  # 병원 벽: 위는 미색, 아래는 옅은 초록
MINT = "#7ea294"
RAIL = "#a48a62"
NIGHT = (0.56, 0.7, 1.0)


def far():
    """창밖: 비 오는 밤의 산등성이와 꺼진 동네"""
    w, h = 1500, 460
    xx, yy = grid(w, h)
    t = np.clip((yy - 60) / 220, 0, 1)[..., None]
    a = np.array(rgb("#121a2a"), float) * (1 - t) + np.array(rgb("#35465c"), float) * t
    cloud = blotch(xx, yy * 3, 80, 3) * 0.6 + blotch(xx, yy * 3, 24, 4) * 0.4
    a *= (0.6 + 0.8 * cloud)[..., None]
    a = np.floor(a / 5 + ((xx + yy) % 2)[..., None] * 0.5) * 5
    s = Room(w, h, 0, -TOP, 5)
    s.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"))
    r = s.r
    for x in range(w):
        y = 118 + math.sin(x * 0.011) * 14 + math.sin(x * 0.031 + 1) * 6 + math.sin(x * 0.3) * 1.2
        s.rect(x, y, 1, 200, "#1a2433")
        s.rect(x, y, 1, 1, "#4c607a")
    x = 0
    while x < w:
        bw, bh = r.randint(26, 58), r.randint(14, 54)
        c = shade("#111824", r.uniform(0.8, 1.3))
        s.rect(x, 172 - bh, bw, 200, c)
        s.rect(x, 172 - bh, bw, 1, "#3c4e66")
        for j in range(178 - bh, 200, 8):
            for i in range(4, bw - 5, 7):
                s.rect(x + i, j, 3, 4, "#c89048" if r.random() < 0.035 else shade(c, 0.6))
        x += bw + r.choice([0, 3, 9])
    save_alpha(s, "hospital_far.png")


def mid():
    """창 바로 앞의 나뭇가지와 비상계단. 나머지는 비어 있다"""
    w, h = 1910, 460
    s = Room(w, h, 0, -TOP, 6)
    r = s.r

    def twig(x, y, a, n, k):
        for _ in range(n):
            e, f = x + math.cos(a) * 5, y + math.sin(a) * 5
            s.line(x, y, e, f, "#0b1019", max(1, k))
            x, y = e, f
            a += r.uniform(-0.3, 0.3)
            if k > 0 and r.random() < 0.34:
                twig(x, y, a + r.choice([-0.8, 0.8]), n - 3, k - 1)
    for x in range(330, w, 210):
        twig(x, 230, -1.5 + r.uniform(-0.2, 0.2), 26, 4)
    save_alpha(s, "hospital_mid.png")


def ceiling(s):
    r = s.r
    s.rect(-OFF, -TOP, W, TOP + 34, "#1a2222")
    for x in range(-OFF, WORLD + 100, 46):  # 천장 판. 빠진 자리로 배관이 보인다
        for y in (-88, -58, -28, 2):
            q = r.random()
            if q < 0.1:
                s.rect(x, y, 45, 29, "#090c0d")
                s.rect(x, y + 9, 45, 4, "#4c3c32")
                s.rect(x, y + 9, 45, 1, "#7a5c48")
                s.rect(x, y + 18, 45, 6, "#364044")
                s.rect(x, y + 18, 45, 1, "#5c686c")
                if y == 2:
                    for k in range(r.randint(1, 3)):
                        a = x + r.randint(5, 40)
                        s.line(a, y + 20, a + r.randint(-7, 7), y + 36 + r.randint(0, 16), "#1a1e20")
            else:
                c = shade("#8c948a", r.uniform(0.75, 0.95) * (0.62 + (y + 90) / 230))
                s.rect(x, y, 45, 29, c)
                s.rect(x, y, 45, 1, shade(c, 1.25))
                for _ in range(14):
                    s.rect(x + r.randint(2, 42), y + r.randint(3, 26), 1, 1, shade(c, 0.7))
                if q > 0.86:
                    s.poly(blob(r, x + r.randint(10, 34), y + 15, r.randint(7, 15), 9, 12), shade("#6a5a44", 0.8 + (y + 90) / 400))
                    s.poly(blob(r, x + 22, y + 15, 6, 4, 12), shade(c, 0.85))
    s.rect(-OFF, 31, W, 4, "#54625e")
    s.rect(-OFF, 31, W, 1, "#94a49c")
    s.rect(-OFF, 35, W, 2, "#1a2222")


def wall(s, seed=61):
    """미색 벽과 옅은 초록 허리벽, 그 사이를 잇는 나무 손잡이"""
    s.im.paste(surface(W, 100, PAINT, 0, 0, seed, peel=0.77, under="#747a70", dirt=0.75), (0, TOP + 37))
    s.im.paste(surface(W, 76, MINT, 0, 0, seed + 4, peel=0.8, under="#62706a", dirt=0.7), (0, TOP + 134))
    r = s.r
    for x in range(-OFF, WORLD + 100, 96):  # 허리벽의 이음매
        s.rect(x, 140, 1, 62, shade(MINT, 0.6))
        s.rect(x + 1, 140, 1, 62, shade(MINT, 1.2))
    s.rect(-OFF, 120, W, 3, "#4c7c74")  # 벽의 띠
    s.rect(-OFF, 124, W, 1, "#4c7c74")
    s.rect(-OFF, 129, W, 9, RAIL)
    s.rect(-OFF, 129, W, 2, shade(RAIL, 1.4))
    s.rect(-OFF, 133, W, 1, shade(RAIL, 0.75))
    s.rect(-OFF, 137, W, 1, shade(RAIL, 0.5))
    s.rect(-OFF, 138, W, 3, "#3c4e48")
    for x in range(-40, WORLD + 100, 74):
        s.rect(x, 128, 5, 11, "#707c78")
        s.rect(x, 128, 1, 11, "#a8b4ac")
    s.rect(-OFF, G - 9, W, 9, "#4c5e58")
    s.rect(-OFF, G - 9, W, 1, "#a8b8ac")
    for _ in range(70):  # 벗겨진 띠와 침대에 긁힌 자국
        s.rect(r.randint(-60, WORLD + 60), 120, r.randint(3, 12), 5, shade(PAINT, r.uniform(0.75, 0.95)))
    for _ in range(60):
        s.rect(r.randint(-60, WORLD + 60), r.randint(160, 186), r.randint(6, 26), 1, shade(MINT, r.choice([0.72, 1.18])))


def plate(s, x, y, w, t, c="#2c5c78", fg="#e4ece4", h=14, sub=None):
    """벽에 붙은 이름판"""
    with s.bit(x, y, x + w, y + h, (2, 2)) as b:
        b.box(x, y, w, h, c)
        b.text(x + 4, y + (h - 12) // 2 + 1, t, fg, TINY)
        if sub:
            b.text(x + w - 11, y + (h - 12) // 2 + 1, sub, fg, TINY)


def hung(s, x, y, w, parts, c="#2c5c78"):
    """천장에 매단 안내판. parts: (글, 화살표 -1 0 1)"""
    with s.bit(x, y - 10, x + w, y + 18, None) as b:
        for k in (8, w - 10):
            b.rect(x + k, y - 10, 2, 10, "#5c6a6c")
        b.box(x, y, w, 17, c)
        u = x + 5
        for t, d in parts:
            if d < 0:
                b.poly([(u, y + 8), (u + 5, y + 3), (u + 5, y + 13)], "#e4ece4")
                u += 9
            b.text(u, y + 3, t, "#e4ece4", TINY)
            u += TINY.getlength(t) + 4
            if d > 0:
                b.poly([(u + 5, y + 8), (u, y + 3), (u, y + 13)], "#e4ece4")
                u += 9
            u += 6


def exit_sign(s, em, x, y):
    with s.bit(x, y, x + 34, y + 12, None) as b:
        b.box(x, y, 34, 12, "#1c6c48")
    e = em()
    e.rect(x + 2, y + 2, 30, 8, "#3cc080")
    e.text(x + 4, y, "비상구", "#f0fff4", TINY)


def sanitizer(s, x, y=146):
    """벽에 붙은 손 소독제"""
    with s.bit(x, y, x + 12, y + 26, (2, 2)) as b:
        b.box(x, y, 12, 18, "#c4ccc4")
        b.rect(x + 2, y + 3, 8, 7, "#5c9cb4")
        b.rect(x + 3, y + 4, 2, 5, "#a4d0dc")
        b.rect(x + 4, y + 18, 4, 3, "#6c7c7c")
        b.rect(x + 1, y + 24, 10, 2, "#8c9890")


def extinguisher(s, x):
    with s.bit(x, 178, x + 13, 212, (3, 1)) as b:
        b.rect(x, 208, 13, 3, "#3c4444")
        b.box(x + 2, 186, 9, 23, "#a83428")
        b.rect(x + 3, 187, 2, 20, "#dc6c58")
        b.rect(x + 3, 194, 7, 6, "#d4d0bc")
        b.rect(x + 5, 181, 3, 5, "#2c3434")
        b.line(x + 8, 183, x + 12, 196, "#1c2222")


def exam(s, st, x):
    """진료실: 시력표, 엑스레이 판, 진찰대, 키 재는 자, 의사 책상"""
    r = s.r
    plate(s, x + 4, 46, 46, "1 진료실", "#2c5c78")
    with s.bit(x + 6, 64, x + 38, 118, (3, 2)) as b:  # 시력표
        b.box(x + 6, 64, 32, 54, "#c8ccbc")
        rows = [(1, 7), (2, 5), (3, 4), (4, 3), (5, 2), (5, 2)]
        y = 68
        for j, (n, q) in enumerate(rows):
            for k in range(n):
                a = x + 22 - n * (q + 3) / 2 + k * (q + 3) + 1
                b.rect(a, y, q, q, "#22282a")
                if q > 2:  # 터진 고리
                    b.rect(a + 1, y + 1, q - 2, q - 2, "#c8ccbc")
                    d = (j + k) % 4
                    b.rect(*[(a + q - 2, y + q // 2, 2, 1), (a, y + q // 2, 2, 1), (a + q // 2, y, 1, 2), (a + q // 2, y + q - 2, 1, 2)][d], "#c8ccbc")
            y += q + 4
        b.rect(x + 8, 113, 28, 1, "#a83830")
    xray(s, st.em, x + 46, 62)
    # 진찰대: 종이를 깐 긴 의자와 발판
    with s.bit(x, 160, x + 84, 214, (4, 2)) as b:
        b.poly([(x + 2, 172), (x + 6, 166), (x + 22, 164), (x + 26, 172)], "#4c7a70")
        b.box(x, 172, 80, 9, "#4c7a70")
        b.rect(x + 1, 172, 78, 2, "#88b4a4")
        b.poly([(x + 18, 170), (x + 60, 170), (x + 62, 184), (x + 58, 190), (x + 52, 183), (x + 20, 181)], "#b8bcae")
        b.line(x + 24, 172, x + 26, 181, "#8c9488")
        b.line(x + 40, 172, x + 43, 182, "#8c9488")
        b.box(x + 3, 181, 74, 5, "#8c9a94")
        for k in (6, 70):
            b.rect(x + k, 186, 4, 24, "#74847e")
            b.rect(x + k, 186, 1, 24, "#b4c0b8")
        b.rect(x + 6, 199, 68, 2, "#74847e")
        b.box(x + 22, 200, 30, 10, "#6c7a78")
        b.rect(x + 23, 200, 28, 2, "#2c3434")
    s.splat(x + 48, 176, 9, "#5e191d")
    # 의사 책상과 의자
    with s.bit(x + 92, 134, x + 160, 214, (4, 2)) as b:
        b.box(x + 98, 140, 28, 21, "#8c9890")
        b.rect(x + 101, 143, 22, 14, "#0c1416")
        b.rect(x + 103, 146, 8, 1, "#3c6c6c")
        b.rect(x + 103, 149, 13, 1, "#3c6c6c")
        b.rect(x + 109, 161, 6, 4, "#5c6864")
        b.box(x + 92, 165, 64, 5, "#a08c6c")
        b.box(x + 94, 170, 22, 40, "#8a7858")
        for k in range(3):
            b.rect(x + 96, 173 + k * 12, 18, 10, "#9a8868")
            b.rect(x + 102, 177 + k * 12, 6, 1, "#d8ccac")
        b.rect(x + 151, 170, 3, 40, "#8a7858")
        b.rect(x + 132, 159, 8, 6, "#b4b8ac")  # 혈압계와 펜 통
        b.rect(x + 133, 160, 6, 2, "#4c8c78")
        b.line(x + 140, 162, x + 147, 172, "#3c4444")
        b.rect(x + 145, 158, 5, 7, "#4c6c8c")
        b.line(x + 146, 158, x + 145, 153, "#c8a43c")
        b.line(x + 148, 158, x + 149, 154, "#a83830")
        b.oval(x + 134, 188, 11, 3, "#3c5c74")
        b.rect(x + 133, 191, 3, 14, "#8c9a98")
        for k in (-8, 0, 8):
            b.line(x + 134, 204, x + 134 + k, 210, "#5c6a6a")


def nurse(s, st, x):
    """간호사실: 호출 표시판, 약장, 차트 꽂이, 모니터가 놓인 긴 대"""
    r, em = s.r, st.em
    w = 154
    with s.bit(x, 46, x + w, 66, (3, 2)) as b:
        b.box(x, 48, w, 17, "#2c6c5c")
        b.rect(x + 2, 49, w - 4, 1, "#7cbca4")
        b.text(x + 54, 51, "간호사실", "#ecf4e8")
        b.rect(x + 14, 52, 3, 9, "#ecf4e8")
        b.rect(x + 11, 55, 9, 3, "#ecf4e8")
    # 약장
    with s.bit(x + 2, 74, x + 62, 128, (3, 2)) as b:
        b.box(x + 2, 74, 60, 53, "#98a49c")
        b.rect(x + 5, 77, 54, 47, "#26302e")
        for j in range(3):
            y = 91 + j * 16
            b.rect(x + 5, y, 54, 2, "#98a49c")
            k = x + 7
            while k < x + 55:
                q = r.randint(3, 6)
                n = r.randint(6, 11)
                c = r.choice(["#8c5a34", "#c0c4b4", "#4c7c80", "#c0c4b4", "#8c4438", "#a89448"])
                if r.random() < 0.8:
                    b.rect(k, y - n, q, n, c)
                    b.rect(k, y - n, q, 2, shade(c, 0.6))
                    b.rect(k, y - n + 4, q, 3, "#d4d8c8")
                k += q + 1
        b.rect(x + 31, 77, 2, 47, "#98a49c")
        b.line(x + 8, 121, x + 26, 80, "#6c8884")
        b.poly(blob(r, x + 47, 98, 7, 9, 9), "#0c1212")
    # 호출 표시판
    with s.bit(x + 70, 76, x + 112, 112, (3, 2)) as b:
        b.box(x + 70, 76, 42, 35, "#b4bab0")
        b.rect(x + 72, 78, 38, 8, "#3c4c54")
        b.text(x + 82, 77, "호출", "#dce4dc", TINY)
        for k in range(6):
            a, y = x + 73 + k % 2 * 19, 89 + k // 2 * 7
            b.rect(a, y, 4, 4, "#5c2420")
            b.rect(a + 6, y + 1, 9, 1, "#5c6660")
            b.rect(a + 6, y + 3, 6, 1, "#5c6660")
    for k in (0, 3):
        em().rect(x + 73 + k % 2 * 19, 89 + k // 2 * 7, 4, 4, "#ff5a3c")
    with s.bit(x + 120, 76, x + 150, 118, (3, 2)) as b:  # 근무표
        b.box(x + 120, 76, 30, 42, "#c4c8b8")
        b.rect(x + 122, 78, 26, 5, "#4c7c74")
        for j in range(6):
            b.rect(x + 122, 87 + j * 5, 26, 1, "#8c948a")
            for k in range(4):
                if r.random() < 0.7:
                    b.rect(x + 129 + k * 5, 88 + j * 5, 3, 3, r.choice(["#5c7c9c", "#a85c48", "#7c8c5c"]))
        for k in range(1, 5):
            b.rect(x + 123 + k * 5, 83, 1, 33, "#8c948a")
    # 긴 대
    with s.bit(x - 2, 128, x + w + 4, 214, (5, 2)) as b:
        for k, a in enumerate((x + 14, x + 84)):
            b.box(a, 134, 28, 21, "#8c9890")
            b.rect(a + 3, 137, 22, 14, "#0c1416")
            if k == 0:
                for q in range(3):
                    b.rect(a + 5, 140 + q * 4, 12 - q * 3, 1, "#4c9c7c")
            else:
                for q in range(6):
                    b.line(a + 14, 144, a + 14 + math.cos(q) * 9, 144 + math.sin(q) * 6, "#8ca4a4")
            b.rect(a + 11, 155, 6, 3, "#5c6864")
        for k in range(8):  # 꽂아 둔 차트
            c = ["#4c6c8c", "#4c6c8c", "#a85c48", "#4c6c8c", "#5c8c74", "#4c6c8c", "#5c8c74", "#a85c48"][k]
            b.rect(x + 48 + k * 4, 143 + (k == 5) * 3, 3, 14, c)
            b.rect(x + 48 + k * 4, 146 + (k == 5) * 3, 3, 3, "#d8dccc")
        b.rect(x + 46, 155, 36, 3, "#74807a")
        b.box(x + 120, 148, 13, 9, "#d0d4c8")  # 전화
        b.rect(x + 119, 146, 15, 3, "#a8b0a4")
        for k in range(6):
            b.rect(x + 123 + k % 3 * 3, 151 + k // 3 * 2, 2, 1, "#5c6660")
        b.box(x - 1, 158, w + 2, 6, "#b8a47c")
        b.rect(x - 1, 158, w + 2, 1, "#e0d0a4")
        b.box(x + 1, 164, w - 2, 46, "#a8b0a4")
        for k in range(1, 4):
            b.rect(x + 1 + k * 38, 165, 1, 44, "#6c7870")
            b.rect(x + 2 + k * 38, 165, 1, 44, "#ccd4c8")
        b.rect(x + 1, 172, w - 2, 5, "#4c8c78")
        b.rect(x + 1, 203, w - 2, 7, "#5c6c66")
        b.poly([(x + 96, 177), (x + 122, 180), (x + 118, 199), (x + 104, 203), (x + 99, 190)], "#1c2624")
        b.line(x + 96, 177, x + 104, 203, "#dce4d8")
        b.splat(x + 70, 182, 11, "#64191d")
        b.hand(x + 52, 168, "#64191d")


def cart(s, x, kind):
    """바퀴 달린 수레. med: 약 서랍 수레, crash: 심장충격기가 놓인 응급 수레"""
    red = kind == "crash"
    c = "#a83c30" if red else "#b4bcb4"
    with s.bit(x - 4, 124, x + 52, 214, (4, 2)) as b:
        b.box(x, 164, 42, 42, c)
        for k in range(4):
            b.rect(x + 2, 167 + k * 10, 38, 8, shade(c, 1.15))
            b.rect(x + 2, 174 + k * 10, 38, 1, shade(c, 0.6))
            b.rect(x + 15, 170 + k * 10, 12, 2, "#e4e4d4" if red else "#5c6c74")
            b.rect(x + 4, 169 + k * 10, 6, 3, ["#c8a43c", "#4c8cac", "#5c9c74", "#d4d4c8"][k])
        b.box(x - 2, 160, 46, 4, "#ccd4cc")
        b.line(x + 44, 162, x + 49, 156, "#74847f", 2)
        for k in (4, 36):
            b.oval(x + k, 209, 3, 3, "#1c2222")
            b.rect(x + k, 208, 1, 1, "#8c9a98")
        if red:
            b.box(x + 4, 139, 32, 21, "#c4b070")  # 심장충격기
            b.rect(x + 7, 142, 17, 11, "#0c1614")
            for k in range(15):
                b.rect(x + 8 + k, 148 - {6: 4, 7: 2, 8: -3}.get(k, 0), 1, 1, "#4cc07c")
            b.rect(x + 27, 142, 6, 5, "#a83028")
            b.rect(x + 27, 149, 2, 2, "#4c8c5c")
            b.rect(x + 31, 149, 2, 2, "#3c4444")
            b.line(x + 34, 156, x + 44, 172, "#2c3434", 2)
            b.rect(x + 41, 171, 7, 8, "#2c3434")
            b.rect(x + 42, 178, 5, 2, "#c4ccc8")
            b.rect(x - 1, 130, 2, 30, "#94a2a0")
        else:
            for k, (q, n) in enumerate((("#8c5a34", 9), ("#c8ccbc", 7), ("#4c7c80", 11), ("#8c5a34", 6), ("#c8ccbc", 10))):
                b.rect(x + 3 + k * 6, 160 - n, 5, n, q)
                b.rect(x + 3 + k * 6, 160 - n, 5, 2, shade(q, 0.6))
                b.rect(x + 3 + k * 6, 160 - n + 3, 5, 2, "#e0e4d4")
            b.box(x + 34, 152, 8, 8, "#c8a43c")


def cabinet(s, x, seed):
    """침대 옆 상두대: 서랍, 작은 냉장고, 물병과 컵"""
    with s.bit(x, 150, x + 26, 214, (3, 2)) as b:
        b.box(x, 164, 25, 46, "#a08c68")
        b.rect(x + 2, 167, 21, 9, "#b4a07a")
        b.rect(x + 9, 171, 7, 1, "#5c5040")
        b.box(x + 2, 179, 21, 28, "#c4ccc4")
        b.rect(x + 19, 186, 1, 9, "#5c6864")
        b.rect(x + 5, 182, 6, 3, "#4c8c78")
        if seed:
            b.rect(x + 4, 155, 4, 9, "#7cacb8")
            b.rect(x + 4, 153, 4, 2, "#4c7c9c")
            b.rect(x + 12, 158, 6, 6, "#c08c5c")
            b.rect(x + 18, 160, 2, 2, "#c08c5c")
        else:
            b.rect(x + 4, 157, 8, 7, "#5c9468")  # 시든 화분
            b.line(x + 8, 157, x + 13, 150, "#6c6040")
            b.line(x + 8, 157, x + 3, 151, "#6c6040")
            b.rect(x + 13, 150, 2, 3, "#8c5c3c")
            b.rect(x + 15, 161, 8, 3, "#d0d4c4")


def headwall(s, x, no):
    """침대 머리맡 판: 산소 꼭지, 호출 단추, 이름표"""
    with s.bit(x, 134, x + 74, 152, (2, 2)) as b:
        b.box(x, 136, 72, 13, "#c4ccc0")
        b.rect(x, 143, 72, 1, "#8c9890")
        for k, c in enumerate(("#4c9c6c", "#c8b45c", "#5c8cb4")):
            b.oval(x + 7 + k * 9, 140, 2, 2, c)
            b.rect(x + 6 + k * 9, 145, 3, 2, "#5c6864")
        b.rect(x + 36, 138, 5, 8, "#3c4848")
        b.rect(x + 45, 138, 5, 8, "#3c4848")
        b.rect(x + 58, 138, 4, 4, "#d84c3c")
    s.line(x + 60, 142, x + 64, 166, "#d0c8b0")
    s.rect(x + 62, 166, 4, 6, "#d84c3c")
    if not no:
        return
    with s.bit(x + 24, 100, x + 60, 116, (2, 1)) as b:
        b.box(x + 24, 100, 34, 15, "#d0d4c4")
        b.rect(x + 25, 101, 32, 3, "#4c8c78")
        b.text(x + 27, 103, no, "#3c4844", TINY)
        b.rect(x + 46, 107, 9, 1, "#7c8880")
        b.rect(x + 46, 110, 6, 1, "#7c8880")


def window(s, x, y, w, h, style):
    """깨진 창. 밖은 밤이고 비가 온다"""
    r = s.r
    s.rect(x - 6, y - 6, w + 12, h + 12, "#3e4a48")
    s.rect(x - 6, y - 6, w + 12, 2, "#94a49c")
    s.rect(x - 6, y - 6, 2, h + 12, "#74847c")
    n = 3 if w > 90 else 2
    pw = w // n
    for k in range(n):
        a = x + k * pw
        s.hole(a + 1, y, pw - 3, h)
        broken = (k + style) % 2 == 0
        fill = (90, 120, 150, 40)
        if broken:
            for _ in range(8):
                side, u, v, m = r.randint(0, 3), r.uniform(0, pw - 14), r.uniform(0, h - 16), r.randint(9, 28)
                pts = [[(a + 1 + u, y), (a + u + 13, y), (a + u + r.randint(0, 10), y + m)], [(a + 1 + u, y + h - 1), (a + u + 13, y + h - 1), (a + u + r.randint(0, 10), y + h - m)],
                       [(a + 1, y + v), (a + 1, y + v + 15), (a + m * 0.55, y + v + 6)], [(a + pw - 3, y + v), (a + pw - 3, y + v + 15), (a + pw - m * 0.55, y + v + 9)]][side]
                s.d.polygon([(p + s.off, q - s.y0) for p, q in pts], fill=(110, 142, 166, 130))
                s.line(*pts[0], *pts[2], "#b4ccdc")
                s.line(*pts[1], *pts[2], "#7c98ac")
        else:
            s.d.rectangle([a + 1 + s.off, y - s.y0, a + pw - 3 + s.off, y + h - 1 - s.y0], fill=fill)
            s.d.polygon([(p + s.off, q - s.y0) for p, q in ((a + 5, y + h - 1), (a + 13, y + h - 1), (a + pw - 5, y), (a + pw - 13, y))], fill=(150, 180, 204, 60))
            for _ in range(16):
                s.rect(a + r.randint(3, pw - 5), y + r.randint(1, h - 6), 1, r.randint(1, 4), (170, 196, 220, 120))
            if r.random() < 0.8:
                s.hand(a + r.randint(6, pw - 14), y + r.randint(16, h - 30), "#5e161a")
        s.rect(a + pw - 3, y, 4, h, "#5a6864")
        s.rect(a + pw - 3, y, 1, h, "#94a49c")
    s.rect(x - 9, y + h + 4, w + 18, 5, "#7c8c86")
    s.rect(x - 9, y + h + 4, w + 18, 1, "#b8c8c0")
    s.rect(x - 9, y + h + 9, w + 18, 2, "#1c2422")
    for _ in range(12):  # 창턱의 유리 조각과 물
        s.rect(x + r.randint(0, w), y + h + 3, r.randint(1, 3), 1, "#b4ccdc")
        s.rect(x + r.randint(0, w), y + h + 10, 1, r.randint(4, 20), "#5c6c68")


def blinds(s, x, y, w, h):
    """반쯤 뜯겨 비스듬히 걸린 블라인드"""
    r = s.r
    s.rect(x, y - 2, w, 4, "#8c988e")
    for k in range(int(h / 4)):
        t = k * 0.35
        if r.random() < 0.88:
            s.line(x, y + 4 + k * 4 + t, x + w - r.randint(0, 4), y + 4 + k * 4 - t * 0.6, shade("#98a398", 1.0 - (k % 3) * 0.1), 2)
    s.line(x + 6, y, x + 7, y + h + 6, "#3c4642")
    s.line(x + w - 7, y, x + w - 9, y + h - 4, "#3c4642")


def bed(s, x, y, blood):
    with s.bit(x - 6, y - 52, x + 96, y + 6) as b:
        for k in (6, 80):
            b.rect(x + k, y - 14, 3, 12, "#5c6a6c")
            b.oval(x + k + 1, y, 3, 3, "#1c2022")
            b.rect(x + k, y - 1, 2, 2, "#74807e")
        b.box(x, y - 20, 90, 6, "#66767a")
        b.line(x + 10, y - 14, x + 78, y - 4, "#48565a")
        b.box(x + 1, y - 29, 88, 9, "#b4bcb0")
        b.poly([(x + 2, y - 29), (x + 4, y - 36), (x + 22, y - 36), (x + 25, y - 29)], "#c4ccc0")
        b.line(x + 4, y - 36, x + 22, y - 36, "#e4ece0")
        b.box(x - 3, y - 48, 4, 46, "#74848a")
        b.box(x + 89, y - 38, 4, 36, "#74848a")
        for k in (-44, -38):
            b.rect(x - 3, y + k, 4, 1, "#b0c0c4")
        if True:
            c = "#6c98a4"
            b.poly([(x + 34, y - 31), (x + 88, y - 30), (x + 89, y - 16), (x + 78, y - 9), (x + 60, y - 14), (x + 44, y - 6), (x + 36, y - 15)], c)
            for k in range(5):
                b.line(x + 42 + k * 9, y - 29, x + 40 + k * 10, y - 14, shade(c, 0.7))
            b.line(x + 34, y - 31, x + 88, y - 30, shade(c, 1.4))
        for k in range(6):  # 옆 난간
            b.rect(x + 34 + k * 8, y - 35, 1, 15, "#c8d0cc")
        b.rect(x + 33, y - 36, 43, 2, "#dce4e0")
        b.rect(x + 80, y - 26, 10, 10, "#d0d4c4")  # 발치의 차트
        b.rect(x + 82, y - 23, 6, 1, "#5c6c68")
        b.rect(x + 82, y - 20, 5, 1, "#5c6c68")
        if blood:
            b.poly(blob(b.r, x + 30, y - 25, 12, 4, 12), "#5e191d")
            for k in range(6):
                b.rect(x + 20 + k * 4, y - 23, 1, b.r.randint(4, 18), "#5e191d")
            b.rect(x + 62, y - 21, 7, 2, "#7a5a34")  # 묶던 끈
            b.line(x + 64, y - 20, x + 62, y - 6, "#7a5a34", 2)


def monitor(s, x, y):
    """바퀴 달린 심전도. 파형은 backdrop.gd 가 그린다. 화면은 (x + 4, y + 4) 24x15"""
    with s.bit(x - 4, y, x + 36, 214) as b:
        b.rect(x + 15, y + 26, 3, 210 - y - 28, "#74848a")
        b.box(x + 5, y + 46, 24, 4, "#5c6a6e")
        b.poly([(x + 3, 210), (x + 14, 204), (x + 19, 204), (x + 30, 210)], "#4c585c")
        b.rect(x + 1, 210, 5, 3, "#1c2022")
        b.rect(x + 27, 210, 5, 3, "#1c2022")
        b.box(x, y, 33, 26, "#8a9692")
        b.rect(x + 3, y + 3, 26, 17, "#060c0a")
        b.rect(x + 4, y + 22, 3, 2, "#b04030")
        b.rect(x + 9, y + 22, 3, 2, "#4c9060")
        b.rect(x + 14, y + 22, 12, 1, "#4c5854")
        b.line(x + 32, y + 12, x + 35, y + 34, "#2a3234")


def iv(s, x, y=212):
    """링거대. 봉지는 backdrop.gd 가 흔들리게 그린다. 거는 자리는 (x - 7, y - 84), (x + 8, y - 84)"""
    with s.bit(x - 12, y - 90, x + 14, y + 2) as b:
        b.rect(x, y - 86, 2, 84, "#94a2a4")
        b.rect(x, y - 86, 1, 84, "#c8d4d4")
        b.rect(x - 8, y - 86, 18, 2, "#94a2a4")
        b.rect(x - 8, y - 84, 1, 2, "#94a2a4")
        b.rect(x + 9, y - 84, 1, 2, "#94a2a4")
        b.poly([(x - 9, y), (x, y - 5), (x + 2, y - 5), (x + 11, y)], "#54625e")


def wheelchair(s, x, y, f=1):
    with s.bit(x - 22, y - 48, x + 32, y + 2) as b:
        P = lambda a, c: (x + a * f, y + c)
        b.poly([P(-10, -26), P(14, -26), P(14, -21), P(-10, -21)], "#33465c")
        b.poly([P(-13, -46), P(-8, -46), P(-6, -22), P(-11, -22)], "#33465c")
        b.line(*P(-13, -45), *P(-19, -45), "#a0acac", 2)
        b.line(*P(-8, -33), *P(9, -33), "#a0acac", 2)
        b.line(*P(13, -24), *P(20, -6), "#a0acac", 2)
        b.line(*P(18, -5), *P(27, -5), "#74807e", 2)
        for q, c in ((14, "#1c2224"), (12, "#8c9a98"), (10, "#1c2224")):
            b.oval(x - 3 * f, y - 14, q, q, c)
        for k in range(6):
            t = k / 6 * math.tau
            b.line(x - 3 * f, y - 14, x - 3 * f + math.cos(t) * 11, y - 14 + math.sin(t) * 11, "#74807e")
        b.oval(x - 3 * f, y - 14, 2, 2, "#b0bcb8")
        b.oval(x + 17 * f, y - 3, 3, 3, "#1c2224")
        b.splat(x + 2 * f, y - 25, 6, "#5e191d")


def ward_door(s, x, no, ajar=False):
    """병실 문. 열린 문은 안쪽에서 침대로 막아 놓았다"""
    s.rect(x - 5, 84, 60, G - 84, "#404c4a")
    s.rect(x - 5, 84, 60, 2, "#94a49c")
    s.rect(x - 5, 84, 2, G - 84, "#74847c")
    s.rect(x, 89, 50, G - 89, "#07090a")
    if ajar:
        for k in range(3):  # 안쪽에서 문을 막은 침대 난간
            s.rect(x + 2, 158 + k * 11, 13, 3, shade("#74847f", 0.75 - k * 0.12))
        s.rect(x + 6, 150, 2, 52, "#4c5a58")
        c = "#a08a66"
        s.poly([(x + 15, 89), (x + 50, 89), (x + 50, 209), (x + 15, 209)], c)
        s.rect(x + 15, 89, 1, 120, shade(c, 1.5))
        s.rect(x + 13, 91, 2, 118, "#1c2424")
        dx = x + 15
    else:
        c = "#a08a66"
        s.rect(x, 89, 50, 120, c)
        dx = x
    w = x + 50 - dx
    s.rect(dx + w * 0.3, 100, 14, 34, "#2c3836")
    s.rect(dx + w * 0.3 + 2, 102, 10, 30, "#0c1213")
    s.line(dx + w * 0.3 + 3, 128, dx + w * 0.3 + 10, 106, "#4c6468")
    s.rect(dx + 3, 152, 3, 14, "#b0bcb4")
    s.rect(dx + 2, 188, w - 4, 16, "#8c9894")
    s.rect(dx + 2, 188, w - 4, 1, "#c0ccc4")
    if ajar:  # 손톱으로 긁은 자국
        for k in range(4):
            s.line(x + 22 + k * 4, 146 + k % 2 * 3, x + 26 + k * 4, 176 - k * 3, "#d4c094")
            s.line(x + 23 + k * 4, 147 + k % 2 * 3, x + 27 + k * 4, 176 - k * 3, "#5c4a30")
        s.splat(x + 20, 160, 9, "#5e191d")
    with s.bit(x + 58, 92, x + 82, 116, (2, 2)) as b:
        b.box(x + 58, 92, 24, 4, "#4c8c78")
        b.box(x + 58, 96, 24, 18, "#c8ccbc")
        b.text(x + 63, 97, no[-3:], "#2c3834", TINY)
        b.rect(x + 61, 107, 17, 1, "#6c7870")
        b.rect(x + 61, 110, 11, 1, "#6c7870")


def xray(s, em, x, y):
    """엑스레이 판 석 장. 불이 들어온 판에 갈비뼈, 머리, 손이 비친다"""
    with s.bit(x, y, x + 112, y + 46) as b:
        b.box(x, y, 112, 46, "#4c5a5c")
        b.rect(x + 3, y + 40, 106, 2, "#2c3638")
    e = em()
    for k in range(3):
        a = x + 5 + k * 35
        lit = k != 1
        t = e if lit else s
        t.rect(a, y + 4, 32, 35, "#7ca4b4" if lit else "#1c282c")
        if not lit:
            s.poly(blob(s.r, a + 16, y + 21, 8, 9, 9), "#06090a")
            for q in range(6):
                t2 = q / 6 * math.tau
                s.line(a + 16, y + 21, a + 16 + math.cos(t2) * 15, y + 21 + math.sin(t2) * 15, "#64787c")
            continue
        t.rect(a + 2, y + 6, 28, 31, "#16262e")
        bone = "#a4c8d0"
        if k == 0:
            t.rect(a + 15, y + 8, 2, 28, bone)
            for q in range(6):
                for f in (-1, 1):
                    u = 11 - abs(q - 3)
                    t.line(a + 15 + f, y + 10 + q * 4, a + 15 + f * u, y + 12 + q * 4, "#6c98a4")
                    t.line(a + 15 + f * u, y + 12 + q * 4, a + 15 + f * (u - 1), y + 15 + q * 4, "#6c98a4")
            for q in range(4):  # 갈비뼈 안에 자란 것
                t.oval(a + 20 + q % 2 * 3, y + 20 + q * 3, 2, 2, "#d4ecec")
        else:
            t.oval(a + 16, y + 17, 10, 10, "#7cacb8")
            t.poly([(a + 9, y + 22), (a + 23, y + 22), (a + 21, y + 34), (a + 11, y + 34)], "#7cacb8")
            t.oval(a + 12, y + 18, 3, 3, "#0c181e")
            t.oval(a + 20, y + 18, 3, 3, "#0c181e")
            t.rect(a + 15, y + 22, 2, 4, "#0c181e")
            for q in range(5):
                t.rect(a + 11 + q * 2, y + 28, 1, 6, "#16262e")
            t.rect(a + 11, y + 30, 11, 1, "#16262e")


def reception(s, st):
    em, r = st.em, s.r
    # 뒷벽: 진료과 안내판, 창구 번호, 순번판
    with s.bit(40, 62, 118, 126, (4, 2)) as b:
        b.box(42, 64, 74, 60, "#c4ccc0")
        b.rect(43, 65, 72, 11, "#2c6c5c")
        b.text(48, 65, "층별 안내", "#ecf4e8", TINY)
        for k, (n, t) in enumerate((("3", "격리 병동"), ("2", "입원 병실"), ("1", "외래 접수"), ("B1", "주차장"))):
            y = 78 + k * 11
            b.rect(45, y + 1, 12, 9, ["#a83830", "#4c8c78", "#2c5c78", "#6c7870"][k])
            b.text(49 if len(n) == 1 else 46, y - 1, n, "#ecf4e8", TINY)
            b.text(61, y - 1, t, "#2c3834", TINY)
    with s.bit(128, 44, 290, 68) as b:
        b.box(128, 46, 160, 20, "#2c6c5c")
        b.rect(130, 48, 156, 1, "#7cbca4")
        b.rect(138, 51, 4, 10, "#ecf4e8")
        b.rect(135, 54, 10, 4, "#ecf4e8")
        b.text(150, 50, "TH 병원", "#ecf4e8")
        b.text(210, 52, "접수", "#c8e0d4", TINY)
        b.text(234, 52, "수납", "#c8e0d4", TINY)
        b.text(258, 52, "입원", "#c8e0d4", TINY)
    for k in range(3):  # 창구마다 순번 전광판
        a = 136 + k * 50
        with s.bit(a, 74, a + 44, 94, (2, 2)) as b:
            b.box(a, 74, 44, 18, "#2c3436")
            b.rect(a + 13, 77, 28, 12, "#0c0808")
            b.oval(a + 7, 83, 4, 4, "#c8a43c")
            b.text(a + 5, 77, str(k + 1), "#1c2020", TINY)
        if k != 1:
            em().text(a + 18, 76, ("127", "", "084")[k], "#ff6a3c", TINY)
    with s.bit(140, 98, 178, 120, (2, 2)) as b:  # 금연
        b.box(140, 98, 36, 20, "#d0d4c4")
        b.oval(151, 108, 7, 7, "#a83028")
        b.oval(151, 108, 5, 5, "#d0d4c4")
        b.rect(147, 107, 8, 2, "#3c4444")
        b.line(147, 112, 155, 104, "#a83028", 2)
        b.text(159, 102, "금연", "#a83028", TINY)
    with s.bit(190, 98, 230, 122, (2, 2)) as b:
        b.box(190, 98, 38, 22, "#d0d4c4")
        b.rect(191, 99, 36, 5, "#4c8c78")
        b.glyphs(194, 107, 30, 4, "#5c6864")
    with s.bit(300, 66, 324, 90) as b:  # 멈춘 시계
        b.oval(312, 78, 11, 11, "#4c5856")
        b.oval(312, 78, 9, 9, "#b4bcac")
        b.line(312, 78, 312, 71, "#1c2020")
        b.line(312, 78, 317, 81, "#1c2020")
        b.line(306, 71, 317, 86, "#6c7870")
    with s.bit(126, 128, 340, 214, (5, 2)) as b:  # 접수대
        for k, a in enumerate((146, 236)):  # 모니터
            b.box(a, 132, 30, 22, "#7c8884")
            b.rect(a + 3, 135, 24, 15, "#0a1012")
            b.rect(a + 12, 154, 6, 4, "#5c6864")
            if k:
                for q in range(6):
                    b.line(a + 14, 143, a + 14 + math.cos(q) * 9, 143 + math.sin(q) * 7, "#9cb0b4")
        b.box(190, 149, 14, 8, "#3c4442")  # 전화기와 늘어진 수화기
        b.line(203, 152, 212, 160, "#1c2020")
        b.poly([(286, 157), (288, 146), (296, 142), (306, 144), (310, 157)], "#98a098")  # 서류 더미
        for k in range(5):
            b.line(287, 155 - k * 2, 308, 155 - k * 2, "#6c746c")
        for a in (180, 270):  # 창구 사이 유리 칸막이
            b.rect(a, 128, 2, 29, "#a4b8b8")
            b.rect(a + 2, 130, 1, 27, "#6c8488")
        b.box(128, 157, 206, 7, "#b8a47c")
        b.rect(128, 157, 206, 1, "#e0d0a4")
        b.box(132, 164, 198, 47, "#a8b0a4")
        for k in range(132, 330, 33):
            b.rect(k, 165, 1, 45, "#6c7870")
            b.rect(k + 1, 165, 1, 45, "#ccd4c8")
        b.rect(132, 172, 198, 5, "#4c8c78")
        b.rect(132, 203, 198, 8, "#5c6c66")
        b.poly([(216, 164), (252, 164), (246, 186), (238, 192), (224, 184)], "#1c2422")  # 부서진 판
        b.line(216, 164, 224, 184, "#90aca4")
        b.text(146, 184, "번호표를 뽑으세요", "#3c4c46", TINY)
        b.splat(180, 162, 13, "#64191d")
        b.splat(290, 190, 9, "#64191d")
        b.hand(270, 168, "#64191d")
    with s.bit(98, 142, 124, 214, (4, 2)) as b:  # 번호표 기계
        b.box(104, 176, 12, 34, "#8c9890")
        b.box(98, 146, 24, 32, "#c4ccc4")
        b.rect(101, 149, 18, 12, "#1c3438")
        b.text(102, 149, "번호", "#7cd0b8", TINY)
        b.oval(110, 167, 4, 4, "#4c8c5c")
        b.oval(110, 166, 3, 3, "#7cc48c")
        b.rect(104, 173, 12, 2, "#1c2424")
        b.rect(106, 174, 7, 9, "#e4e8d8")
        b.rect(100, 209, 20, 2, "#5c6864")
    # 대기 의자
    with s.bit(346, 158, 440, 214, (4, 2)) as b:
        for k in range(4):
            a = 348 + k * 22
            if k == 2:
                continue
            b.poly([(a, 162), (a + 17, 162), (a + 18, 184), (a + 1, 184)], "#4c86a0")
            b.rect(a + 1, 162, 16, 2, "#94c4d4")
            for q in range(3, 16, 4):
                b.rect(a + q, 168, 1, 12, "#34687c")
            b.poly([(a - 1, 186), (a + 18, 186), (a + 20, 191), (a - 2, 191)], "#6ca4b8")
            b.rect(a - 1, 186, 19, 1, "#a8d0dc")
        b.poly([(390, 197), (408, 190), (412, 206), (396, 212)], "#4c86a0")  # 뜯겨 나간 의자
        b.line(390, 197, 408, 190, "#94c4d4")
        b.rect(347, 192, 88, 3, "#74847f")
        for k in (356, 424):
            b.rect(k, 195, 3, 15, "#74847f")
            b.rect(k - 5, 209, 13, 2, "#4c5a58")
def notice(s, x, y):
    with s.bit(x, y, x + 60, y + 40) as b:
        b.box(x, y, 60, 40, "#6a5640")
        b.rect(x + 2, y + 2, 56, 36, "#7c6a50")
        for k in range(9):
            a, c = x + 4 + (k % 4) * 14 + b.r.randint(-1, 1), y + 4 + (k // 4) * 13 + b.r.randint(-1, 1)
            if k in (5, 8):
                b.rect(a + 4, c, 1, 1, "#b04030")
                continue
            q = b.r.choice(["#b4b4a0", "#9ca4a0", "#b0a484", "#a8a8a0"])
            b.rect(a, c, 11, 11 if k < 8 else 8, q)
            b.rect(a + 5, c, 1, 1, "#b04030")
            b.rect(a + 2, c + 3, 7, 1, "#5c5c54")
            b.rect(a + 2, c + 5, 5, 1, "#5c5c54")
            b.rect(a + 2, c + 7, 6, 1, "#5c5c54")


def quarantine(s, st, x0, x1):
    """비닐로 막은 격리 구역. 비닐은 backdrop.gd 가 흔든다"""
    r = s.r
    s.rect(x0, 38, x1 - x0, G - 38, "#36423f")
    s.im.paste(surface(x1 - x0 - 12, G - 52, "#a0aca4", 30, 38, 88, False, 0.0, dirt=0.8), (x0 + 6 + OFF, TOP + 46))
    s.rect(x0, 38, x1 - x0, 9, "#8a7a34")
    s.rect(x0, 38, x1 - x0, 1, "#c0ac54")
    for k in range(x0, x1, 14):
        s.poly([(k, 47), (k + 6, 38), (k + 12, 38), (k + 6, 47)], "#22221c")
    with s.bit(x0 + 114, 50, x0 + 206, 72) as b:
        b.box(x0 + 114, 50, 92, 20, "#7c2824")
        b.rect(x0 + 116, 52, 88, 1, "#c05848")
        b.text(x0 + 122, 54, "격리 구역", "#f0e4cc")
        b.oval(x0 + 192, 60, 6, 6, "#d8b03c")
        b.rect(x0 + 191, 56, 2, 5, "#2a1c14")
        b.rect(x0 + 191, 63, 2, 1, "#2a1c14")
    # 음압기와 굵은 관
    with s.bit(x0 + 14, 74, x0 + 78, 212) as b:
        for k in range(0, 74, 3):
            t = k / 74
            a = x0 + 26 + math.sin(t * 3) * 9
            b.rect(a, 76 + k, 19, 3, shade("#8c948c", 1.05 if k % 6 else 0.68))
            b.rect(a, 76 + k, 2, 3, "#b8c0b4")
        b.box(x0 + 16, 150, 56, 58, "#7c8c8c")
        b.rect(x0 + 21, 156, 30, 34, "#2c3638")
        for k in range(8):
            b.rect(x0 + 22, 158 + k * 4, 28, 2, "#5c6a6c")
        b.rect(x0 + 56, 157, 11, 8, "#0c1412")
        for k in range(3):
            b.rect(x0 + 56, 170 + k * 5, 4, 3, ["#c05038", "#c0a040", "#48805c"][k])
        for k in (20, 62):
            b.oval(x0 + k, 209, 3, 3, "#1c2022")
    headwall(s, x0 + 104, "격리")
    bed(s, x0 + 106, 208, True)
    monitor(s, x0 + 222, 132)
    iv(s, x0 + 210)
    with s.bit(x0 + 252, 90, x0 + 316, 214, (3, 2)) as b:  # 방호복 걸이와 장화, 장갑 상자
        b.rect(x0 + 254, 96, 58, 3, "#94a2a0")
        for k, c in enumerate(("#c8c49c", "#b4bcb4", "#c8c49c")):
            a = x0 + 264 + k * 18
            b.rect(a, 99, 1, 4, "#5c6a6a")
            b.poly([(a - 5, 106), (a, 102), (a + 5, 106), (a + 6, 140), (a + 3, 162 - k * 5), (a, 150), (a - 3, 164 - k * 3), (a - 6, 140)], c)
            b.line(a, 105, a, 148, shade(c, 0.65))
            b.line(a - 5, 106, a - 6, 140, shade(c, 1.2))
            b.line(a + 3, 112, a + 4, 140, shade(c, 0.75))
            b.rect(a - 4, 122, 3, 1, shade(c, 0.6))
        for k in range(3):
            a = x0 + 258 + k * 13
            c = "#c8a43c" if k != 1 else "#3c4c50"
            b.poly([(a, 196), (a + 5, 196), (a + 6, 205), (a + 10, 208), (a + 10, 211), (a, 211)], c)
            b.rect(a, 196, 5, 2, shade(c, 0.6))
        b.box(x0 + 299, 176, 16, 9, "#4c7ca0")
        b.poly([(x0 + 303, 176), (x0 + 306, 171), (x0 + 311, 176)], "#c4d4dc")
        b.rect(x0 + 301, 179, 8, 1, "#dce4e4")
        b.box(x0 + 297, 185, 20, 26, "#a83c30")
        b.rect(x0 + 299, 188, 16, 10, "#d4d0bc")
        b.text(x0 + 303, 187, "폐", "#a83028", TINY)
    s.splat(x0 + 150, 120, 17, "#5e191d")
    s.hand(x0 + 96, 140, "#5e191d")
    for k in range(5):  # 벽을 긁어 내린 피
        s.line(x0 + 96 + k * 2, 146, x0 + 104 + k * 3, 172 + r.randint(-4, 8), "#5e191d")


def lift(s, st, x):
    """막힌 승강기. 문틈이 벌어져 있다"""
    s.rect(x - 8, 78, 112, G - 78, "#3c4848")
    s.rect(x - 8, 78, 112, 2, "#94a4a0")
    s.rect(x - 8, 78, 2, G - 78, "#74847c")
    s.rect(x, 88, 96, G - 88, "#050708")
    for k in range(3):
        s.rect(x + 40 + k * 8, 88, 1, 122, "#1c2224")
    for f, a in ((0, x), (1, x + 60)):
        w = 38 if not f else 36
        for q in range(w):
            s.rect(a + q, 88, 1, 122, shade("#7c8888", 0.9 + 0.16 * ((q // 5) % 2)))
        s.rect(a, 88, 1, 122, "#a8b4b0")
        s.rect(a + w - 1, 88, 1, 122, "#4c5858")
        s.poly([(a + w * (0.6 if not f else 0.1), 130), (a + w * (0.95 if not f else 0.4), 134), (a + w * (0.9 if not f else 0.35), 156), (a + w * (0.66 if not f else 0.08), 150)], "#5a6666")
    s.poly([(x + 38, 210), (x + 38, 128), (x + 30, 144), (x + 36, 168), (x + 32, 210)], "#050708")
    s.splat(x + 34, 156, 15, "#5e191d")
    for y in (118, 128, 138):
        s.hand(x + 30 + (y % 3) * 2, y, "#6a1c20")
    with s.bit(x + 24, 62, x + 72, 80) as b:
        b.box(x + 24, 62, 48, 14, "#23292a")
        b.rect(x + 28, 65, 40, 8, "#0c0808")
    with s.bit(x + 40, 48, x + 56, 60) as b:  # 비상등. 도는 빛은 backdrop.gd 가 그린다
        b.rect(x + 42, 50, 12, 8, "#a8281e")
        b.rect(x + 44, 50, 3, 8, "#e0604c")
        b.rect(x + 40, 57, 16, 3, "#3c4644")
    tape(s, x - 10, 108, x + 108, 124)
    tape(s, x - 10, 158, x + 108, 142)
    with s.bit(x + 110, 124, x + 124, 146) as b:
        b.box(x + 110, 124, 12, 20, "#94a09a")
        b.oval(x + 116, 130, 3, 3, "#c0a048")
        b.oval(x + 116, 138, 3, 3, "#3c4644")


def corridor():
    fl = floor_tiles(W, 150, ["#7f877c", "#777f75"], 34, 71, lost=0.015)
    st = Stage(41, fl)
    s, em, f, r = st.s, st.em, st.f, st.s.r
    ceiling(s)
    wall(s)
    reception(s, st)

    # 깨진 창과 휠체어
    window(s, 446, 60, 106, 62, 0)
    exam(s, st, 562)
    wheelchair(s, 500, 213)

    # 병실 문, 엑스레이
    ward_door(s, 726, "301", True)
    nurse(s, st, 800)
    sanitizer(s, 786, 144)
    ward_door(s, 962, "302")
    s.splat(988, 150, 15, "#5e191d")
    s.hand(972, 142, "#6a1c20")
    tape(s, 958, 128, 1016, 142)

    quarantine(s, st, 1072, 1400)

    # 침대가 늘어선 병실
    window(s, 1440, 58, 72, 66, 0)
    window(s, 1610, 58, 72, 66, 1)
    blinds(s, 1610, 58, 36, 50)
    s.rect(1404, 44, 320, 3, "#8c9a98")  # 커튼 봉
    s.rect(1404, 47, 320, 1, "#26302e")
    for a, n, c in ((1528, 58, "#56787a"), (1694, 34, "#56787a")):  # 찢긴 가림막
        for k in range(n):
            q = 0.72 + 0.34 * math.sin(k * 0.8) ** 2
            low = 172 + math.sin(k * 0.45) * 6 - (max(0, k - n * 0.55) ** 1.35 if a == 1528 else 0)
            s.rect(a + k, 48, 1, low - 48, shade(c, q))
            s.rect(a + k, low - 3, 1, 3, shade(c, q * 0.6))
        s.splat(a + n * 0.4, 128, 13, "#5e191d")
    bed(s, 1424, 209, False)
    monitor(s, 1534, 128)
    iv(s, 1524)
    bed(s, 1590, 210, True)
    iv(s, 1694)
    headwall(s, 1430, "")
    headwall(s, 1602, "")
    cabinet(s, 1562, 1)
    cart(s, 1734, "crash")
    with s.bit(1786, 60, 1812, 214, (3, 2)) as b:  # 산소통
        for k, c in enumerate(("#4c9c74", )):
            a = 1788 + k * 13
            b.box(a, 164, 13, 47, c)
            b.rect(a + 1, 165, 2, 45, shade(c, 1.4))
            b.rect(a + 2, 161, 9, 3, c)
            b.rect(a + 5, 154, 3, 7, "#b4c0b8")
            b.rect(a + 3, 176, 8, 9, "#d4d8c8")
            b.text(a + 3, 175, "산", "#2c4c3c", TINY)
    plate(s, 1410, 74, 22, "302", "#c8ccbc", "#2c3834")
    lift(s, st, 1816)
    exit_sign(s, em, 1950, 60)
    with s.bit(1946, 88, 2004, 150, (3, 2)) as b:  # 소화전
        b.box(1948, 90, 54, 58, "#a83830")
        b.rect(1951, 93, 48, 38, "#c04c40")
        b.oval(1964, 104, 5, 5, "#701c18")
        b.oval(1964, 104, 2, 2, "#ff8a6c")
        b.text(1954, 114, "소화전", "#f4e8d4", TINY)
        b.rect(1994, 108, 2, 8, "#e0d4bc")
        b.rect(1951, 134, 48, 11, "#7c2420")
    with s.bit(1936, 134, 2100, 220) as b:  # 쌓아 막은 침대
        for k, (a, c, t) in enumerate(((1944, 208, -2), (1956, 184, 3), (1950, 160, -4))):
            q = shade("#8c9c9c", 1.0 - k * 0.06)
            b.poly([(a, c - 14), (2100, c - 14 + t), (2100, c - 5 + t), (a, c - 5)], "#b4bcb0")
            b.line(a, c - 14, 2100, c - 14 + t, "#dce4d8")
            b.poly([(a - 2, c - 5), (2100, c - 5 + t), (2100, c + t), (a - 2, c)], q)
            b.line(a - 2, c - 5, 2100, c - 5 + t, shade(q, 1.4))
            b.box(a - 5, c - 24, 4, 26, q)
            for u in (24, 32, 40, 48):
                b.rect(a + u, c - 24, 1, 10, "#c8d0cc")
            b.rect(a + 23, c - 25, 27, 2, "#dce4e0")
            b.oval(a + 12, c + 3, 3, 3, "#1c2222")
        b.poly([(1978, 170), (2030, 172), (2034, 186), (2022, 194), (2004, 188), (1984, 192)], "#6c98a4")
        b.line(1978, 170, 2030, 172, "#a8ccd4")
        b.splat(2004, 178, 10, "#5e191d")
    notice(s, 1744, 82)
    hung(s, 446, 40, 86, (("진료실", 1), ("입원", 1)))
    hung(s, 1034, 42, 34, (("병동", 0),), "#4c8c78")
    extinguisher(s, 706)
    sanitizer(s, 1052, 144)
    s.text(350, 100, "문 열지 마", "#6a1c20")
    for k in range(3):
        s.rect(356 + k * 17, 114, 1, r.randint(5, 18), "#6a1c20")
    with s.bit(1024, 112, 1052, 214) as b:  # 의료 폐기물 통
        b.box(1026, 176, 26, 34, "#a08c34")
        b.rect(1026, 176, 2, 34, "#c8b458")
        b.box(1024, 171, 30, 6, "#8a2c28")
        b.text(1031, 186, "폐", "#2a2416")
        b.poly([(1031, 171), (1034, 163), (1043, 165), (1048, 171)], "#98a098")

    for i, x in enumerate((140, 390, 640, 890, 1140, 1390, 1640, 1890)):  # 천장 등
        state = ["on", "on", "a", "on", "on", "off", "b", "off"][i]
        with s.bit(x - 34, 28, x + 34, 44, None) as b:
            b.box(x - 33, 31, 66, 7, "#7c8a86")
            b.rect(x - 29, 38, 58, 2, "#4c5856")
            if state == "off":
                b.poly([(x - 10, 38), (x + 28, 38), (x + 26, 43), (x + 8, 41)], "#5c6864")
        if state != "off":
            on = None if state == "on" else state
            e = em(on)
            e.rect(x - 29, 38, 58, 3, "#f0fff8")
            e.rect(x - 1, 38, 2, 3, "#90a89c")
            st.light(x, 44, 160, 0.92 if x != 1140 else 0.6, (0.86, 1.0, 0.94), on)
    for a in (498, 1476, 1646):  # 창으로 드는 푸른 빛
        st.light(a, 96, 78, 0.55, NIGHT)
    st.light(664, 84, 90, 0.7, (0.5, 0.9, 1.0))
    st.light(877, 100, 110, 0.35, (0.8, 1.0, 0.86))
    st.light(165, 100, 60, 0.35, (1.0, 0.7, 0.4))
    st.light(1240, 150, 120, 0.4, (1.0, 0.84, 0.5))
    st.light(1866, 120, 150, 0.4, (1.0, 0.36, 0.28))

    # 앞에 놓인 것
    with s.bit(414, 184, 470, 222) as b:
        bag(b, 424, 214, "#6a4a58", 1)
        bag(b, 446, 214, "#4a5a68", 0)
    with s.bit(704, 200, 800, 222) as b:  # 넘어진 링거대
        b.line(716, 214, 790, 208, "#b4c0c0", 2)
        b.line(788, 202, 792, 215, "#94a2a4", 2)
        for k in (-7, 0, 7):
            b.line(716, 214, 708, 212 + k, "#74847f", 2)
        b.poly([(782, 211), (775, 220), (781, 221), (787, 214)], "#9ab8b0")
    with s.bit(36, 186, 60, 222) as b:
        bag(b, 38, 216, "#5a4a3c", 2)
    for x, y, c, d in ((486, 220, "#8c948c", 1), (770, 222, "#8c948c", 1), (1010, 220, "#4a3c38", -1), (1574, 224, "#8c948c", -1)):
        shoe(s, x, y, c, d)

    # 바닥
    f.rect(-OFF, G, W, 1, "#98a69e")
    for y, c in ((9, "#a84438"), (13, "#3c78a0"), (17, "#4c9468")):  # 갈 곳을 알려 주는 줄
        f.rect(28, G + y, 2060, 3, c)
        f.rect(28, G + y, 2060, 1, shade(c, 1.3))
        for _ in range(46):
            f.rect(r.randint(28, 2060), G + y, r.randint(3, 22), 3, r.choice(["#6c746c", "#747c72", "#5c645e"]))
    for _ in range(90):
        f.crack(r.randint(30, 2080), G + r.randint(6, 98), r.randint(4, 12), "#262e2c", 0.5)
    for x, y, n, t in ((236, 30, 74, 0.7), (738, 6, 56, 0.9), (1160, 12, 96, 0.55), (1620, 66, 64, -0.5), (1852, 6, 60, 0.8)):  # 끌고 간 핏자국
        drag(f, x, G + y, n, t, "#561519")
    for x0, y0 in ((900, 70), (1330, 60)):  # 맨발 자국
        for k in range(9):
            a, y = x0 + k * 17, G + y0 + (k % 2) * 7 - k
            f.oval(a, y, 3, 1, "#5e191d")
            f.rect(a + 4, y - 1, 1, 3, "#5e191d")
            f.rect(a - 5, y, 2, 1, "#5e191d")
    for _ in range(34):
        f.splat(r.randint(60, 2060), G + r.randint(8, 100), r.randint(5, 15), "#541519", False)
    for _ in range(80):  # 흩어진 차트, 약, 주사기
        x, y, q = r.randint(40, 2070), G + r.randint(6, 102), r.random()
        if q < 0.4:
            c = r.choice(["#98a094", "#8c9490", "#a0987c"])
            f.poly([(x, y), (x + 9, y - 1), (x + 11, y + 4), (x + 2, y + 5)], c)
            f.rect(x + 3, y + 1, 5, 1, shade(c, 0.6))
            f.rect(x + 3, y + 3, 4, 1, shade(c, 0.6))
        elif q < 0.8:
            for k in range(4):
                f.rect(x + r.randint(-6, 6), y + r.randint(-2, 2), 2, 1, r.choice(["#b4b8ac", "#a8703c", "#4c7c9c", "#a8443c"]))
        else:
            f.rect(x, y, 6, 1, "#a8b8b8")
            f.rect(x + 6, y, 3, 1, "#64747a")
            f.rect(x + 2, y, 2, 1, "#8c3c34")
    for x in (490, 1470, 1640):
        for _ in range(26):
            f.rect(x + r.gauss(0, 34), G + 2 + abs(r.gauss(0, 12)), r.choice([1, 1, 2]), 1, r.choice(["#8cacbc", "#b4d0dc", "#54707a"]))
    for _ in range(260):
        f.rect(r.randint(-60, 2090), G + r.randint(2, 104), r.choice([1, 1, 2]), 1, r.choice(["#84918b", "#36423f", "#6c6c5c"]))
    left_wall(s, "#56625e", "#5a5c50", "폐쇄")
    st.save("hospital", (0.36, 0.42, 0.46), {"a": (480, 320), "b": (1480, 320)}, wet=(0.61, 74, 33), mirror_k=0.55)


def build():
    far()
    mid()
    corridor()


if __name__ == "__main__":
    build()
