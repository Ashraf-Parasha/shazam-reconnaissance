"""
Vidéo de vulgarisation (environ 3 min) : comment Shazam reconnaît une musique.
Sous-titres incrustés, nappe sonore apaisante, et l'extrait musical entendu
quand on construit le spectrogramme et au moment de la reconnaissance.

Prérequis : python shazam.py && python figures.py   (génère scene_data.npz)
Rendu     : manim -r 1920,1080 --fps 30 scene_video.py ShazamExplique
(N'utilise pas LaTeX : seulement des Text.)
"""
import json, os, textwrap
import numpy as np
from manim import (Scene, Text, VGroup, VMobject, Rectangle, RoundedRectangle, Dot, Line, Axes,
                   ValueTracker, always_redraw, FadeIn, FadeOut, Create, Write, LaggedStart, Indicate,
                   GrowFromEdge, linear, smooth, interpolate_color, ManimColor,
                   UP, DOWN, LEFT, RIGHT, ORIGIN, config)
import bande_son

config.background_color = "#0b1026"            # bleu nuit
CYAN, GOLD, PINK, VIOLET = ManimColor("#4dd0e1"), ManimColor("#ffd54f"), ManimColor("#ff6fa8"), ManimColor("#7c4dff")
GREEN, GREY, WHITE = ManimColor("#69f0ae"), ManimColor("#5c6784"), ManimColor("#e8ecf8")

D = np.load("scene_data.npz")
RES = json.load(open("results.json"))
SEC = 512 / 11025
SPEC, FQ, TQ, PAIRS = D["spec"], D["fq"], D["tq"], D["pairs"]
W, H = 10.0, 3.9                                 # taille du spectrogramme à l'écran
X0, Y0 = -W / 2, -H / 2 + 0.75
SONGS = ["Sweet Waltz", "Pistachio Ragtime", "Danse hongroise n°5", "Let's Go Fishin'",
         "Fée Dragée", "Vibe Ace", "Choice"]
ACC = dict(zip(RES["durees"], RES["acc_decalage"]))


def T_(txt, size=30, color=WHITE, **kw):
    return Text(txt, font="DejaVu Sans", font_size=size, color=color, **kw)


def pct(x):
    return f"{x * 100:.1f}".replace(".0", "").replace(".", ",") + " %"


def to_xy(f, t):
    return np.array([X0 + (t + 0.5) / SPEC.shape[1] * W, Y0 + (f + 0.5) / SPEC.shape[0] * H, 0])


class ShazamExplique(Scene):
    # ---------- outils : sous-titres et sons ----------
    def say(self, txt, *anims, run_time=None, extra=0.3):
        """Affiche un sous-titre (remplace le précédent), joue les animations,
        et laisse le temps de lire (environ 15 caractères par seconde)."""
        new = T_("\n".join(textwrap.wrap(txt, 62)), 28, line_spacing=0.8)
        if new.width > 12.8:
            new.scale_to_fit_width(12.8)
        box = RoundedRectangle(corner_radius=0.15, width=new.width + 0.6, height=new.height + 0.35,
                               fill_color="#000000", fill_opacity=0.6, stroke_width=0)
        sub = VGroup(box, new).to_edge(DOWN, buff=0.3)
        read = len(txt) / 18 + extra
        fade = [FadeOut(self.sub)] if getattr(self, "sub", None) else []
        self.sub = sub
        self.play(*fade, FadeIn(sub), run_time=0.5)
        if anims:
            rt = run_time or max(1.0, read - 0.5)
            self.play(*anims, run_time=rt)
            read -= rt + 0.5
        if read > 0:
            self.wait(read)

    def heading(self, txt):
        new = T_(txt, 30, color=CYAN).to_edge(UP, buff=0.4)
        old = getattr(self, "head", None)
        self.head = new
        self.play(*([FadeOut(old)] if old else []), FadeIn(new, shift=DOWN * 0.2), run_time=0.7)

    def clear_stage(self, *keep):
        keep = set(keep) | {self.sub, getattr(self, "head", None)}
        self.play(*[FadeOut(m) for m in self.mobjects if m not in keep], run_time=0.8)

    def play_excerpt(self):
        self.add_sound("media/extrait.wav", gain=-7)

    # ---------- la vidéo ----------
    def construct(self):
        os.makedirs("media", exist_ok=True)
        bande_son.write_excerpt("media/extrait.wav")
        self.part1_question()
        self.part2_methode()
        self.part3_resultat()
        self.part4_sens_et_limites()
        # Nappe de fond : générée à la durée exacte de la vidéo et posée depuis le début
        total = self.renderer.time
        bande_son.write_pad("media/nappe.wav", total)
        self.add_sound("media/nappe.wav", time_offset=-total, gain=-12)

    # 1. La question (~30 s)
    def part1_question(self):
        title = T_("Comment Shazam reconnaît-il une musique ?", 46)
        sub = T_("Un Shazam miniature, expliqué pas à pas", 26, color=CYAN).next_to(title, DOWN)
        self.play(Write(title), FadeIn(sub), run_time=2.5)
        self.wait(1.5)
        self.play(FadeOut(title), FadeOut(sub))

        phone = RoundedRectangle(corner_radius=0.35, width=2.2, height=4.0, stroke_color=CYAN, stroke_width=4)
        notes = VGroup(*[T_("♪", 48, color=c).move_to(phone.get_center() + LEFT * 3 + UP * (k - 1) * 1.1)
                         for k, c in enumerate([GOLD, PINK, VIOLET])])
        screen = T_("?", 72, color=GOLD).move_to(phone)
        self.say("Vous entendez une musique dans un café, mais vous ne connaissez pas son titre.",
                 FadeIn(phone), LaggedStart(*[FadeIn(n, shift=RIGHT) for n in notes], lag_ratio=0.3))
        answer = VGroup(T_("Vibe Ace", 24, color=GOLD), T_("Kevin MacLeod", 18, color=WHITE)).arrange(DOWN).move_to(phone)
        self.say("Vous approchez votre téléphone… et en quelques secondes, Shazam vous donne la réponse.",
                 FadeIn(screen), notes.animate.shift(RIGHT * 1.5).set_opacity(0.3), run_time=2)
        self.play(FadeOut(screen), FadeIn(answer), run_time=0.8)
        self.say("Comment une application peut-elle retrouver un morceau parmi des millions, "
                 "en n'écoutant que quelques secondes ?")
        self.clear_stage()

        cards = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.12, width=3.6, height=0.7,
                                                 stroke_color=c, stroke_width=2, fill_color=c, fill_opacity=0.12),
                                T_(s, 22, color=c))
                         for s, c in zip(SONGS, [CYAN, VIOLET, PINK, GOLD, GREEN, GOLD, CYAN])])
        for c in cards:
            c[1].move_to(c[0])
        cards.arrange_in_grid(rows=4, cols=2, buff=(0.4, 0.3)).shift(UP * 0.5)
        self.heading("Notre petite bibliothèque")
        self.say("Pour le comprendre, nous avons construit un Shazam miniature, "
                 "avec 7 morceaux de musique libres de droits.",
                 LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cards], lag_ratio=0.15))
        self.say("Son but : reconnaître lequel de ces morceaux on lui fait écouter.",
                 Indicate(cards[5], color=GOLD))
        self.clear_stage()

    # 2. La méthode (~60 s)
    def part2_methode(self):
        self.heading("Étape 1 · Le son")
        w = D["wave"] / np.abs(D["wave"]).max()
        xs = np.linspace(X0, X0 + W, len(w))
        wave = VMobject(stroke_color=CYAN, stroke_width=1.6)
        wave.set_points_as_corners(np.c_[xs, w * 1.6 + Y0 + H / 2, 0 * xs])
        self.play_excerpt()
        self.say("Voici 3 secondes du morceau « Vibe Ace ». Pour un ordinateur, "
                 "un son n'est qu'une vibration : une courbe qui monte et descend très vite.",
                 Create(wave, rate_func=linear), run_time=3)

        self.heading("Étape 2 · L'image du son")
        lo, hi = SPEC.max() - 70, SPEC.max()
        cells = VGroup()
        for t in range(SPEC.shape[1]):
            for f in range(0, SPEC.shape[0], 6):
                v = np.clip((SPEC[f:f + 6, t].max() - lo) / (hi - lo), 0, 1)
                c = interpolate_color(interpolate_color(ManimColor("#0b1026"), VIOLET, min(1, 2 * v)),
                                      PINK, max(0, 2 * v - 1))
                cells.add(Rectangle(width=W / SPEC.shape[1], height=H * 6 / SPEC.shape[0],
                                    stroke_width=0, fill_color=c, fill_opacity=1).move_to(to_xy(f + 2.5, t)))
        lbl = VGroup(T_("temps →", 20, color=GREY).next_to([X0 + W, Y0, 0], DOWN, buff=0.12).shift(LEFT * 0.6),
                     T_("aigus", 20, color=GREY).next_to([X0, Y0 + H, 0], LEFT, buff=0.15),
                     T_("graves", 20, color=GREY).next_to([X0, Y0, 0], LEFT, buff=0.15))
        self.play_excerpt()
        self.say("On découpe le son en tranches d'un dixième de seconde, et dans chaque tranche, "
                 "on mesure quelles notes sont présentes, des graves aux aiguës.",
                 FadeOut(wave), LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.0004), FadeIn(lbl),
                 run_time=3)
        self.say("On obtient une image du son, le spectrogramme : en bas les graves, en haut les aigus. "
                 "Plus la couleur est vive, plus la note est forte.")
        self.say("C'est l'outil mathématique de Fourier qui permet ce découpage d'un son en notes.")

        self.heading("Étape 3 · Les étoiles")
        stars = VGroup(*[VGroup(Dot(to_xy(f, t), radius=0.1, color=GOLD, fill_opacity=0.25),
                                Dot(to_xy(f, t), radius=0.04, color=GOLD)) for f, t in zip(FQ, TQ)])
        self.say("On ne garde que les points les plus forts, comme les étoiles les plus brillantes "
                 "d'un ciel de nuit.",
                 cells.animate.set_opacity(0.15), LaggedStart(*[FadeIn(s, scale=2.5) for s in stars], lag_ratio=0.02),
                 run_time=3.5)
        self.say(f"Ici, {len(TQ)} étoiles pour 3 secondes de musique. On les appelle la constellation du morceau.")

        self.heading("Étape 4 · Les empreintes")
        links = VGroup(*[Line(to_xy(a, ta), to_xy(b, tb), stroke_width=1.1, color=CYAN, stroke_opacity=0.5)
                         for a, ta, b, tb in PAIRS[::3]])
        self.say("Une étoile seule ne dit pas grand-chose. Alors on relie les étoiles par paires.",
                 LaggedStart(*[Create(l) for l in links], lag_ratio=0.01), run_time=3)
        a, ta, b, tb = PAIRS[len(PAIRS) // 2]
        hl = Line(to_xy(a, ta), to_xy(b, tb), stroke_width=7, color=PINK)
        code = T_(f"note 1 : {a * 11025 / 1024:.0f} Hz   ·   note 2 : {b * 11025 / 1024:.0f} Hz   ·   "
                  f"écart : {(tb - ta) * SEC:.2f} s".replace(".", ","), 22, color=PINK).next_to(self.head, DOWN, buff=0.15)
        self.say("Chaque paire donne une empreinte : deux notes, et le temps qui les sépare. "
                 "C'est comme un petit mot de code.", Create(hl), FadeIn(code), run_time=1.5)
        self.say(f"On fait la même chose pour les 7 morceaux, et on range toutes les empreintes "
                 f"dans un grand annuaire : {RES['empreintes'] // 1000} {RES['empreintes'] % 1000:03d} empreintes.")
        self.clear_stage()

    # 3. La reconnaissance et le résultat (~45 s)
    def part3_resultat(self):
        self.heading("Étape 5 · La reconnaissance")
        self.play_excerpt()
        self.say("Maintenant, on fait écouter un extrait. On calcule ses empreintes, "
                 "et on les cherche dans l'annuaire.")
        bars = VGroup()
        counts = [(D["names"][0], len(D["off_good"]), GOLD), (D["names"][1], len(D["off_wrong"]), GREY)]
        for k, (nm, n, c) in enumerate(counts):
            r = Rectangle(width=n / 710 * 6, height=0.5, fill_color=c, fill_opacity=1, stroke_width=0)
            row = VGroup(T_(str(nm), 22, color=c), r, T_(f"{n} empreintes trouvées", 20, color=c))
            row[0].move_to(LEFT * 4.5 + UP * (1 - k * 1.2))
            r.next_to(LEFT * 2.8 + UP * (1 - k * 1.2), RIGHT, buff=0)
            row[2].next_to(r, RIGHT, buff=0.2)
            bars.add(row)
        self.say("Mais il y a un piège : par hasard, certaines empreintes existent aussi dans d'autres morceaux.",
                 LaggedStart(*[FadeIn(b[0]) for b in bars]), *[GrowFromEdge(b[1], LEFT) for b in bars],
                 *[FadeIn(b[2]) for b in bars], run_time=2)
        self.say("Avec des millions de titres, ces coïncidences seraient partout. Il faut une astuce.")
        self.clear_stage()

        self.heading("L'astuce : le vote")
        rule = T_("décalage = moment dans le morceau − moment dans l'extrait", 24, color=CYAN).next_to(self.head, DOWN, buff=0.25)
        self.say("Pour chaque empreinte retrouvée, on calcule un décalage : "
                 "à quel moment elle tombe dans le morceau, moins à quel moment elle tombe dans l'extrait.",
                 FadeIn(rule))
        BIN, LO, HI = 4, -60, 1300
        nb = (HI - LO) // BIN
        rng = np.random.default_rng(1)

        def panel(offs, name, color, center, width):
            offs = rng.permutation(offs)
            ax = Axes(x_range=[0, nb, nb], y_range=[0, 180, 60], x_length=width, y_length=2.9, tips=False,
                      axis_config={"color": GREY, "stroke_width": 2}).move_to(center)
            nm = T_(name, 22, color=color).next_to(ax, DOWN, buff=0.15)
            tr = ValueTracker(0)

            def draw():
                cnt = np.bincount((offs[:int(tr.get_value() * len(offs))] - LO) // BIN, minlength=nb)
                g = VGroup()
                for i in np.nonzero(cnt)[0]:
                    h = ax.c2p(0, cnt[i])[1] - ax.c2p(0, 0)[1]
                    g.add(Rectangle(width=width / nb * 0.9, height=max(h, 0.02), stroke_width=0,
                                    fill_color=color, fill_opacity=1).move_to(ax.c2p(i + 0.5, 0), aligned_edge=DOWN))
                return g
            return ax, nm, tr, always_redraw(draw)

        ax1, n1, t1, b1 = panel(D["off_good"], f"{D['names'][0]} (le bon morceau)", GOLD, LEFT * 2.6 + UP * 0.1, 7.0)
        ax2, n2, t2, b2 = panel(D["off_wrong"], f"{D['names'][1]}", GREY, RIGHT * 4.6 + UP * 0.1, 3.4)
        self.play(Create(ax1), Create(ax2), FadeIn(n1), FadeIn(n2), run_time=1)
        self.add(b1, b2)
        self.say("Chaque empreinte vote pour son décalage. Si c'est le bon morceau, elles sont toutes "
                 "décalées du même temps : elles votent toutes pour la même case.",
                 t1.animate.set_value(1), t2.animate.set_value(1), run_time=7, extra=0.2)

        offg = D["off_good"]
        cnt = np.bincount(offg - offg.min())
        n_peak, t_match = int(cnt.max()), (cnt.argmax() + offg.min()) * SEC
        peak_bin = (cnt.argmax() + offg.min() - LO) // BIN
        star = Dot(ax1.c2p(peak_bin + 0.5, n_peak), radius=0.13, color=PINK)
        msg = T_(f"{n_peak} votes au même décalage : {t_match:.1f} s".replace(".", ","), 24, color=PINK
                 ).next_to(ax1, UP, buff=0.0).shift(RIGHT * 1.8)
        self.play_excerpt()
        self.say("Une barre surgit : c'est le bon morceau ! Et le décalage indique même où commence "
                 "l'extrait : à 20,3 secondes.", FadeIn(star, scale=3), Write(msg), run_time=1.5)
        flat = T_("votes éparpillés,\naucune barre ne dépasse", 18, color=GREY).move_to(ax2.c2p(nb / 2, 100))
        self.say("Dans un mauvais morceau, les rares coïncidences tombent n'importe où : aucune barre ne dépasse.",
                 FadeIn(flat), Indicate(star, color=GOLD, scale_factor=2))
        self.clear_stage()

        self.heading("Le résultat")
        ds = [0.5, 1, 2, 3]
        ax = Axes(x_range=[0, 4, 1], y_range=[0, 100, 25], x_length=8, y_length=3.6, tips=False,
                  axis_config={"color": GREY}).shift(DOWN * 0.3)
        cols = VGroup()
        for i, d in enumerate(ds):
            v = ACC[d] * 100
            r = Rectangle(width=1.1, height=ax.c2p(0, v)[1] - ax.c2p(0, 0)[1], stroke_width=0,
                          fill_color=GOLD if d == 3 else CYAN, fill_opacity=1).move_to(ax.c2p(i + 0.5, 0), aligned_edge=DOWN)
            cols.add(VGroup(r, T_(pct(ACC[d]), 22, color=GOLD if d == 3 else WHITE).next_to(r, UP, buff=0.1),
                            T_(f"{d} s".replace(".", ","), 22, color=GREY).next_to(ax.c2p(i + 0.5, 0), DOWN, buff=0.15)))
        self.say(f"Nous avons testé {RES['extraits_par_duree']} extraits pris au hasard dans les 7 morceaux, "
                 "pour plusieurs durées d'écoute.", Create(ax), FadeIn(VGroup(*[c[2] for c in cols])), run_time=1.5)
        self.say("Avec une demi-seconde, il se trompe encore parfois. Avec 1 seconde, il trouve "
                 f"{pct(ACC[1])} des morceaux.",
                 *[GrowFromEdge(c[0], DOWN) for c in cols], *[FadeIn(c[1]) for c in cols], run_time=2.5)
        self.say("Avec 3 secondes d'écoute, le bon morceau est trouvé à chaque fois : 210 essais sur 210.",
                 Indicate(cols[3], color=GOLD))
        self.clear_stage()

    # 4. Ce que ça signifie, et les limites (~60 s)
    def part4_sens_et_limites(self):
        self.heading("Pourquoi le vote change tout")
        d = RES["durees"]
        ax = Axes(x_range=[0, 5.5, 1], y_range=[0, 90, 30], x_length=8, y_length=3.6, tips=False,
                  axis_config={"color": GREY}).shift(DOWN * 0.2)
        xl = T_("secondes d'écoute", 20, color=GREY).next_to(ax, DOWN, buff=0.15)
        yl = T_("avance du bon morceau", 20, color=GREY).next_to(ax, UP, buff=0.1).align_to(ax, LEFT)
        l_vote = VMobject(stroke_color=GOLD, stroke_width=5).set_points_as_corners(
            [ax.c2p(x, y) for x, y in zip(d, RES["contraste"])])
        l_naif = VMobject(stroke_color=GREY, stroke_width=5).set_points_as_corners(
            [ax.c2p(x, y) for x, y in zip(d, RES["contraste_naif"])])
        tv = T_(f"avec le vote : ×{RES['contraste'][-1]:.0f}", 22, color=GOLD).next_to(l_vote.get_end(), LEFT, buff=0.3)
        tn = T_(f"sans le vote : ×{RES['contraste_naif'][-1]:.0f}", 22, color=GREY).next_to(l_naif.get_end(), UP + LEFT * 0.2, buff=0.2)
        self.say("On mesure l'avance du bon morceau sur le meilleur des autres. "
                 "Sans le vote, en comptant seulement les empreintes, cette avance plafonne vite.",
                 Create(ax), FadeIn(xl), FadeIn(yl), Create(l_naif), FadeIn(tn), run_time=2.5)
        self.say("Avec le vote, elle grandit à chaque seconde d'écoute : "
                 f"le bon morceau a {RES['contraste'][-1]:.0f} fois plus de votes que le suivant après 5 secondes.",
                 Create(l_vote), FadeIn(tv), run_time=2.5)
        self.say("C'est cette marge qui permet au vrai Shazam de chercher parmi des dizaines de millions "
                 "de titres sans se tromper.")
        self.clear_stage()

        self.heading("Les limites de notre expérience")
        items = VGroup(
            T_("• Une petite bibliothèque : 7 morceaux, 8 minutes de musique", 26),
            T_("• Des extraits propres : ni bruit de café, ni micro de téléphone", 26),
            T_("• Un morceau accéléré ou transposé change ses empreintes", 26),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.55).shift(UP * 0.3)
        self.say("Notre expérience a ses limites. D'abord, la bibliothèque est minuscule : 7 morceaux.",
                 FadeIn(items[0], shift=RIGHT * 0.3))
        self.say("Ensuite, nos extraits sont propres. Le vrai Shazam doit aussi gérer le bruit d'un café "
                 "et le micro d'un téléphone.", FadeIn(items[1], shift=RIGHT * 0.3))
        self.say("Enfin, si on accélère une chanson ou qu'on la chante plus haut, les notes et les écarts "
                 "changent : les empreintes ne correspondent plus.", FadeIn(items[2], shift=RIGHT * 0.3))
        self.clear_stage()

        self.heading("En résumé")
        lines = VGroup(T_("Shazam ne reconnaît pas la mélodie.", 32),
                       T_("Il reconnaît une constellation de points,", 32, color=GOLD),
                       T_("et vérifie qu'ils tombent tous au même moment.", 32, color=CYAN)).arrange(DOWN, buff=0.4).shift(UP * 0.4)
        self.say("Voilà toute l'idée de Shazam, en une phrase.",
                 LaggedStart(*[FadeIn(l, shift=UP * 0.2) for l in lines], lag_ratio=0.5), run_time=3, extra=4)
        self.play(FadeOut(self.sub), FadeOut(lines), FadeOut(self.head))
        self.sub = None
        credits = VGroup(T_("Extrait : « Vibe Ace », Kevin MacLeod (CC BY 3.0, Free Music Archive)", 20, color=GREY),
                         T_("Musique de fond : nappe d'accords synthétisée pour cette vidéo", 20, color=GREY),
                         T_("Algorithme : A. Wang (2003), An Industrial-Strength Audio Search Algorithm", 20, color=GREY),
                         T_("github.com/Ashraf-Parasha", 22, color=CYAN)).arrange(DOWN, buff=0.3)
        self.play(FadeIn(credits), run_time=1.5)
        self.wait(4)
        self.play(FadeOut(credits), run_time=1.5)
