"""Pantallas del juego y navegación por los menús. Lógica pura (sin pygame), fácil de probar.

Es una máquina de estados:

    menu --(elegir nivel)--> playing --(Esc)--> paused --(Continuar / Esc)--> playing
    playing --(cruzar el torii)--> victory          playing --(quedarse sin corazones)--> defeat
    menu o paused --(Configuración)--> settings --(Volver / Esc)--> pantalla desde la que se entró

`Flow` decide QUÉ pantalla se ve y qué opción está elegida. Lo que además hay que hacer fuera (cargar un nivel,
cambiar un ajuste, cerrar) lo devuelve como un "efecto" que ejecuta game.py:

    ("load", archivo)  ("restart",)  ("menu",)  ("setting", clave, paso)  ("quit",)
"""
from nucleo import settings as S

MENU, PLAYING, PAUSED, SETTINGS, VICTORY, DEFEAT = "menu", "playing", "paused", "settings", "victory", "defeat"

# claves de la pantalla de configuración (ver config.change_setting) y su rótulo
SETTING_LABELS = (("pantalla_completa", "Pantalla completa"), ("tamano", "Ventana"),
                  ("parallax", "Fondo con parallax"), ("ayuda", "Ayuda en pantalla"),
                  ("volumen_musica", "Volumen de la música"), ("volumen_efectos", "Volumen de los efectos"))

TITLES = {MENU: "Ronin de Ceniza", PAUSED: "Pausa", SETTINGS: "Configuración", VICTORY: "Nivel superado",
          DEFEAT: "Has caído"}

# Posición de las opciones en el lienzo lógico (para dibujarlas y para el mouse)
ITEM_W, ITEM_H, ITEM_GAP = 440, 40, 8
ITEMS_TOP = {MENU: 204, PAUSED: 180, SETTINGS: 150, VICTORY: 260, DEFEAT: 260}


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
    def __init__(self, levels, campaign=S.CAMPAIGN):
        """`levels`: lista de (nombre, archivo) que aparecen en el menú principal. `campaign`: archivos en el orden en
        que se encadenan con "Siguiente nivel"."""
        self.levels = list(levels)
        self.campaign = tuple(campaign)
        self.current = None              # índice (en levels) del nivel que se está jugando
        self.state = MENU
        self.selected = 0
        self.lock = 0.0                  # tiempo en que se ignora "aceptar" y "volver"
        self.time = 0.0                  # duración del nivel recién superado
        self.achievement = ""            # qué se logró al superarlo
        self._return = (MENU, 0)         # (pantalla, opción) a la que vuelve la configuración

    # ------------------------------------------------------------------ consulta
    @property
    def options(self):
        """Opciones de la pantalla actual: lista de (identificador, rótulo)."""
        end = [("menu", "Menú principal"), ("quit", "Salir")]
        if self.state == MENU:
            return [(f"level:{i}", f"Jugar: {name}") for i, (name, _) in enumerate(self.levels)] + \
                   [("settings", "Configuración"), ("quit", "Salir")]
        if self.state == PAUSED:
            return [("continue", "Continuar"), ("restart", "Reiniciar"), ("menu", "Menú principal"),
                    ("settings", "Configuración"), ("quit", "Salir")]
        if self.state == SETTINGS:
            return [(f"set:{key}", label) for key, label in SETTING_LABELS] + [("return", "Volver")]
        if self.state == VICTORY:
            following = [("next", "Siguiente nivel")] if self.next_level is not None else []
            return following + [("restart", "Jugar de nuevo")] + end
        if self.state == DEFEAT:
            return [("restart", "Reintentar")] + end
        return []

    @property
    def next_level(self):
        """Índice del nivel que sigue en la campaña, o None (nivel de práctica o último nivel)."""
        if self.current is None:
            return None
        file = self.levels[self.current][1]
        if file not in self.campaign[:-1]:
            return None
        following = self.campaign[self.campaign.index(file) + 1]
        return next((i for i, (_, f) in enumerate(self.levels) if f == following), None)

    @property
    def title(self):
        return TITLES.get(self.state, "")

    @property
    def rects(self):
        return item_rects(self.state, len(self.options)) if self.state != PLAYING else []

    @property
    def in_level(self):
        """True si detrás de la pantalla actual hay un nivel cargado que debe verse."""
        if self.state == SETTINGS:
            return self._return[0] == PAUSED
        return self.state != MENU

    # ------------------------------------------------------------------ cambios
    def _go(self, state, selected=0):
        self.state, self.selected = state, selected

    def update(self, dt):
        self.lock = max(0.0, self.lock - dt)

    def finish_level(self, seconds, achievement="Cruzaste el torii"):
        self.time = seconds
        self.achievement = achievement
        self._go(VICTORY)
        self.lock = S.MENU_LOCK

    def player_died(self):
        self._go(DEFEAT)
        self.lock = S.MENU_LOCK

    def command(self, cmd):
        """Orden del jugador: "up", "down", "left", "right", "accept" o "back". Devuelve un efecto o None."""
        if self.state == PLAYING:
            if cmd == "back":
                self._go(PAUSED)
            return None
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
            if self.state == SETTINGS:
                return self._choose("return")
            if self.state in (VICTORY, DEFEAT):
                return self._choose("menu")
        return None

    def hover(self, index):
        """El mouse pasa sobre la opción `index`."""
        if index is not None and 0 <= index < len(self.options):
            self.selected = index

    def click(self, index, direction=1):
        """Clic sobre la opción `index`. En la configuración, direction = -1 (clic derecho) retrocede el valor."""
        if index is None or not 0 <= index < len(self.options):
            return None
        self.selected = index
        if self.options[index][0].startswith("set:"):
            return self.command("right" if direction > 0 else "left")
        return self.command("accept") if direction > 0 else None

    def _choose(self, option):
        if option.startswith("level:") or option == "next":
            self.current = self.next_level if option == "next" else int(option[6:])
            self._go(PLAYING)
            return ("load", self.levels[self.current][1])
        if option == "continue":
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
            self._go(*self._return)
        elif option.startswith("set:"):
            return ("setting", option[4:], 1)
        elif option == "quit":
            return ("quit",)
        return None
