# Plataformas y piezas del escenario

El tema `aldea` (`;tema=aldea` en el archivo del nivel) reemplaza los bloques lisos por piezas dibujadas. Solo cambia
el aspecto: las colisiones siguen siendo cajas de 32 x 32 px (los tablones móviles, de 16 px de alto).

## Qué pieza se usa

No hay letras nuevas en el mapa. Cada bloque se clasifica según sus vecinos (`src/graficos/tiles.py`):

| En el mapa | Pieza |
|---|---|
| `#` unido a la última fila, a la altura del suelo o más abajo | Tierra apisonada, con pasto seco y ceniza arriba |
| `#` unido a la última fila y sobre el suelo (pilares y bordes) | Muro de piedra (*ishigaki*) |
| `#` flotante de una casilla de grosor | Tejado de tejas (*kawara*) sobre una viga |
| `#` flotante más grueso | Muro de piedra |
| `~` | Hielo |
| `=` | Lodo de arrozal |
| `;plataforma=...` | Tablones atados con cuerdas |

El borde superior de cada pieza marca dónde se pisa. Las zanjas se rellenan con un color oscuro.

![Vista previa](img/plataformas_aldea.png)

## Regenerar las piezas

`python tools/escenario/generar_tiles.py --preview` (necesita Pillow) crea los PNG en `assets/images/tiles/aldea/` y la vista
previa. Para usar dibujos propios basta reemplazar los PNG respetando el tamaño y la cantidad de variantes.

Un nivel sin `;tema=` se dibuja con los bloques lisos.

## Tema nieve

El nivel 2 usa `;tema=nieve` (`python tools/escenario/generar_tiles_nieve.py`, piezas en `assets/images/tiles/nieve/`). Las
mismas reglas de clasificación, con roca y muros nevados; `~` es hielo azul y `=` nieve blanda (frena igual que el lodo).
