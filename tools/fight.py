"""근접 공격 그림. 팔을 돌려 붙이지 않고, 동작마다 온몸의 자세를 정해 한 칸씩 그린다.

자리는 발밑이 (0, 0), 오른쪽이 앞, 아래가 양수다. 뼈 길이는 늘 같고, 무릎은 앞으로, 팔꿈치는 사람이 굽는 쪽으로만 굽는다.
자세(P)의 값
  hip: 골반 자리, lean: 윗몸이 앞으로 숙은 정도, twist: 어깨가 돌아간 정도(양수면 가까운 어깨가 뒤로 감긴다), nod: 고개
  fb, ff: 뒷발과 앞발의 (x, 바닥에서 뜬 높이)
  hand: 아랫손 자리(가슴에서 잰다), ang: 무기 각도(도, 0은 앞, -90은 위), len: 무기가 우리 쪽으로 누워 짧아 보이는 정도
  slide: 윗손이 자루에서 잡는 자리, back: 무기가 몸 너머에 있는가, off: 남는 손의 자리(한 손으로 쥘 때)
  tail: 코트 자락이 날리는 정도"""
import math
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

import weapons
from armory import S, shrink
from gen_sprites import BOOTS, COP, COP_FORE, GLOVE, JACKET, JEANS, SLEEVE, Look, Man, coat_gear, coat_tail, cop_steps, gas_mask, hero_steps, knee_pads, plan
from pixel import K, Canvas

W, H, OX, OY = 210, 160, 90, 126
HERO = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=coat_gear)
HERO.fore, COP.fore = None, COP_FORE
UPPER, FORE = 9.5, 9.5

FLAT = 0.26  # 가로로 도는 무기가 그리는 타원의 납작한 정도
READY = dict(yaw=None, hip=(0, -26.6), lean=0.05, twist=0.3, nod=0.0, fb=(-6, 0), ff=(6, 0), hand=(4, 8), ang=-60.0, len=1.0, slide=None, back=False, off=None, tail=0.1, follow=1.0)


def P(base=None, **kw):
    p = dict(base or READY)
    p.update(kw)
    return p


def blend(a, b, k):
    out = {}
    for key in a:
        x, y = a[key], b[key]
        if isinstance(x, tuple) and isinstance(y, tuple):
            out[key] = tuple(i + (j - i) * k for i, j in zip(x, y))
        elif isinstance(x, bool) or x is None or y is None:
            out[key] = x if k < 0.5 else y
        else:
            out[key] = x + (y - x) * k
    return out


def joint(a, b, l1, l2, front):
    """두 뼈로 a와 b를 잇는 관절 자리. front가 참이면 무릎(앞으로), 거짓이면 팔꿈치(아래팔이 앞으로 굽는다)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    d2 = min(max(d, abs(l1 - l2) + 0.5), l1 + l2 - 0.05)
    base = math.atan2(dy, dx)
    turn = math.acos(max(-1, min(1, (l1 * l1 + d2 * d2 - l2 * l2) / (2 * l1 * d2))))
    # 화면에서 아래가 양수라 각도가 줄면 앞쪽에서 위로 돈다
    ang = base - turn if front else base + turn
    return (a[0] + math.cos(ang) * l1, a[1] + math.sin(ang) * l1)


class Body(Man):
    """발과 손의 자리에서 관절을 거꾸로 푼 자세"""

    def __init__(self, c, pose):
        self.c, self.p = c, plan()
        self.pose = pose
        p = self.p
        hx, hy = pose["hip"]
        self.legs = []
        feet = [pose["fb"], pose["ff"]]
        reach = p["thigh"] + p["shin"] - 0.4
        ank = [(x, -p["rshin"][1] - up) for x, up in feet]
        for x, y in ank:  # 다리가 닿을 만큼 골반을 낮춘다
            far = min(reach, abs(x - hx))
            hy = max(hy, y - math.sqrt(max(0.0, reach ** 2 - far ** 2)))
        self.hip = (hx, hy)
        for a in ank:
            knee = joint(self.hip, a, p["thigh"], p["shin"], True)
            self.legs.append((knee, a, math.atan2(a[0] - knee[0], a[1] - knee[1])))
        up = (math.sin(pose["lean"]), -math.cos(pose["lean"]))
        self.neck = (hx + up[0] * p["torso"], hy + up[1] * p["torso"])
        self.shoulder = (hx + up[0] * p["torso"] * 0.88, hy + up[1] * p["torso"] * 0.88)
        tilt = pose["lean"] * 0.55 + pose["nod"]
        r = p["neck"] + p["head"][1] * 0.8
        self.skull = (self.neck[0] + math.sin(tilt) * r, self.neck[1] - math.cos(tilt) * r)
        across = (-up[1], up[0])
        t = pose["twist"] * 4.2
        sx, sy = self.shoulder[0], self.shoulder[1] + 1.0
        self.near = (sx - across[0] * t, sy - across[1] * t)
        self.far = (sx + across[0] * t, sy + across[1] * t)

    def limb(self, s, hand, sleeve, glove, fore=None):
        c, p = self.c, self.p
        dx, dy = hand[0] - s[0], hand[1] - s[1]
        d = math.hypot(dx, dy)
        full = UPPER + FORE - 0.05
        if d > full:  # 팔은 늘어나지 않는다. 어깨가 따라 나간다
            k = min(3.5, d - full)
            s = (s[0] + dx / d * k, s[1] + dy / d * k)
        e = joint(s, hand, UPPER, FORE, False)
        c.limb(s, e, *p["rarm"], sleeve)
        c.limb(e, hand, *p["rfarm"], fore or sleeve)
        self.fist(hand, glove)

    def fist(self, hand, glove):
        self.c.limb(hand, (hand[0] + 0.4, hand[1] + 0.2), 2.1, 2.0, glove)


ART = {}


def blade(id):
    """크게 그린 무기 한 장 [그림, u가 0인 곳, v가 0인 곳]"""
    if id not in ART:
        f = weapons.drawn(id)
        a = np.asarray(f.rgba(), np.float32).copy()
        a[..., :3] *= a[..., 3:4] / 255.0
        ART[id] = (Image.fromarray(a.astype(np.uint8), "RGBA"), -f.u0 * S, -f.v0 * S)
    return ART[id]


def put_weapon(c, id, at, ang, squash, u, v=0.0):
    """자루의 u 자리가 at에 오도록 무기를 놓는다"""
    im, u0, v0 = blade(id)
    q = 4 * K
    ca, sa = math.cos(ang), math.sin(ang)
    k = S / q
    # 화면 자리 -> 무기 그림 자리
    cx, cy = (at[0] + OX) * q, (at[1] + OY) * q
    sq = max(0.12, squash)
    m = (ca * k / sq, sa * k / sq, 0, -sa * k, ca * k, 0)
    m = (m[0], m[1], u0 + u * S - m[0] * cx - m[1] * cy, m[3], m[4], v0 + v * S - m[3] * cx - m[4] * cy)
    # 무기가 놓이는 곳만 다룬다
    xs, ys = [], []
    for px in (0, im.width):
        for py in (0, im.height):
            du, dv = (px - u0 - u * S) / k * sq, (py - v0 - v * S) / k
            xs.append(cx + du * ca - dv * sa)
            ys.append(cy + du * sa + dv * ca)
    x0, x1 = max(0, int(min(xs) // q) - 2), min(W * K, int(max(xs) // q) + 3)
    y0, y1 = max(0, int(min(ys) // q) - 2), min(H * K, int(max(ys) // q) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    m = (m[0], m[1], m[2] + m[0] * x0 * q + m[1] * y0 * q, m[3], m[4], m[5] + m[3] * x0 * q + m[4] * y0 * q)
    big = im.transform(((x1 - x0) * q, (y1 - y0) * q), Image.AFFINE, m, Image.BILINEAR)
    a = np.asarray(big, np.float32).copy()
    a[..., :3] = np.where(a[..., 3:4] > 0, a[..., :3] * 255.0 / np.maximum(1, a[..., 3:4]), 0)
    s = np.asarray(shrink(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (x1 - x0, y1 - y0), outline=0))
    on = s[..., 3] > 0
    c.px[y0:y1, x0:x1][on] = s[on][:, :3]
    c.a[y0:y1, x0:x1] |= on
    c.tool = getattr(c, "tool", np.zeros_like(c.a))
    c.tool[y0:y1, x0:x1] |= on


def solid(p):
    """가로로 도는 무기의 화면 각도와 보이는 길이"""
    if p["yaw"] is None:
        return p
    q, y = dict(p), math.radians(p["yaw"])
    x, d = math.cos(y), math.sin(y) * FLAT
    q["ang"], q["len"], q["back"] = math.degrees(math.atan2(d, x)), max(0.2, math.hypot(x, d)), math.sin(y) < -0.05
    return q


def aimed(p, a):
    """겨눈 쪽(라디안)으로 자세를 기울인다. 허리, 어깨, 손이 나눠서 돈다"""
    p = solid(p)
    q = dict(p)
    share = p.get("follow", 1.0)
    a *= share
    q["lean"] = min(max(0.95, p["lean"]), p["lean"] + a * (0.34 if a > 0 else 0.3))
    q["nod"] = p["nod"] + a * 0.22
    turn = a * 0.62
    hx, hy = p["hand"]
    q["hand"] = (hx * math.cos(turn) - hy * math.sin(turn), hx * math.sin(turn) + hy * math.cos(turn))
    q["ang"] = p["ang"] + math.degrees(a) * 0.95
    q["hip"] = (p["hip"][0] - a * 1.5, p["hip"][1] + max(0.0, a) * 4.0)
    return q


def place(b, pose, grip):
    """무기와 두 손의 자리를 정한다 [무기를 쥔 자리, 가까운 손, 먼 손]"""
    lo, hi = grip
    ang = math.radians(pose["ang"])
    d = (math.cos(ang), math.sin(ang))
    chest = (b.shoulder[0], b.shoulder[1] + 1.0)
    low = [chest[0] + pose["hand"][0], chest[1] + pose["hand"][1]]
    two = hi is not None and pose["off"] is None
    if two:
        if pose["slide"] is not None:
            hi = (pose["slide"], hi[1])
        u, v = (hi[0] - lo[0]) * pose["len"], hi[1] - lo[1]
        gap = (d[0] * u - d[1] * v, d[1] * u + d[0] * v)
    else:
        gap = (0.0, 0.0)
    swap = pose.get("swap", False) or not two
    for _ in range(30):  # 두 손이 모두 닿는 자리까지 무기를 당긴다
        done = True
        for s, off in ((b.near if swap else b.far, (0.0, 0.0)), (b.far if swap and two else b.near, gap)):
            v = (low[0] + off[0] - s[0], low[1] + off[1] - s[1])
            n = math.hypot(*v)
            if n > UPPER + FORE + 1.0:
                k = (n - UPPER - FORE - 0.9) / n
                low[0] -= v[0] * k
                low[1] -= v[1] * k
                done = False
        if done:
            break
    low = tuple(low)
    top = (low[0] + gap[0], low[1] + gap[1])
    if two:
        return low, low if swap else top, top if swap else low
    o = pose["off"] or (4, 9)
    return low, low, (chest[0] + o[0], chest[1] + o[1])


def trunk(b, look):
    """팔을 뺀 몸. 골반 줄에서 위아래로 나눠 쓴다"""
    if look.coat:
        coat_tail(b, b.pose["tail"], b.pose.get("sway", 0.0), False)
    b.leg(1, look.pants, BOOTS, pair=True)
    b.leg(0, look.pants, BOOTS, pair=True)
    if look.coat:
        knee_pads(b)
    b.body(look.jacket, look.pants)
    if look.coat:
        coat_tail(b, b.pose["tail"], b.pose.get("sway", 0.0), True)
    if look.extra:
        look.extra(b)
    look.head(b)


def cut(c, b, lower):
    """허리띠 아래(다리)나 위(윗몸)만 남긴다"""
    row = int(round((b.hip[1] - 1.0 + c.oy) * K))
    if lower:
        c.a[:row] = False
    else:
        c.a[row:] = False
    c.px[~c.a] = 0


def layers_of(id, pose, grip, look=HERO):
    """자세 하나를 네 겹으로 그린다 [뒤(먼 팔), 다리, 윗몸, 앞(무기와 가까운 팔)]. 걸을 때는 다리만 갈아 끼우고,
    게임에서는 겨눈 각도만큼 윗몸은 골반에서, 두 팔과 무기는 어깨에서 마저 돌린다"""
    out = []
    c = Canvas(W, H, OX, OY)
    b = Body(c, pose)
    low, near, far = place(b, pose, grip)
    lo = grip[0]
    two = grip[1] is not None and pose["off"] is None
    gone = pose.get("gone", False)
    fore = look.fore or look.sleeve
    ang = math.radians(pose["ang"])
    b.limb(b.far, far, look.sleeve, look.hand)
    if pose["back"] and not gone:
        put_weapon(c, id, low, ang, pose["len"], *lo)
    out.append(c.image())
    c = Canvas(W, H, OX, OY)
    b = Body(c, pose)
    trunk(b, look)
    cut(c, b, True)
    out.append(c.image())
    c = Canvas(W, H, OX, OY)
    b = Body(c, pose)
    trunk(b, look)
    cut(c, b, False)
    chest = c.image()
    out.append(chest)
    if not pose["back"] and not gone:
        put_weapon(c, id, low, ang, pose["len"], *lo)
        if two or pose.get("hold2"):
            b.fist(far, look.hand)
    b.limb(b.near, near, look.sleeve, look.hand, fore)
    a, t = np.asarray(c.image()).copy(), np.asarray(chest)
    a[(a == t).all(-1)] = 0
    out.append(Image.fromarray(a, "RGBA"))
    return out, b, low


def draw(id, pose, grip, look=HERO):
    """겹을 모두 겹친 그림"""
    cs, b, low = layers_of(id, pose, grip, look)
    out = Image.new("RGBA", (W * K, H * K))
    for c in cs:
        out.alpha_composite(c)
    return out


# --- 동작 -------------------------------------------------------------
# MOVES[무기] = {grip, ready, keys: [(시각 0~1, 자세)], hit: 맞는 순간, frames: 그릴 시각들}

# 타자처럼 두 손을 뒤 어깨에 모으고 배트를 세운다. 주인공의 타격과 선 자세는 gen_turn.py 가 그리고, 여기 것은 걷거나 뛸 때와 생존자가 쓴다
BAT = P(hip=(-1, -24.6), lean=0.02, twist=1.4, nod=-0.06, fb=(-9, 0), ff=(9, 0), hand=(-3, 0), ang=-112.0, back=False, tail=0.1)
AXE = P(hip=(0, -26.6), lean=0.08, twist=0.35, fb=(-6, 0), ff=(7, 0), hand=(0, 13), ang=-52.0, slide=26, tail=0.1)
KATANA = P(hip=(0, -25.8), lean=0.1, twist=0.2, fb=(-8, 0), ff=(8, 0), hand=(8, 11), ang=-38.0, tail=0.15)

MOVES = {
    "bat": dict(grip=((11.6, 0), (15.8, 0)), time=(0.13, 0.42), hit=0.42, keys=[
        (0.0, BAT),
        (0.14, P(BAT, hip=(-4.5, -24.8), lean=-0.06, twist=1.15, ff=(6, 4.5), hand=(0, 1.5), ang=-146.0, tail=0.0)),  # 앞발을 들고 뒤로 감는다
        (0.26, P(BAT, hip=(-1, -24.0), lean=0.0, twist=0.95, ff=(13, 0), hand=(-2, 4.5), ang=-168.0, len=0.95, back=False, tail=0.2)),  # 내딛는다
        (0.34, P(BAT, hip=(2.5, -23.6), lean=0.02, twist=0.2, fb=(-10, 1.0), ff=(13, 0), hand=(3, 7), ang=-232.0, len=0.6, back=False, tail=0.7)),  # 골반이 먼저 돌고 배트가 끌려온다
        (0.42, P(BAT, hip=(4.5, -23.8), lean=-0.05, twist=-0.6, nod=0.12, fb=(-11, 2.2), ff=(13, 0), hand=(11, 5), ang=-358.0, back=False, tail=1.0)),  # 맞는 순간
        (0.52, P(BAT, hip=(5, -24.2), lean=-0.12, twist=-1.1, nod=0.15, fb=(-11, 2.6), ff=(13, 0), hand=(9, -1), ang=-408.0, len=0.85, back=False, tail=0.9)),
        (0.64, P(BAT, hip=(5, -24.6), lean=-0.16, twist=-1.25, nod=0.18, fb=(-11, 2.6), ff=(13, 0), hand=(4, -5), ang=-486.0, len=0.8, back=True, tail=0.5)),  # 어깨 너머까지 돌린다
        (0.76, P(BAT, hip=(4, -24.8), lean=-0.12, twist=-1.1, nod=0.12, fb=(-10, 1.6), ff=(12, 0), hand=(4, -4), ang=-494.0, len=0.8, back=True, tail=0.2)),
        (0.88, P(BAT, hip=(1, -25.0), lean=0.0, twist=-0.1, fb=(-9, 0), ff=(10, 1.5), hand=(7, 0), ang=-496.0, len=0.95, tail=0.0)),
        (1.0, P(BAT, ang=-472.0)),
    ], frames=[0.07, 0.14, 0.26, 0.32, 0.365, 0.42, 0.47, 0.54, 0.66, 0.78, 0.89]),
    "axe": dict(grip=((11.4, 0), (22.0, 0)), time=(0.19, 0.56), hit=0.5, keys=[
        (0.0, AXE),
        (0.12, P(AXE, hip=(-3, -25.8), lean=-0.02, twist=0.6, hand=(1, 3), ang=-92.0, slide=28, tail=0.0)),
        (0.26, P(AXE, hip=(-5, -26.2), lean=-0.2, twist=0.8, nod=-0.05, ff=(8, 4.0), hand=(1, -11), ang=-128.0, slide=20, tail=0.1)),
        (0.38, P(AXE, hip=(-4, -26.6), lean=-0.24, twist=0.6, nod=0.0, ff=(12, 2.5), hand=(2, -15), ang=-176.0, slide=16.5, tail=0.3)),  # 머리 뒤로 넘어간다
        (0.44, P(AXE, hip=(2, -24.6), lean=0.08, twist=0.1, nod=0.1, fb=(-11, 1.0), ff=(15, 0), hand=(9, -11), ang=-88.0, slide=16.5, tail=0.8)),
        (0.5, P(AXE, hip=(6, -21.6), lean=0.5, twist=-0.4, nod=0.1, fb=(-14, 2.2), ff=(15, 0), hand=(15, 5), ang=8.0, slide=16.5, tail=1.1)),  # 맞는 순간
        (0.56, P(AXE, hip=(6.5, -20.2), lean=0.66, twist=-0.5, nod=0.05, fb=(-14, 2.4), ff=(15, 0), hand=(11, 13), ang=44.0, slide=16.5, tail=0.8)),
        (0.7, P(AXE, hip=(6, -20.6), lean=0.62, twist=-0.4, nod=0.0, fb=(-14, 2.0), ff=(15, 0), hand=(10, 13), ang=47.0, slide=17, tail=0.2)),  # 박힌 채 잠깐 버틴다
        (0.84, P(AXE, hip=(2, -23.6), lean=0.3, twist=0.1, fb=(-8, 0), ff=(11, 0), hand=(4, 13), ang=10.0, slide=22, tail=0.0)),
        (1.0, AXE),
    ], frames=[0.09, 0.18, 0.28, 0.38, 0.43, 0.465, 0.5, 0.56, 0.68, 0.8, 0.91]),
    "katana": dict(grip=((10.4, 0), (16.8, 0)), time=(0.11, 0.36), hit=0.4, keys=[
        (0.0, KATANA),
        (0.14, P(KATANA, hip=(-3, -25.8), lean=-0.02, twist=0.3, ff=(7, 2), hand=(5, -4), ang=-78.0, tail=0.0)),
        (0.26, P(KATANA, hip=(-4, -25.8), lean=-0.14, twist=0.3, nod=0.05, ff=(9, 3.5), hand=(1, -14), ang=-128.0, tail=0.1)),  # 두 손으로 머리 위까지 든다
        (0.33, P(KATANA, hip=(2, -24.8), lean=0.04, twist=0.1, fb=(-9, 1.4), ff=(15, 0), hand=(9, -13), ang=-76.0, tail=0.8)),
        (0.4, P(KATANA, hip=(5, -23.4), lean=0.2, twist=-0.1, nod=0.05, fb=(-10, 2.4), ff=(15, 0), hand=(17, -1), ang=-6.0, tail=1.1)),  # 한 발 내딛으며 곧게 내려벤다
        (0.47, P(KATANA, hip=(5.5, -22.8), lean=0.26, twist=-0.2, nod=0.05, fb=(-10, 2.4), ff=(15, 0), hand=(14, 9), ang=26.0, tail=0.8)),
        (0.66, P(KATANA, hip=(5, -23.0), lean=0.22, twist=-0.1, nod=0.05, fb=(-10, 1.8), ff=(15, 0), hand=(13, 10), ang=20.0, tail=0.2)),
        (0.84, P(KATANA, hip=(2, -24.8), lean=0.14, twist=0.1, ff=(11, 0), hand=(10, 11), ang=-14.0, tail=0.0)),
        (1.0, KATANA),
    ], frames=[0.08, 0.17, 0.26, 0.31, 0.345, 0.37, 0.4, 0.44, 0.5, 0.66, 0.82, 0.93]),
}


def swing(ready, *keys, **kw):
    """keys: (시각, 자세 값). 처음과 끝은 준비 자세"""
    end = P(ready, ang=ready["ang"] + kw.pop("wrap", 0.0))
    if ready["yaw"] is not None:
        end["yaw"] += kw.pop("turn")
    frames = kw.pop("frames")
    return dict(keys=[(0.0, ready)] + [(t, P(ready, **v)) for t, v in keys] + [(1.0, end)], frames=frames, **kw)


# 단검: 낮게 도사렸다가 짧고 빠르게 찌른다. 빈손은 앞을 막는다
KNIFE = P(hip=(0, -24.6), lean=0.26, twist=0.15, nod=-0.1, fb=(-9, 0), ff=(8, 0), hand=(9, 8), ang=-14.0, off=(9, 1))
MOVES["knife"] = swing(KNIFE,
    (0.18, dict(hip=(-2, -24.0), lean=0.2, twist=0.9, hand=(-3, 9), ang=-4.0, off=(12, 0))),
    (0.32, dict(hip=(6, -22.4), lean=0.42, twist=-0.9, nod=-0.15, fb=(-13, 1.8), ff=(15, 0), hand=(20, 3), ang=0.0, off=(-3, 9), tail=0.9)),
    (0.5, dict(hip=(6, -22.4), lean=0.4, twist=-0.8, nod=-0.15, fb=(-13, 1.8), ff=(15, 0), hand=(18, 4), ang=2.0, off=(-2, 9), tail=0.4)),
    (0.75, dict(hip=(2, -24.0), lean=0.3, twist=-0.2, ff=(11, 0), hand=(11, 8), ang=-8.0, off=(5, 4))),
    grip=((14.6, 0), None), hit=0.32, time=(0.07, 0.21), frames=[0.1, 0.2, 0.27, 0.32, 0.45, 0.62, 0.8])

# 카람빗: 손목을 돌려 내려 긋고, 되돌려 올려 긋는다
KARAM = P(KNIFE, hip=(0, -23.6), lean=0.3, twist=0.3, hand=(9, 5), ang=-42.0, off=(8, 4))
MOVES["knife2"] = swing(KARAM,
    (0.14, dict(hip=(-2, -23.6), lean=0.18, twist=1.0, hand=(2, -8), ang=-118.0, off=(12, 1))),
    (0.28, dict(hip=(5, -21.8), lean=0.4, twist=-0.4, fb=(-12, 1.4), ff=(14, 0), hand=(18, 0), ang=0.0, off=(0, 8), tail=0.8)),
    (0.4, dict(hip=(6, -21.0), lean=0.46, twist=-1.1, fb=(-12, 1.6), ff=(14, 0), hand=(8, 14), ang=74.0, off=(-3, 8), tail=0.5)),
    (0.52, dict(hip=(6, -21.6), lean=0.36, twist=-0.2, fb=(-12, 1.6), ff=(14, 0), hand=(19, 3), ang=-8.0, off=(0, 8), tail=0.7)),
    (0.62, dict(hip=(5, -22.4), lean=0.2, twist=0.9, fb=(-12, 1.0), ff=(13, 0), hand=(10, -10), ang=-88.0, off=(6, 6), tail=0.4)),
    (0.8, dict(hip=(2, -23.0), lean=0.24, twist=0.7, ff=(10, 0), hand=(8, -4), ang=-72.0)),
    grip=((16.0, -0.3), None), hit=0.28, time=(0.07, 0.21), frames=[0.08, 0.15, 0.22, 0.28, 0.34, 0.41, 0.47, 0.53, 0.6, 0.72, 0.88])
MOVES["knife2_throw"] = swing(KARAM,
    (0.2, dict(hip=(-5, -24.0), lean=-0.1, twist=1.3, ff=(6, 4), hand=(-10, -6), ang=-150.0, off=(14, 0))),
    (0.42, dict(hip=(5, -22.8), lean=0.34, twist=-0.8, fb=(-13, 2.2), ff=(16, 0), hand=(19, -3), ang=-10.0, off=(-4, 8), tail=1.0, gone=True)),
    (0.6, dict(hip=(7, -21.0), lean=0.55, twist=-1.3, fb=(-13, 2.6), ff=(16, 0), hand=(10, 13), ang=60.0, off=(-6, 6), tail=0.5, gone=True)),
    (0.99, dict(gone=True)),
    grip=((16.0, -0.3), None), hit=0.42, time=(0.06, 0.32), charge=0.2, frames=[0.2, 0.3, 0.42, 0.5, 0.6, 0.75, 0.9])
MOVES["knife2_bare"] = dict(MOVES["knife2"], keys=[(0.0, P(KARAM, gone=True, off=(10, 2))), (1.0, P(KARAM, gone=True, off=(10, 2)))], frames=[])

# 철조망 배트: 어깨에 걸쳤다가 아래에서 위로 퍼 올린다
BAT2 = P(BAT, ang=-116.0)
MOVES["bat2"] = swing(BAT2,
    (0.18, dict(hip=(-5, -23.4), lean=0.12, twist=1.25, fb=(-9, 0), ff=(5, 3), hand=(-7, 10), ang=-196.0, back=False, tail=0.1)),
    (0.3, dict(hip=(-1, -21.6), lean=0.2, twist=0.8, fb=(-9, 0), ff=(14, 0), hand=(-3, 13), ang=-232.0, back=False, len=0.9, tail=0.4)),
    (0.42, dict(hip=(5, -22.6), lean=0.02, twist=-0.5, fb=(-12, 2.2), ff=(14, 0), hand=(12, 8), ang=-344.0, back=False, tail=1.1)),
    (0.52, dict(hip=(6, -24.6), lean=-0.16, twist=-1.1, nod=0.0, fb=(-11, 3.4), ff=(14, 0), hand=(12, -8), ang=-410.0, back=False, tail=1.0)),
    (0.66, dict(hip=(5.5, -25.4), lean=-0.24, twist=-1.3, nod=-0.05, fb=(-10, 3.4), ff=(14, 0), hand=(4, -10), ang=-480.0, len=0.85, back=True, tail=0.4)),
    (0.8, dict(hip=(4, -25.4), lean=-0.16, twist=-1.0, fb=(-9, 1.6), ff=(12, 0), hand=(4, -7), ang=-488.0, len=0.85, back=True)),
    grip=((11.6, 0), (15.8, 0)), hit=0.42, time=(0.14, 0.44), charge=0.18, wrap=-360.0, frames=[0.09, 0.18, 0.28, 0.34, 0.38, 0.42, 0.47, 0.54, 0.66, 0.79, 0.9])

# 창: 앞발을 크게 내딛으며 길게 찌른다. 뒷손이 자루를 밀어 준다
SPEAR = P(hip=(-1, -25.4), lean=0.1, twist=0.4, fb=(-9, 0), ff=(8, 0), hand=(-6, 9), ang=-3.0, swap=True)
MOVES["spear"] = swing(SPEAR,
    (0.2, dict(hip=(-6, -24.0), lean=0.04, twist=1.0, ff=(6, 3), hand=(-13, 7), ang=-2.0, tail=0.0)),
    (0.36, dict(hip=(7, -20.6), lean=0.4, twist=-0.8, nod=-0.1, fb=(-13, 2.4), ff=(17, 0), hand=(13, 4), ang=0.0, slide=5, tail=1.2)),
    (0.52, dict(hip=(7, -20.8), lean=0.38, twist=-0.7, nod=-0.1, fb=(-13, 2.4), ff=(17, 0), hand=(11, 5), ang=0.0, slide=7, tail=0.5)),
    (0.74, dict(hip=(3, -23.0), lean=0.2, twist=0.2, fb=(-11, 0), ff=(14, 0), hand=(-4, 9), ang=-2.0, slide=12)),
    grip=((-4, 0), (13, 0)), hit=0.36, time=(0.11, 0.42), frames=[0.1, 0.2, 0.27, 0.32, 0.36, 0.44, 0.56, 0.7, 0.86])

# 할버드: 끝을 세워 들고, 찌른 다음 허리를 돌려 넓게 벤다
HALB = P(hip=(-1, -25.8), lean=0.08, twist=0.4, fb=(-9, 0), ff=(8, 0), hand=(-3, 11), ang=-34.0, swap=True)
MOVES["spear2"] = swing(HALB,
    (0.22, dict(hip=(-6, -23.6), lean=0.1, twist=1.1, ff=(7, 0), hand=(-13, 8), ang=-4.0, tail=0.0)),
    (0.38, dict(hip=(8, -20.8), lean=0.36, twist=-0.7, nod=-0.1, fb=(-13, 2.2), ff=(17, 0), hand=(11, 5), ang=0.0, slide=6, tail=1.1)),
    (0.56, dict(hip=(8, -21.0), lean=0.34, twist=-0.6, nod=-0.1, fb=(-13, 2.2), ff=(17, 0), hand=(8, 6), ang=0.0, slide=8, tail=0.4)),
    (0.78, dict(hip=(3, -23.6), lean=0.16, twist=0.2, fb=(-11, 0), ff=(14, 0), hand=(-3, 10), ang=-18.0)),
    grip=((-4, 0), (13, 0)), hit=0.38, time=(0.11, 0.38), frames=[0.11, 0.22, 0.3, 0.34, 0.38, 0.48, 0.6, 0.75, 0.88])
SWEEP = P(HALB, swap=False)
MOVES["spear2_sweep"] = swing(HALB,
    (0.16, dict(hip=(-5, -23.4), lean=0.02, twist=1.2, ff=(7, 2), hand=(-6, 5), ang=-160.0, slide=9, swap=False, tail=0.1)),
    (0.28, dict(hip=(0, -21.6), lean=0.1, twist=0.7, ff=(16, 0), hand=(-1, 9), ang=-222.0, len=0.7, slide=9, swap=False, tail=0.6)),
    (0.4, dict(hip=(7, -20.8), lean=0.16, twist=-0.6, fb=(-13, 2.2), ff=(17, 0), hand=(13, 5), ang=-358.0, slide=9, swap=False, tail=1.2)),
    (0.52, dict(hip=(8, -21.4), lean=0.04, twist=-1.2, fb=(-12, 3), ff=(17, 0), hand=(9, 0), ang=-412.0, len=0.85, slide=9, swap=False, tail=0.9)),
    (0.68, dict(hip=(7, -22.6), lean=-0.02, twist=-1.2, fb=(-11, 2.4), ff=(16, 0), hand=(3, 1), ang=-455.0, slide=9, swap=False, tail=0.3)),
    (0.84, dict(hip=(3, -24.4), lean=0.04, twist=-0.2, fb=(-10, 0), ff=(11, 1), hand=(1, 7), ang=-420.0, slide=11, swap=False)),
    grip=((-4, 0), (13, 0)), hit=0.4, time=(0.12, 0.38), wrap=-360.0, frames=[0.08, 0.17, 0.27, 0.33, 0.365, 0.4, 0.45, 0.52, 0.64, 0.78, 0.92])

# 참수 도끼: 어깨에 메고 있다가 무릎을 굽혀 힘을 모으고, 발이 뜰 만큼 온몸을 젖혀 머리 위로 치켜든 다음 몸무게를 실어 바닥까지 내리찍는다.
# 깊이 박힌 날은 자루를 비틀어 뽑아 다시 어깨에 멘다
AXE2 = P(hip=(-1, -26.0), lean=0.02, twist=0.4, fb=(-8, 0), ff=(7, 0), hand=(7, 7), ang=-146.0, slide=17)
MOVES["axe2"] = swing(AXE2,
    (0.1, dict(hip=(-3, -22.4), lean=0.2, twist=0.5, nod=0.05, fb=(-9, 0), ff=(7, 0), hand=(7, 5), ang=-150.0, slide=18, tail=0.0)),  # 무릎을 굽힌다
    (0.24, dict(hip=(-4, -27.4), lean=-0.14, twist=0.7, nod=0.02, fb=(-9, 0), ff=(9, 4), hand=(5, -11), ang=-134.0, slide=17, tail=0.2)),  # 들어 올린다
    (0.36, dict(hip=(-4, -30.6), lean=-0.38, twist=0.7, nod=0.1, fb=(-10, 3.2), ff=(12, 6), hand=(0, -16), ang=-172.0, slide=15.5, tail=0.5)),  # 발이 뜨고 날이 등 뒤로 넘어간다
    (0.42, dict(hip=(1, -28.6), lean=-0.06, twist=0.3, nod=0.1, fb=(-10, 4), ff=(16, 2), hand=(6, -17), ang=-112.0, slide=15.5, tail=1.2)),
    (0.46, dict(hip=(6, -22.8), lean=0.42, twist=-0.3, nod=0.05, fb=(-13, 2.6), ff=(18, 0), hand=(17, -5), ang=-24.0, slide=15.5, tail=1.7)),
    (0.5, dict(hip=(9, -16.6), lean=0.86, twist=-0.6, nod=-0.08, fb=(-15, 2.4), ff=(18, 0), hand=(15, 7), ang=30.0, slide=15.5, tail=1.9)),  # 온몸이 따라 떨어진다
    (0.57, dict(hip=(9, -15.8), lean=0.92, twist=-0.6, nod=-0.1, fb=(-15, 2.8), ff=(18, 0), hand=(13, 9), ang=35.0, slide=15.5, tail=0.8)),
    (0.72, dict(hip=(8.5, -16.4), lean=0.88, twist=-0.5, nod=-0.06, fb=(-15, 2.0), ff=(18, 0), hand=(13, 9), ang=34.0, slide=16, tail=0.1)),  # 박힌 채 버틴다
    (0.79, dict(hip=(5, -19.6), lean=0.6, twist=0.1, fb=(-13, 0), ff=(16, 0), hand=(10, 8), ang=20.0, slide=19, tail=0.0)),  # 비틀어 뽑는다
    (0.88, dict(hip=(1, -23.6), lean=0.16, twist=0.6, fb=(-10, 0), ff=(11, 1.4), hand=(9, 1), ang=-58.0, slide=18.5, tail=0.0)),
    grip=((8, 0), (17, 0)), hit=0.5, time=(0.24, 0.56), smooth=True, frames=[0.05, 0.1, 0.17, 0.24, 0.3, 0.36, 0.4, 0.42, 0.44, 0.46, 0.48, 0.5, 0.57, 0.66, 0.75, 0.81, 0.86, 0.91, 0.96])
# 돌기 전에 모으는 자세: 몸을 감아 날을 뒤로 뺀다
MOVES["axe2_coil"] = swing(AXE2,
    (0.16, dict(hip=(-6, -23.0), lean=0.08, twist=1.2, fb=(-10, 0), ff=(5, 2), hand=(-4, 9), ang=-190.0, slide=19, tail=0.0)),
    grip=((8, 0), (17, 0)), hit=0.0, time=(0.1, 0.1), charge=0.16, frames=[0.05, 0.1, 0.16])
MOVES["axe2_spin"] = dict(grip=((8, 0), (17, 0)), hit=0.0, time=(0.1, 0.1), only=2, keys=[
    (0.0, P(AXE2, hip=(0, -22.6), lean=0.16, twist=0.9, fb=(-9, 0), ff=(9, 0), hand=(8, 7), ang=16.0, len=0.45, slide=15.5, back=True, tail=1.2)),
    (0.4, P(AXE2, hip=(0, -22.6), lean=0.12, twist=0.2, fb=(-9, 0), ff=(9, 0), hand=(15, 6), ang=2.0, len=0.95, slide=15.5, back=True, tail=1.2)),
    (0.6, P(AXE2, hip=(0, -22.6), lean=0.12, twist=-0.2, fb=(-9, 0), ff=(9, 0), hand=(15, 6), ang=2.0, len=0.95, slide=15.5, tail=1.2)),
    (1.0, P(AXE2, hip=(0, -22.6), lean=0.16, twist=-0.9, fb=(-9, 0), ff=(9, 0), hand=(6, 8), ang=26.0, len=0.45, slide=15.5, tail=1.2))],
    frames=[0.3, 0.42, 0.58, 0.72, 0.9])

# 방패: 어깨를 붙여 온몸으로 들이받는다
SHIELD = P(hip=(0, -25.6), lean=0.1, twist=-0.1, fb=(-8, 0), ff=(7, 0), hand=(9, 6), ang=0.0, off=(7, 0))
MOVES["shield"] = swing(SHIELD,
    (0.2, dict(hip=(-5, -24.0), lean=0.16, twist=0.7, ff=(5, 2), hand=(4, 6), ang=-4.0, off=(5, 0), tail=0.0)),
    (0.36, dict(hip=(9, -21.6), lean=0.46, twist=-1.1, nod=-0.2, fb=(-12, 2.4), ff=(15, 0), hand=(11, 3), ang=-6.0, off=(7, -2), tail=1.2)),
    (0.54, dict(hip=(9, -21.6), lean=0.42, twist=-1.0, nod=-0.2, fb=(-12, 2.4), ff=(15, 0), hand=(10, 4), ang=-4.0, off=(7, -2), tail=0.5)),
    (0.78, dict(hip=(3, -24.0), lean=0.2, twist=-0.3, fb=(-10, 0), ff=(11, 0), hand=(9, 5), ang=0.0)),
    grip=((17.4, 0), None), hit=0.36, time=(0.1, 0.42), frames=[0.1, 0.2, 0.28, 0.36, 0.46, 0.6, 0.76, 0.9])

# 플라즈마 방패: 두 다리를 벌리고 버틴다. 막는 순간 뒤로 밀렸다가 다시 민다
WARD = P(hip=(-1, -22.4), lean=0.24, twist=-0.3, nod=-0.1, fb=(-14, 0), ff=(11, 0), hand=(11, 4), ang=0.0, off=(10, -3), tail=0.0)
MOVES["shield2"] = swing(WARD,
    (0.25, dict(hip=(-5, -21.4), lean=0.14, twist=0.0, fb=(-15, 0), hand=(7, 4), ang=-3.0, off=(6, -2), tail=-0.4)),
    (0.6, dict(hip=(0, -21.8), lean=0.3, hand=(12, 4), off=(11, -3))),
    grip=((17.4, 0), None), hit=0.25, time=(0.05, 0.25), frames=[0.12, 0.25, 0.42, 0.6, 0.8])

def flat(yaw, **kw):
    """가로로 누운 칼을 yaw(도)만큼 돌린 값. 90도면 칼끝이 우리 쪽을 본다. 도는 면이 앞으로 갈수록 조금 들려 허리 높이를 지난다"""
    c, d = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    y = d * 0.17 - c * 0.13
    turn = math.degrees(math.atan2(y, c))
    return dict(kw, ang=turn + 360.0 * round((yaw - turn) / 360.0), len=max(0.24, math.hypot(c, y)), back=d < -0.05)


# 흑도: 두 손으로 앞에 세워 겨눈다. 모으면 칼을 허리 옆 뒤로 빼고 웅크린다. 앞발을 내디디면 골반, 어깨, 손, 칼끝 차례로 풀려 나가고,
# 칼 무게에 몸이 끝까지 끌려 돌았다가 칼을 등 뒤로 돌려 다시 세운다
KATANA2 = P(hip=(-1, -25.0), lean=0.12, twist=0.25, fb=(-10, 0), ff=(9, 0), hand=(8, 11), ang=-34.0, tail=0.15, follow=0.6)
MOVES["katana2"] = swing(KATANA2,
    (0.05, flat(50.0, hip=(-2, -24.4), lean=0.16, twist=0.55, hand=(5, 10), tail=0.1, follow=0.8)),
    (0.1, flat(120.0, hip=(-4, -23.2), lean=0.22, twist=1.0, nod=-0.06, fb=(-11, 0), hand=(-2, 9), tail=0.0, follow=1.0)),
    (0.16, flat(170.0, hip=(-6, -22.0), lean=0.28, twist=1.4, nod=-0.12, fb=(-11, 0), ff=(7, 0), hand=(-7, 8), tail=0.0, follow=1.0)),
    (0.23, flat(172.0, hip=(-3, -21.6), lean=0.26, twist=1.25, nod=-0.12, fb=(-11, 0), ff=(12, 2.6), hand=(-7, 7), tail=0.25, follow=1.0)),
    (0.29, flat(150.0, hip=(1, -21.0), lean=0.22, twist=0.8, nod=-0.08, fb=(-11.5, 0.6), ff=(16, 0), hand=(-3, 6), tail=0.6, follow=1.0)),
    (0.34, flat(100.0, hip=(4, -20.6), lean=0.2, twist=0.2, nod=-0.04, fb=(-12, 1.6), ff=(16, 0), hand=(6, 6), tail=1.0, follow=1.0)),
    (0.4, flat(16.0, hip=(6.5, -20.8), lean=0.17, twist=-0.55, fb=(-12.5, 2.4), ff=(16, 0), hand=(16, 5), tail=1.5, follow=1.0)),
    (0.46, flat(-48.0, hip=(7.5, -21.2), lean=0.13, twist=-1.05, nod=0.03, fb=(-12.5, 2.8), ff=(16, 0), hand=(13, 3), tail=1.4, follow=1.0)),
    (0.54, flat(-105.0, hip=(7.8, -21.6), lean=0.1, twist=-1.35, nod=0.06, fb=(-12.5, 2.8), ff=(16, 0), hand=(6, 2), tail=1.0, follow=1.0)),
    (0.64, flat(-138.0, hip=(7.2, -22.0), lean=0.09, twist=-1.42, nod=0.06, fb=(-12, 2.2), ff=(16, 0), hand=(2, 1), tail=0.45, follow=1.0)),
    (0.75, flat(-150.0, hip=(5.5, -22.8), lean=0.1, twist=-1.15, nod=0.03, fb=(-11.5, 1.0), ff=(15, 0), hand=(1, -1), tail=0.1, follow=0.9)),
    (0.86, dict(hip=(2.5, -24.0), lean=0.12, twist=-0.4, fb=(-10.5, 0), ff=(12, 1.4), hand=(3, 0), ang=-112.0, tail=0.0, follow=0.75)),
    (0.94, dict(hip=(0, -24.8), lean=0.12, twist=0.1, fb=(-10, 0), ff=(9.4, 0.4), hand=(7, 8), ang=-54.0, tail=0.1, follow=0.65)),
    grip=((10.0, 0), (16.8, 0)), hit=0.4, time=(0.13, 0.4), charge=0.16, smooth=True, frames=[0.04, 0.08, 0.12, 0.16, 0.23, 0.28, 0.31, 0.335, 0.36, 0.38, 0.4, 0.425, 0.455, 0.49, 0.54, 0.6, 0.68, 0.76, 0.83, 0.89, 0.945])

# 흑도의 보통 베기는 온몸이 한 바퀴 돈다. 그림은 tools/gen_turn.py 에 있고, 여기서는 때만 쓴다
for _n in ("bat", "bat2"):
    MOVES[_n + "_turn"] = dict(MOVES[_n], charge=0.0, frames=[])
MOVES["bat2_launch"] = dict(MOVES["bat2"], time=(0.16, 0.62), charge=0.22, frames=[])
MOVES["katana2_turn"] = dict(MOVES["katana2"], hit=0.36, time=(0.14, 0.39), charge=0.0, frames=[])

# 오함마: 자루를 목 뒤로 어깨에 걸치고 두 손으로 잡는다. 어깨에서 들어 머리 뒤로 넘기고, 한 발 내디디며 땅까지 내려친 뒤 다시 걸친다
HAMMER = P(hip=(-1, -26.0), lean=0.1, twist=0.1, nod=0.04, fb=(-8, 0), ff=(7, 0), hand=(11, -3), ang=-172.0, slide=23, back=True)
MOVES["hammer"] = swing(HAMMER,
    (0.12, dict(hip=(-2, -24.0), lean=0.16, twist=0.3, hand=(10, -5), ang=-166.0, slide=22)),
    (0.27, dict(hip=(-4, -25.6), lean=-0.12, twist=0.5, ff=(8, 2), hand=(7, -14), ang=-152.0, slide=19)),
    (0.38, dict(hip=(-6, -26.0), lean=-0.26, twist=0.6, nod=0.05, ff=(10, 3.5), hand=(4, -15), ang=-160.0, slide=17, tail=0.2)),
    (0.45, dict(hip=(1, -24.6), lean=0.06, twist=0.2, fb=(-9, 1.6), ff=(15, 0), hand=(9, -13), ang=-92.0, slide=15, back=False, tail=0.9)),
    (0.52, dict(hip=(7, -18.4), lean=0.74, twist=-0.5, fb=(-13, 2.6), ff=(15, 0), hand=(13, 10), ang=34.0, slide=15, back=False, tail=1.4)),
    (0.7, dict(hip=(7, -18.0), lean=0.76, twist=-0.5, fb=(-13, 2.6), ff=(15, 0), hand=(13, 11), ang=35.0, slide=15, back=False, tail=0.2)),
    (0.8, dict(hip=(3, -21.0), lean=0.44, twist=-0.1, fb=(-10, 0), ff=(12, 0), hand=(10, 7), ang=-6.0, slide=17, back=False)),
    (0.9, dict(hip=(0, -24.6), lean=0.08, twist=0.2, fb=(-9, 0), ff=(9, 0), hand=(10, -4), ang=-96.0, slide=20, back=False)),
    grip=((9, 0), (24, 0)), hit=0.52, time=(0.26, 0.72), frames=[0.07, 0.14, 0.22, 0.31, 0.38, 0.43, 0.465, 0.49, 0.52, 0.6, 0.7, 0.76, 0.82, 0.88, 0.94])

# 지진 망치: 같은 자세에서 더 깊이 앉았다가 온몸으로 내려친다. 공중에서는 머리 위로 들어 멈췄다가 꽂는다
QUAKE = P(HAMMER, hip=(-1, -25.0), lean=0.14, fb=(-10, 0), ff=(8, 0), hand=(11, -3), ang=-172.0, slide=21)
MOVES["hammer2"] = swing(QUAKE,
    (0.14, dict(hip=(-3, -21.8), lean=0.24, twist=0.4, hand=(10, -4), ang=-168.0)),
    (0.28, dict(hip=(-5, -24.6), lean=-0.1, twist=0.6, ff=(8, 2), hand=(7, -14), ang=-152.0, slide=18, tail=0.2)),
    (0.39, dict(hip=(-7, -25.4), lean=-0.32, twist=0.7, nod=0.06, fb=(-11, 0), ff=(11, 4.5), hand=(3, -15), ang=-166.0, slide=16, tail=0.2)),
    (0.45, dict(hip=(1, -24.8), lean=0.06, twist=0.2, fb=(-10, 1.6), ff=(16, 0), hand=(9, -13), ang=-92.0, slide=15, back=False, tail=1.0)),
    (0.5, dict(hip=(8, -18.2), lean=0.72, twist=-0.6, fb=(-13, 2.8), ff=(16, 0), hand=(13, 9), ang=33.0, slide=15, back=False, tail=1.4)),
    (0.72, dict(hip=(8, -18.0), lean=0.74, twist=-0.6, fb=(-13, 2.8), ff=(16, 0), hand=(13, 10), ang=34.0, slide=15, back=False, tail=0.2)),
    (0.82, dict(hip=(3, -21.0), lean=0.44, twist=-0.1, fb=(-11, 0), ff=(12, 0), hand=(10, 7), ang=-6.0, slide=17, back=False)),
    (0.91, dict(hip=(0, -24.0), lean=0.08, twist=0.2, fb=(-10, 0), ff=(9, 0), hand=(10, -4), ang=-96.0, slide=19, back=False)),
    grip=((9, 0), (20, 0)), hit=0.5, time=(0.26, 0.62), frames=[0.07, 0.14, 0.21, 0.28, 0.34, 0.39, 0.43, 0.465, 0.5, 0.6, 0.72, 0.78, 0.84, 0.89, 0.95])
MOVES["hammer2_air"] = dict(grip=((9, 0), (20, 0)), hit=0.0, time=(0.1, 0.1), only=2, keys=[  # 앞의 반은 머리 위로 들어 멈추고, 뒤의 반은 내려친다
    (0.0, P(QUAKE, hip=(0, -28), lean=0.3, twist=0.4, fb=(-5, 11), ff=(6, 10), hand=(9, -8), ang=-164.0, slide=18, tail=0.6)),
    (0.3, P(QUAKE, hip=(0, -30), lean=-0.16, twist=0.6, fb=(-9, 15), ff=(6, 14), hand=(2, -14), ang=-150.0, slide=15, tail=0.4)),
    (0.5, P(QUAKE, hip=(0, -31), lean=-0.28, twist=0.6, nod=0.06, fb=(-11, 17), ff=(7, 16), hand=(0, -16), ang=-172.0, slide=15, tail=0.2)),
    (0.75, P(QUAKE, hip=(0, -30), lean=0.2, twist=0.2, nod=0.1, fb=(-10, 14), ff=(6, 12), hand=(7, -15), ang=-112.0, slide=15, back=False, tail=1.4)),
    (1.0, P(QUAKE, hip=(0, -26), lean=0.7, twist=-0.4, nod=0.0, fb=(-10, 8), ff=(8, 5), hand=(14, -2), ang=-8.0, slide=15, back=False, tail=2.0))], frames=[0.15, 0.3, 0.5, 0.65, 0.8, 0.9, 1.0])
MOVES["hammer2_land"] = dict(grip=((9, 0), (20, 0)), hit=0.0, time=(0.02, 0.5), only=2, keys=[
    (0.0, P(QUAKE, hip=(2, -12.4), lean=0.9, twist=-0.5, nod=-0.2, fb=(-13, 2), ff=(12, 0), hand=(14, 8), ang=36.0, slide=15, back=False, tail=1.6)),
    (0.45, P(QUAKE, hip=(2, -13.4), lean=0.88, twist=-0.5, nod=-0.2, fb=(-13, 2), ff=(12, 0), hand=(14, 9), ang=36.0, slide=15, back=False, tail=0.2)),
    (0.6, P(QUAKE, hip=(-1, -16.4), lean=0.7, twist=-0.3, nod=-0.1, fb=(-13, 1), ff=(12, 0), hand=(12, 9), ang=34.0, slide=16, back=False, tail=0.0)),
    (0.76, P(QUAKE, hip=(-1, -21.0), lean=0.4, twist=0.0, fb=(-11, 0), ff=(12, 0), hand=(10, 7), ang=-4.0, slide=17, back=False, tail=0.0)),
    (0.89, P(QUAKE, hip=(0, -24.0), lean=0.08, twist=0.2, hand=(10, -4), ang=-96.0, slide=19, back=False, tail=0.0)),
    (1.0, QUAKE)], frames=[0.25, 0.45, 0.55, 0.68, 0.8, 0.9])

# 전기톱: 허리에 붙이고 온몸으로 민다. 톱날은 게임에서 돌린다
SAW = P(hip=(0, -25.2), lean=0.1, twist=0.2, fb=(-8, 0), ff=(7, 0), hand=(1, 14), ang=8.0, swap=True)


def buzz(base, much):
    """엔진의 떨림. 몸은 가만있고 톱과 손만 한 도트 안쪽으로 떤다"""
    return [(i / 4, P(base, hand=(base["hand"][0] + x * much, base["hand"][1] + y * much), ang=base["ang"] + r * much))
            for i, (x, y, r) in enumerate([(0, 0, 0), (0.5, -0.45, -0.9), (-0.35, 0.4, 0.4), (0.4, 0.5, 0.9), (0, 0, 0)])]


MOVES["saw"] = dict(grip=((7.6, 2), (15.4, -7.6)), hit=0.0, time=(0.02, 0.2), keys=buzz(SAW, 0.0), frames=[0.25])
MOVES["saw_cut"] = dict(grip=((7.6, 2), (15.4, -7.6)), hit=0.0, time=(0.02, 0.2), loop=True,
    keys=buzz(P(SAW, hip=(5, -22.6), lean=0.34, twist=-0.4, nod=-0.1, fb=(-14, 2), ff=(14, 0), hand=(4, 12), ang=0.0, tail=0.6), 1.0), frames=[0.25, 0.5, 0.75])
SAW2 = P(hip=(0, -24.6), lean=0.04, twist=0.4, fb=(-10, 0), ff=(9, 0), hand=(-2, 13), ang=-16.0, swap=True)
MOVES["saw2"] = dict(grip=((6.4, 2), (15.6, -9.0)), hit=0.0, time=(0.02, 0.2), keys=buzz(SAW2, 0.0), frames=[0.25])
MOVES["saw2_cut"] = dict(grip=((6.4, 2), (15.6, -9.0)), hit=0.0, time=(0.02, 0.2), loop=True,
    keys=buzz(P(SAW2, hip=(3, -21.4), lean=0.26, twist=-0.2, nod=-0.05, fb=(-15, 0), ff=(15, 0), hand=(4, 11), ang=-2.0, tail=0.7), 1.0), frames=[0.25, 0.5, 0.75])

# 준비 자세에서는 무기가 조준을 조금만 따라간다. 위를 겨눴다고 얼굴을 가리거나 뒤집히지 않는다
for _n in ("bat", "bat2", "axe", "axe2", "axe2_coil", "hammer", "hammer2"):
    for _k in (0, -1):
        MOVES[_n]["keys"][_k][1]["follow"] = 0.3

AIMS = [math.radians(a) for a in (-90, -67.5, -45, -22.5, 0, 22.5, 45, 67.5, 90)]
COP_AIMS = [math.radians(a) for a in (-32, 0, 28)]


def glide(keys, t):
    """적어 둔 자세들을 멈칫거림 없이 잇는다. 값이 자세 사이를 넘어 튀지는 않는다(단조 3차 곡선)"""
    n = next(i for i in range(len(keys) - 1) if t <= keys[i + 1][0])
    (t0, a), (t1, b) = keys[n], keys[n + 1]
    h, k = t1 - t0, (t - t0) / (t1 - t0)

    def slope(i, get):
        if i == 0 or i == len(keys) - 1:
            return 0.0
        l, r = keys[i][0] - keys[i - 1][0], keys[i + 1][0] - keys[i][0]
        u, v = (get(keys[i][1]) - get(keys[i - 1][1])) / l, (get(keys[i + 1][1]) - get(keys[i][1])) / r
        return 0.0 if u * v <= 0 else 3 * (l + r) / ((2 * r + l) / u + (r + 2 * l) / v)

    def curve(get):
        m0, m1, y0, y1 = slope(n, get) * h, slope(n + 1, get) * h, get(a), get(b)
        return (2 * k ** 3 - 3 * k ** 2 + 1) * y0 + (k ** 3 - 2 * k ** 2 + k) * m0 + (3 * k ** 2 - 2 * k ** 3) * y1 + (k ** 3 - k ** 2) * m1

    out = {}
    for key in a:
        x, y = a[key], b[key]
        if isinstance(x, tuple) and isinstance(y, tuple):
            out[key] = tuple(curve(lambda p, i=i, key=key: p[key][i]) for i in range(len(x)))
        elif isinstance(x, bool) or x is None or y is None:
            out[key] = x if k < 0.5 else y
        else:
            out[key] = curve(lambda p, key=key: p[key])
    return out


def at_time(id, t):
    keys = MOVES[id]["keys"]
    if MOVES[id].get("smooth"):
        return glide(keys, t)
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return blend(a, b, (t - t0) / (t1 - t0))
    return keys[-1][1]


# --- 뽑기 -------------------------------------------------------------

TIP = {"knife": 31, "knife2": 34, "bat": 42, "bat2": 42, "spear": 57, "spear2": 57, "axe": 42, "axe2": 45, "shield": 25, "shield2": 25, "katana": 58, "katana2": 61, "hammer": 44, "hammer2": 48, "saw": 54, "saw2": 64}


def shrink_moves():
    """무기를 실제 비율로 줄인 만큼 쥐는 자리도 자루를 따라 옮긴다"""
    for n, m in MOVES.items():
        base = n.split("_")[0]
        a, b = weapons.fit(base)
        m["grip"] = tuple(g and (g[0] * a, g[1] * b) for g in m["grip"])
        m["keys"] = [(t, {**q, "slide": q["slide"] * a} if q.get("slide") is not None else q) for t, q in m["keys"]]
    for n in TIP:
        TIP[n] *= weapons.fit(n)[0]


shrink_moves()
COP_MOVES = [m for m in MOVES if "_" not in m] + ["saw_cut", "saw2_cut"]
SHOULDER = ("axe2", "bat2", "hammer", "hammer2")


BREATHS = 10


def times(name):
    """그릴 때들. 적어 둔 때 사이를 한 번 더 나눠 움직임을 잇는다"""
    m = MOVES[name]
    keys = [0.0] + m["frames"]
    ends = keys[1:] + [1.0 if not m.get("loop") else keys[-1] + 0.25]
    out = []
    for a, b in zip(keys, ends):
        out += [a, round((a + b) / 2, 4)]
    return out[:-1] if out[-1] >= 1.0 or not m["frames"] else out


def shapes(name):
    """동작에서 그릴 자세들. 끝에는 숨 쉬는 자세들과 뛰는 자세가 붙는다"""
    m = MOVES[name]
    out = [at_time(name, t) for t in times(name)]
    r = out[0]
    if name in ("hammer2_air", "hammer2_land", "axe2_spin") or m.get("loop"):
        return out
    for i in range(BREATHS):
        q = 0.5 - 0.5 * math.cos(i / BREATHS * math.tau)
        out.append(P(r, hip=(r["hip"][0], r["hip"][1] + 0.9 * q), lean=r["lean"] + 0.02 * q, hand=(r["hand"][0], r["hand"][1] + 0.9 * q), ang=r["ang"] + 1.6 * q, tail=r["tail"] + 0.08 * math.sin(i / BREATHS * math.tau)))
    base = name.split("_")[0]
    run = dict(lean=0.3, hip=(0, -26))
    if base not in SHOULDER and not base.startswith(("shield", "saw", "knife", "spear")):
        run.update(hand=(4, 11), ang=36.0, len=1.0, back=False)
    out.append(P(r, **run))
    return out


def trimmed(im):
    box = im.getbbox()
    if box is None:
        return None, 0, 0
    return im.crop(box), box[0] - OX * K, box[1] - OY * K


def bake(job):
    who, name, i, a = job
    look = HERO if who == "hero" else COP
    base, grip = name.split("_")[0], MOVES[name]["grip"]
    out = []
    for pose in shapes(name):
        cs, b, _ = layers_of(base, aimed(pose, a), grip, look)
        out.append(([trimmed(c) for c in cs], (round(b.hip[0], 1), round(b.hip[1], 1), round(b.shoulder[0], 1), round(b.shoulder[1] + 1.0, 1), round(pose["follow"], 2))))
    path = []
    hit = MOVES[name]["hit"]
    t0, t1 = max(0.0, hit - 0.17), min(1.0, hit + 0.24)
    c = Canvas(2, 2, 0, 0)
    for k in range(25):
        q = aimed(at_time(name, t0 + (t1 - t0) * k / 24), a)
        b = Body(c, q)
        low, _, _ = place(b, q, grip)
        r = (TIP[base] - grip[0][0]) * q["len"]
        ang = math.radians(q["ang"])
        path += [round(low[0], 1), round(low[1], 1), round(low[0] + math.cos(ang) * r, 1), round(low[1] + math.sin(ang) * r, 1), int(q["back"])]
    return job, out, (round(t0, 3), round(t1, 3), path)


def strides(look, legs, lean, back=0.0, sway=0.0, crouch=0.0):
    """걷는 다리만 [그림, 골반]"""
    c = Canvas(W, H, OX, OY)
    m = Man(c, plan(), legs, lean, 0.0, crouch)
    m.pose = dict(tail=back, sway=sway)
    trunk(m, look)
    cut(c, m, True)
    return trimmed(c.image()), (round(m.hip[0], 1), round(m.hip[1], 1))


class Atlas:
    def __init__(self, w=4096):
        self.w, self.items, self.seen = w, [], {}

    def add(self, im):
        if im is None:
            return -1
        key = (im.size, im.tobytes())
        if key not in self.seen:
            self.seen[key] = len(self.items)
            self.items.append(im)
        return self.seen[key]

    def pack(self, path):
        x = y = 1  # 칸 사이를 띄워야 늘려 그릴 때 옆 칸이 비치지 않는다
        tall = 0
        self.at = {}
        for i in sorted(range(len(self.items)), key=lambda k: -self.items[k].height):
            im = self.items[i]
            if x + im.width + 1 > self.w:
                x, y, tall = 1, y + tall + 2, 0
            self.at[i] = (x, y, im.width, im.height)
            x += im.width + 2
            tall = max(tall, im.height)
        out = Image.new("RGBA", (self.w, y + tall + 1))
        for i, r in self.at.items():
            out.paste(self.items[i], r[:2])
        out.save(Path(__file__).resolve().parent.parent / "art" / path, compress_level=4)
        return out.size


def main():
    aims = {"hero": AIMS, "cop": COP_AIMS}
    jobs = []
    for who, names in (("hero", list(MOVES)), ("cop", COP_MOVES)):
        for n in names:
            for i, a in enumerate(aims[who]):
                if "only" not in MOVES[n] or a == 0:
                    jobs.append((who, n, i, a))
    with Pool() as pool:
        done = pool.map(bake, jobs, chunksize=1)
    text = ["class_name Moves", "extends RefCounted", "## tools/fight.py 가 만든 파일. 손으로 고치지 않는다.",
            "## 근접 공격 그림의 칸. 한 칸은 그림 넷(뒤, 다리, 윗몸, 앞)의 [x, y, w, h, 발끝에서 잰 x, y](도트 수)와 골반 자리, 어깨 자리, 조준을 따라가는 몫으로 모두 29개다", "",
            "const AIMS := {%s}" % ", ".join('"%s": [%s]' % (k, ", ".join("%.4f" % a for a in v)) for k, v in aims.items()),
            "## hit: 맞는 때(0~1), wind: 맞기까지 걸리는 초, rest: 맞은 뒤 돌아오는 초, t: 칸마다의 때. 뒤에는 숨 쉬는 칸들(extra)과 뛰는 칸 하나가 더 있다",
            "const LIST := {"]
    for n, m in MOVES.items():
        extra = 0 if n in ("hammer2_air", "hammer2_land", "axe2_spin") or m.get("loop") else BREATHS
        text.append('\t"%s": {"hit": %s, "wind": %s, "rest": %s, "charge": %s, "extra": %d, "t": [%s]},' % (n, m["hit"], *m["time"], m.get("charge", 0.0), extra, ", ".join(map(str, times(n)))))
    text.append("}")
    start, trails, data, legs = {}, {}, {}, {}
    for who in aims:
        atlas, flat = Atlas(), []
        start[who] = {}
        for (w, n, i, _), frames, path in done:
            if w != who:
                continue
            start[who].setdefault(n, {})[i] = len(flat)
            trails.setdefault(who, {}).setdefault(n, {})[i] = path
            for layers, hip in frames:
                flat.append(([(atlas.add(im), x, y) for im, x, y in layers], hip))
        steps = [strides(HERO if who == "hero" else COP, q["legs"], q["lean"], q.get("back", 0.0), q.get("sway", 0.0)) for q in (hero_steps() if who == "hero" else cop_steps())]
        steps = [(atlas.add(im), x, y, hip) for (im, x, y), hip in steps]
        print(who, len(flat), atlas.pack("fight_%s.png" % who))
        nums = []
        for ls, hip in flat:
            for k, x, y in ls:
                nums += [*atlas.at[k], x, y] if k >= 0 else [0] * 6
            nums += hip
        data[who] = nums
        legs[who] = [[*atlas.at[k], x, y, *hip] for k, x, y, hip in steps]
    text.append("## 동작의 첫 칸: 겨눈 쪽마다\nconst START := {")
    for who in aims:
        text.append('\t"%s": {%s},' % (who, ", ".join('"%s": [%s]' % (n, ", ".join(str(v[i]) for i in sorted(v))) for n, v in start[who].items())))
    text.append("}\n## 걷는 다리: hero.png 와 같은 차례\nconst LEGS := {")
    for who in aims:
        text.append('\t"%s": %s,' % (who, legs[who]))
    text.append("}\n## 무기가 지나간 길: [첫 때, 끝 때, [손 x, y, 끝 x, y, 몸 너머인가] 25번]\nconst PATHS := {")
    for who in aims:
        text.append('\t"%s": {%s},' % (who, ", ".join('"%s": [%s]' % (n, ", ".join("[%s, %s, %s]" % v[i] for i in sorted(v))) for n, v in trails[who].items())))
    text.append("}\nconst CELLS := {")
    for who in aims:
        text.append('\t"%s": %s,' % (who, data[who]))
    text.append("}\n")
    (Path(__file__).resolve().parent.parent / "scripts" / "moves.gd").write_text("\n".join(text))


if __name__ == "__main__":
    main()
