"""따라다니는 전투 드론(art/drone.png): 몸 48x36, 총 32x12(축이 (6, 6)), 도는 날개 26x6 네 장면."""
from pathlib import Path

from PIL import Image

import armory
from weapons import BRASS, DARK, GUNMETAL, OLIVE, RUBBER, SILVER


def body():
    f = armory.Forge((-24, -18, 24, 18), 7)
    for s in (-1, 1):
        f.tube(6 * s, -2, 16 * s, -5, 1.5, DARK)
        f.box(16 * s - 2.2, -8, 16 * s + 2.2, -2.6, GUNMETAL, 0.7)
        f.tube(5 * s, 5, 8 * s, 11, 0.9, DARK)
        f.tube(5.4 * s, 11.6, 11 * s, 11.6, 0.9, RUBBER)
    f.poly([(-10, -4.4), (-6, -8), (6, -8), (11.4, -3.2), (11.4, 1.4), (7, 6), (-7, 6), (-10.6, 2)], OLIVE, "cyl")
    f.poly([(-6, -9), (3.4, -9), (6.4, -5.2), (-8, -5.2)], DARK, "flat")
    f.box(-9.4, 1.6, 7.6, 3.0, DARK, 0.2, "flat")
    f.stroke((-8.2, -1.6), (-4.6, -1.6), 1.0, "#d8a030")
    f.stroke((-8.2, 0.4), (-6.2, 0.4), 1.0, "#d8a030")
    f.stroke((-2.4, -3.4), (0.4, -0.4), 0.7, "#8a9468")
    f.disc(7, -1.2, 3.6, DARK)
    f.lens(7.6, -1.2, 2.3, "#ff5038")
    f.light(-9, -4.6, 1.0, "#60ff90")
    f.box(-3, 5.4, 3, 8.4, GUNMETAL, 0.6, "flat")
    return armory.shrink(f.rgba(), (48, 36), 28)


def gun():
    f = armory.Forge((-6, -6, 26, 6), 7)
    f.box(-4.4, -2.6, 7, 2.4, GUNMETAL, 0.6)
    f.box(-3.4, 1.6, 1.6, 5, DARK, 0.6, "flat")
    f.box(6.4, -1.4, 16.4, 1.0, SILVER, 0.4)
    f.box(14, -2.2, 18, 1.8, DARK, 0.4)
    f.box(-0.6, -3.6, 3.4, -2.2, BRASS, 0.3, "flat")
    return armory.shrink(f.rgba(), (32, 12), 24)


def rotor(i):
    im = Image.new("RGBA", (26, 6))
    half = (12, 9, 4, 9)[i]
    for x in range(-half, half + 1):
        k = abs(x) / 12
        im.putpixel((13 + x, 2), ((206, 214, 226) if k < 0.4 or i == 2 else (150, 160, 176)) + (255,))
        if i in (0, 2) or abs(x) < 5:
            im.putpixel((13 + x, 3), (52, 56, 68, 255))
    if i != 0:
        for x in range(-12, 13):  # 돌아간 자취
            if abs(x) > half and x % 2 == 0:
                im.putpixel((13 + x, 2), (110, 118, 134, 150))
    for y in range(6):
        im.putpixel((13, y), (30, 33, 42, 255))
    return im


page = Image.new("RGBA", (48 + 32 + 26 * 4, 36))
page.paste(body(), (0, 0))
page.paste(gun(), (48, 0))
for i in range(4):
    page.paste(rotor(i), (80 + i * 26, 0))
page.save(Path(__file__).parent.parent / "art/drone.png")
