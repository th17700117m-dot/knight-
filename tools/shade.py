"""20일 보스: 지하철의 어둠 속에서 불을 끄고 덮치는 검고 긴 놈. doctor.py의 종이로 평평하게 그린다. gen_sprites.py 가 부른다."""
import math

from doctor import Page, claw, foot, mid, polar, spike
from flat import Ink, ring

SKIN = Ink("#05050a", "#11111b", "#1f1f2d", "#3a3c50")
FAR = Ink("#04040a", "#0b0b14", "#161621", "#262736")
THORN = Ink("#0a0a12", "#23232f", "#3d3e4e", "#6a6c7e")

SIZE, FOOT = (220, 170), (110, 166)  # 두 팔을 다 뻗어도 잘리지 않는 칸

LOOK = {"L": "#4a4d64", "l": "#33354a", "b": "#1f1f2d", "s": "#11111b", "o": "#05050a", "R": "#ff2418", "r": "#9c1210", "Y": "#ffe0b0", "x": "#4a0a0e", "t": "#8c8678", "T": "#565248", "m": "#1c0408"}
# 뒤로 길게 늘어난 머리. 눈 둘만 타오르고 입은 귀밑까지 찢어졌다
HEAD = [
    "....LLLLL.........",
    "..LLlbbbbLLL......",
    ".LlbbbbbbbbbLL....",
    ".LbbbbbbbbbbbbL...",
    "LbbbbbbbbbbbbbbL..",
    "lbbbbbbsbboooobbL.",
    "lbbbbbssboxRRrobb.",
    ".bbbbbsbbxRYYRrob.",
    ".sbbbbsbboxRRRxrRb",
    ".sbbbssbbbooxxobRo",
    "..sbbssbbbbbbbbobb",
    "..ssbsbtobobbbbbb.",
    "...ssbbotmTmTotbo.",
    "...sssbbmtmtmtmto.",
    "....ssbbommmmmmm..",
    ".....ssbbTmTmTmT..",
    "......ssbbtbtbtb..",
    ".......sssbbbbb...",
]


def shade_cell(G, f, s_):
    c = Page(*SIZE, *FOOT)
    (legs, arms, lean, head_lean, _), _, _ = f
    m = G.Man(None, s_["plan"], legs, lean, head_lean)
    (x, y), s, n, k = m.hip, m.shoulder, m.neck, m.skull
    long = math.hypot(n[0] - x, n[1] - y)
    ax, ay = (n[0] - x) / long, (n[1] - y) / long

    def on(t, off):
        """허리에서 목으로 t, 등 쪽으로 off"""
        return (x + ax * long * t + ay * off, y + ay * long * t - ax * off)

    def ons(*p):
        return [on(*q) for q in p]

    def arm(a, b, ink, off):
        p = (s[0] + off, s[1] + 1)
        e = polar(p, a, 27)
        w = polar(e, b, 31)
        claw(c, w, b, 7.4 if ink is SKIN else 6.8, ink, 0.5, 1.7, 3, 0.3, THORN)
        spike(c, e, polar(e, a - 0.9, 5), polar(e, a - 1.1, 9), 2.0, THORN)  # 튀어나온 팔꿈치
        c.limb([p, mid(p, e, 0.4), e, mid(e, w, 0.3), w], [3.8, 3.4, 2.7, 2.9, 1.8], ink, 0.4, 1)

    def leg(i, ink):
        knee, ankle, a = m.legs[i]
        at = (x + (1 if i == 0 else -1), y)
        foot(c, ankle, a, ink, 1.5, THORN)
        c.limb([at, mid(at, knee, 0.4), knee, mid(knee, ankle, 0.3), ankle], [5.2, 4.8, 3.2, 3.4, 2.0], ink, 0.42, 1)
    arm(*arms[1], FAR, 1.5)
    leg(1, FAR)
    for i in range(5):  # 등뼈를 따라 솟은 가시
        t = 0.98 - i * 0.22
        o = on(t, 6.4 - abs(i - 1.5) * 0.5)
        l = 15 - abs(i - 1.2) * 2.2
        q = (o[0] + ay * l * 0.6 - ax * l * 0.1, o[1] - ax * l * 0.6 - ay * l * 0.1)
        spike(c, o, q, (q[0] + ay * l * 0.4 - ax * l * 0.5, q[1] - ax * l * 0.4 - ay * l * 0.5), 2.0, THORN)
    leg(0, SKIN)
    b = c.shape(ring(ons((-0.16, -4), (-0.14, 5), (0.1, 5.6), (0.36, 5.4), (0.66, 8.6), (0.94, 8), (1.1, 2.6), (1.04, -4), (0.8, -8.4), (0.5, -7.6), (0.24, -2.4), (0.0, -4)), 5), SKIN,
                dark=[ons((-0.3, -1), (0.2, 1), (0.5, -2), (0.8, -3), (1.2, -4), (1.2, -14), (-0.3, -14))],
                light=[ons((0.3, 4.2), (0.66, 7.2), (0.94, 6.6), (1.1, 2), (1.3, 6), (0.9, 14), (0.3, 10))])
    for i in range(5):  # 거죽에 달라붙은 갈비뼈
        t = 0.46 + i * 0.1
        c.line(ons((t, 4), (t + 0.045, -1), (t - 0.01, -6.4 + abs(i - 2) * 0.4)), SKIN.light, 1, b)
        c.line(ons((t - 0.035, 3.6), (t + 0.01, -1), (t - 0.045, -6)), SKIN.line, 1, b)
    c.limb([on(0.92, 1), mid(on(0.95, 1), k, 0.6), (k[0] - 2, k[1] + 3)], [4.6, 3.0, 3.0], SKIN, 0.4, 1)
    c.stamp(HEAD, LOOK, (k[0] - 8, k[1] - 10))
    arm(*arms[0], SKIN, -0.8)
    return c.image(rim="#55607c"), m.hit()


def shade(G):
    s = dict(plan=G.plan(thigh=26, shin=27, torso=33, uarm=27, farm=31, neck=7, head=(6.4, 8.2), rthigh=(5.4, 3.8), rshin=(3.6, 2.4), chest=9, waist=5.2, foot=10, hand=3.2),
             lean=0.45, stride=0.5, lift=0.8, knee=0.4, head_lean=0.1, arm=0.7, fore=0.5, arm2=0.4, fore2=0.2)
    made = G.many([(shade_cell, (G, f, s)) for f in G.upright(s, "boss20.png", 1)])
    G.HIT["boss20"] = [[h for _, h in made]]
    G.sheet([[im for im, _ in made]], "boss20.png")
