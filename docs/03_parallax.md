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

**Capas en bucle (ping-pong).** Una imagen de ancho `w` se dibuja en `x0 + n·w` con `x0 = (-x_cámara·k) mod w`, así el
fondo no se acaba aunque el nivel (7680 px en la zona de pruebas) sea más largo que la imagen. Para que el borde derecho
enlace con el izquierdo sin que la imagen sea repetible, cada capa se guarda como la imagen seguida de su **espejo**: en la
unión los píxeles son idénticos (un test lo comprueba) y el período es `2w`.

**Origen de las imágenes.** Las 5 capas se generaron con Gemini (`docs/prompt_gemini_fondos.md`) y se guardan sin tocar
en `assets/fuentes/gemini/`. `python tools/importar_fondos.py [--preview]` (necesita Pillow) las deja listas en
`assets/images/fondos/`:
1. quita el magenta con borde suave: `m = min(R, B) − G`, `alfa = 1 − clamp((m − 70) / 100)`, y resta `m` a R y B (despill);
2. recorta lo vacío de arriba y deja la base pegada al borde inferior;
3. escala cada capa para que tenga sentido junto al Ronin (58 px de alto): las casas miden unos 90 px;
4. mezcla bruma de atardecer (0 a 30 %, más en las capas cercanas) para bajar el contraste y no competir con los personajes;
5. hace el espejo ping-pong.
El cielo se sube 80 px para que el sol asome sobre las montañas y se le estira el color del horizonte en la parte baja
(el original oscurecía hacia abajo). `tools/generar_fondos.py` es la versión procedural anterior (sale en
`assets/fuentes/procedural/`, no la usa el juego).

**Uso.** `;fondo=aldea` en el archivo del nivel. `F4` activa o desactiva el parallax (útil para mostrar la diferencia
en la presentación).

**Código.** `src/parallax.py` (funciones puras `layer_offset` y `tile_positions`, clases `Layer` y `Parallax`),
`tools/importar_fondos.py`, `tests/test_parallax.py` y `tests/test_importar_fondos.py`.
