"""속성탄의 흔적(art/status.png). 소이, 냉각, 맹독, 출혈, 전격이 총알, 맞는 순간, 몸에 남는 모습까지 저마다 다르다.

y 0    : 총알 꼬리 5줄 x 4칸 (칸 48x12, 머리가 (43, 6))
y 60   : 맞는 순간 4줄(소이, 냉각, 맹독, 출혈) x 7칸 (칸 40x40, 맞은 자리 (14, 20), 오른쪽으로 튄다)
y 220  : 몸에 낀 서리 6가지 (칸 16x14) / 매달린 고드름 6가지 (칸 8x12, x 96부터)
y 236  : 검게 번진 핏줄 4가지 x 자라는 4칸 (칸 20x20)
y 316  : 부풀었다 터지는 고름 물집 6칸 (칸 9x9) / 입에서 흐르는 거품 6칸 (칸 12x18, x 64부터) / 그을음 4가지 (칸 12x10, x 144부터)
y 336  : 심장 박자로 뿜는 피 8칸 (칸 32x28, 상처 (4, 14)) x 2가지"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

from pixel import blotch

FIRE = [(98, 30, 26), (206, 58, 24), (255, 138, 36), (255, 206, 84), (255, 250, 214)]
SMOKE = [(38, 35, 42), (62, 56, 60), (92, 82, 82)]
ICE = [(44, 74, 106), (88, 140, 178), (142, 196, 224), (198, 232, 246), (246, 253, 255)]
PUS = [(20, 42, 14), (46, 90, 16), (94, 156, 20), (164, 220, 36), (228, 255, 126)]  # 독은 노란 기가 도는 형광 초록. 산성 침의 보라, 달러의 푸른 초록과 다르다
VEIN = [(10, 20, 12), (20, 42, 18), (38, 72, 24)]
BLOOD = [(48, 8, 14), (86, 14, 22), (128, 22, 30), (172, 38, 42), (214, 82, 74)]
ZAP = [(28, 63, 156), (63, 140, 240), (159, 228, 255), (255, 255, 255)]


class Sheet:
    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)

    def dot(self, x, y, c):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < self.a.shape[1] and 0 <= y < self.a.shape[0]:
            self.a[y, x] = (*c, 255)

    def rim(self, c):
        on = self.a[..., 3] > 0
        p = np.pad(on, 1)
        self.a[~on & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])] = (*c, 255)

    def image(self):
        return Image.fromarray(self.a)


def field(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    return xx + 0.5, yy + 0.5


def paint(s, on, tone, ramp):
    s.a[on, :3] = np.array(ramp)[np.clip(tone, 0, len(ramp) - 1).astype(int)][on]
    s.a[on, 3] = 255


# --- 꼬리 -------------------------------------------------------------

def tail(kind, k):
    s = Sheet(48, 12)
    r = random.Random(kind * 10 + k)
    ph = k / 4 * math.tau
    long = (30, 26, 24, 26, 30)[kind]
    ramp = (FIRE, ICE, PUS, BLOOD, ZAP)[kind]
    if kind == 4:  # 꺾이는 가는 번개
        y = 6.0
        for i in range(long):
            if i % 4 == 0:
                step = r.choice((-1, 1)) * (1 if i > 3 else 0)
            y = min(9, max(3, y + step * (0.5 if i % 4 < 2 else 0)))
            s.dot(43 - i, y, ZAP[3] if i < 16 else ZAP[2])
            if i % 7 == 3:
                for q in range(1, 4):
                    s.dot(43 - i - q, y + (q if r.random() < 0.5 else -q), ZAP[2] if q < 2 else ZAP[1])
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            s.dot(43 + dx, 6 + dy, ZAP[3])
        return s.image()
    for i in range(long):
        u = i / long
        wide = {0: 2.4 * math.sin(min(1, u * 3 + 0.35) * math.pi / 2) * (1 - u) ** 0.7, 1: 1.15 * (1 - u) + (0.7 if (i + k) % 5 == 0 and u < 0.6 else 0), 2: 1.7 * (1 - u) ** 0.6, 3: 1.2 * (1 - u) ** 0.5}[kind]
        mid = 6 + {0: math.sin(i * 0.6 - ph) * 1.4 * u, 1: 0, 2: math.sin(i * 0.4 - ph) * 0.9 * u, 3: math.sin(i * 0.35 - ph) * 0.7 * u}[kind]
        gap = kind in (2, 3) and u > 0.45 and (i + k * 2) % 6 > 3 or kind == 0 and u > 0.55 and (i + k * 3) % 5 > 2
        if gap:
            continue
        for y in range(12):
            d = abs(y + 0.5 - mid)
            if d <= max(0.5, wide):
                t = 4.2 - u * 4.0 - d * 0.8
                s.dot(43 - i, y, ramp[max(0, min(4, int(t)))])
    if kind == 1:  # 얼음 가루가 별처럼 흩어진다
        for n in range(6):
            x, y = 38 - n * 6 - (k * 2) % 6, 6 + (-1) ** n * r.uniform(1.6, 4)
            s.dot(x, y, ICE[4])
            if n % 2 == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    s.dot(x + dx, y + dy, ICE[2])
    if kind == 0:
        for n in range(4):
            s.dot(30 - n * 7 - k * 1.7, 6 - r.uniform(2, 4.5), FIRE[r.choice((2, 3))])
    if kind in (2, 3):  # 뒤로 처지는 방울
        for n in range(3):
            x, y = 28 - n * 8 - k * 2, 7 + r.uniform(0.6, 3)
            for dx, dy, c in ((0, 0, 3), (1, 0, 2), (0, 1, 1)):
                s.dot(x + dx, y + dy, ramp[c])
    return s.image()


# --- 맞는 순간 ---------------------------------------------------------

def strike(kind, k):
    s = Sheet(40, 40)
    X, Y = field(40, 40)
    r = random.Random(kind * 7 + 3)
    t = k / 6
    cx, cy = 14, 20
    if kind == 0:  # 맞은 자리에서 불길이 혀처럼 솟아 옆으로 번진다
        f = np.full((40, 40), -9.0)
        for n in range(7):
            a = r.uniform(-1.9, 0.5)
            go = 1 - (1 - min(1, t * 1.7)) ** 2
            far = r.uniform(3, 12) * go
            x, y = cx + math.cos(a) * far, cy + math.sin(a) * far - 7 * t * t
            size = r.uniform(3.6, 6.4) * (0.5 + 0.8 * go) * (1 - 0.75 * max(0, t - 0.35))
            f = np.maximum(f, 1 - np.hypot(X - x, (Y - y) * 0.82) / max(0.6, size))
        f += (blotch(X, Y + k * 5, 4.0, 5) - 0.5) * 0.7
        on = f > 0.02 + max(0, t - 0.5) * 0.9
        heat = f * 3.4 + 2.3 - t * 3.3
        paint(s, on, np.where(heat < 0, 0, heat), FIRE)
        for n in range(9):  # 불씨와 재
            a, v = r.uniform(-2.4, 0.4), r.uniform(9, 22)
            x, y = cx + math.cos(a) * v * t, cy + math.sin(a) * v * t + 5 * t * t
            if t < r.uniform(0.6, 1.1):
                s.dot(x, y, FIRE[3] if t < 0.4 else FIRE[2] if n % 2 else SMOKE[2])
    elif kind == 1:  # 결정이 여러 갈래로 터져 나와 조각조각 떨어진다
        go = 1 - (1 - min(1, t * 2.2)) ** 2
        for n in range(9):
            a = n / 9 * math.tau + r.uniform(-0.25, 0.25)
            long = r.uniform(7, 14) * go
            back = 14 * max(0, t - 0.35)
            for i in range(int(long * 2)):
                q = i / 2
                if q < back:
                    continue
                wide = 1.5 * (1 - q / max(1, long)) + 0.3
                x, y = cx + math.cos(a) * q, cy + math.sin(a) * q + 12 * max(0, t - 0.4) ** 2 * (1 + n % 3)
                s.dot(x, y, ICE[4] if q < long * 0.55 else ICE[3])
                if wide > 0.9:
                    s.dot(x - math.sin(a), y + math.cos(a), ICE[2])
        for n in range(8):  # 떨어지는 조각
            a, v = r.uniform(-2.6, 0.5), r.uniform(10, 20)
            x, y = cx + math.cos(a) * v * t, cy + math.sin(a) * v * t + 14 * t * t
            if t > 0.1:
                for dx, dy, c in ((0, 0, 4), (1, 0, 3), (0, 1, 2), (1, 1, 1))[: 4 if n % 2 else 2]:
                    s.dot(x + dx, y + dy, ICE[c])
        if t < 0.6:
            s.rim(ICE[0])
    elif kind == 2:  # 걸쭉한 고름이 터져 늘어진다
        f = np.full((40, 40), -9.0)
        for n in range(10):
            a = r.uniform(-2.5, 0.9)
            v = r.uniform(4, 15)
            go = 1 - (1 - min(1, t * 1.6)) ** 2
            x, y = cx + math.cos(a) * v * go, cy + math.sin(a) * v * go + 15 * t * t
            size = r.uniform(1.6, 4.0) * (1 - 0.62 * t)
            f = np.maximum(f, 1 - np.hypot(X - x, (Y - y) * (1 - 0.35 * t)) / size)
            for q in range(5):  # 끈끈하게 이어진 실
                u = q / 5
                f = np.maximum(f, 1 - np.hypot(X - (cx + (x - cx) * u), Y - (cy + (y - cy) * u)) / max(0.5, 1.5 * (1 - t * 1.4)))
        on = f > 0
        paint(s, on, f * 2.6 + 1.4 + (cy - Y) * 0.05, PUS)
        s.rim(PUS[0])
        for n in range(3):  # 반짝이는 점
            pass
    else:  # 굵은 핏줄기가 앞으로 확 뻗는다
        go = 1 - (1 - min(1, t * 1.8)) ** 2
        for n in range(8):
            a = r.uniform(-0.75, 0.35)
            v = r.uniform(9, 24)
            for q in range(14):
                u = q / 14
                if u < t * 1.25 - 0.35:
                    continue
                w = u * go
                x, y = cx + math.cos(a) * v * w, cy + math.sin(a) * v * w + 16 * (w * max(t, 0.25)) ** 2
                s.dot(x, y, BLOOD[3 if u > 0.55 else 2])
                if u > 0.6 and n % 2 == 0:
                    s.dot(x, y + 1, BLOOD[1])
                    s.dot(x + 1, y, BLOOD[4] if u > 0.9 else BLOOD[2])
    return s.image()


# --- 몸에 남는 것 -------------------------------------------------------

def rime(k):
    """옷과 살 위에 낀 서리: 들쭉날쭉한 결정 덩어리"""
    s = Sheet(16, 14)
    X, Y = field(16, 14)
    r = random.Random(k + 60)
    f = np.full((14, 16), -9.0)
    for n in range(4):
        x, y, z = r.uniform(5, 11), r.uniform(4.5, 9.5), r.uniform(2.4, 4.2)
        f = np.maximum(f, 1 - (np.abs(X - x) * r.uniform(0.7, 1.2) + np.abs(Y - y) * r.uniform(0.7, 1.2)) / z)
    for n in range(5):  # 뾰족한 결정
        a, x, y = r.uniform(0, math.tau), r.uniform(5, 11), r.uniform(4, 10)
        for q in range(5):
            f[int(min(13, max(0, y + math.sin(a) * q))), int(min(15, max(0, x + math.cos(a) * q)))] = 0.7 - q * 0.12
    on = f > 0
    tone = 1.5 + f * 2.4 + (blotch(X, Y, 2.2, k) - 0.5) * 3 - (Y - 7) * 0.16
    paint(s, on, tone, ICE)
    return s.image()


def icicle(k):
    s = Sheet(8, 12)
    long, x0 = 5 + k % 3 * 2, 3.5
    for y in range(long + 1):
        w = 2.2 * (1 - y / (long + 1)) + 0.4
        for x in range(8):
            d = x + 0.5 - x0 - (0.25 * y if k % 2 else 0)
            if abs(d) <= w:
                s.dot(x, y, ICE[4] if d < -0.2 else ICE[3] if y < long * 0.6 else ICE[2])
    if k > 2:
        s.dot(6, 0, ICE[3]), s.dot(6, 1, ICE[2]), s.dot(6, 2, ICE[3])
    s.rim(ICE[0])
    return s.image()


def veins(look, step):
    """상처에서 살을 타고 번지는 검은 핏줄. step 만큼 자란다"""
    s = Sheet(20, 20)
    r = random.Random(look * 3 + 1)
    out = []

    def grow(x, y, a, left, deep):
        for i in range(left):
            out.append((x, y, deep, len(out)))
            a += r.uniform(-0.5, 0.5)
            x, y = x + math.cos(a), y + math.sin(a)
            if deep < 2 and r.random() < 0.24:
                grow(x, y, a + r.choice((-0.9, 0.9)), left - i - 1, deep + 1)

    for n in range(5):
        grow(10, 10, n / 5 * math.tau + r.uniform(-0.4, 0.4), 9, 0)
    lim = (3.2, 5.6, 7.8, 10)[step]
    for x, y, deep, _ in out:
        if math.hypot(x - 10, y - 10) < lim:
            s.dot(x + 1, y + 1, VEIN[2])
    for x, y, deep, _ in out:
        if math.hypot(x - 10, y - 10) < lim:
            s.dot(x, y, VEIN[0] if deep < 2 else VEIN[1])
    for x, y, c in ((9, 9, 0), (10, 9, 1), (9, 10, 1), (10, 10, 0), (11, 10, 1), (10, 11, 2)):
        s.dot(x, y, VEIN[c])
    return s.image()


def blister(k):
    s = Sheet(9, 9)
    X, Y = field(9, 9)
    rad = (1.2, 2.1, 2.9, 3.5, 3.9, 0)[k]
    if k == 5:  # 터진 자국
        for a in range(8):
            for q in (2.4, 3.6):
                s.dot(4.5 + math.cos(a * 0.785) * q, 4.5 + math.sin(a * 0.785) * q, PUS[3 if a % 2 else 2])
        for x, y in ((4, 4), (5, 4), (4, 5), (3, 4), (4, 3)):
            s.dot(x, y, PUS[0])
        return s.image()
    d = np.hypot(X - 4.5, Y - 4.5)
    paint(s, d < rad, 3.4 - (X + Y - 6.4) * 0.42 - (d > rad - 0.9) * 0.9, PUS)
    if k > 1:
        s.dot(3, 3, (250, 240, 196))
    return s.image()


def foam(k):
    """입에서 흘러 턱을 타고 떨어지는 탁한 거품"""
    s = Sheet(12, 18)
    r = random.Random(4)
    for n in range(9):
        x = 6 + r.uniform(-3, 3) * (1 - n / 14)
        y = 2 + (n * 1.35 + k * 0.7) % 11
        q = r.uniform(0.9, 1.9) * (1 - y / 22)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if math.hypot(dx, dy) <= q:
                    s.dot(x + dx, y + dy, PUS[4] if dx + dy < -0.5 else PUS[3] if dx + dy < 1 else PUS[2])
    y = 11 + k
    for q in range(3):
        s.dot(6, y + q * 0.9, PUS[3 - q])
    s.rim(PUS[1])
    return s.image()


def soot(k):
    s = Sheet(12, 10)
    X, Y = field(12, 10)
    f = 1 - np.hypot((X - 6) / 5.4, (Y - 5) / 4.2) + (blotch(X, Y, 2.4, k + 30) - 0.5) * 1.1
    paint(s, f > 0.12, f * 1.2, [(18, 13, 14), (30, 22, 22)])
    hot = (f > 0.12) & (f < 0.3) & (blotch(X, Y, 1.6, k + 9) > 0.62)
    s.a[hot, :3] = FIRE[2]
    return s.image()


def pulse(look, k):
    """두근, 하고 솟았다 잦아드는 핏줄기"""
    s = Sheet(32, 28)
    r = random.Random(look + 5)
    t = k / 7
    for n in range(5):
        a = r.uniform(-0.95, -0.25)
        v = r.uniform(26, 44) * (1 - 0.12 * n)
        born = n * 0.035
        for q in range(26):
            age = t * 1.05 - born - q * 0.017
            hold = 0.34  # 이만큼만 뿜고 끊긴다
            if age < 0 or t - age > hold + born:
                continue
            x, y = 4 + math.cos(a) * v * age, 14 + math.sin(a) * v * age + 46 * age * age
            s.dot(x, y, BLOOD[4 if q == 0 else 3 if q < 9 else 2])
            if q < 14 and n < 3:
                s.dot(x, y + 1, BLOOD[1 if q > 5 else 2])
    if k < 5:
        for x, y, c in ((3, 13, 1), (4, 13, 3), (3, 14, 2), (4, 14, 4), (5, 14, 2), (4, 15, 1)):
            s.dot(x, y, BLOOD[c])
    return s.image()


if __name__ == "__main__":
    page = Image.new("RGBA", (288, 392))
    for kind in range(5):
        for k in range(4):
            page.paste(tail(kind, k), (k * 48, kind * 12))
    for kind in range(4):
        for k in range(7):
            page.paste(strike(kind, k), (k * 40, 60 + kind * 40))
    for k in range(6):
        page.paste(rime(k), (k * 16, 220))
        page.paste(icicle(k), (96 + k * 8, 220))
    for look in range(4):
        for k in range(4):
            page.paste(veins(look, k), (k * 20, 236 + look * 20))
    for k in range(6):
        page.paste(blister(k), (k * 9, 316))
        page.paste(foam(k), (64 + k * 12, 316))
    for k in range(4):
        page.paste(soot(k), (144 + k * 12, 316))
    for look in range(2):
        for k in range(8):
            page.paste(pulse(look, k), (k * 32, 336 + look * 28))
    page.save(Path(__file__).resolve().parent.parent / "art" / "status.png")
