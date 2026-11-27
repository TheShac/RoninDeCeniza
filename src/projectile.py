"""Shuriken: proyectil con tiro parabólico y rotación.

Física (por frame, con dt en segundos):
  v.y += SHURIKEN_GRAVITY * dt        (cae poco: el shuriken es liviano)
  pos += v * dt                        (movimiento parabólico, mismo integrador que el jugador)
  ángulo += SHURIKEN_SPIN * dt         (movimiento rotacional: 720 grados por segundo)
La colisión usa el mismo choque rectángulo-contra-mapa (AABB) que el resto del juego.
"""
import math

import pygame
from pygame.math import Vector2

import settings as S
from physics import overlaps, reflect, segment_blocked


class Shuriken:
    def __init__(self, x, y, direction):
        self.pos = Vector2(x, y)                                  # centro
        self.vel = Vector2(direction * S.SHURIKEN_SPEED, S.SHURIKEN_LIFT)
        self.angle = 0.0                                          # grados
        self.age = 0.0
        self.alive = True
        self.friendly = True          # daña a los enemigos (las flechas enemigas dañan al Ronin)
        self.damage = 1
        self.reflectable = False

    @property
    def rect(self):
        r = S.SHURIKEN_RADIUS
        return (self.pos.x - r, self.pos.y - r, 2 * r, 2 * r)

    def update(self, dt, level):
        if not self.alive:
            return
        self.age += dt
        self.vel.y += S.SHURIKEN_GRAVITY * dt
        self.pos += self.vel * dt
        self.angle = (self.angle + S.SHURIKEN_SPIN * dt) % 360.0
        x, y, w, h = self.rect
        if self.age > S.SHURIKEN_LIFETIME or self.pos.y > level.height + 100 or not (-100 < self.pos.x < level.width + 100):
            self.alive = False
        elif any(overlaps(x, y, w, h, r) for r in level.solids):
            self.alive = False                                    # se clava en la pared o el suelo

    def points(self, camera):
        """Estrella de 4 puntas: se rota cada vértice con (x cos a - y sin a, x sin a + y cos a)."""
        a = math.radians(self.angle)
        cos_a, sin_a = math.cos(a), math.sin(a)
        r, inner = S.SHURIKEN_RADIUS, S.SHURIKEN_RADIUS * 0.35
        pts = []
        for k in range(8):
            rad = r if k % 2 == 0 else inner
            t = k * math.pi / 4
            px, py = rad * math.cos(t), rad * math.sin(t)
            pts.append((self.pos.x - camera.x + px * cos_a - py * sin_a,
                        self.pos.y - camera.y + px * sin_a + py * cos_a))
        return pts

    def draw(self, surface, camera):
        pts = self.points(camera)
        pygame.draw.polygon(surface, S.INK, pts)
        pygame.draw.circle(surface, S.PAPER, (round(self.pos.x - camera.x), round(self.pos.y - camera.y)), 2)


class Arrow:
    """Flecha: vuela en línea recta (sin gravedad) y se puede devolver con el desvío del Ronin.

    Desvío: v' = v - 2 (v . n) n, con la normal n de la hoja, y luego se multiplica por 1,25.
    Una flecha devuelta deja de herir al Ronin y hiere a los enemigos que toque.
    """

    def __init__(self, x, y, vx, vy):
        self.pos = Vector2(x, y)                                  # punta de la flecha
        self.vel = Vector2(vx, vy)
        self.age = 0.0
        self.alive = True
        self.friendly = False         # al nacer hiere al Ronin
        self.damage = 1
        self.reflectable = True
        self.reflected = False

    @property
    def rect(self):
        return (self.pos.x - 6, self.pos.y - 3, 12, 6)

    def reflect(self, nx, ny):
        """Devuelve la flecha: refleja la velocidad con la normal (nx, ny) y la acelera un 25 %."""
        vx, vy = reflect(self.vel.x, self.vel.y, nx, ny)
        self.vel.update(vx * S.PARRY_SPEED_BONUS, vy * S.PARRY_SPEED_BONUS)
        self.friendly = True
        self.reflectable = False
        self.reflected = True
        self.damage = S.REFLECTED_ARROW_DAMAGE
        self.age = 0.0

    def update(self, dt, level):
        if not self.alive:
            return
        self.age += dt
        start = (self.pos.x, self.pos.y)
        self.pos += self.vel * dt
        if segment_blocked(start, (self.pos.x, self.pos.y), level.solids):   # todo el tramo, no solo el final
            self.pos.update(start)
            self.alive = False                                    # se clava en el mapa
        elif self.age > S.ARROW_LIFETIME or not (-100 < self.pos.x < level.width + 100) \
                or not (-300 < self.pos.y < level.height + 300):
            self.alive = False

    def draw(self, surface, camera):
        speed = self.vel.length()
        if speed == 0:
            return
        dx, dy = self.vel.x / speed, self.vel.y / speed           # dirección de vuelo: la flecha apunta hacia donde va
        tip = (self.pos.x - camera.x, self.pos.y - camera.y)
        tail = (tip[0] - dx * 22, tip[1] - dy * 22)
        color = S.RED if self.reflected else S.INK
        pygame.draw.line(surface, color, tail, tip, 2)
        px, py = -dy, dx                                          # perpendicular, para la punta y las plumas
        pygame.draw.polygon(surface, S.GREY if not self.reflected else S.RED,
                            [(tip[0] + dx * 5, tip[1] + dy * 5), (tip[0] - dx * 3 + px * 3, tip[1] - dy * 3 + py * 3),
                             (tip[0] - dx * 3 - px * 3, tip[1] - dy * 3 - py * 3)])
        for sign in (-1, 1):
            pygame.draw.line(surface, S.RED, (tail[0] + dx * 4, tail[1] + dy * 4),
                             (tail[0] - dx * 2 + px * 3 * sign, tail[1] - dy * 2 + py * 3 * sign), 1)


class AshWave(Arrow):
    """Onda de ceniza del jefe: vuela en horizontal y, como la flecha, se puede devolver con el desvío."""

    @property
    def rect(self):
        w, h = S.WAVE_SIZE
        return (self.pos.x - w / 2, self.pos.y - h / 2, w, h)

    def __init__(self, x, y, vx):
        super().__init__(x, y, vx, 0.0)

    def reflect(self, nx, ny):
        super().reflect(nx, ny)
        self.damage = S.WAVE_REFLECT_DAMAGE

    def draw(self, surface, camera):
        speed = self.vel.length()
        if speed == 0:
            return
        dx, dy = self.vel.x / speed, self.vel.y / speed
        px, py = -dy, dx                                          # perpendicular al vuelo
        x, y = self.pos.x - camera.x, self.pos.y - camera.y
        half = S.WAVE_SIZE[1] / 2 + 3

        def point(along, across):
            return (x + dx * along + px * across, y + dy * along + py * across)

        moon = [point(-8, -half), point(5, -half * 0.6), point(12, 0), point(5, half * 0.6), point(-8, half),
                point(-1, half * 0.4), point(3, 0), point(-1, -half * 0.4)]       # media luna
        pygame.draw.polygon(surface, S.RED if self.reflected else S.INK, moon)
        pygame.draw.polygon(surface, S.PAPER if self.reflected else S.RED, moon, 2)
        for k in range(1, 4):                                     # estela de ceniza
            pygame.draw.circle(surface, S.GREY, (round(x - dx * (8 + 9 * k)),
                                                 round(y - dy * (8 + 9 * k) + 5 * math.sin(self.age * 25 + k))), 4 - k)


class Shockwave:
    """Onda que corre por el suelo cuando el jefe aterriza: hay que saltarla (o atravesarla con el dash)."""

    def __init__(self, x, floor_y, direction):
        self.pos = Vector2(x, floor_y)                            # centro de la base
        self.vel = Vector2(direction * S.SHOCK_SPEED, 0.0)
        self.traveled = 0.0
        self.age = 0.0
        self.alive = True
        self.friendly = False
        self.reflectable = False
        self.damage = 1

    @property
    def rect(self):
        w, h = S.SHOCK_SIZE
        return (self.pos.x - w / 2, self.pos.y - h, w, h)

    def update(self, dt, level):
        if not self.alive:
            return
        self.age += dt
        self.pos.x += self.vel.x * dt
        self.traveled += abs(self.vel.x) * dt
        x, y, w, h = self.rect
        if self.traveled > S.SHOCK_RANGE or any(overlaps(x, y, w, h, r) for r in level.solids):
            self.alive = False

    def draw(self, surface, camera):
        x, y = self.pos.x - camera.x, self.pos.y - camera.y
        d = 1 if self.vel.x >= 0 else -1
        fade = max(0.35, 1.0 - self.traveled / S.SHOCK_RANGE * 0.65)      # se va achicando
        h = S.SHOCK_SIZE[1] * fade
        crest = [(x - d * 20, y), (x - d * 9, y - h * 0.55), (x - d * 5, y - h * 0.25), (x + d * 5, y - h),
                 (x + d * 7, y - h * 0.45), (x + d * 14, y - h * 0.5), (x + d * 13, y)]
        pygame.draw.polygon(surface, S.PAPER, crest)
        pygame.draw.polygon(surface, S.INK, crest, 2)

