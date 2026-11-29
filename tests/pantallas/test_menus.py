"""Pruebas de las pantallas y menús (menu.py) y de la configuración que se cambia desde ellos (config.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from juego import config
from interfaz import menu
from nucleo import settings as S

NIVELES = [("Práctica", "nivel1.txt")]


def menu_simple():
    """Un menú con un solo mapa, sin Modo historia ni submenú de práctica (eso se prueba en test_historia.py)."""
    return menu.Flow(NIVELES, campaign=(), practice=())


def elegir(flow, opcion):
    """Baja hasta la opción con ese identificador y la acepta."""
    ids = [i for i, _ in flow.options]
    while flow.options[flow.selected][0] != opcion:
        assert opcion in ids, (opcion, ids)
        flow.command("down")
    return flow.command("accept")


def jugando():
    flow = menu_simple()
    elegir(flow, "level:0")
    return flow


class TestPantallas(unittest.TestCase):
    def test_empieza_en_el_menu_y_carga_el_nivel_elegido(self):
        flow = menu_simple()
        self.assertEqual(flow.state, menu.MENU)
        self.assertFalse(flow.in_level)
        self.assertEqual(flow.command("accept"), ("load", "nivel1.txt"))
        self.assertEqual(flow.state, menu.PLAYING)

    def test_esc_en_el_menu_principal_no_cierra_el_juego(self):
        flow = menu_simple()
        self.assertIsNone(flow.command("back"))
        self.assertEqual(flow.state, menu.MENU)

    def test_la_pausa_tiene_las_opciones_pedidas_en_orden(self):
        flow = jugando()
        flow.command("back")
        self.assertEqual(flow.state, menu.PAUSED)
        self.assertEqual([t for _, t in flow.options],
                         ["Continuar", "Reiniciar", "Menú principal", "Configuración", "Salir"])

    def test_esc_pausa_y_esc_continua(self):
        flow = jugando()
        flow.command("back")
        self.assertIsNone(flow.command("back"))
        self.assertEqual(flow.state, menu.PLAYING)

    def test_jugando_las_flechas_no_mueven_ningun_menu(self):
        flow = jugando()
        for orden in ("up", "down", "left", "right", "accept"):
            self.assertIsNone(flow.command(orden))
        self.assertEqual(flow.state, menu.PLAYING)

    def test_cada_opcion_de_la_pausa(self):
        for opcion, efecto, estado in (("continue", None, menu.PLAYING), ("restart", ("restart",), menu.PLAYING),
                                       ("menu", ("menu",), menu.MENU), ("settings", None, menu.SETTINGS),
                                       ("quit", ("quit",), menu.PAUSED)):
            flow = jugando()
            flow.command("back")
            self.assertEqual(elegir(flow, opcion), efecto, opcion)
            self.assertEqual(flow.state, estado, opcion)

    def test_la_seleccion_da_la_vuelta(self):
        flow = jugando()
        flow.command("back")
        flow.command("up")
        self.assertEqual(flow.options[flow.selected][0], "quit")
        flow.command("down")
        self.assertEqual(flow.options[flow.selected][0], "continue")

    def test_configuracion_vuelve_a_donde_se_abrio(self):
        flow = menu_simple()
        elegir(flow, "settings")
        self.assertFalse(flow.in_level)
        flow.command("back")
        self.assertEqual((flow.state, flow.options[flow.selected][0]), (menu.MENU, "settings"))
        flow = jugando()
        flow.command("back")
        elegir(flow, "settings")
        self.assertTrue(flow.in_level)
        elegir(flow, "return")
        self.assertEqual((flow.state, flow.options[flow.selected][0]), (menu.PAUSED, "settings"))

    def test_configuracion_cambia_valores_con_izquierda_derecha_y_aceptar(self):
        flow = menu_simple()
        elegir(flow, "settings")
        self.assertEqual(flow.command("right"), ("setting", "pantalla_completa", 1))
        self.assertEqual(flow.command("left"), ("setting", "pantalla_completa", -1))
        self.assertEqual(flow.command("accept"), ("setting", "pantalla_completa", 1))
        self.assertEqual(flow.state, menu.SETTINGS)

    def test_victoria_ignora_aceptar_un_momento(self):
        flow = jugando()
        flow.finish_level(75.4)
        self.assertEqual(flow.state, menu.VICTORY)
        self.assertIsNone(flow.command("accept"))
        self.assertIsNone(flow.command("back"))
        flow.update(S.MENU_LOCK + 0.01)
        self.assertEqual(flow.command("accept"), ("restart",))
        self.assertEqual(menu.format_time(flow.time), "1:15")

    def test_derrota_permite_reintentar_o_volver_al_menu(self):
        flow = jugando()
        flow.player_died()
        flow.update(1.0)
        self.assertEqual([i for i, _ in flow.options], ["restart", "menu", "quit"])
        self.assertEqual(flow.command("back"), ("menu",))
        self.assertEqual(flow.state, menu.MENU)


class TestMouse(unittest.TestCase):
    def test_las_cajas_no_se_solapan_y_caben_en_pantalla(self):
        for flow in (menu_simple(), jugando()):
            flow.command("back")
            rects = flow.rects
            for a, b in zip(rects, rects[1:]):
                self.assertLessEqual(a[1] + a[3], b[1])
            for x, y, w, h in rects:
                self.assertTrue(0 <= x and x + w <= S.WIDTH and 0 <= y and y + h <= S.HEIGHT)

    def test_indice_bajo_el_mouse(self):
        rects = menu.item_rects(menu.PAUSED, 5)
        x, y, w, h = rects[2]
        self.assertEqual(menu.index_at((x + 5, y + 5), rects), 2)
        self.assertIsNone(menu.index_at((x - 5, y + 5), rects))
        self.assertIsNone(menu.index_at((x + 5, y + h + 2), rects))   # en el hueco entre opciones

    def test_clic_y_clic_derecho(self):
        flow = jugando()
        flow.command("back")
        self.assertIsNone(flow.click(1, -1))                          # clic derecho no activa botones
        self.assertEqual(flow.click(1, 1), ("restart",))
        flow = menu_simple()
        elegir(flow, "settings")
        self.assertEqual(flow.click(1, -1), ("setting", "tamano", -1))
        self.assertIsNone(flow.click(None, 1))


class TestAjustes(unittest.TestCase):
    def test_si_no_se_alterna(self):
        cfg = config.change_setting(dict(config.DEFAULTS), "parallax", 1)
        self.assertFalse(cfg["parallax"])
        self.assertEqual(config.setting_label(cfg, "parallax"), "No")
        self.assertTrue(config.change_setting(cfg, "parallax", -1)["parallax"])
        self.assertTrue(config.DEFAULTS["parallax"])                  # no modifica el original

    def test_el_tamano_recorre_los_valores_en_ambos_sentidos(self):
        cfg = dict(config.DEFAULTS)
        self.assertEqual(config.setting_label(cfg, "tamano"), "Automático")
        siguiente = config.change_setting(cfg, "tamano", 1)
        self.assertEqual(config.setting_label(siguiente, "tamano"), "960 x 544")
        anterior = config.change_setting(cfg, "tamano", -1)
        self.assertEqual((anterior["ancho"], anterior["alto"]), config.SIZE_PRESETS[-1])

    def test_un_tamano_escrito_a_mano_no_rompe_el_menu(self):
        cfg = dict(config.DEFAULTS, ancho=1234, alto=700)
        self.assertEqual(config.setting_label(cfg, "tamano"), "1234 x 700")
        self.assertEqual(config.change_setting(cfg, "tamano", 1)["ancho"], "auto")

    def test_guardar_y_volver_a_leer(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "config.json"
            cfg = dict(config.DEFAULTS, ancho=1280, alto=720, ayuda=False)
            self.assertTrue(config.save_config(ruta, cfg))
            self.assertEqual(config.load_config(ruta), cfg)


if __name__ == "__main__":
    unittest.main()
