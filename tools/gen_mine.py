"""설치된 지뢰(art/mine.png). 칸 32x20, 가운데 아래(16, 13)가 땅에 닿는 자리.

0~5 땅을 파고 묻는 차례, 6 다 묻힌 모습(불 꺼짐), 7 불이 어둡게, 8 불이 밝게, 9 밟혀 눌린 순간.
크기: 실제 대인지뢰(PMN)는 지름 11.2cm라 주인공(61도트=175cm) 옆에서 4도트다. 안 보이므로 14도트로 키웠고, 신발 하나 반을 넘지 않는다."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

W, H, OX, OY = 32, 20, 16, 12
CASE = [(22, 22, 17), (46, 47, 31), (76, 76, 48), (110, 108, 68), (146, 142, 94), (184, 178, 128)]
RUBBER = [(12, 12, 14), (24, 24, 27), (38, 39, 43), (58, 59, 64), (86, 87, 92)]
DIRT = [(20, 16, 15), (36, 28, 24), (54, 43, 35), (74, 60, 48), (96, 80, 64), (118, 100, 80)]
STONE = [(26, 24, 26), (46, 42, 42), (70, 64, 62), (92, 84, 80)]
RUST = (112, 62, 38)


def put(a, x, y, c, al=255):
    if 0 <= x < W and 0 <= y < H:
        a[y, x] = (*c, al)


def pit(a, k):
    """파낸 자리: 위쪽 벽은 그늘, 아래쪽 턱은 빛"""
    rx, ry = 9.6 * k, 4.4 * k
    for y in range(H):
        for x in range(W):
            u, v = (x + 0.5 - OX) / max(rx, 0.1), (y + 0.5 - OY) / max(ry, 0.1)
            d = u * u + v * v
            if d < 1:
                put(a, x, y, DIRT[0] if v < -0.1 else DIRT[1] if d < 0.6 else DIRT[2])


def rim(a, k, seed, front):
    """둘레에 쌓인 흙과 깨진 바닥 조각. front: 지뢰보다 앞에 오는 아래쪽 절반"""
    r = random.Random(seed)
    for i in range(26):
        t = i / 26 * math.tau + r.uniform(-0.1, 0.1)
        far = r.uniform(0.88, 1.24)
        x, y = OX + math.cos(t) * 9.4 * far * k, OY + math.sin(t) * 4.2 * far * k
        big = r.random()
        if (math.sin(t) > 0.12) != front:
            continue
        x, y = int(x), int(y)
        if big > 0.72:  # 바닥이 깨진 조각
            for dx, dy, c in ((0, 0, 3), (1, 0, 2), (0, 1, 1), (1, 1, 0), (2, 1, 0)):
                put(a, x + dx, y + dy, STONE[c])
        else:
            n = 4 if big < 0.25 else 3
            put(a, x, y - 1, DIRT[n + 1 if big < 0.4 else n])
            put(a, x + 1, y - 1, DIRT[n])
            put(a, x - 1, y, DIRT[n - 1])
            put(a, x, y, DIRT[n - 1])
            put(a, x + 1, y, DIRT[n - 2])
            put(a, x + 2, y, DIRT[1])


def disc(a, sink, lamp, press=0):
    """둥근 몸통과 고무 압력판. sink: 땅에 덜 묻힌 높이, press: 판이 눌린 깊이"""
    rx, ry = 7.2, 3.3
    cy = OY - 1 - sink
    body = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            u = (x + 0.5 - OX) / rx
            if abs(u) >= 1:
                continue
            half = ry * math.sqrt(1 - u * u)
            if cy - half <= y + 0.5 <= cy + half + 2.2 + sink * 0.6:
                body[y, x] = True
                side = y + 0.5 > cy + half - 0.2
                lit = -u * 0.75 - (y + 0.5 - cy) / ry * 0.6
                c = 1 + (1 if u < 0.2 else 0) + (1 if u < -0.55 else 0) if side else int(np.clip(3 + lit * 1.6, 2, 5))
                put(a, x, y, CASE[c])
    # 가장자리 이음 홈
    for x in range(W):
        u = (x + 0.5 - OX) / rx
        if abs(u) < 0.98:
            y = int(cy + ry * math.sqrt(1 - u * u))
            put(a, x, y, CASE[4] if u < -0.1 else CASE[3])
            if x % 3 == 0:
                put(a, x, y + 1, CASE[0])
    # 압력판: 십자로 솟은 고무 살
    px, py = 4.9, 2.1
    pc = cy - 1 + press
    for y in range(H):
        for x in range(W):
            u, v = (x + 0.5 - OX) / px, (y + 0.5 - pc) / py
            if u * u + v * v < 1:
                rib = abs(u) < 0.2 or abs(v) < 0.26
                c = 2 + (1 if rib else 0) + (1 if u * 0.7 + v < -0.3 else 0) - (1 if u * 0.7 + v > 0.7 else 0)
                put(a, x, y, RUBBER[max(0, min(4, c - press))])
            elif u * u + v * v < 1.5 and body[y, x]:
                put(a, x, y, CASE[1])
    # 나사 셋, 긁힌 칠, 녹
    for x, y in ((OX - 6, int(cy)), (OX + 5, int(cy) + 1), (OX + 4, int(cy) - 2)):
        put(a, x, y, (176, 172, 150))
        put(a, x, y + 1, CASE[0])
    for x, y, c in ((OX - 4, int(cy) + 2, CASE[5]), (OX - 3, int(cy) + 2, CASE[5]), (OX + 2, int(cy) + 3, RUST), (OX + 3, int(cy) + 3, RUST), (OX - 5, int(cy) - 1, RUST)):
        put(a, x, y, c)
    # 표시등
    x, y = OX + 1, int(pc) - 1
    put(a, x, y, ((74, 16, 18), (168, 30, 26), (255, 84, 58))[lamp])
    if lamp == 2:
        put(a, x + 1, y, (196, 34, 28))
    # 윤곽
    for y in range(H):
        for x in range(W):
            if not body[y, x] and any(0 <= y + j < H and 0 <= x + i < W and body[y + j, x + i] for i, j in ((1, 0), (-1, 0), (0, 1))):
                put(a, x, y, (14, 13, 12))


def cell(k):
    a = np.zeros((H, W, 4), np.uint8)
    if k < 3:
        pit(a, (0.45, 0.75, 1.0)[k])
        rim(a, (0.55, 0.8, 1.0)[k], 3, False)
        rim(a, (0.55, 0.8, 1.0)[k], 3, True)
        return a
    pit(a, 1.0)
    rim(a, 1.0, 3, False)
    disc(a, {3: 4, 4: 2}.get(k, 0), {7: 1, 8: 2, 9: 2}.get(k, 0), 1 if k == 9 else 0)
    a[OY + 5:, :] = 0
    rim(a, 1.0, 3, True)
    return a


if __name__ == "__main__":
    out = Image.new("RGBA", (W * 10, H))
    for k in range(10):
        out.paste(Image.fromarray(cell(k)), (k * W, 0))
    out.save(Path(__file__).resolve().parent.parent / "art" / "mine.png")
