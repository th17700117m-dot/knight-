"""주인공, 좀비, 보스 그림을 만들어 art/*.png 로 저장한다. 실행: python3 tools/gen_sprites.py

사람은 머리 1 : 전체 약 7 비율이다. 칸 순서: 0~7 걷기, 8 공격 준비, 9 공격, 10 쓰러진 자세.
"""
import math
import random
import multiprocessing
import os
from pathlib import Path

from PIL import Image

import numpy as np

import armory
import weapons
from pixel import ART, K, TABLE, Canvas, Mat, blotch, noise, over, pack, ramp, sheet, write_table

FLESH = ramp("#8c2f35")
BLOOD = ramp("#6d1019")
BONE = ramp("#cfc3a2")
DARK = ramp("#1a1820")


# --- 무늬 -------------------------------------------------------------

def stains(amount=0.35, color=BLOOD, size=3.5):
    def f(u, v, n, seed):
        return [(blotch(u, v + 40, size, seed) > 1 - amount, color, -0.4)]
    return f


def torn(skin, amount=0.28):
    """해진 옷 사이로 살이 보인다"""
    def f(u, v, n, seed):
        b = blotch(u + 9, v + 30, 3.2, seed + 3)
        return [(b > 1 - amount, skin, 0), ((b > 1 - amount - 0.07) & (b <= 1 - amount), None, -2)] + stains(0.26)(u, v, n, seed)
    return f


def rotten(amount=0.26):
    def f(u, v, n, seed):
        b = blotch(u + 5, v + 20, 2.6, seed + 1)
        return [(blotch(u, v, 5, seed + 8) > 0.62, None, -0.9), (b > 1 - amount, FLESH, 0)]
    return f


def layers(*fs):
    return lambda u, v, n, seed: [x for f in fs for x in f(u, v, n, seed)]


def band(a, b, color, shift=0):
    return lambda u, v, n, seed: [((u >= n * a) & (u < n * b), color, shift)]


def seam(at=0.0, shift=-1.3):
    return lambda u, v, n, seed: [(np.abs(v - at) < 0.3, None, shift)]


def folds(step=4.0, shift=-0.8):
    """옷 주름"""
    def f(u, v, n, seed):
        q = (u + v * 0.5 + (blotch(u, v, 4, seed + 9) - 0.5) * 2.4) % step
        keep = blotch(u, v + 60, 3.0, seed) > 0.42
        return [((q < 0.55) & keep, None, shift), ((q > 0.55) & (q < 1.1) & keep, None, 0.5)]
    return f


def strands(u, v, n, seed):
    """머리카락 결"""
    q = noise(np.floor(v * 2 + np.floor(u / 2.5)), np.floor(u / 2.5), seed)
    return [(q > 0.72, None, 0.9), (q < 0.24, None, -1.0)]


# --- 뼈대 -------------------------------------------------------------

BASE = dict(thigh=13.0, shin=13.0, torso=18.5, uarm=9.5, farm=9.5, neck=3.0, head=(4.2, 4.9),
            rthigh=(3.7, 2.8), rshin=(2.7, 1.9), chest=6.0, waist=4.7, rarm=(2.5, 2.0), rfarm=(2.0, 1.6), foot=5.0, hand=1.8)


def plan(k=1.0, **kw):
    p = {}
    for key, v in BASE.items():
        p[key] = tuple(x * k for x in v) if isinstance(v, tuple) else v * k
    p.update(kw)
    return p


def polar(p, a, r):
    """a=0 이면 아래, 양수면 앞(오른쪽)"""
    return (p[0] + math.sin(a) * r, p[1] + math.cos(a) * r)


def walk(i, stride=0.5, lift=0.75, base=0.12):
    p = i / 8 * math.tau
    legs = []
    for o in (0, math.pi):
        legs.append((math.sin(p + o) * stride + 0.04, base + max(0, math.cos(p + o)) * lift))
    return legs


HANDS = {}  # 무기를 쥘 앞손: 그림마다 줄마다 칸별 (x, y, 무기 각도). 각도는 오른쪽이 0, 아래가 양수
SETS = {}  # 그림마다 동작별 칸 차례. zombie.gd 의 frame() 이 읽는다
HIT = {}  # 그림마다 칸별 [머리, 몸통, 다리] 네모 (x, y, w, h). 발끝이 (0, 0)


def box(x0, y0, x1, y1):
    return tuple(round(float(v), 1) for v in (x0, y0, x1 - x0, y1 - y0))


def side_hand(c, w, b, h, hand, spread=0.0, claw=True):
    """옆에서 본 손: 손등이 보이고 손가락은 겹쳐서 갈고리처럼 안으로 굽는다. 엄지만 따로 떨어진다. spread: 벌린 정도"""
    bone = Mat("#cfc3a2")
    palm = polar(w, b, h * 0.95)
    dark = tuple(hand.ramp[0])

    def finger(at, a, k, r, bend):
        p = at
        for n, (da, long) in enumerate(((0.1, 0.62), (-bend, 0.55), (-bend * 2.0, 0.42))):
            q = polar(p, a + da, h * long * k)
            c.limb(p, q, h * r * (1.0 - 0.12 * n), h * r * (0.9 - 0.12 * n), hand)
            p, last = q, a + da
        if claw:
            c.limb(p, polar(p, last - bend * 0.5, h * 0.62 * k), h * r * 0.72, 0.3, bone)
    # 먼 쪽 손가락부터. 뒤의 것은 끝만 살짝 비친다
    finger(polar(palm, b + math.pi / 2, h * 0.34), b + 0.34 + spread, 0.88, 0.24, 0.5)
    c.limb(w, palm, h * 0.68, h * 0.72, hand)
    finger(polar(palm, b + math.pi / 2, h * 0.16), b + 0.16 + spread * 0.5, 1.06, 0.26, 0.55)
    finger(polar(palm, b - math.pi / 2, h * 0.1), b - 0.04, 1.0, 0.28, 0.62)
    t = polar(polar(w, b, h * 0.45), b - math.pi / 2, h * 0.5)  # 엄지
    e = polar(t, b - 0.75 - spread * 0.6, h * 0.62)
    c.limb(t, e, h * 0.27, h * 0.2, hand)
    c.limb(e, polar(e, b - 0.25, h * 0.45), h * 0.2, h * 0.14, hand)
    if claw:
        q = polar(e, b - 0.25, h * 0.45)
        c.limb(q, polar(q, b - 0.1, h * 0.4), h * 0.15, 0.3, bone)
    for k in (0.05, 0.3):  # 손등의 힘줄
        c.line(polar(polar(w, b, h * 0.2), b + math.pi / 2, h * k), polar(palm, b + math.pi / 2, h * k * 1.1), dark, 0.5)


class Man:
    """자세 하나를 계산해 두고, 부위를 차례로 그린다"""

    def hit(self, wide=0.0, front=0.0):
        """총알이 맞는 네모 세 개. 그린 뼈대에서 바로 뽑으니 그림과 어긋나지 않는다"""
        p, (hx, hy), (nx, ny), (sx, sy) = self.p, self.hip, self.neck, self.skull
        rx, ry = p["head"]
        waist = hy + p["waist"] * 0.3
        chin = sy + ry * 1.02
        xs = [hx] + [q[0] for leg in self.legs for q in leg[:2]]
        r = p["rthigh"][0]
        mid = (self.shoulder[0] + hx) / 2
        half_w = max(p["chest"], abs(self.shoulder[0] - hx) / 2 + p["waist"]) + wide
        return [box(sx - rx, sy - ry * 1.15, sx + rx * 1.1, chin), box(mid - half_w, chin, mid + half_w + front, waist),
                box(min(xs) - r * 0.8, waist, max(xs) + r, 0)]

    def __init__(self, c, p, legs, lean=0.0, head_lean=0.0, crouch=0.0):
        self.c, self.p = c, p
        j = []
        for a, k in legs:
            a += crouch * 0.5
            k += crouch
            knee = polar((0, 0), a, p["thigh"])
            ankle = polar(knee, a - k, p["shin"])
            j.append((knee, ankle, a - k))
        low = max(x[1][1] for x in j) + p["rshin"][1]
        self.hip = (0.0, -low)
        self.legs = [((x[0][0], x[0][1] - low), (x[1][0], x[1][1] - low), x[2]) for x in j]
        self.neck = polar(self.hip, math.pi - lean, p["torso"])
        self.shoulder = polar(self.hip, math.pi - lean, p["torso"] * 0.88)
        self.skull = polar(self.neck, math.pi - lean - head_lean, p["neck"] + p["head"][1] * 0.8)

    def leg(self, i, pants, boot, shoe=True):
        c, p = self.c, self.p
        knee, ankle, a = self.legs[i]
        hip = (self.hip[0] + (0.6 if i == 0 else -0.6), self.hip[1])
        c.limb(hip, knee, *p["rthigh"], pants)
        c.limb(knee, ankle, *p["rshin"], pants)
        toe_a = min(0.0, a) * 0.6
        heel = (ankle[0] - p["foot"] * 0.22, ankle[1] + p["rshin"][1] * 0.1)
        toe = (ankle[0] + math.cos(toe_a) * p["foot"] * 0.85, ankle[1] - math.sin(toe_a) * p["foot"] * 0.5 + p["rshin"][1] * 0.15)
        bare = p.get("beef") and boot.ramp.mean() > 62
        if shoe and not bare:
            c.limb((ankle[0], ankle[1] - p["rshin"][1] * 2.2), ankle, p["rshin"][1] * 1.12, p["rshin"][1] * 1.12, boot)
        rr = p["rshin"][1]
        if p.get("beef"):
            t0, s0 = p["rthigh"][0], p["rshin"][0]
            u = (hip[0] + (knee[0] - hip[0]) * 0.45 + t0 * 0.22, hip[1] + (knee[1] - hip[1]) * 0.45)
            c.limb(u, (knee[0] + t0 * 0.12, knee[1] - t0 * 0.5), t0 * 0.66, t0 * 0.42, pants)
            c.limb((knee[0] - s0 * 0.3, knee[1] + s0 * 0.7), (ankle[0] + (knee[0] - ankle[0]) * 0.45 - s0 * 0.2, ankle[1] + (knee[1] - ankle[1]) * 0.45), s0 * 0.74, s0 * 0.42, pants)
            c.limb((knee[0] + s0 * 0.4, knee[1] - s0 * 0.2), (knee[0] + s0 * 0.45, knee[1] + s0 * 0.3), s0 * 0.42, s0 * 0.36, pants)
        if bare:  # 발꿈치 뼈, 발등, 복사뼈
            c.limb((knee[0] + (ankle[0] - knee[0]) * 0.6 - rr * 0.5, knee[1] + (ankle[1] - knee[1]) * 0.6), (heel[0] - rr * 0.2, heel[1] - rr * 0.3), rr * 0.42, rr * 0.4, boot)  # 아킬레스건
            c.limb((heel[0] - rr * 0.1, heel[1] + rr * 0.1), (heel[0] + rr * 0.3, heel[1] + rr * 0.15), rr * 0.82, rr * 0.8, boot)
            c.limb((ankle[0] + rr * 0.1, ankle[1] - rr * 0.2), (toe[0], toe[1] + rr * 0.3), rr * 0.86, rr * 0.5, boot)
            c.limb((ankle[0], ankle[1] - rr * 0.1), (ankle[0] + rr * 0.1, ankle[1]), rr * 0.34, rr * 0.3, boot)
        else:
            c.limb(heel, toe, rr * 1.02, rr * 0.8, boot)
        if bare:  # 맨발의 발가락과 발톱
            for k in range(3):
                q = (toe[0] + rr * (0.15 + 0.3 * k), toe[1] + rr * (0.28 - 0.2 * k))
                c.limb(q, (q[0] + rr * 0.5, q[1] + rr * 0.16), rr * 0.36, rr * 0.3, boot)
                c.limb((q[0] + rr * 0.7, q[1] + rr * 0.1), (q[0] + rr * 1.15, q[1] + rr * 0.35), rr * 0.17, 0.35, Mat("#cfc3a2"))
            return
        if boot.ramp.mean() < 95:  # 맨발이 아니면 밑창과 끈
            c.line((heel[0] - rr * 0.6, heel[1] + rr * 0.72), (toe[0] + rr * 0.35, toe[1] + rr * 0.62), "#0f0d10")
            c.line((heel[0] - rr * 0.5, heel[1] + rr * 0.45), (toe[0] + rr * 0.45, toe[1] + rr * 0.35), tuple(boot.ramp[3]), 0.5)
            for k in range(3):
                x, y = ankle[0] + rr * (0.55 + k * 0.32), ankle[1] - rr * (1.1 - k * 0.55)
                c.dot(x, y, tuple(boot.ramp[4]), rr * 0.45, 0.5)

    def body(self, shirt, pants=None):
        c, p = self.c, self.p
        if pants:
            c.limb((self.hip[0], self.hip[1] + 1), (self.hip[0], self.hip[1] - 2.5), p["waist"] * 0.96, p["waist"], pants)
        top = polar(self.hip, math.pi - math.atan2(self.neck[0] - self.hip[0], self.hip[1] - self.neck[1]), p["torso"] - p["chest"] * 0.8)
        c.limb(top, (self.hip[0], self.hip[1] - p["waist"] * 0.6), p["chest"], p["waist"], shirt)

    def arm(self, a, b, sleeve, hand, fore=None, off=0.0, claw=False):
        """a: 위팔 각도, b: 아래팔 각도"""
        c, p = self.c, self.p
        s = (self.shoulder[0] + off, self.shoulder[1] + 1.0)
        e = polar(s, a, p["uarm"])
        w = polar(e, b, p["farm"])
        c.limb(s, e, *p["rarm"], sleeve)
        c.limb(e, w, *p["rfarm"], fore or sleeve)
        tip = polar(w, b, p["hand"] * 0.9)
        if p.get("beef"):  # 큰 몸은 근육과 힘줄, 뼈마디까지 그린다
            self.grip = (tip, b)
            self.brawn(s, a, e, b, w, tip, fore or sleeve, hand)
            return w
        c.limb(w, tip, p["hand"], p["hand"] * 0.85, hand)
        self.grip = (tip, b)
        r = p["hand"]
        for k in (-0.5, 0.15):  # 손가락 사이
            q = polar(tip, b + math.pi / 2, r * k)
            c.line(q, polar(q, b, r * 0.8), tuple(hand.ramp[0]), 0.5)
        if claw:  # 겹쳐서 안으로 굽은 손가락
            for k, n in ((0.42, 0.85), (0.1, 1.0), (-0.16, 0.95)):
                root = polar(tip, b + math.pi / 2, r * k)
                mid = polar(root, b + 0.12 + k * 0.4, r * 1.0 * n)
                c.limb(root, mid, 0.62, 0.55, hand)
                c.line(mid, polar(mid, b - 0.75 + k * 0.3, r * 0.9 * n), "#cfc3a2", 0.6)
            t = polar(w, b - math.pi / 2, r * 0.7)
            c.limb(t, polar(t, b - 0.6, r * 1.1), 0.6, 0.45, hand)
        return w

    def brawn(self, s, a, e, b, w, tip, mat, hand):
        c, p = self.c, self.p
        r0, r1 = p["rarm"]
        q0, q1 = p["rfarm"]
        dark, bone = tuple(mat.ramp[0]), Mat("#cfc3a2")
        side = 1 if math.sin(a) >= 0 else -1

        def off(o, t, d, k):  # 뼈를 따라 d만큼 가고 옆으로 k만큼 비낀 자리
            x, y = polar(o, t, d)
            return x + math.cos(t) * k * side, y - math.sin(t) * k * side
        c.limb(off(s, a, p["uarm"] * 0.1, -r0 * 0.1), off(s, a, p["uarm"] * 0.42, r0 * 0.1), r0 * 1.12, r0 * 0.7, mat)  # 어깨 근육
        c.limb(off(s, a, p["uarm"] * 0.5, r0 * 0.32), off(s, a, p["uarm"] * 0.86, r0 * 0.2), r0 * 0.62, r1 * 0.5, mat)
        c.limb(off(e, b, p["farm"] * 0.14, q0 * 0.24), off(e, b, p["farm"] * 0.5, q0 * 0.16), q0 * 0.84, q0 * 0.5, mat)
        for k in (-0.35, 0.1, 0.5):  # 팔뚝 힘줄
            c.line(off(e, b, p["farm"] * 0.45, q1 * k), off(e, b, p["farm"] * 0.96, q1 * k * 0.8), dark, 0.6)
        c.limb(off(e, b, 0, -q0 * 0.6), off(e, a, q0 * 1.3, -q0 * 1.0), q0 * 0.4, 0.5, bone)  # 살을 뚫은 팔꿈치 뼈
        side_hand(c, w, b, p["hand"], hand, p.get("spread", 0.0))

    def head(self, skin, hair=None, hat=None):
        c, p = self.c, self.p
        x, y = self.skull
        rx, ry = p["head"]
        c.limb(self.neck, (x - rx * 0.15, y + ry * 0.4), rx * 0.52, rx * 0.5, skin)
        c.limb((x, y - ry * 0.2), (x + rx * 0.12, y + ry * 0.32), rx, rx * 0.8, skin)
        c.limb((x + rx * 0.9, y - ry * 0.02), (x + rx * 1.02, y + ry * 0.16), rx * 0.13, rx * 0.17, skin, False)  # 코
        c.limb((x - rx * 0.32, y - ry * 0.08), (x - rx * 0.36, y + ry * 0.16), rx * 0.2, rx * 0.14, skin)  # 귀
        if hair:
            hair(c, x, y, rx, ry)


# --- 머리 -------------------------------------------------------------

def short_hair(col):
    m = Mat(col, strands, seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.25, y - ry * 0.55), (x + rx * 0.35, y - ry * 0.68), rx * 0.82, rx * 0.62, m, False)
        c.limb((x - rx * 0.62, y - ry * 0.4), (x - rx * 0.6, y + ry * 0.15), rx * 0.42, rx * 0.3, m, False)
    return f


def long_hair(col):
    m = Mat(col, layers(strands, folds(4, -1)), seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.3, y - ry * 0.7), rx * 0.9, rx * 0.62, m, False)
        c.limb((x - rx * 0.6, y - ry * 0.4), (x - rx * 0.95, y + ry * 1.7), rx * 0.62, rx * 0.35, m, False)
    return f


def ponytail(col):
    m = Mat(col, layers(strands, folds(4, -1)), seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.35, y - ry * 0.7), rx * 0.88, rx * 0.6, m, False)
        c.limb((x - rx * 0.95, y - ry * 0.55), (x - rx * 2.0, y + ry * 0.9), rx * 0.4, rx * 0.22, m, False)
    return f


def bob(col):
    m = Mat(col, layers(strands, folds(4, -1)), seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.3, y - ry * 0.5), (x + rx * 0.4, y - ry * 0.68), rx * 0.92, rx * 0.66, m, False)
        c.limb((x - rx * 0.62, y - ry * 0.4), (x - rx * 0.6, y + ry * 0.75), rx * 0.62, rx * 0.5, m, False)
    return f


def patchy(col):
    m = Mat(col, strands, seed=5)

    def f(c, x, y, rx, ry):
        c.limb((x - rx * 0.55, y - ry * 0.45), (x - rx * 0.1, y - ry * 0.75), rx * 0.5, rx * 0.4, m, False)
        c.dot(x + rx * 0.3, y - ry * 0.95, "#7a2028", 2, 1)
        for k in range(4):
            c.line((x - rx * 0.2 + k * rx * 0.25, y - ry * 0.95), (x - rx * 0.45 + k * rx * 0.2, y - ry * 1.2), tuple(m.ramp[2]), 0.5)
    return f


def undead_face(c, x, y, rx, ry, eye="#ffe06a", jaw=True):
    """푹 꺼진 눈두덩 속의 눈빛, 찢어진 입과 이빨"""
    k = rx / 4.2
    c.limb((x + rx * 0.34, y - ry * 0.16), (x + rx * 0.66, y - ry * 0.1), 1.35 * k, 1.05 * k, Mat("#1d1420", spread=0.5), False)
    c.dot(x + rx * 0.42, y - ry * 0.2, eye, 1.25 * k, 1.0 * k)
    c.dot(x + rx * 0.55, y - ry * 0.18, "#fff8dc", 0.5 * k, 0.5 * k)
    c.line((x + rx * 0.1, y - ry * 0.5), (x + rx * 0.8, y - ry * 0.36), "#2a2024", 0.6 * k)  # 눈썹뼈
    c.line((x + rx * 0.2, y + ry * 0.18), (x + rx * 0.5, y + ry * 0.12), "#3a2c30", 0.5 * k)
    if jaw:
        c.limb((x + rx * 0.4, y + ry * 0.5), (x + rx * 0.86, y + ry * 0.44), 1.35 * k, 0.95 * k, Mat("#33070d", spread=0.6), False)
        for i in range(4):
            c.dot(x + rx * (0.36 + i * 0.17), y + ry * 0.3, "#d8ceb0", 0.5 * k, (0.9 if i % 2 else 0.6) * k)
            c.dot(x + rx * (0.42 + i * 0.15), y + ry * (0.62 - i * 0.015), "#b8a988", 0.5 * k, 0.5 * k)
        c.line((x + rx * 0.5, y + ry * 0.75), (x + rx * 0.44, y + ry * 1.1), "#8a1a22", 0.6 * k)
        c.line((x + rx * 0.72, y + ry * 0.7), (x + rx * 0.7, y + ry * 0.92), "#7c1820", 0.6 * k)


def living_face(c, x, y, rx, ry):
    c.dot(x + rx * 0.36, y - ry * 0.12, "#e8e0d4", 1.5, 1)
    c.dot(x + rx * 0.56, y - ry * 0.12, "#241c24", 0.5, 1)
    c.line((x + rx * 0.2, y - ry * 0.3), (x + rx * 0.75, y - ry * 0.28), "#4a3428", 0.6)
    c.line((x + rx * 0.4, y + ry * 0.5), (x + rx * 0.82, y + ry * 0.47), "#7c4a40", 0.5)


# --- 주인공 -----------------------------------------------------------

GREEN = "#435237"
JACKET = Mat(GREEN, layers(seam(1.6, -1.6), folds(5)), seed=3)
TAIL = Mat(GREEN, layers(folds(4, -0.8), band(0.86, 1.0, None, -1)), seed=8)
TAIL_IN = Mat("#2f3a26", folds(4, -0.8), seed=9)
SLEEVE = Mat(GREEN, folds(4), seed=4)
JEANS = Mat("#3a3d42", layers(folds(5), band(0.0, 0.08, None, -1)), seed=5)
BOOTS = Mat("#2a2624", seed=6)
SKIN = Mat("#c99470")
GLOVE = Mat("#2c2a30")
RUBBER = Mat("#3a3e46", spread=0.9)
WEB = Mat("#2a2d28", spread=0.95)
EYE = "#a6f0dc"


def gas_mask(m):
    """얼굴을 덮는 군용 방독면. 뺨에 짧은 정화통이 붙고, 둥근 유리알만 희미하게 빛난다"""
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    m.head(SKIN, short_hair("#2c2420"))
    c.limb((x + rx * 0.35, y - ry * 0.1), (x + rx * 0.45, y + ry * 0.45), rx * 0.78, rx * 0.66, RUBBER)
    c.line((x - rx * 0.95, y - ry * 0.16), (x + rx * 0.05, y - ry * 0.22), "#17181d")  # 머리끈
    c.line((x - rx * 0.7, y + ry * 0.42), (x + rx * 0.05, y + ry * 0.3), "#17181d")
    c.dot(x - rx * 0.4, y - ry * 0.24, "#8a9098", 1, 1)
    c.line((x - rx * 0.12, y - ry * 0.5), (x - rx * 0.05, y + ry * 0.55), "#1c1e24", 0.6)  # 고무 테두리
    # 둥근 유리알: 검은 테, 초록 유리, 반사광
    c.limb((x + rx * 0.52, y - ry * 0.12), (x + rx * 0.56, y - ry * 0.1), 1.95, 1.95, Mat("#1b1d24", spread=0.7), False)
    c.limb((x + rx * 0.54, y - ry * 0.12), (x + rx * 0.58, y - ry * 0.1), 1.25, 1.25, Mat(EYE, spread=0.35), False)
    c.dot(x + rx * 0.4, y - ry * 0.32, "#f4fffb", 1, 0.5)
    c.dot(x + rx * 0.4, y - ry * 0.32, "#f4fffb", 0.5, 1)
    # 정화통: 골이 진 원통
    c.limb((x + rx * 0.62, y + ry * 0.6), (x + rx * 0.78, y + ry * 0.68), 1.95, 1.85, Mat("#454a50", spread=0.8))
    c.limb((x + rx * 0.8, y + ry * 0.68), (x + rx * 0.84, y + ry * 0.7), 1.2, 1.15, Mat("#24272c", spread=0.9), False)
    for k in (-0.5, 0.25):
        c.dot(x + rx * 0.72 + k, y + ry * 0.66 + k, "#14161a", 0.5, 0.5)


def coat_tail(m, back, sway, near):
    """무릎 위까지 오는 야상 자락. 다리를 따라 조금 벌어지고, 걸음마다 한 박자 늦게 흔들린다"""
    x, y = m.hip
    front, rear = max(m.legs[0][0][0], m.legs[1][0][0], x), min(m.legs[0][0][0], m.legs[1][0][0], x)
    hem = y + 10.5
    b = x - 5.6 + (rear - x) * 0.45 - back * 4.5 + sway
    f = x + 5.0 + (front - x) * 0.3
    up = back * 3.5
    if near:  # 앞이 트여 있어 앞다리가 나온다
        m.c.poly([(x - 5, y - 4), (x + 3.8, y - 4), ((x + f) / 2 + 0.6, hem - 2.5), (x - 0.5, hem - up * 0.4), (b, hem - up)], TAIL, 0.5)
        m.c.line((x - 4.2, y + 2.4), (x + 0.6, y + 2.6), "#2a3422")  # 옆 주머니 덮개와 단추
        m.c.line((x - 4.2, y + 2.4), (x - 4.6, y + 6.4), "#2f3a26", 0.6)
        m.c.line((x + 0.6, y + 2.6), (x + 0.5, y + 6.6), "#2f3a26", 0.6)
        m.c.line((x - 4.6, y + 6.4), (x + 0.5, y + 6.6), "#2f3a26", 0.6)
        m.c.dot(x - 2.0, y + 3.4, "#8a9470", 0.5, 0.5)
    else:
        m.c.poly([(x - 4, y - 4), (x + 5, y - 4), (f, hem - 2), (x, hem - 1), (b + 2, hem - up - 1.5)], TAIL_IN, 0.3)


def coat_gear(m):
    """내린 후드, 어깨끈, 탄창 주머니가 달린 조끼, 허리띠"""
    c = m.c
    s, h, n = m.shoulder, m.hip, m.neck
    c.limb((n[0] - 4.2, n[1] + 1.2), (n[0] - 1.0, n[1] + 2.6), 2.9, 2.3, Mat("#46552f", folds(2, -0.9), seed=12))
    # 목에 두른 붉은 천: 어두운 화면에서 주인공을 바로 찾게 해 준다
    red = Mat("#a83028", folds(3))
    c.limb((n[0] - 2.0, n[1] + 0.8), (n[0] + 2.4, n[1] + 0.8), 1.8, 1.7, red)
    c.limb((n[0] + 1.6, n[1] + 1.8), (n[0] + 2.4, n[1] + 4.6), 1.5, 0.8, red)
    c.limb((s[0] + 1.2, s[1] + 5.2), (h[0] + 1.0, h[1] - 6.0), 5.7, 5.0, WEB)
    c.line((s[0] - 1.5, s[1] - 1.5), (s[0] - 2.5, s[1] + 5), "#23261f", 1.6)
    c.line((s[0] - 1.0, s[1] - 1.2), (s[0] - 2.0, s[1] + 4.6), "#4a5040", 0.5)
    c.dot(s[0] - 2.4, s[1] + 1.6, "#9aa0a0", 1.5, 1)  # 끈의 쇠고리
    for k in (4.6, 6.6):  # 조끼의 가로 끈
        c.line((s[0] - 1.6, s[1] + k), (s[0] + 5.6, s[1] + k + 0.3), "#1f221d", 0.5)
    pouch = Mat("#6d6a4a", spread=0.8)
    for k in range(3):
        x, y = h[0] - 2.2 + k * 2.9, h[1] - 9.5
        c.poly([(x, y), (x + 2.3, y), (x + 2.3, y + 4.8), (x, y + 4.8)], pouch, 0.6)
        c.line((x, y + 1.6), (x + 2.0, y + 1.6), "#3c3a26", 0.5)
        c.dot(x + 0.8, y + 1.6, "#c8b878", 0.5, 1)
        c.line((x + 2.3, y), (x + 2.3, y + 4.6), "#34321f", 0.5)
    c.dot(s[0] + 2.4, s[1] + 2.8, "#c8ccc0", 2, 0.5)
    c.dot(s[0] + 3.2, s[1] + 3.2, "#7a8078", 0.5, 1)
    c.limb((h[0] - 4.2, h[1] - 2.2), (h[0] + 4.4, h[1] - 2.2), 1.2, 1.2, Mat("#4a3a28"))
    c.dot(h[0] + 1.6, h[1] - 3.2, "#c0a860", 2.5, 2)
    c.dot(h[0] + 2.1, h[1] - 2.7, "#3a2c1c", 1.5, 1)
    c.dot(h[0] - 2.4, h[1] - 2.4, "#1f1810", 0.5, 0.5)
    c.dot(h[0] - 0.6, h[1] - 2.4, "#1f1810", 0.5, 0.5)


def knee_pads(m):
    for i in (0,):
        k = m.legs[i][0]
        m.c.limb((k[0] + 0.7, k[1] - 1.2), (k[0] + 0.7, k[1] + 1.4), 2.5, 2.3, Mat("#23252a", spread=0.95))
        m.c.line((k[0] - 1.6, k[1] + 0.1), (k[0] + 2.6, k[1] + 0.1), "#0f1014", 0.5)
        m.c.line((k[0] - 2.2, k[1] - 1.9), (k[0] - 0.8, k[1] - 1.7), "#17181c", 0.6)
        m.c.dot(k[0] + 1.0, k[1] - 1.6, "#5a5e68", 1, 0.5)


class Look:
    """사람 하나의 옷차림. 자세는 같고 옷과 얼굴만 다르다"""

    def __init__(self, jacket, sleeve, pants, head, coat=False, extra=None, hand=GLOVE, cap="#2c2420"):
        self.jacket, self.sleeve, self.pants, self.head, self.coat = jacket, sleeve, pants, head, coat
        self.extra, self.hand, self.cap = extra, hand, cap


def person(look, legs, lean, crouch=0.0, back=0.0, sway=0.0, head_lean=None, arms=None, rise=0.0):
    """rise: 숨을 들이쉬어 윗몸이 올라온 정도"""
    c = Canvas(72, 72, 36, 69)
    m = Man(c, plan(torso=BASE["torso"] + rise), legs, lean, -lean * 0.4 if head_lean is None else head_lean, crouch)
    if arms:
        m.arm(*arms[1], look.sleeve, look.hand, off=1.5)
    if look.coat:
        coat_tail(m, back, sway, False)
    m.leg(1, look.pants, BOOTS)
    m.leg(0, look.pants, BOOTS)
    if look.coat:
        knee_pads(m)
    m.body(look.jacket, look.pants)
    if look.coat:
        coat_tail(m, back, sway, True)
    if look.extra:
        look.extra(m)
    look.head(m)
    if arms:
        m.arm(*arms[0], look.sleeve, look.hand, off=-1.0)
    return c.image()


STAND = [(0.16, 0.12), (-0.14, 0.10)]
KNEEL = [(1.4, 1.45), (-0.05, 1.5)]


STEP = 16  # 주인공과 동료의 한 걸음 칸 수
BREATH = 16


def breaths(lean):
    for i in range(BREATH):
        q = math.sin(i / BREATH * math.tau)
        yield dict(legs=STAND, lean=lean + 0.012 * q, sway=0.5 * math.sin(i / BREATH * math.tau - 0.8), rise=0.55 * q)


def hero_steps():
    """주인공의 다리와 몸: 걷기 16, 달리기 16, 숨쉬기 16, 뛰어오르기 6(오름에서 내림까지)"""
    def sway(i, k):
        return k * math.sin(i / 8 * math.tau * 2 - 0.9)
    out = [dict(legs=walk(i / 2, 0.52, 0.7), lean=0.05 + 0.012 * math.sin(i / 16 * math.tau * 2), back=0.12, sway=sway(i / 2, 0.9)) for i in range(STEP)]
    out += [dict(legs=walk(i / 2, 0.85, 1.35, 0.25), lean=0.28 + 0.03 * math.sin(i / 16 * math.tau * 2), back=0.75, sway=sway(i / 2, 1.6)) for i in range(STEP)]
    out += list(breaths(0.03))
    up, mid, down = ([(1.05, 1.5), (-0.35, 0.5)], 0.14, 0.2), ([(0.95, 1.4), (-0.05, 0.95)], 0.1, 0.45), ([(0.5, 0.55), (-0.2, 0.7)], 0.06, 1.0)
    out += [dict(legs=legs, lean=lean, back=back) for legs, lean, back in keyed([up, mid, down], 6)]
    return out


def kneeling(look, lean, n=8):
    """힘이 빠져 무릎을 꿇기까지"""
    a, b = (STAND, lean, 0.0, [(0.3, 0.5), (0.1, 0.3)]), (KNEEL, 0.42, 0.45, [(0.75, 1.0), (0.35, 0.5)])
    out = []
    for i in range(n):
        t = i / (n - 1)
        legs, le, head, arms = mix(a, b, t * t * (3 - 2 * t))
        out.append(person(look, legs, le, head_lean=head, arms=arms))
    return out


def hero():
    look = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=coat_gear)
    row = [person(look, **q) for q in hero_steps()]
    SETS["hero"] = {"walk": STEP, "run": STEP, "idle": STEP * 2, "idles": BREATH, "jump": len(row), "jumps": 6, "roll": len(row) + 6, "rolls": 12, "kneel": len(row) + 18, "kneels": 8}
    row += [roll_frame(look, k / 3) for k in range(12)] + kneeling(look, 0.03)
    sheet([row], "hero.png")


# --- 다친 경찰 (동료) ---------------------------------------------------

NAVY = "#39456e"
COP_SLEEVE = Mat(NAVY, folds(4), seed=33)
COP_FORE = Mat(NAVY, layers(folds(4), band(0.15, 0.7, ramp("#b8b09c")), band(0.36, 0.5, ramp("#8a2a2c"))), seed=33)  # 다친 팔에 감은 붕대
COP = Look(Mat(NAVY, folds(5), seed=31), COP_SLEEVE, Mat("#272c40", folds(5), seed=32), None)
BANDAGE = Mat("#b8b09c", folds(2, -0.8), spread=0.5)


def cop_head(m):
    """수염이 거뭇한 중년. 이마에 붕대를 감고 근무모를 눌러썼다"""
    c = m.c
    m.head(Mat("#b9835f"), short_hair("#4a4644"))
    x, y = m.skull
    rx, ry = m.p["head"]
    living_face(c, x, y, rx, ry)
    c.limb((x + rx * 0.05, y + ry * 0.68), (x + rx * 0.62, y + ry * 0.62), 1.9, 1.5, Mat("#5a5048", folds(2, -0.6)))  # 수염
    c.dot(x + rx * 0.45, y + ry * 0.45, "#7c4a40", 2, 1)
    c.dot(x + rx * 0.15, y + ry * 0.12, "#8f3030", 1, 3)  # 뺨의 상처
    c.limb((x - rx * 0.8, y - ry * 0.3), (x + rx * 0.72, y - ry * 0.38), 1.1, 1.1, BANDAGE)
    c.dot(x - rx * 0.35, y - ry * 0.46, "#8a2a2c", 2, 2)
    cap = Mat("#2a3152", spread=0.85)
    c.limb((x - rx * 0.6, y - ry * 0.86), (x + rx * 0.45, y - ry * 0.92), 2.7, 2.8, cap)
    c.limb((x + rx * 0.5, y - ry * 0.6), (x + rx * 1.5, y - ry * 0.46), 1.0, 0.7, Mat("#16181f", spread=0.9))
    c.dot(x + rx * 0.55, y - ry * 1.2, "#e0c050", 2, 2)


def cop_gear(m):
    """검은 방탄조끼에 흰 글씨 자국, 어깨 견장과 무전기, 장비 벨트, 허벅지 붕대"""
    c = m.c
    s, h = m.shoulder, m.hip
    c.limb((s[0] + 0.4, s[1] + 4.4), (h[0] + 0.2, h[1] - 5.4), 6.4, 5.4, Mat("#1f222b", layers(band(0.66, 0.72, None, 1.6), stains(0.12)), spread=0.95, seed=34))
    for k, shape in enumerate(("111101111100100", "111101101101111", "100100100100111", "111010010010111", "111100100100111", "111100111100111")):  # 가슴의 POLICE
        for j, bit in enumerate(shape):
            if bit == "1":
                c.dot(s[0] - 5.2 + k * 2.0 + j % 3 * 0.5, s[1] + 5.0 + j // 3 * 0.5, "#dfe2e8", 0.5, 0.5)
    c.limb((s[0] - 1.6, s[1] - 1.4), (s[0] + 1.6, s[1] - 1.6), 1.4, 1.3, Mat("#1f222b"))
    c.dot(s[0] - 1.6, s[1] - 2.4, "#d8b850", 3, 1)
    c.dot(s[0] + 3.4, s[1] + 0.6, "#0e1016", 2, 4)
    c.dot(s[0] + 3.4, s[1] + 0.6, "#e05a40")
    c.limb((h[0] - 4.2, h[1] - 0.8), (h[0] + 4.2, h[1] - 0.8), 1.4, 1.4, Mat("#15161c", spread=0.9))
    c.dot(h[0] + 2, h[1] - 1.6, "#c8ccd4", 2, 2)
    c.limb((h[0] - 3.6, h[1] + 1.0), (h[0] - 3.4, h[1] + 4.0), 1.8, 1.5, Mat("#15161c", spread=0.95))
    knee = m.legs[0][0]
    p0 = (h[0] + (knee[0] - h[0]) * 0.5, h[1] + (knee[1] - h[1]) * 0.5)
    p1 = (h[0] + (knee[0] - h[0]) * 0.8, h[1] + (knee[1] - h[1]) * 0.8)
    c.limb(p0, p1, 3.5, 3.3, BANDAGE)
    c.dot((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 1, "#8a2a2c", 2, 3)


COP.head, COP.extra = cop_head, cop_gear


def limp(i):
    """앞쪽 다리를 다쳤다. 그 다리는 뻣뻣하게 끌고, 딛는 순간 몸이 기운다"""
    p = i / 8 * math.tau
    legs = [(math.sin(p) * 0.26 + 0.06, 0.05 + max(0, math.cos(p)) * 0.12), (math.sin(p + math.pi) * 0.4 + 0.04, 0.14 + max(0, math.cos(p + math.pi)) * 0.7)]
    return legs, 0.1 + 0.09 * max(0.0, math.sin(p + 0.6))


def cop_steps():
    out = []
    for i in range(STEP):
        legs, lean = limp(i / 2)
        out.append(dict(legs=legs, lean=lean))
    return out + list(breaths(0.05))


def survivor():
    row = [person(COP, **q) for q in cop_steps()]
    SETS["survivor"] = {"walk": STEP, "idle": STEP, "idles": BREATH, "kneel": len(row), "kneels": 8}
    sheet([row + kneeling(COP, 0.05)], "survivor.png")


def flyer(path, body, wing_color, beak, eye, owl=False):
    row = []
    feather = Mat(body, folds(2, -1), spread=0.8, seed=14)
    far = Mat(wing_color, folds(2, -1))
    SETS[path[:-4]] = {"walk": STEP}
    for i in range(STEP):
        c = Canvas(56, 48, 28, 28)
        q = i / STEP  # 내려칠 때는 빠르고 올릴 때는 느리다
        up = math.cos((q / 0.4 * 0.5 if q < 0.4 else 0.5 + (q - 0.4) / 0.6 * 0.5) * math.tau)

        def wing(m, k):
            for j in range(5):
                q = j / 4
                e = (-13 + q * 9, -12 * up - 2 + q * (4 + 5 * up) + k)
                c.limb((1 - q * 4, -1), e, 2.2, 0.9, m)
        wing(far, -2)
        if owl:
            c.limb((-3, 2), (-10, 6), 2.6, 1.8, feather)
            c.limb((-3, 1), (4, -1), 5.0, 5.0, feather)
            c.limb((2, 1), (4, 2), 3.0, 2.6, Mat("#c8b89a", folds(2, -1)))
            c.limb((7, -6), (8, -6), 5.0, 4.8, feather)
            c.limb((8.5, -5.6), (9, -5.6), 3.6, 3.4, Mat("#c8b89a"))
            c.poly([(3, -9), (3.5, -14), (6.5, -10.5)], feather)
            c.poly([(9, -10.5), (12, -14), (12.2, -9)], feather)
            for x in (7, 11):
                c.dot(x, -7, eye, 2, 2)
                c.dot(x + 1, -6, "#15131c")
            c.dot(9.6, -4.4, beak, 1, 3)
        else:
            c.limb((-3, 1), (-13, 3), 2.4, 1.6, feather)
            c.limb((-5, 0), (5, -1), 3.8, 3.4, feather)
            c.limb((5, -2), (9, -4), 3.0, 2.8, feather)
            c.limb((11, -3.6), (15.5, -2.4), 1.4, 0.6, Mat(beak))
            c.dot(9.5, -5, eye, 1, 1)
        c.line((-1, 4), (0, 7), "#8a7a5a")
        c.line((2, 4), (3, 7), "#8a7a5a")
        wing(feather, 0)
        row.append(c.image())
    sheet([row], path)


def boar():
    """달리기, 서서 숨쉬기"""
    row = []
    SETS["boar"] = {"walk": STEP, "idle": STEP, "idles": BREATH}
    coat = Mat("#5a4334", layers(folds(3, -0.7)), seed=21)
    dark = Mat("#3b2c24", folds(3, -0.6), spread=0.6, seed=22)
    for i in range(STEP + BREATH):
        c = Canvas(72, 44, 36, 41)
        go = i < STEP
        ph = i / STEP * math.tau
        hop = abs(math.sin(ph)) * 1.6 if go else 0.35 * math.sin(ph)
        fx, bx, y = 9.0, -11.0, -15 - hop

        def leg(x, off, m):
            a = math.sin(ph + off) * 0.7 if go else 0.05
            knee = polar((x, y + 3), a, 6)
            foot = polar(knee, a - (0.2 + max(0, math.cos(ph + off)) * 0.8 if go else 0.1), 6)
            foot = (foot[0], min(foot[1], -1.2))
            c.limb((x, y + 2), knee, 3.2, 1.9, m)
            c.limb(knee, foot, 1.8, 1.3, m)
            c.limb(foot, (foot[0] + 1.5, foot[1]), 1.3, 1.1, Mat("#201a18"))
        leg(fx - 1, 1.2, dark)
        leg(bx + 1, 4.0, dark)
        c.limb((bx - 6, y - 3), (bx - 10, y + 1), 0.9, 0.7, dark)
        c.limb((bx, y), (fx, y - 1), 7.0, 8.0, coat)
        for k in range(9):
            x = bx - 3 + k * 2.8
            c.line((x, y - 7), (x - 1.5, y - 11), "#2a201c")
        c.limb((fx + 4, y - 0.5), (fx + 12, y + 1.5), 6.2, 4.4, coat)
        c.limb((fx + 13, y + 2.5), (fx + 18, y + 3.5), 3.4, 2.6, coat)
        c.limb((fx + 20, y + 3.4), (fx + 20.4, y + 3.6), 2.2, 2.2, Mat("#8a5a50"))
        c.poly([(fx + 5, y - 5), (fx + 4, y - 11), (fx + 9, y - 6)], dark)
        c.dot(fx + 12, y - 1, "#e8d8a0", 2, 1)
        c.line((fx + 15, y + 5.5), (fx + 17.5, y + 0.5), "#f0e8d0")
        c.line((fx + 16, y + 5.5), (fx + 18.5, y + 0.5), "#d8ceb0")
        leg(fx + 1, 0.0, coat)
        leg(bx - 1, 2.8, coat)
        row.append(c.image())
    sheet([row], "boar.png")


def roll_frame(look, k):
    c = Canvas(72, 72, 36, 69)
    a = k * math.pi / 2
    o = (0, -13)

    def at(x, y):
        return (o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a))
    if look.coat:  # 몸을 감으며 따라오는 자락
        c.poly([at(-7, -7), at(-3, 8), at(-8, 10), at(-11, 4), at(-11, -3)], TAIL, 0.4)
    c.limb(at(-6, -2), at(3, -8), 6, 5.6, look.jacket)
    c.limb(at(-5, 3), at(6, 6), 4, 3.4, look.pants)
    c.limb(at(6, 6), at(0, 10), 3, 2.4, look.pants)
    c.limb(at(0, 10), at(5, 11), 2.1, 1.8, BOOTS)
    c.limb(at(7, -4), at(8, -3), 4.3, 4.0, RUBBER if look.coat else SKIN)
    c.limb(at(7.5, -7), at(10, -4), 3.2, 2.6, Mat(look.cap), False)
    if look.coat:
        c.dot(*at(10, -1), EYE, 2, 2)
    c.limb(at(2, -6), at(8, 4), 2.4, 2.0, look.sleeve)
    return c.image()


# --- 좀비 -------------------------------------------------------------

WALK = 24  # 한 걸음새의 칸 수
WIND, HIT_N = 7, 7  # 때리기 전에 벼르는 칸, 때린 뒤의 칸
HURT_N, IDLE_N = 5, 16


def mix(a, b, k):
    """두 자세의 중간. 자세는 숫자와 묶음이 겹쳐 있는 튜플이다"""
    if a is None or b is None:
        return b if k > 0.5 else a
    if isinstance(a, (tuple, list)):
        return tuple(mix(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


def keyed(keys, n):
    """몇 개의 자세 사이를 고르게 n칸으로 잇는다"""
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(keys) - 1)
        j = min(int(t), len(keys) - 2)
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


def gait(s, g, q):
    """걸음새 g의 한 순간(q: 0~1). 0 보통, 1 한쪽 다리를 끎, 2 비틀거림, 3 팔을 늘어뜨리고 고개가 꺾임"""
    ph = q * math.tau
    lean, stride, lift, knee = s.get("lean", 0.2), s.get("stride", 0.36), s.get("lift", 0.45), s.get("knee", 0.16)
    legs = [list(l) for l in walk(q * 8, stride * (0.8 if g == 2 else 1.0), lift, knee)]
    arms = [[s.get("arm", 1.15) + 0.1 * math.sin(ph), s.get("fore", 1.5) + 0.12 * math.cos(ph)],
            [s.get("arm2", 0.75) + 0.12 * math.cos(ph), s.get("fore2", 1.25) + 0.15 * math.sin(ph)]]
    head = s.get("head_lean", 0.25) + 0.05 * math.sin(ph)
    lean += 0.03 * math.sin(ph * 2)
    fast = s.get("fast", False)
    if g == 1:
        legs[1] = [math.sin(ph + math.pi) * stride * 0.6 - 0.06, 0.06 + (0.5 * max(0, -math.cos(ph)) if fast else 0.0)]
        dip = max(0.0, math.sin(ph + 0.6))
        lean += 0.13 * dip
        head -= 0.08 * dip
        arms[1] = [0.1 - 0.15 * math.sin(ph), 0.35]
    elif g == 2:
        lean += 0.15 * math.sin(ph)
        head -= 0.22 * math.sin(ph + 0.5)
        if fast:
            arms = [[2.0 + 0.7 * math.sin(ph), 2.5 + 0.6 * math.cos(ph)], [1.7 - 0.7 * math.sin(ph), 2.2 - 0.6 * math.cos(ph)]]
        else:
            arms[0] = [arms[0][0] + 0.3 * math.sin(ph + 0.8), arms[0][1] + 0.35 * math.sin(ph)]
            arms[1] = [arms[1][0] - 0.4 * math.sin(ph + 0.8), arms[1][1] - 0.3 * math.sin(ph)]
    elif g == 3:
        lean += 0.08
        head += 0.42
        if fast:
            arms = [[-0.9 + 0.12 * math.sin(ph), -0.55], [-1.15 - 0.12 * math.sin(ph), -0.8]]
        else:
            arms = [[0.05 + 0.16 * math.sin(ph - 0.5), 0.0 + 0.22 * math.sin(ph - 0.9)], [-0.1 - 0.16 * math.sin(ph - 0.5), -0.1 - 0.2 * math.sin(ph - 0.9)]]
    return (legs, arms, lean, head, 0.95)


def tread(s, g):
    """걸음새 한 바퀴에 땅을 딛은 발이 뒤로 가는 거리. 이만큼 나아가야 발이 안 미끄러진다"""
    far, last = 0.0, None
    for i in range(97):
        legs, _, lean, head, _ = gait(s, g, i / 96)
        m = Man(None, s.get("plan", plan()), legs, lean, head)
        down = 0 if m.legs[0][1][1] > m.legs[1][1][1] else 1
        if last:
            far += max(0.0, last[down] - m.legs[down][1][0])
        last = [m.legs[0][1][0], m.legs[1][1][0]]
    return round(far, 1)


def attacks(s):
    """[준비, 때림] 자세들: 할퀴기, 붙잡기, 물기"""
    lean, head = s.get("lean", 0.2), s.get("head_lean", 0.25)
    if s.get("sky"):
        return [(([(0.35, 0.3), (-0.4, 0.15)], [(-0.5, -0.2), (-0.8, -0.5)], -0.12, -0.45, 1.15),
                 ([(0.45, 0.6), (-0.35, 0.3)], [(-0.9, -0.7), (-1.2, -0.9)], 0.05, -0.3, -0.05))]
    return [
        (([(0.35, 0.3), (-0.4, 0.15)], [(2.6, 3.0), (1.3, 1.7)], lean - 0.25, -0.15, 1.15),
         ([(0.6, 0.5), (-0.5, 0.2)], [(1.25, 1.35), (0.3, 0.7)], lean + 0.24, 0.3, -0.05)),
        (([(0.25, 0.3), (-0.45, 0.2)], [(1.9, 1.0), (1.7, 0.8)], lean - 0.2, 0.05, 1.15),
         ([(0.65, 0.55), (-0.55, 0.2)], [(1.45, 1.6), (1.25, 1.45)], lean + 0.3, 0.15, -0.05)),
        (([(0.3, 0.35), (-0.35, 0.2)], [(0.9, 1.8), (0.6, 1.6)], lean - 0.18, -0.5, 1.15),
         ([(0.75, 0.7), (-0.6, 0.25)], [(1.1, 1.9), (0.9, 1.8)], lean + 0.42, 0.42, -0.05))]


def swollen(p, k):
    return {key: tuple(x * k for x in v) if isinstance(v, tuple) else v * k for key, v in p.items()}


def swift(t):
    """처음이 빠르고 끝이 느린 움직임"""
    return 1.0 - (1.0 - t) ** 2


def blow(stand, a, b):
    """벼르고 때리는 한 동작: 천천히 젖혔다가 한순간에 내지르고, 버티다 돌아온다. [자세, 옛 칸 번호]"""
    out = []
    for i in range(WIND):
        t = i / (WIND - 1)
        p = mix(stand, a, 0.25 + 0.75 * swift(min(1.0, t / 0.72)))
        out.append((mix(p, b, 0.16 * max(0.0, t - 0.72) / 0.28), 8 if t > 0.3 else 0))
    for i, t in enumerate((0.62, 1.0, 1.06, 0.98, 0.78, 0.5, 0.24)):
        out.append((mix(a, b, t) if i < 3 else mix(stand, b, t), 9 if i < 5 else 0))
    return out


def upright(s, path, gaits):
    """선 자세를 전부 늘어놓는다: [자세, 몸이 부푼 정도, 덧그림용 옛 칸 번호]"""
    out, sets = [], {"walk": WALK, "gaits": gaits, "cycles": [tread(s, g) for g in range(gaits)], "wind": WIND, "hit": HIT_N}
    for g in range(gaits):
        out += [(gait(s, g, i / WALK), 0.0, i * 8 // WALK) for i in range(WALK)]
    lean, head = s.get("lean", 0.2), s.get("head_lean", 0.25)
    arms = [(s.get("arm", 1.15), s.get("fore", 1.5)), (s.get("arm2", 0.75), s.get("fore2", 1.25))]
    stand = ([(0.2, 0.25), (-0.25, 0.12)], arms, lean, head, 0.95)
    sets["attack"] = len(out)
    if s.get("swell"):  # 터지는 놈은 때리지 않고 부푼다
        wide = ([(0.32, 0.2), (-0.4, 0.1)], [(1.5, 1.0), (1.3, 0.8)], -0.16, -0.55, 0.95)
        n = 24
        sets["kinds"], sets["swell"] = 1, n
        out += [(mix(stand, wide, i / (n - 1)), i / (n - 1), 0) for i in range(n)]
    else:
        all_ = attacks(s)
        sets["kinds"] = len(all_)
        for a, b in all_:
            out += [(p, 0.0, i) for p, i in blow(stand, a, b)]
    if gaits > 1:
        sets["hurt"], sets["hurts"] = len(out), HURT_N
        back = ([(0.3, 0.2), (-0.45, 0.25)], [(0.7, 1.3), (0.4, 1.0)], lean - 0.22, head - 0.75, 1.1)
        curl = ([(0.35, 0.3), (-0.5, 0.45)], [(1.5, 1.7), (1.3, 1.6)], lean - 0.34, head + 0.35, 1.0)
        for p in (back, curl):
            out += [(mix(stand, p, t), 0.0, 0) for t in (0.75, 1.0, 0.82, 0.55, 0.27)]
        sets["idle"], sets["idles"] = len(out), IDLE_N
        for i in range(IDLE_N):
            q = math.sin(i / IDLE_N * math.tau)
            w = math.cos(i / IDLE_N * math.tau)
            out.append((([(0.2, 0.25 + 0.05 * q), (-0.25, 0.12 + 0.05 * q)], [(arms[0][0] + 0.1 * w, arms[0][1] + 0.12 * q), (arms[1][0] - 0.1 * w, arms[1][1] + 0.1 * q)],
                         lean + 0.04 * q, head - 0.07 * w, 0.95), 0.0, 0))
    if s.get("slam"):  # 두 팔을 머리 위로 들었다가 땅을 내려친다. 무릎 꿇는 자세도 있다
        up = ([(0.3, 0.3), (-0.45, 0.2)], [(2.75, 3.25), (2.95, 3.4)], lean - 0.42, -0.45, 1.1)
        down = ([(0.75, 0.95), (-0.55, 0.6)], [(0.72, 0.5), (0.5, 0.3)], lean + 0.62, 0.1, -0.05)
        sets["slam"], sets["raise"], sets["smash"] = len(out), 16, 12
        out += [(mix(stand, up, swift(i / 15)), 0.0, 8) for i in range(16)]
        for i, t in enumerate((0.35, 0.8, 1.0, 1.04, 1.0, 0.98, 0.96, 0.86, 0.7, 0.5, 0.3, 0.12)):
            out.append((mix(up, down, t) if i < 4 else mix(stand, down, t), 0.0, 9 if i < 7 else 0))
        knee = ([(1.25, 1.35), (-0.15, 1.55)], [(0.5, 0.35), (0.25, 0.1)], lean + 0.3, 0.5, 0.0)
        sets["kneel"], sets["kneels"] = len(out), 10
        out += [(mix(stand, knee, (i / 9) ** 1.6), 0.0, 0) for i in range(10)]
    sets["lie"] = len(out)
    out.append((([(0.12, 0.2), (-0.2, 0.05)], [(0.5, 0.2), (-0.35, -0.6)], 0.0, 0.1, 0.0), 0.0, 10))
    SETS[path[:-4]] = sets
    return out


_JOBS = []


def _job(i):
    f, args = _JOBS[i]
    return f(*args)


def many(jobs):
    """그림 여러 장을 코어마다 나눠 그린다"""
    _JOBS[:] = jobs
    with multiprocessing.get_context("fork").Pool(os.cpu_count()) as pool:
        return pool.map(_job, range(len(jobs)), 8)


def zombie_rows(variants, path, size=(72, 72), origin=(36, 69), low=False, gaits=1, losses=(), **style):
    """losses: 팔을 잃거나 가드를 올린 그림. [이름 뒤에 붙는 글자, 바뀌는 것].
    팔이 하나도 없는 몸(_a0)을 밑에 깔고 나머지는 거기에 겹칠 팔만 담는다"""
    name = path[:-4]
    looks = [{**style, **v} for v in variants]
    keep = name in ("walker", "armor")
    jobs, todo = [], []

    def ask(key, f, args):
        todo.append(key)
        jobs.append((f, args))
    for r, s in enumerate(looks):
        poses = upright(s, path, gaits)
        sets = SETS[name]
        for key, more in [("", {})] + list(losses):
            t = {**s, **more}
            for i, f in enumerate(poses):
                # 가드 자세는 걷거나 서 있을 때만 쓴다
                if not more.get("guard") or i < sets["attack"] or sets["idle"] <= i < sets["idle"] + IDLE_N:
                    ask((key, r, i), zombie_frame, (t, f, size, origin))
            if low and "guard" not in more:
                for i, f in enumerate(low_poses(s, name + "_low")):
                    ask(("_low" + key, r, i), low_frame, (t, *f))
    made = dict(zip(todo, many(jobs)))
    blank = Image.new("RGBA", (size[0] * K, size[1] * K))
    groups = {}
    for key in dict.fromkeys(k[0] for k in todo):
        n = len(low_poses(looks[0], name + "_low")) if key.startswith("_low") else len(poses)
        rows = [[made.get((key, r, i), (blank, None, (0, 0, 0))) for i in range(n)] for r in range(len(looks))]
        groups[key] = [[c[0] for c in row] for row in rows]
        if key in ("", "_low"):
            HIT[name + key] = [[c[1] for c in row if c[1]] for row in rows]
        if keep and not key.startswith("_low"):
            HANDS[name + key] = [[c[2] for c in row] for row in rows]
    for part in ("", "_low"):
        mine = {k: v for k, v in groups.items() if k.startswith("_low") == (part == "_low")}
        if not mine:
            continue
        base = mine.get(part + "_a0")
        out = {}
        for key, rows in mine.items():
            if base and key != part + "_a0":
                rows = [[over(im, b) if im is not blank else im for im, b in zip(row, under)] for row, under in zip(rows, base)]
                out[name + key] = (rows, name + part + "_a0")
            else:
                out[name + key] = (rows, "")
        pack(out, name + part + ".png")


def stump(m, off, sleeve):
    """팔이 떨어져 나간 어깨. 찢긴 소매 끝에 살과 뼈가 보인다"""
    s = (m.shoulder[0] + off, m.shoulder[1] + 1.0)
    r = m.p["rarm"][0]
    a, b = polar(s, 0.35, 2.4), polar(s, 0.35, 3.6)
    m.c.limb(s, a, r, r * 0.95, sleeve)
    m.c.limb(a, b, r * 0.85, r * 0.6, Mat("#8a1a22"), False)
    m.c.dot(b[0], b[1], "#d8ccb0")
    m.grip = (s, 0.0)


def fallen_arms(variants):
    """떨어져 나간 팔. 옷차림마다 한 줄, 15도마다 한 칸. 어깨 쪽이 뒤"""
    rows = []
    for s in variants:
        p = s.get("plan", plan())
        seed = s["seed"]
        skin = Mat(s["skin"], rotten(0.24), seed=seed)
        sleeve = Mat(s.get("sleeve", s["shirt"]), torn(skin.ramp, 0.25), seed=seed + 2)
        up = skin if s.get("bare_arm") else sleeve
        row = []
        for i in range(24):
            c = Canvas(40, 40, 20, 20)
            c.turn(math.radians(i * 15 - 180), (0.0, 0.0))
            a, e, w = (-p["uarm"], 1.5), (0.0, -1.0), (p["farm"] * 0.95, 1.5)
            c.limb(a, e, *p["rarm"], up)
            c.limb(e, w, *p["rfarm"], skin)
            tip = (w[0] + p["hand"], w[1] + 0.8)
            c.limb(w, tip, p["hand"], p["hand"] * 0.85, skin)
            for k in (-1.4, 0.0, 1.4):
                c.line(tip, (tip[0] + p["hand"] * 1.7, tip[1] + k), tuple(skin.ramp[1]))
            c.limb(a, (a[0] - 1.0, a[1]), p["rarm"][0] * 0.95, p["rarm"][0] * 0.6, Mat("#8a1a22"), False)
            c.dot(a[0] - 2.0, a[1], "#d8ccb0")
            row.append(c.image())
        rows.append(row)
    sheet(rows, "arms.png")


def zombie_draw(c, m, s, arms, i, look=None):
    """look을 주면 누운 자세: 머리만 그 각도로 돌려 앞을 보게 한다"""
    p = m.p
    seed = s.get("seed", 1)
    skin = Mat(s["skin"], rotten(s.get("rot", 0.24)), seed=seed)
    shirt = Mat(s["shirt"], layers(s.get("shirt_detail", folds(5)), torn(skin.ramp, s.get("torn", 0.22))), seed=seed + 1)
    sleeve = Mat(s.get("sleeve", s["shirt"]), torn(skin.ramp, 0.25), seed=seed + 2)
    pants = Mat(s["pants"], layers(folds(5), torn(skin.ramp, s.get("torn_leg", 0.16))), seed=seed + 3)
    boot = Mat(s.get("boot", "#2a2426"), seed=seed + 4)
    bare = s.get("bare_arm", False)
    fore = skin if bare or s.get("short", True) else sleeve
    lost = s.get("lost", 0)
    if s.get("guard"):  # 두 팔뚝을 얼굴 앞에 세워 막는다
        k = 0.05 * math.sin(i / 8 * math.tau)
        arms = [(1.05 + k, 2.8 - k), (1.45 - k, 3.15 + k)]
    if lost < 2:
        m.arm(*arms[1], skin if bare else sleeve, skin, fore, 0.8, claw=True)
    else:
        stump(m, 0.8, skin if bare else sleeve)
    m.leg(1, pants, boot)
    if s.get("before_body"):
        s["before_body"](m, seed)
    m.leg(0, pants, boot)
    m.body(shirt, pants)
    if s.get("on_body"):
        s["on_body"](m, seed, i)
    flat = c.turned
    if look is not None:
        c.limb(m.neck, m.skull, p["head"][0] * 0.5, p["head"][0] * 0.5, skin)
        c.turn(look, m.skull)
    m.head(skin, s.get("hair"))
    if s.get("face", True):
        undead_face(c, *m.skull, *p["head"], eye=s.get("eye", "#ffe06a"), jaw=s.get("jaw", True))
    if s.get("on_head"):
        s["on_head"](m, seed, i)
    c.turned = flat
    if lost < 1:
        m.arm(*arms[0], skin if bare else sleeve, skin, fore, -0.6, claw=True)
    else:
        stump(m, -0.6, skin if bare else sleeve)
    if s.get("on_top"):
        s["on_top"](m, seed, i)


def zombie_frame(s, f, size, origin):
    c = Canvas(size[0], size[1], origin[0], origin[1])
    (legs, arms, lean, head_lean, up), swell, i = f
    m = Man(c, swollen(s.get("plan", plan()), 1.0 + 0.2 * swell), legs, lean, head_lean)
    m.swell = swell
    zombie_draw(c, m, s, arms, i, -1.25 if s.get("sky") and i in (8, 9) else None)
    (x, y), b = m.grip
    return c.image(), m.hit(s.get("wide", 0.0) + 5.0 * swell, s.get("front", 0.0) * (1.0 + swell)), (round(x, 1), round(y, 1), round(math.pi / 2 - b - up, 2))


LOW_SIZE, LOW_FOOT = (136, 84), (68, 80)
FALL_N, BACK_N = 12, 14  # 넘어지는 칸 수, 쓰러져 죽는 칸 수


def low_poses(s, name):
    """넘어지고, 기고, 쓰러져 죽는 자세들. 선 자세를 통째로 돌리고 머리만 앞을 보게 한다"""
    trail = [(-0.05, 0.12), (0.12, 0.3)]
    sky = s.get("sky")

    def crawl(q):  # 두 팔을 번갈아 뻗어 몸을 끈다. 다친 다리는 끌려온다
        ph = q * math.tau
        k = math.sin(ph)

        def reach(q):
            f = (math.sin(q) + 1) / 2
            up = max(0.0, math.cos(q))  # 앞으로 뻗는 동안 손을 든다
            return (0.3 + 2.1 * f, 2.6 + 0.3 * f + 0.8 * up)
        return (1.47 - 0.04 * math.cos(ph * 2), [(-0.04 + 0.05 * k, 0.1), (0.22 - 0.16 * k, 0.5 - 0.3 * k)],
                [reach(ph), reach(ph + math.pi)], 0.12 + 0.07 * math.sin(ph * 2), -10)
    ready = (1.22, trail, [(2.9, 3.5), (1.3, 1.9)], -1.1 if sky else -0.1, -10)
    grab = (1.38, trail, [(2.35, 2.25), (2.0, 2.2)], -1.1 if sky else 0.1, -7)
    dead = (1.56, trail, [(2.5, 2.9), (0.5, 0.2)], 1.45, -10)
    # 무릎이 꺾이고, 손을 뻗으며 앞으로 엎어진다
    fall = keyed([(0.22, [(0.75, 1.25), (-0.1, 0.75)], [(1.3, 1.7), (0.9, 1.5)], 0.3, 0),
                  (0.62, [(0.95, 2.0), (0.35, 1.6)], [(1.7, 1.9), (1.4, 1.8)], 0.55, -2),
                  (1.12, [(0.4, 1.0), (0.1, 0.75)], [(1.75, 2.0), (1.5, 1.9)], 0.85, -6),
                  (1.55, trail, [(2.3, 2.6), (2.0, 2.5)], 1.05, -10)], FALL_N)
    # 뒤로 젖혀져 등으로 떨어지고, 다리가 들렸다가 내려앉는다
    back = keyed([(-0.12, [(0.35, 0.3), (-0.45, 0.3)], [(1.0, 1.6), (0.7, 1.3)], -0.45, 0),
                  (-0.5, [(0.55, 0.6), (-0.2, 0.5)], [(1.9, 2.3), (1.6, 2.1)], -0.8, 0),
                  (-1.0, [(0.85, 0.9), (0.35, 0.8)], [(2.4, 2.8), (2.0, 2.6)], -1.2, 3),
                  (-1.5, [(0.95, 0.7), (0.6, 0.9)], [(2.6, 2.4), (2.3, 2.0)], -1.35, 6),
                  (-1.6, [(0.5, 0.75), (0.2, 0.6)], [(2.7, 2.9), (0.9, 0.3)], -1.7, 7),
                  (-1.56, [(0.16, 0.5), (-0.06, 0.1)], [(2.75, 3.2), (0.45, 0.1)], -1.62, 7)], BACK_N)
    # 힘이 빠져 무릎을 꿇었다가 앞으로 고꾸라진다
    fold = keyed([(0.05, [(0.5, 1.0), (0.1, 0.8)], [(0.7, 0.9), (0.4, 0.6)], 0.4, 0),
                  (0.12, [(0.75, 2.1), (0.3, 1.9)], [(0.2, 0.3), (0.0, 0.1)], 0.7, 0),
                  (0.1, [(0.35, 1.95), (0.1, 1.75)], [(0.05, 0.1), (-0.1, -0.05)], 0.9, 0),
                  (0.45, [(0.2, 1.75), (0.0, 1.6)], [(0.1, 0.3), (-0.1, 0.1)], 1.0, -3),
                  (1.15, [(0.1, 0.9), (0.0, 0.8)], [(0.5, 0.9), (0.2, 0.5)], 1.3, -8),
                  (1.57, [(0.05, 0.2), (0.16, 0.4)], [(0.35, 0.2), (0.15, 0.4)], 1.5, -10)], BACK_N)
    sets, out = {"walk": WALK, "gaits": 1, "kinds": 1, "cycles": [26.0], "wind": WIND, "hit": HIT_N, "falls": FALL_N, "backs": BACK_N}, []
    swing = blow(crawl(0.0), ready, grab)
    for key, list_ in (("fall", fall), ("crawl", [crawl(i / WALK) for i in range(WALK)]), ("attack", [p for p, _ in swing]),
                       ("dead", [dead]), ("back", back), ("fold", fold)):
        sets[key] = len(out)
        out += [(f, key in ("back", "fold"), 0 if key != "attack" else swing[i][1], key != "fall" or i > FALL_N * 0.55) for i, f in enumerate(list_)]
    sets["lie"] = sets["dead"]
    SETS[name] = sets
    return out


def low_frame(s, f, dying, old, flat):
    turn, legs, arms, look, hx = f
    c = Canvas(*LOW_SIZE, *LOW_FOOT)
    m = Man(c, s.get("plan", plan()), legs, 0.0, -0.12)
    c.turned = (math.cos(turn), math.sin(turn), m.hip[0], m.hip[1], float(hx), -30.0)
    m.swell = 0.0
    zombie_draw(c, m, s, arms, old, look)
    im = c.image()
    # 가장 낮은 곳을 바닥에 붙인다
    drop = LOW_FOOT[1] * K + 1 - im.getbbox()[3]
    out = Image.new("RGBA", im.size)
    out.paste(im, (0, drop))
    drop /= K
    if dying:
        return out, None, None
    p = m.p

    def around(pts, r):
        q = [c.at(v) for v in pts]
        return box(min(v[0] for v in q) - r, min(min(v[1] for v in q) - r + drop, -2), max(v[0] for v in q) + r, min(0, max(v[1] for v in q) + r + drop))
    head = around([m.skull], p["head"][1] * 1.05)
    body = around([m.shoulder, m.hip], p["chest"] * 0.95 + s.get("front", 0.0) * 0.6)
    leg = around([m.hip] + [q for l in m.legs for q in l[:2]], p["rshin"][0])
    if flat:  # 서로 겹치지 않게 앞에서부터 머리, 몸통, 다리로 나눈다
        cut = head[0]
        body = (body[0], body[1], round(cut - body[0], 1), body[3])
        leg = (leg[0], leg[1], round(body[0] - leg[0], 1), leg[3])
    return out, [head, body, leg], None


def ribs(m, seed, i, k=1.0):
    """뜯겨 나간 옆구리로 갈비뼈가 보인다"""
    x, y = (m.shoulder[0] + m.hip[0]) / 2 + 1, (m.shoulder[1] + m.hip[1]) / 2
    m.c.limb((x, y - 2.5 * k), (x - 0.5, y + 2.5 * k), 3.2 * k, 2.8 * k, Mat("#6a1a20", stains(0.4, ramp("#2c080c"), 1.6), seed=seed))
    for j in range(4):
        yy = y - 3.1 * k + j * 1.75 * k
        m.c.line((x - 2.2 * k, yy + 0.8), (x + 0.4 * k, yy), "#cfc3a2", 0.9 * k)
        m.c.line((x + 0.4 * k, yy), (x + 2.3 * k, yy + 0.5), "#b8a988", 0.8 * k)
        m.c.line((x - 1.8 * k, yy + 1.4), (x + 2.0 * k, yy + 0.9), "#3a0c12", 0.5)


def tie(m, seed, i):
    a, b = m.neck, m.hip
    for k in range(4):  # 셔츠 단추와 가슴 주머니
        m.c.dot(a[0] + 3.8 - k * 0.5, a[1] + 5 + k * 3, "#6a685c", 0.5, 0.5)
    m.c.line((a[0] - 1.4, a[1] + 6), (a[0] + 1.4, a[1] + 6.2), "#77756a", 0.5)
    x = a[0] + 3.2
    m.c.line((x, a[1] + 3), (x - 1.5, (a[1] + b[1]) / 2 + 2), "#7a2430", 2)
    m.c.line((a[0] + 1, a[1] + 2.5), (a[0] + 4, a[1] + 2), "#d8d4cc")


def vest(m, seed, i):
    v = Mat("#c06a28", layers(band(0.45, 0.6, ramp("#d8d6a8")), stains(0.3)), seed=seed)
    m.c.limb((m.shoulder[0] + 0.5, m.shoulder[1] + 2.5), (m.hip[0], m.hip[1] - 4), 6.3, 5.2, v)


def helmet(col):
    mt = Mat(col, stains(0.15))

    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.limb((x - rx * 0.35, y - ry * 0.6), (x + rx * 0.4, y - ry * 0.62), rx * 0.95, rx * 0.85, mt)
        m.c.line((x - rx * 0.5, y - ry * 0.15), (x + rx * 1.5, y - ry * 0.18), tuple(mt.ramp[1]))
    return f


def skirt(col):
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 4.5, y - 3), (x + 4.5, y - 3), (max(k[0][0], k[1][0]) + 4, y + 11), (min(k[0][0], k[1][0]) - 4, y + 12)], mt)
    return f


def gown_top(m, seed, i):
    x, y = m.hip
    k = m.legs[0][0], m.legs[1][0]
    mt = Mat("#8fa6a2", layers(folds(3), stains(0.35)), seed=seed)
    m.c.poly([(x - 5, y - 4), (x + 5, y - 4), (max(k[0][0], k[1][0]) + 3.5, y + 13), (min(k[0][0], k[1][0]) - 3.5, y + 11)], mt)


def belly(m, seed, i):
    k = 1.0 + 0.62 * m.swell
    x, y = m.hip[0] + 3.0 + 3.0 * m.swell, m.hip[1] - 9 - 2.0 * m.swell
    hot = ramp("#b83c22")

    def boils(u, v, n, s):
        b = blotch(u + 3, v + 20, 3.6, s + 2)
        return [(blotch(u, v, 5, s) > 0.6, None, -0.8), (b > 0.66 - 0.22 * m.swell, hot, 1.2), (b > 0.8 - 0.22 * m.swell, ramp("#e86038"), 1.5)]
    m.c.limb((x - 1, y - 2), (x, y + 3), 9.6 * k, 10.4 * k, Mat("#6e4a40", boils, spread=0.5, seed=seed))


def torn_open(cloth, extra=None):
    """배가 부풀어 옷이 터진 모습. 가슴과 옆구리에 옷이 남는다"""
    mt = Mat(cloth, layers(folds(3), stains(0.3)))

    def f(m, seed, i):
        s, h, t = m.shoulder, m.hip, m.swell
        x, y = h[0] + 3.0 + 3.0 * t, h[1] - 9 - 2.0 * t
        r = 10 + 6 * t
        belly(m, seed, i)
        m.c.poly([(s[0] - 5.5, s[1] - 2), (s[0] + 5.5, s[1] - 1), (x + r * 0.72, y - r * 0.62), (x + r * 0.2, y - r * 0.5), (x - r * 0.35, y - r * 0.72), (x - r * 0.62, y + 2), (h[0] - 6, h[1])], mt)
        m.c.poly([(h[0] - 6.5, h[1] - 3), (x - r * 0.2, y + r * 0.72), (x + r * 0.55, y + r * 0.78), (h[0] + 6, h[1] + 3), (h[0] - 6, h[1] + 3)], mt)
        if extra:
            extra(m, x, y, r)
    return f


def loose_tie(m, x, y, r):
    s = m.shoulder
    m.c.line((s[0] + 4, s[1] - 1), (x + r * 0.55, y - r * 0.5), "#8a2028", 2)
    m.c.line((x + r * 0.55, y - r * 0.5), (x + r * 0.86, y + r * 0.1), "#8a2028", 2)


def straps(m, x, y, r):
    s = m.shoulder
    m.c.line((s[0] - 2, s[1] - 2), (x - r * 0.3, y + r * 0.6), "#d0a030", 2)
    m.c.dot(x - r * 0.3, y + r * 0.6, "#e8e0c0", 2, 2)


def gown_tail(col, long=12):
    """뒤로 늘어진 가운이나 외투 자락"""
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 5.5, y - 5), (x + 4, y - 4), (max(k[0][0], k[1][0]) + 1, y + long - 1), (min(k[0][0], k[1][0]) - 5, y + long + 1)], mt)
    return f


def coat_front(col, inner):
    """앞이 벌어진 가운: 안쪽 옷과 드러난 갈비뼈가 보인다"""
    mt = Mat(col, layers(folds(4), stains(0.32)))

    def f(m, seed, i):
        sac(m, seed, i)
        s, h = m.shoulder, m.hip
        m.c.poly([(s[0] - 5, s[1]), (s[0] + 0.5, s[1] + 1), (h[0] + 0.5, h[1] + 1), (h[0] - 5.5, h[1] + 1)], mt)
        if inner:
            m.c.line((s[0] + 1, s[1] + 2), (h[0] + 1, h[1]), inner)
    return f


def beard(hat):
    mt, wool = Mat("#6a6058", folds(1.5, -0.8)), Mat(hat, folds(2, -0.8), spread=0.7)

    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.limb((x + rx * 0.35, y + ry * 0.55), (x + rx * 0.5, y + ry * 1.25), rx * 0.55, rx * 0.35, mt)
        m.c.limb((x - rx * 0.4, y - ry * 0.55), (x + rx * 0.35, y - ry * 0.65), rx * 0.95, rx * 0.8, wool)
    return f


def bare_back(m, seed):
    """중갑은 앞만 막혀 있다. 등은 옷이 찢겨 맨살이 드러났다"""
    s, h = m.shoulder, m.hip
    m.c.limb((s[0] - 3.6, s[1] + 3), (h[0] - 2.6, h[1] - 6), 2.9, 2.3, Mat("#8a4a48", rotten(0.4), seed=seed + 5))


def riot_vest(m, seed, i):
    """감염된 진압 경찰"""
    c, s, h = m.c, m.shoulder, m.hip
    bare_back(m, seed)
    v = Mat("#3a4256", layers(band(0.30, 0.34, None, -2), band(0.62, 0.66, None, -2), stains(0.12)), spread=0.95, seed=seed)
    c.limb((s[0] + 2.4, s[1] + 2.6), (h[0] + 2.0, h[1] - 3.5), 6.0, 5.2, v)
    c.dot(s[0] + 1, s[1] + 5, "#dfe4ec", 6, 2)
    for k in range(3):
        c.dot(h[0] - 0.5 + k * 3, h[1] - 6.5, "#1b1f2b", 2, 3)
    c.limb((h[0] - 4, h[1] - 0.6), (h[0] + 4.4, h[1] - 0.6), 1.5, 1.5, Mat("#1b1f2b"))
    c.limb((s[0] - 1.6, s[1] - 0.6), (s[0] + 0.6, s[1] + 2.6), 4.3, 3.8, Mat("#434c62", band(0.6, 1.0, None, -1), spread=0.95, seed=seed))


def fire_coat(m, seed, i):
    """감염된 소방관. 두꺼운 방화복에 노란 반사띠"""
    c, s, h = m.c, m.shoulder, m.hip
    bare_back(m, seed)
    stripe = layers(band(0.36, 0.52, ramp("#e8d858")), band(0.82, 0.98, ramp("#e8d858")), stains(0.12))
    c.limb((s[0] + 2.2, s[1] + 2.4), (h[0] + 2.2, h[1] + 1.0), 6.1, 5.6, Mat("#b08040", stripe, spread=0.8, seed=seed))
    c.line((s[0] + 5.5, s[1] + 1), (h[0] + 5.5, h[1] + 2), "#4a3018")
    c.limb((s[0] - 1.6, s[1] - 0.4), (s[0] + 0.4, s[1] + 2.8), 4.2, 3.8, Mat("#b08040", band(0.5, 0.9, ramp("#e8d858")), spread=0.8, seed=seed))


def fire_helmet(m, seed, i):
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    red = Mat("#b83428", stains(0.08), spread=0.8, seed=seed)
    c.limb((x + rx * 0.45, y + ry * 0.1), (x + rx * 0.55, y + ry * 0.5), rx * 0.86, rx * 0.74, Mat("#2c2e36", spread=0.9))  # 호흡 마스크
    c.dot(x + rx * 0.5, y - ry * 0.12, "#8fb8c8", 4, 2)
    c.dot(x + rx * 0.8, y - ry * 0.02, "#ff4a38", 1, 1)
    c.limb((x + rx * 1.35, y + ry * 0.55), (x + rx * 1.5, y + ry * 0.65), 1.5, 1.5, Mat("#6a6e78"))
    c.limb((x - rx * 0.3, y - ry * 0.62), (x + rx * 0.3, y - ry * 0.66), rx * 1.12, rx * 1.0, red)
    c.limb((x - rx * 1.7, y - ry * 0.05), (x + rx * 1.5, y - ry * 0.42), 1.0, 0.9, red)
    c.dot(x + rx * 0.5, y - ry * 1.2, "#f0d860", 3, 4)


def army_vest(m, seed, i):
    """감염된 군인. 방탄판에 탄창 주머니"""
    c, s, h = m.c, m.shoulder, m.hip
    bare_back(m, seed)
    c.limb((s[0] + 2.4, s[1] + 2.6), (h[0] + 2.0, h[1] - 3.5), 6.0, 5.2, Mat("#6a6f48", layers(camo, band(0.5, 0.54, None, -2)), spread=0.85, seed=seed))
    for k in range(3):
        c.poly([(h[0] - 2.6 + k * 3.4, h[1] - 9), (h[0] + 0.2 + k * 3.4, h[1] - 9), (h[0] + 0.2 + k * 3.4, h[1] - 3.6), (h[0] - 2.6 + k * 3.4, h[1] - 3.6)], Mat("#4a4e34"), 0.55)
    c.limb((h[0] - 4, h[1] - 0.6), (h[0] + 4.4, h[1] - 0.6), 1.5, 1.5, Mat("#2c2a20"))
    c.limb((s[0] - 1.6, s[1] - 0.6), (s[0] + 0.6, s[1] + 2.6), 4.2, 3.7, Mat("#5c6240", camo, spread=0.85, seed=seed))


def camo(u, v, n, seed):
    return [(blotch(u, v + 20, 3.0, seed + 6) > 0.6, ramp("#3c4430"), 0), (blotch(u + 30, v, 2.6, seed + 7) > 0.68, ramp("#8a8258"), 0)]


def army_helmet(m, seed, i):
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    c.limb((x + rx * 0.2, y + ry * 0.25), (x + rx * 0.3, y + ry * 0.55), rx * 0.95, rx * 0.8, Mat("#3c4034", folds(2, -0.8)))  # 복면
    c.limb((x - rx * 0.3, y - ry * 0.55), (x + rx * 0.3, y - ry * 0.6), rx * 1.18, rx * 1.05, Mat("#6a6f48", camo, spread=0.85, seed=seed))
    c.limb((x - rx * 0.9, y - ry * 0.2), (x - rx * 0.8, y + ry * 0.25), 1.8, 1.6, Mat("#5c6240"))
    c.dot(x + rx * 0.2, y - ry * 0.16, "#14161a", 5, 3)
    c.dot(x + rx * 0.65, y - ry * 0.02, "#ff4a38", 2, 1)
    c.dot(x + rx * 0.15, y - ry * 0.95, "#22241c", 4, 3)


def riot_helmet(m, seed, i):
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    shell = Mat("#2e3444", stains(0.08), spread=1.0, seed=seed)
    c.limb((x - rx * 0.75, y + ry * 0.1), (x - rx * 0.85, y + ry * 0.8), 2.4, 2.0, shell)  # 목 가리개
    c.limb((x - rx * 0.25, y - ry * 0.45), (x + rx * 0.2, y - ry * 0.45), rx * 1.2, rx * 1.1, shell)
    c.dot(x - rx * 0.7, y - ry * 0.15, "#d8dde6", 5, 1)
    # 금이 간 투명한 얼굴 가리개. 안에서 눈이 붉게 비친다
    c.poly([(x + rx * 0.1, y - ry * 0.5), (x + rx * 1.35, y - ry * 0.42), (x + rx * 1.5, y + ry * 0.55), (x + rx * 0.9, y + ry * 1.0), (x + rx * 0.05, y + ry * 0.8)],
           Mat("#6f93a8", spread=0.55), 0.75)
    c.dot(x + rx * 0.45, y - ry * 0.05, "#ff4a38", 2, 1)
    c.line((x + rx * 1.2, y - ry * 0.35), (x + rx * 0.7, y + ry * 0.2), "#e6f4fa")
    c.line((x + rx * 0.7, y + ry * 0.2), (x + rx * 1.2, y + ry * 0.6), "#e6f4fa")
    c.dot(x + rx * 0.2, y + ry * 0.55, "#7c1820", 3, 1)
    c.line((x + rx * 0.0, y - ry * 0.55), (x + rx * 1.4, y - ry * 0.48), "#12141c")


def sac(m, seed, i):
    """드러난 갈비뼈와 부풀어 오른 목 주머니"""
    ribs(m, seed, i)
    k = 1.6 if i == 8 else 1.0
    g = Mat("#9a48c8", lambda u, v, n, s: [(blotch(u, v + 9, 2.4, s) > 0.6, ramp("#e09aff"), 1)], seed=seed)
    m.c.limb((m.neck[0] + 2.5, m.neck[1] - 1), (m.neck[0] + 3.2, m.neck[1] + 1.5), 3.4 * k, 2.8 * k, g)


def drool(m, seed, i):
    x, y = m.skull
    if i in (8, 9):  # 입을 벌리고 하늘을 본다
        m.c.limb((x - 0.5, y - 6), (x + 0.5, y - 9), 1.8, 1.3, Mat("#c070f0", spread=0.5))
        return
    m.c.line((x + 3.6, y + 3), (x + 3.8, y + 7), "#c070f0")


SLIM = plan(0.95, chest=5.0, waist=4.2, rarm=(2.1, 1.7), rfarm=(1.7, 1.4), rthigh=(3.7, 2.5), rshin=(2.3, 1.6))
FAST_SLIM = plan(0.94, chest=4.7, waist=3.9, rarm=(2.0, 1.6), rfarm=(1.6, 1.3), rthigh=(3.5, 2.4), rshin=(2.2, 1.6))


def dress(col):
    """허벅지까지 내려오는 치마"""
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed, i):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 4.4, y - 4), (x + 4.4, y - 4), (max(k[0][0], k[1][0]) + 3.6, y + 9), (min(k[0][0], k[1][0]) - 3.8, y + 8)], mt)
    return f


def hoodie(col):
    mt = Mat(col, layers(folds(3), stains(0.15)))

    def f(m, seed, i):
        x, y = m.skull
        rx, ry = m.p["head"]
        m.c.limb((x - rx * 0.5, y - ry * 0.5), (x - rx * 0.6, y + ry * 0.8), rx * 0.85, rx * 0.8, mt)
        m.c.limb((x - rx * 0.4, y - ry * 0.65), (x + rx * 0.4, y - ry * 0.75), rx * 0.8, rx * 0.5, mt, False)
    return f


def zombies():
    grey = "#7d8a70"
    walkers = [
        dict(seed=11, skin=grey, shirt="#a7a596", pants="#34363f", hair=short_hair("#2b2422"), on_body=tie),
        dict(seed=23, skin="#8a8c78", shirt="#6d4a48", pants="#3b4258", hair=patchy("#3a3028"), on_body=ribs),
        dict(seed=37, skin="#84907c", shirt="#5c6b58", pants="#4a3f36", hair=None, on_body=vest, on_head=helmet("#c8a03a")),
        dict(seed=41, skin="#93907e", shirt="#6b5876", pants="#93907e", hair=long_hair("#4a3226"), before_body=skirt("#3c3350")),
        dict(seed=53, skin="#8c9a90", shirt="#8fa6a2", pants="#8c9a90", boot="#8c9a90", hair=patchy("#5a5048"), on_body=gown_top, bare_arm=True),
        dict(seed=211, skin="#96917e", shirt="#a8606a", pants="#3a4a66", hair=long_hair("#a07a44"), plan=SLIM),
        dict(seed=223, skin="#8d9482", shirt="#4d6a6a", pants="#8d9482", hair=ponytail("#2a2024"), plan=SLIM, on_body=dress("#4d6a6a"), bare_arm=True),
        dict(seed=227, skin="#9a9684", shirt="#7a6a4a", pants="#4a4640", hair=short_hair("#b0aca4"), on_body=ribs),
        dict(seed=229, skin="#87907c", shirt="#46527a", pants="#2e3038", hair=None, on_head=hoodie("#46527a")),
        dict(seed=233, skin="#90968a", shirt="#d0ccc4", pants="#c4c4c0", boot="#b0b0ac", hair=bob("#5a2c24"), plan=SLIM, on_body=ribs),
    ]
    zombie_rows(walkers, "walker.png", low=True, gaits=4, losses=[("_g2", dict(guard=True)), ("_g1", dict(guard=True, lost=1)), ("_a1", dict(lost=1)), ("_a0", dict(lost=2))])
    fallen_arms(walkers)
    zombie_rows([
        dict(seed=61, skin="#9a8b72", shirt="#7c3230", pants="#2c2e38", hair=short_hair("#1e1a1c")),
        dict(seed=67, skin="#948f7c", shirt="#3f5668", pants="#55504a", hair=patchy("#4a3a28"), bare_arm=True),
        dict(seed=241, skin="#9c947e", shirt="#a04a78", pants="#26262e", hair=ponytail("#7a4a2a"), plan=FAST_SLIM, bare_arm=True),
        dict(seed=251, skin="#8e9484", shirt="#3a7a70", pants="#5a5e6a", hair=bob("#1e1a20"), plan=FAST_SLIM),
        dict(seed=257, skin="#94907a", shirt="#94907a", pants="#6a3a2c", hair=short_hair("#5a3a20"), bare_arm=True, on_body=ribs),
        dict(seed=263, skin="#948a74", shirt="#2e5a9a", pants="#33343c", hair=None, on_head=helmet("#3a78c0")),
    ], "runner.png", low=True, gaits=4, fast=True, plan=plan(0.97, chest=5.4, waist=4.0), lean=0.5, stride=0.85, lift=1.2, knee=0.35, head_lean=-0.25, arm=-0.3, fore=0.9, arm2=1.3, fore2=1.9)
    zombie_rows([
        dict(seed=71, skin="#93765e", shirt="#5c5044", pants="#3a342e", hair=None, on_body=belly),
        dict(seed=311, skin="#96806a", shirt="#8fb0b4", pants="#8fb0b4", boot="#96806a", hair=patchy("#4a4038"), on_body=torn_open("#8fb0b4")),  # 환자복
        dict(seed=313, skin="#8e7a66", shirt="#2e3442", pants="#2e3442", hair=short_hair("#2a2422"), on_body=torn_open("#363d4e", loose_tie)),  # 정장
        dict(seed=317, skin="#947a60", shirt="#b06a2c", pants="#2f4468", boot="#5a4630", hair=None, on_head=helmet("#c8a03a"), on_body=torn_open("#34507c", straps)),  # 작업복
        dict(seed=331, skin="#987e6c", shirt="#8a3a5a", pants="#987e6c", hair=long_hair("#3a2620"), on_body=torn_open("#8a3a5a"), before_body=skirt("#7a3450")),
    ], "bomber.png", low=True, gaits=4, swell=True, size=(104, 100), origin=(46, 96),
                plan=plan(1.0, rthigh=(4.6, 3.6), rshin=(3.3, 2.4)), lean=-0.05, stride=0.3, wide=1.0, front=6.0, arm=0.6, fore=0.9, arm2=0.3, fore2=0.6)
    zombie_rows([
        dict(seed=83, skin="#8a7f98", shirt="#3c3a4c", pants="#2f3040", hair=None, bare_arm=True, on_body=sac),
        dict(seed=337, skin="#8c8298", shirt="#c8ccca", pants="#3c4454", hair=short_hair("#6a6664"), short=False, on_body=coat_front("#c8ccca", "#5a86a8"), before_body=gown_tail("#b8bcba", 14)),  # 의사 가운
        dict(seed=347, skin="#857a90", shirt="#5a4a38", pants="#3e3a34", hair=None, short=False, on_body=coat_front("#5a4a38", None), before_body=gown_tail("#4c3e30", 11), on_head=beard("#6a3a34")),  # 노숙자
        dict(seed=349, skin="#90869e", shirt="#a84a3c", pants="#3a4c70", hair=long_hair("#6a4a30"), on_body=sac),  # 평상복
        dict(seed=353, skin="#8a8096", shirt="#4c6a58", pants="#6a5e4c", hair=bob("#b8b4ac"), short=False, on_body=coat_front("#4c6a58", "#c0b490")),  # 뜨개옷 노인
    ], "spitter.png", low=True, gaits=4,
                plan=plan(1.04, chest=5.0, waist=3.7, neck=5.0, uarm=11.5, farm=12.0, rarm=(2.0, 1.6), rfarm=(1.7, 1.3)),
                size=(76, 76), origin=(38, 73), lean=0.32, on_top=drool, arm=0.5, fore=0.8, arm2=0.2, fore2=0.5, eye="#f0b0ff", sky=True)
    # 줄 차례는 data.gd 의 ARMOR_KINDS 와 같다
    zombie_rows([
        dict(seed=97, skin="#8a947c", shirt="#39455f", pants="#39455f", boot="#1c1d24", on_body=riot_vest, on_head=riot_helmet),
        dict(seed=101, skin="#94907a", shirt="#a87a3c", pants="#8a6a3a", boot="#1f1c1a", on_body=fire_coat, on_head=fire_helmet),
        dict(seed=103, skin="#8a8c74", shirt="#5c6240", pants="#5c6240", boot="#3a3024", on_body=army_vest, on_head=army_helmet),
    ], "armor.png",
                plan=plan(1.05, rthigh=(3.7, 2.7)), size=(76, 76), origin=(38, 73), lean=0.1, stride=0.3, torn=0.12, torn_leg=0.3, hair=None, face=False,
                arm=0.9, fore=1.35, front=1.5, low=True, gaits=4)


# --- 짐승 -------------------------------------------------------------

def saddle(col):
    """등만 검은 셰퍼드 무늬"""
    return lambda u, v, n, seed: [(v < 0.5 + noise(np.floor(u / 2), 0, seed) * 1.5, ramp(col), 0)]


def patches(col):
    return lambda u, v, n, seed: [(blotch(u + 11, v + 7, 5.0, seed + 4) > 0.55, ramp(col), 0)]


# leg: 다리 길이, body: 몸통 굵기, long: 몸길이, muzzle: 주둥이 [길이, 굵기], ear: 귀 모양, tail: 꼬리 길이
DOGS = [
    dict(seed=5, fur="#8a6440", mark=saddle("#2e2622"), leg=8.5, body=1.0, long=1.0, muzzle=(7.5, 2.5), ear="up", tail=10),  # 셰퍼드
    dict(seed=8, fur="#34323a", mark=None, leg=9.6, body=0.84, long=0.96, muzzle=(8.5, 2.1), ear="sharp", tail=2, chest="#8a5230"),  # 도베르만
    dict(seed=13, fur="#b09a80", mark=patches("#6a4a36"), leg=6.0, body=1.24, long=0.84, muzzle=(4.0, 3.4), ear="flop", tail=3),  # 불도그
    dict(seed=17, fur="#8c929c", mark=patches("#c8ccd0"), leg=8.5, body=1.08, long=1.0, muzzle=(7.0, 2.6), ear="up", tail=11),  # 늑대개
    dict(seed=19, fur="#b8884a", mark=None, leg=8.0, body=1.02, long=1.0, muzzle=(7.0, 2.8), ear="flop", tail=11),  # 리트리버
]


DOG_SETS = {"run": 0, "prowl": 24, "crouch": 48, "leap": 54, "leaps": 12, "skid": 66, "skids": 4, "bite": 70, "wind": 5, "hit": 6, "hurt": 81, "hurts": 5, "tumble": 86, "tumbles": 14, "lie": 99}
DOG_CELLS = 100


def dog_still(front, back, bend=0.35):
    return lambda off, is_front: ((front if is_front else back) + 0.07 * math.sin(off * 3), bend)


def dog_mix(a, b, k):
    """두 자세의 중간"""
    out = {key: mix(a.get(key, 0.0), b.get(key, 0.0), k) for key in ("pitch", "up", "tail", "jaw")}
    out["head"] = mix(a["head"], b["head"], k)
    out["leg"] = lambda off, front: mix(a["leg"](off, front), b["leg"](off, front), k)
    return out


def dog_through(keys, n):
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(keys) - 1)
        j = min(int(t), len(keys) - 2)
        out.append(dog_mix(keys[j], keys[j + 1], t - j))
    return out


def dog_poses():
    """개의 자세: 앞뒤 기울기, 몸 높이, 다리 각도 함수, 머리 [앞, 아래], 입, 뒤집힌 각도"""
    still, out = dog_still, []
    for i in range(WALK):
        ph = i / WALK * math.tau
        out.append(dict(pitch=0.13 * math.sin(ph), up=abs(math.sin(ph)) * 2.4, tail=2 * math.sin(ph), head=(0.8 * math.cos(ph), 0.8 * math.sin(ph + 0.6)),
                        leg=lambda off, front, ph=ph: (math.sin(ph + off) * 0.82, 0.3 + max(0, math.cos(ph + off)) * 0.95)))
    for i in range(WALK):  # 몸을 낮추고 노려보며 걷는다
        ph = i / WALK * math.tau
        out.append(dict(pitch=0.12, up=-3.6 + 0.4 * math.sin(ph * 2), tail=-1, head=(3, 6 + 0.5 * math.sin(ph)),
                        leg=lambda off, front, ph=ph: (math.sin(ph + (off if front else off - 1.2)) * 0.36 + (0.2 if front else 0.0), 0.75 + max(0, math.cos(ph + off)) * 0.5)))
    stand = dict(pitch=0.0, up=0.0, head=(0, 0), leg=still(0.12, -0.1, 0.35))
    low = dict(pitch=0.3, up=-6.0, head=(0, 4), leg=still(0.7, 0.6, 1.35), jaw=1)
    out += dog_through([dict(pitch=0.16, up=-2.5, head=(1, 3), leg=still(0.35, 0.3, 0.8)), dict(pitch=0.26, up=-4.5, head=(1, 4), leg=still(0.55, 0.45, 1.1), jaw=1), low], 6)
    out += dog_through([dict(pitch=-0.42, up=1.5, head=(1, 0), leg=still(1.15, -0.95, 0.5), jaw=1), dict(pitch=-0.12, up=3, head=(3, 2), leg=still(1.2, -1.15, 0.2), jaw=1),
                        dict(pitch=0.12, up=2, head=(2, 2), leg=still(0.95, -0.8, 0.2), jaw=1.2), dict(pitch=0.34, up=0.5, head=(0, 1), leg=still(0.6, -0.4, 0.2))], 12)
    skid = dict(pitch=-0.2, up=-3.6, head=(-2, -1), leg=still(1.0, 0.75, 0.2), tail=4)
    out += dog_through([dog_mix(stand, skid, 0.6), skid, dog_mix(skid, stand, 0.4)], 4)
    ready = dict(pitch=0.1, up=-1.5, head=(3, 1), leg=still(0.3, -0.35, 0.3), jaw=1.6)
    snap = dict(pitch=0.18, up=-2.5, head=(5, 5), leg=still(0.45, -0.5, 0.3))
    back = dict(pitch=-0.05, up=-2.6, head=(-2, -1), leg=still(0.2, -0.1, 0.6), jaw=1.8)
    out += dog_through([dog_mix(stand, back, 0.4), back, ready], 5)
    out += [dog_mix(ready, snap, t) for t in (0.6, 1.0, 1.08, 0.95)] + [dog_mix(snap, stand, t) for t in (0.4, 0.75)]
    hurt = dict(pitch=-0.16, up=-0.5, head=(-4, -3), leg=still(0.5, 0.1, 0.5), jaw=1.3, tail=-3)
    out += [dog_mix(stand, hurt, t) for t in (0.75, 1.0, 0.82, 0.55, 0.27)]
    n = DOG_SETS["tumbles"]
    for i in range(n):
        q = i / (n - 1) * 7
        out.append(dict(pitch=0.0, up=0.0, head=(-1, -1), leg=still(0.5 - 0.06 * q, 0.1 + 0.05 * q, 0.9), jaw=0.6, turn=-math.pi * 0.94 * (q / 7) ** 0.8, tail=-2))
    assert len(out) == DOG_CELLS
    return out


def dog():
    rows = []
    poses = dog_poses()
    SETS["dog"] = {**DOG_SETS, "walk": WALK, "gaits": 2, "cycles": [62.0, 27.0]}
    for b in DOGS:
        row, hits = [], []
        seed, L, T = b["seed"], b["leg"], b["body"]
        for pose in poses:
            c = Canvas(80, 52, 40, 49)
            hop, pitch, jaw = pose["up"], pose["pitch"], pose.get("jaw", 0)
            coat = Mat(b["fur"], layers(rotten(0.2), folds(3, -0.6), *([b["mark"]] if b["mark"] else [])), seed=seed)
            plain = Mat(b["fur"], layers(rotten(0.2), folds(3, -0.6)), seed=seed)
            dark = Mat(b["fur"], spread=0.5, seed=seed)
            dark.ramp = (dark.ramp * 0.72).astype(int)
            fx, bx = 11.0 * b["long"], -12.0 * b["long"]
            fy, by = -L * 2 - 1 - hop + pitch * 11, -L * 2 - hop - pitch * 11

            def leg(x, y, off, front, m):
                a, k = pose["leg"](off, front)
                knee = polar((x, y), a, L)
                foot = polar(knee, a - k if front else a + k * 0.9 - 0.55, L)
                if foot[1] > -1.2 and "turn" not in pose:
                    foot = (foot[0], -1.2)
                c.limb((x, y), knee, (3.4 if not front else 2.8) * T, 1.8 * T, m)
                c.limb(knee, foot, 1.7 * T, 1.1 * T, m)
                c.limb(foot, (foot[0] + 2, foot[1]), 1.2, 1.0, m)
            if "turn" in pose:  # 구르듯 뒤집힌다
                t = pose["turn"]
                c.turned = (math.cos(t), math.sin(t), 0.0, by, 0.0, by)
            leg(fx - 1, fy, 1.2, True, dark)
            leg(bx + 1, by, 4.0, False, dark)
            c.limb((bx - 3, by - 2), (bx - 2 - b["tail"], by - 2 - b["tail"] * 0.3 + pose.get("tail", 0)), 1.6, 0.7, coat)
            mid = (0, (fy + by) / 2)
            c.limb((bx, by - 1), mid, 4.6 * T, 4.2 * T, coat)
            c.limb(mid, (fx, fy - 0.5), 4.8 * T, 6.2 * T, coat)
            if b.get("chest"):
                c.limb((fx + 2, fy + 1), (fx + 3, fy + 3), 2.6, 2.2, Mat(b["chest"]))
            c.limb((1, mid[1] + 0.5), (6, fy + 1), 3.0 * T, 3.2 * T, Mat("#6a1a20"))
            for j in range(4):
                c.line((0.5 + j * 2, fy - 2.5), (0 + j * 2, fy + 3), "#cfc3a2")
            nx, ny = fx + 8 + pose["head"][0], fy - (7 if T < 1.2 else 4) + pose["head"][1]
            far, fat = b["muzzle"]
            c.limb((fx + 1, fy - 2), (nx, ny), 4.4 * T, 3.4 * T, coat)
            c.limb((nx, ny), (nx + 2, ny), 4.0 * T, 3.6 * T, plain)
            c.limb((nx + 2, ny + 0.6), (nx + 1.5 + far, ny + 1.6), fat, fat * 0.65, Mat(b["chest"]) if b.get("chest") else plain)
            c.limb((nx + 2, ny + 4), (nx + far, ny + 5 + 1.8 * jaw), 1.4, 0.9, plain)
            c.line((nx + 3, ny + 3.6), (nx + 1.5 + far, ny + 3.4), "#d8ceb0")
            c.dot(nx + 2 + far, ny + 0.6, "#120e14", 2, 2)
            if b["ear"] == "flop":
                c.limb((nx - 1.5, ny - 2.5), (nx - 2.5, ny + 2.5), 1.6, 1.3, dark)
            else:
                w = 4.5 if b["ear"] == "up" else 3.2
                c.poly([(nx - 2, ny - 2.5), (nx - 2.5, ny - (8 if w > 4 else 9.5)), (nx - 2 + w, ny - 3)], dark)
            c.dot(nx + 2.5, ny - 1.5, "#ff5a3a", 2, 1)
            leg(fx + 1, fy, 0.0, True, plain)
            leg(bx - 1, by, 2.8, False, plain)
            im = c.image()
            if "turn" in pose:
                drop = 50 * K - im.getbbox()[3]
                low = Image.new("RGBA", im.size)
                low.paste(im, (0, drop))
                im = low
            row.append(im)
            hits.append([box(nx - 3 * T, ny - 5, nx + 2.5 + far, ny + 6), box(bx - 4 * T, min(fy, by) - 6 * T, fx + 4 * T, max(fy, by) + 5 * T),
                         box(bx - 5, min(-4.0, max(fy, by) + 5 * T), fx + 5, 0)])
        rows.append(row)
        HIT.setdefault("dog", []).append(hits)
    sheet(rows, "dog.png")


# k: 크기, beak: 부리 [길이, 색], hook: 굽은 부리
BIRDS = [
    dict(seed=4, body="#463a5a", wing="#2f2740", head="#463a5a", k=1.12, beak=(5, "#8a7a5a"), plump=1.0),  # 까마귀
    dict(seed=6, body="#8a90a0", wing="#6a7080", head="#5a7a78", k=0.92, beak=(3, "#b09880"), plump=1.25, bars=True),  # 비둘기
    dict(seed=9, body="#6a4a30", wing="#4c3422", head="#d8d0c0", k=1.3, beak=(4.6, "#d8a030"), plump=1.0, hook=True),  # 독수리
    dict(seed=12, body="#8a5a52", wing="#5a3440", head="#b07a68", k=1.2, beak=(5, "#5a4a40"), plump=1.15, hook=True, bomb=True),  # 돌연변이: 발에 수류탄
    dict(seed=12, body="#8a5a52", wing="#5a3440", head="#b07a68", k=1.2, beak=(5, "#5a4a40"), plump=1.15, hook=True),  # 돌연변이: 떨군 뒤
]


BIRD_SETS = {"flap": 0, "glide": 24, "glides": 8, "rear": 32, "rears": 6, "dive": 38, "dives": 5, "hurt": 43, "hurts": 5, "tumble": 48, "tumbles": 16, "lie": 64}
BIRD_CELLS = 65


def bird_poses():
    """새의 자세: 날개 높이(-1~1), 몸이 기운 각도(양수면 머리가 아래), 날개를 접은 정도"""
    out = []
    for i in range(WALK):  # 내려칠 때는 빠르고 올릴 때는 느리다
        q = i / WALK
        q = q / 0.4 * 0.5 if q < 0.4 else 0.5 + (q - 0.4) / 0.6 * 0.5
        out.append((math.cos(q * math.tau), -0.08 + 0.09 * math.sin(q * math.tau), 0.0))
    out += keyed([(0.36, -0.22, 0.0), (0.24, 0.0, 0.0), (0.32, 0.24, 0.0)], 8)
    out += keyed([(0.4, -0.2, 0.0), (0.75, -0.5, 0.0), (1.0, -0.7, 0.0)], 6)
    out += keyed([(0.7, 0.1, 0.2), (0.1, 0.6, 0.8), (0.0, 0.8, 1.0)], 5)
    hurt, calm = (-0.75, -0.55, 0.0), (0.5, 0.0, 0.0)
    out += [mix(calm, hurt, 0.8), hurt, mix(hurt, (0.8, 0.35, 0.0), 0.5), (0.8, 0.35, 0.0), mix((0.8, 0.35, 0.0), calm, 0.6)]
    n = BIRD_SETS["tumbles"]
    out += [(0.52 + 0.25 * math.sin(i / n * math.tau * 3), i / n * math.tau, 0.0) for i in range(n)]
    out.append((-0.25, math.pi * 1.04, 0.0))
    assert len(out) == BIRD_CELLS
    return out


def bird():
    rows = []
    poses = bird_poses()
    SETS["bird"] = {**BIRD_SETS, "walk": WALK, "gaits": 1, "cycles": [40.0]}
    for b in BIRDS:
        k, fat = b["k"], b["plump"]
        row, hits = [], []
        feather = Mat(b["body"], layers(folds(2, -1), rotten(0.14)), spread=0.8, seed=b["seed"])
        near = Mat(b["body"], layers(folds(2, -1), *([band(0.55, 0.66, None, -2)] if b.get("bars") else []), rotten(0.12)), spread=0.8, seed=b["seed"])
        far = Mat(b["wing"], folds(2, -1))
        for i, (up, tilt, dive) in enumerate(poses):
            c = Canvas(72, 72, 36, 38)
            c.turned = (math.cos(tilt), math.sin(tilt), 0.0, 0.0, 0.0, 0.0)

            def wing(m, dy):
                tip = (-10 - 8 * dive, (-13 * up - 2) * (1 - dive) - 7 * dive)
                for j in range(5):
                    q = j / 4
                    e = (tip[0] - 4 + q * 9, tip[1] + q * (4 + 5 * up) + dy)
                    c.limb(((2 - q * 4) * k, -k), (e[0] * k, e[1] * k), 2.2 * k, 0.9 * k, m)

            def limb(p0, p1, r0, r1, m):
                c.limb((p0[0] * k, p0[1] * k), (p1[0] * k, p1[1] * k), r0 * k, r1 * k, m)
            wing(far, -2)
            limb((-3, 1), (-14, 3), 2.6, 1.6, feather)
            limb((-5, 0), (5, -1), 4.2 * fat, 3.8 * fat, feather)
            limb((-1, 1.5), (2, 2), 2.0, 1.8, Mat("#6a1a20"))
            limb((5, -2), (9, -4), 3.2, 3.0, Mat(b["head"], folds(2, -0.6), seed=b["seed"]))
            n, col = b["beak"]
            limb((11, -3.6), (11 + n, -2), 1.5, 0.6 if not b.get("hook") else 1.1, Mat(col))
            if b.get("hook"):
                c.line(((11 + n) * k, -2 * k), ((11 + n) * k, 0.6 * k), "#8a6018", 2)
            c.dot(9.5 * k, -5 * k, "#ff4a30", 2, 2)
            for x in (-1, 2):
                c.line((x * k, 4 * k), ((x + 2) * k, 8 * k), "#8a7a5a")
            if b.get("bomb"):
                c.limb((1.6 * k, 9.5 * k), (1.6 * k, 11.5 * k), 3.4, 3.2, Mat("#5c7a3c", folds(2, -1), spread=0.8))
                c.dot(0.6 * k, 7.0 * k, "#d8d0c0", 3, 2)
                c.dot(3.4 * k, 7.6 * k, "#ff5040", 1, 1)
            wing(near, 0)
            row.append(c.image())
            if i == len(poses) - 1:
                im = row[-1]
                row[-1] = Image.new("RGBA", im.size)
                row[-1].paste(im, (0, 40 * K - im.getbbox()[3]))
            (hx, hy), (tx, ty) = c.at((9.5 * k, -4 * k)), c.at((-3.5 * k, 0))
            hits.append([box(hx - 4.5 * k, hy - 4 * k, hx + 5 * k, hy + 4 * k), box(tx - 8.5 * k, ty - 6 * k * fat, tx + 8.5 * k, ty + 6 * k),
                         box(-3 * k, 6 * k, 5 * k, 8 * k)])
        rows.append(row)
        HIT.setdefault("bird", []).append(hits)
    sheet(rows, "bird.png")


# --- 보스 -------------------------------------------------------------

def giant():
    """10일: 차를 던지는 거구"""
    def scraps(m, seed, i):
        ribs(m, seed, i, 1.9)
        x, y = m.hip
        for k in range(3):
            m.c.line((x - 9 + k * 9, y - 8), (x - 6 + k * 9, y - 2), "#39343c", 2)
        chain = "#8a8f9c"
        a = m.shoulder
        for k in range(13):
            x, y = a[0] - 11 + k * 1.9, a[1] - 2 + k * 2.3
            m.c.limb((x - 0.8, y - 0.8), (x + 0.8, y + 0.8), 1.9, 1.9, Mat(chain if k % 2 else "#646874", spread=0.9))
            m.c.dot(x - 0.4, y - 0.4, "#1c1c24", 0.9, 0.9)
    zombie_rows([dict(seed=131, skin="#857a72", shirt="#6f655f", pants="#3a3944", boot="#857a72", hair=None)], "boss10.png",
                plan=dict(thigh=19, shin=19, torso=38, uarm=23, farm=24, neck=2, head=(6.6, 7.4), rthigh=(9, 7), rshin=(6.6, 4.2), chest=17, waist=12,
                          rarm=(8, 6), rfarm=(6.8, 4.8), foot=11, hand=6.4, beef=True),
                size=(180, 160), origin=(90, 156), bare_arm=True, lean=0.28, stride=0.42, head_lean=0.25, on_body=scraps, arm=0.5, fore=0.8, arm2=0.1, fore2=0.5, rot=0.3, eye="#ff5a3a")


def brutes():
    """거인 좀비 세 모습: 환자복이 찢어진 비대한 몸, 살가죽이 벗겨진 몸, 쇠사슬과 철근이 박힌 작업복"""
    def gut(m, seed, i):
        """환자복 밖으로 쏟아진 배. 꿰맨 자국과 터진 옆구리"""
        c = m.c
        s, h = m.shoulder, m.hip
        x, y = (s[0] + h[0]) / 2, (s[1] + h[1]) / 2
        cloth = Mat("#8fa9a6", layers(folds(5), stains(0.34)), seed=seed + 3)
        skin = Mat("#93907c", layers(rotten(0.2), stains(0.12)), seed=seed)
        wob = 0.6 * math.sin(i / WALK * math.tau * 2)
        c.limb((x + 4, y + 2), (x + 7, y + 15 + wob), 14.5, 13.0, skin)
        c.limb((x + 5, y + 21 + wob), (x + 8, y + 23 + wob), 9.5, 7.0, skin)  # 처진 뱃살
        c.poly([(s[0] - 15, s[1] - 1), (s[0] - 2, s[1] - 7), (s[0] + 6, s[1] - 2), (x + 1, y + 2), (x - 3, y + 12), (h[0] - 4, h[1] + 4), (h[0] - 15, h[1] + 2), (x - 17, y)], cloth, 0.5)
        k0, k1 = m.legs[0][0], m.legs[1][0]
        c.poly([(h[0] - 14, h[1] - 3), (h[0] - 1, h[1] - 1), (h[0] - 2, h[1] + 13), (h[0] - 6, h[1] + 9), (min(k0[0], k1[0]) - 6, h[1] + 17), (h[0] - 15, h[1] + 8)], cloth, 0.45)
        for k in range(5):  # 옷의 무늬
            c.dot(s[0] - 11 + k * 2.4, s[1] + 5 + (k * 7 % 5) * 4, "#5f7f86", 1.5, 0.5)
        c.line((x + 11, y - 6), (x + 15, y + 17 + wob), "#5a1a20", 0.8)  # 길게 꿰맨 자국
        for k in range(8):
            yy = y - 5 + k * 3
            c.line((x + 9.2 + k * 0.5, yy + 0.6), (x + 13.4 + k * 0.5, yy - 0.4), "#20181c", 0.7)
        c.limb((x + 2, y + 11 + wob), (x + 3, y + 15 + wob), 4.4, 3.6, Mat("#6a1a20", stains(0.4, ramp("#2c080c"), 1.6)))
        for k in range(3):  # 터진 자리로 밀려 나온 창자
            c.limb((x + 1 + k * 2, y + 14 + wob), (x + 3 + k * 2.4, y + 20 + k * 2 + wob), 1.7, 1.4, Mat("#c0707a", folds(1.4)))

    def jowls(m, seed, i):
        c, (x, y) = m.c, m.skull
        rx, ry = m.p["head"]
        c.limb((x - rx * 0.1, y + ry * 0.85), (x + rx * 0.75, y + ry * 0.95), rx * 0.66, rx * 0.5, Mat("#93907c", rotten(0.2), seed=seed))
        c.line((x + rx * 0.1, y + ry * 0.95), (x + rx * 0.9, y + ry * 0.9), "#4a4438", 0.6)
        for k in range(4):
            c.line((x - rx * 0.6 + k * 1.6, y - ry * 0.9), (x - rx * 0.9 + k * 1.4, y - ry * 0.2), "#4a4038", 0.5)

    def flayed(m, seed, i):
        """살가죽이 벗겨져 근육 결과 갈비뼈가 드러난다"""
        c = m.c
        s, h = m.shoulder, m.hip
        x, y = (s[0] + h[0]) / 2, (s[1] + h[1]) / 2
        bone, red = Mat("#d8ccae", stains(0.16)), Mat("#8c2c34", layers(folds(1.8, -1.2), stains(0.2)), seed=seed)
        c.limb((x + 1, y - 6), (x + 0, y + 3), 9.5, 7.5, Mat("#3a0c14", seed=seed))
        c.limb((x + 2, y - 5), (x + 2.6, y - 1), 3.0, 2.4, Mat("#d0483e", spread=0.6))  # 심장
        for k in range(6):
            yy = y - 13 + k * 4.0
            c.limb((x - 9.5 + k * 0.4, yy + 2.4), (x + 1, yy), 1.35, 1.2, bone)
            c.limb((x + 1, yy), (x + 9.6 - k * 0.5, yy + 1.8), 1.2, 1.0, bone)
        for k in range(8):  # 등을 뚫고 나온 척추
            t = k / 7
            px, py = m.neck[0] + (h[0] - m.neck[0]) * t - 13 + abs(k - 3.5) * 0.8, m.neck[1] + 4 + (h[1] - m.neck[1] - 6) * t
            c.limb((px, py), (px - 4.6, py - 2.4), 1.7, 0.6, bone)
        c.limb((h[0] - 5, h[1] - 8), (h[0] + 5, h[1] - 7), 4.2, 4.0, red)
        for k in range(4):
            c.line((h[0] - 7 + k * 4, h[1] - 12), (h[0] - 6 + k * 3.6, h[1] - 3), "#4a1018", 0.6)
        c.poly([(h[0] - 9, h[1] - 3), (h[0] + 8, h[1] - 3), (h[0] + 5, h[1] + 9), (h[0] - 1, h[1] + 6), (h[0] - 8, h[1] + 12)], Mat("#34323c", layers(folds(3), stains(0.3))), 0.4)

    def skullface(m, seed, i):
        c, (x, y) = m.c, m.skull
        rx, ry = m.p["head"]
        bone = Mat("#d8ccae", stains(0.2), seed=seed)
        c.limb((x + rx * 0.2, y - ry * 0.35), (x + rx * 0.5, y + ry * 0.1), rx * 0.75, rx * 0.6, bone)
        c.limb((x + rx * 0.55, y - ry * 0.1), (x + rx * 0.62, y - ry * 0.1), 2.1, 2.1, Mat("#1a0a10", spread=0.5), False)
        c.dot(x + rx * 0.5, y - ry * 0.18, "#ff6a30", 1.5, 1.5)
        c.dot(x + rx * 0.92, y + ry * 0.2, "#2a1016", 1, 1.5)
        g = 2.4 if i in (8, 9) else 0.6
        c.limb((x + rx * 0.2, y + ry * 0.8 + g), (x + rx * 0.8, y + ry * 0.72 + g), rx * 0.34, rx * 0.26, bone)
        for k in range(6):
            c.line((x + rx * 0.2 + k * 1.1, y + ry * 0.42), (x + rx * 0.2 + k * 1.1, y + ry * 0.62), "#efe6ca", 0.7)
            c.line((x + rx * 0.2 + k * 1.05, y + ry * 0.62 + g), (x + rx * 0.2 + k * 1.05, y + ry * 0.46 + g), "#d8ccae", 0.7)

    def rebar(m, seed):
        """등에 꽂힌 철근 묶음"""
        c, s = m.c, m.shoulder
        for k, (a, n) in enumerate(((3.9, 26), (3.55, 32), (4.25, 21), (3.75, 29), (4.6, 17))):
            o = (s[0] - 5, s[1] + 4 + k * 4)
            q = polar(o, a, n)
            c.limb(o, q, 1.05, 1.05, Mat("#8a5a3c" if k % 2 else "#74767e", lambda u, v, n, sd: [(np.mod(u, 2.2) < 0.7, None, -1.3)], seed=k))

    def workwear(m, seed, i):
        c = m.c
        s, h = m.shoulder, m.hip
        yellow = ramp("#d8c040")
        c.poly([(s[0] - 14, s[1] - 2), (s[0] + 2, s[1] - 7), (s[0] + 13, s[1] - 1), (h[0] + 10, h[1] - 6), (h[0] + 3, h[1] - 9), (h[0] - 4, h[1] - 4), (h[0] - 12, h[1] - 6)],
               Mat("#b86a2c", layers(folds(5), torn(Mat("#857a72").ramp, 0.3), stains(0.25)), seed=seed), 0.55)
        for k in (0.3, 0.52):
            y = s[1] + (h[1] - s[1]) * k
            c.line((s[0] - 13, y + 1), (s[0] + 11, y - 1), tuple(yellow[3]), 2.4)
            c.line((s[0] - 13, y + 2.4), (s[0] + 11, y + 0.4), tuple(yellow[1]), 0.6)
        a, b = (s[0] - 9, s[1] - 5), (h[0] + 10, h[1] - 10)  # 살을 파고든 쇠사슬
        for k in range(13):
            t = k / 12
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            c.limb((x - 0.7, y - 0.7), (x + 0.7, y + 0.7), 1.75, 1.75, Mat("#8a8f9c" if k % 2 else "#646874", spread=0.9))
            c.dot(x - 0.3, y - 0.3, "#1c1c24", 0.8, 0.8)
        sway = math.sin(i / WALK * math.tau) * 1.6
        for k in range(6):  # 허리에서 끌리는 끝
            x, y = b[0] + 1 + sway * k * 0.2, b[1] + 3 + k * 2.9
            c.limb((x, y - 0.8), (x, y + 0.8), 1.5, 1.5, Mat("#8a8f9c" if k % 2 else "#646874", spread=0.9))
            c.dot(x - 0.3, y - 0.3, "#1c1c24", 0.8, 0.8)
        q = (s[0] + 4, s[1] + 10)  # 배를 뚫고 나온 철근
        c.limb(q, (q[0] + 13, q[1] + 5), 1.1, 1.1, Mat("#74767e", spread=0.9))
        c.limb(q, (q[0] + 1, q[1] + 0.4), 2.6, 2.0, Mat("#6a1a20"))
    fat = dict(thigh=21, shin=20, torso=39, uarm=23, farm=25, neck=2, head=(7.4, 7.6), rthigh=(11.5, 8.5), rshin=(8.0, 5.6), chest=17, waist=16, rarm=(8.8, 6.4), rfarm=(7.4, 5.0), foot=12, hand=6.4, beef=True)
    lank = dict(thigh=25, shin=25, torso=37, uarm=25, farm=29, neck=4, head=(6.6, 8.0), rthigh=(7.4, 5.2), rshin=(5.2, 3.6), chest=14, waist=8.5, rarm=(5.8, 4.2), rfarm=(4.8, 3.4), foot=12, hand=5.6, beef=True)
    mule = dict(thigh=22, shin=22, torso=38, uarm=24, farm=26, neck=3, head=(6.8, 7.6), rthigh=(9.4, 7.2), rshin=(7.0, 5.2), chest=16.5, waist=12.5, rarm=(8.4, 6.0), rfarm=(6.6, 4.8), foot=12, hand=6.2, beef=True)
    zombie_rows([
        dict(seed=301, skin="#93907c", shirt="#8fa9a6", pants="#93907c", boot="#93907c", hair=None, plan=fat, on_body=gut, on_head=jowls, lean=0.12, bare_arm=True),
        dict(seed=307, skin="#a04a4c", shirt="#8c2c34", pants="#8c3a40", boot="#a04a4c", hair=None, plan=lank, on_body=flayed, on_head=skullface, lean=0.34, face=False, rot=0.4, bare_arm=True, shirt_detail=folds(1.8, -1.2)),
        dict(seed=311, skin="#857f74", shirt="#a35f2a", pants="#3c4658", hair=None, plan=mule, before_body=rebar, on_body=workwear, on_head=helmet("#d8b030"), lean=0.2, short=True, bare_arm=True)],
        "brute.png", size=(190, 170), origin=(90, 166), gaits=1, stride=0.36, lift=0.4, knee=0.14, head_lean=0.2, arm=0.42, fore=0.7, arm2=0.05, fore2=0.4, eye="#ff7a3a", slam=True)


# --- 혼합 좀비 ---------------------------------------------------------

FUSE = {"walk": 24, "attack": 24, "wind": 18, "hit": 10, "swell": 52, "swells": 20, "hurt": 72, "hurts": 6}


class Part:
    """덩어리에 붙은 한 사람의 옷차림"""

    def __init__(self, seed, skin, shirt, pants, hair=None, extra=None, hat=None, boot="#2a2426", slim=False):
        self.s = dict(seed=seed, skin=skin, shirt=shirt, pants=pants, hair=hair, boot=boot)
        self.extra, self.hat, self.p = extra, hat, SLIM if slim else plan()


def fused_frame(parts, i):
    """여러 명이 엉겨 붙은 덩어리 한 장. 돌려주는 손은 던질 좀비를 쥔 자리다"""
    F = FUSE
    c = Canvas(200, 150, 90, 146)
    q = i / F["walk"] * math.tau if i < F["walk"] else 0.0
    wind = swift(min(1.0, (i - F["attack"]) / (F["wind"] - 1))) if F["attack"] <= i < F["attack"] + F["wind"] else 0.0
    k = i - F["attack"] - F["wind"]
    fling = (0.3, 0.75, 1.0, 1.04, 0.95, 0.8, 0.6, 0.4, 0.2, 0.08)[k] if 0 <= k < F["hit"] else 0.0
    k = i - F["swell"]
    swell = k / (F["swells"] - 1) if 0 <= k < F["swells"] else 0.0
    k = i - F["hurt"]
    ache = (0.7, 1.0, 0.85, 0.6, 0.35, 0.15)[k] if 0 <= k < F["hurts"] else 0.0
    shake = math.sin(k * 2.4) * swell * 1.6 if swell else 0.0
    big = 1.0 + 0.2 * swell
    bob = 1.3 * math.sin(q * 2)
    o = (shake - 3.0 * ache - 4.0 * wind + 6.0 * fling, -43.0 + bob - 5.0 * swell + 1.5 * fling)
    flesh = Mat("#8c5a5c", layers(rotten(0.34), torn(FLESH, 0.24), folds(3)), seed=401)
    pale = Mat("#8f8874", layers(rotten(0.3), stains(0.2)), seed=402)
    raw = Mat("#7a2630", layers(folds(1.8, -1.0), stains(0.4)), seed=403)
    bone = Mat("#d8ccae", stains(0.12))
    skins = [Mat(p.s["skin"], rotten(0.24), seed=p.s["seed"]) for p in parts]
    trousers = [Mat(p.s["pants"], layers(folds(4), torn(Mat(p.s["skin"]).ramp, 0.2)), seed=p.s["seed"] + 3) for p in parts]
    boots = [Mat(p.s["boot"], seed=p.s["seed"] + 4) for p in parts]

    def leg(x0, ph, j, far):
        a = q * 1.0 + ph
        x = x0 + 5.5 * math.cos(a) * (1.0 if i < F["walk"] else 0.0)
        lift = max(0.0, math.sin(a)) * 4.0 if i < F["walk"] else 0.0
        hip = (o[0] + x0 * 0.72, o[1] + 12)
        foot = (x, -2.6 - lift)
        mid = ((hip[0] + foot[0]) / 2 + 4.5, (hip[1] + foot[1]) / 2 - 1.5 - lift * 0.4)
        c.limb(hip, mid, 5.6, 3.9, trousers[j])
        c.limb(mid, foot, 3.8, 2.5, trousers[j])
        c.limb((foot[0] - 1.4, foot[1] + 0.4), (foot[0] + 5.6, foot[1] + 1.0), 2.4, 1.9, boots[j])

    def rider(j, at, ang, arms, head_lean=0.2, near=True, scale=1.0):
        """덩어리에서 돋아난 윗몸"""
        p = parts[j]
        pl = {key: tuple(v * scale for v in x) if isinstance(x, tuple) else x * scale for key, x in p.p.items()}
        m = Man(c, pl, STAND, 0.0, head_lean)
        c.turned = (math.cos(ang), math.sin(ang), m.hip[0], m.hip[1], o[0] + at[0] * big, o[1] + at[1] * big)
        s = p.s
        shirt = Mat(s["shirt"], layers(folds(5), torn(Mat(s["skin"]).ramp, 0.22)), seed=s["seed"] + 1)
        sl = Mat(s["shirt"], torn(Mat(s["skin"]).ramp, 0.25), seed=s["seed"] + 2)
        if len(arms) > 1:
            m.arm(*arms[1], sl, skins[j], skins[j], 0.8, claw=True)
        m.body(shirt)
        if p.extra:
            p.extra(m, s["seed"], 0)
        m.head(skins[j], s["hair"])
        undead_face(c, *m.skull, *pl["head"], jaw=True)
        if p.hat:
            p.hat(m, s["seed"], 0)
        if arms:
            m.arm(*arms[0], sl, skins[j], skins[j], -0.6, claw=True)
        c.turned = None
        c.limb((o[0] + at[0] * big - 1, o[1] + at[1] * big), (o[0] + at[0] * big + 1, o[1] + at[1] * big + 2), 7.0 * scale, 6.4 * scale, raw)  # 이어 붙은 자리
    w = 0.12 * math.sin(q) + 0.3 * swell * math.sin(i * 1.9)
    w2 = 0.14 * math.cos(q + 0.8) + 0.3 * swell * math.cos(i * 2.3)
    leg(-24, 0.3, 2, True)
    leg(-6, 2.4, 3, True)
    leg(14, 4.4, 0, True)
    # 뒤쪽에 매달린 사람과 위로 솟은 사람
    rider(2, (-17, -4), -1.15 + w - 0.15 * wind, [(0.5 + w2, 0.2), (-0.7 + w, -1.0)], -0.3)
    rider(1, (-6, -13), -0.18 + w2 * 0.8 - 0.3 * wind + 0.35 * fling - 0.4 * ache, [(2.3 + w, 2.9 + w2), (1.6 - w, 2.4)], 0.1)
    # 살덩이
    c.limb((o[0] - 12 * big, o[1] + 5), (o[0] + 10 * big, o[1] + 4), 13.0 * big, 14.0 * big, flesh)
    c.limb((o[0] - 4, o[1] - 9 * big), (o[0] + 8, o[1] - 5 * big), 11.5 * big, 11 * big, pale)
    # 서로 다른 방향으로 짓눌려 붙은 몸통들. 옷이 찢어진 채 살에 묻혀 있다
    for j, x0, y0, x1, y1, r0, r1 in ((4, -23, 10, -11, -4, 7.0, 8.0), (3, 20, 9, 9, -6, 6.6, 7.6), (1, -10, 14, 7, 13, 7.4, 6.8), (2, -13, -9, 2, -15, 6.6, 6.0)):
        sh = Mat(parts[j].s["shirt"], layers(folds(4), torn(FLESH, 0.3), stains(0.3)), seed=410 + j)
        c.limb((o[0] + x0 * big, o[1] + y0 * big), (o[0] + x1 * big, o[1] + y1 * big), r0 * big, r1 * big, sh)
        c.line((o[0] + x0 * big, o[1] + (y0 + 4) * big), (o[0] + x1 * big, o[1] + (y1 + 4) * big), "#5a141c", 0.8)
    for j, x0, y0, a_, n in ((3, -2, 6, 1.9, 11), (4, -15, -2, 2.6, 10), (2, 12, 2, -0.5, 9)):  # 살에서 삐져나온 손
        p0 = (o[0] + x0 * big, o[1] + y0 * big)
        p1 = polar(p0, a_ + 0.2 * w, n)
        c.limb(p0, p1, 2.3, 1.8, skins[j])
        side_hand(c, p1, a_ + 0.2 * w, 2.6, skins[j], 0.2, False)
    for k2 in range(5):  # 살 속에 파묻힌 갈비뼈
        yy = o[1] - 5 + k2 * 3.4
        c.limb((o[0] - 20 * big + k2 * 0.8, yy + 1.8), (o[0] - 9 * big, yy), 1.1, 0.9, bone)
    for a, n in ((-2.5, 1.0), (-2.9, 0.8), (2.6, 0.7)):  # 살을 뚫고 나온 뼈
        e = (o[0] + math.sin(a) * 17 * big, o[1] - 4 + math.cos(a) * 15 * big)
        c.limb(e, (e[0] + math.sin(a) * 9 * n, e[1] + math.cos(a) * 9 * n), 1.9, 0.5, bone)
    leg(-15, 3.6, 4, False)
    leg(5, 1.2, 1, False)
    leg(20, 5.4, 2, False)
    # 살에 파묻힌 얼굴 둘
    for j, fx, fy, ang in ((4, -8, 3, -0.5), (3, 9, 10, 0.5)):
        m = Man(c, plan(), STAND)
        c.turned = (math.cos(ang), math.sin(ang), m.skull[0], m.skull[1], o[0] + fx * big, o[1] + fy * big)
        x, y = m.skull
        c.limb((x - 0.6, y), (x + 0.4, y + 1.4), 5.4, 4.6, raw)
        c.limb((x + 0.4, y - 0.6), (x + 1.0, y + 1.2), 4.2, 3.6, skins[j])
        undead_face(c, x, y, 4.2, 5.0)
        for b in range(4):
            c.line((x - 4.5 + b * 0.8, y - 4 + b * 2.6), (x - 1.5, y - 2 + b * 1.6), "#b8485a", 0.7)
        c.turned = None
    for k2 in range(7):  # 갈라진 틈에서 새는 빛은 부풀수록 진해진다
        a = k2 * 0.9 + 0.4
        x, y = o[0] + math.sin(a) * 13 * big, o[1] + 2 + math.cos(a) * 9 * big
        c.line((x, y), (x + math.sin(a * 3) * 4, y + 4), "#ff6a4a" if swell > 0.25 + 0.08 * k2 else "#4a1018", 0.8 + swell)
    rider(0, (13, -4), 0.55 + w * 0.7 - 0.4 * wind + 0.5 * fling - 0.25 * ache, [(1.0 + w2, 1.4 + w), (0.4 - w, 0.9)], -0.2)
    # 던지는 팔: 세 사람의 팔이 이어진 긴 팔
    a0 = 0.5 + 0.12 * math.sin(q + 1.0)
    a1 = 0.95 + 0.1 * math.sin(q + 0.4)
    long = 1.0
    a0, a1 = mix((a0, a1), (3.7, 3.35), wind) if wind else mix((a0, a1), (1.35, 1.3), min(1.0, fling)) if fling else (a0, a1)
    long += 0.45 * wind + 0.6 * fling
    s = (o[0] + 5, o[1] - 12 * big)
    e = polar(s, a0, 17 * long)
    e2 = polar(e, (a0 + a1) / 2, 15 * long)
    h = polar(e2, a1, 13 * long)
    c.limb(s, e, 6.4, 4.6, flesh)
    c.limb(e, e2, 4.8, 3.9, Mat(parts[1].s["shirt"], torn(FLESH, 0.4), seed=405))
    c.limb(e2, h, 3.8, 3.2, pale)
    for x in (e, e2):  # 이음매에 감긴 손가락
        c.limb((x[0] - 1, x[1]), (x[0] + 1, x[1]), 4.7, 4.5, raw)
        for b in range(3):
            c.line((x[0] - 3 + b * 2, x[1] - 3), (x[0] - 2.4 + b * 2.2, x[1] + 3), "#c8b898", 0.8)
    side_hand(c, h, a1, 5.0, pale, 0.45 if fling > 0.5 else 0.0)
    top = o[1] - 24 * big
    hits = [box(o[0] + 18, o[1] - 40, o[0] + 42, o[1] - 10), box(o[0] - 32 * big, top, o[0] + 27 * big, o[1] + 16), box(-30, o[1] + 16, 30, 0)]
    grip = polar(h, a1, 6)
    return c.image(), hits, (round(grip[0], 1), round(grip[1], 1), round(math.pi / 2 - a1, 2))


def fused():
    g = ("#7d8a70", "#8a8c78", "#93907e", "#8c9a90", "#96917e")
    looks = [
        [Part(501, g[0], "#d0ccc0", "#34363f", short_hair("#2b2422"), tie), Part(502, g[2], "#a8606a", "#3a4a66", long_hair("#a07a44"), slim=True), Part(503, g[1], "#46527a", "#2e3038", None, None, hoodie("#46527a")),
         Part(504, g[3], "#6d4a48", "#3b4258", patchy("#3a3028")), Part(505, g[4], "#5c6b58", "#4a3f36", ponytail("#2a2024"))],
        [Part(511, g[2], "#d4d6d0", "#4c5a62", short_hair("#8a8a90")), Part(512, g[3], "#8fa6a2", g[3], patchy("#5a5048"), boot=g[3]), Part(513, g[0], "#6e9a94", "#6e9a94", bob("#5a2c24"), slim=True),
         Part(514, g[1], "#8fa6a2", g[1], None, boot=g[1]), Part(515, g[4], "#d0ccc4", "#c4c4c0", long_hair("#4a3226"), boot="#b0b0ac")],
        [Part(521, g[0], "#5c6240", "#4c5236", None, army_vest, army_helmet), Part(522, g[2], "#2e3850", "#262c3a", None, riot_vest, riot_helmet), Part(523, g[1], "#5c6240", "#4c5236", short_hair("#2b2422"), army_vest),
         Part(524, g[3], "#2e3850", "#262c3a", short_hair("#4a3428")), Part(525, g[4], "#6a6f48", "#4c5236", patchy("#3a3028"))]]
    n = FUSE["hurt"] + FUSE["hurts"]
    made = many([(fused_frame, (look, i)) for look in looks for i in range(n)])
    rows = [made[r * n:(r + 1) * n] for r in range(3)]
    HIT["fused"] = [[x[1] for x in row] for row in rows]
    HANDS["fused"] = [[x[2] for x in row] for row in rows]
    SETS["fused"] = {"walk": FUSE["walk"], "gaits": 1, "cycles": [22.0], "attack": FUSE["attack"], "wind": FUSE["wind"], "hit": FUSE["hit"], "kinds": 1,
                     "swell": FUSE["swells"], "swell_at": FUSE["swell"], "hurt": FUSE["hurt"], "hurts": FUSE["hurts"], "lie": FUSE["hurt"]}
    sheet([[x[0] for x in row] for row in rows], "fused.png")


def shade():
    """20일: 어둠 속에서 덮치는 마르고 긴 놈"""
    def spikes(m, seed):
        for k in range(6):
            t = k / 5
            x = m.neck[0] + (m.hip[0] - m.neck[0]) * t - 6
            y = m.neck[1] + (m.hip[1] - m.neck[1]) * t
            m.c.limb((x, y), (x - 7 + abs(k - 2), y - 5), 1.8, 0.5, Mat("#8a8290"))

    def grin(m, seed, i):
        x, y = m.skull
        for k in range(6):
            m.c.dot(x + k * 1.2 - 0.5, y + 2.6 + (k % 2), "#e6dcc4", 1, 2)
        m.c.dot(x + 1.5, y - 2.6, "#ff3a34", 3, 2)
        m.c.dot(x + 4.5, y - 0.4, "#ff3a34", 2, 1)
    zombie_rows([dict(seed=151, skin="#4a4656", shirt="#4a4656", pants="#3a3646", boot="#3a3646", hair=None)], "boss20.png",
                plan=dict(thigh=26, shin=27, torso=33, uarm=27, farm=31, neck=7, head=(6.4, 8.2), rthigh=(5.4, 3.8), rshin=(3.6, 2.4), chest=9, waist=5.2,
                          rarm=(3.6, 2.8), rfarm=(2.8, 2.0), foot=10, hand=3.2),
                size=(180, 170), origin=(90, 166), bare_arm=True, lean=0.45, stride=0.5, lift=0.8, knee=0.4, head_lean=0.1, before_body=spikes,
                on_body=lambda m, s, i: ribs(m, s, i, 1.3), on_head=grin, face=False, arm=0.7, fore=0.5, arm2=0.4, fore2=0.2, rot=0.12, torn=0.0)


SUIT = Mat("#d4d6d0", layers(folds(4, -0.9), stains(0.2, BLOOD, 3.0)), spread=0.5, seed=171)  # 피 묻은 가운
SUIT_LEG = Mat("#4c5a62", layers(folds(5), band(0.0, 0.08, None, -1)), seed=172)
SCRUB = Mat("#6e9a94", folds(3), seed=173)
APRON = Mat("#5c1a20", layers(folds(3), stains(0.5, BLOOD, 2.5)), spread=0.8, seed=174)


def doctor_head(m, mask=True):
    """뒤로 빗어 넘긴 잿빛 머리, 둥근 안경, 턱에 내린 수술 마스크"""
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    pale = Mat("#c8a48c")
    m.head(pale)
    living_face(c, x, y, rx, ry)
    grey = Mat("#8a8a90", strands, seed=21)
    c.limb((x - rx * 0.4, y - ry * 0.5), (x + rx * 0.3, y - ry * 0.86), rx * 0.78, rx * 0.36, grey)
    c.limb((x - rx * 0.62, y - ry * 0.3), (x - rx * 0.7, y + ry * 0.45), rx * 0.46, rx * 0.26, grey)
    c.line((x + rx * 0.25, y + ry * 0.1), (x + rx * 0.5, y + ry * 0.34), "#9a7466", 0.5)  # 팬 볼
    glass = Mat("#1c1e26", spread=0.7)
    c.limb((x + rx * 0.6, y - ry * 0.1), (x + rx * 0.64, y - ry * 0.1), 1.8, 1.8, glass, False)
    c.limb((x + rx * 0.6, y - ry * 0.1), (x + rx * 0.64, y - ry * 0.1), 1.2, 1.2, Mat("#dfeef0", spread=0.3), False)
    c.dot(x + rx * 0.74, y - ry * 0.08, "#3a4a58", 0.5, 1)
    c.line((x + rx * 0.3, y - ry * 0.14), (x - rx * 0.4, y - ry * 0.02), "#1c1e26", 0.5)
    if mask:
        c.limb((x + rx * 0.42, y + ry * 0.78), (x + rx * 0.72, y + ry * 0.72), rx * 0.42, rx * 0.32, Mat("#7fb0ac", layers(folds(1), stains(0.3))))
        c.line((x + rx * 0.2, y + ry * 0.66), (x - rx * 0.36, y + ry * 0.06), "#b8d4d0", 0.5)


def doctor_tail(m, near, back=0.15, sway=0.0, long=15.0):
    """무릎 아래까지 오는 가운 자락"""
    x, y = m.hip
    rear, front = min(m.legs[0][0][0], m.legs[1][0][0], x), max(m.legs[0][0][0], m.legs[1][0][0], x)
    hem = y + long
    b = x - 6.0 + (rear - x) * 0.6 - back * 5 + sway
    f = x + 5.0 + (front - x) * 0.35
    if near:
        m.c.poly([(x - 5.4, y - 5), (x + 2.2, y - 5), (x + 1.4 + (f - x) * 0.2, hem - 2), (x - 1.0, hem - 0.6), (b, hem - back * 4)], SUIT, 0.5)
        m.c.line((x - 4.4, y + 1.6), (x - 0.2, y + 1.9), "#8e9490", 0.6)
        m.c.line((x - 4.4, y + 1.6), (x - 4.6, y + 5.6), "#a4aaa4", 0.5)
        for k in range(4):  # 자락 끝에 튄 피
            t = k / 4
            m.c.dot(b + (x - 1 - b) * t + 0.6, hem - 2.6 - (k * 7 % 4) * 0.8, "#7a1620", 1.0, 1.5)
    else:
        m.c.poly([(x - 4, y - 4), (x + 5, y - 4), (f, hem - 2), (x, hem - 1), (b + 2, hem - back * 4 - 1.5)], Mat("#9a9e98", folds(4, -0.8), seed=175), 0.3)


def doctor_gear(m):
    """벌어진 가운 사이로 수술복과 전술 조끼가 보인다"""
    c = m.c
    s, h, n = m.shoulder, m.hip, m.neck
    c.poly([(s[0] + 0.5, s[1] - 1.5), (s[0] + 5.0, s[1] + 0.5), (h[0] + 5.0, h[1] + 0.5), (h[0] + 1.2, h[1] + 0.5)], SCRUB, 0.5)
    c.limb((s[0] + 2.0, s[1] + 4.6), (h[0] + 2.0, h[1] - 5.0), 4.3, 3.8, WEB)
    for k in (3.4, 5.6):
        c.line((s[0] - 0.4, s[1] + k), (s[0] + 5.6, s[1] + k + 0.2), "#1b1d1a", 0.5)
    for k in range(2):
        x, y = h[0] + 0.0 + k * 2.8, h[1] - 8.6
        c.poly([(x, y), (x + 2.3, y), (x + 2.3, y + 4.4), (x, y + 4.4)], Mat("#4c5044", spread=0.8), 0.6)
        c.line((x, y + 1.4), (x + 2.0, y + 1.4), "#23251f", 0.5)
    c.poly([(s[0] - 5.6, s[1] - 1.6), (s[0] + 0.2, s[1] - 2.2), (s[0] - 0.4, h[1] + 0.6), (h[0] - 5.4, h[1] + 0.6)], SUIT, 0.5)  # 가운의 등 쪽
    c.line((s[0] + 0.4, s[1] - 2.0), (s[0] - 0.2, h[1] + 0.4), "#8e9490", 0.6)  # 깃
    c.poly([(n[0] - 2.6, n[1] + 0.6), (n[0] + 1.6, n[1] + 1.4), (s[0] + 1.4, s[1] + 3.6), (s[0] - 1.6, s[1] + 0.6)], Mat("#e6e8e2", spread=0.5), 0.6)
    c.line((n[0] - 1.6, n[1] + 1.6), (s[0] + 1.6, s[1] + 5.4), "#22252c", 0.7)  # 청진기
    c.dot(s[0] + 1.2, s[1] + 5.4, "#b8bec8", 1.5, 1.5)
    for q, r in ((0.35, 1.7), (0.6, 1.1), (0.8, 1.4)):  # 번진 핏자국
        c.limb((s[0] - 3.4 + q, s[1] + 14 * q), (s[0] - 2.8, s[1] + 14 * q + 2.0), r, r * 0.6, APRON, False)


def rescuer():
    """30일 1단계: 피 묻은 가운에 전술 조끼를 걸친 의사 (팔은 총 그림에 붙어 있다)"""
    hits = []

    def frame(legs, lean, i=0, back=0.12):
        c = Canvas(72, 72, 36, 69)
        m = Man(c, plan(), legs, lean, 0)
        hits.append(m.hit())
        sway = 0.9 * math.sin(i / WALK * math.tau * 2 - 0.9)
        doctor_tail(m, False, back, sway)
        m.leg(1, SUIT_LEG, BOOTS)
        m.leg(0, SUIT_LEG, BOOTS)
        m.body(SUIT, SUIT_LEG)
        doctor_tail(m, True, back, sway)
        doctor_gear(m)
        doctor_head(m)
        return c.image()
    rolls = [roll_frame(Look(SUIT, SUIT, SUIT_LEG, None, cap="#8a8a90"), k) for k in np.arange(0, 4, 0.25)]
    sheet([[frame(walk(i * 8 / WALK, 0.6, 0.9), 0.1, i, 0.35) for i in range(WALK)] + [frame(STAND, 0.04)] + rolls], "final1.png")
    HIT["final1"] = [hits]
    SETS["final1"] = {"walk": WALK, "gaits": 1, "cycles": [58.0], "stand": WALK, "roll": WALK + 1, "rolls": 16, "lie": WALK}


def bone_saw(c, hand, d):
    """절단용 톱: 쇠 손잡이, 두꺼운 등, 굵은 톱니"""
    n, e = polar(hand, d + 1.0, 3), polar(hand, d + 1.1, 25)
    ux, uy = (e[0] - n[0]) / 22, (e[1] - n[1]) / 22
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy

    def at(u, v):
        return n[0] + ux * u + vx * v, n[1] + uy * u + vy * v
    c.poly([at(-1, -1.8), at(22, -1.8), at(23, 0.4), at(21, 3.2), at(-1, 3.8)], Mat("#a8b0bc", stains(0.4), spread=0.8), 0.5)
    c.line(at(0, -1.7), at(22, -1.7), "#e4e9f0", 0.7)
    for k in range(11):
        c.poly([at(0.5 + k * 1.9, 3.2), at(2.1 + k * 1.9, 3.2), at(1.3 + k * 1.9, 5.3)], Mat("#c4ccd6" if k % 3 else "#8a2028", spread=0.8), 0.5)
    c.limb(at(-5, -0.6), at(0, 0.8), 1.8, 1.8, Mat("#3a3c46", spread=0.9))
    c.dot(*at(4, 0), "#5a606c", 1, 1)
    c.dot(*at(8, 0), "#5a606c", 1, 1)


def half():
    """30일 2단계: 정확히 반. 앞쪽은 의사, 뒤쪽은 부풀어 터진 살"""
    row = []
    meat = Mat("#8a5660", layers(rotten(0.4), torn(FLESH, 0.22), folds(3)), seed=181)
    vein = "#c8485a"
    p = plan(1.22, chest=8.6, waist=6.2)
    big = plan(1.22, uarm=17, farm=19, rarm=(5.6, 4.8), rfarm=(4.8, 5.6), hand=4.6)
    ready = ([(0.4, 0.5), (-0.4, 0.4)], (2.7, 3.0), (-1.6, -2.2), 0.0)
    slash = ([(0.7, 0.6), (-0.6, 0.3)], (1.3, 1.5), (1.0, 1.4), 0.45)
    rest = ([(0.2, 0.3), (-0.25, 0.25)], (0.4, 0.9), (-0.5, 0.1), 0.22)
    poses = []
    for i in range(WALK):
        ph = i / WALK * math.tau
        poses.append((walk(i * 8 / WALK, 0.5, 0.8, 0.25), (0.4 + 0.15 * math.sin(ph), 0.9), (-0.5 + 0.12 * math.cos(ph), 0.1), 0.22 + 0.03 * math.sin(ph * 2)))
    poses += [p for p, _ in blow(rest, ready, slash)] + [([(0.12, 0.2), (-0.2, 0.05)], (0.5, 0.2), (-0.3, -0.5), 0.0)]
    SETS["final2"] = {"walk": WALK, "gaits": 1, "kinds": 1, "cycles": [62.0], "attack": WALK, "wind": WIND, "hit": HIT_N, "lie": WALK + WIND + HIT_N}
    for i, (legs, a, b, lean) in enumerate(poses):
        c = Canvas(112, 96, 56, 92)
        m = Man(c, p, legs, lean, 0.05)
        HIT.setdefault("final2", [[]])[0].append(m.hit(1.0))
        m.p = big
        m.arm(*b, meat, meat, meat, -3)
        tip, d = m.grip
        side_hand(c, polar(tip, d + math.pi, 2.0), d, 6.0, meat, 0.1)
        m.p = p
        s, h = m.shoulder, m.hip
        sway = math.sin(i / WALK * math.tau * 2)
        m.leg(1, meat, meat, False)
        m.leg(0, SUIT_LEG, BOOTS)
        m.body(SUIT, SUIT_LEG)
        doctor_gear(m)
        # 가운은 갈라진 자리에서 찢겨 앞자락만 남는다
        c.poly([(h[0] - 0.4, h[1] - 5), (h[0] + 5.4, h[1] - 5), (m.legs[0][0][0] + 3.0 + sway, h[1] + 13), (h[0] + 2.4, h[1] + 10.4), (h[0] + 1.4 + sway, h[1] + 14), (h[0] - 0.2, h[1] + 9)], SUIT, 0.5)
        top, low = (s[0] - 0.4, s[1] - 4.5), (h[0] - 0.4, h[1] + 3)
        back = Mat("#7c4650", layers(rotten(0.5), torn(FLESH, 0.35)), seed=182)
        c.limb((s[0] - 5.4, s[1] + 0.5), (h[0] - 4.4, h[1] - 3), 7.2, 5.0, back)
        for k in range(5):
            c.limb((s[0] - 9.5, s[1] - 1 + k * 4.6), (s[0] - 16 + k * 1.2, s[1] - 6 + k * 4.8), 1.8, 0.5, Mat("#cfc3a2"))
        for k in range(4):  # 드러난 갈비뼈
            c.line((s[0] - 7.5 + k * 0.4, s[1] + 4 + k * 3.2), (s[0] - 1.8 + k * 0.2, s[1] + 5.2 + k * 3.2), "#d8ccae", 1.0)
        n = 9
        for k in range(n):  # 갈라진 금을 따라 살이 가운을 물고 있다
            t = k / (n - 1)
            x, y = top[0] + (low[0] - top[0]) * t, top[1] + (low[1] - top[1]) * t
            c.dot(x - 0.5, y, "#4a0c14", 1.5, 2.5)
            c.line((x, y), (x + 1.6 + (k * 5 % 3) * 0.9, y + 1.2 * (-1) ** k), vein, 0.5)
        doctor_head(m, False)
        x, y = m.skull
        rx, ry = p["head"]
        c.limb((x - rx * 0.62, y - ry * 0.82), (x - rx * 0.5, y + ry * 0.62), rx * 0.74, rx * 0.66, Mat("#96606a", layers(rotten(0.3), torn(FLESH, 0.16)), seed=183))
        c.line((x - rx * 1.1, y + ry * 0.1), (x - rx * 0.5, y + ry * 0.3), "#5c2430", 0.6)
        c.line((x - rx * 0.9, y - ry * 0.5), (x - rx * 0.3, y - ry * 0.42), "#5c2430", 0.6)
        c.limb((x - rx * 0.5, y - ry * 1.0), (x - rx * 0.95, y - ry * 1.7), 1.5, 0.5, Mat("#cfc3a2"))
        for k in range(6):
            c.dot(x + rx * 0.08, y - ry * 1.0 + k * ry * 0.32, "#4a0c14", 1.0, 1.5)
        c.dot(x - rx * 0.42, y - ry * 0.2, "#ff3a30", 2.5, 2)
        c.dot(x - rx * 0.36, y - ry * 0.16, "#ffd0a0", 1, 1)
        for k in range(4):
            c.dot(x - rx * 0.5 + k * 1.0, y + ry * 0.5 + (k % 2) * 0.5, "#e6dcc4", 0.5, 1.5)
        hand = m.arm(*a, SUIT, Mat("#b8d0cc"), None, 1.0)
        bone_saw(c, hand, a[1])
        row.append(c.image())
    sheet([row], "final2.png")


def buried_face(c, at, ang, skin, seed, wide=1.0, eyes="#e8e0c8"):
    """살 속에 파묻힌 희생자의 얼굴. 입을 벌린 채 굳어 있다"""
    k = wide
    hold = c.turned
    c.turned = None
    raw = Mat("#6a1f2a", layers(folds(1.6, -1.0), stains(0.4)), seed=seed)
    sk = Mat(skin, rotten(0.2), seed=seed)
    ux, uy = math.sin(ang), -math.cos(ang)  # 정수리 쪽

    def at_(u, v):
        return at[0] + (v * -uy + u * ux) * k, at[1] + (v * ux + u * uy) * k
    c.limb(at_(1.5, -0.4), at_(-1.8, -0.4), 5.4 * k, 4.8 * k, raw)
    c.limb(at_(1.6, 0.3), at_(-1.9, 0.6), 4.3 * k, 3.2 * k, sk)
    for v in (-1.1, 1.9):
        c.limb(at_(1.2, v), at_(0.9, v), 1.15 * k, 1.0 * k, Mat("#1c0c12", spread=0.5), False)
        c.dot(*at_(1.0, v), eyes, 0.5, 0.5)
    c.limb(at_(-2.0, 0.5), at_(-3.4, 0.6), 1.5 * k, 1.2 * k, Mat("#1c0308", spread=0.5), False)
    c.dot(*at_(-1.0, 0.1), "#d8ceb0", 0.5, 0.5)
    c.dot(*at_(-1.0, 1.0), "#d8ceb0", 0.5, 0.5)
    for v in (-4.4, -2.0, 3.4, 4.6):  # 얼굴을 덮으며 자라는 힘줄
        c.line(at_(4.8, v), at_(-3.6 + abs(v) * 0.5, v * 0.7), "#a83a4a", 0.6)
    c.turned = hold


def monster():
    """30일 3단계: 턱이 가슴까지 찢어지고, 삼킨 생존자들이 살 속에 비치는 괴물"""
    red = Mat("#84303a", layers(folds(1.7, -1.2), stains(0.25)), seed=195)
    bone = Mat("#d8ccae", stains(0.14))

    def more(m, seed):
        c, s, h = m.c, m.shoulder, m.hip
        for k in range(6):  # 등을 찢고 나온 갈비뼈와 척추
            a = 3.55 + k * 0.33
            o = (s[0] - 7 - k * 0.6, s[1] + 1 + k * 5)
            q = polar(o, a, 15 + (k * 5 % 4) * 4)
            q2 = polar(q, a - 0.7, 8 + (k % 2) * 5)
            c.limb(o, q, 2.9, 1.9, bone if k % 2 else red)
            c.limb(q, q2, 1.8, 0.4, bone)
        for k, (n, b) in enumerate(((13, -0.95), (11, -1.35))):  # 등에서 뻗어 나온 희생자의 팔
            o = (s[0] - 14, s[1] + 13 + k * 13)
            sk = Mat("#9a937e" if k else "#a08c7a", rotten(0.2), seed=seed + k)
            w = 0.12 * math.sin(m.hip[1] * 3 + k * 2 + m.legs[0][0][0] * 0.4)
            e = polar(o, b + w, n)
            f = polar(e, b - 0.7 + w, n * 0.9)
            c.limb(o, e, 2.8, 2.2, sk)
            c.limb(e, f, 2.2, 1.7, sk)
            side_hand(c, f, b - 0.8 + w, 3.0, sk, 0.2, False)

    def mouth(m, seed, i):
        c = m.c
        x, y = m.skull
        g = 5.0 if i in (8, 9) else 0.0
        flesh = Mat("#8c4a52", layers(rotten(0.3), torn(FLESH, 0.3)), seed=seed)
        dark = Mat("#180308", spread=0.6)
        # 길게 늘어난 머리뼈: 가죽이 벗겨져 뒤통수는 근육, 앞은 뼈
        c.limb((x - 5, y - 4), (x + 4, y - 1), 8.4, 6.0, red)
        c.limb((x - 2, y - 7), (x + 6, y - 3.4), 5.2, 4.0, bone)
        c.line((x - 5, y - 9), (x - 1, y - 3), "#5a4a40", 0.6)
        c.line((x - 1, y - 3), (x - 4, y + 1), "#5a4a40", 0.6)
        c.limb((x + 4, y - 2), (x + 12, y + 1), 3.6, 2.3, flesh)  # 벗겨진 콧등과 위턱
        c.dot(x + 11.5, y - 0.6, "#1c0308", 1.5, 1)
        # 텅 빈 눈구멍과, 신경에 매달려 튀어나온 눈알
        c.limb((x + 1.0, y - 4.0), (x + 2.0, y - 3.6), 2.7, 2.4, dark, False)
        c.line((x + 1.4, y - 1.8), (x + 1.0, y + 4), "#8a1a26", 0.8)
        ex, ey = x + 6.4, y - 5.0
        c.limb((ex, ey), (ex + 0.6, ey), 3.1, 3.0, Mat("#1c0308", spread=0.6), False)
        c.limb((ex + 0.6, ey - 0.4), (ex + 1.2, ey - 0.3), 2.7, 2.6, Mat("#e8dcc0", spread=0.45), False)
        c.dot(ex + 1.6, ey - 1.0, "#d02818", 1.5, 1.5)
        c.dot(ex + 2.0, ey - 0.6, "#120408", 0.5, 1)
        c.line((ex - 1.4, ey - 1.6), (ex + 0.8, ey - 0.6), "#c03038", 0.5)
        c.line((ex - 1.2, ey + 1.0), (ex + 0.8, ey + 0.4), "#c03038", 0.5)
        # 가슴까지 찢어져 매달린 아래턱
        j0, j1 = (x - 2, y + 7), (x + 8 - g * 0.3, y + 21 + g)
        c.poly([(x - 4, y + 2), (x + 9, y + 2), (j1[0] + 1, j1[1] - 3), (x + 1, y + 20 + g)], dark, 0.5)
        c.limb((x - 1, y + 9), (x + 4, y + 17 + g * 0.8), 3.2, 1.5, Mat("#a83a48", folds(1.4)))  # 늘어진 혀
        c.limb((x + 4, y + 17 + g * 0.8), (x + 9, y + 25 + g), 1.6, 0.6, Mat("#a83a48", folds(1.4)))
        c.limb(j0, (x + 1, y + 18 + g * 0.8), 2.6, 2.4, flesh)
        c.limb((x + 1, y + 18 + g * 0.8), j1, 2.6, 2.2, bone)
        for k, (u, n, r) in enumerate(((3.0, 5.2, 0.9), (4.8, 3.0, 0.7), (6.4, 6.0, 1.0), (8.4, 3.6, 0.7), (10.2, 5.0, 0.9), (12.0, 2.6, 0.6))):  # 들쭉날쭉한 윗니
            c.limb((x + u, y + 1.6), (x + u - 0.6 + (k % 3) * 0.6, y + 1.6 + n), r, 0.3, bone, False)
        for k, (t, n) in enumerate(((0.1, 3.0), (0.35, 5.0), (0.6, 2.6), (0.82, 4.6), (1.0, 3.4))):  # 아랫니
            px, py = x + 1 + (j1[0] - x - 1) * t, y + 17 + g * 0.8 + (j1[1] - y - 17 - g * 0.8) * t - 1.4
            c.limb((px, py), (px + 0.4 - (k % 2) * 1.4, py - n), 0.85, 0.3, bone, False)
        for k in range(4):  # 찢어진 볼에 남은 살 가닥
            c.limb((x - 2 + k * 2.6, y + 2), (x + 0 + k * 2.2, y + 11 + g * 0.6 + (k % 2) * 3), 0.75, 0.45, Mat("#b8485a"), False)
        c.line((x + 7, y + 22 + g), (x + 7.4, y + 27 + g), "#8a1a26", 0.6)

    def flesh_(m, seed, i):
        c = m.c
        s, h = m.shoulder, m.hip
        x, y = (s[0] + h[0]) / 2, (s[1] + h[1]) / 2
        beat = 0.35 * math.sin(i / WALK * math.tau * 2)
        c.limb((s[0] - 3, s[1] + 2), (x - 5, y + 4), 12.0, 9.5, red)  # 벗겨진 등과 옆구리
        rag = Mat("#b8bab2", layers(folds(3), stains(0.5), torn(FLESH, 0.3)), spread=0.6, seed=seed)  # 찢어진 가운 조각
        c.poly([(s[0] - 15, s[1] - 1), (s[0] - 7, s[1] - 6), (s[0] - 7, s[1] + 5), (s[0] - 11, s[1] + 13), (s[0] - 15, s[1] + 9)], rag, 0.5)
        c.poly([(h[0] - 13, h[1] - 6), (h[0] - 4, h[1] - 5), (h[0] - 7, h[1] + 12), (h[0] - 10, h[1] + 6), (h[0] - 14, h[1] + 15)], rag, 0.45)
        c.limb((x + 5, y - 5), (x + 5, y + 6), 7.4, 6.6, Mat("#240610", spread=0.8))  # 벌어진 가슴 속
        c.limb((x + 4, y - 2), (x + 6, y + 1), 3.6 + beat, 2.8 + beat, Mat("#c8382e", stains(0.3), spread=0.7))
        for k in range(5):  # 바깥으로 꺾여 벌어진 갈비
            yy = y - 10 + k * 4.6
            c.limb((x - 1.5, yy + 1), (x + 6 + (k % 2) * 2, yy - 2.4), 1.5, 1.2, bone)
            c.limb((x + 6 + (k % 2) * 2, yy - 2.4), (x + 12.5 - k * 0.5, yy + 2.2), 1.2, 0.4, bone)
        buried_face(c, (x - 7, y - 6), -0.5 + beat * 0.2, "#a8987e", seed + 5, 1.05)
        buried_face(c, (h[0] - 2, h[1] - 9), 0.7 - beat * 0.2, "#9c8a78", seed + 6, 0.95)
        for k in range(6):  # 배에서 늘어진 창자와 핏줄
            t = k / 5
            q = (h[0] - 1 + k * 2.6, h[1] - 4 + (k * 3 % 4))
            sw = math.sin(i / WALK * math.tau * 2 + k * 1.3) * (1.6 + t)
            e = (q[0] + 1.6 + sw * 0.6, q[1] + 8 + (k * 5 % 3) * 2)
            f = (e[0] + sw, e[1] + 6 + (k * 7 % 4) * 2.4)
            thick = 1.9 if k % 2 == 0 else 0.9
            mt = Mat("#b05a66" if k % 2 == 0 else "#7c1c2a", folds(1.5, -0.9))
            c.limb(q, e, thick, thick * 0.9, mt)
            c.limb(e, f, thick * 0.9, 0.5, mt)
    zombie_rows([dict(seed=191, skin="#8a5054", shirt="#7c4a50", pants="#74424a", boot="#8a5a58", hair=None)], "final3.png",
                plan=dict(thigh=24, shin=23, torso=44, uarm=30, farm=33, neck=5, head=(8, 9), rthigh=(9.6, 6.0), rshin=(6.4, 3.6), chest=17, waist=10,
                          rarm=(8.5, 5.4), rfarm=(7.2, 4.4), foot=14, hand=7.6, beef=True),
                size=(240, 200), origin=(115, 196), bare_arm=True, lean=0.42, stride=0.5, lift=0.7, knee=0.4, head_lean=0.12, before_body=more, on_body=flesh_, on_head=mouth, face=False,
                arm=0.6, fore=0.8, arm2=0.2, fore2=0.5, rot=0.42)


# --- 총을 든 팔 ---------------------------------------------------------
# 무기와 팔을 따로, 5도마다 한 바퀴 미리 그려 둔다. holds.gd 가 자세에 맞춰 이어 붙인다.

STEPS = 72
STEEL = Mat("#4a4e5c", spread=0.75)
LIGHT_STEEL = Mat("#8a90a0", spread=0.6)
BLACK = Mat("#2a2b34", spread=0.9)
WOOD = Mat("#7a4a2c", folds(3, -0.7))
OLIVE = Mat("#59603f")
WHITE = Mat("#b8bcc8")
RED = Mat("#a03426")
BRASS = Mat("#c09040")


HERO_ARM, COP_ARM = SLEEVE, (COP_SLEEVE, COP_FORE)


class Hold:
    """u는 총구 쪽, v는 아래쪽"""

    def __init__(self, c, a, grip=(0.0, 0.0)):
        self.c, self.cos, self.sin, self.grip, self.push = c, math.cos(a), math.sin(a), grip, 0.0

    def at(self, u, v):
        """grip은 돌아가는 중심(어깨에서 잰 자리), push는 무기를 앞으로 내민 거리"""
        u += self.push
        return (self.grip[0] + u * self.cos - v * self.sin, self.grip[1] + u * self.sin + v * self.cos)

    def q(self, u0, v0, u1, v1, mat, light=0.4):
        self.c.poly([self.at(u0, v0), self.at(u1, v0), self.at(u1, v1), self.at(u0, v1)], mat, light)

    def bar(self, u0, v0, u1, v1, r, mat):
        self.c.limb(self.at(u0, v0), self.at(u1, v1), r, r, mat, False)

    def arm(self, u, v, sleeve, off=0.0):
        s = (off, 0.0)
        h = self.at(u, v)
        dx, dy = h[0] - s[0], h[1] - s[1]
        n = min(math.hypot(dx, dy), 18.8)
        bend = math.acos(max(-1, min(1, n / 19.0)))
        a = math.atan2(dy, dx)
        best = max((a + bend, a - bend), key=math.sin)  # 팔꿈치는 아래로
        e = (s[0] + math.cos(best) * 9.5, s[1] + math.sin(best) * 9.5)
        upper, fore = sleeve if isinstance(sleeve, tuple) else (sleeve, sleeve)
        self.c.limb(s, e, 2.6, 2.1, upper)
        self.c.limb(e, h, 2.1, 1.7, fore)
        self.c.limb(h, h, 1.9, 1.9, GLOVE)


# 이름: (뒷손 자리, 앞손 자리). 그림은 weapons.py 에 있다
GUNS = {
    "pistol": ((16, 3), (16, 3)), "smg": ((18, 3), (11, 3)), "bow": ((17, 0), (6, 0)),
    "shotgun": ((18.5, 2), (9, 2)), "rifle": ((18.5, 2), (10.5, 3)), "flame": ((18, 1), (6, 3)),
    "sniper": ((18, 2), (11, 3)), "rpg": ((18, 3), (11, 3)), "lmg": ((18.5, 1), (9, 3)), "laser": ((18, 2), (13, 4)),
    "tesla": ((18, 2), (11.5, 4)), "breaker": ((18.5, 3), (13.5, 4)),
    "spear": ((9, 0), (-9, 0)), "hammer": ((23, 0), (11, 0)),
    "knife": ((9, 5), (15, 0)), "bat": ((16, 0), (12, 0)), "axe": ((25, 0), (13, 0)),
    "katana": ((17, 0), (12, 0)), "saw": ((18, -6), (11, 3)), "shield": ((18, 6), (18, -2)),
    "rpg_empty": ((18, 3), (11, 3)), "bow_empty": ((17, 0), (12, 4)),
}
EVOLVED = {
    "pistol2": ((20, -2), (14, 5)), "smg2": ((22, 3), (11, 3)), "bow2": ((18.5, 0), (6, 0)),
    "shotgun2": ((18.5, 3), (9, 3)), "rifle2": ((18.7, 3.4), (10, 3)), "flame2": ((18, 1), (6, 3)),
    "sniper2": ((18.5, 3), (15, 5)), "rpg2": ((18, 5), (10.5, 5)), "lmg2": ((21.2, 11.5), (2.4, 9.5)),
    "laser2": ((18.5, 3.4), (13, 5.4)), "tesla2": ((18.5, 2), (11.5, 5)), "breaker2": ((18.5, 4), (13.5, 5.4)),
    "spear2": ((9, 0), (-9, 0)), "hammer2": ((23, 0), (11, 0)), "knife2": ((17.5, -6), (15, 0)),
    "bat2": ((16, 0), (12, 0)), "axe2": ((25, 0), (13, 0)), "katana2": ((17, 0), (12, 0)),
    "saw2": ((18, -8), (10, 3)), "shield2": ((18, 6), (18, -2)),
    "rpg2_empty": ((18, 5), (10.5, 5)), "bow2_empty": ((18.5, 0), (12, 4)),
}
GUNS.update(EVOLVED)
GUN_NAMES = ("pistol", "smg", "bow", "shotgun", "rifle", "flame", "sniper", "rpg", "lmg", "laser", "tesla", "breaker")
TURNS = ["lmg2_t%d" % i for i in range(4)]  # 도는 총열


ITEM_MID = 27.0  # 무기 그림의 가운데가 놓이는 u


def items():
    """손에 드는 무기. 한 장씩만 두고 게임에서 겨눈 만큼 돌린다. 칸 차례는 ITEMS 와 같다"""
    row = []
    for name in [*GUNS, *TURNS]:
        mid = 20.5 if name.startswith("spear") else ITEM_MID
        f = weapons.drawn(name)
        im = f.rgba()
        big = Image.new("RGBA", (80 * armory.S, 80 * armory.S))
        big.paste(im, (round((40 - mid + f.u0) * armory.S), round((40 + f.v0) * armory.S)))
        row.append(armory.shrink(big, (80 * K, 80 * K), 48))
    sheet([row], "items.png")


def drops():
    """장전하며 바닥에 떨어뜨리는 탄창과 탄피. 칸 차례는 DROPS 와 같다"""
    row = []
    for draw in weapons.DROPS.values():
        f = armory.Forge((-20, -20, 20, 20), 7)
        draw(f)
        row.append(armory.shrink(f.rgba(), (40 * K, 40 * K), 24))
    sheet([row], "drops.png")


def limbs():
    """위팔, 아래팔+손. 소매마다 네 줄: 위팔 테두리, 아래팔 테두리, 위팔, 아래팔"""
    rows = []
    for sleeve in (HERO_ARM, COP_ARM, SUIT):
        upper, fore = sleeve if isinstance(sleeve, tuple) else (sleeve, sleeve)
        full, bare = [[], []], [[], []]
        for i in range(STEPS):
            a = math.radians(i * 5)
            e = (math.cos(a) * 9.5, math.sin(a) * 9.5)
            for k in range(2):
                c = Canvas(32, 32, 16, 16)
                if k == 0:
                    c.limb((0, 0), e, 2.6, 2.1, upper)
                else:
                    c.limb((0, 0), e, 2.1, 1.7, fore)
                    c.limb(e, e, 1.9, 1.9, GLOVE)
                full[k].append(c.image())
                bare[k].append(c.image(False))
        rows += full + bare
    sheet(rows, "limbs.png")


def i_mine(c):
    c.poly([(-9, 1), (9, 1), (13, 5), (13, 9), (-13, 9), (-13, 5)], OLIVE, 0.5)
    c.poly([(-5, -3), (5, -3), (5, 1), (-5, 1)], STEEL, 0.5)
    c.dot(-1, -5, "#ff4030", 3, 2)


def i_bar(c, broken=False):
    for x in (-13, 9):
        c.poly([(x, -14 if not broken else -4), (x + 5, -14), (x + 5, 21), (x, 21)], WOOD, 0.4)
    c.poly([(-19, -9), (19, -12), (19, -5), (-19, -2)], Mat("#8a5a34"), 0.6)
    if not broken:
        c.poly([(-19, 0), (19, 3), (19, 10), (-19, 7)], Mat("#7a4a2c"), 0.6)
    for y in (-7, 5) if not broken else (-7,):
        for x in (-11, 11):
            c.dot(x, y, "#c8ccd8")
    for x in (-16, -5, 6, 16):
        c.line((x, -10), (x + 2, -17), "#b8bcc8")


def held():
    """좀비가 들고 나오는 무기. 손잡이가 칸의 가운데고, 15도마다 한 칸씩 그려 둔다. 줄 차례는 data.gd 의 FOE_ARMS 와 같다"""
    def pan(h):
        h.bar(-3, 0, 9, 0, 1.1, BLACK)
        h.c.limb(h.at(15, 0), h.at(15.4, 0), 6.0, 6.0, Mat("#4a4c56", spread=0.9))
        h.c.limb(h.at(15, 0), h.at(15.4, 0), 4.2, 4.2, Mat("#30323a", spread=0.7), False)

    def crowbar(h):
        red = Mat("#b03a2c", spread=0.8)
        h.bar(-5, 0, 18, 0, 1.2, red)
        h.bar(18, 0, 21, 3, 1.2, red)
        h.bar(21, 3, 20, 5.5, 1.0, LIGHT_STEEL)

    def club(h):
        h.bar(-4, 0, 6, 0, 1.2, BLACK)
        h.bar(6, 0, 14, 0, 1.7, WOOD)
        h.bar(14, 0, 24, 0, 2.6, WOOD)
        for u in (15, 19, 23):
            h.c.line(h.at(u, -4), h.at(u, 4), "#c8ccd8")  # 박힌 못

    def baton(h):
        h.bar(-4, 0, 5, 0, 1.3, BLACK)
        h.bar(5, 0, 21, 0, 1.4, Mat("#3a3e4a", spread=1.0))
        h.bar(3, 0, 3, 4, 1.1, BLACK)

    def fireaxe(h):
        h.bar(-8, 0, 21, 0, 1.2, Mat("#b8944a"))
        h.c.poly([h.at(15, -2), h.at(21, -2), h.at(23, 8), h.at(13, 8)], RED, 0.6)
        h.c.poly([h.at(13, 7), h.at(23, 7), h.at(23.5, 9.5), h.at(12.5, 9.5)], LIGHT_STEEL, 0.7)
        h.c.poly([h.at(16, -2), h.at(20, -2), h.at(18, -7)], LIGHT_STEEL, 0.6)

    def dagger(h):
        h.bar(-3, 0, 3, 0, 1.3, OLIVE)
        h.q(3, -2.6, 4.4, 2.6, BLACK)
        h.c.poly([h.at(4, -1.6), h.at(12, -1.6), h.at(16, 0.8), h.at(4, 1.5)], LIGHT_STEEL, 0.7)
    rows = []
    for f in (pan, crowbar, club, baton, fireaxe, dagger):
        row = []
        for i in range(24):
            c = Canvas(60, 60, 30, 30)
            f(Hold(c, math.radians(-180 + i * 15)))
            row.append(c.image())
        rows.append(row)
    sheet(rows, "held.png")


def props():
    """밤마다 까는 것: 바리케이드, 부서져 가는 바리케이드, 지뢰"""
    out = []
    for f in (i_bar, lambda c: i_bar(c, True), i_mine):
        c = Canvas(40, 48, 20, 22 if f is not i_mine else 36)
        f(c)
        out.append(c.image())
    sheet([out], "props.png")


ICON = (64, 56)  # 상점 그림 한 칸의 크기


def pieces():
    """칸에 맞춰 놓는 설치물 조각: 바리케이드(멀쩡, 상함, 무너지기 직전)와 철조망 두 가지. 앞뒤로 이어 놓아도 무늬가 맞는다"""
    row = []
    step = 100 / 24  # 네 줄이 두 칸(33.3)에 딱 들어간다
    tones = ["#7c6a4e", "#70604a", "#887254", "#6a5c46"]
    for hurt in range(3):
        c = Canvas(72, 84, 34, 58)
        rnd = random.Random(9)
        for j in range(4):
            y = -14.6 + j * step * 2
            gone = hurt == 1 and j == 1 or hurt == 2 and j != 3
            stack = [(-6.5, 0), (5.5, 0)] + ([] if gone else [(-0.5, 1)]) + ([(-3.0, 2)] if not gone and not hurt else [])
            for x, k in stack:
                x += (j % 2) * 2.5 - 1.2
                mt = Mat(tones[rnd.randrange(4)], lambda u, v, n, sd: [(np.abs(v + 2.4) < 0.35, None, 1), (np.mod(u + 7, 3.4) < 0.4, None, -0.8), (blotch(u, v, 3, sd) > 0.72, None, -0.9)], seed=j * 5 + k)
                yy = y - 2.2 - k * 5.0
                c.limb((x - 4.4, yy + rnd.uniform(-0.4, 0.4)), (x + 4.4, yy + rnd.uniform(-0.4, 0.4)), 3.4, 3.4, mt)
                c.limb((x + 7.2, yy - 0.4), (x + 8.4, yy - 0.8), 1.4, 1.0, mt)  # 묶은 주둥이
                c.line((x + 6.6, yy - 1.8), (x + 6.8, yy + 1.6), "#d8c8a0", 0.6)
            if j in (0, 2) and not (hurt == 2 and j == 0):  # 비스듬히 박아 묶은 말뚝
                wood = Mat("#7a5636", lambda u, v, n, sd: [(np.abs(v) < 0.3, None, -0.8), (u > n - 6, ramp("#c09a64"), 0)], seed=j)
                c.limb((9, y + 1), (-13, y - 22), 1.9, 1.3, wood, False)
                far = 14 if hurt else 20
                c.limb((-12, y + 1), (far - 2, y - 21 + (20 - far)), 2.0, 1.7, wood)
                c.limb((far - 2, y - 21 + (20 - far)), (far + 4, y - 26.5 + (20 - far)), 1.7, 0.3, wood, False)
                for k in range(4):
                    c.line((-1.6 + k, y - 14.5), (1.4 + k, y - 8.6), "#b8aa88" if k % 2 else "#8c8064", 0.6)
        if hurt < 2:  # 말뚝 사이의 가시철사. 위아래 조각과 이어진다
            last = None
            for k in range(35 if not hurt else 18):
                p = (14 + 2.2 * math.sin(k / 34 * math.tau * 2), -17 + k - 17 + 1.6 * math.cos(k / 34 * math.tau * 3))
                if last:
                    c.line(last, p, "#8a909e", 0.6)
                    if k % 5 == 2:
                        c.line((p[0] - 1.4, p[1] - 1), (p[0] + 1.4, p[1] + 1), "#c8ccd8", 0.5)
                last = p
        for k in range(4 + hurt * 5):
            c.dot(rnd.uniform(-8, 14), rnd.uniform(-20, 14), "#5a161e", rnd.choice((1, 1.5, 2)), rnd.choice((0.5, 1)))
        row.append(c.image())
    for v in range(2):
        c = Canvas(72, 84, 34, 58)
        rnd = random.Random(31 + v)
        for j in range(5):
            y = -16 + j * step * 1.65
            for x in (-12, 11):
                x += rnd.uniform(-1.5, 1.5) + (j % 2) * 2
                tilt = rnd.uniform(-0.25, 0.25)
                last = None
                for t in range(27):
                    a = t / 26 * math.tau
                    px, py = math.cos(a) * 11.5, math.sin(a) * 7.6
                    p = (x + px + py * tilt, y - 7.6 + py + px * tilt * 0.4)
                    if last:
                        near = math.sin(a) > 0
                        c.line(last, p, "#8a909e" if near else "#444854", 0.6)
                        if near and t % 4 == 1:
                            c.dot(p[0], p[1] - 0.5, "#d4d8e4", 0.5, 0.5)
                    if t % 4 == 2:
                        c.line((p[0] - 1.1, p[1] - 1.1), (p[0] + 1.1, p[1] + 1.1), "#b8bcca" if math.sin(a) > 0 else "#5a5e6c", 0.5)
                    last = p
            if j == 2:
                wood = Mat("#6a4a30", folds(2, -0.7), seed=v)
                x = -4 if v else 6
                c.limb((x - 6, y + 2), (x + 5, y - 17), 1.5, 1.2, wood)
                c.limb((x + 6, y + 2), (x - 5, y - 17), 1.5, 1.2, wood)
                c.line((x - 1.4, y - 8), (x + 1.4, y - 6), "#b8aa88", 0.8)
        q = (rnd.uniform(-14, 8), rnd.uniform(-14, 4))  # 걸린 천 조각과 피
        c.poly([q, (q[0] + 7, q[1] + 1.5), (q[0] + 5.5, q[1] + 6), (q[0] + 7.5, q[1] + 11), (q[0] + 3, q[1] + 8), (q[0] + 0.5, q[1] + 12)], Mat(["#6a3a38", "#4c5668"][v], layers(folds(2), stains(0.4))), 0.5)
        row.append(c.image())
    sheet([row], "pieces.png")


def pet_icon(im):
    """동료 그림을 칸 가운데에 놓는다"""
    im = im.crop(im.getbbox())
    out = Image.new("RGBA", (ICON[0] * K, ICON[1] * K))
    z = min(2, int(min(out.width / im.width, out.height / im.height)))
    if z > 1:
        im = im.resize((im.width * z, im.height * z), 0)
    out.paste(im, ((out.width - im.width) // 2, (out.height - im.height) // 2))
    return out


def icons():
    """상점에 보이는 물건 그림"""
    names = [n for n in GUNS if "_" not in n] + list(weapons.GEAR)
    out = many([(weapons.shop_icon, (n,)) for n in names])
    pets = {"crow": (1, 0), "boar": (STEP, 0), "owl": (1, 0), "survivor": (STEP, 34)}
    for n, (i, tall) in pets.items():
        cols, _, _, nums = TABLE[n]
        x, y, w, h, _, _ = nums[i * 6:i * 6 + 6]
        out.append(pet_icon(Image.open(ART / (n + ".png")).convert("RGBA").crop((x, y, x + w, y + (tall * K if tall else h)))))
    sheet([out], "icons.png")
    return names + list(pets)


def muzzles():
    """총마다 총구의 한가운데 [u, v]. 그림에서 가장 앞으로 나온 끝을 찾는다. 쌍권총은 두 곳이다"""
    out = {}
    for name in GUNS:
        if name.split("2")[0].split("_")[0] not in GUN_NAMES or "_" in name:
            continue
        f = weapons.drawn(name)
        ys, xs = np.nonzero(f.a)
        tip = xs.max()
        if name == "pistol2":  # weapons.py 에서 두 총을 놓은 자리
            out[name] = [(30.0, -8.2), (26.0, 0.4)]
        else:
            end = ys[xs > tip - armory.S * 0.8]
            out[name] = [(round(float(tip) / armory.S + f.u0, 1), round(float(end.min() + end.max()) / 2 / armory.S + f.v0, 1))]
    return out


def write_hits():
    out = ["class_name Hitbox", "extends RefCounted", "## tools/gen_sprites.py 가 그림에서 뽑아 만든 파일. 손으로 고치지 않는다.",
           "## 그림의 줄(옷차림)마다, 칸마다 [머리, 몸통, 다리]. 발끝이 (0, 0)이고 오른쪽을 본다. 몸집이 같은 줄은 함께 쓴다.", ""]
    seen, parts = {}, []
    for name, rows in HIT.items():
        used = []
        for frames in rows:
            text = "\n".join("\t[%s]," % ", ".join("Rect2(%s, %s, %s, %s)" % b for b in f) for f in frames)
            if text not in seen:
                seen[text] = "_P%d" % len(seen)
                out.append("const %s := [\n%s\n]" % (seen[text], text))
            used.append(seen[text])
        parts.append('\t"%s": [%s],' % (name, ", ".join(used)))
    out += ["const PARTS := {", *parts, "}",
            "## 동작마다 몇 번째 칸부터인지. cycles: 걸음새 한 바퀴에 나아가는 거리(px)", "const SETS := {"]
    out += ['\t"%s": {%s},' % (name, ", ".join('"%s": %s' % (k, v) for k, v in s.items())) for name, s in SETS.items()]
    out += ["}", "## 좀비가 무기를 쥔 손: 줄마다, 칸마다 (x, y, 각도)", "const HANDS := {"]
    for name, rows in ((n, HANDS[n]) for n in ("walker", "walker_g2", "armor", "fused")):
        out.append('\t"%s": [' % name)
        for frames in rows:
            out.append("\t\t[%s]," % ", ".join("Vector3(%s, %s, %s)" % f for f in frames))
        out.append("\t],")
    out += ["}", "const ITEMS := [%s]" % ", ".join('"%s"' % n for n in [*GUNS, *TURNS]),
            "## 무기마다 두 손이 잡는 자리 [뒤쪽 팔, 앞쪽 팔]. x는 총구 쪽, y는 아래쪽", "const GRIPS := {%s}" % ", ".join('"%s": [Vector2(%s, %s), Vector2(%s, %s)]' % (n, *b, *f) for n, (b, f) in GUNS.items()),
            "## 총구의 한가운데 (총의 원점에서). 쌍권총은 두 곳", "const MUZZLES := {%s}" % ", ".join('"%s": [%s]' % (n, ", ".join("Vector2(%s, %s)" % p for p in v)) for n, v in muzzles().items()),
            "const DROPS := [%s]" % ", ".join('"%s"' % n for n in weapons.DROPS),
            "const ICONS := [%s]" % ", ".join('"%s"' % n for n in icons()), ""]
    (Path(__file__).resolve().parent.parent / "scripts" / "hitbox.gd").write_text("\n".join(out))


if __name__ == "__main__":
    hero()
    survivor()
    flyer("crow.png", "#2f3040", "#1f1f2c", "#6a6a72", "#f0e8d0")
    flyer("owl.png", "#7a5c40", "#5a432e", "#d8a040", "#ffd050", True)
    boar()
    zombies()
    dog()
    bird()
    giant()
    brutes()
    fused()
    shade()
    rescuer()
    half()
    monster()
    items()
    drops()
    limbs()
    held()
    props()
    pieces()
    write_hits()
    write_table(Path(__file__).resolve().parent.parent / "scripts" / "cells.gd", "Cells", "tools/gen_sprites.py 가 만든 그림의 자리표. 손으로 고치지 않는다.")
