"""거인 좀비가 죽는 모습(art/giant_fall.png). 비틀거리다 무릎을 꿇고 앞으로 엎어지거나, 뒤로 나자빠진다.

몸은 giants.py 의 붓을 그대로 쓰고, 뼈대만 땅에 닿는 곳(무릎, 배, 가슴, 머리)마다 받쳐 세운다. 땅 밑으로 내려간 살은 잘려 바닥에 눌린다.
거인마다 두 줄(앞으로, 뒤로), 한 줄에 16칸"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

import gen_sprites as G
import giants

N = 16
W, H, OX, OY = 312, 172, 156, 168


class Rig:
    """hip 의 높이를 땅에 닿는 부위로 정하는 뼈대. giants.brute 가 쓰는 이름만 갖춘다"""

    def __init__(self, p, pose):
        legs, arms, lean, nod, x = pose
        self.p = p
        hip = (0.0, 0.0)
        j = []
        for a, k in legs:
            knee = giants.polar(hip, a, p["thigh"])
            j.append((knee, giants.polar(knee, a - k, p["shin"]), a - k))
        neck = giants.polar(hip, math.pi - lean, p["torso"])
        shoulder = giants.polar(hip, math.pi - lean, p["torso"] * 0.88)
        skull = giants.polar(neck, math.pi - lean - nod, p["neck"] + p["head"][1] * 0.8)
        flat = abs(math.sin(lean))
        low = max([q[0][1] + p["rthigh"][1] * 0.9 for q in j] + [q[1][1] + p["rshin"][1] for q in j]
                  + [p["waist"] * 0.8 * flat, shoulder[1] + p["chest"] * 0.75 * flat, skull[1] + p["head"][1] * 0.9])

        def up(q):
            return (q[0] + x, q[1] - low)
        self.hip, self.neck, self.shoulder, self.skull = up(hip), up(neck), up(shoulder), up(skull)
        self.legs = [(up(a), up(b), c) for a, b, c in j]
        # 땅속으로 들어간 손은 팔꿈치를 굽혀 바닥에 얹는다
        fixed = []
        for a, b in arms:
            s = self.shoulder
            e = giants.polar(s, a, p["uarm"])
            if e[1] > -p["rarm"][1]:
                a = math.copysign(math.acos(max(-1, min(1, (-p["rarm"][1] - s[1]) / p["uarm"]))), a)
                e = giants.polar(s, a, p["uarm"])
            w = giants.polar(e, b, p["farm"])
            if w[1] > -p["rfarm"][1]:
                b = math.copysign(math.acos(max(-1, min(1, (-p["rfarm"][1] - e[1]) / p["farm"]))), b)
            fixed.append((a, b))
        self.arms = fixed


def pose(legs, arms, lean, nod, x):
    return (legs, arms, lean, nod, x)


STAND = pose([(0.2, 0.25), (-0.25, 0.12)], [(0.42, 0.7), (0.05, 0.4)], 0.16, 0.2, 0)
FRONT = [(0, STAND),
         (2, pose([(-0.1, 0.35), (0.45, 0.3)], [(-0.5, -0.1), (-0.8, -0.3)], -0.1, -0.55, 0)),     # 맞고 윗몸이 젖혀진다
         (4, pose([(0.7, 0.8), (-0.3, 0.5)], [(0.7, 0.9), (0.5, 0.6)], 0.4, 0.3, 5)),               # 한 발 내딛는다
         (6, pose([(1.35, 1.5), (-0.1, 1.45)], [(0.5, 0.35), (0.3, 0.15)], 0.42, 0.55, 8)),         # 한쪽 무릎
         (8, pose([(0.35, 1.75), (0.0, 1.55)], [(0.25, 0.1), (0.05, -0.05)], 0.22, 0.75, 10)),      # 두 무릎. 팔이 늘어지고 고개가 떨어진다
         (9, pose([(0.3, 1.75), (-0.02, 1.55)], [(0.3, 0.15), (0.12, 0.0)], 0.3, 0.8, 11)),
         (11, pose([(-0.45, 1.05), (-0.65, 0.85)], [(0.5, 0.75), (0.3, 0.5)], 1.0, 0.45, 20)),      # 앞으로 기운다
         (12, pose([(-1.05, 0.5), (-1.2, 0.35)], [(0.7, 0.2), (1.5, 1.7)], 1.5, -0.25, 28)),         # 바닥에 닿는다
         (13, pose([(-1.1, 0.9), (-1.25, 0.6)], [(0.5, -0.9), (2.0, 1.85)], 1.48, -0.4, 29)),         # 팔과 다리가 한 박자 늦게 튄다
         (15, pose([(-0.95, 0.72), (-1.38, 0.2)], [(0.3, -1.45), (1.3, 1.5)], 1.56, -0.22, 30))]    # 한 팔은 앞으로, 한 팔은 배 밑에
BACK = [(0, STAND),
        (2, pose([(0.35, 0.2), (-0.3, 0.3)], [(1.1, 1.5), (0.8, 1.3)], -0.35, -0.7, 0)),           # 머리가 뒤로 꺾인다
        (4, pose([(0.5, 0.35), (-0.55, 0.5)], [(1.5, 1.9), (1.2, 1.7)], -0.3, -0.5, -6)),           # 뒤로 한 발
        (6, pose([(0.95, 1.0), (0.4, 0.95)], [(1.7, 2.2), (1.5, 2.1)], -0.6, -0.3, -13)),
        (8, pose([(1.4, 1.15), (1.05, 1.2)], [(1.9, 2.4), (1.7, 2.3)], -1.05, 0.0, -22)),           # 엉덩방아
        (10, pose([(1.62, 0.7), (1.4, 0.9)], [(2.4, 2.8), (2.1, 2.7)], -1.5, 0.15, -28)),           # 등이 닿는다
        (11, pose([(1.95, 1.0), (1.7, 1.2)], [(2.2, 2.5), (3.1, 3.3)], -1.52, 0.3, -29)),         # 다리가 들렸다가
        (13, pose([(1.75, 1.35), (1.45, 0.25)], [(1.3, 2.0), (4.2, 4.5)], -1.6, -0.05, -30)),
        (15, pose([(2.15, 2.05), (1.5, 0.12)], [(0.55, 1.5), (4.9, 4.75)], -1.6, -0.12, -30))]    # 한 무릎은 세우고 한 다리는 뻗는다


def at(keys, i):
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if a <= i <= b:
            return G.mix(p, q, (i - a) / (b - a))
    return keys[-1][1]


def frame(s, back, i):
    legs, arms, lean, nod, x = at(BACK if back else FRONT, i)
    m = Rig(s["plan"], (legs, arms, lean, nod, x))
    im = giants.brute(s, m, m.arms, 8 if i < 9 else 0, (W, H), (OX, OY))
    a = np.array(im)
    # 바닥에 눌린 밑면: 땅 아래는 자르고 닿은 자리에 어두운 선을 긋는다
    a[OY + 1:, :, 3] = 0
    foot = a[OY, :, 3] > 0
    a[OY, foot, :3] = (18, 12, 16)
    if i >= 12:
        a[OY - 1, foot, :3] = (a[OY - 1, foot, :3] * 0.55).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def looks():
    out = []
    old = G.zombie_rows
    G.zombie_rows = lambda variants, *a, **k: out.extend(variants)
    G.brutes()
    G.zombie_rows = old
    return out


if __name__ == "__main__":
    kinds = looks()
    made = G.many([(frame, (s, back, i)) for s in kinds for back in (False, True) for i in range(N)])
    page = Image.new("RGBA", (W * N // 2, H * 2 * 2 * len(kinds)))
    for k, im in enumerate(made):
        page.paste(im, (k % (N // 2) * W, k // (N // 2) * H))
    page.save(Path(__file__).resolve().parent.parent / "art/giant_fall.png")
    b = Image.new("RGBA", page.size, (84, 86, 98, 255))
    b.alpha_composite(page)
    b.crop((0, H, W * 8, H * 2)).crop((W * 2, 40, W * 8, H)).save("/tmp/c.png")
    b.crop((0, H * 4, W * 8, H * 12)).resize((W * 6, H * 6)).save("/tmp/c2.png")
