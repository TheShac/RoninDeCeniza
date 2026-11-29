"""Pruebas de la zona del templo: parámetro del nivel, cambio gradual del fondo, anclaje e imágenes importadas."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from nucleo import settings as S
from mundo.level import Level
from graficos.parallax import FONDOS_DIR, ZONAS, Layer, Parallax, smoothstep, zone_alpha


class Imagen:
    def __init__(self, w):
        self.w, self.alpha = w, 255

    def get_width(self):
        return self.w

    def set_alpha(self, a):
        self.alpha = a


class Superficie:
    def __init__(self, w=960):
        self.w, self.blits = w, []

    def get_width(self):
        return self.w

    def blit(self, img, pos):
        self.blits.append((img, pos))

    def fill(self, color):
        pass


def nivel_de(texto):
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "n.txt"
        ruta.write_text(texto, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            return Level(ruta)


class TestNivel(unittest.TestCase):
    def test_parametro_zona(self):
        self.assertEqual(nivel_de(";zona=templo,10,4\n#..#\n####\n").zone, ("templo", 10 * S.TILE, 4 * S.TILE))
        self.assertEqual(nivel_de(";zona=templo,10\n#..#\n####\n").zone[2], S.ZONE_RAMP * S.TILE)

    def test_sin_zona_o_mal_escrita(self):
        for texto in ("#..#\n####\n", ";zona=templo\n#..#\n####\n", ";zona=templo,diez\n#..#\n####\n"):
            self.assertIsNone(nivel_de(texto).zone, texto)

    def test_en_el_nivel_1_el_templo_esta_completo_antes_de_llegar_al_torii(self):
        with contextlib.redirect_stdout(io.StringIO()):
            nivel = Level(S.LEVELS_DIR / "nivel1.txt")
        nombre, inicio, rampa = nivel.zone
        self.assertEqual(nombre, "templo")
        self.assertLessEqual(inicio + rampa, nivel.goal[0] - S.TORII_SIZE[0])      # centro de la vista


class TestCambio(unittest.TestCase):
    def test_avance_suave_de_cero_a_uno(self):
        self.assertEqual([smoothstep(v) for v in (-1, 0, 0.5, 1, 2)], [0.0, 0.0, 0.5, 1.0, 1.0])

    def test_nunca_se_transparentan_las_dos_capas_a_la_vez(self):
        for i in range(101):
            t = i / 100
            self.assertEqual(max(zone_alpha("in", t), zone_alpha("out", t)), 255, t)
        self.assertEqual((zone_alpha("in", 0), zone_alpha("out", 0)), (0, 255))
        self.assertEqual((zone_alpha("in", 1), zone_alpha("out", 1)), (255, 0))

    def test_antes_de_la_zona_solo_la_capa_antigua_y_despues_solo_la_nueva(self):
        vieja, nueva = Imagen(2000), Imagen(2000)
        p = Parallax([Layer(vieja, 0.5, fade="out"), Layer(nueva, 0.5, fade="in")])
        p.zone_start, p.zone_ramp = 3000, 400
        for camara, esperadas in ((0, {vieja}), (2720, {vieja, nueva}), (6000, {nueva}), (0, {vieja})):
            s = Superficie()
            p.draw(s, camara, 0)
            self.assertEqual({img for img, _ in s.blits}, esperadas, camara)
        self.assertEqual(vieja.alpha, 255)                       # al volver atrás se recupera

    def test_la_capa_anclada_queda_centrada_sobre_su_punto(self):
        capa = Layer(Imagen(600), 0.72, loop=False, anchor=7504)
        self.assertAlmostEqual(capa.offset_x(7504 - 480, 960) + 300, 480)
        self.assertAlmostEqual(capa.offset_x(7504 - 480 + 100, 960) - capa.offset_x(7504 - 480, 960), -72)

    def test_zona_desconocida_no_cambia_nada(self):
        p = Parallax([Layer(Imagen(960), 0.5, name="aldea")])
        p.add_zone("no_existe", 0, 100, 0)
        self.assertEqual([(c.name, c.fade) for c in p.layers], [("aldea", None)])


class TestImagenes(unittest.TestCase):
    def setUp(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow no está instalado")
        self.Image = Image

    def abrir(self, ruta):
        return self.Image.open(ruta).convert("RGBA")

    def test_capas_del_templo_sin_magenta_y_con_cielo_transparente(self):
        for file, _, bottom, loop, _, _ in ZONAS["templo"]:
            img = self.abrir(FONDOS_DIR / f"templo_{file}.png")
            self.assertEqual(img.getpixel((img.width // 2 if file != "salon" else 2, 2))[3], 0, file)
            datos = img.tobytes()
            malos = sum(1 for r, g, b, a in zip(datos[0::4], datos[1::4], datos[2::4], datos[3::4])
                        if a > 200 and min(r, b) - g > 60)
            self.assertLess(malos / (img.width * img.height), 0.001, file)
            self.assertTrue(480 <= bottom <= S.HEIGHT, file)
            if loop:
                izq = [img.getpixel((0, y)) for y in range(img.height)]
                der = [img.getpixel((img.width - 1, y)) for y in range(img.height)]
                self.assertEqual(izq, der, file)

    def test_el_torii_mide_lo_esperado_y_se_puede_pasar_por_el_medio(self):
        img = self.abrir(S.SPRITES_DIR / "objetos" / "torii.png")
        self.assertEqual(img.size, S.TORII_SIZE)
        cx = img.width // 2
        for y in range(img.height - 70, img.height):              # a la altura del Ronin no hay nada en el centro
            self.assertLess(img.getpixel((cx, y))[3], 40, y)
        base = [x for x in range(img.width) if img.getpixel((x, img.height - 2))[3] > 200]
        self.assertTrue(base and len(base) < img.width * 0.5)     # solo los pilares: sin franja de suelo


if __name__ == "__main__":
    unittest.main()
