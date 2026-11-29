"""Pruebas de las correcciones: salto independiente de los fps, explosión durante el dash, tajo contra muros,
caída al vacío y acciones agachado."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pygame

from nucleo import settings as S
from mundo.combat import apply_blast, resolve_combat
from personajes.enemy import Walker
from mundo.level import Level
from nucleo.physics import segment_blocked
from personajes.player import Player, InputState

DT = 1 / 60


def jugador_en_suelo(dt=DT):
    nivel = Level(S.BASE_DIR / "tests" / "niveles" / "pruebas.txt")
    p = Player(*nivel.spawn)
    for _ in range(int(1 / dt)):
        p.update(dt, InputState(), nivel)
    return nivel, p


def correr(p, nivel, segundos, **kw):
    for _ in range(int(segundos / DT)):
        p.update(DT, InputState(**kw), nivel)


class TestSaltoSegunFps(unittest.TestCase):
    def test_la_altura_no_depende_de_los_fps(self):
        esperada = S.JUMP_SPEED ** 2 / (2 * S.GRAVITY)
        for fps in (30, 60, 144):
            dt = 1 / fps
            nivel, p = jugador_en_suelo(dt)
            y0 = minimo = p.pos.y
            p.update(dt, InputState(jump_pressed=True, jump_held=True), nivel)
            for _ in range(fps):
                minimo = min(minimo, p.pos.y)
                p.update(dt, InputState(jump_held=True), nivel)
            self.assertAlmostEqual(y0 - minimo, esperada, delta=0.6, msg=f"{fps} fps")


class TestExplosionYDash(unittest.TestCase):
    def test_el_empuje_se_mantiene_y_el_dash_se_interrumpe(self):
        nivel, p = jugador_en_suelo()
        p.pos.x += 200
        p.update(DT, InputState(dash_pressed=True), nivel)
        vida = p.health
        apply_blast({"x": p.center[0] + 40, "y": p.center[1], "radius": S.BLAST_RADIUS}, p, [])
        self.assertIsNone(p.action)
        self.assertEqual(p.health, vida)                 # el dash esquiva el daño
        self.assertLess(p.vel.x, -100)                   # pero la onda lo lanza hacia atrás
        p.update(DT, InputState(), nivel)
        self.assertLess(p.vel.x, -100)
        self.assertLess(p.vel.y, 0)


class TestTajoContraMuros(unittest.TestCase):
    def setUp(self):
        self.p = Player(72, 102)
        self.p.facing = 1
        self.zombi = Walker("aldeano", 140, 160)
        self.p.start_action("attack")
        self.p.action_time = S.ACTION_TIME["attack"] - 0.1

    def test_no_atraviesa_un_muro(self):
        muro = pygame.Rect(96, 64, 32, 96)
        resolve_combat(self.p, [self.zombi], [], [muro])
        self.assertFalse(self.zombi.dead)

    def test_sin_muro_golpea_aunque_ambos_pisen_el_suelo(self):
        suelo = pygame.Rect(0, 160, 320, 32)
        resolve_combat(self.p, [self.zombi], [], [suelo])
        self.assertTrue(self.zombi.dead)

    def test_tocar_un_borde_no_bloquea(self):
        bloque = pygame.Rect(0, 32, 32, 32)
        self.assertFalse(segment_blocked((0, 64), (64, 64), [bloque]))
        self.assertTrue(segment_blocked((0, 48), (64, 48), [bloque]))


class TestCaidaAlVacio(unittest.TestCase):
    def test_cuesta_un_corazon_y_vuelve_al_inicio(self):
        nivel, p = jugador_en_suelo()
        p.pos.update(900.0, nivel.height + 301)
        p.update(DT, InputState(), nivel)
        self.assertEqual(p.health, S.PLAYER_MAX_HEALTH - S.FALL_DAMAGE)
        self.assertEqual((p.pos.x, p.pos.y), tuple(nivel.spawn))

    def test_con_el_ultimo_corazon_muere(self):
        nivel, p = jugador_en_suelo()
        p.health = 1
        p.pos.update(900.0, nivel.height + 301)
        for _ in range(5):
            p.update(DT, InputState(), nivel)
        self.assertTrue(p.dead)
        self.assertEqual(p.health, 0)


class TestAccionesAgachado(unittest.TestCase):
    def test_atacar_desviar_y_lanzar_sin_levantarse(self):
        for accion in S.CROUCH_ACTIONS:
            nivel, p = jugador_en_suelo()
            correr(p, nivel, 0.2, crouch=True)
            p.update(DT, InputState(crouch=True, **{f"{accion}_pressed": True}), nivel)
            self.assertEqual(p.state, f"crouch_{accion}")
            self.assertEqual(p.size[1], S.PLAYER_CROUCH_H)
            correr(p, nivel, S.ACTION_TIME[accion] + 0.1, crouch=True)
            self.assertEqual(p.state, "crouch")

    def test_pulsar_agacharse_y_atacar_a_la_vez(self):
        nivel, p = jugador_en_suelo()
        p.update(DT, InputState(crouch=True, attack_pressed=True), nivel)
        self.assertEqual(p.state, "crouch_attack")

    def test_la_postura_se_mantiene_hasta_terminar(self):
        nivel, p = jugador_en_suelo()
        correr(p, nivel, 0.2, crouch=True)
        p.update(DT, InputState(crouch=True, attack_pressed=True), nivel)
        p.update(DT, InputState(), nivel)                      # suelta S a mitad del tajo
        self.assertEqual(p.size[1], S.PLAYER_CROUCH_H)
        correr(p, nivel, S.ACTION_TIME["attack"] + 0.1)
        self.assertEqual(p.size[1], S.PLAYER_SIZE[1])

    def test_de_pie_no_se_agacha_a_mitad_de_un_ataque(self):
        nivel, p = jugador_en_suelo()
        p.update(DT, InputState(attack_pressed=True), nivel)
        p.update(DT, InputState(crouch=True), nivel)
        self.assertEqual(p.state, "attack")

    def test_el_shuriken_agachado_sale_mas_bajo_y_vuela(self):
        nivel, p = jugador_en_suelo()
        correr(p, nivel, 0.2, crouch=True)
        pies = p.pos.y + p.size[1]
        p.update(DT, InputState(crouch=True, throw_pressed=True), nivel)
        correr(p, nivel, S.THROW_RELEASE + 0.05, crouch=True)
        estrella = p.new_projectiles[0]
        self.assertAlmostEqual(estrella.pos.y, pies + S.SHURIKEN_HAND_CROUCH[1], places=3)
        for _ in range(8):
            estrella.update(DT, nivel)
        self.assertTrue(estrella.alive)

    def test_el_dash_agachado_se_hace_de_pie(self):
        nivel, p = jugador_en_suelo()
        correr(p, nivel, 0.2, crouch=True)
        p.update(DT, InputState(crouch=True, dash_pressed=True), nivel)
        self.assertEqual(p.size[1], S.PLAYER_SIZE[1])


if __name__ == "__main__":
    unittest.main()
