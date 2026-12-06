"""
Animation Manim : comment Shazam reconnaît une musique (environ 50 s).
Signal -> spectrogramme -> constellation de pics -> paires -> vote sur les décalages.

Prérequis : python shazam.py && python figures.py   (génère scene_data.npz)
Rendu     : manim -r 1920,1080 --fps 30 scene_shazam.py Shazam
(N'utilise pas LaTeX : seulement des Text.)
"""
import json
import numpy as np
from manim import (Scene, Text, VGroup, VMobject, Rectangle, Dot, Line, Axes, ValueTracker,
                   always_redraw, FadeIn, FadeOut, Create, Write,
                   LaggedStart, Indicate, linear, smooth, interpolate_color, ManimColor,
                   UP, DOWN, LEFT, RIGHT, ORIGIN, config)

config.background_color = "#0b1026"            # bleu nuit
CYAN, GOLD, PINK, VIOLET = ManimColor("#4dd0e1"), ManimColor("#ffd54f"), ManimColor("#ff6fa8"), ManimColor("#7c4dff")
GREY = ManimColor("#5c6784")

D = np.load("scene_data.npz")
RES = json.load(open("results.json"))
SEC = 512 / 11025
SPEC = D["spec"]
FQ, TQ, PAIRS = D["fq"], D["tq"], D["pairs"]
W, H = 11.0, 5.0                                 # taille du « spectrogramme » à l'écran
X0, Y0 = -W / 2, -H / 2 - 0.4


def T_(txt, size=30, color="#e8ecf8", **kw):
    return Text(txt, font="DejaVu Sans", font_size=size, color=color, **kw)


def to_xy(f, t):
    """(bin de fréquence, colonne) -> point à l'écran."""
    return np.array([X0 + (t + 0.5) / SPEC.shape[1] * W, Y0 + (f + 0.5) / SPEC.shape[0] * H, 0])


class Shazam(Scene):
    def step(self, txt, old=None):
        new = T_(txt, 30).to_edge(UP, buff=0.45)
        if old is None:
            self.play(FadeIn(new, shift=DOWN * 0.2), run_time=0.8)
        else:
            self.play(FadeOut(old, shift=UP * 0.2), FadeIn(new, shift=UP * 0.2), run_time=0.8)
        return new

    def construct(self):
        # 0. Titre
        title = T_("Comment Shazam reconnaît-il une musique ?", 44)
        sub = T_("Un Shazam miniature, de l'onde sonore au match", 26, color=CYAN).next_to(title, DOWN)
        self.play(Write(title), FadeIn(sub), run_time=2)
        self.wait(1.2)
        self.play(FadeOut(title), FadeOut(sub))

        # 1. Le signal
        cap = self.step("1. Le signal : 3 secondes de « Vibe Ace »")
        w = D["wave"] / np.abs(D["wave"]).max()
        xs = np.linspace(X0, X0 + W, len(w))
        wave = VMobject(stroke_color=CYAN, stroke_width=1.6)
        wave.set_points_as_corners(np.c_[xs, w * 1.6 - 0.4, 0 * xs])
        self.play(Create(wave), run_time=2.5, rate_func=linear)
        self.wait(0.5)

        # 2. Le spectrogramme (transformée de Fourier à fenêtre glissante)
        cap = self.step("2. Fourier sur des fenêtres glissantes : le spectrogramme", cap)
        lo, hi = SPEC.max() - 70, SPEC.max()
        rows = np.arange(0, SPEC.shape[0], 6)              # une ligne sur 6 pour alléger
        cells = VGroup()
        for t in range(SPEC.shape[1]):
            for f in rows:
                v = np.clip((SPEC[f:f + 6, t].max() - lo) / (hi - lo), 0, 1)
                c = interpolate_color(interpolate_color(ManimColor("#0b1026"), VIOLET, min(1, 2 * v)),
                                      PINK, max(0, 2 * v - 1))
                cells.add(Rectangle(width=W / SPEC.shape[1], height=H * 6 / SPEC.shape[0],
                                    stroke_width=0, fill_color=c, fill_opacity=1)
                          .move_to(to_xy(f + 2.5, t)))
        axes_lbl = VGroup(T_("temps →", 20, color=GREY).next_to([X0 + W, Y0, 0], DOWN, buff=0.15).shift(LEFT * 0.6),
                          T_("fréquence ↑", 20, color=GREY).next_to([X0, Y0 + H, 0], UP, buff=0.1).shift(RIGHT * 0.8))
        self.play(FadeOut(wave, shift=DOWN * 0.3),
                  LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.0004, run_time=3),
                  FadeIn(axes_lbl))
        self.wait(0.8)

        # 3. La constellation : les pics s'allument comme des étoiles
        cap = self.step(f"3. On ne garde que les pics d'énergie : {len(TQ)} étoiles", cap)
        stars = VGroup(*[VGroup(Dot(to_xy(f, t), radius=0.11, color=GOLD, fill_opacity=0.25),
                                Dot(to_xy(f, t), radius=0.045, color=GOLD))
                         for f, t in zip(FQ, TQ)])
        self.play(cells.animate.set_opacity(0.18),
                  LaggedStart(*[FadeIn(s, scale=2.5) for s in stars], lag_ratio=0.02, run_time=3.5))
        self.wait(0.8)

        # 4. Les empreintes : paires de pics
        cap = self.step("4. Empreinte = paire de pics (f₁, f₂, Δt)", cap)
        sel = PAIRS[::3]
        links = VGroup(*[Line(to_xy(a, ta), to_xy(b, tb), stroke_width=1.2, color=CYAN, stroke_opacity=0.55)
                         for a, ta, b, tb in sel])
        self.play(LaggedStart(*[Create(l) for l in links], lag_ratio=0.01, run_time=3))
        a, ta, b, tb = PAIRS[len(PAIRS) // 2]
        hl = Line(to_xy(a, ta), to_xy(b, tb), stroke_width=6, color=PINK)
        lab = T_(f"f₁ = {a * 11025 / 1024:.0f} Hz   f₂ = {b * 11025 / 1024:.0f} Hz   Δt = {(tb - ta) * SEC:.2f} s".replace(".", ","),
                 22, color=PINK).to_edge(DOWN, buff=0.25)
        self.play(Create(hl), FadeIn(lab), FadeOut(axes_lbl), run_time=1.2)
        note = T_(f"→ {len(PAIRS)} empreintes, rangées dans une table de hachage", 22, color=GREY).next_to(lab, UP, buff=0.12)
        self.play(FadeIn(note))
        self.wait(1.5)
        self.play(*[FadeOut(m) for m in (cells, stars, links, hl, lab, note)])

        # 5. Le vote sur les décalages
        cap = self.step("5. Chaque empreinte commune vote pour un décalage", cap)
        expl = T_("décalage = instant dans le morceau − instant dans l'extrait", 22, color=CYAN).next_to(cap, DOWN, buff=0.2)
        self.play(FadeIn(expl))
        BIN = 4                                            # 4 colonnes = 0,19 s par barre
        rng = np.random.default_rng(1)

        def panel(offs, name, color, center, width):
            offs = rng.permutation(offs)
            lo_, hi_ = -60, 1300
            nb = (hi_ - lo_) // BIN
            ax = Axes(x_range=[0, nb, nb], y_range=[0, 180, 60], x_length=width, y_length=3.6,
                      tips=False, axis_config={"color": GREY, "stroke_width": 2}).move_to(center)
            nm = T_(name, 24, color=color).next_to(ax, DOWN, buff=0.2)
            tr = ValueTracker(0)

            def bars():
                k = int(tr.get_value() * len(offs))
                cnt = np.bincount((offs[:k] - lo_) // BIN, minlength=nb)
                g = VGroup()
                for i in np.nonzero(cnt)[0]:
                    h = ax.c2p(0, cnt[i])[1] - ax.c2p(0, 0)[1]
                    g.add(Rectangle(width=width / nb * 0.9, height=max(h, 0.02), stroke_width=0,
                                    fill_color=color, fill_opacity=1)
                          .move_to(ax.c2p(i + 0.5, 0), aligned_edge=DOWN))
                return g
            return ax, nm, tr, always_redraw(bars), nb, lo_

        ax1, n1, t1, b1, nb, lo_ = panel(D["off_good"], f"{D['names'][0]}  ({len(D['off_good'])} votes)", GOLD, LEFT * 2.6 + DOWN * 0.6, 7.2)
        ax2, n2, t2, b2, _, _ = panel(D["off_wrong"], f"{D['names'][1]}  ({len(D['off_wrong'])} votes)", GREY, RIGHT * 4.6 + DOWN * 0.6, 3.6)
        self.play(Create(ax1), Create(ax2), FadeIn(n1), FadeIn(n2), run_time=1)
        self.add(b1, b2)
        self.play(t1.animate.set_value(1), t2.animate.set_value(1), run_time=7, rate_func=smooth)

        # 6. Le match
        peak_bin = (int(np.bincount(D["off_good"] - D["off_good"].min()).argmax()) + D["off_good"].min() - lo_) // BIN
        n_peak = int(np.bincount(D["off_good"] - D["off_good"].min()).max())
        top = ax1.c2p(peak_bin + 0.5, n_peak)
        star = Dot(top, radius=0.12, color=PINK)
        t_match = (np.bincount(D["off_good"] - D["off_good"].min()).argmax() + D["off_good"].min()) * SEC
        flat = T_("votes dispersés,\naucun pic", 20, color=GREY).move_to(ax2.c2p(nb / 2, 90))
        msg = T_(f"Match ! {n_peak} votes au même décalage : {t_match:.2f} s (vrai départ : 20,30 s)".replace(".", ","),
                 24, color=PINK).next_to(ax1, UP, buff=0.05).shift(RIGHT * 2.3)
        self.play(FadeIn(star, scale=3), Write(msg), FadeIn(flat), run_time=1.5)
        self.play(Indicate(star, color=GOLD, scale_factor=2), run_time=1)
        self.wait(1.5)
        self.play(*[FadeOut(m) for m in (ax1, ax2, n1, n2, b1, b2, star, msg, expl, flat)])

        # 7. Conclusion chiffrée
        cap = self.step("Résultat sur 7 morceaux libres de droits", cap)
        acc = dict(zip(RES["durees"], RES["acc_decalage"]))
        lines = VGroup(
            T_(f"Extrait de 1 s : {acc[1]:.0%} de bonnes réponses".replace("%", " %"), 28),
            T_(f"Extrait de 3 s : {acc[3]:.0%} sur {RES['extraits_par_duree']} essais".replace("%", " %"), 30, color=GOLD),
            T_(f"Marge sur le 2e candidat (5 s) : ×{RES['contraste'][-1]:.0f} avec le vote, "
               f"×{RES['contraste_naif'][-1]:.0f} sans", 26, color=CYAN),
            T_("L'astuce : ce n'est pas le nombre d'empreintes communes,", 24, color=GREY),
            T_("c'est qu'elles soient toutes décalées du même temps.", 24, color=GREY),
        ).arrange(DOWN, buff=0.35)
        self.play(LaggedStart(*[FadeIn(l, shift=UP * 0.2) for l in lines], lag_ratio=0.3), run_time=3)
        self.wait(4)
