"""Importa la hoja del jefe generada con Gemini (assets/fuentes/gemini/jefe_samurai.png): una imagen por pose en
assets/images/jefe/.

La hoja trae 7 poses sobre magenta (4 arriba y 3 abajo), mirando a la derecha, con una línea fina de suelo bajo cada
fila. Pasos:
  1. Quita el magenta (misma función que los fondos).
  2. Borra la línea de suelo donde no hay nada dibujado justo encima (así no se cortan los pies).
  3. Separa las poses por componentes conexas (manchas de píxeles unidos); las salpicaduras sueltas se suman a la
     pose más cercana.
  4. Escala todas con el mismo factor y las pega en un lienzo común: el centro del torso queda al centro y los pies
     en la fila FILA_PIES, así el juego las intercambia sin que el jefe se mueva.

Uso (requiere Pillow):  python tools/gemini/importar_jefe.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))             # carpeta tools/
from gemini.importar_fondos import quitar_magenta

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "assets" / "fuentes" / "gemini" / "jefe_samurai.png"
SALIDA = RAIZ / "assets" / "images" / "jefe"
ESCALA = 0.40                  # la pose en guardia queda de unos 135 px de alto (el Ronin mide 58)
LIENZO = (272, 176)            # ancho y alto de cada imagen
FILA_PIES = 166                # fila del lienzo donde apoyan los pies
LINEAS = ((373, 379), (725, 731))      # filas que ocupa la línea de suelo de cada fila de poses
SOLIDO = 40                    # alfa desde el que un píxel cuenta como dibujo

# En el orden de la hoja (por filas, de izquierda a derecha): nombre y (x del centro del torso, y del suelo)
POSES = (("guardia", 200, 382), ("preparar", 515, 382), ("embestida", 855, 382), ("tajo", 1160, 382),
         ("onda", 215, 737), ("apoyo", 700, 739), ("caido", 1105, 741))


def borrar_lineas(im, lineas=LINEAS):
    alfa = im.getchannel("A").load()
    pix = im.load()
    for arriba, abajo in lineas:
        for x in range(im.width):
            if alfa[x, arriba - 1] <= SOLIDO or alfa[x, arriba - 3] <= SOLIDO:
                for y in range(arriba, abajo):
                    pix[x, y] = (0, 0, 0, 0)


def componentes(im):
    """Lista de manchas [(píxeles, caja)] de la imagen (conexión en 8 direcciones)."""
    ancho, alto = im.size
    datos = im.getchannel("A").tobytes()
    visto = bytearray(ancho * alto)
    salida = []
    for inicio in range(ancho * alto):
        if visto[inicio] or datos[inicio] <= SOLIDO:
            continue
        visto[inicio] = 1
        pila, pixeles = [inicio], []
        while pila:
            i = pila.pop()
            pixeles.append(i)
            y, x = divmod(i, ancho)
            for ny in range(max(0, y - 1), min(alto, y + 2)):
                for nx in range(max(0, x - 1), min(ancho, x + 2)):
                    j = ny * ancho + nx
                    if not visto[j] and datos[j] > SOLIDO:
                        visto[j] = 1
                        pila.append(j)
        xs = [i % ancho for i in pixeles]
        salida.append((pixeles, (min(xs), min(pixeles) // ancho, max(xs) + 1, max(pixeles) // ancho + 1)))
    return salida


def distancia(a, b):
    """Distancia entre dos cajas (x0, y0, x1, y1); 0 si se tocan."""
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    return (dx * dx + dy * dy) ** 0.5


def separar(im, orden=POSES):
    """Devuelve {nombre: imagen del tamaño de la hoja con solo esa pose}; `orden` es la lista de poses de la hoja
    (dos filas, de izquierda a derecha), con el nombre como primer dato."""
    manchas = sorted(componentes(im), key=lambda m: len(m[0]), reverse=True)
    grandes = sorted(manchas[:len(orden)], key=lambda m: ((m[1][1] + m[1][3]) // 2 > im.height // 2, m[1][0]))
    if len(grandes) != len(orden) or len(grandes[-1][0]) < 2000 or min(len(m[0]) for m in grandes) < 2000:
        raise SystemExit(f"No se encontraron las {len(orden)} poses separadas: revisar la hoja")
    grupos = [list(m[0]) for m in grandes]
    for pixeles, caja in manchas[len(orden):]:
        k = min(range(len(grandes)), key=lambda i: distancia(caja, grandes[i][1]))
        if len(pixeles) >= 6 and distancia(caja, grandes[k][1]) <= 40:
            grupos[k].extend(pixeles)
    salida = {}
    for (nombre, *_), pixeles in zip(orden, grupos):
        mascara = bytearray(im.width * im.height)
        for i in pixeles:
            mascara[i] = 255
        # la máscara se ensancha 1 px para conservar el borde suave (alfa <= SOLIDO)
        m = Image.frombytes("L", im.size, bytes(mascara)).filter(ImageFilter.MaxFilter(3))
        pose = im.copy()
        pose.putalpha(ImageChops.darker(im.getchannel("A"), m))
        salida[nombre] = pose
    return salida


def encuadrar(pose, centro_x, suelo_y, escala=ESCALA, lienzo_tam=LIENZO, fila_pies=FILA_PIES):
    """Escala la pose y la deja en el lienzo común con (centro_x, suelo_y) en (ancho/2, fila_pies)."""
    caja = pose.getchannel("A").getbbox()
    recorte = pose.crop(caja)
    chico = recorte.resize((max(1, round(recorte.width * escala)), max(1, round(recorte.height * escala))), Image.LANCZOS)
    x = round(lienzo_tam[0] / 2 - (centro_x - caja[0]) * escala)
    y = round(fila_pies - (suelo_y - caja[1]) * escala)
    if x < 0 or y < 0 or x + chico.width > lienzo_tam[0] or y + chico.height > lienzo_tam[1]:
        raise SystemExit(f"La pose no cabe en el lienzo: {(x, y, x + chico.width, y + chico.height)} en {lienzo_tam}")
    lienzo = Image.new("RGBA", lienzo_tam)
    lienzo.paste(chico, (x, y))
    return lienzo


def importar():
    """{nombre: imagen lista para el juego} a partir de la hoja."""
    hoja = quitar_magenta(Image.open(FUENTE))
    borrar_lineas(hoja)
    poses = separar(hoja)
    return {nombre: encuadrar(poses[nombre], x, y) for nombre, x, y in POSES}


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
