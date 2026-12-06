"""
Bande son de la vidéo, sans aucune source extérieure :
- une nappe d'accords douce, synthétisée ici (sinus légèrement désaccordés + écho) ;
- l'extrait de 3 s de « Vibe Ace » (Kevin MacLeod, CC BY 3.0) entendu dans la vidéo.
"""
import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve

SR = 44100
# Progression lente : Do maj7, La m7, Fa maj7, Sol 6 (fréquences en Hz)
CHORDS = [[130.81, 196.00, 246.94, 329.63], [110.00, 164.81, 261.63, 329.63],
          [87.31, 174.61, 220.00, 329.63], [98.00, 196.00, 246.94, 293.66]]


def pad(duration, chord_len=8.0, seed=0):
    n = int(duration * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for c in range(int(np.ceil(duration / chord_len)) + 1):
        t0 = c * chord_len - 2.0                      # 2 s de fondu enchaîné entre accords
        env = np.clip((t - t0) / 3.0, 0, 1) * np.clip((t0 + chord_len + 4.0 - t) / 3.0, 0, 1)
        if not env.any():
            continue
        env = np.sin(env * np.pi / 2) ** 2
        for f in CHORDS[c % 4]:
            for det in (-0.6, 0.6):                    # léger désaccord : effet de chœur
                out += env * (np.sin(2 * np.pi * (f + det) * t) + 0.15 * np.sin(4 * np.pi * (f + det) * t))
    out *= 1 + 0.08 * np.sin(2 * np.pi * 0.1 * t)       # respiration très lente
    rng = np.random.default_rng(seed)                  # écho : réponse impulsionnelle décroissante
    ir = rng.standard_normal(int(2.5 * SR)) * np.exp(-np.arange(int(2.5 * SR)) / (0.6 * SR))
    out = 0.6 * out + 0.4 * fftconvolve(out, ir)[:n] / np.abs(ir).sum() * 20
    fade = np.minimum(1, np.minimum(t / 4.0, (duration - t) / 5.0))
    out *= np.clip(fade, 0, 1)
    return out / np.abs(out).max() * 0.9


def write_pad(path, duration):
    sf.write(path, np.c_[pad(duration), pad(duration, seed=1)], SR)


def write_excerpt(path, src="audio/Kevin_MacLeod_-_Vibe_Ace.ogg", start=20.3, dur=3.0):
    x, sr = sf.read(src, always_2d=True)
    y = x[int(start * sr):int((start + dur) * sr)].copy()
    ramp = np.linspace(0, 1, int(0.05 * sr))[:, None]
    y[:len(ramp)] *= ramp
    y[-len(ramp):] *= ramp[::-1]
    sf.write(path, y / np.abs(y).max() * 0.9, sr)
