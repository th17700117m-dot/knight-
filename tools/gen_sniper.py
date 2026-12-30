"""저격총 소리. python3 tools/gen_sniper.py -> sfx/sniper*.wav, sfx/bolt*.wav
쇠 채찍 같은 첫소리, 화약의 무게, 가슴을 치는 저음, 건물에 부딪혀 돌아오는 울림을 따로 만들어 더한다. 음높이가 미끄러지는 소리는 쓰지 않는다(전자음처럼 들린다)"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "sfx"


def band(s, lo, hi, order=2):
    """주파수로 거른다. lo 아래와 hi 위를 부드럽게 깎는다"""
    f = np.fft.rfftfreq(2 * len(s), 1 / SR)
    g = np.ones(len(f))
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 0.1)) ** (2 * order))
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(s, 2 * len(s)) * g)[:len(s)]


def fftconvolve(a, b):
    n = len(a) + len(b)
    return np.fft.irfft(np.fft.rfft(a, n) * np.fft.rfft(b, n), n)


def fall(n, sec):
    return np.exp(-np.arange(n) / SR / sec)


def shot(rng, heavy, inside):
    n = int(SR * (2.0 if inside else 1.7))
    x = np.arange(n) / SR
    out = np.zeros(n)
    # 1) 탕: 아주 짧은 압력파와 밝은 잡음
    k = int(SR * 0.0009)
    snap = np.zeros(n)
    snap[:k] = np.linspace(1, -1, k)
    snap += band(rng.normal(0, 1, n), 1800, 11000) * fall(n, 0.007) * 0.55
    out += snap * 1.9
    # 2) 화약: 밝기가 빠르게 어두워지는 잡음
    for lo, hi, sec, amp in ((900, 4500, 0.022, 0.75), (300, 1500, 0.05, 1.0), (110, 520, 0.1 * heavy, 1.35)):
        s = band(rng.normal(0, 1, n), lo, hi)
        out += s / s.std() * fall(n, sec) * amp * 0.3
    # 3) 가슴을 치는 저음
    low = band(rng.normal(0, 1, n), 34, 105 / heavy)
    out += low / low.std() * fall(n, 0.12 * heavy) * np.minimum(1, x / 0.004) * 0.5 * heavy
    out += np.sin(2 * np.pi * 58 / heavy * x + 0.6) * fall(n, 0.085 * heavy) * np.minimum(1, x / 0.003) * 0.7 * heavy
    out = np.tanh(out * 1.5)
    # 4) 울림: 몇 번의 뚜렷한 메아리와 길게 깔리는 잔향
    m = int(SR * (1.8 if inside else 1.5))
    room = np.zeros(m)
    walls = ((0.021, 0.4), (0.037, 0.34), (0.058, 0.3), (0.083, 0.24), (0.12, 0.2)) if inside else ((0.07, 0.2), (0.13, 0.17), (0.215, 0.15), (0.34, 0.11), (0.5, 0.07))
    for sec, amp in walls:
        i = int(sec * SR)
        smear = int(SR * (0.004 + sec * 0.06))
        room[i:i + smear] += rng.normal(0, 1, smear) * np.hanning(smear) * amp / np.sqrt(smear) * 2.2
    late = rng.normal(0, 1, m) * fall(m, 0.42 if inside else 0.3) * np.minimum(1, np.arange(m) / SR / 0.05)
    room += late * (0.011 if inside else 0.0065)
    wet = fftconvolve(out, band(room, None, 2600 if inside else 1900))[:n]
    dark = band(fftconvolve(out, band(late * 0.02, None, 480))[:n], 45, None)
    return out + wet * 0.42 + dark * (0.16 if inside else 0.12)


def clack(rng, freqs, sec, bright):
    """쇠가 부딪히는 소리: 서로 어긋난 여러 울림과 짧은 잡음"""
    n = int(SR * 0.12)
    x = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * x + rng.random() * 6) * np.exp(-x / (sec * rng.uniform(0.6, 1.3))) * a for f, a in freqs)
    return s * 0.35 + band(rng.normal(0, 1, n), 1200, 9000) * np.exp(-x / 0.004) * bright


def bolt(rng, heavy):
    n = int(SR * 0.42)
    out = np.zeros(n)

    def put(sec, s, amp):
        i = int(sec * SR)
        s = s[:n - i]
        out[i:i + len(s)] += s * amp
    metal = [(f / heavy, a) for f, a in ((1130, 0.8), (1870, 0.7), (2940, 0.5), (4310, 0.3), (5720, 0.2))]
    put(0.0, clack(rng, metal, 0.010, 0.7), 0.6)      # 손잡이를 든다
    drag = int(SR * 0.06)
    put(0.045, band(rng.normal(0, 1, drag), 900, 4200) * np.hanning(drag), 0.28)
    put(0.10, clack(rng, metal, 0.016, 1.0), 1.0)      # 뒤에 닿는다
    put(0.17, band(rng.normal(0, 1, drag), 1100, 5000) * np.hanning(drag), 0.25)
    put(0.225, clack(rng, [(f * 0.82, a) for f, a in metal], 0.014, 1.0), 0.95)  # 밀어 넣는다
    put(0.285, clack(rng, metal, 0.009, 0.8), 0.7)     # 잠근다
    return out


def save(name, s, peak, warm=1.0):
    s = band(s, 30, None)
    s = np.tanh(s / np.abs(s).max() * warm)
    s = s / np.abs(s).max() * peak
    s[-1500:] *= np.linspace(1, 0, 1500)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", ""))
        w.writeframes((s * 32767).astype("<i2").tobytes())
    e = np.sqrt(np.mean(s[:int(SR * 0.25)] ** 2))
    print(f"{name:12} {len(s) / SR:.2f}초 앞 0.25초 {20 * np.log10(e):.1f}dB 뒤 {20 * np.log10(np.sqrt(np.mean(s[int(SR * .4):int(SR * .9)] ** 2)) + 1e-9):.1f}dB")


for i, (name, heavy) in enumerate((("sniper", 1.0), ("sniper2", 1.3))):
    save(name, shot(np.random.default_rng(40 + i), heavy, False), 0.9, 1.1)
    save(name + "_in", shot(np.random.default_rng(40 + i), heavy, True), 0.9, 1.1)
    save("bolt" + "2" * i, bolt(np.random.default_rng(50 + i), 1.0 + 0.22 * i), 0.5)
