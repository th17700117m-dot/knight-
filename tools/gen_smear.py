"""버튼에 마우스를 올리면 찍히는 피 묻은 손자국. 세 가지 손을 art/smear.png 한 장에 나란히 굽는다.
한 도트는 화면 논리 크기의 반 칸이다. 어떤 해상도에서도 또렷하도록 도트 하나를 4x4로 키워 저장한다."""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "art" / "smear.png"
W, H, BIG = 26, 56, 4
DARK, MID, WET, SHINE = (74, 8, 14), (124, 14, 20), (164, 24, 28), (214, 66, 58)


def capsule(yx, a, b, ra, rb):
    y, x = yx
    ax, ay, bx, by = *a, *b
    t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
    return ra + (rb - ra) * t - np.hypot(x - ax - (bx - ax) * t, y - ay - (by - ay) * t), t


def hand(seed, lean, gone):
    """lean: 손이 기운 정도, gone: 끝마디만 찍힌 손가락"""
    rng = np.random.default_rng(seed)
    yx = np.mgrid[0:H, 0:W].astype(float)
    y, x = yx
    ink = np.full((H, W), -9.0)
    tips = []
    # 손가락 넷: 뿌리, 길이, 벌어진 각도. 마디마다 살짝 끊긴다
    for i, (bx, by, long, turn) in enumerate([(6.2, 17.0, 10.0, -0.20), (10.2, 15.4, 12.2, -0.06), (14.4, 15.8, 11.4, 0.08), (18.2, 18.0, 8.6, 0.24)]):
        turn += lean
        tip = (bx + np.sin(turn) * long, by - np.cos(turn) * long)
        d, t = capsule(yx, (bx, by), tip, 1.45, 1.8)
        for joint in (0.50,):
            d = np.where(abs(t - joint) < 0.045, -1, d)
        if i == gone:
            d = np.where(t < 0.62, -1, d)
        ink = np.maximum(ink, d)
        tips.append((bx, by + 2))
    # 손바닥: 두툼하고, 가운데 오목한 데만 덜 찍혔다
    pad, _ = capsule(yx, (8.4, 20.8), (16.8, 21.2), 2.7, 2.6)
    heel, _ = capsule(yx, (8.6, 26.2), (14.6, 28.0), 3.9, 3.2)
    side, _ = capsule(yx, (17.2, 21.4), (16.0, 27.4), 2.3, 2.5)
    palm = np.maximum.reduce([pad, heel, side])
    palm = np.where(np.hypot((x - 12.8) / 1.9, (y - 23.8) / 0.9) < 1.0, -1, palm)
    ink = np.maximum(ink, palm)
    thumb, t = capsule(yx, (6.0, 25.6), (1.8, 19.4), 2.0, 1.7)
    ink = np.maximum(ink, np.where(abs(t - 0.5) < 0.09, -1, thumb))
    # 지문처럼 거칠게 빠진 곳
    fleck = rng.random((H, W))
    hold = (ink > 0.05) & ~((fleck < 0.07) & (ink < 1.0))
    out = np.zeros((H, W, 4), np.uint8)
    tone = np.where(ink > 1.25, 2, 1)
    tone[(fleck > 0.88) & (ink < 1.6)] = 0
    for k, c in enumerate((DARK, MID, WET)):
        out[hold & (tone == k)] = (*c, 255)
    # 왼쪽 위에서 빛을 받아 젖은 자리가 반짝인다
    up = np.roll(hold, 1, 0)
    out[hold & ~up & (ink > 0.5) & (rng.random((H, W)) < 0.35)] = (*WET, 255)
    # 흘러내린 줄기: 갈수록 가늘고 끝에 방울이 맺힌다
    for cx, long in zip(rng.permutation([6, 9, 13, 17])[:3], (int(rng.integers(13, 18)), int(rng.integers(7, 11)), int(rng.integers(4, 6)))):
        rows = np.nonzero(hold[:, cx])[0]
        top = rows[rows < 33].max() - 1
        for j in range(long):
            yy = top + j
            if yy >= H - 4:
                break
            wide = 2 if j < 3 else 1
            out[yy, cx:cx + wide] = (*(MID if j < long * 0.6 else WET), 255)
        end = min(top + long, H - 4)
        out[end:end + 3, cx - 1:cx + 2] = (*MID, 255)
        out[end:end + 2, cx] = (*WET, 255)
        out[end + 3, cx] = (*DARK, 255)
        out[end, cx - 1] = (*SHINE, 255)
        out[end, cx + 1] = (0, 0, 0, 0)
    # 튄 방울 몇 개
    for _ in range(5):
        px, py = int(rng.integers(1, W - 2)), int(rng.integers(2, 40))
        if not out[py - 1:py + 3, px - 1:px + 3, 3].any():
            out[py, px] = (*MID, 255)
            if rng.random() < 0.5:
                out[py + 1, px] = (*DARK, 255)
    return out


def main():
    row = np.hstack([hand(3, 0.10, -1), hand(8, -0.04, 3), hand(21, 0.20, 0)])
    Image.fromarray(row).resize((row.shape[1] * BIG, H * BIG), 0).save(OUT)


if __name__ == "__main__":
    main()
