"""배경에 남은 사람들. 주인공과 같은 뼈대(gen_sprites.py 의 Man)로 그려 비율과 도트가 같다."""
import math

import numpy as np
from PIL import Image

import collapse
import gen_sprites as G
from gen_sprites import Look, Mat, band, folds, layers, ramp, stains

PALE = "#a08a74"
BLOOD = "#5a161c"

# 자세: 윗몸 숙임, 고개, 두 다리(허벅지, 무릎), 두 팔(위팔, 아래팔), 자리, 짚은 손
POSES = {
    "slump": (-0.10, 0.85, [(1.50, 0.06), (1.36, -0.06)], [(0.30, 0.95), (0.55, 1.25)], 0.0, 0.0),  # 벽에 기대 두 다리를 뻗고 고개를 떨궜다
    "knee": (-0.20, -0.25, [(2.25, 2.15), (1.46, 0.02)], [(0.75, 1.75), (-0.25, 0.25)], 0.0, 0.0),  # 무릎 하나를 세우고 고개를 뒤로 기댔다
    "fold": (0.62, 0.7, [(1.52, 2.95), (1.40, 2.75)], [(0.15, 0.55), (0.45, 0.8)], 0.0, 0.0),  # 책상다리로 앉아 앞으로 꺾였다
    "hug": (0.18, 0.75, [(2.30, 2.30), (2.12, 2.10)], [(0.62, 1.02), (0.7, 1.15)], 0.0, 0.0),  # 두 무릎을 끌어안았다
}


def cloth(c, seed, dirt=0.18):
    return Mat(c, layers(folds(4), stains(dirt)), seed=seed)


def face(hair, style, beard=None):
    """눈을 감은 얼굴. style: short, long, bun, cap"""
    def draw(m):
        c = m.c
        x, y = m.skull
        rx, ry = m.p["head"]
        h = Mat(hair, folds(3, -0.5), seed=5)
        if style in ("long", "bun"):
            c.limb((x - rx * 0.55, y - ry * 0.1), (x - rx * (0.95 if style == "long" else 0.5), y + ry * (1.7 if style == "long" else 0.4)), rx * 0.62, rx * 0.4, h)
        m.head(Mat(PALE), G.short_hair(hair))
        c.dot(x + rx * 0.42, y + ry * 0.02, "#3a2a26", 2, 1)  # 감은 눈
        c.dot(x + rx * 0.42, y - ry * 0.26, hair, 2.4, 1)
        c.dot(x + rx * 0.62, y + ry * 0.58, "#5c3a34", 1.6, 1)
        c.dot(x + rx * 0.2, y + ry * 0.3, "#8a7262", 1, 2)
        if beard:
            c.limb((x + rx * 0.05, y + ry * 0.74), (x + rx * 0.6, y + ry * 0.72), 1.7, 1.4, Mat(beard, folds(2, -0.6)))
        if style == "long":
            c.limb((x - rx * 0.2, y - ry * 0.75), (x + rx * 0.5, y - ry * 0.5), 1.9, 1.2, h)
        if style == "bun":
            c.limb((x - rx * 1.05, y - ry * 0.55), (x - rx * 1.15, y - ry * 0.5), 2.4, 2.2, h)
        if style == "cap":
            wool = Mat("#5c3a34", folds(2, -0.7), seed=9)
            c.limb((x - rx * 0.55, y - ry * 0.72), (x + rx * 0.4, y - ry * 0.8), 3.2, 3.0, wool)
            c.limb((x - rx * 0.85, y - ry * 0.32), (x + rx * 0.72, y - ry * 0.42), 1.2, 1.2, Mat("#7a5048", folds(2, -0.7)))
        c.dot(x + rx * 0.1, y - ry * 0.5, BLOOD, 1, 4)  # 말라붙은 피
        c.dot(x + rx * 0.3, y - ry * 0.05, BLOOD, 1, 2)
    return draw


def wear(kind, c):
    """겉옷에 얹는 것: hood 두건과 끈, shirt 단추와 깃, puffer 누빈 솜옷, coat 의사 가운"""
    dark, lite = [tuple(ramp(c)[i]) for i in (0, 4)]

    def draw(m):
        k = m.c
        s, h = m.shoulder, m.hip
        def at(t, u):  # 어깨에서 골반까지 t, 가슴 쪽으로 u
            dx, dy = h[0] - s[0], h[1] - s[1]
            n = math.hypot(dx, dy)
            return (s[0] + dx * t + dy / n * u, s[1] + dy * t - dx / n * u)
        q = m.skull
        k.limb(at(0.02, 1.6), at(0.1, 3.0), 2.6, 1.8, Mat(c, folds(3), seed=3))  # 여민 깃
        k.limb(at(-0.04, -1.6), (q[0] - 2.2, q[1] + 4.6), 2.6, 2.2, Mat(c, folds(2), seed=3))
        if kind == "hood":
            k.limb(at(-0.12, -4.0), at(0.02, -1.0), 3.2, 2.6, Mat(c, folds(2), seed=3))
            k.line(at(0.08, 3.4), at(0.34, 4.0), "#c8bca4")
            k.line(at(0.62, 0.5), at(0.62, 5.0), dark)
        elif kind == "shirt":
            for t in (0.12, 0.32, 0.52, 0.72):
                p = at(t, 4.2)
                k.dot(p[0], p[1], "#d8d0bc", 1, 1)
            k.line(at(0.0, 3.2), at(0.9, 3.4), dark)
            k.limb(at(-0.06, 1.0), at(0.03, 3.6), 1.3, 1.0, Mat(c))
        elif kind == "puffer":
            for t in (0.1, 0.32, 0.54, 0.76):
                k.line(at(t, -4.6), at(t + 0.04, 5.0), dark)
                k.line(at(t + 0.06, -2.0), at(t + 0.09, 4.4), lite)
        elif kind == "coat":
            k.line(at(0.02, 3.0), at(0.95, 2.6), dark)
            k.dot(*at(0.24, 3.8), "#3c6c8c", 2, 3)
            k.dot(*at(0.24, 3.8), "#e8e4d4", 2, 1)
        n = np.random.default_rng(len(kind))
        for i in range(26):  # 배에 밴 피
            p = at(0.55 + n.normal(0, 0.09), 1.5 + n.normal(0, 1.4))
            k.dot(p[0], p[1] + (abs(n.normal(0, 2)) if i % 5 == 0 else 0), BLOOD if i % 3 else "#3c1014", 1.4, 1.4)
    return draw


FOLK = {  # 이름: 겉옷 색, 바지 색, 머리, 겉옷 모양, 수염
    "man": ("#6e4c3c", "#3e4658", ("#2a2220", "cap"), "puffer", "#3a302c"),
    "woman": ("#4e667c", "#5c5244", ("#4a3426", "long"), "hood", None),
    "old": ("#7a6c4a", "#383f48", ("#8a8680", "short"), "shirt", "#8a8680"),
    "girl": ("#8a4048", "#3a4450", ("#241c1c", "bun"), "hood", None),
    "nurse": ("#6a8c92", "#6a8c92", ("#3a2c28", "bun"), "shirt", None),
    "doctor": ("#a8acac", "#3c4450", ("#4c4844", "short"), "coat", None),
}


def folk(who, pose, face_way=1, dim=0.84):
    """그림 한 장과 바닥에 닿는 자리 (가운데 x, 바닥 y)"""
    coat, pants, (hair, style), kind, beard = FOLK[who]
    look = Look(cloth(coat, 31), Mat(coat, folds(4), seed=33), cloth(pants, 32), face(hair, style, beard), extra=wear(kind, coat), hand=Mat(PALE))
    im = collapse.draw(vars(G), look, POSES[pose] if isinstance(pose, str) else pose)
    if face_way < 0:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.array(im).astype(float)
    a[..., :3] *= dim
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    box = im.getbbox()
    return im, (box[0] + box[2]) // 2, box[3] - 1


def put(s, x, y, who, pose, way=1, dim=0.84):
    """배경 무대 s 의 (x, y)에 앉힌다. x 는 몸의 가운데, y 는 바닥"""
    im, cx, cy = folk(who, pose, way, dim)
    s.paste(im, x - cx, y - cy)


if __name__ == "__main__":
    o = Image.new("RGBA", (72 * 6, 72 * 4), (74, 78, 84, 255))
    for j, p in enumerate(POSES):
        for i, w in enumerate(FOLK):
            o.alpha_composite(folk(w, p)[0], (i * 72, j * 72))
    o.resize((o.width * 4, o.height * 4), 0).save("/tmp/folk.png")
