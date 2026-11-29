"""Dibujo de la partida (fondo, escenario, personajes y efectos). No cambia nada del mundo."""
from nucleo import settings as S
from interfaz import ui


def draw_world(screen, world, parallax, font, debug=False):
    camera, level = world.camera, world.level
    if parallax:
        parallax.draw(screen, camera.x, camera.y)
    else:
        screen.fill(S.PAPER)
    level.draw(screen, camera, debug)
    level.draw_goal(screen, camera)
    for sx, sy, text in level.signs:
        ui.draw_sign(screen, font, text.split("|"), int(sx - camera.x), int(sy - camera.y))
    for saw in world.saws:
        saw.draw(screen, camera, debug)
    for item in world.pickups:
        item.draw(screen, camera)
    for enemy in world.enemies:
        enemy.draw(screen, camera)
    world.player.draw(screen, camera)
    for shot in world.projectiles:
        shot.draw(screen, camera)
    world.effects.draw(screen, camera)
    dx, dy = world.effects.shake_offset
    if dx or dy:
        screen.scroll(dx, dy)                   # temblor de cámara: se corre todo lo dibujado
