"""판타지 장면(무기, 날개, 마력, 불길, 붕괴)의 효과음을 코드로 만든다. 직접 합성한 소리라 저작권 문제가 없다.

  python gen_fantasy_sfx.py [저장할 폴더]     # 폴더를 적지 않으면 이 폴더 아래 weapon/, magic/ 등에 만든다
"""
import os
import sys
import wave

import numpy as np

SR = 32000
HERE = os.path.dirname(os.path.abspath(__file__))


def T(sec):
    return np.arange(int(SR * sec)) / SR


def noise(sec, seed):
    return np.random.default_rng(seed).standard_normal(int(SR * sec))


def band(x, lo=None, hi=None, order=6):
    spec, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    if hi:
        spec = spec / (1 + (f / hi) ** order)
    if lo:
        spec = spec * (1 - 1 / (1 + (f / lo) ** order))
    return np.fft.irfft(spec, len(x))


def unit(x):
    return x / (np.abs(x).max() + 1e-9)


def put(out, x, at, gain=1.0):
    i = int(SR * at)
    n = min(len(x), len(out) - i)
    if n > 0:
        out[i:i + n] += x[:n] * gain


def metal(sec, lo, hi, decay, seed, count=70, blur=28, tilt=0.9):
    """무거운 쇠가 부딪힐 때의 울림. 맑은 음 몇 개만 겹치면 실로폰처럼 들리므로, 촘촘한 울림 수십 개를 겹치고
    하나하나의 높이도 흔들어(blur, Hz) 음정이 들리지 않게 한다. 높은 소리일수록 작고 빨리 사라진다."""
    rng, t = np.random.default_rng(seed), T(sec)
    out = np.zeros(len(t))
    step = np.sqrt(2 * np.pi * blur / SR)
    for f in np.exp(rng.uniform(np.log(lo), np.log(hi), count)):
        wander = np.cumsum(rng.standard_normal(len(t))) * step
        out += rng.uniform(0.3, 1) * (lo / f) ** tilt * np.sin(2 * np.pi * f * t + wander) * np.exp(-t * decay * (f / lo) ** 0.45 * rng.uniform(0.7, 1.5))
    out[:24] *= np.linspace(0, 1, 24)
    return unit(out)


def crunch(sec, lo, hi, decay, seed):
    """쇠와 돌이 맞닿는 순간의 거칠고 둔탁한 소리."""
    x = band(noise(sec, seed), lo, hi) * np.exp(-T(sec) * decay)
    x[:16] *= np.linspace(0, 1, 16)
    return unit(x)


def heavy_hit(out, at, gain, seed, ring, low=62, lo=190, hi=4200, weight=1.0):
    """무거운 쇠붙이가 바닥을 치는 한 번. 한 점이 아니라 여러 군데가 조금씩 어긋나게 닿는다."""
    put(out, body(0.7, [low, low * 1.43, low * 2.1, low * 2.9], 13, seed), at, 0.95 * weight * gain)
    put(out, crunch(0.35, 90, 1500, 24, seed + 1), at, 0.8 * gain)
    for i, (d, g) in enumerate(((0, 1.0), (0.013, 0.6), (0.031, 0.4))):
        put(out, crunch(0.12, 500, 5200, 75, seed + 2 + i), at + d, 0.5 * g * gain)
        put(out, metal(0.9, lo * 1.6, hi, 5.5, seed + 6 + i, tilt=0.55), at + d, ring * g * gain)


def click(seed, hi=9000, decay=220, sec=0.08, lo=300):
    return unit(band(noise(sec, seed), lo, hi) * np.exp(-T(sec) * decay))


def body(sec, freqs, decay, seed):
    """돌바닥이나 큰 물체가 울리는 낮고 둔탁한 소리."""
    rng, t = np.random.default_rng(seed), T(sec)
    x = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t * decay * (1 + 0.25 * i)) for i, f in enumerate(freqs))
    x = unit(x) + 0.7 * unit(band(noise(sec, seed + 1), 40, 520) * np.exp(-t * decay * 1.8))
    x[:48] *= np.linspace(0, 1, 48)
    return unit(x)


def swish(sec, lo, hi, peak=0.6, seed=0):
    t = T(sec) / sec
    env = np.where(t < peak, (t / peak) ** 2.2, ((1 - t) / (1 - peak)) ** 1.6)
    a, b = band(noise(sec, seed), lo, (lo + hi) / 2), band(noise(sec, seed + 1), (lo + hi) / 2, hi)
    return unit((a + b * env) * env)


def hall(x, wet=0.22, length=0.9, seed=99, hi=4200):
    """돌로 된 큰 방의 짧은 울림을 옅게 더한다."""
    ir = band(noise(length, seed), 180, hi) * np.exp(-T(length) * 5.2 / length)
    n = len(x) + len(ir)
    size = 1 << int(np.ceil(np.log2(n)))
    rev = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:n]
    out = np.zeros(n)
    out[:len(x)] += x
    out += unit(rev) * np.abs(x).max() * wet
    return out


# --- 무기 ---------------------------------------------------------------
def sword_and_axe(ring=1.15):
    """두 무기가 바람을 가르고 거의 동시에 바닥까지 내리꽂힌다."""
    out = np.zeros(int(SR * 1.9))
    put(out, swish(0.40, 120, 1300, 0.78, 10), 0.03, 0.55)
    put(out, swish(0.36, 90, 800, 0.8, 12), 0.08, 0.5)
    heavy_hit(out, 0.44, 1.0, 14, ring, 46, 150, 3600, 1.15)
    heavy_hit(out, 0.475, 0.75, 214, ring, 58, 210, 4200)
    return hall(np.tanh(out * 1.5), 0.26)


def axe_down(ring=0.95):
    """무거운 도끼를 바닥에 내려놓는다. 머리가 먼저 닿고 자루가 뒤따라 닿는다."""
    out = np.zeros(int(SR * 1.7))
    heavy_hit(out, 0.05, 1.0, 20, ring, 66, 170, 3000)
    put(out, body(0.35, [128, 196, 287], 26, 320), 0.27, 0.42)
    put(out, crunch(0.2, 120, 1400, 40, 321), 0.27, 0.3)
    put(out, band(noise(0.3, 322), 250, 2600) * np.sin(np.pi * T(0.3) / 0.3) * 0.25, 0.09, 0.35)
    return hall(np.tanh(out * 1.3), 0.2)


def spear_drop(ring=1.05):
    """길고 무거운 창이 쓰러져 두세 번 튀고 바닥을 조금 구른다."""
    out = np.zeros(int(SR * 2.1))
    for i, (at, g) in enumerate(((0.05, 1.0), (0.33, 0.55), (0.50, 0.3), (0.60, 0.16))):
        heavy_hit(out, at, g, 400 + 20 * i, ring, 88 + 7 * i, 260, 4600, 0.75)
    sec = 0.7
    t = T(sec)
    put(out, unit(band(noise(sec, 480), 160, 1500) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 5.5 * t))) * (1 - t / sec) ** 1.5), 0.62, 0.14)
    return hall(np.tanh(out * 1.3), 0.2)


def metal_break(ring=1.1):
    """두꺼운 쇠가 큰 힘을 받아 쪼개진다. 찢어지는 소리 뒤에 무거운 조각이 떨어진다."""
    out = np.zeros(int(SR * 2.0))
    heavy_hit(out, 0.05, 1.0, 500, ring, 60, 180, 4400, 1.1)
    sec = 0.22
    t = T(sec)
    tear = band(noise(sec, 520), 500, 4200) * (0.4 + 0.6 * np.abs(band(noise(sec, 521), None, 160) / 0.1)).clip(0, 1.6) * np.exp(-t * 11)
    put(out, unit(tear), 0.075, 0.6)
    for i, (at, g) in enumerate(((0.46, 0.42), (0.61, 0.26), (0.70, 0.16), (0.83, 0.1))):
        heavy_hit(out, at, g, 540 + 20 * i, ring, 105 + 14 * i, 300, 4800, 0.7)
    return hall(np.tanh(out * 1.4), 0.22)


# --- 날개, 마력, 불길 --------------------------------------------------------
def wing_takeoff():
    out = np.zeros(int(SR * 2.1))
    for at, g, s in ((0.03, 0.75, 70), (0.47, 1.0, 73)):
        sec = 0.40
        t = T(sec) / sec
        env = np.minimum(1, t / 0.16) * (1 - t) ** 1.7
        flutter = 1 + 0.45 * np.sin(2 * np.pi * 27 * T(sec)) * (1 - t)    # 얇은 날개막이 펄럭이는 떨림
        put(out, unit(band(noise(sec, s), 60, 420) * env), at, 0.95 * g)
        put(out, unit(band(noise(sec, s + 1), 350, 1700) * env * flutter), at, 0.42 * g)
    put(out, swish(1.05, 220, 2400, 0.36, 77), 0.82, 0.55)
    return hall(out, 0.14)


def mana_burst():
    out = np.zeros(int(SR * 2.3))
    sec = 0.42
    t = T(sec)
    phase = 2 * np.pi * np.cumsum(110 + 210 * (t / sec) ** 2) / SR
    gather = (np.sin(phase) + 0.5 * np.sin(phase * 1.5 + 1)) * (t / sec) ** 2.2
    put(out, unit(gather) * 0.3 + unit(band(noise(sec, 80), 300, 2500) * (t / sec) ** 3) * 0.25, 0.02)
    t2 = T(1.6)
    boom = unit(band(noise(1.6, 81), 28, 260) * np.exp(-t2 * 4.2)) + 0.6 * unit(band(noise(1.6, 82), 200, 2600) * np.exp(-t2 * 9))
    put(out, boom, 0.44, 0.9)
    put(out, body(1.0, [44, 63, 91, 128], 6, 83), 0.44, 0.8)
    ring = sum(a * np.sin(2 * np.pi * f * t2 + p) for f, a, p in ((174, 1, 0), (175.3, 0.9, 1), (261, 0.6, 2), (349, 0.35, 0.5)))
    put(out, unit(ring * np.exp(-t2 * 2.6)), 0.46, 0.22)
    return hall(np.tanh(out * 1.3), 0.22)


def flames():
    sec = 2.4
    t = T(sec)
    env = np.minimum(1, (t / 0.22) ** 1.5) * np.where(t < 1.35, 1, np.exp(-(t - 1.35) * 4.0))
    rng = np.random.default_rng(90)
    pts = rng.random(60)
    lick = 0.55 + 0.45 * np.interp(t, np.linspace(0, sec, 60), pts)       # 불꽃이 널름거리는 불규칙한 세기
    roar = unit(band(noise(sec, 91), 45, 480)) + 0.42 * unit(band(noise(sec, 92), 450, 3200))
    out = roar * env * lick
    for _ in range(42):
        at = rng.uniform(0.25, 2.1)
        put(out, click(int(rng.integers(1000, 9000)), 9000, 420, 0.03, 1500), at, rng.uniform(0.04, 0.2))
    return np.concatenate([out, np.zeros(int(SR * 0.05))])


# --- 붕괴, 소멸 -----------------------------------------------------------
def pillar_break():
    out = np.zeros(int(SR * 2.6))
    put(out, body(1.0, [48, 69, 99, 143, 207], 6.5, 100), 0.05, 1.0)
    put(out, click(101, 3800, 45, 0.25, 150), 0.05, 0.75)
    rng = np.random.default_rng(102)
    for i in range(70):                                                  # 크고 작은 돌조각이 쏟아지다 점점 드물어진다
        at = 0.16 + rng.exponential(0.42)
        if at > 2.2:
            continue
        size = rng.uniform(0.2, 1.0)
        f = 1150 - 850 * size
        stone = body(0.14, [f, f * 1.47, f * 2.1], 38 + 40 * (1 - size), 200 + i)
        put(out, stone, at, 0.42 * size * np.exp(-(at - 0.16) * 1.0))
    t = T(1.9)
    put(out, unit(band(noise(1.9, 103), 150, 1500) * np.exp(-t * 2.6)), 0.12, 0.2)
    return hall(np.tanh(out * 1.15), 0.18)


def ashes():
    sec = 2.9
    t = T(sec) / sec
    low = band(noise(sec, 110), 180, 900) * np.minimum(1, t / 0.08) * (1 - t) ** 2.6
    air = band(noise(sec, 111), 1200, 5200) * np.sin(np.pi * np.clip(t, 0, 1) ** 0.55) ** 1.6 * (1 - t) ** 0.8
    out = 0.6 * unit(low) + 0.5 * unit(air)
    rng = np.random.default_rng(112)
    for _ in range(170):                                                 # 고운 재가 흩어지는 자잘한 소리
        at = rng.beta(1.7, 2.4) * (sec - 0.1)
        put(out, click(int(rng.integers(1000, 99999)), 7000, 500, 0.02, 1800), at, rng.uniform(0.03, 0.13))
    out[-int(SR * 0.3):] *= np.linspace(1, 0, int(SR * 0.3))
    return out


# --- 뿔피리 -----------------------------------------------------------
def horn_note(freq, sec, seed, power=1.0, swell=0.0):
    """뿔피리 한 음. 혀로 끊는 시작, 음이 살짝 아래에서 올라붙는 느낌, 세게 불수록 밝아지는 울림을 넣는다."""
    rng, t = np.random.default_rng(seed), T(sec)
    drift = np.interp(t, np.linspace(0, sec, 12), rng.standard_normal(12)) * 0.0016
    vib = 0.0032 * np.sin(2 * np.pi * rng.uniform(4.4, 5.2) * t + rng.uniform(0, 6)) * np.clip((t - 0.35) / 0.5, 0, 1)
    phase = 2 * np.pi * np.cumsum(freq * rng.uniform(0.998, 1.002) * (1 - 0.035 * np.exp(-t * 32) + drift + vib)) / SR
    env = np.minimum(1, t / 0.035) * (0.82 + 0.18 * np.exp(-t * 9)) * np.minimum(1, (sec - t) / 0.07)
    env = np.clip(env * (1 + swell * t / sec), 0, None) * power
    x = np.zeros(len(t))
    for h in range(1, 22):
        f = freq * h
        if f > 7000:
            break
        a = (0.35 + np.exp(-((f - 520) / 430) ** 2) * 1.3 + 0.45 * np.exp(-((f - 1350) / 600) ** 2)) / h ** 0.55
        x += a * np.sin(phase * h + rng.uniform(0, 6.28)) * env ** (1 + 0.14 * h)
    return x * 0.2 + band(rng.standard_normal(len(t)), 400, 2600) * env * 0.012


D3 = 146.83
NOTE = {"A3": D3 * 1.5, "D4": D3 * 2, "F#4": D3 * 2.5, "A4": D3 * 3, "D3": D3}


def fanfare(parts, seed, sec):
    """parts: (시작 초, 길이 초, [함께 부는 음], 세기). 한 음을 세 명이 조금씩 어긋나게 분다."""
    out, rng = np.zeros(int(SR * (sec + 0.3))), np.random.default_rng(seed)
    for i, (at, dur, notes, power) in enumerate(parts):
        for j, n in enumerate(notes):
            for k in range(3):
                put(out, horn_note(NOTE[n], dur + rng.uniform(-0.02, 0.02), seed + 100 * i + 10 * j + k, power, 0.22 if dur > 0.8 else 0),
                    at + 0.02 + rng.uniform(0, 0.022), 1 / len(notes) ** 0.6)
    return hall(np.tanh(unit(out) * 1.25), 0.4, 1.5, hi=3200)


def victory_horn():
    """딴- 따 딴- 따 따안-. 느리고 묵직하게 한 걸음씩 올라간다."""
    return fanfare([(0, 0.55, ["D3", "D4"], 0.85), (0.60, 0.16, ["A3"], 0.8), (0.80, 0.55, ["D4", "A3"], 0.92), (1.40, 0.16, ["D4"], 0.85),
                    (1.60, 0.52, ["F#4", "D4"], 1.0), (2.17, 1.75, ["D3", "A3", "D4", "A4"], 1.05)], 900, 4.0)


SOUNDS = [
    ("weapon", "무기_대검_도끼_내리침.wav", sword_and_axe, 0.9),
    ("weapon", "무기_도끼_내려놓기.wav", axe_down, 0.75), ("weapon", "무기_창_떨어짐.wav", spear_drop, 0.75),
    ("weapon", "무기_방패_투구_깨짐.wav", metal_break, 0.85), ("wing", "날개_펼치고_솟구침.wav", wing_takeoff, 0.85),
    ("magic", "마법_마력_폭발.wav", mana_burst, 0.9), ("magic", "마법_불길.wav", flames, 0.8),
    ("magic", "마법_재로_흩어짐.wav", ashes, 0.6), ("impact", "충격_돌기둥_부서짐.wav", pillar_break, 0.9),
    ("horn", "뿔피리_승전.wav", victory_horn, 0.75),
]


def save(root, folder, name, x, peak):
    x = unit(x) * peak
    loud = np.nonzero(np.abs(x) > 0.004)[0]                              # 끝에 남는 무음은 잘라 낸다
    x = x[:min(len(x), loud[-1] + int(SR * 0.15))]
    n = int(SR * 0.12)
    x[-n:] *= np.linspace(1, 0, n)
    out = os.path.join(root, folder)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print(f"{folder}/{name}: {len(x) / SR:.1f}초")


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else HERE
    for folder, name, fn, peak in SOUNDS:
        save(root, folder, name, fn(), peak)
