"""El Ronin: movimiento, salto, agacharse, dash, acciones de combate y animación.

Ecuaciones usadas (por frame, con dt en segundos):
  v.x  -> se acerca a (dirección * RUN_SPEED) con aceleración; sin input, frena con fricción
  v.y += g * dt                 (gravedad, con velocidad terminal)
  pos  += v * dt                (en move_and_collide, por ejes y con subpasos; en Y con la velocidad promedio)
  dash -> v = dirección * DASH_SPEED durante 0,15 s; después la inercia se disipa con la fricción
          con W + A/D la dirección es la diagonal (±1, -1)/raiz(2) y la rapidez DASH_DIAGONAL_SPEED

Las acciones (attack, parry, throw, dash, hurt, death) duran lo mismo que su animación (S.ACTION_TIME).
- attack: el arco del tajo hiere a los enemigos durante una ventana corta (ver combat.py).
- throw: suelta un shuriken a mitad de la animación.
- attack, throw y parry también se pueden hacer agachado: la postura se decide al empezar y se mantiene.
- parry: durante una ventana corta devuelve las flechas que tocan la hoja hacia el cursor (ley de reflexión);
  si no toca ninguna, queda inutilizable un tiempo.

Provisiones: los shuriken se gastan (se reponen con estuches; en el modo pruebas no se acaban).

Técnicas (se aprenden con los pergaminos del mapa):
- contragolpe: tras un desvío certero hay una ventana en la que el siguiente tajo hace más daño.
- descendente (S + ataque en el aire): cae en picada con la hoja hacia abajo. El daño crece con la energía cinética
  del impacto, Ec = 1/2 m v^2, donde v^2 = v0^2 + 2 g h: mientras más alto se empieza, más fuerte se pega.
"""
from dataclasses import dataclass

import math

import pygame

from nucleo import settings as S
from personajes.entity import Entity
from nucleo.physics import move_toward, move_and_collide, overlaps
from objetos.projectile import Rock, Shuriken


@dataclass
class InputState:
    """Intención del jugador en este frame (separada del teclado para poder probar la física)."""
    move_x: int = 0              # -1 izquierda, 0 quieto, 1 derecha
    jump_pressed: bool = False   # se pulsó saltar en este frame
    jump_held: bool = False      # el botón de salto sigue presionado
    crouch: bool = False         # agacharse (mantener)
    attack_pressed: bool = False
    parry_pressed: bool = False
    throw_pressed: bool = False
    dash_pressed: bool = False
    dash_up: bool = False        # W/flecha arriba mantenida: con A/D el dash sale en diagonal hacia arriba
    aim: tuple = None            # dirección del desvío (mouse o WASD con K); None = hacia donde mira. No gira al Ronin


class Player(Entity):
    mass = S.PLAYER_MASS

    def __init__(self, x, y):
        super().__init__(x, y, S.PLAYER_SIZE)
        self.facing = 1
        self.jumping = False
        self.crouching = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.action = None            # None, attack, parry, throw, dash, hurt o death
        self.action_time = 0.0
        self.dash_cooldown = 0.0
        self.dash_dir = (1.0, 0.0)    # dirección unitaria del dash en curso
        self.dash_speed = S.DASH_SPEED
        self.animator = None          # lo asigna Game cuando están cargados los sprites
        self._restart_anim = False
        self.health = S.PLAYER_MAX_HEALTH
        self.iframes = 0.0            # invulnerabilidad tras un golpe
        self.slash_hits = set()       # enemigos ya golpeados por el tajo en curso
        self.parry_aim = (1.0, 0.0)   # hacia dónde se devuelven los proyectiles
        self.parry_reflected = False
        self.parry_lock = 0.0         # s que queda inutilizable el desvío tras fallar
        self.ride_vel = (0.0, 0.0)    # velocidad de la plataforma móvil que lo lleva (px/s); se suma al saltar
        self.new_projectiles = []     # shurikens recién lanzados; World los recoge cada frame
        self.shurikens = S.SHURIKEN_START
        self.infinite_shurikens = False   # modo pruebas
        self.techniques = set()
        self.counter_time = 0.0       # s que queda para aprovechar el contragolpe
        self.empowered = False        # el tajo en curso es un contragolpe
        self.plunge_hang = 0.0        # s suspendido antes de caer en picada
        self.plunge_cooldown = 0.0
        self.landing = None           # (x, y de los pies, rapidez) del corte que acaba de tocar el suelo
        self.impacts = []             # golpes del corte descendente (punto, rapidez, daño), para depuración
        self.reflections = []         # desvíos recién hechos (punto, v antes, normal, v después), para depuración
        self._thrown = False

    # ------------------------------------------------------------------ consultas
    @property
    def state(self):
        """Nombre de la animación a mostrar."""
        if self.action:
            if self.action == "plunge_land":
                return "plunge_land"
            if self.crouching and self.action in S.CROUCH_ACTIONS:
                return "crouch_" + self.action
            return self.action
        if self.crouching:
            return "crouch_walk" if abs(self.vel.x) > 20 else "crouch"
        if not self.on_ground:
            return "jump" if self.vel.y < 0 else "fall"
        if abs(self.vel.x) > 20:
            return "run"
        return "idle"

    @property
    def invulnerable(self):
        return self.action in ("dash", "hurt", "death")

    @property
    def dead(self):
        return self.action == "death"

    # ------------------------------------------------------------------ acciones
    def start_action(self, name):
        self.action = name
        self.action_time = S.ACTION_TIME[name]
        self._restart_anim = True
        self._thrown = False
        self.slash_hits = set()
        self.parry_reflected = False
        self.empowered = False
        if name in S.ACTION_SOUNDS:
            self.play(S.ACTION_SOUNDS[name])
        if name == "attack" and self.counter_time > 0:
            self.empowered, self.counter_time = True, 0.0
            self.play("tajo_contra")
        elif name == "hurt":
            self.counter_time = 0.0

    def hurt(self, source_x=None):
        """Animación de golpe con knockback: se aleja de `source_x` (o hacia atrás si no se indica)."""
        if self.dead or self.action == "hurt":
            return                                   # un golpe en curso no se reinicia ni se encadena
        self.start_action("hurt")
        away = -self.facing if source_x is None else (1 if self.center[0] >= source_x else -1)
        self.vel.update(away * S.HURT_KNOCKBACK[0], S.HURT_KNOCKBACK[1])

    def take_damage(self, source_x=None, amount=1):
        """Pierde `amount` corazones (si no es invulnerable). Devuelve True si el golpe contó."""
        if self.dead or self.invulnerable or self.iframes > 0:
            return False
        self.health -= amount
        self.iframes = S.PLAYER_IFRAMES
        if self.health <= 0:
            self.health = 0
            self.die()
        else:
            self.hurt(source_x)
        return True

    @property
    def slash_active(self):
        """El arco del tajo hiere solo durante una ventana corta del ataque."""
        if self.action != "attack":
            return False
        t = S.ACTION_TIME["attack"] - self.action_time
        return S.SLASH_WINDOW[0] <= t <= S.SLASH_WINDOW[1]

    @property
    def slash_damage(self):
        return S.COUNTER_DAMAGE if self.empowered else 1

    def parried(self):
        """El desvío en curso tocó algo: no queda bloqueado y, con la técnica, se abre el contragolpe."""
        self.parry_reflected = True
        if "contragolpe" in self.techniques:
            self.counter_time = S.COUNTER_WINDOW
            self.play("contra")

    # ------------------------------------------------------------------ corte descendente
    @property
    def plunge_active(self):
        return self.action == "plunge" and self.plunge_hang <= 0

    @property
    def plunge_zone(self):
        """Caja de la hoja bajo los pies."""
        w, h = S.PLUNGE_BLADE
        return (self.pos.x + self.size[0] / 2 - w / 2, self.pos.y + self.size[1] - 14, w, h + 14)

    def plunge_damage(self, speed):
        """Daño según la energía cinética del impacto comparada con la de referencia: 1 + (v / v_ref)^2, entero."""
        return min(S.PLUNGE_MAX_DAMAGE, 1 + int((speed / S.PLUNGE_REF_SPEED) ** 2))

    def bounce(self, from_x):
        """Rebota contra algo mucho más pesado (un jefe): la velocidad se invierte hacia arriba y hacia atrás."""
        away = 1 if self.center[0] >= from_x else -1
        self.action = None
        self.vel.update(away * S.PLUNGE_BOUNCE[0], S.PLUNGE_BOUNCE[1])
        self.iframes = max(self.iframes, S.PLUNGE_BOUNCE_IFRAMES)
        self.on_ground = self.jumping = False

    @property
    def parry_active(self):
        """La hoja devuelve proyectiles solo durante una ventana corta del desvío."""
        if self.action != "parry":
            return False
        t = S.ACTION_TIME["parry"] - self.action_time
        return S.PARRY_WINDOW[0] <= t <= S.PARRY_WINDOW[1]

    @property
    def parry_zone(self):
        w, h = S.PARRY_ZONE
        h = min(h, self.size[1])              # agachado, la hoja cubre menos altura
        x = self.pos.x + self.size[0] if self.facing > 0 else self.pos.x - w
        return (x, self.pos.y + self.size[1] - h, w, h)

    def reflect_projectile(self, shot):
        """Devuelve el proyectil hacia donde se apunta.

        Ley de reflexión: para que v' tenga la dirección apuntada `a` (y el mismo módulo que v), la hoja debe tener
        la normal n = (|v| a - v) / ||...||. Luego se aplica v' = v - 2 (v . n) n y se acelera un 25 %.
        """
        speed = math.hypot(shot.vel.x, shot.vel.y)
        ax, ay = self.parry_aim
        nx, ny = ax * speed - shot.vel.x, ay * speed - shot.vel.y
        length = math.hypot(nx, ny)
        if length < 1e-6:                          # ya viaja hacia donde se apunta: la hoja queda de canto
            nx, ny = -shot.vel.y / speed, shot.vel.x / speed
        else:
            nx, ny = nx / length, ny / length
        before = (shot.vel.x, shot.vel.y)
        shot.reflect(nx, ny)
        self.parried()
        self.reflections.append(((shot.pos.x, shot.pos.y), before, (nx, ny), (shot.vel.x, shot.vel.y),
                                 isinstance(shot, Rock)))
        self.play("desvio")

    @property
    def slash_origin(self):
        return (self.pos.x + self.size[0] / 2, self.pos.y + self.size[1] * S.SLASH_ORIGIN_Y)

    def die(self):
        if not self.dead:
            self.start_action("death")

    def respawn(self, spawn):
        self.size = S.PLAYER_SIZE
        self.crouching = False
        self.action = None
        self.dash_cooldown = 0.0
        self.dash_dir, self.dash_speed = (1.0, 0.0), S.DASH_SPEED
        self.iframes = S.PLAYER_IFRAMES
        self.pos.update(*spawn)
        self.vel.update(0, 0)
        self.facing = 1
        self.jumping = False
        self.coyote = self.jump_buffer = self.parry_lock = 0.0
        self.counter_time = self.plunge_cooldown = 0.0
        self.empowered = False
        self.landing = None
        self.ride_vel = (0.0, 0.0)

    def fall_out(self, spawn):
        """Caída al vacío: cuesta FALL_DAMAGE corazones (aunque sea invulnerable) y vuelve al inicio del nivel.
        Si se queda sin corazones, muere."""
        self.health = max(0, self.health - S.FALL_DAMAGE)
        if self.health == 0:
            self.die()
        else:
            self.play("herido")
            self.respawn(spawn)

    def apply_impulse(self, jx, jy):
        """Impulso de una onda expansiva. Si iba en dash, lo interrumpe: si no, el dash lo anularía."""
        if self.action in ("dash", "plunge"):
            self.action = None
            self.vel.update(0, 0)
        self.jumping = False                  # soltar el botón de salto no debe recortar el empuje
        super().apply_impulse(jx, jy)

    def crush(self, from_x):
        self.take_damage(from_x)

    def _tick_action(self, dt):
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        self.iframes = max(0.0, self.iframes - dt)
        self.parry_lock = max(0.0, self.parry_lock - dt)
        self.counter_time = max(0.0, self.counter_time - dt)
        self.plunge_cooldown = max(0.0, self.plunge_cooldown - dt)
        if self.action == "throw" and not self._thrown and S.ACTION_TIME["throw"] - self.action_time >= S.THROW_RELEASE:
            self._thrown = True
            if not self.infinite_shurikens:
                self.shurikens = max(0, self.shurikens - 1)
            hx, hy = S.SHURIKEN_HAND_CROUCH if self.crouching else S.SHURIKEN_HAND
            self.new_projectiles.append(
                Shuriken(self.pos.x + self.size[0] / 2 + self.facing * hx, self.pos.y + self.size[1] + hy, self.facing))
            self.play("shuriken")
        if self.action and not self.dead:
            self.action_time -= dt
            if self.action_time <= 0:
                if self.action == "dash" and self.dash_dir[1] != 0:
                    k = S.DASH_DIAGONAL_EXIT_KEEP          # el dash diagonal no deja planeando: conserva una parte
                    self.vel.update(self.vel.x * k, self.vel.y * k)
                if self.action == "parry" and not self.parry_reflected:
                    self.parry_lock = S.PARRY_LOCKOUT      # el desvío no tocó nada: queda inutilizable un rato
                self.action = None

    def _begin_actions(self, inp):
        if self.action == "parry" and inp.attack_pressed and self.counter_time > 0:
            self.start_action("attack")                    # el contragolpe corta el desvío: sale de inmediato
            return
        if self.action is not None:
            return
        if inp.dash_pressed and self.dash_cooldown <= 0:
            self.start_action("dash")
            self.dash_cooldown = S.DASH_COOLDOWN
            if inp.dash_up and inp.move_x != 0:
                # diagonal: la dirección unitaria es (±1, -1) / raiz(2) (hacia arriba y hacia donde se pulsa)
                self.facing = 1 if inp.move_x > 0 else -1
                k = 1 / math.sqrt(2)
                self.dash_dir, self.dash_speed = (self.facing * k, -k), S.DASH_DIAGONAL_SPEED
            else:
                self.dash_dir, self.dash_speed = (float(self.facing), 0.0), S.DASH_SPEED
            self.vel.update(self.dash_dir[0] * self.dash_speed, self.dash_dir[1] * self.dash_speed)
        elif inp.attack_pressed and inp.crouch and not self.on_ground and "descendente" in self.techniques \
                and self.plunge_cooldown <= 0:
            self.start_action("plunge")
            self.plunge_hang, self.plunge_cooldown = S.PLUNGE_HANG, S.PLUNGE_COOLDOWN
            self.vel.update(self.vel.x * 0.3, 0.0)
            self.jumping = False
        elif inp.attack_pressed:
            self.start_action("attack")
        elif inp.parry_pressed and self.parry_lock <= 0:
            self.start_action("parry")
            aim = inp.aim
            if aim and (aim[0] or aim[1]):
                length = math.hypot(*aim)
                self.parry_aim = (aim[0] / length, aim[1] / length)   # solo cambia hacia dónde sale la flecha
            else:
                self.parry_aim = (float(self.facing), 0.0)
        elif inp.throw_pressed:
            if self.shurikens > 0 or self.infinite_shurikens:
                self.start_action("throw")
            else:
                self.play("vacio")

    # ------------------------------------------------------------------ agacharse
    def _resize(self, new_h):
        """Cambia el alto de la hitbox manteniendo fijos los pies."""
        self.pos.y += self.size[1] - new_h
        self.size = (self.size[0], new_h)

    def _can_stand(self, level):
        new_y = self.pos.y + self.size[1] - S.PLAYER_SIZE[1]
        return not any(overlaps(self.pos.x, new_y, self.size[0], S.PLAYER_SIZE[1], r) for r in level.solids)

    def _update_crouch(self, inp, level):
        want = inp.crouch and self.on_ground and not inp.jump_pressed
        if self.action in S.CROUCH_ACTIONS:
            if self.action_time < S.ACTION_TIME[self.action]:
                return                        # ya empezó: la postura se mantiene hasta que termine
        elif self.action is not None:
            want = False                      # dash, golpe y muerte son de pie
        if want and not self.crouching:
            self._resize(S.PLAYER_CROUCH_H)
            self.crouching = True
        elif not want and self.crouching and self._can_stand(level):
            self._resize(S.PLAYER_SIZE[1])
            self.crouching = False

    # ------------------------------------------------------------------ actualización
    def update(self, dt, inp, level):
        self.infinite_shurikens = level.test_mode
        self._tick_action(dt)
        self._begin_actions(inp)
        self._update_crouch(inp, level)

        # --- Temporizadores de "perdón" para que el salto se sienta consistente ---
        self.coyote = S.COYOTE_TIME if self.on_ground else max(0.0, self.coyote - dt)
        self.jump_buffer = S.JUMP_BUFFER if inp.jump_pressed else max(0.0, self.jump_buffer - dt)

        # --- Horizontal: aceleración / fricción ---
        locked = self.action in ("dash", "hurt", "death", "plunge", "plunge_land")
        if self.action == "dash":
            self.vel.x = self.dash_dir[0] * self.dash_speed   # velocidad constante durante el impulso
        elif self.action == "plunge":                          # en picada solo se puede corregir un poco
            self.vel.x = move_toward(self.vel.x, inp.move_x * S.PLUNGE_DRIFT, S.AIR_ACCEL * dt)
        else:
            if self.on_ground:
                grip = level.grip_under(self.rect)          # el hielo baja el agarre
                accel = S.GROUND_ACCEL * grip
                friction = S.GROUND_FRICTION * grip
            else:
                accel, friction = S.AIR_ACCEL, S.AIR_DRAG
            if inp.move_x != 0 and not locked:
                mult = S.CROUCH_SPEED_MULT if self.crouching else (S.ACTION_SPEED_MULT if self.action else 1.0)
                if self.on_ground and level.on_mud(self.rect):
                    mult *= S.MUD_SPEED_MULT                 # el lodo frena la marcha
                self.vel.x = move_toward(self.vel.x, inp.move_x * S.RUN_SPEED * mult, accel * dt)
                if self.action is None:
                    self.facing = inp.move_x
            else:
                self.vel.x = move_toward(self.vel.x, 0.0, friction * dt)

        # --- Salto ---
        can_jump = not locked and not self.crouching
        if can_jump and self.jump_buffer > 0 and self.coyote > 0:
            self.vel.y = -S.JUMP_SPEED * (S.MUD_JUMP_MULT if level.on_mud(self.rect) else 1.0)   # en lodo se salta menos
            self.vel.x += self.ride_vel[0]                 # momentum: conserva la velocidad de la plataforma
            self.vel.y += self.ride_vel[1]
            self.jumping = True
            self.jump_buffer = self.coyote = 0.0
            self.play("salto")
        if self.jumping and not inp.jump_held and self.vel.y < 0:
            self.vel.y *= S.JUMP_CUT       # soltar antes = salto más corto
            self.jumping = False

        # --- Gravedad (el dash es un impulso en línea recta, sin caída) ---
        if self.action == "dash":
            self.vel.y = vy_prev = self.dash_dir[1] * self.dash_speed
        elif self.action == "plunge" and self.plunge_hang > 0:
            self.plunge_hang -= dt
            self.vel.y = vy_prev = 0.0
            if self.plunge_hang <= 0:
                self.vel.y = vy_prev = S.PLUNGE_SPEED
        else:
            vy_prev = self.vel.y
            self.vel.y = min(self.vel.y + level.gravity * dt, S.MAX_FALL_SPEED)

        # --- Mover y resolver colisiones ---
        fall_speed = self.vel.y
        self.on_ground, _, _ = move_and_collide(self.pos, self.vel, self.size, level.solids, dt, vy_prev)
        if self.on_ground:
            self.jumping = False
            if self.plunge_active:                             # el corte llega al suelo
                self.landing = (self.center[0], self.pos.y + self.size[1], fall_speed)
                cut = self.slash_hits                          # los ya cortados no reciben además la sacudida
                self.start_action("plunge_land")
                self.slash_hits = cut
                self.vel.x = 0.0
                self.play("golpe_suelo")

        # --- Caída al vacío ---
        if self.pos.y > level.height + 300 and not self.dead:
            self.fall_out(level.spawn)

        # --- Animación (la velocidad del ciclo de carrera sigue a la velocidad real) ---
        if self.animator:
            self.animator.play(self.state, restart=self._restart_anim)
            self._restart_anim = False
            if self.state == "run":
                run_speed = max(0.6, abs(self.vel.x) / S.RUN_SPEED)
            elif self.state == "crouch_walk":      # el paso agachado sigue a la velocidad real (más lenta)
                run_speed = max(0.5, abs(self.vel.x) / (S.RUN_SPEED * S.CROUCH_SPEED_MULT))
            else:
                run_speed = 1.0
            self.animator.update(dt, run_speed)

    # ------------------------------------------------------------------ dibujo
    def draw(self, surface, camera):
        if self.iframes > 0 and not self.dead and int(self.iframes * 20) % 2 == 0:
            return                       # parpadea mientras es invulnerable
        if self.animator is None:
            self._draw_placeholder(surface, camera)
            return
        frame = self.animator.frame
        if self.facing < 0:
            frame = pygame.transform.flip(frame, True, False)
        x = self.pos.x + self.size[0] / 2 - S.SPRITE_FRAME / 2 - camera.x
        y = self.pos.y + self.size[1] - S.SPRITE_FEET_Y - camera.y
        surface.blit(frame, (round(x), round(y)))
        self._draw_technique(surface, camera)

    def _draw_technique(self, surface, camera):
        """Efectos de las técnicas: marca cuando el contragolpe está listo, tajo rojo y estela de la picada."""
        cx = self.center[0] - camera.x
        if self.counter_time > 0:                              # rombo que late sobre la cabeza
            y = self.pos.y - camera.y - 22
            r = 5 + 2 * math.sin(self.counter_time * 20)
            pygame.draw.polygon(surface, S.RED, [(cx, y - r * 1.5), (cx + r, y), (cx, y + r * 1.5), (cx - r, y)])
        if self.empowered and self.slash_active:
            ox, oy = self.slash_origin[0] - camera.x, self.slash_origin[1] - camera.y
            half = math.radians(S.SLASH_ARC / 2)
            for reach, color, width in ((S.SLASH_REACH + 6, S.RED, 6), (S.SLASH_REACH - 4, S.PAPER, 3)):
                arc = [(ox + self.facing * reach * math.cos(-half + k * half / 6),
                        oy + reach * math.sin(-half + k * half / 6)) for k in range(13)]
                pygame.draw.lines(surface, color, False, arc, width)
        if self.plunge_active:
            top = self.pos.y - camera.y - 6
            for dx, length in ((-14, 34), (0, 52), (14, 28)):
                pygame.draw.line(surface, S.PAPER, (cx + dx, top - length), (cx + dx, top), 3)
                pygame.draw.line(surface, S.BLUE, (cx + dx + 2, top - length + 6), (cx + dx + 2, top), 1)

    def _draw_placeholder(self, surface, camera):
        """Dibujo provisional con rectángulos, por si faltan los sprites."""
        x = int(self.pos.x - camera.x)
        y = int(self.pos.y - camera.y)
        w, h = self.size
        pygame.draw.rect(surface, S.INK, (x, y, w, h))
        pygame.draw.rect(surface, S.RED, (x, y + 6, w, 6))
