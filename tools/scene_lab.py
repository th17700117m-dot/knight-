"""마지막 밤의 무대. 병원 지하 실험실. gen_scenes.py 가 부른다. 아주 어둡고, 수술등이 켜지면 가운데만 드러난다.

왼쪽부터 계단 문과 쓰러진 사람들, 수술대, 배양 수조, 시체가 놓인 곳, 냉장 보관장과 실험대, 무전기가 놓인 책상.
"""
import math

import numpy as np
from PIL import Image

from gen_scenes import OFF, WORLD, shade
from pixel import blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (COLD, G, RED, TINY, TOP, W, WARM, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha, screen,
                       sheet_body, shoe, slumped, surface, tape)

TABLE = 520  # 수술대 한가운데. 마지막 보스가 여기서 나온다 (scripts/backdrop.gd 와 같은 자리)
TANKS = [742, 812, 882, 952]  # 배양 수조
TOXIC = (0.42, 1.0, 0.6)


def ceiling(s):
    r = s.r
    s.im.paste(surface(W, TOP + 40, "#343c3e", 40, 22, 5, lost=0.0), (0, 0))
    for x in range(-OFF, WORLD + 100, 128):
        s.rect(x, -TOP, 16, TOP + 40, "#3a4446")
        s.rect(x, -TOP, 1, TOP + 40, "#66757a")
        s.rect(x + 16, -TOP, 4, TOP + 40, "#0e1213")
    for y, h, c in ((-66, 14, "#444f54"), (-38, 6, "#5a4030"), (-20, 20, "#4a555a"), (6, 6, "#5c4434"), (16, 5, "#3c5650"), (24, 4, "#4a3c44")):
        for k in range(h):
            t = k / h
            s.rect(-OFF, y + k, W, 1, shade(c, 1.4 - 1.1 * t if h > 8 else 1.35 - 0.9 * t))
        for x in range(-70 + (y * 7) % 60, WORLD + 90, 96 if h > 8 else 142):
            s.rect(x, y - 1, 4, h + 2, shade(c, 0.6))
            s.rect(x, y - 1, 1, h + 2, shade(c, 1.5))
            s.rust(x, y + h, 6, 2)
    for x in (300, 700, 1090, 1480, 1830):  # 환풍구
        with s.bit(x, -24, x + 54, 8, None) as b:
            b.box(x, -22, 54, 26, "#525e62")
            for k in range(5):
                b.rect(x + 5, -18 + k * 4, 44, 2, "#0c1011")
    s.rect(-OFF, 38, W, 3, "#0c1011")
    s.rect(-OFF, 37, W, 1, "#66757a")


def wall(s):
    s.im.paste(surface(W, G - 41, "#66726e", 14, 10, 101, lost=0.035, under="#3e3a36"), (0, TOP + 41))
    s.im.paste(surface(W, 54, "#4e5a58", 0, 0, 104, peel=0.7), (0, TOP + 156))
    s.rect(-OFF, 154, W, 2, "#8a9890")
    s.rect(-OFF, 156, W, 1, "#1c2222")
    s.rect(-OFF, G - 7, W, 7, "#262e2e")
    s.rect(-OFF, G - 7, W, 1, "#5c6a66")
    r = s.r
    for x in range(20, WORLD + 60, 64):  # 물때
        if r.random() < 0.6:
            for _ in range(8):
                s.rect(x + r.randint(0, 30), 41, 1, r.randint(20, 110), "#3a4442")


def surgical(st):
    """수술대와 수술등. 켜진 모습은 lit 이름의 등에 담긴다"""
    s, em, r = st.s, st.em, st.s.r
    x = TABLE
    with s.bit(x - 76, 34, x + 76, 96) as b:  # 천장에 매달린 등 두 개
        b.box(x - 12, 36, 24, 8, "#5c686c")
        b.line(x, 44, x, 54, "#74848a", 4)
        b.line(x, 54, x - 34, 60, "#74848a", 4)
        b.line(x, 54, x + 40, 58, "#74848a", 4)
        for a, y, q, t in ((x - 34, 66, 34, 4), (x + 42, 64, 25, -4)):
            b.poly([(a - q, y + t + 6), (a - q + 8, y - 4 + t), (a + q - 8, y - 4 - t), (a + q, y - t + 6)], "#8c9a9c")
            b.line(a - q + 8, y - 4 + t, a + q - 8, y - 4 - t, "#c0d0d0")
            b.poly([(a - q, y + t + 6), (a + q, y - t + 6), (a + q - 3, y - t + 10), (a - q + 3, y + t + 10)], "#3c484c")
            b.rect(a - 1, y + 9, 2, 10, "#8c9a9c")
    for a, y, q, t in ((x - 34, 66, 34, 4), (x + 42, 64, 25, -4)):
        for k in range(-q + 5, q - 5, 9):
            h = y + 7 - t * k / q
            s.rect(a + k, h, 7, 2, "#1c2426")
            em("lit").rect(a + k, h, 7, 2, "#fbfff4")
    # 수술대
    with s.bit(x - 78, 160, x + 84, 216) as b:
        b.box(x - 12, 184, 24, 24, "#54626a")
        b.rect(x - 8, 184, 3, 24, "#8c9aa0")
        b.box(x - 26, 206, 54, 6, "#3c484e")
        b.box(x - 66, 178, 136, 7, "#8896a0")
        b.rect(x - 66, 178, 136, 1, "#c8d4d8")
        b.poly([(x - 62, 178), (x - 60, 173), (x + 64, 173), (x + 66, 178)], "#3f6a62")
        b.poly([(x - 40, 174), (x + 30, 174), (x + 34, 192), (x + 14, 187), (x - 6, 196), (x - 28, 188), (x - 42, 194)], "#4a7a70")  # 흘러내린 수술포
        for k in range(6):
            b.line(x - 34 + k * 11, 175, x - 36 + k * 12, 188, "#345a52")
        for a in (x - 52, x - 8, x + 46):  # 묶는 띠
            b.rect(a, 172, 5, 14, "#7a5a38")
            b.rect(a + 1, 177, 3, 3, "#b8b8a0")
            b.line(a + 2, 186, a - 3, 200, "#7a5a38", 2)
        b.poly(blob(r, x - 4, 176, 28, 4, 16), "#541216")
        for k in range(12):
            b.rect(x - 28 + k * 4, 177, r.choice([1, 1, 2]), r.randint(5, 32), "#541216")
        b.poly([(x + 48, 173), (x + 50, 167), (x + 64, 167), (x + 67, 173)], "#8c9890")
    # 도구 판
    with s.bit(x + 88, 150, x + 134, 214) as b:
        b.box(x + 90, 168, 42, 4, "#94a2a6")
        b.rect(x + 109, 172, 3, 36, "#64747a")
        b.poly([(x + 98, 211), (x + 109, 205), (x + 113, 205), (x + 124, 211)], "#4c585c")
        for k in range(8):
            n = [9, 12, 7, 11, 8, 12, 10, 7][k]
            b.rect(x + 93 + k * 5, 168 - n // 3, 1, n // 3, "#c8d8dc")
        b.line(x + 95, 166, x + 107, 163, "#c8d8dc")
        b.line(x + 111, 166, x + 125, 164, "#c8d8dc")
        b.rect(x + 119, 163, 5, 3, "#7a1c20")
        b.box(x + 114, 156, 14, 10, "#8c9a9c")
        b.rect(x + 116, 156, 10, 3, "#7a1c20")
    # 톱과 갈고리가 걸린 벽판
    with s.bit(x + 96, 94, x + 160, 140) as b:
        b.box(x + 98, 96, 58, 40, "#4a5456")
        for k in range(4):
            for q in range(3):
                b.rect(x + 104 + k * 15, 101 + q * 13, 1, 1, "#161c1d")
        b.poly([(x + 103, 101), (x + 107, 101), (x + 109, 127), (x + 103, 127)], "#a4b0b4")
        for k in range(8):
            b.rect(x + 109, 104 + k * 3, 1, 1, "#a4b0b4")
        b.rect(x + 103, 127, 6, 6, "#5c3c2c")
        b.line(x + 119, 100, x + 119, 120, "#a4b0b4", 2)
        b.line(x + 119, 120, x + 125, 124, "#a4b0b4", 2)
        b.line(x + 125, 124, x + 125, 117, "#a4b0b4")
        b.line(x + 134, 100, x + 134, 130, "#a4b0b4")
        b.line(x + 140, 100, x + 137, 130, "#a4b0b4")
        b.rect(x + 146, 100, 5, 18, "#a4b0b4")
        b.rect(x + 147, 118, 3, 12, "#5c3c2c")
    # 적어 둔 칠판
    with s.bit(x - 150, 84, x - 84, 142) as b:
        b.box(x - 148, 86, 62, 52, "#26342f")
        b.rect(x - 148, 86, 62, 2, "#6c5a44")
        b.rect(x - 148, 136, 62, 3, "#6c5a44")
        for k in range(5):
            u = r.randint(18, 34)
            b.glyphs(x - 143, 93 + k * 7, u, 1, "#7c8c84")
        for k in range(20):  # 치솟는 그래프
            b.rect(x - 122 + k, 130 - (k / 20) ** 3 * 34, 1, 2, "#a83c34")
        b.rect(x - 123, 98, 1, 34, "#7c8c84")
        b.rect(x - 123, 132, 28, 1, "#7c8c84")
        b.line(x - 141, 100, x - 126, 118, "#a83c34")
        b.line(x - 126, 100, x - 141, 118, "#a83c34")


def thing(s, x, y, k):
    """수조 안에 떠 있는 것"""
    c, hi = "#1a3a2e", "#4c8a68"
    if k == 0:  # 웅크린 사람 꼴
        s.oval(x - 2, y - 24, 6, 7, c)
        s.poly([(x - 7, y - 18), (x + 6, y - 20), (x + 11, y - 4), (x + 8, y + 10), (x - 6, y + 9), (x - 11, y - 5)], c)
        s.line(x + 9, y + 8, x - 9, y + 2, c, 5)
        s.line(x - 9, y + 2, x - 4, y + 16, c, 4)
        for q in range(6):
            s.rect(x + 7 - abs(q - 2), y - 16 + q * 4, 2, 2, hi)
        s.line(x - 6, y - 28, x - 7, y - 21, hi)
    elif k == 1:  # 뿌리처럼 자란 팔
        s.oval(x, y - 8, 9, 12, c)
        for q in range(8):
            a = q / 8 * math.tau
            p = (x + math.cos(a) * 7, y - 8 + math.sin(a) * 10)
            e = (x + math.cos(a) * 13, y + 2 + math.sin(a) * 24)
            s.line(*p, *e, c, 3)
            s.line(*e, e[0] + 3 * math.cos(a), e[1] + 6, c)
        for a, b in ((-3, -12), (3, -9), (-1, -3)):
            s.rect(x + a, y + b, 2, 2, hi)
    elif k == 2:  # 깨져 빈 수조
        return
    else:  # 머리가 두 개인 것
        for a, b in ((-6, -26), (6, -22)):
            s.oval(x + a, y + b, 5, 6, c)
            s.rect(x + a - 2, y + b, 1, 1, "#d8f0b0")
            s.rect(x + a + 2, y + b, 1, 1, "#d8f0b0")
        s.poly([(x - 10, y - 19), (x + 10, y - 16), (x + 9, y + 8), (x - 8, y + 8)], c)
        s.line(x - 9, y - 15, x - 13, y + 8, c, 3)
        s.line(x + 9, y - 13, x + 13, y + 12, c, 3)
        s.line(x - 4, y + 7, x - 5, y + 24, c, 4)
        s.line(x + 4, y + 7, x + 6, y + 22, c, 4)
        for q in range(5):
            s.rect(x - 5, y - 11 + q * 3, 10, 1, "#2c5c46")


def tank(st, x, k):
    s, em, r = st.s, st.em(), st.s.r
    broken = k == 2
    with s.bit(x - 28, 62, x + 28, 214, (5, 2)) as b:
        b.box(x - 22, 64, 44, 14, "#5c6a6c")
        b.rect(x - 22, 76, 44, 3, "#2c3638")
        b.rect(x - 7, 58, 5, 8, "#74847f")
        b.rect(x + 4, 58, 5, 8, "#74847f")
        b.rect(x - 20, 78, 40, 100, "#0a1210")
        b.box(x - 25, 178, 50, 33, "#4c5a5e")
        b.rect(x - 25, 178, 50, 2, "#94a4a4")
        b.rect(x - 20, 184, 18, 11, "#0c1412")
        b.rect(x + 3, 185, 4, 4, "#b04030" if broken else "#4ca06c")
        b.rect(x + 10, 185, 4, 4, "#2c3638")
        for q in range(4):
            b.rect(x - 20, 199 + q * 3, 38, 1, "#26302f")
        b.text(x + 4, 190, "%02d" % (k * 9 + 3), "#a8b4a4", TINY)
        if broken:
            for _ in range(10):
                a, up = x + r.randint(-19, 14), r.random() < 0.4
                y0 = 78 if up else 177
                n = r.randint(8, 40)
                b.poly([(a, y0), (a + 7, y0), (a + r.randint(0, 6), y0 + (n if up else -n))], "#3c5c54")
                b.line(a, y0, a + r.randint(0, 6), y0 + (n if up else -n), "#a0c8b4")
            b.rect(x - 20, 168, 40, 10, "#24483a")
            b.line(x - 2, 100, x + 4, 78, "#2a3234", 2)
        b.rect(x - 21, 78, 1, 100, "#74847f")
        b.rect(x + 20, 78, 1, 100, "#74847f")
    if broken:
        s.rect(x - 14, 178, 3, 20, "#2c5a48")
        s.rect(x + 2, 178, 2, 32, "#2c5a48")
        return
    for q in range(94):
        t = q / 94
        em.rect(x - 19, 81 + q, 38, 1, shade("#3f8a62", 0.62 + 0.5 * t))
    em.rect(x - 19, 81, 38, 1, "#a8e0b8")
    for q in range(4):  # 도는 액체의 결
        em.rect(x - 16 + q * 9, 84 + q * 7, 1, 84 - q * 8, "#4a9a6e")
    thing(em, x, 128, k)
    em.rect(x - 16, 82, 2, 92, "#7cc09a")
    em.rect(x - 13, 82, 1, 92, "#62ac84")
    em.rect(x + 15, 82, 2, 92, "#2c6a4c")
    for q in range(3):
        em.line(x - 4 + q * 4, 81, x - 3 + q * 2, 98, "#16302a")
    st.light(x, 128, 92, 0.62, TOXIC)
    st.light(x, G + 24, 60, 0.4, TOXIC)


def morgue(st, x):
    """시체 보관함과 바퀴 침대에 덮인 시체들"""
    s, r = st.s, st.s.r
    with s.bit(x, 64, x + 170, 160, (4, 3)) as b:
        b.box(x, 66, 168, 90, "#4a5658")
        for j in range(3):
            for i in range(4):
                a, y = x + 4 + i * 41, 69 + j * 29
                c = shade("#74828a", r.uniform(0.85, 1.05))
                if (i, j) == (1, 1):  # 빠져나온 칸
                    b.rect(a, y, 38, 26, "#06090a")
                    continue
                b.box(a, y, 38, 26, c)
                b.rect(a + 13, y + 11, 12, 3, "#2c3638")
                b.rect(a + 13, y + 11, 12, 1, "#a8b4b4")
                b.rect(a + 3, y + 3, 9, 5, "#a8a894")
                b.rect(a + 4, y + 5, 6, 1, "#4c5450")
                if r.random() < 0.3:
                    b.rect(a + r.randint(4, 30), y + 26, 1, r.randint(4, 14), "#5a171b")
    with s.bit(x + 34, 98, x + 122, 128, (4, 6)) as b:
        b.box(x + 44, 114, 60, 5, "#94a2a4")
        sheet_body(b, x + 46, 114, 50, "#8c928c")
    s.hand(x + 60, 134, "#5a171b")
    for k, (a, y, bl) in enumerate(((x + 184, 209, True), (x + 286, 210, False))):  # 바퀴 침대
        with s.bit(a - 4, y - 50, a + 92, y + 6) as b:
            for q in (8, 72):
                b.line(a + q, y - 26, a + q + 6, y - 4, "#64747a", 2)
                b.line(a + q + 6, y - 26, a + q, y - 4, "#64747a", 2)
                b.oval(a + q, y - 1, 3, 3, "#14191a")
                b.oval(a + q + 6, y - 1, 3, 3, "#14191a")
            b.box(a, y - 30, 86, 5, "#8c9a9e")
            sheet_body(b, a + 6, y - 30, 70, "#949a92" if k else "#8c9088", bl)
            b.poly([(a + 30, y - 32), (a + 36, y - 32), (a + 34, y - 14), (a + 30, y - 10)], "#8a8272")  # 늘어진 팔
            for q in range(3):
                b.rect(a + 29 + q * 2, y - 11, 1, 4, "#8a8272")
    s.splat(x + 226, 206, 10, "#5a171b", False)


def fridge(st, x):
    """백신 냉장 보관장. 유리문 안에 파란 불이 남아 있다"""
    s, em, r = st.s, st.em(), st.s.r
    with s.bit(x, 70, x + 96, 214, (6, 2)) as b:
        b.box(x, 72, 94, 138, "#84929a")
        b.rect(x + 2, 74, 90, 12, "#3c4a50")
        b.text(x + 6, 75, "백신", "#d0dce0", TINY)
        b.rect(x + 4, 200, 86, 8, "#2c363a")
        for k in range(12):
            b.rect(x + 6 + k * 7, 202, 5, 4, "#101517")
        b.rect(x + 46, 88, 2, 110, "#4c5a60")
        b.rect(x + 41, 130, 3, 20, "#c4d0d4")
        b.rect(x + 50, 130, 3, 20, "#c4d0d4")
    for u in (0, 1):
        a = x + 5 + u * 45
        for q in range(106):
            em.rect(a, 90 + q, 35 if u else 34, 1, shade("#28526c", 1.25 - 0.7 * q / 106))
        em.rect(a, 90, 34, 1, "#d0f0ff")
        for j in range(5):
            y = 109 + j * 20
            em.rect(a, y, 34, 2, "#7ca4b4")
            for k in range(8):
                if (u == 0 and j == 2) or r.random() < (0.72 if j < 4 else 0.3):
                    c = r.choice(["#b8dce4", "#b8dce4", "#c8e4c0", "#d89a90"])
                    em.rect(a + 2 + k * 4, y - 9, 3, 9, shade(c, 0.8))
                    em.rect(a + 2 + k * 4, y - 9, 1, 9, c)
                    em.rect(a + 2 + k * 4, y - 11, 3, 2, "#4c6a7c" if k % 3 else "#a04038")
                    em.rect(a + 2 + k * 4, y - 5, 3, 2, "#e4ecec")
        em.line(a + 4, 190, a + 20, 92, "#5c8ca4")
        em.line(a + 7, 190, a + 23, 92, "#42708a")
    for k in range(8):  # 금 간 유리
        t = k / 8 * math.tau
        em.line(x + 70, 142, x + 70 + math.cos(t) * r.randint(8, 15), 142 + math.sin(t) * r.randint(12, 26), "#c0e4f0")
    st.light(x + 46, 140, 110, 0.75, (0.5, 0.8, 1.0))


def bench(st, x):
    """유리 기구와 현미경이 놓인 실험대"""
    s, em, r = st.s, st.em(), st.s.r
    with s.bit(x, 84, x + 150, 128) as b:  # 벽 선반
        for j in range(2):
            y = 104 + j * 22
            b.rect(x + 4, y, 142, 3, "#5c686a")
            b.rect(x + 4, y, 142, 1, "#94a2a2")
            u = x + 8
            while u < x + 136:
                n, w = r.randint(8, 15), r.randint(5, 9)
                c = r.choice(["#5c3c28", "#6c4a2c", "#4c6a64", "#8c9490", "#7c7444"])
                if r.random() < 0.8:
                    b.rect(u, y - n, w, n, c)
                    b.rect(u, y - n, 1, n, shade(c, 1.6))
                    b.rect(u + 1, y - n - 2, w - 2, 2, "#2c2c2c")
                    b.rect(u + 1, y - n + 4, w - 2, 4, "#b0b0a0")
                u += w + r.randint(1, 4)
    with s.bit(x - 2, 140, x + 156, 214, (5, 2)) as b:
        b.box(x, 172, 152, 6, "#8c9a9a")
        b.rect(x, 172, 152, 1, "#c8d4d0")
        b.box(x + 4, 178, 144, 32, "#4a5a5e")
        for k in range(4):
            b.box(x + 7 + k * 36, 181, 33, 26, "#56686c")
            b.rect(x + 18 + k * 36, 185, 11, 2, "#a0acac")
        b.rect(x + 79, 181, 33, 26, "#080b0c")  # 뜯긴 서랍
        # 현미경
        b.poly([(x + 14, 172), (x + 14, 168), (x + 34, 168), (x + 34, 172)], "#2c3436")
        b.line(x + 30, 168, x + 32, 152, "#b0bcbc", 3)
        b.line(x + 32, 152, x + 22, 146, "#b0bcbc", 3)
        b.line(x + 24, 142, x + 20, 160, "#2c3436", 3)
        b.rect(x + 16, 162, 12, 2, "#b0bcbc")
        # 플라스크
        for a, c, h in ((48, "#4a8a5c", 18), (66, "#8a3034", 15)):
            b.rect(x + a + 4, 172 - h, 4, h - 6, "#8cb0ac")
            b.poly([(x + a + 4, 172 - h + 6), (x + a + 8, 172 - h + 6), (x + a + 13, 172), (x + a - 1, 172)], c)
            b.line(x + a + 4, 172 - h + 6, x + a - 1, 171, "#a8d0c8")
        b.rect(x + 88, 163, 34, 2, "#6c4a34")  # 시험관
        b.rect(x + 88, 170, 34, 2, "#6c4a34")
        for k in range(7):
            b.rect(x + 90 + k * 5, 158, 3, 13, "#7ca09c")
            b.rect(x + 90 + k * 5, 164, 3, 7, ["#8a3034", "#4a8a5c", "#8a3034", "#b0a050"][k % 4])
        b.box(x + 128, 152, 20, 20, "#7c8a8c")
        b.oval(x + 138, 162, 7, 7, "#2c3638")
        b.oval(x + 138, 162, 5, 5, "#0c1112")


def radio_desk(st, x):
    """무전기가 놓인 책상. 여기서 매일 밤 목소리가 나왔다"""
    s, em, r = st.s, st.em(), st.s.r
    with s.bit(x + 2, 66, x + 118, 134) as b:  # 핀과 붉은 실로 이은 벽
        b.box(x + 4, 68, 112, 62, "#5c4a38")
        b.rect(x + 6, 70, 108, 58, "#6a5642")
        b.poly([(x + 10, 74), (x + 50, 73), (x + 52, 106), (x + 11, 104)], "#98946c")  # 지도
        b.line(x + 14, 80, x + 48, 98, "#6c7a5c", 2)
        b.line(x + 30, 75, x + 24, 103, "#7c8c98", 2)
        pins = [(x + 22, 84), (x + 40, 92), (x + 32, 99)]
        for k in range(6):
            a, y = x + 58 + (k % 3) * 18, 74 + (k // 3) * 25 + r.randint(-1, 2)
            b.rect(a, y, 14, 18, "#b0ac98")
            b.rect(a + 1, y + 1, 12, 11, "#2c3230")
            b.oval(a + 7, y + 6, 3, 3, "#8c8470")
            b.rect(a + 3, y + 9, 8, 3, "#8c8470")
            if k in (0, 2, 3, 5):
                b.line(a + 1, y + 1, a + 12, y + 14, "#a02824")
                b.line(a + 12, y + 1, a + 1, y + 14, "#a02824")
            pins.append((a + 7, y))
        for p, q in zip(pins[:3], (pins[4], pins[7], pins[6])):
            b.line(*p, *q, "#a83430")
        for a, y in pins:
            b.rect(a - 1, y - 1, 2, 2, "#d04838")
    with s.bit(x - 4, 132, x + 132, 214, (5, 2)) as b:
        b.box(x, 172, 126, 6, "#7a6048")
        b.rect(x, 172, 126, 1, "#b0906c")
        b.box(x + 4, 178, 34, 32, "#64503c")
        for k in range(3):
            b.rect(x + 6, 180 + k * 10, 30, 8, "#7a6048")
            b.rect(x + 17, 183 + k * 10, 8, 1, "#c0b088")
        b.rect(x + 116, 178, 5, 32, "#54422f")
        # 무전기
        b.box(x + 44, 140, 58, 32, "#4a5444")
        b.rect(x + 44, 140, 58, 2, "#84907a")
        b.rect(x + 48, 145, 24, 11, "#120d06")
        for k in range(5):
            b.rect(x + 48, 160 + k * 2, 24, 1, "#20261e")
        for a, y, q in ((x + 82, 150, 5), (x + 94, 148, 3), (x + 94, 158, 3)):
            b.oval(a, y, q, q, "#1c211a")
            b.oval(a, y, q - 1, q - 1, "#8c947c")
            b.line(a, y, a + q - 1, y - q + 1, "#1c211a")
        b.rect(x + 78, 162, 20, 6, "#1c211a")
        b.line(x + 98, 140, x + 108, 108, "#94a094")
        b.line(x + 74, 170, x + 116, 171, "#14160f", 2)  # 마이크
        b.line(x + 114, 171, x + 116, 158, "#8c947c", 2)
        b.oval(x + 113, 155, 4, 5, "#2c3028")
        b.oval(x + 112, 154, 2, 3, "#6c7468")
        for k in range(4):  # 쌓인 테이프와 공책
            b.rect(x + 10, 168 - k * 4, 25 - k * 2, 4, ["#7c3c34", "#48586c", "#8c8054", "#5c6a58"][k])
            b.rect(x + 10, 168 - k * 4, 25 - k * 2, 1, "#c0b89c")
    with s.bit(x + 42, 170, x + 90, 214, None) as b:  # 넘어진 의자
        b.poly([(x + 50, 206), (x + 78, 198), (x + 80, 204), (x + 52, 212)], "#6c4634")
        b.line(x + 54, 206, x + 46, 188, "#64747a", 2)
        b.line(x + 78, 200, x + 88, 184, "#64747a", 2)
    e = em
    e.rect(x + 48, 145, 24, 11, "#5c3a10")
    for k in range(8):
        e.rect(x + 50 + k * 3, 147, 1, 3 if k % 2 else 5, "#ffc060")
    e.rect(x + 49, 154, 22, 1, "#a86c24")
    st.light(x + 60, 150, 84, 0.75, (1.0, 0.62, 0.28))


def basement():
    st = Stage(61, floor_tiles(W, 150, ["#525d5b"], 34, 121, 0.07))
    s, em, f, r = st.s, st.em, st.f, st.s.r
    ceiling(s)
    wall(s)

    # 계단에서 내려온 문
    s.rect(60, 92, 74, G - 92, "#3c4848")
    s.rect(60, 92, 74, 2, "#8c9c98")
    s.rect(60, 92, 2, G - 92, "#6c7c78")
    s.rect(66, 98, 62, 112, "#5a6a6c")
    for k in range(3):
        s.rect(70, 104 + k * 34, 54, 28, "#4c5a5c")
        s.rect(70, 104 + k * 34, 54, 1, "#26302f")
        s.rect(70, 131 + k * 34, 54, 1, "#84969a")
    s.rect(118, 148, 6, 14, "#1c2424")
    s.rect(119, 150, 4, 3, "#c0c8c0")
    s.splat(96, 150, 15, "#5a171b")
    s.hand(82, 158, "#64191d")
    s.hand(100, 170, "#64191d")
    with s.bit(74, 76, 120, 92) as b:
        b.box(76, 78, 42, 12, "#2a4c3c")
        b.text(80, 80, "지하 2층", "#a8c8b0", TINY)
    # 벽에 기대 쓰러진 사람들
    for k in range(7):  # 하루하루 그은 금
        for q in range(4):
            s.rect(196 + k * 13 + q * 2, 128 + (k % 2) * 2, 1, 9, "#9aa49c")
        if k < 6:
            s.line(194 + k * 13, 136 + (k % 2) * 2, 204 + k * 13, 129 + (k % 2) * 2, "#9aa49c")
    for x, c, p, h, d in ((192, "#5c4a40", "#383c4a", "#221a18", 1), (246, "#45586a", "#4a4238", "#4c3a28", -1), (316, "#6a5c44", "#32383c", "#1c1a1c", 1)):
        s.splat(x - 4 * d, 184, 13, "#4c1216", False)
        with s.bit(x - 34, 172, x + 34, 216) as b:
            slumped(b, x, 211, c, p, h, d)
    with s.bit(246, 196, 310, 222) as b:
        sheet_body(b, 250, 217, 52, "#7c827c")

    surgical(st)
    for k, x in enumerate(TANKS):
        tank(st, x, k)
    for a, bx in zip(TANKS, TANKS[1:]):  # 수조를 잇는 관
        pts = [(a + 6 + (bx - a - 12) * t / 14, 60 - math.sin(t / 14 * math.pi) * 14) for t in range(15)]
        for p, q in zip(pts, pts[1:]):
            s.line(p[0], p[1] + 1, q[0], q[1] + 1, "#0c1011", 5)
            s.line(*p, *q, "#4c6a5c", 3)
            s.line(p[0], p[1] - 1, q[0], q[1] - 1, "#84a894")
    morgue(st, 1034)
    fridge(st, 1430)
    bench(st, 1542)
    radio_desk(st, 1744)
    s.splat(1904, 172, 11, "#5a171b")
    with s.bit(1884, 172, 1946, 216) as b:
        slumped(b, 1906, 211, "#8c9290", "#3c4248", "#54504c", 1)  # 흰 가운
    with s.bit(1960, 84, 2100, 212, (4, 1)) as b:  # 철제 선반과 상자
        for k in (1962, 2060):
            b.rect(k, 86, 4, 124, "#54626a")
        for j in range(4):
            y = 116 + j * 29
            b.rect(1960, y, 130, 3, "#6c7a80")
            u = 1967
            while u < 2080:
                w, n = r.randint(16, 28), r.randint(12, 22)
                c = r.choice(["#6c5438", "#5c4c38", "#4c5a58"])
                b.box(u, y - n, w, n, c)
                b.rect(u + w // 2 - 2, y - n, 4, n, shade(c, 1.25))
                u += w + r.randint(1, 5)

    # 등
    st.light(TABLE, 78, 235, 1.3, (0.94, 1.0, 0.96), "lit")
    st.light(TABLE, 150, 120, 0.5, (0.94, 1.0, 0.96), "lit")
    st.light(100, 84, 90, 0.6, (0.4, 0.95, 0.6))
    em().rect(76, 78, 42, 1, "#6cc48c")
    for x, state in ((1140, "on"), (1640, "b"), (1890, "off"), (270, "off")):
        with s.bit(x - 32, 36, x + 32, 58, None) as b:
            for k in (-22, 21):
                b.rect(x + k, 37, 1, 9, "#5c6a6e")
            b.box(x - 30, 46, 60, 5, "#6c7a80")
            b.rect(x - 27, 51, 54, 2, "#2c3638")
        if state != "off":
            on = None if state == "on" else state
            em(on).rect(x - 27, 51, 54, 2, "#cfe4e0" if state == "on" else "#f0fff8")
            st.light(x, 56, 150, 0.62 if state == "on" else 0.8, (0.74, 0.92, 1.0), on)
    st.light(230, 150, 130, 0.45, (0.6, 0.72, 0.9))
    st.light(1330, 170, 120, 0.3, (0.6, 0.72, 0.9))

    # 앞에 놓인 것: 버려진 가방과 신발 더미
    with s.bit(142, 176, 190, 222) as b:
        bag(b, 146, 215, "#6a4438", 0)
        bag(b, 164, 217, "#48586a", 1)
    with s.bit(338, 170, 430, 224) as b:
        bag(b, 350, 213, "#5a6448", 2)
        bag(b, 370, 215, "#6c4a54", 0)
        bag(b, 388, 217, "#7a6440", 1)
        bag(b, 340, 218, "#3c4c5c", 1)
    for k in range(17):  # 주인 없는 신발
        shoe(s, 356 + (k * 37) % 74, 220 + (k * 5) % 7, ["#5c4438", "#74746c", "#7c3834", "#3c485c", "#8c866c"][k % 5], 1 if k % 3 else -1)
    with s.bit(1010, 194, 1040, 222) as b:
        b.box(1012, 200, 24, 18, "#8c9488")
        b.rect(1022, 203, 3, 11, "#a03830")
        b.rect(1018, 207, 11, 3, "#a03830")
    with s.bit(1700, 192, 1740, 222) as b:  # 쏟아진 백신 상자
        b.poly([(1702, 216), (1706, 200), (1728, 204), (1724, 219)], "#8c9a9e")
        b.poly([(1706, 200), (1728, 204), (1731, 198), (1710, 194)], "#5c6a70")

    # 바닥
    f.rect(-OFF, G, W, 1, "#84928c")
    for _ in range(90):
        f.crack(r.randint(30, 2080), G + r.randint(8, 98), r.randint(5, 15), "#1c2222", 0.5)
    for x in (610, 1380, 1860):  # 배수구
        f.oval(x, G + 56, 16, 5, "#101415")
        f.oval(x, G + 55, 14, 4, "#58646a")
        for k in range(-10, 11, 4):
            f.rect(x + k, G + 53, 2, 5, "#101415")
    for x, y, n, t in ((150, 12, 70, 0.8), (548, 8, 34, 1.4), (1100, 40, 110, -0.35), (1260, 10, 84, 0.6), (1780, 70, 60, -0.7)):
        drag(f, x, G + y, n, t, "#541418")
    f.poly(blob(r, TABLE + 4, G + 14, 52, 9, 26), "#350c10")
    f.poly(blob(r, TABLE - 6, G + 12, 36, 6, 22), "#471116")
    for _ in range(40):
        f.splat(r.randint(60, 2060), G + r.randint(8, 100), r.randint(5, 15), "#4c1317", False)
    for _ in range(40):  # 흩어진 백신 병
        a = r.random()
        x = 1500 + r.gauss(0, 110) if a < 0.7 else r.randint(60, 2060)
        y = G + 6 + abs(r.gauss(0, 30))
        c = r.choice(["#9cc0c8", "#9cc0c8", "#a8c4a0"])
        f.rect(x, y, 5, 2, c)
        f.rect(x, y, 5, 1, shade(c, 1.25))
        f.rect(x + 5, y, 2, 2, "#8c3c34")
        f.rect(x, y + 2, 7, 1, "#101415")
    for _ in range(60):
        x, y = r.randint(40, 2070), G + r.randint(6, 102)
        c = r.choice(["#7c8478", "#74807c", "#84806a"])
        f.poly([(x, y), (x + 9, y - 1), (x + 11, y + 4), (x + 2, y + 5)], c)
        f.rect(x + 3, y + 1, 5, 1, shade(c, 0.6))
        f.rect(x + 3, y + 3, 4, 1, shade(c, 0.6))
    for _ in range(60):  # 깨진 수조의 유리
        f.rect(TANKS[2] + r.gauss(0, 34), G + 2 + abs(r.gauss(0, 14)), r.choice([1, 2, 3]), 1, r.choice(["#8cc0a8", "#b4e0cc", "#54806c"]))
    xx, yy = grid(W, 150)  # 수조에서 흘러나온 물
    d = np.hypot((xx - OFF - TANKS[2]) / 105, (yy - 26) / 26) + 0.4 * (blotch(xx, yy * 3, 26, 4) - 0.5)
    st.wet = np.clip((1.0 - d) * 5, 0, 1)
    left_wall(s, "#48524f", "#50504a", "폐쇄")
    st.save("lab", (0.25, 0.3, 0.35), {"lit": (TABLE - 240, 480), "b": (1485, 310)}, wet=(0.6, 74, 43), mirror_k=0.6)


def build():
    basement()


if __name__ == "__main__":
    build()
