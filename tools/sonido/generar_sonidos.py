"""Genera los efectos de sonido del juego en assets/sounds/ (son propios: salen de estas fórmulas).

    python tools/sonido/generar_sonidos.py

Solo usa la biblioteca estándar. Cada sonido se arma sumando ondas:
  tono   onda de frecuencia variable f(t); la fase es la integral de la frecuencia: fase += f(t) / frecuencia_muestreo
  ruido  números al azar pasados por un filtro paso bajo:  y = y + k * (x - y)   (k chico = sonido más grave)
y a cada una se le da una envolvente (cuánto suena en cada instante): sube en `ataque` y luego cae exponencialmente.
La semilla es fija, así que volver a ejecutarlo produce los mismos archivos."""
import math
import random
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from nucleo import settings as S                                                     # noqa: E402

RATE = S.SOUND_RATE


def envelope(i, n, attack, decay):
    """0..1: sube linealmente durante `attack` s, cae como e^(-decay * t) y termina en cero (sin chasquido)."""
    t = i / RATE
    rise = min(1.0, t / attack) if attack > 0 else 1.0
    tail = min(1.0, (n - i) / (0.008 * RATE))
    return rise * math.exp(-decay * max(0.0, t - attack)) * tail


def shape(kind, phase):
    x = phase % 1.0
    if kind == "seno":
        return math.sin(2 * math.pi * x)
    if kind == "cuadrada":
        return 0.6 if x < 0.5 else -0.6
    if kind == "triangulo":
        return 4 * abs(x - 0.5) - 1
    return 2 * x - 1                                                      # sierra


def tone(seconds, f0, f1=None, kind="seno", vol=1.0, attack=0.004, decay=8.0, vibrato=0.0, vibrato_hz=20.0):
    """Tono que se desliza de f0 a f1 Hz (cambio exponencial, como lo percibe el oído)."""
    n, phase, out = int(seconds * RATE), 0.0, []
    f1 = f1 or f0
    for i in range(n):
        f = f0 * (f1 / f0) ** (i / n) * (1 + vibrato * math.sin(2 * math.pi * vibrato_hz * i / RATE))
        phase += f / RATE
        out.append(vol * envelope(i, n, attack, decay) * shape(kind, phase))
    return out


def noise(seconds, rng, low0=0.5, low1=None, vol=1.0, attack=0.004, decay=10.0, high=0.0):
    """Ruido con filtro paso bajo de coeficiente low0 -> low1; `high` > 0 le quita además los graves."""
    n, y, slow, out = int(seconds * RATE), 0.0, 0.0, []
    low1 = low0 if low1 is None else low1
    for i in range(n):
        k = low0 + (low1 - low0) * i / n
        y += k * (rng.uniform(-1, 1) - y)
        slow += high * (y - slow)
        out.append(vol * envelope(i, n, attack, decay) * (y - slow))
    return out


def mix(*layers):
    """Suma capas; cada una es una lista o (retraso en s, lista)."""
    parts = [(0, l) if isinstance(l, list) else (int(l[0] * RATE), l[1]) for l in layers]
    out = [0.0] * max(start + len(data) for start, data in parts)
    for start, data in parts:
        for i, v in enumerate(data):
            out[start + i] += v
    return out


def recipes(rng):
    """nombre -> (muestras, volumen máximo)."""
    notes = lambda seq, step, **kw: mix(*[(i * step, tone(kw.get("length", 0.3), f, kind=kw.get("kind", "triangulo"),
                                                          decay=kw.get("decay", 9.0))) for i, f in enumerate(seq)])
    return {
        # Ronin
        "salto": (tone(0.13, 260, 520, "triangulo", decay=14), 0.5),
        "tajo": (noise(0.17, rng, 0.25, 0.85, attack=0.04, decay=22, high=0.25), 0.7),
        "guardia": (mix(noise(0.08, rng, 0.7, vol=0.5, decay=35, high=0.4), tone(0.12, 900, 700, decay=28, vol=0.4)), 0.5),
        "desvio": (mix(tone(0.45, 1760, kind="seno", decay=9), tone(0.45, 2637, vol=0.6, decay=11),
                       tone(0.3, 3951, vol=0.35, decay=18), noise(0.05, rng, 0.9, vol=0.8, decay=60, high=0.5)), 0.8),
        "dash": (noise(0.2, rng, 0.08, 0.45, attack=0.03, decay=14), 0.6),
        "shuriken": (mix(noise(0.12, rng, 0.8, vol=0.7, decay=28, high=0.5), tone(0.1, 1500, 900, "triangulo", 0.3, decay=30)), 0.5),
        "herido": (mix(tone(0.22, 300, 90, "cuadrada", decay=12), noise(0.1, rng, 0.3, decay=30, vol=0.8)), 0.7),
        "muerte": (mix(tone(0.8, 220, 55, "sierra", decay=4, vibrato=0.04, vibrato_hz=9),
                       noise(0.5, rng, 0.12, 0.03, vol=0.7, decay=6)), 0.7),
        # golpes y enemigos
        "golpe": (mix(tone(0.12, 190, 70, "seno", decay=26), noise(0.07, rng, 0.45, vol=0.9, decay=45)), 0.75),
        "bloqueo": (mix(tone(0.18, 620, 590, "cuadrada", 0.5, decay=22), tone(0.18, 933, vol=0.4, decay=26),
                        noise(0.04, rng, 0.9, vol=0.7, decay=70, high=0.5)), 0.6),
        "flecha": (mix(tone(0.07, 190, 130, "triangulo", decay=30), (0.02, noise(0.12, rng, 0.6, 0.9, 0.5, 0.02, 24, 0.5))), 0.5),
        "inflar": (tone(0.7, 110, 440, "sierra", attack=0.35, decay=1.5, vibrato=0.07, vibrato_hz=14), 0.45),
        "explosion": (mix(noise(0.8, rng, 0.5, 0.02, decay=5.5), tone(0.6, 110, 35, decay=6),
                          noise(0.1, rng, 0.9, vol=0.7, decay=40)), 0.95),
        # jefes
        "tajo_jefe": (mix(noise(0.28, rng, 0.12, 0.6, attack=0.06, decay=13, high=0.1), tone(0.25, 210, 110, "triangulo", 0.3, decay=12)), 0.75),
        "embestida": (noise(0.5, rng, 0.05, 0.3, attack=0.18, decay=7), 0.65),
        "onda": (mix(tone(0.45, 480, 150, "sierra", 0.5, decay=6, vibrato=0.06, vibrato_hz=18),
                     noise(0.4, rng, 0.2, 0.5, vol=0.6, attack=0.05, decay=8, high=0.1)), 0.65),
        "garrote": (noise(0.34, rng, 0.04, 0.35, attack=0.12, decay=12), 0.7),
        "lanzar": (mix(tone(0.18, 150, 320, "triangulo", 0.5, decay=14), noise(0.2, rng, 0.2, 0.5, attack=0.05, decay=16)), 0.6),
        "golpe_suelo": (mix(tone(0.4, 95, 38, decay=9), noise(0.3, rng, 0.14, 0.03, vol=1.2, decay=12)), 0.9),
        "aturdido": (mix(tone(0.5, 700, 500, "triangulo", 0.6, decay=5, vibrato=0.12, vibrato_hz=11),
                         (0.12, tone(0.35, 950, 720, vol=0.35, decay=7, vibrato=0.12, vibrato_hz=13))), 0.5),
        "rugido": (mix(tone(0.9, 95, 70, "sierra", attack=0.08, decay=2.6, vibrato=0.09, vibrato_hz=27),
                       tone(0.9, 142, 100, "cuadrada", 0.45, attack=0.12, decay=3, vibrato=0.07, vibrato_hz=21),
                       noise(0.8, rng, 0.1, vol=0.8, attack=0.1, decay=3.5)), 0.85),
        "jefe_cae": (mix(tone(1.1, 180, 40, "sierra", 0.7, decay=3), noise(0.9, rng, 0.2, 0.02, decay=4),
                         (0.45, tone(0.4, 80, 40, decay=10))), 0.85),
        # menús y resultado (escala pentatónica)
        "menu_mover": (tone(0.05, 660, kind="triangulo", decay=40), 0.4),
        "menu_aceptar": (mix(tone(0.09, 587, kind="triangulo", decay=22), (0.05, tone(0.14, 880, kind="triangulo", decay=20))), 0.5),
        "victoria": (notes((440, 523, 587, 784, 880), 0.13, length=0.45, decay=7), 0.65),
        "derrota": (notes((392, 330, 294, 220), 0.22, length=0.55, decay=5), 0.6),
        # objetos y técnicas (se agregan al final para no cambiar los sonidos anteriores)
        "recoger": (notes((784, 1175), 0.07, length=0.18, decay=16), 0.5),
        "aprender": (notes((523, 659, 784, 1047, 1319), 0.09, length=0.5, decay=6, kind="seno"), 0.6),
        "vacio": (mix(tone(0.07, 240, 180, "cuadrada", 0.5, decay=30), noise(0.03, rng, 0.8, vol=0.5, decay=80)), 0.4),
        "contra": (mix(tone(0.35, 1319, 1760, "seno", decay=8), (0.04, tone(0.3, 2637, vol=0.5, decay=11))), 0.55),
        "tajo_contra": (mix(noise(0.25, rng, 0.2, 0.9, attack=0.03, decay=14, high=0.2),
                            tone(0.3, 880, 440, "sierra", 0.35, decay=12), (0.05, tone(0.3, 1760, vol=0.3, decay=12))), 0.8),
        "picada": (mix(noise(0.35, rng, 0.1, 0.7, attack=0.1, decay=8, high=0.15),
                       tone(0.35, 900, 220, "triangulo", 0.35, decay=7)), 0.65),
    }


def write_wav(path, samples, peak):
    """WAV mono de 16 bits, escalado para que la muestra más alta valga `peak` (0..1)."""
    top = max(abs(v) for v in samples) or 1.0
    data = b"".join(struct.pack("<h", int(v / top * peak * 32767)) for v in samples)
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
