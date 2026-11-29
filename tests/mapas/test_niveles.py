"""Pruebas de los mapas del menú (tutorial, niveles 1 y 2 y práctica): carga, letreros, recorrido y obstáculos."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nucleo import settings as S
from mundo.level import Level
from personajes.player import Player, InputState
from ayudas.recorrido import buscar

DT = 1 / 60


def cargar(archivo):
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        nivel = Level(S.LEVELS_DIR / archivo)
    return nivel, salida.getvalue()


def hay_bloque(nivel, col, fila):
    punto = ((col + 0.5) * S.TILE, (fila + 0.5) * S.TILE)
    return any(r.collidepoint(*punto) for r in nivel.static_solids)


def alcance_en_plano(cuadro_del_dash=None):
    """Distancia horizontal (px) de un salto a la carrera sobre suelo plano, con la física del juego."""
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "plano.txt"
        ruta.write_text("\n".join(["." * 120] * 12 + ["#" * 120]), encoding="utf-8")
        nivel = Level(ruta)
    jugador = Player(2 * S.TILE, 12 * S.TILE - S.PLAYER_SIZE[1])
    for _ in range(60):
        jugador.update(DT, InputState(move_x=1), nivel)
    inicio = jugador.pos.x
    for cuadro in range(200):
        jugador.update(DT, InputState(move_x=1, jump_pressed=cuadro == 0, jump_held=True,
                                      dash_pressed=cuadro == cuadro_del_dash), nivel)
        if cuadro > 0 and jugador.on_ground:
            break
    return jugador.pos.x - inicio


class TestMapasDelMenu(unittest.TestCase):
    def test_el_menu_ofrece_tutorial_los_dos_niveles_y_practica(self):
        self.assertEqual([nombre for nombre, _ in S.LEVELS], ["Tutorial", "Nivel 1", "Nivel 2", "Práctica"])
        for _, archivo in S.LEVELS:
            self.assertTrue((S.LEVELS_DIR / archivo).is_file(), archivo)

    def test_se_cargan_sin_avisos_y_con_todas_las_filas_iguales(self):
        for _, archivo in S.LEVELS:
            nivel, avisos = cargar(archivo)
            self.assertEqual(avisos, "", archivo)
            filas = [f for f in (S.LEVELS_DIR / archivo).read_text(encoding="utf-8").splitlines() if f[:1] != ";"]
            self.assertEqual((len(filas), len({len(f) for f in filas})), (17, 1), archivo)
            self.assertIsNotNone(nivel.goal, archivo)

    def test_solo_la_practica_es_modo_pruebas(self):
        self.assertEqual([cargar(a)[0].test_mode for _, a in S.LEVELS], [False, False, False, True])

    def test_solo_el_tutorial_oculta_los_controles_en_pantalla(self):
        self.assertEqual([cargar(a)[0].show_help for _, a in S.LEVELS], [False, True, True, True])

    def test_el_tutorial_explica_cada_control_en_orden(self):
        letreros = [texto for _, _, texto in sorted(cargar("tutorial.txt")[0].signs)]
        titulos = [t.split("|")[0] for t in letreros]
        self.assertEqual(titulos, ["MOVERSE", "SALTAR", "SALTO ALTO", "VACÍO", "AGACHARSE", "DASH", "DASH DIAGONAL",
                                   "TAJO", "SHURIKEN", "DESVÍO", "META"])
        todo = " ".join(letreros)
        for tecla in ("A / D", "Esc", "Espacio", "S para", "Shift", "D + W", "J o clic", "E:", "K o clic", "torii"):
            self.assertIn(tecla, todo)


class TestSePuedenCompletar(unittest.TestCase):
    def test_desde_la_partida_se_llega_al_torii(self):
        """Sin enemigos: comprueba que ningún muro, foso, sierra o plataforma corta el camino."""
        for _, archivo in S.LEVELS:
            llego, x, _ = buscar(cargar(archivo)[0])
            self.assertTrue(llego, f"{archivo}: no se pasa de la columna {int(x // S.TILE)}")


class TestObstaculosDelTutorial(unittest.TestCase):
    def setUp(self):
        self.nivel = cargar("tutorial.txt")[0]

    def test_bajo_la_viga_solo_se_cabe_agachado(self):
        viga = self.nivel.platforms[0].rect
        hueco = 15 * S.TILE - viga.bottom
        self.assertTrue(S.PLAYER_CROUCH_H <= hueco < S.PLAYER_SIZE[1], hueco)
        for col in range(viga.left // S.TILE, viga.right // S.TILE):          # encima no hay por dónde pasar
            self.assertTrue(all(hay_bloque(self.nivel, col, fila) for fila in range(2, 13)), col)

    def test_el_foso_obliga_a_usar_el_dash(self):
        fin = next(c for c in range(81, 120) if hay_bloque(self.nivel, c, 10))     # primera columna del otro lado
        ancho = (fin - 81) * S.TILE
        sin_dash = alcance_en_plano() + S.PLAYER_SIZE[0] + S.RUN_SPEED * S.COYOTE_TIME
        self.assertGreater(ancho, sin_dash)
        self.assertLess(ancho, max(alcance_en_plano(c) for c in range(1, 40, 3)))

    def test_si_se_cae_al_foso_se_puede_volver_a_subir(self):
        self.assertTrue(buscar(self.nivel, hasta_x=93 * S.TILE, inicio=(85 * S.TILE, 15 * S.TILE - 58))[0])

    def test_el_segundo_muro_obliga_al_dash_diagonal(self):
        self.assertGreater(5 * S.TILE, S.JUMP_SPEED ** 2 / (2 * S.GRAVITY))     # más alto que el salto
        self.assertTrue(all(hay_bloque(self.nivel, 112, fila) for fila in range(10, 15)))
        self.assertTrue(buscar(self.nivel, hasta_x=120 * S.TILE, inicio=(102 * S.TILE, 15 * S.TILE - 58))[0])


class TestNivel2(unittest.TestCase):
    """La montaña: nieve y hielo, plataformas en movimiento, sierras e hinchados; al final, el Oni."""

    def setUp(self):
        self.nivel = cargar("nivel2.txt")[0]

    def test_usa_el_tema_y_el_fondo_de_nieve(self):
        n = self.nivel
        self.assertEqual((n.theme, n.background, n.zone[0]), ("nieve", "nieve", "cumbre"))

    def test_termina_en_la_arena_del_oni(self):
        n = self.nivel
        self.assertEqual((n.arena, n.boss_kind), (317 * S.TILE, "oni"))
        self.assertLess(max(x for _, _, x, _ in n.enemy_spawns), n.arena)
        for col in range(n.arena // S.TILE, n.width // S.TILE - 1):                  # suelo plano y despejado
            x = (col + 0.5) * S.TILE
            self.assertTrue(any(r.collidepoint(x, n.goal[1] + 1) for r in n.solids), col)
            self.assertFalse(any(r.collidepoint(x, y) for r in n.solids for y in range(16, int(n.goal[1]), S.TILE)), col)

    def test_reune_las_mecanicas_de_la_montana(self):
        n = self.nivel
        self.assertGreaterEqual(len(n.ice), 30)
        self.assertGreaterEqual(len(n.mud), 10)                       # nieve blanda: la misma física del lodo
        self.assertEqual(sorted({p.kind for p in n.platforms}), ["circular", "linear"])
        self.assertTrue(any(p.path[1] < 0 for p in n.platforms))      # un elevador
        self.assertGreaterEqual(len(n.saw_specs), 3)
        self.assertGreaterEqual(sum(e[0] == "hinchado" for e in n.enemy_spawns), 2)

    def test_las_plataformas_bastan_sin_usar_el_dash(self):
        self.assertTrue(buscar(self.nivel, sin=("dash", "diagonal"))[0])

    def test_sin_las_plataformas_y_sin_dash_no_se_pasa(self):
        self.nivel.platforms = []
        llego, x, _ = buscar(self.nivel, sin=("dash", "diagonal"), limite=8000, alturas=(0.5,))
        self.assertFalse(llego)
        self.assertLess(x, 152 * S.TILE)                              # no se cruza la primera zanja


if __name__ == "__main__":
    unittest.main()
