"""Pruebas del jefe del nivel 2 (el Oni): cada ataque con su forma de esquivarlo, la física del garrote y de las
rocas, y el combate entero. La máquina de estados que comparte con el samurái se prueba en test_jefe.py."""
import contextlib
import io
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame

from nucleo import settings as S
from mundo.camera import Camera
from mundo.combat import resolve_combat
from mundo.level import Level
from jefes.oni import EXTRAS, POSES, Oni, segment_near_rect, swing_progress
from personajes.player import InputState, Player
from objetos.projectile import Rock, Shockwave, launch_velocity
from ayudas.arena_prueba import DT, SUELO, Pelea, arena, combatir, cuidadoso_oni, machaca, peligro_en_vuelo

ESTADOS = ("intro", "land", "guard", "windup", "swing", "leap", "throw", "recover", "stun", "roar", "dead")


def pelea(x_oni=750, x_ronin=250, **kwargs):
    return Pelea(x_oni, x_ronin, clase=Oni, **kwargs)


def preparar(ataque, x_oni=750, x_ronin=250, fase=1):
    p = pelea(x_oni, x_ronin)
    p.jefe.phase = fase
    p.jefe.start_attack(ataque)
    return p


def de_cerca(separacion=50, fase=1):
    """El Oni a punto de dar el garrotazo, con el Ronin a `separacion` px de su caja."""
    return preparar("swing", 500, 500 - (S.ONI_SIZE[0] + S.PLAYER_SIZE[0]) / 2 - separacion, fase)


def perdidos(p):
    return S.PLAYER_MAX_HEALTH - p.ronin.health


class TestImagenes(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("requiere Pillow")
        self.abrir = lambda nombre: Image.open(S.SPRITES_DIR / "oni" / f"{nombre}.png").convert("RGBA")

    def test_todas_las_poses_comparten_lienzo_y_apoyan_en_la_misma_fila(self):
        for pose in POSES:
            imagen = self.abrir(pose)
            self.assertEqual(imagen.size, S.ONI_FRAME, pose)
            _, _, _, abajo = imagen.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
            self.assertLessEqual(abs(abajo - S.ONI_FEET_Y), 8, pose)

    def test_el_garrote_y_la_roca_tienen_el_tamano_de_su_zona_de_golpe(self):
        self.assertEqual(self.abrir("garrote").height, S.ONI_CLUB + S.ONI_CLUB_GRIP)
        self.assertLess(abs(self.abrir("piedra").width - 2 * S.ROCK_RADIUS), 8)

    def test_no_queda_fondo_magenta(self):
        for nombre in POSES + EXTRAS:
            datos = self.abrir(nombre).tobytes()
            magentas = sum(1 for i in range(0, len(datos), 4)
                           if datos[i + 3] > 128 and min(datos[i], datos[i + 2]) - datos[i + 1] > 80)
            self.assertLess(magentas, 30, nombre)


class TestMapa(unittest.TestCase):
    def nivel(self, extra):
        filas = [";arena=2"] + extra + ["#..P...T.#", "##########"]
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "m.txt"
            ruta.write_text("\n".join(filas), encoding="utf-8")
            salida = io.StringIO()
            with contextlib.redirect_stdout(salida):
                return Level(ruta), salida.getvalue()

    def test_el_mapa_elige_el_jefe(self):
        self.assertEqual(self.nivel([])[0].boss_kind, "samurai")
        self.assertEqual(self.nivel([";jefe=oni"])[0].boss_kind, "oni")

    def test_un_jefe_desconocido_avisa_y_deja_al_samurai(self):
        nivel, salida = self.nivel([";jefe=dragon"])
        self.assertEqual(nivel.boss_kind, "samurai")
        self.assertIn("dragon", salida)

    def test_el_juego_conoce_todos_los_jefes(self):
        from mundo.world import BOSSES
        self.assertEqual(tuple(BOSSES), S.BOSS_KINDS)
        self.assertIs(BOSSES["oni"], Oni)


class TestEntradaYGuardia(unittest.TestCase):
    def test_cae_del_cielo_aterriza_y_se_pone_en_guardia(self):
        p = pelea(estado="intro")
        p.avanzar(1.0)
        self.assertEqual(p.jefe.pos.y + p.jefe.size[1], SUELO)
        p.avanzar(S.BOSS_INTRO_TIME)
        self.assertEqual((p.jefe.state, p.jefe.health, perdidos(p)), ("guard", S.ONI_HEALTH, 0))

    def test_bloquea_de_frente_pero_no_por_la_espalda(self):
        p = pelea()
        self.assertFalse(p.jefe.damage(1, p.jefe.center[0] - 60))
        self.assertTrue(p.jefe.damage(1, p.jefe.center[0] + 60))
        self.assertEqual(p.jefe.health, S.ONI_HEALTH - 1)

    def test_elige_garrote_de_cerca_y_rocas_de_lejos_sin_repetir_tres_veces(self):
        jefe = pelea().jefe
        cerca = {jefe.choose_attack(20) for _ in range(60)}
        lejos = {jefe.choose_attack(300) for _ in range(60)}
        self.assertEqual((cerca, lejos), ({"swing", "leap"}, {"leap", "throw"}))
        jefe.history = ["throw", "throw"]
        self.assertEqual({jefe.choose_attack(300) for _ in range(30)}, {"leap"})


class TestGarrotazo(unittest.TestCase):
    def test_quieto_cuesta_un_corazon(self):
        for separacion in (0, 30, 70, 100):
            p = de_cerca(separacion)
            p.avanzar(1.4)
            self.assertEqual(perdidos(p), 1, separacion)

    def test_fuera_de_su_alcance_no_golpea(self):
        p = de_cerca(150)
        p.avanzar(1.4)
        self.assertEqual(perdidos(p), 0)

    def test_alejarse_durante_el_aviso_lo_esquiva(self):
        p = de_cerca(40)
        p.avanzar(1.4, lambda p: InputState(move_x=-1))
        self.assertEqual(perdidos(p), 0)

    def test_no_se_puede_desviar(self):
        p = de_cerca(60)
        aviso = S.ONI_WINDUP["swing"]
        p.avanzar(aviso + 0.5, lambda p: InputState(parry_pressed=abs(p.cuadro * DT - (aviso + 0.05)) < DT / 2))
        self.assertEqual((perdidos(p), p.jefe.state), (1, "recover"))

    def test_detras_del_oni_no_golpea(self):
        p = de_cerca(10)
        p.avanzar(S.ONI_WINDUP["swing"] - 0.05)                     # ya no puede cambiar de lado
        p.ronin.pos.x = p.jefe.center[0] + p.jefe.size[0] / 2 + 10
        p.avanzar(0.5)
        self.assertEqual(perdidos(p), 0)

    def test_gira_con_aceleracion_angular_constante(self):
        p = de_cerca(300)
        p.avanzar(S.ONI_WINDUP["swing"] + DT)
        muestras = []
        while p.jefe.state == "swing":
            muestras.append((p.jefe.state_time, p.jefe.club()[0], p.jefe.angular_speed))
            p.paso()
        inicio, fin = S.ONI_SWING_ANGLES
        alfa = 2 * math.radians(fin - inicio) / S.ONI_SWING_TIME ** 2
        for t, angulo, omega in muestras:
            self.assertAlmostEqual(angulo, inicio + (fin - inicio) * (t / S.ONI_SWING_TIME) ** 2, places=5)
            self.assertAlmostEqual(omega, alfa * t, places=5)
        self.assertEqual((swing_progress(0), swing_progress(S.ONI_SWING_TIME), swing_progress(9)), (0.0, 1.0, 1.0))

    def test_la_punta_termina_tocando_el_suelo(self):
        jefe = pelea().jefe
        _, punta = jefe.club_segment(S.ONI_SWING_ANGLES[1], S.ONI_HANDS["golpe"])
        self.assertAlmostEqual(punta[1], SUELO, delta=S.ONI_CLUB_HIT)

    def test_no_salta_por_encima_del_ronin_aunque_el_cuadro_sea_largo(self):
        p = de_cerca(60)
        p.jefe._begin(p.nivel, p.ronin)
        p.jefe._dt = p.jefe.state_time = S.ONI_SWING_TIME           # todo el barrido en un solo cuadro
        p.jefe._swing(p.ronin)
        self.assertEqual(perdidos(p), 1)

    def test_en_la_fase_2_el_golpe_levanta_una_onda_hacia_adelante(self):
        for fase, ondas in ((1, 0), (2, 1)):
            p = de_cerca(250, fase)
            vistas = {}
            for _ in range(90):
                p.paso()
                vistas.update({t: t for t in p.tiros if isinstance(t, Shockwave)})
            self.assertEqual(len(vistas), ondas, fase)
            self.assertTrue(all(t.vel.x < 0 for t in vistas.values()))

    def test_distancia_de_un_segmento_a_una_caja(self):
        self.assertTrue(segment_near_rect((0, 0), (100, 0), (50, 5, 10, 10), 6))
        self.assertFalse(segment_near_rect((0, 0), (100, 0), (50, 9, 10, 10), 6))


class TestSalto(unittest.TestCase):
    def test_cae_donde_estaba_el_ronin_y_salen_dos_ondas(self):
        p = preparar("leap")
        marca = p.ronin.center[0]
        p.avanzar(S.ONI_WINDUP["leap"] + DT)
        p.ronin.pos.x = 800
        ondas = set()
        for _ in range(80):
            p.paso()
            ondas |= {t.vel.x > 0 for t in p.tiros if isinstance(t, Shockwave)}
            if p.jefe.state == "recover":
                break
        self.assertAlmostEqual(p.jefe.center[0], marca, delta=2)
        self.assertEqual(ondas, {True, False})

    def test_quedarse_en_la_marca_cuesta_un_corazon(self):
        p = preparar("leap")
        p.avanzar(S.ONI_WINDUP["leap"] + S.BOSS_LEAP_TIME + 0.1)
        self.assertEqual(perdidos(p), 1)


class TestRocas(unittest.TestCase):
    def test_el_tiro_parabolico_pasa_por_el_blanco(self):
        nivel = arena()
        for blanco, segundos in (((300.0, 452.0), 0.9), ((800.0, 200.0), 0.6)):
            salida = (600.0, 320.0)
            roca = Rock(*salida, *launch_velocity(salida, blanco, segundos, S.ROCK_GRAVITY))
            for _ in range(round(segundos / DT)):
                roca.update(DT, nivel)
            self.assertAlmostEqual(roca.pos.x, blanco[0], delta=0.01)
            self.assertAlmostEqual(roca.pos.y, blanco[1], delta=0.01)

    def test_gira_como_una_rueda_y_se_rompe_en_el_suelo(self):
        nivel = arena()
        roca = Rock(400, 300, 150, 0)
        roca.update(DT, nivel)
        self.assertAlmostEqual(roca.angle, 150 / S.ROCK_RADIUS * DT)
        for _ in range(90):
            roca.update(DT, nivel)
        self.assertFalse(roca.alive)
        self.assertLessEqual(roca.pos.y, SUELO)

    def test_quieto_cuesta_un_corazon(self):
        for distancia in (160, 300, 600):
            p = preparar("throw", 800, 800 - distancia)
            p.avanzar(2.5)
            self.assertEqual(perdidos(p), 1, distancia)

    def test_moverse_la_esquiva(self):
        p = preparar("throw")
        p.avanzar(2.5, lambda p: InputState(move_x=1 if p.jefe.state != "windup" else 0))
        self.assertEqual(perdidos(p), 0)

    def test_un_tajo_la_rompe(self):
        ronin = Player(300, SUELO - S.PLAYER_SIZE[1])
        ronin.on_ground = True
        ronin.facing = 1
        nivel = arena()
        ronin.update(DT, InputState(attack_pressed=True), nivel)
        while not ronin.slash_active:
            ronin.update(DT, InputState(), nivel)
        roca = Rock(ronin.center[0] + 45, ronin.slash_origin[1], -300, 0)
        eventos = resolve_combat(ronin, [], [roca], nivel.solids)
        self.assertEqual((roca.alive, ronin.health, eventos[0][0]), (False, S.PLAYER_MAX_HEALTH, "spark"))

    def test_devolverla_hiere_y_aturde_al_oni(self):
        for distancia in (160, 250, 450, 700):
            p = preparar("throw", 800, 800 - distancia)
            estados, devuelta = set(), False
            for _ in range(240):
                p.paso((None if devuelta else peligro_en_vuelo(p)) or InputState())
                devuelta = devuelta or any(getattr(t, "reflected", False) for t in p.tiros)
                estados.add(p.jefe.state)
            self.assertEqual((perdidos(p), p.jefe.health), (0, S.ONI_HEALTH - S.ROCK_REFLECT_DAMAGE), distancia)
            self.assertIn("stun", estados)

    def test_la_roca_devuelta_ya_no_se_rompe_ni_hiere_al_ronin(self):
        jefe = pelea().jefe
        roca = jefe.make_rock((250, 450))
        self.assertTrue(roca.breakable and not roca.friendly)
        roca.reflect(1.0, 0.0)
        self.assertEqual((roca.breakable, roca.friendly, roca.damage), (False, True, S.ROCK_REFLECT_DAMAGE))
        self.assertGreater(roca.vel.x, 0)

    def test_en_la_fase_2_lanza_tres(self):
        for fase, total in ((1, 1), (2, S.ONI_PHASE2_ROCKS)):
            p = preparar("throw", fase=fase)
            vistas = set()
            for _ in range(150):
                p.paso(InputState(move_x=0))
                vistas |= {t for t in p.tiros if isinstance(t, Rock)}
                p.ronin.health = S.PLAYER_MAX_HEALTH
            self.assertEqual((len(vistas), p.jefe.state in ("guard", "windup", "leap", "throw", "recover")),
                             (total, True), fase)


class TestFasesYFinal(unittest.TestCase):
    def test_a_media_vida_ruge_y_pasa_a_la_fase_2(self):
        p = pelea()
        p.jefe.health, p.jefe.attack = S.ONI_HEALTH // 2 + 1, "swing"
        p.jefe._set_state("recover")
        p.jefe.damage(1, 0)
        self.assertEqual((p.jefe.phase, p.jefe.state, p.jefe.rocks_per_attack), (2, "roar", S.ONI_PHASE2_ROCKS))
        self.assertFalse(p.jefe.damage(1, 0))

    def test_sin_vida_cae_y_la_victoria_lo_nombra(self):
        p = pelea()
        p.jefe.health, p.jefe.attack = 1, "swing"
        p.jefe._set_state("recover")
        p.jefe.damage(1, 0)
        p.avanzar(S.BOSS_DEATH_TIME + DT)
        self.assertEqual((p.jefe.finished, p.jefe.pose), (True, "caido"))
        self.assertIn("Oni", p.jefe.victory)

    def test_cada_estado_tiene_pose_y_garrote_y_se_puede_dibujar(self):
        jefe = pelea().jefe
        lienzo, camara = pygame.Surface((S.WIDTH, S.HEIGHT)), Camera(S.WIDTH, S.HEIGHT)
        for estado in ESTADOS:
            for ataque in ("swing", "leap", "throw"):
                for t in (0.0, 0.2, 1.0):
                    jefe.state, jefe.attack, jefe.state_time = estado, ataque, t
                    self.assertIn(jefe.pose, POSES, estado)
                    angulo, mano = jefe.club()
                    self.assertTrue(-180 <= angulo <= 90 and len(mano) == 2)
                    for lado in (-1, 1):
                        jefe.facing = lado
                        jefe.draw(lienzo, camara)


class TestCombateEntero(unittest.TestCase):
    def test_jugando_bien_se_le_puede_ganar_en_un_tiempo_razonable(self):
        for semilla in range(4):
            p = combatir(cuidadoso_oni, semilla, clase=Oni)
            self.assertTrue(p.jefe.dead and not p.ronin.dead, (semilla, p.jefe.health, p.ronin.health))
            self.assertTrue(15 < p.cuadro * DT < 150, p.cuadro * DT)

    def test_atacar_sin_mirar_no_alcanza(self):
        for semilla in range(4):
            p = combatir(machaca, semilla, clase=Oni)
            self.assertTrue(p.ronin.dead and not p.jefe.dead, (semilla, p.jefe.health))


if __name__ == "__main__":
    unittest.main()
