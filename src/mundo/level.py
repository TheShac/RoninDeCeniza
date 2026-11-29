"""Nivel cargado desde un archivo de texto.

Formato de levels/*.txt:
  - Líneas que empiezan con ';' son parámetros: ;clave=valor  (gravity, grip, nombre, modo=pruebas)
  - '#' bloque sólido, 'P' posición inicial del jugador, '.' vacío
  - 'T' torii: la meta del nivel. Se apoya en el suelo de esa casilla; se llega al cruzar su centro
  - Zombis (aparecen apoyados en el suelo de esa casilla): 'Z' caminante aldeano, 'X' caminante samurai,
    'R' corredor campesino, 'A' corredor ashigaru, 'C' arquero cazador, 'Y' arquero kyudoka, 'H' hinchado (sumo)
  - '=' bloque de lodo (sólido y pegajoso: al pisarlo se camina a MUD_SPEED_MULT y se salta con MUD_JUMP_MULT)
  - '~' bloque de hielo (sólido y resbaladizo: el agarre se multiplica por ICE_GRIP al pisarlo)
  - Plataformas móviles (sólidas, llevan encima a quien las pisa; 'fila' es la fila de su cara superior):
      ;plataforma=lineal,col,fila,ancho,recorrido_x,recorrido_y[,velocidad]     (ida y vuelta; recorrido en casillas)
      ;plataforma=circular,col,fila,ancho,radio[,omega]                         (gira alrededor del centro de la casilla;
                                                                               radio en casillas, omega en rad/s)
  - ;fondo=aldea  fondo con parallax (capas en assets/images/fondos; ver src/graficos/parallax.py)
  - ;zona=templo,col[,ancho]  desde esa columna (centro de la vista) el fondo cambia al de la zona, de forma gradual
                              durante `ancho` casillas (por defecto ZONE_RAMP)
  - ;tema=aldea  piezas dibujadas para los bloques y plataformas (ver src/graficos/tiles.py); sin tema se ven lisos
  - ;letrero=col,fila,texto  rótulo de ayuda en el mundo ('col,fila' es su esquina superior izquierda;
                             el carácter | separa líneas)
  - ;ayuda=no  oculta los controles en pantalla (el tutorial los explica con letreros)
  - ;arena=col  nivel con jefe: al cruzar el torii se levanta un muro en esa columna y empieza la pelea
  - ;jefe=oni  cuál jefe pelea en la arena (por defecto, samurai)
  - Objetos que se recogen: 'V' té (recupera un corazón), 'S' estuche de shuriken, 'G' pergamino del contragolpe,
    'D' pergamino del corte descendente
  - 'O' sierra giratoria fija (centrada en la casilla). Una sierra con riel: ;sierra=col,fila,recorrido_x,recorrido_y[,velocidad[,radio]]
Agregar un nivel nuevo = agregar un .txt, sin tocar el código.
"""
import pygame

from graficos import tiles
from objetos.moving_platform import MovingPlatform, step as platform_step
from objetos.pickup import PICKUP_CHARS
from nucleo.settings import (BOSS_KINDS, TILE, GRAVITY, PLAYER_SIZE, INK, RED, SAW_RADIUS, SAW_PATH_SPEED, ICE_GRIP, ICE, ICE_LINE, MUD,
                      MUD_DARK, PLATFORM_H, PLATFORM_SPEED, PLATFORM_OMEGA, EARTH_SHADOW, THEME_SHADOW, SPRITES_DIR,
                      GOAL_HALF_WIDTH, TORII_SIZE, ZONE_RAMP)


ENEMY_CHARS = {                       # letra -> (tipo, variante)
    "Z": ("caminante", "aldeano"),
    "X": ("caminante", "samurai"),
    "R": ("corredor", "campesino"),
    "A": ("corredor", "ashigaru"),
    "C": ("arquero", "cazador"),
    "Y": ("arquero", "kyudoka"),
    "H": ("hinchado", "sumo"),
}


class Level:
    def __init__(self, path):
        self.name = str(path)
        self.gravity = GRAVITY
        self.grip = 1.0           # 1.0 suelo normal, valores bajos = hielo (poca fricción)
        self.solids = []
        self.background = None    # nombre del fondo con parallax (;fondo=aldea)
        self.zone = None          # (nombre, x donde empieza, px que dura el cambio) de una zona con otro fondo
        self.theme = None         # tema visual de los bloques (;tema=aldea)
        self._tileset = False     # piezas cargadas; False = todavía no se intentó
        self.test_mode = False    # ;modo=pruebas habilita las teclas 1 y 2 para generar zombis
        self.spawn = (TILE, TILE)
        self.goal = None          # (x del centro, y de la base) del torii; None = el nivel no tiene meta
        self._goal_image = False  # False = todavía no se intentó cargar
        self.enemy_spawns = []    # (tipo, variante, x de los pies, y de los pies)
        self.saw_specs = []       # (cx, cy, radio, dx, dy, velocidad): sierras (todo en px)
        self.pickup_specs = []    # (letra, x del centro, y del suelo): objetos que se recogen
        self.ice = []             # bloques de hielo (subconjunto de solids)
        self.mud = []             # bloques de lodo (subconjunto de solids)
        self.signs = []           # (x, y, texto): letreros; '|' en el texto separa líneas
        self.show_help = True     # controles en pantalla (;ayuda=no los oculta en este nivel)
        self.arena = None         # x (px) del muro que cierra la arena del jefe; None = nivel sin jefe
        self.barrier = None       # ese muro, una vez cerrada la arena
        self.boss_kind = "samurai"
        self.platform_specs = []  # kwargs de MovingPlatform
        self.platforms = []

        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith(";"):
                key, _, value = line[1:].partition("=")
                self._set_param(key.strip(), value.strip())
            elif line.strip():
                rows.append(line)

        pw, ph = PLAYER_SIZE
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == "#":
                    self.solids.append(pygame.Rect(c * TILE, r * TILE, TILE, TILE))
                elif ch == "=":
                    block = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
                    self.solids.append(block)
                    self.mud.append(block)
                elif ch == "~":
                    block = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
                    self.solids.append(block)
                    self.ice.append(block)
                elif ch == "P":
                    self.spawn = (c * TILE + (TILE - pw) / 2, (r + 1) * TILE - ph)
                elif ch == "T":
                    self.goal = (c * TILE + TILE / 2, (r + 1) * TILE)
                elif ch == "O":
                    self.saw_specs.append((c * TILE + TILE / 2, r * TILE + TILE / 2, SAW_RADIUS, 0.0, 0.0, SAW_PATH_SPEED))
                elif ch in PICKUP_CHARS:
                    self.pickup_specs.append((ch, c * TILE + TILE / 2, (r + 1) * TILE))
                elif ch in ENEMY_CHARS:
                    self.enemy_spawns.append((*ENEMY_CHARS[ch], c * TILE + TILE / 2, (r + 1) * TILE))

        self.width = max((len(row) for row in rows), default=0) * TILE
        self.height = len(rows) * TILE
        cells = {(c, r): ch for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in "#~="}
        self._cells, self._row_count = cells, len(rows)
        self.tile_map = tiles.classify(cells, len(rows))          # solo apariencia: qué pieza lleva cada bloque
        self.floor_y = tiles.ground_row(cells, len(rows)) * TILE  # altura de la superficie del suelo
        # Las plataformas móviles comparten la lista `solids` (sus rectángulos se mueven en el lugar), así toda la
        # física (jugador, enemigos, proyectiles) las trata como bloques. `static_count` separa los bloques fijos.
        self.static_count = len(self.solids)
        self.platforms = [MovingPlatform(**spec) for spec in self.platform_specs]
        self.solids.extend(p.rect for p in self.platforms)

    def close_arena(self):
        """Levanta el muro que cierra la arena del jefe (desde arriba del mapa hasta el suelo)."""
        if self.arena is None or self.barrier is not None:
            return
        self.barrier = pygame.Rect(int(self.arena), 0, TILE, int(self.floor_y))
        self.solids.append(self.barrier)
        cells = dict(self._cells)
        for row in range(int(self.floor_y // TILE)):
            cells[(int(self.arena // TILE), row)] = "#"
        self.tile_map = tiles.classify(cells, self._row_count)

    @property
    def static_solids(self):
        """Bloques fijos (sin las plataformas móviles)."""
        return self.solids[:self.static_count]

    @staticmethod
    def _foot_on(blocks, rect):
        """True si alguno de los dos pies de la caja (x, y, w, h) pisa uno de `blocks`."""
        x, y, w, h = rect
        py = y + h + 1
        return any(r.left <= px < r.right and r.top <= py < r.bottom for px in (x + 2, x + w - 2) for r in blocks)

    def grip_under(self, rect):
        """Agarre del suelo bajo los pies de la caja (x, y, w, h): el del nivel, o más bajo si pisa hielo."""
        return self.grip * ICE_GRIP if self._foot_on(self.ice, rect) else self.grip

    def on_mud(self, rect):
        """True si pisa lodo (basta un pie)."""
        return self._foot_on(self.mud, rect)

    def goal_reached(self, rect):
        """True si la caja (x, y, w, h) cruza el centro del torii por encima de su base (también saltando)."""
        if self.goal is None:
            return False
        x, y, w, h = rect
        gx, gy = self.goal
        return x < gx + GOAL_HALF_WIDTH and x + w > gx - GOAL_HALF_WIDTH and y < gy

    def draw_goal(self, surface, camera):
        """Dibuja el torii (va delante del escenario y detrás de los personajes)."""
        if self.goal is None:
            return
        if self._goal_image is False:                            # se carga al dibujar: ya hay ventana abierta
            path = SPRITES_DIR / "objetos" / "torii.png"
            self._goal_image = pygame.image.load(str(path)).convert_alpha() if path.exists() else None
        w, h = self._goal_image.get_size() if self._goal_image else TORII_SIZE
        x, y = round(self.goal[0] - w / 2 - camera.x), round(self.goal[1] - h - camera.y)
        if x + w < 0 or x > surface.get_width():
            return
        if self._goal_image:
            surface.blit(self._goal_image, (x, y))
        else:                                                    # sin imagen: dos pilares y dos travesaños
            for rect in ((x + 38, y + 24, 16, h - 24), (x + w - 54, y + 24, 16, h - 24),
                         (x + 4, y + 8, w - 8, 18), (x + 26, y + 60, w - 52, 12)):
                pygame.draw.rect(surface, RED, rect)

    def update_platforms(self, dt, entities):
        """Mueve las plataformas y arrastra / empuja a las entidades (con pos, size, on_ground)."""
        for e in entities:
            e.ride_vel = (0.0, 0.0)
        for p in self.platforms:
            platform_step(p, dt, entities, self.static_solids)

    def _add_saw(self, value):
        """;sierra=col,fila,recorrido_x,recorrido_y[,velocidad[,radio]]  (col y fila en casillas; el recorrido es el
        desplazamiento total del riel en casillas, 0,0 = fija; velocidad en px/s; radio en px)."""
        try:
            nums = [float(v) for v in value.split(",")]
            if not 4 <= len(nums) <= 6:
                raise ValueError("se esperan de 4 a 6 números")
            col, row, dx, dy = nums[:4]
            speed = nums[4] if len(nums) > 4 else SAW_PATH_SPEED
            radius = nums[5] if len(nums) > 5 else SAW_RADIUS
            if radius <= 0 or speed < 0:
                raise ValueError("radio y velocidad deben ser positivos")
        except ValueError as error:
            print(f"Aviso: sierra ignorada ({value!r}): {error}")
            return
        self.saw_specs.append((col * TILE + TILE / 2, row * TILE + TILE / 2, radius, dx * TILE, dy * TILE, speed))

    def _add_platform(self, value):
        """;plataforma=lineal,col,fila,ancho,recorrido_x,recorrido_y[,velocidad]
           ;plataforma=circular,col,fila,ancho,radio[,omega]   (todo en casillas, excepto velocidad px/s y omega rad/s)"""
        try:
            kind, *rest = [v.strip() for v in value.split(",")]
            nums = [float(v) for v in rest]
            if kind == "lineal":
                if not 5 <= len(nums) <= 6:
                    raise ValueError("lineal: col,fila,ancho,recorrido_x,recorrido_y[,velocidad]")
                col, row, width, dx, dy = nums[:5]
                speed = nums[5] if len(nums) > 5 else PLATFORM_SPEED
                if width <= 0 or speed < 0:
                    raise ValueError("ancho positivo y velocidad no negativa")
                spec = dict(x=col * TILE, y=row * TILE, w=width * TILE, h=PLATFORM_H, kind="linear",
                            path=(dx * TILE, dy * TILE), speed=speed)
            elif kind == "circular":
                if not 4 <= len(nums) <= 5:
                    raise ValueError("circular: col,fila,ancho,radio[,omega]")
                col, row, width, radius = nums[:4]
                omega = nums[4] if len(nums) > 4 else PLATFORM_OMEGA
                if width <= 0 or radius <= 0:
                    raise ValueError("ancho y radio positivos")
                cx, cy = col * TILE + TILE / 2, row * TILE + TILE / 2
                # esquina de la plataforma con θ = 0: a la derecha del centro
                spec = dict(x=cx + radius * TILE - width * TILE / 2, y=cy - PLATFORM_H / 2, w=width * TILE, h=PLATFORM_H,
                            kind="circular", radius=radius * TILE, omega=omega)
            else:
                raise ValueError("el tipo debe ser lineal o circular")
        except ValueError as error:
            print(f"Aviso: plataforma ignorada ({value!r}): {error}")
            return
        self.platform_specs.append(spec)

    def _set_param(self, key, value):
        if key in ("gravity", "grip"):
            try:
                setattr(self, key, float(value))
            except ValueError:
                print(f"Aviso: {key} ignorado ({value!r})")
        elif key == "sierra":
            self._add_saw(value)
        elif key == "plataforma":
            self._add_platform(value)
        elif key == "letrero":
            col, _, rest = value.partition(",")
            row, _, text = rest.partition(",")
            try:
                self.signs.append((float(col) * TILE, float(row) * TILE, text.strip()))
            except ValueError:
                print(f"Aviso: letrero ignorado ({value!r})")
        elif key == "fondo":
            self.background = value or None
        elif key == "zona":
            parts = [p.strip() for p in value.split(",")]
            try:
                ramp = float(parts[2]) if len(parts) > 2 else ZONE_RAMP
                self.zone = (parts[0], float(parts[1]) * TILE, ramp * TILE)
            except (ValueError, IndexError):
                print(f"Aviso: zona ignorada ({value!r})")
        elif key == "tema":
            self.theme = value or None
        elif key == "arena":
            try:
                self.arena = int(value) * TILE
            except ValueError:
                print(f"Aviso: arena ignorada ({value!r})")
        elif key == "jefe":
            if value in BOSS_KINDS:
                self.boss_kind = value
            else:
                print(f"Aviso: jefe desconocido ({value!r}); pelea el samurái")
        elif key == "ayuda":
            self.show_help = value.lower() != "no"
        elif key == "modo":
            self.test_mode = value == "pruebas"
        elif key == "nombre":
            self.name = value

    def draw(self, surface, camera, debug=False):
        if self.theme and self._tileset is False:                # se carga al dibujar: ya hay ventana abierta
            self._tileset = tiles.load_tileset(self.theme)
        if self._tileset:
            self._draw_themed(surface, camera, self._tileset)
            for p in self.platforms:
                p.draw(surface, camera, debug, self._tileset)
            return
        sw, sh = surface.get_size()
        ice_ids = {id(b) for b in self.ice}
        mud_ids = {id(b) for b in self.mud}
        for r in self.static_solids:
            x, y = r.x - camera.x, r.y - camera.y
            if x + r.w < 0 or x > sw or y + r.h < 0 or y > sh:
                continue  # fuera de pantalla
            if id(r) in ice_ids:                      # hielo: celeste con un brillo, para distinguirlo del suelo normal
                pygame.draw.rect(surface, ICE, (int(x), int(y), r.w, r.h))
                pygame.draw.line(surface, ICE_LINE, (int(x) + 4, int(y) + 5), (int(x) + r.w - 12, int(y) + 5), 2)
                pygame.draw.rect(surface, INK, (int(x), int(y), r.w, r.h), 2)
            elif id(r) in mud_ids:                    # lodo: marrón con ondas oscuras
                pygame.draw.rect(surface, MUD, (int(x), int(y), r.w, r.h))
                for k, off in enumerate((6, 15)):
                    pygame.draw.line(surface, MUD_DARK, (int(x) + 3 + 6 * k, int(y) + off), (int(x) + r.w - 5 - 4 * k, int(y) + off), 2)
                pygame.draw.rect(surface, INK, (int(x), int(y), r.w, r.h), 2)
            else:
                pygame.draw.rect(surface, INK, (int(x), int(y), r.w, r.h))
        if self.barrier:
            pygame.draw.rect(surface, INK, (int(self.barrier.x - camera.x), int(-camera.y), TILE, self.barrier.h))
        for p in self.platforms:
            p.draw(surface, camera, debug)

    def _draw_themed(self, surface, camera, tileset):
        """Bloques fijos con las piezas del tema. Solo se dibujan las casillas visibles."""
        sw, sh = surface.get_size()
        top = round(self.floor_y - camera.y)
        if top < sh:                                              # fondo oscuro de las zanjas, bajo el nivel del suelo
            surface.fill(THEME_SHADOW.get(self.theme, EARTH_SHADOW), (0, top, sw, sh - top))
        first_c, first_r = int(camera.x // TILE), int(camera.y // TILE)
        for r in range(first_r, first_r + sh // TILE + 2):
            for c in range(first_c, first_c + sw // TILE + 2):
                tile = self.tile_map.get((c, r))
                if tile is None:
                    continue
                piece, variant, left, right = tile
                at = (round(c * TILE - camera.x), round(r * TILE - camera.y))
                surface.blit(tileset[piece][variant], at)
                if left:
                    surface.blit(tileset["borde_izq"][0], at)
                if right:
                    surface.blit(tileset["borde_der"][0], at)
