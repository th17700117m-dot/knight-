"""미니건 탄통(art/pack.png): 등에 메는 통 28x34 (축은 등에 닿는 곳 (20, 12)), 가슴을 두르는 멜빵 20x26, 탄띠 한 알 4x7."""
from PIL import Image

import armory
from weapons import BRASS, DARK, GUNMETAL, OLIVE, RUBBER


def can():
    f = armory.Forge((-20, -12, 8, 22), 11)
    f.tube(-1.6, -7, -1.6, 14, 1.3, DARK)  # 등에 닿는 틀
    f.box(-4, 13.0, 1.0, 15.4, RUBBER, 0.6, "flat")
    f.poly([(-13.6, -6.6), (-4.4, -8.2), (-2.4, -6.6), (-2.4, 13.6), (-4.4, 15.4), (-13.6, 14.2), (-15, 12.6), (-15, -5)], OLIVE, "cyl")
    f.poly([(-14.4, -7.6), (-4.4, -9.6), (-1.8, -7.4), (-1.8, -4.4), (-15.4, -3.4)], OLIVE, "flat")  # 뚜껑
    f.stroke((-15.2, -3.0), (-1.8, -4.0), 0.9, "#1c2016")
    f.stroke((-15, 5.4), (-2.4, 5.4), 0.9, "#2c3220")
    f.stroke((-15, 6.4), (-2.4, 6.4), 0.7, "#8a9468")
    f.stroke((-12.4, -0.6), (-12.4, 3.6), 0.9, "#c89a34")  # 탄 표시
    f.stroke((-10.4, -0.6), (-10.4, 3.6), 0.9, "#c89a34")
    f.box(-8, -5.2, -5, -1.0, GUNMETAL, 0.4)  # 걸쇠
    f.tube(-11.4, -9.6, -6.6, -10.4, 0.8, DARK)  # 손잡이
    f.tube(-7, 11.4, 2.4, 13.6, 2.4, DARK)  # 탄띠가 나오는 목
    f.box(1.0, 11.2, 4.0, 16.4, GUNMETAL, 0.5)
    f.stroke((-13.6, 9.0), (-11.0, 12.0), 0.7, "#8a5a34")
    return armory.shrink(f.rgba(), (28, 34), 30)


def strap():
    f = armory.Forge((-8, -6, 12, 20), 5)
    f.line = None
    pts = [(-5.4, 1.4), (-2.4, -1.6), (1.6, -1.2), (4.0, 2.4), (3.4, 7.0), (0.2, 11.2), (-5.0, 13.4)]
    for a, b in zip(pts, pts[1:]):
        f.tube(*a, *b, 1.25, OLIVE)
    f.box(2.2, 3.6, 5.4, 6.2, GUNMETAL, 0.4)
    return armory.shrink(f.rgba(), (20, 26), 20)


def shell():
    im = Image.new("RGBA", (4, 7))
    for y, row in enumerate(("#4a2a1a #b8693a #7c4022 #1a1016", "#4a2a1a #d08a52 #8c4c2a #1a1016", "#6a4818 #f2d078 #a87830 #1a1016",
                             "#6a4818 #e0b04c #a87830 #1a1016", "#6a4818 #e0b04c #8a5e22 #1a1016", "#23262e #5a606e #3a3f4a #14141a", "#4a3414 #c4923e #6a4818 #1a1016")):
        for x, c in enumerate(row.split()):
            im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return im


page = Image.new("RGBA", (52, 34))
page.paste(can(), (0, 0))
page.paste(strap(), (28, 0))
page.paste(shell(), (48, 0))
page.save("art/pack.png")
page.resize((520, 340), 0).save("/tmp/v.png")
