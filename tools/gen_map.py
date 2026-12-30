"""일시정지 창의 서울 종이 지도: art/pause_map.png. 무전기, 달력과 같은 반 점 크기로 그리고 네 배로 키워 담는다.
자리는 모두 pause_map.gd 와 같은 논리 칸으로 적는다"""
import math

import numpy as np
from PIL import Image, ImageDraw

from pixel import ART, blotch, noise, rgb

S, BIG = 2, 4
LW, LH = 212, 176
W, H = LW * S, LH * S
yy, xx = np.mgrid[0:H, 0:W]
RIVER = [(-8, 76), (14, 70), (36, 73), (56, 86), (76, 97), (100, 98), (124, 86), (148, 75), (172, 80), (194, 78), (222, 62)]
ROUTE = [(28, 150), (52, 132), (84, 142), (104, 122), (126, 102), (122, 70), (136, 48), (160, 46), (178, 24)]
PAPER, BLOCK, BLOCK2, EDGE = "#9a8966", "#83734f", "#75664a", "#5d5038"
ROAD, CASE, WATER, DEEP, SHORE = "#bfae83", "#6a5b40", "#587270", "#4c6464", "#34474a"
WOOD, WOOD2, WOOD3 = "#6f7450", "#5f6545", "#4a5038"


def curve(pts, n=16):
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(S * 0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [(pts[-1][0] * S, pts[-1][1] * S)]


def mask(draw):
    m = Image.new("1", (W, H))
    draw(ImageDraw.Draw(m))
    return np.array(m)


def far(pts):
    """점마다 선까지의 거리"""
    best = np.full((H, W), 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(xx - ax - t * dx, yy - ay - t * dy))
    return best


def put(px, m, col, k=1.0):
    px[m] = px[m] * (1 - k) + np.array(rgb(col), float) * k


def town(px, free):
    """구역마다 방향이 다른 골목과 건물 자리. 구역이 만나는 곳은 큰길이다"""
    wx = xx + 14 * (blotch(xx, yy, 60, 21) - 0.5) + 5 * (blotch(xx, yy, 18, 22) - 0.5)
    wy = yy + 14 * (blotch(xx, yy, 60, 23) - 0.5) + 5 * (blotch(xx, yy, 18, 24) - 0.5)
    seeds = [((i + 0.15 + 0.7 * noise(i, j, 31)) * 62 - 20, (j + 0.15 + 0.7 * noise(i, j, 32)) * 58 - 20, i * 9 + j) for i in range(8) for j in range(7)]
    dist = np.array([np.hypot(wx - x, wy - y) for x, y, _ in seeds])
    order = np.argsort(dist, axis=0)
    first, second = np.take_along_axis(dist, order[:2], 0)
    who = order[0]
    main = second - first
    for i, (sx, sy, sd) in enumerate(seeds):
        here = (who == i) & free
        if not here.any():
            continue
        t = (noise(sd, 1, 33) - 0.5) * 1.3
        u = (wx - sx) * math.cos(t) + (wy - sy) * math.sin(t) + 500
        v = -(wx - sx) * math.sin(t) + (wy - sy) * math.cos(t) + 500
        cw, ch = 11 + int(noise(sd, 2, 33) * 7), 8 + int(noise(sd, 3, 33) * 4)
        cu, cv = np.floor(u / cw), np.floor(v / ch)
        fu, fv = u - cu * cw, v - cv * ch
        roll = noise(cu, cv, 40 + sd)
        # 한 블록을 두세 채로 가른다
        cut = 0.35 + 0.3 * noise(cu, cv, 80 + sd)
        gap = np.abs(fu - cw * cut) < 0.6
        inside = here & (fu > 1.6) & (fv > 1.6) & (main > 4.6)
        half = fu > cw * cut
        tone = noise(cu * 2 + half, cv, 60 + sd)
        put(px, inside, BLOCK)
        put(px, inside & (tone > 0.62), BLOCK2)
        put(px, inside & (tone < 0.16), "#8d7c57")
        put(px, inside & gap, "#8f7f5b")
        edge = inside & ((fu > cw - 1.0) | (fv > ch - 1.0))
        put(px, edge, EDGE, 0.8)
        # 드물게 무너지거나 불탄 자리
        burnt = inside & (roll < 0.06)
        put(px, burnt, "#3d3327")
        put(px, burnt & (noise(xx, yy, 5) > 0.7), "#5d4c36")
        put(px, inside & (roll > 0.965), WOOD)
    put(px, free & (main < 4.4), CASE)
    put(px, free & (main < 3.0), ROAD)


def hill(px, cx, cy, rx, ry, seed, tall):
    """산과 공원: 등고선과 나무 표시"""
    q = np.hypot((xx - cx * S) / (rx * S), (yy - cy * S) / (ry * S)) + (blotch(xx, yy, 16, seed) - 0.5) * 0.55
    put(px, q < 1.0, WOOD3)
    put(px, q < 0.96, WOOD)
    if tall:
        put(px, (q < 0.96) & (xx - cx * S > (yy - cy * S) * 0.4), WOOD2)
    for lv in ((0.76, 0.56, 0.36, 0.17) if tall else ()):
        put(px, np.abs(q - lv) < 0.016, WOOD3)
    for j in range(-int(ry * S), int(ry * S), 7):
        for i in range(-int(rx * S), int(rx * S), 8):
            x, y = int(cx * S + i + 5 * noise(i, j, seed)), int(cy * S + j + 4 * noise(i, j, seed + 1))
            if 2 < x < W - 3 and 3 < y < H - 2 and q[y, x] < 0.88 and noise(i, j, seed + 2) < (0.45 if tall else 0.8):
                for dx, dy in ((0, -2), (-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0)):
                    px[y + dy, x + dx] = rgb("#8a8e62" if dx < 0 or dy == -2 else "#414631")
                px[y + 1, x] = rgb("#3c3a29")
    if tall:  # 봉우리
        x, y = int(cx * S), int(cy * S)
        for k in range(5):
            px[y - 4 + k, x - k:x + k + 1] = rgb("#3a3628")
            if k:
                px[y - 4 + k, x - k + 1:x + 1] = rgb("#b5a67e")


def bridge(px, a, b, broken=None):
    (ax, ay), (bx, by) = [(p[0] * S, p[1] * S) for p in (a, b)]
    n = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / n, (by - ay) / n
    t = (xx - ax) * ux + (yy - ay) * uy
    o = (xx - ax) * uy - (yy - ay) * ux
    ok = (t >= 0) & (t <= n)
    if broken:
        rag = 3 * noise(np.round(o), 0, 61)
        ok &= ~((t > broken[0] * n - rag) & (t < broken[1] * n + rag))
    put(px, ok & (np.abs(o - 5) < 3) & (t > 4) & (t < n - 4), "#33454a", 0.7)  # 물에 진 그림자
    put(px, ok & (np.abs(o) < 5.4) & (np.mod(t, 10) < 2.4), "#3a3226")  # 교각
    put(px, ok & (np.abs(o) < 4.1), "#2f281e")
    put(px, ok & (np.abs(o) < 3.2), "#cdbd92")
    put(px, ok & (np.abs(o) < 1.9), "#a8976e")
    put(px, ok & (np.abs(o) < 0.6) & (np.mod(t, 6) < 3), "#e0d3ab")


def pen(px, pts, col, width=1.0, seed=0, k=0.85):
    """손으로 그은 펜 자국. 군데군데 잉크가 옅다"""
    pts = [(x + 1.2 * (noise(i, seed, 71) - 0.5), y + 1.2 * (noise(i, seed, 72) - 0.5)) for i, (x, y) in enumerate(pts)]
    m = far(pts) < width
    put(px, m, col, k)
    put(px, m & (noise(xx, yy, 73) < 0.12), PAPER, 0.35)


def cross(px, x, y, r, seed):
    x, y = x * S, y * S
    for s in (-1, 1):
        pen(px, [(x - r, y - s * r), (x + 1, y + s), (x + r + 1, y + s * r - 1)], "#8e1a1c", 1.35, seed + s)


def closed(px, x, y, t):
    """막힌 길: 짧은 빗금 두 줄"""
    x, y = x * S, y * S
    c, s = math.cos(t), math.sin(t)
    for o in (-2.5, 2.5):
        pen(px, [(x + o * c - 6 * -s, y + o * s - 6 * c), (x + o * c + 6 * -s, y + o * s + 6 * c)], "#8e1a1c", 1.1, int(x + o))


def rails(px, pts, col, seed):
    """지하철 노선과 역"""
    line = curve(pts)
    d = far(line)
    put(px, d < 1.7, "#4b4030", 0.55)
    put(px, d < 1.05, col)
    step, at = 0.0, 14.0
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        step += math.hypot(bx - ax, by - ay)
        if step > at:
            at += 26 + 14 * noise(int(at), seed, 9)
            r = np.hypot(xx - round(bx), yy - round(by))
            put(px, r < 3.3, "#3a3024")
            put(px, r < 2.2, "#d8caa2")


def paper():
    px = np.zeros((H, W, 3)) + np.array(rgb(PAPER), float)
    river = curve(RIVER)
    flow = far(river)
    bank = 19.5 + 5 * (blotch(xx, yy, 26, 41) - 0.5)
    wet = flow < bank
    stream = [(172, 76), (178, 96), (188, 112), (190, 140)], [(66, 92), (58, 108), (62, 128), (50, 150), (54, 180)], [(98, 60), (108, 74), (112, 90)]
    town(px, flow > bank + 3)
    for s in stream:  # 한강으로 드는 개천
        c = far(curve(s))
        put(px, c < 3.0, SHORE)
        put(px, c < 1.9, WATER)
    hill(px, 104, 17, 25, 15, 51, True)
    hill(px, 84, 62, 11, 8.5, 54, True)
    hill(px, 90, 166, 22, 13, 57, True)
    hill(px, 196, 52, 11, 8, 60, False)
    hill(px, 20, 118, 12, 8, 63, False)
    put(px, (flow < bank + 3) & ~wet, "#a89770")  # 둔치
    put(px, wet, SHORE)
    put(px, flow < bank - 1.6, DEEP)
    put(px, flow < bank - 5, WATER)
    # 물결은 흐름을 따라 끊어진 가는 줄로
    for i, off in enumerate((-12, -7, -2, 4, 9, 13)):
        for j in range(3, len(river) - 6, 9):
            if noise(j, i, 81) < 0.55:
                k = j + int(6 * noise(j, i, 82))
                seg = [(x, y + off) for x, y in river[k:k + 2 + int(4 * noise(j, i, 83))]]
                if len(seg) > 1:
                    put(px, mask(lambda d: d.line(seg, fill=1)) & (flow < bank - 4), "#789490" if i % 2 else "#445b5c")
    # 섬: 여의도, 밤섬, 선유도
    for cx, cy, rx, ry, t, big in ((85, 101, 15, 5.2, 0.12, True), (96, 92.5, 6, 1.7, -0.1, False), (50, 80, 6, 2.2, 0.5, False), (160, 78, 5, 1.6, 0.2, False)):
        dx, dy = xx - cx * S, yy - cy * S
        u, v = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)
        q = np.hypot(u / (rx * S), v / (ry * S)) + (blotch(xx, yy, 8, 91) - 0.5) * 0.25
        put(px, q < 1.0, SHORE)
        put(px, q < 0.9, "#a89770" if big else WOOD)
        if big:
            cu, cv = np.floor(u / 8 + 50), np.floor(v / 6 + 50.5)
            blk = (q < 0.76) & (np.mod(u, 8) > 1.5) & (np.mod(v + 3, 6) > 1.4)
            put(px, blk, BLOCK)
            put(px, blk & (noise(cu, cv, 92) > 0.6), BLOCK2)
        else:
            put(px, (q < 0.8) & (noise(xx, yy, 93) > 0.72), WOOD3)
    rails(px, [(-6, 126), (30, 104), (60, 112), (96, 112), (118, 116), (150, 100), (174, 104), (216, 92)], "#7d3f34", 1)
    rails(px, [(66, 40), (104, 40), (136, 36), (150, 46), (140, 58), (134, 84), (128, 102), (118, 116), (96, 134), (70, 150), (40, 182)], "#4d6b45", 2)
    rails(px, [(128, -6), (146, 18), (178, 34), (190, 60), (216, 68)], "#3f566e", 3)
    bridge(px, (17, 54), (16, 89))
    bridge(px, (67, 76), (61, 110))
    bridge(px, (127.2, 105), (121.4, 66))
    bridge(px, (150, 59), (155, 94), (0.36, 0.6))
    bridge(px, (190, 60), (186, 96))
    # 여백과 좌표 눈금
    m = 7
    out = (xx < m) | (yy < m) | (xx >= W - m) | (yy >= H - m)
    put(px, out, "#a3926d")
    put(px, (np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) == m), "#3f3526")
    band = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    put(px, (band >= m - 3) & (band < m) & (np.where((xx < m) | (xx >= W - m), yy, xx) // 16 % 2 == 0), "#4c412f")
    # 나침반과 축척
    cx, cy = 246, 322
    r = np.hypot(xx - cx, yy - cy)
    put(px, r < 15, "#a89770")
    put(px, np.abs(r - 13.5) < 0.8, "#3f3526")
    a, b = np.abs(xx - cx), np.abs(yy - cy)
    star = (a / 3.4 + b / 12 < 1) | (a / 12 + b / 3.4 < 1)
    put(px, star, "#3f3526")
    put(px, star & (((yy < cy) & (a / 3.4 + b / 12 < 0.8) & (xx < cx))), "#8e2a24")
    for i in range(4):
        px[334:338, 268 + i * 12:280 + i * 12] = rgb("#33291d" if i % 2 == 0 else "#c9ba8e")
    px[338, 268:316] = rgb("#33291d")
    # 살아남은 사람이 남긴 표시
    cross(px, 78, 33, 7, 1)
    cross(px, 153, 76, 8, 2)
    cross(px, 48, 122, 6, 3)
    cross(px, 196, 88, 6, 4)
    cross(px, 206, 20, 5, 5)
    closed(px, 17, 57, 1.5)
    closed(px, 92, 152, 0.3)
    closed(px, 146, 26, 0.9)
    closed(px, 108, 54, 0.2)
    loop = [(178 * S + math.cos(k / 24 * math.tau) * (17 + k * 0.08), 24 * S + math.sin(k / 24 * math.tau) * (15 + k * 0.1)) for k in range(-5, 24)]
    pen(px, loop, "#8e1a1c", 1.3, 9)
    # 바랜 자국과 물 얼룩
    px *= (0.9 + 0.17 * np.round(blotch(xx, yy, 70, 3) * 4) / 4)[..., None]
    for cx, cy, r, sd in ((262, 60, 46, 11), (96, 262, 40, 12), (380, 180, 34, 13)):
        q = np.hypot(xx - cx, yy - cy) / r + (blotch(xx, yy, 14, sd) - 0.5) * 0.5
        px[q < 1] *= 0.93
        px[np.abs(q - 1) < 0.022] *= 0.74
    # 접힌 자국: 한쪽은 닳아 희고 한쪽은 그늘진다
    folds = [(1, 0.012, 106), (1, -0.01, 210), (1, 0.008, 320), (0.01, 1, 120), (-0.012, 1, 234)]
    vs = [a * xx + b * yy - c + 1.4 * (blotch(xx, yy, 7, 14) - 0.5) for a, b, c in folds]
    for i, v in enumerate(vs):
        px[(v > -13) & (v < 0)] *= 0.95
        px[(v > -5) & (v < 0)] *= 0.93
        px[(v >= 0) & (v < 4)] *= 1.07
        px[np.abs(v) < 0.7] *= 0.6
        put(px, (np.abs(v - 1) < 0.8) & (blotch(xx, yy, 9, 15 + i) > 0.62), "#c6b891")
    holes = np.zeros((H, W), bool)
    for v in vs[:3]:
        for u in vs[3:]:
            q = np.hypot(u, v) + 5 * (blotch(xx, yy, 4, 18) - 0.5)
            put(px, q < 5.5, "#c6b891", 0.7)
            holes |= q < 1.2
            put(px, (q >= 1.2) & (q < 2.4), "#5a4c36")
    for n in range(20):  # 잔주름
        x, y, t, l = noise(n, 5, 2) * W, noise(n, 6, 2) * H, noise(n, 7, 2) * math.tau, 24 + noise(n, 8, 2) * 50
        pts = [(x + math.cos(t) * k + 3 * math.sin(k * 0.13 + n), y + math.sin(t) * k + 3 * math.cos(k * 0.1)) for k in range(0, int(l), 4)]
        px[mask(lambda d: d.line(pts, fill=1))] *= 0.8
        px[mask(lambda d: d.line([(a, b + 1) for a, b in pts], fill=1))] *= 1.1
    # 핏자국: 튄 방울과 흘러내린 줄
    blood = np.zeros((H, W), bool)
    for cx, cy, r, sd in ((268, 292, 17, 4), (30, 238, 13, 9), (404, 40, 13, 6)):
        ang = np.arctan2(yy - cy, xx - cx)
        blood |= np.hypot(xx - cx, yy - cy) < r * (0.62 + 0.55 * noise(np.floor((ang + math.pi) * 3.2), sd, 7) * blotch(xx, yy, 6, sd))
        for k in range(16):
            t, l = noise(k, sd, 1) * math.tau, r * (1.0 + 1.5 * noise(k, sd, 2))
            blood |= np.hypot(xx - cx - math.cos(t) * l, yy - cy - math.sin(t) * l) < 0.8 + 2.2 * noise(k, sd, 3) ** 2
    rim = blood & ~(np.roll(blood, 1, 0) & np.roll(blood, -1, 0) & np.roll(blood, 1, 1) & np.roll(blood, -1, 1))
    put(px, blood, "#6a1418", 0.78)
    put(px, rim, "#43090f", 0.8)
    # 찢긴 가장자리: 안쪽 종이 결이 희게 드러난다
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    along = np.where(np.minimum(xx, W - 1 - xx) < np.minimum(yy, H - 1 - yy), yy, xx)
    rag = 0.6 + 3.0 * blotch(along, along * 0, 9, 12) ** 2 + 1.6 * noise(along // 2, 0, 13)
    for cx, cy, r in ((W, 0, 20), (150, H, 13), (0, 196, 9), (330, 0, 8), (W, 206, 10)):
        q = np.hypot(xx - cx, yy - cy) + 5 * (blotch(xx, yy, 5, 19) - 0.5)
        rag = np.maximum(rag, np.where(q < r, 99, np.where(q < r + 2.4, edge - 1, 0)))
    px[edge < 26] *= 0.95
    px[edge < 12] *= 0.93
    put(px, edge < rag + 1.8, "#c9bb94")
    gone = (edge < rag) | holes
    img = np.dstack([np.clip(px, 0, 255).astype(np.uint8), np.where(gone, 0, 255).astype(np.uint8)])
    return Image.fromarray(img, "RGBA")


if __name__ == "__main__":
    im = paper()
    im.resize((W * BIG, H * BIG), 0).save(ART / "pause_map.png", optimize=True)
