"""끈이나 줄을 빠르게 돌리는 소리를 코드로 만든다. 직접 합성한 소리라 저작권 문제가 없고, 같은 명령으로 언제든 다시 만들 수 있다.

  python gen_swing_sfx.py              # swing/ 폴더에 wav 생성
  python gen_swing_sfx.py --candidates # 후보 세 가지를 swing/후보/ 에 만든다(고를 때만)

만드는 소리
  swing/끈_돌리기_휙휙.wav   끈 끝을 머리 위에서 빠르게 몇 바퀴 돌리다 놓는 소리.
                             바퀴마다 바람 가르는 휙 소리가 나고, 돌수록 빨라지고 커진다.
                             놓을 때 날카로운 소리는 넣지 않는다(무게 달린 줄을 놓을 때 나는 소리와 다르다).

합성 방법
  흰 소음을 공명 필터에 통과시키고, 끈 끝이 귀 앞을 지나는 순간에 맞춰 세기와 공명 높이를 함께 올렸다 내린다.
  지나가기 전에는 높이가 오르고 지나간 뒤에는 내려가서, 가까이 왔다 멀어지는 느낌이 난다.
"""
import os
import sys
import wave

import numpy as np

SR = 32000
HERE = os.path.dirname(os.path.abspath(__file__))


def svf_bandpass(x, fc, q):
    """공명 높이(fc)가 시간에 따라 바뀌는 대역 통과 필터(상태 변수 필터)."""
    y = np.zeros_like(x)
    low = band = 0.0
    damp = 1.0 / q
    for i in range(len(x)):
        f = 2.0 * np.sin(np.pi * min(fc[i], SR / 6) / SR)
        high = x[i] - low - damp * band
        band += f * high
        low += f * band
        y[i] = band
    return y


def lowpass(x, cutoff):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec = spec / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(spec, len(x)).astype(np.float32)


def swing_pass(t, t0, width, peak_hz, amp):
    """끈 끝이 한 번 지나가는 동안의 세기와 공명 높이. 다가올 때는 천천히, 지나간 뒤에는 빨리 줄어든다."""
    d = t - t0
    w = np.where(d < 0, width, width * 0.6)
    env = amp * np.exp(-0.5 * (d / w) ** 2)
    fc = 350 + (peak_hz - 350) * np.exp(-0.5 * (d / (w * 1.4)) ** 2) * np.where(d < 0, 1.0, 0.75)
    return env, fc


def rope_spin(passes, total, tail_fly=0.35, seed=7):
    """passes: [(지나가는 시각, 너비, 공명 높이, 세기), ...]"""
    rng = np.random.default_rng(seed)
    n = int(SR * total)
    t = np.arange(n) / SR
    env = np.zeros(n, dtype=np.float32)
    fc = np.full(n, 350.0)
    for p in passes:
        e, f = swing_pass(t, *p)
        mask = e > env
        fc = np.where(mask, f, fc)
        env = np.maximum(env, e)
    # 놓은 뒤 끈이 날아가며 펄럭이는 아주 작은 소리
    t_rel = passes[-1][0] + passes[-1][1] * 1.2
    fly = np.where(t > t_rel, 0.12 * np.exp(-(t - t_rel) / tail_fly), 0.0)
    flutter = 0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)
    env = np.maximum(env, fly * flutter)
    fc = np.where(t > t_rel, np.maximum(fc, 500), fc)

    noise = rng.standard_normal(n).astype(np.float32)
    whoosh = svf_bandpass(noise, fc, q=1.6)
    body = lowpass(rng.standard_normal(n).astype(np.float32), 260) * 3.0  # 낮은 바람 소리
    x = (whoosh * 1.0 + body * 0.5) * env
    x = x / (np.abs(x).max() + 1e-9) * 0.85
    fade_n = int(SR * 0.03)
    x[-fade_n:] *= np.linspace(1, 0, fade_n)
    return x.astype(np.float32)


def accelerating(count, first_gap, last_gap, start=0.12, width0=0.07, width1=0.045, hz0=1300, hz1=2300, a0=0.55, a1=1.0):
    """돌수록 바퀴 간격이 짧아지고, 소리가 커지고 날카로워지는 지나감 목록."""
    passes, t = [], start
    for i in range(count):
        k = i / max(count - 1, 1)
        passes.append((t, width0 + (width1 - width0) * k, hz0 + (hz1 - hz0) * k, a0 + (a1 - a0) * k))
        t += first_gap + (last_gap - first_gap) * k
    return passes, t


def save(folder, name, x):
    path = os.path.join(HERE, folder)
    os.makedirs(path, exist_ok=True)
    out = os.path.join(path, name)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(out, f"{len(x) / SR:.2f}s")


CANDIDATES = {
    # 이름: (바퀴 수, 첫 간격, 마지막 간격)
    "A_두바퀴": (2, 0.26, 0.24),
    "B_세바퀴": (3, 0.30, 0.22),
    "C_네바퀴_빠르게": (4, 0.26, 0.18),
}
CHOSEN = "B_세바퀴"


def make(key):
    count, g0, g1 = CANDIDATES[key]
    passes, end = accelerating(count, g0, g1)
    return rope_spin(passes, end + 0.45)


if __name__ == "__main__":
    if "--candidates" in sys.argv:
        for key in CANDIDATES:
            save(os.path.join("swing", "후보"), f"끈_돌리기_{key}.wav", make(key))
    else:
        save("swing", "끈_돌리기_휙휙.wav", make(CHOSEN))
