"""동물원에서 나온 놈들: 변이 고릴라(10일 보스)와 원숭이 세 종. gen_sprites.py 가 부른다.
손끝과 발끝의 자리를 정하면 팔꿈치와 무릎은 알아서 접힌다."""
import math

from PIL import Image

TAU = math.tau


def lerp(a, b, k):
    if isinstance(a, dict):
        return {key: lerp(a.get(key, b.get(key)), b.get(key, a.get(key)), k) for key in {**a, **b}}
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def ease(t):
    return t * t * (3 - 2 * t)


def through(keys, n, soft=True):
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(keys) - 1)
        j = min(int(t), len(keys) - 2)
        out.append(lerp(keys[j], keys[j + 1], ease(t - j) if soft else t - j))
    return out


def joint(a, b, l0, l1, side):
    """a에서 b까지 뻗을 때 접히는 자리. side: 접히는 쪽"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1e-3, math.hypot(dx, dy))
    r = min(d, (l0 + l1) * 0.995)
    b = (a[0] + dx / d * r, a[1] + dy / d * r)
    k = (l0 * l0 - l1 * l1 + r * r) / (2 * r)
    h = math.sqrt(max(0.0, l0 * l0 - k * k))
    return (a[0] + dx / d * k - dy / d * h * side, a[1] + dy / d * k + dx / d * h * side), b


# --- 변이 고릴라 -------------------------------------------------------------

ARM, LEG = (31.0, 31.0), (20.0, 19.0)
G_PLAN = [("walk", 24), ("run", 24), ("paw", 26), ("lift", 18), ("toss", 16), ("raise", 12), ("smash", 20), ("roar", 26), ("swipe", 14), ("idle", 20), ("hurt", 7), ("die", 42), ("skid", 14)]
G_MANY = {"paw": "paws", "lift": "lifts", "toss": "tosses", "raise": "raises", "smash": "smashes", "roar": "roars", "swipe": "swipes", "idle": "idles", "hurt": "hurts", "die": "dies", "skid": "skids"}
G_SETS = {}
G_CELLS = 0
for _n, _k in G_PLAN:
    G_SETS[_n] = G_CELLS
    if _n in G_MANY:
        G_SETS[G_MANY[_n]] = _k
    G_CELLS += _k
G_SETS["lie"] = G_SETS["die"] + G_SETS["dies"] - 1
G_SETS["walk"] = 24  # 이 이름만은 칸 수 (걷기는 늘 맨 앞)


def step(ph, reach, lift, x, y):
    """발이나 주먹이 땅을 짚었다가 들려서 앞으로 가는 길. 땅에 있는 시간이 더 길다"""
    q = (ph / TAU) % 1.0
    if q < 0.6:
        return (x + reach * (1 - 2 * q / 0.6), y)
    q = (q - 0.6) / 0.4
    return (x + reach * (-1 + 2 * ease(q)), y - lift * math.sin(q * math.pi))


def bound(t, at, duty, x, reach, lift, y):
    """네 발 질주의 한 발: at에 앞을 짚어 duty 동안 땅을 뒤로 밀고, 접어 들어 다시 앞으로 던진다"""
    u = (t - at) % 1.0
    if u < duty:
        return (x + reach * (1 - 2 * u / duty), y)
    u = (u - duty) / (1 - duty)
    return (x + reach * (-1 + 2 * ease(u)), y - lift * math.sin(u * math.pi) ** 0.8)


def soft(t):
    return t * t * (3 - 2 * t)


def fall(t):
    return t * t


def snap(t):
    """먼저 확 가고 끝에서 천천히 멎는다"""
    return 1 - (1 - t) ** 2.6


def film(*keys):
    """[(칸, 자세[, 빠르기])...]"""
    out = []
    for (a, p, *_), (b, q, *how) in zip(keys, keys[1:]):
        f = how[0] if how else soft
        out += [lerp(p, q, f((i - a) / (b - a))) for i in range(a, b)]
    return out + [keys[-1][1]]


def tremble(frames, a, b, k=1.0):
    """a~b 칸에서 힘을 주어 떤다"""
    for i in range(a, min(b, len(frames))):
        q = dict(frames[i])
        s = k * (1 if i % 2 else -1)
        q["sh"] = (q["sh"][0] + 0.5 * s, q["sh"][1] + 0.3 * s)
        q["head"] = (q["head"][0] + 0.4 * s, q["head"][1])
        q["jaw"] = q["jaw"] + 0.06 * s
        frames[i] = q
    return frames


def gorilla_poses():
    """등뼈(골반 -> 어깨), 머리, 네 손발의 자리. roll: 가까운 쪽 어깨가 앞(+)이나 뒤(-)로 밀린 정도"""
    out = []
    base = dict(hip=(-23, -38), sh=(20, -66), head=(20, 7), tilt=0.1, jaw=0.15, hn=(26, -15), hf=(33, -13), fn=(-24, -4), ff=(-12, -4), roll=0.0)
    for i in range(24):  # 주먹으로 땅을 짚고 걷는다. 짚은 쪽 어깨에 몸무게가 실려 등이 파도친다
        ph = i / 24 * TAU
        load = math.cos(ph * 2 - 0.5)
        out.append(dict(hip=(-23 + 1.2 * math.sin(ph), -38 + 1.7 * math.sin(ph * 2 - 0.4)), sh=(20 + 1.6 * math.sin(ph * 2 + 0.6), -66 + 2.2 * load), head=(20 + 0.8 * math.sin(ph * 2 - 0.6), 7 - 1.6 * math.cos(ph * 2 - 1.3)),
                        tilt=0.1 + 0.05 * math.sin(ph * 2 - 1.0), jaw=0.16 + 0.08 * math.sin(ph), roll=5.5 * math.cos(ph - 0.35),
                        hn=step(ph, 19, 13, 26, -15), hf=step(ph + math.pi, 19, 13, 29, -13),
                        fn=step(ph + math.pi * 1.12, 15, 8, -20, -4), ff=step(ph + 0.12 * math.pi, 15, 8, -15, -4)))
    for i in range(24):  # 황소처럼 들이받는 질주: 두 주먹으로 땅을 찍고, 뒷발을 끌어모아 차고, 온몸이 길게 뜬다
        t = i / 24
        w = math.cos((t - 0.2) * TAU)  # 1: 주먹에 온몸이 실린다, -1: 뒷발로 찬다
        z = math.cos((t - 0.93) * TAU)  # 1: 길게 편다, -1: 둥글게 접는다
        v = math.cos((t - 0.3) * TAU)  # 머리는 몸보다 늦게 처진다
        air = 7.0 * max(0.0, z) ** 2
        out.append(dict(hip=(-24 - 7 * z, -42 - 9 * w - air), sh=(23 + 7 * z, -66 + 7 * w - air), head=(25 + 2 * z, 11 + 5 * v), tilt=0.32 + 0.18 * v, jaw=0.5 + 0.4 * z, roll=4 * math.cos((t - 0.1) * TAU),
                        hn=bound(t, 0.02, 0.34, 38, 29, 26, -15), hf=bound(t, 0.12, 0.34, 43, 29, 22, -13),
                        fn=bound(t, 0.5, 0.36, -23, 27, 18, -4), ff=bound(t, 0.6, 0.36, -17, 27, 15, -4)))
    stand = dict(hip=(-9, -39), sh=(1, -93), head=(12, -12), tilt=-0.15, jaw=0.8, hn=(26, -56), hf=(30, -58), fn=(-19, -4), ff=(7, -4), roll=0.0)
    crouch = dict(base, hip=(-22, -31), sh=(17, -56), head=(20, 9), tilt=0.3, jaw=0.1, fn=(-21, -4), ff=(-4, -4))

    # 땅 긁기: 고개를 박고 한 주먹으로 흙을 두 번 긁어 뒤로 뿌린 뒤, 뒷다리에 온몸을 싣고 버틴다
    bow = dict(base, hip=(-27, -37), sh=(14, -58), head=(23, 12), tilt=0.42, jaw=0.3, hf=(36, -13), fn=(-27, -4), ff=(-9, -4))
    lift = dict(bow, hip=(-29, -36), sh=(11, -69), head=(23, 9), tilt=0.3, hn=(56, -38), roll=5.0)
    dig = dict(bow, hip=(-26, -41), sh=(19, -55), head=(24, 13), tilt=0.5, hn=(58, -15), roll=5.0)
    drag = dict(bow, hip=(-29, -36), sh=(12, -55), head=(24, 13), tilt=0.52, jaw=0.7, hn=(-12, -15), roll=-6.0)
    fling_ = dict(drag, hn=(-32, -30), roll=-8.0)
    coil = dict(base, hip=(-37, -30), sh=(3, -55), head=(24, 11), tilt=0.46, jaw=0.75, hn=(26, -15), hf=(33, -13), fn=(-31, -4), ff=(-19, -4))
    out += tremble(film((0, base), (3, lift), (5, dig, fall), (9, drag), (10, fling_), (13, lift), (15, dig, fall), (19, drag), (20, fling_), (23, coil), (25, dict(coil, hip=(-39, -29), sh=(0, -54)))), 22, 26, 1.2)
    # 차 들기: 밑에 손을 넣고, 등을 세워 끌어올린 뒤, 머리 위에서 뒤로 젖힌다
    low = dict(hip=(-18, -31), sh=(17, -58), head=(18, 5), tilt=0.3, jaw=0.2, hn=(41, -17), hf=(45, -16), fn=(-25, -4), ff=(4, -4), roll=0.0)
    chest = dict(hip=(-13, -35), sh=(9, -80), head=(14, -4), tilt=0.0, jaw=0.7, hn=(34, -70), hf=(43, -72), fn=(-24, -4), ff=(8, -4), roll=0.0)
    up = dict(hip=(-9, -39), sh=(-1, -92), head=(11, -10), tilt=-0.25, jaw=1.0, hn=(-26, -138), hf=(33, -140), fn=(-22, -4), ff=(9, -4), roll=0.0)
    back = dict(up, hip=(-7, -38), sh=(-10, -89), hn=(-39, -133), hf=(16, -141), tilt=-0.35)
    out += tremble(film((0, base), (3, low), (6, dict(low, hip=(-19, -29), sh=(16, -55), jaw=0.6)), (10, chest), (13, up, snap), (17, back)), 5, 16)
    # 던지기: 허리부터 앞으로 채고, 두 팔이 따라 내려오며 앞으로 쏠렸다가 네 발로 선다
    fling = dict(hip=(-4, -37), sh=(16, -85), head=(17, -4), tilt=0.12, jaw=1.2, hn=(60, -110), hf=(65, -112), fn=(-24, -4), ff=(18, -4), roll=2.0)
    down = dict(hip=(-13, -35), sh=(25, -62), head=(21, 5), tilt=0.28, jaw=0.6, hn=(56, -24), hf=(60, -28), fn=(-27, -4), ff=(12, -4), roll=3.0)
    out += film((0, back), (2, fling, fall), (5, down), (8, dict(down, hip=(-15, -33), sh=(25, -58), hn=(50, -15), hf=(56, -13))), (15, dict(base, jaw=0.3)))
    # 치켜들기: 일어서며 두 주먹을 모아 올리고, 끝에서 뒤로 휜다
    high = dict(hip=(-10, -40), sh=(-1, -95), head=(12, -11), tilt=-0.3, jaw=0.9, hn=(8, -152), hf=(16, -153), fn=(-21, -4), ff=(6, -4), roll=0.0)
    arch = dict(high, hip=(-5, -39), sh=(-9, -92), head=(12, -12), tilt=-0.42, jaw=1.25, hn=(-20, -146), hf=(-11, -148))
    out += film((0, base), (3, crouch), (7, high, snap), (11, arch))
    # 내리찍기: 0~1 내려오는 중, 2에서 닿는다. 몸이 눌렸다가 되튀고, 숨을 몰아쉬며 천천히 일어선다
    slam = dict(hip=(-20, -35), sh=(25, -52), head=(20, 7), tilt=0.36, jaw=1.2, hn=(46, -15), hf=(51, -14), fn=(-28, -4), ff=(-9, -4), roll=0.0)
    pant = dict(slam, hip=(-22, -34), sh=(22, -56), head=(20, 9), tilt=0.42, jaw=0.7)
    out += film((0, lerp(arch, slam, 0.5)), (1, lerp(arch, slam, 0.82)), (2, dict(slam, sh=(26, -48), hip=(-18, -37)), fall), (4, dict(slam, sh=(24, -56))), (6, slam), (9, pant), (12, dict(pant, sh=(22, -59), jaw=0.95)), (19, base))
    # 울부짖기: 숨을 들이켜며 몸을 접었다가, 두 주먹으로 버티고 고개를 치켜들어 내지른다
    howl = dict(hip=(-24, -37), sh=(17, -71), head=(20, -9), tilt=-0.6, jaw=1.55, hn=(31, -15), hf=(38, -13), fn=(-26, -4), ff=(-13, -4), roll=0.0)
    gulp = dict(base, hip=(-25, -34), sh=(14, -56), head=(18, 10), tilt=0.42, jaw=0.05, hn=(29, -15), hf=(36, -13))
    out += tremble(film((0, base), (6, gulp), (7, dict(gulp, sh=(13, -55))), (10, howl, snap), (15, dict(howl, sh=(18, -69), tilt=-0.5)), (20, dict(howl, sh=(16, -70), jaw=1.4)), (25, base)), 9, 21, 1.3)
    # 후려치기: 뒤로 뺐다가 앞을 쓸고, 팔 무게에 끌려 몸이 돈다
    cock = dict(base, hip=(-20, -38), sh=(10, -74), head=(17, 0), tilt=-0.05, jaw=0.6, hn=(-32, -78), hf=(36, -13), roll=-7.0)
    swat = dict(base, hip=(-19, -37), sh=(26, -66), head=(20, 5), tilt=0.15, jaw=1.25, hn=(76, -46), hf=(34, -13), roll=7.0)
    past = dict(swat, sh=(25, -61), hn=(58, -20), jaw=0.8, roll=6.0)
    out += film((0, lerp(base, cock, 0.7)), (2, cock), (4, swat, fall), (6, past), (9, dict(past, hn=(45, -15), sh=(23, -61))), (13, base))
    for i in range(20):  # 숨쉬기: 등이 부풀고, 몸무게를 옮기며 고개가 느리게 돈다
        q = math.sin(i / 20 * TAU)
        r = math.sin(i / 20 * TAU - 0.9)
        out.append(dict(base, hip=(-23, -38 - 0.5 * q), sh=(20 + 0.6 * r, -66 - 1.7 * q), head=(20 + 0.5 * r, 7 - 1.0 * r), tilt=0.12 + 0.05 * r, jaw=0.2 + 0.14 * max(0, -q), roll=1.0 * r))
    ouch = dict(base, hip=(-25, -37), sh=(12, -72), head=(16, -5), tilt=-0.5, jaw=1.2, hn=(18, -30), roll=-6.0)
    out += film((0, lerp(base, ouch, 0.6)), (1, ouch, snap), (3, dict(ouch, sh=(14, -68), hn=(24, -17))), (6, base))
    # 죽음: 벌떡 젖혀졌다가 비틀거리며 물러나고, 가슴을 한 번 쳐 보려다 팔이 풀린다. 주먹으로 버티다 팔이 꺾여 얼굴부터 무너진다
    reel = dict(stand, hip=(-13, -38), sh=(-14, -90), head=(9, -13), tilt=-0.6, jaw=1.5, hn=(12, -104), hf=(24, -108), fn=(-29, -4), ff=(5, -4), near_in=1)
    sway = dict(stand, hip=(-15, -37), sh=(-4, -89), head=(13, -5), tilt=0.15, jaw=0.6, hn=(16, -46), hf=(24, -44), fn=(-34, -4), ff=(-2, -4), near_in=1)
    weak = dict(sway, sh=(-1, -88), hn=(17, -68), head=(14, -4), tilt=0.25)
    prop = dict(hip=(-22, -31), sh=(20, -58), head=(20, 10), tilt=0.5, jaw=0.5, hn=(37, -15), hf=(45, -13), fn=(-32, -4), ff=(-14, -4), roll=0.0)
    flat = dict(hip=(-28, -20), sh=(20, -27), head=(27, 12), tilt=0.28, jaw=0.75, hn=(66, -10), hf=(38, -6), fn=(-58, -4), ff=(-52, -3), roll=4.0)
    dead = film((0, lerp(base, reel, 0.5)), (3, reel, snap), (8, sway), (12, dict(sway, sh=(2, -90), hip=(-13, -38), hn=(38, -78), jaw=0.8)), (14, weak, fall), (17, dict(weak, hn=(18, -40), tilt=0.4)),
                (22, prop, fall), (24, dict(prop, sh=(20, -53))), (28, dict(prop, sh=(18, -60), head=(20, 3), tilt=0.05, jaw=1.1)), (30, dict(prop, jaw=0.4)),
                (35, dict(flat, sh=(22, -24)), fall), (37, dict(flat, sh=(20, -31), hip=(-28, -22), head=(26, 8))), (39, flat, fall), (41, flat))
    out += [dict(p, sink=max(0.0, min(1.0, (i - 30) / 5)), eyes=i < 37) for i, p in enumerate(dead)]
    # 멈추기: 두 주먹을 박고 뒷몸이 앞으로 쏠려 들렸다가, 털썩 주저앉으며 숨을 뿜는다
    plant = dict(base, hip=(-22, -45), sh=(12, -60), head=(23, 12), tilt=0.45, jaw=0.6, hn=(54, -15), hf=(60, -13), fn=(-20, -9), ff=(-12, -7))
    tip = dict(plant, hip=(-17, -52), sh=(19, -56), head=(24, 11), tilt=0.5, hn=(53, -15), hf=(59, -13), fn=(-14, -15), ff=(-5, -11))
    drop = dict(plant, hip=(-25, -31), sh=(13, -58), head=(21, 8), tilt=0.22, jaw=1.0, hn=(41, -15), hf=(48, -13), fn=(-22, -4), ff=(-7, -4))
    out += film((0, plant), (3, tip), (7, drop, fall), (9, dict(drop, hip=(-25, -34), sh=(15, -62))), (13, base))
    assert len(out) == G_CELLS, len(out)
    return out


# --- 원숭이 -------------------------------------------------------------------

MONKEYS = [
    dict(seed=5, kind="macaque", s=1.0, arm=(8.6, 8.2), leg=(7.4, 7.6), fat=1.05, tail=4),   # 일본원숭이
    dict(seed=9, kind="spider", s=1.08, arm=(11.4, 11.4), leg=(9.0, 9.2), fat=0.98, tail=27),  # 거미원숭이
    dict(seed=14, kind="chimp", s=1.16, arm=(11.0, 10.8), leg=(7.8, 7.6), fat=1.06, tail=0),  # 침팬지
]
M_SETS = {"run": 0, "hang": 24, "hangs": 16, "crouch": 40, "crouches": 6, "leap": 46, "leaps": 12, "land": 58, "lands": 6, "grab": 64, "grabs": 8,
          "bite": 72, "wind": 5, "hit": 6, "hurt": 83, "hurts": 5, "tumble": 88, "tumbles": 14, "lie": 101, "hop": 102, "hops": 6, "brace": 108, "braces": 6, "walk": 24, "gaits": 1, "cycles": [54.0],
          "slump": 114, "thrown": 130, "drag": 146, "dies": 16}
M_CELLS = 162
M_FLOOR = 73  # 그림 칸에서 바닥에 닿는 줄


def spread(keys):
    """[(칸, 자세)...] 사이를 부드럽게 채운다"""
    out = []
    for (a, p), (b, q) in zip(keys, keys[1:]):
        out += [lerp(p, q, (lambda t: t * t * (3 - 2 * t))((i - a) / (b - a))) for i in range(a, b)]
    return out + [keys[-1][1]]


def monkey_deaths(at, s, stand, low, ouch, ball):
    """죽는 모습 셋, 16칸씩: 앞으로 스르르 무너진다, 뒤로 날아가 등으로 떨어진다, 한 손으로 기다가 멎는다"""
    g = -1.4
    flat = dict(hip=at(-9, -4.6), sh=at(7, -4.4), head=at(7, 1.2), tilt=0.5, jaw=0.9, tail=1.0, hn=(20 * s, g), hf=(16 * s, g), fn=(-19 * s, g), ff=(-15 * s, g))
    sway = dict(ouch, hip=at(-7, -12), sh=at(6, -15), tilt=0.4, jaw=0.8, hn=at(6, -8), hf=at(9, -6))  # 배를 움켜쥔다
    knee = dict(low, hip=at(-8, -8), sh=at(5, -11), head=at(6, 1), tilt=0.7, jaw=0.6, hn=(12 * s, g), hf=(8 * s, g))
    slump = spread([(0, ouch), (3, sway), (6, dict(sway, hip=at(-9, -11), sh=at(4, -16), tilt=0.2)), (9, knee), (11, dict(knee, sh=at(6, -9))), (14, dict(flat, sh=at(8, -4.0), tilt=0.65)), (15, flat)])
    air = dict(ouch, hip=at(-4, -19), sh=at(-7, -28), tilt=-0.7, hn=at(8, -34), hf=at(10, -26), fn=at(13, -17), ff=at(9, -10), tail=-0.6)
    over = dict(hip=at(6, -14), sh=at(-9, -12), head=at(-6, -1), tilt=-1.5, jaw=1.3, tail=-0.3, hn=at(-8, -27), hf=at(-2, -24), fn=at(19, -21), ff=at(16, -13))
    supine = dict(hip=at(7, -4.4), sh=at(-9, -4.2), head=at(-7, 0.8), tilt=-1.65, jaw=1.1, tail=0.2, hn=at(-12, -15), hf=(-3 * s, g), fn=at(17, -9), ff=(20 * s, g))
    limp = dict(supine, jaw=0.9, hn=(-19 * s, g), fn=(18 * s, g), head=at(-7, 1.4))
    thrown = spread([(0, ouch), (3, air), (6, over), (8, supine), (10, dict(supine, hip=at(7, -7), sh=at(-9, -6), hn=at(-10, -19), fn=at(18, -13))), (12, supine), (15, limp)])
    pull = dict(flat, sh=at(8, -8), head=at(7, -3), tilt=-0.1, jaw=1.3, hn=(24 * s, g), hf=(6 * s, g))
    drawn = dict(pull, hip=at(-6, -5), sh=at(11, -7), tilt=0.1, jaw=0.7, hn=(17 * s, g), fn=(-16 * s, g), ff=(-20 * s, g))
    drag = spread([(0, dict(ouch, tilt=0.3)), (3, dict(flat, sh=at(7, -6))), (6, pull), (9, drawn), (11, dict(pull, jaw=1.4, hf=(20 * s, g), hn=(14 * s, g))), (13, dict(drawn, jaw=1.0)), (15, flat)])
    return slump + thrown + drag


def monkey_poses(b):
    out = []
    s = b["s"]
    up = (b["arm"][0] + b["arm"][1]) / 16.8 * 0.5 + 0.5

    def at(x, y):
        return (x * s, y * s * up)
    for i in range(24):  # 네 발로 뛴다: 뒷발로 차고 앞손으로 받는다
        ph = i / 24 * TAU
        q, r = math.sin(ph), math.cos(ph)
        g = lambda o, x, reach: step(ph + o, reach * s, 6 * s, x * s, -1.4)
        out.append(dict(hip=at(-8 + 1.4 * q, -14.5 - 2.6 * r), sh=at(8 + 1.8 * q, -16 + 2.4 * r), head=at(6, -4 - 1.0 * r), tilt=0.05 - 0.14 * r, jaw=0.35, tail=0.5 * r,
                        hn=g(0.0, 9, 9), hf=g(0.6, 11, 9), fn=g(math.pi, -6, 10), ff=g(math.pi + 0.6, -4, 10)))
    for i in range(16):  # 한 손으로 매달려 흔들린다. 매달린 손이 발끝 자리(0, 0)다
        q = math.sin(i / 16 * TAU)
        reach = (b["arm"][0] + b["arm"][1]) * 0.97
        sx, sy = 3.4 * q * s, reach
        out.append(dict(hip=(sx + 4 * q * s - 3 * s, sy + 14 * s), sh=(sx, sy + 1 * s), head=(5 * s, 0.5 * s), tilt=0.25 + 0.1 * q, jaw=0.5 + 0.3 * q, tail=0.3 * q, hang=True,
                        hn=(0, 0), hf=(sx + 6 * s, sy + 13 * s), fn=(sx + 4 * s + 4 * q * s, sy + 24 * s), ff=(sx - 1 * s + 6 * q * s, sy + 26 * s)))
    stand = dict(hip=at(-8, -14), sh=at(8, -16), head=at(6, -4), tilt=0.0, jaw=0.3, tail=0.0, hn=at(9, 0), hf=at(12, 0), fn=at(-8, 0), ff=at(-4, 0))
    stand = {k: ((v[0], -1.4) if k in ("hn", "hf", "fn", "ff") else v) for k, v in stand.items()}
    low = dict(stand, hip=at(-9, -9), sh=at(6, -10), head=at(7, -2), tilt=0.05, jaw=1.0, tail=0.9)
    out += through([stand, low, dict(low, hip=at(-10, -8.5))], 6)
    fly = dict(hip=at(-9, -13), sh=at(5, -20), head=at(6, -4), tilt=-0.2, jaw=1.2, tail=-0.5, hn=at(20, -26), hf=at(21, -19), fn=at(-19, -6), ff=at(-17, -2))
    reach = dict(fly, hip=at(-6, -16), sh=at(6, -18), hn=at(21, -17), hf=at(22, -13), fn=at(4, -3), ff=at(8, -5), tilt=0.05)
    out += through([fly, dict(fly, tilt=-0.1), reach], 12)
    out += through([dict(low, jaw=0.4), dict(low, sh=at(8, -11)), stand], 6)
    pick = dict(stand, hip=at(-7, -13), sh=at(7, -11), head=at(7, 0), tilt=0.45, hn=at(17, -1.5), tail=0.4)
    keep = dict(stand, sh=at(5, -19), hn=at(12, -15), tilt=0.0)
    out += through([stand, pick, pick, keep], 8)
    rear = dict(hip=at(-7, -12), sh=at(1, -23), head=at(5, -4), tilt=-0.3, jaw=1.2, tail=0.2, hn=at(2, -36), hf=at(7, -34), fn=(-9 * s, -1.4), ff=(-3 * s, -1.4))
    claw = dict(hip=at(-4, -13), sh=at(9, -17), head=at(7, -3), tilt=0.15, jaw=0.5, tail=-0.4, hn=at(22, -10), hf=at(19, -7), fn=(-10 * s, -1.4), ff=(0, -1.4))
    out += through([stand, rear, rear], 5) + through([lerp(rear, claw, 0.6), claw, claw, lerp(claw, stand, 0.7)], 6)
    ouch = dict(hip=at(-7, -13), sh=at(3, -19), head=at(3, -5), tilt=-0.5, jaw=1.2, tail=0.7, hn=at(12, -20), hf=at(13, -8), fn=(-10 * s, -1.4), ff=(-5 * s, -1.4))
    out += [lerp(stand, ouch, k) for k in (0.75, 1.0, 0.82, 0.55, 0.27)]
    ball = dict(hip=(-6 * s, 4 * s), sh=(5 * s, -2 * s), head=(4 * s, -3 * s), tilt=0.2, jaw=0.9, tail=0.2, hn=(16 * s, 4 * s), hf=(12 * s, 9 * s), fn=(-15 * s, 12 * s), ff=(-9 * s, 14 * s))
    n = M_SETS["tumbles"]
    out += [dict(ball, turn=-math.pi * (1.0 if i == n - 1 else 2 * i / (n - 1) * 1.5), hn=(16 * s, (4 - 3 * math.sin(i)) * s)) for i in range(n - 1)]
    out.append(dict(ball, hip=(-7 * s, 0), sh=(6 * s, 1 * s), head=(7 * s, 2 * s), tilt=0.1, hn=(15 * s, 9 * s), hf=(20 * s, -5 * s), fn=(-15 * s, 11 * s), ff=(-20 * s, 3 * s), turn=math.pi))
    # 뒤로 폴짝: 0~5 몸을 젖혀 뜨고 다리를 모았다가 내려 디딘다, 6~11 한 손을 짚고 악을 쓴 뒤 일어선다
    kick = dict(hip=at(-6, -14), sh=at(-2, -26), head=at(3, -5), tilt=-0.45, jaw=1.2, tail=0.8, hn=at(16, -30), hf=at(15, -20), fn=at(9, -4), ff=at(5, -2))
    tuck = dict(kick, hip=at(-6, -19), sh=at(-1, -30), hn=at(14, -38), hf=at(15, -24), fn=at(9, -14), ff=at(5, -11), tilt=-0.3)
    fall = dict(kick, hip=at(-9, -15), sh=at(4, -22), hn=at(15, -10), hf=at(12, -30), fn=at(-10, -2), ff=at(-3, -3), tilt=-0.1, tail=-0.4)
    out += through([kick, tuck, fall], 6)
    hold = dict(hip=at(-10, -9), sh=at(5, -13), head=at(7, -3), tilt=0.0, jaw=0.5, tail=0.9, hn=(13 * s, -1.4), hf=at(-6, -20), fn=(-13 * s, -1.4), ff=(-5 * s, -1.4))
    yell = dict(hold, sh=at(4, -15), head=at(7, -5), tilt=-0.3, jaw=1.5, hf=at(-4, -26))
    out += through([hold, yell, yell, stand], 6)
    out += monkey_deaths(at, s, stand, low, ouch, ball)
    assert len(out) == M_CELLS, len(out)
    return out


# --- 묶어서 내보내기 ----------------------------------------------------------

def job(k):
    kind, *rest = _JOBS[k]
    if kind == "g":
        import gorilla as flat_gorilla
        return flat_gorilla.cell(*rest)
    import monkeys as flat_monkeys
    return flat_monkeys.cell(*rest)


_JOBS = []


def draw_all(jobs):
    import multiprocessing
    import os
    _JOBS[:] = jobs
    with multiprocessing.get_context("fork").Pool(os.cpu_count()) as pool:
        return pool.map(job, range(len(jobs)), 4)


def gorilla(G):
    cells = draw_all([("g", p) for p in gorilla_poses()])
    G.SETS["boss10"] = {**G_SETS, "gaits": 1, "cycles": [56.0, 152.0]}
    G.SETS["boss10"].update(walk=0, step=24)
    G.HIT.setdefault("boss10", []).append([[G.box(*r) for r in hits] for _, hits in cells])
    G.sheet([[im for im, _ in cells]], "boss10.png")


def monkeys(G):
    rows = []
    G.SETS["monkey"] = dict(M_SETS)
    for b in MONKEYS:
        cells = draw_all([("m", b, p) for p in monkey_poses(b)])
        for i in range(M_SETS["slump"], M_CELLS):  # 쓰러진 몸이 바닥에 닿게 한다. 날아가는 동안만 뜬다
            im, *rest = cells[i]
            low = im.getbbox()[3] - M_FLOOR
            if low > 0 or not 0 < i - M_SETS["thrown"] < 8:
                on = Image.new("RGBA", im.size)
                on.paste(im, (0, -low))
                cells[i] = (on, *rest)
        rows.append([im for im, _, _ in cells])
        G.HIT.setdefault("monkey", []).append([[G.box(*r) for r in hits] for _, hits, _ in cells])
        G.HANDS.setdefault("monkey", []).append([(round(x, 1), round(y, 1), 0) for _, _, (x, y) in cells])
    G.sheet(rows, "monkey.png")
