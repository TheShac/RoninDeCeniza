# Decisiones de diseño de los niveles

Acordadas el 25/11/2026. Lo marcado como pendiente todavía no está en el juego.

| Tema | Decisión | Estado |
|---|---|---|
| Final del nivel 1 | El mapa continúa hasta un templo; se cruza su torii y empieza el combate con el jefe | Fondo del templo y torii listos; faltan el tramo del mapa y el jefe |
| Victoria | El nivel se gana al derrotar al jefe (Samurái Caído) | Pendiente |
| Caída al vacío | Quita 1 corazón y devuelve al inicio del nivel | Hecho |
| Checkpoints | No hay | Decidido |
| `Esc` | Pausa con un menú: continuar, reiniciar, menú, configuración y salir | Hecho |
| Atacar agachado | Tajo, desvío y shuriken se pueden hacer agachado | Hecho |
| Dash diagonal tras `W` | Se mantiene: saltar antes del dash permite llegar más alto. Ningún paso obligatorio debe depender de ello | Decidido |

## Pantallas

| Pantalla | Opciones | Cómo se llega |
|---|---|---|
| Menú principal | Un botón por nivel, Configuración, Salir | Al abrir el juego |
| Pausa | Continuar, Reiniciar, Menú principal, Configuración, Salir | `Esc` jugando |
| Configuración | Pantalla completa, Ventana, Fondo con parallax, Ayuda en pantalla, Volver | Desde el menú o la pausa |
| Nivel superado | Jugar de nuevo, Menú principal, Salir (muestra el tiempo) | Cruzar el torii |
| Has caído | Reintentar, Menú principal, Salir | Quedarse sin corazones |

La navegación es una máquina de estados sin dependencias de pygame (`src/menu.py`); `src/ui.py` la dibuja y
`src/game.py` ejecuta lo elegido. El mundo solo se actualiza mientras se juega, por eso en pausa queda congelado.
Las pantallas de victoria y derrota ignoran "aceptar" durante 0,6 s para no saltarlas sin querer.

En un mapa, la letra `T` coloca el torii. Se llega a la meta cuando la caja del Ronin cruza una franja de 24 px
en el centro del torii (también saltando).

## Alcance del dash diagonal (medido en simulación a 60 fps)

| `W` antes de `Shift` | Altura ganada al terminar el dash |
|---|---|
| Al mismo tiempo | 97 px (3 casillas) |
| 3 cuadros (0,05 s) | 134 px |
| 8 cuadros (0,13 s) | 182 px |

## Zona del templo (final del nivel 1)

1. Fin de la aldea y escalinata de piedra.
2. Recinto del templo: muralla, faroles y cedros como fondo.
3. Torii: al cruzarlo se cierra el paso y aparece el jefe.
4. Patio plano frente al salón principal (al menos 30 casillas de ancho, es decir, una pantalla).
