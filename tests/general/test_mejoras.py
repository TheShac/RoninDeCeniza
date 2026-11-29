"""Pruebas de las correcciones y mejoras: marca del salto, teclas de depuración, pausa al perder el foco, golpes con
peso (masa, pausa de impacto, temblor), "Siguiente nivel", sonido y vista F1."""
import contextlib
import io
import math
import os
import re
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")          # las pruebas del juego completo no abren ventana ni suenan
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame

from juego import config
from juego import game
from sonido import generar_sonidos
from interfaz import menu
from nucleo import settings as S
from ayudas.arena_prueba import DT, Pelea
from mundo.combat import apply_blast
from graficos.debug_view import reflection_lines, sector_points
from mundo.effects import Effects
from personajes.enemy import Bloater, Runner, Walker
from personajes.entity import Entity
from mundo.level import Level
from jefes.oni import Oni
from personajes.player import InputState, Player
from objetos.projectile import Arrow, Projectile, Reflectable, Rock, Shockwave, Shuriken
from jefes.samurai import Samurai
from juego.sound import SoundBank
from mundo.world import World

NIVELES = [(nombre, archivo) for nombre, archivo in S.LEVELS]


def tearDownModule():
    pygame.quit()


def cargar(archivo):
    with contextlib.redirect_stdout(io.StringIO()):
        return Level(S.LEVELS_DIR / archivo)


def mundo(archivo="practica.txt"):
    return World(cargar(archivo))


class TestMarcaDelSalto(unittest.TestCase):
    def saltando(self, clase):
        p = Pelea(750, 250, clase=clase)
        p.jefe.start_attack("leap")
        for _ in range(240):
            p.paso()
            if p.jefe.state == "leap" and p.jefe.state_time > 0.2:
                return p
        self.fail("no saltó")

    def test_se_borra_si_muere_en_el_aire(self):
        for clase in (Samurai, Oni):
            p = self.saltando(clase)
            self.assertIsNotNone(p.jefe.leap_target)
            p.jefe.health = 1
            p.jefe.damage(1, p.jefe.center[0] - 100)
            self.assertEqual((p.jefe.state, p.jefe.leap_target), ("dead", None), clase.__name__)

    def test_se_borra_si_cambia_de_fase_en_el_aire(self):
        for clase in (Samurai, Oni):
            p = self.saltando(clase)
            p.jefe.health = p.jefe.max_health // 2 + 1
            p.jefe.damage(1, p.jefe.center[0] - 100)
            self.assertEqual((p.jefe.state, p.jefe.leap_target), ("roar", None), clase.__name__)


class TestJerarquias(unittest.TestCase):
    def test_los_personajes_son_entidades_con_masa(self):
        for clase in (Player, Walker, Runner, Bloater, Samurai, Oni):
            self.assertTrue(issubclass(clase, Entity), clase.__name__)
            self.assertGreater(clase.mass, 0)

    def test_los_proyectiles_comparten_base(self):
        for clase in (Shuriken, Arrow, Rock, Shockwave):
            self.assertTrue(issubclass(clase, Projectile))
        self.assertTrue(issubclass(Rock, Reflectable))
        self.assertFalse(Shockwave.reflectable)
        self.assertEqual([c.breakable for c in (Shuriken, Arrow, Rock)], [False, False, True])


class TestMasa(unittest.TestCase):
    def test_la_explosion_cambia_la_velocidad_en_J_sobre_m(self):
        jugador = Player(300, 400)
        ligero = Runner("campesino", 315, 458)
        pesado = Bloater("sumo", 315, 458)
        datos = {"x": 240.0, "y": 430.0, "radius": S.BLAST_RADIUS, "impulse": S.BLAST_IMPULSE, "damage": 0}
        empujes = apply_blast(datos, jugador, [ligero, pesado])
        self.assertEqual([m for _, _, m in empujes], [S.PLAYER_MASS, S.RUNNER_MASS, S.BLOATER_MASS])
        impulsos = [math.hypot(*dv) * m for _, dv, m in empujes]            # J = m * dv: a igual distancia, igual J
        self.assertAlmostEqual(impulsos[1], impulsos[2], delta=impulsos[1] * 0.1)
        ligero, pesado = Runner("campesino", 360, 458), Bloater("sumo", 360, 458)
        ligero.apply_impulse(240, 0)
        pesado.apply_impulse(240, 0)
        self.assertAlmostEqual(ligero.vel.x, 240 / S.RUNNER_MASS)
        self.assertAlmostEqual(pesado.vel.x, 240 / S.BLOATER_MASS)

    def test_el_impulso_corta_el_dash(self):
        p = Player(100, 100)
        p.start_action("dash")
        p.apply_impulse(200, -100)
        self.assertNotEqual(p.action, "dash")


class TestSensacionDeGolpe(unittest.TestCase):
    def test_golpear_pide_pausa_destello_y_sonido(self):
        w = mundo("practica.txt")
        for _ in range(30):
            w.update(DT, InputState())
        w.take_sounds()
        p = w.player
        zombi = Walker("aldeano", p.center[0] + 50, p.pos.y + p.size[1])
        w.enemies = [zombi]
        p.facing = 1
        destello = 0.0
        w.update(DT, InputState(attack_pressed=True))
        for _ in range(30):
            if w.effects.freeze > 0:
                break
            w.update(DT, InputState())
            destello = max(destello, zombi.flash)
        sonidos = w.take_sounds()
        self.assertIn("tajo", sonidos)
        self.assertIn("golpe", sonidos)
        self.assertGreater(w.effects.freeze, 0)
        self.assertGreater(max(destello, zombi.flash), 0)

    def test_recibir_dano_hace_temblar_la_camara(self):
        w = mundo()
        w.enemies = []
        for _ in range(60):
            w.update(DT, InputState())
        self.assertEqual(w.effects.shake_strength, 0)
        x, y = w.player.center
        w.projectiles.append(Arrow(x + 30, y, -600, 0))
        for _ in range(10):
            w.update(DT, InputState())
            if w.effects.shake_strength:
                break
        self.assertLess(w.player.health, S.PLAYER_MAX_HEALTH)
        self.assertGreater(w.effects.shake_strength, 0)

    def test_el_temblor_se_apaga_y_la_pausa_se_consume(self):
        e = Effects()
        e.shake(6, 0.2)
        e.hit_stop(0.05)
        self.assertLessEqual(max(map(abs, e.shake_offset)), 6)
        self.assertEqual([e.consume_freeze(0.02) for _ in range(4)], [True, True, True, False])
        e.update(0.3)
        self.assertEqual(e.shake_offset, (0, 0))

    def test_un_temblor_debil_no_tapa_uno_fuerte(self):
        e = Effects()
        e.shake(8, 0.3)
        e.shake(3, 0.1)
        self.assertAlmostEqual(e.shake_strength, 8)


class TestMundo(unittest.TestCase):
    def test_f5_no_saca_al_ronin_de_la_arena(self):
        for archivo in ("nivel1.txt", "nivel2.txt"):
            w = mundo(archivo)
            w.start_boss()
            w.player.pos.update(w.level.arena + 200, w.level.goal[1] - w.player.size[1])
            antes = tuple(w.player.pos)
            w.jump_near_goal()
            self.assertEqual(tuple(w.player.pos), antes, archivo)

    def test_f5_sin_jefe_acerca_a_la_meta(self):
        w = mundo("nivel1.txt")
        w.jump_near_goal()
        self.assertAlmostEqual(w.player.pos.x, w.level.goal[0] - 7 * S.TILE)

    def test_los_sonidos_no_se_repiten(self):
        w = mundo()
        w.sounds = ["golpe", "golpe", "tajo"]
        self.assertEqual(w.take_sounds(), ["golpe", "tajo"])
        self.assertEqual(w.take_sounds(), [])


class TestSiguienteNivel(unittest.TestCase):
    def jugar(self, nombre):
        flow = menu.Flow(NIVELES)
        indice = [n for n, _ in NIVELES].index(nombre)
        flow.selected = indice
        flow.command("accept")
        flow.finish_level(30.0)
        flow.update(10)
        return flow

    def test_la_victoria_ofrece_el_nivel_que_sigue(self):
        for nombre, siguiente in (("Tutorial", "nivel1.txt"), ("Nivel 1", "nivel2.txt")):
            flow = self.jugar(nombre)
            self.assertEqual(flow.options[0][0], "next", nombre)
            self.assertEqual(flow.command("accept"), ("load", siguiente))
            self.assertEqual(flow.state, menu.PLAYING)

    def test_se_encadena_hasta_el_ultimo(self):
        flow = self.jugar("Tutorial")
        flow.command("accept")
        flow.finish_level(1.0)
        flow.update(10)
        self.assertEqual(flow.command("accept"), ("load", "nivel2.txt"))
        flow.finish_level(1.0)
        flow.update(10)
        self.assertNotIn("next", [k for k, _ in flow.options])

    def test_ni_el_ultimo_ni_la_practica_lo_ofrecen(self):
        for nombre in ("Nivel 2", "Práctica"):
            self.assertEqual(self.jugar(nombre).options[0][0], "restart", nombre)


def casi_iguales(a, b):
    """Dos .wav de 16 bits con las mismas muestras (se tolera el redondeo distinto de sin() y exp() entre sistemas)."""
    with wave.open(str(a)) as fa, wave.open(str(b)) as fb:
        da, db = fa.readframes(fa.getnframes()), fb.readframes(fb.getnframes())
    return len(da) == len(db) and all(abs(x - y) <= 2 for x, y in zip(memoryview(da).cast("h"), memoryview(db).cast("h")))


class TestSonido(unittest.TestCase):
    def nombres_usados(self):
        nombres = set(S.ACTION_SOUNDS.values())
        for ruta in (RAIZ / "src").rglob("*.py"):
            texto = ruta.read_text(encoding="utf-8")
            nombres |= set(re.findall(r'(?:\.play|sounds\.append)\("([a-z_]+)"\)', texto))
        for clase in (Samurai, Oni):
            nombres |= set(clase.state_sounds.values())
        return nombres

    def test_cada_sonido_que_pide_el_juego_existe(self):
        disponibles = {p.stem for p in S.SOUNDS_DIR.glob("*.wav")}
        self.assertEqual(self.nombres_usados() - disponibles, set())

    def test_el_generador_produce_wav_validos_y_siempre_iguales(self):
        with tempfile.TemporaryDirectory() as a, contextlib.redirect_stdout(io.StringIO()):
            nombres = generar_sonidos.main(a)
            for nombre in nombres:
                with wave.open(str(Path(a) / f"{nombre}.wav")) as f:
                    self.assertEqual((f.getnchannels(), f.getsampwidth(), f.getframerate()), (1, 2, S.SOUND_RATE))
                    self.assertGreater(f.getnframes(), 500)
                self.assertTrue(casi_iguales(Path(a) / f"{nombre}.wav", S.SOUNDS_DIR / f"{nombre}.wav"), nombre)

    def test_sin_archivos_el_juego_sigue_en_silencio(self):
        with tempfile.TemporaryDirectory() as carpeta, contextlib.redirect_stdout(io.StringIO()):
            banco = SoundBank(100, 100, Path(carpeta), Path(carpeta))
        banco.play("tajo")
        banco.play_all(["no_existe"])
        self.assertEqual(banco.sounds, {})


class TestVistaDeDepuracion(unittest.TestCase):
    def test_el_desvio_queda_anotado_con_la_ley_de_reflexion(self):
        w = mundo()
        w.enemies = []
        for _ in range(30):
            w.update(DT, InputState())
        p = w.player
        p.facing = 1
        w.projectiles.append(Arrow(p.center[0] + 60, p.slash_origin[1], -420, 0))
        w.update(DT, InputState(parry_pressed=True, aim=(0.8, -0.6)))
        for _ in range(20):
            if w.reflections:
                break
            w.update(DT, InputState())
        punto, v, n, salida, es_roca, _ = w.reflections[0]
        punto_v = v[0] * n[0] + v[1] * n[1]
        for eje in (0, 1):
            self.assertAlmostEqual(salida[eje], S.PARRY_SPEED_BONUS * (v[eje] - 2 * punto_v * n[eje]), places=3)
        self.assertFalse(es_roca)
        self.assertEqual(len(reflection_lines(w.reflections[0])), 2)

    def test_el_sector_del_tajo_mide_lo_que_alcanza(self):
        puntos = sector_points((0, 0), -1, 80, 120)
        self.assertEqual(puntos[0], (0, 0))
        for x, y in puntos[1:]:
            self.assertAlmostEqual(math.hypot(x, y), 80)
            self.assertLess(x, 0)


class TestJuegoCompleto(unittest.TestCase):
    """El bucle de verdad (game.Game), con ventana de mentira. No escribe en config.json."""

    @classmethod
    def setUpClass(cls):
        ajustes = dict(config.DEFAULTS, pantalla_completa=False, volumen_musica=0, volumen_efectos=0)
        with mock.patch.object(game, "load_config", return_value=ajustes), contextlib.redirect_stdout(io.StringIO()):
            cls.juego = game.Game()

    def setUp(self):
        j = self.juego
        j.debug = False
        j.flow = menu.Flow(NIVELES)
        j.flow.selected = 1                                      # Nivel 1
        with contextlib.redirect_stdout(io.StringIO()):
            j.menu_action(j.flow.command, "accept")

    def eventos(self, *eventos):
        with mock.patch.object(pygame.event, "get", return_value=list(eventos)):
            return self.juego.handle_events()

    def tecla(self, k):
        return self.eventos(pygame.event.Event(pygame.KEYDOWN, key=k))

    def test_r_solo_reinicia_con_la_depuracion_activa(self):
        j = self.juego
        antes = j.world
        with contextlib.redirect_stdout(io.StringIO()):
            self.tecla(pygame.K_r)
            self.assertIs(j.world, antes)
            self.tecla(pygame.K_F1)
            self.tecla(pygame.K_r)
        self.assertIsNot(j.world, antes)

    def test_se_pausa_al_cambiar_de_ventana(self):
        for tipo in game.AWAY_EVENTS:
            self.setUp()
            self.eventos(pygame.event.Event(tipo))
            self.assertEqual(self.juego.flow.state, menu.PAUSED)
            self.eventos(pygame.event.Event(tipo))                 # ya en pausa: no la quita
            self.assertEqual(self.juego.flow.state, menu.PAUSED)

    def test_la_pausa_de_impacto_congela_y_guarda_lo_pulsado(self):
        j = self.juego
        for _ in range(30):
            j.step(DT, set())
        j.world.effects.hit_stop(0.05)
        tiempo = j.world.level_time
        j.step(DT, {"attack"})
        j.step(DT, set())
        self.assertEqual(j.world.level_time, tiempo)
        for _ in range(3):
            j.step(DT, set())
        self.assertGreater(j.world.level_time, tiempo)
        self.assertEqual(j.world.player.action, "attack")

    def test_dibuja_con_f1_las_dos_peleas(self):
        j = self.juego
        j.debug = True
        for indice, ataques in ((1, ("slash", "charge", "leap", "wave")), (2, ("swing", "throw", "leap"))):
            with contextlib.redirect_stdout(io.StringIO()):
                j.load_level(S.LEVELS_DIR / NIVELES[indice][1])
            j.world.start_boss()
            j.world.player.pos.update(j.world.level.arena + 200, j.world.level.goal[1] - S.PLAYER_SIZE[1])
            for _ in range(150):
                j.world.player.health = S.PLAYER_MAX_HEALTH
                j.step(DT, set())
            for ataque in ataques:
                j.world.boss.start_attack(ataque)
                for n in range(100):
                    j.world.player.health = S.PLAYER_MAX_HEALTH
                    j.step(DT, {"parry"} if n % 20 == 0 else set())
                    if n % 5 == 0:
                        j.draw()


if __name__ == "__main__":
    unittest.main()
