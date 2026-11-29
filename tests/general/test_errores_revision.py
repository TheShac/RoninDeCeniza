"""Pruebas de errores encontrados al revisar el juego con partidas al azar: plataformas móviles, flechas, arquero
acorralado y configuración."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pygame

from juego import config
from nucleo import settings as S
from personajes.enemy import Archer
from mundo.level import Level
from objetos.moving_platform import MovingPlatform, step
from nucleo.physics import overlaps
from personajes.player import Player, InputState
from objetos.projectile import Arrow

DT = 1 / 60


def dentro(entidad, bloques):
    return any(overlaps(entidad.pos.x, entidad.pos.y, *entidad.size, r) for r in bloques)


def nivel_de(texto):
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "n.txt"
        ruta.write_text(texto, encoding="utf-8")
        return Level(ruta)


class TestPlataformas(unittest.TestCase):
    def test_rozar_en_diagonal_no_arrastra_al_otro_extremo(self):
        """Una plataforma que baja en diagonal y toca la cabeza no puede mover al Ronin todo su ancho."""
        suelo = [pygame.Rect(0, 500, 600, 32)]
        p = Player(300, 442)                                            # de pie: cabeza en y = 442
        p.on_ground = True
        plat = MovingPlatform(250, 425, 96, path=(-100, 100), speed=85)  # su borde inferior (441) casi toca la cabeza
        for _ in range(2):
            x = p.pos.x
            step(plat, DT, [p], suelo)
            self.assertLess(abs(p.pos.x - x), 30)
        self.assertFalse(dentro(p, suelo))

    def test_aplastado_contra_un_techo_no_queda_dentro_del_bloque(self):
        bloques = [pygame.Rect(0, 288, 64, 32)]                          # techo justo sobre la entidad
        p = Player(30, 320)
        plat = MovingPlatform(40, 379, 96, path=(0, -100), speed=120)    # sube hacia él desde abajo
        for _ in range(12):
            step(plat, DT, [p], bloques)
            self.assertFalse(dentro(p, bloques))
            self.assertFalse(dentro(p, [plat.rect]))

    def test_quien_va_encima_no_queda_atravesado_contra_el_techo(self):
        bloques = [pygame.Rect(0, 100, 320, 32)]
        p = Player(100, 150)                                             # pies en y = 208, sobre la plataforma
        p.on_ground = True
        plat = MovingPlatform(80, 208, 96, path=(0, -100), speed=120)
        for _ in range(40):
            step(plat, DT, [p], bloques)
            p.on_ground = abs(p.pos.y + p.size[1] - plat.rect.top) <= 1
            self.assertFalse(dentro(p, bloques))
            self.assertFalse(dentro(p, [plat.rect]))


class TestFlechas(unittest.TestCase):
    def test_no_atraviesa_una_plataforma_delgada_a_30_fps(self):
        nivel = nivel_de("\n".join(["." * 20] * 10))
        nivel.solids.append(pygame.Rect(0, 100, 640, S.PLATFORM_H))
        for inicio in range(60, 100):
            flecha = Arrow(100, inicio, 0.0, S.ARROW_SPEED * S.PARRY_SPEED_BONUS)
            for _ in range(8):
                flecha.update(S.MAX_DT, nivel)
            self.assertFalse(flecha.alive, inicio)
            self.assertLess(flecha.pos.y, 100 + S.PLATFORM_H, inicio)


class TestArqueroAcorralado(unittest.TestCase):
    def test_no_cambia_de_estado_en_cada_cuadro(self):
        nivel = nivel_de("\n".join(["." * 20] * 4 + ["#" + "." * 19, "#" + "." * 19, "#" * 20]))
        arquero = Archer("cazador", 32 + 12, 6 * S.TILE)                 # de espaldas pegado a la pared izquierda
        p = Player(130, 6 * S.TILE - 58)
        estados = []
        for _ in range(180):
            arquero.update(DT, nivel, p)
            estados.append(arquero.state)
        cambios = sum(a != b for a, b in zip(estados, estados[1:]))
        self.assertLessEqual(cambios, 6, estados[:20])
        self.assertIn("shoot", estados)


class TestConfiguracion(unittest.TestCase):
    def test_un_si_no_mal_escrito_vuelve_al_valor_por_defecto(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "config.json"
            ruta.write_text('{"pantalla_completa": "false", "parallax": 0, "ayuda": false}', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                cfg = config.load_config(ruta)
        self.assertIs(cfg["pantalla_completa"], False)
        self.assertIs(cfg["parallax"], True)
        self.assertIs(cfg["ayuda"], False)


if __name__ == "__main__":
    unittest.main()
