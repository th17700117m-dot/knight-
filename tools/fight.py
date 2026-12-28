"""근접 공격 그림. 팔을 돌려 붙이지 않고, 동작마다 온몸의 자세를 정해 한 칸씩 그린다.

자리는 발밑이 (0, 0), 오른쪽이 앞, 아래가 양수다. 뼈 길이는 늘 같고, 무릎은 앞으로, 팔꿈치는 사람이 굽는 쪽으로만 굽는다.
자세(P)의 값
  hip: 골반 자리, lean: 윗몸이 앞으로 숙은 정도, twist: 어깨가 돌아간 정도(양수면 가까운 어깨가 뒤로 감긴다), nod: 고개
  fb, ff: 뒷발과 앞발의 (x, 바닥에서 뜬 높이)
  hand: 아랫손 자리(가슴에서 잰다), ang: 무기 각도(도, 0은 앞, -90은 위), len: 무기가 우리 쪽으로 누워 짧아 보이는 정도
  slide: 윗손이 자루에서 잡는 자리, back: 무기가 몸 너머에 있는가, off: 남는 손의 자리(한 손으로 쥘 때)
  tail: 코트 자락이 날리는 정도"""
import math

import numpy as np
from PIL import Image

import weapons
from armory import S, shrink
from gen_sprites import BOOTS, GLOVE, JACKET, JEANS, SLEEVE, Look, Man, coat_gear, coat_tail, gas_mask, knee_pads, plan
from pixel import Canvas

W, H, OX, OY = 210, 160, 90, 126
HERO = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=coat_gear)
UPPER, FORE = 9.5, 9.5

READY = dict(hip=(0, -26.6), lean=0.05, twist=0.3, nod=0.0, fb=(-6, 0), ff=(6, 0), hand=(4, 8), ang=-60.0, len=1.0, slide=None, back=False, off=None, tail=0.1)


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

    def limb(self, s, hand, sleeve, glove):
        c, p = self.c, self.p
        dx, dy = hand[0] - s[0], hand[1] - s[1]
        d = math.hypot(dx, dy)
        full = UPPER + FORE - 0.05
        if d > full:  # 팔은 늘어나지 않는다. 어깨가 따라 나간다
            k = min(3.5, d - full)
            s = (s[0] + dx / d * k, s[1] + dy / d * k)
        e = joint(s, hand, UPPER, FORE, False)
        c.limb(s, e, *p["rarm"], sleeve)
        c.limb(e, hand, *p["rfarm"], sleeve)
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


def put_weapon(c, id, at, ang, squash, u):
    """자루의 u 자리가 at에 오도록 무기를 놓는다"""
    im, u0, v0 = blade(id)
    q = 4
    ca, sa = math.cos(ang), math.sin(ang)
    k = S / q
    # 화면 자리 -> 무기 그림 자리
    cx, cy = (at[0] + OX) * q, (at[1] + OY) * q
    sq = max(0.12, squash)
    m = (ca * k / sq, sa * k / sq, 0, -sa * k, ca * k, 0)
    m = (m[0], m[1], u0 + u * S - m[0] * cx - m[1] * cy, m[3], m[4], v0 - m[3] * cx - m[4] * cy)
    big = im.transform((W * q, H * q), Image.AFFINE, m, Image.BILINEAR)
    a = np.asarray(big, np.float32).copy()
    a[..., :3] = np.where(a[..., 3:4] > 0, a[..., :3] * 255.0 / np.maximum(1, a[..., 3:4]), 0)
    s = np.asarray(shrink(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (W, H), 0))
    on = s[..., 3] > 0
    c.px[on] = s[on][:, :3]
    c.a |= on


def aimed(p, a):
    """겨눈 쪽(라디안)으로 자세를 기울인다. 허리, 어깨, 손이 나눠서 돈다"""
    q = dict(p)
    share = p.get("follow", 1.0)
    a *= share
    q["lean"] = p["lean"] + a * (0.34 if a > 0 else 0.3)
    q["nod"] = p["nod"] + a * 0.22
    turn = a * 0.62
    hx, hy = p["hand"]
    q["hand"] = (hx * math.cos(turn) - hy * math.sin(turn), hx * math.sin(turn) + hy * math.cos(turn))
    q["ang"] = p["ang"] + math.degrees(a) * 0.95
    q["hip"] = (p["hip"][0] - a * 1.5, p["hip"][1] + max(0.0, a) * 4.0)
    return q


def draw(id, pose, grip, look=HERO, legs=True, upper=True):
    """자세 하나를 그린다. grip: (아랫손, 윗손)이 잡는 자루 자리. 윗손이 None이면 한 손 무기
    [그림 판, 무기 뿌리, 무기 끝 방향]"""
    c = Canvas(W, H, OX, OY)
    b = Body(c, pose)
    lo, hi = grip
    if pose["slide"] is not None:
        hi = pose["slide"]
    ang = math.radians(pose["ang"])
    d = (math.cos(ang), math.sin(ang))
    chest = (b.shoulder[0], b.shoulder[1] + 1.0)
    low = [chest[0] + pose["hand"][0], chest[1] + pose["hand"][1]]
    two = hi is not None and pose["off"] is None
    gap = (hi - lo) * pose["len"] if two else 0.0
    for _ in range(30):  # 두 손이 모두 닿는 자리까지 무기를 당긴다
        done = True
        for s, off in ((b.far if two else b.near, 0.0), (b.near, gap)):
            h = (low[0] + d[0] * off, low[1] + d[1] * off)
            v = (h[0] - s[0], h[1] - s[1])
            n = math.hypot(*v)
            if n > UPPER + FORE + 1.0:
                k = (n - UPPER - FORE - 0.9) / n
                low[0] -= v[0] * k
                low[1] -= v[1] * k
                done = False
        if done:
            break
    low = tuple(low)
    top = (low[0] + d[0] * gap, low[1] + d[1] * gap)
    if two:
        near, far = top, low
        if pose.get("swap"):
            near, far = low, top
    else:
        near = low
        o = pose["off"] or (4, 9)
        far = (chest[0] + o[0], chest[1] + o[1])
    if legs:
        if look.coat:
            coat_tail(b, pose["tail"], 0, False)
        b.legs.reverse()  # 0이 가까운 다리: 오른손잡이는 오른발이 뒤에 있다
        b.legs.reverse()
        b.leg(1, look.pants, BOOTS)
        b.leg(0, look.pants, BOOTS)
        if look.coat:
            knee_pads(b)
    if upper:
        if pose["back"]:
            b.limb(b.far, far, look.sleeve, look.hand)
            put_weapon(c, id, low, ang, pose["len"], lo)
        else:
            b.limb(b.far, far, look.sleeve, look.hand)
        b.body(look.jacket, look.pants)
        if look.coat:
            coat_tail(b, pose["tail"], 0, True)
        if look.extra:
            look.extra(b)
        look.head(b)
        if not pose["back"]:
            put_weapon(c, id, low, ang, pose["len"], lo)
            if two:
                b.fist(far, look.hand)
        b.limb(b.near, near, look.sleeve, look.hand)
    return c, low, d


# --- 동작 -------------------------------------------------------------
# MOVES[무기] = {grip, ready, keys: [(시각 0~1, 자세)], hit: 맞는 순간, frames: 그릴 시각들}

BAT = P(hip=(-1, -26.4), lean=0.02, twist=0.75, fb=(-7, 0), ff=(7, 0), hand=(-3.5, 3.5), ang=-112.0, tail=0.1)
AXE = P(hip=(0, -26.6), lean=0.08, twist=0.35, fb=(-6, 0), ff=(7, 0), hand=(0, 13), ang=-52.0, slide=26, tail=0.1)
KATANA = P(hip=(0, -25.8), lean=0.1, twist=0.2, fb=(-8, 0), ff=(8, 0), hand=(8, 11), ang=-38.0, tail=0.15)

MOVES = {
    "bat": dict(grip=(11.6, 15.8), hit=0.42, keys=[
        (0.0, BAT),
        (0.14, P(BAT, hip=(-4.5, -24.8), lean=-0.06, twist=1.15, ff=(5, 4.5), hand=(-7, 1.5), ang=-138.0, tail=0.0)),  # 앞발을 들고 뒤로 감는다
        (0.26, P(BAT, hip=(-1, -24.0), lean=0.0, twist=0.95, ff=(13, 0), hand=(-5, 4.5), ang=-166.0, len=0.95, tail=0.2)),  # 내딛는다
        (0.34, P(BAT, hip=(2.5, -23.6), lean=0.02, twist=0.2, fb=(-10, 1.0), ff=(13, 0), hand=(3, 7), ang=-232.0, len=0.6, tail=0.7)),  # 골반이 먼저 돌고 배트가 끌려온다
        (0.42, P(BAT, hip=(4.5, -23.8), lean=-0.05, twist=-0.6, nod=0.12, fb=(-11, 2.2), ff=(13, 0), hand=(11, 5), ang=-358.0, tail=1.0)),  # 맞는 순간
        (0.52, P(BAT, hip=(5, -24.2), lean=-0.12, twist=-1.1, nod=0.15, fb=(-11, 2.6), ff=(13, 0), hand=(9, -1), ang=-408.0, len=0.85, tail=0.9)),
        (0.64, P(BAT, hip=(5, -24.6), lean=-0.16, twist=-1.25, nod=0.18, fb=(-11, 2.6), ff=(13, 0), hand=(4, -5), ang=-486.0, len=0.8, back=True, tail=0.5)),  # 어깨 너머까지 돌린다
        (0.76, P(BAT, hip=(4, -24.8), lean=-0.12, twist=-1.1, nod=0.12, fb=(-10, 1.6), ff=(12, 0), hand=(4, -4), ang=-494.0, len=0.8, back=True, tail=0.2)),
        (0.88, P(BAT, hip=(1, -25.0), lean=0.0, twist=-0.1, fb=(-8, 0), ff=(9, 1.5), hand=(3, 2), ang=-460.0, len=0.95, tail=0.0)),
        (1.0, P(BAT, ang=-472.0)),
    ], frames=[0.07, 0.14, 0.26, 0.32, 0.365, 0.42, 0.47, 0.54, 0.66, 0.78, 0.89]),
    "axe": dict(grip=(11.4, 22.0), hit=0.5, keys=[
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
    "katana": dict(grip=(10.4, 16.8), hit=0.4, keys=[
        (0.0, KATANA),
        (0.16, P(KATANA, hip=(-3, -22.6), lean=0.24, twist=-0.7, nod=-0.05, fb=(-11, 0), ff=(8, 0), hand=(3, 15), ang=160.0, len=0.9, back=True, tail=0.2)),  # 허리춤으로 칼을 거둔다
        (0.28, P(KATANA, hip=(-3, -21.0), lean=0.34, twist=-1.0, nod=-0.1, fb=(-12, 0), ff=(9, 2.0), hand=(0, 16), ang=165.0, len=0.9, back=True, tail=0.3)),
        (0.35, P(KATANA, hip=(4, -20.4), lean=0.3, twist=-0.5, nod=-0.08, fb=(-15, 1.6), ff=(19, 0), hand=(10, 12), ang=92.0, len=0.55, off=(-5, 16), tail=1.0)),
        (0.4, P(KATANA, hip=(6, -20.2), lean=0.22, twist=0.1, nod=-0.05, fb=(-17, 2.2), ff=(19, 0), hand=(18, 5), ang=2.0, off=(-7, 15), tail=1.3)),  # 앞으로 깊이 내딛으며 벤다
        (0.47, P(KATANA, hip=(6.5, -20.6), lean=0.1, twist=0.8, nod=0.05, fb=(-17, 2.2), ff=(19, 0), hand=(12, -7), ang=-52.0, off=(-6, 14), tail=1.0)),
        (0.56, P(KATANA, hip=(6.5, -21.0), lean=0.02, twist=1.1, nod=0.08, fb=(-17, 1.8), ff=(19, 0), hand=(4, -13), ang=-80.0, off=(-4, 14), tail=0.5)),  # 칼끝이 하늘로 빠진다
        (0.72, P(KATANA, hip=(5, -21.8), lean=0.04, twist=1.0, nod=0.05, fb=(-15, 1.0), ff=(17, 0), hand=(4, -11), ang=-76.0, off=(-2, 13), tail=0.1)),
        (0.86, P(KATANA, hip=(1, -23.6), lean=0.08, twist=0.5, fb=(-10, 0), ff=(11, 1.0), hand=(7, 4), ang=-48.0, tail=0.0)),
        (1.0, P(KATANA, ang=-38.0)),
    ], frames=[0.08, 0.17, 0.28, 0.33, 0.365, 0.4, 0.44, 0.5, 0.6, 0.74, 0.87]),
}
CD = {"bat": 0.6, "axe": 0.95, "katana": 0.5}
AIMS = [math.radians(a) for a in (-62, -32, 0, 28, 52)]


def at_time(id, t):
    keys = MOVES[id]["keys"]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return blend(a, b, (t - t0) / (t1 - t0))
    return keys[-1][1]
