"""Base de los jefes: lo que el Samurái Caído (samurai.py) y el Oni (oni.py) hacen igual.

Inteligencia: máquina de estados finita
  intro --(toca el suelo)--> land --> guard (camina) --> windup (aviso) --> [ataque propio o leap] --> recover --> guard
  desvío o proyectil devuelto --> stun --> guard
  vida a la mitad --> roar (fase 2: más rápido)                          sin vida --> dead

Regla del combate: mientras camina o avisa un ataque bloquea los golpes que le llegan de frente. Queda abierto
mientras ataca, mientras se recupera y cuando está aturdido (aturdido recibe el doble).

El corte descendente del Ronin cae desde arriba: atraviesa la guardia, pero ahí quita solo un punto.

Física común:
  Salto: tiro parabólico que cae donde estaba el Ronin. Con tiempo de vuelo T fijo y la misma altura de salida y
         llegada:  v_y = -g * T / 2   y   v_x = (x_objetivo - x) / T. Al aterrizar salen dos ondas por el suelo.
  Rugido: impulso radial (el mismo de la explosión del hinchado, sin daño).

Cada jefe define sus datos (atributos de clase), choose_attack, _attack_logic, pose y _draw_body.
"""
import math
import random

import pygame

from nucleo import settings as S
from mundo.combat import blast_push, rects_overlap
from personajes.entity import Entity, tinted
from nucleo.physics import move_toward, move_and_collide
from objetos.projectile import Shockwave

SHIELDED = ("intro", "land", "roar")            # estados en los que nada lo hiere
GUARDED = ("guard", "windup")                  # estados en los que bloquea lo que le llega de frente


class Boss(Entity):
    """Jefe genérico (no se usa solo: ver Samurai y Oni)."""
    name = victory = ""
    cue_height = 150                          # dónde se dibujan "!" y las estrellas, sobre los pies
    blast = None
    SIZE = FRAME = (0, 0)                     # hitbox y lienzo de cada pose
    FEET_Y = 0                                # fila del lienzo donde apoyan los pies
    max_health = 1
    walk_speed = (0.0, 0.0)                   # (fase 1, fase 2)
    think_range = ((1.0, 1.0), (1.0, 1.0))
    close = 0.0                               # px de separación desde los que usa su ataque cercano
    windup_times = recover_times = {}
    reflect_damage = 1                        # daño de su propio proyectil devuelto
    reflect_stun = 1.0
    plunge_stun = 0.0                         # s que lo aturde un corte descendente mientras se recupera (0: nada)
    walk_bob = (7.0, 3.0)                     # balanceo al caminar: (rad/s, px)
    idle_bob = (3.0, 1.0)                     # balanceo quieto
    state_sounds = {"stun": "aturdido", "roar": "rugido", "dead": "jefe_cae"}

    @staticmethod
    def load_images():
        return None

    def __init__(self, feet_x, floor_y, limits, images=None, rng=None):
        """`limits` = (x izquierda, x derecha) del interior de la arena, en px."""
        super().__init__(feet_x - self.SIZE[0] / 2, floor_y - self.SIZE[1] - S.BOSS_DROP_HEIGHT, self.SIZE)
        self.floor_y = floor_y
        self.limits = limits
        self.images = images
        self.rng = rng or random.Random()
        self.facing = -1
        self.health = self.max_health
        self.phase = 1
        self.state, self.state_time = "intro", 0.0
        self.attack = None                    # ataque que se está avisando, haciendo o recuperando
        self.history = []                     # últimos ataques (para no repetir tres veces el mismo)
        self.think = 0.0                      # s en guardia antes del próximo ataque
        self.stun_time = 0.0
        self.hit_done = False
        self.hit_wall = False
        self.leap_target = None
        self.block_push = 0.0                 # empuje pendiente al Ronin por un tajo bloqueado
        self.new_projectiles = []             # World los recoge cada frame
        self.events = []                      # efectos visuales pendientes: ("spark" | "ring", (x, y))
        self.removable = False                # el cuerpo se queda
        self._dt = 0.0

    # ------------------------------------------------------------------ consultas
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
        """Caja que golpea con el cuerpo (al caer del salto)."""
        return self.rect

    def duration(self, table, attack):
        """Aviso o recuperación de un ataque; en la fase 2 duran menos."""
        return table[attack] * (S.BOSS_PHASE2_SPEEDUP if self.phase == 2 else 1.0)

    # ------------------------------------------------------------------ cambios de estado
    def _set_state(self, name):
        self.state, self.state_time = name, 0.0
        if name != "leap":
            self.leap_target = None           # la marca de caída solo existe mientras salta
        if name in self.state_sounds:
            self.play(self.state_sounds[name])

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
        """Empieza el aviso de un ataque."""
        self.attack = attack
        self.history = (self.history + [attack])[-2:]
        self._set_state("windup")

    def choose_attack(self, gap):
        """Qué ataque usar según la separación con el Ronin."""
        raise NotImplementedError

    def _pick(self, options):
        """Elige al azar según los pesos, sin repetir un ataque por tercera vez seguida."""
        if len(self.history) == 2 and self.history[0] == self.history[1]:
            options.pop(self.history[0], None)
        names = list(options)
        return self.rng.choices(names, weights=[options[n] for n in names])[0]

    def _begin(self, level, player):
        """Termina el aviso: empieza el ataque."""
        self.hit_done = False
        self._set_state(self.attack)
        if self.attack == "leap":
            half = self.size[0] / 2
            self.leap_target = min(max(player.center[0], self.limits[0] + half), self.limits[1] - half)
            self.vel.update((self.leap_target - self.center[0]) / S.BOSS_LEAP_TIME, -level.gravity * S.BOSS_LEAP_TIME / 2)
            self.on_ground = False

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

    def crush(self, from_x):
        self.damage(1, from_x)

    def on_plunge(self, amount, player):
        """Corte descendente. Desde arriba atraviesa su guardia (pero solo un poco); abierto, recibe todo el daño.
        Siempre rebota al Ronin: el jefe pesa mucho más."""
        if self.dead:
            return False
        if player.pos.y + player.size[1] > self.center[1]:       # no venía desde arriba: vale la regla normal
            self.damage(amount, player.center[0])
        elif self.state in SHIELDED:
            self.events.append(("spark", (player.center[0], self.pos.y)))
            self.play("bloqueo")
        else:
            opening = self.state == "recover"
            self._hurt(S.PLUNGE_GUARD_DAMAGE if self.state in GUARDED else amount)
            if opening and self.plunge_stun and self.state == "recover":     # el golpe en la cabeza lo deja viendo estrellas
                self._stun(self.plunge_stun)
        return True

    def on_shockwave(self, from_x):
        """A un jefe la sacudida del suelo no le hace nada."""

    def _blocks(self, from_x):
        front = (from_x - self.center[0]) * self.facing >= 0
        if self.state in SHIELDED or (self.state in GUARDED and front):
            self.events.append(("spark", (self.center[0] + self.facing * self.size[0] / 2, self.slash_origin[1])))
            self.play("bloqueo")
            return True
        return False

    def on_shot(self, shot):
        """Le llega un proyectil del Ronin. Devuelve True si lo bloqueó."""
        if shot.reflected:                                   # su propio ataque devuelto: no hay guardia que valga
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
        """Estados comunes. Los ataques propios de cada jefe van en _attack_logic."""
        dt = self._dt
        state = self.state
        if state == "guard":
            self._walk(player)
            return
        if state == "leap":                                  # salto: v_x constante, sin pasarse de la marca
            left = self.leap_target - self.center[0]
            if abs(self.vel.x * dt) > abs(left):
                self.vel.x = left / dt
            return
        self.vel.x = move_toward(self.vel.x, 0.0, S.GROUND_FRICTION * dt)
        if state == "land":
            if self.state_time >= S.BOSS_INTRO_TIME:
                self._guard()
        elif state == "windup":
            length = self.duration(self.windup_times, self.attack)
            dx = player.center[0] - self.center[0]
            if dx and self.state_time < length * 0.7:        # al final del aviso ya no puede cambiar de lado
                self.facing = 1 if dx > 0 else -1
            if self.state_time >= length:
                self._begin(level, player)
        elif state == "recover":
            if self.state_time >= self.duration(self.recover_times, self.attack):
                self._guard()
        elif state == "stun":
            if self.state_time >= self.stun_time:
                self._guard()
        elif state == "roar":
            self._roar(player)
        else:
            self._attack_logic(level, player)

    def _walk(self, player):
        """En guardia: se acerca al Ronin y, cuando toca, empieza un ataque."""
        dt = self._dt
        if player.dead:
            self.vel.x = move_toward(self.vel.x, 0.0, S.GROUND_FRICTION * dt)
            return
        dx = player.center[0] - self.center[0]
        gap = abs(dx) - (self.size[0] + player.size[0]) / 2
        if dx:
            self.facing = 1 if dx > 0 else -1
        speed = self.walk_speed[self.phase - 1] if gap > self.close * 0.5 else 0.0
        self.vel.x = move_toward(self.vel.x, self.facing * speed, S.BOSS_ACCEL * dt)
        self.think -= dt
        if self.think <= 0 or (gap <= self.close and self.state_time >= 0.35):
            self.start_attack(self.choose_attack(gap))

    def _roar(self, player):
        if not self.hit_done and self.state_time >= 0.3:
            self.hit_done = True
            self.events.append(("ring", (self.center[0], self.center[1])))
            push = blast_push(self.center, player.center, S.BOSS_ROAR_RADIUS, S.BOSS_ROAR_PUSH)
            if push and not player.dead:
                player.apply_impulse(push[0], push[1])
        if self.state_time >= S.BOSS_ROAR_TIME:
            self._guard()

    def _attack_logic(self, level, player):
        """Un paso de los ataques propios (también se llama en "intro" y "dead": ignorarlos)."""

    def _after_move(self, player):
        """Lo que depende de dónde quedó tras moverse: aterrizajes y golpes con el cuerpo."""
        if self.state == "intro" and self.on_ground:
            self.events.append(("ring", (self.center[0], self.floor_y)))
            self.play("golpe_suelo")
            self._set_state("land")
        elif self.state == "leap":
            self._body_hit(player)
            if self.on_ground and self.state_time > 0.1:
                self.vel.x = 0.0
                x, y, w, h = self.rect
                for edge, direction in ((x, -1), (x + w, 1)):
                    self.new_projectiles.append(Shockwave(edge, y + h, direction))
                self.events.append(("ring", (self.center[0], y + h)))
                self.play("golpe_suelo")
                self._recover()

    def _body_hit(self, player):
        if not self.hit_done and not player.dead and rects_overlap(self.contact_rect, player.rect) \
                and player.take_damage(self.center[0]):
            self.hit_done = True

    # ------------------------------------------------------------------ dibujo
    @property
    def pose(self):
        """Nombre de la imagen que corresponde al estado."""
        raise NotImplementedError

    def _wobble(self):
        """(temblor horizontal, balanceo vertical) del dibujo según el estado."""
        t = self.state_time
        shake = bob = 0
        if self.state == "guard":
            if abs(self.vel.x) > 20:
                bob = -abs(math.sin(t * self.walk_bob[0])) * self.walk_bob[1]
            else:
                bob = math.sin(t * self.idle_bob[0]) * self.idle_bob[1]
        elif self.state == "stun":
            shake = math.sin(t * 9) * 3
        elif self.state in ("windup", "roar") or self.flash > 0:
            shake = 2 if int(t * 30) % 2 else -2
        return shake, bob

    def draw(self, surface, camera):
        cx = self.center[0] - camera.x
        feet = self.pos.y + self.size[1] - camera.y
        if self.leap_target is not None:                       # marca de dónde va a caer
            self._draw_marker(surface, self.leap_target - camera.x, self.floor_y - camera.y)
        shake, bob = self._wobble()
        self._draw_body(surface, camera, cx, feet, shake, bob)
        self._draw_cues(surface, cx, feet, self.state_time)

    def _draw_body(self, surface, camera, cx, feet, shake, bob):
        raise NotImplementedError

    def _blit_pose(self, surface, image, cx, feet):
        """Dibuja una pose centrada en `cx` con los pies en `feet`, volteada y aclarada si corresponde."""
        if self.facing < 0:
            image = pygame.transform.flip(image, True, False)
        if self.flash > 0:
            image = tinted(image)
        surface.blit(image, (round(cx - self.FRAME[0] / 2), round(feet - self.FEET_Y)))

    def _draw_marker(self, surface, x, y):
        points = [(x + 34 * math.cos(k * math.pi / 8), y - 1 + 6 * math.sin(k * math.pi / 8)) for k in range(16)]
        pygame.draw.polygon(surface, S.RED, points, 2)

    def _draw_cues(self, surface, cx, feet, t):
        """Avisos dibujados encima: "!" al preparar un ataque y estrellas al aturdirse."""
        head = feet - self.cue_height
        if self.state == "windup":
            pygame.draw.rect(surface, S.RED, (round(cx) - 3, round(head) - 14, 7, 18))
            pygame.draw.rect(surface, S.RED, (round(cx) - 3, round(head) + 8, 7, 6))
            self._draw_windup(surface, cx, feet, t)
        elif self.state == "stun":
            for k in range(3):                                 # estrellas girando: theta = omega * t + k * 120 grados
                a = t * 6 + k * 2 * math.pi / 3
                at = (round(cx + 28 * math.cos(a)), round(head + 12 + 7 * math.sin(a)))
                pygame.draw.circle(surface, S.PAPER, at, 5)
                pygame.draw.circle(surface, S.RED, at, 3)

    def _draw_windup(self, surface, cx, feet, t):
        """Aviso extra propio de un ataque."""
