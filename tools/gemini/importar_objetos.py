"""Importa los objetos que se recogen, generados con Gemini, en assets/images/objetos/.

Fuente: assets/fuentes/gemini/objetos.png, una fila de cuatro objetos sobre magenta, bien separados y en este orden:
té, estuche de shuriken, pergamino del contragolpe y pergamino del corte descendente.

Pasos: quitar el magenta, aclarar el vapor (sale teñido de rosa), separar los objetos por las columnas vacías que hay
entre ellos y reducirlos todos con la misma escala, de modo que el más alto mida ALTO px.

Uso (requiere Pillow):  python tools/gemini/importar_objetos.py             genera los PNG
                        python tools/gemini/importar_objetos.py --preview   además guarda docs/img/objetos.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))             # carpeta tools/
from escenario.generar_objetos import vista_previa
from gemini.importar_fondos import quitar_magenta
from gemini.importar_jefe import SOLIDO

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "assets" / "fuentes" / "gemini" / "objetos.png"
SALIDA = RAIZ / "assets" / "images" / "objetos"

NOMBRES = ("te", "estuche", "pergamino_contragolpe", "pergamino_descendente")      # de izquierda a derecha
ALTO = 40                       # px en pantalla del objeto más alto (el Ronin mide 58)
HUECO = 10                      # px de columnas vacías que separan un objeto del siguiente
VAPOR = (244, 241, 236)


def aclarar_vapor(original, limpio):
    """Donde el dibujo era un blanco teñido de magenta (mucho verde y, aun así, menos que rojo y azul) se pone blanco."""
    r, g, b = original.convert("RGB").split()
    rosado = ImageChops.subtract(ImageChops.darker(r, b), g).point(lambda v: 255 if v > 20 else 0)
    claro = g.point(lambda v: 255 if v > 160 else 0)
    color = Image.composite(Image.new("RGB", limpio.size, VAPOR), limpio.convert("RGB"),
                            ImageChops.darker(rosado, claro))
    return Image.merge("RGBA", (*color.split(), limpio.getchannel("A")))


def columnas(im):
    """[(desde, hasta)] de los tramos de columnas con dibujo, separados por al menos HUECO columnas vacías."""
    solido = im.getchannel("A").point(lambda v: 255 if v > SOLIDO else 0)
    tramos = []
    for x in range(im.width):
        if solido.crop((x, 0, x + 1, im.height)).getbbox() is None:
            continue
        if tramos and x - tramos[-1][1] <= HUECO:
            tramos[-1][1] = x + 1
        else:
            tramos.append([x, x + 1])
    return tramos


def importar():
    """{nombre: imagen lista para el juego}, cada una recortada a su contorno."""
    original = Image.open(FUENTE)
    hoja = aclarar_vapor(original, quitar_magenta(original))
    tramos = columnas(hoja)
    if len(tramos) != len(NOMBRES):
        raise SystemExit(f"Se esperaban {len(NOMBRES)} objetos separados y se encontraron {len(tramos)}.")
    recortes = []
    for desde, hasta in tramos:
        parte = hoja.crop((desde, 0, hasta, hoja.height))
        recortes.append(parte.crop(parte.getchannel("A").point(lambda v: 255 if v > SOLIDO else 0).getbbox()))
    k = ALTO / max(r.height for r in recortes)
    return {nombre: r.resize((max(1, round(r.width * k)), max(1, round(r.height * k))), Image.LANCZOS)
            for nombre, r in zip(NOMBRES, recortes)}


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    imagenes = importar()
    for nombre, imagen in imagenes.items():
        imagen.save(SALIDA / f"{nombre}.png")
        print(f"guardada {nombre}.png {imagen.size}")
    if "--preview" in sys.argv:
        ruta = RAIZ / "docs" / "img" / "objetos.png"
        titulos = ("Té", "Estuche", "Contragolpe", "Descendente")
        vista_previa([(t, imagenes[n]) for t, n in zip(titulos, NOMBRES)]).convert("RGB").save(ruta)
        print(f"Vista previa: {ruta}")


if __name__ == "__main__":
    main()
