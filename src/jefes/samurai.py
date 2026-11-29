"""Jefe del nivel 1: el Samurái Caído. Pelea en la arena del templo, al cruzar el torii.

Lo común a los jefes (guardia, salto, rugido, daño) está en boss.py; aquí van sus ataques:
  windup (aviso) --> slash | charge | leap | wave
  charge --(pasa de largo)--> brake --> recover      charge --(choca con la pared)--> stun
  slash | leap | wave --> recover --> guard          slash desviado u onda devuelta --> stun --> guard

Física:
  Embestida: movimiento uniformemente acelerado, v = v + a * dt hasta la rapidez máxima.
  Ondas: la de ceniza está en projectile.py y se refleja con v' = v - 2 (v . n) n.
"""
import pygame

from nucleo import settings as S
from jefes.boss import Boss
from mundo.combat import slash_hits_rect
from nucleo.physics import move_toward
from objetos.projectile import AshWave

POSES = ("guardia", "preparar", "embestida", "tajo", "onda", "apoyo", "caido")


def load_samurai_images():
    """{pose: imagen} del jefe, o None si faltan (se dibuja un rectángulo)."""
    try:
        return {p: pygame.image.load(str(S.SPRITES_DIR / "jefe" / f"{p}.png")).convert_alpha() for p in POSES}
    except (FileNotFoundError, pygame.error) as error:
        print(f"Aviso: no se pudieron cargar los sprites del jefe ({error}).")
        return None


class Samurai(Boss):
    name = "SAMURÁI CAÍDO"
    victory = "Venciste al Samurái Caído"
    SIZE = S.SAMURAI_SIZE
    FRAME = S.SAMURAI_FRAME
    FEET_Y = S.SAMURAI_FEET_Y
    max_health = S.SAMURAI_HEALTH
    walk_speed = S.SAMURAI_WALK_SPEED
    think_range = S.SAMURAI_THINK
    close = S.SAMURAI_CLOSE
    windup_times = S.SAMURAI_WINDUP
    recover_times = S.SAMURAI_RECOVER
    reflect_damage = S.WAVE_REFLECT_DAMAGE
    reflect_stun = S.SAMURAI_WAVE_STUN
    state_sounds = dict(Boss.state_sounds, slash="tajo_jefe", charge="embestida")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._waves = 0                        # ondas ya lanzadas en este ataque

    @staticmethod
    def load_images():
        return load_samurai_images()

    @property
    def contact_rect(self):
        """Caja que golpea al embestir (agazapado, más baja) o al caer del salto."""
        x, y, w, h = self.rect
        low = S.SAMURAI_CHARGE_LOW if self.state == "charge" else 0
        return (x, y + low, w, h - low)

    def choose_attack(self, gap):
        """De cerca, tajo o salto; de lejos, embestida, salto u onda. Nunca el mismo tres veces seguidas."""
        return self._pick({"slash": 7, "leap": 3} if gap <= self.close else {"charge": 7, "leap": 6, "wave": 7})

    def _begin(self, level, player):
        self._waves = 0
        super()._begin(level, player)

    # ------------------------------------------------------------------ ataques
    def _state_logic(self, level, player):
        if self.state != "charge":
            super()._state_logic(level, player)
            return
        top = S.SAMURAI_CHARGE_SPEED[self.phase - 1]             # acelera sin la fricción de los otros estados
        self.vel.x = move_toward(self.vel.x, self.facing * top, S.SAMURAI_CHARGE_ACCEL * self._dt)
        if (player.center[0] - self.center[0]) * self.facing < -S.SAMURAI_CHARGE_PASS:
            self._set_state("brake")

    def _attack_logic(self, level, player):
        if self.state == "slash":
            self._slash(player)
            if self.state == "slash" and self.state_time >= S.SAMURAI_SLASH_TIME:
                self._recover()
        elif self.state == "wave":
            self._release_waves()
        elif self.state == "brake":
            if abs(self.vel.x) < 1:
                self._recover()

    def _after_move(self, player):
        if self.state == "charge":
            self._body_hit(player)
            if self.hit_wall:
                self.events.append(("ring", (self.center[0] + self.facing * self.size[0] / 2, self.center[1])))
                self.play("golpe_suelo")
                self._stun(S.SAMURAI_WALL_STUN)
        elif self.state == "brake":
            if self.hit_wall:
                self.vel.x = 0.0
        else:
            super()._after_move(player)

    def _slash(self, player):
        if self.hit_done or player.dead or not slash_hits_rect(
                self.slash_origin, self.facing, player.rect, S.SAMURAI_SLASH_REACH, S.SAMURAI_SLASH_ARC):
            return
        if player.parry_active and player.facing * (self.center[0] - player.center[0]) > 0:
            self.hit_done = True                             # chocan las katanas: el jefe queda aturdido
            player.parried()
            self.events.append(("spark", ((self.center[0] + player.center[0]) / 2, player.slash_origin[1])))
            player.play("desvio")
            self._stun(S.SAMURAI_PARRY_STUN)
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
                AshWave(x, self.floor_y - height, self.facing * S.WAVE_SPEED[self.phase - 1], 0.0))
            self.play("onda")
            self._waves += 1
        if self._waves == total and self.state_time >= (total - 1) * S.WAVE_GAP + 0.2:
            self._recover()

    # ------------------------------------------------------------------ dibujo
    @property
    def pose(self):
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

    def _draw_body(self, surface, camera, cx, feet, shake, bob):
        if self.images:
            self._blit_pose(surface, self.images[self.pose], cx + shake, feet + bob)
        else:
            pygame.draw.rect(surface, (90, 60, 60), (round(self.pos.x - camera.x), round(self.pos.y - camera.y),
                                                     *self.size))

    def _draw_windup(self, surface, cx, feet, t):
        """Ceniza que se junta antes de la onda, o polvo antes de la embestida."""
        if self.attack == "wave":
            r = 4 + 12 * min(1.0, t / self.duration(self.windup_times, "wave"))
            at = (round(cx + self.facing * 44), round(feet - S.WAVE_HIGH))
            pygame.draw.circle(surface, S.INK, at, round(r))
            pygame.draw.circle(surface, S.RED, at, round(r), 2)
        elif self.attack == "charge":
            for k in range(4):
                p = (t * 3 + k / 4) % 1.0
                pygame.draw.circle(surface, S.GREY, (round(cx - self.facing * (30 + 40 * p)),
                                                     round(feet - 4 - 10 * p)), max(2, round(7 * (1 - p))))
