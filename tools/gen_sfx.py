"""효과음을 직접 합성해서 sfx/*.wav 로 저장한다. 실행: python3 tools/gen_sfx.py"""
import wave
from pathlib import Path

import numpy as np

SR = 32000
OUT = Path(__file__).resolve().parent.parent / "sfx"
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def noise(d, lo=1):
    """lo가 클수록 둔탁한 잡음"""
    n = rng.uniform(-1, 1, int(SR * d))
    if lo > 1:
        n = np.convolve(n, np.ones(lo) / lo, "same") * np.sqrt(lo)
    return n


def sweep(d, f0, f1, k=8.0):
    x = t(d)
    f = f1 + (f0 - f1) * np.exp(-k * x / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def square(d, f):
    return np.sign(np.sin(2 * np.pi * f * t(d)))


def env(d, k):
    x = t(d)
    return np.exp(-k * x) * np.minimum(1, x * 1500)


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


def at(sec, s):
    return np.concatenate([np.zeros(int(SR * sec)), s])


def save(name, s, peak, loop=False):
    s = np.tanh(s * 1.3)
    s = s / np.abs(s).max() * peak
    if not loop:
        fade = min(len(s), 200)
        s[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((s * 32767).astype("<i2").tobytes())


def gun(d, crack, body, f0, f1, tail=0.0, lo=3):
    return mix(
        noise(0.05) * env(0.05, 90) * crack,
        noise(d, lo) * env(d, body),
        sweep(d, f0, f1) * env(d, body * 0.8) * 1.2,
        noise(d, 14) * env(d, body * 0.3) * tail,
    )


def notes(seq, step, d, k, shape=square):
    return mix(*[at(i * step, shape(d, f) * env(d, k)) for i, f in enumerate(seq)])


def click(f, d=0.03):
    return noise(d, 2) * env(d, 160) + square(d, f) * env(d, 140) * 0.4


def main():
    OUT.mkdir(exist_ok=True)
    save("pistol", gun(0.22, 1.0, 26, 420, 90), 0.55)
    save("smg", gun(0.13, 1.1, 42, 520, 140, lo=2), 0.42)
    save("shotgun", mix(gun(0.55, 1.0, 11, 240, 38, 0.8, 6), at(0.3, click(300)), at(0.4, click(220))), 0.85)
    save("rifle", gun(0.24, 1.2, 24, 330, 60, 0.3, 4), 0.6)
    gun(0.9, 1.5, 9, 700, 34, 1.0, 3)  # 저격총은 gen_sniper.py 가 만든다. 다음 소리들의 난수 차례를 지키려고 계산만 한다
    save("lmg", gun(0.16, 1.1, 32, 280, 60, 0.2, 4), 0.55)
    save("bow", mix(sweep(0.18, 300, 120) * env(0.18, 26), noise(0.16, 3) * np.sin(np.pi * t(0.16) / 0.16) ** 2 * 0.5), 0.4)
    save("flame", noise(0.16, 7) * np.sin(np.pi * t(0.16) / 0.16), 0.3)
    save("laser", mix(sweep(0.1, 1900, 700) * env(0.1, 26), square(0.1, 240) * env(0.1, 30) * 0.3), 0.26)
    save("turret", gun(0.1, 0.8, 50, 640, 220, lo=2), 0.25)
    save("reload", mix(click(500), at(0.12, click(320))), 0.35)
    save("ready", mix(click(700), at(0.05, click(950))), 0.4)
    save("hit", noise(0.08, 6) * env(0.08, 55) + sweep(0.08, 260, 90) * env(0.08, 50), 0.35)
    save("head", mix(noise(0.12, 3) * env(0.12, 45), sweep(0.12, 1300, 300) * env(0.12, 40) * 0.7), 0.45)
    save("die", mix(noise(0.28, 10) * env(0.28, 16), sweep(0.28, 210, 50) * env(0.28, 14)), 0.45)
    save("explode", mix(noise(0.9, 12) * env(0.9, 5.5), sweep(0.9, 130, 26) * env(0.9, 5) * 1.5, noise(0.06) * env(0.06, 60)), 0.9)
    save("coin", notes([1175, 1568], 0.045, 0.09, 38), 0.16)
    save("gold", notes([784, 988, 1319, 1568], 0.07, 0.2, 14), 0.3)
    save("buy", mix(click(400), at(0.05, notes([659, 988], 0.07, 0.15, 20))), 0.3)
    save("deny", notes([196, 147], 0.09, 0.12, 18), 0.25)
    save("hurt", mix(sweep(0.25, 420, 110) * env(0.25, 14), noise(0.15, 5) * env(0.15, 28)), 0.6)
    save("dash", noise(0.2, 5) * np.sin(np.pi * t(0.2) / 0.2) ** 2, 0.3)
    save("jump", sweep(0.12, 190, 420, 3) * env(0.12, 18), 0.22)
    save("spit", mix(sweep(0.2, 700, 160) * env(0.2, 18), noise(0.2, 4) * env(0.2, 24) * 0.6), 0.35)
    x = t(1.1)
    growl = np.sign(np.sin(2 * np.pi * np.cumsum(62 + 16 * np.sin(2 * np.pi * 5 * x)) / SR))
    save("roar", (growl * 0.6 + noise(1.1, 9)) * np.sin(np.pi * x / 1.1) ** 0.7, 0.75)
    save("stomp", mix(sweep(0.5, 110, 24) * env(0.5, 8) * 1.6, noise(0.5, 14) * env(0.5, 10)), 0.85)
    save("night", mix(*[at(i * 0.5, (np.sin(2 * np.pi * 98 * t(1.4)) + 0.5 * np.sin(2 * np.pi * 233 * t(1.4))) * env(1.4, 3)) for i in range(2)]), 0.5)
    save("win", notes([523, 659, 784, 1047, 1319], 0.12, 0.4, 7), 0.35)
    save("lose", notes([330, 294, 247, 165], 0.2, 0.5, 6), 0.35)
    save("rpg", mix(noise(0.6, 5) * env(0.6, 6), sweep(0.6, 180, 60) * env(0.6, 9)), 0.75)
    save("clank", mix(square(0.14, 1870) * env(0.14, 40) * 0.5, np.sin(2 * np.pi * 2930 * t(0.14)) * env(0.14, 30), noise(0.03) * env(0.03, 120)), 0.3)
    save("swing", noise(0.16, 3) * np.sin(np.pi * t(0.16) / 0.16) ** 3, 0.3)
    save("radio", noise(0.7, 2) * (0.3 + 0.7 * (np.sin(2 * np.pi * 9 * t(0.7)) > 0.2)) * env(0.7, 3), 0.22)
    save("click", click(800), 0.25)
    # 바람 소리: 주파수 영역에서 만들어 끝과 시작이 저절로 이어진다
    n = SR * 8
    f = np.fft.rfftfreq(n, 1 / SR)
    shape = np.exp(-(((f - 220) / 160) ** 2)) + 0.8 * np.exp(-(((f - 70) / 40) ** 2))
    wind = np.fft.irfft(shape * np.exp(2j * np.pi * rng.random(len(f))), n)
    x = np.arange(n) / n
    save("wind", wind / np.abs(wind).max() * (0.6 + 0.4 * np.sin(2 * np.pi * 2 * x)), 0.3, loop=True)


if __name__ == "__main__":
    main()
    save("saw", noise(0.12, 2) * 0.5 + np.sign(np.sin(2 * np.pi * 95 * t(0.12))) * 0.5 * (0.7 + 0.3 * np.sin(2 * np.pi * 33 * t(0.12))), 0.16)
    save("tesla", mix(square(0.16, 130) * noise(0.16, 2) * env(0.16, 18), sweep(0.16, 2600, 500) * env(0.16, 30) * 0.5), 0.35)
    save("breaker", mix(gun(0.9, 1.8, 7, 260, 26, 0.7, 5), at(0.45, click(260))), 0.95)
    save("acid", mix(sweep(0.45, 300, 55) * env(0.45, 12), noise(0.6, 3) * env(0.6, 7) * 0.7, at(0.08, noise(0.4, 1) * env(0.4, 9) * 0.35)), 0.6)
    # 진화: 점점 올라가는 울림이 차오르다가 1.9초에 터진다
    x = t(1.9)
    rise = sum(np.sin(2 * np.pi * np.cumsum(f * 2 ** (x / 1.9)) / SR) for f in (110, 165, 220)) * (x / 1.9) ** 2 * (0.75 + 0.25 * np.sin(2 * np.pi * (4 + 9 * x) * x))
    bells = [at(1.9 + i * 0.05, np.sin(2 * np.pi * f * t(1.5)) * env(1.5, 3.2)) for i, f in enumerate((440, 660, 880, 1109, 1760))]
    save("evolve", mix(rise * 0.35, at(1.88, noise(0.8, 6) * env(0.8, 7) * 0.9), at(1.88, sweep(0.8, 170, 40) * env(0.8, 6)), *[b * 0.4 for b in bells]), 0.6)
    # 폭발 좀비: 화약이 아니라 젖은 것이 터지는 소리
    x = t(0.8)
    slap = noise(0.3, 2) * env(0.3, 26)
    gush = noise(0.8, 5) * env(0.8, 6) * (0.55 + 0.45 * np.sin(2 * np.pi * (26 - 18 * x) * x))
    drips = [at(0.22 + i * 0.07, sweep(0.09, 420 - i * 40, 160) * env(0.09, 40) * 0.35) for i in range(6)]
    save("burst", mix(sweep(0.4, 150, 32) * env(0.4, 9) * 1.3, slap * 0.8, gush * 0.8, *drips), 0.8)
    save("rifle", gun(0.32, 1.0, 18, 230, 42, 0.42, 5), 0.68)  # 기관단총보다 낮고 묵직하게
    # 안 되는 것을 눌렀을 때: 조금 낮은 "삑!"
    x = t(0.13)
    beep = sum(np.sin(2 * np.pi * 370 * k * x) / k ** 1.5 for k in (1, 2, 3, 5)) * np.minimum(1, x * 900) * np.minimum(1, (0.13 - x) * 160)
    save("nope", beep, 0.24)
    # --- 상점 연출 (새 소리는 늘 맨 끝에) ---
    ring = lambda f, s, k: sum(np.sin(2 * np.pi * f * r * t(s)) * env(s, k * (1 + i * 0.4)) / (1 + i) for i, r in enumerate((1, 2.76, 5.4, 8.93)))
    wood = lambda s, k, f: mix(noise(s, 9) * env(s, k), sweep(s, f, f * 0.45) * env(s, k * 0.8) * 1.3)
    save("crate", mix(wood(0.45, 16, 150), at(0.045, wood(0.25, 30, 260) * 0.45), at(0.02, ring(610, 0.25, 26) * 0.12)), 0.75)
    save("latch", mix(click(1500), at(0.018, ring(2100, 0.16, 40) * 0.35), at(0.05, click(700))), 0.4)
    creak = square(0.32, 74) * noise(0.32, 3) * (0.4 + 0.6 * np.sin(2 * np.pi * 21 * t(0.32)) ** 2) * np.sin(np.pi * t(0.32) / 0.32)
    save("crate_open", mix(creak * 0.5, at(0.16, wood(0.3, 26, 190) * 0.7), at(0.05, noise(0.5, 2) * np.sin(np.pi * t(0.5) / 0.5) ** 2 * 0.14)), 0.5)
    links = [at(rng.uniform(0, 0.3), ring(rng.uniform(900, 1900), 0.12, 45) * rng.uniform(0.15, 0.4)) for _ in range(12)]
    save("chain", mix(*links, at(0.3, ring(420, 0.25, 22) * 0.5)), 0.42)
    fall = [at(0.05 + rng.uniform(0, 0.4), ring(rng.uniform(1000, 2300), 0.12, 42) * rng.uniform(0.12, 0.34)) for _ in range(12)]
    save("chain_snap", mix(noise(0.05, 2) * env(0.05, 90), ring(330, 0.4, 14) * 0.8, sweep(0.2, 240, 70) * env(0.2, 20) * 0.8, *fall), 0.6)
    # 조합: 두 장이 날아오고(0.55초) 감겨 돌다가(1.05초) 터진다
    x = t(0.5)
    whoosh = noise(0.55, 4) * np.sin(np.pi * np.minimum(1, t(0.55) / 0.55) ** 2) ** 2 * 0.5
    wind_up = sum(np.sin(2 * np.pi * np.cumsum(f * 2 ** (x / 0.5 * 1.5)) / SR) for f in (147, 220, 294)) * (x / 0.5) ** 1.5 * (0.7 + 0.3 * np.sin(2 * np.pi * (8 + 40 * x) * x))
    chord = [at(1.05 + i * 0.035, np.sin(2 * np.pi * f * t(1.3)) * env(1.3, 3.6)) for i, f in enumerate((294, 440, 587, 740, 1175))]
    save("combo", mix(whoosh, at(0.52, ring(520, 0.4, 14) * 0.6), at(0.55, wind_up * 0.28), at(1.03, noise(0.7, 5) * env(0.7, 8) * 0.8), at(1.03, sweep(0.7, 200, 45) * env(0.7, 7)), *[c * 0.38 for c in chord]), 0.6)
    # 플라즈마 충격파: 낮게 밀어내는 울림 위로 전기가 갈라진다
    x = t(1.1)
    push = sweep(1.1, 210, 26) * env(1.1, 4.2) * 1.5
    hum = sum(np.sin(2 * np.pi * np.cumsum(f * (1.0 + 1.6 * np.exp(-x * 9))) / SR) for f in (92, 138.6, 277)) * env(1.1, 5) * (0.7 + 0.3 * np.sin(2 * np.pi * 31 * x))
    crack = noise(0.7, 1) * (noise(0.7, 260) > 0.12) * env(0.7, 7)
    save("shockwave", mix(push, hum * 0.42, noise(0.5, 7) * env(0.5, 11), at(0.03, crack * 0.32), at(0.0, ring(1240, 0.5, 9) * 0.14)), 0.85)
