"""Jefe del nivel 1: el Samurái Caído. Pelea en la arena del templo, al cruzar el torii.

Inteligencia: máquina de estados finita
  intro --(toca el suelo)--> land --> guard (camina) --> windup (aviso) --> slash | charge | leap | wave
  charge --(pasa de largo)--> brake --> recover      charge --(choca con la pared)--> stun
  slash | leap | wave --> recover --> guard          slash desviado u onda devuelta --> stun --> guard
  vida a la mitad --> roar (fase 2: más rápido)      sin vida --> dead

Regla del combate: mientras camina o avisa un ataque bloquea los golpes que le llegan de frente. Queda abierto
mientras ataca, mientras se recupera y cuando está aturdido (aturdido recibe el doble).

Física:
  Embestida: movimiento uniformemente acelerado, v = v + a * dt hasta la rapidez máxima.
  Salto: tiro parabólico que cae donde estaba el Ronin. Con tiempo de vuelo T fijo y la misma altura de salida y
         llegada:  v_y = -g * T / 2   y   v_x = (x_objetivo - x) / T
  Rugido: impulso radial (el mismo de la explosión del hinchado, sin daño).
  Ondas: las del suelo y la de ceniza están en projectile.py (la de ceniza se refleja con v' = v - 2 (v . n) n).
"""
import math
import random

import pygame
from pygame.math import Vector2

import settings as S
from combat import blast_push, rects_overlap, slash_hits_rect
from physics import move_toward, move_and_collide
from projectile import AshWave, Shockwave

POSES = ("guardia", "preparar", "embestida", "tajo", "onda", "apoyo", "caido")
SHIELDED = ("intro", "land", "roar")            # estados en los que nada lo hiere
GUARDED = ("guard", "windup")                  # estados en los que bloquea lo que le llega de frente


def load_boss_images():
    """{pose: imagen} del jefe, o None si faltan (se dibuja un rectángulo)."""
    try:
        return {p: pygame.image.load(str(S.SPRITES_DIR / "jefe" / f"{p}.png")).convert_alpha() for p in POSES}
    except (FileNotFoundError, pygame.error) as error:
        print(f"Aviso: no se pudieron cargar los sprites del jefe ({error}).")
        return None


class Boss:
    """El Samurái Caído. Otro jefe hereda de esta clase y cambia estos valores y sus ataques (ver oni.py)."""
    name = "SAMURÁI CAÍDO"
    victory = "Venciste al Samurái Caído"
    cue_height = 150                          # dónde se dibujan "!" y las estrellas, sobre los pies
    blast = None
    SIZE = S.BOSS_SIZE
    max_health = S.BOSS_HEALTH
    walk_speed = S.BOSS_WALK_SPEED            # (fase 1, fase 2)
    think_range = S.BOSS_THINK
    close = S.BOSS_CLOSE
    windup_times = S.BOSS_WINDUP
    recover_times = S.BOSS_RECOVER
    reflect_damage = S.WAVE_REFLECT_DAMAGE    # daño de su propio proyectil devuelto
    reflect_stun = S.BOSS_WAVE_STUN

    @staticmethod
    def load_images():
        return load_boss_images()

    def __init__(self, feet_x, floor_y, limits, images=None, rng=None):
        """`limits` = (x izquierda, x derecha) del interior de la arena, en px."""
        self.size = self.SIZE
        self.floor_y = floor_y
        self.limits = limits
        self.images = images
        self.rng = rng or random.Random()
        self.pos = Vector2(feet_x - self.size[0] / 2, floor_y - self.size[1] - S.BOSS_DROP_HEIGHT)
        self.vel = Vector2(0, 0)
        self.facing = -1
        self.health = self.max_health
        self.phase = 1
        self.state, self.state_time = "intro", 0.0
        self.attack = None                    # ataque que se está avisando, haciendo o recuperando
        self.history = []                     # últimos ataques (para no repetir tres veces el mismo)
        self.think = 0.0                      # s en guardia antes del próximo ataque
        self.stun_time = 0.0
        self.hit_done = False
        self.on_ground = self.hit_wall = False
        self.leap_target = None
        self.flash = 0.0
        self.block_push = 0.0                 # empuje pendiente al Ronin por un tajo bloqueado
        self.new_projectiles = []             # Game los recoge cada frame
        self.events = []                      # efectos visuales pendientes: ("spark" | "ring", (x, y))
        self.removable = False                # el cuerpo se queda
        self._waves = 0
        self._dt = 0.0

    # ------------------------------------------------------------------ consultas
    @property
    def rect(self):
        return (self.pos.x, self.pos.y, self.size[0], self.size[1])

    @property
    def center(self):
        return (self.pos.x + self.size[0] / 2, self.pos.y + self.size[1] / 2)

    @property
    def dead(self):
        return self.state == "dead"

    @property
    def can_be_hit(self):
        return not self.dead

    @property
    def finished(self):
        """Ya cayó y terminó de caer: se puede mostrar la victoria."""
        return self.dead and self.state_time >= S.BOSS_DEATH_TIME

    @property
    def slash_origin(self):
        return (self.center[0], self.pos.y + self.size[1] * 0.4)

    @property
    def contact_rect(self):
        """Caja que golpea al embestir (agazapado, más baja) o al caer del salto."""
        x, y, w, h = self.rect
        low = S.BOSS_CHARGE_LOW if self.state == "charge" else 0
        return (x, y + low, w, h - low)

    def duration(self, table, attack):
        """Aviso o recuperación de un ataque; en la fase 2 duran menos."""
        return table[attack] * (S.BOSS_PHASE2_SPEEDUP if self.phase == 2 else 1.0)

    # ------------------------------------------------------------------ cambios de estado
    def _set_state(self, name):
        self.state, self.state_time = name, 0.0

    def _guard(self):
        self.think = self.rng.uniform(*self.think_range[self.phase - 1])
        self.attack = None
        self._set_state("guard")

    def _recover(self):
        self._set_state("recover")

    def _stun(self, seconds):
        self.stun_time = seconds
        self.vel.x = 0.0
        self._set_state("stun")

    def start_attack(self, attack):
        """Empieza el aviso de un ataque: "slash", "charge", "leap" o "wave"."""
        self.attack = attack
        self.history = (self.history + [attack])[-2:]
        self.leap_target = None
        self._set_state("windup")

    def choose_attack(self, gap):
        """De cerca, tajo o salto; de lejos, embestida, salto u onda. Nunca el mismo tres veces seguidas."""
        return self._pick({"slash": 7, "leap": 3} if gap <= self.close else {"charge": 7, "leap": 6, "wave": 7})

    def _pick(self, options):
        """Elige al azar según los pesos, sin repetir un ataque por tercera vez seguida."""
        if len(self.history) == 2 and self.history[0] == self.history[1]:
            options.pop(self.history[0], None)
        names = list(options)
        return self.rng.choices(names, weights=[options[n] for n in names])[0]

    def _begin(self, level, player):
        """Termina el aviso: empieza el ataque."""
        self.hit_done = False
        if self.attack == "leap":
            half = self.size[0] / 2
            self.leap_target = min(max(player.center[0], self.limits[0] + half), self.limits[1] - half)
            self.vel.update((self.leap_target - self.center[0]) / S.BOSS_LEAP_TIME, -level.gravity * S.BOSS_LEAP_TIME / 2)
            self.on_ground = False
        elif self.attack == "wave":
            self._waves = 0
        self._set_state(self.attack)

    # ------------------------------------------------------------------ daño
    def damage(self, amount, from_x):
        """Golpe cuerpo a cuerpo desde `from_x`. Devuelve True si le hizo daño (en guardia lo bloquea y empuja)."""
        if self.dead:
            return False
        if self._blocks(from_x):
            if self.state == "guard":
                self.block_push = math.copysign(S.BOSS_BLOCK_PUSH, from_x - self.center[0])
            return False
        return self._hurt(amount)

    def _blocks(self, from_x):
        front = (from_x - self.center[0]) * self.facing >= 0
        if self.state in SHIELDED or (self.state in GUARDED and front):
            self.events.append(("spark", (self.center[0] + self.facing * self.size[0] / 2, self.slash_origin[1])))
            return True
        return False

    def on_shot(self, shot):
        """Le llega un proyectil del Ronin. Devuelve True si lo bloqueó."""
        if getattr(shot, "reflected", False):                # su propia onda devuelta: no hay guardia que valga
            if self.state in SHIELDED:
                return True
            self._hurt(self.reflect_damage)
            if self.state not in ("dead", "roar"):
                self._stun(self.reflect_stun)
            return False
        from_x = self.center[0] - math.copysign(100.0, shot.vel.x)       # de dónde viene
        if self._blocks(from_x):
            return True
        self._hurt(shot.damage)
        return False

    def _hurt(self, amount):
        if self.state == "stun":
            amount *= 2
        self.health = max(0, self.health - amount)
        self.flash = 0.15
        self.events.append(("spark", (self.center[0], self.slash_origin[1])))
        if self.health == 0:
            self.vel.x = 0.0
            self._set_state("dead")
        elif self.phase == 1 and self.health <= self.max_health // 2:
            self.phase = 2
            self.vel.x = 0.0
            self.attack = None
            self.hit_done = False
            self._set_state("roar")
        return True

    # ------------------------------------------------------------------ actualización
    def update(self, dt, level, player):
        self._dt = dt
        self.state_time += dt
        self.flash = max(0.0, self.flash - dt)
        if self.block_push:
            if not player.dead and player.action != "dash":
                player.vel.x = self.block_push
            self.block_push = 0.0
        self._state_logic(level, player)

        vy_prev = self.vel.y
        self.vel.y = min(self.vel.y + level.gravity * dt, S.MAX_FALL_SPEED)
        self.on_ground, self.hit_wall, _ = move_and_collide(self.pos, self.vel, self.size, level.solids, dt, vy_prev)
        self._after_move(player)

    def _state_logic(self, level, player):
        dt = self._dt
        state = self.state
        dx = player.center[0] - self.center[0]
        gap = abs(dx) - (self.size[0] + player.size[0]) / 2
        stop = S.GROUND_FRICTION * dt
        if state == "guard":
            if player.dead:
                self.vel.x = move_toward(self.vel.x, 0.0, stop)
                return
            if dx:
                self.facing = 1 if dx > 0 else -1
            speed = self.walk_speed[self.phase - 1] if gap > self.close * 0.5 else 0.0
            self.vel.x = move_toward(self.vel.x, self.facing * speed, S.WALKER_ACCEL * dt)
            self.think -= dt
            if self.think <= 0 or (gap <= self.close and self.state_time >= 0.35):
                self.start_attack(self.choose_attack(gap))
            return
        if state in ("charge", "leap"):
            if state == "charge":
                top = S.BOSS_CHARGE_SPEED[self.phase - 1]
                self.vel.x = move_toward(self.vel.x, self.facing * top, S.BOSS_CHARGE_ACCEL * dt)
                if dx * self.facing < -S.BOSS_CHARGE_PASS:
                    self._set_state("brake")
            else:                                            # salto: v_x constante, sin pasarse de la marca
                left = self.leap_target - self.center[0]
                if abs(self.vel.x * dt) > abs(left):
                    self.vel.x = left / dt
            return
        self.vel.x = move_toward(self.vel.x, 0.0, stop)
        if state == "land":
            if self.state_time >= S.BOSS_INTRO_TIME:
                self._guard()
        elif state == "windup":
            length = self.duration(self.windup_times, self.attack)
            if dx and self.state_time < length * 0.7:        # al final del aviso ya no puede cambiar de lado
                self.facing = 1 if dx > 0 else -1
            if self.state_time >= length:
                self._begin(level, player)
        elif state == "slash":
            self._slash(player)
            if self.state == "slash" and self.state_time >= S.BOSS_SLASH_TIME:
                self._recover()
        elif state == "wave":
            self._release_waves()
        elif state == "brake":
            if abs(self.vel.x) < 1:
                self._recover()
        elif state == "recover":
            if self.state_time >= self.duration(self.recover_times, self.attack):
                self._guard()
        elif state == "stun":
            if self.state_time >= self.stun_time:
                self._guard()
        elif state == "roar":
            if not self.hit_done and self.state_time >= 0.3:
                self.hit_done = True
                self.events.append(("ring", (self.center[0], self.center[1])))
                push = blast_push(self.center, player.center, S.BOSS_ROAR_RADIUS, S.BOSS_ROAR_PUSH)
                if push and not player.dead:
                    player.apply_impulse(push[0], push[1])
            if self.state_time >= S.BOSS_ROAR_TIME:
                self._guard()

    def _after_move(self, player):
        """Lo que depende de dónde quedó tras moverse: aterrizajes, choques y golpes con el cuerpo."""
        if self.state == "intro" and self.on_ground:
            self.events.append(("ring", (self.center[0], self.floor_y)))
            self._set_state("land")
        elif self.state == "charge":
            self._body_hit(player)
            if self.hit_wall:
                self.events.append(("ring", (self.center[0] + self.facing * self.size[0] / 2, self.center[1])))
                self._stun(S.BOSS_WALL_STUN)
        elif self.state == "brake":
            if self.hit_wall:
                self.vel.x = 0.0
        elif self.state == "leap":
            self._body_hit(player)
            if self.on_ground and self.state_time > 0.1:
                self.vel.x = 0.0
                x, y, w, h = self.rect
                for edge, direction in ((x, -1), (x + w, 1)):
                    self.new_projectiles.append(Shockwave(edge, y + h, direction))
                self.events.append(("ring", (self.center[0], y + h)))
                self.leap_target = None
                self._recover()

    def _body_hit(self, player):
        if not self.hit_done and not player.dead and rects_overlap(self.contact_rect, player.rect) \
                and player.take_damage(self.center[0]):
            self.hit_done = True

    def _slash(self, player):
        if self.hit_done or player.dead or not slash_hits_rect(
                self.slash_origin, self.facing, player.rect, S.BOSS_SLASH_REACH, S.BOSS_SLASH_ARC):
            return
        if player.parry_active and player.facing * (self.center[0] - player.center[0]) > 0:
            self.hit_done = player.parry_reflected = True    # chocan las katanas: el jefe queda aturdido
            self.events.append(("spark", ((self.center[0] + player.center[0]) / 2, player.slash_origin[1])))
            self._stun(S.BOSS_PARRY_STUN)
        elif player.take_damage(self.center[0]):
            self.hit_done = True

    def _release_waves(self):
        """Una onda alta; en la fase 2, además una baja un momento después."""
        total = 1 if self.phase == 1 else 2
        if self._waves < total and self.state_time >= self._waves * S.WAVE_GAP:
            height = (S.WAVE_HIGH, S.WAVE_LOW)[self._waves]
            x = self.center[0] + self.facing * (self.size[0] / 2 + 24)
            x = min(max(x, self.limits[0] + 12), self.limits[1] - 12)
            self.new_projectiles.append(
                AshWave(x, self.floor_y - height, self.facing * S.WAVE_SPEED[self.phase - 1]))
            self._waves += 1
        if self._waves == total and self.state_time >= (total - 1) * S.WAVE_GAP + 0.2:
            self._recover()

    # ------------------------------------------------------------------ dibujo
    @property
    def pose(self):
        """Nombre de la imagen que corresponde al estado."""
        state, attack = self.state, self.attack
        if state == "windup":
            return "tajo" if attack == "wave" else "preparar"
        if state == "recover":
            return {"slash": "preparar", "wave": "onda"}.get(attack, "apoyo")
        if state == "leap":
            return "embestida" if self.vel.y < 0 else "tajo"
        if state == "dead":
            return "apoyo" if self.state_time < 0.7 else "caido"
        return {"intro": "preparar", "land": "apoyo", "guard": "guardia", "slash": "tajo", "charge": "embestida",
                "brake": "preparar", "wave": "onda", "stun": "apoyo", "roar": "tajo"}[state]

    def draw(self, surface, camera):
        cx = self.center[0] - camera.x
        feet = self.pos.y + self.size[1] - camera.y
        t = self.state_time
        shake = bob = 0
        if self.state == "guard":
            bob = -abs(math.sin(t * 7)) * 3 if abs(self.vel.x) > 20 else math.sin(t * 3)
        elif self.state == "stun":
            shake = math.sin(t * 9) * 3
        elif self.state in ("windup", "roar") or self.flash > 0:
            shake = 2 if int(t * 30) % 2 else -2
        if self.leap_target is not None:                       # marca de dónde va a caer
            self._draw_marker(surface, self.leap_target - camera.x, self.floor_y - camera.y)
        if self.images:
            image = self.images[self.pose]
            if self.facing < 0:
                image = pygame.transform.flip(image, True, False)
            surface.blit(image, (round(cx - S.BOSS_FRAME[0] / 2 + shake), round(feet - S.BOSS_FEET_Y + bob)))
        else:
            pygame.draw.rect(surface, (90, 60, 60), (round(self.pos.x - camera.x), round(self.pos.y - camera.y),
                                                     *self.size))
        self._draw_cues(surface, cx, feet, t)

    def _draw_marker(self, surface, x, y):
        points = [(x + 34 * math.cos(k * math.pi / 8), y - 1 + 6 * math.sin(k * math.pi / 8)) for k in range(16)]
        pygame.draw.polygon(surface, S.RED, points, 2)

    def _draw_cues(self, surface, cx, feet, t):
        """Avisos dibujados encima: "!" al preparar, ceniza o polvo según el ataque y estrellas al aturdirse."""
        head = feet - self.cue_height
        if self.state == "windup":
            pygame.draw.rect(surface, S.RED, (round(cx) - 3, round(head) - 14, 7, 18))
            pygame.draw.rect(surface, S.RED, (round(cx) - 3, round(head) + 8, 7, 6))
            if self.attack == "wave":
                r = 4 + 12 * min(1.0, t / self.duration(S.BOSS_WINDUP, "wave"))
                at = (round(cx + self.facing * 44), round(feet - S.WAVE_HIGH))
                pygame.draw.circle(surface, S.INK, at, round(r))
                pygame.draw.circle(surface, S.RED, at, round(r), 2)
            elif self.attack == "charge":
                for k in range(4):
                    p = (t * 3 + k / 4) % 1.0
                    pygame.draw.circle(surface, S.GREY, (round(cx - self.facing * (30 + 40 * p)),
                                                         round(feet - 4 - 10 * p)), max(2, round(7 * (1 - p))))
        elif self.state == "stun":
            for k in range(3):                                 # estrellas girando: theta = omega * t + k * 120 grados
                a = t * 6 + k * 2 * math.pi / 3
                at = (round(cx + 28 * math.cos(a)), round(head + 12 + 7 * math.sin(a)))
                pygame.draw.circle(surface, S.PAPER, at, 5)
                pygame.draw.circle(surface, S.RED, at, 3)
