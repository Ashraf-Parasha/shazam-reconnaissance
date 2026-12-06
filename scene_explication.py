"""
Vidéo explicative, d'après le rapport final : comment Shazam reconnaît une musique.
Deux versions, même animation, sous-titres en français ou en anglais.

Prérequis : python shazam.py && python figures.py   (génère scene_data.npz)
Rendu     : VIDEO_LANG=fr manim -r 1920,1080 --fps 30 -o shazam_explication_fr scene_explication.py ShazamExplication
            VIDEO_LANG=en manim -r 1920,1080 --fps 30 -o shazam_explication_en scene_explication.py ShazamExplication
(N'utilise pas LaTeX : seulement des Text.)
"""
import json, os, textwrap
import numpy as np
from manim import (Scene, Text, VGroup, VMobject, Rectangle, RoundedRectangle, Square, Polygon, Dot, Line,
                   Arrow, Cross, Axes, ValueTracker, always_redraw, FadeIn, FadeOut, Create, Write,
                   LaggedStart, Indicate, GrowFromEdge, Transform, linear, smooth, interpolate_color,
                   ManimColor, UP, DOWN, LEFT, RIGHT, ORIGIN, config)
import bande_son
import shazam as SZ

LANG = os.environ.get("VIDEO_LANG", "fr")


def t(fr, en):
    return fr if LANG == "fr" else en


config.background_color = "#0b1026"            # bleu nuit
# Même sens des couleurs que dans le rapport : bleu = signal, orange = pics, vert = empreintes, prune/rose = vote
CYAN, GOLD, GREEN, PINK, VIOLET = (ManimColor(c) for c in ("#4dd0e1", "#ffb74d", "#69f0ae", "#ff6fa8", "#7c4dff"))
GREY, WHITE = ManimColor("#6b7694"), ManimColor("#e8ecf8")

D = np.load("scene_data.npz")
RES = json.load(open("results.json"))
SEC = 512 / 11025
SPEC, FQ, TQ, PAIRS = D["spec"], D["fq"], D["tq"], D["pairs"]
W, H = 10.0, 3.9
X0, Y0 = -W / 2, -H / 2 + 0.75
SONGS = ["Sweet Waltz", "Pistachio Ragtime", t("Danse hongroise n°5", "Hungarian Dance No. 5"), "Let's Go Fishin'",
         t("Fée Dragée", "Sugar Plum Fairy"), "Vibe Ace", "Choice"]
WRONG = t("Fée Dragée", "Sugar Plum Fairy")
ACC = dict(zip(RES["durees"], RES["acc_decalage"]))


def T_(txt, size=30, color=WHITE, **kw):
    return Text(txt, font="DejaVu Sans", font_size=size, color=color, **kw)


def num(x, dec=1):
    s = f"{x:.{dec}f}"
    return s.replace(".", ",") if LANG == "fr" else s


def pct(x):
    v = x * 100
    s = num(v, 0 if abs(v - round(v)) < 1e-9 else 1)
    return s + (" %" if LANG == "fr" else "%")


def big(n):
    s = f"{n:,}"
    return s.replace(",", " ") if LANG == "fr" else s


def to_xy(f, tt):
    return np.array([X0 + (tt + 0.5) / SPEC.shape[1] * W, Y0 + (f + 0.5) / SPEC.shape[0] * H, 0])


class ShazamExplication(Scene):
    # ---------- outils ----------
    def say(self, txt, *anims, run_time=None, extra=0.3):
        """Sous-titre sur deux lignes au plus, puis le temps de lecture (environ 18 caractères/s)."""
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

    def heading(self, txt, color=CYAN):
        new = T_(txt, 30, color=color).to_edge(UP, buff=0.4)
        old = getattr(self, "head", None)
        self.head = new
        self.play(*([FadeOut(old)] if old else []), FadeIn(new, shift=DOWN * 0.2), run_time=0.7)

    def chapter(self, number, txt):
        self.clear_all()
        c = VGroup(T_(number, 26, color=GREY), T_(txt, 44)).arrange(DOWN, buff=0.3)
        self.play(FadeIn(c, shift=UP * 0.2), run_time=0.8)
        self.wait(1.2)
        self.play(FadeOut(c), run_time=0.6)

    def clear_stage(self):
        keep = {getattr(self, "sub", None), getattr(self, "head", None)}
        ms = [m for m in self.mobjects if m not in keep]
        if ms:
            self.play(*[FadeOut(m) for m in ms], run_time=0.7)

    def clear_all(self):
        if self.mobjects:
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.7)
        self.sub, self.head = None, None

    def play_excerpt(self):
        self.add_sound("media/extrait.wav", gain=-7)

    def spectrogram_cells(self):
        lo, hi = SPEC.max() - 70, SPEC.max()
        cells = VGroup()
        for tt in range(SPEC.shape[1]):
            for f in range(0, SPEC.shape[0], 6):
                v = np.clip((SPEC[f:f + 6, tt].max() - lo) / (hi - lo), 0, 1)
                c = interpolate_color(interpolate_color(ManimColor("#0b1026"), VIOLET, min(1, 2 * v)),
                                      PINK, max(0, 2 * v - 1))
                cells.add(Rectangle(width=W / SPEC.shape[1], height=H * 6 / SPEC.shape[0], stroke_width=0,
                                    fill_color=c, fill_opacity=1).move_to(to_xy(f + 2.5, tt)))
        return cells

    def real_index_rows(self):
        """Trois vraies entrées de l'annuaire : l'empreinte montrée à l'écran, et deux d'autres morceaux."""
        import glob
        paths = sorted(glob.glob("audio/*.ogg"))
        index = SZ.build_index([SZ.load(p) for p in paths])
        hz = lambda k: f"{k * 11025 / 1024:.0f} Hz"
        a, ta, b, tb = PAIRS[len(PAIRS) // 2]
        rows = [(f"({hz(a)}, {hz(b)}, {num((tb - ta) * SEC, 2)} s)", f"Vibe Ace, {num((ta + float(D['true_start'])) * SEC)} s")]
        rng = np.random.default_rng(7)
        keys = list(index.keys())
        for want in (4, 3):                                   # Fée Dragée, Let's Go Fishin'
            while True:
                h = keys[rng.integers(len(keys))]
                hits = [e for e in index[h] if e[0] == want]
                if hits and len(index[h]) == 1:
                    sid, t1 = hits[0]
                    rows.append((f"({hz(h[0])}, {hz(h[1])}, {num(h[2] * SEC, 2)} s)", f"{SONGS[sid]}, {num(t1 * SEC)} s"))
                    break
        return rows

    # ---------- la vidéo ----------
    def construct(self):
        os.makedirs("media", exist_ok=True)
        bande_son.write_excerpt("media/extrait.wav")
        self.sub = self.head = None
        self.part1_problematique()
        self.part2_definitions()
        self.part3_methode()
        self.part4_vote()
        self.part5_resultats()
        self.part6_conclusion()
        total = self.renderer.time
        bande_son.write_pad("media/nappe.wav", total)
        self.add_sound("media/nappe.wav", time_offset=-total, gain=-12)

    # 1. Problématique
    def part1_problematique(self):
        title = T_(t("Comment Shazam reconnaît-il une musique ?", "How does Shazam recognise a song?"), 46)
        sub = T_(t("Un Shazam miniature, expliqué pas à pas", "A miniature Shazam, explained step by step"),
                 26, color=CYAN).next_to(title, DOWN)
        self.play(Write(title), FadeIn(sub), run_time=2.5)
        self.wait(1.5)
        self.play(FadeOut(title), FadeOut(sub))

        phone = RoundedRectangle(corner_radius=0.35, width=2.2, height=4.0, stroke_color=CYAN, stroke_width=4).shift(UP * 0.4)
        notes = VGroup(*[T_("♪", 48, color=c).move_to(phone.get_center() + LEFT * 3 + UP * (k - 1) * 1.1)
                         for k, c in enumerate([GOLD, PINK, VIOLET])])
        q = T_("?", 72, color=GOLD).move_to(phone)
        self.say(t("Une chanson passe dans un café. Vous aimeriez connaître son titre.",
                   "A song is playing in a café, and you'd love to know what it is."),
                 FadeIn(phone), LaggedStart(*[FadeIn(n, shift=RIGHT) for n in notes], lag_ratio=0.3))
        ans = VGroup(T_("Vibe Ace", 24, color=GOLD), T_("Kevin MacLeod", 18)).arrange(DOWN).move_to(phone)
        self.say(t("Vous lancez Shazam, et quelques secondes plus tard, le titre s'affiche.",
                   "You open Shazam, and a few seconds later the title pops up."),
                 FadeIn(q), notes.animate.shift(RIGHT * 1.5).set_opacity(0.3), run_time=2)
        self.play(FadeOut(q), FadeIn(ans), run_time=0.8)
        self.say(t("Le téléphone n'a pourtant entendu qu'un fragment, mêlé aux conversations, "
                   "et il cherche parmi des dizaines de millions de titres.",
                   "Yet the phone only heard a short snippet, mixed with chatter, "
                   "and it searched through tens of millions of tracks."))
        self.clear_stage()

        qbox = VGroup(T_(t("Quel mécanisme permet de retrouver un morceau",
                           "What mechanism can find a track"), 32),
                      T_(t("à partir de quelques secondes d'écoute ?", "from just a few seconds of listening?"), 32),
                      T_(t("Et combien de secondes suffisent ?", "And how many seconds are enough?"), 32, color=GOLD)
                      ).arrange(DOWN, buff=0.25)
        frame = RoundedRectangle(corner_radius=0.2, width=qbox.width + 0.8, height=qbox.height + 0.6,
                                 stroke_color=CYAN, stroke_width=2)
        self.say(t("Voici la question de ce projet.", "That's the question behind this project."),
                 FadeIn(qbox), Create(frame), run_time=1.5, extra=2)
        self.clear_stage()

        cards = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.12, width=3.8, height=0.7, stroke_color=c,
                                                 stroke_width=2, fill_color=c, fill_opacity=0.12), T_(s, 22, color=c))
                         for s, c in zip(SONGS, [CYAN, VIOLET, PINK, GOLD, GREEN, GOLD, CYAN])])
        for c in cards:
            c[1].move_to(c[0])
        cards.arrange_in_grid(rows=4, cols=2, buff=(0.4, 0.3)).shift(UP * 0.5)
        self.heading(t("Notre petite bibliothèque", "Our tiny music library"))
        self.say(t("Pour comprendre, on reconstruit l'algorithme publié en 2003 par Avery Wang, cofondateur de Shazam, "
                   "et on l'essaie sur 7 morceaux libres de droits.",
                   "To find out, we rebuild the algorithm published in 2003 by Avery Wang, a co-founder of Shazam, "
                   "and try it on 7 royalty-free tracks."),
                 LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cards], lag_ratio=0.15))
        self.say(t("Le but n'est pas de battre Shazam, mais de comprendre pourquoi sa méthode fonctionne.",
                   "The goal isn't to beat Shazam, but to understand why its method works."),
                 Indicate(cards[5], color=GOLD))

    # 2. Définitions
    def part2_definitions(self):
        self.chapter(t("Partie 1", "Part 1"), t("Les mots à connaître", "A few key words"))

        # Son numérique
        self.heading(t("Le son numérique", "Digital sound"))
        w = D["wave"] / np.abs(D["wave"]).max()
        xs = np.linspace(X0, X0 + W, len(w))
        wave = VMobject(stroke_color=CYAN, stroke_width=1.6).set_points_as_corners(np.c_[xs, w * 1.6 + 0.6, 0 * xs])
        self.play_excerpt()
        self.say(t("Un son est une vibration de l'air. Le micro la transforme en une courbe qui monte et descend très vite.",
                   "Sound is air vibrating. A microphone turns it into a curve that wiggles up and down very fast."),
                 Create(wave, rate_func=linear), run_time=3)
        dots = VGroup(*[Dot([x, y * 1.6 + 0.6, 0], radius=0.035, color=GOLD) for x, y in zip(xs[300:360:2], w[300:360:2])])
        self.say(t("L'ordinateur en relève une valeur 11 025 fois par seconde : 3 secondes de musique deviennent 33 075 nombres.",
                   "The computer reads off a value 11,025 times a second, so 3 seconds of music become 33,075 numbers."),
                 LaggedStart(*[FadeIn(d, scale=2) for d in dots], lag_ratio=0.05), run_time=2)
        self.say(t("Mais deux enregistrements du même morceau donnent des nombres très différents. "
                   "Il faut une autre façon de voir le son.",
                   "But two recordings of the same song give very different numbers. "
                   "We need another way of looking at sound."))
        self.clear_stage()

        # Fréquence et Fourier : le prisme
        self.heading(t("Fréquences et transformée de Fourier", "Frequencies and the Fourier transform"))
        prism = Polygon([-0.9, -1.0, 0], [0.9, -1.0, 0], [0, 1.2, 0], stroke_color=WHITE, stroke_width=3,
                        fill_color=WHITE, fill_opacity=0.06).shift(UP * 0.5)
        xin = np.linspace(-6, -1.0, 400)
        yin = 0.35 * np.sin(9 * xin) + 0.25 * np.sin(23 * xin) + 0.15 * np.sin(41 * xin)
        mix = VMobject(stroke_color=WHITE, stroke_width=2).set_points_as_corners(np.c_[xin, yin + 0.5, 0 * xin])
        outs = VGroup()
        labels = VGroup()
        for k, (fr, col, name) in enumerate([(3, GOLD, t("grave", "low")), (8, GREEN, t("médium", "mid")),
                                             (16, CYAN, t("aigu", "high"))]):
            xo = np.linspace(1.0, 5.5, 300)
            yo = 0.18 * np.sin(fr * xo) + (1.6 - 1.1 * k)
            outs.add(VMobject(stroke_color=col, stroke_width=2.5).set_points_as_corners(np.c_[xo, yo, 0 * xo]))
            labels.add(T_(name, 22, color=col).next_to([5.6, 1.6 - 1.1 * k, 0], RIGHT, buff=0.1))
        self.say(t("Une note est une vibration régulière : son nombre de vibrations par seconde, en hertz, est sa fréquence.",
                   "A musical note is a regular vibration. How many times it vibrates per second, in hertz, is its frequency."),
                 Create(mix), FadeIn(prism), run_time=2)
        self.say(t("Un vrai son mélange beaucoup de fréquences. La transformée de Fourier les sépare, "
                   "comme un prisme sépare la lumière blanche en couleurs.",
                   "Real sound mixes many frequencies at once. The Fourier transform pulls them apart, "
                   "just as a prism splits white light into colours."),
                 LaggedStart(*[Create(o) for o in outs], lag_ratio=0.3), FadeIn(labels), run_time=2.5)
        self.clear_stage()

        # Fenêtre glissante et spectrogramme
        self.heading(t("Fenêtre glissante et spectrogramme", "Sliding window and spectrogram"))
        wave2 = wave.copy().set_stroke(opacity=0.6)
        win = Rectangle(width=W / 64 * 2, height=3.6, stroke_color=GOLD, stroke_width=3).move_to([X0 + W / 64, 0.6, 0])
        self.say(t("Une musique change sans cesse. On la découpe donc en tranches d'un dixième de seconde, "
                   "et on applique Fourier à chacune.",
                   "Music keeps changing, so we cut it into slices about a tenth of a second long "
                   "and apply Fourier to each one."),
                 FadeIn(wave2), Create(win), run_time=1.2)
        self.play(win.animate.shift(RIGHT * (W - W / 64 * 2)), run_time=3, rate_func=linear)
        self.play(FadeOut(win), FadeOut(wave2), run_time=0.5)
        cells = self.spectrogram_cells()
        lbl = VGroup(T_(t("temps →", "time →"), 20, color=GREY).next_to([X0 + W, Y0, 0], DOWN, buff=0.12).shift(LEFT * 0.6),
                     T_(t("aigus", "high"), 20, color=GREY).next_to([X0, Y0 + H, 0], LEFT, buff=0.15),
                     T_(t("graves", "low"), 20, color=GREY).next_to([X0, Y0, 0], LEFT, buff=0.15))
        self.play_excerpt()
        self.say(t("En posant les tranches côte à côte, on obtient une image du son : le spectrogramme. "
                   "Plus la couleur est vive, plus la note est forte.",
                   "Lay the slices side by side and you get a picture of the sound: the spectrogram. "
                   "The brighter the colour, the louder the note."),
                 LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.0004), FadeIn(lbl), run_time=3)
        self.say(t("C'est en quelque sorte la partition que la machine sait lire.",
                   "Think of it as sheet music that a computer can read."))
        self.cells, self.lbl = cells, lbl

        # Pics et constellation
        self.heading(t("Pics d'énergie et constellation", "Energy peaks and the constellation"), GOLD)
        stars = VGroup(*[VGroup(Dot(to_xy(f, tt), radius=0.1, color=GOLD, fill_opacity=0.25),
                                Dot(to_xy(f, tt), radius=0.04, color=GOLD)) for f, tt in zip(FQ, TQ)])
        self.say(t("Un pic, c'est un point plus fort que tous ses voisins : une note qui ressort nettement.",
                   "A peak is a point louder than all its neighbours: a note that clearly stands out."),
                 cells.animate.set_opacity(0.15), LaggedStart(*[FadeIn(s, scale=2.5) for s in stars], lag_ratio=0.02),
                 run_time=3.5)
        self.say(t("Même si le son est abîmé, les points les plus forts restent en général les plus forts. "
                   f"Ces {len(TQ)} étoiles forment la constellation du morceau.",
                   "Even when the sound gets damaged, the loudest points usually stay the loudest. "
                   f"These {len(TQ)} stars make up the track's constellation."))
        self.stars = stars

        # Empreintes
        self.heading(t("Empreintes", "Fingerprints"), GREEN)
        links = VGroup(*[Line(to_xy(a, ta), to_xy(b, tb), stroke_width=1.1, color=GREEN, stroke_opacity=0.45)
                         for a, ta, b, tb in PAIRS[::3]])
        self.say(t("Une étoile seule ne dit pas grand-chose : un la à 440 hertz existe dans des milliers de chansons. "
                   "Alors on relie les étoiles par paires.",
                   "A single star doesn't tell you much: an A at 440 hertz shows up in thousands of songs. "
                   "So we join the stars in pairs."),
                 LaggedStart(*[Create(l) for l in links], lag_ratio=0.01), run_time=3)
        a, ta, b, tb = PAIRS[len(PAIRS) // 2]
        hl = Line(to_xy(a, ta), to_xy(b, tb), stroke_width=7, color=GREEN)
        code = T_(t(f"note 1 : {a * 11025 / 1024:.0f} Hz   ·   note 2 : {b * 11025 / 1024:.0f} Hz   ·   écart : {num((tb - ta) * SEC, 2)} s",
                    f"note 1: {a * 11025 / 1024:.0f} Hz   ·   note 2: {b * 11025 / 1024:.0f} Hz   ·   gap: {num((tb - ta) * SEC, 2)} s"),
                  22, color=GREEN).next_to(self.head, DOWN, buff=0.15)
        self.say(t("Une empreinte, ce sont deux notes et le temps qui les sépare. "
                   "C'est un petit mot de code, des dizaines de milliers de fois plus rare qu'une note seule.",
                   "A fingerprint is two notes plus the time between them. "
                   "It's a little code word, tens of thousands of times rarer than a single note."),
                 Create(hl), FadeIn(code), run_time=1.5)
        self.clear_stage()

        # Table de hachage
        self.heading(t("Table de hachage : l'annuaire", "Hash table: the phone book"))
        rows = self.real_index_rows()
        table = VGroup()
        for k, (key, val) in enumerate(rows):
            kk = T_(key, 24, color=GREEN)
            vv = T_(val, 24)
            arr = Arrow(LEFT * 0.6, RIGHT * 0.6, color=GREY, buff=0, stroke_width=3)
            row = VGroup(kk, arr, vv).arrange(RIGHT, buff=0.4)
            table.add(row)
        table.arrange(DOWN, buff=0.45, aligned_edge=LEFT).shift(UP * 0.5)
        hdr = VGroup(T_(t("empreinte", "fingerprint"), 22, color=GREY), T_(t("où on l'a vue", "where it was seen"), 22, color=GREY))
        hdr[0].next_to(table[0][0], UP, buff=0.35)
        hdr[1].next_to(table[0][2], UP, buff=0.35).align_to(table[0][2], LEFT)
        self.say(t("Toutes les empreintes des 7 morceaux sont rangées dans un annuaire informatique, une table de hachage.",
                   "Every fingerprint from the 7 tracks goes into a computer phone book called a hash table."),
                 FadeIn(hdr), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in table], lag_ratio=0.3), run_time=2)
        self.say(t(f"On lui donne une empreinte, il répond aussitôt où elle apparaît, sans parcourir toute la bibliothèque. "
                   f"Ici, {big(RES['empreintes'])} empreintes.",
                   f"Give it a fingerprint and it instantly tells you where it appears, without scanning the whole library. "
                   f"Here, {big(RES['empreintes'])} fingerprints."))
        self.clear_all()

    # 3. Méthode (rappel de la chaîne)
    def part3_methode(self):
        self.chapter(t("Partie 2", "Part 2"), t("La méthode en une image", "The method at a glance"))
        steps = [(t("Son", "Sound"), CYAN), (t("Spectrogramme", "Spectrogram"), CYAN), ("Constellation", GOLD),
                 (t("Empreintes", "Fingerprints"), GREEN), (t("Vote", "Vote"), PINK)]
        boxes = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.12, width=2.45, height=0.9, stroke_color=c,
                                                 fill_color=c, fill_opacity=0.12, stroke_width=2), T_(s, 20, color=c))
                         for s, c in steps])
        for bx in boxes:
            bx[1].move_to(bx[0])
        boxes.arrange(RIGHT, buff=0.35).shift(UP * 0.6)
        arrows = VGroup(*[Arrow(boxes[i].get_right(), boxes[i + 1].get_left(), buff=0.05, color=GREY, stroke_width=3,
                                max_tip_length_to_length_ratio=0.35) for i in range(4)])
        result = T_("« Vibe Ace », 20,3 s" if LANG == "fr" else "“Vibe Ace”, 20.3 s", 26, color=PINK).next_to(boxes, DOWN, buff=0.9).align_to(boxes[4], RIGHT)
        self.say(t("Pour reconnaître un extrait, on lui fait suivre exactement le même chemin que les morceaux de la bibliothèque.",
                   "To recognise a snippet, we send it down exactly the same path as the library tracks."),
                 LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.25), LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.25),
                 run_time=2.5)
        self.say(t("On calcule ses empreintes, on les cherche dans l'annuaire, puis un vote désigne le morceau et l'instant où l'extrait commence.",
                   "We compute its fingerprints, look them up in the phone book, and a vote names the track and the moment the snippet starts."),
                 FadeIn(result, shift=UP * 0.2), Indicate(boxes[4], color=PINK), run_time=1.5)
        self.say(t("Ce vote est l'astuce qui fait tenir toute la méthode. Voyons pourquoi.",
                   "That vote is the trick that holds the whole method together. Let's see why."))
        self.clear_all()

    # 4. Le vote et l'argument de probabilité
    def part4_vote(self):
        self.chapter(t("Partie 3", "Part 3"), t("L'astuce : le vote sur les décalages", "The trick: voting on time offsets"))
        self.heading(t("Le piège des coïncidences", "The coincidence trap"), PINK)
        self.play_excerpt()
        bars = VGroup()
        for k, (nm, n, c) in enumerate([("Vibe Ace", len(D["off_good"]), GOLD), (WRONG, len(D["off_wrong"]), GREY)]):
            r = Rectangle(width=n / 710 * 4.8, height=0.5, fill_color=c, fill_opacity=1, stroke_width=0)
            row = VGroup(T_(nm, 22, color=c), r, T_(t(f"{n} empreintes communes", f"{n} shared fingerprints"), 20, color=c))
            row[0].move_to(LEFT * 4.6 + UP * (1 - k * 1.2))
            r.next_to(LEFT * 2.8 + UP * (1 - k * 1.2), RIGHT, buff=0)
            row[2].next_to(r, RIGHT, buff=0.2)
            bars.add(row)
        self.say(t("On fait écouter 3 secondes de « Vibe Ace ». Beaucoup d'empreintes se retrouvent dans le bon morceau… "
                   "mais aussi, par hasard, dans d'autres.",
                   "We play 3 seconds of “Vibe Ace”. Lots of fingerprints turn up in the right track… "
                   "but some also turn up, by chance, in others."),
                 *[FadeIn(b[0]) for b in bars], *[GrowFromEdge(b[1], LEFT) for b in bars], *[FadeIn(b[2]) for b in bars],
                 run_time=2)
        self.say(t("Avec des millions de titres, il y aura toujours un mauvais morceau avec beaucoup de coïncidences. "
                   "Compter ne suffit pas.",
                   "With millions of tracks, some wrong song will always have plenty of coincidences. "
                   "Counting isn't enough."))
        self.clear_stage()

        # Schéma : le même motif décalé de tau
        self.heading(t("Le décalage", "The time offset"), PINK)
        ex_t = [0.8, 2.1, 3.0, 4.6, 5.4]
        sx = 0.55
        bandE = Rectangle(width=6 * sx, height=0.5, fill_color=WHITE, fill_opacity=0.06, stroke_width=0).move_to([-5.5 + 3 * sx, 1.6, 0])
        bandM = Rectangle(width=20 * sx, height=0.5, fill_color=WHITE, fill_opacity=0.06, stroke_width=0).move_to([-5.5 + 10 * sx, -0.3, 0])
        lE = T_(t("extrait", "snippet"), 22).next_to(bandE, LEFT, buff=0.2)
        lM = T_(t("morceau", "track"), 22).next_to(bandM, LEFT, buff=0.2)
        pE = VGroup(*[Dot([-5.5 + x * sx, 1.6, 0], radius=0.08, color=GOLD) for x in ex_t])
        others = [1.2, 3.3, 6.2, 8.6, 17.8, 19.0]
        pM = VGroup(*[Dot([-5.5 + x * sx, -0.3, 0], radius=0.08, color=GOLD) for x in others])
        pM2 = VGroup(*[Dot([-5.5 + (x + 10) * sx, -0.3, 0], radius=0.09, color=PINK) for x in ex_t])
        self.say(t("Pour chaque empreinte retrouvée, on calcule son décalage : l'instant où elle tombe dans le morceau, "
                   "moins l'instant où elle tombe dans l'extrait.",
                   "For each fingerprint we find, we work out its offset: when it occurs in the track "
                   "minus when it occurs in the snippet."),
                 FadeIn(bandE), FadeIn(bandM), FadeIn(lE), FadeIn(lM), FadeIn(pE), FadeIn(pM), FadeIn(pM2), run_time=1.5)
        arrs = VGroup(*[Arrow(pE[i].get_center(), pM2[i].get_center(), buff=0.1, color=PINK, stroke_width=2.5,
                              max_tip_length_to_length_ratio=0.06) for i in range(5)])
        brace = T_(t("même motif, décalé du même temps", "same pattern, shifted by the same amount"), 20, color=PINK
                   ).next_to(pM2, DOWN, buff=0.35)
        self.say(t("Si l'extrait vient de ce morceau, ses étoiles se retrouvent toutes, dans le même ordre, décalées du même temps.",
                   "If the snippet comes from this track, all its stars reappear in the same order, shifted by the same amount."),
                 LaggedStart(*[Create(a) for a in arrs], lag_ratio=0.2), FadeIn(brace), run_time=2.5)
        fake = VGroup(Arrow(pE[1].get_center(), pM[2].get_center(), buff=0.1, color=GREY, stroke_width=2,
                            max_tip_length_to_length_ratio=0.08),
                      Arrow(pE[3].get_center(), pM[4].get_center(), buff=0.1, color=GREY, stroke_width=2,
                            max_tip_length_to_length_ratio=0.05))
        for f in fake:
            f.set_stroke(opacity=0.8)
        self.say(t("Les coïncidences, elles, tombent n'importe où : leurs décalages n'ont rien à voir entre eux.",
                   "Coincidences, on the other hand, land anywhere: their offsets have nothing in common."),
                 Create(fake), run_time=1.5)
        self.clear_stage()

        # Histogrammes réels
        self.heading(t("Chaque empreinte vote pour son décalage", "Each fingerprint votes for its offset"), PINK)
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
                    g.add(Rectangle(width=width / nb * 0.9, height=max(h, 0.02), stroke_width=0, fill_color=color,
                                    fill_opacity=1).move_to(ax.c2p(i + 0.5, 0), aligned_edge=DOWN))
                return g
            return ax, nm, tr, always_redraw(draw)

        ax1, n1, t1, b1 = panel(D["off_good"], t("Vibe Ace (le bon morceau)", "Vibe Ace (the right track)"), PINK, LEFT * 2.6 + UP * 0.1, 7.0)
        ax2, n2, t2, b2 = panel(D["off_wrong"], WRONG, GREY, RIGHT * 4.6 + UP * 0.1, 3.4)
        self.play(Create(ax1), Create(ax2), FadeIn(n1), FadeIn(n2), run_time=1)
        self.add(b1, b2)
        self.say(t("On range les votes dans un histogramme. Dans le bon morceau, ils s'empilent tous sur la même case.",
                   "We sort the votes into a histogram. In the right track, they all pile up in the same slot."),
                 t1.animate.set_value(1), t2.animate.set_value(1), run_time=7, extra=0.2)
        offg = D["off_good"]
        cnt = np.bincount(offg - offg.min())
        n_peak, t_match = int(cnt.max()), (cnt.argmax() + offg.min()) * SEC
        peak_bin = (cnt.argmax() + offg.min() - LO) // BIN
        star = Dot(ax1.c2p(peak_bin + 0.5, n_peak), radius=0.13, color=PINK)
        msg = T_(t(f"{n_peak} votes au même décalage : {num(t_match)} s", f"{n_peak} votes for the same offset: {num(t_match)} s"),
                 24, color=PINK).next_to(ax1, UP, buff=0.0).shift(RIGHT * 1.8)
        self.play_excerpt()
        self.say(t("Une barre de 174 votes surgit. Et sa position dit même où commence l'extrait : à 20,3 secondes.",
                   "A bar of 174 votes shoots up. Its position even tells us where the snippet starts: at 20.3 seconds."),
                 FadeIn(star, scale=3), Write(msg), run_time=1.5)
        self.clear_stage()

        # L'argument de probabilité
        self.heading(t("Et le hasard, dans tout ça ?", "What about pure chance?"), PINK)
        ncols, nrows = 86, 30                     # 86 x 30 = 2 580 cases, une par décalage possible
        grid = VGroup(*[Square(0.075, stroke_width=0, fill_color=WHITE, fill_opacity=0.10) for _ in range(ncols * nrows)])
        grid.arrange_in_grid(rows=nrows, cols=ncols, buff=0.025).shift(UP * 0.75)
        cap = T_(t("2 580 cases, une par décalage possible (120 s de musique)", "2,580 slots, one per possible offset (120 s of music)"),
                 22, color=GREY).next_to(grid, UP, buff=0.2)
        self.say(t(f"Prenons le meilleur des mauvais morceaux, « {WRONG} ». Il dure 2 minutes, soit environ 2 580 décalages possibles.",
                   f"Take the best of the wrong tracks, “{WRONG}”. It lasts 2 minutes, which gives about 2,580 possible offsets."),
                 FadeIn(grid), FadeIn(cap), run_time=1.5)
        rng2 = np.random.default_rng(3)
        picks = rng2.integers(0, len(grid), 62)               # 62 votes au hasard, avec remise
        counts = np.bincount(picks, minlength=len(grid))
        fill = [grid[i].animate.set_fill(CYAN if counts[i] == 1 else GOLD, opacity=1).scale(1.6) for i in np.nonzero(counts)[0]]
        self.say(t("Ses 62 empreintes communes tombent au hasard : presque toutes les cases restent vides, quelques-unes reçoivent un vote.",
                   "Its 62 shared fingerprints land at random: almost every slot stays empty and a few get a single vote."),
                 LaggedStart(*fill, lag_ratio=0.03), run_time=3)
        calc = VGroup(T_(t("2 votes dans la même case : environ 0,7 case attendue", "2 votes in the same slot: about 0.7 slots expected"), 24),
                      T_(t("3 votes dans la même case : 0,006, presque impossible", "3 votes in the same slot: 0.006, almost impossible"), 24, color=GOLD),
                      T_(t("Le bon morceau : 174 votes dans une seule case", "The right track: 174 votes in a single slot"), 26, color=PINK)
                      ).arrange(DOWN, buff=0.22).next_to(grid, DOWN, buff=0.35)
        self.say(t("Le calcul de probabilité le confirme : on s'attend à 2 votes au plus dans une même case. C'est exactement ce qu'on observe.",
                   "The probability maths agrees: we expect at most 2 votes in any one slot, which is exactly what we see."),
                 FadeIn(calc[0]), FadeIn(calc[1]), run_time=1.5)
        self.say(t("Face à 174 votes alignés, le hasard n'a aucune chance.",
                   "Against 174 aligned votes, chance doesn't stand a chance."), FadeIn(calc[2]), run_time=1)
        self.clear_all()

    # 5. Résultats
    def part5_resultats(self):
        self.chapter(t("Partie 4", "Part 4"), t("Les résultats", "The results"))
        self.heading(t("1 260 extraits tirés au hasard", "1,260 randomly chosen snippets"))
        ds = [0.5, 1, 2, 3]
        ax = Axes(x_range=[0, 4, 1], y_range=[0, 100, 25], x_length=8, y_length=3.6, tips=False,
                  axis_config={"color": GREY}).shift(DOWN * 0.2)
        cols = VGroup()
        for i, d in enumerate(ds):
            v = ACC[d] * 100
            r = Rectangle(width=1.1, height=ax.c2p(0, v)[1] - ax.c2p(0, 0)[1], stroke_width=0,
                          fill_color=GOLD if d == 3 else CYAN, fill_opacity=1).move_to(ax.c2p(i + 0.5, 0), aligned_edge=DOWN)
            cols.add(VGroup(r, T_(pct(ACC[d]), 22, color=GOLD if d == 3 else WHITE).next_to(r, UP, buff=0.1),
                            T_(f"{num(d, 1 if d < 1 else 0)} s", 22, color=GREY).next_to(ax.c2p(i + 0.5, 0), DOWN, buff=0.15)))
        self.say(t("Pour chaque durée d'écoute, on a tiré 210 extraits au hasard dans les 7 morceaux.",
                   "For each listening time, we drew 210 random snippets from the 7 tracks."),
                 Create(ax), FadeIn(VGroup(*[c[2] for c in cols])), run_time=1.5)
        self.say(t(f"Avec une demi-seconde, il se trompe encore parfois. Avec une seconde, il a raison {pct(ACC[1])} du temps.",
                   f"With half a second, it still slips up now and then. With one second, it's right {pct(ACC[1])} of the time."),
                 *[GrowFromEdge(c[0], DOWN) for c in cols], *[FadeIn(c[1]) for c in cols], run_time=2.5)
        self.say(t("Avec 3 secondes, le bon morceau est trouvé à chaque fois : 210 essais sur 210.",
                   "With 3 seconds, it finds the right track every single time: 210 out of 210."),
                 Indicate(cols[3], color=GOLD))
        self.say(t("Et l'instant de départ de l'extrait est retrouvé à 11 millisecondes près.",
                   "And it pins down where the snippet starts to within 11 milliseconds."))
        self.clear_stage()

        self.heading(t("Pourquoi le vote change tout", "Why the vote changes everything"), PINK)
        d = RES["durees"]
        ax = Axes(x_range=[0, 5.5, 1], y_range=[0, 90, 30], x_length=8, y_length=3.6, tips=False,
                  axis_config={"color": GREY}).shift(DOWN * 0.2)
        xl = T_(t("secondes d'écoute", "seconds of listening"), 20, color=GREY).next_to(ax, DOWN, buff=0.15)
        yl = T_(t("avance du bon morceau", "lead of the right track"), 20, color=GREY).next_to(ax, UP, buff=0.1).align_to(ax, LEFT)
        lv = VMobject(stroke_color=PINK, stroke_width=5).set_points_as_corners([ax.c2p(x, y) for x, y in zip(d, RES["contraste"])])
        ln = VMobject(stroke_color=GREY, stroke_width=5).set_points_as_corners([ax.c2p(x, y) for x, y in zip(d, RES["contraste_naif"])])
        tv = T_(t(f"avec le vote : ×{RES['contraste'][-1]:.0f}", f"with the vote: ×{RES['contraste'][-1]:.0f}"), 22, color=PINK).next_to(lv.get_end(), LEFT, buff=0.3)
        tn = T_(t(f"sans le vote : ×{RES['contraste_naif'][-1]:.0f}", f"without it: ×{RES['contraste_naif'][-1]:.0f}"), 22, color=GREY).next_to(ln.get_end(), UP + LEFT * 0.2, buff=0.2)
        self.say(t("Sans le vote, l'avance du bon morceau sur le suivant plafonne vite, autour de 9 fois.",
                   "Without the vote, the right track's lead over the runner-up levels off quickly, at around 9 times."),
                 Create(ax), FadeIn(xl), FadeIn(yl), Create(ln), FadeIn(tn), run_time=2.5)
        self.say(t("Avec le vote, elle grandit à chaque seconde d'écoute : 87 fois après 5 secondes.",
                   "With the vote, it keeps growing with every second of listening: 87 times after 5 seconds."),
                 Create(lv), FadeIn(tv), run_time=2.5)
        self.say(t("C'est cette marge qui permet de chercher parmi des dizaines de millions de titres sans se tromper.",
                   "That margin is what lets you search tens of millions of tracks without getting it wrong."))
        self.clear_all()

    # 6. Conclusion et limites
    def part6_conclusion(self):
        self.chapter(t("Partie 5", "Part 5"), t("Ce qu'il faut retenir", "The takeaway"))
        self.heading(t("Les limites de l'expérience", "Limits of the experiment"))
        items = VGroup(
            T_(t("• Des extraits propres : ni bruit de café, ni micro de téléphone", "• Clean snippets: no café noise, no phone mic"), 25),
            T_(t("• Une petite bibliothèque : 7 morceaux, 8 minutes de musique", "• A tiny library: 7 tracks, 8 minutes of music"), 25),
            T_(t("• Des réglages choisis à la main", "• Settings picked by hand"), 25),
            T_(t("• Ni changement de tempo, ni changement de hauteur", "• No changes in tempo or pitch"), 25),
            T_(t("• Trois morceaux sous licence non commerciale", "• Three tracks under a non-commercial licence"), 25),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.42).shift(UP * 0.4)
        self.say(t("Notre expérience a ses limites. Les extraits sont propres : le vrai Shazam doit aussi résister au bruit d'un café.",
                   "Our experiment has its limits. The snippets are clean, whereas the real Shazam also has to cope with café noise."),
                 FadeIn(items[0], shift=RIGHT * 0.3))
        self.say(t("La bibliothèque est minuscule. Sur une grande base, les taux de réussite seraient plus faibles.",
                   "The library is tiny. On a large catalogue, success rates would be lower."),
                 FadeIn(items[1], shift=RIGHT * 0.3))
        self.say(t("Les réglages ont été choisis à la main, sans optimisation systématique.",
                   "The settings were picked by hand, without any systematic tuning."), FadeIn(items[2], shift=RIGHT * 0.3))
        self.say(t("Si l'on accélère une chanson, les écarts changent ; si on la transpose, les notes changent. "
                   "Une reprise chantée par un autre artiste n'est donc pas reconnue.",
                   "Speed a song up and the gaps change; transpose it and the notes change. "
                   "So a cover sung by another artist won't be recognised."),
                 FadeIn(items[3], shift=RIGHT * 0.3))
        self.say(t("Enfin, trois morceaux sont sous licence non commerciale : parfait pour une démonstration, pas pour un produit.",
                   "Finally, three tracks are under a non-commercial licence: fine for a demo, not for a product."),
                 FadeIn(items[4], shift=RIGHT * 0.3))
        self.clear_all()

        self.heading(t("En résumé", "In a nutshell"))
        lines = VGroup(T_(t("Shazam ne reconnaît pas la mélodie.", "Shazam doesn't recognise the melody."), 32),
                       T_(t("Il reconnaît une constellation de points,", "It recognises a constellation of points,"), 32, color=GOLD),
                       T_(t("et vérifie qu'ils tombent tous au même moment.", "and checks that they all line up in time."), 32, color=PINK)
                       ).arrange(DOWN, buff=0.4).shift(UP * 0.4)
        self.say(t("Voilà toute l'idée de Shazam, en une phrase.", "That's the whole idea behind Shazam, in one sentence."),
                 LaggedStart(*[FadeIn(l, shift=UP * 0.2) for l in lines], lag_ratio=0.5), run_time=3, extra=4)
        self.clear_all()
        credits = VGroup(
            T_(t("Extrait : « Vibe Ace », Kevin MacLeod (CC BY 3.0, Free Music Archive)",
                 "Excerpt: “Vibe Ace” by Kevin MacLeod (CC BY 3.0, Free Music Archive)"), 20, color=GREY),
            T_(t("Musique de fond : nappe d'accords synthétisée pour cette vidéo",
                 "Background music: chord pad synthesised for this video"), 20, color=GREY),
            T_(t("Algorithme : A. Wang (2003), An Industrial-Strength Audio Search Algorithm",
                 "Algorithm: A. Wang (2003), An Industrial-Strength Audio Search Algorithm"), 20, color=GREY),
        ).arrange(DOWN, buff=0.3)
        self.play(FadeIn(credits), run_time=1.5)
        self.wait(4)
        self.play(FadeOut(credits), run_time=1.5)
