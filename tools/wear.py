"""주인공 몸에 덧그리는 것: 방탄조끼와 날에 묻은 피.

같은 자세를 덧그릴 것이 있을 때와 없을 때 두 번 그려 달라진 점만 남긴다. 그래서 팔이나 무기에 가린 곳은 저절로 빠지고, 어느 칸에서도 어긋나지 않는다.
주인공이나 근접 무기의 그림, 자세가 바뀌면 gen_sprites.py 와 fight.py 다음에 다시 돌린다."""
import base64
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

import fight
from armory import S
import collapse
import gen_sprites
from gen_sprites import JACKET, JEANS, ROLLS, SLEEVE, Look, coat_gear, gas_mask, hero_steps, person, roll_frame
from pixel import Mat, blotch

ROOT = Path(__file__).resolve().parent.parent
PLATE = Mat("#2b323d", spread=0.75)
POUCH = Mat("#1f242d", spread=0.85)
STRAP = Mat("#1a1e26", spread=0.8)
DARK, EDGE, SHINE = "#10131a", "#3c4656", "#8595ab"
## 피가 묻는 날의 자리: 쥔 곳에서 무기 끝 쪽으로 [첫 자리, 끝자리]
BLADES = {"knife": (17, 40), "knife2": (17, 40), "bat": (27, 50), "bat2": (25, 50), "spear": (42, 64), "spear2": (38, 64), "axe": (30, 50), "axe2": (28, 54), "shield": (0, 40),
          "katana": (22, 62), "katana2": (22, 66), "hammer": (32, 54), "hammer2": (32, 58), "saw": (26, 58), "saw2": (26, 66)}


def plate(m):
    """코트 위에 덧입은 검은 방탄조끼: 어깨끈, 가슴과 등을 감싼 판, 옆 조임끈, 앞의 탄창 주머니 셋"""
    c, s, h = m.c, m.shoulder, m.hip
    dx, dy = h[0] - s[0], h[1] - s[1]

    def at(u, v):  # u: 어깨에서 골반까지, v: 앞쪽
        return (s[0] + dx * u - dy * v * -0.062, s[1] + dy * u - dx * v * 0.062)
    c.poly([at(-0.1, -3.8), at(-0.12, 2.4), at(0.06, 5.6), at(0.2, 6.6), at(0.7, 6.4), at(0.74, 5.2), at(0.74, -5.0), at(0.66, -5.8), at(0.16, -6.0)], PLATE, 0.85)
    c.poly([at(-0.14, -3.2), at(-0.14, 0.6), at(0.12, 1.4), at(0.12, -2.2)], STRAP, 0.6)  # 어깨끈
    c.line(at(-0.1, -3.0), at(-0.1, 0.2), EDGE, 1)
    c.line(at(0.12, 5.6), at(0.34, 6.0), SHINE, 1)  # 앞판의 모서리
    c.line(at(0.14, -5.4), at(0.6, -5.2), EDGE, 1)
    c.line(at(0.3, -5.0), at(0.3, 0.4), DARK, 1)  # 옆 조임끈
    c.line(at(0.44, -5.0), at(0.44, 0.4), DARK, 1)
    c.line(at(0.36, -5.0), at(0.36, -1.0), EDGE, 1)
    c.poly([at(0.1, 2.6), at(0.1, 5.2), at(0.24, 5.8), at(0.24, 2.6)], STRAP, 0.6)  # 가슴 표찰
    c.dot(*at(0.16, 3.0), "#c8a040", 2, 1)
    for k in range(3):
        v = -0.6 + k * 2.35
        c.poly([at(0.4, v), at(0.4, v + 2.0), at(0.7, v + 2.0), at(0.7, v)], POUCH, 0.75)
        c.line(at(0.42, v + 0.2), at(0.42, v + 1.6), "#6d7a8e", 1)
        c.line(at(0.42, v + 2.0), at(0.68, v + 2.0), DARK, 1)
    c.line(at(0.75, -5.0), at(0.75, 5.4), DARK, 1)


def armoured(m):
    coat_gear(m)
    plate(m)


BARE = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=coat_gear)
WORN = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=armoured)
BARE.fore = WORN.fore = None


def changed(a, b, red=False):
    """b에서 a로 바뀐 점만"""
    a, b = np.asarray(a).copy(), np.asarray(b)
    off = (a == b).all(-1) | (a[..., 3] == 0)
    if red:
        c = a.astype(int)
        off |= c[..., 0] < 1.7 * np.maximum(c[..., 1], c[..., 2])
    a[off] = 0
    return Image.fromarray(a, "RGBA")


def cropped(im, ox, oy):
    box = im.getbbox()
    return (im.crop(box), box[0] - ox, box[1] - oy) if box else (None, 0, 0)


def smear(id, much):
    """피 묻은 무기. 끝으로 갈수록 많이 묻는다"""
    im, u0, v0 = fight.blade(id)
    a = np.asarray(im).astype(float).copy()
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    u, v = (xx - u0) / S, (yy - v0) / S
    lo, hi = BLADES[id]
    k = np.clip((u - lo) / (hi - lo), 0, 1)
    n = blotch(np.floor(u) * 4, np.floor(v) * 7, 13, 5) * 0.6 + blotch(np.floor(u) * 4, np.floor(v) * 9, 5, 6) * 0.4
    on = (a[..., 3] > 0) & (u >= lo) & (n * 0.75 + k * 0.4 > (0.62 if much else 0.78))
    tone = np.where(n > 0.62, 2, np.where(n > 0.45, 1, 0))
    ink = np.array([(78, 8, 14), (122, 14, 22), (158, 24, 30)], float)[tone]
    a[on, :3] = ink[on] * (a[on, 3:4] / 255.0)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), u0, v0


def chest(pose, look):
    """팔을 뺀 윗몸"""
    c = fight.Canvas(fight.W, fight.H, fight.OX, fight.OY)
    b = fight.Body(c, pose)
    fight.trunk(b, look)
    fight.cut(c, b, False)
    return c.image()


def job(q):
    name, a = q
    base, grip = name.split("_")[0], fight.MOVES[name]["grip"]
    out = []
    clean = fight.blade(base)
    wet = [smear(base, False), smear(base, True)] if base in BLADES else []
    for pose in fight.shapes(name):
        p = fight.aimed(pose, a)
        fight.ART[base] = clean
        was = fight.layers_of(base, p, grip, BARE)[0]
        row = [cropped(changed(chest(p, WORN), was[2]), fight.OX, fight.OY)]
        for w in wet:
            fight.ART[base] = w
            now = fight.layers_of(base, p, grip, BARE)[0]
            row += [cropped(changed(now[i], was[i], True), fight.OX, fight.OY) for i in (0, 3)]
        fight.ART[base] = clean
        out.append(row + [(None, 0, 0)] * (5 - len(row)))
    return out


def main():
    jobs = [(n, a) for n in fight.MOVES for a in fight.AIMS if "only" not in fight.MOVES[n] or a == 0]
    with Pool() as pool:
        done = pool.map(job, jobs, chunksize=1)
    walk = []
    for q in hero_steps():
        walk.append(cropped(changed(person(WORN, **q), person(BARE, **q)), 36, 69))
    walk += [cropped(changed(roll_frame(WORN, k / (ROLLS - 1)), roll_frame(BARE, k / (ROLLS - 1))), 36, 69) for k in range(ROLLS)]
    walk += [cropped(changed(a, b), 36, 69) for a, b in zip(*([collapse.draw(vars(gen_sprites), look, q) for q in collapse.fall(gen_sprites.HANG)] for look in (WORN, BARE)))]
    cells = [row for rows in done for row in rows]
    lists = {"vest": walk, "vest_fight": [r[0] for r in cells], "blood1_back": [r[1] for r in cells], "blood1_front": [r[2] for r in cells], "blood2_back": [r[3] for r in cells], "blood2_front": [r[4] for r in cells]}
    atlas = fight.Atlas(1024)
    spots = {k: [(atlas.add(im), x, y) for im, x, y in v] for k, v in lists.items()}
    print(len(cells), atlas.pack("wear.png"))
    out = ["class_name Wear", "extends RefCounted", "## tools/wear.py 가 만든 파일. 손으로 고치지 않는다.", "## 주인공 몸에 덧그리는 조각의 자리: 칸마다 (x, y, 폭, 높이, 발끝에서 잰 x, y). 두 바이트씩 묶었다", "", "const DATA := {"]
    for k, v in spots.items():
        nums = []
        for i, x, y in v:
            nums += [*atlas.at[i], x, y] if i >= 0 else [0] * 6
        out.append('\t"%s": "%s",' % (k, base64.b64encode(np.array(nums, "<i2").tobytes()).decode()))
    (ROOT / "scripts" / "wear.gd").write_text("\n".join(out + ["}", ""]))


if __name__ == "__main__":
    if len(sys.argv) > 1:  # 몇 칸만 붙여 본다
        page = Image.new("RGBA", (1760, 1100), (90, 95, 110, 255))
        q = hero_steps()
        for i, k in enumerate((0, 4, 9, 18, 22, 32, 50)):
            for j, look in enumerate((BARE, WORN)):
                page.alpha_composite(person(look, **q[k]).resize((216, 216), 0), (i * 216, j * 216))
        for i, n in enumerate(("knife", "bat2", "spear", "axe2", "katana2", "hammer2", "saw")):
            base = n
            for j, much in enumerate((False, True)):
                keep = fight.blade(n)
                fight.ART[n] = smear(n, much)
                pose = fight.aimed(fight.at_time(n, 0.0 if j else fight.MOVES[n]["hit"]), 0)
                im = Image.new("RGBA", (210, 160))
                for c in fight.layers_of(n, pose, fight.MOVES[n]["grip"], WORN)[0]:
                    im.alpha_composite(c)
                fight.ART[n] = keep
                page.alpha_composite(im.crop((45, 50, 165, 135)).resize((240, 170), 0), (i * 245, 440 + j * 180))
        page.convert("RGB").save(sys.argv[1])
    else:
        main()
