"""Dibujo de las pantallas de menú (la lógica está en menu.py)."""
import pygame

from interfaz import menu
from nucleo import settings as S

HINT = "W/S o flechas: elegir   |   Enter, Espacio o J: aceptar   |   Esc: volver"
HINT_SETTINGS = "W/S: elegir   |   A/D o clic: cambiar   |   Esc: volver"
HINT_STORY = "Enter, Espacio, J o clic: continuar   |   Esc: saltar la escena"
STORY_PANEL = (70, 344, 820, 160)      # x, y, ancho, alto
STORY_LINE = 28                        # px entre líneas del texto


class Fonts:
    def __init__(self):
        self.title = pygame.font.Font(None, 72)
        self.item = pygame.font.Font(None, 32)
        self.small = pygame.font.Font(None, 22)


def _centered(screen, font, text, y, color):
    image = font.render(text, True, color)
    screen.blit(image, ((S.WIDTH - image.get_width()) // 2, y))


def draw_sign(screen, font, lines, x, y):
    """Letrero del mundo: una hoja de papel con borde y las líneas de texto. (x, y) es su esquina en pantalla."""
    images = [font.render(line.strip(), True, S.INK) for line in lines]
    w = max(i.get_width() for i in images) + 20
    line_h = max(i.get_height() for i in images) + 3
    h = line_h * len(images) + 13
    if x + w < 0 or x > S.WIDTH:
        return
    box = pygame.Rect(x, y, w, h)
    pygame.draw.rect(screen, S.PAPER, box)
    pygame.draw.rect(screen, S.INK, box, 2)
    pygame.draw.rect(screen, S.RED, (x + 4, y + 4, 3, h - 8))
    for i, image in enumerate(images):
        screen.blit(image, (x + 13, y + 8 + i * line_h))


def draw_menu(screen, flow, fonts, values):
    """Pantalla actual de `flow` sobre lo que ya esté dibujado. `values`: {clave de ajuste: texto del valor}."""
    veil = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
    veil.fill((14, 12, 16, 70 if flow.state == menu.MENU else 150))
    screen.blit(veil, (0, 0))

    rects = flow.rects
    top = rects[0][1]
    bottom = rects[-1][1] + rects[-1][3]
    header = 122 if flow.state in (menu.VICTORY, menu.DEFEAT, menu.PRACTICE) else 90
    panel = pygame.Rect((S.WIDTH - menu.ITEM_W) // 2 - 40, top - header, menu.ITEM_W + 80, bottom - top + header + 20)
    pygame.draw.rect(screen, S.PAPER, panel)
    pygame.draw.rect(screen, S.INK, panel, 3)
    pygame.draw.rect(screen, S.RED, panel.inflate(-12, -12), 1)

    _centered(screen, fonts.title, flow.title, panel.y + 24, S.RED if flow.state in (menu.MENU, menu.DEFEAT) else S.INK)
    if flow.state == menu.VICTORY:
        _centered(screen, fonts.item, f"{flow.achievement} en {menu.format_time(flow.time)}", panel.y + 82, S.INK)
    elif flow.state == menu.DEFEAT:
        _centered(screen, fonts.item, "Te quedaste sin corazones", panel.y + 82, S.INK)
    elif flow.state == menu.PRACTICE:
        _centered(screen, fonts.small, "Shuriken sin límite y zombis a pedido (teclas 1 a 7)", panel.y + 88, S.INK)

    for i, ((option, label), (x, y, w, h)) in enumerate(zip(flow.options, rects)):
        chosen = i == flow.selected
        if chosen:
            pygame.draw.rect(screen, S.INK, (x, y, w, h))
            pygame.draw.polygon(screen, S.RED, [(x + 12, y + 12), (x + 26, y + h // 2), (x + 12, y + h - 12)])
        color = S.PAPER if chosen else S.INK
        if option.startswith("set:"):
            image = fonts.item.render(label, True, color)
            screen.blit(image, (x + 40, y + (h - image.get_height()) // 2))
            value = fonts.item.render(f"< {values.get(option[4:], '')} >", True, color)
            screen.blit(value, (x + w - value.get_width() - 16, y + (h - value.get_height()) // 2))
        else:
            image = fonts.item.render(label, True, color)
            screen.blit(image, (x + (w - image.get_width()) // 2, y + (h - image.get_height()) // 2))

    _draw_hint(screen, fonts, HINT_SETTINGS if flow.state == menu.SETTINGS else HINT)


def _draw_hint(screen, fonts, text):
    """Línea de ayuda de las teclas, abajo al centro."""
    hint = fonts.small.render(text, True, S.PAPER)
    box = pygame.Rect((S.WIDTH - hint.get_width()) // 2 - 10, S.HEIGHT - 30, hint.get_width() + 20, 24)
    pygame.draw.rect(screen, S.INK, box)
    screen.blit(hint, (box.x + 10, box.y + 5))


def wrap(text, font, width):
    """Parte `text` en líneas que no superen `width` px con esa fuente (sin cortar palabras)."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font.size(candidate)[0] > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


def draw_story(screen, flow, fonts):
    """Página actual de la escena de la historia, en un panel abajo para que se vea el fondo."""
    panel = pygame.Rect(STORY_PANEL)
    pygame.draw.rect(screen, S.PAPER, panel)
    pygame.draw.rect(screen, S.INK, panel, 3)
    pygame.draw.rect(screen, S.RED, panel.inflate(-12, -12), 1)
    _centered(screen, fonts.item, flow.scene.title, panel.y + 18, S.RED)
    for i, line in enumerate(wrap(flow.scene.pages[flow.page], fonts.item, panel.w - 70)):
        _centered(screen, fonts.item, line, panel.y + 56 + i * STORY_LINE, S.INK)
    count = fonts.small.render(f"{flow.page + 1} / {len(flow.scene.pages)}", True, S.GREY)
    screen.blit(count, (panel.right - count.get_width() - 18, panel.bottom - count.get_height() - 12))
    _draw_hint(screen, fonts, HINT_STORY)
