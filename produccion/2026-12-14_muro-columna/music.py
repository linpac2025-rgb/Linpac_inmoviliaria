"""Música original sintetizada para el video (libre de derechos: generada desde cero).
Uso: python3 music.py salida.wav
"""
import sys, wave
import numpy as np

SR = 44100
DUR = 41.0
BPM = 100
BEAT = 60 / BPM
N = int(SR * DUR)
t_all = np.arange(N) / SR
mix = np.zeros((N, 2))

def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    l = gain * np.sqrt(0.5 * (1 - pan))
    r = gain * np.sqrt(0.5 * (1 + pan))
    mix[i:i + len(sig), 0] += sig * l
    mix[i:i + len(sig), 1] += sig * r

def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def pluck(freq, dur=0.9):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 4.5) * np.minimum(1, t * 200)
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 6)
         + 0.12 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 9))
    return s * env

def pad(freqs, dur):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.12, 0.0, 0.12):
            ff = f * 2 ** (det / 12)
            s += np.sin(2 * np.pi * ff * t + np.random.rand() * 6) * 0.6 + 0.2 * np.sin(4 * np.pi * ff * t)
    return s * env / (len(freqs) * 3)

def kick():
    t = np.arange(int(SR * 0.35)) / SR
    f = 50 + 90 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9)

def hat():
    t = np.arange(int(SR * 0.06)) / SR
    n = np.random.randn(len(t))
    n = np.diff(np.concatenate([[0], n]))  # pasa-altos simple
    return n * np.exp(-t * 70) * 0.5

def snap():
    t = np.arange(int(SR * 0.18)) / SR
    n = np.random.randn(len(t))
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    return (n * 0.5 * np.exp(-t * 25) + tone * 0.6)

def whoosh(dur=0.7, rising=True):
    t = np.arange(int(SR * dur)) / SR
    n = np.random.randn(len(t))
    # filtro pasa-bajos móvil
    out = np.zeros_like(n)
    a_start, a_end = (0.02, 0.35) if rising else (0.35, 0.02)
    a = np.linspace(a_start, a_end, len(t))
    acc = 0.0
    for i in range(len(n)):
        acc += a[i] * (n[i] - acc)
        out[i] = acc
    env = np.sin(np.pi * t / dur) ** 2
    return out * env * 1.4

def pop(freq=880):
    t = np.arange(int(SR * 0.12)) / SR
    f = freq * (1 + 0.6 * np.exp(-t * 40))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 28) * 0.6

np.random.seed(7)
# Progresión: C - G - Am - F (2 compases por acorde = 8 tiempos)
chords = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]
bass = [36, 43, 45, 41]
bar = 4 * BEAT
pattern = [0, 2, 1, 2, 0, 2, 1, 2]  # arpegio en corcheas

t = 0.0
ci = 0
while t < DUR:
    ch = chords[ci % 4]
    add(pad([midi(n - 12) for n in ch], bar * 2 + 0.5), t, 0.16)
    # bajo
    for k in range(4):
        bt = t + k * BEAT * 2
        if bt > 4.0:
            add(pluck(midi(bass[ci % 4]), 0.8) * 0.9, bt, 0.45)
    # arpegio
    for k in range(16):
        nt = t + k * BEAT / 2
        n = ch[pattern[k % 8]] + (12 if k % 8 in (3, 7) else 0)
        add(pluck(midi(n + 12), 0.7), nt, 0.13 if nt < 4 else 0.17, pan=0.35 if k % 2 else -0.35)
    # batería desde el segundo 4
    for k in range(8):
        bt = t + k * BEAT
        if 4.0 <= bt < DUR - 2.5:
            if k % 2 == 0:
                add(kick(), bt, 0.55)
            else:
                add(snap(), bt, 0.16)
            add(hat(), bt + BEAT / 2, 0.22, pan=0.2)
    t += bar * 2
    ci += 1

# efectos sincronizados con el montaje
for wt in (3.8, 10.3, 31.2, 35.8):
    add(whoosh(0.7), wt - 0.35, 0.35)
STEP_START = 12.5
STEP_DUR = 2.7
for i in range(7):
    add(pop(660 + i * 60), STEP_START + i * STEP_DUR + 0.05, 0.35)
add(pop(990), 4.05, 0.3)
add(pop(990), 7.55, 0.3)

# fade in/out
fade = np.ones(N)
fi = int(0.3 * SR)
fade[:fi] = np.linspace(0, 1, fi)
fo = int(2.5 * SR)
fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
mix *= fade[:, None]
mix /= np.max(np.abs(mix)) * 1.12

out = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(out.tobytes())
print("ok", DUR)
