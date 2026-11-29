"""Vista de depuración (F1): hace visible la física y las matemáticas del juego.

  amarillo  velocidad (v) del Ronin, de los proyectiles y de las plataformas
  verde     direcciones: desvío, sector del tajo, garrote del Oni y velocidad de salida v'
  rojo      cajas de golpe, radios de explosión y normal n de la hoja
  celeste   impulso de la última explosión: Δv = J / masa
"""
import math

import pygame

from nucleo import settings as S
from jefes.oni import Oni
from jefes.samurai import Samurai

VEL, DIR, HIT, PUSH = (250, 205, 60), (70, 230, 110), (245, 80, 70), (90, 210, 245)
VEL_SCALE = 0.2           # segundos: la flecha de velocidad muestra cuánto avanzaría en ese tiempo


def arrow(surface, color, start, end, width=2):
    """Vector dibujado como flecha."""
    pygame.draw.line(surface, color, start, end, width)
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if length < 4:
        return
    ux, uy = dx / length, dy / length
    pygame.draw.polygon(surface, color, [end, (end[0] - 7 * ux - 4 * uy, end[1] - 7 * uy + 4 * ux),
                                         (end[0] - 7 * ux + 4 * uy, end[1] - 7 * uy - 4 * ux)])


def sector_points(origin, facing, reach, arc, steps=12):
    """Contorno de un sector circular de `arc` grados que mira hacia `facing` (el área de un tajo)."""
    half = math.radians(arc / 2)
    points = [origin]
    for k in range(steps + 1):
        a = -half + 2 * half * k / steps
        points.append((origin[0] + facing * reach * math.cos(a), origin[1] + reach * math.sin(a)))
    return points


def plunge_lines(speed, damage, mass):
    """El último corte descendente con sus números: energía cinética y daño."""
    return [f"picada: v = {speed:.0f} px/s   Ec = 1/2 m v^2 = {mass * speed * speed / 2:.0f}",
            f"daño = 1 + (v / {S.PLUNGE_REF_SPEED:.0f})^2, sin decimales, máximo {S.PLUNGE_MAX_DAMAGE}  ->  {damage}"]


def reflection_lines(reflection):
    """El último desvío con sus números, para explicar la ley de reflexión."""
    _, (vx, vy), (nx, ny), (ax, ay), is_rock, _ = reflection
    lines = [f"desvio: v = ({vx:.0f}, {vy:.0f})   normal de la hoja n = ({nx:.2f}, {ny:.2f})"]
    if is_rock:
        lines.append(f"roca: sale hacia el Oni con un tiro parabolico, v' = ({ax:.0f}, {ay:.0f})")
    else:
        lines.append(f"v' = {S.PARRY_SPEED_BONUS:g} * (v - 2 (v . n) n) = ({ax:.0f}, {ay:.0f})")
    return lines


class DebugView:
    def __init__(self, font):
        self.font = font

    def label(self, screen, text, x, y, color=S.PAPER):
        """Texto sobre una franja oscura, para que se lea con cualquier fondo."""
        image = self.font.render(text, True, color)
        back = pygame.Surface((image.get_width() + 6, image.get_height() + 2), pygame.SRCALPHA)
        back.fill((14, 12, 16, 185))
        screen.blit(back, (round(x) - 3, round(y) - 1))
        screen.blit(image, (round(x), round(y)))

    def draw(self, screen, world, lines):
        """`lines`: datos generales (teclas, FPS) que van en el panel junto con los de la partida."""
        cam = world.camera

        def at(point):
            return (point[0] - cam.x, point[1] - cam.y)

        self._player(screen, world.player, at)
        self._projectiles(screen, world, at)
        self._saws(screen, world, at)
        self._enemies(screen, world, at)
        self._reflections(screen, world, at)
        self._pushes(screen, world, at)
        self._plunge(screen, world, at)
        self._panel(screen, world, lines)

    def _box(self, screen, color, rect, at):
        x, y, w, h = rect
        pygame.draw.rect(screen, color, (*map(int, at((x, y))), w, h), 1)

    def _player(self, screen, p, at):
        self._box(screen, DIR, p.rect, at)
        arrow(screen, VEL, at(p.center), at((p.center[0] + p.vel.x * VEL_SCALE, p.center[1] + p.vel.y * VEL_SCALE)))
        self._box(screen, S.GREY, p.parry_zone, at)            # zona de la hoja
        sector = [at(q) for q in sector_points(p.slash_origin, p.facing, S.SLASH_REACH, S.SLASH_ARC)]
        pygame.draw.polygon(screen, HIT if p.slash_active else S.GREY, sector, 3 if p.slash_active else 1)
        if p.action == "parry":
            ox, oy = p.slash_origin
            arrow(screen, DIR, at((ox, oy)), at((ox + p.parry_aim[0] * 80, oy + p.parry_aim[1] * 80)))

    def _projectiles(self, screen, world, at):
        for shot in world.projectiles:
            self._box(screen, DIR if shot.friendly else HIT, shot.rect, at)
            x, y = shot.pos.x, shot.pos.y
            end = (x + shot.vel.x * VEL_SCALE, y + shot.vel.y * VEL_SCALE)
            arrow(screen, VEL, at((x, y)), at(end))
            tx, ty = at(end)
            self.label(screen, f"|v|={math.hypot(shot.vel.x, shot.vel.y):.0f}", tx + 4, ty - 8, VEL)

    def _saws(self, screen, world, at):
        for saw in world.saws:                       # movimiento rotacional: omega y velocidad tangencial v = omega * r
            x, y = at((saw.pos.x, saw.pos.y))
            if -80 < x < S.WIDTH + 80:
                self.label(screen, f"w={saw.omega:.0f} rad/s  v=w*r={saw.tangential_speed:.0f} px/s",
                           x - 80, y - saw.radius - 20)

    def _enemies(self, screen, world, at):
        for e in world.enemies:                      # hitbox, estado y masa de cada enemigo
            ex, ey = at((e.pos.x, e.pos.y))
            self._box(screen, HIT, e.rect, at)
            if -60 < ex < S.WIDTH:
                mass = "" if e is world.boss else f"  m={e.mass:g}"
                self.label(screen, e.state + mass, ex, ey - 18)
            if e.state == "inflate":                       # radio de la explosión que viene
                pygame.draw.circle(screen, HIT, tuple(map(round, at(e.center))), round(S.BLAST_RADIUS), 1)
        boss = world.boss
        if isinstance(boss, Samurai) and (boss.state == "slash" or boss.attack == "slash" and boss.state == "windup"):
            points = sector_points(boss.slash_origin, boss.facing, S.SAMURAI_SLASH_REACH, S.SAMURAI_SLASH_ARC)
            pygame.draw.polygon(screen, HIT, [at(q) for q in points], 2)
        if isinstance(boss, Oni):                    # el garrote como segmento que gira: theta, omega y v = omega * r
            hand, tip = boss.club_segment(*boss.club())
            pygame.draw.line(screen, DIR, at(hand), at(tip), 3)

    def _reflections(self, screen, world, at):
        """Cada desvío: velocidad de llegada v, normal n de la hoja y velocidad de salida v' = v - 2 (v . n) n."""
        for point, before, normal, after, is_rock, _ in world.reflections:
            x, y = point
            start = (x - before[0] * VEL_SCALE, y - before[1] * VEL_SCALE)
            end = (x + after[0] * VEL_SCALE, y + after[1] * VEL_SCALE)
            tip = (x + normal[0] * 70, y + normal[1] * 70)
            arrow(screen, VEL, at(start), at(point))
            arrow(screen, HIT, at(point), at(tip))
            arrow(screen, DIR, at(point), at(end))
            for text, q, color in (("v", start, VEL), ("n", tip, HIT), ("v' (parábola)" if is_rock else "v'", end, DIR)):
                qx, qy = at(q)
                self.label(screen, text, qx + 4, qy - 8, color)

    def _pushes(self, screen, world, at):
        for center, dv, mass, _ in world.pushes:
            end = (center[0] + dv[0] * VEL_SCALE, center[1] + dv[1] * VEL_SCALE)
            arrow(screen, PUSH, at(center), at(end), 3)
            x, y = at(end)
            self.label(screen, f"m={mass:g}  dv=J/m={math.hypot(*dv):.0f}", x + 4, y - 8, PUSH)

    def _plunge(self, screen, world, at):
        """Corte descendente: la caja de la hoja mientras cae y la rapidez y el daño de cada impacto."""
        p = world.player
        if p.plunge_active:
            self._box(screen, HIT, p.plunge_zone, at)
            self.label(screen, f"v={p.vel.y:.0f} -> daño {p.plunge_damage(p.vel.y)}",
                       *at((p.center[0] + 28, p.center[1])), VEL)
        for point, speed, damage, _ in world.impacts:
            x, y = at(point)
            self.label(screen, f"v={speed:.0f}  daño {damage}", x + 12, y - 26, VEL)

    def _panel(self, screen, world, lines):
        p, level = world.player, world.level
        lines = lines + [
            f"pos ({p.pos.x:.0f}, {p.pos.y:.0f})   vel ({p.vel.x:.0f}, {p.vel.y:.0f}) px/s   masa {p.mass:g}",
            f"estado: {p.state}   vida: {p.health}   suelo: {p.on_ground}   agachado: {p.crouching}",
            f"proyectiles: {len(world.projectiles)}   enemigos: {len(world.enemies)}   "
            f"g = {level.gravity:.0f}   grip = {level.grip}",
            "F2 golpe de prueba | F3 muerte | F5 ir a la meta | F6 todas las técnicas | R reiniciar",
        ]
        if world.reflections:
            lines += reflection_lines(world.reflections[-1])
        if world.impacts:
            _, speed, damage, _ = world.impacts[-1]
            lines += plunge_lines(speed, damage, p.mass)
        if isinstance(world.boss, Oni):
            lines += world.boss.debug_lines()
        images = [self.font.render(text, True, S.PAPER) for text in lines]
        height = 18
        back = pygame.Surface((max(i.get_width() for i in images) + 16, height * len(images) + 8), pygame.SRCALPHA)
        back.fill((14, 12, 16, 185))
        screen.blit(back, (6, 70))
        for i, image in enumerate(images):
            screen.blit(image, (14, 74 + i * height))
