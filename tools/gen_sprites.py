"""주인공, 좀비, 보스 그림을 만들어 art/*.png 로 저장한다. 실행: python3 tools/gen_sprites.py

사람은 머리 1 : 전체 약 7 비율이다. 칸 순서: 0~7 걷기, 8 공격 준비, 9 공격, 10 쓰러진 자세.
"""
import math
import random
import sys
import multiprocessing
import deaths
import os
from pathlib import Path

from PIL import Image

import numpy as np

import apes
import armory
import doctor
import half
from sculpt import Beast, tinted
import giants
import birds
import collapse
import friends
import weapons
from pixel import ART, K, TABLE, Canvas, Mat, blotch, noise, over, pack, ramp, rgb, sheet, write_table

FLESH = ramp("#8c2f35")
BLOOD = ramp("#6d1019")
BONE = ramp("#cfc3a2")
DARK = ramp("#1a1820")
GRIME = ramp("#6e4a30")


# --- 무늬 -------------------------------------------------------------

def stains(amount=0.35, color=BLOOD, size=3.5):
    def f(u, v, n, seed):
        return [(blotch(u, v + 40, size, seed) > 1 - amount, color, -0.4)]
    return f


MUSCLE = ramp("#a2343a")
SINEW = ramp("#c9b098")


def torn(skin, amount=0.28):
    """찢어진 옷: 위쪽 가장자리는 천의 그늘, 아래쪽은 말려 올라간 밝은 실밥, 속에는 살과 근육 결이 보인다. 얼룩은 단 쪽으로 갈수록 짙다"""
    def f(u, v, n, seed):
        def hole(u, v):
            return blotch(u + 9, v + 30, 4.3, seed + 3)
        t = 1 - amount
        b = hole(u, v)
        inside = b > t
        deep = b > t + 0.09
        grain = (np.floor(v * 1.5 + 40) % 2 < 1)
        mud = blotch(u + 40, v + 11, 3.0, seed + 6) + 0.32 * np.clip(u / max(1.0, n) - 0.62, 0, 1)
        return [(mud > 0.88, GRIME, 0.0), (~inside & (hole(u - 1.0, v) > t), None, 1.3), (~inside & (hole(u + 1.0, v) > t), None, -1.9),
                (inside, skin, 0.0), (deep, MUSCLE, 0.2), (deep & grain, MUSCLE, -1.1), (inside & ~deep & (hole(u + 1.0, v) <= t), skin, -1.6)]
    return f


def rotten(amount=0.26):
    def f(u, v, n, seed):
        b = blotch(u + 5, v + 20, 2.6, seed + 1)
        web = np.abs(blotch(u + 3, v + 9, 4.4, seed + 12) - 0.5)
        speck = noise(np.floor(u), np.floor(v), seed + 17)
        return [(blotch(u, v, 5, seed + 8) > 0.62, None, -0.9), (web < 0.035, GRIME, -0.4), (speck > 0.94, None, -1.1), (b > 1 - amount, FLESH, 0)]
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


def tailor(kind):
    """바느질: 단은 접혀 두 겹이고, 옆선에 박음질이 지나가고, 팔꿈치와 무릎에는 주름이 몰린다"""
    def f(u, v, n, seed):
        out = []
        if kind != "shirt":
            out += [(u > n - 1.0, None, 0.9), ((u > n - 2.2) & (u <= n - 1.0), None, -1.3)]  # 단
            for at, way in ((0.6, 0.8), (n - 3.4 if kind == "pants" else n - 2.6, -0.8)):  # 관절에 몰린 주름 두 줄
                w = u + v * way
                out += [((np.abs(w - at) < 0.5) & (v * way < 0.6), None, -1.3), ((np.abs(w - at - 1.1) < 0.5) & (v * way < 0.6), None, 0.7)]
        if kind == "pants":
            out += [((np.abs(v + 0.4) < 0.5) & (np.floor(u) % 3 < 2), None, -0.9)]
        if kind == "shirt":
            w = u * 0.8 - v
            out += [((np.abs(w - n * 0.55) < 0.55) & (v < 2), None, -1.2), ((np.abs(w - n * 0.55 + 1.2) < 0.55) & (v < 2), None, 0.7),
                    ((np.abs(w - n * 0.98) < 0.55) & (v < 1), None, -1.1), ((np.abs(w - n * 0.98 + 1.2) < 0.55) & (v < 1), None, 0.6)]
        return out
    return f


def rags(m, s, cloth, sleeve):
    """몸에서 뜯겨 늘어진 것: 셔츠 밑단의 천 조각, 소매 끝의 실밥, 입에서 가슴으로 흘러내린 피"""
    c, seed = m.c, s.get("seed", 1)
    sway = (m.legs[0][1][0] - m.legs[1][1][0]) * 0.07
    hx, hy = m.hip
    w = m.p["waist"]
    for k, (x, long) in enumerate(((-0.8, 3.4), (-0.15, 2.2), (0.55, 4.2))):
        if noise(k, seed, 3) > 0.25:
            x0 = hx + x * w
            c.poly([(x0 - 1.3, hy + 0.6), (x0 + 1.3, hy + 0.6), (x0 + 0.4 - sway, hy + 1.4 + long)], cloth, 0.5)
    fx, fy = m.neck
    sx, sy = m.shoulder
    for k in range(2):
        a = (fx + 1.6 + k * 2.2, fy + 0.8 + k * 0.7)
        long = 2.0 + 6.0 * noise(k + 5, seed, 1)
        c.line(a, (a[0] + (hx - sx) * long / 18.0, a[1] + long), "#7a141c" if k % 2 else "#a01c24", 1)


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


SPINE = []  # 주인공이 서고 걷고 뛰는 칸마다 어깨 x, y, 골반 x, y
HANDS = {}  # 무기를 쥘 앞손: 그림마다 줄마다 칸별 (x, y, 무기 각도). 각도는 오른쪽이 0, 아래가 양수
EYES = {}  # 불이 꺼져도 보이는 눈: 칸마다 [가까운 눈, 먼 눈]
SETS = {}  # 그림마다 동작별 칸 차례. zombie.gd 의 frame() 이 읽는다
HIT = {}  # 그림마다 칸별 [머리, 몸통, 다리] 네모 (x, y, w, h). 발끝이 (0, 0)


def box(x0, y0, x1, y1):
    x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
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
    point = None  # 누운 자세에서 발끝이 향하는 쪽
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

    def leg(self, i, pants, boot, shoe=True, pair=False):
        """pair: 두 발이 겹칠 때 한 덩어리로 보이지 않게, 뒤쪽 발은 조금 위에 어둡게, 앞쪽 발은 윤곽을 둘러 그린다"""
        c, p = self.c, self.p
        knee, ankle, a = self.legs[i]
        if pair:
            near = max(0.0, 1.0 - abs(self.legs[0][1][0] - self.legs[1][1][0]) / (p["foot"] * 1.5)) * (abs(self.legs[0][1][1] - self.legs[1][1][1]) < 3)
            if i == 1:
                up = 2.0 * min(1.0, near * 1.6)
                knee, ankle = (knee[0], knee[1] - up * 0.5), (ankle[0], ankle[1] - up)
                if near > 0:
                    boot = Mat("#24211f", spread=0.8)
            elif near > 0:
                rr = p["rshin"][1]
                q = min(0.0, a) * 0.6
                c.limb((ankle[0] - p["foot"] * 0.22, ankle[1] - 0.2), (ankle[0] + math.cos(q) * p["foot"] * 0.85, ankle[1] - math.sin(q) * p["foot"] * 0.5), rr * 1.02 + 0.8, rr * 0.8 + 0.8, Mat("#0d0c10", spread=0.1))
        hip = (self.hip[0] + (0.6 if i == 0 else -0.6), self.hip[1])
        c.limb(hip, knee, *p["rthigh"], pants)
        c.limb(knee, ankle, *p["rshin"], getattr(self, "shin", None) or pants)
        toe_a = min(0.0, a) * 0.6 if self.point is None else self.point[i]
        heel = (ankle[0] - p["foot"] * 0.22, ankle[1] + p["rshin"][1] * 0.1)
        toe = (ankle[0] + math.cos(toe_a) * p["foot"] * 0.85, ankle[1] - math.sin(toe_a) * p["foot"] * 0.5 + p["rshin"][1] * 0.15)
        bare = p.get("beef") and boot.ramp.mean() > 62
        kind = getattr(self, "foot", "boot")
        if kind != "boot":
            return self.small_foot(kind, knee, ankle, toe_a, boot)
        if shoe and not bare:  # 목은 정강이를 따라 기운다
            n = max(1.0, math.hypot(knee[0] - ankle[0], knee[1] - ankle[1]))
            k = p["rshin"][1] * 2.2 / n
            c.limb((ankle[0] + (knee[0] - ankle[0]) * k, ankle[1] + (knee[1] - ankle[1]) * k), ankle, p["rshin"][1] * 1.12, p["rshin"][1] * 1.12, boot)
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

    def small_foot(self, kind, knee, ankle, toe_a, boot):
        """발목이 드러나는 발. bare: 맨발(뒤꿈치, 발등, 발가락과 발톱), low: 운동화나 고무신(밑창, 끈, 앞코)"""
        c = self.c
        cs, sn = math.cos(toe_a * 0.45), math.sin(toe_a * 0.45)
        o = (ankle[0], ankle[1] + self.p["rshin"][1] * 1.1)  # 밑창이 닿는 줄은 신발과 같다

        def f(x, y):  # x: 발끝 쪽, y: 발바닥에서 위로
            return (o[0] + x * cs - y * sn, o[1] - x * sn - y * cs)
        r = min(2.0, self.p["rshin"][1])
        if kind == "bare":
            c.limb(ankle, f(-0.6, 1.6), r * 0.9, r * 0.8, boot)
            c.limb(f(-1.4, 1.1), f(-0.6, 1.1), 1.25, 1.2, boot)
            c.limb(f(-0.4, 1.9), f(3.4, 0.9), 1.5, 0.95, boot)
            for k in range(3):
                c.limb(f(3.6 + k * 0.5, 1.0 - k * 0.15), f(4.6 + k * 0.5, 0.6), 0.62, 0.5, boot)
            c.dot(*f(5.6, 0.9), "#cfc3a2")
            c.dot(*f(1.0, 2.6), tuple(boot.ramp[1]), 1, 1)  # 복사뼈 아래 그늘
            return
        c.limb(f(-1.6, 1.5), f(-0.2, 1.7), 1.7, 1.7, boot)
        c.limb(f(0.2, 1.8), f(3.8, 1.0), 1.55, 1.15, boot)
        dark, light = tuple(boot.ramp[1]), tuple(boot.ramp[4])
        c.line(f(-2.9, 0.1), f(5.0, 0.1), "#e2dfd6" if boot.ramp.mean() < 150 else "#77736c")  # 밑창
        c.line(f(0.6, 3.0), f(2.6, 2.0), light)
        c.dot(*f(1.6, 1.9), dark)
        c.dot(*f(2.8, 1.5), dark)
        c.dot(*f(-2.0, 2.4), dark, 1, 1)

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


FACE = [  # 옆얼굴. 왼쪽 끝이 머리 한가운데, 셋째 줄이 눈썹뼈
    "...LLS.",
    "..dddDL",
    ".dkkkkD",
    ".dkeEks",
    "..DkkdSL",
    ".LLSdkSS",
    ".SRRDtdt",
    "..RtmTmt",
    "..rmmmm.",
    "..DtDtDt",
    "...SSLS.",
]


def undead_face(c, x, y, rx, ry, eye="#ffe06a", jaw=True, skin=None):
    """꺼진 눈구멍 속의 눈빛, 솟은 광대, 뺨이 찢겨 드러난 어금니, 벌어진 턱"""
    k = rx / 4.2
    if k > 1.25 or skin is None:  # 큰 얼굴은 옛 붓으로
        return old_face(c, x, y, rx, ry, eye, jaw)
    r = skin.ramp
    col = {"L": r[4], "S": r[3], "s": r[2], "D": r[1], "d": r[0], "k": rgb("#160c12"), "e": rgb(eye), "E": rgb("#fffbe0"), "R": rgb("#a02a30"), "r": rgb("#5c1018"),
           "t": rgb("#e6dab8"), "T": rgb("#b8a47c"), "m": rgb("#2a060c")}
    for j, row in enumerate(FACE):
        if not jaw and j > 5:
            break
        for i, ch in enumerate(row):
            if ch != ".":
                c.dot(x - 1.6 + i * 0.86 * k + (0.4 if j > 8 else 0.0), y - 4.4 * k + j * 0.98 * k, tuple(int(v) for v in col[ch]))


def old_face(c, x, y, rx, ry, eye="#ffe06a", jaw=True):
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
    m.leg(1, look.pants, BOOTS, pair=True)
    m.leg(0, look.pants, BOOTS, pair=True)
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


STAND = [(0.21, 0.14), (-0.15, 0.13)]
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


HANG = [(0.3, 0.5), (0.1, 0.3)]  # 총을 놓친 두 팔


def hero():
    look = Look(JACKET, SLEEVE, JEANS, gas_mask, coat=True, extra=coat_gear)
    row = [person(look, **q) for q in hero_steps()]
    SETS["hero"] = {"walk": STEP, "run": STEP, "idle": STEP * 2, "idles": BREATH, "jump": len(row) - 6, "jumps": 6, "roll": len(row), "rolls": ROLLS, "kneel": len(row) + ROLLS, "kneels": 44}
    row += [roll_frame(look, k / (ROLLS - 1)) for k in range(ROLLS)] + [collapse.draw(globals(), look, q) for q in collapse.fall(HANG)]
    for q in hero_steps():  # 등에 멘 것이 붙는 자리: 어깨와 골반
        m = Man(None, plan(torso=BASE["torso"] + q.get("rise", 0.0)), q["legs"], q["lean"], 0.0)
        SPINE.append((*m.shoulder, *m.hip))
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
    # 빈손: 앞손은 다친 허벅지를 짚고, 뒤쪽 팔은 늘어뜨려 걸음에 따라 흔들린다
    bare = []
    for i, q in enumerate(cop_steps()):
        p = (i / STEP if i < STEP else 0.0) * math.tau
        w = math.sin((i - STEP) / BREATH * math.tau) if i >= STEP else 0.0
        far = 0.34 * math.sin(p) if i < STEP else 0.03 * w
        near = 0.05 * math.sin(p) if i < STEP else 0.0
        bare.append(person(COP, arms=[(-0.42 + near - 0.02 * w, 0.62 + near), (0.12 + far, 0.34 + far * 1.2)], **q))
    SETS["survivor"] = {"walk": STEP, "idle": STEP, "idles": BREATH, "kneel": len(row), "kneels": 29, "gasp": len(row) + 29, "gasps": collapse.BREATHS, "bare": len(row) + 29 + collapse.BREATHS}
    down = [collapse.draw(globals(), COP, q) for q in collapse.poses(HANG) + collapse.kneel_loop(HANG)]
    sheet([row + down + bare], "survivor.png")


ROLLS = 16
# 구르기: (때, 돈 각도(도), 윗몸 숙임, 고개, 다리 둘(허벅지 각도, 무릎), 팔 둘(위팔, 아래팔))
ROLL = [
    (0.0, 6, 0.5, 0.1, ((0.75, 1.0), (-0.45, 0.6)), ((1.1, 1.6), (0.8, 1.4))),  # 몸을 낮추며 뛰어든다
    (0.14, 34, 0.75, 0.5, ((0.35, 0.8), (-0.6, 0.3)), ((1.5, 1.8), (1.3, 1.6))),  # 두 손으로 바닥을 짚는다
    (0.3, 86, 1.1, 0.9, ((0.7, 0.8), (0.25, 0.5)), ((1.3, 2.1), (1.1, 1.9))),  # 턱을 당기고 어깨부터 닿는다
    (0.46, 160, 1.25, 0.9, ((1.35, 1.3), (0.95, 1.1)), ((1.0, 2.2), (0.8, 2.0))),  # 등으로 구른다
    (0.62, 232, 1.2, 0.7, ((1.7, 1.9), (1.2, 1.9)), ((0.9, 1.9), (0.7, 1.7))),
    (0.78, 302, 0.95, 0.4, ((1.75, 1.75), (0.8, 2.0)), ((0.9, 1.6), (0.4, 1.0))),  # 발을 당겨 딛는다
    (0.9, 344, 0.6, 0.0, ((1.35, 1.35), (-0.1, 1.45)), ((0.7, 1.3), (0.0, 0.6))),  # 한쪽 무릎으로 받친다
    (1.0, 360, 0.36, -0.1, ((0.95, 1.05), (-0.35, 0.85)), ((0.5, 1.3), (-0.1, 0.7))),  # 일어선다
]


def roll_frame(look, k):
    """k: 구른 정도(0~1). 사람의 자세를 그대로 두고 몸을 한 바퀴 돌린다. 가장 낮은 곳이 늘 바닥에 닿는다"""
    for a, b in zip(ROLL, ROLL[1:]):
        if k <= b[0]:
            _, turn, lean, nod, legs, arms = mix(a, b, (k - a[0]) / (b[0] - a[0]))
            break
    c = Canvas(130, 130, 65, 65)
    m = Man(c, plan(), legs, lean, nod)
    mid = ((m.hip[0] * 1.2 + m.neck[0] * 0.8) / 2, (m.hip[1] * 1.2 + m.neck[1] * 0.8) / 2)
    c.ox, c.oy = 65 - mid[0], 65 - mid[1]
    c.turn(math.radians(turn - math.degrees(lean) * 0.5 * math.sin(math.radians(turn) / 2)), mid)
    m.arm(*arms[1], look.sleeve, look.hand, off=1.5)
    fly = 0.5 * math.sin(k * math.pi)
    if look.coat:
        coat_tail(m, fly, 0.0, False)
    m.leg(1, look.pants, BOOTS, pair=True)
    m.leg(0, look.pants, BOOTS, pair=True)
    if look.coat:
        knee_pads(m)
    m.body(look.jacket, look.pants)
    if look.coat:
        coat_tail(m, fly, 0.0, True)
    if look.extra:
        look.extra(m)
    look.head(m)
    m.arm(*arms[0], look.sleeve, look.hand, off=-1.0)
    im = c.image()
    x0, _, x1, y1 = bare_box(look, k, im)
    out = Image.new("RGBA", (72, 72))
    out.paste(im, (36 - round((x0 + x1) / 2), 70 - y1))
    return out


ROLL_BOX = {}


def bare_box(look, k, im):
    """덧입은 것이 있어도 같은 자리에 놓이게, 처음 그린 몸의 네모를 쓴다"""
    return ROLL_BOX.setdefault(k, im.getbbox())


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
    if s.get("splay"):  # 덩치 큰 놈은 다리를 벌리고 무게를 옮기며 걷는다
        legs[0][0] += s["splay"]
        legs[1][0] -= s["splay"]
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
        knee = ([(1.3, 1.4), (-0.1, 1.55)], [(0.7, 0.9), (0.35, 0.5)], 0.22, 0.4, 0.2)  # 배가 무거워 넘어지지는 않고 한쪽 무릎만 꿇는다
        sets["kneel"], sets["kneels"] = len(out), 8
        out += [(mix(stand, knee, (i / 7) ** 1.4), 0.0, 0) for i in range(8)]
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
    if s.get("slam"):  # 두 팔을 머리 위로 들었다가 땅을 내려친다
        up = ([(0.3, 0.3), (-0.45, 0.2)], [(2.75, 3.25), (2.95, 3.4)], lean - 0.42, -0.45, 1.1)
        down = ([(0.75, 0.95), (-0.55, 0.6)], [(0.72, 0.5), (0.5, 0.3)], lean + 0.62, 0.1, -0.05)
        sets["slam"], sets["raise"], sets["smash"] = len(out), 16, 12
        out += [(mix(stand, up, swift(i / 15)), 0.0, 8) for i in range(16)]
        for i, t in enumerate((0.35, 0.8, 1.0, 1.04, 1.0, 0.98, 0.96, 0.86, 0.7, 0.5, 0.3, 0.12)):
            out.append((mix(up, down, t) if i < 4 else mix(stand, down, t), 0.0, 9 if i < 7 else 0))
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
    서 있는 그림은 팔이 하나도 없는 몸(_a0)을 밑에 깔고 나머지는 거기에 겹칠 팔만 담는다"""
    name = path[:-4]
    looks = [{**style, **v} for v in variants]
    keep = name in ("walker", "armor")
    jobs, todo = [], []
    dying = deaths.table()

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
        if low and "bloat" not in s:  # 여러 가지로 죽는 모습 (deaths.py)
            for i, (f, rest) in enumerate(zip(*dying[1:])):
                ask(("_die", r, i), low_frame, (s, f, True, 0, False, rest))
    made = dict(zip(todo, many(jobs)))
    blank = Image.new("RGBA", (size[0] * K, size[1] * K))
    if ("_die", 0, 0) in made:
        SETS[name + "_die"] = {**dying[0], "lie": 0}
        pack({name + "_die": ([[made[("_die", r, i)][0] for i in range(len(dying[1]))] for r in range(len(looks))], "")}, name + "_die.png")
        todo = [k for k in todo if k[0] != "_die"]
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
        # 엎드린 자세는 팔이 있고 없고에 따라 몸 높이가 달라서 겹치면 몸이 둘로 보인다. 통째로 담는다
        base = mine.get("_a0") if part == "" else None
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
            c.limb(e, w, *p["rfarm"], raw_mat(seed + 11) if s.get("gore", {}).get("arm0") else skin)
            tip = (w[0] + p["hand"], w[1] + 0.8)
            c.limb(w, tip, p["hand"], p["hand"] * 0.85, skin)
            for k in (-1.4, 0.0, 1.4):
                c.line(tip, (tip[0] + p["hand"] * 1.7, tip[1] + k), tuple(skin.ramp[1]))
            c.limb(a, (a[0] - 1.0, a[1]), p["rarm"][0] * 0.95, p["rarm"][0] * 0.6, Mat("#8a1a22"), False)
            c.dot(a[0] - 2.0, a[1], "#d8ccb0")
            row.append(c.image())
        rows.append(row)
    sheet(rows, "arms.png")



# --- 훼손 -------------------------------------------------------------
# 사람 크기 좀비의 gore: 옷차림마다 어디가 어떻게 뜯겼는지. 약하게, 중간, 심하게를 섞는다
#   arm0, arm1 (가까운 팔, 먼 팔): raw 가죽이 벗겨진 팔뚝, bone 뼈까지 드러난 팔뚝, stub 손목이 끊긴 팔(먼 팔만)
#   leg0, leg1: raw 벗겨진 다리, bone 살이 떨어져 뼈만 남은 정강이
#   torso: flay 벗겨진 몸통, ribs 열린 가슴, melt 산에 녹아 뚫린 가슴. guts: 늘어진 창자의 가닥 수
#   face: cheek 뜯긴 볼과 턱뼈, skull 반쪽이 드러난 해골, melt 녹아내린 턱과 목

def sinew(u, v, n, seed):
    """벗겨진 근육: 뼈를 따라 흐르는 결과 하얀 힘줄"""
    q = (v + (blotch(u, v, 6, seed + 2) - 0.5) * 2.4) / 1.9
    k = q - np.floor(q)
    run = blotch(u * 0.4 + 3, np.floor(q) * 5.3, 2.2, seed + 5)
    return [((k < 0.42) & (run > 0.36), None, -1.3), ((k > 0.5) & (run > 0.6), None, 0.6), (((u < 0.9) | (u > n - 0.9)) & (k > 0.62), ramp("#b99a86"), 0.0)]


def raw_mat(seed, dark=False):
    return Mat("#8a2c30" if not dark else "#6c2228", sinew, seed=seed)


OSSEIN = Mat("#c9bb98", spread=0.5)
OFFAL = Mat("#b0565f", lambda u, v, n, s: [((u + 0.6) % 2.6 < 0.8, None, -1.2)], spread=0.55)
CAVE = Mat("#4a1016", spread=0.6)


def along(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def gore_leg(m, i, how, pants, boot, seed):
    c, p = m.c, m.p
    knee, ankle, _ = m.legs[i]
    r0, r1 = p["rshin"]
    if how == "raw":
        m.leg(i, pants, boot)
        hip = m.hip
        c.limb(along(hip, knee, 0.62), knee, p["rthigh"][1] * 1.02, p["rthigh"][1], raw_mat(seed, i == 1))
        c.limb(knee, along(knee, ankle, 0.72), r0, r1 * 1.05, raw_mat(seed + 1, i == 1))
        return
    m.p = dict(p, rshin=(r0 * 0.5, r1 * 0.62))
    m.leg(i, pants, boot)
    m.p = p
    c.limb(knee, along(knee, ankle, 0.94), 0.95, 0.8, OSSEIN)  # 정강이뼈
    c.limb((knee[0] - 1.2, knee[1] + 0.5), along((knee[0] - 1.5, knee[1]), ankle, 0.46), r0 * 0.6, 0.6, raw_mat(seed, i == 1))  # 덜 떨어진 종아리 살
    c.limb((knee[0] + 0.3, knee[1] - 0.6), (knee[0] + 0.4, knee[1] + 0.4), r0 * 0.8, r0 * 0.75, raw_mat(seed + 1, i == 1))
    c.dot(knee[0] + 0.8, knee[1] - 0.6, "#e6dcbc", 1.5, 1.5)
    c.limb(along(knee, ankle, 0.92), ankle, r1 * 0.9, r1 * 0.95, raw_mat(seed + 2, i == 1))


def gore_arm(m, ab, off, how, up, skin, fore, seed):
    """팔을 그리고 벗겨진 자리를 얹는다"""
    c, p = m.c, m.p
    a, b = ab
    s = (m.shoulder[0] + off, m.shoulder[1] + 1.0)
    e = polar(s, a, p["uarm"])
    w = polar(e, b, p["farm"])
    r0, r1 = p["rfarm"]
    meat = raw_mat(seed, off > 0)
    if how == "stub":  # 손목이 끊겨 뼈 두 가닥이 나왔다
        c.limb(s, e, *p["rarm"], up)
        c.limb(e, along(e, w, 0.62), r0, r1, fore)
        t = along(e, w, 0.62)
        c.limb(t, along(e, w, 0.78), r1 * 1.05, r1 * 0.8, Mat("#8a1a22"))
        for k, far in ((-0.8, 1.12), (0.7, 1.02)):
            q = polar(along(e, w, 0.76), b + math.pi / 2, k)
            c.line(q, polar(q, b, p["farm"] * (far - 0.76)), "#d8ccac" if off < 0 else "#a89c80")
        m.grip = (w, b)
        return
    m.arm(a, b, up, skin, meat, off, claw=True)
    if how == "bone":
        x, y = along(e, w, 0.24), along(e, w, 0.86)
        c.limb(x, y, r1 * 0.85, r1 * 0.8, CAVE)
        for k, col in ((-0.7, "#e0d5b4"), (0.7, "#a5987a")):
            c.line(polar(x, b - math.pi / 2, k), polar(y, b - math.pi / 2, k), col if off < 0 else "#a89c80")


def gore_torso(m, how, guts, seed):
    c, p = m.c, m.p
    hip, neck = m.hip, m.neck
    dx, dy = neck[0] - hip[0], neck[1] - hip[1]
    d = math.hypot(dx, dy)
    ch, wa = p["chest"], p["waist"]

    def on(k, f):
        """허리에서 목까지 k, 배 쪽으로 f"""
        return (hip[0] + dx * k - dy / d * f, hip[1] + dy * k + dx / d * f)
    if how in ("flay", "ribs"):
        c.limb(on(0.7, 0.4), on(0.12, 0.2), ch * 0.94, wa * 0.92, raw_mat(seed))
    if how in ("ribs", "melt"):
        c.limb(on(0.7, 0.9), on(0.42, 0.9), ch * 0.76, wa * 0.72, CAVE, False)
        if how == "ribs":
            c.limb(on(0.62, 1.8), on(0.54, 1.8), 1.5, 1.2, Mat("#a03038"), False)  # 심장
        n = 4
        for k in range(n):
            t = 0.38 + k * 0.13
            f = ch * (0.86 - 0.05 * abs(k - 2))
            for j in range(5):  # 등에서 가슴으로 휘는 갈비뼈
                q0, q1 = j / 5 * 2 - 1, (j + 1) / 5 * 2 - 1
                y0, y1 = 0.05 * (1 - q0 * q0) - 0.035 * q0, 0.05 * (1 - q1 * q1) - 0.035 * q1
                c.line(on(t + y0, f * q0 + 0.6), on(t + y1, f * q1 + 0.6), ("#8f8468", "#b8ab88", "#ddd2b0", "#ece2c2", "#c0b390")[j])
    if how == "flay":  # 배 근육이 갈라진 자리
        for t in (0.2, 0.34):
            c.line(on(t, -wa * 0.2), on(t, wa * 0.8), "#4a1218")
        c.line(on(0.1, wa * 0.42), on(0.5, wa * 0.5), "#c09a88")
    if how == "melt":  # 등까지 뚫린 구멍
        x, y = on(0.56, 1.0)
        yy, xx = np.mgrid[0:c.h, 0:c.w]
        tx, ty = c.at((x, y))
        hole = np.hypot(xx + 0.5 - c.ox - tx, (yy + 0.5 - c.oy - ty) * 0.8) < 1.7
        c.a[hole] = False
    if guts:
        x, y = on(0.1, wa * 0.62)
        c.limb(on(0.26, wa * 0.55), on(0.02, wa * 0.6), 2.3, 2.6, CAVE)
        swing = (m.legs[0][0][0] - m.legs[1][0][0]) * 0.16
        for k, (f, long) in enumerate(((-1.6, 8.5), (1.8, 6.0), (0.2, 11.0))[:guts]):
            a, b = (x + f * 0.5, y - 0.8), (x + f + swing * 0.4, y + long * 0.5)
            e = (x + f * 0.7 + swing, y + long)
            c.limb(a, b, 1.25, 1.3, OFFAL)
            c.limb(b, e, 1.3, 1.0, OFFAL)
        c.limb(on(0.2, wa * 0.3), on(0.1, wa * 0.75), 1.4, 1.5, OFFAL)


def gore_face(m, how, seed):
    """undead_face 위에 얹는다"""
    c = m.c
    x, y = m.skull
    rx, ry = m.p["head"]
    if how == "skull":  # 앞쪽 얼굴 가죽이 벗겨져 해골이 드러났다
        c.limb((x + rx * 0.28, y - ry * 0.36), (x + rx * 0.42, y + ry * 0.2), rx * 0.7, rx * 0.56, OSSEIN, False)
        c.limb((x + rx * 0.42, y - ry * 0.12), (x + rx * 0.6, y - ry * 0.08), 1.4, 1.2, Mat("#1d1018", spread=0.4), False)
        c.dot(x + rx * 0.42, y - ry * 0.2, "#ff9a4a", 1.2, 1)
        c.dot(x + rx * 0.84, y + ry * 0.12, "#2a1016", 1, 1.5)
        c.line((x - rx * 0.36, y - ry * 0.75), (x - rx * 0.3, y + ry * 0.3), "#7a2028")
    if how in ("cheek", "skull", "melt"):
        c.limb((x - rx * 0.05, y + ry * 0.42), (x + rx * 0.7, y + ry * 0.46), 1.7, 1.5, CAVE, False)
        c.line((x - rx * 0.25, y + ry * 0.72), (x + rx * 0.75, y + ry * 0.86), "#d8ccac")  # 턱뼈
        c.line((x - rx * 0.3, y + ry * 0.4), (x - rx * 0.25, y + ry * 0.72), "#a89c80")
        for i in range(3):
            c.dot(x + rx * (0.1 + i * 0.27), y + ry * 0.24, "#efe6c8", 1, 1)
            c.dot(x + rx * (0.24 + i * 0.25), y + ry * 0.58, "#cfc3a2", 1, 1)
    if how == "melt":  # 턱 밑으로 녹아 늘어진 살
        n = m.neck
        c.limb((n[0] + 0.8, n[1] + 0.8), (x + rx * 0.05, y + ry * 0.9), 1.9, 1.6, raw_mat(seed))
        for k, l in ((-0.15, 3.0), (0.3, 5.0), (0.7, 2.4)):
            q = (x + rx * k, y + ry * 0.86)
            c.line(q, (q[0] + 0.2, q[1] + l), "#9a4a72" if k == 0.3 else "#8a2c38")
            c.dot(q[0], q[1] + l, "#c070f0", 1, 1)


def zombie_draw(c, m, s, arms, i, look=None):
    """look을 주면 누운 자세: 머리만 그 각도로 돌려 앞을 보게 한다"""
    p = m.p
    seed = s.get("seed", 1)
    skin = Mat(s["skin"], rotten(s.get("rot", 0.24)), seed=seed)
    shirt = Mat(s["shirt"], layers(s.get("shirt_detail", folds(5)), torn(skin.ramp, s.get("torn", 0.22)), tailor("shirt")), seed=seed + 1)
    sleeve = Mat(s.get("sleeve", s["shirt"]), layers(s.get("sleeve_detail", folds(5)), torn(skin.ramp, s.get("torn", 0.25)), tailor("sleeve")), seed=seed + 2)
    pants = Mat(s["pants"], layers(s.get("pants_detail", folds(5)), torn(skin.ramp, s.get("torn_leg", 0.16)), tailor("pants")), seed=seed + 3)
    boot = Mat(s.get("boot", "#2a2426"), seed=seed + 4)
    m.foot = s.get("foot", "boot")
    bare = s.get("bare_arm", False)
    fore = skin if bare or s.get("short", True) else sleeve
    glove = Mat(s["glove"], seed=seed + 5) if s.get("glove") else skin
    m.shin = None if not s.get("shin") else Mat(s["shin"], layers(rotten(0.24), *([band(0.3, 1.0, ramp(s["sock"]))] if s.get("sock") else [])), seed=seed + 6)
    lost = s.get("lost", 0)
    if s.get("guard"):  # 두 팔뚝을 얼굴 앞에 세워 막는다
        k = 0.05 * math.sin(i / 8 * math.tau)
        arms = mix([tuple(a) for a in arms], [(1.05 + k, 2.8 - k), (1.45 - k, 3.15 + k)], s["guard"])  # 0.5는 올리거나 내리는 중간
    gore = s.get("gore", {})

    def limb(n, off):
        if gore.get("arm%d" % n):
            gore_arm(m, arms[n], off, gore["arm%d" % n], skin if bare else sleeve, glove, fore, seed + 11 + n)
        else:
            m.arm(*arms[n], skin if bare else sleeve, glove, fore, off, claw=True)

    def step(n):
        if s.get("cut"):  # 군체에 허리가 파묻힌 사람
            return
        if gore.get("leg%d" % n):
            gore_leg(m, n, gore["leg%d" % n], pants, boot, seed + 21 + n)
        else:
            m.leg(n, pants, boot)
    if lost < 2:
        limb(1, 0.8)
    else:
        stump(m, 0.8, skin if bare else sleeve)
    step(1)
    if s.get("before_body"):
        s["before_body"](m, seed)
    step(0)
    m.body(shirt, pants)
    if s.get("on_body"):
        s["on_body"](m, seed, i)
    if m.p["head"][0] < 5.2:
        rags(m, s, shirt, sleeve)
    if gore.get("torso") or gore.get("guts"):
        gore_torso(m, gore.get("torso"), gore.get("guts", 0), seed + 31)
    flat = c.turned
    if look is not None:
        c.limb(m.neck, m.skull, p["head"][0] * 0.5, p["head"][0] * 0.5, skin)
        c.turn(look, m.skull)
    m.head(skin, s.get("hair"))
    if s.get("face", True):
        undead_face(c, *m.skull, *p["head"], eye=s.get("eye", "#ffe06a"), jaw=s.get("jaw", True), skin=skin)
    if gore.get("face"):
        gore_face(m, gore["face"], seed + 41)
    if s.get("on_head"):
        s["on_head"](m, seed, i)
    c.turned = flat
    if lost < 1:
        held = s.get("hold") if look is None and not s.get("cut") and not s.get("guard") else None
        limb(0, -0.6)
        if held:  # 손에 든 것. 넘어지거나 팔을 잃으면 떨어뜨린다
            (gx, gy), gb = m.grip
            held(c, gx, gy, gb)
    else:
        stump(m, -0.6, skin if bare else sleeve)
    if s.get("on_top"):
        s["on_top"](m, seed, i)


def finish(im):
    """마무리: 겹친 조각마다 위쪽 가장자리에 빛을 한 줄, 아래와 뒤쪽 가장자리에 푸른 그늘을 한 줄. 단추, 끈, 찢긴 천이 저마다 두께를 갖는다"""
    px = np.array(im).astype(float)
    a = px[..., 3] > 0
    y = px[..., :3] @ np.array([0.3, 0.59, 0.11])
    y[~a] = -1
    q = np.pad(y, 1, constant_values=-1)
    up, down, left, right = q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]
    solid = a & (y > 34)
    lit = solid & (up < y - 26) & (down > y - 22)
    dim = solid & ~lit & ((down < y - 30) | ((left < y - 40) & (right > y - 20)))
    px[lit, :3] = px[lit, :3] * 1.13 + np.array([7, 6, 3])
    px[dim, :3] = px[dim, :3] * 0.80 + np.array([0, 1, 7])
    px[..., :3] = px[..., :3].clip(0, 250)
    return Image.fromarray(px.astype(np.uint8), "RGBA")


def zombie_frame(s, f, size, origin):
    c = Canvas(size[0], size[1], origin[0], origin[1])
    (legs, arms, lean, head_lean, up), swell, i = f
    if s.get("flat"):  # 거인은 평면 도트로 따로 그린다
        m = Man(None, s["plan"], legs, lean, head_lean)
        return giants.brute(s, m, arms, i, size, origin), m.hit(), (0, 0, 0)
    if "bloat" in s:
        import bloat
        c = Beast(size[0], size[1], origin[0], origin[1])
        m = Man(None, s["plan"], legs, lean, head_lean)
        m.swell = swell
        bloat.draw(c, m, s, arms, i)
        return c.image(), m.hit(s["wide"] + 5.0 * swell, s["front"] * (1.0 + swell)), (0, 0, 0)
    m = Man(c, swollen(s.get("plan", plan()), 1.0 + 0.2 * swell), legs, lean, head_lean)
    m.swell = swell
    zombie_draw(c, m, s, arms, i, -1.25 if s.get("sky") and i in (8, 9) else None)
    (x, y), b = m.grip
    return finish(tinted(c.image(), c.a)), m.hit(s.get("wide", 0.0) + 5.0 * swell, s.get("front", 0.0) * (1.0 + swell)), (round(x, 1), round(y, 1), round(math.pi / 2 - b - up, 2))


LOW_SIZE, LOW_FOOT = (136, 84), (68, 80)
FALL_N, BACK_N, SETTLE_N, RISE_N = 24, 14, 10, 28  # 엎어지는 칸, 쓰러져 죽는 칸, 기려고 고개를 드는 칸, 일어나는 칸


def timed(keys, n):
    """[(때, 자세), ...] 사이를 n칸으로 잇는다. 때는 0에서 1까지"""
    out = []
    for i in range(n):
        t = i / max(1, n - 1)
        j = max(0, min(len(keys) - 2, sum(k[0] <= t for k in keys) - 1))
        a, b = keys[j], keys[j + 1]
        out.append(mix(a[1], b[1], (t - a[0]) / (b[0] - a[0])))
    return out


class Lying:
    """바닥에 붙은 자세를 짠다. 팔다리 각도는 화면 기준(0 아래, 파이/2 앞)으로 받고, 손은 바닥의 한 점을 짚게 꺾는다"""

    def __init__(self, p):
        self.p = p

    def tall(self, turn, legs):
        """배나 무릎, 발 가운데 가장 낮은 곳이 바닥에 닿을 때의 엉덩이 높이"""
        p, low = self.p, [self.p["waist"] * 0.95]
        for thigh, shin in legs:
            knee = p["thigh"] * math.cos(thigh)
            low += [knee + p["rshin"][0], knee + p["shin"] * math.cos(shin) + p["rshin"][1]]
        low.append(-p["torso"] * 0.88 * math.cos(turn) + p["chest"] * 0.8)
        return max(low)

    def reach(self, turn, legs, x, lift=0.0):
        """어깨에서 앞으로 x만큼 떨어진 바닥을 짚는 팔. 팔꿈치는 위로 꺾인다"""
        p = self.p
        dy = self.tall(turn, legs) + p["torso"] * 0.88 * math.cos(turn) - p["hand"] - lift
        a, b = p["uarm"], p["farm"]
        far = max(abs(a - b) + 0.5, min(a + b - 0.05, math.hypot(x, dy)))
        way = math.atan2(x, dy)
        bend = math.acos(max(-1.0, min(1.0, (a * a + far * far - b * b) / (2 * a * far))))
        up = way - bend  # 팔꿈치가 뒤쪽 위로 간다
        ex, ey = a * math.sin(up), a * math.cos(up)
        return up, math.atan2(far * math.sin(way) - ex, far * math.cos(way) - ey)

    def pose(self, turn, legs, arms, look, hx):
        """arms: 숫자면 짚을 자리, (자리, 높이)를 [] 로 묶으면 든 손, 각도 둘이면 그대로"""
        out = []
        for a in arms:
            if not isinstance(a, tuple):
                a = self.reach(turn, legs, *(a if isinstance(a, list) else [a]))
            out.append((a[0] + turn, a[1] + turn))
        return turn, [(t + turn, t - q) for t, q in legs], out, look, hx


def low_poses(s, name):
    """넘어지고, 기고, 일어나고, 쓰러져 죽는 자세들. 선 자세를 통째로 돌리고 머리만 앞을 보게 한다"""
    trail = [(-0.05, 0.12), (0.12, 0.3)]
    sky = s.get("sky")
    low = Lying(s.get("plan", plan()))
    B = -math.pi / 2  # 뒤로 곧게 뻗은 다리

    def crawl(q):  # 두 팔을 번갈아 뻗어 바닥을 짚고 몸을 끈다. 배와 다리는 바닥에 붙어 끌려온다
        ph = q * math.tau
        pull = math.sin(ph * 2)

        def hand(q):  # 앞 반 바퀴는 짚은 채 뒤로 밀려나고, 뒤 반 바퀴는 손을 들어 앞으로 뻗는다
            q %= 1.0
            if q < 0.54:
                return [15.5 - 12.5 * q / 0.54]
            k = (q - 0.54) / 0.46
            return [3.0 + 12.5 * (0.5 - 0.5 * math.cos(k * math.pi)), 3.6 * math.sin(k * math.pi)]
        kick = max(0.0, math.sin(ph))  # 성한 다리로 바닥을 민다
        legs = [(B + 0.02, B - 0.02), (B + 0.34 * kick, B - 0.3 * kick)]
        return low.pose(1.3 + 0.04 * pull, legs, [hand(q), hand(q + 0.5)], 0.1 - 0.06 * pull, -10)
    ready = low.pose(1.0, [(B, B), (B + 0.12, B)], [(2.0, 2.6), 4.0], -1.1 if sky else -0.15, -10)
    grab = low.pose(1.32, [(B, B), (B + 0.05, B)], [(1.25, 1.1), (1.0, 1.1)], -1.1 if sky else 0.1, -6)
    dead = (1.56, trail, [(2.5, 2.9), (0.5, 0.2)], 1.45, -10)
    # 다리가 풀려 무릎을 찧고, 두 손을 뻗으며 앞으로 엎어져 한 번 튄다
    flat = (1.55, trail, [(2.95, 3.2), (2.75, 3.05)], 1.15, -10)
    fall = timed([(0.0, (0.1, [(0.3, 0.25), (-0.28, 0.3)], [(0.9, 1.3), (0.5, 1.0)], 0.2, 0)),
                  (0.14, (0.16, [(0.55, 0.95), (-0.2, 0.7)], [(1.1, 1.5), (0.7, 1.3)], 0.3, 0)),
                  (0.3, (0.28, [(0.7, 1.75), (0.1, 1.4)], [(1.35, 1.7), (1.0, 1.5)], 0.45, -1)),
                  (0.43, (0.42, [(0.5, 2.0), (0.2, 1.75)], [(1.6, 1.9), (1.2, 1.7)], 0.55, -2)),
                  (0.56, (0.75, [(0.5, 1.55), (0.25, 1.3)], [(1.9, 2.1), (1.6, 2.0)], 0.7, -4)),
                  (0.67, (1.15, [(0.3, 0.9), (0.1, 0.7)], [(2.2, 2.5), (1.9, 2.3)], 0.85, -7)),
                  (0.76, (1.5, [(0.02, 0.2), (0.0, 0.3)], [(2.7, 3.0), (2.4, 2.8)], 1.0, -10)),
                  (0.86, (1.44, [(-0.1, 0.3), (0.02, 0.55)], [(2.6, 3.1), (2.5, 2.9)], 1.0, -10)),
                  (1.0, flat)], FALL_N)
    settle = timed([(0.0, flat), (0.45, low.pose(1.46, [(B, B), (B + 0.1, B - 0.1)], [12.0, 7.0], 0.6, -10)), (1.0, crawl(0.0))], SETTLE_N)
    # 엎드린 채 손을 짚고 밀어 올려, 한 무릎을 세우고 비틀거리며 일어선다
    up = (0.1, [(0.22, 0.2), (-0.2, 0.2)], [(0.9, 1.3), (0.5, 1.0)], 0.2, 0)
    rise = timed([(0.0, crawl(0.0)),
                  (0.14, low.pose(1.45, [(B, B), (B + 0.05, B)], [4.0, 1.5], 0.7, -10)),
                  (0.32, low.pose(1.08, [(B + 0.05, B), (B + 0.12, B)], [5.0, 1.0], 0.75, -9)),
                  (0.5, low.pose(1.12, [(0.3, -1.45), (-0.25, -1.5)], [5.0, 0.5], 0.8, -6)),
                  (0.64, low.pose(0.8, [(1.25, -0.1), (-0.1, -1.5)], [6.0, (-0.2, 0.3)], 0.65, -4)),
                  (0.8, low.pose(0.55, [(0.95, -0.25), (0.0, -0.95)], [(0.5, 0.9), (-0.1, 0.35)], 0.5, -2)),
                  (0.92, low.pose(0.3, [(0.42, -0.12), (-0.18, -0.5)], [(0.45, 0.9), (0.15, 0.6)], 0.35, -1)),
                  (1.0, up)], RISE_N)
    # 등으로 누웠다가 윗몸을 일으켜 앉고, 발을 당겨 앞으로 쏠리며 일어선다
    F = math.pi / 2
    wake = timed([(0.0, (-1.56, [(0.16, 0.5), (-0.06, 0.1)], [(2.75, 3.2), (0.45, 0.1)], -1.62, 7)),
                  (0.16, low.pose(-1.3, [(F + 0.25, F - 0.35), (F, F)], [(-0.9, -0.3), (-0.2, 0.4)], -0.9, 6)),
                  (0.36, low.pose(-0.45, [(F + 0.45, F - 0.7), (F + 0.1, F - 0.15)], [(-0.7, -0.5), (0.7, 1.1)], -0.2, 3)),
                  (0.54, low.pose(0.35, [(F + 0.75, 0.1), (F + 0.5, -0.1)], [(1.1, 1.4), (-0.6, -0.2)], 0.4, 0)),
                  (0.72, low.pose(0.75, [(1.5, -0.4), (1.1, -0.65)], [(0.7, 1.1), (0.2, 0.7)], 0.55, -1)),
                  (0.88, low.pose(0.42, [(0.7, -0.25), (0.25, -0.6)], [(0.6, 1.0), (0.2, 0.7)], 0.4, 0)),
                  (1.0, up)], RISE_N)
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
    sets, out = {"walk": WALK, "gaits": 1, "kinds": 1, "cycles": [26.0], "wind": WIND, "hit": HIT_N, "falls": FALL_N, "backs": BACK_N, "settles": SETTLE_N, "rises": RISE_N}, []
    swing = blow(crawl(0.0), ready, grab)
    for key, list_ in (("fall", fall), ("crawl", [crawl(i / WALK) for i in range(WALK)]), ("attack", [p for p, _ in swing]),
                       ("dead", [dead]), ("settle", settle), ("rise", rise), ("back", back), ("fold", fold), ("wake", wake)):
        sets[key] = len(out)
        out += [(f, key in ("back", "fold", "wake"), 0 if key != "attack" else swing[i][1], not (key == "fall" and i < FALL_N * 0.62 or key == "rise" and i > RISE_N * 0.4)) for i, f in enumerate(list_)]
    sets["lie"] = sets["dead"]
    SETS[name] = sets
    return out


def settle_arms(c, m, arms, turn, rest):
    """바닥보다 낮게 내려간 팔을 바닥에 눕힌다. 그대로 두면 쓰러진 몸이 팔 하나로 떠받쳐진 것처럼 떠 보인다.
    rest: 힘이 빠진 만큼(0~1) 들려 있던 팔도 바닥으로 떨어진다"""
    p = m.p
    spots = [(m.hip, p["waist"] * 0.95), (m.shoulder, p["chest"] * 0.85), (m.skull, p["head"][1])]
    spots += [(q, r) for l in m.legs for q, r in ((l[0], p["rshin"][0]), (l[1], p["rshin"][1]))]
    floor = max(c.at(q)[1] + r for q, r in spots)
    out = []
    for n, (a, b) in enumerate(arms):
        low = floor + (1.6 if n == 0 else 0.0)  # 가까운 팔은 조금 앞쪽 바닥에 놓인다
        y = c.at((m.shoulder[0] + (-0.6 if n == 0 else 0.8), m.shoulder[1] + 1.0))[1]

        def lay(v, long, r, y):
            w = (v - turn + math.pi) % math.tau - math.pi
            room = low - r - y
            k = math.acos(max(-1.0, min(1.0, room / long)))
            k = (k if w >= 0 else -k) - w
            return v + k * (1.0 if math.cos(w) * long > room else rest)
        a = lay(a, p["uarm"], p["rarm"][1], y)
        y += math.cos(a - turn) * p["uarm"]
        out.append((a, lay(b, p["farm"] + p["hand"] * 1.6, p["hand"] * 0.8, y)))
    return out


def low_frame(s, f, dying, old, flat, rest=0.0):
    turn, legs, arms, look, hx = f
    c = Canvas(*LOW_SIZE, *LOW_FOOT)
    m = Man(c, s.get("plan", plan()), legs, 0.0, -0.12)
    m.swell = 0.0
    prone = [max(0.0, min(1.0, (turn - q[2]) / (math.pi / 2) * 2.2 - 1.2)) for q in m.legs]  # 엎드리면 발등이 바닥에 닿는다
    m.point = [min(0.0, q[2]) * 0.6 * (1 - k) - 1.35 * k for q, k in zip(m.legs, prone)]
    if "bloat" in s:
        import bloat
        c = Beast(*LOW_SIZE, *LOW_FOOT)
        # 엉덩이가 (hx, -30)에 오도록 돌린다
        c.turn(turn, hx - m.hip[0], -30.0 - m.hip[1], m.hip)
        m.swell = -0.6 * max(0.0, abs(turn) - 1.0) / 0.56 if dying else 0.0  # 가스가 빠져 꺼진 몸
        bloat.draw(c, m, s, arms, old, look)
        im = c.image()
    else:
        c.turned = (math.cos(turn), math.sin(turn), m.hip[0], m.hip[1], float(hx), -30.0)
        if dying:
            arms = settle_arms(c, m, arms, turn, rest)
        zombie_draw(c, m, s, arms, old, look)
        im = finish(tinted(c.image(), c.a))
    # 가장 낮은 곳을 바닥에 붙인다
    drop = LOW_FOOT[1] * K + 1 - im.getbbox()[3]
    if "bloat" not in s and turn > 0.9 and not dying:  # 엎드리면 팔이 아니라 배와 무릎과 발이 바닥에 닿는다. 앞쪽 팔은 조금 아래를 짚는다
        p = m.p
        ends = [(m.hip, p["waist"] * 0.95), (m.shoulder, p["chest"] * 0.8)] + [(q, r) for l in m.legs for q, r in ((l[0], p["rshin"][0]), (l[1], p["rshin"][1]))]
        drop = min(drop + 3, max(drop, round(-max(c.at(q)[1] + r for q, r in ends) + 1)))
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


def hem(m):
    """허벅지가 접힌 만큼 옷자락이 짧아진다. 앉거나 뒤집혔을 때 천이 네모나게 버티지 않게"""
    y = m.hip[1]
    long = max(math.hypot(k[0][0] - m.hip[0], k[0][1] - y) for k in m.legs) or 1.0
    return max(0.2, min(1.0, sum((k[0][1] - y) / long for k in m.legs) / 2 * 1.25))


def skirt(col):
    mt = Mat(col, layers(folds(3), stains(0.3)))

    def f(m, seed):
        x, y = m.hip
        k = m.legs[0][0], m.legs[1][0]
        m.c.poly([(x - 4.5, y - 3), (x + 4.5, y - 3), (max(k[0][0], k[1][0]) + 4, y + (11) * hem(m)), (min(k[0][0], k[1][0]) - 4, y + (12) * hem(m))], mt)
    return f


def gown_top(m, seed, i):
    x, y = m.hip
    k = m.legs[0][0], m.legs[1][0]
    mt = Mat("#8fa6a2", layers(folds(3), stains(0.35)), seed=seed)
    m.c.poly([(x - 5, y - 4), (x + 5, y - 4), (max(k[0][0], k[1][0]) + 3.5, y + (13) * hem(m)), (min(k[0][0], k[1][0]) - 3.5, y + (11) * hem(m))], mt)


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
        m.c.poly([(x - 5.5, y - 5), (x + 4, y - 4), (max(k[0][0], k[1][0]) + 1, y + (long - 1) * hem(m)), (min(k[0][0], k[1][0]) - 5, y + (long + 1) * hem(m))], mt)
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
        m.c.poly([(x - 4.4, y - 4), (x + 4.4, y - 4), (max(k[0][0], k[1][0]) + 3.6, y + (9) * hem(m)), (min(k[0][0], k[1][0]) - 3.8, y + (8) * hem(m))], mt)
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
    import roles
    roles.G = sys.modules[__name__]
    walkers = roles.walkers()
    zombie_rows(walkers, "walker.png", size=(104, 88), origin=(46, 84), low=True, gaits=4, losses=[("_g2", dict(guard=1.0)), ("_g1", dict(guard=1.0, lost=1)), ("_h2", dict(guard=0.5)), ("_h1", dict(guard=0.5, lost=1)), ("_a1", dict(lost=1)), ("_a0", dict(lost=2))])
    fallen_arms(walkers)
    zombie_rows(roles.runners(), "runner.png", size=(104, 88), origin=(46, 84), low=True, gaits=4, fast=True, lean=0.5, stride=0.85, lift=1.2, knee=0.35, head_lean=-0.25, arm=-0.3, fore=0.9, arm2=1.3, fore2=1.9)
    poses = [dict(arm=0.12, fore=1.15, arm2=1.0, fore2=1.5),  # 터질 듯한 배를 밑에서 받쳐 든다
             dict(arm=-0.05, fore=0.25, arm2=0.2, fore2=0.55, lean=0.2, head_lean=0.3),  # 주머니 무게에 두 팔이 축 처졌다
             dict(arm=0.12, fore=0.75, arm2=1.35, fore2=1.85, lean=-0.1)]  # 퉁퉁 불은 두 팔을 벌려 든다
    zombie_rows([dict(seed=71 + k, bloat=k, **poses[k]) for k in range(3)], "bomber.png", low=True, gaits=4, swell=True, size=(104, 100), origin=(46, 96),
                plan=plan(1.0, rthigh=(4.6, 3.6), rshin=(3.3, 2.4), chest=8.0, waist=8.0), lean=-0.02, stride=0.3, wide=2.0, front=12.0, arm=-0.3, fore=0.1, arm2=0.95, fore2=1.35)
    zombie_rows([{"plan": plan(1.04, chest=5.0, waist=3.7, neck=5.0, uarm=11.5, farm=12.0, rarm=(2.0, 1.6), rfarm=(1.7, 1.3)), "on_top": drool, **v} for v in roles.spitters()], "spitter.png", low=True, gaits=4,
                size=(104, 84), origin=(44, 80), lean=0.32, arm=0.5, fore=0.8, arm2=0.2, fore2=0.5, eye="#f0b0ff", sky=True)
    # 줄 차례는 data.gd 의 ARMOR_KINDS 와 같다
    zombie_rows(roles.armors(), "armor.png",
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
    dict(seed=5, gore="ribs", bare="back", fur="#8a6440", mark=saddle("#2e2622"), leg=8.5, body=1.0, long=1.0, muzzle=(7.5, 2.5), ear="up", tail=10),  # 셰퍼드
    dict(seed=8, gore="flay", bare="front", fur="#34323a", mark=None, leg=9.6, body=0.84, long=0.96, muzzle=(8.5, 2.1), ear="sharp", tail=2, chest="#8a5230"),  # 도베르만
    dict(seed=13, gore="guts", bare="back", fur="#b09a80", mark=patches("#6a4a36"), leg=6.0, body=1.24, long=0.84, muzzle=(4.0, 3.4), ear="flop", tail=3),  # 불도그
    dict(seed=17, gore="bone", bare="front", fur="#6f757e", mark=patches("#9ca0a2"), leg=8.5, body=1.08, long=1.0, muzzle=(7.0, 2.6), ear="up", tail=11),  # 늑대개
    dict(seed=19, gore="ribs", bare="front", fur="#b8884a", mark=None, leg=8.0, body=1.02, long=1.0, muzzle=(7.0, 2.8), ear="flop", tail=11),  # 리트리버
]


DOG_SETS = {"run": 0, "prowl": 24, "crouch": 48, "leap": 54, "leaps": 12, "skid": 66, "skids": 4, "bite": 70, "wind": 5, "hit": 6, "hurt": 81, "hurts": 5, "tumble": 86, "tumbles": 14, "lie": 99, "cower": 100, "cowers": 14}
DOG_CELLS = 114


def dog_still(front, back, bend=0.35):
    return lambda off, is_front: ((front if is_front else back) + 0.07 * math.sin(off * 3), bend)


def dog_mix(a, b, k):
    """두 자세의 중간"""
    out = {key: mix(a.get(key, 0.0), b.get(key, 0.0), k) for key in ("pitch", "up", "tail", "jaw")}
    out["head"] = mix(a["head"], b["head"], k)
    out["leg"] = lambda off, front: mix(a["leg"](off, front), b["leg"](off, front), k)
    if "plant" in a or "plant" in b:  # 디딘 발 [앞발, 뒷발의 앞뒤 자리]
        out["plant"] = mix(a.get("plant", (1.5, -3.0)), b.get("plant", (1.5, -3.0)), k)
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
    # 맞으면 앞다리가 굽으며 머리와 가슴이 앞쪽 아래로 숙는다. 엉덩이는 남아 등이 비스듬해진다. 발은 디딘 자리에 그대로다
    hurt = dict(pitch=0.3, up=-1.6, head=(-1, 7), leg=still(0.5, 0.1, 0.5), jaw=1.2, tail=5, plant=(3.5, -4.0))
    out += [dog_mix(stand, hurt, t) for t in (0.75, 1.0, 0.82, 0.55, 0.27)]
    n = DOG_SETS["tumbles"]
    for i in range(n):
        q = i / (n - 1) * 7
        out.append(dict(pitch=0.0, up=0.0, head=(-1, -1), leg=still(0.5 - 0.06 * q, 0.1 + 0.05 * q, 0.9), jaw=0.6, turn=-math.pi * 0.94 * (q / 7) ** 0.8, tail=-2))
    # 깨갱: 0~2 앞이 푹 꺼지며 숙는다, 3~8 꼬리를 말고 숙인 채 뒷걸음, 9~11 낮게 떤다, 12~13 일어선다
    yelp = dict(pitch=0.42, up=-2.6, head=(-2, 9), leg=still(0.75, 0.35, 0.8), jaw=1.8, tail=6, shy=True, plant=(4.5, -4.5))
    cower = dict(pitch=0.34, up=-4.2, head=(-3, 8), leg=still(0.75, 1.0, 1.75), jaw=0.3, tail=9, shy=True, plant=(4.0, -3.0))
    out += [dict(dog_mix(hurt, yelp, t), shy=True) for t in (0.5, 1.0, 0.85)]
    for i in range(6):
        ph = -i / 6 * math.tau
        out.append(dict(pitch=0.34 + 0.03 * math.sin(ph * 2), up=-3.2 + 0.4 * math.sin(ph * 2), head=(-3, 8), jaw=0.8, tail=9, shy=True, leg=cower["leg"], plant=(3.0, -3.5), step=ph))
    out += [dict(cower, head=(-3 + q, 8), up=-4.2 + r) for q, r in ((0, 0), (0.8, 0.3), (-0.6, 0))]
    out += [dict(dog_mix(cower, stand, 0.4), shy=True), dog_mix(cower, stand, 0.75)]
    assert len(out) == DOG_CELLS
    return out


def dog_wound(c, b, ch, mid, T, seed, up=1.0):
    """옆구리: 가죽이 뜯겨 근육과 갈비뼈가 드러난 자리. up: 등이 위면 1, 배가 위면 -1"""
    how = b["gore"]
    x0, y0 = mid[0] + 0.5, mid[1] + 0.3 * up
    x1, y1 = ch[0] - 3.0, ch[1] + 0.6 * up
    r0, r1 = 3.2 * T, 4.1 * T
    c.limb((x0 - 1.5, y0), (x1, y1), r0, r1, raw_mat(seed + 51), False)
    if how != "flay":
        c.limb((x0 + 1.5, y0 + 0.4 * up), (x1 - 0.5, y1 + 0.3 * up), r0 * 0.74, r1 * 0.72, CAVE, False)
        n = 4
        for k in range(n):  # 등에서 배로 휘는 갈비뼈
            t = k / (n - 1)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = r0 + (r1 - r0) * t
            for j in range(4):
                q0, q1 = j / 4 * 2 - 1, (j + 1) / 4 * 2 - 1
                bend = 1.5
                c.line((x + bend * (1 - q0 * q0), y + q0 * r * 0.92 * up), (x + bend * (1 - q1 * q1), y + q1 * r * 0.92 * up), ("#ece2c2", "#d6caa6", "#b8ab88", "#8f8468")[j if up > 0 else 3 - j])


def dog_cheek(c, x, y, far, jaw):
    """뜯긴 볼: 이가 귀밑까지 드러난다"""
    c.limb((x - 1.0, y + 1.6), (x + 2.6, y + 2.2), 1.6, 1.3, CAVE, False)
    c.line((x - 1.0, y + 0.2), (x + 2.0, y + 0.4), "#a83a3c")
    for i in range(int(far) + 1):
        c.dot(x + 0.5 + i, y + 2.4 + 0.1 * i, "#efe6c8" if i % 2 == 0 else "#7a5a50", 1, 1.6 if i == int(far) - 1 else 1)
        if i % 2 == 0:
            c.dot(x + 0.9 + i, y + 3.8 + 1.4 * jaw * (i + 1) / far, "#cfc3a2", 1, 1)


def dog_guts(c, x, y, T, swing):
    """갈비뼈 밑의 찢어진 옆구리로 비어져 나온 창자. 배 밑으로는 늘어지지 않는다"""
    pts = [(x + 2.6, y - 1.6), (x - 1.2, y - 0.6), (x - 1.6 + swing * 0.2, y + 1.4), (x + 2.2 + swing * 0.3, y + 1.2), (x + 3.4 + swing * 0.5, y + 3.0)]
    for p, q in zip(pts, pts[1:]):
        c.limb(p, q, 1.15, 1.1, OFFAL)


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
            face = Mat(b["fur"], folds(3, -0.6), seed=seed)  # 얼굴에는 얼룩을 흩지 않는다
            dark = Mat(b["fur"], spread=0.5, seed=seed)
            dark.ramp = (dark.ramp * 0.72).astype(int)
            fx, bx = 11.0 * b["long"], -12.0 * b["long"]
            fy, by = -L * 2 - 1 - hop + pitch * 11, -L * 2 - hop - pitch * 11

            def leg(x, y, off, front, m):
                a, k = pose["leg"](off, front)
                knee = polar((x, y), a, L)
                foot = polar(knee, a - k if front else a + k * 0.9 - 0.55, L)
                if "plant" in pose:  # 발은 바닥에 붙고 무릎이 굽는다
                    dx = pose["plant"][0 if front else 1] + (1.8 if off in (1.2, 4.0) else -1.0)
                    lift = 0.0
                    if "step" in pose:
                        dx += math.sin(pose["step"] + off) * 4.0
                        lift = max(0.0, math.cos(pose["step"] + off)) * 2.6
                    foot = (x + dx, -1.2 - lift)
                    vx, vy = foot[0] - x, foot[1] - y
                    d = min(math.hypot(vx, vy), L * 2 - 0.1)
                    turn = math.atan2(vx, vy) + math.acos(d / (L * 2))
                    knee = polar((x, y), turn, L)
                elif foot[1] > -1.2 and "turn" not in pose:
                    foot = (foot[0], -1.2)
                bare = m is plain and b["bare"] == ("front" if front else "back")
                c.limb((x, y), knee, (3.4 if not front else 2.8) * T, 1.8 * T, raw_mat(seed + 61) if bare and b["gore"] == "flay" else m)
                c.limb(knee, foot, 1.7 * T, 1.1 * T, raw_mat(seed + 62) if bare else m)
                if bare:
                    c.line(along(knee, foot, 0.2), along(knee, foot, 0.85), "#d8ccac")
                c.limb(foot, (foot[0] + 2, foot[1]), 1.2, 1.0, m)
                c.dot(foot[0] + 2.6, foot[1], "#cfc3a2")
            if "turn" in pose:  # 구르듯 뒤집힌다
                t = pose["turn"]
                c.turned = (math.cos(t), math.sin(t), 0.0, by, 0.0, by)
            leg(fx - 1, fy, 1.2, True, dark)
            leg(bx + 1, by, 4.0, False, dark)
            if pose.get("shy"):  # 꼬리를 뒷다리 사이로 만다
                c.limb((bx - 3, by - 1), (bx - 5, by + 4), 1.6, 1.2, coat)
                c.limb((bx - 5, by + 4), (bx - 5 + b["tail"] * 0.8, by + 9), 1.2, 0.7, coat)
            else:
                c.limb((bx - 3, by - 2), (bx - 2 - b["tail"], by - 2 - b["tail"] * 0.3 + pose.get("tail", 0)), 1.6, 0.7, coat)
            mid = (0, (fy + by) / 2)
            c.limb((bx, by - 1), mid, 4.6 * T, 4.2 * T, coat)
            c.limb(mid, (fx, fy - 0.5), 4.8 * T, 6.2 * T, coat)
            if b.get("chest"):
                c.limb((fx + 2, fy + 1), (fx + 3, fy + 3), 2.6, 2.2, Mat(b["chest"]))
            if b["gore"] in ("guts", "ribs") and "turn" not in pose:
                spill = 1.2 * math.sin(pose.get("tail", 0.0) + len(row) * 0.5)
            dog_wound(c, b, (fx, fy - 0.5), mid, T, seed)
            if "guts" in b["gore"]:
                dog_guts(c, mid[0] + 1.6, mid[1] + 1.2 * T, T, spill)
            nx, ny = fx + 8 + pose["head"][0], fy - (7 if T < 1.2 else 4) + pose["head"][1]
            if "turn" not in pose:  # 웅크려도 턱이 땅에 묻히지 않는다
                ny = min(ny, -6.5 - 1.8 * jaw)
            far, fat = b["muzzle"]
            c.limb((fx + 1, fy - 2), (nx, ny), 4.4 * T, 3.4 * T, coat)
            c.limb((nx, ny), (nx + 2, ny), 4.0 * T, 3.6 * T, face)
            c.limb((nx + 2, ny + 0.6), (nx + 1.5 + far, ny + 1.6), fat, fat * 0.65, Mat(b["chest"]) if b.get("chest") else face)
            c.limb((nx + 2, ny + 4), (nx + far, ny + 5 + 1.8 * jaw), 1.4, 0.9, face)
            c.line((nx + 3, ny + 3.6), (nx + 1.5 + far, ny + 3.4), "#d8ceb0")
            c.dot(nx + 2 + far, ny + 0.6, "#120e14", 2, 2)
            if pose.get("shy"):  # 귀를 뒤로 눕힌다
                c.limb((nx - 1, ny - 2.5), (nx - 6.5, ny - 1.0), 1.7, 1.0, dark)
            elif b["ear"] == "flop":
                c.limb((nx - 1.5, ny - 2.5), (nx - 2.5, ny + 2.5), 1.6, 1.3, dark)
            else:
                w = 4.5 if b["ear"] == "up" else 3.2
                c.poly([(nx - 2, ny - 2.5), (nx - 2.5, ny - (8 if w > 4 else 9.5)), (nx - 2 + w, ny - 3)], dark)
            dog_cheek(c, nx, ny, far, jaw)
            c.dot(nx + 1.5, ny - 2.5, "#1a0e14", 4, 1)
            c.dot(nx + 2.5, ny - 1.5, "#ff5a3a", 2, 1)
            leg(fx + 1, fy, 0.0, True, plain)
            leg(bx - 1, by, 2.8, False, plain)
            im = tinted(c.image(), c.a)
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


# k: 크기, plump: 몸통 굵기, bomb: 발에 수류탄. 모습은 friends.py 의 BODIES에 있다
BIRDS = [
    dict(k=1.12, plump=1.0),  # 까마귀
    dict(k=0.92, plump=1.25),  # 비둘기
    dict(k=1.3, plump=1.0),  # 독수리
    dict(k=1.2, plump=1.15, bomb=True),  # 돌연변이: 발에 수류탄
    dict(k=1.2, plump=1.15),  # 돌연변이: 떨군 뒤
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


# --- 보스 -------------------------------------------------------------

def giant():
    """10일: 동물원에서 나와 변이한 고릴라. 원숭이 세 종도 같은 뼈대를 쓴다"""
    me = sys.modules[__name__]
    apes.gorilla(me)
    apes.monkeys(me)


def brutes():
    """거인 좀비 세 모습: 살이 처진 뚱뚱한 몸, 온몸이 근육인 몸, 쇠사슬과 철근이 박힌 작업복. 그림은 giants.py"""
    fat = dict(thigh=20, shin=18, torso=38, uarm=21, farm=22, neck=0.5, head=(6.8, 7.2), rthigh=(15.0, 11.0), rshin=(10.6, 7.6), chest=20, waist=23, rarm=(10.0, 7.6), rfarm=(8.4, 5.2), foot=12, hand=5.8)
    buff = dict(thigh=23, shin=22, torso=40, uarm=23, farm=25, neck=2.5, head=(6.0, 7.0), rthigh=(12.6, 7.6), rshin=(8.4, 4.6), chest=18, waist=10.5, rarm=(10.4, 6.6), rfarm=(8.6, 4.4), foot=12, hand=6.6)
    mule = dict(thigh=22, shin=22, torso=38, uarm=24, farm=26, neck=3, head=(6.8, 7.6), rthigh=(12.2, 9.4), rshin=(9.0, 6.8), chest=16.5, waist=12.5, rarm=(8.4, 6.0), rfarm=(6.6, 4.8), foot=12, hand=6.2)
    zombie_rows([dict(flat="fat", plan=fat, lean=0.06, arm=0.5, fore=0.95), dict(flat="buff", plan=buff, lean=0.2, arm=0.62, fore=1.25, arm2=-0.1, fore2=0.5), dict(flat="mule", plan=mule, lean=0.2)],
                "brute.png", size=(190, 170), origin=(90, 166), gaits=1, splay=0.17, stride=0.3, lift=0.4, knee=0.14, head_lean=0.2, arm=0.42, fore=0.7, arm2=0.05, fore2=0.4, slam=True)


# --- 군체 좀비 ---------------------------------------------------------

def fused():
    """군체 좀비 세 모습. 그림은 fuse.py. 줄 = 모습 * 3 + 던진 수"""
    global fused_looks
    import fuse
    import roles
    me = sys.modules[__name__]
    fuse.G = roles.G = me
    fused_looks = roles.walkers()
    F = fuse.F
    made = many([(fuse.frame, (kind, left, i)) for kind in range(3) for left in (4, 3, 2) for i in range(fuse.N)])
    blank = Image.new("RGBA", (fuse.W, fuse.H))
    rows = [made[r * fuse.N:(r + 1) * fuse.N] for r in range(9)]
    HIT["fused"] = [[x[1] for x in row] for row in rows]
    HANDS["fused"] = [[x[2] for x in row] for row in rows]
    SETS["fused"] = {"walk": F["walk"], "gaits": 1, "cycles": [42.0], "attack": F["tear"], "wind": F["tears"], "hit": F["hits"], "kinds": 1,
                     "swell": F["swells"], "swell_at": F["swell"], "hurt": F["hurt"], "hurts": F["hurts"], "lie": F["hurt"]}
    pack({"fused": ([[x[0] or blank for x in row] for row in rows], "")}, "fused.png")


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
    "sniper": ((18, 2), (11, 3)), "rpg": ((18, 3), (11, 3)), "lmg": ((14.8, 6), (12, 4)), "laser": ((18, 2), (13, 4)),
    "tesla": ((18, 2), (11.5, 4)), "breaker": ((18.5, 3), (13.5, 4)),
    "spear": ((9, 0), (-9, 0)), "hammer": ((23, 0), (11, 0)),
    "knife": ((9, 5), (15, 0)), "bat": ((16, 0), (12, 0)), "axe": ((25, 0), (13, 0)),
    "katana": ((17, 0), (12, 0)), "saw": ((18, -6), (11, 3)), "shield": ((18, 6), (18, -2)),
    "rpg_empty": ((18, 3), (11, 3)), "bow_empty": ((17, 0), (12, 4)),
}
EVOLVED = {
    "pistol2": ((20.4, 0), (15.9, 3.6)), "smg2": ((22, 3), (11, 3)), "bow2": ((18.5, 0), (6, 0)),
    "shotgun2": ((18.5, 3), (9, 3)), "rifle2": ((18.7, 3.4), (10, 3)), "flame2": ((18, 1), (6, 3)),
    "sniper2": ((18.5, 3), (15, 5)), "rpg2": ((18, 5), (10.5, 5)), "lmg2": ((12.6, -11), (-5.2, 1.4)),
    "laser2": ((18.5, 3.4), (13, 5.4)), "tesla2": ((18.5, 2), (11.5, 5)), "breaker2": ((18.5, 4), (13.5, 5.4)),
    "spear2": ((9, 0), (-9, 0)), "hammer2": ((23, 0), (11, 0)), "knife2": ((17.5, -6), (15, 0)),
    "bat2": ((16, 0), (12, 0)), "axe2": ((25, 0), (13, 0)), "katana2": ((17, 0), (12, 0)),
    "saw2": ((18, -8), (10, 3)), "shield2": ((18, 6), (18, -2)),
    "rpg2_empty": ((18, 5), (10.5, 5)), "bow2_empty": ((18.5, 0), (12, 4)),
}
GUNS.update(EVOLVED)
GUNS = {n: tuple(weapons.fitted(n, *p) for p in v) for n, v in GUNS.items()}  # 줄인 그림에 맞춘다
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
    for sleeve in (HERO_ARM, COP_ARM):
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
    rows += doctor.sleeves(STEPS)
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
    """무장 좀비가 들고 나오는 무기. 손잡이가 칸의 가운데고, 15도마다 한 칸씩 그려 둔다. 줄 차례는 data.gd 의 FOE_ARMS 와 같다"""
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
    for f in (baton, fireaxe, dagger):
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


def double(im):
    """두 배로 키우되 계단진 곳을 메워 도트 크기는 그대로 둔다 (Scale2x)"""
    a = np.pad(np.asarray(im.convert("RGBA")), ((1, 1), (1, 1), (0, 0))).view(np.uint32)[..., 0]
    c, n, s, w, e = a[1:-1, 1:-1], a[:-2, 1:-1], a[2:, 1:-1], a[1:-1, :-2], a[1:-1, 2:]
    out = np.repeat(np.repeat(c, 2, 0), 2, 1)
    ok = (n != s) & (w != e)
    for y, x, v, h in ((0, 0, n, w), (0, 1, n, e), (1, 0, s, w), (1, 1, s, e)):
        out[y::2, x::2] = np.where(ok & (v == h), h, c)
    return Image.fromarray(out[..., None].copy().view(np.uint8), "RGBA")


def pet_icon(im, tall=0):
    """동료 그림을 칸 가운데에 놓는다. 작은 새는 두 배로 키운다. tall: 윗몸만 보일 높이"""
    im = im.crop(im.getbbox())
    w, h = ICON[0] * K, ICON[1] * K
    if tall:
        im = im.crop((0, 0, im.width, tall))
    if im.width * 2 <= w + 6 and im.height * 2 <= h + 2:
        im = double(im)
        if im.width > w:
            im = im.crop((im.width - w, 0, im.width, im.height))
    out = Image.new("RGBA", (w, h))
    out.paste(im, ((w - im.width) // 2, h - im.height if tall else (h - im.height) // 2))
    return out


def icons():
    """상점에 보이는 물건 그림"""
    names = [n for n in GUNS if "_" not in n] + list(weapons.GEAR)
    out = many([(weapons.shop_icon, (n,)) for n in names])
    pets = {"crow": (STEP + 2, 0), "boar": (STEP, 0), "owl": (STEP + 2, 28), "survivor": (STEP, 28)}
    for n, (i, tall) in pets.items():
        cols, _, _, nums = TABLE[n]
        x, y, w, h, _, _ = nums[i * 6:i * 6 + 6]
        out.append(pet_icon(Image.open(ART / (n + ".png")).convert("RGBA").crop((x, y, x + w, y + h)), tall))
    sheet([out], "icons.png")
    return names + list(pets)


def muzzles():
    """총마다 총구의 한가운데 [u, v]. 그림에서 가장 앞으로 나온 끝을 찾는다. 쌍권총은 두 곳이다"""
    out = {}
    for name in GUNS:
        if name.split("2")[0].split("_")[0] not in GUN_NAMES or "_" in name:
            continue
        if name.startswith("bow"):  # 다 당긴 화살의 촉 끝 (holds.gd 의 BOW_FULL + gen_bow.py 의 ARROW)
            out[name] = [(34.5, 0.0)]
            continue
        f = weapons.drawn(name)
        ys, xs = np.nonzero(f.a)
        tip = xs.max()
        if name == "pistol2":  # weapons.py 에서 두 총을 놓은 자리
            out[name] = [weapons.fitted(name, 42.4, -4.4), weapons.fitted(name, 33.9, -0.4)]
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
    out += ["}", "## 주인공의 칸마다 [어깨 x, y, 골반 x, y]", "const SPINE := [%s]" % ", ".join("Vector4(%.1f, %.1f, %.1f, %.1f)" % q for q in SPINE),
            "## 좀비가 무기를 쥔 손: 줄마다, 칸마다 (x, y, 각도)", "const HANDS := {"]
    for name, rows in ((n, HANDS[n]) for n in ("walker", "walker_g2", "armor", "fused", "monkey")):
        out.append('\t"%s": [' % name)
        for frames in rows:
            out.append("\t\t[%s]," % ", ".join("Vector3(%s, %s, %s)" % f for f in frames))
        out.append("\t],")
    out += ["}", "## 어둠 속에서 빛나는 눈: 칸마다 [가까운 눈, 먼 눈]. 땅 밑이거나 가려진 칸은 y가 0보다 크다", "const EYES := {"]
    out += ['\t"%s": [%s],' % (n, ", ".join("[Vector2(%.1f, %.1f), Vector2(%.1f, %.1f)]" % (*a, *b) for a, b in v)) for n, v in EYES.items()]
    out += ["}", "const ITEMS := [%s]" % ", ".join('"%s"' % n for n in [*GUNS, *TURNS]),
            "## 무기마다 두 손이 잡는 자리 [뒤쪽 팔, 앞쪽 팔]. x는 총구 쪽, y는 아래쪽", "const GRIPS := {%s}" % ", ".join('"%s": [Vector2(%s, %s), Vector2(%s, %s)]' % (n, *b, *f) for n, (b, f) in GUNS.items()),
            "## 총구의 한가운데 (총의 원점에서). 쌍권총은 두 곳", "const MUZZLES := {%s}" % ", ".join('"%s": [%s]' % (n, ", ".join("Vector2(%s, %s)" % p for p in v)) for n, v in muzzles().items()),
            "## 실제 비율로 줄인 몫 (tools/weapons.py 의 REAL)", "const FIT := {%s}" % ", ".join('"%s": Vector2(%.3f, %.3f)' % (n, *weapons.fit(n)) for n in GUNS),
            "const DROPS := [%s]" % ", ".join('"%s"' % n for n in weapons.DROPS),
            "const ICONS := [%s]" % ", ".join('"%s"' % n for n in icons()), ""]
    (Path(__file__).resolve().parent.parent / "scripts" / "hitbox.gd").write_text("\n".join(out))


if __name__ == "__main__":
    hero()
    survivor()
    me = sys.modules[__name__]
    birds.crow(me)
    birds.owl(me)
    friends.boar(me)
    zombies()
    dog()
    friends.bird(me, BIRDS, bird_poses())
    SETS["bird"] = {**BIRD_SETS, "walk": WALK, "gaits": 1, "cycles": [40.0]}
    giant()
    brutes()
    fused()
    me = sys.modules[__name__]
    import dark
    dark.bake(me)
    doctor.doctor(me)
    half.bake(me)
    import monster
    monster.bake(me)
    items()
    drops()
    limbs()
    held()
    props()
    pieces()
    write_hits()
    write_table(Path(__file__).resolve().parent.parent / "scripts" / "cells.gd", "Cells", "tools/gen_sprites.py 가 만든 그림의 자리표. 손으로 고치지 않는다.")
