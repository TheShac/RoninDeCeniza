"""Ayuda para las pruebas del jefe: una arena plana y un combate que avanza cuadro a cuadro, sin dibujar."""
import contextlib
import io
import random
import tempfile
from pathlib import Path

import settings as S
from boss import Boss
from combat import resolve_combat
from level import Level
from player import Player, InputState

DT = 1 / 60
ANCHO = 30                       # casillas: una pantalla, como la arena del nivel 1
SUELO = 15 * S.TILE


def arena():
    filas = ["#" + "." * (ANCHO - 2) + "#"] * 15 + ["#" * ANCHO] * 2
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "arena.txt"
        ruta.write_text("\n".join(filas), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            return Level(ruta)


class Pelea:
    """El jefe con los pies en `x_jefe` y el Ronin en `x_ronin` (px, centro), mirándose."""

    def __init__(self, x_jefe=700, x_ronin=300, semilla=1, estado="guard"):
        self.nivel = arena()
        self.jefe = Boss(x_jefe, SUELO, (S.TILE, (ANCHO - 1) * S.TILE), rng=random.Random(semilla))
        self.ronin = Player(x_ronin - S.PLAYER_SIZE[0] / 2, SUELO - S.PLAYER_SIZE[1])
        self.ronin.on_ground = True
        self.ronin.facing = 1 if x_jefe > x_ronin else -1
        self.tiros = []
        self.cuadro = 0
        if estado == "guard":
            self.jefe.pos.y = SUELO - self.jefe.size[1]
            self.jefe.on_ground = True
            self.jefe.facing = -self.ronin.facing
            self.jefe.state, self.jefe.think = "guard", 99.0

    def paso(self, entrada=None):
        self.ronin.update(DT, entrada or InputState(), self.nivel)
        self.tiros += self.ronin.new_projectiles
        self.ronin.new_projectiles.clear()
        for tiro in self.tiros:
            tiro.update(DT, self.nivel)
        resolve_combat(self.ronin, [self.jefe], self.tiros, self.nivel.solids)
        self.jefe.update(DT, self.nivel, self.ronin)
        self.tiros += self.jefe.new_projectiles
        self.jefe.new_projectiles.clear()
        self.tiros = [t for t in self.tiros if t.alive]
        self.cuadro += 1

    def avanzar(self, segundos, entrada=None):
        """`entrada` es una función (pelea) -> InputState, o None para no tocar nada."""
        for _ in range(round(segundos / DT)):
            self.paso(entrada(self) if entrada else None)

    @property
    def separacion(self):
        """px libres entre la caja del jefe y la del Ronin."""
        return abs(self.jefe.center[0] - self.ronin.center[0]) - (self.jefe.size[0] + self.ronin.size[0]) / 2


# ---------------------------------------------------------------------- jugadores automáticos
def cuidadoso(p):
    """Juega como alguien que ya aprendió la pelea: esquiva cada ataque, desvía el tajo y pega solo a boca abierta."""
    j, r = p.jefe, p.ronin
    cx = r.center[0]
    dx = j.center[0] - cx; hacia = 1 if dx >= 0 else -1
    sep = p.separacion
    for t in p.tiros:                                  # peligros en vuelo
        if not t.friendly:
            d = cx - t.pos.x
            if (d * t.vel.x > 0 and abs(d) < 120) or abs(d) < 40:
                alto = SUELO - (t.rect[1] + t.rect[3]) > 30
                if alto: return InputState(crouch=True)
                if abs(d) < 80: return InputState(jump_pressed=r.on_ground, jump_held=True)
                return InputState()
    if not r.on_ground: return InputState(jump_held=True)
    lado = -hacia
    if cx < 130: lado = 1
    if cx > ANCHO * 32 - 130: lado = -1
    if j.state == "windup" and j.attack == "wave" and j.state_time > 0.35: return InputState(crouch=True)
    if j.state == "charge":
        if sep <= 100 and (j.center[0] - cx) * j.facing < 0:
            if r.dash_cooldown <= 0: return InputState(move_x=hacia, dash_pressed=True, dash_up=True)
            return InputState(jump_pressed=True, jump_held=True)
        return InputState()
    if j.state == "leap":
        t = j.leap_target
        away = 1 if cx >= t else -1
        if (cx < 130 and away < 0) or (cx > ANCHO*32 - 130 and away > 0): away = -away
        return InputState(move_x=away) if abs(cx - t) < 140 else InputState()
    if j.state == "windup" and j.attack == "slash" and sep < 90 and r.parry_lock <= 0:
        if r.facing != hacia: return InputState(move_x=hacia)
        largo = j.duration(S.BOSS_WINDUP, "slash")
        if largo - 0.16 <= j.state_time <= largo - 0.08: return InputState(parry_pressed=True)
        return InputState()
    if (j.state == "windup" and j.attack == "slash" and j.state_time > 0.1) or j.state == "slash":
        return InputState(move_x=lado) if sep < 100 else InputState()
    abierto = j.state in ("recover", "stun", "brake")
    if abierto:
        if sep > 40: return InputState(move_x=hacia)
        if r.facing != hacia: return InputState(move_x=hacia)
        return InputState(attack_pressed=True)
    return InputState(move_x=lado) if sep < 110 else InputState()

def machaca(p):
    """Juega sin mirar: se acerca y repite el tajo."""
    j, r = p.jefe, p.ronin
    hacia = 1 if j.center[0] >= r.center[0] else -1
    if p.separacion > 30 or r.facing != hacia: return InputState(move_x=hacia)
    return InputState(attack_pressed=True)


def combatir(jugador, semilla, limite=240):
    """Una pelea completa desde que el jefe cae. Devuelve la Pelea al terminar (gana el que sigue vivo)."""
    p = Pelea(704, 200, semilla=semilla, estado="intro")
    while p.cuadro < limite / DT and not p.jefe.dead and not p.ronin.dead:
        p.paso(jugador(p))
    return p
