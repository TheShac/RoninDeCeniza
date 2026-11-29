# Ronin de Ceniza

Videojuego de plataformas 2D con combate cuerpo a cuerpo, desarrollado en Python con pygame-ce.
Proyecto Semestral 2026 de la asignatura **E.F.P. Fundamentos Teóricos de Videojuegos**,
Ingeniería en Computación e Informática, Universidad de Tarapacá (Arica, Chile).

> Estado: en desarrollo. Entrega y presentación: 02/12/2026.

---

## Acerca del proyecto

*Ronin de Ceniza* es un plataformas de desplazamiento lateral con zombis y peligros en el escenario.
El jugador controla a un ronin que atraviesa una región devastada por una plaga de muertos vivientes. No hay armas de fuego: se combate con la katana, con shuriken y con el **desvío**, una técnica que devuelve los proyectiles enemigos usando álgebra de vectores.

El juego nació de la idea de un run and gun clásico, pero se rediseñó para ser un concepto original:
cambia la mecánica central (combate de precisión y reflejos en lugar de disparos continuos), los enemigos, el objetivo de cada nivel y el estilo visual (tinta sobre papel).

**Enfoque educativo.** La física del juego es visible: el modo debug (`F1`) muestra hitboxes, los vectores velocidad del Ronin y de los proyectiles, el sector circular de los tajos, la ley de reflexión de cada desvío (`v`, la normal `n` y `v'`, con sus números), el cambio de velocidad `Δv = J / m` de las explosiones según la masa, los estados de los enemigos y la velocidad angular y tangencial de las sierras y del garrote del Oni.

## Historia

Hace una generación, el monasterio de Hai-no-Yama encendió en lo alto de la montaña un faro sagrado, cuya luz mantenía en reposo a los muertos del valle. Una noche el faro se apagó. Desde entonces los caídos caminan, y las aldeas arden una tras otra.

El ronin, un samurái sin señor que lleva años vagando por los caminos, regresa al valle y encuentra su antigua aldea en llamas. Entre los muertos reconoce al general bajo cuyo mando sirvió, ahora convertido en una sombra que no descansa. Para detener la plaga, el ronin debe abrirse paso por la aldea hasta el templo de la montaña y volver a encender el faro.

## Características

- Combate con katana: tajo en arco hacia donde mira el Ronin
- Desvío de proyectiles: refleja flechas contra los enemigos
- Shuriken con trayectoria parabólica y rotación, en cantidad limitada
- Objetos que se recogen: té curativo, estuches de shuriken y pergaminos de técnica
- Dos técnicas de espada que se encuentran explorando: contragolpe y corte descendente
- Dash con impulso e invulnerabilidad breve
- Cuatro tipos de enemigos con comportamientos distintos
- Mecánicas de terreno: hielo, lodo, plataformas móviles y sierras
- Escenario temático: tierra, muros de piedra, tejados y tablones atados con cuerdas
- Niveles definidos en archivos de texto: agregar uno nuevo no requiere modificar el código
- Golpes con peso: breve pausa de impacto, temblor de cámara, destello del enemigo y masas distintas
- Sonido de estilo japonés generado por código: koto, shamisen, shakuhachi y taiko, con música de fondo y volumen ajustable
- Indicadores de recarga del dash, del desvío y de las técnicas, y contador de shuriken
- **Modo historia**: introducción, los dos niveles encadenados (las técnicas aprendidas pasan al siguiente) y un final en el que se enciende el faro
- **Práctica**: campo de pruebas o cualquiera de los dos niveles con shuriken sin límite y zombis a pedido
- Menú principal, pausa (también automática al cambiar de ventana), configuración guardada y pantallas de victoria y derrota
- Meta de nivel: cruzar un torii, que abre la pelea con el jefe
- Dos jefes con dos fases: el Samurái Caído (katana) y el Oni de la cumbre (garrote giratorio y rocas)
- Protagonista con 17 animaciones (movimiento, agacharse, dash, tajo, desvío y lanzamiento de pie o agachado, daño y muerte) generadas con un esqueleto de ángulos
- Modo debug para visualizar la física en tiempo real

## Niveles

| Mapa                                            | Ambientación           | Contenido                                                                                                          | Estado                               |
| ----------------------------------------------- | ----------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------------------------------ |
| Tutorial (`tutorial.txt`)                     | Aldea en llamas         | Enseña un control a la vez con letreros: mover, saltar, agacharse, los dos dash y el combate                      | Hecho                                |
| Nivel 1: Aldea en llamas (`nivel1.txt`)       | Atardecer, humo y fuego | Caminantes, corredores, arqueros, hinchados, vacíos, una sierra, una plataforma móvil y el contragolpe           | Jugable de principio a fin, con jefe |
| Nivel 2: Templo de la montaña (`nivel2.txt`) | Nieve y hielo, de noche | Suelo helado, nieve blanda, plataformas lineales y giratorias, elevador, sierras, hinchados y el corte descendente | Jugable de principio a fin, con jefe |
| Campo de práctica (`practica.txt`)           | Aldea en llamas         | Modo pruebas: todas las mecánicas y enemigos (teclas `1` a `7` para generarlos)                               | Hecho                                |

El tutorial y el campo de práctica son de apoyo: los niveles del juego son el 1 y el 2.

Los dos niveles terminan igual: al cruzar el **torii** se cierra el paso y aparece el jefe; se gana al derrotarlo.
En el nivel 1 es el **Samurái Caído** ([docs/07_jefe.md](docs/07_jefe.md)) y en el nivel 2, junto al faro, el **Oni**
([docs/10_oni.md](docs/10_oni.md)). Detalles de los mapas en [docs/05_diseno_niveles.md](docs/05_diseno_niveles.md).

## Cómo se juega

El menú principal ofrece:

- **Modo historia**: cuenta la introducción y juega el nivel 1 y el nivel 2 seguidos, con una escena entre ambos y otra al final. Las escenas se pasan con `Enter`, `Espacio`, `J` o un clic, y se saltan con `Esc`. El avance no se guarda: al volver al menú principal, la historia empieza de nuevo.
- **Jugar: Tutorial**: conviene hacerlo la primera vez; al superarlo se puede comenzar la historia.
- **Práctica**: el campo de práctica o cualquiera de los dos niveles. En los niveles se empieza con las dos técnicas, los shuriken no se acaban, las teclas `1` a `7` generan zombis, y `F1` y luego `F5` llevan cerca del jefe.

En cada nivel se avanza hasta **cruzar el torii**, que es la meta (en los niveles 1 y 2 todavía queda vencer al jefe). Al quedarse sin corazones aparece la pantalla de derrota para reintentar. Bajo los corazones se ve si el dash y el desvío ya están listos y cuántos shuriken quedan. Los controles se muestran arriba durante los primeros 15 s y al pausar.

**Objetos y técnicas.** Los shuriken se gastan (5 al empezar, máximo 10). Por el camino hay **estuches** (+3), **té** (recupera un corazón) y un **pergamino** por nivel con una técnica de espada que ayuda contra su jefe; varios están en repisas fuera del camino directo. Detalles en [docs/11_objetos_y_tecnicas.md](docs/11_objetos_y_tecnicas.md).

Los menús se manejan con `W`/`S` o las flechas y se acepta con `Enter`, `Espacio` o `J` (también con el mouse). En **Configuración** se cambian la pantalla completa, el tamaño de la ventana, el parallax, la ayuda en pantalla y el volumen de la música y de los efectos; los cambios se guardan solos. Si la ventana pierde el foco (por ejemplo con `Alt`+`Tab`) el juego se pausa.

## Controles

| Entrada                            | Acción                                                                                                                                                                           |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `A` / `D` o flechas            | Mover                                                                                                                                                                             |
| `W`, `Espacio` o flecha arriba | Saltar (mantener para más altura)                                                                                                                                                |
| `S` (mantener)                   | Agacharse; si además se mueve, avanza agachado (más lento)                                                                                                                      |
| Clic izquierdo o `J`             | Tajo hacia donde mira el Ronin (hiere en un arco de 120°; el mouse no lo cambia)                                                                                                 |
| Clic derecho o `K`               | Desvío. Clic derecho: la flecha sale hacia el cursor. `K`: hacia la dirección de WASD que mantengas (por defecto, hacia donde mira)                                           |
| `E`                              | Lanzar shuriken                                                                                                                                                                   |
| `S` + tajo en el aire            | Corte descendente (después de encontrar su pergamino)                                                                                                                            |
| `Shift`                          | Dash. Con `W` + `A`/`D` mantenidas sale en diagonal hacia arriba (llega más lejos)                                                                                         |
| `Esc`                            | Pausa (continuar, reiniciar, menú principal, configuración y salir). En los menús, volver                                                                                      |
| `F1`                             | Modo debug (con él: `F2` golpe de prueba, `F3` muerte, `F5` ir cerca de la meta, salvo durante un jefe, `F6` todas las técnicas y shuriken, y `R` reiniciar el nivel) |
| `F4`                             | Fondo con / sin parallax (para comparar la perspectiva; queda guardado)                                                                                                           |
| `F11`                            | Pantalla completa (alterna)                                                                                                                                                       |
| `1` a `7`                      | Solo en Práctica: genera delante del Ronin un zombi (1-2 caminantes, 3-4 corredores, 5-6 arqueros, 7 hinchado)                                                                   |

Notas sobre los controles:

- El Ronin siempre mira hacia donde se mueve (`A`/`D`). El mouse no lo gira: el tajo y el shuriken salen hacia donde mira. Solo el desvío tiene dirección propia.
- `J`, `E` y `K` se pueden usar caminando, saltando, cayendo o agachado. Mientras dura la acción de pie se avanza al 50 % de la velocidad (`ACTION_SPEED_MULT`); agachado, al 40 %, y el Ronin sigue agachado hasta que termina.
- Dash diagonal: si se pulsa `W` un instante antes de `Shift`, el Ronin salta primero y el dash llega más alto.
- Caer al vacío cuesta 1 corazón y devuelve al inicio del nivel.
- Con `F1` se muestran las teclas mantenidas y las acciones recibidas. Sirve para detectar si el teclado "pierde" alguna combinación de teclas pulsadas a la vez (*ghosting*, depende del hardware).
- Las teclas se pueden cambiar en el diccionario `KEYMAP` de `src/juego/game.py`.

## Conceptos de física y matemáticas aplicados

| Concepto              | Aplicación en el juego                                                                                                                                                                                                | Estado       |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| Leyes de movimiento   | Gravedad, salto, aceleración, fricción e inercia (`personajes/player.py`, `nucleo/physics.py`); embestida del corredor y del samurái con aceleración constante (`personajes/enemy.py`, `jefes/samurai.py`) | Implementado |
| Colisiones            | Cajas AABB resueltas por eje con subpasos (`nucleo/physics.py`)                                                                                                                                                      | Implementado |
| Álgebra de vectores  | `Vector2` para posición y velocidad; producto punto en el arco del tajo, knockback; reflexión de las flechas en el desvío (`v' = v − 2(v·n)n`)                                                                | Implementado |
| Impulso y masa        | Explosiones, rugido y golpes cambian la velocidad en `Δv = J / m`: un corredor liviano sale más lejos que el sumo (`personajes/entity.py`, `mundo/combat.py`)                                                  | Implementado |
| Movimiento rotacional | Shuriken giratorio, sierras (`ω`, `v = ω·r`), plataformas circulares, rocas que ruedan y garrote del Oni con aceleración angular (`jefes/oni.py`)                                                            | Implementado |
| Tiro parabólico      | Shuriken, salto de los jefes y rocas del Oni, cuya velocidad se despeja para llegar al Ronin (`objetos/projectile.py`)                                                                                               | Implementado |
| Energía cinética    | Corte descendente: `v² = v₀² + 2gh` y `Ec = ½·m·v²` deciden el daño (`personajes/player.py`)                                                                                                             | Implementado |
| Movimiento armónico  | Los objetos flotan con `y = y₀ + A·sen(ωt)` (`objetos/pickup.py`)                                                                                                                                               | Implementado |
| Perspectiva           | Parallax de fondo en 5 capas (`x = -x_cámara · k`, capas en bucle); `k` se deduce de la proyección en [docs/03](docs/03_parallax.md)                                                                             | Hecho        |

## Tecnologías

- Python 3.11 o superior
- [pygame-ce](https://pyga.me/) (versión comunitaria de pygame)
- Visual Studio Code
- Pillow (opcional, solo para regenerar sprites, fondos y piezas del escenario con `tools/`)
- Niveles en texto plano (`levels/*.txt`)

### Por qué pygame-ce y no GFC

GFC es opcional en el enunciado. Se eligió pygame-ce porque se instala con `pip` igual en cualquier equipo, usa SDL 2 y no
trae motor de física, así que las leyes de movimiento, las colisiones, los vectores, la rotación y la perspectiva quedan
escritos y a la vista en el proyecto. La comparación completa está en [docs/13_biblioteca.md](docs/13_biblioteca.md).

## Instalación y ejecución

**En Windows, con doble clic:** abrir `Jugar.bat`, en la carpeta del proyecto. La primera vez crea el entorno e instala
pygame-ce (necesita Python y conexión a internet); después abre el juego directamente.

Para hacerlo a mano se necesitan Python 3.11 o superior y Git. Instrucciones para Windows (PowerShell):

```powershell
git clone https://github.com/TheShac/RoninDeCeniza.git
cd RoninDeCeniza
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/main.py
```

Si PowerShell bloquea la activación del entorno virtual, ejecutar una vez
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. En VS Code, seleccionar el intérprete de `.venv`
con `Ctrl+Shift+P` > "Python: Select Interpreter".

La carpeta `.venv` no se versiona: cada equipo crea la suya a partir de `requirements.txt`.

### Configuración y tamaño de la ventana

Por defecto la ventana ocupa tu pantalla (descontando las barras de título y de tareas). Se cambia en `config.json`, en la
carpeta del proyecto. El archivo es de cada equipo (no se versiona) y el juego lo crea al cambiar un ajuste:

```json
{
  "ancho": "auto",
  "alto": "auto",
  "pantalla_completa": false,
  "parallax": true,
  "ayuda": true,
  "volumen_musica": 50,
  "volumen_efectos": 80
}
```

Estos valores también se cambian desde el menú **Configuración**, que vuelve a guardar el archivo.

- `ancho` y `alto`: píxeles (por ejemplo `1280` y `720`) o `"auto"`. Se pueden fijar por separado. El mínimo es 480x270.
- `pantalla_completa`: `true` para abrir a pantalla completa. `F11` lo alterna dentro del juego y queda guardado.
- `parallax` y `ayuda`: fondo en capas y ayuda de controles en pantalla (`true` o `false`).
- `volumen_musica` y `volumen_efectos`: de `0` (silencio) a `100`. En el menú cambian de 10 en 10.
- La ventana también se puede redimensionar con el mouse.
- El juego se dibuja siempre en un lienzo de 960x544 y se escala a la ventana **sin deformarse** (si la proporción no coincide quedan barras negras). Así la jugabilidad es idéntica en cualquier tamaño.
- Si `config.json` falta o está mal escrito, se usan los valores por defecto.

### Galería de animaciones

`python tools/sprites/ver_animaciones.py` (Ronin) o `python tools/sprites/ver_animaciones.py zombi` (una fila por variante) muestran todas las animaciones en bucle. La ventana nunca supera el tamaño de tu pantalla: si no caben, se desplaza con la rueda del mouse, las flechas arriba/abajo, `RePág`/`AvPág` o `Inicio`/`Fin`.

### Sonido

Los efectos de `assets/sounds/` y la música de `assets/music/` se generan con `python tools/sonido/generar_sonidos.py` y
`python tools/sonido/generar_musica.py` (solo usan la biblioteca estándar). Imitan instrumentos japoneses con modelos de ondas:
cuerda pulsada, membranas, parciales amortiguados y ruido filtrado. La explicación está en [docs/12_sonido.md](docs/12_sonido.md).
Sin dispositivo de audio el juego funciona igual, en silencio.

### Pruebas

```powershell
python -m unittest discover -s tests -v
```

Casi todas las pruebas usan su propio nivel fijo (`tests/niveles/pruebas.txt`). `tests/mapas/test_niveles.py` revisa además los
mapas del menú: con la física del juego (sin enemigos) busca un camino hasta cada torii, y comprueba las medidas de los
obstáculos del tutorial; si se cambia de lugar un obstáculo de `tutorial.txt`, hay que actualizar esa prueba.
Cubren la física (gravedad, salto, frenado, hielo, colisiones), el combate, los enemigos, las plataformas y peligros,
el parallax, los menús, el Modo historia, la meta, la configuración y el sonido. Las pruebas que revisan las herramientas de
arte necesitan Pillow y, sin él, se omiten (`pip install pillow` para correrlas todas).

## Estructura del repositorio

```
RoninDeCeniza/
  src/          código fuente en carpetas (ver "Organización del código"); main.py es el punto de entrada
  tests/        pruebas automáticas: jugador/, enemigos/, fisica/, mapas/, pantallas/, general/,
                ayudas/ (código que comparten) y niveles/ (mapa fijo de pruebas)
  tools/        sprites/ (y galería), escenario/, fondos/, gemini/ (importadores) y sonido/
  levels/       mapas de los niveles (.txt)
  assets/
    images/     ronin/, zombi/<tipo>/, jefe/, oni/, fondos/ (parallax), tiles/<tema>/ (escenario) y objetos/ (torii, té, estuche y pergaminos)
    fuentes/    imágenes originales de Gemini (fondos, templo, torii y jefes)
    sounds/     efectos de sonido (.wav)
    music/      música de fondo en bucle (.wav)
  docs/         documentación de diseño
  Jugar.bat     abre el juego con doble clic (Windows)
  requirements.txt
```

## Organización del código

| Carpeta de `src/` | Módulos                                                                               | Qué hace                                                                                              |
| ------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| (raíz)             | `main`                                                                               | Punto de entrada: `python src/main.py`                                                               |
| `juego/`          | `game`, `config`, `controls`, `sound`                                          | Ventana y bucle principal, teclado y mouse, ajustes y sonido                                           |
| `interfaz/`       | `menu`, `story`, `ui`, `hud`                                                   | Menús, textos del Modo historia y marcador sobre la partida                                           |
| `mundo/`          | `world`, `level`, `camera`, `combat`, `effects`                              | `World` guarda todo lo que hay en el nivel y lo actualiza en un orden fijo; no depende de la ventana |
| `personajes/`     | `entity`, `player`, `enemy`                                                      | `Entity` (posición, velocidad, masa) es la base del Ronin, los zombis y los jefes                   |
| `jefes/`          | `boss`, `samurai`, `oni`                                                         | `Boss` es la base de los dos jefes                                                                   |
| `objetos/`        | `projectile`, `hazard`, `moving_platform`, `pickup`                            | `Projectile` es la base de shuriken, flechas, rocas y ondas; `Pickup`, de lo que se recoge         |
| `graficos/`       | `world_view`, `debug_view`, `story_view`, `parallax`, `tiles`, `animation` | Dibujan sin cambiar el mundo                                                                           |
| `nucleo/`         | `settings`, `physics`                                                              | Todos los valores ajustables; colisiones y vectores                                                    |

```mermaid
classDiagram
    Entity <|-- Player
    Entity <|-- Walker
    Walker <|-- Runner
    Walker <|-- Archer
    Walker <|-- Bloater
    Entity <|-- Boss
    Boss <|-- Samurai
    Boss <|-- Oni
    Projectile <|-- Shuriken
    Projectile <|-- Reflectable
    Projectile <|-- Shockwave
    Reflectable <|-- Arrow
    Reflectable <|-- AshWave
    Reflectable <|-- Rock
    Pickup <|-- Tea
    Pickup <|-- ShurikenCase
    Pickup <|-- Scroll
    Scroll <|-- CounterScroll
    Scroll <|-- PlungeScroll
    World --> "*" Pickup
    Game --> World
    Game --> Flow
    Game --> StoryView
    World --> Level
    World --> Player
    World --> "*" Walker
    World --> "0..1" Boss
    World --> "*" Projectile
```

## Documentación

| Documento                                                           | Contenido                                                                   |
| ------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| [docs/01_protagonista.md](docs/01_protagonista.md)                   | El Ronin: atributos, movimiento, habilidades y estados                      |
| [docs/02_enemigos.md](docs/02_enemigos.md)                           | Enemigos y peligros del escenario                                           |
| [docs/03_parallax.md](docs/03_parallax.md)                           | Fondo con parallax y perspectiva                                            |
| [docs/04_plataformas.md](docs/04_plataformas.md)                     | Piezas del escenario y plataformas                                          |
| [docs/05_diseno_niveles.md](docs/05_diseno_niveles.md)               | Decisiones de diseño: meta, jefe, pausa y reglas                           |
| [docs/06_prompts_gemini_templo.md](docs/06_prompts_gemini_templo.md) | Prompts para el templo, el torii, el jefe y personajes                      |
| [docs/07_jefe.md](docs/07_jefe.md)                                   | El Samurái Caído: arena, ataques, estados, física y dificultad           |
| [docs/08_nivel2.md](docs/08_nivel2.md)                               | Nivel 2: recorrido, física y apariencia                                    |
| [docs/09_prompts_gemini_nieve.md](docs/09_prompts_gemini_nieve.md)   | Prompts para el fondo nevado                                                |
| [docs/10_oni.md](docs/10_oni.md)                                     | El Oni: arena, ataques, estados, física y dificultad                       |
| [docs/11_objetos_y_tecnicas.md](docs/11_objetos_y_tecnicas.md)       | Shuriken limitados, objetos, técnicas, su física y dificultad             |
| [docs/12_sonido.md](docs/12_sonido.md)                               | Efectos y música de estilo japonés, volumen y física de los instrumentos |
| [docs/13_biblioteca.md](docs/13_biblioteca.md)                       | Por qué pygame-ce en lugar de GFC                                          |

## Estado del desarrollo

- [X] Estructura del proyecto, bucle principal con delta time y modo debug
- [X] Jugador: movimiento, gravedad, salto variable y colisiones
- [X] Carga de niveles desde archivos de texto y cámara con seguimiento
- [X] Diseño del Ronin y sus animaciones
- [X] Agacharse, avanzar agachado y dash
- [X] Shuriken (trayectoria parabólica y rotación)
- [X] Tajo con arco de daño, zombi caminante (aldeano y samurái), vida en corazones y knockback
- [X] Zombi corredor (campesino y ashigaru) con embestida acelerada y aturdimiento
- [X] Flechas, zombi arquero (cazador y kyudoka), desvío con reflexión de vectores y shuriken
- [X] Zombi hinchado (luchador de sumo): se infla y explota con impulso radial y reacción en cadena
- [X] Sierras giratorias (fijas y con riel): movimiento rotacional y colisión círculo contra caja
- [X] Suelo de hielo (`~`) y plataformas móviles lineales y circulares (arrastre, empuje, momentum al saltar)
- [X] Suelo de lodo (`=`): se camina a la mitad de velocidad y se salta más bajo (también frena a los zombis)
- [X] Fondo con parallax del nivel 1 y plataformas con la temática de la aldea
- [X] Tajo, desvío y shuriken agachado; correcciones del dash ante explosiones, tajo contra muros, salto según FPS y caída al vacío
- [X] Menú principal, pausa, configuración, victoria y derrota
- [X] Meta de nivel con el torii
- [X] Fondo de la zona del templo (cambio gradual) y torii
- [X] Tutorial y nivel 1 con su jefe, el Samurái Caído
- [X] Nivel 2 con su tema de nieve, su fondo y su jefe, el Oni
- [X] Efectos de sonido, golpes con peso e indicadores de recarga
- [X] Objetos, shuriken limitados, dos técnicas de espada y niveles más largos
- [X] Sonido de estilo japonés, música de fondo y volumen ajustable
- [X] Modo historia con introducción y final, y práctica en cualquiera de los niveles
- [ ] Informe de desarrollo, manual de usuario y presentación

## Créditos y licencias

- Autor: _Leonardo Rodriguez_
- Asignatura: E.F.P. Fundamentos Teóricos de Videojuegos. Profesor: Raúl Herrera A.
- Fondos de la aldea: generados con Gemini (ver [docs/prompt_gemini_fondos.md](docs/prompt_gemini_fondos.md)) y procesados con `tools/gemini/importar_fondos.py`.
- Fondo del templo, torii y jefe: generados con Gemini (ver [docs/06_prompts_gemini_templo.md](docs/06_prompts_gemini_templo.md)) y procesados con `tools/gemini/importar_fondos.py` y `tools/gemini/importar_jefe.py`.
- Fondo del nivel 2: generado con Gemini (ver [docs/09_prompts_gemini_nieve.md](docs/09_prompts_gemini_nieve.md)) y procesado con `tools/gemini/importar_fondos.py`.
- Objetos que se recogen: generados con Gemini (ver [docs/11_objetos_y_tecnicas.md](docs/11_objetos_y_tecnicas.md)) y procesados con `tools/gemini/importar_objetos.py`.
- Oni, garrote y roca: generados con Gemini (ver [docs/10_oni.md](docs/10_oni.md)) y procesados con `tools/gemini/importar_oni.py`.
- Sprites de personajes, piezas del escenario, efectos de sonido y música: generados con los scripts de `tools/`.
