# Decisiones de diseño de los niveles

Acordadas el 25/11/2026. Lo marcado como pendiente todavía no está en el juego.

| Tema | Decisión | Estado |
|---|---|---|
| Final del nivel 1 | El mapa continúa hasta un templo; se cruza su torii y empieza el combate con el jefe | Hecho ([07_jefe.md](07_jefe.md)) |
| Final del nivel 2 | Igual: torii junto al faro y combate con el Oni | Hecho ([10_oni.md](10_oni.md)) |
| Victoria | Cada nivel se gana al derrotar a su jefe | Hecho |
| Caída al vacío | Quita 1 corazón y devuelve al inicio del nivel | Hecho |
| Checkpoints | No hay | Decidido |
| `Esc` | Pausa con un menú: continuar, reiniciar, menú, configuración y salir | Hecho |
| Atacar agachado | Tajo, desvío y shuriken se pueden hacer agachado | Hecho |
| Shuriken limitados, té curativo y una técnica de espada por nivel (29/11/2026) | Se encuentran explorando; los jefes se pueden vencer sin las técnicas ([11_objetos_y_tecnicas.md](11_objetos_y_tecnicas.md)) | Hecho |
| "Modo historia" en el menú (29/11/2026) | Reemplaza los botones de nivel: introducción, nivel 1, escena, nivel 2 y final. Las técnicas pasan al capítulo siguiente; el avance no se guarda | Hecho |
| Práctica (29/11/2026) | Submenú con el campo de práctica y los dos niveles. En los niveles: las dos técnicas, shuriken sin límite y zombis a pedido | Hecho |
| Dash diagonal tras `W` | Se mantiene: saltar antes del dash permite llegar más alto. En los niveles ningún paso obligatorio depende de ello; el tutorial lo enseña ante un muro, donde fallar no cuesta nada | Hecho |

## Mapas

| Mapa | Archivo | Largo | Papel |
|---|---|---|---|
| Tutorial | `levels/tutorial.txt` | 196 casillas | Enseña los controles; no cuenta como nivel |
| Nivel 1: Aldea en llamas | `levels/nivel1.txt` | 334 casillas | Primer nivel |
| Nivel 2: Templo de la montaña | `levels/nivel2.txt` | 347 casillas | Segundo nivel, con el Oni al final ([08_nivel2.md](08_nivel2.md)) |
| Campo de práctica | `levels/practica.txt` | 256 casillas | Modo pruebas con todas las mecánicas |

### Tutorial

En orden: moverse, saltar, salto alto (mantener), vacío, agacharse bajo una viga, dash sobre un foso de 10 casillas
(más ancho que un salto; se puede volver a subir), dash diagonal ante un muro de 5 casillas (el salto llega a 4,3),
tajo, shuriken (con un estuche), desvío contra un arquero, un té y torii. Los controles en pantalla se ocultan (`;ayuda=no`): cada letrero
explica una sola cosa. Un muro separa cada enemigo para practicar de a uno.

### Nivel 1

Cada peligro aparece primero solo y después combinado.

| Columnas | Contenido |
|---|---|
| 1–50 | Un caminante; escalón y dos caminantes |
| 51–69 | Primer vacío (3 casillas) |
| 70–93 | El corredor, con espacio para verlo venir |
| 94–114 | Subida a los tejados y vacío entre ellos |
| 115–160 | Tejados altos con el primer arquero; arriba, en una repisa, el **pergamino del contragolpe**; vacío |
| 161–171 | Arquero en la calle |
| 172–191 | Primera sierra |
| 192–200 | Zanja de 9 casillas con plataforma móvil |
| 201–228 | Hinchado entre dos caminantes (reacción en cadena) |
| 229–274 | Patio exterior: hinchado, muro, vacío de 4 casillas y repisa con provisiones |
| 275–292 | Último combate y arquero en altura |
| 280 en adelante | El fondo cambia al templo |
| 304–333 | Arena del jefe: el torii está en la columna 307 y al cruzarlo se cierra el paso |

Provisiones: 5 estuches y 3 tés repartidos; los de las repisas piden un salto más.

## Pantallas

| Pantalla | Opciones | Cómo se llega |
|---|---|---|
| Menú principal | Modo historia, Jugar: Tutorial, Práctica, Configuración, Salir | Al abrir el juego |
| Práctica | Campo de práctica, Nivel 1, Nivel 2, Volver | Desde el menú principal |
| Escena de la historia | Pasar la página (`Enter`, `Espacio`, `J` o clic) o saltar la escena (`Esc`) | Antes de cada capítulo y al final |
| Pausa | Continuar, Reiniciar, Menú principal, Configuración, Salir | `Esc` jugando, o al perder la ventana el foco |
| Configuración | Pantalla completa, Ventana, Fondo con parallax, Ayuda en pantalla, Volumen de la música, Volumen de los efectos, Volver | Desde el menú o la pausa |
| Nivel superado | Jugar de nuevo, Menú principal, Salir (muestra el tiempo). En la historia se titula "Capítulo superado" y ofrece Continuar la historia o Ver el final; tras el tutorial, Comenzar la historia | Cruzar el torii o vencer al jefe |
| Has caído | Reintentar, Menú principal, Salir | Quedarse sin corazones |

La navegación es una máquina de estados sin dependencias de pygame (`src/interfaz/menu.py`); `src/interfaz/ui.py` la dibuja y
`src/juego/game.py` ejecuta lo elegido. El mundo solo se actualiza mientras se juega, por eso en pausa queda congelado.
Las pantallas de victoria y derrota ignoran "aceptar" durante 0,6 s para no saltarlas sin querer.

En un mapa, la letra `T` coloca el torii. Se llega a la meta cuando la caja del Ronin cruza una franja de 24 px
en el centro del torii (también saltando). Si el mapa tiene `;arena=columna`, cruzarlo empieza la pelea con el jefe.

## Alcance del dash diagonal (medido en simulación a 60 fps)

| `W` antes de `Shift` | Altura ganada al terminar el dash |
|---|---|
| Al mismo tiempo | 97 px (3 casillas) |
| 3 cuadros (0,05 s) | 134 px |
| 8 cuadros (0,13 s) | 182 px |

## Zona del templo (final del nivel 1)

| Parte | Estado |
|---|---|
| Fondo que cambia de la aldea al recinto del templo | Hecho |
| Torii y muro que cierra el paso | Hecho |
| Patio plano de una pantalla (30 casillas) frente al salón principal | Hecho |
| Escalinata y suelo de piedra propios del templo | Opcional, si queda tiempo |
