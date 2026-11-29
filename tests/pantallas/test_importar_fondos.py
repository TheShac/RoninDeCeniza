"""Pruebas de las funciones de tools/gemini/importar_fondos.py (quitar magenta, recortar, espejo) con imágenes sintéticas."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

try:
    from PIL import Image
    from gemini import importar_fondos as imp
except ImportError:                       # sin Pillow no hay nada que probar
    Image = None


@unittest.skipIf(Image is None, "Pillow no está instalado")
class TestImportarFondos(unittest.TestCase):
    def imagen(self):
        im = Image.new("RGB", (40, 30), (255, 0, 255))                    # fondo magenta
        for x in range(10, 30):
            for y in range(15, 30):
                im.putpixel((x, y), (120, 100, 90))                        # "montaña" gris pardo
        im.putpixel((5, 5), (110, 40, 100))                                # un píxel de humo morado
        return im

    def test_el_magenta_pasa_a_transparente_y_el_contenido_queda_opaco(self):
        out = imp.quitar_magenta(self.imagen())
        self.assertEqual(out.getpixel((0, 0))[3], 0)
        self.assertEqual(out.getpixel((20, 25)), (120, 100, 90, 255))

    def test_el_humo_morado_no_desaparece_del_todo(self):
        a = imp.quitar_magenta(self.imagen()).getpixel((5, 5))[3]
        self.assertGreater(a, 100)

    def test_el_borde_no_conserva_reflejo_magenta(self):
        im = Image.new("RGB", (4, 1), (255, 0, 255))
        im.putpixel((1, 0), (200, 60, 190))                                # mezcla borde: casi magenta
        r, g, b, a = imp.quitar_magenta(im).getpixel((1, 0))
        self.assertLess(min(r, b) - g, 60)

    def test_recortar_arriba_deja_la_base(self):
        out = imp.recortar_arriba(imp.quitar_magenta(self.imagen()))
        self.assertLess(out.height, 30)
        self.assertEqual(out.getpixel((20, out.height - 1))[3], 255)

    def test_espejo_enlaza_exactamente(self):
        im = imp.quitar_magenta(self.imagen())
        e = imp.espejo(im)
        self.assertEqual(e.width, im.width * 2)
        for y in range(e.height):
            self.assertEqual(e.getpixel((0, y)), e.getpixel((e.width - 1, y)))
            self.assertEqual(e.getpixel((im.width - 1, y)), e.getpixel((im.width, y)))

    def test_bruma_solo_cambia_el_color_no_la_transparencia(self):
        im = imp.quitar_magenta(self.imagen())
        out = imp.bruma(im, 0.5)
        self.assertEqual(out.getchannel("A").tobytes(), im.getchannel("A").tobytes())
        self.assertNotEqual(out.getpixel((20, 25))[:3], (120, 100, 90))
        self.assertEqual(imp.bruma(im, 0.0).tobytes(), im.tobytes())


if __name__ == "__main__":
    unittest.main()
