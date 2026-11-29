"""Compone y genera la música de fondo en assets/music/ (propia: notas escritas aquí e instrumentos sintetizados).

    python tools/sonido/generar_musica.py            # las cuatro pistas
    python tools/sonido/generar_musica.py jefe       # solo una

Cada pista es un bucle: lo que sobra de una nota al final se suma al principio (y el eco también da la vuelta), así que
al repetirse no se nota el corte.

Escalas pentatónicas japonesas:  in (miyako-bushi) D Eb G A Bb  ·  hirajoshi A B C E F

  menu    shakuhachi sobre koto lento y la campana del templo
  aldea   nivel 1: koto en corcheas, taiko pausado y frases de flauta
  nieve   nivel 2: viento, koto agudo y campanillas
  jefe    conjunto de taiko y riff de shamisen, rápido"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sonido import instrumentos as I                                                 # noqa: E402
from sonido.generar_sonidos import write_wav                                         # noqa: E402
from nucleo import settings as S                                                     # noqa: E402

RATE = S.SOUND_RATE


class Loop:
    """Pista circular medida en pulsos (beats)."""

    def __init__(self, bpm, bars, rng):
        self.beat = 60.0 / bpm
        self.n = int(round(bars * 4 * self.beat * RATE))
        self.data = [0.0] * self.n
        self.rng = rng
        self.cache = {}

    def put(self, beat, samples, vol=1.0):
        """Suma `samples` empezando en el pulso `beat`; lo que pasa del final vuelve al principio."""
        start = int(round(beat * self.beat * RATE))
        data, n = self.data, self.n
        for i, v in enumerate(samples):
            data[(start + i) % n] += v * vol

    def note(self, beat, instrument, name, beats=1.0, vol=1.0, **kw):
        """Nota `name` de un instrumento. Las notas repetidas se calculan una sola vez."""
        key = (instrument.__name__, name, beats, tuple(sorted(kw.items())))
        if key not in self.cache:
            self.cache[key] = instrument(I.hz(name), beats * self.beat, self.rng, **kw)
        self.put(beat, self.cache[key], vol)

    def hit(self, beat, samples, vol=1.0):
        self.put(beat, samples, vol)

    def melody(self, beat, instrument, phrase, vol=1.0, **kw):
        """`phrase`: pares (nota o None si es silencio, duración en pulsos) uno tras otro."""
        for name, beats in phrase:
            if name:
                self.note(beat, instrument, name, beats, vol, **kw)
            beat += beats

    def echo(self, taps=((0.137, 0.30), (0.211, 0.22), (0.347, 0.16)), passes=2):
        """Eco de una sala: y[i] = x[i] + suma(g * y[i - retardo]), con los índices dando la vuelta al bucle."""
        n, dry = self.n, self.data
        delays = [(int(t * RATE), g) for t, g in taps]
        wet = dry[:]
        for _ in range(passes):
            for i in range(n):
                v = dry[i]
                for d, g in delays:
                    v += g * wet[i - d]                     # i - d negativo: índice desde el final (circular)
                wet[i] = v
        self.data = wet


def wind(loop, vol, low=260.0, high=620.0, gusts=3):
    """Viento: ruido con una resonancia cuyo centro y fuerza oscilan un número entero de veces por bucle."""
    n, rng = loop.n, loop.rng
    extra = RATE                                            # 1 s de más que se funde con el comienzo
    y1 = y2 = 0.0
    r = 0.965
    out = [0.0] * (n + extra)
    for i in range(n + extra):
        phase = (i % n) / n
        swell = 0.5 + 0.5 * math.sin(2 * math.pi * gusts * phase)
        center = low + (high - low) * (0.5 + 0.5 * math.sin(2 * math.pi * (gusts - 1) * phase + 1.3))
        w = 2 * math.pi * center / RATE
        y1, y2 = (1 - r) * rng.uniform(-1, 1) + 2 * r * math.cos(w) * y1 - r * r * y2, y1
        out[i] = y1 * (0.35 + 0.65 * swell * swell)
    for i in range(extra):                                  # fundido cruzado: sin salto al repetir
        k = i / extra
        out[i] = out[i] * k + out[n + i] * (1 - k)
    loop.put(0, I.level(out[:n], 1.0), vol)


# ------------------------------------------------------------------ pistas
def menu(rng):
    song = Loop(60, 8, rng)
    arpeggios = (("D3", "A3", "D4", "Eb4"), ("D3", "A3", "D4", "A3"), ("G3", "D4", "G4", "Bb4"),
                 ("Eb3", "Bb3", "D4", "Bb3"), ("D3", "A3", "Eb4", "A4"), ("G3", "D4", "A4", "G4"),
                 ("Eb3", "Bb3", "Eb4", "G4"), ("D3", "A3", "D4", None))
    for bar, notes in enumerate(arpeggios):
        for beat, name in enumerate(notes):
            if name:
                song.note(bar * 4 + beat, I.koto, name, 3.0, 0.40 if beat == 0 else 0.28, t60=2.6)
    song.melody(0, I.shakuhachi, (("A4", 3), ("Bb4", 1), ("A4", 4), ("G4", 2), ("Eb4", 2), ("D4", 3.5), (None, 0.5),
                                  ("D5", 3), ("Bb4", 1), ("A4", 2), ("G4", 2), ("Eb4", 1), ("G4", 1), ("A4", 2),
                                  ("D4", 3), (None, 1)), 0.42)
    temple = I.bell(98, 6.0, I.BONSHO)
    for beat in (0, 16):
        song.hit(beat, temple, 0.30)
    song.echo()
    return song, 0.56


def aldea(rng):
    song = Loop(88, 12, rng)
    bars = {"A": ("D3", "A3", "D4", "A3", "Eb4", "A3", "D4", "A3"), "B": ("G3", "D4", "G4", "D4", "A4", "D4", "G4", "D4"),
            "C": ("Eb3", "Bb3", "Eb4", "Bb3", "G4", "Bb3", "Eb4", "Bb3"),
            "D": ("A2", "Eb3", "A3", "Bb3", "D4", "Bb3", "A3", "Eb3")}
    for bar, letter in enumerate("AABACCDABCDA"):
        for i, name in enumerate(bars[letter]):
            song.note(bar * 4 + i * 0.5, I.koto, name, 1.5, 0.34 if i in (0, 4) else 0.22, t60=1.1)
    low, soft, tick = I.taiko(0.6, rng), I.taiko(0.45, rng, f=96, decay=9), I.shime(rng)
    clap = I.wood(1050, 0.09, rng)
    for bar in range(12):
        b = bar * 4
        song.hit(b, low, 0.48)
        song.hit(b + 2.5, soft, 0.28)
        for t in (1.0, 3.0):
            song.hit(b + t, tick, 0.09)
        if bar % 4 == 3:
            for t, v in ((3.5, 0.14), (3.75, 0.20)):
                song.hit(b + t, clap, v)
    song.melody(16, I.shakuhachi, (("D5", 2), ("Eb5", 0.5), ("D5", 0.5), ("Bb4", 1), ("A4", 3), (None, 1),
                                   ("G4", 1), ("A4", 1), ("Bb4", 2), ("A4", 3), (None, 1)), 0.30)
    song.melody(32, I.shakuhachi, (("G4", 1.5), ("Bb4", 0.5), ("D5", 2), ("Eb5", 3), (None, 1),
                                   ("D5", 1), ("Bb4", 1), ("A4", 1), ("Eb4", 1), ("D4", 3), (None, 1)), 0.30)
    song.echo()
    return song, 0.70


def nieve(rng):
    song = Loop(66, 8, rng)
    wind(song, 0.20)
    koto = (("A3", 0), ("E4", 1), ("A4", 2), ("B4", 3.5), ("C5", 4), ("B4", 6),
            ("F3", 8), ("C4", 9), ("F4", 10), ("A4", 11), ("E4", 12), ("B3", 14),
            ("A3", 16), ("E4", 16.5), ("C5", 18), ("B4", 19), ("E5", 20), ("C5", 21.5), ("B4", 22),
            ("F3", 24), ("C4", 25), ("E4", 26), ("A3", 28), ("B3", 29), ("A3", 30))
    for name, beat in koto:
        song.note(beat, I.koto, name, 2.5, 0.34, t60=2.4)
    for name, beat, vol in (("E6", 3, 0.10), ("B5", 7.5, 0.07), ("C6", 13, 0.09), ("A5", 23, 0.08), ("E6", 27.5, 0.07)):
        song.hit(beat, I.bell(I.hz(name), 2.2, I.RIN), vol)
    song.melody(8, I.shakuhachi, (("E5", 3), ("F5", 0.5), ("E5", 0.5), ("C5", 2), ("B4", 2)), 0.27, breath=0.34)
    song.melody(20, I.shakuhachi, ((None, 2), ("A4", 1), ("B4", 1), ("C5", 2), ("B4", 1), ("A4", 3)), 0.27, breath=0.34)
    deep = I.taiko(1.2, rng, f=52, decay=3.5)
    for beat in (0, 16):
        song.hit(beat, deep, 0.30)
    song.echo(((0.173, 0.34), (0.293, 0.26), (0.457, 0.20)))
    return song, 0.70


def jefe(rng):
    song = Loop(132, 16, rng)
    big, mid = I.taiko(0.55, rng), I.taiko(0.35, rng, f=102, decay=11)
    high, rim = I.shime(rng), I.wood(900, 0.06, rng)
    for bar in range(16):
        b = bar * 4
        for t, drum, vol in ((0, big, 0.55), (0.75, mid, 0.22), (1.5, big, 0.40), (2, mid, 0.30), (3, big, 0.34),
                             (3.5, mid, 0.26)):
            song.hit(b + t, drum, vol)
        for step in range(16):                              # semicorcheas del shime, acentuadas cada cuatro
            song.hit(b + step * 0.25, high, 0.11 if step % 4 == 2 else 0.04)
        if bar % 4 == 3:                                    # redoble que anuncia la vuelta
            for step in range(8):
                song.hit(b + 2 + step * 0.25, mid, 0.12 + 0.035 * step)
        if bar >= 8:
            song.hit(b + 1, rim, 0.14)
            song.hit(b + 3, rim, 0.14)
    low = ("D3", "D3", "Eb3", "D3", "G3", "D3", "A3", "Bb3")
    turn = ("A3", "A3", "Bb3", "A3", "G3", "Eb3", "D3", None)
    up = ("G3", "G3", "A3", "G3", "Bb3", "G3", "D4", "Eb4")
    for bar, riff in enumerate((low, low, low, turn, up, up, low, turn) * 2):
        for i, name in enumerate(riff):
            if name:
                song.note(bar * 4 + i * 0.5, I.shamisen, name, 0.75, 0.38 if i % 2 == 0 else 0.27, t60=0.45)
    song.melody(16, I.shakuhachi, (("D5", 3), ("Eb5", 1), ("D5", 2), ("A4", 2), ("Bb4", 3), ("A4", 1), ("G4", 2),
                                   (None, 2)), 0.30, breath=0.45, attack=0.04)
    song.melody(40, I.shakuhachi, (("G5", 2), ("Eb5", 2), ("D5", 4), ("A4", 1), ("Bb4", 1), ("D5", 2), ("Eb5", 3),
                                   ("D5", 1), (None, 4), ("A5", 2), ("G5", 1), ("Eb5", 1)), 0.30, breath=0.45,
                attack=0.04)
    gong = I.bell(73, 3.5, I.BONSHO)
    for beat in (0, 32):
        song.hit(beat, gong, 0.35)
    song.echo(((0.113, 0.22), (0.181, 0.14)))
    return song, 0.80


TRACKS = {"menu": menu, "aldea": aldea, "nieve": nieve, "jefe": jefe}


def main(folder=S.MUSIC_DIR, names=None):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    names = list(names or TRACKS)
    for name in names:
        song, peak = TRACKS[name](random.Random(f"ronin-{name}"))
        write_wav(folder / f"{name}.wav", song.data, peak)
        print(f"{name}: {song.n / RATE:.1f} s")
    return names


if __name__ == "__main__":
    wrong = [a for a in sys.argv[1:] if a not in TRACKS]
    if wrong:
        sys.exit(f"Pistas disponibles: {', '.join(TRACKS)}")
    main(names=sys.argv[1:] or None)
