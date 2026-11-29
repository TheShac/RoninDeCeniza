"""Buscador de recorridos para las pruebas de niveles: comprueba, con la física real del juego, que desde la partida
se puede llegar a la meta (sin enemigos; tocar una sierra o caer al vacío descarta el intento).

Es una búsqueda "primero el más prometedor": cada paso mantiene una combinación de teclas durante PASO cuadros y se
exploran antes los estados que están más a la derecha (y, en un segundo intento, más arriba). Los estados casi iguales se visitan una sola vez."""
import copy
import heapq
import itertools

from pygame.math import Vector2

from objetos.hazard import Saw
from personajes.player import Player, InputState
from nucleo.settings import TILE

DT = 1 / 60
PASO = 6
CERCANIA = 420      # px: solo las plataformas y sierras así de cerca distinguen un estado de otro

# nombre -> (dirección, pulsa salto, mantiene salto, agachado, pulsa dash, dash hacia arriba)
ACCIONES = {
    "correr": (1, False, False, False, False, False), "saltar": (1, True, True, False, False, False),
    "planear": (1, False, True, False, False, False), "agachado": (1, False, False, True, False, False),
    "dash": (1, False, True, False, True, False), "diagonal": (1, False, True, False, True, True),
    "esperar": (0, False, False, False, False, False), "salto_quieto": (0, True, True, False, False, False),
    "volver": (-1, False, False, False, False, False), "volver_saltando": (-1, True, True, False, False, False),
}


class Cerca:
    """El nivel, pero con solo los bloques cercanos al Ronin (la búsqueda avanza miles de cuadros)."""

    def __init__(self, nivel, ancho=4):
        self.nivel, self.ancho = nivel, ancho
        self.columnas = {}
        for r in nivel.static_solids:
            for c in range(r.left // TILE - ancho, r.right // TILE + ancho + 1):
                self.columnas.setdefault(c, []).append(r)
        self.moviles = [p.rect for p in nivel.platforms]
        self.x = 0.0

    def __getattr__(self, nombre):
        return getattr(self.nivel, nombre)

    @property
    def solids(self):
        return self.columnas.get(int(self.x // TILE), []) + self.moviles


class Mundo:
    """Plataformas y sierras dependen solo del tiempo: se guarda su estado cuadro a cuadro para poder volver atrás."""

    def __init__(self, nivel):
        self.nivel = nivel
        self.plataformas = [[self._foto(p) for p in nivel.platforms]]
        self.reloj = [copy.copy(p) for p in nivel.platforms]
        for p in self.reloj:
            p.rect, p.vel = p.rect.copy(), Vector2(p.vel)
        sierras = [Saw(cx, cy, r, (dx, dy), v) for cx, cy, r, dx, dy, v in nivel.saw_specs]
        self.reloj_sierras = sierras
        self.sierras = [[(s.pos.x, s.pos.y, s.radius) for s in sierras]]

    @staticmethod
    def _foto(p):
        return (p.travel, p.angle, p.exact, tuple(p.rect.topleft), (p.vel.x, p.vel.y))

    def hasta(self, cuadro):
        while len(self.plataformas) <= cuadro:
            for p in self.reloj:
                p.advance(DT)
            for s in self.reloj_sierras:
                s.update(DT)
            self.plataformas.append([self._foto(p) for p in self.reloj])
            self.sierras.append([(s.pos.x, s.pos.y, s.radius) for s in self.reloj_sierras])

    def poner(self, cuadro):
        self.hasta(cuadro)
        for p, foto in zip(self.nivel.platforms, self.plataformas[cuadro]):
            self._poner_una(p, foto)

    @staticmethod
    def _poner_una(p, foto):
        travel, angle, exact, topleft, vel = foto
        p.travel, p.angle, p.exact = travel, angle, exact
        p.rect.topleft = topleft
        p.vel.update(*vel)

    def fase_sierras(self, cuadro, x_ronin):
        """Dónde está y hacia dónde va cada sierra móvil cercana (para poder esperar a que se aparte)."""
        self.hasta(cuadro + 1)
        return tuple((int(x // 24), int(y // 24), sx > x, sy > y)
                     for (x, y, _), (sx, sy, _) in zip(self.sierras[cuadro], self.sierras[cuadro + 1])
                     if (x, y) != (sx, sy) and abs(x - x_ronin) < CERCANIA)

    def toca_sierra(self, cuadro, rect):
        self.hasta(cuadro)
        x, y, w, h = rect
        for sx, sy, r in self.sierras[cuadro]:
            dx, dy = sx - min(max(sx, x), x + w), sy - min(max(sy, y), y + h)
            if dx * dx + dy * dy <= (0.9 * r) ** 2:
                return True
        return False


def copiar(p):
    q = copy.copy(p)
    q.pos, q.vel = Vector2(p.pos.x, p.pos.y), Vector2(p.vel.x, p.vel.y)
    q.new_projectiles, q.slash_hits = [], set()
    return q


def clave(p, nivel, cuadro):
    fase = tuple((r.rect.x // 24, r.rect.y // 24, r.vel.x > 0, r.vel.y > 0) for r in nivel.platforms
                 if (r.length or r.kind == "circular") and abs(r.rect.centerx - p.pos.x) < CERCANIA)
    return (round(p.pos.x / 12), round(p.pos.y / 12), round(p.vel.x / 120), round(p.vel.y / 200), p.on_ground,
            p.jumping, p.crouching, p.action, p.dash_cooldown > 0, fase)


def buscar(nivel, hasta_x=None, sin=(), limite=60000, inicio=None, alturas=(0.5, 0.0, 2.0)):
    """Busca cómo llegar a la meta (o a `hasta_x` px, pisando suelo). Devuelve (llegó, x máxima, pasos usados).

    `sin`: nombres de acciones prohibidas (para comprobar que un obstáculo obliga a usar cierta habilidad).
    `alturas`: se intenta una vez por cada peso, hasta lograrlo; con peso mayor que 0 se prefiere además ir alto."""
    max_x, total = 0.0, 0
    for peso in alturas:
        llego, x, pasos = _buscar(nivel, hasta_x, sin, limite, inicio, peso)
        max_x, total = max(max_x, x), total + pasos
        if llego:
            return True, x, total
    return False, max_x, total


def _buscar(nivel, hasta_x, sin, limite, inicio, peso_altura):
    for p in nivel.platforms:                 # cada intento parte con las plataformas en su posición inicial
        if not hasattr(p, "_inicial"):
            p._inicial = Mundo._foto(p)
        Mundo._poner_una(p, p._inicial)
    acciones = [a for n, a in ACCIONES.items() if n not in sin]
    mundo, cerca = Mundo(nivel), Cerca(nivel)
    jugador = Player(*(inicio or nivel.spawn))
    mundo.poner(0)
    orden = itertools.count()
    cola = [(0.0, next(orden), 0, jugador)]
    vistos = set()
    max_x, pasos = jugador.pos.x, 0
    while cola and pasos < limite:
        _, _, cuadro, base = heapq.heappop(cola)
        for mover, salta, mantiene, agacha, dash, arriba in acciones:
            pasos += 1
            mundo.poner(cuadro)
            p = copiar(base)
            vivo = True
            for i in range(PASO):
                mundo.poner(cuadro + i)
                nivel.update_platforms(DT, [p])
                cerca.x = p.pos.x
                p.update(DT, InputState(move_x=mover, jump_pressed=salta and i == 0, jump_held=mantiene, crouch=agacha,
                                        dash_pressed=dash and i == 0, dash_up=arriba), cerca)
                if p.pos.y > nivel.height or p.dead or mundo.toca_sierra(cuadro + i + 1, p.rect):
                    vivo = False
                    break
                llego = (p.on_ground and p.pos.x >= hasta_x) if hasta_x is not None else nivel.goal_reached(p.rect)
                if llego:
                    return True, p.pos.x, pasos
            if not vivo:
                continue
            siguiente = cuadro + PASO
            mundo.poner(siguiente)
            k = clave(p, nivel, siguiente), mundo.fase_sierras(siguiente, p.pos.x)
            if k in vistos:
                continue
            vistos.add(k)
            max_x = max(max_x, p.pos.x)
            heapq.heappush(cola, (-p.pos.x + peso_altura * p.pos.y + siguiente * 0.05, next(orden), siguiente, p))
    return False, max_x, pasos
