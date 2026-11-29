"""Pantallas del juego y navegación por los menús. Lógica pura (sin pygame), fácil de probar.

Es una máquina de estados:

    menu --(Modo historia)--> story --(pasar las páginas)--> playing
    menu --(Tutorial)--> playing                     menu --(Práctica)--> practice --(elegir mapa)--> playing
    playing --(Esc)--> paused --(Continuar / Esc)--> playing
    playing --(meta o jefe vencido)--> victory       playing --(quedarse sin corazones)--> defeat
    victory --(Continuar la historia)--> story --> playing (capítulo siguiente) ... --> story (final) --> menu
    menu o paused --(Configuración)--> settings --(Volver / Esc)--> pantalla desde la que se entró

`Flow` decide QUÉ pantalla se ve y qué opción está elegida. Lo que además hay que hacer fuera (cargar un nivel,
cambiar un ajuste, cerrar) lo devuelve como un "efecto" que ejecuta game.py:

    ("load", archivo)  ("restart",)  ("menu",)  ("setting", clave, paso)  ("quit",)

`mode` dice cómo se está jugando (suelto, historia o práctica). En la historia, además, `carried` guarda las técnicas
con las que empieza el capítulo: las que el Ronin llevaba al superar el anterior.
"""
from interfaz import story
from nucleo import settings as S

MENU, PLAYING, PAUSED, SETTINGS, VICTORY, DEFEAT = "menu", "playing", "paused", "settings", "victory", "defeat"
STORY, PRACTICE = "story", "practice"                      # escena de la historia y submenú de práctica

FREE_MODE, STORY_MODE, PRACTICE_MODE = "suelto", "historia", "practica"

# claves de la pantalla de configuración (ver config.change_setting) y su rótulo
SETTING_LABELS = (("pantalla_completa", "Pantalla completa"), ("tamano", "Ventana"),
                  ("parallax", "Fondo con parallax"), ("ayuda", "Ayuda en pantalla"),
                  ("volumen_musica", "Volumen de la música"), ("volumen_efectos", "Volumen de los efectos"))

TITLES = {MENU: "Ronin de Ceniza", PRACTICE: "Práctica", PAUSED: "Pausa", SETTINGS: "Configuración",
          VICTORY: "Nivel superado", DEFEAT: "Has caído"}

# Posición de las opciones en el lienzo lógico (para dibujarlas y para el mouse)
ITEM_W, ITEM_H, ITEM_GAP = 440, 40, 8
ITEMS_TOP = {MENU: 204, PRACTICE: 232, PAUSED: 180, SETTINGS: 150, VICTORY: 260, DEFEAT: 260}


def format_time(seconds):
    """Segundos -> 'm:ss'."""
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


def item_rects(state, count):
    """Cajas (x, y, ancho, alto) de las `count` opciones de la pantalla `state`, centradas."""
    x = (S.WIDTH - ITEM_W) // 2
    return [(x, ITEMS_TOP[state] + i * (ITEM_H + ITEM_GAP), ITEM_W, ITEM_H) for i in range(count)]


def index_at(pos, rects):
    """Índice de la caja que contiene el punto, o None."""
    for i, (x, y, w, h) in enumerate(rects):
        if x <= pos[0] < x + w and y <= pos[1] < y + h:
            return i
    return None


class Flow:
    def __init__(self, levels=S.MENU_LEVELS, campaign=S.CAMPAIGN, practice=S.PRACTICE_LEVELS):
        """Listas de (nombre, archivo): `levels` son los mapas con botón propio en el menú principal y `practice` los
        del submenú de práctica. `campaign`: archivos de los capítulos del Modo historia, en orden."""
        self.levels = list(levels)
        self.campaign = tuple(campaign)
        self.practice = list(practice)
        self.mode = FREE_MODE
        self.file = None                 # mapa que se está jugando
        self.state = MENU
        self.selected = 0
        self.lock = 0.0                  # tiempo en que se ignora "aceptar" y "volver"
        self.time = 0.0                  # duración del nivel recién superado
        self.achievement = ""            # qué se logró al superarlo
        self.chapter = 0                 # capítulo de la historia (desde 0)
        self.carried = set()             # técnicas con las que empieza ese capítulo
        self._earned = set()             # técnicas que llevaba al superarlo
        self.scene = None                # escena de la historia en pantalla (story.Scene)
        self.page = 0
        self.page_time = 0.0             # segundos que lleva visible la página
        self._return = (MENU, 0)         # (pantalla, opción) a la que vuelve la configuración

    # ------------------------------------------------------------------ consulta
    @property
    def options(self):
        """Opciones de la pantalla actual: lista de (identificador, rótulo)."""
        end = [("menu", "Menú principal"), ("quit", "Salir")]
        start = [("story", "Modo historia")] if self.campaign else []
        if self.state == MENU:
            practice = [("practice", "Práctica")] if self.practice else []
            return start + [(f"level:{i}", f"Jugar: {name}") for i, (name, _) in enumerate(self.levels)] + \
                practice + [("settings", "Configuración"), ("quit", "Salir")]
        if self.state == PRACTICE:
            return [(f"practice:{i}", name) for i, (name, _) in enumerate(self.practice)] + [("return", "Volver")]
        if self.state == PAUSED:
            return [("continue", "Continuar"), ("restart", "Reiniciar"), ("menu", "Menú principal"),
                    ("settings", "Configuración"), ("quit", "Salir")]
        if self.state == SETTINGS:
            return [(f"set:{key}", label) for key, label in SETTING_LABELS] + [("return", "Volver")]
        if self.state == VICTORY:
            following = []
            if self.mode == STORY_MODE:
                last = self.chapter >= len(self.campaign) - 1
                following = [("next", "Ver el final" if last else "Continuar la historia")]
            elif self.mode == FREE_MODE and start:                 # terminó el tutorial
                following = [("story", "Comenzar la historia")]
            return following + [("restart", "Jugar de nuevo")] + end
        if self.state == DEFEAT:
            return [("restart", "Reintentar")] + end
        return []

    @property
    def title(self):
        if self.state == VICTORY and self.mode == STORY_MODE:
            return "Capítulo superado"
        return TITLES.get(self.state, "")

    @property
    def rects(self):
        return item_rects(self.state, len(self.options)) if self.state != PLAYING else []

    @property
    def in_level(self):
        """True si detrás de la pantalla actual hay un nivel cargado que debe verse."""
        if self.state == SETTINGS:
            return self._return[0] == PAUSED
        return self.state in (PLAYING, PAUSED, VICTORY, DEFEAT)

    # ------------------------------------------------------------------ cambios
    def _go(self, state, selected=0):
        self.state, self.selected = state, selected

    def update(self, dt):
        self.lock = max(0.0, self.lock - dt)
        self.page_time += dt

    def finish_level(self, seconds, achievement="Cruzaste el torii", techniques=()):
        self.time = seconds
        self.achievement = achievement
        self._earned = set(techniques)
        self._go(VICTORY)
        self.lock = S.MENU_LOCK

    def player_died(self):
        self._go(DEFEAT)
        self.lock = S.MENU_LOCK

    # ------------------------------------------------------------------ historia
    def _show_scene(self):
        """Pone en pantalla la escena que va antes del capítulo actual (o el final, si ya no quedan)."""
        self.scene = story.scene(self.chapter, len(self.campaign))
        self._turn_to(0)
        self._go(STORY)

    def _turn_to(self, page):
        self.page, self.page_time = page, 0.0
        self.lock = S.STORY_LOCK

    def _end_scene(self):
        """Terminó (o se saltó) la escena: empieza el capítulo; después del final se vuelve al menú."""
        if self.chapter < len(self.campaign):
            return self._play(STORY_MODE, self.campaign[self.chapter])
        self._go(MENU)
        return ("menu",)

    def _play(self, mode, file):
        self.mode, self.file = mode, file
        self._go(PLAYING)
        return ("load", file)

    # ------------------------------------------------------------------ órdenes
    def command(self, cmd):
        """Orden del jugador: "up", "down", "left", "right", "accept" o "back". Devuelve un efecto o None."""
        if self.state == PLAYING:
            if cmd == "back":
                self._go(PAUSED)
            return None
        if self.state == STORY:                            # aceptar: página siguiente; volver: saltar la escena
            if self.lock > 0 or cmd not in ("accept", "back"):
                return None
            if cmd == "accept" and self.page + 1 < len(self.scene.pages):
                self._turn_to(self.page + 1)
                return None
            return self._end_scene()
        count = len(self.options)
        if cmd in ("up", "down"):
            self.selected = (self.selected + (1 if cmd == "down" else -1)) % count
            return None
        if cmd in ("left", "right"):
            option = self.options[self.selected][0]
            if option.startswith("set:"):
                return ("setting", option[4:], 1 if cmd == "right" else -1)
            return None
        if self.lock > 0:
            return None
        if cmd == "accept":
            return self._choose(self.options[self.selected][0])
        if cmd == "back":
            if self.state == PAUSED:
                return self._choose("continue")
            if self.state in (SETTINGS, PRACTICE):
                return self._choose("return")
            if self.state in (VICTORY, DEFEAT):
                return self._choose("menu")
        return None

    def hover(self, index):
        """El mouse pasa sobre la opción `index`."""
        if index is not None and 0 <= index < len(self.options):
            self.selected = index

    def click(self, index, direction=1):
        """Clic sobre la opción `index`. En la configuración, direction = -1 (clic derecho) retrocede el valor.
        En una escena de la historia, un clic en cualquier parte pasa la página."""
        if self.state == STORY:
            return self.command("accept") if direction > 0 else None
        if index is None or not 0 <= index < len(self.options):
            return None
        self.selected = index
        if self.options[index][0].startswith("set:"):
            return self.command("right" if direction > 0 else "left")
        return self.command("accept") if direction > 0 else None

    def _choose(self, option):
        if option.startswith("level:"):
            return self._play(FREE_MODE, self.levels[int(option[6:])][1])
        if option.startswith("practice:"):
            return self._play(PRACTICE_MODE, self.practice[int(option[9:])][1])
        if option == "story":
            self.mode, self.chapter, self.carried = STORY_MODE, 0, set()
            self._show_scene()
        elif option == "next":
            self.chapter += 1
            self.carried = set(self._earned)
            self._show_scene()
        elif option == "practice":
            self._go(PRACTICE)
        elif option == "continue":
            self._go(PLAYING)
        elif option == "restart":
            self._go(PLAYING)
            return ("restart",)
        elif option == "menu":
            self._go(MENU)
            return ("menu",)
        elif option == "settings":
            self._return = (self.state, self.selected)
            self._go(SETTINGS)
        elif option == "return":
            if self.state == PRACTICE:                     # vuelve con "Práctica" elegida
                self._go(MENU)
                self.selected = [o for o, _ in self.options].index("practice")
            else:
                self._go(*self._return)
        elif option.startswith("set:"):
            return ("setting", option[4:], 1)
        elif option == "quit":
            return ("quit",)
        return None
