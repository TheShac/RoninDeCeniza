"""Pruebas de las técnicas de espada: contragolpe y corte descendente."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from graficos.debug_view import plunge_lines
from interfaz.hud import gauges
from jefes.oni import Oni
from jefes.samurai import Samurai
from nucleo import settings as S
from objetos.projectile import Arrow, Rock
from personajes.enemy import Bloater, Walker
from personajes.player import InputState
from ayudas.arena_prueba import DT, SUELO, Pelea

PICADA = InputState(crouch=True, attack_pressed=True)


def pelea(clase=Samurai, tecnicas=(), x_jefe=700, x_ronin=300, estado="guard"):
    p = Pelea(x_jefe, x_ronin, clase=clase)
    p.ronin.techniques.update(tecnicas)
    p.jefe.state = estado
    return p


def en_el_aire(p, x, altura):
    """Pone al Ronin en el aire, con los pies `altura` px sobre el suelo."""
    p.ronin.pos.update(x - S.PLAYER_SIZE[0] / 2, SUELO - S.PLAYER_SIZE[1] - altura)
    p.ronin.on_ground = False
    p.ronin.coyote = 0.0


def picar(p, segundos=1.0):
    """Hace el corte descendente y avanza hasta que termina (aterriza o rebota)."""
    p.paso(PICADA)
    rapidez = 0.0
    for _ in range(round(segundos / DT)):
        if p.ronin.action != "plunge":
            break
        rapidez = max(rapidez, p.ronin.vel.y)
        p.paso(InputState(crouch=True))
    return rapidez


def tajo(p):
    p.paso(InputState(attack_pressed=True))
    p.avanzar(S.ACTION_TIME["attack"])


class TestContragolpe(unittest.TestCase):
    def desviar_tajo(self, tecnicas):
        separacion = (S.SAMURAI_SIZE[0] + S.PLAYER_SIZE[0]) / 2 + 40
        p = pelea(tecnicas=tecnicas, x_jefe=500, x_ronin=500 - separacion)
        p.jefe.start_attack("slash")
        largo = p.jefe.duration(S.SAMURAI_WINDUP, "slash")
        p.avanzar(largo - 0.1)
        p.paso(InputState(parry_pressed=True))
        for _ in range(30):
            if p.jefe.state == "stun":
                break
            p.paso()
        self.assertEqual(p.jefe.state, "stun")
        return p

    def test_sin_la_tecnica_el_desvio_no_prepara_nada(self):
        p = self.desviar_tajo(())
        self.assertEqual(p.ronin.counter_time, 0.0)
        p.avanzar(S.ACTION_TIME["parry"])
        tajo(p)
        self.assertEqual(p.jefe.max_health - p.jefe.health, 2)          # 1, doble por estar aturdido

    def test_tras_desviar_el_tajo_siguiente_pega_mucho_mas(self):
        p = self.desviar_tajo(("contragolpe",))
        self.assertGreater(p.ronin.counter_time, 0)
        p.paso(InputState(attack_pressed=True))                         # sale sin esperar a que termine el desvío
        self.assertEqual(p.ronin.action, "attack")
        self.assertTrue(p.ronin.empowered)
        p.avanzar(S.ACTION_TIME["attack"])
        self.assertEqual(p.jefe.max_health - p.jefe.health, 2 * S.COUNTER_DAMAGE)

    def test_solo_vale_para_un_tajo(self):
        p = self.desviar_tajo(("contragolpe",))
        tajo(p)
        antes = p.jefe.health
        tajo(p)
        self.assertEqual(antes - p.jefe.health, 2)

    def test_la_oportunidad_se_pasa(self):
        p = self.desviar_tajo(("contragolpe",))
        p.avanzar(S.COUNTER_WINDOW + 0.1)
        p.paso(InputState(attack_pressed=True))
        self.assertFalse(p.ronin.empowered)

    def test_un_golpe_recibido_la_cancela(self):
        p = self.desviar_tajo(("contragolpe",))
        p.ronin.action, p.ronin.iframes = None, 0.0
        p.ronin.take_damage(p.jefe.center[0])
        self.assertEqual(p.ronin.counter_time, 0.0)

    def test_devolver_un_proyectil_tambien_la_activa(self):
        p = pelea(tecnicas=("contragolpe",))
        p.ronin.start_action("parry")
        p.ronin.reflect_projectile(Arrow(p.ronin.center[0] + 30, p.ronin.center[1], -300.0, 0.0))
        self.assertGreater(p.ronin.counter_time, 0)


class TestCorteDescendente(unittest.TestCase):
    def test_necesita_la_tecnica_el_aire_y_agacharse(self):
        for tecnicas, altura, entrada in (((), 150, PICADA), (("descendente",), 0, PICADA),
                                          (("descendente",), 150, InputState(attack_pressed=True))):
            p = pelea(tecnicas=tecnicas)
            if altura:
                en_el_aire(p, 300, altura)
            p.paso(entrada)
            self.assertEqual(p.ronin.action, "attack", (tecnicas, altura))

    def test_cae_en_picada_y_aterriza(self):
        p = pelea(tecnicas=("descendente",))
        en_el_aire(p, 300, 180)
        rapidez = picar(p)
        self.assertGreater(rapidez, S.PLUNGE_SPEED)
        self.assertEqual(p.ronin.action, "plunge_land")
        self.assertTrue(p.ronin.on_ground)
        p.avanzar(S.ACTION_TIME["plunge_land"] + 0.05)
        self.assertIsNone(p.ronin.action)

    def test_mas_altura_mas_rapidez_y_mas_dano(self):
        rapideces = []
        for altura in (60, 330):
            p = pelea(tecnicas=("descendente",))
            en_el_aire(p, 300, altura)
            rapideces.append(picar(p))
        self.assertLess(rapideces[0], rapideces[1])
        ronin = p.ronin
        self.assertLess(ronin.plunge_damage(rapideces[0]), ronin.plunge_damage(rapideces[1]))
        self.assertEqual(ronin.plunge_damage(10_000), S.PLUNGE_MAX_DAMAGE)

    def test_la_rapidez_sigue_v2_igual_v0_2_mas_2gh(self):
        p = pelea(tecnicas=("descendente",))
        en_el_aire(p, 300, 250)
        p.paso(PICADA)
        while p.ronin.plunge_hang > 0:
            p.paso()
        y0, v0 = p.ronin.pos.y, p.ronin.vel.y
        p.avanzar(0.15)
        esperado = (v0 * v0 + 2 * p.nivel.gravity * (p.ronin.pos.y - y0)) ** 0.5
        self.assertAlmostEqual(p.ronin.vel.y, esperado, delta=esperado * 0.03)

    def test_tiene_recarga(self):
        p = pelea(tecnicas=("descendente",))
        en_el_aire(p, 300, 150)
        picar(p)
        p.avanzar(0.3)
        en_el_aire(p, 300, 150)
        p.paso(PICADA)
        self.assertEqual(p.ronin.action, "attack")

    def test_atraviesa_a_un_zombi_y_sacude_a_los_de_al_lado(self):
        p = pelea(tecnicas=("descendente",))
        debajo, al_lado = Walker("aldeano", 300, SUELO), Walker("aldeano", 300 + 55, SUELO)
        p.mundo.boss, p.mundo.enemies = None, [debajo, al_lado]
        en_el_aire(p, 300, 150)
        picar(p)
        self.assertTrue(debajo.dead)
        p.avanzar(0.1)
        self.assertTrue(al_lado.dead)
        self.assertEqual(p.ronin.health, S.PLAYER_MAX_HEALTH)

    def test_al_zombi_cortado_no_lo_golpea_ademas_la_sacudida(self):
        p = pelea(tecnicas=("descendente",))
        sumo = Bloater("sumo", 300, SUELO)
        p.mundo.boss, p.mundo.enemies = None, [sumo]
        en_el_aire(p, 300, S.BLOATER_SIZE[1] + 30)
        picar(p)
        p.avanzar(0.1)
        self.assertEqual(sumo.health, S.BLOATER_HEALTH - 2)             # un solo golpe: el de la hoja (2 de daño)

    def sobre_el_jefe(self, estado, clase=Samurai):
        p = pelea(clase=clase, tecnicas=("descendente",), x_jefe=500, x_ronin=200, estado=estado)
        if estado == "recover":
            p.jefe.attack = "swing" if clase is Oni else "slash"
        if estado == "stun":
            p.jefe.stun_time = 5.0
        en_el_aire(p, 500, p.jefe.size[1] + 45)
        picar(p)
        return p

    def test_desde_arriba_atraviesa_la_guardia_pero_poco(self):
        p = self.sobre_el_jefe("guard")
        self.assertEqual(p.jefe.max_health - p.jefe.health, S.PLUNGE_GUARD_DAMAGE)

    def test_rebota_contra_el_jefe(self):
        p = self.sobre_el_jefe("guard")
        self.assertLess(p.ronin.vel.y, 0)
        self.assertIsNone(p.ronin.action)
        self.assertGreater(p.ronin.iframes, 0)

    def test_abierto_recibe_todo_el_dano(self):
        p = self.sobre_el_jefe("stun")
        self.assertGreaterEqual(p.jefe.max_health - p.jefe.health, 4)     # al menos 2, doble por aturdido

    def test_mientras_aparece_nada_lo_hiere(self):
        p = self.sobre_el_jefe("roar")
        self.assertEqual(p.jefe.health, p.jefe.max_health)

    def test_al_oni_que_se_recupera_lo_aturde(self):
        p = self.sobre_el_jefe("recover", Oni)
        self.assertEqual(p.jefe.state, "stun")
        self.assertEqual(p.jefe.stun_time, S.ONI_PLUNGE_STUN)

    def test_al_samurai_no_lo_aturde(self):
        p = self.sobre_el_jefe("recover")
        self.assertEqual(p.jefe.state, "recover")

    def test_rompe_rocas(self):
        p = pelea(tecnicas=("descendente",))
        en_el_aire(p, 300, 200)
        p.paso(PICADA)
        p.avanzar(S.PLUNGE_HANG)
        x, y, w, h = p.ronin.plunge_zone
        roca = Rock(x + w / 2, y + h + 5, 0.0, 0.0)
        p.tiros = [roca]
        p.paso()
        self.assertFalse(roca.alive)
        self.assertEqual(p.ronin.health, S.PLAYER_MAX_HEALTH)

    def test_la_depuracion_explica_el_golpe(self):
        texto = " ".join(plunge_lines(900.0, 3, 80))
        self.assertIn("v = 900", texto)
        self.assertIn("Ec", texto)


class TestIndicadores(unittest.TestCase):
    def test_aparecen_al_aprender(self):
        p = pelea()
        self.assertEqual([g[0] for g in gauges(p.ronin)], ["Dash", "Desvío"])
        p.ronin.techniques.update(S.TECHNIQUES)
        self.assertEqual([g[0] for g in gauges(p.ronin)], ["Dash", "Desvío", "Picada", "Contra"])
        self.assertFalse(gauges(p.ronin)[3][2])
        p.ronin.parried()
        self.assertTrue(gauges(p.ronin)[3][2])


if __name__ == "__main__":
    unittest.main()
