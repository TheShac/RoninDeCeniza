"""Reglas de combate: quién golpea a quién.

Tajo del Ronin: un sector circular delante de él (álgebra de vectores).
  Sea v el vector desde el hombro del Ronin hasta el punto del enemigo más cercano, y f = (facing, 0).
  Hay golpe si  |v| <= alcance   y   v . f >= |v| * cos(arco / 2)     (producto punto = ángulo entre vectores)
  y además hay línea libre desde el hombro hasta alguna parte del enemigo (la katana no atraviesa muros).
"""
import math

from nucleo import settings as S
from nucleo.physics import segment_blocked


def rects_overlap(a, b):
    """Solape de dos cajas (x, y, w, h)."""
    return a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and a[1] < b[1] + b[3] and a[1] + a[3] > b[1]


def slash_hits_rect(origin, facing, rect, reach=S.SLASH_REACH, arc=S.SLASH_ARC):
    """True si la caja `rect` (x, y, w, h) está dentro del sector del tajo."""
    rx, ry, rw, rh = rect
    nx = min(max(origin[0], rx), rx + rw)          # punto de la caja más cercano al origen
    ny = min(max(origin[1], ry), ry + rh)
    vx, vy = nx - origin[0], ny - origin[1]
    dist2 = vx * vx + vy * vy
    if dist2 > reach * reach:
        return False
    if dist2 == 0:
        return True                                # el origen está dentro de la caja
    return vx * facing >= math.sqrt(dist2) * math.cos(math.radians(arc / 2))


def clear_path(origin, rect, solids):
    """True si desde `origin` se ve algún punto de la caja `rect`: el más cercano, el centro o la cabeza."""
    rx, ry, rw, rh = rect
    nearest = (min(max(origin[0], rx), rx + rw), min(max(origin[1], ry), ry + rh))
    points = (nearest, (rx + rw / 2, ry + rh / 2), (rx + rw / 2, ry + 4))
    return any(not segment_blocked(origin, p, solids) for p in points)


def blast_push(center, target, radius=S.BLAST_RADIUS, strength=S.BLAST_IMPULSE, lift=S.BLAST_LIFT):
    """Impulso radial de una explosión sobre un punto. Devuelve (vx, vy, falloff) o None si está fuera.

    Sea d = target - center (vector) y r = |d|. Dentro del radio:
      falloff = 1 - r / radius                      (1 en el centro, 0 en el borde)
      n = normalizar(d + (0, -lift * r))            (dirección radial con un empujón hacia arriba)
      J = strength * falloff * n                    (impulso: cada cuerpo cambia su velocidad en J / masa)
    Es un cambio de golpe; después la fricción y la gravedad hacen el resto."""
    dx, dy = target[0] - center[0], target[1] - center[1]
    dist = math.hypot(dx, dy)
    if dist > radius:
        return None
    falloff = 1.0 - dist / radius
    if dist < 1e-6:
        nx, ny = 0.0, -1.0
    else:
        nx, ny = dx / dist, dy / dist - lift
        length = math.hypot(nx, ny)
        nx, ny = nx / length, ny / length
    return nx * strength * falloff, ny * strength * falloff, falloff


def apply_blast(blast, player, enemies):
    """Aplica una explosión {x, y, radius} al Ronin y a los zombis (menos el que explota: no está en `enemies`).

    Cada uno dentro del radio recibe daño (si puede) y el impulso radial J de `blast_push`; su velocidad cambia en
    Δv = J / masa, así que un sumo sale mucho menos despedido que un aldeano.
    El impulso se aplica aunque el Ronin sea invulnerable (el dash esquiva el daño, no la onda de choque, que
    además interrumpe el dash).

    Devuelve [(centro, (Δvx, Δvy), masa)] de los empujados, para mostrarlo en la vista de depuración."""
    pushes = []
    center = (blast["x"], blast["y"])
    radius = blast.get("radius", S.BLAST_RADIUS)
    if not player.dead:
        push = blast_push(center, player.center, radius)
        if push:
            player.take_damage(center[0], S.BLAST_PLAYER_DAMAGE)
            player.apply_impulse(push[0], push[1])
            pushes.append((player.center, (push[0] / player.mass, push[1] / player.mass), player.mass))
    for enemy in enemies:
        if enemy.dead or not enemy.can_be_hit:
            continue
        push = blast_push(center, enemy.center, radius)
        if push:
            enemy.damage(S.BLAST_ENEMY_DAMAGE, center[0])
            enemy.apply_impulse(push[0], push[1])
            pushes.append((enemy.center, (push[0] / enemy.mass, push[1] / enemy.mass), enemy.mass))
    return pushes


def resolve_hazards(player, saws):
    """Peligros del escenario contra el Ronin: cada sierra que lo toca le quita SAW_DAMAGE corazones.

    Respeta la invulnerabilidad (dash, golpe reciente) igual que cualquier ataque. Devuelve eventos visuales."""
    events = []
    if player.dead:
        return events
    for saw in saws:
        if saw.hits_rect(player.rect) and player.take_damage(saw.pos.x, S.SAW_DAMAGE):
            events.append(("spark", saw.contact_point(player.rect)))
    return events


def parry_zone(player, shot):
    """Caja donde el desvío alcanza a `shot`. Las rocas caen desde arriba: para ellas la hoja cubre además la cabeza."""
    x, y, w, h = player.parry_zone
    if not shot.breakable:
        return (x, y, w, h)
    left = min(x, player.pos.x)
    return (left, y - S.ROCK_PARRY_REACH, max(x + w, player.pos.x + player.size[0]) - left, h + S.ROCK_PARRY_REACH)


def resolve_plunge(player, enemies):
    """La hoja del corte descendente atraviesa a los zombis; contra un jefe, además, el Ronin rebota."""
    events = []
    speed = player.vel.y
    for enemy in enemies:
        if enemy.can_be_hit and id(enemy) not in player.slash_hits and rects_overlap(player.plunge_zone, enemy.rect):
            player.slash_hits.add(id(enemy))
            damage = player.plunge_damage(speed)
            point = (player.center[0], max(enemy.rect[1], player.pos.y + player.size[1]))
            events.append(("spark", point))
            player.impacts.append((point, speed, damage))
            if enemy.on_plunge(damage, player):                  # True: es demasiado pesado para atravesarlo
                player.bounce(enemy.center[0])
                break
    return events


def resolve_landing(player, enemies):
    """El golpe contra el suelo sacude a los zombis cercanos que la hoja no alcanzó."""
    x, y, speed = player.landing
    player.landing = None
    player.impacts.append(((x, y), speed, player.plunge_damage(speed)))
    for enemy in enemies:
        ex, ey, ew, eh = enemy.rect
        if enemy.can_be_hit and id(enemy) not in player.slash_hits and abs(ey + eh - y) < 24 \
                and abs(ex + ew / 2 - x) <= S.PLUNGE_RADIUS + ew / 2:
            enemy.on_shockwave(x)
    return [("ring", (x, y))]


def resolve_combat(player, enemies, projectiles, solids=()):
    """Aplica el combate de este frame y devuelve los eventos visuales [(tipo, (x, y))].

    - Tajo del Ronin: hiere a cada enemigo del arco una sola vez, si ningún bloque de `solids` se interpone.
    - Proyectiles amistosos (shuriken, flechas devueltas): hieren al primer enemigo que tocan.
    - Rocas (proyectiles con `breakable`): además, un tajo las rompe antes de que lleguen.
    - Proyectiles hostiles (flechas): el desvío los devuelve si están dentro de la hoja; si no, hieren al Ronin
      (salvo que sea invulnerable, p. ej. durante el dash: entonces lo atraviesan).
    """
    events = []
    if player.slash_active:
        for enemy in enemies:
            if enemy.can_be_hit and id(enemy) not in player.slash_hits \
                    and slash_hits_rect(player.slash_origin, player.facing, enemy.rect) \
                    and clear_path(player.slash_origin, enemy.rect, solids):
                player.slash_hits.add(id(enemy))
                enemy.damage(player.slash_damage, player.center[0])
    if player.plunge_active:
        events += resolve_plunge(player, enemies)
    if player.landing:
        events += resolve_landing(player, enemies)
    for shot in projectiles:
        if not shot.alive:
            continue
        if shot.friendly:
            for enemy in enemies:
                if enemy.can_be_hit and rects_overlap(shot.rect, enemy.rect):
                    enemy.on_shot(shot)                           # cada uno decide (un jefe puede bloquearlo)
                    shot.alive = False
                    break
        elif shot.breakable and (player.slash_active
                                 and slash_hits_rect(player.slash_origin, player.facing, shot.rect)
                                 and clear_path(player.slash_origin, shot.rect, solids)
                                 or player.plunge_active and rects_overlap(shot.rect, player.plunge_zone)):
            shot.alive = False
            events.append(("spark", (shot.pos.x, shot.pos.y)))
        elif shot.reflectable and player.parry_active and rects_overlap(shot.rect, parry_zone(player, shot)):
            player.reflect_projectile(shot)
            events.append(("spark", (shot.pos.x, shot.pos.y)))
        elif rects_overlap(shot.rect, player.rect):
            if player.take_damage(shot.pos.x):
                shot.alive = False
    return events
