"""Figures du README/PDF et données de l'animation. Prérequis : python shazam.py"""
import glob, json, os
import numpy as np
import matplotlib.pyplot as plt
import shazam as S

paths = sorted(glob.glob("audio/*.ogg"))
songs = [S.load(p) for p in paths]
SHORT = {"waltz": "Sweet Waltz", "ragtime": "Pistachio Ragtime", "Hungarian": "Danse hongroise n°5",
         "Fishin": "Let's Go Fishin'", "Sugar_Plum": "Fée Dragée", "Vibe_Ace": "Vibe Ace", "Choice": "Choice"}
names = [next(v for k, v in SHORT.items() if k in p) for p in paths]
index = S.build_index(songs)
res = json.load(open("results.json"))
os.makedirs("figures", exist_ok=True)
SEC = S.HOP / S.SR                                   # secondes par colonne du spectrogramme

# Extrait de 3 s de « Vibe Ace » pris à 20,3 s
sid = next(i for i, p in enumerate(paths) if "Vibe_Ace" in p)
start, dur = int(20.3 * S.SR), 3.0
q = songs[sid][start:start + int(dur * S.SR)]
Sq = S.spectrogram(q)
fq, tq = S.constellation(Sq)
score, naive, off, offsets = S.match(index, q, len(songs))
wrong = int(np.argsort(score)[-2])

# 1. Spectrogramme et constellation
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ext = [0, Sq.shape[1] * SEC, 0, S.SR / 2 / 1000]
ax[0].imshow(Sq, origin="lower", aspect="auto", extent=ext, cmap="magma", vmin=Sq.max() - 80)
ax[0].set(title="Spectrogramme (3 s de « Vibe Ace »)", xlabel="temps (s)", ylabel="fréquence (kHz)")
ax[1].scatter(tq * SEC, fq * S.SR / S.NFFT / 1000, s=8, c="#1f4e8c")
for h, t1 in S.fingerprints(fq, tq)[::7]:                     # quelques paires seulement
    i = np.nonzero((tq == t1) & (fq == h[0]))[0][0]
    ax[1].plot([t1 * SEC, (t1 + h[2]) * SEC], [h[0] * S.SR / S.NFFT / 1000, h[1] * S.SR / S.NFFT / 1000],
               c="#e8833a", lw=0.4, alpha=0.6)
ax[1].set(title=f"Constellation : {len(tq)} pics, paires reliées", xlabel="temps (s)", xlim=ext[:2], ylim=ext[2:])
fig.tight_layout(); fig.savefig("figures/constellation.png", dpi=200); plt.close(fig)

# 2. Histogramme des décalages : bon morceau contre meilleur des autres
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
for a, k, c in [(ax[0], sid, "#1f4e8c"), (ax[1], wrong, "#999999")]:
    counts = np.bincount(np.array(offsets[k]) - min(offsets[k]))
    a.vlines((np.arange(len(counts)) + min(offsets[k])) * SEC, 0, counts, color=c, lw=1.2)
    a.set(title=f"{names[k]} : {len(offsets[k])} empreintes communes\nplus haute barre : {score[k]}",
          xlabel="décalage t_morceau - t_extrait (s)")
ax[0].set_ylabel("nombre d'empreintes")
ax[0].annotate(f"{off[sid] * SEC:.2f} s\n(vrai départ : 20,30 s)", (off[sid] * SEC, score[sid]),
               xytext=(15, -25), textcoords="offset points", fontsize=9)
fig.tight_layout(); fig.savefig("figures/decalages.png", dpi=200); plt.close(fig)

# 3. Taux de reconnaissance et contraste selon la durée de l'extrait
d = res["durees"]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
ax[0].plot(d, np.array(res["acc_decalage"]) * 100, "o-", c="#1f4e8c", label="empreintes + même décalage")
ax[0].plot(d, np.array(res["acc_naif"]) * 100, "s--", c="#999999", label="empreintes communes seules")
ax[0].set(xlabel="durée de l'extrait (s)", ylabel="morceaux bien reconnus (%)",
          title=f"{res['extraits_par_duree']} extraits au hasard par durée"); ax[0].legend(fontsize=8)
ax[1].plot(d, res["contraste"], "o-", c="#1f4e8c", label="empreintes + même décalage")
ax[1].plot(d, res["contraste_naif"], "s--", c="#999999", label="empreintes communes seules")
ax[1].set(xlabel="durée de l'extrait (s)", ylabel="score bon / meilleur faux (médiane)",
          title="Marge entre le bon morceau et les autres"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig("figures/resultats.png", dpi=200); plt.close(fig)

# Données de l'animation
fps = S.fingerprints(fq, tq)
np.savez("scene_data.npz", wave=q[::20], spec=Sq, fq=fq, tq=tq,
         pairs=np.array([[h[0], t1, h[1], t1 + h[2]] for h, t1 in fps]),
         off_good=np.array(offsets[sid]), off_wrong=np.array(offsets[wrong]),
         names=np.array([names[sid], names[wrong]]), true_start=start / S.SR / SEC)
print("figures/ et scene_data.npz écrits ;", names[sid], score[sid], "contre", names[wrong], score[wrong])
