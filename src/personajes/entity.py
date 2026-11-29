"""Base común de todo lo que tiene cuerpo en un nivel: el Ronin, los zombis y los jefes."""
from pygame.math import Vector2


class Entity:
    """Caja (AABB) con posición, velocidad y masa.

    La masa se mide respecto al Ronin (que vale 1). Un impulso J cambia la velocidad en  Δv = J / m  (segunda ley de
    Newton): el mismo golpe o la misma explosión mueven mucho menos a un cuerpo pesado."""
    mass = 1.0

    def __init__(self, x, y, size):
        self.size = size
        self.pos = Vector2(x, y)          # esquina superior izquierda de la hitbox
        self.vel = Vector2(0, 0)
        self.on_ground = False
        self.flash = 0.0                  # s que le queda el destello de haber recibido un golpe
        self.sounds = []                  # efectos de sonido pendientes; World los recoge cada frame

    @property
    def rect(self):
        return (self.pos.x, self.pos.y, self.size[0], self.size[1])

    @property
    def center(self):
        return (self.pos.x + self.size[0] / 2, self.pos.y + self.size[1] / 2)

    def play(self, name):
        """Pide el efecto de sonido `name` (assets/sounds/<name>.wav)."""
        self.sounds.append(name)

    def apply_impulse(self, jx, jy):
        """Impulso (masa x px/s): cambia la velocidad de golpe en J / m."""
        self.vel.x += jx / self.mass
        self.vel.y += jy / self.mass

    def crush(self, from_x):
        """Quedó aplastado por una plataforma móvil: cada clase decide cuánto daño recibe."""
        raise NotImplementedError


WHITE_ADD = (100, 100, 100)


def tinted(image):
    """Copia aclarada de un cuadro de sprite, para el destello al recibir un golpe (conserva la transparencia)."""
    import pygame

    bright = image.copy()
    bright.fill(WHITE_ADD, special_flags=pygame.BLEND_RGB_ADD)
    return bright
