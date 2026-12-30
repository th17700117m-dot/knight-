"""살아 있는 사람이 쓰러지는 모습. gen_sprites.py 의 hero 와 survivor 가 부른다.

자세 = (윗몸 숙임, 고개 숙임, 두 다리(허벅지, 무릎), 두 팔(위팔, 아래팔), 발밑에서 골반까지의 x, 먼 손이 바닥을 짚는 정도).
각도는 앞이 양수. 윗몸을 0.6 넘게 숙이면 몸 전체를 돌려 눕힌다."""
import math

from PIL import Image

from deaths import drop, film

STAND = [(0.21, 0.14), (-0.15, 0.13)]
HUG = [(-0.85, 1.25), (-0.6, 1.2)]  # 두 팔로 배를 감싼다


def solve(s, to, u, f, toward=1):
    """어깨 s에서 to를 짚는 팔의 두 각도. 팔꿈치는 뒤로 굽는다"""
    dx, dy = to[0] - s[0], to[1] - s[1]
    n = min(math.hypot(dx, dy), (u + f) * 0.995)
    a = math.atan2(dx, dy)
    k = math.acos(max(-1.0, min(1.0, (u * u + n * n - f * f) / (2 * u * n))))
    a -= k * toward
    e = (s[0] + math.sin(a) * u, s[1] + math.cos(a) * u)
    return a, math.atan2(to[0] - e[0], to[1] - e[1])


def poses(hang):
    """hang: 서 있을 때의 두 팔"""
    return film(
        (0, (0.05, 0.0, STAND, hang, 0.0, 0.0)),
        (3, (-0.16, 0.3, [(0.42, 0.35), (-0.32, 0.3)], [(0.5, 1.0), (0.9, 1.5)], -1.0, 0.0)),  # 휘청
        (6, (0.24, 0.35, [(-0.2, 0.45), (0.4, 0.5)], HUG, -3.0, 0.0)),  # 배를 움켜쥔다
        (9, (0.36, 0.45, [(0.38, 0.75), (-0.15, 0.6)], HUG, -4.0, 0.0)),
        (13, (0.3, 0.4, [(1.35, 1.5), (-0.12, 1.42)], HUG, -4.0, 0.0), drop),  # 한쪽 무릎
        (14, (0.44, 0.6, [(1.42, 1.62), (-0.12, 1.45)], HUG, -4.0, 0.0)),
        (18, (0.4, 0.5, [(1.35, 1.5), (-0.12, 1.42)], HUG, -4.0, 0.0)),
        (22, (0.42, 0.6, [(0.16, 1.7), (-0.06, 1.62)], HUG, -3.0, 0.0), drop),  # 두 무릎
        (23, (0.56, 0.75, [(0.2, 1.78), (-0.04, 1.7)], HUG, -3.0, 0.3)),
        (28, (0.78, 0.75, [(0.1, 1.68), (-0.1, 1.6)], [(-1.0, 1.0), (0.5, 0.2)], -3.0, 1.0)),  # 먼 손으로 바닥을 짚고 고개를 떨군다
    )


BREATHS = 12


def kneel_loop(hang):
    last = poses(hang)[-1]
    out = []
    for i in range(BREATHS):
        q = math.sin(i / BREATHS * math.tau)
        lean, nod, *rest = last
        out.append((lean - 0.035 * q, nod + 0.05 * math.sin(i / BREATHS * math.tau - 0.7), *rest))
    return out


def fall(hang):
    """주인공: 두 무릎을 꿇은 뒤 고개를 떨구고, 옆으로 돌며 앞으로 엎어진다"""
    head = poses(hang)[:24]
    return head + film(
        (0, head[-1]),
        (4, (0.5, 0.95, [(0.14, 1.7), (-0.06, 1.62)], [(0.0, 0.5), (0.1, 0.4)], -3.0, 0.0)),
        (6, (0.62, 1.0, [(0.12, 1.66), (-0.08, 1.6)], [(0.1, 0.3), (0.2, 0.3)], -3.0, 0.0)),
        (12, (1.5, 0.3, [(-1.2, 0.75), (-1.35, 0.55)], [(-0.9, -0.5), (1.1, 1.5)], -9.0, 0.0), drop),
        (13, (1.62, 0.1, [(-1.7, 0.35), (-1.85, 0.5)], [(-1.1, -1.0), (1.35, 1.75)], -10.0, 0.0)),
        (16, (1.55, 0.0, [(-1.57, 0.08), (-1.42, 0.3)], [(-1.1, -1.35), (1.45, 1.7)], -11.0, 0.0)),
        (20, (1.55, 0.0, [(-1.57, 0.06), (-1.42, 0.28)], [(-1.15, -1.4), (1.46, 1.72)], -11.0, 0.0)))[1:]


def draw(G, look, pose, extra=None):
    """G: gen_sprites 모듈의 이름들"""
    lean, nod, legs, arms, x, plant = pose
    turn = lean * max(0.0, min(1.0, (lean - 0.8) / 0.6))
    c = G["Canvas"](150, 150, 75, 75)
    back = lean - turn
    m = G["Man"](c, G["plan"](), [(a + turn, k) for a, k in legs], back, nod * 0.45)
    arms = [(a + turn, b + turn) for a, b in arms]
    p = m.p
    if plant > 0:
        s = (m.shoulder[0] + 1.5, m.shoulder[1] + 1.0)
        to = solve(s, (s[0] + 5.5, -2.6), p["uarm"], p["farm"], -1)
        a, b = arms[1]
        arms[1] = (a + (to[0] - a) * plant, b + (to[1] - b) * plant)
    c.ox, c.oy = 75 - m.hip[0], 75 - m.hip[1]
    if turn:
        c.turn(turn, m.hip)
    if plant > 0.5:  # 짚은 손은 펴서 바닥에 붙인다
        m.arm(*arms[1], look.sleeve, look.hand, off=1.5)
        c.limb((m.grip[0][0] - 0.6, m.grip[0][1] + 0.4), (m.grip[0][0] + 2.4, m.grip[0][1] + 0.9), 1.2, 0.9, look.hand)
    else:
        m.arm(*arms[1], look.sleeve, look.hand, off=1.5)
    if look.coat:
        G["coat_tail"](m, 0.1 + 0.25 * turn, 0.0, False)
    m.leg(1, look.pants, G["BOOTS"], pair=True)
    m.leg(0, look.pants, G["BOOTS"], pair=True)
    if look.coat:
        G["knee_pads"](m)
    m.body(look.jacket, look.pants)
    if look.coat:
        G["coat_tail"](m, 0.1 + 0.25 * turn, 0.0, True)
    if look.extra:
        look.extra(m)
    kept = c.turned
    c.turn(turn + max(0.0, nod - 0.1) * 0.8, m.skull)  # 고개를 떨구면 얼굴도 바닥을 본다
    look.head(m)
    c.turned = kept
    if look.coat:  # 고개를 숙여도 목덜미는 후드에 덮여 있다
        n, q, by = m.neck, m.skull, (-math.cos(back), -math.sin(back))
        c.limb((n[0] + by[0] * 3.0, n[1] + by[1] * 3.0 + 0.2), (q[0] + by[0] * 3.7 - math.sin(back) * 3.0, q[1] + by[1] * 3.7 + math.cos(back) * 3.0), 2.2, 1.6, G["Mat"]("#46552f", G["folds"](2, -0.9), seed=12))
    m.arm(*arms[0], look.sleeve, look.hand, off=-1.0)
    im = c.image()
    x0, y0, x1, y1 = im.getbbox()
    out = Image.new("RGBA", (72, 72))
    left = min(max(75 - 36 - round(x), x1 - 71), x0 - 1)
    out.paste(im, (-left, 70 - y1))
    return out
