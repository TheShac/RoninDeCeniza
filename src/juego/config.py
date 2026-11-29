"""Configuración de la ventana (config.json en la carpeta del proyecto). Funciones puras, fáciles de probar.

El juego se dibuja siempre en un lienzo lógico de WIDTH x HEIGHT (960x544) y se escala a la ventana
manteniendo la proporción (con barras si sobra espacio). Así la jugabilidad es la misma en cualquier tamaño.

config.json (también se cambia desde el menú Configuración, que lo vuelve a guardar):
  {"ancho": "auto", "alto": "auto", "pantalla_completa": false, "parallax": true, "ayuda": true,
   "volumen_musica": 50, "volumen_efectos": 80}
  - ancho / alto: píxeles de la ventana, o "auto" para ocupar la pantalla (menos el espacio de las barras
    de título y de tareas).
  - pantalla_completa: true para abrir a pantalla completa (F11 lo alterna en el juego).
  - parallax: fondo en capas con parallax (F4 lo alterna en el juego).
  - ayuda: mostrar la ayuda de controles en la parte superior de la pantalla.
  - volumen_musica / volumen_efectos: de 0 (silencio) a 100.
"""
import json

from nucleo import settings as S

DEFAULTS = {"ancho": "auto", "alto": "auto", "pantalla_completa": False, "parallax": True, "ayuda": True,
            "volumen_musica": 50, "volumen_efectos": 80}
VOLUME_KEYS = ("volumen_musica", "volumen_efectos")   # porcentajes de 0 a 100
SIZE_PRESETS = (("auto", "auto"), (960, 544), (1280, 720), (1600, 900))   # tamaños que ofrece el menú
MIN_SIZE = (480, 270)          # la ventana nunca baja de esto
AUTO_MARGIN = (0, 90)          # px que "auto" deja libres: barra de título y barra de tareas


def load_config(path):
    """Lee config.json. Si falta o está mal escrito, usa los valores por defecto (y avisa)."""
    cfg = dict(DEFAULTS)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("debe ser un objeto { ... }")
        cfg.update({k: data[k] for k in DEFAULTS if k in data})
    except FileNotFoundError:
        pass
    except (ValueError, OSError) as error:
        print(f"Aviso: no se pudo leer {path} ({error}); se usa la configuración por defecto.")
    for key, default in DEFAULTS.items():
        if isinstance(default, bool) and not isinstance(cfg[key], bool):       # p. ej. "false" entre comillas
            print(f"Aviso: {key!r} debe ser true o false en {path}; se usa el valor por defecto.")
            cfg[key] = default
    for key in VOLUME_KEYS:
        value = cfg[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            print(f"Aviso: {key!r} debe ser un número de 0 a 100 en {path}; se usa el valor por defecto.")
            value = DEFAULTS[key]
        cfg[key] = round(min(100, max(0, value)))
    return cfg


def _dimension(value, auto, minimum):
    if isinstance(value, str) and value.strip().lower() == "auto":
        number = auto
    else:
        try:
            number = int(value)
        except (TypeError, ValueError):
            number = auto
        if number <= 0:
            number = auto
    return max(minimum, number)


def window_size(cfg, desktop):
    """Tamaño de la ventana en px según la configuración y el tamaño del escritorio (ancho, alto)."""
    auto_w, auto_h = desktop[0] - AUTO_MARGIN[0], desktop[1] - AUTO_MARGIN[1]
    return (_dimension(cfg.get("ancho"), auto_w, MIN_SIZE[0]), _dimension(cfg.get("alto"), auto_h, MIN_SIZE[1]))


def fit(window, logical):
    """Escala el lienzo lógico para que quepa en la ventana sin deformarse.

    scale = min(ancho_ventana / ancho_lógico, alto_ventana / alto_lógico)
    Devuelve (scale, (ancho, alto) escalado, (x, y) de la esquina para centrarlo)."""
    scale = min(window[0] / logical[0], window[1] / logical[1])
    size = (max(1, round(logical[0] * scale)), max(1, round(logical[1] * scale)))
    return scale, size, ((window[0] - size[0]) // 2, (window[1] - size[1]) // 2)


def to_logical(pos, scale, offset):
    """Convierte un punto de la ventana (p. ej. el mouse) a coordenadas del lienzo lógico."""
    return ((pos[0] - offset[0]) / scale, (pos[1] - offset[1]) / scale)


def save_config(path, cfg):
    """Guarda la configuración. Devuelve False (y avisa) si no se puede escribir."""
    data = {key: cfg.get(key, default) for key, default in DEFAULTS.items()}
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except OSError as error:
        print(f"Aviso: no se pudo guardar {path} ({error}).")
        return False
    return True


def change_setting(cfg, key, step):
    """Copia de `cfg` con el ajuste `key` cambiado un paso (+1 siguiente, -1 anterior).

    Los de sí/no se alternan; "tamano" recorre SIZE_PRESETS (cambia ancho y alto a la vez); los volúmenes suben o
    bajan de a VOLUME_STEP sin salir de 0..100."""
    new = dict(cfg)
    if key == "tamano":
        current = (new.get("ancho"), new.get("alto"))
        if current in SIZE_PRESETS:
            index = (SIZE_PRESETS.index(current) + step) % len(SIZE_PRESETS)
        else:                                       # un tamaño escrito a mano: se empieza por un extremo
            index = 0 if step > 0 else len(SIZE_PRESETS) - 1
        new["ancho"], new["alto"] = SIZE_PRESETS[index]
    elif key in VOLUME_KEYS:
        value, size = new.get(key, DEFAULTS[key]), S.VOLUME_STEP
        if step > 0:                                 # un valor escrito a mano (p. ej. 35) pasa a 40 o a 30
            new[key] = min(100, (value // size + 1) * size)
        else:
            new[key] = max(0, (-(-value // size) - 1) * size)
    else:
        new[key] = not new.get(key, DEFAULTS[key])
    return new


def setting_label(cfg, key):
    """Texto del valor actual de un ajuste."""
    if key == "tamano":
        w, h = cfg.get("ancho", "auto"), cfg.get("alto", "auto")
        return "Automático" if (w, h) == ("auto", "auto") else f"{w} x {h}"
    if key in VOLUME_KEYS:
        return f"{cfg.get(key, DEFAULTS[key])} %"
    return "Sí" if cfg.get(key, DEFAULTS[key]) else "No"
