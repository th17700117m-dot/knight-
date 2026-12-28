"""격리 병원 배경. gen_scenes.py 가 부른다. 깨진 창밖의 밤, 창 너머 병동, 가까운 복도와 깜빡이는 등이 켜진 모습.

왼쪽부터 접수대, 깨진 창, 병실 문과 엑스레이 판, 비닐로 막은 격리 구역, 침대가 늘어선 병실, 막힌 승강기.
"""
import math

import numpy as np
from PIL import Image

from gen_scenes import OFF, WORLD, shade
from pixel import blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (BIG, COLD, G, RED, TINY, TOP, W, WARM, Room, Stage, bag, drag, floor_tiles, left_wall, save_alpha, screen,
                       sheet_body, shoe, silhouettes, slumped, surface, tape)

PAINT = "#7d8c84"
MINT = "#5f8078"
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
            if q < 0.17:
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
                c = shade("#78847e", r.uniform(0.75, 0.95) * (0.62 + (y + 90) / 230))
                s.rect(x, y, 45, 29, c)
                s.rect(x, y, 45, 1, shade(c, 1.25))
                for _ in range(14):
                    s.rect(x + r.randint(2, 42), y + r.randint(3, 26), 1, 1, shade(c, 0.7))
                if q > 0.78:
                    s.poly(blob(r, x + r.randint(10, 34), y + 15, r.randint(7, 15), 9, 12), shade("#6a5a44", 0.8 + (y + 90) / 400))
                    s.poly(blob(r, x + 22, y + 15, 6, 4, 12), shade(c, 0.85))
    s.rect(-OFF, 31, W, 4, "#54625e")
    s.rect(-OFF, 31, W, 1, "#94a49c")
    s.rect(-OFF, 35, W, 2, "#1a2222")


def wall(s, seed=61):
    s.im.paste(surface(W, 100, PAINT, 0, 0, seed, peel=0.68, under="#4e5650"), (0, TOP + 37))
    s.im.paste(surface(W, 76, "#8a9a92", 9, 9, seed + 4, False, 0.03, "#565650"), (0, TOP + 134))
    s.rect(-OFF, 130, W, 6, MINT)  # 벽을 두른 손잡이
    s.rect(-OFF, 130, W, 1, "#a8c4b8")
    s.rect(-OFF, 135, W, 2, "#26302e")
    for x in range(-40, WORLD + 100, 74):
        s.rect(x, 129, 3, 8, "#3c4e4a")
    s.rect(-OFF, G - 6, W, 6, "#2c3634")
    s.rect(-OFF, G - 6, W, 1, "#64746e")
    r = s.r
    for x, c in ((-OFF, "#a04c3c"), (-OFF, "#3c6c8c")):  # 바닥의 안내 줄 대신 벽의 색 띠
        s.rect(x, 122 + (c != "#a04c3c") * 3, W, 2, c)
    for _ in range(150):
        s.rect(r.randint(-60, WORLD + 60), 122, r.randint(3, 16), 5, shade(PAINT, r.uniform(0.75, 0.95)))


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


def bed(s, x, y, blood, body=False):
    with s.bit(x - 6, y - 52, x + 96, y + 6) as b:
        for k in (6, 80):
            b.rect(x + k, y - 14, 3, 12, "#5c6a6c")
            b.oval(x + k + 1, y, 3, 3, "#1c2022")
            b.rect(x + k, y - 1, 2, 2, "#74807e")
        b.box(x, y - 20, 90, 6, "#66767a")
        b.line(x + 10, y - 14, x + 78, y - 4, "#48565a")
        b.box(x + 1, y - 29, 88, 9, "#8e9a94")
        b.poly([(x + 2, y - 29), (x + 4, y - 36), (x + 22, y - 36), (x + 25, y - 29)], "#a8b2aa")
        b.line(x + 4, y - 36, x + 22, y - 36, "#ccd4c8")
        b.box(x - 3, y - 48, 4, 46, "#74848a")
        b.box(x + 89, y - 38, 4, 36, "#74848a")
        for k in (-44, -38):
            b.rect(x - 3, y + k, 4, 1, "#b0c0c4")
        if body:
            sheet_body(b, x + 12, y - 28, 72, "#98a098")
        else:
            c = "#4f7476"
            b.poly([(x + 34, y - 31), (x + 88, y - 30), (x + 89, y - 16), (x + 78, y - 9), (x + 60, y - 14), (x + 44, y - 6), (x + 36, y - 15)], c)
            for k in range(5):
                b.line(x + 42 + k * 9, y - 29, x + 40 + k * 10, y - 14, shade(c, 0.7))
            b.line(x + 34, y - 31, x + 88, y - 30, shade(c, 1.4))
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
    """병실 문. 열린 틈의 손은 backdrop.gd 가 움직인다"""
    s.rect(x - 5, 84, 60, G - 84, "#404c4a")
    s.rect(x - 5, 84, 60, 2, "#94a49c")
    s.rect(x - 5, 84, 2, G - 84, "#74847c")
    s.rect(x, 89, 50, G - 89, "#07090a")
    if ajar:
        c = "#6c7c7a"
        s.poly([(x + 15, 89), (x + 50, 89), (x + 50, 209), (x + 15, 209)], c)
        s.rect(x + 15, 89, 1, 120, shade(c, 1.5))
        s.rect(x + 13, 91, 2, 118, "#1c2424")
        dx = x + 15
    else:
        c = "#6c7c7a"
        s.rect(x, 89, 50, 120, c)
        dx = x
    w = x + 50 - dx
    s.rect(dx + w * 0.3, 100, 14, 34, "#2c3836")
    s.rect(dx + w * 0.3 + 2, 102, 10, 30, "#0c1213")
    s.line(dx + w * 0.3 + 3, 128, dx + w * 0.3 + 10, 106, "#4c6468")
    s.rect(dx + 3, 152, 3, 14, "#b0bcb4")
    s.rect(dx + 2, 188, w - 4, 16, "#8c9894")
    s.rect(dx + 2, 188, w - 4, 1, "#c0ccc4")
    with s.bit(x + 58, 96, x + 82, 116, (2, 2)) as b:
        b.box(x + 58, 96, 24, 18, "#a8b0a0")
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
    # 뒷벽: 순번판, 시계, 서류장
    with s.bit(52, 96, 116, 206) as b:
        b.box(54, 98, 60, 104, "#5c5444")
        for j in range(4):
            b.rect(57, 101 + j * 25, 54, 21, "#1c1a16")
            u = 58
            while u < 108:
                n = r.randint(3, 6)
                if r.random() < 0.8:
                    c = r.choice(["#7c4438", "#48685c", "#8c8054", "#4c5c7c", "#8c8c80"])
                    q = r.randint(13, 19)
                    b.rect(u, 122 + j * 25 - q, n, q, c)
                    b.rect(u, 122 + j * 25 - q, 1, q, shade(c, 1.4))
                    b.rect(u + 1, 125 + j * 25 - q, n - 2, 2, "#b0b0a0")
                u += n + 1
    with s.bit(128, 60, 284, 84) as b:
        b.box(128, 62, 156, 20, "#2c5c58")
        b.rect(130, 64, 152, 1, "#64a49c")
        b.text(136, 66, "접수", "#e0ecdc")
        b.text(196, 66, "수납", "#e0ecdc")
        b.poly([(224, 62), (284, 62), (284, 82), (236, 82), (228, 74)], "#22423f")
        b.text(252, 66, "약", "#a4b4a4")
    with s.bit(300, 66, 324, 90) as b:  # 멈춘 시계
        b.oval(312, 78, 11, 11, "#4c5856")
        b.oval(312, 78, 9, 9, "#b4bcac")
        b.line(312, 78, 312, 71, "#1c2020")
        b.line(312, 78, 317, 81, "#1c2020")
        b.line(306, 71, 317, 86, "#6c7870")
    screen(s, 142, 92, 40, 16)
    screen(s, 204, 92, 40, 16)
    s.line(232, 92, 238, 107, "#6c8084")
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
        b.box(128, 157, 206, 7, "#96a29a")
        b.rect(128, 157, 206, 1, "#ccd8cc")
        b.box(132, 164, 198, 47, "#5a746e")
        for k in range(132, 330, 33):
            b.rect(k, 165, 1, 45, "#364844")
            b.rect(k + 1, 165, 1, 45, "#78948c")
        b.rect(132, 176, 198, 3, "#a4b0a4")
        b.poly([(216, 164), (252, 164), (246, 186), (238, 192), (224, 184)], "#1c2422")  # 부서진 판
        b.line(216, 164, 224, 184, "#90aca4")
        b.text(146, 184, "격리 병동", "#c4d0c0", TINY)
        b.splat(180, 162, 13, "#64191d")
        b.splat(290, 190, 9, "#64191d")
        b.hand(270, 168, "#64191d")
    # 대기 의자
    with s.bit(350, 164, 424, 214) as b:
        for k in range(3):
            a = 352 + k * 24
            if k == 1:
                continue
            b.poly([(a, 168), (a + 19, 168), (a + 20, 187), (a + 1, 187)], "#3c7078")
            b.rect(a + 1, 168, 18, 1, "#7cb0b4")
            b.poly([(a - 1, 188), (a + 20, 188), (a + 22, 192), (a - 2, 192)], "#4c848a")
        b.poly([(374, 196), (392, 190), (396, 206), (380, 211)], "#3c7078")  # 뜯겨 나간 의자
        b.rect(352, 193, 70, 3, "#4c585c")
        for k in (360, 412):
            b.rect(k, 196, 3, 14, "#4c585c")
            b.rect(k - 4, 210, 11, 2, "#38444a")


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
    s.im.paste(surface(x1 - x0 - 12, G - 52, "#64726c", 12, 12, 88, False, 0.02), (x0 + 6 + OFF, TOP + 46))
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
    bed(s, x0 + 106, 208, True, True)
    monitor(s, x0 + 222, 132)
    iv(s, x0 + 210)
    s.splat(x0 + 292, 168, 12, "#5e191d")
    slumped(s, x0 + 292, 210, "#a4a48c", "#a4a48c", "#a4a48c", -1, "#3c4848")  # 방호복을 입은 채 주저앉은 사람
    s.rect(x0 + 283, 181, 7, 4, "#26343a")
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
    fl = floor_tiles(W, 150, ["#616d69", "#4c5855"], 26, 71)
    st = Stage(41, fl)
    s, em, f, r = st.s, st.em, st.f, st.s.r
    ceiling(s)
    wall(s)
    reception(s, st)

    # 깨진 창과 휠체어
    window(s, 446, 60, 106, 62, 0)
    window(s, 584, 60, 106, 62, 1)
    blinds(s, 584, 60, 54, 46)
    with s.bit(560, 144, 676, 212) as b:  # 라디에이터
        for k in range(596, 672, 8):
            b.rect(k, 152, 7, 50, "#8c9890")
            b.rect(k, 152, 2, 50, "#b8c4b8")
            b.rect(k + 6, 152, 1, 50, "#4c5854")
        b.rect(592, 158, 82, 3, "#6c7870")
        b.rect(592, 194, 82, 3, "#6c7870")
        b.rect(670, 160, 3, 48, "#6a5040")
    wheelchair(s, 540, 213)

    # 병실 문, 엑스레이
    ward_door(s, 726, "301", True)
    xray(s, em, 828, 72)
    with s.bit(836, 150, 930, 212) as b:  # 처치 수레
        b.box(838, 158, 60, 4, "#94a2a0")
        b.box(838, 182, 60, 4, "#94a2a0")
        for k in (839, 895):
            b.rect(k, 158, 2, 50, "#74847f")
            b.oval(k + 1, 209, 2, 2, "#1c2022")
        for k, (q, n) in enumerate((("#8c4438", 7), ("#a8b0a0", 9), ("#4c7c80", 6), ("#a8b0a0", 11), ("#8c7c48", 7))):
            b.rect(843 + k * 8, 158 - n, 5, n, q)
            b.rect(843 + k * 8, 158 - n, 5, 2, shade(q, 1.5))
        b.box(884, 151, 10, 7, "#74847f")
        b.box(846, 172, 22, 10, "#a8b0a0")
        b.rect(855, 173, 3, 8, "#a03830")
        b.rect(852, 175, 9, 3, "#a03830")
        b.line(872, 180, 894, 176, "#b4b4a4", 2)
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
    with s.bit(1716, 158, 1746, 214) as b:  # 산소통
        for k, c in enumerate(("#3c6c5c", "#5c6c70")):
            a = 1720 + k * 13
            b.rect(a, 168, 11, 43, c)
            b.rect(a, 168, 2, 43, shade(c, 1.5))
            b.rect(a + 9, 168, 2, 43, shade(c, 0.6))
            b.rect(a + 2, 165, 7, 3, c)
            b.rect(a + 4, 160, 3, 5, "#94a09a")

    lift(s, st, 1816)
    with s.bit(1950, 90, 2006, 134) as b:
        b.box(1950, 92, 54, 40, "#8a2c28")
        b.rect(1954, 96, 46, 32, "#2a1816")
        for k in range(5):
            b.rect(1958 + k * 8, 100, 5, 22, "#a8987c")
    with s.bit(1876, 150, 2100, 220) as b:  # 쌓아 막은 침대와 의자
        for k in range(3):
            c = shade("#64747a", 1.0 - k * 0.1)
            b.poly([(1950 + k * 8, 206 - k * 17), (2096, 196 - k * 19), (2096, 201 - k * 19), (1950 + k * 8, 211 - k * 17)], c)
            b.line(1950 + k * 8, 206 - k * 17, 2096, 196 - k * 19, shade(c, 1.5))
        for k in (1962, 2010, 2060):
            b.line(k, 210, k + 9, 160, "#74848a", 3)
        b.poly([(1976, 178), (2030, 170), (2034, 182), (1980, 190)], "#8e9a94")
        b.splat(2000, 180, 9, "#5e191d")
    notice(s, 1736, 82)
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
    for a in (498, 638, 1476, 1646):  # 창으로 드는 푸른 빛
        st.light(a, 96, 78, 0.55, NIGHT)
    st.light(884, 92, 86, 0.7, (0.5, 0.9, 1.0))
    st.light(165, 100, 60, 0.35, (1.0, 0.7, 0.4))
    st.light(1240, 150, 120, 0.4, (1.0, 0.84, 0.5))
    st.light(1866, 120, 150, 0.4, (1.0, 0.36, 0.28))

    # 앞에 놓인 것
    with s.bit(414, 184, 470, 222) as b:
        bag(b, 424, 214, "#6a4a58", 1)
        bag(b, 446, 214, "#4a5a68", 0)
    with s.bit(660, 192, 740, 222) as b:
        sheet_body(b, 664, 216, 60)
    with s.bit(36, 186, 60, 222) as b:
        bag(b, 38, 216, "#5a4a3c", 2)
    for x, y, c, d in ((486, 220, "#8c948c", 1), (770, 222, "#8c948c", 1), (1010, 220, "#4a3c38", -1), (1574, 224, "#8c948c", -1)):
        shoe(s, x, y, c, d)

    # 바닥
    f.rect(-OFF, G, W, 1, "#98a69e")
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
    for x in (490, 640, 1470, 1640):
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
