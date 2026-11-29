"""Pruebas del Modo historia, del submenú de práctica y de la ayuda en pantalla."""
import contextlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")          # las pruebas del juego completo no abren ventana ni suenan
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pygame

from interfaz import menu, story, ui
from juego import config, game, sound
from nucleo import settings as S
from graficos.story_view import StoryView


def tearDownModule():
    pygame.quit()


def elegir(flow, opcion):
    """Baja hasta la opción con ese identificador y la acepta."""
    ids = [i for i, _ in flow.options]
    assert opcion in ids, (opcion, ids)
    while flow.options[flow.selected][0] != opcion:
        flow.command("down")
    flow.update(1.0)
    return flow.command("accept")


def pasar_escena(flow):
    """Pasa las páginas de la escena una a una; devuelve el efecto de la última."""
    while flow.state == menu.STORY:
        flow.update(S.STORY_LOCK + 0.01)
        efecto = flow.command("accept")
    return efecto


def ganar(flow, tecnicas=()):
    flow.finish_level(60.0, "Venciste", tecnicas)
    flow.update(S.MENU_LOCK + 0.01)


class TestMenuPrincipal(unittest.TestCase):
    def test_ofrece_historia_tutorial_y_practica_sin_botones_de_nivel(self):
        self.assertEqual([t for _, t in menu.Flow().options],
                         ["Modo historia", "Jugar: Tutorial", "Práctica", "Configuración", "Salir"])

    def test_la_practica_deja_elegir_el_campo_o_un_nivel(self):
        for indice, archivo in enumerate(("practica.txt", "nivel1.txt", "nivel2.txt")):
            flow = menu.Flow()
            self.assertIsNone(elegir(flow, "practice"))
            self.assertEqual((flow.state, flow.in_level), (menu.PRACTICE, False))
            self.assertEqual(elegir(flow, f"practice:{indice}"), ("load", archivo))
            self.assertEqual((flow.state, flow.mode), (menu.PLAYING, menu.PRACTICE_MODE))

    def test_volver_de_la_practica(self):
        for orden in ("back", "return"):
            flow = menu.Flow()
            elegir(flow, "practice")
            if orden == "back":
                flow.command("back")
            else:
                elegir(flow, "return")
            self.assertEqual((flow.state, flow.options[flow.selected][0]), (menu.MENU, "practice"))

    def test_las_opciones_caben_en_pantalla(self):
        flow = menu.Flow()
        for estado in (menu.MENU, menu.PRACTICE):
            flow.state = estado
            x, y, w, h = flow.rects[-1]
            self.assertLess(y + h + 20, S.HEIGHT - 30)

    def test_el_tutorial_invita_a_la_historia(self):
        flow = menu.Flow()
        self.assertEqual(elegir(flow, "level:0"), ("load", "tutorial.txt"))
        ganar(flow)
        self.assertEqual(flow.options[0], ("story", "Comenzar la historia"))
        flow.selected = 0
        self.assertIsNone(flow.command("accept"))
        self.assertEqual((flow.state, flow.scene), (menu.STORY, story.CHAPTERS[0]))

    def test_ganar_en_practica_no_continua_a_ninguna_parte(self):
        flow = menu.Flow()
        elegir(flow, "practice")
        elegir(flow, "practice:1")
        ganar(flow)
        self.assertEqual([o for o, _ in flow.options], ["restart", "menu", "quit"])


class TestModoHistoria(unittest.TestCase):
    def empezar(self):
        flow = menu.Flow()
        self.assertIsNone(elegir(flow, "story"))
        return flow

    def test_empieza_contando_la_historia(self):
        flow = self.empezar()
        self.assertEqual((flow.state, flow.scene, flow.page), (menu.STORY, story.CHAPTERS[0], 0))
        self.assertFalse(flow.in_level)
        self.assertEqual(flow.options, [])
        self.assertEqual(flow.rects, [])

    def test_aceptar_pasa_las_paginas_y_luego_carga_el_nivel(self):
        flow = self.empezar()
        for pagina in range(1, len(flow.scene.pages)):
            flow.update(1.0)
            self.assertIsNone(flow.command("accept"))
            self.assertEqual(flow.page, pagina)
        flow.update(1.0)
        self.assertEqual(flow.command("accept"), ("load", "nivel1.txt"))
        self.assertEqual((flow.state, flow.mode), (menu.PLAYING, menu.STORY_MODE))

    def test_una_pagina_recien_puesta_ignora_las_teclas(self):
        flow = self.empezar()
        self.assertIsNone(flow.command("accept"))
        self.assertIsNone(flow.command("back"))
        self.assertEqual((flow.state, flow.page), (menu.STORY, 0))

    def test_las_flechas_no_hacen_nada_en_una_escena(self):
        flow = self.empezar()
        flow.update(1.0)
        for orden in ("up", "down", "left", "right"):
            self.assertIsNone(flow.command(orden))
        flow.hover(None)
        self.assertEqual(flow.page, 0)

    def test_esc_salta_la_escena_y_el_clic_pasa_la_pagina(self):
        flow = self.empezar()
        flow.update(1.0)
        self.assertIsNone(flow.click(None, -1))
        self.assertIsNone(flow.click(None, 1))
        self.assertEqual(flow.page, 1)
        flow.update(1.0)
        self.assertEqual(flow.command("back"), ("load", "nivel1.txt"))

    def test_recorrido_completo_hasta_el_final(self):
        flow = self.empezar()
        self.assertEqual(pasar_escena(flow), ("load", "nivel1.txt"))
        ganar(flow, {"contragolpe"})
        self.assertEqual((flow.title, flow.options[0]), ("Capítulo superado", ("next", "Continuar la historia")))
        flow.selected = 0
        self.assertIsNone(flow.command("accept"))
        self.assertEqual(flow.scene, story.CHAPTERS[1])
        self.assertEqual(pasar_escena(flow), ("load", "nivel2.txt"))
        self.assertEqual(flow.carried, {"contragolpe"})
        ganar(flow, {"contragolpe", "descendente"})
        self.assertEqual(flow.options[0], ("next", "Ver el final"))
        flow.selected = 0
        flow.command("accept")
        self.assertIs(flow.scene, story.ENDING)
        self.assertEqual(pasar_escena(flow), ("menu",))
        self.assertEqual(flow.state, menu.MENU)

    def test_empezar_de_nuevo_borra_lo_aprendido(self):
        flow = self.empezar()
        pasar_escena(flow)
        ganar(flow, {"contragolpe"})
        elegir(flow, "next")
        pasar_escena(flow)
        flow.command("back")
        elegir(flow, "menu")
        elegir(flow, "story")
        self.assertEqual((flow.chapter, flow.carried), (0, set()))

    def test_hay_una_escena_por_capitulo(self):
        self.assertEqual(len(story.CHAPTERS), len(S.CAMPAIGN))
        self.assertLess(story.LIGHTHOUSE_PAGE, len(story.ENDING.pages))

    def test_la_musica_de_las_escenas_es_la_del_menu(self):
        self.assertEqual(sound.music_track(menu.STORY, "aldea", True, True), "menu")


class TestJuegoEnHistoriaYPractica(unittest.TestCase):
    """El bucle de verdad (game.Game), con ventana de mentira. No escribe en config.json."""

    @classmethod
    def setUpClass(cls):
        ajustes = dict(config.DEFAULTS, pantalla_completa=False, volumen_musica=0, volumen_efectos=0)
        with mock.patch.object(game, "load_config", return_value=ajustes), contextlib.redirect_stdout(io.StringIO()):
            cls.juego = game.Game()

    def setUp(self):
        self.juego.flow = menu.Flow()
        self.juego.world = self.juego.parallax = None

    def orden(self, orden="accept"):
        self.juego.flow.update(1.0)
        with contextlib.redirect_stdout(io.StringIO()):
            self.juego.menu_action(self.juego.flow.command, orden)

    def opcion(self, identificador):
        flow = self.juego.flow
        flow.selected = [o for o, _ in flow.options].index(identificador)
        self.orden()

    def test_las_tecnicas_pasan_al_capitulo_siguiente_y_se_conservan_al_reintentar(self):
        j = self.juego
        self.opcion("story")
        self.orden("back")                                      # salta la introducción
        self.assertEqual(j.world.player.techniques, set())
        self.assertFalse(j.world.level.test_mode)
        j.world.player.techniques.add("contragolpe")            # lo encuentra en el nivel 1
        j.flow.finish_level(50.0, "Venciste", j.world.player.techniques)
        self.opcion("next")
        self.orden("back")
        self.assertEqual(j.level_path.name, "nivel2.txt")
        self.assertEqual(j.world.player.techniques, {"contragolpe"})
        j.world.player.techniques.add("descendente")
        j.flow.player_died()
        self.opcion("restart")                                  # vuelve a como empezó el capítulo
        self.assertEqual(j.world.player.techniques, {"contragolpe"})

    def test_un_nivel_en_practica_trae_las_ayudas(self):
        j = self.juego
        self.opcion("practice")
        self.opcion("practice:1")
        self.assertEqual(j.level_path.name, "nivel1.txt")
        self.assertTrue(j.world.level.test_mode)
        self.assertEqual(j.world.player.techniques, set(S.TECHNIQUES))
        enemigos = len(j.world.enemies)
        with mock.patch.object(pygame.event, "get",
                               return_value=[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1)]):
            j.handle_events()
        self.assertEqual(len(j.world.enemies), enemigos + 1)
        j.step(1 / 60, set())
        self.assertTrue(j.world.player.infinite_shurikens)

    def test_el_campo_de_practica_no_regala_las_tecnicas(self):
        self.opcion("practice")
        self.opcion("practice:0")
        self.assertTrue(self.juego.world.level.test_mode)
        self.assertEqual(self.juego.world.player.techniques, set())

    def test_el_tutorial_sigue_normal(self):
        self.opcion("level:0")
        self.assertFalse(self.juego.world.level.test_mode)

    def test_se_dibujan_las_escenas_y_los_menus_nuevos(self):
        j = self.juego
        j.draw()
        self.opcion("practice")
        j.draw()
        self.orden("back")
        self.opcion("story")
        for escena in (*story.CHAPTERS, story.ENDING):
            j.flow.scene = escena
            for pagina in range(len(escena.pages)):
                j.flow.page, j.flow.page_time = pagina, 1.0
                j.step(1 / 60, set())
                j.draw()

    def test_el_texto_de_cada_pagina_cabe_en_el_panel(self):
        fuente = self.juego.fonts.item
        _, _, ancho, alto = ui.STORY_PANEL
        for escena in (*story.CHAPTERS, story.ENDING):
            for pagina in escena.pages:
                lineas = ui.wrap(pagina, fuente, ancho - 70)
                self.assertLessEqual(len(lineas), 3, pagina)
                self.assertEqual(" ".join(lineas), pagina)
                self.assertLess(56 + len(lineas) * ui.STORY_LINE, alto - 10)

    def test_el_faro_tiene_brasero(self):
        vista = StoryView()
        parallax, _, camara = vista._load("faro")
        punto = vista.lamp_position(parallax, camara)
        if punto:                                               # sin la imagen no hay faro que encender
            self.assertLess(abs(punto[0] - S.WIDTH / 2), 40)
            self.assertLess(punto[1], ui.STORY_PANEL[1] - 80)

    def test_los_controles_se_ven_al_empezar_y_en_pausa(self):
        j = self.juego
        self.opcion("practice")
        self.opcion("practice:0")
        with mock.patch("interfaz.hud.draw_help") as ayuda:
            j.draw()
            self.assertEqual(ayuda.call_count, 1)
            j.world.level_time = S.HELP_TIME + 1
            j.draw()
            self.assertEqual(ayuda.call_count, 1)
        j.pause()
        with mock.patch.object(game, "draw_help") as ayuda:
            j.draw()
            self.assertEqual(ayuda.call_count, 1)


if __name__ == "__main__":
    unittest.main()
