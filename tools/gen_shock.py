"""플라즈마 방패의 충격파(art/shock.png): 모은 단계마다 크기가 다른 반구가 육각 조각으로 부서지며 퍼진다.

동작마다 두 그림: floor(바닥에 퍼지는 고리)와 dome(선 반구). 칸은 시간 차례. 자리표는 scripts/shock_cells.gd 에 쓴다."""
import base64
import math
from pathlib import Path

import numpy as np
from PIL import Image

import pixel
from pixel import blotch, noise, rgb

SIZES = [85, 130, 190]  # data.gd 의 BURST_REACH 와 같다
FRAMES = 12
INK = np.array([rgb(c) for c in ("0c2350", "1a56a6", "2f9fe0", "7fdcff", "f0ffff")], np.uint8)
VIOLET = np.array([rgb(c) for c in ("1c1450", "4030a0", "7a5ce8", "b8b0ff", "f6f2ff")], np.uint8)  # 끝까지 모으면 섞이는 색


def hexes(x, y, r):
    """육각 칸: 칸 번호 둘과 칸 가운데에서 가장자리까지의 몫(0~1)"""
    q, s = (x * math.sqrt(3) / 3 - y / 3) / r, y * 2 / 3 / r
    cx, cz = q, s
    cy = -cx - cz
    rx, ry, rz = np.round(cx), np.round(cy), np.round(cz)
    dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
    a = (dx > dy) & (dx > dz)
    b = ~a & (dy > dz)
    rx = np.where(a, -ry - rz, rx)
    rz = np.where(~a & ~b, -rx - ry, rz)
    fx, fz = cx - rx, cz - rz
    fy = -fx - fz
    return rx, rz, np.maximum(np.maximum(abs(fx - fy), abs(fy - fz)), abs(fz - fx))


def dome(size, k, grade):
    t = k / (FRAMES - 1)
    r = size * (0.22 + 0.78 * (1 - (1 - t) ** 2.4))
    w, h = size * 2 + 40, int(size * 0.92) + 36
    ox, oy = w // 2, h - 26
    yy, xx = np.mgrid[0:h, 0:w]
    x, y = xx - ox + 0.5, yy - oy + 0.5
    tall = 0.8
    low = y > 0
    d = np.where(low, np.hypot(x, y / 0.2), np.hypot(x, y / tall)) / r  # 아래쪽은 바닥에 닿은 앞 테두리
    rough = (blotch(x, y, 13, 7 + grade) - 0.5) * 0.12 * (0.4 + t)
    d = d + rough
    thick = (0.34 * (1 - t) ** 1.3 + 0.05) * (1.15 if grade == 2 else 1.0)
    rx, rz, edge = hexes(x, y, 6.0)
    luck = noise(rx, rz, 11 + grade)
    in_ = 1 - (1 - d) / thick  # 테두리에서 1, 안쪽으로 0
    level = np.full(d.shape, -1.0)
    shell = (d < 1) & (in_ > 0)
    level = np.where(shell, in_ * 3.2, level)
    cell = (d < 1) & (d > 1 - thick * 2.6) & (luck > 0.30 + 0.62 * t)  # 안쪽에 남은 육각 조각
    level = np.where(cell & ~shell, 0.6 + luck * 1.2, level)
    level = np.where((cell | shell) & (edge > 0.86), level + 1.2, level)
    level = np.where(shell & (luck < 0.95 * t ** 1.5 + 0.08) & (edge < 0.86), np.minimum(level - 1.6, 1.0), level)  # 떨어져 나간 조각
    level = np.where(shell & (luck < 0.95 * t ** 1.5), np.where(in_ > 0.8, level, -1), level)
    level = np.where(shell & (in_ > 0.86 + 0.1 * t), 4.0, level)
    tear = blotch(x * 1.0, y * 1.6, 9, 31 + grade)  # 갈수록 테두리도 뜯긴다
    level = np.where(tear < t ** 2 * 0.95, -1, level)
    out_ = (d >= 1) & (d < 1.0 + 0.05 * (1 - t)) & (blotch(x, y, 4, k) > 0.62)  # 튀는 전기
    level = np.where(out_, 2.6, level)
    level = np.where(low & (d < 0.9), -1, level)
    level = np.where(y > 22, -1, level)
    ink = INK
    lv = np.clip(np.round(level), 0, 4).astype(int)
    px = ink[lv]
    if grade == 2:
        mix = blotch(x, y, 24, 5) > 0.56
        px = np.where(mix[..., None], VIOLET[lv], px)
    a = level >= 0
    # 가는 티끌은 버린다
    p = np.pad(a, 1)
    near = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    a &= near > 1
    alpha = np.where(lv >= 3, 255, np.where(lv == 2, 220, 150)) * a
    return Image.fromarray(np.dstack([px, alpha.astype(np.uint8)]), "RGBA"), ox, oy


def floor(size, k, grade):
    t = k / (FRAMES - 1)
    r = size * (0.25 + 0.80 * (1 - (1 - t) ** 2.4))
    w, h = size * 2 + 50, int(size * 0.7) + 20
    yy, xx = np.mgrid[0:h, 0:w]
    x, y = xx - w // 2 + 0.5, (yy - h // 2 + 0.5) / 0.3
    d = np.hypot(x, y) / r + (blotch(x, y * 0.5, 15, 3) - 0.5) * 0.16
    a = np.arctan2(y, x)
    level = np.full(d.shape, -1.0)
    band = 0.30 * (1 - t) + 0.05
    m = (d < 1) & (d > 1 - band)
    level = np.where(m, (d - 1 + band) / band * 3.4, level)
    ray = noise(np.floor(a * 14 + (blotch(x, y, 20, 9) - 0.5) * 3), 1, 5)  # 바깥으로 뻗는 바닥 빛살
    level = np.where((ray > 0.72) & (d < 1) & (d > 0.35 + 0.6 * t), np.maximum(level, 1.0 + (d > 0.8)), level)
    level = np.where(blotch(x, y * 0.6, 10, 21) < t ** 1.6 * 0.95, -1, level)
    lv = np.clip(np.round(level), 0, 4).astype(int)
    alpha = np.where(lv >= 3, 230, np.where(lv == 2, 190, 120)) * (level >= 0)
    return Image.fromarray(np.dstack([INK[lv], alpha.astype(np.uint8)]), "RGBA"), w // 2, h // 2


if __name__ == "__main__":
    groups, foot = {}, {}
    for kind, make in (("dome", dome), ("floor", floor)):
        for g, size in enumerate(SIZES):
            made = [make(size, k, g) for k in range(FRAMES)]
            groups["%s%d" % (kind, g)] = ([[m[0] for m in made]], "")
            foot["%s%d" % (kind, g)] = made[0][1:]
    pixel.pack(groups, "shock.png")
    rows = ['\t"%s": [%d, %d, "%s"],' % (n, *foot[n], base64.b64encode(np.array(pixel.TABLE[n][3], "<i2").tobytes()).decode()) for n in groups]
    (Path(__file__).parent.parent / "scripts/shock_cells.gd").write_text(
        "class_name ShockCells\n## tools/gen_shock.py 가 만든 파일. 손으로 고치지 않는다.\n\nconst FRAMES := %d\nconst DATA := {  ## 그림: 가운데 자리 x, y, 칸마다 (x, y, 폭, 높이, 칸 안의 자리 x, y)\n%s\n}\n" % (FRAMES, "\n".join(rows)))
    if __import__("sys").argv[1:]:
        W = 440
        o = Image.new("RGBA", (W * 4, 230 * 3), (60, 58, 66, 255))
        for i, k in enumerate(range(0, 12)):
            f, x, y = floor(190, k, 2)
            m, x1, y1 = dome(190, k, 2)
            cx, cy = i % 4 * W + 220, i // 4 * 230 + 190
            o.alpha_composite(f.crop((0, 0, f.width, f.height)), (cx - x, max(0, cy - y))) if cy - y + f.height < o.height else None
            o.alpha_composite(m, (cx - x1, cy - y1))
        o.save("/tmp/bu.png")
