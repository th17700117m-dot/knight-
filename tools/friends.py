"""동료 까마귀, 부엉이, 멧돼지와 좀비 새. 몸은 점 하나하나 찍은 그림이고 날개와 다리만 움직인다. gen_sprites.py 가 부른다."""
import math

from PIL import Image

from flat import Ink, curve, ring, tube
from monkeys import GORE, RIB, Small, dim

# --- 새 -----------------------------------------------------------------------

# 몸 그림: 오른쪽을 본다. pivot이 몸의 가운데(0, 0)다. d f l 깃, 나머지는 새마다의 색
CROW = dict(pivot=(14, 6), coat=("#07080d", "#14151e", "#262836", "#444a61"), pal={"g": "#7d8db3", "w": "#d9dde0", "s": "#a8584e", "B": "#5c5f6a", "b": "#34363f", "H": "#8d919b"}, art=[
    "...................lllll......",
    "..................lgfffsd.....",
    ".................lgffwssfHH...",
    "..............lllgfffswwdBBHHH",
    ".........llllllgfffffsffdBBBBB",
    "......lllgggffffffffsffddbbb.b",
    "...lllfffffffffffffffffd......",
    "llllffffdfffdfffffffffdd......",
    "dffffdffffffffffffffdfd.......",
    "ddffddddffffffdffffddd........",
    ".dddd...ddddddddddddd.........",
    "............ddddd.............",
])
OWL = dict(pivot=(11, 14), coat=("#231812", "#4c3526", "#7d5b3e", "#ab8558"), pal={"c": "#d5c5a0", "C": "#a08c68", "y": "#ffcc3c", "Y": "#fff0a0", "k": "#14100f", "B": "#2f2a28", "h": "#6d6558"}, art=[
    "...........l........l.....",
    "...........ff......ff.....",
    "...........dfflllldffd....",
    "...........lfdfffffdfd....",
    "..........lfddcfdfcddfd...",
    "..........lfccccdccccfd...",
    "..........fcYyycCcyYycd...",
    "..........fcykycBcykycd...",
    "..........dcyyychCyyycd...",
    "..........dfcccCBBCccfd...",
    "...........dfCccBccCfd....",
    ".........lllfddCCCddfd....",
    ".......lllfffcccdccdcd....",
    "......lffdfffcdcccdccd....",
    ".....lffffdfdcccdcccdd....",
    "....lffdfffffcdcccdcd.....",
    "...lfffffdffdcccdccdd.....",
    "..lffdffffffdcdcccdd......",
    ".lfffffdffddddddddd.......",
    ".dffddfffdd...............",
    "lfffffddd.................",
    "ddffdd....................",
    ".ddd......................",
])
EYE = {"e": "#ff4a22", "E": "#ffc070"}
BODIES = [
    dict(pivot=(15, 7), coat=("#0b090c", "#201c22", "#3d363f", "#665c68"), pal={**EYE, "P": "#9c8c66", "p": "#5d5038"}, art=[  # 까마귀
        "......................lllll.......",
        ".....................lfffffd......",
        "....................lffbbbbfPP....",
        "................lllllfrbeEbdPPPPP.",
        "............llllffffffrbeebdPPPPPP",
        ".........lllffffffffffrrbbdt.t...p",
        ".....lllffffrbbbbbrfffffrd.ppp....",
        "..lllffffffrbobobobbfffffdpppppp..",
        "lfffffffdffbbobobobrffffd.........",
        "dffffdffffffbbobobbffffdd.........",
        "ddfddddddfffffrbbrfffddd..........",
        ".ddd.....ddddddddddddd............",
    ]),
    dict(pivot=(11, 6), coat=("#1b1e24", "#525a68", "#8a93a2", "#bcc4cd"), pal={**EYE, "g": "#6fa394", "G": "#457468", "h": "#2a4a44", "P": "#c4ae8a", "p": "#7a6a50", "W": "#d8dcdc"}, art=[  # 비둘기
        "...............gggg.....",
        "..............gGGGGh....",
        ".............gGbbbGh....",
        ".........llllgGbeEGPPP..",
        "......llllfffgGbeebPPPP.",
        "....llfffffffgGGrrhtp...",
        "..llffffrbbbbrGGGGh.....",
        "lllffffrbobobbbGGGh.....",
        "lffdffffbobobobffhd.....",
        "dffffddffbbobbrffd......",
        "ddfdd.ddffrbrfffdd......",
        ".dd....ddddddddd........",
    ]),
    dict(pivot=(17, 8), coat=("#1c110c", "#432b1c", "#6f4a2e", "#9d7245"), pal={**EYE, "W": "#eee8d6", "w": "#c9bfa8", "v": "#8d8270", "P": "#dba032", "p": "#9a6418"}, art=[  # 독수리
        ".........................WWWWW..........",
        ".......................WWWWWWWw.........",
        "......................WWWWWbbbbPP.......",
        "......................WWWwrbeEbPPPPP....",
        ".................lllllWWwWrbeebPPPPPPP..",
        "............llllllffflWWWwwrrbwPPPPPPPP.",
        ".........llllffffffffWWwWWwwrwvtt..pPPP.",
        "......lllfffffffffffffWWwWwwwwv.pp...PP.",
        "....llfffffffrbbbbbrffWwwwwwvv.ppppp.P..",
        "..lllfffdfffrbobobobbrfwfwwvd...........",
        "llffffffffffbbobobobobffffwd............",
        "lfffddfffffffbobobobbrfffdd.............",
        "dfffffdddffffrbobobbrfffdd..............",
        "ddffddddddffffrbbbrfffddd...............",
        ".ddd.....dddddddddddddd.................",
    ]),
    dict(pivot=(16, 8), coat=("#2a1216", "#643a3a", "#9a6a5e", "#c99a86"), pal={**EYE, "P": "#6a5a4a", "p": "#3a2e28", "q": "#2a2028", "o": "#cfc3a2", "u": "#d8b84c", "U": "#f4e69a"}, art=[  # 돌연변이: 깃이 빠져 살이 드러나고 고름집이 잡혔다
        ".......................lllll.........",
        "......................lfffffd........",
        "............q.......qlffbbbbfPP......",
        "..........q.qq..q..qqlfrbeEEbPPPPP...",
        "..........qqlqllqllllffrbeeebPPPPPPP.",
        "........lllluuffffffffffrbbbdPPPPPPP.",
        "......lllffuUuudffffuuffrrffdtt..pPP.",
        "....llffffffuudfffffuUuffffdd.pp..PP.",
        "..llffffffrbbbbbrffffuufffdd.pppp....",
        "llfffffffrbobobobbrffffffdd..........",
        "lffdffffffbobobobobffdfffd...........",
        "dfffffdffffbbobobbrffffdd............",
        "ddffdddddfffrbbbrffffddd.............",
        ".ddd.....dddddddddddddd..............",
    ]),
]
GRENADE = dict(pivot=(4, 2), pal={"k": "#0f120c", "d": "#2f4222", "f": "#4f6c34", "l": "#7d9a4e", "s": "#a4a9b2", "S": "#5f646e", "r": "#ff4a30"}, art=[
    "...sSs..",
    "..sSSSrr",
    "..dSSd.s",
    ".lldfdds",
    "lfdffdfd",
    "ddkddkdd",
    "lfdffdfd",
    "lfdffdfd",
    "ddkddkdd",
    ".fdffdd.",
    "..dddd..",
])


def look(b):
    x = b["coat"]
    return {**GORE, "d": x[1], "f": x[2], "l": x[3], **b["pal"]}


def wing(c, ink, up, k=1.0, dive=0.0, dy=0.0, bars=None, torn=False, dx=0.0):
    """날개 하나. up: 1이면 치켜들고 -1이면 내려쳤다. 깃 끝이 톱니로 갈라지고 깃 사이에 선을 긋는다"""
    def q(x, y):
        return (x * k + dx, y * k + dy)
    tip = (-11 - 8 * dive, (-15 * up - 2) * (1 - dive) - 6 * dive)
    s, w, r = (4, -2.5), (0.5 - 3 * dive, -9 * up * (1 - dive) - 3), (-8, 1.5 + 1.0 * abs(up))
    n = 5
    ends, bone = [], []
    for j in range(n + 1):
        t = j / n
        out = 3.6 * math.sin(math.pi * min(1, t + 0.12)) * (1 - 0.6 * dive)
        ends.append((tip[0] + (r[0] - tip[0]) * t - out, tip[1] + (r[1] - tip[1]) * t + out * 0.35 * (1 if up > 0 else -0.2)))
        bone.append((tip[0] + (s[0] - tip[0]) * (0.25 + 0.75 * t), tip[1] + (s[1] - tip[1]) * (0.25 + 0.75 * t)))
    edge = [ends[0]]
    for j in range(n):
        a, b = ends[j], ends[j + 1]
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        deep = 0.55 if torn and j == 2 else 0.18
        edge += [(m[0] + (bone[j][0] - m[0]) * deep, m[1] + (bone[j][1] - m[1]) * deep), b]
    poly = [q(*p) for p in [s, w, tip] + edge]
    m = c.part(poly, ink, 0.0, 1)
    # 깃 끝 쪽은 그늘진 색, 깃 사이는 선
    inner = [((e[0] + b[0]) / 2, (e[1] + b[1]) / 2) for e, b in zip(ends, bone)]
    c.fill([q(*p) for p in edge + inner[::-1]], ink.shade, m)
    for j in range(n):
        a = edge[1 + 2 * j]
        b = bone[j]
        c.line([q(*a), q(a[0] + (b[0] - a[0]) * 0.62, a[1] + (b[1] - a[1]) * 0.62)], ink.line, 1, m)
    c.line([q(*s), q(*w), q(*tip)], ink.light, 1, m)
    for t, col in bars or ():
        c.line([q(e[0] + (b[0] - e[0]) * t, e[1] + (b[1] - e[1]) * t) for e, b in zip(ends, bone)], col, 1, m)
    if torn:  # 깃이 빠져 드러난 살
        x, y = (w[0] + tip[0]) / 2, (w[1] + tip[1]) / 2 + 1
        c.dots([q(x, y), q(x + 2, y + 1)], "#a02a2c", 2, m)
    return m


def claws(c, at, k, col, dark):
    for x in at:
        c.line([(x * k, 4 * k), ((x + 1.2) * k, 7 * k)], col)
        c.line([((x + 0.4) * k, 7 * k + 1), ((x + 1.2) * k + 2, 7 * k + 1)], dark)


def flap(q):
    """0~1 한 번 퍼덕임을 날개 높이로. 내려칠 때는 빠르고 올릴 때는 느리다"""
    return math.cos((q / 0.4 * 0.5 if q < 0.4 else 0.5 + (q - 0.4) / 0.6 * 0.5) * math.tau)


def flyer(G, name):
    b = CROW if name == "crow" else OWL
    ink, row = Ink(*b["coat"]), []
    G.SETS[name] = {"walk": G.STEP}
    bars = ((0.3, "#ab8558"), (0.62, "#4c3526")) if name == "owl" else ((0.66, "#444a61"), (0.36, "#3b4c78"))
    back = -4.0 if name == "owl" else 0.0  # 부엉이는 머리가 커서 날개가 뒤에 붙는다
    for i in range(G.STEP):
        c = Small(56, 48, 28, 28)
        up = flap(i / G.STEP)
        wing(c, dim(b["coat"], 0.7), up, 1.0, 0, -2, dx=back)
        claws(c, (0, 3) if name == "crow" else (3, 6), 1.0, "#8a7a5a", "#c0ac7c")
        c.stamp(b["art"], look(b), (0, 0), b["pivot"])
        wing(c, ink, up, bars=bars, dx=back)
        row.append(c.image())
    G.sheet([row], name + ".png")


def bird(G, birds, poses):
    """좀비 새. birds: 새마다 k(크기), plump, 수류탄을 들었는지"""
    rows = []
    for j, b in enumerate(birds):
        k, fat, d = b["k"], b["plump"], BODIES[min(j, 3)]
        ink, far, pal = Ink(*d["coat"]), dim(d["coat"], 0.6), look(d)
        row, hits = [], []
        for i, (up, tilt, dive) in enumerate(poses):
            c = Small(72, 72, 36, 38)
            c.turn(tilt)
            wing(c, far, up, k, dive, -2, torn=True)
            claws(c, (-1, 2), k, "#8a7a5a", "#4a4030")
            c.stamp(d["art"], pal, (0, 0), d["pivot"])
            if b.get("bomb"):
                c.stamp(GRENADE["art"], GRENADE["pal"], (1.6 * k, 8.2 * k), GRENADE["pivot"])
            wing(c, ink, up, k, dive, bars=((0.34, "#2f343e"), (0.62, "#2f343e")) if j == 1 else None, torn=True)
            im = c.image()
            if i == len(poses) - 1:
                low = Image.new("RGBA", im.size)
                low.paste(im, (0, 40 - im.getbbox()[3]))
                im = low
            row.append(im)
            (hx, hy), (tx, ty) = c.at((9.5 * k, -4 * k)), c.at((-3.5 * k, 0))
            hits.append([G.box(hx - 4.5 * k, hy - 4 * k, hx + 5 * k, hy + 4 * k), G.box(tx - 8.5 * k, ty - 6 * k * fat, tx + 8.5 * k, ty + 6 * k),
                         G.box(-3 * k, 6 * k, 5 * k, 8 * k)])
        rows.append(row)
        G.HIT.setdefault("bird", []).append(hits)
    G.sheet(rows, "bird.png")


# --- 멧돼지 -------------------------------------------------------------------

BOAR = ("#19100c", "#3d2a20", "#66493a", "#917059")
MANE = ("#0d090a", "#1d1615", "#322623", "#54413a")
HOG = dict(pivot=(4, 9), pal={"d": BOAR[1], "f": BOAR[2], "l": BOAR[3], "m": MANE[2], "M": MANE[1], "s": "#c08a78", "S": "#8a5548", "k": "#0e0b0c", "e": "#f0c060", "N": "#a06c5e", "n": "#c89080", "D": "#6b4038", "r": "#5a2f2c"}, art=[
    "......Mm.................",
    ".....MmmM..dl............",
    "....mmmmmMdfrl...........",
    "...mmmmMMfdrrfl..........",
    "..mmmmMffffrrfll.........",
    ".mmmMfffffddffffll.......",
    "mmmMffffffffffsffflll....",
    "mmMfffffffffkkkSffffflNn.",
    "mMfffffffffkeekSsfffffNNn",
    "Mfffffffffffkkfsffdfffkkn",
    "ffffffffffffffffffffdDNNN",
    "fffffffdffffffffffffDkkNN",
    "dffffffffdfffffffffddDDN.",
    "dfffffffffddfffffkkkkkD..",
    "ddffffffffffddddddffffd..",
    ".dddffffffffffffffddd....",
    "...dddddffffdddddd.......",
    "......ddddddd............",
])


def boar(G):
    """달리기, 서서 숨쉬기"""
    row = []
    G.SETS["boar"] = {"walk": G.STEP, "idle": G.STEP, "idles": G.BREATH}
    coat, far, hoof = Ink(*BOAR), dim(BOAR), Ink("#0b0a0c", "#1a1618", "#2f2a2b", "#575052")
    mane = Ink(*MANE)
    for i in range(G.STEP + G.BREATH):
        c = Small(72, 44, 36, 41)
        go = i < G.STEP
        ph = i / G.STEP * math.tau
        hop = abs(math.sin(ph)) * 1.6 if go else 0.0
        puff = 0.0 if go else 0.5 + 0.5 * math.sin(ph)  # 숨을 들이쉬면 등이 부푼다
        fx, bx, y = 9.0, -11.0, -15 - hop

        def leg(x, off, ink, front):
            a = math.sin(ph + off) * 0.7 if go else 0.05
            knee = G.polar((x, y + 3), a, 6)
            foot = G.polar(knee, a - (0.2 + max(0, math.cos(ph + off)) * 0.8 if go else 0.1), 6)
            foot = (foot[0], min(foot[1], -1.4))
            c.part([(foot[0] - 1.6, foot[1] - 1.8), (foot[0] + 1.6, foot[1] - 1.8), (foot[0] + 2.8, foot[1] + 0.6), (foot[0] - 1.6, foot[1] + 0.6)], hoof, 0.3, 1)
            c.part(tube([(x, y - 1), (x, y + 3), knee, (foot[0], foot[1] - 1.6)], [4.0 if front else 5.0, 3.4 if front else 4.2, 1.9, 1.4], 6, True), ink, 0.36, 1, fuzz=ink is coat)
        leg(fx - 1, 1.2, far, True)
        leg(bx + 1, 4.0, far, False)
        sway = math.sin(ph) * 1.2
        c.line([(bx - 6, y - 4), (bx - 9, y - 3), (bx - 10.4, y + 1 + sway), (bx - 11, y + 3 + sway)], BOAR[2])
        c.dots([(bx - 11.6, y + 3 + sway), (bx - 11.6, y + 5 + sway)], MANE[1], 2)
        back = [(bx - 7.6, y - 1), (bx - 5, y - 6), (bx + 1, y - 7.6 - puff), (bx + 8, y - 8.6 - puff), (fx - 4, y - 10.6 - puff), (fx + 2, y - 10.6 - puff), (fx + 7, y - 7)]
        c.tufts(curve(back[1:], 6), mane, 3.4, 2.6, -1.0, 4)
        m = c.part(ring(back + [(fx + 9, y), (fx + 5, y + 7), (0, y + 7.6), (bx, y + 6.4), (bx - 6, y + 4)], 5), coat, 0.32, 1, fuzz=True)
        # 등줄기를 따라 어깨까지 내려온 억센 갈기
        c.part(curve(back[1:], 5) + [(fx + 5, y - 3), (fx + 3, y - 6), (fx + 1, y - 2.6), (fx - 1.6, y - 6), (fx - 4, y - 4), (fx - 6.4, y - 7), (bx + 9, y - 5.4), (bx + 6, y - 6.8), (bx + 2, y - 5)], mane, 0, 1, line=False, on=m)
        # 옆구리의 흉터: 할퀸 세 줄과 꿰맨 자국 하나
        for k in range(3):
            c.line([(bx + 7 + k * 2.6, y - 3), (bx + 5.4 + k * 2.6, y), (bx + 5 + k * 2.6, y + 2.4)], "#b07c6a" if k != 1 else "#c89a86", 1, m)
        leg(fx + 1, 0.0, coat, True)
        leg(bx - 1, 2.8, coat, False)
        x, z = bx - 1.6, y + 1
        c.line([(x - 2.6, z - 2), (x + 2.6, z)], "#c08a78", 1)
        c.dots([(x - 2, z - 3), (x - 1, z), (x + 1, z - 2), (x + 2, z + 1)], "#8a5548", 1)
        # 머리와 낡은 목끈
        nod = 0.0 if not go else round(math.sin(ph * 2) * 0.6)
        hx, hy = fx + 3, y + nod
        c.stamp(HOG["art"], HOG["pal"], (hx, hy), HOG["pivot"])
        rope = curve([(hx - 1.4, hy - 6.6), (hx + 1.2, hy - 1), (hx + 1.0, hy + 4), (hx - 1.4, hy + 7.4)], 6)
        c.line([(p[0] - 1, p[1]) for p in rope], "#241a10", 1)
        c.line(rope, "#8f7748", 2)
        for n, p in enumerate(rope[::3]):  # 꼬인 결
            c.dots([(p[0] + n % 2, p[1])], "#c9ac70" if n % 2 else "#594626")
        x, z = hx + 1, hy + 5
        c.part([(x - 1, z - 1), (x + 2, z - 1), (x + 2, z + 2), (x - 1, z + 2)], Ink("#241a10", "#594626", "#a88c54", "#c9ac70"), 0.3, 1)
        lag = -math.sin(ph) * 1.2 if go else 0.0
        c.line([(x + 0.4, z + 2), (x + 0.2 + lag * 0.5, z + 5), (x + lag, z + 7)], "#8f7748", 1)
        c.dots([(x + lag - 1, z + 7.6), (x + lag + 1, z + 7.6)], "#c9ac70")
        # 위로 휜 큰 엄니
        x, z = hx + 11, hy + 4
        c.fill([(x - 1, z + 1), (x + 3, z + 2), (x + 6, z - 1), (x + 6.4, z - 8.4), (x + 4, z - 8.4), (x + 2, z - 3), (x - 1, z - 2)], "#2a1c16")
        c.fill([(x, z), (x + 3, z + 1), (x + 5, z - 2), (x + 5, z - 7), (x + 3, z - 3), (x, z - 1)], "#e6dcbc")
        c.line([(x + 1, z + 1), (x + 3, z + 1), (x + 5, z - 1)], "#a8946c")
        c.line([(x + 9, z), (x + 10, z - 2), (x + 10, z - 4)], "#cfc09a")  # 먼 쪽 엄니
        row.append(c.image())
    G.sheet([row], "boar.png")
