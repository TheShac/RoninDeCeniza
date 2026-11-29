"""Pruebas de la apariencia del nivel 2: fondo de nieve, faro de la cumbre, piezas del tema e importador."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tools"))

from nucleo import settings as S
from graficos import tiles
from mundo.level import Level
from graficos.parallax import FONDOS, FONDOS_DIR, ZONAS

try:
    from PIL import Image
    from gemini import importar_fondos as imp
except ImportError:                       # sin Pillow no se pueden revisar las imágenes
    Image = None


def nivel2():
    with contextlib.redirect_stdout(io.StringIO()):
        return Level(S.LEVELS_DIR / "nivel2.txt")


class TestCumbre(unittest.TestCase):
    def test_el_faro_ya_se_ve_completo_al_llegar_al_torii(self):
        nivel = nivel2()
        nombre, inicio, rampa = nivel.zone
        self.assertEqual(nombre, "cumbre")
        self.assertIn(nombre, ZONAS)
        self.assertLessEqual(inicio + rampa, nivel.goal[0] - S.TORII_SIZE[0])      # centro de la vista

    def test_ningun_pino_tapa_el_faro_al_final_del_nivel(self):
        if Image is None:
            self.skipTest("Pillow no está instalado")
        nivel = nivel2()
        ancla = nivel.arena + S.WIDTH / 2                      # igual que Game: el faro queda al fondo de la arena
        capas = {a: (k, ancla_en) for a, k, _, _, _, ancla_en in ZONAS["cumbre"]}
        with Image.open(FONDOS_DIR / "cumbre_faro.png") as faro, Image.open(FONDOS_DIR / "nieve_pinos.png") as img:
            pinos = img.convert("RGBA").getchannel("A").point(lambda v: 255 if v > 64 else 0)
            ancho_faro = faro.width
        ocupadas = [pinos.crop((x, 0, x + 1, pinos.height)).getbbox() is not None for x in range(pinos.width)]
        for centro in range(int(nivel.goal[0]), int(ancla) + 1, 16):                  # desde el torii hasta la arena
            def izquierda(nombre, ancho):
                k, pivote = capas[nombre]
                return S.WIDTH / 2 - pivote * ancho + (ancla - centro) * k
            x_faro, x_pinos = izquierda("faro", ancho_faro), izquierda("pinos", pinos.width)
            tapadas = sum(ocupadas[int(x - x_pinos) % pinos.width]
                          for x in range(max(0, int(x_faro)), int(x_faro) + ancho_faro))
            self.assertLess(tapadas, ancho_faro * 0.1, centro)


@unittest.skipIf(Image is None, "Pillow no está instalado")
class TestImagenesDeNieve(unittest.TestCase):
    def capa(self, nombre):
        return Image.open(FONDOS_DIR / nombre).convert("RGBA")

    def test_existen_el_fondo_y_el_faro(self):
        for archivo, *_ in FONDOS["nieve"]:
            self.assertTrue((FONDOS_DIR / f"nieve_{archivo}.png").exists(), archivo)
        self.assertTrue((FONDOS_DIR / "cumbre_faro.png").exists())
        self.assertEqual(self.capa("nieve_cielo.png").size, (S.WIDTH, S.HEIGHT))

    def test_el_importador_y_el_juego_usan_los_mismos_nombres(self):
        salidas = {salida for _, salida, *_ in imp.NIEVE.values()}
        usadas = {f"nieve_{a}.png" for a, *_ in FONDOS["nieve"]} | \
            {f"cumbre_{a}.png" for a, _, _, _, reemplaza, _ in ZONAS["cumbre"] if a != reemplaza}
        self.assertEqual(salidas, usadas)
        for nombre, (_, _, _, _, repetible) in imp.NIEVE.items():
            if nombre != "faro":
                self.assertEqual(repetible, dict((a, b) for a, _, _, b in FONDOS["nieve"])[nombre], nombre)

    def test_las_capas_en_bucle_enlazan_y_dejan_ver_el_cielo(self):
        for archivo, _, base, bucle in FONDOS["nieve"]:
            self.assertLessEqual(base, S.HEIGHT, archivo)
            if not bucle:
                continue
            img = self.capa(f"nieve_{archivo}.png")
            w, h = img.size
            dif = sum(abs(a - b) for y in range(h) for a, b in zip(img.getpixel((0, y)), img.getpixel((w - 1, y))))
            self.assertLess(dif / (h * 4), 3.0, f"{archivo}: borde con salto")
            self.assertEqual(img.getpixel((w // 2, 1))[3], 0, f"{archivo}: arriba debe ser transparente")

    def test_estan_todas_las_piezas_del_tema(self):
        carpeta = S.SPRITES_DIR / "tiles" / "nieve"
        for pieza, variantes in tiles.PIEZAS.items():
            with Image.open(carpeta / f"{pieza}.png") as img:
                self.assertEqual(img.size, (variantes * S.TILE, S.TILE), pieza)
        for pieza in tiles.PIEZAS_MOVILES:
            with Image.open(carpeta / f"{pieza}.png") as img:
                self.assertEqual(img.size, (S.TILE, 16), pieza)


@unittest.skipIf(Image is None, "Pillow no está instalado")
class TestImportarNieve(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        original, imp.FUENTES = imp.FUENTES, Path(carpeta.name)
        self.addCleanup(setattr, imp, "FUENTES", original)

    def test_sin_imagen_se_omite_la_capa(self):
        self.assertEqual([imp.procesar_nieve(n) for n in imp.NIEVE], [None] * len(imp.NIEVE))

    def test_una_capa_queda_con_el_ancho_pedido_y_repetida_en_espejo(self):
        im = Image.new("RGB", (1376, 768), (255, 0, 255))
        im.paste((90, 110, 150), (200, 500, 1000, 768))
        im.save(imp.FUENTES / "nieve_monasterio.png")
        ancho = imp.NIEVE["monasterio"][2]
        out = imp.procesar_nieve("monasterio")
        self.assertEqual(out.width, 2 * ancho)
        self.assertEqual(out.getpixel((10, out.height - 2))[3], 0)                 # al costado queda transparente
        self.assertEqual(out.getpixel((ancho // 2, out.height - 2))[3], 255)

    def test_los_pinos_quedan_a_su_alto_con_aire_entre_grupos_y_sin_la_franja_de_nieve(self):
        im = Image.new("RGB", (1376, 768), (255, 0, 255))
        im.paste((90, 110, 150), (660, 100, 720, 740))                              # un tronco
        im.paste((170, 190, 205), (0, 740, 1376, 768))                              # franja de nieve de lado a lado
        im.save(imp.FUENTES / "nieve_pinos.png")
        out = imp.procesar_nieve("pinos")
        self.assertEqual(out.height, imp.ALTO_PINOS)
        medio = out.width // 2
        for x in (0, imp.AIRE_ENTRE_PINOS - 2, medio - 1, medio, out.width - 1):    # los bordes quedan libres
            self.assertIsNone(out.crop((x, 0, x + 1, out.height)).getchannel("A").point(
                lambda v: 255 if v > 16 else 0).getbbox(), x)
        base = out.crop((0, out.height - 2, medio, out.height - 1)).getchannel("A")
        self.assertLess(sum(v > 128 for v in base.tobytes()), medio // 4)           # solo el tronco toca el suelo

    def test_el_halo_sobre_el_magenta_queda_claro_y_frio(self):
        nieve, magenta = (200, 215, 222), (248, 6, 240)
        im = Image.new("RGB", (3, 1), magenta)
        im.putpixel((1, 0), tuple((a + b) // 2 for a, b in zip(nieve, magenta)))     # borde: mitad y mitad
        im.putpixel((2, 0), nieve)
        out = imp.quitar_magenta_frio(im)
        self.assertEqual(out.getpixel((0, 0))[3], 0)
        r, g, b, a = out.getpixel((1, 0))
        self.assertTrue(90 < a < 180, a)
        self.assertGreater(g, 190)
        self.assertTrue(r < g < b, (r, g, b))
        self.assertEqual(out.getpixel((2, 0)), nieve + (255,))

    def test_se_quita_la_franja_oscura_bajo_el_suelo(self):
        im = Image.new("RGB", (100, 60), (248, 6, 240))
        im.paste((190, 200, 210), (0, 30, 100, 50))                                 # muro
        im.paste((28, 25, 26), (0, 50, 100, 60))                                    # franja negra
        out = imp.recortar_banda_oscura(im)
        self.assertEqual(out.size, (100, 47))
        self.assertEqual(out.getpixel((50, 46)), (190, 200, 210))
        sin_franja = im.crop((0, 0, 100, 50))
        self.assertEqual(imp.recortar_banda_oscura(sin_franja).size, (100, 50))

    def test_el_cielo_cubre_la_pantalla(self):
        Image.new("RGB", (1376, 768), (90, 110, 150)).save(imp.FUENTES / "nieve_cielo.png")
        self.assertEqual(imp.procesar_nieve("cielo").size, (S.WIDTH, S.HEIGHT))

    def test_el_faro_se_recorta_a_su_contorno(self):
        im = Image.new("RGB", (1376, 768), (255, 0, 255))
        im.paste((90, 90, 120), (488, 268, 888, 768))
        im.save(imp.FUENTES / "nieve_faro.png")
        ancho, alto = imp.procesar_nieve("faro").size
        self.assertEqual((ancho, alto), (round(400 * imp.ALTO_FARO / 500), imp.ALTO_FARO))


if __name__ == "__main__":
    unittest.main()
