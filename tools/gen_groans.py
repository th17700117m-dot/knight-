"""맞는 소리: 사람이 녹음한 소리(tools/voice_src)를 다듬는다. 앞뒤를 자르고, 조금 느리게 틀어 중년 남자처럼 낮추고, 크기를 맞춘다."""
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

import gen_voices as gv

SRC = Path(__file__).resolve().parent / "voice_src"
# 이름: (원본, 높이의 몫, 길이의 끝(초), 평균 dB)
MADE = {
    "groan1": ("dwarf-hit-2", 0.93, 0.34, -16), "groan2": ("human-old-hit-4", 0.8, 0.34, -16), "groan3": ("human-hit-4", 0.8, 0.36, -16), "groan4": ("human-old-hit-2", 0.8, 0.42, -16),
    "agony1": ("human-old-die-2", 0.88, 0.62, -14), "agony2": ("human-die-1", 0.8, 0.62, -14), "agony3": ("human-die-3", 0.78, 0.6, -14),
}


def main():
    for name, (src, pitch, end, db) in MADE.items():
        x, r = sf.read(SRC / (src + ".ogg"))
        x = x.mean(1) if x.ndim > 1 else x
        s = resample_poly(x, 320, round(320 * r * pitch / gv.SR))
        n = gv.SR // 100
        e = np.array([np.sqrt(np.mean(s[i:i + n] ** 2)) for i in range(0, len(s) - n, n)])
        on = np.nonzero(e > e.max() * 0.07)[0]
        s = s[max(0, on[0] * n - n // 2):min(len(s), (on[-1] + 2) * n)][:int(end * gv.SR)]
        s = gv.band(s, 70, 9000, 2)
        fade = min(len(s) // 3, int(0.07 * gv.SR))
        s[-fade:] *= np.cos(np.linspace(0, math.pi / 2, fade)) ** 2
        gv.save(name, s, db)
        print(name, round(len(s) / gv.SR, 2))


if __name__ == "__main__":
    main()
