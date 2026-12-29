"""조준경 그림. python3 tools/gen_sight.py [모양] -> art/sight.png. 게임은 녹슨 쇠(iron)를 쓴다
가로 한 줄이 총 종류 하나, 칸은 벌어진 정도(0~6). 한 점이 화면의 반 칸이다."""
import math, sys, random
from PIL import Image
KINDS = ["cross", "corners", "arrow", "ring", "chevron", "cone", "scope", "fork", "heavy", "blast", "diamond", "melee"]
STEPS = 7
N = 53  # 한 칸의 점 수(홀수라야 가운데가 한 점)
H = N // 2
DOT = __name__ != "__main__"  # 가운데 점은 게임이 색을 바꿔 가며 직접 찍는다


def arc(r, a, b, out=None):
    return ("arc", r, a, b, out)


def seg(x0, y0, x1, y1, out=(0, 0)):
    return ("seg", x0, y0, x1, y1, out)


def around(n, f, turn=0.0):
    out = []
    for i in range(n):
        a = turn + i * math.tau / n
        out += f(math.cos(a), math.sin(a))
    return out


def shapes(kind):
    """단위는 화면의 한 칸. (굵은 획, 가는 획)"""
    q = math.pi / 2
    tick = lambda a, b: (lambda c, s: [seg(c * a, s * a, c * b, s * b, (c, s))])
    if kind == "cross":
        return around(4, tick(3.5, 7)), []
    if kind == "corners":
        out = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                out += [seg(sx * 6, sy * 6, sx * 3, sy * 6, (sx, sy)), seg(sx * 6, sy * 6, sx * 6, sy * 3, (sx, sy))]
        return out, []
    if kind == "arrow":
        return [seg(-3, -3, 0, 0), seg(3, -3, 0, 0)], [seg(-3, 4, 3, 4, (0, 0.8)), seg(-2, 6, 2, 6, (0, 1)), seg(-1, 8, 1, 8, (0, 1.2))]
    if kind == "ring":
        return [arc(7, i * q + 0.3, (i + 1) * q - 0.3) for i in range(4)], []
    if kind == "chevron":
        return [seg(-3, 3, 0, 0), seg(3, 3, 0, 0), seg(5, 0, 8, 0, (1, 0)), seg(-5, 0, -8, 0, (-1, 0)), seg(0, -5, 0, -8, (0, -1))], []
    if kind == "cone":
        return [arc(7, s - 0.8, s + 0.8) for s in (0, math.pi)], [arc(4, s - 0.5, s + 0.5) for s in (0, math.pi)]
    if kind == "scope":
        return around(4, tick(6.5, 8.5)), around(4, tick(2, 6)) + around(4, lambda c, s: [seg(c * 4 - s, s * 4 + c, c * 4 + s, s * 4 - c, (c, s))])
    if kind == "fork":
        def f(c, s):
            p = lambda r, k: (c * r - s * k, s * r + c * k)
            a, b, d, e = p(3, 0), p(5, 1.4), p(6, -1.2), p(9, 0)
            return [seg(*a, *b, (c, s)), seg(*b, *d, (c, s)), seg(*d, *e, (c, s))]
        return around(3, f, -q), []
    if kind == "heavy":
        out = []
        for s in (-1, 1):
            out += [seg(s * 7, -5, s * 7, 5, (s, 0)), seg(s * 8, -5, s * 8, 5, (s, 0)), seg(s * 7, -5, s * 4, -5, (s, 0)), seg(s * 7, 5, s * 4, 5, (s, 0))]
        return out, []
    if kind == "blast":
        return [arc(8, i * math.pi / 3 + 0.2, (i + 1) * math.pi / 3 - 0.2) for i in range(6)] + around(3, tick(3, 5), q), []
    if kind == "diamond":
        out = []
        for i in range(4):
            a, b = (math.cos(i * q) * 7, math.sin(i * q) * 7), (math.cos(i * q + q) * 7, math.sin(i * q + q) * 7)
            m = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append(seg(*m(0.2), *m(0.8), ((a[0] + b[0]) / 7, (a[1] + b[1]) / 7)))
        return out, []
    return [], [arc(4, s - 0.6, s + 0.6) for s in (0, math.pi)]


def far(px, py, s, e):
    """점에서 획까지의 거리"""
    if s[0] == "arc":
        r, a, b = s[1] + e, s[2], s[3]
        t = math.atan2(py, px)
        while t < a - 1e-9:
            t += math.tau
        if t <= b + 1e-9:
            return abs(math.hypot(px, py) - r)
        return min(math.hypot(px - r * math.cos(k), py - r * math.sin(k)) for k in (a, b))
    x0, y0, x1, y1, o = s[1:]
    x0 += o[0] * e; x1 += o[0] * e; y0 += o[1] * e; y1 += o[1] * e
    dx, dy = x1 - x0, y1 - y0
    k = max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / max(1e-9, dx * dx + dy * dy)))
    return math.hypot(px - x0 - dx * k, py - y0 - dy * k)


def cell(kind, step, look):
    im = Image.new("RGBA", (N, N))
    put = im.load()
    big, thin = shapes(kind)
    e = step * 0.5
    rnd = random.Random(KINDS.index(kind) * 7 + 3)
    grain = {(x, y): rnd.random() for x in range(N) for y in range(N)}
    on = {}
    coarse = look == "bone"
    for y in range(N):
        for x in range(N):
            px, py = (x - H) / 2, (y - H) / 2
            if coarse:  # 한 칸짜리 큰 점
                px, py = math.floor(px + 0.5), math.floor(py + 0.5)
                if abs(x - H + 0.5) // 1 > H - 1:
                    continue
            wide, slim = {"bone": (0.52, 0.52), "iron": (0.8, 0.3), "spray": (0.85, 0.45)}[look]
            a = min([far(px, py, s, e) for s in big], default=9)
            b = min([far(px, py, s, e) for s in thin], default=9)
            if a < wide:
                on[x, y] = "big"
            elif b < slim:
                on[x, y] = "thin"
            if DOT and kind not in ("arrow", "chevron") and (max(abs(px), abs(py)) < (0.3 if coarse else 0.6)):
                on[x, y] = "dot"
    if look == "spray":  # 스텐실로 뿌린 페인트: 가장자리가 헐고 군데군데 벗겨졌다
        on = {p: v for p, v in on.items() if v == "dot" or grain[p] > (0.3 if any((p[0] + i, p[1] + j) not in on for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) else 0.08)}
    for (x, y), v in on.items():
        if look == "bone":
            c = {"big": (226, 216, 190), "thin": (160, 152, 136), "dot": (226, 216, 190)}[v]
            if v == "big" and ((x + 1) // 2 * 7 + (y + 1) // 2 * 3) % 5 == 0:
                c = (190, 178, 152)
        elif look == "iron":
            up, down = (x, y - 1) not in on, (x, y + 1) not in on
            c = (222, 226, 220) if up else (92, 100, 108) if down else (158, 166, 168)
            if v == "thin":
                c = (150, 156, 156)
            if v == "big" and grain[x, y] > 0.86:
                c = (142, 84, 52)  # 녹
            if v == "dot":
                c = (232, 74, 52)
        else:
            c = (214, 74, 52) if grain[x, y] > 0.35 else (176, 48, 40)
            if v == "dot":
                c = (240, 226, 200)
        put[x, y] = (*c, 255)
    ink = (14, 13, 18, 235 if look != "spray" else 190)
    reach = 1
    for x, y in on:
        for i in range(-reach, reach + 1):
            for j in range(-reach, reach + 1):
                at = (x + i, y + j)
                if at not in on and 0 <= at[0] < N and 0 <= at[1] < N and (look != "bone" or i * j == 0 or True):
                    put[at] = ink
    return im


def sheet(look):
    out = Image.new("RGBA", (N * STEPS, N * len(KINDS)))
    for r, k in enumerate(KINDS):
        for s in range(STEPS):
            out.paste(cell(k, s, look), (s * N, r * N))
    return out


if __name__ == "__main__":
    sheet(sys.argv[1] if len(sys.argv) > 1 else "iron").resize((N * STEPS * 4, N * len(KINDS) * 4), 0).save("art/sight.png")
