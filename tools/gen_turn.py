"""흑도 보통 베기(art/turn.png). 칼을 허리 뒤로 감았다가 온몸이 한 바퀴 돌며 가로로 벤다. gen_spin.py 처럼 몸을 실제로 돌려 그린다.

줄: 겨눈 높이 다섯(위에서 아래로), 그 아래 다섯 줄은 방탄조끼를 입은 몸. 칸: TIMES 의 때. 때와 칼끝이 지나간 길은 scripts/turns.gd 에 쓴다.
돌아간 각도(도)는 0이 앞, 양수면 우리 쪽이다. 뒤에서 우리 쪽을 지나 앞으로 베므로 각도는 줄어든다."""
import math
from pathlib import Path

import numpy as np
from PIL import Image

import fight
from armory import S, shrink
from gen_sprites import BOOTS, EYE, GLOVE, JACKET, JEANS, RUBBER, SKIN, SLEEVE, TAIL, TAIL_IN, WEB
from pixel import Canvas, Mat
from wear import PLATE, POUCH

W, H, OX, OY = 192, 128, 96, 100
FLAT = 0.27  # 가로로 누운 원이 납작해 보이는 정도 (actors.gd 의 _turn 과 같다)
HAIR, RED, BELT = Mat("#2c2420"), Mat("#a83028"), Mat("#4a3a28")
AIMS = [-46, -22, 0, 22, 46]
TIMES = [0.03, 0.07, 0.11, 0.16, 0.21, 0.25, 0.28, 0.305, 0.325, 0.345, 0.36, 0.38, 0.4, 0.42, 0.44, 0.46, 0.485, 0.51, 0.54, 0.575, 0.615, 0.66, 0.72, 0.79, 0.86, 0.93]

# 때, 몸, 머리, 칼(각도), 칼끝 들림, 골반 높이, 윗몸 숙임(칼 반대쪽), 앞으로 나간 거리, 다리 벌림, 자락 퍼짐, 손 거리
KEYS = [
    (0.0, 8, 0, 4, 34, 25.0, 1.5, 0.0, 9.5, 0.05, 9.0),
    (0.1, 42, 10, 110, 14, 22.6, -0.5, -2.0, 9.5, 0.0, 6.5),
    (0.2, 64, 14, 168, 3, 20.6, -2.6, -3.5, 10.5, 0.0, 6.5),
    (0.27, 52, 6, 160, 0, 20.2, -2.0, -1.0, 11.5, 0.2, 7.0),
    (0.32, 22, 0, 92, 0, 20.2, 1.0, 3.0, 12.0, 0.6, 10.5),
    (0.36, -14, -4, 4, 0, 20.4, 3.0, 5.0, 12.0, 0.9, 13.0),
    (0.42, -86, -40, -92, 0, 21.0, 4.4, 5.5, 10.5, 1.0, 13.0),
    (0.49, -186, -190, -206, 0, 22.0, 4.8, 5.0, 8.5, 1.0, 12.5),
    (0.57, -284, -310, -308, 1, 22.6, 4.0, 3.5, 8.5, 0.85, 12.0),
    (0.67, -340, -352, -372, 4, 22.0, 2.4, 2.0, 10.0, 0.5, 11.5),
    (0.78, -358, -360, -384, 10, 22.6, 1.4, 0.8, 10.5, 0.15, 10.0),
    (0.9, -354, -360, -362, 28, 24.4, 1.4, 0.2, 9.8, 0.0, 9.0),
    (1.0, -352, -360, -356, 34, 25.0, 1.5, 0.0, 9.5, 0.05, 9.0),
]


def pose(t):
    """적어 둔 자세 사이를 튀지 않게 잇는다"""
    keys = [(k[0], {i: float(v) for i, v in enumerate(k[1:])}) for k in KEYS]
    q = fight.glide(keys, t)
    return [q[i] for i in range(len(KEYS[0]) - 1)]


def frame(t, tilt, vest, only_path=False):
    body, head_at, blade, rise, tall, back, ahead, stance, flare, far = pose(t)
    q, hq, bq = (math.radians(a) for a in (body, head_at, blade))
    ca, sa = math.cos(q), math.sin(q)
    aim = math.radians(tilt)
    drop = tall - 25.0  # 웅크린 만큼 음수

    def at(f, s, y):
        depth = f * sa + s * ca
        return (f * ca - s * sa + ahead, y + depth * 0.22)

    def deep(f, s):
        return f * sa + s * ca
    c = Canvas(W, H, OX, OY)
    parts = []
    for side, ff in ((1, -stance * 0.85), (-1, stance)):  # 왼발이 앞이다
        lift = 1.8 * max(0.0, math.sin(-q)) if -300 < body < -60 and side > 0 else 0.0
        hip, knee, foot = at(-1, side * 2.6, -21 - drop), at(ff * 0.55 + 4.8, side * 5.2, -12.5 - drop * 0.6), at(ff, side * 6.0, -2.4 - lift)
        toe, heel = at(ff + 4.6, side * 6.6, -1.6 - lift * 0.5), at(ff - 1.2, side * 6.0, -1.6 - lift)

        def leg(hip=hip, knee=knee, foot=foot, toe=toe, heel=heel):
            c.limb(hip, knee, 3.6, 2.8, JEANS)
            c.limb(knee, foot, 2.6, 2.0, JEANS)
            c.limb((foot[0], foot[1] - 2.6), foot, 2.2, 2.2, BOOTS)
            c.limb(heel, toe, 2.0, 1.7, BOOTS)
            c.dot(knee[0] - 1, knee[1] - 1, "#5a5e68", 2, 1)
        parts.append((deep(ff * 0.6, side * 5), leg))
    legs = [d for _, d in sorted(parts, key=lambda p: p[0])]
    up = -drop
    # 코트 자락: 가만히 서면 늘어지고, 돌면 퍼진다. 도는 쪽과 반대로 끌린다
    hem, wide = [], 7.2 + 6.4 * flare
    for k in range(28):
        w = k / 28 * math.tau
        r = wide + (1.8 * math.sin(w * 4 + q * 2) + 1.2 * math.sin(w * 7)) * flare
        hem.append((math.cos(w) * r - 1.5 * ca + ahead, -11.5 - 2.6 * flare + up * 0.6 + 1.2 * math.sin(w * 4 + q * 2 + 1) * flare + math.sin(w) * r * 0.3))
    inner = [((x - ahead) * 0.86 + ahead, y - 0.4) for x, y in hem]
    wx = ahead - ca

    def skirt_back():
        c.poly(inner, TAIL_IN, 0.3)

    def skirt():
        left, right = min(hem, key=lambda p: p[0]), max(hem, key=lambda p: p[0])
        low = sorted([p for p in hem if p[1] >= min(left[1], right[1]) - 0.6], key=lambda p: p[0])
        c.poly([(wx - 5.4, -26 + up), (wx + 5.4, -26 + up), right, *reversed(low), left], TAIL, 0.6)
        for k in range(9):
            w = (k + 0.5) / 9 * math.tau + q
            if math.sin(w) > 0.1:
                x = math.cos(w)
                c.line((x * 5.2 + wx, -22.5 + up), (x * wide * 0.9 + wx, -12.4 - 2.2 * flare + up * 0.6 + math.sin(w) * 3.0), "#2a3422", 0.6)

    # 윗몸은 칼 반대쪽으로 젖히거나(back 이 양수), 칼을 감을 때 앞으로 웅크린다
    bx, bs = -back * math.cos(bq), -back * math.sin(bq)

    def high(f, s, y):  # 어깨 높이: 윗몸이 기운 만큼 옮긴다
        p = at(f, s, y + up)
        return (p[0] + bx, p[1] + bs * 0.22)

    def torso():
        a, b = at(-1.0, 0, -23.5 + up), high(0, 0, -35.5)
        broad = 2.6 * abs(sa)
        for o in (-1, 1):
            c.limb((b[0] + o * broad, b[1]), (a[0] + o * broad * 0.6, a[1]), 5.4, 4.6, JACKET, o < 0 and broad > 1)

        def mix(f, s, y):  # 허리에서 어깨까지 사이의 자리
            k = min(1.0, max(0.0, (-24.0 - y) / 12.0))
            p, r = at(f - 1.0, s, y + up), high(f, s, y)
            return (p[0] + (r[0] - p[0]) * k, p[1] + (r[1] - p[1]) * k)
        front = PLATE if vest else WEB
        for k in range(-16, 17):
            w = k / 16 * (math.pi if vest else 1.25)
            f, s = math.cos(w) * 5.6, math.sin(w) * 7.4
            if deep(f, s) > 0.4:
                c.line(mix(f, s, -26.2), mix(f, s, -36.0 if vest else -34.0), tuple(front.ramp[2 if deep(f, s) > 3.4 else 1]), 1.6)
        for k in (-1.0, -0.5, 0.0, 0.5, 1.0) if vest else (-0.95, -0.5, 0.0, 0.5, 0.95):
            f, s = math.cos(k) * 6.0, math.sin(k) * 7.8
            if deep(f, s) > 1.0:
                p = mix(f, s, -30.4)
                c.poly([(p[0] - 1.2, p[1]), (p[0] + 1.2, p[1]), (p[0] + 1.2, p[1] + 4.4), (p[0] - 1.2, p[1] + 4.4)], POUCH if vest else Mat("#6d6a4a", spread=0.8), 0.7)
                c.dot(p[0] - 0.8, p[1] + 1.2, "#6d7a8e" if vest else "#c8b878", 1, 1)
        for s in (-4, 4):
            for f in (5.0, -4.6):
                if deep(f, s) > 0.6:
                    c.line(mix(f * 0.6, s, -38.4), mix(f, s, -31.5), "#1a1e26" if vest else "#23261f", 1.4)
        for k in range(22):
            w = k / 22 * math.tau
            f, s = math.cos(w) * 5.0, math.sin(w) * 5.4
            if deep(f, s) > -0.5:
                p = at(f - 1, s, -25.0 + up)
                c.dot(p[0] - 1, p[1], tuple(BELT.ramp[3 if k % 3 else 1]), 2, 2)
        if deep(5, 0) > 2:
            p = at(4.4, 0, -25.4 + up)
            c.dot(p[0] - 1, p[1], "#c0a860", 2, 2)

    hc, hs = math.cos(hq), math.sin(hq)

    def neck():
        p = high(0, 0, -40.0)
        if hs < 0.35:
            b = (p[0] - 3.2 * ca, p[1] + 1.0 - 3.2 * sa * 0.22)
            c.limb((b[0] - 1.8 * abs(sa), b[1]), (b[0] + 1.8 * abs(sa), b[1] + 0.8), 2.9, 2.7, Mat("#46552f"))
        c.limb((p[0] - 1.8, p[1] + 0.4), (p[0] + 1.8, p[1] + 0.4), 1.8, 1.8, RED)
        if sa > -0.3:
            c.limb(high(2.4, 0.8, -39.6), high(3.0, 1.4, -36.6), 1.4, 0.8, RED)

    def head():
        x, y = high(0.4, 0, -46.0)
        c.limb((x, y + 1.6), (x, y + 2.2), 3.7, 3.3, SKIN)
        c.limb((x - 0.3 * hc, y - 1.4), (x - 0.3 * hc, y), 4.5, 4.4, HAIR)
        if hs > -0.55:
            mx = x + 1.9 * hc
            c.limb((mx, y + 0.2 + 0.4 * hs), (mx, y + 2.6), 3.1 if hs > 0.3 else 2.9, 2.7, RUBBER)
            for w in (-0.62, 0.62):
                f, s = math.cos(w) * 4.0, math.sin(w) * 4.0
                d = f * hs + s * hc
                if d > -1.0:
                    p = (x + f * hc - s * hs, y + 0.2 + d * 0.12)
                    c.limb(p, (p[0] + 0.2, p[1]), 1.75, 1.75, Mat("#1b1d24", spread=0.7), False)
                    c.dot(p[0] - 0.9, p[1] - 0.8, EYE, 2, 2)
                    c.dot(p[0] - 0.9, p[1] - 0.8, "#f4fffb", 1, 1)
            p = (x + 4.3 * hc, y + 3.6 + 0.6 * hs)
            c.limb(p, (p[0] + 0.9 * hc, p[1] + 0.4), 1.8, 1.7, Mat("#454a50", spread=0.8))
            c.dot(p[0], p[1], "#14161a", 1, 1)
        else:
            c.line((x - 3.6, y - 0.2), (x + 3.6, y - 0.2), "#17181d")
            c.line((x - 3.2, y + 2.2), (x + 3.2, y + 2.2), "#17181d")
            c.dot(x - 0.5, y - 0.2, "#8a9098", 2, 1)

    # 손은 칼이 놓인 쪽을 따라가되 팔이 닿는 데까지만 간다
    reach = math.radians(max(-70.0, min(78.0, blade - body))) + q
    cb, sb = math.cos(bq), math.sin(bq)
    pitch = math.radians(rise)
    slope = -math.sin(pitch) + math.sin(aim) * cb  # 겨눈 쪽으로 도는 면이 기운다
    level = math.cos(pitch) * (0.35 + 0.65 * math.cos(aim))
    low = -29.5 + up + 1.5 * math.sin(pitch) * -4.0
    hx, hy = ahead + bx * 0.6 + math.cos(reach) * far, low + math.sin(reach) * far * 0.22 + math.sin(aim) * math.cos(reach) * far * 0.7
    ux, uy = cb * level, sb * FLAT + slope
    size = 1.0 + 0.06 * sb
    grip = fight.MOVES["katana2"]["grip"]
    apart = grip[1][0] - grip[0][0]
    if only_path:
        r = (fight.TIP["katana2"] - grip[0][0]) * size
        return [round(v, 1) for v in (hx, hy, hx + ux * r, hy + uy * r)] + [int(sb < -0.1)]
    lower, upper = (hx, hy), (hx + ux * apart, hy + uy * apart)

    def arm(side):
        s = high(0.6, side * 6.4, -36.6)
        h = lower if side < 0 else upper
        e = ((s[0] + h[0]) / 2 + side * 0.8 * sa, (s[1] + h[1]) / 2 + 1.8)
        c.limb(s, e, 2.6, 2.1, SLEEVE)
        c.limb(e, h, 2.1, 1.8, SLEEVE)
        c.limb(h, (h[0] + 0.3, h[1]), 2.1, 2.0, GLOVE)

    def sword():
        im, u0, v0 = fight.blade("katana2")
        k = 4
        long = max(0.26, math.hypot(ux, uy))
        ax, ay = ux * size, uy * size
        if math.hypot(ux, uy) < 0.26:
            ax, ay = ax * 0.26 / max(0.01, math.hypot(ux, uy)), ay * 0.26 / max(0.01, math.hypot(ux, uy))
        px, py = -ay / long, ax / long  # 칼의 넓은 면은 늘 우리를 본다. 날이 도는 쪽(각도가 주는 쪽)을 향한다
        if cb < 0:
            px, py = -px, -py
        px, py = px * 0.86, py * 0.86
        det = ax * py - ay * px
        ia, ib, ic, id_ = py / det, -px / det, -ay / det, ax / det
        cx, cy = (lower[0] + OX) * k, (lower[1] + OY) * k
        m = (ia * S / k, ib * S / k, u0 + grip[0][0] * S - (ia * cx + ib * cy) * S / k, ic * S / k, id_ * S / k, v0 - (ic * cx + id_ * cy) * S / k)
        a = np.asarray(im.transform((W * k, H * k), Image.AFFINE, m, Image.BILINEAR), np.float32).copy()
        a[..., :3] = np.where(a[..., 3:4] > 0, a[..., :3] * 255.0 / np.maximum(1, a[..., 3:4]), 0)
        s = np.asarray(shrink(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (W, H), outline=0)).astype(float)
        on = s[..., 3] > 0
        c.px[on] = (s[on][:, :3] * (1.0 if sb > -0.25 else 0.8)).astype(np.uint8)
        c.a |= on
        c.tool = getattr(c, "tool", np.zeros_like(c.a)) | on
    order = [skirt_back, *legs, skirt]
    arms = [lambda: arm(1), lambda: arm(-1)] if ca < 0 else [lambda: arm(-1), lambda: arm(1)]
    if sb < -0.12 or cb < -0.5 and sb < 0.5:  # 칼이 몸 너머에 있다
        order = [sword, *arms, *order, torso, neck, head] if sb < -0.12 else [sword, arms[0], *order, torso, neck, head, arms[1]]
    elif sb < 0.3:
        order = [arms[0], *order, torso, neck, head, sword, arms[1]]
    else:
        order = [*order, torso, neck, head, sword, *arms]
    for d in order:
        d()
    return c.image()


if __name__ == "__main__":
    page = Image.new("RGBA", (W * len(TIMES), H * len(AIMS) * 2))
    for v in range(2):
        for r, tilt in enumerate(AIMS):
            for i, t in enumerate(TIMES):
                page.paste(frame(t, tilt, v == 1), (i * W, (r + v * len(AIMS)) * H))
    root = Path(__file__).parent.parent
    page.save(root / "art/turn.png")
    lines = [", ".join(str(v) for k in range(61) for v in frame(0.24 + 0.48 * k / 60, tilt, False, True)) for tilt in AIMS]
    (root / "scripts/turns.gd").write_text("class_name Turns\n## tools/gen_turn.py 가 만든 파일. 손으로 고치지 않는다.\n\nconst AIMS := %s  ## 줄마다 겨눈 각도(도)\nconst AT := %s  ## 칸마다의 때\n## 때 0.24부터 0.72까지 61번: 손 x, y, 칼끝 x, y, 몸 너머인가\nconst PATHS := [\n%s\n]\n" % (AIMS, TIMES, ",\n".join("\t[%s]" % q for q in lines)))
