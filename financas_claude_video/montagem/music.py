"""Trilha original "old money / bar de whisky": jazz lento com contrabaixo, piano elétrico,
vassourinhas e chiado de vinil. Tudo sintetizado aqui, sem samples de terceiros (sem risco de direitos autorais).
Uso: python3 music.py <duracao_segundos> <saida.wav>
"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

DUR = float(sys.argv[1]) + 1.0
OUT = sys.argv[2]
SR = 48000
BPM = 70
BEAT = 60 / BPM
SWING = 0.64  # proporção da colcheia "atrasada" (balanço do jazz)
N = int(DUR * SR)
rng = np.random.default_rng(11)
L = np.zeros(N); R = np.zeros(N)

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)

def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * np.cos((pan + 1) * np.pi / 4)
    R[i:i + len(sig)] += sig * np.sin((pan + 1) * np.pi / 4)

# --- instrumentos ---
def rhodes(m, dur, vel=1.0):
    f = hz(m); n = int((dur + 1.2) * SR); t = np.arange(n) / SR
    idx = 1.8 * np.exp(-t * 4) + 0.25
    s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    s += 0.18 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3)
    env = np.minimum(1, t / 0.006) * np.exp(-t * 1.1)
    rel = np.clip((dur + 0.25 - t) / 0.25, 0, 1)  # soltura da nota
    return s * env * rel * vel * (1 + 0.08 * np.sin(2 * np.pi * 4.5 * t))  # leve tremolo

def upright(m, dur, vel=1.0):
    f = hz(m); n = int((dur + 0.3) * SR); p = int(SR / f)
    buf = lp(rng.uniform(-1, 1, p), f * 6)
    out = np.zeros(n); d = 0.996
    for i in range(n):  # Karplus-Strong: corda pinçada
        j = i % p
        out[i] = buf[j]
        buf[j] = d * 0.5 * (buf[j] + buf[(j + 1) % p])
    out = lp(out, 900)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * f * t) * np.exp(-t * 6)
    env = np.clip((dur + 0.1 - t) / 0.1, 0, 1)
    return (out * 0.8 + thump * 0.6) * env * vel

def brush(dur=0.32, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 1500, 7000)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return s * env * vel * 0.25

def ride(vel=1.0):
    n = int(1.4 * SR); t = np.arange(n) / SR
    s = hp(rng.standard_normal(n), 6000) * 0.5
    for fr in (3150, 4370, 5210, 6830):
        s += 0.12 * np.sin(2 * np.pi * fr * t + rng.uniform(0, 6))
    return s * np.exp(-t * 3.2) * np.minimum(1, t / 0.002) * vel * 0.11

def kick(vel=1.0):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 48 + 40 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * vel * 0.3

# --- harmonia: Dm9 | G13 | Cmaj9 | A7(b9) (ii-V-I menor/maior, clima de lounge) ---
CHORDS = [[53, 57, 60, 64], [53, 59, 64, 69], [52, 55, 59, 62], [55, 61, 65, 70]]
BASS = [[38, 41, 45, 44], [43, 47, 50, 49], [48, 47, 43, 46], [45, 49, 52, 51]]
# variação a cada 8 compassos para não soar repetitivo
BASS_B = [[38, 45, 41, 44], [43, 50, 47, 49], [48, 43, 45, 46], [45, 52, 49, 51]]

def swing_t(bar_t, beat, half):
    return bar_t + beat * BEAT + (SWING * BEAT if half else 0)

bar_len = 4 * BEAT
nbars = int(DUR / bar_len) + 1
for b in range(nbars):
    t0 = b * bar_len
    ch = CHORDS[b % 4]
    intro = b < 2  # 2 compassos só de piano e vinil
    # piano: acorde no 1 e antecipação no "e" do 2 (comping)
    v = 0.55 if intro else 0.42
    for k, m in enumerate(ch):
        strum = k * 0.012
        add(rhodes(m, BEAT * 1.4, v), t0 + strum, 0.34, -0.25 + k * 0.05)
        if not intro and b % 2 == 1:
            add(rhodes(m, BEAT * 0.9, v * 0.7), swing_t(t0, 1, True) + strum, 0.3, -0.2 + k * 0.05)
    if b % 8 == 7 and not intro:  # pequeno floreio melódico no fim de cada frase
        for j, m in enumerate([ch[-1] + 12, ch[-2] + 12, ch[-1] + 10]):
            add(rhodes(m, BEAT * 0.6, 0.5), swing_t(t0, 2 + j // 2, j % 2 == 1), 0.16, 0.3)
    if intro:
        continue
    line = (BASS_B if (b // 8) % 2 else BASS)[b % 4]
    for beat, m in enumerate(line):
        add(upright(m, BEAT * 0.95, 0.9 if beat == 0 else 0.75), t0 + beat * BEAT + rng.normal(0, 0.006), 0.5, 0.05)
    # bateria com vassourinha: ride "ding, ding-da-ding", swish no 2 e 4, bumbo bem baixo
    for beat in range(4):
        add(ride(0.9 if beat % 2 else 0.7), t0 + beat * BEAT, 1.0, 0.35)
        if beat % 2 == 1:
            add(ride(0.5), swing_t(t0, beat, True), 1.0, 0.35)
            add(brush(vel=1.0), t0 + beat * BEAT - 0.05, 1.0, -0.3)
        else:
            add(brush(0.5, 0.45), t0 + beat * BEAT, 1.0, -0.3)
            add(kick(0.6), t0 + beat * BEAT, 1.0, 0.0)

# vinil: chiado + estalos
hiss = lp(hp(rng.standard_normal(N), 800), 6000) * 0.006
clicks = np.zeros(N)
pos = rng.integers(0, N, int(DUR * 6))
clicks[pos] = rng.uniform(-0.25, 0.25, len(pos))
clicks = bp(clicks, 1000, 8000) * 0.6
L += hiss + clicks; R += hiss + clicks

# sala: reverb curto (convolução com ruído decaindo)
ir_n = int(1.6 * SR); it = np.arange(ir_n) / SR
for ch_ in (0, 1):
    ir = rng.standard_normal(ir_n) * np.exp(-it * 3.5); ir = lp(ir, 5000); ir /= np.abs(ir).sum() / 6
    x = L if ch_ == 0 else R
    wet = fftconvolve(x, ir)[:N]
    if ch_ == 0: L = x * 0.8 + wet * 0.25
    else: R = x * 0.8 + wet * 0.25

# tom quente (corta agudos ásperos), fades e normalização
L = lp(L, 9000); R = lp(R, 9000)
fade = np.ones(N); fi = int(1.5 * SR); fo = int(3.5 * SR)
fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
L *= fade; R *= fade
peak = max(np.abs(L).max(), np.abs(R).max())
L, R = L / peak * 0.89, R / peak * 0.89
st = np.stack([L, R], 1)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', OUT, f'{DUR:.1f}s')
