"""Pruebas del volumen (configuración y menú), de la música de fondo y de los instrumentos sintetizados."""
import contextlib
import io
import json
import os
import random
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tools"))

import pygame

from juego import config
from juego import game
from juego import sound
from interfaz import menu
from nucleo import settings as S
from sonido import generar_musica
from sonido import instrumentos as I

VOLUMENES = ("volumen_musica", "volumen_efectos")


def tearDownModule():
    pygame.quit()


def leer(texto):
    with tempfile.TemporaryDirectory() as carpeta, contextlib.redirect_stdout(io.StringIO()):
        ruta = Path(carpeta) / "config.json"
        ruta.write_text(texto, encoding="utf-8")
        return config.load_config(ruta)


class TestVolumen(unittest.TestCase):
    def test_el_menu_tiene_los_dos_volumenes_y_caben_en_pantalla(self):
        flow = menu.Flow([("Nivel 1", "nivel1.txt")])
        flow.state = menu.SETTINGS
        opciones = [o for o, _ in flow.options]
        for clave in VOLUMENES:
            self.assertIn(f"set:{clave}", opciones)
        self.assertEqual(opciones[-1], "return")
        x, y, w, h = flow.rects[-1]
        self.assertLess(y + h + 20, S.HEIGHT - 30)                    # el panel no tapa la línea de ayuda
        self.assertGreater(flow.rects[0][1] - 90, 0)

    def test_sube_y_baja_de_diez_en_diez_sin_salir_de_0_a_100(self):
        cfg = dict(config.DEFAULTS, volumen_musica=50)
        self.assertEqual(config.change_setting(cfg, "volumen_musica", 1)["volumen_musica"], 60)
        self.assertEqual(config.change_setting(cfg, "volumen_musica", -1)["volumen_musica"], 40)
        for inicio, paso, fin in ((100, 1, 100), (0, -1, 0), (35, 1, 40), (35, -1, 30), (5, -1, 0), (95, 1, 100)):
            cfg["volumen_efectos"] = inicio
            self.assertEqual(config.change_setting(cfg, "volumen_efectos", paso)["volumen_efectos"], fin, (inicio, paso))
        self.assertEqual(config.setting_label({"volumen_musica": 10}, "volumen_musica"), "10 %")

    def test_valores_escritos_a_mano_en_config_json(self):
        cfg = leer(json.dumps({"volumen_musica": 250, "volumen_efectos": -3}))
        self.assertEqual((cfg["volumen_musica"], cfg["volumen_efectos"]), (100, 0))
        cfg = leer(json.dumps({"volumen_musica": "alto", "volumen_efectos": True}))
        for clave in VOLUMENES:
            self.assertEqual(cfg[clave], config.DEFAULTS[clave])
        self.assertEqual(leer(json.dumps({"volumen_musica": 33.6}))["volumen_musica"], 34)

    def test_un_config_json_antiguo_con_sonido_se_lee_igual(self):
        cfg = leer(json.dumps({"sonido": False, "ayuda": False}))
        self.assertFalse(cfg["ayuda"])
        self.assertNotIn("sonido", cfg)


class TestBancoDeSonidos(unittest.TestCase):
    def banco(self, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return sound.SoundBank(**kw)

    def test_el_volumen_de_efectos_multiplica_el_de_cada_sonido(self):
        banco = self.banco(effects=50)
        with mock.patch.dict(banco.sounds, {"salto": mock.Mock(), "golpe": mock.Mock()}, clear=True):
            banco.set_effects_volume(20)
            self.assertAlmostEqual(banco.sounds["salto"].set_volume.call_args[0][0], S.SOUND_VOLUMES["salto"] * 0.2)
            self.assertAlmostEqual(banco.sounds["golpe"].set_volume.call_args[0][0], S.SOUND_VOLUME * 0.2)
            banco.play("golpe")
            self.assertEqual(banco.sounds["golpe"].play.call_count, 1)
            banco.set_effects_volume(0)
            banco.play("golpe")
            self.assertEqual(banco.sounds["golpe"].play.call_count, 1)       # en 0 % no suena

    def test_la_musica_solo_se_recarga_al_cambiar_de_pista(self):
        banco = self.banco(music=40)
        banco.ready = True
        with mock.patch.object(pygame.mixer, "music") as musica:
            banco.music("menu")
            banco.music("menu")
            self.assertEqual(musica.load.call_count, 1)
            self.assertEqual(musica.play.call_args[0][0], -1)                # en bucle
            self.assertAlmostEqual(musica.set_volume.call_args[0][0], S.MUSIC_GAIN * 0.4)
            banco.set_music_volume(100)
            self.assertAlmostEqual(musica.set_volume.call_args[0][0], S.MUSIC_GAIN)
            banco.music(None)
            musica.stop.assert_called_once()
            banco.music("jefe")
            self.assertEqual(musica.load.call_count, 2)

    def test_sin_audio_o_sin_el_archivo_sigue_en_silencio(self):
        banco = self.banco()
        banco.ready = False
        banco.music("menu")
        self.assertEqual(banco.track, "menu")
        banco.ready = True
        with mock.patch.object(pygame.mixer, "music") as musica, contextlib.redirect_stdout(io.StringIO()) as salida:
            musica.load.side_effect = FileNotFoundError("no está")
            banco.music("aldea")
        self.assertIn("sin música", salida.getvalue())


class TestPistas(unittest.TestCase):
    def test_que_pista_corresponde(self):
        casos = ((menu.MENU, None, False, False, "menu"), (menu.SETTINGS, None, False, False, "menu"),
                 (menu.PLAYING, "aldea", False, True, "aldea"), (menu.PAUSED, "nieve", False, True, "nieve"),
                 (menu.PLAYING, "nieve", True, True, "jefe"), (menu.PLAYING, None, False, True, "aldea"),
                 (menu.VICTORY, "aldea", True, True, None), (menu.DEFEAT, "nieve", False, True, None))
        for pantalla, tema, jefe, en_nivel, pista in casos:
            self.assertEqual(sound.music_track(pantalla, tema, jefe, en_nivel), pista, (pantalla, tema, jefe))

    def test_el_juego_cambia_de_pista(self):
        ajustes = dict(config.DEFAULTS, pantalla_completa=False, volumen_musica=0, volumen_efectos=0)
        with mock.patch.object(game, "load_config", return_value=ajustes), contextlib.redirect_stdout(io.StringIO()):
            juego = game.Game()
            juego.step(0.016, set())
            self.assertEqual(juego.sounds.track, "menu")
            juego.load_level(S.LEVELS_DIR / "nivel2.txt")
            juego.flow.state = menu.PLAYING
            juego.step(0.016, set())
            self.assertEqual(juego.sounds.track, "nieve")
            juego.world.start_boss()
            juego.step(0.016, set())
            self.assertEqual(juego.sounds.track, "jefe")
            juego.flow.player_died()
            juego.step(0.016, set())
            self.assertIsNone(juego.sounds.track)

    def test_cada_pista_existe_y_es_un_wav_del_juego(self):
        pedidas = {"menu", "jefe", "aldea"} | set(S.MUSIC_BY_THEME.values())
        self.assertEqual(pedidas, set(generar_musica.TRACKS))
        for nombre in pedidas:
            with wave.open(str(S.MUSIC_DIR / f"{nombre}.wav")) as f:
                self.assertEqual((f.getnchannels(), f.getsampwidth(), f.getframerate()), (1, 2, S.SOUND_RATE))
                self.assertGreater(f.getnframes(), 20 * S.SOUND_RATE, nombre)

    def test_el_bucle_no_tiene_salto_al_repetirse(self):
        for nombre in generar_musica.TRACKS:
            with wave.open(str(S.MUSIC_DIR / f"{nombre}.wav")) as f:
                datos = memoryview(f.readframes(f.getnframes())).cast("h")
            saltos = sorted(abs(datos[i + 1] - datos[i]) for i in range(0, len(datos) - 1, 7))
            self.assertLessEqual(abs(datos[0] - datos[-1]), saltos[int(len(saltos) * 0.999)], nombre)

    def test_la_musica_se_genera_siempre_igual(self):
        with tempfile.TemporaryDirectory() as carpeta, contextlib.redirect_stdout(io.StringIO()):
            generar_musica.main(carpeta, ["nieve"])
            with wave.open(str(Path(carpeta) / "nieve.wav")) as a, wave.open(str(S.MUSIC_DIR / "nieve.wav")) as b:
                da = memoryview(a.readframes(a.getnframes())).cast("h")
                db = memoryview(b.readframes(b.getnframes())).cast("h")
        self.assertEqual(len(da), len(db))
        self.assertLessEqual(max(abs(x - y) for x, y in zip(da, db)), 2)


class TestInstrumentos(unittest.TestCase):
    def periodo(self, muestras, esperado):
        """Retardo (con decimales) en que la señal más se parece a sí misma, cerca de `esperado`."""
        tramo = muestras[1000:5000]

        def parecido(d):
            return sum(tramo[i] * tramo[i + d] for i in range(len(tramo) - d)) / (len(tramo) - d)

        d = max(range(int(esperado * 0.8), int(esperado * 1.2) + 1), key=parecido)
        a, b, c = parecido(d - 1), parecido(d), parecido(d + 1)
        return d + 0.5 * (a - c) / (a - 2 * b + c)

    def test_notas_en_temperamento_igual(self):
        self.assertAlmostEqual(I.hz("A4"), 440.0)
        self.assertAlmostEqual(I.hz("A5"), 880.0)
        self.assertAlmostEqual(I.hz("D4"), 293.66, places=1)
        self.assertAlmostEqual(I.hz("Eb4"), I.hz("D4") * 2 ** (1 / 12))

    def test_la_cuerda_suena_afinada(self):
        for nota in ("D3", "A4", "D5"):
            f = I.hz(nota)
            muestras = I.koto(f, 0.5, random.Random(1))
            self.assertAlmostEqual(S.SOUND_RATE / self.periodo(muestras, S.SOUND_RATE / f), f, delta=f * 0.006, msg=nota)

    def test_la_cuerda_se_apaga(self):
        muestras = I.shamisen(I.hz("D3"), 1.0, random.Random(2))
        energia = lambda tramo: sum(v * v for v in tramo)
        self.assertLess(energia(muestras[-4000:]), 0.05 * energia(muestras[:4000]))


if __name__ == "__main__":
    unittest.main()
