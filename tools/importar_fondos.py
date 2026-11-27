"""Importa las imágenes generadas con Gemini (assets/fuentes/gemini/*.png) y deja listas para el juego las capas
de los fondos (assets/images/fondos/aldea_<capa>.png y templo_<capa>.png) y el torii (assets/images/objetos/).

Qué hace con cada imagen (RGB, con fondo magenta #FF00FF salvo el cielo; las de la aldea llegan en 2752x1536 y
las del templo en 1376x768):
  1. Quita el magenta con borde suave:  "magentez" m = min(R, B) - G  ->  alfa = 1 - clamp((m - LO) / (HI - LO)),
     y elimina el reflejo magenta de los bordes restando m a R y B (despill).
  2. Recorta por arriba lo vacío y deja la base pegada al borde inferior del lienzo.
  3. Escala (factor propio de cada capa) para que el tamaño en pantalla sea coherente con el Ronin (58 px de alto).
  4. Atmósfera: mezcla un poco del color del aire (más cuanto más cerca de la cámara está la capa, porque es la que
     más puede competir con los personajes) para bajar el contraste.
  5. Repetición: pega la imagen y su ESPEJO (ping-pong), así el borde derecho enlaza exactamente con el izquierdo
     y no hace falta que Gemini genere una imagen repetible; el período es el doble del ancho.

En la zona del templo además se recorta la franja de papel que Gemini dejó bajo la muralla y el torii, y se
funden con transparencia los costados de la base de piedra del salón (si no, terminaría en un corte recto).

Uso (requiere Pillow):  python tools/importar_fondos.py [--preview]
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = RAIZ / "assets" / "fuentes" / "gemini"
SALIDA = RAIZ / "assets" / "images" / "fondos"
OBJETOS = RAIZ / "assets" / "images" / "objetos"
W, H = 960, 544
AIRE = (226, 206, 186)               # color de la bruma de atardecer
LO, HI = 70, 170                     # umbrales de la "magentez" para el alfa
SUBIR_CIELO = 80                     # px que se sube el cielo para que el sol asome sobre las montañas
FILA_HORIZONTE = 0.70                # el cielo generado oscurece hacia abajo: desde aquí se extiende el color del horizonte

# nombre de la capa: (archivo fuente, escala, y de la base en pantalla, bruma 0..1, repetible, recorte horizontal)
# El recorte (fracciones del ancho) se usa para que la unión del espejo caiga en un hueco entre árboles.
CAPAS = {
    "cielo":          ("cielo.png",            None,  H - SUBIR_CIELO, 0.00, False, None),
    "montanas_lejos": ("montanas_lejanas.png", 0.461, H,  0.00, True, None),
    "montanas_cerca": ("montana_cerca.png",    0.380, H,  0.08, True, None),
    "aldea":          ("aldea.png",            0.274, 494, 0.26, True, None),
    "arboles":        ("arboles.png",          0.270, 490, 0.30, True, (0.238, 0.864)),
}


# Capas de la zona del templo: nombre: (archivo, escala, bruma, repetible)
TEMPLO = {
    "muralla": ("templo_muralla.png", 0.55, 0.20, True),
    "salon":   ("templo_salon.png",   0.42, 0.18, False),
    "cedros":  ("templo_cedros.png",  0.68, 0.46, True),
}
BASE_SALON = 0.78                    # desde esta fracción del alto empieza la base de piedra del salón
FUNDIDO_SALON = 0.14                 # fracción del ancho que se funde a cada costado de esa base
ALTO_TORII = 180                     # px en pantalla (el Ronin mide 58)


def quitar_magenta(im, lo=LO, hi=HI):
    r, g, b = im.convert("RGB").split()
    m = ImageChops.subtract(ImageChops.darker(r, b), g)                    # min(R, B) - G, recortado a 0
    alfa = m.point(lambda v: 255 - max(0, min(255, round((v - lo) * 255 / (hi - lo)))))
    r, b = ImageChops.subtract(r, m), ImageChops.subtract(b, m)             # despill
    return Image.merge("RGBA", (r, g, b, alfa))


def recortar_arriba(im, fraccion=0.001):
    """Quita las filas vacías de arriba (alfa casi todo transparente)."""
    fila = im.getchannel("A").point(lambda v: 255 if v > 128 else 0).resize((1, im.height), Image.BOX)
    for y in range(im.height):
        if fila.getpixel((0, y)) >= 255 * fraccion:
            return im.crop((0, max(0, y - 4), im.width, im.height))
    return im


def bruma(im, cantidad):
    if cantidad <= 0:
        return im
    r, g, b, a = im.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = Image.blend(rgb, Image.new("RGB", im.size, AIRE), cantidad)
    return Image.merge("RGBA", (*rgb.split(), a))


def espejo(im):
    out = Image.new("RGBA", (im.width * 2, im.height))
    out.paste(im, (0, 0))
    out.paste(ImageOps.mirror(im), (im.width, 0))
    return out


def recortar_franja_inferior(im, llenado=0.96):
    """Quita la franja de "papel" pegada abajo: las filas que van de lado a lado después de que termina el dibujo.

    `im` ya sin magenta. Se sube desde abajo mientras la fila esté casi entera opaca."""
    fila = im.getchannel("A").point(lambda v: 255 if v > 128 else 0).resize((1, im.height), Image.BOX)
    y = im.height
    while y > 1 and fila.getpixel((0, y - 1)) >= 255 * llenado:
        y -= 1
    return im.crop((0, 0, im.width, y))


def recortar_base_muralla(im, claro=200, minimo=0.6):
    """La muralla no tiene hueco magenta bajo el muro: se corta bajo su última línea de tinta (filas claras al final)."""
    gris = im.convert("L").resize((1, im.height), Image.BOX)
    y = im.height
    while y > im.height * minimo and gris.getpixel((0, y - 1)) >= claro:
        y -= 1
    return im.crop((0, 0, im.width, y))


def fundir_costados(im, desde=BASE_SALON, ancho=FUNDIDO_SALON):
    """Desvanece el alfa en los bordes izquierdo y derecho de la parte baja de la imagen."""
    w, h = im.size
    n = max(1, round(w * ancho))
    rampa = Image.new("L", (w, 1), 255)
    for x in range(n):
        v = round(255 * x / n)
        rampa.putpixel((x, 0), v)
        rampa.putpixel((w - 1 - x, 0), v)
    mascara = Image.new("L", (w, h), 255)
    y0 = round(h * desde)
    mascara.paste(rampa.resize((w, h - y0), Image.NEAREST), (0, y0))
    out = im.copy()
    out.putalpha(ImageChops.multiply(im.getchannel("A"), mascara))
    return out


def quitar_magenta_con_niebla(im):
    """Como quitar_magenta, para dibujos con niebla y humo semitransparentes sobre el magenta (zona del templo).

    Se hacen transparentes antes y, donde había mezcla con magenta, el color se lleva a un gris cálido (si no,
    la niebla queda rosada)."""
    r, g, b = im.convert("RGB").split()
    m = ImageChops.subtract(ImageChops.darker(r, b), g)
    peso = m.point(lambda v: max(0, min(255, round((v - 4) * 255 / 28))))
    gris = Image.merge("RGB", (g.point(lambda v: min(255, round(v * 1.03 + 6))), g.point(lambda v: min(255, v + 3)),
                               g.point(lambda v: round(v * 0.96))))
    limpio = quitar_magenta(im, 30, 150)
    color = Image.composite(gris, limpio.convert("RGB"), peso)
    return Image.merge("RGBA", (*color.split(), limpio.getchannel("A")))


def procesar_templo(nombre):
    archivo, escala, nube, repetible = TEMPLO[nombre]
    im = quitar_magenta_con_niebla(Image.open(FUENTES / archivo))
    if nombre == "muralla":
        im = recortar_base_muralla(im)
    elif nombre == "salon":
        im = fundir_costados(im)
    im = recortar_arriba(im)
    im = im.resize((round(im.width * escala), round(im.height * escala)), Image.LANCZOS)
    im = bruma(im, nube)
    return espejo(im) if repetible else im


def procesar_torii():
    """El torii solo: sin la franja del suelo, recortado a su contorno y escalado a ALTO_TORII."""
    im = quitar_magenta(Image.open(FUENTES / "torii.png"))
    im = recortar_franja_inferior(im, llenado=0.4)                  # los pilares ocupan mucho menos que el suelo
    im = im.crop((0, 0, im.width, im.height - 6))                    # y la línea de tinta que quedaba sobre ella
    caja = im.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
    im = im.crop(caja)
    ancho = round(im.width * ALTO_TORII / im.height)
    return bruma(im.resize((ancho, ALTO_TORII), Image.LANCZOS), 0.06)


def guardar(im, destino):
    """Guarda solo si cambian los píxeles (así git no marca archivos idénticos como modificados)."""
    if destino.exists():
        with Image.open(destino) as previa:
            if previa.size == im.size and previa.convert("RGBA").tobytes() == im.convert("RGBA").tobytes():
                return False
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino)
    return True


def procesar(nombre):
    archivo, escala, base, nube, repetible, recorte = CAPAS[nombre]
    im = Image.open(FUENTES / archivo)
    if nombre == "cielo":                                                  # 16:9 -> 960x544: se recortan un poco los lados
        s = H / im.height
        im = im.convert("RGB").resize((round(im.width * s), H), Image.LANCZOS)
        x0 = (im.width - W) // 2
        im = im.crop((x0, 0, x0 + W, H))
        y0 = round(H * FILA_HORIZONTE)                                       # sin banda oscura inferior: se estira el horizonte
        franja = im.crop((0, y0, W, y0 + 1)).resize((W, H - y0), Image.NEAREST)
        mascara = Image.linear_gradient("L").resize((W, H - y0)).point(lambda v: min(255, v * 4))   # fundido suave de 25 % de alto
        im.paste(franja, (0, y0), mascara)
        return im.convert("RGBA"), base
    if recorte:
        im = im.crop((round(im.width * recorte[0]), 0, round(im.width * recorte[1]), im.height))
    im = recortar_arriba(quitar_magenta(im))
    im = im.resize((round(im.width * escala), round(im.height * escala)), Image.LANCZOS)
    im = bruma(im, nube)
    return (espejo(im) if repetible else im), base


def vista_previa(capas, camaras=(0, 1400)):
    """Compone el juego en dos posiciones de cámara, con un suelo y un Ronin de 24x58 px como referencia de escala."""
    factores = {"cielo": 0.0, "montanas_lejos": 0.18, "montanas_cerca": 0.34, "aldea": 0.58, "arboles": 0.82}
    hoja = Image.new("RGB", (W, H * len(camaras)))
    for i, cam in enumerate(camaras):
        lienzo = Image.new("RGBA", (W, H), (238, 232, 218, 255))
        for nombre, (im, base) in capas.items():
            x0 = (-cam * factores[nombre]) % im.width
            x = x0 - im.width if x0 > 0 else x0
            while x < W:
                lienzo.alpha_composite(im, (round(x), base - im.height)) if x > -im.width else None
                x += im.width if CAPAS[nombre][4] else 10 ** 9
        d = ImageDraw.Draw(lienzo)
        d.rectangle((0, 480, W, H), fill=(26, 24, 24, 255))                 # suelo del juego (y = 480)
        d.rectangle((300, 480 - 58, 324, 480), fill=(26, 24, 24, 255))      # Ronin de referencia
        hoja.paste(lienzo.convert("RGB"), (0, i * H))
    destino = RAIZ / "docs" / "img" / "fondo_aldea.png"
    hoja.save(destino)
    print("vista previa:", destino)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    capas = {}
    for nombre in CAPAS:
        im, base = procesar(nombre)
        guardar(im, SALIDA / f"aldea_{nombre}.png")
        capas[nombre] = (im, base)
        print(f"{nombre:15s} {im.width}x{im.height}  base y={base}")
    for nombre in TEMPLO:
        im = procesar_templo(nombre)
        guardar(im, SALIDA / f"templo_{nombre}.png")
        print(f"templo_{nombre:8s} {im.width}x{im.height}")
    torii = procesar_torii()
    guardar(torii, OBJETOS / "torii.png")
    print(f"torii           {torii.width}x{torii.height}")
    if "--preview" in sys.argv:
        vista_previa(capas)


if __name__ == "__main__":
    main()
