"""Fondo de las escenas de la historia: la aldea o la montaña pasando despacio, o el faro de la cumbre, que en el
final se enciende."""
import math

import pygame

from graficos import tiles
from graficos.parallax import Parallax
from mundo.level import Level
from nucleo import settings as S

FLOOR_Y = 15 * S.TILE


def draw_floor(surface, tileset, scroll):
    """Franja de suelo con las piezas de un tema, desplazada `scroll` px."""
    if not tileset:
        surface.fill(S.INK, (0, FLOOR_Y, S.WIDTH, S.HEIGHT - FLOOR_Y))
        return
    first = int(scroll // S.TILE)
    for i in range(S.WIDTH // S.TILE + 2):
        x = round((first + i) * S.TILE - scroll)
        for k, piece in enumerate(("tierra_sup", "tierra")):
            variants = tileset[piece]
            surface.blit(variants[(first + i) % len(variants)], (x, FLOOR_Y + k * S.TILE))


class StoryView:
    def __init__(self):
        self._scenes = {}            # nombre del fondo -> (parallax, piezas, cámara fija o None)

    def _load(self, name):
        if name not in self._scenes:
            if name == "faro":                  # el final del nivel 2: la vista de la arena, con el faro al centro
                level = Level(S.LEVELS_DIR / "nivel2.txt")
                self._scenes[name] = (Parallax.for_level(level), tiles.load_tileset("nieve"), level.width - S.WIDTH)
            else:
                self._scenes[name] = (Parallax.load(name), tiles.load_tileset(name), None)
        return self._scenes[name]

    def draw(self, surface, name, scroll, light=0.0):
        """Dibuja el fondo `name`. `scroll`: px recorridos; `light`: cuánto está encendido el faro (0 a 1)."""
        parallax, tileset, camera = self._load(name)
        if camera is not None:
            scroll = 0
        parallax.draw(surface, camera if camera is not None else scroll, 0)
        if camera is not None and light > 0:
            lamp = self.lamp_position(parallax, camera)
            if lamp:
                draw_fire(surface, lamp, light, pygame.time.get_ticks() / 1000)
        draw_floor(surface, tileset, scroll)

    @staticmethod
    def lamp_position(parallax, camera):
        """Punto de la pantalla donde está el brasero del faro (None si falta la imagen)."""
        for layer in parallax.layers:
            if layer.name == "faro":
                x = layer.offset_x(camera, S.WIDTH) + S.LAMP_AT[0] * layer.image.get_width()
                return (round(x), round(layer.y + S.LAMP_AT[1] * layer.image.get_height()))
        return None


def draw_fire(surface, base, light, time):
    """Resplandor y llama sobre el brasero. La llama oscila con la suma de dos senos de distinta frecuencia."""
    x, y = base
    radius = S.LAMP_GLOW
    glow = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
    for step in range(24):                      # círculos de fuera hacia dentro, cada vez más opacos
        k = step / 23
        pygame.draw.circle(glow, (255, 186, 84, round(light * (6 + 170 * k ** 2))), (radius, radius),
                           round(radius * (1 - 0.92 * k)))
    surface.blit(glow, (x - radius, y - 14 - radius))
    flicker = 0.12 * math.sin(11 * time) + 0.08 * math.sin(17 * time + 1.3)
    for color, width, height in (((214, 78, 34), 22, 46), ((244, 140, 40), 15, 34), ((255, 224, 130), 8, 20)):
        h = height * light * (1 + flicker)
        sway = 4 * math.sin(7 * time + height)
        pygame.draw.polygon(surface, color, [(x - width, y), (x - width * 0.55, y - h * 0.45), (x + sway, y - h),
                                             (x + width * 0.55, y - h * 0.45), (x + width, y)])
