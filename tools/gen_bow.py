"""활과 화살 그림(art/bow.png). 활대는 당긴 정도마다 한 칸씩, 시위는 게임에서 손까지 선으로 잇는다.

윗줄부터: 활 다섯 칸, 람보 활(도르래 활) 다섯 칸(칸 48x60, 줌통이 (34, 30)), 화살 줄(칸 40x15, 촉 끝이 (37, 7)), 화살통(40x40)."""
import math
from pathlib import Path

from PIL import Image

LINE = (14, 12, 20, 255)
W, H, GX, GY = 48, 60, 34, 30
STEPS = 5


def hexa(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def outline(im):
    out = im.copy()
    a, b = im.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            if a[x, y][3] == 0 and any(0 <= x + i < im.width and 0 <= y + j < im.height and a[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                b[x, y] = LINE
    return out


def curve(k):
    """줌통에서 한쪽 끝까지 활대의 가운데 줄. k: 당긴 정도"""
    tall = 23.0 - 3.5 * k
    deep = 7.0 + 6.5 * k
    pts = []
    for i in range(61):
        t = i / 60
        x = -deep * t ** 1.9
        if t > 0.8:  # 끝이 앞으로 살짝 말린다
            x += (t - 0.8) * 13.0 * (1 - 0.35 * k)
        pts.append((x, tall * t))
    return pts


def tip(k):
    x, y = curve(k)[56]
    return round(x - 1.0, 2), round(y, 2)


def bow(k):
    im = Image.new("RGBA", (W, H))
    p = im.load()
    dark, mid, lite = map(hexa, ("5a3218", "94592c", "cc8a48"))

    def dot(x, y, c):
        x, y = math.floor(x), math.floor(y)
        if 0 <= x < W and 0 <= y < H:
            p[x, y] = c
    pts = curve(k)
    for s in (-1, 1):
        for i, (x, y) in enumerate(pts):
            t = i / 60
            wide = 3 if t < 0.62 else 2
            for n in range(wide):
                c = lite if n == wide - 1 and t < 0.9 else dark if n == 0 else mid
                dot(GX + 0.5 + x - 1.5 + n, GY + 0.5 + y * s, c)
        for t, c in ((0.36, "c8402f"), (0.40, "8a2420"), (0.9, "d8b050"), (0.94, "a07c30")):  # 감은 끈, 황동 끝
            x, y = pts[int(t * 60)]
            for n in range(3 if t < 0.62 else 2):
                dot(GX - 1 + x + n, GY + 0.5 + y * s, hexa(c))
    for y in range(-4, 5):  # 가죽을 감은 줌통
        for n in range(4):
            c = "3a2418" if (y + n) % 3 == 0 else "7c5232" if n < 3 else "a87848"
            dot(GX - 1.5 + n, GY + 0.5 + y, hexa(c))
    return outline(im)


ARROW = 33  # 오늬에서 촉 끝까지. 대가 길고 촉과 깃은 작다


def arrow(turn):
    """turn: 날아가며 도는 깃이 눕는가"""
    im = Image.new("RGBA", (40, 15))
    p = im.load()
    x1, y = 36, 7
    x0 = x1 - ARROW + 1
    for x in range(x0, x1 - 4):
        p[x, y] = hexa("c89658" if (x // 6) % 2 else "a87844")
    for x in (x1 - 6, x1 - 5):
        p[x, y] = hexa("e4e0d0" if x % 2 else "8a8478")  # 촉을 묶은 실
    for x, tall in ((x1, 0), (x1 - 1, 0), (x1 - 2, 1), (x1 - 3, 1), (x1 - 4, 1)):  # 강철 촉
        for j in range(-tall, tall + 1):
            p[x, y + j] = hexa("f4f8ff" if j < 0 else "c8d0de" if j == 0 else "747e94")
    if not turn:
        for x in range(x0 + 1, x0 + 6):  # 깃
            p[x, y - 1] = hexa("e85a48" if x % 3 else "ffb0a0")
            p[x, y + 1] = hexa("a83028" if x % 3 else "d86a58")
    else:
        for x in range(x0 + 1, x0 + 6):
            p[x, y] = hexa("d84a3a" if x % 3 else "ffb0a0")
    p[x0, y] = hexa("f0e8d8")
    return outline(im)


def bomb_arrow(turn):
    """촉 대신 작은 탄두를 끼운 화살"""
    im = arrow(turn)
    p = im.load()
    x1, y = 36, 7
    for x in range(x1 - 8, 40):
        for yy in range(15):
            p[x, yy] = (0, 0, 0, 0)
    out = Image.new("RGBA", im.size)
    q = out.load()
    for x in range(x1 - 8, x1 + 1):
        left = x1 - x
        half = 0 if left < 2 else 1
        for j in range(-half, half + 1):
            c = "e8eef6" if j < 0 else "a4aebc" if j < 1 else "646e80"
            if left == 5:  # 색 띠
                c = "ff7a50" if j < 0 else "d8401c" if j < 1 else "8c241a"
            elif left < 2:
                c = "f0c860"
            q[x, y + j] = hexa(c)
    out = outline(out)
    im.alpha_composite(out)
    return im


CAM = ((-6.0, 23.0), (-10.0, 19.5))  # 도르래의 한가운데: 풀렸을 때, 다 당겼을 때


def compound(k):
    """도르래 활. 가늘고 긴 활대가 두 가닥으로 갈라져 끝의 도르래로 이어진다"""
    im = Image.new("RGBA", (W, H))
    p = im.load()

    def dot(x, y, c):
        x, y = math.floor(x), math.floor(y)
        if 0 <= x < W and 0 <= y < H:
            p[x, y] = hexa(c)
    cx, cy = (CAM[0][i] + (CAM[1][i] - CAM[0][i]) * k for i in (0, 1))
    for s in (-1, 1):
        for i in range(60):  # 활대: 두 도트 폭, 가운데 띠만 붉다
            t = i / 59
            x, y = 2.0 + (cx - 2.0) * t ** 1.6, 10 + (cy - 10) * t
            red = 0.42 < t < 0.52
            dot(GX + 0.5 + x, GY + 0.5 + y * s, "7c2018" if red else "2e343e")
            dot(GX + 1.5 + x, GY + 0.5 + y * s, "d84a34" if red else "8c97a6" if t < 0.9 else "5c6674")
        for i in range(-2, 3):  # 도르래
            for j in range(-2, 3):
                d = math.hypot(i, j)
                if d <= 2.5:
                    dot(GX + 0.5 + cx + i, GY + 0.5 + cy * s + j, "dfe6f0" if d > 1.4 and j < 0 else "8b95a4" if d > 1.4 else "c8301c" if d < 0.5 else "262a32")
        for y in range(3, 12):  # 몸통: 앞으로 살짝 나온 얇은 쇠
            out = 2 if 5 < y < 10 else 1
            dot(GX + 0.5 + out, GY + 0.5 + y * s, "465030")
            dot(GX + 1.5 + out, GY + 0.5 + y * s, "6f7d4c" if y % 3 else "2a3020")
            if y in (3, 4, 10, 11):
                dot(GX + 0.5 + out - 1, GY + 0.5 + y * s, "465030")
        dot(GX + 2.5, GY + 0.5 + 11 * s, "c8d0dc")  # 활대를 조인 나사
    for y in range(-3, 4):  # 고무 손잡이
        for n in range(3):
            dot(GX - 0.5 + n, GY + 0.5 + y, "14161c" if (y + n) % 3 == 0 else "343a44" if n < 2 else "5a6270")
    for x, y, c in ((4.5, -8, "2a2e36"), (5.5, -9, "2a2e36"), (5.5, -8, "ff5038"), (5.5, -7, "2a2e36")):  # 조준기
        dot(GX + x, GY + 0.5 + y, c)
    return outline(im)


def quiver(bomb):
    im = Image.new("RGBA", (40, 40))
    p = im.load()
    for y in range(13, 34):
        for x in range(15, 23):
            if y > 31 and x in (15, 22):
                continue
            c = "6e4a2c" if x < 17 else "8a6038" if x < 21 else "50341e"
            if y in (15, 16, 29):
                c = "c8a050" if y != 16 else "8a6a30"
            p[x, y] = hexa(c)
    for x, top in ((15, 8), (18, 7), (21, 9)):  # 꽂아 둔 화살의 깃. 두 칸 폭이라 사이에 윤곽이 들어간다
        p[x, top] = hexa("c8a878")  # 오늬
        for y in range(top + 1, 13):
            feather = y < top + 4
            p[x, y] = hexa(("d8dc60" if bomb else "e85a48") if feather else "b88850")
            p[x + 1, y] = hexa(("8a9030" if bomb else "a83028") if feather else "7a5630")
    return outline(im)


def main():
    out = Image.new("RGBA", (W * STEPS, H * 2 + 15 + 40))
    for r in range(2):
        for i in range(STEPS):
            out.paste(compound(i / (STEPS - 1)) if r else bow(i / (STEPS - 1)), (i * W, r * H))
    for i, im in enumerate([arrow(False), arrow(True), bomb_arrow(False), bomb_arrow(True)]):
        out.paste(im, (i * 40, H * 2))
    out.paste(quiver(False), (0, H * 2 + 15))
    out.paste(quiver(True), (40, H * 2 + 15))
    out.save(Path(__file__).resolve().parent.parent / "art" / "bow.png")
    print("활 끝", [tip(i / (STEPS - 1)) for i in range(STEPS)], CAM)


if __name__ == "__main__":
    main()
