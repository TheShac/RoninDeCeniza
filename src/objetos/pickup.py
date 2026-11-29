"""Objetos que el Ronin recoge al tocarlos: té curativo, estuche de shuriken y pergaminos de técnica.

Para que se noten, flotan con un movimiento armónico simple:  y = y0 + A * sin(omega * t)
(solo el dibujo: la caja que se toca queda quieta)."""
import math

import pygame

from nucleo import settings as S


class Pickup:
    """Base de los objetos. (x, floor_y): centro y suelo de la casilla donde se pusieron en el mapa."""
    image_name = ""
    color = S.RED                 # color del dibujo provisional y del brillo
    sound = "recoger"
    _images = {}                  # nombre -> imagen (o None), compartidas por todos

    def __init__(self, x, floor_y):
        w, h = S.PICKUP_SIZE
        self.x, self.floor_y = x, floor_y
        self.rect = (x - w / 2, floor_y - h, w, h)
        self.time = (x % 97) / 97 * 2          # desfase: que no suban y bajen todos a la vez

    def update(self, dt):
        self.time += dt

    @property
    def offset(self):
        """Altura sobre la posición de reposo (px)."""
        amplitude, omega = S.PICKUP_BOB
        return amplitude * math.sin(omega * self.time)

    def apply(self, player):
        """Da el objeto al Ronin. Devuelve False si no lo necesita (entonces se queda en el mapa)."""
        raise NotImplementedError

    @property
    def message(self):
        """(título, descripción) del aviso al recogerlo, o None."""
        return None

    # ------------------------------------------------------------------ dibujo
    def image(self):
        if self.image_name not in Pickup._images:
            path = S.SPRITES_DIR / "objetos" / f"{self.image_name}.png"
            image = pygame.image.load(str(path)) if path.exists() else None
            if image and pygame.display.get_surface():      # sin ventana (pruebas) no hay formato al que convertir
                image = image.convert_alpha()
            Pickup._images[self.image_name] = image
        return Pickup._images[self.image_name]

    def draw(self, surface, camera):
        x = self.x - camera.x
        if not -40 < x < surface.get_width() + 40:
            return
        floor = self.floor_y - camera.y
        # aro en el suelo que late, para distinguirlo del decorado
        r = 15 + 2 * math.sin(self.time * 5)
        pygame.draw.ellipse(surface, self.color, (round(x - r), round(floor - 5), round(2 * r), 6), 2)
        bottom = floor - 5 - self.offset
        image = self.image()
        if image:
            surface.blit(image, (round(x - image.get_width() / 2), round(bottom - image.get_height())))
        else:
            pygame.draw.circle(surface, S.PAPER, (round(x), round(bottom - 14)), 13)
            pygame.draw.circle(surface, self.color, (round(x), round(bottom - 14)), 9)


class Tea(Pickup):
    """Té curativo: recupera corazones."""
    image_name = "te"
    color = S.GREEN

    def apply(self, player):
        if player.health >= S.PLAYER_MAX_HEALTH:
            return False
        player.health = min(S.PLAYER_MAX_HEALTH, player.health + S.TEA_HEAL)
        return True


class ShurikenCase(Pickup):
    """Estuche con shuriken."""
    image_name = "estuche"
    color = S.STEEL

    def apply(self, player):
        if player.shurikens >= S.SHURIKEN_MAX:
            return False
        player.shurikens = min(S.SHURIKEN_MAX, player.shurikens + S.SHURIKEN_PICKUP)
        return True


class Scroll(Pickup):
    """Pergamino que enseña una técnica de espada (se conserva hasta salir o reiniciar el nivel)."""
    sound = "aprender"
    technique = ""

    def apply(self, player):
        player.techniques.add(self.technique)
        return True

    @property
    def message(self):
        return S.TECHNIQUES[self.technique]


class CounterScroll(Scroll):
    image_name = "pergamino_contragolpe"
    technique = "contragolpe"


class PlungeScroll(Scroll):
    image_name = "pergamino_descendente"
    technique = "descendente"
    color = S.BLUE


PICKUP_CHARS = {"V": Tea, "S": ShurikenCase, "G": CounterScroll, "D": PlungeScroll}   # letra del mapa -> objeto
