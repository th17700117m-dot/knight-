"""폭발 좀비: 가스가 차 온몸이 부푼 시체. gen_sprites.py 가 부른다.

키는 사람 그대로이고 옆으로만 부풀었다. 목이 살에 묻히고, 팔과 허벅지가 굵고, 옷은 솔기가 터졌다.
고름 물집은 등과 배에 몰려 있고, 터지기 직전에는 차례로 부풀며 살이 갈라진다."""
import math

import numpy as np

from apes import lerp
from flat import ring, tube
from giants import BONE, dye, polar
from hands import dorsal
from sculpt import Beast, Skin
from pixel import blotch, noise

PUS = Skin([[74, 62, 26], [118, 100, 40], [164, 144, 58], [204, 186, 92], [232, 222, 150]], None, 3, 0.2)
HOT = Skin([[150, 52, 24], [214, 92, 34], [250, 150, 52], [255, 210, 104], [255, 246, 200]], None, 4, 0.2)
RIM = Skin([[44, 28, 24], [72, 44, 32], [98, 62, 42], [120, 80, 52], [140, 98, 62]], None, 6, 0.2)
SPLIT = Skin([[40, 10, 14], [92, 22, 26], [146, 40, 38], [196, 78, 58], [236, 140, 88]], None, 5, 0.3)


VEIN = [[34, 24, 44], [58, 42, 66], [84, 64, 84], [108, 88, 100], [130, 112, 112]]
BRUISE = [[52, 26, 40], [84, 44, 60], [116, 66, 78], [146, 96, 98], [176, 132, 122]]


def taut(u, v, seed):
    """터질 듯 늘어난 살: 굵은 핏줄이 갈라져 돌고, 튼 살이 결을 따라 벌어지고, 곪은 자리는 노랗고 그 둘레가 붉다"""
    a = np.abs(blotch(u + 7, v + 3, 7.0, seed + 31) - 0.5)
    a2 = np.abs(blotch(u + 27, v + 13, 4.2, seed + 32) - 0.5)
    b = blotch(u + 5, v + 20, 4.4, seed + 1)
    s = blotch(u * 0.35 + 9, v * 1.6 + 5, 2.4, seed + 41)  # 튼 살은 길게
    pore = noise(np.floor(u), np.floor(v), seed + 17)
    big = blotch(u, v, 9.0, seed + 8)
    return [(big > 0.62, None, -0.7), (big < 0.3, None, 0.4), ((b > 0.68) & (b <= 0.76), BRUISE, 0.0), (b > 0.76, BRUISE, -0.8),
            (s > 0.8, None, 1.1), ((s <= 0.8) & (s > 0.74), None, -1.1), (a < 0.028, VEIN, -0.2), ((a >= 0.028) & (a < 0.055), None, 0.5), ((a2 < 0.02) & (big > 0.4), VEIN, 0.2),
            (pore > 0.95, None, -1.1), (pore < 0.03, None, 0.9)]


LOOKS = [  # 살, 옷, 머리. mid, rx, ry(몸통 공의 자리와 크기), arm, leg, neck: 어디가 부풀었는지. grow: 터지기 전에 몸통과 팔다리가 더 부푸는 몫
    dict(skin="#a08f68", shirt="#4a6da0", pants="#4a6da0", boot="#3a342e", top="gas", hair="#2e2824", mid=(0.2, 6.5), rx=17.5, ry=15.5, arm=0.84, leg=0.86, neck=0.86, grow=(0.36, 0.1)),  # 가스통 배달원: 배만 풍선
    dict(skin="#93945e", shirt="#a9bcc0", pants=None, boot=None, top="gown", hair="#6a665a", mid=(0.42, 0.6), rx=11.0, ry=12.5, arm=0.86, leg=0.94, neck=0.95, grow=(0.14, 0.12)),  # 고름 덩어리: 등, 목, 한쪽 팔에 주머니
    dict(skin="#8fa2ae", shirt="#e0641c", pants="#33506e", boot=None, top="life", hair="#1c2228", mid=(0.34, 3.0), rx=14.5, ry=15.5, arm=1.42, leg=1.42, neck=1.5, grow=(0.3, 0.34)),  # 물에 불은 익사체: 온몸이 퉁퉁
]


def boil(c, x, y, r, t, on=None):
    """고름 물집. 부풀면 커지고 속이 밝아진다"""
    r = r * (1 + 0.55 * t)
    pts = [(x + math.cos(a) * r, y + math.sin(a) * r) for a in [k / 9 * math.tau for k in range(9)]]
    c.part(ring([(x + math.cos(a) * (r + 1.0), y + math.sin(a) * (r + 1.0)) for a in [k / 8 * math.tau for k in range(8)]], 2), RIM, line=False)
    c.part(ring(pts, 2), HOT if t > 0.55 else PUS, line=False)
    if r > 1.6:
        c.dots([(x - r * 0.35, y - r * 0.45)], "#f6f0cc")


def sack(c, x, y, r, t, hang=0.0):
    """크게 매달린 고름 주머니. 얇은 막 밑에 핏줄이 돌고, 부풀면 속이 달아오른다"""
    r = r * (1 + 0.5 * t)
    pts = [(x + math.cos(a) * r * 0.94 + hang * max(0.0, math.sin(a)), y + math.sin(a) * r * (1.12 if math.sin(a) > 0 else 0.9)) for a in [k / 12 * math.tau for k in range(12)]]
    m = c.part(ring(pts, 3), HOT if t > 0.6 else PUS, forms=[(x - r * 0.2, y - r * 0.2, r * 1.2, r * 0.7)])
    for k in range(3):
        a = 0.5 + k * 1.9 + r
        c.line([(x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.9), (x + math.cos(a + 0.6) * r * 0.5, y + math.sin(a + 0.6) * r * 0.5), (x + math.cos(a + 0.3) * r * 0.1, y + math.sin(a + 0.3) * r * 0.2)], "#9a3a24" if t > 0.6 else "#7a4a26", 1, m)
    c.dots([(x - r * 0.4, y - r * 0.45), (x - r * 0.4 + 1, y - r * 0.45)], "#fbf6d4")


def heat(c, on, pts, t):
    """살 밑에서 붉게 달아오른 핏줄. 폭발 좀비의 표시다"""
    m = c.stroke(pts) & on
    c.px[m] = (236, 96, 44) if t > 0.4 else (176, 44, 40)
    if t > 0.65:
        u = np.roll(m, 1, 0) & on
        c.px[u] = (255, 206, 110)


def draw(c, m, s, arms, i, look=None):
    """c: Beast. m: 자세가 잡힌 뼈대. look 은 누웠을 때 머리만 돌리는 각도"""
    L = s["bloat"]
    t = m.swell
    d = LOOKS[L]
    big = 1.0 + 0.3 * t
    (hx, hy), (nx, ny), (sx, sy) = m.hip, m.neck, m.shoulder
    dx, dy = nx - hx, ny - hy
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    limb = 1.0 + d["grow"][1] * t
    ab, lb = limb * d["arm"], limb * d["leg"]
    swing = m.legs[0][1][0] - m.legs[1][1][0]
    jig = 0.9 * math.sin(swing * 0.35 + 0.8) if abs(swing) > 3 else 0.0
    shake = (0.9 * math.sin(t * 90) if t > 0.3 else 0.0)

    def on(k, f):
        return (hx + dx * k - uy * f + shake, hy + dy * k + ux * f)
    skin = Skin(dye(d["skin"]).ramp, taut, 3 + L, 0.16)
    dark = Skin(dye(d["skin"], True).ramp, taut, 13 + L, 0.16)
    near = Skin((skin.ramp * 1.06 + 4).clip(0, 240), taut, 23 + L, 0.16)
    cloth = dye(d["shirt"], False, "plain" if L == 2 else "wear", 4 + L, d["skin"])  # 조끼에 살 구멍이 나면 터진 살로 보인다
    jean = [dye(d["pants"], f, "wear", 7 + L, d["skin"]) for f in (False, True)] if d["pants"] else [skin, dark]

    def arm(k, off, ink, front):
        a, b = arms[k]
        o = (sx + off + shake, sy + 2.5)
        e = polar(o, a, 11.0)
        w = polar(e, b, 10.0)
        if front:
            c.shadow(c.mask(tube([o, e, w], [5.8 * ab, 4.4 * ab, 3.0], 5, True)), 2, 1.1)
        for kind, poly in dorsal(w, b, 4.2, 0.55, 0.8, 0.3):
            if kind in ("knuckle", "joint"):
                continue
            c.part(poly, BONE if kind == "nail" else ink, line=kind != "nail")
        p = c.part(tube([polar(o, a, -2), o, lerp(o, e, 0.55), e, lerp(e, w, 0.4), w], [4.6 * ab, 5.8 * ab, 5.3 * ab, 4.0 * ab, (5.0 * ab, 5.0 * ab), 3.0], 6, True), ink)
        c.crease([polar(e, b + 1.57, -3.6), polar(e, b + 1.57, 3.4)], p, 1.2)  # 접힌 살
        if front:
            q = lerp(e, w, 0.42)
            if L == 1:  # 팔뚝에 늘어진 주머니
                sack(c, q[0] + 1.4, q[1] + 1.5, 5.2, min(1.0, t * 1.7), -jig)
            elif t > 0.2:
                boil(c, q[0] + 1, q[1], 1.5, t)
            far_ = (0.8, 0.46, 0.24)[L]  # 솔기가 터진 소매
            if L < 2:
                c.part(tube([polar(o, a, -3.4), o, lerp(o, e, far_)], [5.0 * ab, 6.4 * ab, 6.0 * ab], 5, True), cloth)
        return w, b

    def leg(k, ink, tone):
        knee, foot, a = m.legs[k]
        o = (hx + (1.2 if k == 0 else -1.2) + shake * 0.5, hy)
        heel = max(-0.9, min(0.2, a)) * 0.55
        cs, sn = math.cos(-heel), math.sin(-heel)

        def f(x, y):
            return (foot[0] + x * cs - y * sn, foot[1] + x * sn + y * cs)
        shoe = dye(d["boot"], k == 1, "plain") if d["boot"] else tone
        c.part(ring([f(-3.0, -1.5), f(-3.4, 1.2), f(-2.4, 2.4), f(3, 2.4), f(7.6, 2.4), f(8.2, 1.2), f(6.4, -0.6), f(2, -2.6)], 3), shoe)
        if not d["boot"]:
            for x in (5.4, 7.2):
                c.crease([f(x, 0.4), f(x, 2.0)], None, 1.6, 0)
        p = c.part(tube([o, lerp(o, knee, 0.5), knee, lerp(knee, foot, 0.4), lerp(knee, foot, 0.9)], [7.4 * lb, 6.8 * lb, 5.0 * lb, (4.8 * lb, 5.2 * lb), 3.0], 6, True), ink, forms=[(*lerp(o, knee, 0.4), 6, 2.0)])
        c.crease([(knee[0] - 4, knee[1] + 1), (knee[0] + 4, knee[1] + 1.6)], p, 1.2)
        if d["pants"]:  # 부푼 종아리에 바짓단이 터졌다
            q = lerp(knee, foot, 0.5)
            c.part(tube([lerp(knee, foot, 0.42), lerp(knee, foot, 0.66), lerp(knee, foot, 0.94)], [5.0 * lb, 4.6 * lb, 3.0], 5, True), tone)
            for j in range(4):
                c.fill([(q[0] - 4.6 + j * 2.6, q[1] - 2), (q[0] - 2.6 + j * 2.6, q[1] - 2), (q[0] - 3.4 + j * 2.6, q[1] + 1.4 + j % 2)], ink.ramp[1])
    arm(1, 3.4, dark, False)
    leg(1, jean[1], dark)
    if L == 1:  # 뒤로 늘어진 환자복
        c.part(ring([on(0.4, -8), on(0.0, -11), on(-0.5, -11.5 + jig), on(-0.7, -6), on(-0.55, 2), on(0, 4)], 3), dye(d["shirt"], True, "wear", 9, d["skin"]))
    leg(0, jean[0], skin)
    if L == 0:  # 등에 진 찌그러진 가스통
        a_, b_ = on(1.16, -11.5), on(0.0, -13.5)
        q = c.part(tube([a_, lerp(a_, b_, 0.5), b_], [5.4, 5.6, 5.4], 5, True), dye("#8f959c", False, "plain"))
        c.fill([on(0.78, -20), on(0.78, -5), on(0.52, -5), on(0.52, -20)], "#b83228", q)
        c.fill([on(0.78, -20), on(0.78, -5), on(0.72, -5), on(0.72, -20)], "#e05a40", q)
        c.wound(*on(0.3, -14), 1.6, q, 1.0, 5, 0, False)
        x, y = on(1.42, -11.5)
        c.part([(x - 2.6, y + 1.6), (x - 2.6, y - 2.0), (x + 2.6, y - 2.0), (x + 2.6, y + 1.6)], dye("#6c7278", False, "plain"))
        c.fill([(x - 0.8, y - 3.6), (x + 1, y - 3.6), (x + 1, y), (x - 0.8, y)], "#c8a040")
        for k in range(int(3 * min(1.0, t * 2))):  # 새어 나오는 김
            c.dots([(x + 2 + k * 2, y - 4 - k * 2)], "#d8dce0", 2)
    if L == 1:  # 등에 매달린 고름 주머니
        for j, (u, v, r) in enumerate(((0.36, -11, 4.4), (0.7, -12.5, 6.0), (1.06, -8.4, 5.0))):
            sack(c, *on(u, v), r, max(0.0, min(1.0, t * 2.2 - j * 0.4)), jig * 0.8)
    # 몸통: 굽은 등의 혹에서 처진 배까지 한 덩어리
    g = 1.0 + d["grow"][0] * t
    M, X, Y = d["mid"], d["rx"] * g, d["ry"] * g / n  # 몸통은 터질 듯한 공 하나다

    def at(u, v):
        """공 안의 자리. u: 앞(1)뒤(-1), v: 위(1)아래(-1)"""
        return on(M[0] + v * Y - 0.05 * jig * max(0.0, u), M[1] + u * X)
    ball = [at(math.cos(q) * (1 + 0.05 * math.sin(2 * q + 0.6)), math.sin(q) * (1.0 if math.sin(q) < 0 else 0.96)) for q in [k / 20 * math.tau for k in range(20)]]
    b = c.part([ring(ball, 2), ring([on(1.12, -4), on(0.9, -8), on(0.5, -8), on(0.5, 8), on(0.9, 8), on(1.1, 6)], 3)], skin, forms=[(*at(0.25, -0.1), 17 * g, 11), (*at(-0.45, 0.3), 9 * g, 4)])
    c.crease([at(0.75, 0.62), at(0.35, 0.5), at(0.0, 0.62)], b, 1.3)  # 가슴 밑으로 접힌 살
    c.crease([at(0.75, -0.72), at(0.3, -0.84), at(-0.4, -0.76)], b, 1.3)
    x, y = at(0.9, -0.12)  # 밀려 나온 배꼽
    c.part(ring([(x - 1.8, y - 1.4), (x + 1.2, y - 1.6), (x + 1.8, y + 1), (x - 1.4, y + 1.6)], 2), skin, line=False)
    if d["pants"]:  # 허리띠는 배 밑에 파묻혔다
        c.part([at(-1.2, -0.42), at(-0.7, -0.6), at(0.0, -0.8), at(0.7, -0.74), at(0.9, -1.2), at(-1.2, -1.2)], jean[0], on=b)
    if d["top"] == "gas":  # 단추가 터져 배가 튀어나온 작업복
        q = c.part([on(1.3, -12), at(-1.3, 1), at(-1.3, -1.1), at(-0.3, -1.1), at(-0.12, -0.6), at(-0.2, -0.1), at(0.0, 0.4), at(0.3, 0.72), at(0.62, 0.86), on(1.3, 7)], cloth, on=b)
        c.crease([at(0.0, 0.8), at(-0.3, 0.1), at(-0.36, -0.7)], q, 1.2)
        for u, v in ((0.14, 0.52), (-0.02, 0.16), (-0.14, -0.3)):
            c.dots([at(u, v)], "#d8c890", 1)
        c.fill([at(-0.75, 0.5), at(-0.3, 0.55), at(-0.32, 0.36), at(-0.75, 0.32)], "#e8e4d4", q)  # 등판의 글씨 띠
        c.crease([at(0.62, -0.96), at(0.2, -0.9)], b, 1.2)
        for u, v in ((-0.5, 0.86), (-0.62, 0.1), (-0.4, -0.5)):  # 등에서 옆구리로 당겨진 주름
            c.crease([at(u, v), at(u + 0.2, v - 0.1), at(u + 0.34, v - 0.3)], q, 1.4, 0.9)
        c.crease([at(-0.98, 0.2), at(-0.7, -0.2), at(-0.66, -0.95)], q, 1.0, 0.5)  # 박음질
        z = [at(-0.36, 0.1), at(0.0, 0.14), at(-0.04, -0.14), at(-0.38, -0.18)]  # 덮개 달린 주머니
        c.line([z[0], z[3], z[2]], "#22345c", 1, q)
        c.line([z[0], z[1]], "#8fb0dc", 1, q)
        c.dots([at(-0.18, 0.06)], "#d8c890")
        for u, v in ((-0.16, -0.62), (-0.3, -0.98), (0.02, 0.3)):  # 터진 자락의 실밥
            x, y = at(u, v)
            c.line([(x, y), (x + 2, y + 2.4)], "#7f9ccc", 1)
        # 어깨에 멘 끈
        c.line([on(1.02, -8), on(0.96, 2), at(0.1, 0.6)], "#2a2620", 2)
    elif d["top"] == "tank":  # 배 위로 말려 올라간 러닝셔츠
        q = c.part([on(1.3, -12), at(-1.3, 0.9), at(-1.3, -0.06), at(-0.85, 0.05), at(-0.6, -0.08), at(-0.3, 0.12), at(0.0, 0.04), at(0.3, 0.22), at(0.6, 0.16), at(0.9, 0.36), at(1.3, 0.3), at(1.2, 1.0), on(1.0, 6), on(0.86, 3), on(1.3, 0)], cloth, on=b)
        for u, v in ((-0.7, 0.7), (-0.2, 0.75), (0.35, 0.72)):  # 팽팽하게 당겨진 주름
            c.crease([at(u, v), at(u + 0.12, v - 0.25), at(u + 0.34, v - 0.45)], q, 1.0)
        c.wound(*at(0.5, 0.62), 1.4, None, 1.2, 4, 3)
    elif d["top"] == "gown":  # 단추가 터져 앞이 벌어진 줄무늬 환자복
        q = c.part([on(1.3, -12), at(-1.3, 1), at(-1.3, -0.85), at(-0.7, -0.8), at(-0.35, -0.95), at(-0.1, -0.5), at(0.08, 0.0), at(0.3, 0.42), at(0.62, 0.74), on(1.3, 7)], cloth, on=b)
        for k in range(11):
            c.line([at(-1.2, 1.0 - k * 0.19), at(-0.4, 0.94 - k * 0.19), at(0.7, 1.04 - k * 0.19)], "#4f7896", 1, q)
        c.crease([at(0.3, 0.7), at(0.0, 0.1), at(-0.2, -0.5)], q, 1.2)
        c.wound(*at(-0.5, -0.2), 1.8, None, 1.2, 8, 4)
        for u in (-0.55, -0.25, 0.0):  # 너덜너덜한 밑단
            x, y = at(u, -0.86)
            c.part([(x - 1.6, y - 1), (x + 1.6, y - 1), (x + 0.4 + jig, y + 4.4)], cloth, line=False)
        c.dots([at(0.42, 0.62), at(0.2, 0.26)], "#e8e4d8", 1)
    else:  # 부푼 몸을 조인 구명조끼: 두툼한 칸이 층층이 쌓이고 검은 띠와 버클이 조인다
        q = c.part([on(1.3, -12), at(-1.3, 1), at(-1.3, -0.42), at(0.0, -0.52), at(1.3, -0.38), at(1.3, 1), on(1.3, 7), on(0.94, 3)], cloth, on=b, forms=[(*at(0.2, 0.3), 12, 7)])
        rows = [0.98, 0.5, 0.02, -0.5]
        for k in range(3):  # 부력재 칸: 위는 밝고 아래 골은 어둡다
            for u0, u1 in ((-1.2, -0.38), (-0.3, 0.3), (0.38, 1.2)):
                hi, lo = rows[k] - 0.07, rows[k + 1] + 0.07
                r = c.mask([at(u0, hi), at(u1, hi), at(u1, lo), at(u0, lo)]) & q
                top = r & ~np.roll(r, 1, 0)
                low = r & ~np.roll(r, -1, 0)
                c.px[top] = (250, 164, 88)
                c.px[low] = (150, 58, 22)
            c.line([at(-1.2, rows[k]), at(0, rows[k] - 0.03), at(1.2, rows[k])], "#5e2410", 1, q)
        for u in (-0.34, 0.34):
            c.line([at(u, 1.0), at(u, -0.5)], "#5e2410", 1, q)
        for v in (0.72, -0.2):  # 폭이 넓은 반사띠
            z = c.stroke([at(-1.1, v), at(0.0, v - 0.04), at(1.1, v)]) & q
            c.px[z] = (236, 234, 214)
            c.px[np.roll(z, 1, 0) & q] = (168, 170, 168)
        z = c.stroke([at(-1.1, 0.26), at(0.0, 0.22), at(1.1, 0.26)]) & q  # 허리를 조인 검은 띠
        z |= np.roll(z, 1, 0) & q
        c.px[z] = (28, 29, 36)
        c.fill([at(0.44, 0.36), at(0.66, 0.36), at(0.66, 0.08), at(0.44, 0.08)], "#a9aeb6")
        c.dots([at(0.54, 0.24)], "#2a2c34")
        edge = q & ~np.roll(q, -1, 0)
        c.px[edge] = (44, 20, 16)  # 배 위로 말려 올라간 밑단
        for u in (-0.5, 0.42):  # 어깨끈
            z = c.stroke([at(u, 0.98), at(u * 1.1, 0.5)]) & q
            c.px[z | (np.roll(z, 1, 1) & q)] = (28, 29, 36)
        for u, v, long in ((-0.5, 0.95, 9), (0.1, 0.5, 7), (-0.9, 0.3, 8)):  # 걸린 물풀
            x, y = at(u, v)
            for k in range(long):
                c.dots([(x + 1.2 * math.sin(k * 0.9 + u * 9 + i * 0.3), y + k)], "#2f4a3a" if k % 3 else "#54705a", 1 + (k % 4 == 1))
    # 살이 갈라진 자리: 부풀수록 틈이 벌어진다
    cuts = [[((0.9, 0.3), (0.62, 0.1), (0.72, -0.2), (0.4, -0.42)), ((0.5, -0.76), (0.1, -0.6), (-0.1, -0.76)), ((0.34, 0.5), (0.24, 0.1), (0.34, -0.12))],
            [((0.8, 0.0), (0.5, -0.2), (0.6, -0.5)), ((0.1, -0.7), (-0.2, -0.5), (-0.5, -0.66))],
            [((0.7, -0.6), (0.3, -0.72), (-0.1, -0.6)), ((-0.6, -0.56), (-0.3, -0.76), (0.0, -0.8))]][L]
    for pts in (((0.96, 0.05), (0.7, 0.16), (0.5, 0.02), (0.3, 0.16)), ((0.8, -0.5), (0.6, -0.36), (0.44, -0.6), (0.2, -0.5)), ((0.7, 0.62), (0.56, 0.4), (0.62, 0.22))):
        heat(c, c.a & b if L != 2 else c.a & b & ~q, [at(*p) for p in pts], t)
    for j, pts in enumerate(cuts):
        w = 0.55 + 2.0 * max(0.0, min(1.0, t * 2.2 - j * 0.45))
        line = [at(*p) for p in pts]
        c.part(tube(line, [0.4] + [w] * (len(line) - 2) + [0.4], 4), SPLIT, line=False)
        if t > 0.45 + j * 0.12:
            c.part(tube(line, [0.2] + [w * 0.5] * (len(line) - 2) + [0.2], 4), HOT, line=False)
    # 고름 물집: 등과 배에 큰 것, 둘레에 작은 것. 차례로 부푼다
    order = [[(0.72, -0.5, 1.6), (0.42, 0.34, 1.3)], [(0.7, -0.3, 2.6), (0.3, -0.62, 1.8), (0.86, 0.3, 1.5)], [(0.62, -0.74, 1.2)]][L]
    for j, (u, v, r) in enumerate(order):
        boil(c, *at(u, v), r, max(0.0, min(1.0, t * 2.0 - j * 0.12)))
    head(c, m, d, skin, i, look, t, big, on)
    arm(0, -4.6, near, True)
    if L == 2:
        for j in range(4):
            u = -0.7 + j * 0.46
            x, y = at(u, -0.98)
            c.dots([(x, y + (i * 3 + j * 7) % 16)], "#a8ccd8" if j % 2 else "#7ea6b8", 1)


def head(c, m, d, skin, i, look, t, big, on):
    """턱과 목이 한 덩어리로 부은 머리"""
    x, y = m.skull
    y += 1.6
    x += 1.4
    flat = c.turned
    c.part(tube([on(0.92, 0), on(1.08, 1.4), (x - 1, y + 3)], [(7.0, 6.6), (6.2 * big * d["neck"], 5.6 * big * d["neck"]), (4.8 * d["neck"], 5.0)], 5, True), skin, line=False)  # 부은 목덜미
    if look is not None:
        c.turn(look, 0.0, 0.0, (x, y)) if flat is None else _nested(c, flat, look, (x, y))
    k = 1.0 + 0.1 * t
    jaw = 1.6 if i in (8, 9) or t > 0.3 else 0.6

    def h(*pts):
        return [(x + a * k, y + b * k) for a, b in pts]
    c.fill(h((0, 1.4), (5.4, 1.0), (5.0, 3 + jaw), (0.6, 3 + jaw)), "#2a0a10")
    p = c.part(ring(h((-2.6, 1.6), (0.6, 2.4 + jaw), (4.6, 2.0 + jaw), (5.6, 3.4 + jaw), (4.4, 5.4 + jaw), (0.4, 5.8 + jaw), (-3.4, 4.6)), 3), skin)  # 늘어진 아래턱
    c.part(ring(h((-5.0, 1), (-5.2, -2.6), (-3.2, -5.6), (0.4, -6.4), (3.4, -5.2), (4.6, -2.8), (5.8, -0.4), (5.4, 1.6), (1.0, 2.0), (-1.6, 3.4), (-4.0, 3.2)), 3), skin, forms=[(*h((1.6, 0.2))[0], 3, 1.2)])
    for a in (1.4, 2.8, 4.2):
        c.dots(h((a, 1.8)), "#efe6c8")
        c.dots(h((a + 0.4, 2.2 + jaw)), "#cfc3a2")
    c.fill(ring(h((1.2, -2.6), (3.2, -3.0), (3.8, -1.4), (1.8, -0.8)), 3), "#1c0e12")
    c.dots(h((2.8, -1.9)), "#ffe06a", 1)
    c.dots(h((3.4, -1.9)), "#fff6c0", 1)
    for a, b in (((-3.6, -5.0), (-6.0, -1.6)), ((-2.2, -6.0), (-5.6, -4.6)), ((-0.4, -6.4), (-3.0, -7.4)), ((-4.8, -3), (-6.0, 1))):  # 몇 가닥 남은 머리
        c.line(h(a, b), d["hair"])
    if d["top"] == "gas":  # 챙 모자
        ink = dye("#2c4474", False, "plain")
        c.part(ring(h((-5.6, -1.6), (-5.4, -5), (-2.6, -7.8), (1.4, -7.8), (4.2, -5.4), (4.4, -3.8)), 3), ink)
        c.part(h((2.4, -4.6), (9.4, -4.4), (9.2, -3.2), (3, -3)), dye("#c23a30", False, "plain"))
    if d["top"] == "life":  # 젖어서 이마와 목에 붙은 머리
        c.part(ring(h((-5.4, 1.6), (-5.6, -3), (-3.2, -6.4), (0.6, -7.0), (3.6, -5.6), (3.0, -3.6), (1.6, -4.6), (0.4, -2.8), (-1, -4), (-2.4, -1.2), (-3.4, -1.4), (-3.8, 3.4)), 3), dye(d["hair"], False, "plain"))
    if d["top"] == "gown":  # 목덜미와 뺨의 주머니
        sack(c, *h((-3.6, 4.4))[0], 3.6, min(1.0, t * 1.9))
        boil(c, *h((1.6, 3.0))[0], 1.3, t)
    elif d["top"] == "life":  # 입과 옷에서 물이 떨어진다
        a_ = 0.5 + 0.5 * math.sin(i * 0.8)
        c.dots([(h((4.4, 5))[0][0], h((4.4, 5))[0][1] + 2 + 9 * a_)], "#a8ccd8", 1)
    c.turned = flat


def _nested(c, flat, look, at):
    """누운 몸에서 머리만 돌린다: 몸이 돌아간 자리 위에 머리를 놓고 제 각도로 다시 돌린다"""
    q = c.at(at)
    c.turned = (math.cos(look), math.sin(look), q[0] - at[0], q[1] - at[1], *at)
