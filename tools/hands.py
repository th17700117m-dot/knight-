"""확실한 옆모습의 큰 손. 거인, 군체, 고릴라와 보스들이 함께 쓴다.

손을 옆날에서 본다: 손등과 손바닥이 두 가장자리이고, 손가락은 겹쳐서 앞의 하나와 뒤의 끝만 보이며 손바닥 쪽으로 굽는다. 엄지 하나가 손바닥 앞을 가로지른다.
curl: 0.15 편 손, 0.45 늘어뜨린 손, 1.35 주먹"""
import math

from flat import ring, tube


def polar(p, a, r):
    return (p[0] + math.sin(a) * r, p[1] + math.cos(a) * r)


def finger(root, a, curl, long, r, nail):
    """마디 셋과 손톱. [손톱 윤곽, 손가락 윤곽]"""
    p = [root]
    t = a
    for k, (turn, l) in enumerate(((0.35, 0.5), (1.0, 0.4), (0.85, 0.3))):
        t -= curl * turn
        p.append(polar(p[-1], t, long * l))
    body = tube(p, [r * 1.08, r * 1.12, r, r * 0.72], 5)
    out = []
    if nail:
        q, n = p[-1], t + math.pi / 2
        m = polar(q, t - 0.05, nail * 0.55)
        out = [polar(polar(q, t, -r * 0.7), n, r * 0.72), polar(m, n, r * 0.42), polar(q, t - 0.42, nail), polar(m, n, -r * 0.2), polar(polar(q, t, -r * 0.7), n, -r * 0.6)]
    return out, body


def profile(w, b, h, curl=0.45, nail=1.0, fingers=3, open_=0.0):
    """w: 손목, b: 팔이 뻗은 각도(0 아래, 양수 앞), h: 손의 크기. 그릴 차례대로 [far 뒤 손가락 | near | nail, 윤곽]"""
    out = []
    back = b + math.pi / 2  # 손등 쪽

    def at(f, s):
        return polar(polar(w, b, h * f), back, h * s)
    r = h * 0.27
    tight = curl > 1.0
    for k in range(fingers - 1, 0, -1):  # 뒤에 겹친 손가락. 더 굽어 끝만 비친다
        n, f = finger(at(0.95, 0.16 - 0.13 * k), b - 0.05, curl + 0.2 * k + open_ * 0.25 * k, h * (1.62 - 0.06 * k), r * 0.95, 0 if tight else h * 0.62 * nail)
        if n:
            out.append(("nail", n))
        out.append(("far", f))
    n, f = finger(at(0.95, 0.2), b + 0.12 + open_ * 0.2, curl, h * 1.7, r, 0 if tight else h * 0.72 * nail)
    palm = ring([at(-0.3, 0.42), at(0.1, 0.5), at(0.62, 0.56), at(1.06, 0.5), at(1.16, 0.2), at(1.02, -0.22), at(0.7, -0.44), at(0.3, -0.46), at(-0.3, -0.38)], 4)
    if tight:  # 주먹: 접힌 손가락이 손바닥을 덮는다
        block = ring([at(-0.35, 0.44), at(0.3, 0.6), at(1.0, 0.66), at(1.34, 0.42), at(1.4, -0.1), at(1.26, -0.56), at(0.9, -0.72), at(0.4, -0.5), at(-0.35, -0.42)], 4)
        out = [("near", block), ("near", tube([at(1.3, -0.12), at(1.2, -0.5), at(0.9, -0.72), at(0.62, -0.62)], [r * 0.95, r * 1.05, r, r * 0.8], 5, True))]
    else:
        if n:
            out.append(("nail", n))
        out += [("near", f), ("near", palm)]
    a = b - (0.75 if not tight else 0.35) - open_ * 0.35  # 엄지
    p0 = at(0.3, -0.16)
    p1 = polar(p0, a, h * 0.62)
    p2 = polar(p1, a + 0.35, h * 0.46)
    if nail and not tight:
        t = a + 0.35
        out.append(("nail", [polar(p2, t + 1.57, h * 0.15), polar(p2, t - 0.15, h * 0.42 * nail), polar(p2, t - 1.57, h * 0.13)]))
    out.append(("thumb", tube([p0, p1, p2], [h * 0.27, h * 0.24, h * 0.16], 5, True)))
    return out


def dorsal(w, b, h, curl=0.45, nail=1.0, spread=0.0, plump=1.0, long=1.0):
    """옆에서 본, 자연스럽게 늘어뜨린 손. 보는 쪽은 손등이고 손바닥은 허벅지 쪽이라 안 보인다.
    손등은 손목보다 조금만 넓다. 검지가 맨 앞에 있고 그 뒤로 가운뎃손가락과 약손가락이 겹쳐 비친다. 엄지는 앞쪽에서 검지를 따라 붙는다.
    그릴 차례대로 [far 뒤 손가락 | near | nail | back 손등 | thumb | knuckle 마디, 윤곽]"""
    front = b + math.pi / 2  # 팔을 내렸을 때 몸의 앞, 앞으로 뻗었을 때 위

    def at(f, s):
        return polar(polar(w, b, h * f), front, h * s)
    out = []
    if curl > 1.0:  # 주먹: 손등 아래로 접힌 첫 마디 셋, 그 앞을 누른 엄지
        for k, (s, l) in enumerate(((-0.42, 1.30), (-0.08, 1.42), (0.27, 1.40))):
            out.append(("far" if k == 0 else "near", tube([at(0.7, s), at(1.12, s), at(l, s * 0.9)], [h * 0.25 * plump, h * 0.25 * plump, h * 0.2 * plump], 5, True)))
        out.append(("back", ring([at(-0.3, 0.38), at(0.3, 0.5), at(0.86, 0.56), at(1.08, 0.36), at(1.14, 0.0), at(1.04, -0.42), at(0.76, -0.6), at(0.3, -0.48), at(-0.3, -0.38)], 4)))
        out.append(("thumb", tube([at(0.34, 0.36), at(0.86, 0.64), at(1.26, 0.46)], [h * 0.22 * plump, h * 0.23 * plump, h * 0.17 * plump], 5, True)))
        return out + [("knuckle", [at(1.0, s)]) for s in (-0.36, -0.04, 0.3)]
    r = h * 0.2 * plump
    for k, (s, l, more) in enumerate(((-0.40, 0.86, 0.34), (-0.12, 1.04, 0.16), (0.17, 1.0, 0.0))):  # 약지, 중지, 검지
        t = b + spread * (s + 0.1) * 0.8 + 0.05
        p = [at(0.8, s)]
        for turn, seg in ((0.25, 0.44), (0.62, 0.34), (0.5, 0.26)):
            t -= (curl + more) * turn
            p.append(polar(p[-1], t, h * l * seg * 1.18 * long))
        if nail:
            q, n = p[-1], t + math.pi / 2
            out.append(("nail", [polar(q, n, r * 0.72), polar(q, t, r * 0.85 + h * 0.16 * nail), polar(q, n, -r * 0.5)]))
        out.append(("far" if k == 0 else "near", tube(p, [r, r * 1.1, r, r * 0.78], 5)))
        out.append(("joint", [p[1]]))
    out.append(("back", ring([at(-0.3, 0.36), at(0.2, 0.42), at(0.7, 0.44 * plump), at(0.96, 0.34), at(1.02, 0.0), at(0.92, -0.44), at(0.62, -0.54 * plump), at(0.2, -0.44), at(-0.3, -0.36)], 4)))
    t0, t1, t2 = at(0.16, 0.24), at(0.66, 0.5 + 0.3 * spread), at(1.12, 0.46 + 0.5 * spread)
    if nail:
        out.append(("nail", [polar(t2, front, r * 0.7), polar(t2, b - 0.1, r * 0.8 + h * 0.14 * nail), polar(t2, front, -r * 0.5)]))
    out.append(("thumb", tube([t0, t1, t2], [h * 0.2 * plump, h * 0.21 * plump, h * 0.15 * plump], 5, True)))
    return out + [("knuckle", [at(0.84, s)]) for s in (-0.36, -0.06, 0.22)]
