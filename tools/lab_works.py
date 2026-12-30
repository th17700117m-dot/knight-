"""실험실에서 아직 돌아가는 기계: 배기 팬, 자동 수술대, 격리실 문살을 쥔 손가락.

art/lab_works.png 에 칸으로 굽고 scripts/backdrop.gd 가 움직인다.
0줄: 굴뚝 안(한 칸), 날개 60칸(6도씩) 108x108.  108줄: 수술대 20칸 124x70.  178줄: 팔 10칸 96x96, 손가락 4칸 28x14."""
import math

import numpy as np
from PIL import Image

from flat import Ink, ring, tube
from giants import Plate, lerp, polar
from pixel import ART, blotch, rgb
from scene_city import blob
from scene_kit import Room
from scene_city import grid

D = 108
R = 52.0
WEB = 5


def shaft():
    """지상까지 뚫린 굴뚝. 깊은 곳만 바깥빛이 희미하다"""
    xx, yy = grid(D, D)
    out = np.zeros((D, D, 3))
    tones = [rgb(c) for c in ("#090b0d", "#12171a", "#1f282a", "#33403f", "#55655c", "#87957e", "#bcc49c")]
    for k in range(9, -1, -1):  # 바깥 고리부터 안쪽으로 겹친다
        q = R * 0.36 + (R + 2 - R * 0.36) * (k / 9) ** 1.25
        cx, cy = D / 2 + (9 - k) * 0.5, D / 2 - (9 - k) * 0.7
        d = np.hypot(xx - cx, yy - cy)
        a = np.arctan2(yy - cy, xx - cx)
        v = 5.6 - k * 0.56 + 0.6 * np.sin(a * 1.0 + 1.2) + 1.1 * (blotch(xx + k * 9, yy, 7, k + 2) - 0.5)
        v = np.where(np.mod(a * 6 / math.pi + k * 0.5, 1) < 0.07, v - 1.0, v)  # 이음매
        v = np.where(d > q - 1.3, v - 1.6, v)
        v = v + ((xx.astype(int) + yy.astype(int)) % 2) * 0.3
        col = np.array(tones, float)[np.clip(v, 0, 5).astype(int)]
        out = np.where((d <= q)[..., None], col, out)
    d = np.hypot(xx - D / 2 - 4.5, yy - D / 2 + 6.3)
    lit = np.clip(6.7 - d * 0.1 + ((xx.astype(int) + yy.astype(int)) % 2) * 0.35, 0, 6).astype(int)
    out = np.where((d < R * 0.34)[..., None], np.array(tones, float)[lit], out)
    al = np.where(np.hypot(xx - D / 2, yy - D / 2) <= R + 1, 255, 0)
    return Image.fromarray(np.dstack([out, al]).astype(np.uint8), "RGBA")


def blades(n):
    """날개 다섯. 뒤에서 빛을 받아 어둡고, 앞선 모서리만 빛난다. 둘에는 갈려 나간 것이 묻어 있다"""
    xx, yy = grid(D, D)
    x, y = xx - D / 2, yy - D / 2
    r = np.hypot(x, y)
    th = n / 60 * math.tau
    a = np.arctan2(y, x) - th - 0.55 * (r / R) ** 1.3
    web = math.tau / WEB
    no = np.mod(np.floor(a / web), WEB).astype(int)
    u = np.mod(a, web) / web  # 0: 앞선 모서리
    wide = 0.62 - 0.1 * np.cos(r / R * 3)
    notch = (no == 2) & (r > R * 0.72) & (u > wide - 0.2 - 0.05 * np.sin(r * 1.7))  # 부러진 끝
    on = (r < R - 2.5) & (r > 9) & (u < wide) & ~notch
    ca, sa = math.cos(th), math.sin(th)
    px, py = x * ca + y * sa, -x * sa + y * ca  # 날개와 같이 도는 자리
    rust = blotch(px + 200, py + 200, 7, 4)
    v = 1.5 + 1.5 * (1 - u / wide) + 0.9 * (rust - 0.5)
    v = np.where(u * r * web < 1.7, 4.2, v)
    v = np.where((wide - u) * r * web < 1.4, 0.4, v)
    steel = np.array([rgb(c) for c in ("#0f1214", "#1d2325", "#2f3837", "#465250", "#9caa98")], float)
    brown = np.array([rgb(c) for c in ("#140d0b", "#2a1912", "#472a1b", "#6a4025", "#b08658")], float)
    red = np.array([rgb(c) for c in ("#17060a", "#320a10", "#561219", "#7e1c20", "#b0483c")], float)
    v = np.clip(v, 0, 4).astype(int)
    col = np.where((rust > 0.6)[..., None], brown[v], steel[v])
    gore = blotch(px + 90, py + 300, 6, 9) + (r / R - 0.6) * 0.8
    col = np.where((((no == 0) | (no == 3)) & (gore > 0.62))[..., None], red[v], col)
    hub = r < 13
    hv = np.clip(2.6 - (x + y) * 0.14 + 0.5 * (r < 6), 0, 4)
    hv = np.where(r > 11.6, 0.6, hv)
    col = np.where(hub[..., None], steel[hv.astype(int)], col)
    for k in range(5):  # 볼트
        t = th + k * web
        q = np.hypot(x - math.cos(t) * 8.6, y - math.sin(t) * 8.6)
        col = np.where((q < 1.6)[..., None], steel[0], col)
        q = np.hypot(x - math.cos(t) * 8.6 + 0.6, y - math.sin(t) * 8.6 + 0.6)
        col = np.where((q < 0.8)[..., None], steel[4], col)
    return Image.fromarray(np.dstack([col, np.where(on | hub, 255, 0)]).astype(np.uint8), "RGBA")


FLESH = Ink("#1a1214", "#4e3b38", "#7c6455", "#a88f74")
BARE = Ink("#1c080c", "#551a1e", "#86302c", "#b8584a")
NAIL = Ink("#171210", "#4a3c30", "#7c6a50", "#b0a080")


def groping(k):
    """날개 틈으로 비집고 나온 팔. 뿌리는 (24, 24), 앞은 오른쪽 아래"""
    c = Plate(96, 96, 24, 24)
    #      팔꿈치 각, 길이, 손목 각, 길이, 손가락 굽힘
    e, m, w, n, g = [(0.8, 6, 0.8, 4, 0.9), (0.8, 13, 0.7, 9, 0.6), (0.95, 20, 0.45, 18, 0.2), (1.0, 25, 0.35, 26, 0.0), (1.12, 25, 0.95, 25, 0.35),
                     (1.05, 25, 1.35, 24, 0.1), (0.9, 25, 0.1, 25, 0.5), (0.85, 25, -0.15, 24, 1.3), (0.86, 24, -0.1, 24, 1.5), (0.9, 22, 0.6, 20, -0.3)][k]
    a = (0.0, 0.0)
    b = polar(a, e, m)
    h = polar(b, w, n)
    for q in range(4):  # 손가락 넷과 부러진 손톱
        t = w + 0.52 - q * 0.33
        long = (6.6, 8.0, 7.6, 6.0)[q]
        p0 = polar(polar(h, w, 4), w + math.pi / 2, 3.0 - q * 2.0)
        p1 = polar(p0, t - g * 0.25, long * 0.7)
        p2 = polar(p1, t - g * 1.1, long * 0.62)
        p3 = polar(p2, t - g * 1.7, 2.6)
        c.part(tube([p2, p3], [1.3, 0.5], 3), NAIL)
        c.part(tube([p0, p1, p2], [2.0, 1.8, 1.4], 4, True), FLESH)
    p0 = polar(h, w - 1.3, 2.6)
    c.part(tube([p0, polar(p0, w - 0.9 - g * 0.2, 5), polar(polar(p0, w - 0.9 - g * 0.2, 5), w - 0.3 - g, 4)], [2.1, 1.8, 1.0], 4, True), FLESH)
    t = c.part(tube([a, lerp(a, b, 0.6), b, lerp(b, h, 0.35), lerp(b, h, 0.8), h, polar(h, w, 5)], [5.6, 5.0, 4.4, 4.6, 3.2, 3.6, 4.0], 7, True), FLESH, forms=[(*b, 4, 2)])
    c.part(tube([lerp(b, h, 0.1), lerp(b, h, 0.45), lerp(b, h, 0.7)], [0.8, 2.4, 0.6], 5), BARE)  # 날에 벗겨진 살
    c.crease([polar(b, e + 1.57, 4), polar(b, w, 1), polar(b, w - 1.57, 3)], t, 1.4)
    c.wound(*lerp(a, b, 0.55), 3.2, t, 1.2, 4, k, True)
    return c.image("#0a090c")


def fingers(k):
    """문살을 감아쥔 손가락. 0 닿는다, 1 쥔다, 2 힘을 준다, 3 미끄러진다"""
    s = Room(28, 14, 0, 0, 3)
    for h, x in enumerate((2, 15)):
        for q in range(4):
            a, y = x + q * 3, 4 - (q in (1, 2)) + h
            n = (3, 6, 7, 4)[k] + (q in (1, 2))
            y += (0, 0, 0, 5)[k]
            s.rect(a - 1, y - 1, 4, n + 2, "#07080a")
            s.rect(a, y, 2, n, "#8a7a6c" if k != 2 else "#a8998a")
            s.rect(a, y, 1, n, "#b8a894")
            s.rect(a, y + n - 2, 2, 2, "#5a3a30")
            if k:
                s.rect(a, y + 2, 2, 1, "#6a5a50")
        if k == 3:
            for q in range(4):
                s.rect(x + q * 3, 1 + h, 1, 5, "#5c1c20")
    return s.im


TOOL = [(20, 88, 14, 0), (20, 88, 14, 0), (22, 80, 18, 0), (25, 72, 23, 0), (28, 67, 28, 0), (28, 66, 32, 0)] + [(28, 66 - k * 1.7, 33 + (k % 2), 1) for k in range(9)] + [(27, 50, 29, 0), (24, 56, 24, 0), (22, 68, 19, 0), (20, 80, 15, 0), (20, 86, 14, 0)]


def surgery(n):
    """자동 수술대. 아무도 없는데 톱 팔이 묶인 것을 계속 가른다"""
    w, h = 124, 70
    xx, yy = grid(w, h)
    beam = np.abs(xx - 60) / (13 + yy * 0.62)
    v = np.clip(1.05 - beam, 0, 1) * np.clip(1.15 - yy / 90, 0, 1) * (yy > 6) + 0.16 * np.clip(1 - np.hypot(xx - 60, yy - 40) / 80, 0, 1)
    v = np.floor(np.clip(v, 0, 1) * 8 + ((xx + yy) % 2) * 0.5) / 8.5
    a = np.array(rgb("#070b12"), float) + (np.array(rgb("#5a8098"), float) - np.array(rgb("#070b12"), float)) * v[..., None]
    s = Room(w, h, 0, 0, 5)
    s.im.paste(Image.fromarray(a.astype(np.uint8)).convert("RGBA"))
    for q in range(0, 124, 20):  # 타일 줄
        s.rect(q, 8, 1, 46, (4, 8, 14, 70))
    for q in range(16, 54, 12):
        s.rect(0, q, w, 1, (4, 8, 14, 70))
    # 표본 병이 줄지어 선 선반
    for y in (18, 34):
        s.rect(3, y + 9, 24, 1, "#34526a")
        s.rect(3, y + 10, 24, 1, "#0a121c")
        for q in range(4):
            s.rect(4 + q * 6, y + 2, 4, 7, "#1c4450")
            s.rect(4 + q * 6, y + 2, 1, 7, "#4a8894")
            s.rect(5 + q * 6, y + 5, 2, 3, "#8c6a5c" if (q + y) % 3 else "#6c2c30")
            s.rect(4 + q * 6, y + 1, 4, 1, "#7c8c94")
    # 천장 레일과 등
    s.rect(0, 0, w, 3, "#202a34")
    s.rect(0, 3, w, 1, "#4c6070")
    for q in range(4, w, 9):
        s.rect(q, 1, 2, 1, "#5c7080")
    s.poly([(46, 4), (74, 4), (79, 9), (41, 9)], "#3a4854")
    s.rect(42, 9, 37, 1, "#e8fbff")
    s.rect(46, 10, 29, 1, "#b4e0ee")
    carriage, tx, ty, cut = TOOL[n]
    jolt = (1 if n % 2 else 0) if cut else 0
    # 수술대
    s.rect(28, 49, 70, 3, "#7c909c")
    s.rect(28, 49, 70, 1, "#c4d8e0")
    s.rect(28, 52, 70, 1, "#24303a")
    s.poly([(54, 53), (70, 53), (74, 70), (50, 70)], "#2c3842")
    s.rect(54, 53, 2, 17, "#506470")
    # 묶인 것: 머리, 부푼 가슴, 배, 다리. 갈리는 동안 등이 들린다
    up = -jolt
    s.poly(blob(s.r, 35, 45 + up, 5, 5, 12), "#0b0c10")
    s.poly(blob(s.r, 35, 45 + up, 4, 4, 12), "#6c7a70")
    s.rect(33, 42 + up, 3, 1, "#a4b0a0")
    s.rect(36, 46 + up, 2, 1, "#14080a")
    s.poly([(39, 49), (40, 43 + up), (46, 39 + up * 2), (58, 38 + up * 2), (66, 42 + up), (76, 44), (94, 45), (97, 49)], "#0b0c10")
    s.poly([(40, 49), (41, 44 + up), (47, 40 + up * 2), (58, 39 + up * 2), (66, 43 + up), (76, 45), (93, 46), (96, 49)], "#65736a")
    s.poly([(44, 42 + up), (47, 40 + up * 2), (58, 39 + up * 2), (62, 41 + up), (52, 42 + up)], "#9caa98")
    s.poly([(41, 49), (96, 49), (90, 47), (44, 47)], "#3a4644")
    # 열린 가슴과 벌린 갈비
    end = 66 if n < 6 else tx if cut else 50
    s.poly([(end - 1, 41 + up), (64, 41 + up), (62, 45 + up), (end + 1, 45 + up)] if end < 63 else [(63, 41), (65, 41), (65, 44), (63, 44)], "#3a0a10")
    for q in range(int(end) + 1, 63, 3):
        s.line(q, 43 + up, q - 2, 36 + up, "#d8ccac")
        s.rect(q, 42 + up, 1, 2, "#a02a2c")
    for q in (44, 70, 86):  # 묶은 끈
        s.rect(q, 39 if q == 44 else 43, 2, 11, "#2c2018")
        s.rect(q, 45, 2, 1, "#a89868")
    s.line(56, 50, 52 + jolt * 2, 58, "#65736a", 2)  # 늘어진 팔
    s.line(52 + jolt * 2, 58, 54 + jolt * 3, 65, "#65736a", 2)
    s.rect(53 + jolt * 3, 64, 3, 2, "#8c9a88")
    for q, m in ((60, 14), (63, 9), (48, 5)):
        s.rect(q, 50, 1, m, "#6c1820")
    s.poly(blob(s.r, 60, 68, 15, 2, 12), "#32101a")
    # 톱 팔: 레일의 대차, 두 마디, 원반 톱
    def bar(p, q, t):
        s.line(*p, *q, "#0a0d12", t + 2)
        s.line(*p, *q, "#8c9498", t)
        s.line(p[0], p[1] - 1, q[0], q[1] - 1, "#d0dadc", 1)
    cx = carriage + 66
    s.rect(cx - 7, 2, 14, 7, "#0a0d12")
    s.rect(cx - 6, 3, 12, 5, "#a87830")
    s.rect(cx - 6, 3, 12, 1, "#e0b860")
    el = ((cx + tx) / 2 + 12, (8 + ty) / 2 - 3)
    bar((cx, 8), el, 3)
    bar(el, (tx, ty - 1), 2)
    for p in ((cx, 9), el):
        s.oval(*p, 3, 3, "#0a0d12")
        s.oval(*p, 2, 2, "#a87830")
        s.rect(p[0] - 1, p[1] - 1, 1, 1, "#f0d890")
    s.oval(tx, ty + 1, 6, 6, "#0a0d12")
    s.oval(tx, ty + 1, 5, 5, "#b4c0c4")
    for q in range(8):  # 톱니
        t = q / 8 * math.tau + n * 0.5
        s.rect(tx + math.cos(t) * 5.4, ty + 1 + math.sin(t) * 5.4, 1, 1, "#eef6f6")
    s.line(tx - math.cos(n * 1.1) * 3, ty + 1 - math.sin(n * 1.1) * 3, tx + math.cos(n * 1.1) * 3, ty + 1 + math.sin(n * 1.1) * 3, "#5c686c", 1)
    s.oval(tx, ty + 1, 1, 1, "#2a3036")
    s.rect(tx - 2, ty + 3, 3, 2, "#8c1c22")
    if cut:  # 튀는 피와 불꽃
        for k in range(13):
            t = -0.5 - (k * 0.37 + n * 0.71) % 1.9
            q = 4 + (k * 5 + n * 7) % 13
            s.rect(tx + 2 + math.cos(t) * q, ty + 5 + math.sin(t) * q, 1 + k % 2, 1, ("#c83034", "#8c1820", "#ffdca0")[k % 3])
    # 쓰지 않는 둘째 팔이 매달려 있다
    bar((108, 4), (112, 20), 2)
    bar((112, 20), (105, 31), 1)
    s.rect(103, 31, 3, 7, "#b8c8c8")
    s.rect(104, 33, 1, 4, "#a02830")
    s.rect(104, 38, 1, 4, "#e0ecec")
    s.rect(0, 62, w, 8, (5, 8, 13, 150))
    return s.im


def build():
    out = Image.new("RGBA", (D * 61, 274))
    out.paste(shaft(), (0, 0))
    for n in range(60):
        out.paste(blades(n), ((n + 1) * D, 0))
    for n in range(20):
        out.paste(surgery(n), (n * 124, D))
    for k in range(10):
        out.paste(groping(k), (k * 96, D + 70))
    for k in range(4):
        out.paste(fingers(k), (960 + k * 28, D + 70))
    out.save(ART / "lab_works.png")
    return out


if __name__ == "__main__":
    o = build()
    v = Image.new("RGBA", (124 * 10, 108 + 140 + 96), (60, 70, 74, 255))
    for k in range(6):
        v.alpha_composite(o.crop((0, 0, D, D)), (k * 110, 0))
        v.alpha_composite(o.crop(((k + 1) * D, 0, (k + 2) * D, D)), (k * 110, 0))
    for n in range(20):
        v.alpha_composite(o.crop((n * 124, D, n * 124 + 124, D + 70)), (n % 10 * 124, 108 + n // 10 * 70))
    v.alpha_composite(o.crop((0, 178, 1072, 274)), (0, 248))
    v.resize((v.width * 2, v.height * 2), 0).save("/tmp/v.png")
