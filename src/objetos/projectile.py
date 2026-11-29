"""Proyectiles. Todos heredan de Projectile; los que se pueden devolver con el desvío, de Reflectable.

    Projectile
      ├── Shuriken              tiro parabólico con rotación (del Ronin)
      ├── Reflectable           se devuelve con la ley de reflexión
      │     ├── Arrow           flecha del arquero (recta)
      │     ├── AshWave         onda de ceniza del Samurái (recta)
      │     └── Rock            roca del Oni (parábola y giro)
      └── Shockwave             onda que corre por el suelo

Shuriken, por frame (dt en segundos):
  v.y += SHURIKEN_GRAVITY * dt        (cae poco: el shuriken es liviano)
  pos += v * dt                        (movimiento parabólico, mismo integrador que el jugador)
  ángulo += SHURIKEN_SPIN * dt         (movimiento rotacional: 720 grados por segundo)
La colisión usa el mismo choque rectángulo-contra-mapa (AABB) que el resto del juego.
"""
import math

import pygame
from pygame.math import Vector2

from nucleo import settings as S
from nucleo.physics import overlaps, reflect, segment_blocked


class Projectile:
    """Lo común: posición, velocidad, vida y reglas de combate (ver combat.resolve_combat)."""
    friendly = False              # True: daña a los enemigos; False: daña al Ronin
    damage = 1
    reflectable = False           # se puede devolver con el desvío
    reflected = False             # ya fue devuelto
    breakable = False             # un tajo lo rompe en el aire

    def __init__(self, x, y, vx, vy):
        self.pos = Vector2(x, y)
        self.vel = Vector2(vx, vy)
        self.age = 0.0
        self.alive = True

    @property
    def rect(self):
        raise NotImplementedError

    def update(self, dt, level):
        raise NotImplementedError

    def draw(self, surface, camera):
        raise NotImplementedError


class Shuriken(Projectile):
    friendly = True

    def __init__(self, x, y, direction):
        super().__init__(x, y, direction * S.SHURIKEN_SPEED, S.SHURIKEN_LIFT)     # (x, y) es el centro
        self.angle = 0.0                                          # grados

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


class Reflectable(Projectile):
    """Proyectil que se puede devolver. Por defecto vuela en línea recta (sin gravedad).

    Desvío: v' = v - 2 (v . n) n, con la normal n de la hoja, y luego se multiplica por 1,25.
    Un proyectil devuelto deja de herir al Ronin y hiere a los enemigos que toque.
    """
    reflectable = True
    reflected_damage = S.REFLECTED_ARROW_DAMAGE

    def reflect(self, nx, ny):
        """Devuelve el proyectil: refleja la velocidad con la normal (nx, ny) y lo acelera un 25 %."""
        vx, vy = reflect(self.vel.x, self.vel.y, nx, ny)
        self.vel.update(vx * S.PARRY_SPEED_BONUS, vy * S.PARRY_SPEED_BONUS)
        self.friendly = True
        self.reflectable = False
        self.reflected = True
        self.damage = self.reflected_damage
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


class Arrow(Reflectable):
    """Flecha del arquero. (x, y) es su punta."""

    @property
    def rect(self):
        return (self.pos.x - 6, self.pos.y - 3, 12, 6)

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


class AshWave(Reflectable):
    """Onda de ceniza del Samurái: vuela en horizontal y, como la flecha, se puede devolver con el desvío."""
    reflected_damage = S.WAVE_REFLECT_DAMAGE

    @property
    def rect(self):
        w, h = S.WAVE_SIZE
        return (self.pos.x - w / 2, self.pos.y - h / 2, w, h)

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


def launch_velocity(start, target, seconds, gravity):
    """Tiro parabólico inverso: velocidad con la que hay que lanzar desde `start` para pasar por `target` justo
    después de `seconds` segundos.   x = x0 + vx t     y = y0 + vy t + g t^2 / 2   (se despejan vx y vy)."""
    return ((target[0] - start[0]) / seconds,
            (target[1] - start[1] - gravity * seconds * seconds / 2) / seconds)


class Rock(Reflectable):
    """Roca del Oni: tiro parabólico mientras gira. Se rompe con un tajo o se le devuelve con el desvío.

    Al devolverla, el Ronin la lanza de vuelta en parábola hacia quien la tiró (otra vez el tiro inverso).
    El giro es el de una rueda del mismo radio:  omega = vx / r.
    """

    breakable = True
    reflected_damage = S.ROCK_REFLECT_DAMAGE
    image = None                  # la pone el Oni si hay imagen

    def __init__(self, x, y, vx, vy, thrower=None):
        super().__init__(x, y, vx, vy)
        self.thrower = thrower
        self.angle = 0.0                                          # radianes

    @property
    def rect(self):
        r = S.ROCK_RADIUS
        return (self.pos.x - r, self.pos.y - r, 2 * r, 2 * r)

    def reflect(self, nx, ny):
        super().reflect(nx, ny)
        if self.thrower is not None:
            target = self.thrower.center
            distance = math.hypot(target[0] - self.pos.x, target[1] - self.pos.y)
            seconds = min(max(distance / S.ROCK_RETURN_SPEED, S.ROCK_RETURN_TIME[0]), S.ROCK_RETURN_TIME[1])
            self.vel.update(*launch_velocity((self.pos.x, self.pos.y), target, seconds, S.ROCK_GRAVITY))
        self.breakable = False

    def update(self, dt, level):
        if not self.alive:
            return
        self.age += dt
        start = (self.pos.x, self.pos.y)
        vy_prev = self.vel.y
        self.vel.y += S.ROCK_GRAVITY * dt
        self.pos.x += self.vel.x * dt
        self.pos.y += (vy_prev + self.vel.y) / 2 * dt             # exacto con aceleración constante
        self.angle = (self.angle + self.vel.x / S.ROCK_RADIUS * dt) % (2 * math.pi)
        bottom = (self.pos.x, self.pos.y + S.ROCK_RADIUS * 0.6)
        if segment_blocked((start[0], start[1] + S.ROCK_RADIUS * 0.6), bottom, level.solids):
            self.alive = False                                    # se rompe contra el suelo o una pared
        elif self.age > S.ARROW_LIFETIME or not (-100 < self.pos.x < level.width + 100) \
                or self.pos.y > level.height + 300:
            self.alive = False

    def draw(self, surface, camera):
        x, y = self.pos.x - camera.x, self.pos.y - camera.y
        if self.image:
            turned = pygame.transform.rotate(self.image, -math.degrees(self.angle))
            surface.blit(turned, (round(x - turned.get_width() / 2), round(y - turned.get_height() / 2)))
        else:
            draw_rock(surface, x, y, S.ROCK_RADIUS, self.angle)
        if self.reflected:
            pygame.draw.circle(surface, S.RED, (round(x), round(y)), S.ROCK_RADIUS + 3, 2)


def draw_rock(surface, x, y, radius, angle):
    """Roca dibujada (si no hay imagen): un polígono irregular que gira, con nieve."""
    shape = (1.0, 0.82, 1.05, 0.9, 1.1, 0.85, 0.98, 0.88)
    points = [(x + radius * k * math.cos(angle + i * math.pi / 4), y + radius * k * math.sin(angle + i * math.pi / 4))
              for i, k in enumerate(shape)]
    pygame.draw.polygon(surface, (96, 74, 62), points)                 # parda: se distingue del cielo y la nieve
    pygame.draw.polygon(surface, S.INK, points, 3)
    for i in (1, 2):
        pygame.draw.circle(surface, S.PAPER, (round(points[i][0] * 0.55 + x * 0.45), round(points[i][1] * 0.55 + y * 0.45)),
                           max(2, radius // 4))


class Shockwave(Projectile):
    """Onda que corre por el suelo cuando el jefe aterriza: hay que saltarla (o atravesarla con el dash)."""

    def __init__(self, x, floor_y, direction):
        super().__init__(x, floor_y, direction * S.SHOCK_SPEED, 0.0)          # (x, floor_y) es el centro de la base
        self.traveled = 0.0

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

