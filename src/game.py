"""Bucle principal: eventos -> actualizar (con dt) -> dibujar.

Qué pantalla se ve (menú, juego, pausa, configuración, victoria o derrota) lo decide menu.Flow; aquí se
ejecutan sus efectos y solo se actualiza el mundo cuando se está jugando."""
import math

import pygame

import menu
import settings as S
import tiles
import ui
from animation import Animator, ENEMY_VARIANTS, load_ronin_animations, load_enemy_animations
from boss import Boss
from oni import Oni
from camera import Camera
from parallax import Parallax
from combat import apply_blast, resolve_combat, resolve_hazards
from hazard import Saw
from config import change_setting, fit, load_config, save_config, setting_label, to_logical, window_size
from controls import jump_pressed, keyboard_aim, mouse_aim
from enemy import ENEMY_CLASSES
from level import Level
from physics import overlaps
from player import Player, InputState


# Mapa de teclas (se puede cambiar aquí). Cada acción admite varias teclas.
BOSSES = {"samurai": Boss, "oni": Oni}      # ;jefe= del mapa -> clase (settings.BOSS_KINDS)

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


class Game:
    def __init__(self):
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
        self.running = True
        self.debug = False
        self.ronin_animations = load_ronin_animations()
        self.last_actions, self.last_actions_time = [], 0.0   # acciones recibidas (diagnóstico de teclas con F1)
        self.enemy_animations = {(k, v): load_enemy_animations(k, v) for k, vs in ENEMY_VARIANTS.items() for v in vs}
        self.boss_images = {kind: cls.load_images() for kind, cls in BOSSES.items()}
        self.boss = None                                     # el jefe, desde que se cruza el torii de un nivel con arena
        self.flow = menu.Flow([(name, file) for name, file in S.LEVELS if (S.LEVELS_DIR / file).exists()])
        self.level = None                                    # se carga al elegirlo en el menú
        self.level_path = None
        self.death_timer = self.level_time = 0.0
        self.title_background = Parallax.load("aldea")       # fondo del menú principal, en movimiento
        self.title_tiles = tiles.load_tileset("aldea")
        self.title_scroll = 0.0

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
        elif key == "parallax" and self.level and self.parallax:
            self.parallax.enabled = self.cfg[key]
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
            self.level = None
        elif kind == "setting":
            self.change_setting(effect[1], effect[2])
        elif kind == "quit":
            self.running = False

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
        self.level = Level(path)
        self.player = Player(*self.level.spawn)
        self.projectiles = []
        self.sparks = []                      # chispas del desvío: (x, y, tiempo restante)
        self.rings = []                       # anillos de explosión: (x, y, radio, tiempo restante)
        self.saws = [Saw(cx, cy, r, (dx, dy), v) for cx, cy, r, dx, dy, v in self.level.saw_specs]
        self.death_timer = self.level_time = 0.0
        self.last_actions, self.last_actions_time = [], 0.0
        self.boss = None
        self.enemies = [ENEMY_CLASSES[k](v, x, y, self.enemy_animations.get((k, v))) for k, v, x, y in self.level.enemy_spawns]
        if self.ronin_animations:
            self.player.animator = Animator(self.ronin_animations)
        self.camera = Camera(self.level.width, self.level.height)
        self.parallax = Parallax.load(self.level.background) if self.level.background else None
        if self.parallax:
            self.parallax.enabled = self.cfg["parallax"]
            if self.level.zone:
                name, start, ramp = self.level.zone
                if self.level.arena is not None:                      # el salón queda al fondo de la arena del jefe
                    anchor = self.level.arena + S.WIDTH / 2
                else:
                    anchor = self.level.goal[0] - S.TEMPLE_HALL_OFFSET if self.level.goal else start + ramp
                self.parallax.add_zone(name, start, ramp, anchor)
        self.camera.update(*self.player.center, 1.0)          # la cámara empieza ya sobre el Ronin

    def start_boss(self):
        """Se cruzó el torii de un nivel con jefe: se cierra la arena, la cámara queda fija en ella y cae el jefe."""
        left = self.level.arena
        self.level.close_arena()
        kind = self.level.boss_kind
        self.boss = BOSSES[kind](left + S.BOSS_SPAWN_COL * S.TILE, self.level.goal[1],
                                 (left + S.TILE, self.level.width - S.TILE), self.boss_images[kind])
        self.enemies, self.projectiles = [self.boss], []
        self.camera.focus_x = left + S.WIDTH / 2
        if S.BOSS_HEAL:
            self.player.health = S.PLAYER_MAX_HEALTH

    def spawn_enemy(self, kind, variant):
        """Modo pruebas: genera un zombi delante del Ronin (o detrás si delante no hay sitio ni suelo)."""
        p = self.player
        cls = ENEMY_CLASSES[kind]
        w, h = cls.SIZE
        for dx in (260, 180, 340):
            for side in (p.facing, -p.facing):
                x = p.center[0] + side * dx
                ground = None                                   # primer suelo que haya debajo del Ronin
                for y in range(int(p.pos.y + p.size[1]), int(p.pos.y + p.size[1]) + 240, 4):
                    ground = next((r for r in self.level.solids if overlaps(x, y, 1, 1, r)), None)
                    if ground:
                        break
                if ground is None:
                    continue
                feet_y = ground.top
                if not any(overlaps(x - w / 2, feet_y - h, w, h, r) for r in self.level.solids):
                    self.enemies.append(cls(variant, x, feet_y, self.enemy_animations.get((kind, variant))))
                    return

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
            self.update(dt, self.read_input(pressed))
        elif not self.flow.in_level:
            self.title_scroll += S.TITLE_SCROLL_SPEED * dt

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
                        self.apply(self.flow.command(MENU_KEYS[event.key]))
                elif event.key == pygame.K_ESCAPE:
                    self.flow.command("back")                              # pausa
                    pressed.clear()
                elif event.key == pygame.K_F1:
                    self.debug = not self.debug
                elif event.key == pygame.K_F4 and self.parallax:           # fondo con / sin parallax (para comparar)
                    self.change_setting("parallax", 1)
                elif event.key == pygame.K_F2 and self.debug:
                    # golpe de prueba: pasa por take_damage, así respeta la invulnerabilidad como uno real
                    self.player.take_damage(self.player.center[0] + self.player.facing * 40)
                elif event.key == pygame.K_F3 and self.debug:
                    self.player.die()             # probar la animación de muerte
                elif event.key == pygame.K_F5 and self.debug:
                    self.jump_near_goal()
                elif event.key in SPAWN_KEYS and self.level.test_mode:
                    self.spawn_enemy(*SPAWN_KEYS[event.key])
                elif event.key == pygame.K_r:
                    self.load_level(self.level_path)
                elif event.key in KEY_ACTION:
                    pressed.add(KEY_ACTION[event.key])
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.window_size = (event.w, event.h)         # recuerda el tamaño para volver de pantalla completa
            elif event.type == pygame.MOUSEMOTION and self.flow.state != menu.PLAYING:
                self.flow.hover(self.menu_index(event.pos))
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.flow.state != menu.PLAYING:
                    if event.button in (1, 3):
                        self.apply(self.flow.click(self.menu_index(event.pos), 1 if event.button == 1 else -1))
                elif event.button == 1:
                    pressed.add("attack")
                elif event.button == 3:
                    pressed.add("parry")
                    pressed.add("parry_mouse")        # con el mouse, el desvío devuelve hacia el cursor
        if pressed:
            self.last_actions, self.last_actions_time = sorted(pressed), 1.5
        return pressed

    def menu_index(self, window_pos):
        """Opción del menú bajo el mouse (posición en la ventana), o None."""
        return menu.index_at(to_logical(window_pos, self.view_scale, self.view_offset), self.flow.rects)

    def jump_near_goal(self):
        """Debug (F5): deja al Ronin unas casillas antes del torii, para probar la meta sin recorrer el nivel."""
        if self.level.goal:
            gx, gy = self.level.goal
            p = self.player
            p.pos.update(gx - 7 * S.TILE, gy - p.size[1])
            p.vel.update(0, 0)
            self.camera.update(*p.center, 1.0)

    def read_input(self, pressed):
        keys = pygame.key.get_pressed()

        def held(action):
            return any(keys[k] for k in KEYMAP[action])

        move_x = int(held("right")) - int(held("left"))
        up, down = held("up"), held("down")
        aim = None
        if "parry_mouse" in pressed:                          # clic derecho: hacia el cursor (el mouse no gira al Ronin)
            mx, my = to_logical(pygame.mouse.get_pos(), self.view_scale, self.view_offset)
            aim = mouse_aim(self.player.slash_origin, (mx + self.camera.x, my + self.camera.y))
        elif "parry" in pressed:                              # tecla K: hacia donde indiquen las teclas WASD
            aim = keyboard_aim(move_x, up, down)
        return InputState(
            move_x=move_x, jump_pressed=jump_pressed(pressed), jump_held=bool(held("jump") or up),
            crouch=bool(down),
            attack_pressed="attack" in pressed, parry_pressed="parry" in pressed,
            throw_pressed="throw" in pressed, dash_pressed="dash" in pressed, dash_up=bool(up), aim=aim)

    def update(self, dt, inp):
        self.last_actions_time = max(0.0, self.last_actions_time - dt)
        self.level.update_platforms(dt, [self.player] + self.enemies)
        self.player.update(dt, inp, self.level)
        self.projectiles.extend(self.player.new_projectiles)
        self.player.new_projectiles.clear()
        for shot in self.projectiles:
            shot.update(dt, self.level)
        for saw in self.saws:
            saw.update(dt)
        events = resolve_combat(self.player, self.enemies, self.projectiles, self.level.solids)
        events += resolve_hazards(self.player, self.saws)
        self.sparks = [(x, y, t - dt) for x, y, t in self.sparks if t - dt > 0]
        self.sparks += [(pos[0], pos[1], 0.15) for kind, pos in events if kind == "spark"]
        for enemy in self.enemies:
            enemy.update(dt, self.level, self.player)
            self.projectiles.extend(enemy.new_projectiles)         # flechas recién disparadas
            enemy.new_projectiles.clear()
            if enemy.blast:                                        # explosión del hinchado: impulso radial
                blast, enemy.blast = enemy.blast, None
                apply_blast(blast, self.player, [e for e in self.enemies if e is not enemy])
                self.rings.append((blast["x"], blast["y"], blast["radius"], S.BLAST_RING_TIME))
        if self.boss:                                              # chispas y anillos que dejó el jefe
            for kind, (x, y) in self.boss.events:
                if kind == "spark":
                    self.sparks.append((x, y, 0.15))
                else:
                    self.rings.append((x, y, 70.0, S.BLAST_RING_TIME))
            self.boss.events.clear()
            if self.boss.dead:                                     # sin jefe no quedan peligros en el aire
                self.projectiles = [s for s in self.projectiles if s.friendly]
        self.rings = [(x, y, r, t - dt) for x, y, r, t in self.rings if t - dt > 0]
        self.enemies = [e for e in self.enemies if not e.removable]
        self.projectiles = [s for s in self.projectiles if s.alive]
        cx, cy = self.player.center
        self.camera.update(cx, cy, dt)
        if self.player.dead:                      # tras la animación de muerte, pantalla de derrota
            self.death_timer += dt
            if self.death_timer >= S.DEATH_SCREEN_DELAY:
                self.flow.player_died()
        elif self.boss:
            if not self.boss.dead:
                self.level_time += dt
            elif self.boss.finished:
                self.flow.finish_level(self.level_time, self.boss.victory)
        else:
            self.level_time += dt
            if self.level.goal_reached(self.player.rect):
                if self.level.arena is None:
                    self.flow.finish_level(self.level_time)
                else:
                    self.start_boss()

    # ----------------------------------------------------------------- dibujo
    def draw(self):
        if self.flow.in_level:
            self.draw_world()
            self.draw_hud()
            if self.debug:
                self.draw_debug()
        else:
            self.draw_title_background()
        if self.flow.state != menu.PLAYING:
            values = {key: setting_label(self.cfg, key) for key, _ in menu.SETTING_LABELS}
            ui.draw_menu(self.screen, self.flow, self.fonts, values)
        self.present()

    def draw_title_background(self):
        """Fondo del menú principal: la aldea desplazándose (se ve el parallax) sobre una franja de suelo."""
        self.title_background.enabled = self.cfg["parallax"]
        self.title_background.draw(self.screen, self.title_scroll, 0)
        floor = 15 * S.TILE
        if self.title_tiles:
            first = int(self.title_scroll // S.TILE)
            for i in range(S.WIDTH // S.TILE + 2):
                x = round((first + i) * S.TILE - self.title_scroll)
                for k, piece in enumerate(("tierra_sup", "tierra")):
                    variants = self.title_tiles[piece]
                    self.screen.blit(variants[(first + i) % len(variants)], (x, floor + k * S.TILE))
        else:
            self.screen.fill(S.INK, (0, floor, S.WIDTH, S.HEIGHT - floor))

    def draw_world(self):
        if self.parallax:
            self.parallax.draw(self.screen, self.camera.x, self.camera.y)
        else:
            self.screen.fill(S.PAPER)
        self.level.draw(self.screen, self.camera, self.debug)
        self.level.draw_goal(self.screen, self.camera)
        for sx, sy, text in self.level.signs:
            ui.draw_sign(self.screen, self.font, text.split("|"), int(sx - self.camera.x), int(sy - self.camera.y))
        for saw in self.saws:
            saw.draw(self.screen, self.camera, self.debug)
        for enemy in self.enemies:
            enemy.draw(self.screen, self.camera)
        self.player.draw(self.screen, self.camera)
        for shot in self.projectiles:
            shot.draw(self.screen, self.camera)
        for x, y, t in self.sparks:                                # chispa del desvío: estrella que se achica
            r = 6 + 22 * t / 0.15
            cx, cy = x - self.camera.x, y - self.camera.y
            pygame.draw.polygon(self.screen, S.PAPER, [(cx + r * math.cos(k * math.pi / 4) * (1 if k % 2 == 0 else 0.35),
                                                        cy + r * math.sin(k * math.pi / 4) * (1 if k % 2 == 0 else 0.35))
                                                       for k in range(8)])
            pygame.draw.circle(self.screen, S.RED, (round(cx), round(cy)), 4)
        for x, y, r, t in self.rings:                              # anillo de la explosión: se expande y se apaga
            p = 1.0 - t / S.BLAST_RING_TIME
            radius = max(2, round(r * p ** 0.5))
            pygame.draw.circle(self.screen, S.RED, (round(x - self.camera.x), round(y - self.camera.y)), radius,
                               max(1, round(6 * (1 - p))))

    def draw_text(self, text, x, y, color=S.GREY):
        self.screen.blit(self.font.render(text, True, color), (x, y))

    def draw_outlined(self, text, x, y, color=S.INK):
        """Texto con borde claro: se lee igual sobre el cielo de la aldea que sobre el cielo nocturno."""
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
            self.draw_text(text, x + dx, y + dy, S.PAPER)
        self.draw_text(text, x, y, color)

    def draw_hearts(self):
        size = 22
        for i in range(S.PLAYER_MAX_HEALTH):
            x = S.WIDTH - 14 - (S.PLAYER_MAX_HEALTH - i) * (size + 4)
            full = i < self.player.health
            color = S.RED if full else (206, 198, 182)
            pygame.draw.circle(self.screen, color, (x + size * 0.28, 16 + size * 0.3), size * 0.28)
            pygame.draw.circle(self.screen, color, (x + size * 0.72, 16 + size * 0.3), size * 0.28)
            pygame.draw.polygon(self.screen, color, [(x + 1, 16 + size * 0.4), (x + size - 1, 16 + size * 0.4),
                                                     (x + size * 0.5, 16 + size * 0.95)])

    def draw_boss_bar(self):
        """Nombre y vida del jefe, abajo al centro; la marca del medio es donde empieza la fase 2."""
        w, x, y = 520, (S.WIDTH - 520) // 2, S.HEIGHT - 24
        pygame.draw.rect(self.screen, S.INK, (x - 6, y - 24, w + 12, 42))
        name = self.font.render(self.boss.name, True, S.PAPER)
        self.screen.blit(name, ((S.WIDTH - name.get_width()) // 2, y - 20))
        pygame.draw.rect(self.screen, S.GREY, (x, y, w, 12))
        pygame.draw.rect(self.screen, S.RED, (x, y, round(w * self.boss.health / self.boss.max_health), 12))
        pygame.draw.line(self.screen, S.PAPER, (x + w // 2, y - 2), (x + w // 2, y + 13), 2)

    def draw_hud(self):
        self.draw_hearts()
        if self.flow.state != menu.PLAYING:                       # bajo un menú solo quedan los corazones
            return
        if self.boss:
            self.draw_boss_bar()
        if self.cfg["ayuda"] and self.level.show_help:
            self.draw_outlined("A/D mover | W saltar | S agacharse | Shift dash (con W + A/D: en diagonal) | Esc pausa",
                               10, 8)
            self.draw_outlined("Clic izq o J tajo | Clic der (hacia el cursor) o K desvío | E shuriken | F1 debug | R reiniciar",
                               10, 26)
        if self.level.test_mode and self.cfg["ayuda"]:
            self.draw_outlined("MODO PRUEBAS: 1-2 caminantes | 3-4 corredores | 5-6 arqueros | 7 hinchado", 10, 44, S.RED)

    def draw_debug(self):
        p, cam = self.player, self.camera
        x, y, w, h = p.rect
        # hitbox y vector de velocidad
        pygame.draw.rect(self.screen, S.GREEN, (int(x - cam.x), int(y - cam.y), w, h), 1)
        cx, cy = p.center
        start = (cx - cam.x, cy - cam.y)
        end = (start[0] + p.vel.x * 0.2, start[1] + p.vel.y * 0.2)
        pygame.draw.line(self.screen, S.RED, start, end, 2)
        zx, zy, zw, zh = p.parry_zone                # zona de la hoja y dirección del desvío
        pygame.draw.rect(self.screen, S.GREY, (int(zx - cam.x), int(zy - cam.y), zw, zh), 1)
        if p.action == "parry":
            ox, oy = p.slash_origin
            pygame.draw.line(self.screen, S.GREEN, (ox - cam.x, oy - cam.y),
                             (ox - cam.x + p.parry_aim[0] * 80, oy - cam.y + p.parry_aim[1] * 80), 2)
        for saw in self.saws:                        # movimiento rotacional: omega y velocidad tangencial v = omega * r
            self.draw_text(f"w={saw.omega:.0f} rad/s  v={saw.tangential_speed:.0f} px/s",
                           int(saw.pos.x - cam.x) - 50, int(saw.pos.y - cam.y) - saw.radius - 16, S.RED)
        for e in self.enemies:                       # hitbox y estado de cada enemigo
            ex, ey, ew, eh = e.rect
            pygame.draw.rect(self.screen, S.RED, (int(ex - cam.x), int(ey - cam.y), ew, eh), 1)
            self.draw_text(e.state, int(ex - cam.x), int(ey - cam.y) - 14, S.RED)
            if e.state == "inflate":                       # radio de la explosión que viene
                pygame.draw.circle(self.screen, S.RED, (round(e.center[0] - cam.x), round(e.center[1] - cam.y)),
                                   round(S.BLAST_RADIUS), 1)
        if isinstance(self.boss, Oni):                # el garrote como segmento que gira: theta, omega y v = omega * r
            hand, tip = self.boss.club_segment(*self.boss.club())
            pygame.draw.line(self.screen, S.GREEN, (hand[0] - cam.x, hand[1] - cam.y),
                             (tip[0] - cam.x, tip[1] - cam.y), 2)
        keys = pygame.key.get_pressed()
        mantenidas = sorted({pygame.key.name(k).upper() for ks in KEYMAP.values() for k in ks if keys[k]})
        recibidas = ", ".join(self.last_actions) if self.last_actions_time > 0 else "-"
        lines = [
            f"teclas mantenidas: {' '.join(mantenidas) or '-'}   acciones recibidas: {recibidas}",
            f"FPS {self.clock.get_fps():.0f}",
            f"pos ({p.pos.x:.0f}, {p.pos.y:.0f})",
            f"vel ({p.vel.x:.0f}, {p.vel.y:.0f}) px/s",
            f"estado: {p.state}   vida: {p.health}   suelo: {p.on_ground}   agachado: {p.crouching}   shurikens: {len(self.projectiles)}   enemigos: {len(self.enemies)}",
            f"g = {self.level.gravity:.0f}   grip = {self.level.grip}   (F2 golpe de prueba, F3 muerte, F5 ir a la meta)",
        ]
        if isinstance(self.boss, Oni):
            lines += self.boss.debug_lines()
        for i, line in enumerate(lines):
            self.draw_text(line, 10, 70 + i * 18, S.INK)
