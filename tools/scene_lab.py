"""마지막 밤의 무대. 병원 지하 실험실. gen_scenes.py 가 부른다. 아주 어둡고, 유리벽 안의 등이 켜지면 가운데가 드러난다.

왼쪽부터 밀폐문과 소독실(구조를 기다리던 사람들), 유리벽 너머 실험대, 배양 수조, 관찰 화면과 서버, 백신 냉장 보관장과 실험대, 무전기가 놓인 책상.
"""
import math

import numpy as np
from PIL import Image

from flat import Ink, Sheet, curve, ring, tube
from gen_scenes import OFF, WORLD, shade
from pixel import ART, blotch, noise, rgb
from scene_city import blob, grid
from scene_kit import (COLD, G, TINY, TOP, W, Room, Stage, bag, drag, floor_tiles, left_wall, shoe, surface)

GLASS = 520  # 유리벽 실험실 한가운데 (scripts/backdrop.gd 의 켜지는 자리와 맞춘다)
TANKS = [742, 812, 882, 952]  # 배양 수조
TOXIC = (0.42, 1.0, 0.6)


def ceiling(s):
    """반듯한 천장판, 은색 환기관, 전선 받침"""
    r = s.r
    s.im.paste(surface(W, TOP + 40, "#3a4448", 64, 40, 5, shift=False, lost=0.0, dirt=0.6), (0, 0))
    for y, h, c in ((-70, 26, "#74828a"), (-18, 18, "#66747c"), (14, 5, "#4c6a78"), (22, 4, "#8a7a3c")):
        for k in range(h):
            t = k / h
            s.rect(-OFF, y + k, W, 1, shade(c, 1.3 - 0.95 * t))
        for x in range(-70 + (y * 7) % 60, WORLD + 90, 74 if h > 8 else 148):  # 관의 이음매
            s.rect(x, y - 1, 5, h + 2, shade(c, 0.62))
            s.rect(x, y - 1, 1, h + 2, shade(c, 1.45))
            s.rect(x + 5, y, 1, h, shade(c, 0.4))
        if h > 8:
            for x in range(-40 + h, WORLD + 90, 74 * 3):
                s.rect(x + 14, y + h // 2 - 4, 34, 8, "#1c2428")
                for k in range(8):
                    s.rect(x + 16 + k * 4, y + h // 2 - 3, 2, 6, shade(c, 0.75))
    for x in range(-60, WORLD + 90, 32):  # 전선 받침
        s.rect(x, 28, 2, 8, "#5c6a70")
    s.rect(-OFF, 33, W, 2, "#5c6a70")
    for k, c in enumerate(("#2c3438", "#7a4038", "#3c5c74")):
        for x in range(-OFF, WORLD + 100, 2):
            s.rect(x, 29 + k + (math.sin(x * 0.07 + k) > 0.6), 2, 1, c)
    s.rect(-OFF, 38, W, 3, "#0c1011")
    s.rect(-OFF, 37, W, 1, "#8c9aa0")


def biohazard(s, x, y, q, c):
    """생물 위험 표지: 고리 셋과 가운데 점"""
    s.oval(x, y, q, q, c)
    for k in range(3):
        t = -math.pi / 2 + k * math.tau / 3
        a, b = x + math.cos(t) * q * 0.5, y + math.sin(t) * q * 0.5
        s.oval(a, b, q * 0.34, q * 0.34, "#1c1a14")
        s.oval(a + math.cos(t) * q * 0.22, b + math.sin(t) * q * 0.22, q * 0.26, q * 0.26, c)
    s.rect(x - 1, y - 1, 2, 2, "#1c1a14")


def wall(s):
    """이음매가 반듯한 흰 판. 아래로 파란 구역 띠가 이어진다"""
    s.im.paste(surface(W, G - 41, "#a2aeb2", 54, 44, 101, shift=False, lost=0.0, dirt=0.75), (0, TOP + 41))
    r = s.r
    for x in range(-OFF, WORLD + 100, 54):
        for y in (44, 88, 132, 176):  # 판을 문 나사
            for a, b in ((3, 3), (49, 3), (3, 38), (49, 38)):
                s.rect(x + a, y - 3 + b, 1, 1, "#5c6a70")
    s.rect(-OFF, 150, W, 7, "#3c6c8c")
    s.rect(-OFF, 150, W, 1, "#6c9cb8")
    s.rect(-OFF, 157, W, 1, "#c4d0d4")
    s.rect(-OFF, G - 8, W, 8, "#4c5a60")
    s.rect(-OFF, G - 8, W, 1, "#a4b4b8")
    for _ in range(34):
        s.crack(r.randint(20, WORLD), r.randint(50, 180), r.randint(4, 9), "#4c585e", 0.8)


def zone(s, x, y, no, t, w=66):
    """구역 표지"""
    with s.bit(x, y, x + w, y + 16, (2, 2)) as b:
        b.box(x, y, w, 15, "#d0d8d8")
        b.rect(x, y, 15, 15, "#3c6c8c")
        b.text(x + 5, y + 2, no, "#f0f4f0", TINY)
        b.text(x + 19, y + 2, t, "#26343c", TINY)


SKIN = Ink("#241a18", "#6a5c4e", "#978873", "#b4a68e")


def dead(s, x, y, pose, coat, pants, hair, face=1, boots="#3a3230", blood=True, dim=0.78):
    """구조를 기다리다 숨진 사람. 주인공과 같은 키와 머리 크기다. y 는 바닥. pose: 자세 0..4"""
    c = Sheet(110, 64, 50, 58)
    ink = lambda h: Ink(shade_hex(h, 0.32), shade_hex(h, 0.62), h, shade_hex(h, 1.32))
    C, P, H, B = ink(coat), ink(pants), ink(hair), ink(boots)

    def head(at, a):
        """a: 고개를 숙인 만큼 (라디안). 옆얼굴, 감은 눈"""
        ca, sa = math.cos(a), math.sin(a)
        R = lambda q: (at[0] + q[0] * ca - q[1] * sa, at[1] + q[0] * sa + q[1] * ca)
        c.part([R(q) for q in ring([(-4.5, -4), (0, -6), (4.4, -4), (5, 0), (4.4, 4), (1.5, 6), (-2.5, 4.5), (-5, 0)])], SKIN, 0.32, 1)
        c.part([R(q) for q in ring([(-5.8, 2), (-6.3, -3), (-3, -7), (2, -7.4), (5.4, -5), (4.8, -2.6), (1.4, -3.2), (-0.6, -1), (-1.4, 3), (-3.6, 4.6)])], H, 0.4, 1)
        c.line([R((2.4, 0.4)), R((4.2, 0.9))], "#2c2220")
        c.dots([R((3.4, 3.8))], "#4a2a26")
        if blood:
            c.line([R((1.5, -3)), R((2.2, 0)), R((1.8, 4))], "#5e1a1e")

    def leg(pts, far):
        q = ink(shade_hex(pants, 0.72)) if far else P
        c.part(tube(pts, [4.6, 4.0, 3.3, 2.9], cap=True), q, 0.34, 1)
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        d = max(0.1, math.hypot(bx - ax, by - ay))
        ux, uy = (bx - ax) / d, (by - ay) / d
        nx, ny = (uy, -ux) if uy * 1 >= 0 or ux < 0 else (uy, -ux)
        toe = (nx if ny <= 0.2 else -nx, ny if ny <= 0.2 else -ny)
        c.part(ring([(bx - toe[0] * 2.4 - ux, by - toe[1] * 2.4 - uy), (bx + toe[0] * 6 - ux, by + toe[1] * 6 - uy), (bx + toe[0] * 6.4 + ux * 2.4, by + toe[1] * 6.4 + uy * 2.4), (bx - toe[0] * 2.8 + ux * 2.8, by - toe[1] * 2.8 + uy * 2.8)], 3), B, 0.3, 1)

    def arm(pts, far=False):
        c.part(tube(pts, [3.4, 2.9, 2.4], cap=True), ink(shade_hex(coat, 0.72)) if far else C, 0.34, 1)
        x0, y0 = pts[-1]
        c.part(ring([(x0 - 2, y0 - 1.6), (x0 + 2.2, y0 - 1.6), (x0 + 3.4, y0 + 0.8), (x0 + 0.4, y0 + 2.2), (x0 - 2.2, y0 + 1.2)], 3), SKIN, 0.3, 0)

    if pose == 0:  # 벽에 기대 두 다리를 뻗고 고개를 떨궜다
        arm([(-6, -23), (-3, -13), (3, -6)], True)
        leg([(0, -4), (11, -5), (20, -3), (27, -3)], True)
        c.part(ring([(-9, -25), (-2, -27), (3, -23), (4, -12), (6, -2), (-6, 0), (-11, -4), (-12, -14)]), C, 0.32, 1)
        leg([(0, -3), (12, -4), (22, -2), (30, -2)], False)
        head((0, -31), 0.75)
        arm([(-6, -22), (-6, -12), (0, -3)])
    elif pose == 1:  # 무릎 하나를 세우고 앉아 옆으로 기울었다
        leg([(0, -4), (12, -5), (21, -3), (28, -3)], True)
        c.part(ring([(-12, -24), (-5, -27), (0, -23), (3, -12), (6, -2), (-6, 0), (-12, -4), (-14, -14)]), C, 0.32, 1)
        leg([(0, -4), (10, -17), (14, -9), (16, -2)], False)
        head((-7, -32), -0.35)
        arm([(-8, -22), (0, -14), (9, -17)])
    elif pose == 2:  # 옆으로 쓰러져 웅크렸다
        leg([(4, -5), (17, -10), (24, -4), (31, -3)], True)
        c.part(ring([(-20, -11), (-10, -13), (2, -12), (8, -7), (6, -1), (-8, 0), (-19, -1), (-23, -5)]), C, 0.36, 1)
        leg([(3, -4), (15, -6), (13, -1.5), (24, -2)], False)
        head((-28, -5), -1.45)
        arm([(-17, -7), (-12, -2), (-22, -1.5)])
    elif pose == 3:  # 엎드려 앞으로 손을 뻗었다
        arm([(-18, -7), (-27, -5), (-37, -2)], True)
        leg([(6, -4), (18, -5), (28, -3), (35, -2)], True)
        c.part(ring([(-21, -9), (-10, -11), (4, -9), (9, -5), (6, 0), (-10, 0), (-20, 0), (-24, -4)]), C, 0.36, 1)
        leg([(5, -3), (16, -3), (25, -2), (33, -2)], False)
        head((-28, -5), -1.9)
        arm([(-18, -5), (-20, -2), (-31, -1.5)])
    else:  # 책상다리로 앉은 채 앞으로 푹 꺾였다
        leg([(0, -5), (13, -7), (8, -2), (-2, -2)], True)
        c.part(ring([(-7, -20), (1, -25), (8, -22), (9, -13), (6, -2), (-6, 0), (-11, -4), (-11, -13)]), C, 0.32, 1)
        leg([(-1, -4), (12, -4), (15, -1.5), (4, -1.5)], False)
        head((12, -25), 1.15)
        arm([(1, -20), (5, -10), (13, -4)])
    if blood:
        body = c.a.copy()
        x0, y0 = (-3, -14) if pose in (0, 1) else (3, -12) if pose == 4 else (-7, -7)
        n = np.random.default_rng(pose)
        for k in range(60):  # 옷에 밴 피. 가운데는 뭉치고 아래로 흐른다
            u, v = n.normal(0, 2.6), n.normal(0, 2.2)
            c.dots([(x0 + u, y0 + v + (abs(n.normal(0, 3)) if k % 5 == 0 else 0))], "#561519" if k % 3 else "#3c1014", 1, body)
    im = c.image()
    if face < 0:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.array(im).astype(float)
    a[..., :3] *= dim
    s.paste(Image.fromarray(a.astype(np.uint8), "RGBA"), x - (50 if face > 0 else 60), y - 58)


def shade_hex(c, k):
    return "#%02x%02x%02x" % shade(c, k)


def glass_lab(st):
    """유리벽 너머 실험실: 생물 안전 작업대, 현미경, 원심분리기. 안쪽 등은 lit 이름의 등에 담긴다"""
    s, em, r = st.s, st.em, st.s.r
    x0, x1 = GLASS - 118, GLASS + 172
    s.rect(x0, 58, x1 - x0, 134, "#7c8a90")  # 안쪽 벽
    for x in range(x0 + 20, x1, 48):
        s.rect(x, 58, 1, 100, "#5c6a70")
        s.rect(x + 1, 58, 1, 100, "#94a2a8")
    s.rect(x0, 58, x1 - x0, 5, "#4c585e")
    for a in (GLASS - 86, GLASS - 4, GLASS + 78):  # 안쪽 긴 등
        s.rect(a, 63, 66, 4, "#a4b0b4")
        s.rect(a + 2, 67, 62, 2, "#2c3438")
        em("lit").rect(a + 2, 66, 62, 3, "#f6fffc")
    zone(s, x0 + 8, 74, "2", "실험실")
    # 생물 안전 작업대
    with s.bit(x0 + 88, 78, x0 + 158, 192) as b:
        a = x0 + 90
        b.box(a, 80, 66, 24, "#c4ced2")
        b.rect(a + 4, 84, 20, 6, "#1c2a30")
        b.text(a + 6, 81, "2.4", "#7cd0b8", TINY)
        biohazard(b, a + 52, 92, 8, "#c8a43c")
        b.rect(a + 2, 104, 62, 34, "#26343a")
        b.rect(a + 2, 104, 62, 2, "#a4d4e0")
        for k in range(6):
            b.rect(a + 5, 110 + k * 4, 56, 1, "#34464e")
        b.poly([(a + 2, 106), (a + 64, 106), (a + 64, 121), (a + 2, 119)], "#4c6a74")  # 반쯤 내린 앞유리
        b.line(a + 8, 118, a + 20, 107, "#8cb4bc")
        b.line(a + 12, 118, a + 24, 107, "#6c949c")
        for k, c in enumerate(("#c86a5c", "#5cac7c", "#c8b45c", "#c86a5c")):  # 배양 접시와 병
            b.rect(a + 8 + k * 8, 135, 7, 2, "#c4d8dc")
            b.rect(a + 9 + k * 8, 134, 5, 1, c)
        b.poly([(a + 46, 138), (a + 47, 130), (a + 50, 127), (a + 53, 127), (a + 56, 130), (a + 57, 138)], "#8cb4b8")
        b.rect(a + 47, 133, 9, 5, "#a83c3c")
        b.box(a - 1, 138, 68, 5, "#d4dcdc")
        b.box(a + 3, 143, 60, 46, "#5c6a72")
        b.rect(a + 32, 144, 1, 44, "#2c383e")
        b.rect(a + 28, 158, 2, 9, "#c4ced2")
        b.rect(a + 35, 158, 2, 9, "#c4ced2")
    # 긴 실험대
    with s.bit(x0 + 164, 84, x1 - 4, 192) as b:
        a = x0 + 166
        w = x1 - 8 - a
        b.box(a, 88, w, 4, "#a4b2b8")  # 시약 선반
        b.box(a, 108, w, 4, "#a4b2b8")
        for j in range(2):
            u = a + 4
            while u < a + w - 8:
                n, q = r.randint(7, 13), r.randint(4, 7)
                c = r.choice(["#7a4c2c", "#8c9ca0", "#4c7c8c", "#c0c8c4", "#7a4c2c", "#5c8c6c"])
                if r.random() < 0.78:
                    b.rect(u, 88 + j * 20 - n if j else 88 - n + 4, q, n if j else 0, c)
                    if j:
                        b.rect(u, 108 - n, 1, n, shade(c, 1.5))
                        b.rect(u + 1, 108 - n - 2, q - 2, 2, "#2c3438")
                        b.rect(u, 108 - n + 4, q, 3, "#dce0d4")
                u += q + r.randint(1, 4)
        b.box(a, 145, w, 5, "#dce4e4")
        b.box(a + 2, 150, w - 4, 39, "#5c6a72")
        for k in range(3):
            b.box(a + 5 + k * 38, 153, 35, 33, "#6c7c84")
            b.rect(a + 15 + k * 38, 158, 14, 2, "#c4ced2")
        # 현미경
        b.poly([(a + 8, 145), (a + 8, 141), (a + 26, 141), (a + 26, 145)], "#26303a")
        b.line(a + 24, 141, a + 25, 127, "#d0d8d8", 3)
        b.line(a + 25, 127, a + 17, 123, "#d0d8d8", 3)
        b.line(a + 13, 118, a + 17, 134, "#26303a", 3)
        b.rect(a + 11, 136, 11, 2, "#d0d8d8")
        # 원심분리기
        b.box(a + 36, 128, 28, 17, "#c4ced2")
        b.poly([(a + 38, 128), (a + 42, 122), (a + 58, 122), (a + 62, 128)], "#8c9ca4")
        b.rect(a + 40, 134, 11, 6, "#1c2a30")
        b.rect(a + 42, 136, 6, 1, "#5cc0a0")
        b.rect(a + 55, 135, 4, 4, "#a83c30")
        # 시험관
        b.rect(a + 72, 134, 34, 2, "#8c9ca4")
        b.rect(a + 72, 142, 34, 2, "#8c9ca4")
        for k in range(7):
            b.rect(a + 74 + k * 5, 129, 3, 14, "#a4c4c8")
            b.rect(a + 74 + k * 5, 135, 3, 7, ["#a83c3c", "#4c9c6c", "#a83c3c", "#c8b45c"][k % 4])
    s.rect(x0, 188, x1 - x0, 6, "#3c484e")
    # 유리벽과 틀
    for k in range(4):
        a = x0 + k * 73
        w = min(72, x1 - a)
        s.d.rectangle([a + s.off, 58 - s.y0, a + w + s.off, 192 - s.y0], fill=None)
        glass = Image.new("RGBA", (w, 134), (110, 160, 176, 34))
        s.paste(glass, a, 58)
        if k != 2:
            streak = Room(w, 134, 0, 0, 3 + k)
            streak.d.polygon([(w * 0.1, 134), (w * 0.3, 134), (w * 0.92, 0), (w * 0.72, 0)], fill=(200, 226, 232, 26))
            s.paste(streak.im, a, 58)
        s.rect(a, 54, 3, 142, "#c4ced2")
        s.rect(a + 3, 54, 1, 142, "#4c585e")
    a = x0 + 146  # 깨진 유리: 안에서 바깥으로 뚫렸다
    for u, v, p, q in ((6, 0, 18, 34), (26, 0, 34, 22), (48, 0, 58, 40), (66, 14, 50, 46), (68, 70, 52, 62), (4, 60, 22, 70), (8, 133, 20, 92), (32, 133, 38, 104), (54, 133, 60, 96)):
        s.poly([(a + u, 58 + v), (a + u + (8 if v in (0, 133) else 0), 58 + v + (0 if v in (0, 133) else 12)), (a + p, 58 + q)], "#8cb0b8")
        s.line(a + u, 58 + v, a + p, 58 + q, "#dcecee")
    s.splat(a + 40, 150, 15, "#6a1c20")
    s.hand(x0 + 96, 164, "#6a1c20")
    s.hand(x0 + 112, 170, "#6a1c20")
    s.rect(x0, 50, x1 - x0, 8, "#a4b2b8")
    s.rect(x0, 50, x1 - x0, 1, "#dce4e4")
    s.rect(x0, 57, x1 - x0, 1, "#4c585e")
    s.rect(x0, 192, x1 - x0, 18, "#8c9ca2")
    s.rect(x0, 192, x1 - x0, 1, "#d4dcdc")
    s.rect(x1 - 3, 50, 4, 160, "#c4ced2")
    for k in range(x0, x1, 73):
        s.rect(k, 194, 1, 16, "#4c585e")
    for k in range(x0, x1 - 6, 14):  # 위험 띠
        s.poly([(k, 206), (k + 6, 199), (k + 12, 199), (k + 6, 206)], "#a88c30")


def specimen(name, box, k=1.0):
    """수조에 갇힌 변이체. 실제 적 그림을 초록 물빛 네 단으로 옮긴다"""
    im = np.array(Image.open(ART / f"{name}.png").convert("RGBA").crop(box)).astype(float)
    v = im[..., :3].max(-1) / 255
    ramp = np.array([rgb(c) for c in ("#0c2a1e", "#1a4a34", "#2f6c4c", "#5c9c74", "#a4d8a8")], float)
    i = np.clip((v * 5.4 * k).astype(int), 0, 4)
    return Image.fromarray(np.dstack([ramp[i], im[..., 3]]).astype(np.uint8), "RGBA")


SPECIMENS = [("monkey", (0, 0, 38, 64), 108, False), ("dog", (0, 0, 40, 50), 104, True), None, ("brute", (0, 38, 64, 134), 82, False)]


def tank(st, x, k):
    """배양 수조. 유리 안쪽 너비 48"""
    s, em, r = st.s, st.em(), st.s.r
    broken = k == 2
    with s.bit(x - 34, 56, x + 34, 214, (5, 2)) as b:
        b.box(x - 28, 62, 56, 15, "#a4b2b8")
        b.rect(x - 28, 70, 56, 3, "#3c6c8c")
        b.rect(x - 28, 75, 56, 3, "#2c3638")
        for u in (-14, 0, 12):
            b.rect(x + u - 2, 56, 5, 8, "#8c9ca2")
            b.rect(x + u - 3, 60, 7, 2, "#c4ced2")
        b.rect(x - 25, 78, 50, 100, "#0a1210")
        b.box(x - 31, 177, 62, 34, "#74848c")
        b.rect(x - 31, 177, 62, 3, "#c4ced2")
        b.rect(x - 27, 184, 24, 14, "#0c1814")  # 상태 화면
        if broken:
            b.text(x - 25, 184, "이상", "#ff6a4c", TINY)
        else:
            for u in range(22):
                b.rect(x - 26 + u, 191 - {5: 2, 6: 4, 7: -2, 14: 1, 15: 3}.get((u + k * 4) % 22, 0), 1, 1, "#5cd08c")
        for u in range(3):
            b.rect(x + 2 + u * 6, 184, 4, 4, ("#d84c3c" if broken else "#4cc07c") if u == 0 else "#3c484c")
        b.text(x + 2, 188, "T-%d" % (k + 1), "#1c282c", TINY)
        biohazard(b, x + 25, 187, 4, "#c8a43c")
        for q in range(3):
            b.rect(x - 27, 201 + q * 3, 54, 1, "#3c484c")
        if broken:
            for _ in range(13):
                a, up = x + r.randint(-24, 17), r.random() < 0.4
                y0 = 78 if up else 176
                n = r.randint(8, 42)
                e = r.randint(0, 6)
                b.poly([(a, y0), (a + 7, y0), (a + e, y0 + (n if up else -n))], "#4c7c74")
                b.line(a, y0, a + e, y0 + (n if up else -n), "#b4e0cc")
            b.rect(x - 25, 166, 50, 11, "#24583f")
            b.rect(x - 25, 166, 50, 1, "#6cb48c")
            for q in range(3):  # 끊긴 관
                b.line(x - 6 + q * 6, 78, x - 9 + q * 8, 98 + q * 7, "#5c6a6c", 2)
        b.rect(x - 26, 78, 2, 99, "#c4ced2")
        b.rect(x + 24, 78, 2, 99, "#8c9ca2")
    if broken:
        s.rect(x - 14, 178, 3, 28, "#2c6a4c")
        s.rect(x + 2, 178, 2, 32, "#2c6a4c")
        return
    for q in range(97):
        t = int(q / 97 * 6) / 6
        em.rect(x - 24, 79 + q, 48, 1, shade("#2f7450", 0.6 + 0.55 * t))
    em.rect(x - 24, 82, 48, 1, "#8cd4a4")
    em.rect(x - 24, 79, 48, 3, "#1a3a2c")
    for q in range(5):  # 도는 액체의 결
        em.rect(x - 21 + q * 10, 88 + q * 9, 1, 80 - q * 11, "#3f8a62")
    name, box, y, flip = SPECIMENS[k]
    im = specimen(name, box)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = im.size
    cut = max(0, (w - 48) // 2)
    im = im.crop((cut, 0, cut + min(w, 48), min(h, 175 - y)))
    for q in (-6, 0, 6):  # 몸에 꽂힌 관
        em.line(x + q, 79, x + q // 2, y + 12, "#143024")
    em.paste(im, x - im.size[0] // 2, y)
    em.rect(x - 22, 84, 2, 90, "#7cc49a")
    em.rect(x - 19, 84, 1, 90, "#5aa87e")
    em.rect(x + 21, 84, 2, 90, "#24583f")
    st.light(x, 128, 92, 0.5, TOXIC)
    st.light(x, G + 24, 60, 0.4, TOXIC)


def watch(st, x):
    """관찰실: 수조와 복도를 비추던 화면 벽, 제어판, 서버, 서른 날의 기록판"""
    s, em, r = st.s, st.em, st.s.r
    e = em()
    zone(s, x + 4, 48, "4", "관찰실")
    with s.bit(x, 70, x + 172, 142, (4, 3)) as b:
        b.box(x, 70, 170, 70, "#4c5a62")
        b.rect(x + 2, 71, 166, 1, "#94a4ac")
    for j in range(2):
        for i in range(4):
            a, y, k = x + 4 + i * 41, 74 + j * 33, i + j * 4
            s.rect(a, y, 39, 30, "#1c262c")
            s.rect(a + 1, y + 1, 37, 26, "#0a1014")
            s.rect(a + 34, y + 28, 2, 1, "#4cc07c" if k not in (2, 5) else "#a83c30")
            if k in (2,):  # 깨진 화면
                for q in range(8):
                    t = q / 8 * math.tau
                    s.line(a + 20, y + 14, a + 20 + math.cos(t) * 13, y + 14 + math.sin(t) * 10, "#6c8490")
                continue
            if k == 5:
                continue
            c = "#17384a" if k != 4 else "#143a28"
            for q in range(26):
                e.rect(a + 1, y + 1 + q, 37, 1, shade(c, 1.15 if q % 3 else 0.8))
            if k == 0:  # 맥박
                for u in range(35):
                    e.rect(a + 2 + u, y + 15 - {8: 3, 9: 8, 10: -6, 11: 2, 24: 2, 25: 6, 26: -4}.get(u, 0), 1, 2 if u in (9, 10, 25) else 1, "#5cf0a0")
            elif k == 1:  # 빈 복도
                e.poly([(a + 1, y + 26), (a + 14, y + 13), (a + 24, y + 13), (a + 37, y + 26)], "#2f5c70")
                e.rect(a + 14, y + 6, 11, 8, "#0c1c26")
                e.line(a + 1, y + 2, a + 14, y + 6, "#4c8098")
                e.line(a + 37, y + 2, a + 24, y + 6, "#4c8098")
                e.rect(a + 28, y + 3, 6, 1, "#e85040")
            elif k == 3:  # 치솟는 곡선
                for u in range(30):
                    e.rect(a + 4 + u, y + 23 - (u / 30) ** 3 * 19, 1, 2, "#ff6a4c")
                e.rect(a + 3, y + 4, 1, 21, "#7cb0c4")
                e.rect(a + 3, y + 25, 32, 1, "#7cb0c4")
            elif k == 4:  # 수조 넷의 상태
                for u in range(4):
                    e.rect(a + 4 + u * 8, y + 5, 6, 17, "#3c9c68" if u != 2 else "#7a2c24")
                    e.rect(a + 5 + u * 8, y + 9, 4, 8, "#143a28")
            elif k == 6:  # 꼬인 사슬
                for u in range(33):
                    v = math.sin(u * 0.42) * 8
                    e.rect(a + 3 + u, y + 13 + v, 1, 2, "#7cd0f0")
                    e.rect(a + 3 + u, y + 13 - v, 1, 2, "#e8a05c")
                    if u % 4 == 0:
                        e.rect(a + 3 + u, y + 14 - abs(v), 1, abs(v) * 2, "#3c7088")
            else:  # 잔글씨
                for u in range(7):
                    e.rect(a + 4, y + 4 + u * 3, [22, 14, 27, 9, 19, 25, 12][u], 1, "#7cb0c4" if u != 3 else "#ff6a4c")
    # 제어판
    with s.bit(x - 2, 150, x + 176, 214, (5, 2)) as b:
        b.poly([(x + 2, 170), (x + 8, 156), (x + 164, 156), (x + 170, 170)], "#94a4ac")
        b.line(x + 8, 156, x + 164, 156, "#d4dcdc")
        for k in range(30):
            a = x + 14 + (k % 15) * 10
            y = 159 + (k // 15) * 5
            b.rect(a, y, 6, 3, r.choice(["#3c4a52", "#3c4a52", "#c8a43c", "#4c9c74", "#a83c30", "#5c8cac"]))
        b.box(x, 170, 172, 6, "#c4ced2")
        b.box(x + 4, 176, 164, 34, "#5c6a72")
        for k in range(4):
            b.box(x + 8 + k * 40, 179, 36, 28, "#6c7c84")
            for q in range(4):
                b.rect(x + 13 + k * 40, 184 + q * 5, 26, 2, "#3c484e")
        b.poly([(x + 92, 179), (x + 122, 183), (x + 118, 205), (x + 98, 209)], "#141c20")  # 뜯긴 판과 전선
        for k in range(4):
            b.line(x + 100 + k * 5, 186, x + 96 + k * 8, 206, ["#a83c30", "#c8a43c", "#4c7cac", "#4c9c74"][k])
        b.splat(x + 52, 172, 12, "#64191d")
    s.hand(x + 34, 178, "#64191d")
    # 서버
    for k in range(3):
        a = x + 190 + k * 34
        with s.bit(a, 72, a + 31, 212, (4, 1)) as b:
            b.box(a, 74, 30, 136, "#26323a")
            b.rect(a + 1, 75, 1, 134, "#6c808a")
            for j in range(11):
                y = 78 + j * 11
                b.box(a + 3, y, 24, 9, "#3c4c56")
                b.rect(a + 5, y + 3, 9, 1, "#141c20")
                b.rect(a + 5, y + 5, 9, 1, "#141c20")
                if (j * 3 + k) % 7 == 2:
                    b.rect(a + 3, y, 24, 9, "#0a0f12")
            if k == 1:  # 뜯겨 비스듬한 문
                b.poly([(a + 2, 120), (a + 27, 126), (a + 24, 170), (a, 164)], "#4c5c66")
                b.line(a + 2, 120, a + 27, 126, "#94a4ac")
        for j in range(11):
            y = 78 + j * 11
            if (j * 3 + k) % 7 != 2 and not (k == 1 and 3 < j < 9):
                e.rect(a + 17, y + 3, 2, 1, "#4cf098")
                e.rect(a + 20, y + 3, 2, 1, "#4cf098" if (j + k) % 3 else "#ff5a3c")
                e.rect(a + 23, y + 3, 2, 1, "#5cb0f0")
    for k in range(5):  # 바닥으로 쏟아진 전선
        c = ["#2c3438", "#7a3028", "#2c4c64", "#2c3438", "#8a7430"][k]
        pts = [(x + 226 + k * 3, 164), (x + 222 + k * 7, 190), (x + 214 + k * 12, 208), (x + 200 + k * 20, 211 + k % 3)]
        for p, q in zip(curve(pts, 5), curve(pts, 5)[1:]):
            s.line(*p, *q, c)
    # 기록판
    a = x + 300
    with s.bit(a, 72, a + 78, 134, (3, 2)) as b:
        b.box(a, 72, 76, 60, "#a4b0b4")
        b.rect(a + 2, 74, 72, 56, "#dce4e0")
        b.text(a + 5, 74, "실험 30일", "#a83028", TINY)
        for k in range(30):
            u, y = a + 5 + (k % 10) * 7, 86 + (k // 10) * 7
            b.rect(u, y, 5, 5, "#b4c0c0")
            if k < 29:
                b.line(u, y, u + 4, y + 4, "#a83028")
        for k in range(26):
            b.rect(a + 6 + k, 127 - (k / 26) ** 3 * 17, 1, 1, "#2c5c8c")
        b.glyphs(a + 38, 111, 32, 5, "#5c6a70")
        b.rect(a + 8, 131, 14, 2, "#2c5c8c")
        b.oval(a + 65, 100, 6, 6, "#a83028")
        b.oval(a + 65, 100, 5, 5, "#dce4e0")
        b.line(a + 63, 99, a + 67, 103, "#a83028")


def fridge(st, x):
    """백신 냉장 보관장. 유리문 안에 파란 불이 남아 있다"""
    s, em, r = st.s, st.em(), st.s.r
    with s.bit(x, 70, x + 96, 214, (6, 2)) as b:
        b.box(x, 72, 94, 138, "#c4ced2")
        b.rect(x + 2, 74, 90, 12, "#2c5c84")
        b.text(x + 6, 75, "백신 보관", "#ecf4f4", TINY)
        b.rect(x + 66, 76, 22, 8, "#0c181c")
        b.text(x + 70, 75, "2°C", "#7ce0f0", TINY)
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
            b.rect(x + 4, y, 142, 4, "#94a4ac")
            b.rect(x + 4, y, 142, 1, "#d4dcdc")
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
        b.box(x, 172, 152, 6, "#c4ced2")
        b.rect(x, 172, 152, 1, "#c8d4d0")
        b.box(x + 4, 178, 144, 32, "#5c6a72")
        for k in range(4):
            b.box(x + 7 + k * 36, 181, 33, 26, "#74848c")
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
        b.box(x + 126, 150, 24, 22, "#c4ced2")  # 원심분리기
        b.oval(x + 138, 159, 8, 7, "#3c484e")
        b.oval(x + 138, 159, 6, 5, "#0c1112")
        b.rect(x + 129, 168, 9, 2, "#5cc0a0")
        b.rect(x + 143, 167, 4, 3, "#a83c30")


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
            for q in range(3):
                b.rect(a + 3, y + 3 + q * 3, [8, 5, 7][(q + k) % 3], 1, "#7cb08c")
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
    st = Stage(61, floor_tiles(W, 150, ["#6c787c", "#687478"], 62, 121, 0.02))
    s, em, f, r = st.s, st.em, st.f, st.s.r
    ceiling(s)
    wall(s)

    # 밀폐문
    s.rect(48, 78, 96, G - 78, "#4c5a62")
    s.rect(48, 78, 96, 2, "#c4ced2")
    s.rect(48, 78, 2, G - 78, "#94a4ac")
    for k in range(48, 144, 12):
        s.poly([(k, 88), (k + 5, 81), (k + 10, 81), (k + 5, 88)], "#c8a43c")
    for u in (0, 1):
        a = 54 + u * 42
        s.rect(a, 90, 42, 120, "#94a4aa")
        s.rect(a, 90, 1, 120, "#d4dcdc")
        s.rect(a + 41, 90, 1, 120, "#3c484e")
        s.rect(a + 12, 100, 18, 30, "#4c5a62")
        s.rect(a + 14, 102, 14, 26, "#0c1418")
        s.line(a + 15, 126, a + 26, 104, "#4c6a74")
        s.rect(a + 4, 178, 34, 24, "#74848c")
        s.rect(a + 4, 178, 34, 1, "#c4ced2")
        s.rect(a + (36 if u == 0 else 3), 144, 3, 20, "#3c484e")
    biohazard(s, 96, 154, 13, "#c8a43c")
    s.splat(84, 168, 14, "#64191d")
    s.hand(70, 150, "#64191d")
    s.hand(112, 166, "#64191d")
    with s.bit(66, 56, 128, 74) as b:
        b.box(66, 58, 60, 15, "#2a4c3c")
        b.text(78, 60, "지하 2층", "#a8e8b8", TINY)
    with s.bit(150, 128, 164, 152, (2, 2)) as b:  # 카드 읽는 기계
        b.box(150, 128, 13, 22, "#3c4a52")
        b.rect(152, 130, 9, 5, "#0c1814")
        for k in range(9):
            b.rect(152 + k % 3 * 3, 138 + k // 3 * 3, 2, 2, "#94a4ac")
    em().rect(153, 131, 7, 3, "#ff5040")
    # 소독실: 소독 물줄기 틀, 눈 씻는 곳
    zone(s, 176, 48, "1", "소독실", 54)
    with s.bit(178, 66, 262, 90, None) as b:
        b.box(180, 68, 80, 7, "#94a4ac")
        for k in range(6):
            b.poly([(186 + k * 13, 75), (192 + k * 13, 75), (194 + k * 13, 80), (184 + k * 13, 80)], "#5c6c74")
    with s.bit(280, 82, 330, 122, (3, 2)) as b:  # 방독면과 장갑 함
        b.box(280, 82, 48, 38, "#c4ced2")
        b.rect(283, 85, 42, 32, "#2c383e")
        b.rect(283, 101, 42, 1, "#94a4ac")
        for k in range(2):
            b.box(286 + k * 19, 90, 15, 10, "#4c7ca0" if k else "#5c9c7c")
            b.poly([(290 + k * 19, 90), (293 + k * 19, 87), (297 + k * 19, 90)], "#dce4e4")
        b.oval(295, 110, 5, 5, "#5c6a5c")
        b.oval(293, 109, 2, 2, "#8cb4bc")
        b.oval(299, 113, 2, 2, "#2c3430")
        b.box(307, 107, 14, 9, "#c8a43c")
    with s.bit(338, 128, 372, 212, (3, 2)) as b:  # 눈 씻는 곳
        b.rect(352, 150, 5, 58, "#94a4ac")
        b.rect(346, 208, 17, 3, "#5c6a70")
        b.poly([(340, 142), (370, 142), (365, 151), (345, 151)], "#4c9c74")
        b.line(340, 142, 370, 142, "#9cdcb8")
        b.rect(348, 134, 2, 8, "#c8a43c")
        b.rect(360, 134, 2, 8, "#c8a43c")
    for k in range(7):  # 하루하루 그은 금
        for q in range(4):
            s.rect(196 + k * 13 + q * 2, 128 + (k % 2) * 2, 1, 9, "#9aa49c")
        if k < 6:
            s.line(194 + k * 13, 136 + (k % 2) * 2, 204 + k * 13, 129 + (k % 2) * 2, "#9aa49c")
    for x, y in ((196, 178), (252, 186), (330, 184)):
        s.splat(x, y, 13, "#5a171b", False)
    dead(s, 190, 211, 0, "#6a4a40", "#3c4454", "#241c1a", 1)
    dead(s, 254, 212, 1, "#4c6478", "#5a5040", "#5c4430", 1)
    dead(s, 324, 213, 4, "#7a6a48", "#343c44", "#1c1a1e", -1)
    glass_lab(st)
    for k, x in enumerate(TANKS):
        tank(st, x, k)
    for a, bx in zip(TANKS, TANKS[1:]):  # 수조를 잇는 관
        pts = [(a + 6 + (bx - a - 12) * t / 14, 56 - math.sin(t / 14 * math.pi) * 9) for t in range(15)]
        for p, q in zip(pts, pts[1:]):
            s.line(p[0], p[1] + 1, q[0], q[1] + 1, "#0c1011", 5)
            s.line(*p, *q, "#74848c", 3)
            s.line(p[0], p[1] - 1, q[0], q[1] - 1, "#c4ced2")
    zone(s, 820, 41, "3", "배양실", 54)
    watch(st, 1034)
    zone(s, 1530, 48, "5", "백신 연구", 68)
    fridge(st, 1430)
    bench(st, 1542)
    radio_desk(st, 1744)
    s.splat(1904, 172, 11, "#5a171b")
    dead(s, 1912, 212, 0, "#b0b8b4", "#3c4248", "#6c6860", -1)  # 흰 가운
    with s.bit(1960, 84, 2100, 212, (4, 1)) as b:  # 철제 선반과 상자
        for k in (1962, 2060):
            b.rect(k, 86, 4, 124, "#54626a")
        for j in range(4):
            y = 116 + j * 29
            b.rect(1960, y, 130, 3, "#a4b2b8")
            u = 1967
            while u < 2080:
                w, n = r.randint(16, 28), r.randint(12, 22)
                c = r.choice(["#8c9ca4", "#c4ced2", "#5c7c94"])
                b.box(u, y - n, w, n, c)
                b.rect(u, y - n + 3, w, 3, "#c8a43c" if r.random() < 0.4 else "#3c6c8c")
                b.rect(u + 3, y - 6, 7, 3, "#dce4e0")
                u += w + r.randint(1, 5)

    # 등
    st.light(GLASS + 20, 92, 250, 1.15, (0.94, 1.0, 0.96), "lit")
    st.light(GLASS + 20, 150, 150, 0.5, (0.94, 1.0, 0.96), "lit")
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
    st.light(1118, 110, 130, 0.55, (0.5, 0.8, 1.0))
    st.light(1270, 150, 90, 0.35, (0.5, 0.9, 0.9))
    st.light(1370, 110, 90, 0.3, (0.7, 0.82, 0.95))
    st.light(GLASS + 20, 120, 170, 0.3, (0.6, 0.78, 0.9))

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
    with s.bit(1346, 176, 1420, 222) as b:  # 넘어진 의자와 짐
        bag(b, 1392, 216, "#5c4a5c", 0)
    dead(s, 1352, 216, 3, "#5c7050", "#4c4038", "#3c2c24", 1)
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
    f.poly(blob(r, 330, G + 9, 26, 5, 20), "#471116")
    f.poly(blob(r, 196, G + 8, 22, 4, 20), "#471116")
    for _ in range(60):  # 깨진 유리벽
        f.rect(GLASS + 64 + r.gauss(0, 36), G + 3 + abs(r.gauss(0, 14)), r.choice([1, 2, 3]), 1, r.choice(["#8cb0b8", "#c4dce0", "#5c7c84"]))
    for a, b in ((420, 700), (712, 984)):  # 구역을 나눈 노란 선
        f.rect(a, G + 12, b - a, 2, "#a08c3c")
        for _ in range(9):
            f.rect(r.randint(a, b - 20), G + 12, r.randint(4, 18), 2, "#6c787c")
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
    left_wall(s, "#4c585e", "#4c5a62", "폐쇄")
    st.save("lab", (0.38, 0.43, 0.48), {"lit": (GLASS - 240, 480), "b": (1485, 310)}, wet=(0.6, 74, 43), mirror_k=0.6)


def build():
    basement()


if __name__ == "__main__":
    build()
