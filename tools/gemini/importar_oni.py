"""Importa al Oni generado con Gemini: una imagen por pose, más el garrote y la roca, en assets/images/oni/.

Fuentes (en assets/fuentes/gemini/):
  oni_poses.png   8 poses sobre magenta (dos filas de 4), mirando a la derecha, con los puños vacíos, una línea de
                  suelo bajo cada fila y un rótulo bajo la línea.
  oni_armas.png   el garrote (vertical, mango abajo) a la izquierda y la roca a la derecha, sobre magenta.

El garrote va aparte porque el juego lo gira alrededor del puño (movimiento rotacional visible).
Pasos: quitar el magenta, borrar rótulos y líneas de suelo, separar las poses por componentes conexas y pegarlas en
un lienzo común (centro del cuerpo al centro, pies en la fila FILA_PIES). Usa las funciones de importar_jefe.py.

Uso (requiere Pillow):  python tools/gemini/importar_oni.py
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))             # carpeta tools/
from gemini.importar_fondos import quitar_magenta
from gemini.importar_jefe import SOLIDO, borrar_lineas, encuadrar, separar

RAIZ = Path(__file__).resolve().parents[2]
FUENTES = RAIZ / "assets" / "fuentes" / "gemini"
SALIDA = RAIZ / "assets" / "images" / "oni"
ESCALA = 0.60                  # en guardia queda de unos 152 px de alto (hitbox 128; el Ronin mide 58)
LIENZO = (320, 224)            # settings.ONI_FRAME
FILA_PIES = 214                # settings.ONI_FEET_Y
LINEAS = ((340, 347), (700, 708))          # filas que ocupa la línea de suelo de cada fila de poses
ROTULOS = ((347, 400), (708, 768))         # franjas con los nombres de las poses: se borran enteras

# En el orden de la hoja (por filas, de izquierda a derecha): nombre y (x del centro del cuerpo, y del suelo)
POSES = (("guardia", 180, 343), ("alzar", 515, 343), ("golpe", 835, 343), ("salto", 1180, 284),
         ("roca", 186, 704), ("lanzar", 505, 704), ("aturdido", 835, 704), ("caido", 1175, 704))

# Garrote y roca
MITAD = 400                    # columna que separa el garrote de la roca
SOMBRA = 860                   # desde esta fila hay un trazo de suelo bajo cada objeto
ANILLO = (224, 296)            # columnas del anillo del mango (lo único del garrote que baja hasta el suelo)
ALTO_GARROTE = 114             # settings.ONI_CLUB + settings.ONI_CLUB_GRIP
ANCHO_ROCA = 44                # algo más que el doble de settings.ROCK_RADIUS


def importar_poses():
    hoja = quitar_magenta(Image.open(FUENTES / "oni_poses.png"))
    for arriba, abajo in ROTULOS:
        hoja.paste((0, 0, 0, 0), (0, arriba, hoja.width, min(abajo, hoja.height)))
    borrar_lineas(hoja, LINEAS)
    poses = separar(hoja, POSES)
    return {nombre: encuadrar(poses[nombre], x, y, ESCALA, LIENZO, FILA_PIES) for nombre, x, y in POSES}


def recortar(im, ancho=None, alto=None):
    """Recorta al contorno y escala al ancho o al alto pedido."""
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > SOLIDO else 0).getbbox())
    k = ancho / im.width if ancho else alto / im.height
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def importar_armas():
    hoja = quitar_magenta(Image.open(FUENTES / "oni_armas.png"))
    pix = hoja.load()
    for y in range(SOMBRA, hoja.height):
        for x in range(hoja.width):
            if x < MITAD:
                suelo = not ANILLO[0] <= x < ANILLO[1]
            else:                                          # bajo la roca solo queda lo que tiene roca encima
                suelo = pix[x, SOMBRA - 8][3] <= SOLIDO
            if suelo:
                pix[x, y] = (0, 0, 0, 0)
    return {"garrote": recortar(hoja.crop((0, 0, MITAD, hoja.height)), alto=ALTO_GARROTE),
            "piedra": recortar(hoja.crop((MITAD, 0, hoja.width, hoja.height)), ancho=ANCHO_ROCA)}


def importar():
    """{nombre: imagen lista para el juego} a partir de las dos hojas."""
    return {**importar_poses(), **importar_armas()}


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, imagen in importar().items():
        destino = SALIDA / f"{nombre}.png"
        if destino.exists() and Image.open(destino).convert("RGBA").tobytes() == imagen.tobytes():
            continue
        imagen.save(destino)
        print("guardada", destino.relative_to(RAIZ))


if __name__ == "__main__":
    main()
