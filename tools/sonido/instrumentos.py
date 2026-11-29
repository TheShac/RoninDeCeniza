"""Instrumentos japoneses sintetizados con fórmulas (solo biblioteca estándar). Cada función devuelve una lista de
muestras con su pico en `vol`.

  koto, shamisen   cuerda pulsada: algoritmo de Karplus-Strong (una onda que da vueltas por una línea de retardo)
  shakuhachi       flauta de bambú: armónicos + soplido (ruido con resonancia) + vibrato
  taiko, tsuzumi   tambores: modos de vibración de una membrana circular, que no son múltiplos enteros
  campana          parciales amortiguados no armónicos (rin, campana de templo, gong)
  madera           claves hyoshigi: golpe corto con dos resonancias
  soplo            ruido con una resonancia que se desliza (tajos, viento, carreras)"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from nucleo import settings as S                                                     # noqa: E402

RATE = S.SOUND_RATE
TAU = 2 * math.pi
SEMITONES = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}

# modos de una membrana circular respecto al fundamental (ceros de las funciones de Bessel)
MEMBRANE = (1.0, 1.593, 2.136, 2.296)


def hz(note):
    """"A4" -> 440 Hz. Temperamento igual: cada semitono multiplica la frecuencia por 2^(1/12)."""
    name, octave = note[:-1], int(note[-1])
    step = SEMITONES[name[0]] + {"": 0, "b": -1, "#": 1}[name[1:]]
    return 440.0 * 2 ** ((step + 12 * (octave - 4)) / 12)


def level(samples, vol=1.0):
    """Escala para que la muestra más alta valga `vol`."""
    top = max((abs(v) for v in samples), default=0.0) or 1.0
    return [v * vol / top for v in samples]


def fade(samples, seconds=0.008):
    """Lleva el final a cero para que no haya chasquido."""
    n = min(len(samples), int(seconds * RATE))
    for i in range(n):
        samples[-1 - i] *= i / n
    return samples


def mix(*layers):
    """Suma capas; cada una es una lista o (retraso en s, lista)."""
    parts = [(0, l) if isinstance(l, list) else (int(l[0] * RATE), l[1]) for l in layers]
    out = [0.0] * max(start + len(data) for start, data in parts)
    for start, data in parts:
        for i, v in enumerate(data):
            out[start + i] += v
    return out


# ---------------------------------------------------------------- cuerdas
def string(f, seconds, rng, vol=1.0, t60=1.5, bright=0.6, damp=0.35, pick=0.13):
    """Cuerda pulsada (Karplus-Strong).

    La cuerda es una línea de retardo de un período: lo que entra vuelve a salir RATE / f muestras después, pasado por
    un promedio de dos muestras vecinas (pierde primero los agudos, como una cuerda real) y por una pérdida g:
        y[n] = x[n] + g * ((1 - s) * y(n - d) + s * y(n - d - 1))        d + s = RATE / f
    `t60`: s que tarda en caer 60 dB  ->  g = 10^(-3 / (f * t60)).  `bright`: cuánto ruido agudo tiene la púa x[n].
    `pick`: posición de la púa (0..1 del largo); anula los armónicos que tienen un nodo ahí."""
    n = int(seconds * RATE)
    delay = RATE / f - damp
    d = int(delay)
    frac = delay - d
    g = 10 ** (-3 / (f * t60))
    period = d + 1
    y, burst = 0.0, []
    for _ in range(period):
        y += bright * (rng.uniform(-1, 1) - y)
        burst.append(y)
    mean = sum(burst) / period
    burst = [v - mean for v in burst]
    shift = max(1, int(pick * period))
    excitation = [v - (burst[i - shift] if i >= shift else 0.0) for i, v in enumerate(burst)]
    a, b, c = g * (1 - damp) * (1 - frac), g * ((1 - damp) * frac + damp * (1 - frac)), g * damp * frac
    out = [0.0] * n
    for i in range(n):
        v = excitation[i] if i < period else 0.0
        if i >= d + 2:
            v += a * out[i - d] + b * out[i - d - 1] + c * out[i - d - 2]
        out[i] = v
    for i in range(min(n, 33)):                       # 1,5 ms de entrada: ataque sin chasquido
        out[i] *= i / 33
    return fade(level(out, vol), 0.03)


def koto(f, seconds, rng, vol=1.0, t60=1.8):
    """Arpa horizontal de 13 cuerdas: sonido claro y largo."""
    return string(f, seconds, rng, vol, t60=t60, bright=0.55, damp=0.3, pick=0.12)


def shamisen(f, seconds, rng, vol=1.0, t60=0.7):
    """Laúd de tres cuerdas: ataque seco de la púa (bachi) contra la piel y un zumbido (sawari)."""
    body = string(f, seconds, rng, 1.0, t60=t60, bright=0.95, damp=0.18, pick=0.07)
    buzz = [math.tanh(2.6 * v) for v in body]                       # recorta las crestas: aparecen más armónicos
    slap = noise(0.035, rng, 1800, 900, r=0.80, vol=0.6, attack=0.001, decay=110)
    return level(mix(buzz, slap), vol)


# ---------------------------------------------------------------- viento
def shakuhachi(f, seconds, rng, vol=1.0, bend=-0.06, vibrato=0.014, breath=0.22, attack=0.09, release=0.18, f_end=None):
    """Flauta de bambú. La nota empieza un poco baja y sube (`bend`), el vibrato crece con el tiempo y se oye el aire.
    `f_end` la hace deslizarse hasta otra frecuencia."""
    n = int(seconds * RATE)
    phase, y1, y2 = 0.0, 0.0, 0.0
    r = 0.975
    tones, air = [0.0] * n, [0.0] * n
    for i in range(n):
        t = i / RATE
        base = f if f_end is None else f * (f_end / f) ** (i / n)
        wobble = vibrato * min(1.0, max(0.0, t - 0.25) / 0.6) * math.sin(TAU * 5.2 * t)
        now = base * (1 + bend * math.exp(-t / 0.07) + wobble)
        phase += now / RATE
        env = min(1.0, t / attack) * min(1.0, (seconds - t) / release)
        x = TAU * phase
        tones[i] = env * (math.sin(x) + 0.30 * math.sin(2 * x) + 0.14 * math.sin(3 * x) + 0.05 * math.sin(4 * x))
        noise_in = rng.uniform(-1, 1)
        y1, y2 = (1 - r) * noise_in + 2 * r * math.cos(TAU * now / RATE) * y1 - r * r * y2, y1
        air[i] = max(0.0, env) * (y1 + 0.012 * noise_in * (1 + 2 * math.exp(-t / 0.08)))
    return level(mix(level(tones, 1.0), level(air, breath)), vol)


# ---------------------------------------------------------------- percusión
def drum(f, seconds, rng, vol=1.0, decay=7.0, bend=0.8, bend_time=0.025, slap=0.5, slap_f=900, rise=0.0):
    """Tambor: la membrana vibra en los modos MEMBRANE; los más agudos se apagan antes. El golpe la tensa y la
    frecuencia parte más alta (`bend`) y baja. `rise` > 0 la hace subir al soltar (el "pon" del tsuzumi)."""
    n = int(seconds * RATE)
    amps = (1.0, 0.42, 0.22, 0.14)
    phases = [0.0] * len(MEMBRANE)
    out = [0.0] * n
    for i in range(n):
        t = i / RATE
        now = f * (1 + bend * math.exp(-t / bend_time) + rise * (1 - math.exp(-t / 0.05)))
        v = 0.0
        for k, ratio in enumerate(MEMBRANE):
            phases[k] += now * ratio / RATE
            v += amps[k] * math.exp(-decay * (1 + 1.3 * k) * t) * math.sin(TAU * phases[k])
        out[i] = v * min(1.0, t / 0.002)
    hit = noise(0.05, rng, slap_f, slap_f * 0.5, r=0.55, vol=slap, attack=0.001, decay=75)
    return fade(level(mix(out, hit), vol), 0.02)


def taiko(seconds, rng, vol=1.0, f=68.0, decay=6.0):
    """Tambor grande: grave y profundo."""
    return drum(f, seconds, rng, vol, decay=decay, bend=0.9, slap=0.45, slap_f=700)


def shime(rng, vol=1.0, f=290.0, seconds=0.16):
    """Tambor chico y tenso que marca el pulso."""
    return drum(f, seconds, rng, vol, decay=26, bend=0.25, bend_time=0.012, slap=0.8, slap_f=2600)


def tsuzumi(rng, vol=1.0, f=230.0, seconds=0.28):
    """Tambor de mano del teatro noh: la nota sube al aflojar las cuerdas."""
    return drum(f, seconds, rng, vol, decay=13, bend=0.1, slap=0.4, slap_f=1500, rise=0.35)


def wood(f, seconds, rng, vol=1.0, decay=55.0):
    """Claves de madera (hyoshigi) o bloque: dos resonancias que se apagan enseguida."""
    n = int(seconds * RATE)
    out = [math.exp(-decay * i / RATE) * math.sin(TAU * f * i / RATE)
           + 0.55 * math.exp(-1.7 * decay * i / RATE) * math.sin(TAU * f * 2.71 * i / RATE) for i in range(n)]
    click = noise(0.012, rng, f * 2, f * 2, r=0.5, vol=0.7, attack=0.0005, decay=300)
    return fade(level(mix(out, click), vol))


# ---------------------------------------------------------------- metal
# (múltiplo de f, amplitud, caída por segundo)
RIN = ((1.0, 1.0, 3.2), (1.003, 0.6, 3.2), (2.76, 0.5, 5.0), (5.40, 0.25, 8.0), (8.93, 0.10, 13.0))
BONSHO = ((1.0, 1.0, 0.75), (1.007, 0.8, 0.75), (2.02, 0.55, 1.2), (2.74, 0.45, 1.6), (3.76, 0.25, 2.4),
          (5.12, 0.16, 3.4))
BLADE = ((1.0, 1.0, 11.0), (1.52, 0.7, 14.0), (2.17, 0.45, 18.0), (2.93, 0.25, 24.0))
CLANK = ((1.0, 1.0, 24.0), (1.41, 0.8, 28.0), (2.09, 0.6, 36.0), (3.33, 0.3, 50.0))


def bell(f, seconds, partials=RIN, vol=1.0, attack=0.002):
    """Suma de senos amortiguados: A_k * e^(-d_k t) * sin(2 pi r_k f t). Dos parciales casi iguales (1 y 1,007)
    producen el "pulso" de las campanas: laten a |f1 - f2| veces por segundo."""
    n = int(seconds * RATE)
    out = [0.0] * n
    for ratio, amp, decay in partials:
        w = TAU * f * ratio / RATE
        if f * ratio >= RATE / 2:                                    # por sobre Nyquist no se puede representar
            continue
        k = math.exp(-decay / RATE)
        a = amp
        for i in range(n):
            out[i] += a * math.sin(w * i)
            a *= k
    for i in range(min(n, int(attack * RATE))):
        out[i] *= i / (attack * RATE)
    return fade(level(out, vol), 0.04)


# ---------------------------------------------------------------- aire y golpes
def noise(seconds, rng, f0, f1=None, r=0.9, vol=1.0, attack=0.004, decay=10.0):
    """Ruido pasado por una resonancia de dos polos centrada en una frecuencia que va de f0 a f1:
        y[n] = x[n] + 2 r cos(w) y[n-1] - r^2 y[n-2]       (r cerca de 1 = banda más angosta, más "silbido")"""
    n = int(seconds * RATE)
    f1 = f1 or f0
    y1, y2, out = 0.0, 0.0, [0.0] * n
    for i in range(n):
        w = TAU * f0 * (f1 / f0) ** (i / n) / RATE
        y1, y2 = (1 - r) * rng.uniform(-1, 1) + 2 * r * math.cos(w) * y1 - r * r * y2, y1
        t = i / RATE
        rise = min(1.0, t / attack) if attack > 0 else 1.0
        out[i] = y1 * rise * math.exp(-decay * max(0.0, t - attack))
    return fade(level(out, vol))


def tone(seconds, f0, f1=None, vol=1.0, attack=0.004, decay=8.0, vibrato=0.0, vibrato_hz=20.0):
    """Seno que se desliza de f0 a f1 Hz (cambio exponencial, como lo percibe el oído)."""
    n, phase, out = int(seconds * RATE), 0.0, []
    f1 = f1 or f0
    for i in range(n):
        t = i / RATE
        phase += f0 * (f1 / f0) ** (i / n) * (1 + vibrato * math.sin(TAU * vibrato_hz * t)) / RATE
        rise = min(1.0, t / attack) if attack > 0 else 1.0
        out.append(rise * math.exp(-decay * max(0.0, t - attack)) * math.sin(TAU * phase))
    return fade(level(out, vol))
