"""Bucle principal: eventos -> actualizar (con dt) -> dibujar.

Game se ocupa de la ventana, el teclado, el mouse, los menús y el sonido. La partida en sí está en world.World y su
dibujo en world_view, hud y debug_view. Qué pantalla se ve (menú, juego, pausa, configuración, victoria o derrota) lo
decide menu.Flow; aquí se ejecutan sus efectos y solo se actualiza el mundo cuando se está jugando."""
import pygame

from interfaz import menu
from nucleo import settings as S
from juego import sound
from graficos import tiles
from graficos.story_view import StoryView, draw_floor
from interfaz import story, ui
from juego.config import change_setting, fit, load_config, save_config, setting_label, to_logical, window_size
from juego.controls import jump_pressed, keyboard_aim, mouse_aim
from graficos.debug_view import DebugView
from interfaz.hud import draw_help, draw_hud
from mundo.level import Level
from graficos.parallax import Parallax
from personajes.player import InputState
from mundo.world import Assets, World
from graficos.world_view import draw_world


# Mapa de teclas (se puede cambiar aquí). Cada acción admite varias teclas.
KEYMAP = {
    "left": (pygame.K_a, pygame.K_LEFT),
    "right": (pygame.K_d, pygame.K_RIGHT),
    "up": (pygame.K_w, pygame.K_UP),               # salta; con K es la dirección "arriba" del desvío
    "down": (pygame.K_s, pygame.K_DOWN),           # agacharse; con K es la dirección "abajo" del desvío
    "jump": (pygame.K_SPACE,),
    "attack": (pygame.K_j,),
    "parry": (pygame.K_k,),
    "throw": (pygame.K_e,),
    "dash": (pygame.K_LSHIFT, pygame.K_RSHIFT),
}
# tecla -> acción que se envía al pulsarla (el movimiento lateral y agacharse se leen aparte, manteniendo la tecla)
KEY_ACTION = {key: action for action, keys in KEYMAP.items()
              if action in ("up", "jump", "attack", "parry", "throw", "dash") for key in keys}

# Teclas de los menús -> orden para menu.Flow
MENU_KEYS = {
    pygame.K_w: "up", pygame.K_UP: "up", pygame.K_s: "down", pygame.K_DOWN: "down",
    pygame.K_a: "left", pygame.K_LEFT: "left", pygame.K_d: "right", pygame.K_RIGHT: "right",
    pygame.K_RETURN: "accept", pygame.K_KP_ENTER: "accept", pygame.K_SPACE: "accept", pygame.K_j: "accept",
    pygame.K_ESCAPE: "back",
}

# Modo pruebas: tecla -> (tipo, variante)
SPAWN_KEYS = {
    pygame.K_1: ("caminante", "aldeano"),
    pygame.K_2: ("caminante", "samurai"),
    pygame.K_3: ("corredor", "campesino"),
    pygame.K_4: ("corredor", "ashigaru"),
    pygame.K_5: ("arquero", "cazador"),
    pygame.K_6: ("arquero", "kyudoka"),
    pygame.K_7: ("hinchado", "sumo"),
}

# La ventana dejó de estar activa: el juego se pausa solo
AWAY_EVENTS = (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED)


class Game:
    def __init__(self):
        sound.prepare()
        pygame.init()
        self.config_path = S.BASE_DIR / "config.json"
        self.cfg = load_config(self.config_path)
        try:
            self.desktop = pygame.display.get_desktop_sizes()[0]
        except (AttributeError, IndexError, pygame.error):
            self.desktop = (S.WIDTH, S.HEIGHT)
        self.window_size = window_size(self.cfg, self.desktop)   # tamaño de la ventana (configurable)
        self.fullscreen = bool(self.cfg["pantalla_completa"])
        self._open_window()
        self.screen = pygame.Surface((S.WIDTH, S.HEIGHT))    # lienzo lógico: se escala a la ventana al presentar
        self.view_scale, self.view_offset = 1.0, (0, 0)
        pygame.display.set_caption("Ronin de Ceniza")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 22)
        self.fonts = ui.Fonts()
        self.debug_view = DebugView(self.font)
        self.sounds = sound.SoundBank(self.cfg["volumen_efectos"], self.cfg["volumen_musica"])
        self.assets = Assets.load()
        self.running = True
        self.debug = False
        self.last_actions, self.last_actions_time = [], 0.0   # acciones recibidas (diagnóstico de teclas con F1)
        self.pending = set()                                  # pulsaciones hechas durante una pausa de impacto
        self.flow = menu.Flow(self.existing(S.MENU_LEVELS),
                              campaign=[f for f in S.CAMPAIGN if (S.LEVELS_DIR / f).exists()],
                              practice=self.existing(S.PRACTICE_LEVELS))
        self.story_view = StoryView()
        self.world = None                                    # la partida: se crea al elegir un nivel en el menú
        self.parallax = None
        self.level_path = None
        self.title_background = Parallax.load("aldea")       # fondo del menú principal, en movimiento
        self.title_tiles = tiles.load_tileset("aldea")
        self.title_scroll = 0.0

    @staticmethod
    def existing(maps):
        """Los (nombre, archivo) de `maps` cuyo archivo está en levels/."""
        return [(name, file) for name, file in maps if (S.LEVELS_DIR / file).exists()]

    def _open_window(self):
        if self.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            pygame.display.set_mode(self.window_size, pygame.RESIZABLE)

    def change_setting(self, key, step):
        """Cambia un ajuste del menú, lo aplica y lo guarda en config.json."""
        self.cfg = change_setting(self.cfg, key, step)
        if key == "pantalla_completa":
            self.fullscreen = self.cfg[key]
            self._open_window()
        elif key == "tamano":
            self.window_size = window_size(self.cfg, self.desktop)
            if not self.fullscreen:
                self._open_window()
        elif key == "parallax" and self.parallax:
            self.parallax.enabled = self.cfg[key]
        elif key == "volumen_efectos":
            self.sounds.set_effects_volume(self.cfg[key])
        elif key == "volumen_musica":
            self.sounds.set_music_volume(self.cfg[key])
        save_config(self.config_path, self.cfg)

    def apply(self, effect):
        """Ejecuta un efecto devuelto por menu.Flow."""
        if effect is None:
            return
        kind = effect[0]
        if kind == "load":
            self.load_level(S.LEVELS_DIR / effect[1])
        elif kind == "restart":
            self.load_level(self.level_path)
        elif kind == "menu":
            self.world = self.parallax = None
        elif kind == "setting":
            self.change_setting(effect[1], effect[2])
        elif kind == "quit":
            self.running = False

    def menu_action(self, action, *args):
        """Pasa una orden a menu.Flow, ejecuta su efecto y suena si cambió algo."""
        before = (self.flow.state, self.flow.selected, self.flow.page)
        effect = action(*args)
        changed = (self.flow.state, self.flow.selected, self.flow.page) != before
        self.apply(effect)
        if effect or self.flow.state != before[0]:
            self.sounds.play("menu_aceptar")
        elif changed:
            self.sounds.play("menu_mover")

    def present(self):
        """Escala el lienzo lógico a la ventana (manteniendo la proporción, centrado) y lo muestra."""
        window = pygame.display.get_surface()
        scale, size, offset = fit(window.get_size(), (S.WIDTH, S.HEIGHT))
        self.view_scale, self.view_offset = scale, offset
        window.fill(S.INK)                                   # barras si la proporción no coincide
        if size == (S.WIDTH, S.HEIGHT):
            window.blit(self.screen, offset)
        else:
            window.blit(pygame.transform.smoothscale(self.screen, size), offset)
        pygame.display.flip()

    def load_level(self, path):
        self.level_path = path
        level = Level(path)
        self.world = World(level, self.assets)
        self.prepare_mode(path.name)
        self.parallax = Parallax.for_level(level)
        if self.parallax:
            self.parallax.enabled = self.cfg["parallax"]
        self.last_actions, self.last_actions_time = [], 0.0
        self.pending.clear()

    def prepare_mode(self, file):
        """Ajusta la partida recién cargada según se juegue en la historia o en práctica."""
        player = self.world.player
        if self.flow.mode == menu.STORY_MODE:
            player.techniques = set(self.flow.carried)       # lo aprendido en los capítulos anteriores
        elif self.flow.mode == menu.PRACTICE_MODE and file in S.CAMPAIGN:
            self.world.level.test_mode = True                # zombis a pedido y shuriken sin límite
            player.techniques = set(S.TECHNIQUES)

    # ------------------------------------------------------------------ bucle
    def run(self):
        while self.running:
            dt = min(self.clock.tick(S.FPS) / 1000.0, S.MAX_DT)   # delta time en segundos
            pressed = self.handle_events()
            self.step(dt, pressed)
            self.draw()
        pygame.quit()

    def step(self, dt, pressed):
        """Avanza un cuadro: el mundo solo se mueve mientras se está jugando (en pausa queda congelado)."""
        self.flow.update(dt)
        if self.flow.state == menu.PLAYING:
            self.update(dt, pressed)
        else:
            self.pending.clear()
            if not self.flow.in_level:
                self.title_scroll += S.TITLE_SCROLL_SPEED * dt
        self.sounds.music(self.music_track())

    def music_track(self):
        """La música que corresponde a la pantalla y a la partida actuales."""
        if self.world is None:
            return sound.music_track(self.flow.state)
        return sound.music_track(self.flow.state, self.world.level.theme, self.world.boss is not None, in_level=True)

    def update(self, dt, pressed):
        self.last_actions_time = max(0.0, self.last_actions_time - dt)
        self.pending |= pressed
        if self.world.effects.consume_freeze(dt):      # pausa de impacto: lo pulsado se guarda para después
            return
        outcome = self.world.update(dt, self.read_input(self.pending))
        self.pending.clear()
        self.sounds.play_all(self.world.take_sounds())
        if outcome == "defeat":
            self.flow.player_died()
            self.sounds.play("derrota")
        elif outcome == "victory":
            self.flow.finish_level(self.world.level_time, self.world.victory_text, self.world.player.techniques)
            self.sounds.play("victoria")

    def handle_events(self):
        """Devuelve el conjunto de acciones pulsadas en este frame (salto, ataque, etc.)."""
        pressed = set()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.change_setting("pantalla_completa", 1)
                elif self.flow.state != menu.PLAYING:                      # en un menú, las teclas lo manejan
                    if event.key in MENU_KEYS:
                        self.menu_action(self.flow.command, MENU_KEYS[event.key])
                elif event.key == pygame.K_ESCAPE:
                    self.pause()
                    pressed.clear()
                elif event.key == pygame.K_F1:
                    self.debug = not self.debug
                elif event.key == pygame.K_F4 and self.parallax:           # fondo con / sin parallax (para comparar)
                    self.change_setting("parallax", 1)
                elif self.debug and self.debug_key(event.key):
                    pass
                elif event.key in SPAWN_KEYS and self.world.level.test_mode:
                    self.world.spawn_enemy(*SPAWN_KEYS[event.key])
                elif event.key in KEY_ACTION:
                    pressed.add(KEY_ACTION[event.key])
            elif event.type in AWAY_EVENTS:
                if self.flow.state == menu.PLAYING:
                    self.pause()
                    pressed.clear()
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.window_size = (event.w, event.h)         # recuerda el tamaño para volver de pantalla completa
            elif event.type == pygame.MOUSEMOTION and self.flow.state != menu.PLAYING:
                self.menu_action(self.flow.hover, self.menu_index(event.pos))
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.flow.state != menu.PLAYING:
                    if event.button in (1, 3):
                        self.menu_action(self.flow.click, self.menu_index(event.pos), 1 if event.button == 1 else -1)
                elif event.button == 1:
                    pressed.add("attack")
                elif event.button == 3:
                    pressed.add("parry")
                    pressed.add("parry_mouse")        # con el mouse, el desvío devuelve hacia el cursor
        if pressed:
            self.last_actions, self.last_actions_time = sorted(pressed), 1.5
        return pressed

    def pause(self):
        self.flow.command("back")
        self.pending.clear()

    def debug_key(self, key):
        """Teclas que solo funcionan con la depuración (F1) activa. Devuelve True si usó la tecla."""
        player = self.world.player
        if key == pygame.K_F2:                  # golpe de prueba: pasa por take_damage, respeta la invulnerabilidad
            player.take_damage(player.center[0] + player.facing * 40)
        elif key == pygame.K_F3:
            player.die()                        # probar la animación de muerte
        elif key == pygame.K_F5:
            self.world.jump_near_goal()
        elif key == pygame.K_F6:                # todas las técnicas y shuriken, para probar y para la demostración
            player.techniques.update(S.TECHNIQUES)
            player.shurikens = S.SHURIKEN_MAX
        elif key == pygame.K_r:                 # reiniciar sin pasar por la pausa (jugando, un roce borraría el avance)
            self.load_level(self.level_path)
        else:
            return False
        return True

    def menu_index(self, window_pos):
        """Opción del menú bajo el mouse (posición en la ventana), o None."""
        return menu.index_at(to_logical(window_pos, self.view_scale, self.view_offset), self.flow.rects)

    def read_input(self, pressed):
        keys = pygame.key.get_pressed()

        def held(action):
            return any(keys[k] for k in KEYMAP[action])

        move_x = int(held("right")) - int(held("left"))
        up, down = held("up"), held("down")
        aim = None
        if "parry_mouse" in pressed:                          # clic derecho: hacia el cursor (el mouse no gira al Ronin)
            mx, my = to_logical(pygame.mouse.get_pos(), self.view_scale, self.view_offset)
            camera = self.world.camera
            aim = mouse_aim(self.world.player.slash_origin, (mx + camera.x, my + camera.y))
        elif "parry" in pressed:                              # tecla K: hacia donde indiquen las teclas WASD
            aim = keyboard_aim(move_x, up, down)
        return InputState(
            move_x=move_x, jump_pressed=jump_pressed(pressed), jump_held=bool(held("jump") or up),
            crouch=bool(down),
            attack_pressed="attack" in pressed, parry_pressed="parry" in pressed,
            throw_pressed="throw" in pressed, dash_pressed="dash" in pressed, dash_up=bool(up), aim=aim)

    # ----------------------------------------------------------------- dibujo
    def draw(self):
        playing = self.flow.state == menu.PLAYING
        if self.flow.state == menu.STORY:
            self.draw_story()
        else:
            if self.flow.in_level:
                draw_world(self.screen, self.world, self.parallax, self.font, self.debug)
                draw_hud(self.screen, self.font, self.world, self.cfg["ayuda"], playing)
                if self.debug:
                    self.debug_view.draw(self.screen, self.world, self.input_lines())
            else:
                self.draw_title_background()
            if not playing:
                values = {key: setting_label(self.cfg, key) for key, _ in menu.SETTING_LABELS}
                ui.draw_menu(self.screen, self.flow, self.fonts, values)
            if self.flow.state == menu.PAUSED and self.cfg["ayuda"]:      # en pausa se recuerdan los controles
                draw_help(self.screen, self.font, self.world.level)
        self.present()

    def draw_story(self):
        """Escena de la historia: su fondo (en el final, el faro que se enciende) y la página de texto."""
        flow, light = self.flow, 0.0
        if flow.scene is story.ENDING and flow.page >= story.LIGHTHOUSE_PAGE:
            started = flow.page == story.LIGHTHOUSE_PAGE
            light = min(1.0, flow.page_time / S.LIGHTHOUSE_TIME) if started else 1.0
        self.story_view.draw(self.screen, flow.scene.background, self.title_scroll, light)
        ui.draw_story(self.screen, flow, self.fonts)

    def input_lines(self):
        """Líneas de la depuración sobre el teclado y el rendimiento."""
        keys = pygame.key.get_pressed()
        held = sorted({pygame.key.name(k).upper() for ks in KEYMAP.values() for k in ks if keys[k]})
        received = ", ".join(self.last_actions) if self.last_actions_time > 0 else "-"
        return [f"teclas mantenidas: {' '.join(held) or '-'}   acciones recibidas: {received}",
                f"FPS {self.clock.get_fps():.0f}"]

    def draw_title_background(self):
        """Fondo del menú principal: la aldea desplazándose (se ve el parallax) sobre una franja de suelo."""
        self.title_background.enabled = self.cfg["parallax"]
        self.title_background.draw(self.screen, self.title_scroll, 0)
        draw_floor(self.screen, self.title_tiles, self.title_scroll)
