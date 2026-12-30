"""동료 까마귀와 부엉이. 날개는 어깨, 손목, 깃 끝이 차례로 따라오며 휘고, 칼깃 하나하나가 갈라진다. friends.py 가 부른다."""
import math

from flat import Ink, curve, ring, tube
from monkeys import Small, dim

CROW = ("#06070b", "#171925", "#2b3048", "#56628c")
BLUE = "#39487a"
OWL = ("#1d120c", "#4a3020", "#84603c", "#b58a58")
CREAM, STREAK, AMBER = "#dcb984", "#2a1a12", "#ff9a1e"


def beat(q):
    """0~1 한 번 퍼덕임. 내려치는 것이 올리는 것보다 빠르다"""
    q %= 1.0
    return math.cos((q / 0.42 * 0.5 if q < 0.42 else 0.5 + (q - 0.42) / 0.58 * 0.5) * math.tau)


def feather(c, a, b, wide, ink, col=None, tip=None):
    """깃 하나. a에서 b로 뻗고 끝이 둥글게 좁아진다"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(0.1, math.hypot(dx, dy))
    n = (-dy / d * wide / 2, dx / d * wide / 2)
    m = (a[0] + dx * 0.72, a[1] + dy * 0.72)
    poly = [(a[0] + n[0], a[1] + n[1]), (m[0] + n[0], m[1] + n[1]), b, (m[0] - n[0], m[1] - n[1]), (a[0] - n[0], a[1] - n[1])]
    c.fill(poly, col if col is not None else ink.base)
    c.line([poly[4], poly[3], poly[2]], ink.line)
    if tip:
        c.line([(a[0] + dx * tip[0], a[1] + dy * tip[0]), (a[0] + dx * tip[1], a[1] + dy * tip[1])], tip[2], 1)


def wing(c, coat, q, s, arm, hand, plume, glide=None, bands=None, far=False):
    """q: 퍼덕임의 때, s: 어깨. 손목은 어깨보다, 깃 끝은 손목보다 늦게 따라온다"""
    ink = dim(coat, 0.62) if far else Ink(*coat)
    if glide is None:
        up, lag, late = beat(q), beat(q - 0.09), beat(q - 0.17)
        fold = max(0.0, math.sin((q % 1.0 - 0.42) / 0.58 * math.pi)) if q % 1.0 > 0.42 else 0.0  # 올릴 때는 손목을 접는다
    else:
        up, lag, late, fold = glide, glide * 1.15, glide * 1.3, 0.0
    e1, e2 = up * 1.05 + 0.2, lag * 1.25 + 0.1
    w = (s[0] - 1.0 + 2.6 * fold, s[1] - arm * math.sin(e1))
    t = (w[0] - 3.4 - 4.6 * fold - 3.0 * abs(math.cos(e2)), w[1] - hand * (1 - 0.35 * fold) * math.sin(e2))
    sweep = -0.55 * late  # 깃 끝이 공기에 눌려 반대로 휜다
    # 둘째 깃: 어깨에서 손목까지, 뒤로 뻗는다
    for i in range(6):
        k = i / 5
        a = (s[0] + (w[0] - s[0]) * k, s[1] + (w[1] - s[1]) * k)
        b = (a[0] - plume * (0.78 + 0.1 * k), a[1] + 2.2 - sweep * 4.0 * k)
        feather(c, a, b, 3.4, ink, ink.shade if i % 2 else ink.base, (0.35, 0.7, bands) if bands and not far else None)
    # 첫째 깃: 손목에서 부채처럼 갈라진다
    out = math.atan2(t[1] - w[1], t[0] - w[0])
    back = math.atan2(1.6 - sweep * 4.0, -plume)
    turn = (out - back + math.pi) % math.tau - math.pi
    for i in range(7):
        k = i / 6
        a = (w[0] + (t[0] - w[0]) * 0.35 * k, w[1] + (t[1] - w[1]) * 0.35 * k)
        ang = back + turn * k
        long = plume * 0.88 + (math.hypot(t[0] - w[0], t[1] - w[1]) + 3.0 - plume * 0.88) * k ** 0.8
        long = max(plume * 0.55, long)
        b = (a[0] + math.cos(ang) * long, a[1] + math.sin(ang) * long)
        feather(c, a, b, 2.8, ink, ink.base if i % 2 else ink.shade, (0.45, 0.8, bands) if bands and not far else None)
    # 뼈대를 덮는 짧은 깃
    top = tube([(s[0] + 1.6, s[1] + 0.8), ((s[0] + w[0]) / 2, (s[1] + w[1]) / 2), w, ((w[0] * 2 + t[0]) / 3, (w[1] * 2 + t[1]) / 3)], [(1.4, 3.4), (1.2, 3.6), (1.2, 3.0), 0.8], 5)
    m = c.part(top, ink, 0.0, 1)
    if not far:
        c.line([(s[0], s[1] + 1.8), (w[0], w[1] + 2.0)], ink.light, 1, m)


def feet(c, at, k, col):
    for x in at:
        c.line([(x, 3.6), (x + 0.6, 6.0 * k)], col)
        c.line([(x - 1, 6.0 * k + 1), (x + 2, 6.0 * k + 1)], col)


# 까마귀 -------------------------------------------------------------------------

def crow_head(c, x, y, tilt=0.0, blink=False, coin=False, call=0.0):
    ink = Ink(*CROW)

    def r(u, v):
        return (x + u * math.cos(tilt) - v * math.sin(tilt), y + u * math.sin(tilt) + v * math.cos(tilt))
    grey = Ink("#0b0c11", "#2a2d38", "#4a4f60", "#8a90a4")
    c.part([r(2.4, -1.6), r(6.0, -1.7), r(9.0, 0.2), r(10.2, 2.0), r(7.4, 1.6), r(2.4, 1.4)], grey, 0.3, 1)
    c.part([r(2.4, 1.2 + call), r(6.6, 1.6 + call), r(8.4, 2.2 + call * 1.4), r(5.0, 2.9 + call), r(2.2, 2.6)], grey, 0.6, 0)
    c.part(ring([r(-3.8, -0.4), r(-2.0, -3.9), r(1.4, -4.2), r(3.9, -1.7), r(3.4, 1.8), r(0.6, 3.6), r(-2.8, 3.0)], 5), ink, 0.35, 1)
    for u, v in ((-0.4, 3.6), (1.4, 3.9), (-2.0, 4.0)):  # 목에 늘어진 거친 깃
        c.line([r(u, v - 1.4), r(u + 0.3, v + 0.8)], CROW[3])
    ex, ey = r(1.2, -1.4)
    if blink:
        c.line([(ex - 0.5, ey + 0.6), (ex + 1.4, ey + 0.6)], CROW[3])
    else:
        c.dots([(ex, ey)], "#0a0a0e", 2)
        c.dots([(ex, ey)], "#e8ecf4")
    c.dots([r(3.6, -0.9)], CROW[0])
    if coin:
        a = r(9.6, 1.0)
        c.part([(a[0] - 2, a[1]), (a[0] + 4, a[1]), (a[0] + 4, a[1] + 3), (a[0] - 2, a[1] + 3)], Ink("#143a20", "#2f7a42", "#5fae6c", "#a8e0a8"), 0.3, 1)


def crow_fly(q, glide=None, coin=False):
    c = Small(72, 64, 36, 38)
    up = beat(q - 0.05) if glide is None else 0.0
    y = 1.6 * up  # 내려치면 몸이 뜬다
    c.turn(-0.1, 0, y)
    ink = Ink(*CROW)
    wing(c, CROW, q, (6.0, -3.0), 7.5, 13.0, 9.0, glide, None, True)
    for k in (-1.6, -0.5, 0.6, 1.7):  # 부채꼴 꼬리
        feather(c, (-6.5, 0.6 + k * 0.4), (-15.5, 1.2 + k * 1.6), 2.8, ink, ink.shade if k < 0 else ink.base)
    c.part(tube([(-8, 0.8), (-3, 0.2), (3, 0.0), (7, -1.4)], [2.0, 4.0, 4.2, 3.2], 6, True), ink, 0.36, 1)
    c.line([(-5, 4.0), (-7.4, 5.2)], "#3a3c48", 1)
    c.line([(-3, 4.2), (-5.6, 5.8)], "#565a6a", 1)
    crow_head(c, 9.0, -2.4, 0.1, coin=coin)
    wing(c, CROW, q, (2.0, -2.2), 7.5, 13.5, 9.4, glide, BLUE)
    return c.image()


def crow_stand(i):
    """땅에 앉은 까마귀. 0~3 숨, 4~6 고개 갸웃, 7~10 부리로 쪼기, 11 깃 고르기"""
    c = Small(72, 64, 36, 38)
    ink = Ink(*CROW)
    breath = 0.4 * math.sin(i / 4 * math.tau) if i < 4 else 0.0
    peck = {7: 0.4, 8: 1.0, 9: 0.8, 10: 0.3}.get(i, 0.0)
    for x, col in ((1.4, "#33353f"), (-1.0, "#5a5e6e")):
        c.line([(x, -6), (x + 0.4, -0.6)], col)
        c.line([(x - 1.4, 0), (x + 3, 0)], col)
    dip = 0.5 * peck
    for k in (0, 1, 2):
        feather(c, (-6, -8.4 - dip * 3), (-15.5 + k, -4.6 + k * 0.9 - dip * 6), 2.8, ink, ink.shade)
    c.part(ring([(-8.6, -7.6 - dip * 3), (-4, -13.4 - breath - dip * 1.5), (2, -14.6 - breath + dip * 2), (6.4, -12.6 + dip * 5), (5.6, -7.4 + dip * 2), (1.0, -4.4), (-4.6, -4.8)], 5), ink, 0.36, 1)
    wingm = c.part(ring([(3.6, -12.8 + dip * 2), (-2, -13.0 - breath), (-9, -8.4 - dip * 3), (-13.4, -5.4 - dip * 4), (-6.4, -5.8 - dip * 2), (0.6, -6.4)], 5), Ink("#04050a", "#1a1c2a", "#2c3048", "#56608a"), 0.2, 1)
    for k in range(4):
        c.line([(-10.4 + k * 2.4, -6.4 - dip * 3), (-3.8 + k * 1.9, -10.6)], CROW[0], 1, wingm)
    c.line([(-9, -7.4), (-3, -8.6)], BLUE, 1, wingm)
    tilt = {4: -0.25, 5: -0.42, 6: -0.25}.get(i, 0.1 + peck * 1.0)
    x, y = 6.6 + peck * 4.0, -16.6 - breath + peck * 9.6
    if i == 11:
        x, y, tilt = 2.4, -14.6, 1.9
    crow_head(c, x, y, tilt, blink=i in (3, 11))
    return c.image()


# 부엉이 -------------------------------------------------------------------------

def owl_face(c, x, y, look=0.0, lid=0.0, angry=False, k=1.0):
    """수리부엉이의 얼굴. look: 고개를 돌린 쪽 (-1~1), lid: 눈꺼풀이 내려온 정도"""
    ink = Ink(*OWL)
    s = look * 3.0
    c.part(ring([(x - 7.4, y + 0.6), (x - 6.4, y - 4.6), (x, y - 6.4), (x + 6.4, y - 4.6), (x + 7.4, y + 0.6), (x + 5.4, y + 5.4), (x, y + 6.6), (x - 5.4, y + 5.4)], 5), ink, 0.25, 1)
    for d in (-1, 1):  # 귀깃
        b = x + d * 4.6 + s * 0.4
        c.part([(b - 2.0, y - 3.6), (b + d * 2.6, y - 10.6), (b + 2.0, y - 3.8)], Ink("#120b08", "#2a1a12", "#3c281b", "#84603c"), 0.4, 0)
        c.line([(b, y - 4.4), (b + d * 1.8, y - 8.4)], OWL[2])
    c.dots([(x + s * 0.3 + u, y - 5.2 + v) for u, v in ((-2, 0), (0, 0.8), (2, 0), (-1, 1.8), (1.2, 1.6))], STREAK)
    disc = Ink("#33221a", "#7a6248", "#a88c68", "#c8b08a")
    for d in (-1, 1):  # 눈 둘레의 둥근 얼굴판
        w = 3.7 * (1 - 0.45 * max(0.0, d * look))
        cx = x + s + d * 3.1 * (1 - 0.25 * abs(look))
        c.part(ring([(cx + math.cos(t / 8 * math.tau) * w, y + 0.4 + math.sin(t / 8 * math.tau) * 3.9) for t in range(8)], 3), disc, 0.3, 0)
    c.line([(x + s, y - 4), (x + s, y + 0.4)], "#e8d4ac", 1)
    for d in (-1, 1):
        cx = math.floor(x + s + d * 3.1 * (1 - 0.25 * abs(look)))
        cy = math.floor(y)
        if d * look > 0.75:
            continue
        c.dots([(cx - 1, cy - 1)], "#1a0f0a", 4)
        if lid < 0.9:
            c.dots([(cx - 1, cy - 1), (cx + 1, cy - 1), (cx - 1, cy + 1), (cx + 1, cy + 1)], AMBER, 2)
            c.dots([(cx, cy)], "#0c0806", 2)
            c.dots([(cx - 1, cy - 1)], "#ffe08a")
            if lid > 0.3:
                c.line([(cx - 1, cy - 1), (cx + 2, cy - 1)], "#6a4a30")
                c.line([(cx - 1, cy), (cx + 2, cy)], "#6a4a30")
        else:
            c.line([(cx - 1, cy + 1), (cx + 2, cy + 1)], OWL[2])
        # 눈 위로 비스듬히 내려온 검은 눈썹
        c.line([(cx - 2 if d < 0 else cx + 3, cy - 3), (cx + 2 if d < 0 else cx - 1, cy - 1.4 if angry else cy - 2)], "#1a0f0a")
    bx, by = x + s * 1.15, y + 2.0
    c.part([(bx - 1.2, by), (bx + 1.4, by), (bx + 1.0, by + 2.6), (bx, by + 4.2), (bx - 0.8, by + 2.2)], Ink("#08080a", "#1c1c22", "#3a3a42", "#7c7c86"), 0.3, 1)


def owl_perch(look=0.0, lid=0.0, breath=0.0, ruffle=0.0):
    """자리에 앉은 모습. 발끝이 (0, 0)"""
    c = Small(80, 72, 40, 40)
    ink = Ink(*OWL)
    fat = 0.6 * breath + ruffle
    for k in (-1, 0, 1):  # 꼬리
        feather(c, (k * 1.6 - 1, -6), (k * 2.0 - 2, 6.6), 3.2, ink, ink.shade)
    belly = Ink(OWL[0], "#b08450", CREAM, "#f0d8a8")
    m = c.part(ring([(-9.4 - fat, -9), (-8.6 - fat, -18), (-4, -22), (4, -22), (8.6 + fat, -18), (9.4 + fat, -9), (5.4, -1.6), (-5.4, -1.6)], 6), belly, 0.3, 0)
    for v in range(5):  # 가슴의 굵은 세로 줄무늬와 배의 가는 가로결
        for u in range(5):
            x, y = -5.6 + u * 2.8 + (v % 2) * 1.2, -19.5 + v * 3.4
            c.line([(x, y), (x + 0.2, y + (2.4 if v < 2 else 1.4))], STREAK, 1, m)
            if v < 2:
                c.dots([(x + 1, y + 0.6)], "#5a3a22", 1, m)
            else:
                c.line([(x - 1, y + 2), (x + 1, y + 2)], "#b08450", 1, m)
    for d in (-1, 1):  # 접은 날개
        w = c.part(ring([(d * 5.0, -21.6), (d * (10.0 + fat), -17), (d * (11.6 + fat), -9), (d * 8.0, 0.4), (d * 4.6, 3.6), (d * 6.6, -7), (d * 6.8, -15)], 5), ink, 0.3, 1)
        for v in range(5):
            y = -18 + v * 3.6
            c.line([(d * 5.6, y + 1.6), (d * 7.6, y), (d * 9.8, y + 1.4)], OWL[0], 1, w)
            c.dots([(d * 7.6, y + 1.4)], CREAM, 1, w)
    for x in (-3.4, 2.4):  # 발가락과 발톱
        c.part([(x - 2, -3), (x + 2.6, -3), (x + 2.6, 0.4), (x - 2, 0.4)], Ink("#2a1a10", "#a88454", "#d0aa70", "#ecd09a"), 0.3, 0)
        c.dots([(x - 1.6, 1), (x + 0.2, 1), (x + 2.0, 1)], "#14100e", 1)
    owl_face(c, look * 0.8, -24.0 - 0.5 * breath, look, lid)
    return c.image()


def owl_fly(q, glide=None, strike=0.0):
    """strike: 습격. 윗몸을 세우고 발톱을 앞으로 뻗는다"""
    c = Small(80, 72, 40, 40)
    ink = Ink(*OWL)
    y = 1.8 * beat(q - 0.05) if glide is None else 0.0
    c.turn(-0.12 - 0.75 * strike, 0, y)
    wing(c, OWL, q, (6.0, -4.0), 9.0, 15.0, 12.0, glide, None, True)
    for k in (-1.6, -0.5, 0.6, 1.7):
        feather(c, (-7, 1.0 + k * 0.5), (-15.5, 2.0 + k * 1.8), 3.2, ink, ink.shade if k < 0 else ink.base, (0.5, 0.75, CREAM))
    belly = Ink(OWL[0], "#a87c4a", CREAM, "#ecd2a0")
    m = c.part(tube([(-9, 1.4), (-3, 1.0), (4, 0.4), (8, -1.6)], [2.6, 5.2, 5.6, 4.6], 6, True), belly, 0.35, 0)
    c.part([(-10, 1), (-4, -4.6), (4, -5.6), (9, -5.4), (6, -1.6), (0, -0.6), (-6, 1.6)], ink, 0.2, 1, on=m)
    for k in range(5):
        c.line([(-4.6 + k * 2.4, 1.6 + k % 2), (-5.6 + k * 2.4, 3.6 + k % 2)], STREAK, 1, m)
    # 발: 날 때는 배에 붙이고, 덮칠 때는 앞으로 뻗어 편다
    leg = Ink("#2a1a10", "#a88454", "#d0aa70", "#ecd09a")
    for i, d in enumerate((1.6, -0.6)):
        a = (0.5 + d, 4.0)
        b = (-4.5 + d, 6.0) if strike <= 0 else (a[0] + 9.0 * strike, a[1] + 5.2 + d)
        c.part(tube([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.6), b], [2.0, 1.6, 1.3], 4), leg, 0.3, 0)
        if strike > 0:
            for t in (-0.75, -0.1, 0.55, 1.5):
                e = (b[0] + math.cos(t) * 3.4, b[1] + math.sin(t) * 3.4)
                c.line([b, e], "#d0aa70", 1)
                c.line([e, (e[0] + 0.8, e[1] + 1.8)], "#14100e", 1)
        else:
            c.dots([(b[0] - 1, b[1]), (b[0], b[1] + 1)], "#14100e")
    side = c.turned
    hx, hy = c.at((9.6, -4.2))
    c.turned = None
    owl_face(c, hx, hy, 0.55, 0.0, strike > 0)
    c.turned = side
    wing(c, OWL, q, (1.4, -3.0), 9.0, 15.5, 12.4, glide, CREAM)
    return c.image()


def crow(G):
    n = G.STEP
    row = [crow_fly(i / n) for i in range(n)] + [crow_fly(0, 0.22), crow_fly(0, 0.08)] + [crow_stand(i) for i in range(12)]
    G.SETS["crow"] = {"walk": n, "glide": n, "stand": n + 2, "stands": 12}
    G.sheet([row], "crow.png")


def owl(G):
    n = G.STEP
    perch = [owl_perch(0, 0, 0), owl_perch(0, 0, 1), owl_perch(0, 0.5), owl_perch(0, 1), owl_perch(-0.5), owl_perch(-1), owl_perch(0.5), owl_perch(1), owl_perch(0, 0, 0, 1.6)]
    row = [owl_fly(i / n) for i in range(n)] + [owl_fly(0, 0.3), owl_fly(0, 0.12)] + perch + [owl_fly(0, 0.75, 0.6), owl_fly(0, 1.0, 1.0), owl_fly(0, 0.6, 1.0)]
    G.SETS["owl"] = {"walk": n, "glide": n, "perch": n + 2, "perches": 9, "strike": n + 11, "strikes": 3}
    G.sheet([row], "owl.png")


if __name__ == "__main__":
    from PIL import Image
    im = Image.new("RGBA", (80 * 8, 72 * 8), (70, 74, 88, 255))
    cells = [crow_fly(i / 8) for i in range(8)] + [crow_fly(0, 0.22), crow_fly(0, 0.08)] + [crow_stand(i) for i in (0, 4, 5, 7, 8, 11)]
    cells += [owl_fly(i / 8) for i in range(8)] + [owl_fly(0, 0.3), owl_fly(0, 0.12)] + [owl_fly(0, 0.75, 0.6), owl_fly(0, 1.0, 1.0), owl_fly(0, 0.6, 1.0)]
    cells += [owl_perch(), owl_perch(0, 0.5), owl_perch(0, 1), owl_perch(-0.5), owl_perch(-1), owl_perch(1), owl_perch(0, 0, 0, 1.6)]
    for i, f in enumerate(cells):
        im.alpha_composite(f, (i % 8 * 80, i // 8 * 72))
    im.crop((0, 0, 640, 400)).resize((1920, 1200), 0).save("/tmp/c.png")
