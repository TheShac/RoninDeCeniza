"""Pruebas de la meta del nivel (el torii, letra 'T' en el mapa)."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from nucleo import settings as S
from mundo.level import Level
from personajes.player import Player, InputState

DT = 1 / 60
MAPA = "\n".join(["." * 30] * 8 + ["..P" + "." * 17 + "T" + "." * 9, "#" * 30])


def nivel_de(texto):
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "meta.txt"
        ruta.write_text(texto, encoding="utf-8")
        return Level(ruta)


class TestMeta(unittest.TestCase):
    def test_el_torii_se_apoya_en_el_suelo_y_no_es_solido(self):
        nivel = nivel_de(MAPA)
        self.assertEqual(nivel.goal, (20 * S.TILE + S.TILE / 2, 9 * S.TILE))
        self.assertEqual(len(nivel.solids), 30)

    def test_sin_torii_no_hay_meta(self):
        nivel = nivel_de(MAPA.replace("T", "."))
        self.assertIsNone(nivel.goal)
        self.assertFalse(nivel.goal_reached((0, 0, 24, 58)))

    def test_se_llega_al_cruzar_el_centro_corriendo(self):
        nivel = nivel_de(MAPA)
        p = Player(*nivel.spawn)
        for _ in range(240):
            p.update(DT, InputState(move_x=1), nivel)
            if nivel.goal_reached(p.rect):
                break
        self.assertTrue(nivel.goal_reached(p.rect))
        self.assertLess(abs(p.center[0] - nivel.goal[0]), 40)

    def test_antes_del_torii_todavia_no(self):
        nivel = nivel_de(MAPA)
        gx, gy = nivel.goal
        self.assertFalse(nivel.goal_reached((gx - 80, gy - 58, 24, 58)))

    def test_tambien_cuenta_si_se_cruza_saltando_por_encima(self):
        nivel = nivel_de(MAPA)
        gx, gy = nivel.goal
        self.assertTrue(nivel.goal_reached((gx - 12, gy - 260, 24, 58)))

    def test_por_debajo_de_la_base_no_cuenta(self):
        nivel = nivel_de(MAPA)
        gx, gy = nivel.goal
        self.assertFalse(nivel.goal_reached((gx - 12, gy + 4, 24, 58)))

    def test_cada_mapa_del_menu_termina_en_un_torii_sobre_suelo_plano(self):
        for _, archivo in S.LEVELS:
            with contextlib.redirect_stdout(io.StringIO()):
                nivel = Level(S.LEVELS_DIR / archivo)
            gx, gy = nivel.goal
            if nivel.arena is None:
                self.assertGreater(gx, nivel.width - 20 * S.TILE, archivo)
            else:                                                   # con jefe: el torii está a la entrada de la arena
                self.assertEqual((gx - nivel.arena, nivel.width - nivel.arena), (3.5 * S.TILE, S.WIDTH), archivo)
            for dx in range(-7, 4):                                # unas casillas a cada lado: suelo sin obstáculos
                x = gx + dx * S.TILE
                self.assertTrue(any(r.collidepoint(x, gy + 1) for r in nivel.static_solids), (archivo, dx))
                self.assertFalse(any(r.collidepoint(x, gy - 16) for r in nivel.static_solids), (archivo, dx))


if __name__ == "__main__":
    unittest.main()
