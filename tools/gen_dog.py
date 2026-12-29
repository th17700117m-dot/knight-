"""개 좀비가 죽는 모습(art/dog_dead.png). 옆으로 눕기, 엎드려 뻗기, 등 대고 눕기 세 가지를 관절마다 자세를 정해 그린다.

줄은 개 다섯 종 x 죽는 모습 셋, 칸은 열두 개. 자리는 발밑이 (0, 0), 오른쪽이 앞이다.
자세의 값
  p: 골반, c: 가슴, h: 머리 자리(몸길이를 곱하기 전), turn: 머리가 돌아간 각도(양수면 코가 아래로)
  fn, ff, hn, hf: 가까운 앞다리, 먼 앞다리, 가까운 뒷다리, 먼 뒷다리 [윗마디 각도, 아랫마디 각도, 길어 보이는 몫]
     각도는 0이 아래, 양수면 앞, 파이면 위
  low: 우리 쪽으로 뻗은 다리가 바닥 줄보다 내려오는 거리, tail: 꼬리 각도, jaw: 벌어진 턱, roll: 0이면 등이 위, 1이면 배가 위"""
import math
from pathlib import Path

from PIL import Image

from sculpt import tinted
from gen_sprites import DOGS, along, dog_cheek, dog_guts, dog_wound, raw_mat, Canvas, Mat, folds, layers, polar, rotten

N = 12
W, H, OX, OY = 104, 64, 52, 50
STAND = dict(p=(-12, -18), c=(11, -18), h=(19, -25), turn=0.0, fn=(0.1, -0.25, 1), ff=(0.3, -0.05, 1), hn=(0.1, -0.35, 1), hf=(0.3, -0.15, 1), tail=-1.8, jaw=0.6, roll=0.0, low=0.0)


def K(base, **kw):
    q = dict(base)
    q.update(kw)
    return q


# 다리가 풀려 앞부터 주저앉고, 우리 쪽으로 기울어 옆으로 눕는다. 머리가 조금 늦게 떨어지고 다리가 한 번 떨린다
BUCKLE = K(STAND, p=(-12, -17), c=(11, -11), h=(20, -13), turn=0.5, fn=(1.2, -1.3, 1), ff=(1.35, -1.1, 1), hn=(0.35, -0.6, 1), hf=(0.55, -0.4, 1), jaw=1.6)
SINK = K(BUCKLE, p=(-12, -11), c=(12, -7), h=(22, -10), turn=0.35, fn=(1.45, 0.2, 1), ff=(1.6, 0.6, 1), hn=(1.25, -0.9, 1), hf=(1.4, -0.7, 1), tail=-1.2)
TIP = K(SINK, p=(-12, -7), c=(12, -6.5), h=(22.5, -10.5), turn=0.1, fn=(1.3, 0.9, .8), ff=(1.45, 1.1, .9), hn=(1.0, 0.2, .8), hf=(1.2, 0.5, .85), tail=-1.35, low=4.0)
SIDE = K(TIP, p=(-12, -4.6), c=(12, -4.8), h=(23, -4.0), turn=0.3, fn=(0.62, 0.8, .62), ff=(1.02, 1.2, .8), hn=(0.05, 0.35, .6), hf=(0.5, 0.8, .74), tail=-1.42, jaw=1.4, low=7.0)
SIDE_UP = K(SIDE, h=(23, -5.4), turn=0.1, fn=(0.8, 1.3, .7), hn=(0.25, 0.9, .68), jaw=0.9)
# 달리던 힘으로 앞으로 고꾸라져 배로 미끄러진다
TRIP = K(STAND, p=(-12, -19), c=(12, -10), h=(21, -10), turn=0.65, fn=(-0.5, -1.4, 1), ff=(-0.2, -1.2, 1), hn=(-0.5, -0.8, 1), hf=(-0.2, -0.7, 1), jaw=1.4)
DIVE = K(TRIP, p=(-12, -14), c=(13, -6), h=(23, -5), turn=0.35, fn=(0.7, 1.2, 1), ff=(0.9, 1.35, 1), hn=(-1.0, -1.5, 1), hf=(-0.8, -1.3, 1), tail=-2.3)
FLAT = K(DIVE, p=(-13, -5.2), c=(12, -5.6), h=(22.5, -5.5), turn=0.08, fn=(1.35, 1.52, 1), ff=(1.5, 1.6, 1.08), hn=(-1.25, -1.52, 1), hf=(-1.42, -1.62, 1.08), tail=-1.5, jaw=0.9)
FLAT_UP = K(FLAT, c=(12, -7), h=(22.5, -8.4), turn=-0.12, jaw=1.6)
# 맞은 힘에 들려 한 바퀴 돌다 만 채 등으로 떨어진다. 다리는 접힌 채 늘어진다
REAR = K(STAND, p=(-11, -17), c=(9, -24), h=(15, -32), turn=-0.7, fn=(1.4, 0.2, 1), ff=(1.7, 0.5, 1), hn=(0.5, -0.3, 1), hf=(0.7, 0.0, 1), jaw=1.8)
OVER = K(REAR, p=(-11, -13), c=(10, -17), h=(17, -24), turn=-1.2, fn=(1.7, 1.0, .5), ff=(2.2, 1.0, .7), hn=(1.0, 0.7, .5), hf=(1.5, 0.8, .7), roll=0.5)
DROP = K(OVER, p=(-12, -6), c=(11, -7), h=(20, -9), turn=-2.2, fn=(2.7, 1.2, .8), ff=(2.9, 1.0, .8), hn=(-2.6, -1.0, .85), hf=(2.6, 3.2, .9), roll=1.0, tail=-1.2)
BACK = K(DROP, p=(-12, -5.4), c=(11, -5.8), h=(20.5, -4.4), turn=-2.62, fn=(2.5, 0.35, .62), ff=(2.95, 0.9, .66), hn=(-2.0, -1.0, .8), hf=(-2.75, -1.75, .85), tail=-1.45, jaw=1.7)
BACK_UP = K(BACK, h=(20.5, -5.6), fn=(2.7, 0.9, .7), ff=(3.1, 1.4, .72), hn=(-2.3, -1.4, .85), hf=(-2.95, -2.1, .9))

DEATHS = [
    [(0, STAND), (2, BUCKLE), (4, SINK), (6, TIP), (7.5, SIDE), (8.5, SIDE_UP), (10, SIDE), (11, SIDE)],
    [(0, STAND), (2, TRIP), (4, DIVE), (6, FLAT), (7.3, FLAT_UP), (8.6, FLAT), (11, FLAT)],
    [(0, STAND), (2, REAR), (4, OVER), (6, DROP), (7.2, BACK), (8.4, BACK_UP), (10, BACK), (11, BACK)],
]


def mix(a, b, k):
    if isinstance(a, tuple):
        return tuple(mix(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def pose(keys, i):
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if i <= t1:
            k = (i - t0) / (t1 - t0)
            return {n: mix(a[n], b[n], k) for n in a}
    return keys[-1][1]


def draw(b, q):
    c = Canvas(W, H, OX, OY)
    seed, L, T, wide = b["seed"], b["leg"], b["body"], b["long"]
    coat = Mat(b["fur"], layers(rotten(0.2), folds(3, -0.6), *([b["mark"]] if b["mark"] else [])), seed=seed)
    plain = Mat(b["fur"], layers(rotten(0.2), folds(3, -0.6)), seed=seed)
    face = Mat(b["fur"], folds(3, -0.6), seed=seed)
    dark = Mat(b["fur"], spread=0.5, seed=seed)
    dark.ramp = (dark.ramp * 0.72).astype(int)
    skin = Mat("#a07a70", folds(3, -0.6), seed=seed)  # 털이 벗겨진 배
    low = max(0.0, 1.0 - max(0.0, -q["p"][1] - 6.0) / 12.0)  # 누울수록 다리 길이와 몸 굵기가 바닥을 정한다
    tall = (L * 2 + 1) / 18.0

    def put(v):
        y = v[1] * tall * (1 - low) + v[1] * T * low
        return (v[0] * wide, y)
    p, ch, h = put(q["p"]), put(q["c"]), q["h"]
    h = (ch[0] + (h[0] - q["c"][0]), ch[1] + (h[1] - q["c"][1]) * (T if low > 0.5 else 1.0) + (3 if T > 1.2 and low < 0.5 else 0))
    roll = q["roll"]
    side = math.cos(roll * math.pi)  # 1이면 등이 위, -1이면 배가 위

    def leg(at, name, front, m, drop):
        a, k, s = q[name]
        root = (at[0], at[1] + drop * T)
        knee = polar(root, a, L * s)
        foot = polar(knee, k, L * s)
        ground = -0.8 + q["low"]
        if foot[1] > ground:  # 바닥을 뚫지 않는다
            foot = (foot[0], ground)
            knee = (knee[0], min(knee[1], ground - 1.0))
        bare = m is plain and b["bare"] == ("front" if front else "back")
        c.limb(root, knee, (2.8 if front else 3.4) * T, 1.8 * T, raw_mat(seed + 61) if bare and b["gore"] == "flay" else m)
        c.limb(knee, foot, 1.7 * T, 1.1 * T, raw_mat(seed + 62) if bare else m)
        if bare:
            c.line(along(knee, foot, 0.2), along(knee, foot, 0.85), "#d8ccac")
        toe = polar(foot, k + (0.9 if front else 1.2) * (1 if roll < 0.5 else -1), 1.8)
        toe = (toe[0], min(toe[1], ground))
        c.limb(foot, toe, 1.2, 1.0, m)
    under = 1.2 * side
    leg((ch[0] - 1, ch[1]), "ff", True, dark, under)
    leg((p[0] + 1, p[1]), "hf", False, dark, under)
    root = (p[0] - 3, p[1] - 1.5 * side)
    a = q["tail"]
    c.limb(root, polar(root, a, 3 + b["tail"]), 1.6, 0.7, coat)
    mid = ((p[0] + ch[0]) / 2, (p[1] + ch[1]) / 2)
    c.limb((p[0], p[1]), mid, 4.6 * T, 4.2 * T, coat)
    c.limb(mid, ch, 4.8 * T, 5.8 * T, coat)
    if roll > 0.3:  # 위로 드러난 배
        up = -2.6 * T * min(1.0, (roll - 0.3) / 0.5)
        c.limb((p[0] + 2, p[1] + up), (ch[0] - 1, ch[1] + up - 0.6), 2.0 * T, 2.8 * T, skin, False)
    if b.get("chest"):
        c.limb((ch[0] + 2, ch[1] + side), (ch[0] + 3, ch[1] + 3 * side), 2.6, 2.2, Mat(b["chest"]))
    dog_wound(c, b, ch, mid, T, seed, side if abs(side) > 0.3 else 0.3)
    # 머리
    n = (ch[0] + 1, ch[1] - 1.5 * side)
    c.limb(n, h, 4.4 * T, 3.4 * T, coat)
    ca, sa = math.cos(q["turn"]), math.sin(q["turn"])
    c.turned = (ca, sa, h[0], h[1], h[0], h[1])
    x, y = h
    far, fat = b["muzzle"]
    jaw = q["jaw"]
    c.limb((x, y), (x + 2, y), 4.0 * T, 3.6 * T, face)
    c.limb((x + 2, y + 4), (x + far, y + 5 + 1.8 * jaw), 1.4, 0.9, face)
    c.limb((x + 2, y + 0.6), (x + 1.5 + far, y + 1.6), fat, fat * 0.65, Mat(b["chest"]) if b.get("chest") else face)
    c.line((x + 3, y + 3.6), (x + 1.5 + far, y + 3.4), "#d8ceb0")
    c.dot(x + 2 + far, y + 0.6, "#120e14", 2, 2)
    if b["ear"] == "flop":
        c.limb((x - 1.5, y - 2.5), (x - 2.5, y + 2.5), 1.6, 1.3, dark)
    else:  # 힘없이 뒤로 눕는다
        c.limb((x - 1, y - 2.5), (x - 6.0, y - 3.0), 1.7, 0.9, dark)
    dog_cheek(c, x, y, far, jaw)
    c.dot(x + 1.5, y - 2.0, "#1a0e14", 4, 2)
    c.dot(x + 2.5, y - 1.5, "#6a3a34", 1, 1)  # 불이 꺼진 눈
    c.turned = None
    leg((ch[0] + 1, ch[1]), "fn", True, plain, under)
    leg((p[0] - 1, p[1]), "hn", False, plain, under)
    return tinted(c.image(), c.a)


def main():
    out = Image.new("RGBA", (W * N, H * len(DOGS) * 3))
    for r, b in enumerate(DOGS):
        for k, keys in enumerate(DEATHS):
            for i in range(N):
                im = draw(b, pose(keys, i))
                out.paste(im, (i * W, (r * 3 + k) * H))
    out.save(Path(__file__).resolve().parent.parent / "art" / "dog_dead.png")
    return out


if __name__ == "__main__":
    main()
