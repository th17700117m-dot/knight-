"""좀비 목소리, 주인공의 신음, 발소리를 합성해서 sfx/*.wav 로 저장하고 크기를 잰다.
실행: python3 tools/gen_voices.py          모두 만든다
      python3 tools/gen_voices.py moan crow  이름이 이렇게 시작하는 것만
      python3 tools/gen_voices.py --check    이미 있는 파일의 크기만 잰다
gen_sfx.py 와 달리 파일마다 난수 줄기가 따로라서 하나를 고쳐도 다른 소리가 안 바뀐다."""
import sys
import wave
import zlib
from pathlib import Path

import numpy as np

SR = 32000
OUT = Path(__file__).resolve().parent.parent / "sfx"
PEAK = 0.8  # 어떤 소리도 이보다 높이 안 올라간다
rng = np.random.default_rng(0)


# --- 재료 -------------------------------------------------------------

def count(d):
    return int(SR * d)


def t(d):
    return np.arange(count(d)) / SR


def noise(d):
    return rng.uniform(-1, 1, count(d))


def curve(d, *points):
    """(때 0~1, 값) 점들을 부드럽게 잇는다"""
    x = np.linspace(0, 1, count(d))
    at, v = zip(*points)
    k = np.interp(x, at, v)
    w = max(3, count(0.012))
    return np.convolve(np.pad(k, w, "edge"), np.hanning(w) / np.hanning(w).sum(), "same")[w:-w]


def drift(d, rate, amount):
    """천천히 흔들리는 난수. 사람 목소리의 떨림에 쓴다"""
    n = max(4, int(d * rate) + 3)
    return np.interp(np.linspace(0, n - 1, count(d)), np.arange(n), rng.normal(0, amount, n))


def mix(*parts):
    out = np.zeros(max(len(p) for p in parts))
    for p in parts:
        out[: len(p)] += p
    return out


def at(sec, s):
    return np.concatenate([np.zeros(count(sec)), s])


def spectral(s, gain):
    """gain(때 0~1, 주파수 배열)대로 소리를 깎는다. 짧은 조각으로 나눠 겹쳐 더하니 때마다 다르게 깎을 수 있다"""
    size, hop = 1024, 256
    win = np.sqrt(np.hanning(size + 1)[:-1])
    pad = np.concatenate([np.zeros(size), s, np.zeros(size * 2)])
    out = np.zeros(len(pad))
    f = np.fft.rfftfreq(size, 1 / SR)
    for i in range(0, len(pad) - size, hop):
        k = min(1.0, max(0.0, (i - size / 2) / max(1, len(s))))
        out[i:i + size] += np.fft.irfft(np.fft.rfft(pad[i:i + size] * win) * gain(k, f), size) * win
    return out[size:size + len(s)] * hop * 2 / size


def band(s, lo, hi, steep=4):
    """lo~hi 만 남긴다"""
    f = np.fft.rfftfreq(len(s), 1 / SR)
    g = 1 / np.sqrt(1 + (f / hi) ** (2 * steep))
    if lo > 0:
        g = g / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * steep))
    return np.fft.irfft(np.fft.rfft(s) * g, len(s))


def hump(d, up, down, power=1.0):
    """up초에 걸쳐 커지고 down초에 걸쳐 잦아든다"""
    x = t(d)
    return (np.clip(x / up, 0, 1) * np.clip((d - x) / down, 0, 1)) ** power


def hit(d, k):
    x = t(d)
    return np.exp(-k * x) * np.minimum(1, x * 1200)


def sweep(d, f0, f1, k=6.0):
    f = f1 + (f0 - f1) * np.exp(-k * t(d) / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


# --- 목 ---------------------------------------------------------------

def cords(f0, rough=0.0, breath=0.1):
    """성대: 톱니처럼 닫히는 숨의 맥박. rough는 거친 쉰 소리, breath는 새는 숨"""
    d = len(f0) / SR
    f0 = f0 * (1 + drift(d, 90, 0.012 + rough * 0.05) + 0.018 * np.sin(2 * np.pi * 5.2 * t(d) + rng.random() * 6))
    ph = np.cumsum(f0) / SR
    turn, p = np.floor(ph).astype(int), ph % 1.0
    flow = np.where(p < 0.42, 0.5 - 0.5 * np.cos(np.pi * p / 0.42), np.where(p < 0.6, np.cos(np.pi / 2 * (p - 0.42) / 0.18), 0.0))
    beat = 1 + rng.normal(0, 0.06 + rough * 0.35, turn[-1] + 2)  # 맥박마다 세기가 다르다
    beat *= np.where(np.arange(len(beat)) % 2 == 0, 1.0, 1.0 - rough * 0.55)  # 한 번 걸러 약해지면 그르렁거린다
    buzz = np.diff(flow * np.maximum(beat, 0.05)[turn], prepend=0.0)
    buzz /= np.sqrt(np.mean(buzz ** 2)) + 1e-9
    air = band(rng.uniform(-1, 1, len(p)) * (0.3 + 0.7 * flow), 400, 5000, 1)
    return buzz + air / (np.sqrt(np.mean(air ** 2)) + 1e-9) * breath


def mouth(s, vowels, width=1.0, tilt=0.0):
    """입 모양: (때, [공명 주파수들]) 사이를 옮겨 간다"""
    when = [v[0] for v in vowels]
    forms = np.array([v[1] for v in vowels], float)
    amps = [1.0, 0.8, 0.55, 0.35, 0.2]

    def gain(k, f):
        g = np.full(len(f), 0.012)
        for i in range(forms.shape[1]):
            c = np.interp(k, when, forms[:, i])
            bw = (45 + c * 0.045) * width
            g = g + amps[i] / np.sqrt(1 + ((f - c) / bw) ** 2)
        return g * (1 + f / 800) ** tilt * (1 - np.exp(-(f / 60) ** 2))
    return spectral(s, gain)


EU, EUK = [375, 1330, 2350, 3350], [310, 1680, 2080, 3250]  # 으, 기역 받침 앞의 으
UH, OH, AH, EH, MM = [520, 1080, 2450, 3400], [430, 820, 2400, 3300], [720, 1180, 2550, 3500], [540, 1650, 2500, 3500], [270, 900, 2200, 3100]


def size(vowel, k):
    """k가 크면 목이 짧다(여자, 작은 짐승)"""
    return [f * k for f in vowel]


def throat(d, pitch, vowels, rough=0.3, breath=0.25, up=0.12, down=0.35, width=1.0, big=1.0):
    s = cords(curve(d, *pitch), rough, breath)
    s = mouth(s, [(k, size(v, big)) for k, v in vowels], width)
    s = s * hump(d, up, down) * (1 + drift(d, 7, 0.12))
    return s / (np.abs(s).max() + 1e-9)


def bubbles(d, n, lo, hi, long=0.06, rise=lambda k: 1.0):
    """젖은 거품이 올라와 터진다"""
    out = np.zeros(count(d))
    for _ in range(n):
        when = rng.random() ** 0.8 * (d - long * 1.6)
        f, l = rng.uniform(lo, hi), long * rng.uniform(0.6, 1.5)
        x = t(l)
        pop = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.9 * x / l)) / SR) * np.sin(np.pi * x / l) ** 0.6 * np.exp(-2.5 * x / l)
        i = count(when)
        pop = pop[: len(out) - i]
        out[i:i + len(pop)] += pop * rng.uniform(0.4, 1.0) * rise(when / d)
    return out


def crack(d, n):
    """뼈가 꺾인다: 마른 딱 소리가 잇달아 난다"""
    out = np.zeros(count(d))
    when = 0.0
    for _ in range(n):
        x = 0.028
        snap = band(noise(x), 700, 4200, 2) * hit(x, 240) + 0.7 * np.sin(2 * np.pi * rng.uniform(500, 1100) * t(x)) * hit(x, 170)
        i = count(when)
        snap = snap[: max(0, len(out) - i)]
        out[i:i + len(snap)] += snap * rng.uniform(0.5, 1.0)
        when += rng.uniform(0.018, 0.075)
    return out / (np.abs(out).max() + 1e-9)


def metal(d, base, k=22):
    parts = [(1.0, 1.0), (1.63, 0.8), (2.41, 0.6), (3.77, 0.35), (5.2, 0.2)]
    s = sum(a * np.sin(2 * np.pi * base * m * rng.uniform(0.99, 1.01) * t(d)) * hit(d, k * (0.7 + 0.3 * m)) for m, a in parts)
    return s + band(noise(d), 1500, 7000, 1) * hit(d, 150) * 0.8


def flaps(d, rate, lo, hi, soft=1.0):
    """날갯짓: 바람을 치는 소리"""
    beat = np.maximum(0, np.sin(2 * np.pi * rate * t(d) + 0.4 * np.sin(5 * t(d)))) ** (2.5 / soft)
    return band(noise(d), lo, hi, 2) * beat * (1 + drift(d, rate, 0.25)) * hump(d, 0.05, 0.15)


def slap(d, lo, hi, k):
    return band(noise(d), lo, hi, 2) * hit(d, k)


# --- 소리 -------------------------------------------------------------

def moan(i, sex):
    """일반 좀비의 신음"""
    f, big = (rng.uniform(88, 108), 1.0) if sex == "m" else (rng.uniform(172, 205), 1.17)
    d = [1.25, 0.95, 1.5][i]
    bend = [[(0, 0.86), (0.35, 1.06), (1, 0.74)], [(0, 1.1), (0.3, 1.0), (1, 0.82)], [(0, 0.9), (0.25, 0.98), (0.6, 1.12), (1, 0.7)]][i]
    lips = [[(0, MM), (0.3, UH), (1, OH)], [(0, AH), (0.5, UH), (1, MM)], [(0, OH), (0.55, AH), (1, UH)]][i]
    return throat(d, [(k, f * v) for k, v in bend], lips, 0.45, 0.4, 0.2, 0.5, 1.15, big)


def runner(i):
    """달리는 좀비: 거친 숨과 빠른 맨발"""
    d = 1.05
    out = np.zeros(count(d))
    step = [0.3, 0.27, 0.33][i]
    big = [1.0, 1.0, 1.15][i]
    when, inward = 0.0, False
    while when + step * 0.9 < d:
        x = step * 0.82
        air = mouth(noise(x), [(0, size(EH if inward else AH, big)), (1, size(UH, big))], 1.8) * hump(x, 0.05, 0.12)
        s = air / np.abs(air).max() * (0.5 if inward else 0.8)
        if not inward:
            s = s + 0.6 * throat(x, [(0, 150 * big), (1, 105 * big)], [(0, AH), (1, UH)], 0.8, 0.6, 0.03, 0.12, 1.3, big)
        out = mix(out, at(when, s))[: len(out)]
        when, inward = when + step, not inward
    for j in range(7):
        foot = mix(sweep(0.07, 170, 70) * hit(0.07, 55), slap(0.05, 400, 2600, 90) * 0.7) * rng.uniform(0.35, 0.5)
        out = mix(out, at(0.02 + j * 0.145 + rng.uniform(0, 0.01), foot))[: count(d)]
    return out


def growl(i):
    d = [0.9, 1.15, 0.8][i]
    f = [78, 64, 88][i]
    s = throat(d, [(0, f * 0.9), (0.4, f * 1.1), (1, f * 0.85)], [(0, [380, 950, 2100, 3300]), (1, [430, 1150, 2300, 3300])], 0.95, 0.5, 0.12, 0.25, 1.4)
    return s * (0.62 + 0.38 * np.sin(2 * np.pi * (23 + 3 * i) * t(d) + drift(d, 20, 0.6)))


def bark(i):
    def one(f, d=0.16):
        return throat(d, [(0, f * 0.75), (0.2, f * 1.15), (1, f * 0.6)], [(0, [500, 1100, 2400, 3300]), (0.3, [850, 1500, 2700, 3600]), (1, [480, 1000, 2300, 3300])], 0.6, 0.7, 0.012, 0.09, 1.3)
    f = [260, 230, 290][i]
    return mix(one(f), at(0.26, one(f * 0.94) * 0.9)) if i != 1 else mix(one(f, 0.2), at(0.05, growl(2)[: count(0.4)] * 0.3 * hump(0.4, 0.05, 0.2)))


def yelp(i):
    """깨갱: 높이 치솟았다 떨어지는 짧은 비명, 뒤에 낑낑"""
    def one(f, d):
        s = cords(curve(d, (0, f * 0.7), (0.18, f * 1.5), (0.5, f * 1.15), (1, f * 0.6)), 0.25, 0.3)
        return mouth(s, [(0, [900, 1700, 3000]), (0.3, [1300, 2300, 3600]), (1, [800, 1600, 2900])], 1.3) * hump(d, 0.01, 0.08)
    a, b = one([620, 700][i], 0.2), one([540, 600][i], 0.15)
    return mix(a / np.abs(a).max(), at(0.24, b / np.abs(b).max() * 0.5))


def bomber(i):
    d = [1.1, 1.3][i]
    low = throat(d, [(0, 82), (0.5, 92), (1, 70)], [(0, MM), (0.5, OH), (1, MM)], 0.6, 0.3, 0.2, 0.4, 1.3, 0.88)
    return low * 0.45 + bubbles(d, 26, 140, 420, 0.075) * hump(d, 0.1, 0.25) * 0.6


def swell():
    """폭발 좀비가 부푼다: 1초 동안 점점 급하게 끓는다"""
    d = 1.0
    up = curve(d, (0, 0.35), (1, 1.0))
    boil = bubbles(d, 34, 180, 420, 0.07) + bubbles(d, 60, 420, 1100, 0.035, lambda k: k * 1.4)
    strain = throat(d, [(0, 85), (0.6, 125), (1, 210)], [(0, OH), (1, AH)], 0.7, 0.4, 0.05, 0.03, 1.2, 0.95)
    hiss = band(noise(d), 1800, 6000, 1) * curve(d, (0, 0), (0.4, 0.05), (1, 0.35))
    return (boil * 0.5 + strain * 0.55 + hiss * 0.6) * up


def spitter(i):
    """침이 목에서 끓는다"""
    d = [0.6, 0.75, 0.9][i]
    wet = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(24 + drift(d, 16, 7)) / SR)
    s = throat(d, [(0, 96), (0.6, 112), (1, 88)], [(0, [420, 1300, 2300, 3200]), (1, [600, 1500, 2500, 3300])], 0.85, 0.9, 0.06, 0.2, 1.3) * (0.25 + 0.75 * wet ** 1.5)
    return s * 0.8 + bubbles(d, 22, 300, 900, 0.03) * hump(d, 0.05, 0.15) * 0.4


def muffled(s, hi=850):
    return band(s, 90, hi, 2) + band(s, 280, 420, 2) * 0.6


def armor(i):
    """투구 속에서 막힌 신음과 장비가 부딪는 소리"""
    d = [0.95, 1.1, 0.85][i]
    s = muffled(moan([0, 1, 1][i], "m")[: count(d)] * 1.0)
    s = mix(s / np.abs(s).max() * 0.8, np.zeros(count(d)))
    for when in ([0.05, 0.17], [0.4, 0.5, 0.68], [0.02, 0.3])[i]:
        s = mix(s, at(when, metal(0.22, rng.uniform(620, 980), 26) * rng.uniform(0.16, 0.26)))[: count(d)]
    return s * hump(d, 0.01, 0.12)


def firemask(i):
    """소방관의 호흡기: 들숨, 딸깍, 날숨"""
    a, b = [0.55, 0.65][i], [0.75, 0.7][i]
    inn = mouth(noise(a), [(0, [900, 1900, 3100, 4200]), (1, [1200, 2300, 3300, 4300])], 1.6) * hump(a, 0.18, 0.08)
    out = mouth(noise(b), [(0, [420, 900, 1900, 3000]), (1, [330, 760, 1700, 2900])], 1.5) * hump(b, 0.05, 0.45)
    valve = metal(0.05, 1500, 120) * 0.2
    voice = muffled(throat(b, [(0, 96), (1, 78)], [(0, UH), (1, MM)], 0.6, 0.2, 0.05, 0.3), 700)
    return mix(inn / np.abs(inn).max() * 0.55, at(a, valve), at(a + 0.05, out / np.abs(out).max() * 0.75 + voice * 0.45))


def brute(i):
    """거인: 가슴에서 울리는 낮은 포효"""
    d = [1.5, 1.8][i]
    s = throat(d, [(0, 50), (0.3, 66), (1, 42)], [(0, [240, 620, 1700, 2700]), (0.4, [420, 850, 1900, 2800]), (1, [260, 600, 1700, 2700])], 0.9, 0.5, 0.18, 0.6, 1.4)
    return s + np.sin(2 * np.pi * np.cumsum(curve(d, (0, 48), (0.3, 62), (1, 40))) / SR) * hump(d, 0.2, 0.7) * 0.35


def brutestep(i):
    d = 0.42
    return mix(sweep(d, [95, 84][i], 36) * hit(d, 11), band(noise(d), 60, 260, 2) * hit(d, 14) * 1.3, slap(0.2, 300, 1500, 40) * 0.35)


def fused(i):
    """여러 목이 겹친 신음과 뼈 꺾임"""
    d = [1.35, 1.6, 1.2][i]
    s = np.zeros(count(d))
    for when, sex, pick, vol in ([(0.0, "m", 0, 0.8), (0.12, "f", 1, 0.5), (0.2, "m", 1, 0.6)], [(0.0, "m", 2, 0.8), (0.1, "m", 0, 0.6), (0.3, "f", 0, 0.5)], [(0.0, "f", 1, 0.5), (0.05, "m", 1, 0.8), (0.15, "m", 0, 0.7)])[i]:
        s = mix(s, at(when, moan(pick, sex) * vol))[: count(d)]
    snap = crack(0.45, [6, 8, 5][i])
    return mix(s * 0.6, at([0.55, 0.2, 0.7][i], snap * 0.5))[: count(d)] * hump(d, 0.01, 0.3)


def monkey(i):
    """끽끽: 짧고 높은 소리가 잇달아 난다"""
    out = np.zeros(1)
    when = 0.0
    for j in range([4, 5, 3][i]):
        d = [0.09, 0.07, 0.16][i] * rng.uniform(0.85, 1.15)
        f = [880, 1050, 760][i] * (1 + 0.05 * j)
        s = cords(curve(d, (0, f * 0.8), (0.35, f * 1.35), (1, f * 0.9)), 0.35, 0.35)
        s = mouth(s, [(0, [1000, 2200, 3600]), (0.4, [1450, 2700, 4000]), (1, [1100, 2300, 3700])], 1.5) * hump(d, 0.012, 0.04)
        out = mix(out, at(when, s / np.abs(s).max() * rng.uniform(0.75, 1.0)))
        when += d + [0.05, 0.035, 0.06][i]
    return out


def beat():
    """가슴 두드리기: 손바닥이 빈 통을 번갈아 친다"""
    out = np.zeros(count(0.95))
    for j in range(9):
        f = [118, 138][j % 2] * rng.uniform(0.97, 1.03)
        pop = mix(sweep(0.16, f * 1.5, f) * hit(0.16, 26), np.sin(2 * np.pi * f * 2.7 * t(0.09)) * hit(0.09, 48) * 0.45, slap(0.04, 500, 2200, 110) * 0.35)
        out = mix(out, at(0.02 + j * 0.092, pop * (0.65 + 0.35 * j / 8)))[: count(0.95)]
    return out


def ape(i):
    """길게 끄는 포효: 가슴에서 끓다가 목이 찢어지게 터지고, 낮게 깔리며 잦아든다"""
    d = [2.1, 2.45][i]
    top = [150, 138][i]
    cry = throat(d, [(0, 62), (0.1, 84), (0.24, top), (0.5, top * 0.93), (0.75, top * 0.66), (1, 48)],
        [(0, [280, 640, 1800, 2800]), (0.22, [690, 1120, 2250, 3200]), (0.55, [640, 1040, 2200, 3100]), (1, [330, 720, 1850, 2850])], 1.0, 0.9, 0.16, 0.8, 1.5, 0.86)
    chest = throat(d, [(0, 40), (0.25, 62), (0.6, 55), (1, 34)], [(0, OH), (0.3, UH), (1, OH)], 0.9, 0.3, 0.1, 0.7, 1.7, 0.62)
    x = t(d)
    rattle = 1 + 0.34 * np.sin(2 * np.pi * np.cumsum(curve(d, (0, 17), (0.4, 27), (1, 13))) / SR)  # 목젖이 떨린다
    spit = band(noise(d), 700, 3600, 1) * hump(d, 0.3, 1.0) * rattle * 0.12
    under = np.sin(2 * np.pi * np.cumsum(curve(d, (0, 38), (0.3, 54), (1, 32))) / SR) * hump(d, 0.12, 0.9) * 0.45
    s = np.tanh((cry * rattle + chest * 0.75 + spit + under) * 1.5)
    out = mix(s, at(0.13, band(s, 60, 1500, 1) * 0.28), at(0.29, band(s, 60, 900, 1) * 0.16))  # 건물에 부딪혀 돌아온다
    return out * hump(len(out) / SR, 0.03, 0.5)[: len(out)]


def apehuff(i):
    """힘쓸 때 짧게 내지르는 소리"""
    d = [0.62, 0.74, 0.55][i]
    top = [122, 108, 134][i]
    s = throat(d, [(0, 66), (0.18, top), (0.55, top * 0.8), (1, 50)], [(0, [300, 700, 1900, 2900]), (0.25, [660, 1080, 2200, 3100]), (1, [350, 760, 1900, 2900])], 0.95, 0.8, 0.04, 0.26, 1.45, 0.86)
    low = throat(d, [(0, 44), (0.3, 60), (1, 38)], [(0, OH), (1, OH)], 0.85, 0.3, 0.05, 0.3, 1.6, 0.66)
    return np.tanh((s + low * 0.7) * 1.4)


def pigeon(i):
    """푸드덕거리는 날개와 구구"""
    d = [1.0, 1.15][i]
    wings = flaps(d, [9.5, 11][i], 350, 3200) * (0.9 if i == 0 else 0.7)

    def coo(l, f):
        x = t(l)
        roll = 0.6 + 0.4 * np.sin(2 * np.pi * 21 * x)
        ph = 2 * np.pi * np.cumsum(curve(l, (0, f * 0.9), (0.3, f * 1.12), (1, f * 0.88))) / SR
        return (np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)) * roll * hump(l, 0.05, 0.1)
    return mix(wings * 0.8, at(0.18, coo(0.2, 400) * 0.5), at(0.42, coo(0.38, 370) * 0.6))[: count(d)]


def crow(i):
    """낮게 한두 번 깍, 스치는 날개"""
    def caw(d, f):
        s = cords(curve(d, (0, f * 0.85), (0.2, f * 1.08), (1, f * 0.78)), 0.9, 0.8)
        s = mouth(s, [(0, [700, 1250, 2300, 3400]), (0.25, [1000, 1500, 2500, 3500]), (1, [750, 1250, 2200, 3300])], 1.6) * hump(d, 0.03, 0.14)
        return s / np.abs(s).max()
    d = 0.85
    voice = caw(0.34, 300) if i == 0 else mix(caw(0.22, 325), at(0.3, caw(0.27, 290) * 0.85))
    return mix(at(0.08, band(voice, 150, 3200, 2) * 0.75), flaps(d, 5.5, 500, 4200, 1.6) * 0.45)


def eagle(i):
    """높이 뻗어 내려오는 울음"""
    d = [1.05, 1.25][i]
    f = [2350, 2150][i]
    line = curve(d, (0, f * 0.78), (0.1, f * 1.06), (0.5, f), (1, f * 0.66)) * (1 + 0.012 * np.sin(2 * np.pi * 24 * t(d)) + drift(d, 60, 0.008))
    ph = 2 * np.pi * np.cumsum(line) / SR
    tone = np.sin(ph) + 0.4 * np.sin(2 * ph + 0.4) + 0.3 * np.sin(0.5 * ph) + 0.12 * np.sin(3 * ph)
    rasp = band(noise(d), 1500, 5500, 2) * 0.35
    return (tone + rasp) * hump(d, 0.03, 0.45) * (1 + drift(d, 35, 0.12))


def beep():
    d = 0.075
    return (np.sin(2 * np.pi * 1760 * t(d)) + 0.25 * np.sin(2 * np.pi * 5280 * t(d))) * hump(d, 0.004, 0.02)


def masked(s):
    """방독면 속: 높은 소리는 막히고 통이 울린다"""
    return band(s, 110, 1150, 2) + band(s, 330, 520, 2) * 0.8 + band(s, 1700, 2600, 2) * 0.12


def eugh(d, pitch, rough, big=1.0):
    """짧은 "윽!": 목을 닫았다가 터뜨린 '으'가 바로 '기역' 받침으로 끊긴다. 숨 꼬리나 울림이 없다"""
    f = pitch
    # 받침 기역으로 갈수록 둘째와 셋째 공명이 서로 모인다
    s = cords(curve(d, (0, f * 1.02), (0.18, f * 1.30), (0.55, f * 1.12), (1, f * 0.86)), rough, 0.12)
    s = mouth(s, [(0, size(EU, big)), (0.6, size(EU, big)), (1, size(EUK, big))], 1.0)
    x = t(d)
    s = s * np.clip(x / 0.006, 0, 1) * np.clip((d - x) / 0.014, 0, 1) * (0.72 + 0.28 * np.exp(-((x / d - 0.25) / 0.3) ** 2))
    s = s / (np.abs(s).max() + 1e-9)
    # 방독면은 살짝만. 말소리가 뭉개지지 않을 만큼
    s = band(s, 120, 3300, 2) + band(s, 380, 560, 2) * 0.25
    catch = band(noise(0.016), 700, 2600, 1) * hit(0.016, 260) * 0.35  # 목이 열리는 순간
    return mix(s, catch)


def groan(i):
    """주인공이 맞을 때의 "윽!" 넷. 높이와 길이가 조금씩 다르다"""
    d, f, rough = [(0.150, 142, 0.32), (0.165, 132, 0.40), (0.135, 152, 0.28), (0.175, 137, 0.36)][i]
    return eugh(d, f, rough)


def agony(i):
    """크게 맞을 때의 "윽!" 셋. 같은 한마디지만 더 세고 거칠다"""
    d, f, rough = [(0.200, 158, 0.55), (0.215, 148, 0.62), (0.190, 166, 0.50)][i]
    return eugh(d, f, rough)


def shield():
    """보호막이 받아 낸다: 두꺼운 유리에 전기가 흐르는 울림"""
    d = 0.5
    ring = sum(a * np.sin(2 * np.pi * f * t(d) + 2.0 * np.sin(2 * np.pi * 37 * t(d))) * hit(d, k) for f, a, k in ((640, 1.0, 9), (1013, 0.7, 12), (1610, 0.4, 16), (2570, 0.2, 24)))
    zap = band(noise(0.18), 1400, 6000, 1) * hit(0.18, 26) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 110 * t(0.18))))
    return mix(ring, zap * 0.8, sweep(0.25, 210, 85) * hit(0.25, 16) * 1.2)


def heart():
    def thump(f, d):
        return (sweep(d, f * 1.5, f) + 0.3 * sweep(d, f * 3.0, f * 2.0)) * hump(d, 0.012, d * 0.8, 1.6)
    return mix(thump(58, 0.17), at(0.27, thump(66, 0.14) * 0.72))


def gasp():
    """방독면 속에서 가쁘게 들이쉬고 내쉬는 숨"""
    pull = band(noise(0.42), 900, 3000, 2) * hump(0.42, 0.2, 0.18) * 0.7
    push = band(noise(0.7), 260, 1100, 2) * hump(0.7, 0.1, 0.5)
    valve = band(noise(0.03), 1500, 4000, 1) * hit(0.03, 120) * 0.5
    return mix(pull, at(0.47, valve), at(0.52, push))


def step_road(i):
    """젖은 도로: 뒤축과 얇은 물"""
    d = 0.2
    return mix(sweep(0.09, 150 + 12 * i, 70) * hit(0.09, 50) * 0.8, slap(0.07, 300, 1400, 75) * 0.6, at(0.012, band(noise(d), 2200, 6500, 1) * hit(d, 27) * 0.4), bubbles(d, 4, 900, 2000, 0.02) * 0.25)


def step_subway(i):
    """지하철 타일: 단단하고 살짝 울린다"""
    tap = mix(sweep(0.06, 210, 95) * hit(0.06, 65), np.sin(2 * np.pi * (880 + 60 * i) * t(0.05)) * hit(0.05, 120) * 0.5, slap(0.03, 900, 4200, 190) * 0.8)
    return mix(tap, at(0.055, band(tap, 200, 1600, 1) * 0.28), at(0.12, band(tap, 200, 1000, 1) * 0.14))


def step_ward(i):
    """병원 타일: 가볍고 메마르다. 하나는 밑창이 살짝 끌린다"""
    tap = mix(sweep(0.05, 240, 120) * hit(0.05, 80) * 0.8, np.sin(2 * np.pi * (1240 + 90 * i) * t(0.035)) * hit(0.035, 170) * 0.45, slap(0.025, 1400, 6000, 220) * 0.7)
    return mix(tap, at(0.035, band(noise(0.07), 1800, 4200, 2) * hump(0.07, 0.02, 0.04) * 0.18)) if i == 2 else tap


# 이름: (만드는 함수, 변형 수, 들리는 부분의 평균 dB)
MADE = {
    "moan_m": (lambda i: moan(i, "m"), 3, -21), "moan_f": (lambda i: moan(i, "f"), 3, -21),
    "runner": (runner, 3, -21), "growl": (growl, 3, -20), "bark": (bark, 3, -18), "yelp": (yelp, 2, -17), "bomber": (bomber, 2, -20), "swell": (lambda i: swell(), 1, -15),
    "spitter": (spitter, 3, -19), "armor": (armor, 3, -20), "firemask": (firemask, 2, -21), "brute": (brute, 2, -16), "brutestep": (brutestep, 2, -15),
    "fused": (fused, 3, -18), "monkey": (monkey, 3, -20), "beat": (lambda i: beat(), 1, -14), "ape": (ape, 2, -10.5), "apehuff": (apehuff, 3, -12),
    "pigeon": (pigeon, 2, -22), "crow": (crow, 2, -23), "eagle": (eagle, 2, -19), "beep": (lambda i: beep(), 1, -17),
    "groan": (groan, 4, -16), "agony": (agony, 3, -14), "shield": (lambda i: shield(), 1, -17), "heart": (lambda i: heart(), 1, -15),
    "gasp": (lambda i: gasp(), 1, -24), "step_road": (step_road, 3, -23), "step_subway": (step_subway, 3, -23), "step_ward": (step_ward, 3, -23),
}


def loud(s):
    """소리가 나는 동안의 평균 dB (가장 큰 곳에서 25dB 안쪽인 조각만 친다)"""
    n = SR // 50
    e = np.array([np.mean(s[i:i + n] ** 2) for i in range(0, max(1, len(s) - n // 2), n)])
    return 10 * np.log10(np.mean(e[e > e.max() * 10 ** -2.5]) + 1e-12)


def save(name, s, db):
    s = s - np.mean(s)
    s = band(s, 32, 14000, 2)
    for _ in range(4):  # 튀는 끝만 부드럽게 눌러 가며 평균을 맞춘다
        s = s * 10 ** ((db - loud(s)) / 20)
        over = np.abs(s) > PEAK * 0.6
        s[over] = np.sign(s[over]) * PEAK * (0.6 + 0.4 * np.tanh((np.abs(s[over]) / PEAK - 0.6) / 0.4))
        s = s - np.mean(s)
    s[:32] *= np.linspace(0, 1, 32)
    n = min(len(s), 400)
    s[-n:] *= np.linspace(1, 0, n)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((s * 32767).round().astype("<i2").tobytes())


def names():
    for key, (make, n, db) in MADE.items():
        for i in range(n):
            yield key, i, key + (str(i + 1) if n > 1 else ""), make, db


def check():
    """크기 표. 하나라도 너무 크거나 찢어지면 1로 끝난다"""
    bad = 0
    print(f"{'이름':14}{'길이':>6}{'최고':>7}{'평균dB':>8}{'직류':>8}{'이어짐':>6}")
    for _, _, name, _, db in names():
        with wave.open(str(OUT / f"{name}.wav"), "rb") as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (SR, 1, 2), name
            s = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        top = np.abs(s).max()
        flat = max(len(r) for r in "".join("1" if v else " " for v in np.abs(s) >= top - 1e-4).split())  # 최고값이 이어지면 잘린 것이다
        ok = top <= PEAK + 0.001 and abs(loud(s) - db) < 1.6 and abs(s.mean()) < 0.003 and flat < 16 and max(abs(s[0]), abs(s[-1])) < 0.01
        bad += not ok
        print(f"{name:14}{len(s) / SR:6.2f}{top:7.2f}{loud(s):8.1f}{s.mean():8.4f}{flat:6d}{'' if ok else '  <- 확인'}")
    print("이상 없음" if not bad else f"{bad}개 확인 필요")
    return 1 if bad else 0


def main():
    global rng
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--check" not in sys.argv:
        for key, i, name, make, db in names():
            if not want or any(key.startswith(w) for w in want):
                rng = np.random.default_rng(zlib.crc32(name.encode()))
                save(name, make(i), db)
    sys.exit(check())


if __name__ == "__main__":
    main()
