"""Lo que se dibuja encima de la partida: corazones, recargas, barra del jefe y ayuda de controles."""
import pygame

from nucleo import settings as S

HELP = ("A/D mover | W saltar | S agacharse | Shift dash (con W + A/D: en diagonal) | Esc pausa",
        "Clic izq o J tajo | Clic der (hacia el cursor) o K desvío | E shuriken | F1 debug")
TEST_HELP = "MODO PRUEBAS: 1-2 caminantes | 3-4 corredores | 5-6 arqueros | 7 hinchado"
HEART = 22
GAUGE_W = 62


def draw_outlined(screen, font, text, x, y, color=S.INK):
    """Texto con borde claro: se lee igual sobre el cielo de la aldea que sobre el cielo nocturno."""
    border = font.render(text, True, S.PAPER)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
        screen.blit(border, (x + dx, y + dy))
    screen.blit(font.render(text, True, color), (x, y))


def recharge(remaining, total):
    """Fracción recargada (0 recién usado, 1 listo)."""
    return 1.0 - min(1.0, max(0.0, remaining / total))


def draw_hearts(screen, health):
    for i in range(S.PLAYER_MAX_HEALTH):
        x = S.WIDTH - 14 - (S.PLAYER_MAX_HEALTH - i) * (HEART + 4)
        color = S.RED if i < health else (206, 198, 182)
        pygame.draw.circle(screen, color, (x + HEART * 0.28, 16 + HEART * 0.3), HEART * 0.28)
        pygame.draw.circle(screen, color, (x + HEART * 0.72, 16 + HEART * 0.3), HEART * 0.28)
        pygame.draw.polygon(screen, color, [(x + 1, 16 + HEART * 0.4), (x + HEART - 1, 16 + HEART * 0.4),
                                            (x + HEART * 0.5, 16 + HEART * 0.95)])


def draw_gauges(screen, font, player):
    """Recarga del dash y bloqueo del desvío, bajo los corazones. Llenas y en rojo: listas para usar."""
    x = S.WIDTH - 14 - 2 * GAUGE_W - 6
    for label, fraction in (("Dash", recharge(player.dash_cooldown, S.DASH_COOLDOWN)),
                            ("Desvío", recharge(player.parry_lock, S.PARRY_LOCKOUT))):
        box = pygame.Rect(x, 44, GAUGE_W, 20)
        pygame.draw.rect(screen, S.PAPER, box)
        pygame.draw.rect(screen, S.RED if fraction >= 1.0 else S.GREY, (x + 2, 59, round((GAUGE_W - 4) * fraction), 3))
        pygame.draw.rect(screen, S.INK, box, 1)
        image = font.render(label, True, S.INK if fraction >= 1.0 else S.GREY)
        screen.blit(image, (x + (GAUGE_W - image.get_width()) // 2, 44))
        x += GAUGE_W + 6


def draw_boss_bar(screen, font, boss):
    """Nombre y vida del jefe, abajo al centro; la marca del medio es donde empieza la fase 2."""
    w, x, y = 520, (S.WIDTH - 520) // 2, S.HEIGHT - 24
    pygame.draw.rect(screen, S.INK, (x - 6, y - 24, w + 12, 42))
    name = font.render(boss.name, True, S.PAPER)
    screen.blit(name, ((S.WIDTH - name.get_width()) // 2, y - 20))
    pygame.draw.rect(screen, S.GREY, (x, y, w, 12))
    pygame.draw.rect(screen, S.RED, (x, y, round(w * boss.health / boss.max_health), 12))
    pygame.draw.line(screen, S.PAPER, (x + w // 2, y - 2), (x + w // 2, y + 13), 2)


def draw_hud(screen, font, world, show_help, playing):
    draw_hearts(screen, world.player.health)
    if not playing:                                       # bajo un menú solo quedan los corazones
        return
    draw_gauges(screen, font, world.player)
    if world.boss:
        draw_boss_bar(screen, font, world.boss)
    if show_help and world.level.show_help:
        for i, text in enumerate(HELP):
            draw_outlined(screen, font, text, 10, 8 + 18 * i)
    if world.level.test_mode and show_help:
        draw_outlined(screen, font, TEST_HELP, 10, 44, S.RED)
