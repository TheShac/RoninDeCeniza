"""La partida en curso: el nivel y todo lo que vive en él. No sabe de ventanas, menús ni teclado.

Cada cuadro, World.update(dt, intención del jugador) hace avanzar en orden:
  plataformas -> Ronin -> proyectiles y sierras -> combate -> enemigos (y explosiones) -> jefe -> objetos -> cámara
  -> resultado
y devuelve "victory", "defeat" o None. Como no depende de la pantalla, las pruebas usan este mismo bucle."""
from nucleo import settings as S
from graficos.animation import Animator, ENEMY_VARIANTS, load_ronin_animations, load_enemy_animations
from mundo.camera import Camera
from mundo.combat import apply_blast, rects_overlap, resolve_combat, resolve_hazards
from mundo.effects import Effects
from personajes.enemy import ENEMY_CLASSES
from objetos.hazard import Saw
from objetos.pickup import PICKUP_CHARS
from jefes.oni import Oni
from nucleo.physics import overlaps
from personajes.player import Player
from jefes.samurai import Samurai

BOSSES = {"samurai": Samurai, "oni": Oni}      # ;jefe= del mapa -> clase (settings.BOSS_KINDS)


class Assets:
    """Imágenes de los personajes, cargadas una sola vez. Vacío (como en las pruebas) se dibujan figuras simples."""

    def __init__(self, ronin=None, enemies=None, bosses=None):
        self.ronin = ronin
        self.enemies = enemies or {}
        self.bosses = bosses or {}

    @classmethod
    def load(cls):
        return cls(load_ronin_animations(),
                   {(k, v): load_enemy_animations(k, v) for k, vs in ENEMY_VARIANTS.items() for v in vs},
                   {kind: boss.load_images() for kind, boss in BOSSES.items()})


class World:
    def __init__(self, level, assets=None):
        self.level = level
        self.assets = assets or Assets()
        self.player = Player(*level.spawn)
        if self.assets.ronin:
            self.player.animator = Animator(self.assets.ronin)
        self.enemies = [ENEMY_CLASSES[k](v, x, y, self.assets.enemies.get((k, v))) for k, v, x, y in level.enemy_spawns]
        self.projectiles = []
        self.saws = [Saw(cx, cy, r, (dx, dy), v) for cx, cy, r, dx, dy, v in level.saw_specs]
        self.pickups = [PICKUP_CHARS[ch](x, y) for ch, x, y in level.pickup_specs]
        self.message = None                   # (título, descripción, s restantes) de una técnica recién aprendida
        self.effects = Effects()
        self.boss = None                      # el jefe, desde que se cruza el torii de un nivel con arena
        self.death_timer = self.level_time = 0.0
        self.victory_text = ""
        self.sounds = []                      # efectos de sonido de este cuadro (los toma el juego)
        self.reflections = []                 # depuración: (punto, v, n, v', es roca, tiempo restante)
        self.pushes = []                      # depuración: (centro, Δv, masa, tiempo restante)
        self.impacts = []                     # depuración: (punto, rapidez, daño, tiempo restante) del corte
        self.camera = Camera(level.width, level.height)
        self.camera.update(*self.player.center, 1.0)          # la cámara empieza ya sobre el Ronin

    # ------------------------------------------------------------------ actualización
    def update(self, dt, inp):
        """Avanza un cuadro. Devuelve "victory", "defeat" o None."""
        player, level = self.player, self.level
        health = {id(e): e.health for e in [player] + self.enemies}        # para saber quién recibió un golpe
        level.update_platforms(dt, [player] + self.enemies)
        player.update(dt, inp, level)
        self.projectiles.extend(player.new_projectiles)
        player.new_projectiles.clear()
        for shot in self.projectiles:
            shot.update(dt, level)
        for saw in self.saws:
            saw.update(dt)
        events = resolve_combat(player, self.enemies, self.projectiles, level.solids)
        events += resolve_hazards(player, self.saws)
        self.effects.update(dt)
        for kind, pos in events:
            if kind == "spark":
                self.effects.spark(pos)
            else:
                self.effects.ring(pos[0], pos[1], S.PLUNGE_RADIUS)
        self._update_enemies(dt)
        if self.boss:
            self._boss_effects()
        self._update_pickups(dt)
        self._feedback(dt, health)
        self.enemies = [e for e in self.enemies if not e.removable]
        self.projectiles = [s for s in self.projectiles if s.alive]
        self.camera.update(*player.center, dt)
        return self._outcome(dt)

    def _update_enemies(self, dt):
        for enemy in self.enemies:
            enemy.update(dt, self.level, self.player)
            self.projectiles.extend(enemy.new_projectiles)         # flechas, ondas y rocas recién lanzadas
            enemy.new_projectiles.clear()
            if enemy.blast:                                        # explosión del hinchado: impulso radial
                blast, enemy.blast = enemy.blast, None
                pushed = apply_blast(blast, self.player, [e for e in self.enemies if e is not enemy])
                self.pushes += [(*p, S.DEBUG_TRACE_TIME) for p in pushed]
                self.effects.ring(blast["x"], blast["y"], blast["radius"])
                self.effects.shake(*S.SHAKE_BLAST)

    def _update_pickups(self, dt):
        """Recoge los objetos que toca el Ronin y hace correr el aviso en pantalla."""
        player = self.player
        if self.message:
            title, text, left = self.message
            self.message = (title, text, left - dt) if left > dt else None
        for item in list(self.pickups):
            item.update(dt)
            if not player.dead and rects_overlap(player.rect, item.rect) and item.apply(player):
                self.pickups.remove(item)
                self.sounds.append(item.sound)
                self.effects.spark((item.x, item.rect[1] + item.rect[3] / 2))
                if item.message:
                    self.message = (*item.message, S.MESSAGE_TIME)

    def _boss_effects(self):
        """Chispas y anillos que dejó el jefe."""
        for kind, (x, y) in self.boss.events:
            if kind == "spark":
                self.effects.spark((x, y))
            else:
                self.effects.ring(x, y, 70.0)
        self.boss.events.clear()
        if self.boss.dead:                                     # sin jefe no quedan peligros en el aire
            self.projectiles = [s for s in self.projectiles if s.friendly]

    def _feedback(self, dt, health):
        """Sonidos, pausa de impacto, temblor y datos de depuración de lo que pasó en este cuadro."""
        player = self.player
        for entity in [player] + self.enemies:
            self.sounds += entity.sounds
            entity.sounds.clear()
        if any(e.health < health.get(id(e), e.health) for e in self.enemies):
            self.sounds.append("golpe")
        if player.health < health[id(player)]:
            self.effects.shake(*S.SHAKE_HURT)
        if "golpe_suelo" in self.sounds:
            self.effects.shake(*S.SHAKE_SLAM)
        for name in self.sounds:
            if name in S.HITSTOP:
                self.effects.hit_stop(S.HITSTOP[name])
        self.reflections = [(*r[:-1], r[-1] - dt) for r in self.reflections if r[-1] - dt > 0]
        self.reflections += [(*r, S.DEBUG_TRACE_TIME) for r in player.reflections]
        player.reflections.clear()
        self.impacts = [(*i[:-1], i[-1] - dt) for i in self.impacts if i[-1] - dt > 0]
        self.impacts += [(*i, S.DEBUG_TRACE_TIME) for i in player.impacts]
        player.impacts.clear()
        self.pushes = [(*p[:-1], p[-1] - dt) for p in self.pushes if p[-1] - dt > 0]

    def _outcome(self, dt):
        if self.player.dead:                      # tras la animación de muerte, pantalla de derrota
            self.death_timer += dt
            return "defeat" if self.death_timer >= S.DEATH_SCREEN_DELAY else None
        if self.boss:
            if not self.boss.dead:
                self.level_time += dt
            elif self.boss.finished:
                self.victory_text = self.boss.victory
                return "victory"
            return None
        self.level_time += dt
        if self.level.goal_reached(self.player.rect):
            if self.level.arena is None:
                self.victory_text = "Cruzaste el torii"
                return "victory"
            self.start_boss()
        return None

    def take_sounds(self):
        """Los efectos de sonido acumulados, sin repetir ninguno, y vacía la lista."""
        names = list(dict.fromkeys(self.sounds))
        self.sounds.clear()
        return names

    # ------------------------------------------------------------------ jefe y ayudas de prueba
    def start_boss(self):
        """Se cruzó el torii de un nivel con jefe: se cierra la arena, la cámara queda fija en ella y cae el jefe."""
        left = self.level.arena
        self.level.close_arena()
        kind = self.level.boss_kind
        self.boss = BOSSES[kind](left + S.BOSS_SPAWN_COL * S.TILE, self.level.goal[1],
                                 (left + S.TILE, self.level.width - S.TILE), self.assets.bosses.get(kind))
        self.enemies, self.projectiles = [self.boss], []
        self.camera.focus_x = left + S.WIDTH / 2
        if S.BOSS_HEAL:
            self.player.health = S.PLAYER_MAX_HEALTH
        self.player.shurikens = max(self.player.shurikens, S.SHURIKEN_START)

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
                    self.enemies.append(cls(variant, x, feet_y, self.assets.enemies.get((kind, variant))))
                    return

    def jump_near_goal(self):
        """Depuración (F5): deja al Ronin unas casillas antes del torii, para probar la meta sin recorrer el nivel.
        No hace nada durante la pelea con el jefe (quedaría fuera de la arena cerrada)."""
        if self.level.goal and self.boss is None:
            gx, gy = self.level.goal
            p = self.player
            p.pos.update(gx - 7 * S.TILE, gy - p.size[1])
            p.vel.update(0, 0)
            self.camera.update(*p.center, 1.0)
