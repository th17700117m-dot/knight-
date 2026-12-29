"""새 좀비가 죽는 모습(art/bird_dead.png). 줄은 새 다섯 x 죽는 모습 셋, 칸은 떨어지는 여덟 장 + 바닥에 닿은 뒤 여섯 장.

0 날개를 접은 채 구르며 떨어져 한 번 튀고 옆으로 눕는다, 1 한쪽 날개만 퍼덕이며 돌다가 날개를 편 채 엎어진다,
2 날던 속도 그대로 부리부터 처박혀 미끄러진다. 목과 두 날개는 몸과 따로 흔들린다."""
import math
from pathlib import Path

from PIL import Image

from friends import BODIES, GRENADE, look, wing
from gen_sprites import BIRDS
from monkeys import Small2, dim
from sculpt import hide, pelt

AIR, LAND = 8, 6
SIZE, MID, FLOOR = 88, 44, 50  # 칸의 크기, 몸의 자리, 바닥 줄
NECK = [(21, 6), (14, 6), (22, 6), (23, 6)]  # 그림 안에서 목이 이어지는 칸


def split(d, at):
    """몸과 머리를 나눈다"""
    body = [r[:at[0]] + "." * max(0, len(r) - at[0]) for r in d["art"]]
    # 목 자리를 메워 고개를 돌려도 틈이 안 보인다
    head = ["." * (at[0] - 1) + r[at[0] - 1:] for r in d["art"]]
    return body, head


def draw(j, turn, neck, near, far, legs=0.0, lift=None, bomb=False):
    """near, far: 날개 [높이, 접힌 정도]. lift: 바닥에서 뜬 높이(없으면 공중)"""
    b, d = BIRDS[j], BODIES[min(j, 3)]
    k = b["k"]
    ink, shade, pal = hide(d["coat"], pelt(0, 0.16), 7 + j), hide(dim(d["coat"], 0.6), pelt(0, 0.12), 27 + j), look(d)
    c = Small2(SIZE, SIZE, MID, MID)
    c.turn(turn)
    wing(c, shade, far[0], k, far[1], -2, torn=True)
    for x in (-3.5, -0.5):  # 힘이 빠져 배 쪽으로 접힌 다리
        knee = (x - 2.5 + legs, 5.6)
        c.line([(x, 4), knee, (knee[0] - 3.0, 6.6 + legs * 0.4)], "#8a7a5a", 1)
        c.line([(knee[0] - 3.0, 6.6 + legs * 0.4), (knee[0] - 5.0, 6.0)], "#4a4030", 1)
    body, head = split(d, NECK[min(j, 3)])
    n, p = NECK[min(j, 3)], d["pivot"]
    at = (n[0] - p[0], n[1] - p[1])
    c.stamp(head, pal, at, n, tilt=neck)
    c.stamp(body, pal, (0, 0), p)
    if bomb:
        c.stamp(GRENADE["art"], GRENADE["pal"], (1.6 * k, 8.2 * k), GRENADE["pivot"])
    wing(c, ink, near[0], k, near[1], bars=((0.34, "#2f343e"), (0.62, "#2f343e")) if j == 1 else None, torn=True)
    im = c.image()
    if lift is not None:
        low = Image.new("RGBA", im.size)
        low.paste(im, (0, round(FLOOR + 1 - im.getbbox()[3] - lift)))
        im = low
    return im


def frames(j, kind):
    out = []
    for i in range(AIR):
        q = i / AIR * math.tau
        if kind == 0:
            out.append(draw(j, q, 0.55 * math.sin(q - 0.9), (0.25 + 0.3 * math.sin(q * 2), 0.55), (0.45 + 0.3 * math.sin(q * 2 + 1.4), 0.45), 1.2 * math.sin(q)))
        elif kind == 1:
            out.append(draw(j, 0.55 + 0.5 * math.sin(q), 0.5 + 0.35 * math.sin(q - 1.0), (math.cos(q * 2), 0.0), (0.2, 0.85), math.sin(q)))
        else:
            out.append(draw(j, 0.72 + 0.1 * math.sin(q), -0.25 + 0.2 * math.sin(q * 2), (0.75 + 0.2 * math.sin(q * 2), 0.25), (0.85 + 0.15 * math.sin(q * 2 + 1), 0.25), 0.6 * math.sin(q * 2)))
    keys = [
        # 몸 각도, 목, 가까운 날개, 먼 날개, 뜬 높이
        [(1.5, 0.6, (0.4, 0.4), (0.5, 0.4), 0), (2.1, 0.8, (0.2, 0.4), (0.6, 0.3), 6), (2.6, 0.3, (0.5, 0.2), (0.4, 0.4), 3), (2.95, 0.7, (0.2, 0.2), (0.35, 0.4), 0), (2.85, 0.5, (0.3, 0.15), (0.3, 0.4), 1), (3.0, 0.75, (0.1, 0.2), (0.25, 0.4), 0)],
        [(0.75, 0.3, (0.7, 0.0), (0.4, 0.5), 0), (0.3, 0.8, (0.3, 0.0), (0.6, 0.2), 2), (0.05, 0.4, (0.55, 0.0), (0.4, 0.1), 0), (-0.05, 0.75, (0.12, 0.0), (0.3, 0.1), 0), (0.0, 0.6, (0.25, 0.0), (0.24, 0.1), 0), (0.0, 0.85, (-0.04, 0.0), (0.2, 0.1), 0)],
        [(1.15, -0.7, (0.8, 0.1), (0.9, 0.1), 0), (0.85, -1.0, (0.95, 0.0), (0.7, 0.2), 0), (0.45, -0.9, (0.6, 0.1), (0.5, 0.2), 1), (0.2, -0.7, (0.3, 0.2), (0.42, 0.2), 0), (0.12, -0.8, (0.16, 0.25), (0.75, 0.1), 0), (0.1, -0.85, (0.06, 0.3), (0.62, 0.1), 0)],
    ][kind]
    for turn, neck, near, far, lift in keys:
        out.append(draw(j, turn, neck, near, far, 0.0, lift))
    return out


def main():
    out = Image.new("RGBA", (SIZE * (AIR + LAND), SIZE * len(BIRDS) * 3))
    for j in range(len(BIRDS)):
        for kind in range(3):
            for i, im in enumerate(frames(j, kind)):
                out.paste(im, (i * SIZE, (j * 3 + kind) * SIZE))
    out.save(Path(__file__).resolve().parent.parent / "art" / "bird_dead.png")


if __name__ == "__main__":
    main()
