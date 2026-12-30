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


ARROW = 27  # 오늬에서 촉 끝까지


def arrow(turn):
    """turn: 날아가며 도는 깃이 넓게 보이는가"""
    im = Image.new("RGBA", (40, 15))
    p = im.load()
    x1, y = 36, 7
    x0 = x1 - ARROW + 1
    for x in range(x0, x1 - 5):
        p[x, y] = hexa("b88850" if (x // 5) % 2 else "a87844")
    for x in range(x1 - 8, x1 - 5):
        p[x, y] = hexa("e4e0d0" if x % 2 else "8a8478")  # 촉을 묶은 실
    for x, tall in ((x1, 0), (x1 - 1, 0), (x1 - 2, 1), (x1 - 3, 1), (x1 - 4, 2), (x1 - 5, 2)):  # 강철 촉
        for j in range(-tall, tall + 1):
            p[x, y + j] = hexa("f4f8ff" if j < 0 else "b8c0d0" if j == 0 else "747e94")
    p[x1 - 5, y] = hexa("4a5266")
    for x in range(x0 + 1, x0 + 7):  # 깃
        up = 2 if x < x0 + 6 else 1
        if turn:
            up -= 1
        for j in range(1, up + 1):
            p[x - (j - 1), y - j] = hexa("e85a48" if x % 3 else "ffb0a0")
            p[x - (j - 1), y + j] = hexa("a83028" if x % 3 else "d86a58")
    p[x0, y] = hexa("f0e8d8")
    return outline(im)


def bomb_arrow(turn):
    """촉 대신 굵은 탄두를 끼운 화살"""
    im = arrow(turn)
    p = im.load()
    x1, y = 36, 7
    for x in range(x1 - 13, 40):
        for yy in range(15):
            p[x, yy] = (0, 0, 0, 0)
    out = Image.new("RGBA", im.size)
    q = out.load()
    for x in range(x1 - 12, x1 + 1):
        left = x1 - x
        half = 0 if left == 0 else 1 if left < 2 else 2 if left < 4 else 3 if left < 11 else 1
        for j in range(-half, half + 1):
            c = "dfe6ee" if j == -half and half > 1 else "a4aebc" if j < 0 else "7e8898" if j < half - 1 else "4e5668"
            if left in (7, 8):  # 색 띠
                c = "ff6a50" if j < 0 else "c8301c" if j < 2 else "84201a"
            elif left == 4:
                c = "4e5668" if j else "646e80"
            elif left < 2:
                c = "f0c860" if j <= 0 else "b08030"
            q[x, y + j] = hexa(c)
    out = outline(out)
    im.alpha_composite(out)
    return im


CAM = ((-6.5, 16.5), (-9.5, 14.0))  # 도르래의 한가운데: 풀렸을 때, 다 당겼을 때


def compound(k):
    """도르래 활. 곧은 쇠 몸통에 짧은 활대와 도르래가 달렸다"""
    im = Image.new("RGBA", (W, H))
    p = im.load()

    def dot(x, y, c):
        x, y = math.floor(x), math.floor(y)
        if 0 <= x < W and 0 <= y < H:
            p[x, y] = hexa(c)
    cx, cy = (CAM[0][i] + (CAM[1][i] - CAM[0][i]) * k for i in (0, 1))
    for s in (-1, 1):
        for i in range(40):  # 두 겹의 활대
            t = i / 39
            x, y = 0.5 + (cx - 0.5) * t ** 1.25, 9 + (cy - 9) * t
            for n in range(-1, 2):
                dot(GX + 0.5 + x + n, GY + 0.5 + y * s, ("3a4048", "2a2e36", "7c8692")[n + 1])
        for i in range(-3, 4):  # 도르래
            for j in range(-3, 4):
                d = math.hypot(i, j)
                if d <= 3.2:
                    dot(GX + 0.5 + cx + i, GY + 0.5 + cy * s + j, "c8d0dc" if 2.2 < d and j < 1 else "6c7686" if d > 2.2 else "c8301c" if d < 1 else "2a2e36")
        for y in range(3, 11):  # 몸통: 가운데가 뚫린 쇠
            bow_out = 2 if 4 < y < 9 else 1
            for n in range(-1, 3):
                x = n + bow_out - 1
                c = "55603c" if n < 1 else "7e8c58" if n < 2 else "9cab70"
                if n in (0, 1) and y in (5, 6, 7):
                    c = "20241a"
                dot(GX + 0.5 + x, GY + 0.5 + y * s, c)
    for y in range(-3, 4):  # 고무 손잡이
        for n in range(4):
            dot(GX - 1.5 + n, GY + 0.5 + y, "14161c" if (y + n) % 3 == 0 else "343a44" if n < 3 else "5a6270")
    for y in range(-9, -6):  # 조준기
        dot(GX + 4.5, GY + 0.5 + y, "c8301c" if y == -8 else "2a2e36")
        dot(GX + 5.5, GY + 0.5 + y, "2a2e36")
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
