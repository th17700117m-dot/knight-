"""탄피가 바닥에 부딪히는 소리. 작은 놋쇠는 높고 짧게, 큰 놋쇠는 낮고 길게 운다. 산탄 껍데기는 플라스틱이라 툭 하고 만다.
python3 tools/gen_brass.py -> sfx/tink1~4.wav, sfx/hull.wav"""
import wave
from pathlib import Path

import numpy as np

SR = 44100
rng = np.random.default_rng(12)


def ring(freqs, decay, sec, knock):
    t = np.arange(int(sec * SR)) / SR
    y = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * decay * (1 + 0.5 * i)) / (1 + 0.6 * i) for i, f in enumerate(freqs))
    n = rng.normal(0, 1, len(t)) * np.exp(-t * 420) * knock
    return y + n


def save(name, y, peak):
    y = y / np.abs(y).max() * peak
    y[-200:] *= np.linspace(1, 0, 200)
    with wave.open(str(Path(__file__).parent.parent / "sfx" / (name + ".wav")), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype("<i2").tobytes())


save("tink1", ring([5150, 8230, 11900], 46, 0.14, 0.5), 0.16)  # 9mm
save("tink2", ring([3900, 6470, 9800, 12700], 32, 0.2, 0.5), 0.17)  # 5.56, 7.62
save("tink3", ring([2650, 4480, 7050, 10100], 21, 0.32, 0.7), 0.22)  # .338
save("tink4", ring([1480, 2690, 4310, 6900], 13, 0.55, 1.0), 0.3)  # .50, 못 화약통
t = np.arange(int(0.12 * SR)) / SR
save("hull", (np.sin(2 * np.pi * 610 * t) * np.exp(-t * 70) + 0.5 * np.sin(2 * np.pi * 1370 * t) * np.exp(-t * 95)
              + 0.25 * np.sin(2 * np.pi * 4200 * t) * np.exp(-t * 60) + rng.normal(0, 0.5, len(t)) * np.exp(-t * 160)), 0.2)
