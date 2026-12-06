"""
Comment Shazam reconnaît-il une musique ?  Un Shazam miniature en ~100 lignes.

1. spectrogramme (transformée de Fourier à court terme)
2. constellation : les pics d'énergie du spectrogramme
3. empreintes : paires de pics (f1, f2, dt), indexées dans une table de hachage
4. reconnaissance : empreintes communes ET même décalage temporel

Usage : python shazam.py   (lit audio/*.ogg, écrit results.json et figures/)
"""
import glob, json, os
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly, stft
from scipy.ndimage import maximum_filter

SR, NFFT, HOP = 11025, 1024, 512        # 93 ms par fenêtre, 46 ms entre deux colonnes
FAN, DT_MAX = 10, 64                     # chaque pic est relié à ses 10 voisins (< 3 s)


def load(path):
    x, sr = sf.read(path, always_2d=True)
    return resample_poly(x.mean(axis=1), SR, sr)          # mono, 11 025 Hz


def spectrogram(x):
    _, _, Z = stft(x, nperseg=NFFT, noverlap=NFFT - HOP, boundary=None)
    return 20 * np.log10(np.abs(Z) + 1e-10)               # en dB : (fréquence, temps)


def constellation(S, size=(20, 10)):          # voisinage : 215 Hz x 0,46 s
    """Pics = maxima locaux nettement au-dessus du niveau moyen."""
    local_max = maximum_filter(S, size=size) == S
    peaks = local_max & (S > S.mean() + 10)
    f, t = np.nonzero(peaks)
    order = np.argsort(t)
    return f[order], t[order]                            # triés dans le temps


def fingerprints(f, t):
    """Chaque pic (ancre) est apparié aux FAN pics suivants : hash = (f1, f2, dt)."""
    out = []
    for i in range(len(t)):
        for j in range(i + 1, min(i + 1 + FAN, len(t))):
            dt = t[j] - t[i]
            if 0 < dt <= DT_MAX:
                out.append(((f[i], f[j], dt), t[i]))
    return out


def fingerprint_audio(x):
    return fingerprints(*constellation(spectrogram(x)))


def build_index(songs):
    index = {}
    for sid, x in enumerate(songs):
        for h, t in fingerprint_audio(x):
            index.setdefault(h, []).append((sid, t))
    return index


def match(index, x, n_songs):
    """Pour chaque morceau : histogramme des décalages t_morceau - t_extrait."""
    offsets = [[] for _ in range(n_songs)]
    for h, tq in fingerprint_audio(x):
        for sid, ts in index.get(h, []):
            offsets[sid].append(ts - tq)
    naive = np.array([len(o) for o in offsets])                     # empreintes communes
    best = [np.bincount(np.array(o) - min(o)).max() if o else 0 for o in offsets]
    best_off = [np.bincount(np.array(o) - min(o)).argmax() + min(o) if o else 0 for o in offsets]
    return np.array(best), naive, np.array(best_off), offsets


if __name__ == "__main__":
    paths = sorted(glob.glob("audio/*.ogg"))
    names = [os.path.basename(p)[:-4] for p in paths]
    songs = [load(p) for p in paths]
    index = build_index(songs)
    n_fp = sum(len(v) for v in index.values())
    print(f"{len(songs)} morceaux, {sum(len(s) for s in songs) / SR / 60:.1f} min, "
          f"{n_fp} empreintes ({n_fp / (sum(len(s) for s in songs) / SR):.0f} par seconde)")

    rng = np.random.default_rng(0)
    durations, N = [0.5, 1, 1.5, 2, 3, 5], 30          # 30 extraits au hasard par morceau
    res = {"durees": durations, "acc_decalage": [], "acc_naif": [], "erreur_position_s": []}
    for d in durations:
        ok, ok_naive, pos_err, contrast, contrast_naive = 0, 0, [], [], []
        for sid, x in enumerate(songs):
            for _ in range(N):
                start = rng.integers(0, len(x) - int(d * SR))      # pas aligné sur la grille
                score, naive, off, _ = match(index, x[start:start + int(d * SR)], len(songs))
                ok += score.argmax() == sid
                ok_naive += naive.argmax() == sid
                pos_err.append(abs(off[sid] * HOP - start) / SR)  # où dans le morceau ?
                contrast.append(score[sid] / max(np.delete(score, sid).max(), 1))
                contrast_naive.append(naive[sid] / max(np.delete(naive, sid).max(), 1))
        n = N * len(songs)
        res["acc_decalage"].append(ok / n)
        res["acc_naif"].append(ok_naive / n)
        res["erreur_position_s"].append(float(np.median(pos_err)))
        res.setdefault("contraste", []).append(float(np.median(contrast)))
        res.setdefault("contraste_naif", []).append(float(np.median(contrast_naive)))
        print(f"{d:>4} s : décalages {ok / n:6.1%} | empreintes seules {ok_naive / n:6.1%}"
              f" | contraste {np.median(contrast):.0f}x contre {np.median(contrast_naive):.0f}x"
              f" | position à {np.median(pos_err) * 1000:.0f} ms près")
    res["duree_min_100pct"] = next((d for d, a in zip(durations, res["acc_decalage"]) if a == 1), None)
    res.update(morceaux=names, empreintes=n_fp, extraits_par_duree=N * len(songs))
    json.dump(res, open("results.json", "w"), indent=2, ensure_ascii=False)
