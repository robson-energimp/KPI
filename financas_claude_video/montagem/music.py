"""Trilha original "old money / bar de whisky": piano de jazz lento com contrabaixo suave
(sem chiado, sem bateria). Tudo sintetizado aqui, sem samples de terceiros (sem risco de direitos autorais).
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
def piano(m, dur, vel=1.0):
    """piano acústico por síntese aditiva (parciais levemente desafinadas, agudos decaem mais rápido)"""
    f = hz(m); n = int((dur + 1.8) * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * (1 + 0.0004 * k * k)
        if fk > 9000: break
        s += (0.9 / k ** 1.3) * np.sin(2 * np.pi * fk * t + k) * np.exp(-t * (0.8 + 0.55 * k) * (f / 260) ** 0.35)
    env = np.minimum(1, t / 0.004) * (0.75 * np.exp(-t * 0.9) + 0.25 * np.exp(-t * 0.25))
    rel = np.clip((dur + 0.35 - t) / 0.35, 0, 1)
    return lp(s * env * rel, 2500 + 3500 * vel) * vel

SCALE = [[62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81],   # Dm9 (ré dórico)
         [62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81],   # G13
         [62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81],   # Cmaj9
         [61, 64, 65, 67, 69, 70, 73, 74, 76, 77, 79, 82]]   # A7(b9)
RHYTHMS = [[(0, 0), (0, 1), (1, 1), (2, 0), (3, 0)], [(0, 1), (1, 1), (2, 0), (2, 1), (3, 1)],
           [(0, 0), (1, 0), (1, 1), (2, 1)], [(0, 0), (0, 1), (1, 0), (2, 0), (2, 1), (3, 0)]]
mel_rng = np.random.default_rng(23)
note = 74
for b in range(nbars):
    t0 = b * bar_len
    ch = CHORDS[b % 4]
    intro = b < 2
    # mão esquerda: acorde no 1 (e antecipação no "e" do 2 a cada 2 compassos)
    for k, m in enumerate(ch):
        add(piano(m, BEAT * 1.6, 0.5), t0 + k * 0.015, 0.30, -0.3 + k * 0.08)
        if not intro and b % 2 == 1:
            add(piano(m, BEAT * 0.8, 0.38), swing_t(t0, 1, True) + k * 0.012, 0.26, -0.3 + k * 0.08)
    # mão direita: melodia em frases de 4 compassos (respira no 4º)
    if b >= 1:
        phrase_pos = b % 4
        rhythm = RHYTHMS[mel_rng.integers(len(RHYTHMS))]
        if phrase_pos == 3:
            rhythm = rhythm[:2]
        sc = SCALE[b % 4]
        tones = [m + 12 for m in ch]
        for i, (beat, half) in enumerate(rhythm):
            if i == 0:  # nota forte = nota do acorde mais próxima
                note = min(tones, key=lambda x: abs(x - note))
            else:      # depois anda por graus da escala
                j = min(range(len(sc)), key=lambda x: abs(sc[x] - note))
                j = int(np.clip(j + mel_rng.choice([-2, -1, -1, 1, 1, 2]), 0, len(sc) - 1))
                note = sc[j]
            nxt = rhythm[i + 1] if i + 1 < len(rhythm) else (4, 0)
            d = (nxt[0] + (SWING if nxt[1] else 0)) - (beat + (SWING if half else 0))
            vel = 0.85 if not half else 0.65
            add(piano(note, BEAT * d * 0.95, vel), swing_t(t0, beat, half) + mel_rng.normal(0, 0.008), 0.42, 0.15)
    if intro:
        continue
    # contrabaixo bem suave por baixo
    line = (BASS_B if (b // 8) % 2 else BASS)[b % 4]
    for beat, m in enumerate(line):
        add(upright(m, BEAT * 0.95, 0.85 if beat == 0 else 0.7), t0 + beat * BEAT + rng.normal(0, 0.006), 0.32, 0.0)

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
