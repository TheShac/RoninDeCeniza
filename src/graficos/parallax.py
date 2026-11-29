"""Fondo con parallax: capas que se desplazan más despacio cuanto más lejos están (efecto de perspectiva).

Idea física: al mover la vista, lo cercano cruza el campo visual rápido y lo lejano casi no se mueve.
Cada capa tiene un factor k entre 0 y 1 (0 = fija como el cielo, 1 = se mueve con el mundo):

    desplazamiento en pantalla de la capa = - x_cámara * k          (igual en vertical)

Las capas "en bucle" se repiten en horizontal: se dibuja la imagen en  x0 + n*ancho  con  x0 = (-x_cámara*k) mod ancho,
así nunca se acaba aunque el nivel sea más largo que la imagen.

Una capa "anclada" a un punto del mundo X se desplaza igual (a k veces la velocidad), pero se coloca de modo que su
punto `pivot` quede en el centro de la pantalla justo cuando el centro de la vista está en X:

    x_pantalla(pivot) = ancho_pantalla/2 + (X - x_centro_vista) * k

Zonas: a partir de un punto del nivel unas capas se funden en otras (de la aldea al recinto del templo). El avance
t va de 0 a 1 mientras el centro de la vista recorre la rampa; primero aparece la capa nueva encima de la antigua y
después se desvanece la antigua, para que en ningún momento el fondo quede transparente.
"""
import pygame

from nucleo import settings as S

FONDOS_DIR = S.SPRITES_DIR / "fondos"

# nombre del fondo -> capas de atrás hacia delante: (archivo, factor, y de la BASE de la imagen en pantalla, en bucle)
# (las imágenes salen de tools/gemini/importar_fondos.py; la y de arriba se calcula como base - alto de la imagen)
FONDOS = {
    "aldea": [
        ("cielo",          0.00, 464, False),    # el cielo se sube 80 px para que el sol asome sobre las montañas
        ("montanas_lejos", 0.18, 544, True),
        ("montanas_cerca", 0.34, 544, True),
        ("aldea",          0.58, 494, True),     # las casas "pisan" justo detrás del suelo del juego (y = 480)
        ("arboles",        0.82, 490, True),
    ],
    "nieve": [                                   # nivel 2 (tools/gemini/importar_fondos.py o, mientras, generar_fondo_nieve.py)
        ("cielo",          0.00, 544, False),
        ("montanas_lejos", 0.18, 544, True),
        ("montanas_cerca", 0.34, 544, True),
        ("monasterio",     0.58, 494, True),
        ("pinos",          0.82, 492, True),
    ],
}

# zona -> capas nuevas, de atrás hacia delante: (archivo, factor, y de la base, en bucle, capa a la que reemplaza,
# punto de la imagen que se ancla, como fracción de su ancho; None = sin anclar)
ZONAS = {
    "templo": [
        ("muralla", 0.58, 486, True,  "aldea",   None),
        ("salon",   0.72, 490, False, "aldea",   0.5),     # el salón principal, centrado en su ancla
        ("cedros",  0.82, 492, True,  "arboles", 0.254),   # el claro entre los cedros, sobre la misma ancla
    ],
    "cumbre": [
        ("faro",    0.72, 490, False, "monasterio", 0.5),  # el faro sagrado, al final del nivel 2
        ("pinos",   0.82, 492, True,  "pinos", 0.5),       # los mismos pinos, con un claro anclado delante del faro
    ],
}


def smoothstep(t):
    """0 → 1 suave (sin saltos de velocidad en los extremos)."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def zone_alpha(fade, t):
    """Opacidad (0..255) de una capa según el avance t de la zona. fade: None, "in" (aparece) u "out" (se va)."""
    if fade == "in":
        return round(255 * min(1.0, 2 * t))
    if fade == "out":
        return round(255 * (1.0 - max(0.0, 2 * t - 1)))
    return 255


def layer_offset(camera, factor):
    """Desplazamiento de una capa en pantalla (px) para una posición de cámara dada."""
    return -camera * factor


def tile_positions(offset, width, screen_w):
    """Posiciones x (en pantalla) donde hay que dibujar una imagen de ancho `width` repetida para cubrir `screen_w`."""
    if width <= 0:
        return []
    x = offset % width
    if x > 0:
        x -= width
    out = []
    while x < screen_w:
        out.append(x)
        x += width
    return out


class Layer:
    def __init__(self, image, factor, y=0, loop=True, name=None, fade=None, anchor=None, pivot=0.5):
        self.image, self.factor, self.y, self.loop = image, factor, y, loop
        self.name = name            # nombre del archivo (para saber a cuál reemplaza una zona)
        self.fade = fade            # None, "in" u "out" (ver zone_alpha)
        self.anchor = anchor        # x del mundo a la que está anclada (None: desde el comienzo del nivel)
        self.pivot = pivot          # fracción del ancho que queda en el centro cuando la vista está sobre el ancla

    def offset_x(self, cam_x, screen_w):
        if self.anchor is None:
            return layer_offset(cam_x, self.factor)
        centro = cam_x + screen_w / 2
        return screen_w / 2 - self.pivot * self.image.get_width() + (self.anchor - centro) * self.factor

    def draw(self, surface, cam_x, cam_y):
        sw = surface.get_width()
        w = self.image.get_width()
        y = round(self.y + layer_offset(cam_y, self.factor))
        ox = self.offset_x(cam_x, sw)
        if self.loop:
            for x in tile_positions(ox, w, sw):
                surface.blit(self.image, (x, y))
        elif ox < sw and ox + w > 0:
            surface.blit(self.image, (round(ox), y))


class Parallax:
    def __init__(self, layers):
        self.layers = layers
        self.enabled = True
        self.zone_start, self.zone_ramp = 0.0, 1.0     # dónde empieza la zona y cuánto dura el cambio (px)

    @classmethod
    def load(cls, name):
        """Carga las capas del fondo `name`. Si falta algún archivo, esa capa se omite (el juego sigue funcionando)."""
        layers = []
        for file, factor, bottom, loop in FONDOS.get(name, []):
            path = FONDOS_DIR / f"{name}_{file}.png"
            if path.exists():
                image = pygame.image.load(str(path)).convert_alpha()
                layers.append(Layer(image, factor, bottom - image.get_height(), loop, name=file))
        return cls(layers)

    @classmethod
    def for_level(cls, level):
        """El fondo del nivel con su zona anclada (;fondo= y ;zona=), o None si el nivel no tiene fondo."""
        if not level.background:
            return None
        parallax = cls.load(level.background)
        if level.zone:
            name, start, ramp = level.zone
            if level.arena is not None:                      # el salón queda al fondo de la arena del jefe
                anchor = level.arena + S.WIDTH / 2
            else:
                anchor = level.goal[0] - S.TEMPLE_HALL_OFFSET if level.goal else start + ramp
            parallax.add_zone(name, start, ramp, anchor)
        return parallax

    def add_zone(self, name, start, ramp, anchor):
        """Agrega la zona `name`: desde que el centro de la vista pasa por `start` (px) cambian las capas.

        Cada capa nueva se dibuja encima de la que reemplaza. Una capa que se llama igual que la que reemplaza usa
        la misma imagen (solo cambia su anclaje). Si falta una imagen, esa capa se omite y la antigua se queda como
        estaba."""
        self.zone_start, self.zone_ramp = start, max(1.0, ramp)
        for file, factor, bottom, loop, replaces, pivot in ZONAS.get(name, []):
            path = FONDOS_DIR / f"{name}_{file}.png"
            old = [i for i, layer in enumerate(self.layers) if layer.name == replaces]
            if not old or (file != replaces and not path.exists()):
                continue
            image = self.layers[old[0]].image if file == replaces else pygame.image.load(str(path)).convert_alpha()
            new = Layer(image, factor, bottom - image.get_height(), loop, name=file, fade="in",
                        anchor=None if pivot is None else anchor, pivot=0.5 if pivot is None else pivot)
            at = old[0] + 1
            while at < len(self.layers) and self.layers[at].fade == "in":     # detrás de las nuevas ya puestas
                at += 1
            if loop:                       # solo una capa que cubre todo el ancho puede relevar a la antigua
                self.layers[old[0]].fade = "out"
            self.layers.insert(at, new)

    def zone_progress(self, cam_x, screen_w):
        """Avance del cambio de zona: 0 antes de llegar, 1 cuando ya se está dentro."""
        return smoothstep((cam_x + screen_w / 2 - self.zone_start) / self.zone_ramp)

    def draw(self, surface, cam_x, cam_y):
        surface.fill(S.PAPER)
        if not self.enabled:
            return
        t = None
        for layer in self.layers:
            if layer.fade:
                if t is None:
                    t = self.zone_progress(cam_x, surface.get_width())
                alpha = zone_alpha(layer.fade, t)
                if alpha == 0:
                    continue
                layer.image.set_alpha(alpha)
            layer.draw(surface, cam_x, cam_y)
