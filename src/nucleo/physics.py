"""Física reutilizable: movimiento hacia un valor y colisiones AABB.

Para el informe:
- Integración: v += a*dt ; pos += v*dt (Euler semiimplícito). En la vertical del Ronin se avanza con la velocidad
  PROMEDIO del cuadro, pos += (v_antes + v_después)/2 * dt, que es exacta con aceleración constante: así la altura
  del salto (v²/2g) no depende de los fps.
- Colisión AABB (Axis-Aligned Bounding Box): dos rectángulos se solapan si se solapan en X e Y a la vez.
- Resolución por eje: se mueve y se corrige primero en X y luego en Y, así se sabe contra qué lado se chocó.
- Subpasos: el desplazamiento por frame se divide en pasos de a lo más TILE/2 px para no atravesar paredes
  cuando la velocidad es alta (problema típico de "tunneling").
"""
import math

from nucleo.settings import TILE

MAX_STEP = TILE / 2


def move_toward(value, target, max_delta):
    """Acerca `value` a `target` sin pasarse, avanzando a lo más `max_delta`."""
    if abs(target - value) <= max_delta:
        return target
    return value + math.copysign(max_delta, target - value)


def reflect(vx, vy, nx, ny):
    """Reflexión de un vector: v' = v - 2 (v . n) n, con n unitario (normal de la superficie)."""
    dot = vx * nx + vy * ny
    return vx - 2 * dot * nx, vy - 2 * dot * ny


def overlaps(x, y, w, h, rect):
    """True si la caja (x, y, w, h) se solapa con `rect` (los bordes que solo se tocan no cuentan)."""
    return x < rect.right and x + w > rect.left and y < rect.bottom and y + h > rect.top


def segment_blocked(a, b, solids):
    """True si el segmento de `a` a `b` atraviesa el interior de algún bloque (tocar un borde no cuenta).

    Se recorta el segmento a + t (b - a), con t en [0, 1], contra las franjas X e Y de cada caja."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    for r in solids:
        t0, t1 = 0.0, 1.0
        for start, delta, low, high in ((a[0], dx, r.left, r.right), (a[1], dy, r.top, r.bottom)):
            if delta == 0:
                if not low < start < high:
                    break
            else:
                ta, tb = (low - start) / delta, (high - start) / delta
                t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
        else:
            if t1 - t0 > 1e-9:
                return True
    return False


def move_and_collide(pos, vel, size, solids, dt, vy_prev=None):
    """Mueve `pos` según `vel*dt` resolviendo colisiones con `solids`.

    Modifica `pos` y `vel` en el lugar. Devuelve (en_suelo, choco_pared, choco_techo).
    Si se da `vy_prev` (velocidad vertical antes de aplicar la gravedad), en Y se avanza con el promedio.
    """
    w, h = size
    on_ground = hit_wall = hit_ceiling = False

    # --- Eje X ---
    dx = vel.x * dt
    if dx != 0:
        steps = max(1, math.ceil(abs(dx) / MAX_STEP))
        step = dx / steps
        for _ in range(steps):
            pos.x += step
            collided = False
            for r in solids:
                if overlaps(pos.x, pos.y, w, h, r):
                    pos.x = r.left - w if step > 0 else r.right
                    vel.x = 0.0
                    hit_wall = collided = True
            if collided:
                break

    # --- Eje Y ---
    dy = (vel.y if vy_prev is None else (vy_prev + vel.y) / 2) * dt
    if dy != 0:
        steps = max(1, math.ceil(abs(dy) / MAX_STEP))
        step = dy / steps
        for _ in range(steps):
            pos.y += step
            collided = False
            for r in solids:
                if overlaps(pos.x, pos.y, w, h, r):
                    if step > 0:
                        pos.y = r.top - h
                        on_ground = True
                    else:
                        pos.y = r.bottom
                        hit_ceiling = True
                    vel.y = 0.0
                    collided = True
            if collided:
                break

    return on_ground, hit_wall, hit_ceiling
