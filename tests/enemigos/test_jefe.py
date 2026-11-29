"""Pruebas del jefe (Samurái Caído): imágenes, arena, cada ataque con su forma de esquivarlo y el combate entero."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from interfaz import menu
from nucleo import settings as S
from jefes.samurai import POSES, Samurai
from mundo.level import Level
from personajes.player import InputState
from objetos.projectile import AshWave, Shockwave, Shuriken
from ayudas.arena_prueba import ANCHO, DT, SUELO, Pelea, arena, combatir, cuidadoso, machaca


def corazones_perdidos(p):
    return S.PLAYER_MAX_HEALTH - p.ronin.health


def preparar(ataque, x_jefe=750, x_ronin=250, fase=1):
    p = Pelea(x_jefe, x_ronin)
    p.jefe.phase = fase
    p.jefe.start_attack(ataque)
    return p


def tajo_cuerpo_a_cuerpo(separacion=40):
    return preparar("slash", 500, 500 - (S.SAMURAI_SIZE[0] + S.PLAYER_SIZE[0]) / 2 - separacion)


def golpe(p):
    """Un tajo del Ronin (pulsa atacar y deja correr la animación)."""
    p.paso(InputState(attack_pressed=True))
    p.avanzar(S.ACTION_TIME["attack"])


def nivel_1():
    with contextlib.redirect_stdout(io.StringIO()):
        return Level(S.LEVELS_DIR / "nivel1.txt")


class TestImagenes(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("requiere Pillow")
        self.imagenes = {pose: Image.open(S.SPRITES_DIR / "jefe" / f"{pose}.png").convert("RGBA") for pose in POSES}

    def test_todas_las_poses_comparten_lienzo_y_apoyan_en_la_misma_fila(self):
        for pose, imagen in self.imagenes.items():
            self.assertEqual(imagen.size, S.SAMURAI_FRAME, pose)
            _, arriba, _, abajo = imagen.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
            self.assertLessEqual(abs(abajo - S.SAMURAI_FEET_Y), 6, pose)

    def test_no_queda_fondo_magenta(self):
        for pose, imagen in self.imagenes.items():
            datos = imagen.tobytes()
            magentas = sum(1 for i in range(0, len(datos), 4)
                           if datos[i + 3] > 128 and min(datos[i], datos[i + 2]) - datos[i + 1] > 80)
            self.assertLess(magentas, 30, pose)


class TestArena(unittest.TestCase):
    def test_el_nivel_1_tiene_una_arena_plana_de_una_pantalla(self):
        nivel = nivel_1()
        self.assertEqual(nivel.width - nivel.arena, S.WIDTH)
        primera, ultima = nivel.arena // S.TILE, nivel.width // S.TILE - 1
        for col in range(primera, ultima):
            x = (col + 0.5) * S.TILE
            self.assertTrue(any(r.collidepoint(x, SUELO + 1) for r in nivel.solids), col)
            self.assertFalse(any(r.collidepoint(x, y) for r in nivel.solids for y in range(16, SUELO, S.TILE)), col)
        self.assertEqual(nivel.enemy_spawns and max(x for _, _, x, _ in nivel.enemy_spawns) < nivel.arena, True)

    def test_cerrar_la_arena_levanta_un_muro_una_sola_vez(self):
        nivel = nivel_1()
        antes = len(nivel.solids)
        nivel.close_arena()
        nivel.close_arena()
        self.assertEqual(len(nivel.solids), antes + 1)
        muro = nivel.barrier
        self.assertEqual((muro.x, muro.top, muro.bottom, muro.w), (nivel.arena, 0, SUELO, S.TILE))
        self.assertIsNone(nivel_1().barrier)                       # al reiniciar vuelve a estar abierta

    def test_un_nivel_sin_arena_no_se_cierra(self):
        nivel = arena()
        nivel.close_arena()
        self.assertIsNone(nivel.barrier)

    def test_la_victoria_nombra_al_jefe(self):
        flujo = menu.Flow([("Nivel 1", "nivel1.txt")])
        flujo.finish_level(61, "Venciste al Samurái Caído")
        self.assertEqual(flujo.achievement, "Venciste al Samurái Caído")
        flujo.finish_level(61)
        self.assertEqual(flujo.achievement, "Cruzaste el torii")


class TestEntradaYGuardia(unittest.TestCase):
    def test_cae_del_cielo_aterriza_y_se_pone_en_guardia(self):
        p = Pelea(estado="intro")
        self.assertLess(p.jefe.pos.y + p.jefe.size[1], SUELO - 300)
        self.assertFalse(p.jefe.damage(1, 0))                       # mientras entra no se le puede herir
        p.avanzar(1.0)
        self.assertEqual((p.jefe.state, p.jefe.pos.y + p.jefe.size[1]), ("land", SUELO))
        p.avanzar(S.BOSS_INTRO_TIME)
        self.assertNotIn(p.jefe.state, ("intro", "land"))
        self.assertEqual(p.jefe.health, S.SAMURAI_HEALTH)

    def test_en_guardia_bloquea_de_frente_y_empuja(self):
        p = tajo_cuerpo_a_cuerpo()
        p.jefe._guard()
        p.jefe.think = 99
        p.jefe.state_time = -9                                      # que no ataque durante la prueba
        x = p.ronin.pos.x
        golpe(p)
        self.assertEqual(p.jefe.health, S.SAMURAI_HEALTH)
        self.assertLess(p.ronin.pos.x, x)

    def test_mientras_avisa_tambien_bloquea_de_frente_pero_no_por_la_espalda(self):
        p = preparar("wave", 500, 440)
        self.assertFalse(p.jefe.damage(1, p.jefe.center[0] + p.jefe.facing * 60))
        self.assertTrue(p.jefe.damage(1, p.jefe.center[0] - p.jefe.facing * 60))

    def test_recuperandose_se_le_hiere_y_aturdido_recibe_el_doble(self):
        for estado, quita in (("recover", 1), ("stun", 2)):
            p = tajo_cuerpo_a_cuerpo()
            p.jefe.attack, p.jefe.stun_time = "charge", 2.0
            p.jefe._set_state(estado)
            golpe(p)
            self.assertEqual(p.jefe.health, S.SAMURAI_HEALTH - quita, estado)

    def test_bloquea_los_shuriken_de_frente(self):
        p = Pelea(600, 300)
        p.avanzar(1.0, lambda p: InputState(throw_pressed=p.cuadro == 0))
        self.assertEqual((p.jefe.health, p.tiros), (S.SAMURAI_HEALTH, []))
        p.jefe.attack = "charge"
        p.jefe._set_state("recover")
        p.tiros.append(Shuriken(p.jefe.pos.x - 20, p.jefe.slash_origin[1], 1))
        p.avanzar(0.2)
        self.assertEqual(p.jefe.health, S.SAMURAI_HEALTH - 1)

    def test_no_repite_un_ataque_tres_veces_seguidas(self):
        p = Pelea()
        anteriores = []
        for i in range(300):
            ataque = p.jefe.choose_attack(20 if i % 90 < 45 else 400)
            self.assertFalse(anteriores[-2:] == [ataque, ataque], i)
            p.jefe.start_attack(ataque)
            anteriores.append(ataque)


class TestTajo(unittest.TestCase):
    def test_quieto_cuesta_un_corazon(self):
        p = tajo_cuerpo_a_cuerpo()
        p.avanzar(1.2)
        self.assertEqual(corazones_perdidos(p), 1)

    def test_alejarse_a_tiempo_lo_esquiva(self):
        p = tajo_cuerpo_a_cuerpo()
        p.avanzar(1.2, lambda p: InputState(move_x=-1))
        self.assertEqual(corazones_perdidos(p), 0)

    def test_desviarlo_aturde_al_jefe(self):
        p = tajo_cuerpo_a_cuerpo()
        aviso = S.SAMURAI_WINDUP["slash"]
        p.avanzar(aviso + 0.2, lambda p: InputState(parry_pressed=abs(p.cuadro * DT - (aviso - 0.12)) < DT / 2))
        self.assertEqual((corazones_perdidos(p), p.jefe.state), (0, "stun"))


class TestEmbestida(unittest.TestCase):
    def esquivar(self, entrada, a_los=100):
        p = preparar("charge")
        usada = []

        def teclas(p):
            if p.jefe.state == "charge" and not usada and p.separacion <= a_los:
                usada.append(p.cuadro)
                return entrada
            return InputState(jump_held=bool(usada))
        p.avanzar(3, teclas)
        return p

    def test_quieto_cuesta_un_corazon(self):
        p = preparar("charge")
        p.avanzar(3)
        self.assertEqual(corazones_perdidos(p), 1)

    def test_se_puede_saltar(self):
        p = self.esquivar(InputState(jump_pressed=True, jump_held=True), a_los=140)
        self.assertEqual(corazones_perdidos(p), 0)

    def test_se_puede_atravesar_con_el_dash(self):
        p = self.esquivar(InputState(dash_pressed=True), a_los=80)
        self.assertEqual(corazones_perdidos(p), 0)

    def test_acelera_de_a_poco_hasta_la_rapidez_maxima(self):
        p = preparar("charge", 880, 100)
        p.avanzar(S.SAMURAI_WINDUP["charge"] + 0.1)
        self.assertEqual(p.jefe.state, "charge")
        self.assertTrue(0 < abs(p.jefe.vel.x) < S.SAMURAI_CHARGE_SPEED[0])
        p.avanzar(0.4)
        self.assertAlmostEqual(abs(p.jefe.vel.x), S.SAMURAI_CHARGE_SPEED[0], delta=1)

    def test_si_choca_con_la_pared_queda_aturdido(self):
        p = preparar("charge", 400, 70)                             # el Ronin está contra la pared izquierda
        estados = set()
        for _ in range(180):
            p.paso()
            estados.add(p.jefe.state)
        self.assertIn("stun", estados)


class TestSalto(unittest.TestCase):
    def test_cae_donde_estaba_el_ronin_en_el_tiempo_previsto(self):
        p = preparar("leap")
        objetivo = p.ronin.center[0]
        while p.jefe.state != "leap":
            p.paso()
        inicio = p.cuadro
        while p.jefe.state == "leap":
            p.paso()
        self.assertAlmostEqual(p.jefe.center[0], objetivo, delta=6)
        self.assertAlmostEqual((p.cuadro - inicio + 1) * DT, S.BOSS_LEAP_TIME, delta=3 * DT)
        self.assertEqual(p.jefe.state, "recover")

    def test_al_aterrizar_salen_dos_ondas_hacia_los_lados(self):
        p = preparar("leap")
        while p.jefe.state != "recover":
            p.paso()
        ondas = [t for t in p.tiros if isinstance(t, Shockwave)]
        self.assertEqual(sorted(t.vel.x > 0 for t in ondas), [False, True])

    def test_la_onda_del_suelo_se_salta(self):
        for salta, perdidos in ((False, 1), (True, 0)):
            p = Pelea(800, 300)
            p.tiros.append(Shockwave(420, SUELO, -1))
            p.avanzar(0.9, lambda p: InputState(
                jump_pressed=salta and bool(p.tiros) and p.tiros[0].pos.x - p.ronin.center[0] < 70 and p.ronin.on_ground,
                jump_held=salta))
            self.assertEqual(corazones_perdidos(p), perdidos, salta)

    def test_apartarse_esquiva_el_salto(self):
        p = preparar("leap", 600, 400)

        def huir(p):
            ondas = [t for t in p.tiros if abs(t.pos.x - p.ronin.center[0]) < 90]
            return InputState(move_x=-1, jump_pressed=bool(ondas) and p.ronin.on_ground, jump_held=True)
        p.avanzar(2.2, lambda p: huir(p) if p.jefe.state != "windup" else InputState())
        self.assertEqual(corazones_perdidos(p), 0)


class TestOnda(unittest.TestCase):
    def test_de_pie_cuesta_un_corazon_y_agachado_pasa_por_encima(self):
        for agachado, perdidos in ((False, 1), (True, 0)):
            p = preparar("wave")
            p.avanzar(3, lambda p: InputState(crouch=agachado))
            self.assertEqual(corazones_perdidos(p), perdidos, agachado)

    def test_devolverla_hiere_y_aturde_al_jefe(self):
        p = preparar("wave")

        def desviar(p):
            cerca = any(not t.friendly and t.pos.x - p.ronin.center[0] <= 90 for t in p.tiros)
            return InputState(parry_pressed=cerca)
        estados = set()
        for _ in range(240):
            p.paso(desviar(p))
            estados.add(p.jefe.state)
        self.assertEqual(corazones_perdidos(p), 0)
        self.assertEqual(p.jefe.health, S.SAMURAI_HEALTH - S.WAVE_REFLECT_DAMAGE)
        self.assertIn("stun", estados)

    def test_en_la_fase_2_lanza_una_alta_y_una_baja(self):
        p = preparar("wave", fase=2)
        alturas = set()
        for _ in range(120):
            p.paso()
            alturas |= {SUELO - t.pos.y for t in p.tiros if isinstance(t, AshWave)}
        self.assertEqual(alturas, {S.WAVE_HIGH, S.WAVE_LOW})


class TestFasesYFinal(unittest.TestCase):
    def test_a_media_vida_ruge_empuja_y_pasa_a_la_fase_2(self):
        p = tajo_cuerpo_a_cuerpo()
        p.jefe.attack, p.jefe.health = "charge", S.SAMURAI_HEALTH // 2 + 1
        p.jefe._set_state("recover")
        golpe(p)
        self.assertEqual((p.jefe.phase, p.jefe.state), (2, "roar"))
        self.assertFalse(p.jefe.damage(1, 0))
        x = p.ronin.pos.x
        p.avanzar(S.BOSS_ROAR_TIME)
        self.assertLess(p.ronin.pos.x, x - 20)
        self.assertEqual(corazones_perdidos(p), 0)
        self.assertLess(p.jefe.duration(S.SAMURAI_WINDUP, "slash"), S.SAMURAI_WINDUP["slash"])

    def test_sin_vida_cae_y_despues_se_da_por_terminada_la_pelea(self):
        p = Pelea()
        p.jefe.health, p.jefe.attack = 1, "charge"
        p.jefe._set_state("recover")
        p.jefe.damage(1, 0)
        self.assertTrue(p.jefe.dead)
        self.assertFalse(p.jefe.can_be_hit)
        self.assertFalse(p.jefe.finished)
        p.avanzar(S.BOSS_DEATH_TIME + DT)
        self.assertTrue(p.jefe.finished)
        self.assertEqual((p.jefe.pose, corazones_perdidos(p)), ("caido", 0))

    def test_cada_estado_tiene_imagen(self):
        jefe = Samurai(500, SUELO, (32, (ANCHO - 1) * 32))
        for estado in ("intro", "land", "guard", "windup", "slash", "charge", "brake", "leap", "wave", "recover",
                       "stun", "roar", "dead"):
            for ataque in ("slash", "charge", "leap", "wave"):
                jefe.state, jefe.attack = estado, ataque
                self.assertIn(jefe.pose, POSES)


class TestCombateEntero(unittest.TestCase):
    def test_jugando_bien_se_le_puede_ganar_en_un_tiempo_razonable(self):
        for semilla in range(4):
            p = combatir(cuidadoso, semilla)
            self.assertTrue(p.jefe.dead and not p.ronin.dead, (semilla, p.jefe.health, p.ronin.health))
            self.assertTrue(20 < p.cuadro * DT < 150, p.cuadro * DT)

    def test_atacar_sin_mirar_no_alcanza(self):
        for semilla in range(4):
            p = combatir(machaca, semilla)
            self.assertTrue(p.ronin.dead and not p.jefe.dead, (semilla, p.jefe.health))


if __name__ == "__main__":
    unittest.main()
