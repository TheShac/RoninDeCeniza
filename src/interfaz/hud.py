"""Lo que se dibuja encima de la partida: corazones, indicadores, shuriken, avisos, barra del jefe y ayuda."""
import math

import pygame

from nucleo import settings as S

HELP = ("A/D mover | W saltar | S agacharse | Shift dash (con W + A/D: en diagonal) | Esc pausa",
        "Clic izq o J tajo | Clic der (hacia el cursor) o K desvío | E shuriken | F1 debug")
TEST_HELP = "PRÁCTICA: 1-2 caminantes | 3-4 corredores | 5-6 arqueros | 7 hinchado"
BOSS_HELP = "F1 y luego F5: ir cerca del jefe"      # en práctica, en los niveles con jefe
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


def gauges(player):
    """[(nombre, fracción 0..1, lista?)]. Las de las técnicas aparecen al aprenderlas."""
    values = [("Dash", recharge(player.dash_cooldown, S.DASH_COOLDOWN)),
              ("Desvío", recharge(player.parry_lock, S.PARRY_LOCKOUT))]
    if "descendente" in player.techniques:
        values.append(("Picada", recharge(player.plunge_cooldown, S.PLUNGE_COOLDOWN)))
    values = [(label, fraction, fraction >= 1.0) for label, fraction in values]
    if "contragolpe" in player.techniques:         # se llena al desviar y se vacía mientras dura la oportunidad
        fraction = 1.0 if player.empowered else player.counter_time / S.COUNTER_WINDOW
        values.append(("Contra", fraction, fraction > 0))
    return values


def draw_gauges(screen, font, player):
    """Estado del dash, el desvío y las técnicas, bajo los corazones. En rojo: listas para usar."""
    values = gauges(player)
    x = S.WIDTH - 14 - len(values) * (GAUGE_W + 6) + 6
    for label, fraction, ready in values:
        box = pygame.Rect(x, 44, GAUGE_W, 20)
        pygame.draw.rect(screen, S.PAPER, box)
        pygame.draw.rect(screen, S.RED if ready else S.GREY, (x + 2, 59, round((GAUGE_W - 4) * fraction), 3))
        pygame.draw.rect(screen, S.INK, box, 1)
        image = font.render(label, True, S.INK if ready else S.GREY)
        screen.blit(image, (x + (GAUGE_W - image.get_width()) // 2, 44))
        x += GAUGE_W + 6


def draw_shurikens(screen, font, player):
    """Cuántos shuriken quedan: estrella y número, bajo los indicadores. En rojo cuando no quedan."""
    text = "sin límite" if player.infinite_shurikens else f"x {player.shurikens}"
    color = S.INK if player.shurikens or player.infinite_shurikens else S.RED
    image = font.render(text, True, color)
    w = image.get_width() + 34
    box = pygame.Rect(S.WIDTH - 14 - w, 68, w, 20)
    pygame.draw.rect(screen, S.PAPER, box)
    pygame.draw.rect(screen, color, box, 1)
    cx, cy = box.x + 13, box.y + 10
    star = [(cx + (8 if k % 2 == 0 else 3) * math.cos(k * math.pi / 4),
             cy + (8 if k % 2 == 0 else 3) * math.sin(k * math.pi / 4)) for k in range(8)]
    pygame.draw.polygon(screen, S.STEEL, star)
    pygame.draw.polygon(screen, S.INK, star, 1)
    screen.blit(image, (box.x + 27, box.y + 3))


def draw_message(screen, font, message):
    """Aviso de una técnica nueva: título y cómo se usa, en un recuadro abajo al centro (sobre la barra del jefe)."""
    title, text, _ = message
    head = font.render(f"Aprendiste: {title}", True, S.RED)
    body = font.render(text, True, S.INK)
    w = max(head.get_width(), body.get_width()) + 32
    box = pygame.Rect((S.WIDTH - w) // 2, S.HEIGHT - 112, w, 54)
    pygame.draw.rect(screen, S.PAPER, box)
    pygame.draw.rect(screen, S.INK, box, 3)
    screen.blit(head, ((S.WIDTH - head.get_width()) // 2, box.y + 9))
    screen.blit(body, ((S.WIDTH - body.get_width()) // 2, box.y + 31))


def draw_boss_bar(screen, font, boss):
    """Nombre y vida del jefe, abajo al centro; la marca del medio es donde empieza la fase 2."""
    w, x, y = 520, (S.WIDTH - 520) // 2, S.HEIGHT - 24
    pygame.draw.rect(screen, S.INK, (x - 6, y - 24, w + 12, 42))
    name = font.render(boss.name, True, S.PAPER)
    screen.blit(name, ((S.WIDTH - name.get_width()) // 2, y - 20))
    pygame.draw.rect(screen, S.GREY, (x, y, w, 12))
    pygame.draw.rect(screen, S.RED, (x, y, round(w * boss.health / boss.max_health), 12))
    pygame.draw.line(screen, S.PAPER, (x + w // 2, y - 2), (x + w // 2, y + 13), 2)


def draw_help(screen, font, level):
    """Los controles, arriba a la izquierda (el tutorial no los muestra: los explica con letreros)."""
    if level.show_help:
        for i, text in enumerate(HELP):
            draw_outlined(screen, font, text, 10, 8 + 18 * i)


def draw_hud(screen, font, world, show_help, playing):
    draw_hearts(screen, world.player.health)
    if not playing:                                       # bajo un menú solo quedan los corazones
        return
    draw_gauges(screen, font, world.player)
    draw_shurikens(screen, font, world.player)
    if world.message:
        draw_message(screen, font, world.message)
    if world.boss:
        draw_boss_bar(screen, font, world.boss)
    if show_help:
        recent = world.level_time < S.HELP_TIME                 # los controles solo se ven al empezar
        if recent:
            draw_help(screen, font, world.level)
        if world.level.test_mode:
            y = 44 if recent and world.level.show_help else 8
            draw_outlined(screen, font, TEST_HELP, 10, y, S.RED)
            if world.level.arena is not None and not world.boss:
                draw_outlined(screen, font, BOSS_HELP, 10, y + 18, S.RED)
