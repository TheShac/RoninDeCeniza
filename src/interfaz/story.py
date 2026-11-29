"""Textos del Modo historia. Solo datos (sin pygame): la escena que va antes de cada capítulo y la del final.

Cada escena tiene un título, el fondo sobre el que se cuenta (ver graficos/story_view.py) y sus páginas de texto."""
from collections import namedtuple

Scene = namedtuple("Scene", "title background pages")

# una por capítulo, en el mismo orden que settings.CAMPAIGN
CHAPTERS = (
    Scene("Capítulo 1: La aldea en llamas", "aldea", (
        "Hace una generación, el monasterio de Hai-no-Yama encendió en lo alto de la montaña un faro sagrado. "
        "Su luz mantenía en reposo a los muertos del valle.",
        "Una noche el faro se apagó. Desde entonces los caídos caminan, y las aldeas arden una tras otra.",
        "Un ronin sin señor, tras años vagando por los caminos, regresa al valle y encuentra su antigua aldea "
        "en llamas.",
        "Para detener la plaga tendrá que cruzar la aldea, pasar por el templo y volver a encender el faro de "
        "la montaña.",
    )),
    Scene("Capítulo 2: El templo de la montaña", "nieve", (
        "El Samurái Caído suelta su katana. Era el general bajo cuyo mando sirvió el Ronin. Ahora, por fin, "
        "descansa.",
        "Más allá del templo comienza la montaña. Arriba, entre la nieve y el hielo, espera el faro apagado.",
    )),
)

ENDING = Scene("El faro de Hai-no-Yama", "faro", (
    "El Oni de la cumbre cae sobre la nieve. Ya nada separa al Ronin del faro.",
    "El Ronin enciende el fuego sagrado, y su luz vuelve a bajar por la montaña.",
    "En el valle, los muertos por fin descansan. Sobre las cenizas de la aldea empieza a amanecer.",
    "Fin. Gracias por jugar.",
))
LIGHTHOUSE_PAGE = 1          # página del final en la que se enciende el faro


def scene(chapter, total):
    """La escena que va antes del capítulo `chapter` (desde 0) de una campaña de `total` capítulos; al terminar
    todos, el final."""
    return CHAPTERS[min(chapter, len(CHAPTERS) - 1)] if chapter < total else ENDING
