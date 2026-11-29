# Objetos y técnicas

El Ronin empieza cada nivel con lo básico y mejora lo que encuentra por el camino. Explorar tiene premio: las
provisiones y los pergaminos suelen estar en repisas y desvíos.

![Objetos](img/objetos.png)

## Shuriken limitados

| Regla | Valor (`nucleo/settings.py`) |
|---|---|
| Al empezar un nivel | 5 (`SHURIKEN_START`) |
| Máximo | 10 (`SHURIKEN_MAX`) |
| Cada estuche | +3 (`SHURIKEN_PICKUP`) |
| Al llegar al jefe | Se garantiza un mínimo de 5 |

Se gastan cuando la estrella sale de la mano: si un golpe interrumpe el lanzamiento, no se pierde. Sin shuriken suena un
aviso y el contador se pone rojo. En práctica no se acaban.

## Objetos

| Objeto | Letra en el mapa | Efecto | Si no se necesita |
|---|---|---|---|
| Té curativo | `V` | Recupera 1 corazón | Con la vida llena se queda en el mapa |
| Estuche de shuriken | `S` | +3 shuriken | Con 10 se queda en el mapa |
| Pergamino rojo | `G` | Enseña el **contragolpe** | |
| Pergamino azul | `D` | Enseña el **corte descendente** | |

- Al caer al vacío se conserva lo recogido (y no vuelve a aparecer). Al reiniciar el nivel todo vuelve a empezar.
- En el Modo historia, las técnicas aprendidas pasan al capítulo siguiente; al reintentar un capítulo se vuelve a las
  que se tenían al empezarlo. En práctica, los niveles empiezan con las dos.
- Código: `objetos/pickup.py` (`Pickup` es la base de `Tea`, `ShurikenCase` y `Scroll`).
- Física: para que se noten, flotan con un **movimiento armónico simple**, `y = y0 + A·sen(ωt)`, con `A = 3 px` y
  `ω = 3 rad/s` (período 2,1 s). Solo se mueve el dibujo; la caja que se toca queda quieta.

## Contragolpe (nivel 1)

Tras un desvío certero (una flecha, una onda o el tajo del Samurái) queda una ventana de **1,5 s** en la que el siguiente
tajo hace **3** de daño en vez de 1 (contra un jefe aturdido, el doble: 6). Un rombo rojo sobre la cabeza y el indicador
"Contra" muestran que está listo. El tajo se puede pulsar de inmediato, sin esperar a que termine el desvío. Recibir un
golpe hace perder la oportunidad.

## Corte descendente (nivel 2)

En el aire, `S` + ataque. El Ronin se suspende 0,08 s y cae en picada con la hoja hacia abajo; solo puede corregir un
poco hacia los lados. Recarga: 1,5 s.

**Física.** Empieza a caer con `v0 = 600 px/s` y la gravedad lo acelera, así que al impactar tras bajar una altura `h`:

```
v² = v0² + 2·g·h              (g = 2200 px/s²)
Ec = ½·m·v²                   (energía cinética del impacto)
daño = 1 + (v / 520)², sin decimales y con máximo 4
```

| Caída desde que empieza la picada | Rapidez al impactar | Daño |
|---|---|---|
| Menos de 41 px | 600 a 735 px/s | 2 |
| De 41 a 103 px | 735 a 901 px/s | 3 |
| Más de 103 px (unas 3 casillas) | Más de 901 px/s | 4 |

| Contra | Qué pasa |
|---|---|
| Zombis | La hoja los atraviesa y el Ronin sigue cayendo; al tocar el suelo, la sacudida hiere (1) a los que estén al lado |
| Rocas del Oni | Las rompe |
| Jefe en guardia o avisando un ataque | Desde arriba la guardia no basta, pero solo le quita 1 |
| Jefe abierto o aturdido | Todo el daño (aturdido, el doble) |
| Oni mientras se recupera | Además lo deja aturdido 1,2 s |
| Cualquier jefe | El Ronin rebota (`v = (±230, −620) px/s`): el jefe pesa mucho más |

Con `F1` se ven la caja de la hoja, la rapidez, el daño de cada impacto y la energía cinética. `F6` (con `F1`) entrega
las dos técnicas y 10 shuriken, para probar o para la demostración.

## Dificultad

Jugadores automáticos (`tests/ayudas/arena_prueba.py`), 20 peleas con distinto azar. Los jefes se pueden vencer sin
técnicas; con ellas es más rápido, y repetir solo el corte descendente no sirve.

| Jefe y jugador | Gana | Tiempo medio |
|---|---|---|
| Samurái, cuidadoso sin técnicas | 20 de 20 | 55 s |
| Samurái, cuidadoso con contragolpe | 20 de 20 | 40 s |
| Samurái, solo cortes descendentes | 0 de 20 | |
| Oni, cuidadoso sin técnicas | 20 de 20 | 31 s |
| Oni, cuidadoso usando el corte descendente | 20 de 20 | 23 s |
| Oni, sin usar el desvío | 2 de 20 | 86 s |
| Oni, sin usar el desvío pero con el corte descendente | 16 de 20 | 31 s |
| Oni, solo cortes descendentes | 0 de 20 | |

Son medidas de simulación, no de personas.

## Imágenes

Generadas con Gemini en una sola hoja, `assets/fuentes/gemini/objetos.png`: los cuatro objetos en fila sobre magenta
plano, con el fondo de la aldea como referencia de estilo. Se pidieron formas grandes y contorno grueso para que se
reconozcan a unos 32 px, y sin texto.

`python tools/gemini/importar_objetos.py --preview` (necesita Pillow) quita el magenta, aclara el vapor, separa los
objetos, los reduce con una misma escala (el más alto mide 40 px) y los deja en `assets/images/objetos/`.
`tools/escenario/generar_objetos.py` dibuja una versión provisional solo si falta la imagen de Gemini.
