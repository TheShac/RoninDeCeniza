"""Efectos de la partida: chispas, anillos de explosión, temblor de cámara y pausa de impacto.

La pausa de impacto ("hit stop") congela el mundo unas centésimas cuando un golpe acierta: se siente más pesado.
World solo la pide; quien la respeta es el bucle del juego (Game.step), así la física de las pruebas no cambia."""
import math

import pygame

from nucleo import settings as S


class Effects:
    def __init__(self):
        self.sparks = []              # (x, y, tiempo restante)
        self.rings = []               # (x, y, radio, tiempo restante)
        self.freeze = 0.0             # s de pausa de impacto pendientes
        self._amp = self._left = self._total = 0.0

    def spark(self, pos):
        self.sparks.append((pos[0], pos[1], S.SPARK_TIME))

    def ring(self, x, y, radius):
        self.rings.append((x, y, radius, S.BLAST_RING_TIME))

    def shake(self, amplitude, seconds):
        """Temblor de `amplitude` px que se apaga en `seconds`. Uno más débil no reemplaza a uno más fuerte."""
        if amplitude >= self.shake_strength:
            self._amp, self._left, self._total = amplitude, seconds, seconds

    @property
    def shake_strength(self):
        return self._amp * self._left / self._total if self._left > 0 else 0.0

    @property
    def shake_offset(self):
        """(dx, dy) en px que se desplaza el dibujo: oscilación amortiguada."""
        a, t = self.shake_strength, self._left
        return (round(a * math.sin(t * 91)), round(a * math.cos(t * 73)))

    def hit_stop(self, seconds):
        self.freeze = max(self.freeze, seconds)

    def consume_freeze(self, dt):
        """True si este cuadro toca quedarse congelado (y descuenta el tiempo)."""
        if self.freeze <= 0:
            return False
        self.freeze = max(0.0, self.freeze - dt)
        return True

    def update(self, dt):
        self.sparks = [(x, y, t - dt) for x, y, t in self.sparks if t - dt > 0]
        self.rings = [(x, y, r, t - dt) for x, y, r, t in self.rings if t - dt > 0]
        self._left = max(0.0, self._left - dt)

    def draw(self, surface, camera):
        for x, y, t in self.sparks:                                # chispa del desvío: estrella que se achica
            r = 6 + 22 * t / S.SPARK_TIME
            cx, cy = x - camera.x, y - camera.y
            pygame.draw.polygon(surface, S.PAPER, [(cx + r * math.cos(k * math.pi / 4) * (1 if k % 2 == 0 else 0.35),
                                                    cy + r * math.sin(k * math.pi / 4) * (1 if k % 2 == 0 else 0.35))
                                                   for k in range(8)])
            pygame.draw.circle(surface, S.RED, (round(cx), round(cy)), 4)
        for x, y, r, t in self.rings:                              # anillo de la explosión: se expande y se apaga
            p = 1.0 - t / S.BLAST_RING_TIME
            radius = max(2, round(r * p ** 0.5))
            pygame.draw.circle(surface, S.RED, (round(x - camera.x), round(y - camera.y)), radius,
                               max(1, round(6 * (1 - p))))
