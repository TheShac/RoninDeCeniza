# Nivel 2: Templo de la montaña

El Ronin sube de noche hasta el monasterio, donde está el faro sagrado. Es el nivel difícil: el peligro principal ya no
son los enemigos solos, sino el **terreno en movimiento** y el suelo que cambia cómo se controla al Ronin. Al cruzar
el torii junto al faro aparece el **Oni** ([10_oni.md](10_oni.md)): se gana al derrotarlo.

## Recorrido (`levels/nivel2.txt`, 347 casillas)

| Columnas | Contenido |
|---|---|
| 1–42 | Hielo sin peligro y después con un caminante |
| 43–68 | Terrazas de piedra con arquero; hielo antes de un vacío de 4 casillas |
| 69–86 | Nieve blanda |
| 87–132 | Terrazas altas: subiendo de repisa en repisa se llega al **pergamino del corte descendente**; abajo, tres zombis para estrenarlo y un vacío |
| 133–138 | Nieve blanda y un corredor |
| 139–159 | Zanja de 12 casillas con plataforma de ida y vuelta, y un elevador de 7 casillas |
| 160–179 | Repisa alta con arquero y bajada en escalones |
| 180–204 | Sierras: una fija, una que sube y baja y una que recorre el hielo |
| 205–226 | Dos plataformas giratorias en sentidos opuestos, con un pilar de descanso entre ellas |
| 227–231 | Descanso |
| 232–277 | Paso helado: hielo con sierra, corredor, zanja con plataforma móvil, hinchado y repisa con provisiones |
| 278–289 | Hinchado entre dos caminantes sobre el hielo |
| 290–302 | Última terraza con arquero y salto de 5 casillas |
| 303–316 | Guardia del templo (hinchado y corredor) |
| 317–346 | Arena del Oni: el torii está en la columna 320 y al cruzarlo se cierra el paso |

Desde la columna 296 aparece el faro en el fondo (`;zona=cumbre,296`). Hay 6 estuches y 4 tés.

## Física que se ve

| Elemento | Concepto | Valores |
|---|---|---|
| Hielo (`~`) | Aceleración y fricción reducidas (agarre ×0,10) | Frenar desde 300 px/s: `d = v²/2a` ≈ 205 px (≈ 6 casillas); en suelo normal, ≈ 20 px |
| Nieve blanda (`=`) | Rapidez máxima ×0,50 y de despegue ×0,75 | Altura de salto `h = v²/2g`: 56 % de la normal |
| Plataforma de ida y vuelta | MRU con onda triangular | 70 px/s; recorre 288 px: período 8,2 s |
| Elevador | MRU vertical; al saltar se conserva su velocidad | 70 px/s; sube 224 px: período 6,4 s |
| Plataformas giratorias | Movimiento circular uniforme, `v = ω·r` | `ω = ±0,8 rad/s`, `r = 80 px`: 64 px/s, período 7,9 s |
| Sierras | Rotación y colisión círculo contra caja | `ω = 18 rad/s`; los rieles van a 80 y 90 px/s |
| Corte descendente | Caída acelerada y energía cinética, `v² = v0² + 2gh` | Ver [11_objetos_y_tecnicas.md](11_objetos_y_tecnicas.md) |

La nieve blanda usa la misma física que el lodo del nivel de práctica; cambia solo el dibujo (lo decide el tema).

## Apariencia

- `;tema=nieve`: piezas en `assets/images/tiles/nieve/` (`python tools/escenario/generar_tiles_nieve.py`). Roca y muros con nieve
  encima, tejados nevados, hielo azul brillante, nieve blanda en montículos y tablones nevados.
- `;fondo=nieve` y `;zona=cumbre`: cinco capas con parallax (cielo con luna, dos cordilleras, monasterio y pinos) más
  el faro. Las seis imágenes son de Gemini. `tools/fondos/generar_fondo_nieve.py` dibuja una versión provisional solo de las
  capas que no tengan su imagen. En la cumbre, los pinos dejan un claro anclado delante del faro.
- Para usar imágenes de Gemini ([09_prompts_gemini_nieve.md](09_prompts_gemini_nieve.md)): guardarlas en
  `assets/fuentes/gemini/` y ejecutar `python tools/gemini/importar_fondos.py`. Cada imagen reemplaza solo su capa; pueden
  llegar de a una.

## Comprobaciones

`tests/mapas/test_niveles.py` busca con la física real (sin enemigos) un camino hasta el torii, comprueba que las plataformas
bastan sin usar el dash y que sin ellas y sin dash no se cruza la primera zanja. Con dash se pueden saltar algunos
tramos: es un atajo para quien lo domine. La dificultad con enemigos hay que ajustarla jugando.
