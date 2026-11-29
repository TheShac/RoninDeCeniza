"""Genera los efectos de sonido del juego en assets/sounds/ (son propios: salen de fórmulas, sin grabaciones).

    python tools/sonido/generar_sonidos.py

Tienen aire japonés: se arman con los instrumentos de instrumentos.py (koto, shamisen, shakuhachi, taiko, tsuzumi,
claves de madera, campanas y la hoja de la katana) y las melodías usan escalas japonesas. La música de fondo la genera
generar_musica.py. La semilla es fija, así que volver a ejecutarlo produce los mismos archivos."""
import random
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sonido import instrumentos as I                                                 # noqa: E402
from nucleo import settings as S                                                     # noqa: E402

RATE = S.SOUND_RATE


def recipes(rng):
    """nombre -> (muestras, volumen máximo)."""
    hz, mix = I.hz, I.mix

    def arpeggio(instrument, notes, step, length, **kw):
        return mix(*[(i * step, instrument(hz(note), length, rng, **kw)) for i, note in enumerate(notes)])

    def katana(seconds, f0, f1, ring=0.0, ring_f=2350, attack=0.045, decay=24):
        """El corte: silbido del aire y, si `ring` > 0, la vibración de la hoja."""
        air = I.noise(seconds, rng, f0, f1, r=0.82, attack=attack, decay=decay)
        return mix(air, (attack, I.bell(ring_f, seconds, I.BLADE, vol=ring))) if ring else air

    return {
        # Ronin
        "salto": (I.tsuzumi(rng, f=250, seconds=0.2), 0.5),
        "tajo": (katana(0.2, 900, 4200, ring=0.22), 0.7),
        "guardia": (mix(I.bell(1850, 0.14, I.CLANK, vol=0.8), I.noise(0.05, rng, 3200, r=0.7, vol=0.5, decay=70)), 0.5),
        "desvio": (mix(I.bell(2090, 0.55, I.BLADE), I.bell(1397, 0.5, I.RIN, vol=0.55),
                       I.noise(0.05, rng, 4500, r=0.5, vol=0.9, attack=0.001, decay=70)), 0.8),
        "dash": (I.noise(0.22, rng, 350, 1900, r=0.86, attack=0.045, decay=17), 0.6),
        "shuriken": (mix(I.noise(0.15, rng, 2600, 4200, r=0.93, attack=0.015, decay=24),
                         I.bell(2640, 0.12, I.CLANK, vol=0.35)), 0.5),
        "herido": (mix(I.taiko(0.28, rng, f=82, decay=13), I.shamisen(hz("Eb3"), 0.28, rng, vol=0.7, t60=0.35)), 0.7),
        "muerte": (mix(I.shakuhachi(hz("A4"), 0.34, rng, vol=0.8, breath=0.35),
                       (0.30, I.shakuhachi(hz("Eb4"), 0.62, rng, vol=0.8, breath=0.4, f_end=hz("D4") * 0.94)),
                       (0.30, I.taiko(0.7, rng, f=55, decay=5))), 0.75),
        # golpes y enemigos
        "golpe": (mix(I.drum(125, 0.16, rng, decay=24, slap=0.9, slap_f=1300),
                      I.noise(0.06, rng, 600, 300, r=0.6, vol=0.6, attack=0.001, decay=50)), 0.75),
        "bloqueo": (mix(I.bell(780, 0.2, I.CLANK), I.wood(520, 0.1, rng, vol=0.5)), 0.6),
        "flecha": (mix(I.string(hz("A2"), 0.12, rng, vol=0.8, t60=0.18, bright=0.9),
                       (0.015, I.noise(0.16, rng, 1500, 3200, r=0.9, vol=0.8, attack=0.03, decay=20))), 0.5),
        "inflar": (mix(I.tone(0.7, 110, 430, vol=0.6, attack=0.35, decay=1.5, vibrato=0.07, vibrato_hz=14),
                       *[(t, I.shime(rng, vol=0.25 + 0.5 * t, f=180 + 260 * t, seconds=0.09))
                         for t in (0.0, 0.17, 0.31, 0.43, 0.52, 0.59, 0.65)]), 0.5),
        "explosion": (mix(I.taiko(0.85, rng, f=46, decay=4.5), I.noise(0.8, rng, 500, 70, r=0.75, vol=0.9, decay=5.5),
                          I.noise(0.1, rng, 2500, r=0.4, vol=0.6, attack=0.001, decay=40)), 0.95),
        # jefes
        "tajo_jefe": (mix(katana(0.34, 320, 1700, attack=0.07, decay=13),
                          (0.07, I.bell(620, 0.32, I.BLADE, vol=0.3))), 0.75),
        "embestida": (mix(I.noise(0.55, rng, 180, 800, r=0.9, attack=0.2, decay=7),
                          *[(i * 0.075, I.taiko(0.14, rng, vol=0.2 + 0.07 * i, f=75, decay=22)) for i in range(6)]), 0.65),
        "onda": (mix(I.bell(215, 0.55, I.BONSHO, vol=0.7), I.noise(0.45, rng, 500, 2200, r=0.9, vol=0.8, attack=0.06,
                                                                      decay=8)), 0.65),
        "garrote": (I.noise(0.36, rng, 110, 620, r=0.9, attack=0.13, decay=12), 0.7),
        "lanzar": (mix(I.tsuzumi(rng, f=135, seconds=0.2), I.noise(0.22, rng, 400, 1400, r=0.88, vol=0.7, attack=0.05,
                                                                   decay=16)), 0.6),
        "golpe_suelo": (mix(I.taiko(0.55, rng, f=44, decay=7), I.noise(0.3, rng, 220, 80, r=0.7, vol=0.7, decay=12)), 0.9),
        "aturdido": (mix(*[(t, I.bell(f, 0.4, I.RIN, vol=v)) for t, f, v in
                           ((0.0, 2093, 0.8), (0.11, 1760, 0.65), (0.22, 2349, 0.5), (0.33, 1568, 0.4))]), 0.5),
        "rugido": (mix(I.tone(0.95, 96, 68, attack=0.08, decay=2.4, vibrato=0.10, vibrato_hz=27),
                       I.tone(0.95, 143, 99, vol=0.7, attack=0.12, decay=2.8, vibrato=0.08, vibrato_hz=21),
                       I.noise(0.9, rng, 420, 260, r=0.93, vol=0.8, attack=0.1, decay=3.2),
                       I.bell(88, 0.95, I.BONSHO, vol=0.45)), 0.85),
        "jefe_cae": (mix(I.bell(98, 1.8, I.BONSHO), I.taiko(0.9, rng, f=50, decay=4),
                         (0.45, I.taiko(0.7, rng, vol=0.8, f=44, decay=5)),
                         I.noise(0.8, rng, 400, 60, r=0.7, vol=0.4, decay=4)), 0.85),
        # menús y resultado (escalas japonesas)
        "menu_mover": (I.wood(1150, 0.07, rng, decay=70), 0.4),
        "menu_aceptar": (arpeggio(I.koto, ("D5", "A5"), 0.06, 0.3, t60=0.5), 0.55),
        "victoria": (mix(arpeggio(I.koto, ("D4", "E4", "G4", "A4", "B4", "D5"), 0.11, 0.9, t60=1.3),
                         (0.66, I.koto(hz("D5"), 1.1, rng, t60=1.6)), (0.66, I.koto(hz("A4"), 1.1, rng, vol=0.7, t60=1.6)),
                         (0.66, I.taiko(0.7, rng, vol=0.9)), (0.66, I.bell(1175, 1.1, I.RIN, vol=0.35))), 0.75),
        "derrota": (mix(I.shakuhachi(hz("Bb4"), 0.4, rng), (0.36, I.shakuhachi(hz("A4"), 0.36, rng)),
                        (0.68, I.shakuhachi(hz("Eb4"), 0.34, rng)),
                        (0.98, I.shakuhachi(hz("D4"), 0.8, rng, release=0.4)),
                        (0.98, I.taiko(0.75, rng, vol=0.8, f=52, decay=4.5))), 0.7),
        # objetos y técnicas
        "recoger": (mix(arpeggio(I.koto, ("A5", "D6"), 0.07, 0.28, t60=0.4), I.bell(2349, 0.3, I.RIN, vol=0.3)), 0.55),
        "aprender": (mix(arpeggio(I.koto, ("D4", "Eb4", "G4", "A4", "Bb4", "D5", "Eb5", "G5"), 0.055, 0.8, t60=1.2),
                         (0.45, I.bell(1568, 1.1, I.RIN, vol=0.55))), 0.65),
        "vacio": (I.wood(300, 0.08, rng, decay=60), 0.45),
        "contra": (mix(I.bell(1760, 0.4, I.RIN), (0.05, I.bell(2637, 0.35, I.RIN, vol=0.6))), 0.55),
        "tajo_contra": (mix(katana(0.3, 800, 5000, ring=0.55, ring_f=1900, attack=0.03, decay=14),
                            I.shamisen(hz("D4"), 0.3, rng, vol=0.5, t60=0.45),
                            (0.03, I.shamisen(hz("A4"), 0.3, rng, vol=0.45, t60=0.45))), 0.8),
        "picada": (mix(I.noise(0.38, rng, 2600, 450, r=0.9, attack=0.1, decay=8),
                       I.shakuhachi(hz("D6"), 0.36, rng, vol=0.45, bend=0.0, vibrato=0.0, attack=0.03, f_end=hz("A4"))),
                   0.65),
    }


def write_wav(path, samples, peak):
    """WAV mono de 16 bits, escalado para que la muestra más alta valga `peak` (0..1)."""
    top = max(abs(v) for v in samples) or 1.0
    data = struct.pack(f"<{len(samples)}h", *[int(v / top * peak * 32767) for v in samples])
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data)


def main(folder=S.SOUNDS_DIR):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sounds = recipes(random.Random(1599))
    for name, (samples, peak) in sounds.items():
        write_wav(folder / f"{name}.wav", samples, peak)
    print(f"{len(sounds)} sonidos en {folder}")
    return sorted(sounds)


if __name__ == "__main__":
    main()
