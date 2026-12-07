# Comment Shazam reconnaît-il une musique ?

**Un Shazam miniature (algorithme de Wang, 2003) : empreintes spectrales, table de hachage et vote sur les décalages.**
Traitement du signal · transformée de Fourier · hachage · probabilités · Python, NumPy, SciPy, Manim

![Constellation de pics d'un extrait](figures/constellation.png)

📄 [Rapport PDF (8 pages)](rapport/rapport.pdf) · 🎬 Vidéo explicative (environ 6 min) : [français](shazam_explication_fr.mp4) · [anglais](shazam_explication_en.mp4) · [animation courte (49 s)](shazam_animation.mp4) · 🇬🇧 [Version anglaise de ce projet](https://github.com/Ashraf-Parasha/audio-fingerprinting)

## Problématique

On fait écouter quelques secondes d'un morceau à un téléphone et il en donne le titre, même au milieu
d'une base de dizaines de millions de morceaux. **Quel mécanisme permet ça, et combien de secondes suffisent ?**

## Réponse en une ligne

Avec un extrait de **3 secondes**, le bon morceau est trouvé dans **210 essais sur 210** (96 % avec
1 seconde), et l'instant de départ de l'extrait est retrouvé à **11 ms près** (médiane). Le secret : les
empreintes communes doivent être **toutes décalées du même temps**. Ce vote fait grandir l'écart entre le
bon morceau et les autres avec la durée de l'extrait (×87 à 5 s), alors que sans vote il plafonne à ×9.

## Données

7 morceaux libres de droits (8,4 min) issus des exemples de la bibliothèque librosa (Free Music Archive,
Freesound, ccMixter, Musopen), sous licence CC BY, CC BY-NC ou domaine public. Attributions détaillées
dans [audio/LICENCES.txt](audio/LICENCES.txt).

## Méthode

1. **Spectrogramme** : transformée de Fourier à fenêtre glissante (fenêtre de 93 ms, pas de 46 ms, 11 025 Hz).
2. **Constellation** : on ne garde que les maxima locaux d'énergie, 141 pics pour 3 s de musique.
3. **Empreintes** : chaque pic est apparié à ses 10 successeurs ; empreinte = (f₁, f₂, Δt), rangée dans une table de hachage.
4. **Reconnaissance** : pour chaque empreinte commune, on note le décalage t_morceau − t_extrait. Le bon
   morceau est celui où un même décalage reçoit le plus de votes.
5. **Validation** : le décalage gagnant doit redonner l'instant de départ réel de l'extrait. Témoin : la même recherche sans vote.

![Histogramme des décalages](figures/decalages.png)

## Résultats

1 260 recherches (210 par durée), extraits pris au hasard dans les 7 morceaux.

| Durée de l'extrait | Bonnes réponses (vote) | Sans vote | Marge (vote) | Marge (sans vote) |
|---|---|---|---|---|
| 0,5 s | 91,9 % | 86,7 % | ×8 | ×4 |
| 1 s | 95,7 % | 92,4 % | ×17 | ×6 |
| 2 s | 99,5 % | 98,1 % | ×40 | ×8 |
| **3 s** | **100 %** | 99,5 % | ×57 | ×9 |
| 5 s | 100 % | 100 % | ×87 | ×9 |

![Taux de reconnaissance selon la durée](figures/resultats.png)

## Limites

- Extraits propres, sans bruit ni micro : on étudie le mécanisme, pas la robustesse.
- Petite base (7 morceaux) ; la marge est l'indicateur qui s'extrapole le mieux à une grande base.
- Paramètres réglés à la main ; pas d'invariance au tempo ni à la hauteur.

## Reproduire

```bash
pip install -r requirements.txt
python shazam.py       # index + 1 260 recherches (environ 4 s), écrit results.json
python figures.py      # figures/ et données de l'animation
```

Vidéos (facultatif, Manim) :

```bash
manim -r 1920,1080 --fps 30 scene_shazam.py Shazam                                                         # animation courte
VIDEO_LANG=fr manim -r 1920,1080 --fps 30 -o shazam_explication_fr scene_explication.py ShazamExplication   # version française
VIDEO_LANG=en manim -r 1920,1080 --fps 30 -o shazam_explication_en scene_explication.py ShazamExplication   # version anglaise
```

Son de la vidéo : l'extrait entendu est « Vibe Ace » de Kevin MacLeod (CC BY 3.0). La musique de fond est
une nappe d'accords **synthétisée par [bande_son.py](bande_son.py)**, sans source extérieure.

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `shazam.py` | Spectrogramme, constellation, empreintes, index, recherche et évaluation |
| `figures.py`, `figures_couleur.py`, `figures_nb.py` | Figures du README et du rapport |
| `scene_explication.py`, `scene_shazam.py` | Vidéo explicative et animation courte (Manim) |
| `audio/` | Les 7 morceaux et leurs licences |
| `rapport/` | Rapport de 8 pages et sa source LaTeX |

## Référence

A. Wang (2003), *An Industrial-Strength Audio Search Algorithm*, ISMIR.

---

Bilal Ashraf · Master en Ingénierie Mathématique, Université Côte d'Azur
