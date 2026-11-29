"""Pruebas de los objetos que se recogen (té, estuche, pergaminos) y de los shuriken limitados."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from interfaz.hud import draw_hud
from mundo.level import Level
from mundo.world import World
from nucleo import settings as S
from objetos.pickup import PICKUP_CHARS, CounterScroll, PlungeScroll, ShurikenCase, Tea
from personajes.player import InputState

DT = 1 / 60
LANZAR = InputState(throw_pressed=True)


def mundo(fila="", extra=""):
    """Una sala plana; `fila` se escribe sobre el suelo desde la columna 2 (donde está el Ronin en la 2)."""
    suelo = [".." + "P" + fila]
    filas = ["." * 60] * 13 + [suelo[0].ljust(60, ".")] + ["#" * 60] * 2
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "sala.txt"
        ruta.write_text(extra + "\n".join(filas), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            return World(Level(ruta))


def avanzar(m, segundos, entrada=None):
    sonidos = []
    for _ in range(round(segundos / DT)):
        m.update(DT, entrada or InputState())
        sonidos += m.take_sounds()
    return sonidos


def lanzar(m):
    return avanzar(m, DT, LANZAR) + avanzar(m, S.ACTION_TIME["throw"] + 0.05)


class TestShuriken(unittest.TestCase):
    def test_se_empieza_con_la_dotacion_inicial_y_se_gastan_al_salir(self):
        m = mundo()
        ronin = m.player
        self.assertEqual(ronin.shurikens, S.SHURIKEN_START)
        m.update(DT, LANZAR)
        self.assertEqual(ronin.shurikens, S.SHURIKEN_START)             # todavía en la mano
        avanzar(m, S.THROW_RELEASE + 2 * DT)
        self.assertEqual(ronin.shurikens, S.SHURIKEN_START - 1)

    def test_sin_shuriken_no_lanza_y_avisa(self):
        m = mundo()
        m.player.shurikens = 0
        sonidos = lanzar(m)
        self.assertIn("vacio", sonidos)
        self.assertFalse(any(shot.friendly for shot in m.projectiles))
        self.assertEqual(m.player.shurikens, 0)

    def test_si_lo_interrumpen_antes_de_soltarlo_no_se_gasta(self):
        m = mundo()
        m.update(DT, LANZAR)
        m.player.take_damage(m.player.center[0] + 40)
        avanzar(m, 0.5)
        self.assertEqual(m.player.shurikens, S.SHURIKEN_START)

    def test_en_el_modo_pruebas_no_se_acaban(self):
        m = mundo(extra=";modo=pruebas\n")
        m.player.shurikens = 0
        lanzar(m)
        self.assertTrue(m.player.infinite_shurikens)
        self.assertTrue(any(shot.friendly for shot in m.projectiles))

    def test_al_llegar_al_jefe_hay_al_menos_la_dotacion(self):
        for antes, despues in ((0, S.SHURIKEN_START), (9, 9)):
            m = mundo("." * 40 + "T", extra=";arena=30\n")
            m.player.shurikens = antes
            m.start_boss()
            self.assertEqual(m.player.shurikens, despues)


class TestObjetos(unittest.TestCase):
    def test_las_letras_del_mapa(self):
        m = mundo("..V..S..G..D")
        self.assertEqual([type(o) for o in m.pickups], [Tea, ShurikenCase, CounterScroll, PlungeScroll])
        self.assertEqual(set(PICKUP_CHARS), set("VSGD"))

    def test_el_te_cura_un_corazon_y_se_guarda_si_no_hace_falta(self):
        m = mundo("....V")
        m.player.pos.x = m.pickups[0].x - 12
        avanzar(m, 0.1)
        self.assertEqual(len(m.pickups), 1)                             # con la vida llena se queda ahí
        m.player.health = 2
        sonidos = avanzar(m, 0.1)
        self.assertEqual(m.player.health, 2 + S.TEA_HEAL)
        self.assertEqual(m.pickups, [])
        self.assertIn("recoger", sonidos)

    def test_el_estuche_repone_hasta_el_maximo(self):
        for antes, despues, queda in ((2, 2 + S.SHURIKEN_PICKUP, 0), (9, S.SHURIKEN_MAX, 0), (10, 10, 1)):
            m = mundo("....S")
            m.player.shurikens = antes
            m.player.pos.x = m.pickups[0].x - 12
            avanzar(m, 0.1)
            self.assertEqual((m.player.shurikens, len(m.pickups)), (despues, queda), antes)

    def test_se_recoge_caminando(self):
        m = mundo("......S")
        m.player.shurikens = 0
        avanzar(m, 1.0, InputState(move_x=1))
        self.assertEqual(m.player.shurikens, S.SHURIKEN_PICKUP)

    def test_el_pergamino_ensena_la_tecnica_y_lo_explica_un_rato(self):
        m = mundo("....G")
        m.player.pos.x = m.pickups[0].x - 12
        sonidos = avanzar(m, 0.1)
        self.assertEqual(m.player.techniques, {"contragolpe"})
        self.assertEqual(m.message[0], S.TECHNIQUES["contragolpe"][0])
        self.assertIn("aprender", sonidos)
        avanzar(m, S.MESSAGE_TIME + 0.2)
        self.assertIsNone(m.message)

    def test_al_caer_al_vacio_se_conserva_y_al_reiniciar_vuelve_todo(self):
        m = mundo("....S")
        m.player.shurikens = 0
        m.player.pos.x = m.pickups[0].x - 12
        avanzar(m, 0.1)
        m.player.fall_out(m.level.spawn)
        self.assertEqual((m.player.shurikens, m.pickups), (S.SHURIKEN_PICKUP, []))
        nuevo = World(m.level)
        self.assertEqual((len(nuevo.pickups), nuevo.player.shurikens), (1, S.SHURIKEN_START))

    def test_flota_sin_mover_la_caja(self):
        m = mundo("....V")
        te = m.pickups[0]
        caja = te.rect
        alturas = []
        for _ in range(120):
            te.update(DT)
            alturas.append(te.offset)
        self.assertEqual(te.rect, caja)
        self.assertGreater(max(alturas) - min(alturas), S.PICKUP_BOB[0])

    def test_las_imagenes_existen(self):
        for clase in PICKUP_CHARS.values():
            self.assertTrue((S.SPRITES_DIR / "objetos" / f"{clase.image_name}.png").exists(), clase.image_name)


class TestPantalla(unittest.TestCase):
    def test_se_dibuja_con_contador_aviso_y_objetos(self):
        import pygame
        pygame.init()
        m = mundo("..V.S.G.D")
        pantalla = pygame.Surface((S.WIDTH, S.HEIGHT))
        fuente = pygame.font.Font(None, 18)
        m.player.techniques.update(S.TECHNIQUES)
        m.message = (*S.TECHNIQUES["descendente"], 1.0)
        m.player.counter_time = 1.0
        draw_hud(pantalla, fuente, m, True, True)
        for item in m.pickups:
            item.draw(pantalla, m.camera)
        m.player.draw(pantalla, m.camera)


if __name__ == "__main__":
    unittest.main()
