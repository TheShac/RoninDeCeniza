# Parallax y perspectiva

**Idea.** Al mover la vista, lo cercano cruza el campo visual rápido y lo lejano casi no se mueve. El fondo se divide en
capas y cada una se desplaza una fracción `k` del movimiento de la cámara:

```
desplazamiento de la capa = - x_cámara · k        (k = 0: fija, k = 1: se mueve con el mundo)
```

| Capa (nivel 1, `;fondo=aldea`) | k    | Contenido                                   |
|--------------------------------|------|---------------------------------------------|
| cielo                          | 0,00 | atardecer, humo y sol rojo, fijo            |
| montañas lejos                 | 0,18 | cordillera clara con niebla                 |
| montañas cerca                 | 0,34 | cordillera oscura con pinos                 |
| aldea                          | 0,58 | casas de madera, algunas en llamas, torii   |
| árboles                        | 0,82 | árboles secos con brasas                    |
| suelo, enemigos y Ronin        | 1,00 | el mundo del juego                          |

## De dónde sale `k`: la perspectiva

En una cámara estenopeica, un punto situado a una profundidad `Z` y a una distancia lateral `X` se proyecta en la
pantalla en

```
x_pantalla = f · (X − x_cámara) / Z          (f: distancia focal)
```

Si la cámara avanza `Δx`, ese punto se mueve en pantalla `Δx_pantalla = − f · Δx / Z`: **cuanto más lejos, menos se
mueve**. El plano donde se juega (profundidad `Z₀`) debe moverse lo mismo que la cámara, `− Δx`, así que `f = Z₀`.
Entonces una capa a profundidad `Z` se desplaza `− Δx · Z₀ / Z`, y su factor es

```
k = Z₀ / Z          o bien          Z = Z₀ / k
```

| Capa | k | Profundidad que representa (en veces la del plano de juego) |
|---|---|---|
| cielo | 0,00 | infinita: no se mueve |
| montañas lejos | 0,18 | 5,6 |
| montañas cerca | 0,34 | 2,9 |
| aldea | 0,58 | 1,7 |
| árboles | 0,82 | 1,2 |
| Ronin y suelo | 1,00 | 1 |

La proyección también haría ver más pequeño lo lejano (en la misma proporción `k`). En un juego 2D eso se resuelve al
preparar cada imagen: se escala una sola vez, y en el juego solo se calcula el desplazamiento. Los factores se eligieron
para que la separación entre capas se note, no a partir de distancias medidas.

**Capas en bucle (ping-pong).** Una imagen de ancho `w` se dibuja en `x0 + n·w` con `x0 = (-x_cámara·k) mod w`, así el
fondo no se acaba aunque el nivel (8192 px en el nivel de práctica) sea más largo que la imagen. Para que el borde derecho
enlace con el izquierdo sin que la imagen sea repetible, cada capa se guarda como la imagen seguida de su **espejo**: en la
unión los píxeles son idénticos (un test lo comprueba) y el período es `2w`.

**Origen de las imágenes.** Las 5 capas se generaron con Gemini (`docs/prompt_gemini_fondos.md`) y se guardan sin tocar
en `assets/fuentes/gemini/`. `python tools/gemini/importar_fondos.py [--preview]` (necesita Pillow) las deja listas en
`assets/images/fondos/`:
1. quita el magenta con borde suave: `m = min(R, B) − G`, `alfa = 1 − clamp((m − 70) / 100)`, y resta `m` a R y B (despill);
2. recorta lo vacío de arriba y deja la base pegada al borde inferior;
3. escala cada capa para que tenga sentido junto al Ronin (58 px de alto): las casas miden unos 90 px;
4. mezcla bruma de atardecer (0 a 30 %, más en las capas cercanas) para bajar el contraste y no competir con los personajes;
5. hace el espejo ping-pong.
El cielo se sube 80 px para que el sol asome sobre las montañas y se le estira el color del horizonte en la parte baja
(el original oscurecía hacia abajo). `tools/fondos/generar_fondos.py` es la versión procedural anterior (sale en
`assets/fuentes/procedural/`, no la usa el juego).

## Zona del templo

Al final del nivel 1 el fondo cambia de la aldea al recinto de un templo (`;zona=templo,280` en el mapa). El cielo y las
montañas siguen; cambian las dos capas cercanas:

| Capa nueva    | k    | Reemplaza a | Contenido                                              |
|---------------|------|-------------|--------------------------------------------------------|
| muralla       | 0,58 | aldea       | muralla de yeso, tejados y pagoda                      |
| salón         | 0,72 | (una sola)  | salón principal con escalinata                         |
| cedros        | 0,82 | árboles     | cedros altos y faroles de piedra                       |

**Cambio gradual.** El avance va de 0 a 1 mientras el centro de la vista recorre 14 casillas,
`t = suave((x_centro − inicio) / ancho)` con `suave(t) = t²(3 − 2t)`. En la primera mitad la capa nueva aparece encima
(`alfa = 2t`) y en la segunda la antigua se desvanece (`alfa = 2 − 2t`), así el fondo nunca queda transparente.

**Anclaje.** El salón y el claro entre los cedros se ubican respecto a un punto `X` del mundo (416 px a la izquierda del
torii): `x_pantalla = ancho/2 + (X − x_centro) · k`. Así, al llegar a la meta, el salón queda a la vista junto al torii.

El importador convierte además el torii de Gemini (`assets/images/objetos/torii.png`, 247 x 180 px) y limpia la niebla
y el humo mezclados con el magenta (los lleva a un gris cálido para que no queden rosados).

**Uso.** `;fondo=aldea` en el archivo del nivel. `F4` activa o desactiva el parallax (útil para mostrar la diferencia
en la presentación); la elección queda guardada en `config.json`.

## Nivel 2: montaña nevada

`;fondo=nieve` usa cinco capas con los mismos factores `k` que la aldea (cielo con luna, montañas lejos, montañas cerca,
monasterio y pinos) y `;zona=cumbre,296` agrega el faro (`k = 0,72`), anclado junto al torii; en esa zona los
pinos se anclan al mismo punto, con el claro entre dos grupos delante del faro. Las capas sin imagen de Gemini usan
las provisionales de `tools/fondos/generar_fondo_nieve.py` (ver [08_nivel2.md](08_nivel2.md)).

**Código.** `src/graficos/parallax.py` (funciones puras `layer_offset` y `tile_positions`, clases `Layer` y `Parallax`),
`tools/gemini/importar_fondos.py`, `tests/pantallas/test_parallax.py`, `tests/mapas/test_templo.py` y `tests/pantallas/test_importar_fondos.py`.
