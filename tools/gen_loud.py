"""좀비 목소리 파일마다 귀에 들리는 크기(K 가중, 0.2초 최대)를 재서 scripts/sfx.gd 의 LOUD 표를 고친다. 소리를 다시 만들면 한 번 돌린다."""
import re
import sys
import wave

import numpy as np
from scipy.signal import lfilter


def loud(path):
    w = wave.open(path)
    sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    if w.getnchannels() > 1:
        a = a.reshape(-1, w.getnchannels()).mean(1)
    k, q, vh = np.tan(np.pi * 1681.974 / sr), 0.7071752, 10 ** 0.2
    vb, a0 = vh ** 0.4996667, 1 + k / q + k * k
    a = lfilter([(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0], [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0], a)
    k, q = np.tan(np.pi * 38.135 / sr), 0.5003
    a0 = 1 + k / q + k * k
    a = lfilter([1, -2, 1], [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0], a)
    n = int(sr * 0.2)
    return -0.691 + 10 * np.log10(np.convolve(a * a, np.ones(n) / n).max() + 1e-12)


if __name__ == "__main__":
    src = open("scripts/sfx.gd").read()
    rows = []
    for m in re.finditer(r'\t"(\w+)": \{"n": (\d+)', src):
        kind, n = m[1], int(m[2])
        rows.append('"%s": [%s]' % (kind, ", ".join("%.1f" % loud("sfx/%s%s.wav" % (kind, i + 1 if n > 1 else "")) for i in range(n))))
    src = re.sub(r"const LOUD := \{.*?\}", lambda _: "const LOUD := {" + ", ".join(rows) + "}", src, flags=re.S)
    open("scripts/sfx.gd", "w").write(src)
