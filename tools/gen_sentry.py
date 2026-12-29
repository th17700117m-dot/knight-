"""고정 포탑: 모래주머니를 두른 삼각대와 낡은 기관총. art/sentry.png 한 줄로 담는다.
첫 칸은 뒤쪽(삼각대, 탄약통), 둘째 칸은 앞쪽(모래주머니), 그 뒤로 총이 각도마다 한 칸씩"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from pixel import ART, rgb

W, H = 64, 64  # 한 칸. 발밑의 가운데가 (32, 57), 총이 도는 축이 (32, 32)
DOWN = 15  # 받침을 그린 자리를 이만큼 내려 담는다
TURNS = 25  # -90도부터 90도까지 7.5도씩
INK = "#121318"


def rim(im):
    """둘레에 한 도트 검은 윤곽"""
    a = np.array(im)
    on = a[..., 3] > 0
    p = np.pad(on, 1)
    near = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~on
    a[near] = (*rgb(INK), 255)
    return Image.fromarray(a, "RGBA")


def cell():
    im = Image.new("RGBA", (W, H))
    return im, ImageDraw.Draw(im)


def back():
    im, d = cell()
    # 뒤쪽 다리부터
    for x, tone in ((32, "#3c4148"), (45, "#4d535c"), (19, "#5f6670")):
        d.line([(32, 22), (x, 41)], fill=tone, width=3)
        d.line([(31, 22), (x - 1, 41)], fill="#7d858f" if x == 19 else tone, width=1)
        d.rectangle((x - 2, 40, x + 2, 41), fill="#2c3036")
    d.line([(24, 34), (40, 34)], fill="#3c4148", width=1)
    d.rectangle((28, 18, 36, 23), fill="#4a5058")  # 받침 머리
    d.rectangle((28, 18, 36, 19), fill="#7d858f")
    d.rectangle((30, 22, 34, 26), fill="#363b42")
    # 탄약통
    d.rectangle((9, 27, 21, 38), fill="#4c5634")
    d.rectangle((9, 27, 21, 29), fill="#6f7b4c")
    d.rectangle((19, 30, 21, 38), fill="#363e26")
    d.rectangle((13, 25, 17, 26), fill="#363e26")
    d.rectangle((11, 32, 16, 34), fill="#c9a23c")
    d.point([(12, 33), (14, 33)], fill="#4c5634")
    d.point([(10, 30), (18, 36), (17, 36), (20, 28)], fill="#9a5c34")
    # 통에서 총으로 올라가는 탄띠
    path = [(17, 26), (18, 22), (21, 20), (24, 20), (27, 19)]
    for i, (x, y) in enumerate(path):
        d.rectangle((x, y, x + 2, y + 2), fill="#d8a83c")
        d.point((x, y), fill="#f4d880")
        d.point((x + 2, y + 2), fill="#8a5a20")
    return rim(im)


def bag(d, x, y, w, seed):
    """모래주머니 하나"""
    rng = np.random.default_rng(seed)
    d.rounded_rectangle((x - 1, y - 1, x + w, y + 7), 3, fill=INK)
    d.rounded_rectangle((x, y, x + w - 1, y + 6), 2, fill="#9a8558")
    d.line([(x + 2, y), (x + w - 3, y)], fill="#c0ab78")
    d.line([(x + 1, y + 1), (x + w - 4, y + 1)], fill="#b09a68")
    d.line([(x + 1, y + 5), (x + w - 2, y + 5)], fill="#7a673f")
    d.line([(x + 2, y + 6), (x + w - 3, y + 6)], fill="#5e4e30")
    d.line([(x + w - 3, y + 1), (x + w - 3, y + 5)], fill="#5e4e30")  # 묶은 자리
    d.point((x + w - 2, y + 3), fill="#c0ab78")
    for _ in range(3):
        d.point((x + int(rng.integers(2, w - 4)), y + int(rng.integers(2, 5))), fill="#7a673f")


def front():
    im, d = cell()
    for i, x in enumerate((13, 26, 39)):
        bag(d, x - 1, 29 + (i == 1), 13, i)
    for i, x in enumerate((6, 19, 32, 45)):
        bag(d, x, 36, 13, i + 5)
    d.point([(21, 38), (22, 38), (23, 39), (22, 40), (45, 31), (46, 32), (46, 33), (47, 31)], fill="#7a141a")  # 튄 피
    d.point([(22, 39), (46, 31)], fill="#a82028")
    d.line([(34, 31), (37, 33)], fill="#3a2f1c")  # 터진 자리에서 새는 모래
    d.line([(36, 34), (36, 35)], fill="#d8c48c")
    return rim(im)


def gun():
    """오른쪽을 보는 총. 축이 칸의 한가운데에 오게 그린다"""
    im, d = cell()
    y = 32
    # 총열과 구멍 뚫린 덮개
    d.rectangle((40, y - 3, 59, y - 1), fill="#565c66")
    d.line([(40, y - 3), (59, y - 3)], fill="#8c949f")
    d.line([(40, y - 1), (59, y - 1)], fill="#363b43")
    d.rectangle((38, y - 5, 52, y), fill="#444a53")
    d.line([(38, y - 5), (52, y - 5)], fill="#7d858f")
    d.line([(38, y), (52, y)], fill="#2c3037")
    for x in (40, 43, 46, 49):
        d.rectangle((x, y - 3, x + 1, y - 2), fill="#16181c")
    d.rectangle((58, y - 4, 60, y), fill="#363b43")
    d.line([(58, y - 4), (60, y - 4)], fill="#8c949f")
    d.point([(55, y - 5), (55, y - 4)], fill="#7d858f")  # 가늠쇠
    # 몸통. 올리브 칠이 벗겨졌다
    d.rectangle((22, y - 6, 38, y + 2), fill="#5e6840")
    d.rectangle((22, y - 6, 38, y - 5), fill="#87935c")
    d.rectangle((22, y + 1, 38, y + 2), fill="#3f472b")
    d.rectangle((26, y - 8, 35, y - 6), fill="#4d5535")  # 덮개
    d.line([(26, y - 8), (35, y - 8)], fill="#87935c")
    d.rectangle((27, y - 3, 33, y - 1), fill="#16181c")  # 탄이 들어가는 자리
    d.rectangle((28, y - 3, 32, y - 2), fill="#d8a83c")
    d.point([(28, y - 3), (30, y - 3), (32, y - 3)], fill="#f4d880")
    d.line([(35, y - 4), (37, y - 2)], fill="#a5ab9c")
    d.point([(23, y - 4), (24, y), (36, y), (30, y + 1), (25, y - 7)], fill="#a5ab9c")
    d.point([(37, y + 1), (29, y), (23, y + 1)], fill="#9a5c34")
    # 손잡이와 센서
    d.rectangle((17, y - 4, 21, y - 3), fill="#363b43")
    d.rectangle((17, y, 21, y + 1), fill="#363b43")
    d.rectangle((15, y - 5, 17, y + 2), fill="#5a3f28")
    d.line([(15, y - 5), (15, y + 2)], fill="#7d5a3a")
    d.rectangle((29, y - 11, 34, y - 9), fill="#363b43")
    d.rectangle((33, y - 11, 34, y - 9), fill="#e2432e")
    d.point((34, y - 11), fill="#ffb09a")
    return im


def turned(im, deg):
    """점이 뭉개지지 않게 크게 키워 돌린 뒤 칸마다 가장 많은 색을 고른다"""
    big = 6
    up = im.resize((W * big, H * big), 0).rotate(-deg, 0, center=(32 * big, 32 * big))
    a = np.array(up).reshape(H, big, W, big, 4).transpose(0, 2, 1, 3, 4).reshape(H, W, big * big, 4)
    out = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            c = a[y, x][a[y, x][:, 3] > 0]
            if len(c) >= big * big * 0.42:
                v, n = np.unique(c, axis=0, return_counts=True)
                out[y, x] = v[n.argmax()]
    return Image.fromarray(out, "RGBA")


if __name__ == "__main__":
    cells = [ImageChops.offset(im, 0, DOWN) for im in (back(), front())] + [rim(turned(gun(), -90 + i * 7.5)) for i in range(TURNS)]
    out = Image.new("RGBA", (W * len(cells), H))
    for i, c in enumerate(cells):
        out.paste(c, (i * W, 0))
    out.save(ART / "sentry.png")
    print(out.size)
