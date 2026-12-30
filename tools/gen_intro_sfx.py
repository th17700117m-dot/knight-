"""시작 연출의 소리를 합성해서 sfx/intro_*.wav 로 저장한다. 실행: python3 tools/gen_intro_sfx.py"""
import numpy as np

import gen_sfx
from gen_sfx import SR, at, env, mix, noise, save, sweep, t

gen_sfx.rng = np.random.default_rng(2027)
# scripts/intro.gd 의 BLINKS, CLAW 와 같은 시각
BLINKS = [(0.25, 0.80), (1.00, 1.45), (1.62, 2.02), (2.16, 2.50), (2.62, 2.92), (3.00, 3.40)]
CLAW, END = 3.16, 3.8


def band(d, lo, hi, seed):
    """lo~hi Hz만 남긴 잡음. 처음과 끝이 이어진다"""
    n = int(SR * d)
    r = np.random.default_rng(seed)
    f = np.fft.rfftfreq(n, 1 / SR)
    amp = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    s = np.fft.irfft(amp * np.exp(1j * r.uniform(0, 2 * np.pi, len(f))), n)
    return s / np.abs(s).max()


def radio():
    n = int(SR * END)
    x = np.arange(n) / SR
    hiss = band(END, 900, 3600, 1)
    gate = np.full(n, 0.07)
    r = np.random.default_rng(5)
    for i, (a, b) in enumerate(BLINKS):  # 불이 들어올 때마다 지직거린다. 갈수록 거칠다
        m = (x >= a) & (x < b)
        chop = np.repeat(r.uniform(0.25, 1.0, n // 700 + 1), 700)[:n]
        gate[m] = (0.45 + 0.1 * i) * chop[m]
    buzz = np.sign(np.sin(2 * np.pi * 58 * x)) * 0.10 * (gate > 0.1)
    s = (hiss * gate + buzz) * (x < CLAW + 0.1)
    for i, (a, _) in enumerate(BLINKS[:5]):  # 한 걸음씩 다가오는 발
        k = 0.35 + 0.22 * i
        s = mix(s, at(a - 0.06, sweep(0.2, 95, 38) * env(0.2, 16) * k))
    growl = np.sin(2 * np.pi * np.cumsum(62 + 9 * np.sin(2 * np.pi * 21 * x)) / SR) * band(END, 60, 420, 9) * np.clip((x - 1.4) / 1.7, 0, 1) ** 2 * (x < CLAW + 0.16)
    d = 0.34  # 휘두르는 팔과 부딪히는 소리
    whoosh = noise(d, 5) * np.sin(np.pi * t(d) / d) ** 2 * 1.3
    slam = mix(noise(0.32, 16) * env(0.32, 13) * 1.5, sweep(0.32, 110, 30) * env(0.32, 10) * 1.6)
    return mix(s, growl * 2.2, at(CLAW - 0.12, whoosh), at(CLAW + 0.2, slam))[:n]


def water():
    d = 6.0
    x = t(d)
    lap = 0.62 + 0.38 * np.sin(2 * np.pi * x / 3.0) * np.sin(2 * np.pi * x / 2.0 + 1)
    deep = band(d, 30, 150, 21) * 1.3
    flow = band(d, 160, 620, 22) * 0.42 * lap
    drops = np.zeros(len(x))
    r = np.random.default_rng(3)
    for _ in range(9):
        k, f = r.uniform(0.1, d - 0.3), r.uniform(260, 520)
        q = t(0.12)
        s = np.sin(2 * np.pi * (f * q + f * 2.2 * q * q)) * np.exp(-34 * q) * 0.10
        i = int(k * SR)
        drops[i:i + len(s)] += s
    return deep + flow + drops


def step():
    """젖은 맨발이 한 번 디딘다"""
    slap = noise(0.07, 4) * env(0.07, 60) * 0.9
    squish = noise(0.34, 7) * np.sin(np.pi * np.clip(t(0.34) / 0.34, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 34 * t(0.34))) * 0.55
    thud = sweep(0.26, 120, 42) * env(0.26, 15) * 1.2
    drip = [at(k, np.sin(2 * np.pi * (f * t(0.07) + f * 3 * t(0.07) ** 2)) * np.exp(-50 * t(0.07)) * 0.22) for k, f in ((0.46, 620), (0.60, 480))]
    return mix(slap, thud, at(0.05, squish), *drip)


if __name__ == "__main__":
    save("intro_radio", radio(), 0.6)
    save("intro_water", water(), 0.4, loop=True)
    save("intro_step", step(), 0.7)
