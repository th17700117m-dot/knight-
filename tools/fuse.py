"""군체 좀비 세 모습. 컨셉 좀비(roles.py)를 그대로 데려와 살로 엮는다.
0 탑: 서로의 어깨 위로 기어올라 엉킨 몸. 맨 위 사람을 잡아 뜯어 던진다
1 지네: 허리와 어깨가 이어져 기는 몸. 꼬리를 머리 위로 휘둘러 던진다
2 혹: 거대한 몸에 여럿이 파묻혔다. 배에서 하나를 뜯어내 던진다
left 는 몸에 남은 사람 수(4, 3, 2). 던질 때마다 줄어든다"""
import math

from PIL import Image

import giants
from giants import BONE, DRY, MEAT, RAW, Plate, curve, dye, lard, lerp, polar, ring, tube, veins
from pixel import Canvas
from sculpt import OFFAL, tinted

G = None  # gen_sprites
W, H, OX, OY = 230, 176, 112, 170
MEMBERS = [[1, 0, 6, 2], [8, 7, 9, 3], [0, 4, 7, 1]]  # 일반 좀비의 줄 번호. 뒤에서부터 던진다
F = {"walk": 24, "tear": 24, "tears": 22, "hit": 46, "hits": 10, "swell": 56, "swells": 18, "hurt": 74, "hurts": 6}
N = 80


class Pile:
    """사람과 살을 차례로 쌓는 판"""

    def __init__(self):
        self.im = Image.new("RGBA", (W, H))
        self.prey = (0.0, -40.0)  # 붙들린 사람의 골반

    def add(self, im):
        self.im.alpha_composite(im)

    def man(self, s, hip, ang=0.0, legs=((0.05, 0.1), (-0.05, 0.1)), arms=((1.0, 1.2), (0.8, 1.1)), lean=0.0, nod=0.0, cut=False, i=0):
        """골반이 hip 에 오게 사람 하나를 그린다. ang 만큼 시계 방향으로 돌린다"""
        t = G.Man(None, s.get("plan", G.plan()), legs, lean, nod)
        c = Canvas(W, H, OX + hip[0] - t.hip[0], OY + hip[1] - t.hip[1])
        c.turn(ang, t.hip)
        m = G.Man(c, s.get("plan", G.plan()), legs, lean, nod)
        m.swell = 0.0
        G.zombie_draw(c, m, {**s, "cut": cut}, arms, i)
        self.add(tinted(c.image(), c.a))
        dx, dy = hip[0] - t.hip[0], hip[1] - t.hip[1]

        def at(p):
            x, y = c.at(p)
            return (x + dx, y + dy)
        return {k: at(getattr(m, k)) for k in ("neck", "shoulder", "skull", "hip")} | {"feet": [at(q[1]) for q in m.legs]}

    def dim(self, k):
        """지금까지 쌓은 것을 어둡게. 앞에 올 것이 또렷해진다"""
        r, g, b, a = self.im.split()
        r, g, b = (x.point(lambda v, m=m: int(v * m)) for x, m in ((r, k), (g, k * 0.97), (b, k)))
        self.im = Image.merge("RGBA", (r, g, b, a))

    def flesh(self, draw):
        c = Plate(W, H, OX, OY)
        draw(c)
        self.add(c.image())


FLESH = dye("#8e4a4a", False, "soft", 7)
PALE = dye("#a2907c", False, "soft", 8)


def blob(c, x, y, rx, ry, q=0.0, ink=None, n=9, seed=1.0):
    """울퉁불퉁한 살덩이"""
    pts = []
    for k in range(n):
        a = k / n * math.tau
        r = 1.0 + 0.13 * math.sin(k * 2.7 + seed * 5) + 0.03 * math.sin(q + k)
        pts.append((x + math.cos(a) * rx * r, y + math.sin(a) * ry * r))
    return c.part(ring(pts, 5), ink or FLESH, 0.3, 2, lump=1.0)


def lash(c, a, b, w, sag=2.0, ink=None):
    """한쪽이 끊어져 휘날리는 살 가닥. 끝으로 갈수록 뾰족하고 물결친다"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    pts = [(a[0] + dx * t - dy * 0.13 * math.sin(t * 5.5) * t, a[1] + dy * t + dx * 0.13 * math.sin(t * 5.5) * t + sag * math.sin(t * math.pi)) for t in (0, 0.3, 0.6, 0.85, 1)]
    q = curve(pts, 5)
    n = len(q) - 1
    c.part(tube(q, [max(0.5, w * (1 - k / n) ** 0.8) for k in range(n + 1)], 3), ink or RAW, 0.4, 0)


def strand(c, a, b, w=1.6, sag=3.0, ink=None):
    """늘어난 살 가닥. 멀어질수록 가늘어진다"""
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    w = max(0.8, w * min(1.0, 22.0 / max(1.0, n)))
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag)
    q = curve([a, mid, b], 6)
    c.part(tube(q, [w * (1.35 - 0.7 * math.sin(k / (len(q) - 1) * math.pi)) for k in range(len(q))], 3), ink or RAW, 0.4, 0)


def gut(c, pts, w=1.9):
    q = curve(pts, 6)
    c.part(tube(q, [w] * len(q), 3), OFFAL, 0.4, 0)


def spikes(c, at, out):
    """살을 뚫고 나온 뼈"""
    for (x, y), a, n in zip(at, out, (9, 7, 8, 6)):
        c.part([polar((x, y), a + 1.57, 2.0), polar((x, y), a, n), polar((x, y), a - 1.57, 2.0)], BONE, 0.4, 0)


def mask_face(c, s, x, y, ang, k=0.85, scream=1.0):
    """살에 파묻힌 얼굴"""
    skin = dye(s["skin"], False, "small", 3)
    ct, st = math.cos(ang), math.sin(ang)

    def h(u, v):
        return (x + (u * ct - v * st) * k, y + (u * st + v * ct) * k)
    m = c.part(ring([h(*p) for p in ((-4.4, -1), (-3.6, -5), (0, -6), (3.6, -5), (4.4, -1), (3.6, 4), (1.6, 6 + scream), (-1.6, 6 + scream), (-3.6, 4))], 4), skin, 0.28, 1)
    for v in (-2.1, 2.0):
        c.fill([h(v - 1.5, -2.6), h(v + 1.3, -2.6), h(v + 1.2, -0.4), h(v - 1.2, -0.2)], "#1a0a10", m)
        c.dots([h(v, -1.4)], "#ffb04a")
    c.fill([h(-1.9, 2.0), h(1.9, 1.8), h(1.5, 4.8 + scream), h(-1.3, 5 + scream)], "#2c060c", m)
    c.dots([h(-1.2, 2.2), h(0.2, 2.2), h(1.2, 2.2)], "#e0d4b0", 1, m)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def state(i):
    """칸 번호 -> 동작 값들"""
    d = dict(roll=0.0, q=0.0, grab=0.0, pull=0.0, wind=0.0, fling=0.0, swell=0.0, ache=0.0, shake=0.0, gone=False, back=0.0, whip=0.0)
    if i < F["walk"]:
        d["q"] = i / F["walk"] * math.tau
        d["roll"] = d["q"] * 0.25
    elif i < F["hit"]:
        k = (i - F["tear"]) / (F["tears"] - 1)
        # 붙들고, 살이 늘어나며 뜯고, 몸을 뒤로 젖혀 잠깐 버티다가, 마지막 세 칸에 휘두른다
        d.update(grab=ease(k / 0.22), pull=ease((k - 0.18) / 0.32), wind=ease((k - 0.4) / 0.34))
        w = i - (F["hit"] - 3)
        if w >= 0:
            d.update(wind=(0.82, 0.55, 0.32)[w], fling=(0.1, 0.32, 0.6)[w], whip=(0.2, 0.6, 1.0)[w])
    elif i < F["swell"]:
        k = (i - F["hit"]) / (F["hits"] - 1)
        # 앞의 두 칸에 손을 떠나고, 뒤에는 앞으로 쏠린 몸이 천천히 돌아온다
        d.update(fling=(0.9, 1.12, 1.16, 1.06, 0.9, 0.7, 0.48, 0.3, 0.14, 0.04)[i - F["hit"]], gone=True, back=k, whip=1.0)
    elif i < F["hurt"]:
        k = (i - F["swell"]) / (F["swells"] - 1)
        d.update(swell=1.9 * k ** 1.4, shake=math.sin((i - F["swell"]) * 2.3) * (0.5 + k))
    else:
        d["ache"] = (0.7, 1.0, 0.85, 0.6, 0.35, 0.15)[i - F["hurt"]]
    return d


def stride(q, ph, wide=0.42):
    return [(math.sin(q + ph) * wide + 0.04, 0.12 + max(0.0, math.cos(q + ph)) * 0.6), (math.sin(q + ph + math.pi) * wide + 0.04, 0.12 + max(0.0, math.cos(q + ph + math.pi)) * 0.6)]


def drop(legs, p):
    """이 다리로 섰을 때 골반의 높이"""
    return G.Man(None, p, legs).hip[1]


def spine(c, pts, bare=()):
    """등줄기를 따라 끊기지 않고 흐르는 등뼈. 살갗 밑으로 솟은 마디이고 이음매(bare)에서만 살이 벗겨졌다"""
    q = curve(pts, 8)
    c.part(tube(q, [1.5] * len(q), 3), PALE, 0.35, 0)
    far, last = 99.0, q[0]
    for x, y in q:
        far += math.hypot(x - last[0], y - last[1])
        last = (x, y)
        if far >= 4.4:
            far = 0.0
            raw = any(math.hypot(x - u, y - v) < 6.5 for u, v in bare)
            if raw:
                c.part(ring([(x - 2.4, y + 1.6), (x - 1.8, y - 1.2), (x + 1.8, y - 1.2), (x + 2.4, y + 1.6)], 2), RAW, 0.4, 0)
            c.part(ring([(x - 1.2, y + 0.4), (x - 0.7, y - 1.9), (x + 0.8, y - 2.2), (x + 1.4, y - 0.2)], 2), BONE if raw else PALE, 0.4, 0)


def graft(c, a, b, ra, rb, ink=None, side=1.0):
    """두 몸을 잇는 늘어난 살갗. 옷은 찢겨 살에 파묻히고, 힘줄이 바늘땀처럼 건너간다"""
    q = curve([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.6), b], 6)
    n = len(q)
    m = c.part(tube(q, [ra + (rb - ra) * k / (n - 1) - 0.9 * math.sin(k / (n - 1) * math.pi) for k in range(n)], 4), ink or PALE, 0.3, 2, lump=0.4)
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1.0, math.hypot(dx, dy))
    ux, uy = dx / d, dy / d
    for t, r in ((0.0, ra), (1.0, rb)):  # 찢긴 이음매
        x, y = lerp(a, b, t)
        for k in range(-2, 3):
            v = k / 2 * (r - 0.6)
            c.line([(x - uy * v - ux * 1.8, y + ux * v - uy * 1.8), (x - uy * v + ux * 1.8, y + ux * v + uy * 1.8)], "#7a1c22" if k % 2 else "#c9b090", 1, None)
    for v in (-0.45, 0.25):
        c.crease([lerp(a, b, 0.1), ((a[0] + b[0]) / 2 - uy * ra * v, (a[1] + b[1]) / 2 + ux * ra * v), lerp(a, b, 0.9)], m, 1.1)
    return m


def ball(P, men, left, d):
    """공: 서로 끌어안고 웅크린 채 뭉쳐 구르는 시체 덩어리. 등이 바깥 윤곽이고 팔다리가 비어져 나와 땅을 짚는다"""
    q, sw, sh = d["roll"], d["swell"], d["shake"]
    n = left - (1 if d["gone"] else 0)
    size = lambda m: (17.0, 15.5, 13.0)[4 - min(4, max(2, m))]
    R = (size(left) + (size(n) - size(left)) * ease(d["back"]) if d["gone"] else size(n)) * (1 + 0.2 * sw)
    flat = 0.16 * d["wind"] - 0.1 * d["fling"]  # 버틸 때 눌리고 던지며 튀어 오른다
    cx, cy = sh - 9 * d["wind"] + 13 * d["fling"] - 3 * d["ache"], -(R * (1 - flat) + 11.0) - 1.0 * abs(math.sin(q * 2)) - (5 * math.sin(d["back"] * math.pi) if d["gone"] else 0)
    q = q - 0.75 * d["wind"] + 1.1 * d["fling"]
    held = d["pull"] > 0 and left > 2  # 맨 위로 뜯겨 나오는 사람
    slot = math.tau / left + (math.tau / n - math.tau / left) * ease(d["back"]) if d["gone"] else math.tau / n
    looks = G.fused_looks

    def dot(t, r):
        return (cx + r * math.cos(t), cy + r * math.sin(t))
    # 뒤: 밖을 보고 버둥대는 사람들. 팔다리만 비어져 나온다
    for j, r in enumerate((9, 4, 7, 3, 6)[:n + 1]):
        t = q + 0.5 + j * math.tau / (n + 1)
        w = 0.25 * math.sin(d["q"] * 4 + j * 2)
        P.man({**looks[r], "hold": None}, dot(t, R - 5), t, [(0.6 + w, 1.0), (1.1 - w, 0.7)], [(1.3 + w, 1.5 - w), (1.9 - w, 1.7)], 0.1, 0.2, i=j)
    P.flesh(lambda c: blob(c, cx, cy, R + 3, R + 3, q, PALE, 11, 1.2))
    P.dim(0.74)
    # 가운데: 짓눌려 얽힌 몸
    for j, (r, t) in enumerate(((5, 0.3), (2, 2.4), (8, 4.5))):
        P.man({**looks[r], "hold": None}, dot(q + t, 5 + 3 * sw), q + t + 0.6, [(1.3, 1.5), (0.9, 1.9)], [(1.5, 2.3), (0.9, 1.9)], 0.6, 0.3, i=j)
    if held:  # 두 발이 살에 박힌 채 뒤로 길게 뽑혀 나온다
        u = -1.75 - 0.75 * d["pull"] - 0.35 * d["wind"] + 1.75 * d["whip"]
        far = R - 2 + 15 * d["pull"] + 6 * d["wind"] + 3 * d["whip"]
        hip = dot(u, far)
        P.prey = hip

        def pulled(c):
            for v, w in ((-0.62, 3.2), (-0.2, 4.6), (0.22, 4.2), (0.6, 3.0)):
                o = dot(u + v, R - 2)
                e = (hip[0] + math.sin(u) * v * 7, hip[1] - math.cos(u) * v * 7)
                strand(c, o, e, w * (1.15 - 0.45 * d["pull"]), 0, PALE if v in (-0.2, 0.6) else RAW)
        P.flesh(pulled)
        w = 0.35 * math.sin(d["grab"] * 5 + d["pull"] * 9 + d["wind"] * 7)
        P.man({**men[left - 1], "hold": None}, hip, u + math.pi / 2, [(0.25 + w * 0.5, 0.5), (-0.2 - w * 0.5, 0.35)], [(2.3 + w, 1.9), (1.7 - w, 2.4)], 0.15 - 0.5 * d["wind"] + 0.6 * d["whip"], -0.6, i=4)
    # 앞: 안쪽을 끌어안은 사람들. 굽은 등이 공의 윤곽이 된다
    spots = {}
    for k in range(n - (1 if held else 0)):
        t = q + k * slot
        w = 0.1 * math.sin(d["q"] * 4 + k * 2)
        spots[k] = P.man({**men[k], "hold": None}, dot(t, R), t + math.pi - 0.3, [(1.0 + w - 0.4 * sw, 1.2), (0.55 - w, 1.5)], [(0.9 + w, 1.3), (1.5 - w, 2.0)], 0.75 - 0.4 * sw, -0.1 + w, i=k)

    def ties(c):
        if d["gone"]:  # 끊어진 살 가닥이 던진 쪽으로 채찍처럼 뻗었다가 처진다
            z = 1 - ease(d["back"])
            u = -0.95 + 1.3 * d["back"]
            for j, v in enumerate((-0.4, -0.05, 0.3)):
                o = dot(u + v, R + 1)
                lash(c, o, (o[0] + math.cos(u) * (24 - 5 * j) * z, o[1] + math.sin(u) * (24 - 5 * j) * z + 7 * d["back"]), 3.0, 2, RAW if j % 2 else PALE)
            c.wound(*dot(u, R - 1), 4.0, None, 1.2, 3, 3)
        for k in spots:
            if (k - 1) % n not in spots:
                continue
            a, b = spots[k], spots[(k - 1) % n]
            p, r = a["shoulder"], b["hip"]
            m = lerp(p, r, 0.5)
            u = math.atan2(m[1] - cy, m[0] - cx)
            m = dot(u, R * 0.86)
            c.wound(m[0], m[1], 2.4, None, 1.0, k, 0)
            for f in (-3.5, 0.5):
                strand(c, dot(u - 0.45, R + f), dot(u + 0.45, R + f), 1.5, 0, PALE)
        mask_face(c, looks[1], *dot(q + 1.4, 5), q * 1.0 + 0.4, 0.9, 1 + 2 * sw)
        if sw:
            lard(c, c.a, [dot(q + 3.2, 9), dot(q + 3.9, 6), dot(q + 4.6, 9)], 3 * sw)
    P.flesh(ties)
    import numpy as np
    a = np.array(P.im)
    a[OY + 1:, :, 3] = 0  # 땅에 닿은 밑면은 눌린다
    P.im = Image.fromarray(a, "RGBA")
    return cx, cy


def centipede(P, men, left, d):
    """지네: 앞사람의 허리에 뒷사람의 어깨가 살로 이어졌다. 등뼈 한 줄이 머리부터 꼬리까지 흐른다"""
    q, sw, sh = d["q"], d["swell"], d["shake"]
    n = left - (1 if d["gone"] else 0)
    gap = 23.0 + 5 * sw
    x0 = 34 + sh - 12 * d["wind"] + 13 * d["fling"] - 4 * d["ache"]
    segs = []
    for k in range(n):
        s = {**men[k], "hold": None, "before_body": None}
        lg = stride(q, k * 1.25, 0.5) if q or not (d["pull"] or d["fling"] or sw) else [(0.45, 0.55), (-0.35, 0.45)]
        lg = [(a + 0.05 + 0.25 * d["wind"] - 0.3 * d["fling"], b + 0.25 + 0.35 * d["wind"]) for a, b in lg]
        wave = 1.8 * math.sin(q * 2 - k * 1.25)
        if d["gone"] and k == n - 1:  # 휘두른 힘에 꼬리가 딸려 올라갔다가 내려온다
            wave -= 13 * max(0.0, d["fling"] - 0.1)
        segs.append([s, x0 - gap * k, drop(lg, s.get("plan", G.plan())) + 1.5 + wave, lg])
    curl = d["pull"] * 0.62 - d["wind"] * 0.1 + d["whip"] * 0.55 if n == left else 0.0
    tail = n - 1 if curl else -1
    if tail > 0:
        s, hx, hy, lg = segs[tail]
        px, py = segs[tail - 1][1], segs[tail - 1][2]
        a = -math.pi / 2 - 0.2 - curl * 1.9
        out = gap + 5 * d["pull"] + 9 * d["wind"] + 8 * d["whip"]  # 살이 늘어난 만큼 멀어진다
        tx, ty = px + math.sin(a) * out, py - 6 + math.cos(a) * out
        k = min(1.0, curl * 2)
        P.prey = (tx, ty)
        segs[tail] = [s, hx + (tx - hx) * k, hy + (ty - hy) * k, [(0.5 + 0.4 * math.sin(curl * 16) - 0.5 * d["wind"], 0.9), (-0.1 - 0.4 * math.sin(curl * 16) - 0.3 * d["wind"], 0.7)]]
    got = {}
    for k in range(n - 1, 0, -1):
        s, hx, hy, lg = segs[k]
        ph = q + k * 1.25 + 1.0
        lean = 1.28
        turn = 0.0
        if k == tail:
            turn = math.atan2(segs[k - 1][1] - hx, hy - segs[k - 1][2]) - 1.28
        arms = [(0.1 + 0.5 * math.sin(ph), 0.35 + 0.35 * math.sin(ph)), (0.1 - 0.5 * math.sin(ph), 0.35 - 0.35 * math.sin(ph))]
        got[k] = P.man(s, (hx, hy), turn, lg, arms, lean, -1.0 - 0.18 * math.sin(q * 2 + k) - 0.3 * sw, i=k)
    s, hx, hy, lg = segs[0]
    lean = 0.5 + 0.07 * math.sin(q * 2) - 0.75 * d["wind"] + 0.6 * d["fling"] - 0.4 * d["ache"] - 0.3 * sw
    got[0] = P.man(s, (hx, hy), 0.0, lg, [(1.25 + 0.25 * math.sin(q), 1.6 + 0.2 * math.sin(q + 1)), (1.6 - 0.25 * math.sin(q), 2.0)], lean, -0.3, i=0)

    def join(c):
        for k in range(1, n):
            a, b = got[k]["shoulder"], got[k - 1]["hip"]
            b = (b[0] - 1.0, b[1] - 1.5)
            if k == tail and d["pull"] > 0.3:  # 뜯기기 직전의 살: 가운데가 가늘어지고 힘줄만 남는다
                far = math.hypot(a[0] - b[0], a[1] - b[1]) + 0.01
                nx, ny = (b[1] - a[1]) / far, (a[0] - b[0]) / far
                for v, w, ink in ((-3.6, 2.4, PALE), (0.0, 3.0, RAW), (3.6, 2.2, PALE), (1.8, 1.3, RAW)):
                    strand(c, (a[0] + nx * v, a[1] + ny * v), (b[0] + nx * v, b[1] + ny * v), w, 0, ink)
                c.wound(b[0], b[1] - 2, 3.0, None, 1.0, 5, 3)
                continue
            graft(c, (a[0] - 4.5, a[1] + 0.5), b, 5.6 + sw, 5.0 + sw)
        pts = []
        bare = [lerp(got[k]["shoulder"], got[k - 1]["hip"], 0.4) for k in range(1, n)]
        bare = [(x - 2, y - 5) for x, y in bare]
        for k in range(n):
            a, b = got[k]["shoulder"], got[k]["hip"]
            dx, dy = a[0] - b[0], a[1] - b[1]
            r = max(1.0, math.hypot(dx, dy))
            nx, ny = dy / r, -dx / r  # 등 쪽
            pts += [(a[0] + nx * 5.0, a[1] + ny * 5.0), ((a[0] + b[0]) / 2 + nx * 5.6, (a[1] + b[1]) / 2 + ny * 5.6), (b[0] + nx * 4.6, b[1] + ny * 4.6)]
        spine(c, pts, bare)
        if left < 4 or d["gone"]:  # 뜯긴 꼬리
            tx, ty = got[n - 1]["hip"]
            c.wound(tx - 3, ty - 2, 3.2, None, 1.1, 5, 4)
            for j in range(3):
                e = (tx - 11 - j * 2, ty + 4 + j * 5 + 2 * math.sin(q + j))
                if d["gone"]:  # 뜯긴 살이 머리 위로 앞을 향해 휘날렸다가 뒤로 떨어진다
                    f = ease(d["back"] * 1.3)
                    a = -math.pi * (0.28 + 0.8 * f) + j * 0.22
                    z = 26 - 5 * j - 12 * f
                    e = (tx + math.cos(a) * z, ty - 6 + math.sin(a) * z + 6 * f)
                (lash if d["gone"] else strand)(c, (tx - 4, ty - 3 + j * 2), e, 3.2 if d["gone"] else 1.6, -2)
    P.flesh(join)
    return hx, hy


def giant(P, men, left, d):
    """거인: 사람들만으로 엮인 큰 사람. 둘이 다리, 여럿이 몸통, 거꾸로 매달린 둘이 두 팔, 뭉친 얼굴들이 머리다"""
    q, sw, sh = d["q"], d["swell"], d["shake"]
    looks = G.fused_looks
    la, lb = stride(q, 0.0, 0.4), stride(q, math.pi, 0.4)
    if not q and (d["grab"] or d["fling"] or sw):
        w, f = d["wind"], d["fling"]  # 앞발을 들어 뒤로 버텼다가 크게 내디딘다
        la, lb = [(0.5 + 0.12 * w + 0.22 * f, 0.6 + 0.5 * w - 0.25 * f), (0.2 + 0.2 * w + 0.35 * f, 0.35 + 0.6 * w)], [(-0.2 - 0.3 * f, 0.3 + 0.2 * w), (-0.55 - 0.2 * f, 0.3 + 0.2 * w)]
    bob = 1.4 * math.sin(q * 2)
    lean = 0.3 - 0.62 * d["wind"] + 0.5 * d["fling"] - 0.25 * d["ache"] + 0.03 * math.sin(q) - 0.15 * sw
    x0 = -8 + sh - 7 * d["wind"] + 13 * d["fling"] - 3 * d["ache"]
    base = (x0, -44 + bob)
    big = 1 + 0.25 * sw

    def up(r, f):
        """허리에서 어깨 쪽으로 r, 앞으로 f"""
        r, f = r * (1 + 0.05 * sw), f * big
        return (base[0] + math.sin(lean) * r + math.cos(lean) * f, base[1] - math.cos(lean) * r + math.sin(lean) * f)

    def bare(r):
        return {**looks[r], "hold": None}

    def arm(s, o, a, near):
        """거꾸로 매달려 팔이 된 사람: 두 발이 어깨에 박히고, 뻗은 두 손이 큰 손이 된다"""
        torn = d["pull"] if (near and left > 2) else 0.0  # 던질 팔은 살이 벗겨지며 속의 사람이 드러난다
        h = (o[0] + math.sin(a) * (23 + 9 * torn), o[1] + math.cos(a) * (23 + 9 * torn))

        def along(r, f):
            if torn:
                r, f = r * (1 + 0.2 * torn) if r < 44 else 53 * torn + 44 * (1 - torn) + (r - 44) * (1 - 0.45 * torn), f * (1 - 0.45 * torn)
            return (o[0] + math.sin(a) * r + math.cos(a) * f, o[1] + math.cos(a) * r - math.sin(a) * f)
        if torn < 0.35:
            P.flesh(lambda c: c.part(tube([along(-6, 0), along(8, 0), along(24, 1), along(38, 0), along(48, 0)], [9, 10, 8, 7.5, 5], 5, True), PALE, 0.3, 2, lump=0.8))
        else:
            def ripped(c):
                for v, w, ink in ((-9, 2.6, PALE), (-3, 4.2, RAW), (4, 3.4, PALE), (9, 2.2, RAW)):
                    strand(c, along(0, v), along(30, v * 0.6), w * 1.4, 0, ink)
            P.flesh(ripped)
        # 팔을 끌어안고 감긴 사람: 이 몸이 팔뚝의 굵기가 된다
        if torn < 0.35:
            P.man(bare(8 if near else 2), along(19, -6), math.pi - a + 0.5, [(0.7, 1.5), (0.3, 1.3)], [(1.8, 2.6), (1.3, 2.2)], 0.4, 0.4, i=3)
        P.man({**s, "hold": None}, h, math.pi - a, [(0.14, 0.2), (-0.14, 0.1)], [(2.75, 3.25), (3.35, 2.95)], -0.08, -0.5, i=2)

        def fist(c):
            """여러 사람의 팔이 모여 손가락이 된 큰 손"""
            c.part(ring([along(44, -7), along(44, 7), along(52, 8.5), along(58, 5), along(58, -6), along(52, -8.5)], 4), PALE, 0.3, 2, lump=0.8)
            grab = 0.5 + 0.5 * d["grab"]
            for k, f in enumerate((-6.5, -2.2, 2.2, 6.5)):
                w = 0.12 * math.sin(q * 2 + k)
                r0 = along(55, f)
                r1 = polar(r0, a + f * 0.03 + w, 7.5)
                r2 = polar(r1, a + f * 0.02 - 0.5 * grab + w, 6.5)
                ink = PALE if k % 2 else dye(looks[(0, 3, 6, 9)[k]]["skin"], False, "small", k)
                c.part(tube([r0, r1, r2], [2.7, 2.3, 1.7], 4, True), ink, 0.3, 2)
                for v in (-1.1, 0.1, 1.3):  # 손가락 끝마다 달린 사람 손
                    c.line([r2, polar(r2, a - 0.4 * grab + v * 0.45, 3.4)], "#d8c8a4" if v > 0 else "#a8967c", 1)
                if k in (0, 2):
                    c.wound(r0[0], r0[1], 1.3, None, 1.0, k, 0)
            mask_face(c, looks[(4 if near else 9)], *along(50, 0), -a * 0.6, 0.8, 1.0)
        if torn < 0.6:
            P.flesh(fist)
        if near:
            P.prey = h
            P.flesh(lambda c: [strand(c, polar(h, a + t, 6), polar(polar(h, a, 12), a + 1.57, u), 1.4, 1, PALE) for t, u in ((1.9, -4), (-1.9, 4))])
        return h
    # 뒤쪽 팔
    if left >= 3 and not (left == 3 and d["gone"]):
        a = 0.5 - 0.22 * math.sin(q)
        if left == 3:
            a += d["pull"] * 0.9 + d["wind"] * 2.0
        arm(men[2], up(46, 14), a, left == 3)
    P.dim(0.62)
    # 두 다리. 몸통을 어깨로 떠받친 사람들
    pb = looks[5 if men[1] is not looks[5] else 2]
    P.man({**pb, "hold": None}, (x0 - 17 * big, drop(lb, pb.get("plan", G.plan())) - 1), 0.0, [(a_ - 0.12, b_) for a_, b_ in lb], [(2.2, 2.6), (1.7, 2.4)], 0.45, 0.3, i=0)
    P.dim(0.86)
    P.man({**men[1], "hold": None}, (x0 - 11 * big, drop(lb, men[1].get("plan", G.plan()))), 0.0, lb, [(2.7, 3.2), (2.2, 2.9)], 0.3, 0.5, i=0)
    P.dim(0.8)
    P.man({**looks[3], "hold": None}, (x0 + 15 * big, drop(la, looks[3].get("plan", G.plan())) - 1), 0.0, [(a_ + 0.12, b_) for a_, b_ in la], [(2.2, 2.9), (2.6, 3.3)], -0.3, -0.2, i=1)
    P.dim(0.88)
    P.man({**men[0], "hold": None}, (x0 + 9 * big, drop(la, men[0].get("plan", G.plan()))), 0.0, la, [(2.6, 3.0), (3.0, 3.5)], -0.1, -0.2, i=1)

    def trunk(c):
        """사람들이 녹아 붙은 몸통의 바탕. 배에서 넓은 어깨로"""
        c.part(ring([up(-6, -13), up(14, -17), up(34, -23), up(50, -18), up(57, -2), up(52, 16), up(36, 21), up(16, 17), up(-4, 15)], 5), PALE, 0.3, 3, lump=1.0)
    P.flesh(trunk)
    # 몸통: 서로 허리를 끌어안고 가로로 감긴 사람들이 아래에서 위로 겹친다
    P.man(bare(9), up(2, -9), lean + 1.35, [(0.9, 1.5), (0.4, 1.1)], [(1.2, 0.7), (0.7, 0.3)], 0.25, -0.3, i=0)
    P.man(bare(2), up(8, 12), lean - 1.15, [(0.9, 1.7), (0.5, 1.5)], [(1.6, 2.2), (1.0, 1.7)], 0.3, 0.2, i=1)
    P.man(bare(8), up(20, -14), lean + 0.85, [(0.7, 1.5), (0.2, 0.9)], [(1.7, 1.1), (1.0, 0.6)], 0.35, 0.0, i=3)
    P.man(bare(3), up(26, 14), lean - 0.75, [(1.0, 1.9), (0.6, 1.6)], [(1.7, 2.5), (2.2, 2.9)], 0.35, 0.2, i=2)
    P.man(bare(5), up(38, -17), lean + 1.15, [(1.2, 1.9), (0.7, 1.7)], [(1.5, 0.9), (1.0, 0.5)], 0.5, 0.1, i=1)

    def seams(c):
        for a, b in ((up(16, -15), up(24, -4)), (up(4, 2), up(14, 10)), (up(30, 2), up(36, 14)), (up(44, -14), up(50, -2)), (up(24, 6), up(14, 2))):
            strand(c, a, b, 1.9, 1, PALE)
        for k, p in enumerate((up(12, -2), up(31, 1))):
            c.wound(p[0], p[1], 2.8, None, 1.0, k, 4)
        if sw:
            lard(c, c.a, [up(34, 0), up(20, 3), up(6, 1)], 4 * sw)
    P.flesh(seams)
    P.dim(0.78)

    def head(c):
        """어깨 앞에 뭉친 얼굴 넷이 하나의 큰 머리를 이룬다"""
        n = 0.05 * math.sin(q)
        o = up(62 + 3 * sw, 13)
        c.part(tube([up(48, 4), up(56, 8), o], [11, 8.5, 7], 5, True), PALE, 0.3, 2, lump=0.6)
        blob(c, o[0], o[1], 10.5 * big, 10 * big, q, PALE, 10, 2.0)
        for r, x, y, t, k in ((0, -5.5, -4.5, -0.5, 0.95), (6, -4.5, 5.5, -1.0, 0.85), (5, 4.5, 6.0, 0.5, 0.95), (7, 4.0, -4.0, 0.15, 1.15)):
            mask_face(c, looks[r], o[0] + x * big, o[1] + y * big, t + lean * 0.4 + n, k, 1.4 + 2 * sw)
    P.flesh(head)
    # 앞쪽 팔
    o = up(46, -3)
    if left == 4 and not d["gone"]:
        a = 0.02 + 0.26 * math.sin(q) + 0.1 * math.sin(d["grab"] * 9) + d["pull"] * 1.1 + d["wind"] * 2.4
        h = arm(men[3], o, a, True)

        # 어깨: 웅크려 팔을 끌어안은 사람의 등이 둥근 어깨가 된다
        P.man(bare(6), (o[0] - 8, o[1] + 1 - 2 * d["wind"]), lean + 0.5 - 0.5 * d["wind"], [(1.5, 1.7), (1.1, 1.8)], [(0.7, 0.9), (1.1, 1.3)], 0.95, 0.5, i=1)

        def root(c):
            for x, w in ((-3.5, 1.7), (0.5, 2.0), (4, 1.6)):  # 팔이 된 사람의 다리를 붙든 살 가닥
                strand(c, (o[0] + x, o[1] - 3), lerp((o[0] + x, o[1]), h, 0.5), w * (1 - 0.4 * d["wind"]), 0, PALE)
            c.wound(o[0] + 1, o[1] + 2, 2.2, None, 0.9, 2, 2)
        P.flesh(root)
    else:
        def stub(c):
            if d["gone"]:  # 어깨에서 끊긴 살이 앞으로 뻗었다가 늘어진다
                z = 1 - ease(d["back"])
                a = 2.1 * z
                for j, v in enumerate((-0.3, 0.0, 0.3)):
                    e = polar(o, a + v, 18 + (22 - 5 * j) * z)
                    lash(c, (o[0] + j * 2 - 2, o[1] + 2), e, 4.0 - 0.6 * j, 3 * (1 - z), RAW if j == 1 else PALE)
            blob(c, o[0], o[1], 8.5, 8, q, PALE, 8, 0.6)
            c.wound(o[0] + 1, o[1] + 3, 4.2, None, 1.0, 3, 3)
            spikes(c, [(o[0] + 1, o[1] + 4)], [0.1])
            strand(c, (o[0] - 2, o[1] + 4), (o[0] - 3 + math.sin(q), o[1] + 17), 2.0, 0)
        P.flesh(stub)
    return base


PAINT = (ball, centipede, giant)
BOX = [((-9, -112, 12, -88), (-22, -88, 22, -34), (-24, -34, 24, 0)),
       ((26, -70, 46, -48), (-52, -48, 42, -20), (-60, -20, 44, 0)),
       ((-10, -118, 24, -92), (-24, -92, 27, -30), (-26, -30, 26, 0))]
SHORT = {3: ((-6, -92, 14, -72), None, None), 2: ((2, -66, 22, -48), (-20, -60, 22, -30), None)}


def boxes(kind, left, d):
    out = [list(b) for b in BOX[kind]]
    if kind == 0 and left == 3:
        out[0] = [-10, -92, 12, -72]
        out[1][1] = -72
    elif kind == 0 and left == 2:
        out[0] = [4, -68, 24, -50]
        out[1][1] = -58
    elif kind == 1:
        out[1][0] = 26 - 25 * (left - 1) - 5
        out[2][0] = 26 - 25 * (left - 1) - 14
    x = -7 * d["wind"] + 12 * d["fling"] - 3 * d["ache"]
    return [G.box(a + x * (j < 2), b, c + x * (j < 2), e) for j, (a, b, c, e) in enumerate(out)]


def frame(kind, left, i):
    d = state(i)
    looks = G.fused_looks
    men = [{"lean": 0.0, **looks[r]} for r in MEMBERS[kind]]
    P = Pile()
    PAINT[kind](P, men, left, d)
    if left == 2 and F["tear"] <= i < F["swell"]:  # 둘만 남으면 던지지 않는다
        return None, boxes(kind, left, state(0)), (0, 0, 0)
    return P.im, boxes(kind, left, d), (round(P.prey[0], 1), round(P.prey[1], 1), 0)
