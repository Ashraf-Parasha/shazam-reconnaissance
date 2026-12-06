"""Versions noir et blanc des figures du rapport (imprimables). Prérequis : python shazam.py"""
import glob, os
import numpy as np
import matplotlib.pyplot as plt
import shazam as S

plt.rcParams.update({"font.family": "serif", "font.serif": ["Latin Modern Roman", "DejaVu Serif"], "font.size": 10})
paths = sorted(glob.glob("audio/*.ogg"))
songs = [S.load(p) for p in paths]
index = S.build_index(songs)
SEC = S.HOP / S.SR
os.makedirs("figures_nb", exist_ok=True)

sid = next(i for i, p in enumerate(paths) if "Vibe_Ace" in p)
start = int(20.3 * S.SR)
q = songs[sid][start:start + 3 * S.SR]
Sq = S.spectrogram(q)
fq, tq = S.constellation(Sq)
score, naive, off, offsets = S.match(index, q, len(songs))
wrong = int(np.argsort(score)[-2])
kHz = S.SR / S.NFFT / 1000

# 1. Spectrogramme (gris : plus foncé = plus fort) et constellation
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ext = [0, Sq.shape[1] * SEC, 0, S.SR / 2 / 1000]
ax[0].imshow(Sq, origin="lower", aspect="auto", extent=ext, cmap="Greys", vmin=Sq.max() - 70, vmax=Sq.max())
ax[0].set(title="Spectrogramme (plus foncé = plus fort)", xlabel="temps (s)", ylabel="fréquence (kHz)")
for h, t1 in S.fingerprints(fq, tq)[::7]:
    ax[1].plot([t1 * SEC, (t1 + h[2]) * SEC], [h[0] * kHz, h[1] * kHz], c="0.6", lw=0.5)
ax[1].scatter(tq * SEC, fq * kHz, s=12, c="black", zorder=3)
ax[1].set(title=f"Constellation : {len(tq)} pics, paires reliées", xlabel="temps (s)", xlim=ext[:2], ylim=ext[2:])
fig.tight_layout(); fig.savefig("figures_nb/constellation.png", dpi=220); plt.close(fig)

# 2. Histogrammes des décalages
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
for a, k, c, name in [(ax[0], sid, "black", "Vibe Ace"), (ax[1], wrong, "0.55", "Fée Dragée")]:
    cnt = np.bincount(np.array(offsets[k]) - min(offsets[k]))
    a.vlines((np.arange(len(cnt)) + min(offsets[k])) * SEC, 0, cnt, color=c, lw=1.2)
    a.set(title=f"{name} : {len(offsets[k])} empreintes communes\nplus haute barre : {score[k]}",
          xlabel="décalage t_morceau − t_extrait (s)")
ax[0].set_ylabel("nombre d'empreintes")
ax[0].annotate("20,29 s\n(vrai départ : 20,30 s)", (off[sid] * SEC, score[sid]), xytext=(15, -25),
               textcoords="offset points", fontsize=9)
fig.tight_layout(); fig.savefig("figures_nb/decalages.png", dpi=220); plt.close(fig)
print("figures_nb/ écrit")
