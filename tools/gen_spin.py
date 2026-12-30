"""참수 도끼 휠윈드(art/spin.png). 두 팔을 뻗어 도끼에 끌려 도는 몸을 24방향으로 그린다. 둘째 단은 방탄조끼를 입은 몸.

몸의 자리는 (앞, 오른손 쪽, 위아래)로 정하고 한 바퀴 돌려 화면에 놓는다. 0번은 오른쪽을 보고, 번호가 늘수록 우리 쪽을 지나 왼쪽으로 돈다."""
import math
from pathlib import Path

import numpy as np
from PIL import Image

import fight
from armory import S, shrink
from gen_sprites import BOOTS, EYE, GLOVE, JACKET, JEANS, RUBBER, SKIN, SLEEVE, TAIL, TAIL_IN, WEB
from pixel import Canvas, Mat
from wear import PLATE, POUCH

N, COLS = 24, 8
W, H, OX, OY = 168, 104, 84, 86
FLAT = 0.42  # 바닥과 나란한 원이 납작해 보이는 정도 (actors.gd 의 _spin 과 같다)
HAIR = Mat("#2c2420")
RED = Mat("#a83028")
BELT = Mat("#4a3a28")
GRIP = 12.0  # 손이 닿는 거리


def frame(i, vest):
    q = i / N * math.tau
    ca, sa = math.cos(q), math.sin(q)

    def at(f, s, y):
        depth = f * sa + s * ca
        return (f * ca - s * sa, y + depth * 0.22)

    def deep(f, s):
        return f * sa + s * ca
    c = Canvas(W, H, OX, OY)
    parts = []

    def put(f, s, draw):
        parts.append((deep(f, s), draw))
    # 다리: 무릎을 굽히고 벌려 디딘다
    for side, ff in ((1, 9.5), (-1, -8.0)):
        hip, knee, foot = at(-1, side * 2.6, -21), at(ff * 0.55 + 4.5, side * 5.2, -12.5), at(ff, side * 6.0, -2.4)
        toe = at(ff + 4.6, side * 6.6, -1.6)
        heel = at(ff - 1.2, side * 6.0, -1.6)

        def leg(hip=hip, knee=knee, foot=foot, toe=toe, heel=heel):
            c.limb(hip, knee, 3.6, 2.8, JEANS)
            c.limb(knee, foot, 2.6, 2.0, JEANS)
            c.limb((foot[0], foot[1] - 2.6), foot, 2.2, 2.2, BOOTS)
            c.limb(heel, toe, 2.0, 1.7, BOOTS)
            c.dot(knee[0] - 1, knee[1] - 1, "#5a5e68", 2, 1)
        put(ff * 0.6, side * 5, leg)
    legs = [d for _, d in sorted(parts, key=lambda p: p[0])]
    parts.clear()
    # 원심력으로 퍼진 코트 자락
    hem = []
    for k in range(28):
        w = k / 28 * math.tau
        r = 12.5 + 1.8 * math.sin(w * 4 + q * 2) + 1.2 * math.sin(w * 7)
        hem.append((math.cos(w) * r - 1.5 * ca, -13.5 + 1.2 * math.sin(w * 4 + q * 2 + 1) + math.sin(w) * r * 0.3))
    inner = [(x * 0.86, y - 0.4) for x, y in hem]
    waist = [(math.cos(k / 14 * math.tau) * 5.4 - 1.0 * ca, -25 + math.sin(k / 14 * math.tau) * 1.6) for k in range(14)]
    lean = 5.5  # 도끼 반대쪽으로 젖힌다
    chest0, chest1 = (-1.0, -23.5), (-lean * 0.8, -35.5)

    def skirt_back():
        c.poly(inner, TAIL_IN, 0.3)

    def skirt():
        pts = [p for p in hem if p[1] > -15.5 or abs(p[0]) > 9]
        left, right = min(hem, key=lambda p: p[0]), max(hem, key=lambda p: p[0])
        low = sorted([p for p in hem if p[1] >= min(left[1], right[1]) - 0.6], key=lambda p: p[0])
        c.poly([(-5.4 - ca, -26), (5.4 - ca, -26), right, *reversed(low), left], TAIL, 0.6)
        for k in range(9):  # 주름
            w = (k + 0.5) / 9 * math.tau + q
            if math.sin(w) > 0.1:
                x = math.cos(w)
                c.line((x * 5.2 - ca, -22.5), (x * 11.4 - 1.5 * ca, -14.6 + math.sin(w) * 3.4), "#2a3422", 0.6)

    def torso():
        a, b = at(*[chest0[0], 0, chest0[1]]), at(chest1[0], 0, chest1[1])
        wide = 2.6 * abs(sa)
        for o in (-1, 1):
            c.limb((b[0] + o * wide, b[1]), (a[0] + o * wide * 0.6, a[1]), 5.4, 4.6, JACKET, o < 0 and wide > 1)
        # 조끼와 주머니: 몸통을 감은 자리를 돌려 앞에 온 것만 그린다
        front = PLATE if vest else WEB
        for k in range(-16, 17):
            w = k / 16 * (math.pi if vest else 1.25)
            f, s = math.cos(w) * 5.6, math.sin(w) * 7.4
            if deep(f, s) > 0.4:
                p, r = at(f - 1.6, s, -26.2), at(f - 4.0, s, -36.0 if vest else -34.0)
                c.line(p, r, tuple(front.ramp[2 if deep(f, s) > 3.4 else 1]), 1.6)
        for k in (-1.0, -0.5, 0.0, 0.5, 1.0) if vest else (-0.95, -0.5, 0.0, 0.5, 0.95):
            f, s = math.cos(k) * 6.0, math.sin(k) * 7.8
            if deep(f, s) > 1.0:
                p = at(f - 2.0, s, -30.4)
                c.poly([(p[0] - 1.2, p[1]), (p[0] + 1.2, p[1]), (p[0] + 1.2, p[1] + 4.4), (p[0] - 1.2, p[1] + 4.4)], POUCH if vest else Mat("#6d6a4a", spread=0.8), 0.7)
                c.dot(p[0] - 0.8, p[1] + 1.2, "#6d7a8e" if vest else "#c8b878", 1, 1)
        for s in (-4, 4):  # 어깨끈
            for f in (5.0, -4.6):
                if deep(f, s) > 0.6:
                    c.line(at(f - 3.4, s, -38.4), at(f - 3.0, s, -31.5), "#1a1e26" if vest else "#23261f", 1.4)
        for k in range(22):
            w = k / 22 * math.tau
            f, s = math.cos(w) * 5.0, math.sin(w) * 5.4
            if deep(f, s) > -0.5:
                p = at(f - 1, s, -25.0)
                c.dot(p[0] - 1, p[1], tuple(BELT.ramp[3 if k % 3 else 1]), 2, 2)
        if deep(5, 0) > 2:
            p = at(4.4, 0, -25.4)
            c.dot(p[0] - 1, p[1], "#c0a860", 2, 2)

    def neck():
        p = at(-lean, 0, -40.0)
        if sa < 0.35:  # 내린 후드
            b = at(-lean - 3.2, 0, -39.0)
            c.limb((b[0] - 1.8 * abs(sa), b[1]), (b[0] + 1.8 * abs(sa), b[1] + 0.8), 2.9, 2.7, Mat("#46552f"))
        c.limb((p[0] - 1.8, p[1] + 0.4), (p[0] + 1.8, p[1] + 0.4), 1.8, 1.8, RED)
        if sa > -0.3:
            c.limb(at(-lean + 2.4, 0.8, -39.6), at(-lean + 3.0, 1.4, -36.6), 1.4, 0.8, RED)

    def head():
        x, y = at(-lean - 0.6, 0, -46.0)
        c.limb((x, y + 1.6), (x, y + 2.2), 3.7, 3.3, SKIN)
        c.limb((x - 0.3 * ca, y - 1.4), (x - 0.3 * ca, y), 4.5, 4.4, HAIR)
        if sa > -0.55:
            mx = x + 1.9 * ca
            wide = 3.1 if sa > 0.3 else 2.9
            c.limb((mx, y + 0.2 + 0.4 * sa), (mx, y + 2.6), wide, 2.7, RUBBER)
            for w in (-0.62, 0.62):
                f, s = math.cos(w) * 4.0, math.sin(w) * 4.0
                if deep(f, s) > -1.0:
                    p = (x + f * ca - s * sa, y + 0.2 + deep(f, s) * 0.12)
                    c.limb(p, (p[0] + 0.2, p[1]), 1.75, 1.75, Mat("#1b1d24", spread=0.7), False)
                    c.dot(p[0] - 0.9, p[1] - 0.8, EYE, 2, 2)
                    c.dot(p[0] - 0.9, p[1] - 0.8, "#f4fffb", 1, 1)
            p = (x + 4.3 * ca, y + 3.6 + 0.6 * sa)
            c.limb(p, (p[0] + 0.9 * ca, p[1] + 0.4), 1.8, 1.7, Mat("#454a50", spread=0.8))
            c.dot(p[0], p[1], "#14161a", 1, 1)
        else:
            c.line((x - 3.6, y - 0.2), (x + 3.6, y - 0.2), "#17181d")  # 뒤통수의 머리끈
            c.line((x - 3.2, y + 2.2), (x + 3.2, y + 2.2), "#17181d")
            c.dot(x - 0.5, y - 0.2, "#8a9098", 2, 1)

    hands = [(GRIP, 0.6, -31.5), (GRIP + 5.0, -0.6, -31.8)]

    def arm(side):
        s = at(-lean * 0.8 + 0.6, side * 6.4, -36.6)
        h = at(*hands[0 if side > 0 else 1])
        e = ((s[0] + h[0]) / 2, (s[1] + h[1]) / 2 + 1.6)
        c.limb(s, e, 2.6, 2.1, SLEEVE)
        c.limb(e, h, 2.1, 1.8, SLEEVE)
        c.limb(h, (h[0] + 0.3, h[1]), 2.1, 2.0, GLOVE)

    def axe():
        im, u0, v0 = fight.blade("axe2")
        big = 1.0 + 0.12 * sa  # 가까우면 크고 멀면 작다
        hx, hy = at(*hands[0])
        k = 4
        # 무기의 (u, v) -> 화면: 자루는 앞으로, 날은 도는 쪽으로 눕는다
        ux, uy, vx, vy = ca * big, sa * FLAT * big, -sa * big, ca * FLAT * big
        # 옆으로 볼 때 날이 종잇장이 되지 않게 조금 세운다
        vy += 0.34 * big
        det = ux * vy - uy * vx
        if abs(det) < 0.16:
            vy += 0.16 * (1 if det >= 0 else -1) / (ux if abs(ux) > 0.3 else 1)
            det = ux * vy - uy * vx
        ia, ib, ic, id_ = vy / det, -vx / det, -uy / det, ux / det
        cx, cy = (hx + OX) * k, (hy + OY) * k
        m = (ia * S / k, ib * S / k, u0 + 8.0 * S - (ia * cx + ib * cy) * S / k, ic * S / k, id_ * S / k, v0 - (ic * cx + id_ * cy) * S / k)
        page = im.transform((W * k, H * k), Image.AFFINE, m, Image.BILINEAR)
        a = np.asarray(page, np.float32).copy()
        a[..., :3] = np.where(a[..., 3:4] > 0, a[..., :3] * 255.0 / np.maximum(1, a[..., 3:4]), 0)
        s = np.asarray(shrink(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (W, H), outline=0)).astype(float)
        on = s[..., 3] > 0
        dim = 1.0 if sa > -0.25 else 0.74
        c.px[on] = (s[on][:, :3] * dim).astype(np.uint8)
        c.a |= on
        c.tool = getattr(c, "tool", np.zeros_like(c.a)) | on
    order = [skirt_back, *legs, skirt]
    arms = [lambda: arm(1), lambda: arm(-1)] if ca < 0 else [lambda: arm(-1), lambda: arm(1)]
    if sa < -0.12:
        order = [axe, *arms, *order, torso, neck, head]
    elif sa < 0.3:
        order = [arms[0], *order, torso, neck, head, axe, arms[1]]
    else:
        order = [*order, torso, neck, head, axe, *arms]
    for d in order:
        d()
    return c.image()


if __name__ == "__main__":
    page = Image.new("RGBA", (W * COLS, H * (N // COLS) * 2))
    for v in range(2):
        for i in range(N):
            page.paste(frame(i, v == 1), (i % COLS * W, (i // COLS + v * (N // COLS)) * H))
    page.save(Path(__file__).parent.parent / "art/spin.png")
