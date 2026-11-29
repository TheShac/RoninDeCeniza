"""Jefe del nivel 2: el Oni, guardián del faro. Pelea en la arena de la cumbre, al cruzar el torii.

Comparte la máquina de estados del Samurái Caído (boss.py) y cambia sus ataques:
  windup (aviso) --> swing (garrotazo) | leap (salto con ondas) | throw (rocas) --> recover --> guard
  vida a la mitad --> roar (fase 2: el garrotazo lanza una onda, tira tres rocas y todo es más rápido)

Se mantiene la regla de la primera pelea: mientras camina o avisa bloquea los golpes que le llegan de frente.
El garrote es demasiado pesado para desviarlo: hay que salir de su alcance. Una roca devuelta lo aturde.

Física:
  Garrotazo (movimiento rotacional): el garrote gira alrededor de la mano con aceleración angular constante,
         theta(t) = theta0 + (theta1 - theta0) (t / T)^2
         omega(t) = 2 (theta1 - theta0) t / T^2                 v_punta = omega r
         Golpea si el Ronin queda a menos de un grosor del segmento mano - punta.
  Salto: tiro parabólico, el mismo del Samurái.
  Rocas: tiro parabólico inverso (launch_velocity en projectile.py).
"""
import math

import pygame

import settings as S
from boss import Boss
from physics import move_toward
from projectile import Rock, Shockwave, draw_rock, launch_velocity

POSES = ("guardia", "alzar", "golpe", "salto", "roca", "lanzar", "aturdido", "caido")
EXTRAS = ("garrote", "piedra")                      # imágenes sueltas: el garrote (vertical) y la roca
CLUB_BEHIND = ("alzar", "salto", "roca", "lanzar")  # poses en que el garrote se dibuja detrás del cuerpo
REST_ANGLE, PLANTED_ANGLE, FLOOR_ANGLE = -65.0, -100.0, 5.0     # grados: 0 = adelante, positivo = abajo

SKIN, SKIN_DARK, CLOTH, IRON = (178, 62, 48), (130, 40, 36), (212, 156, 62), (74, 72, 82)


def load_oni_images():
    """{nombre: imagen} del Oni, o None si faltan (se dibuja con figuras)."""
    folder = S.SPRITES_DIR / "oni"
    if not folder.is_dir():
        return None
    try:
        return {p: pygame.image.load(str(folder / f"{p}.png")).convert_alpha() for p in POSES + EXTRAS}
    except (FileNotFoundError, pygame.error) as error:
        print(f"Aviso: no se pudieron cargar los sprites del Oni ({error}).")
        return None


def mix(a, b, p):
    """Interpolación lineal entre dos números o dos puntos."""
    if isinstance(a, tuple):
        return tuple(mix(i, j, p) for i, j in zip(a, b))
    return a + (b - a) * p


def swing_progress(t):
    """Fracción recorrida del giro a los t segundos: (t / T)^2, es decir, aceleración angular constante."""
    return (min(max(t, 0.0), S.ONI_SWING_TIME) / S.ONI_SWING_TIME) ** 2


def segment_near_rect(a, b, rect, margin):
    """True si algún punto del segmento a-b está a `margin` px o menos de la caja (x, y, w, h)."""
    x, y, w, h = rect
    steps = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) // 4) + 1)
    for k in range(steps + 1):
        px, py = mix(a[0], b[0], k / steps), mix(a[1], b[1], k / steps)
        if math.hypot(px - min(max(px, x), x + w), py - min(max(py, y), y + h)) <= margin:
            return True
    return False


class Oni(Boss):
    name = "ONI DE LA CUMBRE"
    victory = "Venciste al Oni de la cumbre"
    SIZE = S.ONI_SIZE
    max_health = S.ONI_HEALTH
    walk_speed = S.ONI_WALK_SPEED
    think_range = S.ONI_THINK
    close = S.ONI_CLOSE
    windup_times = S.ONI_WINDUP
    recover_times = S.ONI_RECOVER
    reflect_damage = S.ROCK_REFLECT_DAMAGE
    reflect_stun = S.ONI_STUN

    @property
    def cue_height(self):
        """A qué altura sobre los pies van el "!" (sobre la roca si la sostiene) y las estrellas (de rodillas)."""
        if self.state == "stun":
            return 148
        return 232 if self.attack == "throw" else 188

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.thrown = 0                        # rocas ya lanzadas en este ataque

    @staticmethod
    def load_images():
        return load_oni_images()

    # ------------------------------------------------------------------ ataques
    @property
    def rocks_per_attack(self):
        return 1 if self.phase == 1 else S.ONI_PHASE2_ROCKS

    def choose_attack(self, gap):
        """De cerca, garrotazo o salto; de lejos, salto o rocas. Nunca el mismo tres veces seguidas."""
        return self._pick({"swing": 7, "leap": 3} if gap <= self.close else {"leap": 6, "throw": 6})

    def _begin(self, level, player):
        self.thrown = 0
        super()._begin(level, player)

    def _state_logic(self, level, player):
        if self.state not in ("swing", "throw"):
            super()._state_logic(level, player)
            return
        self.vel.x = move_toward(self.vel.x, 0.0, S.GROUND_FRICTION * self._dt)
        if self.state == "swing":
            self._swing(player)
        else:
            self._throw(player)

    def _swing(self, player):
        """Barrido del garrote. Se revisan ángulos intermedios para que no salte por encima del Ronin."""
        before, now = swing_progress(self.state_time - self._dt), swing_progress(self.state_time)
        start, end = S.ONI_SWING_ANGLES
        steps = int(abs(end - start) * (now - before) / 5) + 1
        for k in range(1, steps + 1):
            if self.hit_done or player.dead:
                break
            p = mix(before, now, k / steps)
            hand, tip = self.club_segment(mix(start, end, p),
                                          mix(S.ONI_HANDS["alzar"], S.ONI_HANDS["golpe"], p))
            shoulder = (self.center[0], self.pos.y + self.size[1] - S.ONI_SHOULDER)
            if any(segment_near_rect(a, b, player.rect, S.ONI_CLUB_HIT) for a, b in ((shoulder, hand), (hand, tip))) \
                    and player.take_damage(self.center[0]):
                self.hit_done = True
        if self.state_time >= S.ONI_SWING_TIME:
            _, tip = self.club_segment(end, S.ONI_HANDS["golpe"])
            x = min(max(tip[0], self.limits[0] + 24), self.limits[1] - 24)
            floor = self.pos.y + self.size[1]
            self.events.append(("ring", (x, floor)))
            if self.phase == 2:                              # el golpe contra el suelo levanta una onda
                self.new_projectiles.append(Shockwave(x, floor, self.facing))
            self._recover()

    def _throw(self, player):
        total = self.rocks_per_attack
        if self.thrown < total and self.state_time >= self.thrown * S.ONI_ROCK_GAP:
            dx = player.center[0] - self.center[0]
            if dx:
                self.facing = 1 if dx > 0 else -1
            self.new_projectiles.append(self.make_rock(player.center))
            self.thrown += 1
        if self.thrown >= total and self.state_time >= (total - 1) * S.ONI_ROCK_GAP + 0.25:
            self._recover()

    def make_rock(self, target):
        """Roca que sale de la mano hacia `target`: más lejos, más tiempo en el aire."""
        ahead, up = S.ONI_ROCK_RELEASE
        x = min(max(self.center[0] + self.facing * ahead, self.limits[0] + S.ROCK_RADIUS),
                self.limits[1] - S.ROCK_RADIUS)
        y = self.pos.y + self.size[1] - up
        low, high = S.ONI_ROCK_TIME
        seconds = min(max(abs(target[0] - x) / S.ONI_ROCK_SPEED, low), high)
        rock = Rock(x, y, *launch_velocity((x, y), target, seconds, S.ROCK_GRAVITY), thrower=self)
        if self.images:
            rock.image = self.images["piedra"]
        return rock

    # ------------------------------------------------------------------ garrote
    def club(self):
        """(ángulo en grados, mano) del garrote ahora. La mano es (px hacia adelante, px sobre los pies)."""
        hands = S.ONI_HANDS
        start, end = S.ONI_SWING_ANGLES
        state, attack, t = self.state, self.attack, self.state_time
        if attack == "throw" and state in ("windup", "throw", "recover"):
            return PLANTED_ANGLE, hands["roca"]                       # lo deja a la espalda mientras lanza
        if state == "swing":
            p = swing_progress(t)
            return mix(start, end, p), mix(hands["alzar"], hands["golpe"], p)
        if state == "windup":
            p = min(1.0, t / (0.7 * self.duration(self.windup_times, attack)))
            p = p * p * (3 - 2 * p)                                   # sube suave y se queda arriba
            return mix(REST_ANGLE, start, p), mix(hands["guardia"], hands["alzar"], p)
        if state == "leap":                                           # arriba al subir; baja con la caída
            p = min(max(self.vel.y / (S.GRAVITY * S.BOSS_LEAP_TIME / 2), 0.0), 1.0)
            return mix(start, end, p), mix(hands["salto"], hands["golpe"], p)
        if state in ("recover", "land"):
            return end, hands["golpe"]
        if state in ("intro", "roar"):
            return start, hands["alzar"]
        if state == "dead" and t >= 0.7:
            return FLOOR_ANGLE, hands["caido"]
        if state in ("stun", "dead"):
            return FLOOR_ANGLE, hands["aturdido"]
        return REST_ANGLE, hands["guardia"]

    def club_segment(self, angle, hand):
        """Posición en el mapa de la mano y de la punta del garrote."""
        x = self.center[0] + self.facing * hand[0]
        y = self.pos.y + self.size[1] - hand[1]
        a = math.radians(angle)
        return (x, y), (x + self.facing * math.cos(a) * S.ONI_CLUB, y + math.sin(a) * S.ONI_CLUB)

    @property
    def angular_speed(self):
        """omega del garrotazo en rad/s (0 fuera del barrido)."""
        if self.state != "swing":
            return 0.0
        start, end = S.ONI_SWING_ANGLES
        t = min(self.state_time, S.ONI_SWING_TIME)
        return 2 * math.radians(end - start) * t / S.ONI_SWING_TIME ** 2

    def debug_lines(self):
        """Datos del giro para la vista de depuración (F1)."""
        angle, _ = self.club()
        w = self.angular_speed
        return [f"garrote: theta={angle:.0f} grados  omega={w:.1f} rad/s  v punta={w * S.ONI_CLUB:.0f} px/s"]

    # ------------------------------------------------------------------ dibujo
    @property
    def pose(self):
        """Nombre de la imagen que corresponde al estado."""
        state, attack, t = self.state, self.attack, self.state_time
        if state == "windup":
            return {"swing": "alzar", "leap": "guardia", "throw": "roca"}[attack]
        if state == "swing":
            return "alzar" if self.club()[0] < -60 else "golpe"
        if state == "throw":
            released = t - (self.thrown - 1) * S.ONI_ROCK_GAP
            return "lanzar" if self.thrown and (released < 0.25 or self.thrown >= self.rocks_per_attack) else "roca"
        if state == "recover":
            return "lanzar" if attack == "throw" else "golpe"
        if state == "dead":
            return "aturdido" if t < 0.7 else "caido"
        return {"intro": "salto", "land": "golpe", "guard": "guardia", "leap": "salto", "stun": "aturdido",
                "roar": "alzar"}[state]

    @property
    def holding_rock(self):
        return self.pose == "roca"

    def draw(self, surface, camera):
        cx = self.center[0] - camera.x
        feet = self.pos.y + self.size[1] - camera.y
        t = self.state_time
        shake = bob = 0
        if self.state == "guard":
            bob = -abs(math.sin(t * 5)) * 4 if abs(self.vel.x) > 20 else math.sin(t * 2.5)
        elif self.state == "stun":
            shake = math.sin(t * 9) * 3
        elif self.state in ("windup", "roar") or self.flash > 0:
            shake = 2 if int(t * 30) % 2 else -2
        if self.leap_target is not None:
            self._draw_marker(surface, self.leap_target - camera.x, self.floor_y - camera.y)
        pose = self.pose
        angle, hand = self.club()
        at = (cx + shake + self.facing * hand[0], feet + bob - hand[1])
        if pose in CLUB_BEHIND:
            self._draw_club(surface, at, angle)
        if self.images:
            image = self.images[pose]
            if self.facing < 0:
                image = pygame.transform.flip(image, True, False)
            surface.blit(image, (round(cx - S.ONI_FRAME[0] / 2 + shake), round(feet - S.ONI_FEET_Y + bob)))
        else:
            self._draw_figure(surface, cx + shake, feet + bob, pose, hand)
        if pose not in CLUB_BEHIND:
            self._draw_club(surface, at, angle)
        if self.holding_rock:
            ahead, up = S.ONI_ROCK_HELD
            x, y = cx + shake + self.facing * ahead, feet + bob - up
            if self.images:
                stone = self.images["piedra"]
                surface.blit(stone, (round(x - stone.get_width() / 2), round(y - stone.get_height() / 2)))
            else:
                draw_rock(surface, x, y, S.ROCK_RADIUS, 0.4)
        self._draw_cues(surface, cx, feet, t)

    def _draw_club(self, surface, hand, angle):
        """El garrote girado `angle` grados alrededor de la mano (matriz de rotación sobre la dirección)."""
        a = math.radians(angle)
        dx, dy = self.facing * math.cos(a), math.sin(a)
        length, grip = S.ONI_CLUB, S.ONI_CLUB_GRIP
        if self.images:
            # la imagen apunta hacia arriba (-90 grados en pantalla); pygame gira en sentido antihorario
            turned = pygame.transform.rotate(self.images["garrote"], -(math.degrees(math.atan2(dy, dx)) + 90))
            mid = (length - grip) / 2
            surface.blit(turned, (round(hand[0] + dx * mid - turned.get_width() / 2),
                                  round(hand[1] + dy * mid - turned.get_height() / 2)))
            return

        def point(along, across):
            return (hand[0] + dx * along - dy * across, hand[1] + dy * along + dx * across)

        body = [point(-grip, -4), point(length * 0.3, -5), point(length * 0.55, -10), point(length - 5, -13),
                point(length, -6), point(length, 6), point(length - 5, 13), point(length * 0.55, 10),
                point(length * 0.3, 5), point(-grip, 4)]
        pygame.draw.polygon(surface, IRON, body)
        pygame.draw.polygon(surface, S.INK, body, 2)
        for k in (0.62, 0.76, 0.9):                                   # púas
            for side in (-1, 1):
                x, y = point(length * k, side * 12)
                pygame.draw.circle(surface, S.PAPER, (round(x), round(y)), 3)

    def _draw_figure(self, surface, cx, feet, pose, hand):
        """El Oni dibujado con figuras, mientras no estén sus imágenes."""
        f = self.facing

        def p(ahead, up):
            return (round(cx + f * ahead), round(feet - up))

        def limb(a, b, width):
            pygame.draw.line(surface, S.INK, p(*a), p(*b), width + 5)
            pygame.draw.line(surface, SKIN, p(*a), p(*b), width)
            pygame.draw.circle(surface, SKIN, p(*b), width // 2)

        def shape(color, points):
            pygame.draw.polygon(surface, color, [p(*q) for q in points])
            pygame.draw.polygon(surface, S.INK, [p(*q) for q in points], 3)

        def head(ahead, up):
            for da, du, r in ((-16, 6, 15), (-20, -10, 12), (-6, 16, 13)):          # melena blanca
                pygame.draw.circle(surface, S.PAPER, p(ahead + da, up + du), r)
                pygame.draw.circle(surface, S.INK, p(ahead + da, up + du), r, 2)
            pygame.draw.circle(surface, SKIN, p(ahead, up), 20)
            pygame.draw.circle(surface, S.INK, p(ahead, up), 20, 3)
            shape(S.PAPER, [(ahead - 2, up + 17), (ahead + 4, up + 36), (ahead + 10, up + 16)])      # cuerno
            pygame.draw.circle(surface, CLOTH, p(ahead + 9, up + 4), 5)
            pygame.draw.circle(surface, S.INK, p(ahead + 11, up + 4), 2)
            pygame.draw.line(surface, S.INK, p(ahead + 1, up + 12), p(ahead + 18, up + 8), 3)         # ceño
            shape(S.PAPER, [(ahead + 8, up - 10), (ahead + 12, up - 1), (ahead + 15, up - 10)])       # colmillo

        if pose == "caido":
            limb((-20, 14), (-70, 8), 20)
            shape(SKIN, [(-40, 4), (30, 4), (40, 26), (10, 40), (-34, 28)])
            shape(CLOTH, [(-44, 4), (-16, 4), (-18, 32), (-42, 24)])
            head(54, 20)
            limb((16, 26), hand, 14)
            return
        low = 30 if pose == "aturdido" else (8 if pose == "golpe" else 0)
        if pose == "salto":
            limb((-14, 54), (-36, 22), 20)
            limb((12, 54), (34, 28), 20)
        elif pose == "aturdido":
            limb((-14, 30), (-40, 6), 20)
            limb((12, 30), (30, 6), 20)
        else:
            limb((-14, 56 - low), (-28, 8), 20)
            limb((12, 56 - low), (28, 8), 20)
        lean = {"golpe": 12, "lanzar": 10, "aturdido": 16, "alzar": -6, "roca": -6}.get(pose, 0)
        shape(SKIN, [(-24, 50 - low), (24, 50 - low), (34 + lean, 100 - low), (16 + lean, 118 - low),
                     (-22 + lean, 116 - low), (-34 + lean, 96 - low)])
        pygame.draw.line(surface, SKIN_DARK, p(lean, 96 - low), p(lean // 2, 66 - low), 3)
        shape(CLOTH, [(-28, 62 - low), (28, 62 - low), (22, 36 - low), (2, 46 - low), (-24, 34 - low)])
        for k in (-16, -2, 12):                                          # rayas de piel de tigre
            pygame.draw.line(surface, S.INK, p(k, 60 - low), p(k + 5, 48 - low), 3)
        drop = 14 if pose == "aturdido" else 0
        head(18 + lean, 128 - low - drop)
        shoulder = (lean - 4, 100 - low)
        if pose == "roca":
            ahead, up = S.ONI_ROCK_HELD
            limb(shoulder, (ahead - 12, up - 12), 17)
            limb((shoulder[0] + 18, shoulder[1]), (ahead + 12, up - 12), 17)
        elif pose == "lanzar":
            limb(shoulder, S.ONI_ROCK_RELEASE, 17)
        else:
            limb(shoulder, hand, 17)
