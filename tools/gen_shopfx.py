"""상점 연출에 쓰는 도트(art/shopfx.png): 군용 무기 상자, 쇠사슬과 자물쇠, 쇳조각, 불티.

자리표는 scripts/shop_fx.gd 의 CUT 에 손으로 적는다 (아래 PLACES 와 같다)."""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from pixel import blotch, noise, ramp, rgb

OUT = Path(__file__).resolve().parent.parent / "art" / "shopfx.png"
W, H = 320, 208
im = np.zeros((H, W, 4), np.uint8)
DARK = (13, 12, 16)
OLIVE = ramp("#4f5836", 6, 0.6)
IRON = ramp("#5b6069", 6, 0.7)
RUST = ramp("#7a4428", 5, 0.55)
STRAW = ramp("#9c7c44", 6, 0.6)
GOLD = ramp("#b07a26", 6, 0.75)
CREAM = (196, 188, 150)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        im[y, x] = (*[int(v) for v in c], 255)


def rows(art, x0, y0, tones):
    for y, line in enumerate(art):
        for x, k in enumerate(line):
            if k in tones:
                put(x0 + x, y0 + y, tones[k])


def slab(x0, y0, w, h, tones, seed, grain=5, round_=2, lit=0.0):
    """나무판이나 철판 한 장: 위는 밝고 아래는 어둡고, 결을 따라 얼룩과 긁힌 자국이 있다"""
    n = len(tones)
    for y in range(h):
        for x in range(w):
            if min(x, w - 1 - x) + min(y, h - 1 - y) < round_:
                continue
            v = 0.5 + lit - 0.16 * (y / max(1, h - 1)) + (blotch(x, y * 3, grain * 3, seed) - 0.5) * 0.5 + (noise(x // 5, y, seed + 3) - 0.5) * 0.16
            if y == 0:
                v += 0.28
            if y == h - 1:
                v -= 0.3
            put(x0 + x, y0 + y, tones[max(0, min(n - 1, int(v * n)))])


def outline(x0, y0, w, h):
    a = im[y0:y0 + h, x0:x0 + w, 3] > 0
    p = np.pad(a, 1)
    near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    edge = near & ~a
    im[y0:y0 + h, x0:x0 + w][edge] = (*DARK, 255)


FONT = {"T": ["###", ".#.", ".#.", ".#.", ".#."], "H": ["#.#", "#.#", "###", "#.#", "#.#"], "3": ["###", "..#", "###", "..#", "###"], "0": ["###", "#.#", "#.#", "#.#", "###"], "-": ["...", "...", "###", "...", "..."]}


def stencil(text, x0, y0, z=2):
    for i, ch in enumerate(text):
        for y, line in enumerate(FONT[ch]):
            for x, k in enumerate(line):
                if k == "#":
                    for a in range(z):
                        for b in range(z):
                            px, py = x0 + (i * 4 + x) * z + a, y0 + y * z + b
                            if noise(px, py, 5) > 0.1 and blotch(px, py, 5, 8) > 0.2:  # 벗겨진 글씨
                                put(px, py, np.array(CREAM) * (0.78 + 0.2 * noise(px, py, 9)))


def bracket(x0, y0, w, h, seed):
    slab(x0, y0, w, h, IRON, seed, 3, 1, 0.08)
    for x, y in ((x0 + 2, y0 + 2), (x0 + w - 4, y0 + h - 4)):
        for a, b, k in ((0, 0, 5), (1, 0, 4), (0, 1, 2), (1, 1, 0)):
            put(x + a, y + b, IRON[k])
    for y in range(h):
        for x in range(w):
            if blotch(x, y, 4, seed + 40) > 0.68:
                put(x0 + x, y0 + y, RUST[1 + int(noise(x, y, seed) * 3)])


def crate():
    """몸통 (1,1) 150x58"""
    x0, y0 = 2, 2
    for i in range(4):
        slab(x0, y0 + i * 14, 148, 14, OLIVE, 11 + i, 7, 1)
        for x in range(148):
            put(x0 + x, y0 + i * 14 + 13, OLIVE[0] if noise(x // 3, i, 2) > 0.2 else DARK)
    stencil("TH-30", 57, 22, 2)
    for x in (0, 66 + 62, ):
        pass
    for x in (x0, x0 + 134):  # 모서리 쇠
        bracket(x, y0, 14, 14, 60 + x)
        bracket(x, y0 + 42, 14, 14, 70 + x)
    for x in (x0 + 30, x0 + 108):  # 세로 띠
        slab(x, y0, 9, 56, OLIVE, 90 + x, 3, 0, 0.12)
        for y in range(56):
            put(x - 1, y0 + y, OLIVE[0])
            put(x + 9, y0 + y, DARK)
        for y in (4, 25, 48):
            rows(["bc", "ad"], x + 3, y0 + y, {"b": IRON[5], "c": IRON[3], "a": IRON[2], "d": IRON[0]})
    outline(0, 0, 152, 60)


def lid_shut():
    """닫힌 뚜껑 앞면 (0,64) 156x18"""
    slab(2, 66, 152, 13, OLIVE, 31, 8, 2, 0.1)
    for x in range(152):
        if 2 < x < 149:
            put(2 + x, 67, OLIVE[5] if noise(x // 2, 1, 7) > 0.3 else OLIVE[4])
            put(2 + x, 78, OLIVE[0])
    for x in (4, 138):
        bracket(x, 66, 14, 13, 120 + x)
    outline(0, 64, 156, 18)


def lid_open():
    """뒤로 젖힌 뚜껑의 안쪽 (0,84) 156x40"""
    slab(2, 86, 152, 36, [tuple(int(v * 0.62) for v in c) for c in OLIVE], 41, 9, 2, -0.02)
    for y in range(4):
        for x in range(152):
            if min(x, 151 - x) + y >= 2:
                put(2 + x, 86 + y, OLIVE[5 - y] if y < 3 else OLIVE[1])
    for i in range(1, 3):
        for x in range(6, 146):
            put(2 + x, 88 + i * 11, tuple(int(v * 0.4) for v in OLIVE[1]))
    for x in (20, 128):  # 버팀쇠
        slab(x, 90, 5, 32, IRON, x, 3, 0)
    outline(0, 84, 156, 40)


def straw():
    """상자 안의 지푸라기 (0,126) 148x16"""
    for i in range(520):
        x = 4 + noise(i, 1, 3) * 140
        top = 6 + 3 * math.sin(x * 0.11) + 2 * math.sin(x * 0.31 + 1)
        y = top + noise(i, 2, 4) * 9
        a = (noise(i, 3, 5) - 0.5) * 2.4
        tone = STRAW[1 + int(noise(i, 4, 6) * 5)]
        for k in range(int(4 + 7 * noise(i, 5, 7))):
            put(int(x + math.cos(a) * k), int(126 + min(15, max(0, y + math.sin(a) * k * 0.6))), tone)


def latch(x0, y0, up):
    art = ([".kkkkkk.", "kfeeeedk", "kedccbdk", "kekkkkbk", "kek..kbk", "kekkkkbk", "kedccbbk", "kfeddcbk", "kkkaakkk", ".kedcbk.", ".kdcbak.", "..kkkk.."] if not up else
           ["..kkkk..", ".kfeedk.", "kfekkedk", "kek..kbk", "kekkkkbk", "kedccbak", ".kkkkkk.", "...kk...", ".kedcbk.", ".kdcbak.", "..kkkk..", "........"])
    rows(art, x0, y0, {"k": DARK, "a": IRON[0], "b": IRON[1], "c": IRON[2], "d": IRON[3], "e": IRON[4], "f": IRON[5]})


def chain():
    """사슬 고리: 앞에서 본 것 (164,0) 14x10, 옆에서 본 것 (180,0) 12x6, 끊어진 것 (194,0) 14x10. 가로로 이어진다"""
    front = ["..kkkkkkkkkk..", ".kfffeeeeedck.", "kfeddddddddcbk", "kedkkkkkkkkcbk", "kedk......kbbk", "kddk......kbak", "kdckkkkkkkkbak", "kccbbbbbbbbaak", ".kbbaaaaaaaak.", "..kkkkkkkkkk.."]
    side = ["kkkkkkkkkkkk", "kffeeedddcck", "keeddddccbbk", "kccbbbbbaaak", "kkkkkkkkkkkk"]
    snap = ["..kkkkk.......", ".kfffeek......", "kfeddddwk.....", "kedkkkkk..kkk.", "kedk.....kwcbk", "kddk......kbak", "kdckkkkkkkkbak", "kccbbbbbbbbaak", ".kbbaaaaaaaak.", "..kkkkkkkkkk.."]
    t = {"k": DARK, "a": IRON[0], "b": IRON[1], "c": IRON[2], "d": IRON[3], "e": IRON[4], "f": IRON[5], "w": (255, 214, 140)}
    rows(front, 164, 0, t)
    rows(side, 180, 2, t)
    rows(snap, 194, 0, t)
    for y in range(12):  # 녹
        for x in range(164, 210):
            if im[y, x, 3] and im[y, x, 0] > 30 and blotch(x, y, 3, 77) > 0.66:
                put(x, y, RUST[1 + int(noise(x, y, 7) * 3)])


def padlock():
    """(164,16) 잠긴 것 26x34, (194,16) 열린 것 26x38"""
    body = ["kkkkkkkkkkkkkkkkkkkkkk", "khhggggggggggggggggffk", "khgfffffffffffffffffek", "kgfeeeeeeeeeeeeeeeeedk", "kgfeeeeeekkkkeeeeeeedk", "kgfeeeeekkkkkkeeeeeedk", "kgfeeeeekkkkkkeeeeeedk",
            "kgfeeeeeekkkkeeeeeeddk", "kgfeeeeeeekkeeeeeeeddk", "kffeeeeeeekkeeeeeeeddk", "kfeeeeeeeekkeeeeeedddk", "kfeeeeeeeeeeeeeeeedddk", "kfeeddddddddddddddddck", "kfdddddddddddddddddcck", "keddccccccccccccccccck", ".kccccccccccccccccccck", "..kkkkkkkkkkkkkkkkkkk."]
    t = {"k": DARK, "c": GOLD[0], "d": GOLD[1], "e": GOLD[2], "f": GOLD[3], "g": GOLD[4], "h": GOLD[5]}
    for x0, lift in ((166, 0), (196, 5)):
        for deg in range(180, 361, 2):  # 고리
            for r in range(5, 10):
                a = math.radians(deg)
                tone = DARK if r in (5, 9) else IRON[{6: 1, 7: 3, 8: 5}[r]]
                put(int(round(x0 + 11 + math.cos(a) * r)), int(round(16 + 10 + math.sin(a) * r)), tone)
        for y in range(7 + lift):
            for i, k in enumerate((None, 5, 3, 1, None)):
                put(x0 + 2 + i, 26 + y, DARK if k is None else IRON[k])
                if y < 7 - 0 and (lift == 0 or y < 4):
                    put(x0 + 16 + i, 26 + y, DARK if k is None else IRON[k])
        rows(body, x0, 32 + lift, t)
        for y in range(17):
            for x in range(22):
                if blotch(x, y, 5, 91) > 0.7 and im[32 + lift + y, x0 + x, 0] > 40:
                    put(x0 + x, 32 + lift + y, GOLD[1 + int(noise(x, y, 3) * 2)])


def shards():
    """쇳조각 6가지 x 4방향, 칸 10x10, (164,60)부터. 위 3줄은 쇠, 아래 1줄은 녹슨 것"""
    rng = np.random.default_rng(5)
    for k in range(6):
        pts = [(math.cos(a) * rng.uniform(2.0, 4.6), math.sin(a) * rng.uniform(1.2, 3.4)) for a in sorted(rng.uniform(0, math.tau, 5))]
        tones = RUST if k >= 4 else IRON
        for turn in range(4):
            cs, sn = math.cos(turn * math.pi / 4), math.sin(turn * math.pi / 4)
            q = [(x * cs - y * sn, x * sn + y * cs) for x, y in pts]
            on = np.zeros((10, 10), bool)
            for y in range(10):
                for x in range(10):
                    px, py = x - 4.5, y - 4.5
                    c = False
                    for i in range(5):
                        (x1, y1), (x2, y2) = q[i], q[i - 1]
                        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                            c = not c
                    on[y, x] = c
            for y in range(10):
                for x in range(10):
                    if on[y, x]:
                        up = y == 0 or not on[y - 1, x]
                        down = y == 9 or not on[y + 1, x]
                        put(164 + turn * 10 + x, 60 + k * 10 + y, tones[-1] if up else tones[0] if down else tones[2 + (x + y) % 2])


def sparks():
    """불티가 반짝이는 5칸 x 색 3가지(금, 흰파랑, 빨강). 칸 9x9, (210,60)부터"""
    shape = [["....1....", ".........", "....3....", "...343...", "1.34543.1", "...343...", "....3....", ".........", "....1...."],
             [".........", "....2....", "....3....", "...353...", ".235532..", "...353...", "....3....", "....2....", "........."],
             [".........", ".........", "....2....", "...242...", "..24542..", "...242...", "....2....", ".........", "........."],
             [".........", ".........", ".........", "....2....", "...242...", "....2....", ".........", ".........", "........."],
             [".........", ".........", ".........", ".........", "....1....", ".........", ".........", ".........", "........."]]
    for c, base in enumerate((["#5a2a0c", "#b05a18", "#f0a030", "#ffe07a", "#fffbe0"], ["#1c2c5a", "#3a66b0", "#78b4f0", "#c4ecff", "#ffffff"], ["#40080c", "#8a1418", "#d83a28", "#ff8a58", "#ffe6c8"])):
        for i, art in enumerate(shape):
            rows(art, 210 + i * 9, 60 + c * 9, {str(k + 1): rgb(h) for k, h in enumerate(base)})


crate(), lid_shut(), lid_open(), straw()
latch(164, 122, False), latch(176, 122, True)
chain(), padlock(), shards(), sparks()
Image.fromarray(im).save(OUT)
