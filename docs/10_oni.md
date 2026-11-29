# Jefe del nivel 2: el Oni de la cumbre

Un demonio que custodia el faro sagrado. Código en `src/jefes/oni.py` (la clase `Oni` hereda de `Boss`, en `src/jefes/boss.py`); sus
rocas y ondas en `src/objetos/projectile.py`; valores en `src/nucleo/settings.py` (bloques `BOSS_*`, `ONI_*` y `ROCK_*`).

## La arena

- Al cruzar el torii del nivel 2 se levanta un muro detrás del Ronin, la cámara queda fija con el faro al fondo, se
  recuperan los corazones y el Oni cae desde arriba.
- En el mapa: `;arena=317` y `;jefe=oni` (sin `;jefe=` pelea el Samurái Caído).
- Se gana al derrotarlo. Si el Ronin cae, "Reintentar" reinicia el nivel completo.
- Para probar la pelea: `F1` y luego `F5` dejan al Ronin poco antes del torii.

## Regla del combate

La misma del nivel 1: mientras camina o avisa un ataque (`!`) **bloquea** de frente. Queda abierto mientras ataca,
mientras se recupera y **aturdido** (cada golpe vale doble). Vida: 28.

## Ataques

| Ataque | Aviso | Cómo se evita | Oportunidad |
|---|---|---|---|
| Garrotazo (de cerca) | Levanta el garrote | Alejarse (alcanza unos 145 px desde su cuerpo) o atravesarlo con el dash. **No se puede desviar** | Queda apoyado 1,0 s |
| Salto aplastante | Marca roja en el suelo | Salir de la marca y saltar las dos ondas | Queda abierto 1,0 s |
| Roca (de lejos) | La sostiene sobre la cabeza | Apartarse, **romperla** con un tajo o **devolverla** con el desvío | Devuelta le quita 2 y lo aturde 1,0 s |

**Fase 2** (mitad de la vida): ruge y empuja al Ronin (sin daño); avisa y se recupera en un 78 % del tiempo, camina
más rápido, lanza **tres rocas** (una cada 0,55 s) y cada garrotazo levanta una **onda** por el suelo.

## Estados

```mermaid
stateDiagram-v2
    [*] --> intro
    intro --> land: toca el suelo
    land --> guard
    guard --> windup: elige ataque
    windup --> swing
    windup --> leap
    windup --> throw
    swing --> recover
    leap --> recover: aterriza
    throw --> recover
    recover --> guard
    throw --> stun: roca devuelta
    recover --> stun: roca devuelta
    stun --> guard
    guard --> roar: vida a la mitad
    recover --> roar: vida a la mitad
    stun --> roar: vida a la mitad
    roar --> guard
    recover --> dead: sin vida
    stun --> dead: sin vida
    dead --> [*]
```

El diagrama resume los caminos principales: `roar`, `stun` y `dead` pueden llegar desde otros estados en que reciba
el golpe correspondiente.

## Física y matemáticas

### Garrotazo: movimiento rotacional

El garrote es una imagen aparte que gira alrededor del puño, con **aceleración angular constante**, de −150° a 30°
(0° = hacia adelante, positivo = hacia abajo) en `T = 0,30 s`:

- `θ(t) = θ₀ + Δθ·(t/T)²`, con `Δθ = 180° = π rad`
- `α = 2Δθ/T² ≈ 70 rad/s²`
- `ω(t) = α·t`, hasta unos 21 rad/s
- velocidad de la punta respecto de la mano: `v = ω·r`, con `r = 94 px`, hasta unos 1970 px/s
- posición de la punta: `punta = mano + r·(cos θ, sin θ)`; la imagen se gira el mismo ángulo

El golpe se detecta por la distancia entre la caja del Ronin y los segmentos hombro–mano y mano–punta. Como la punta
es muy rápida, en cada cuadro se revisan ángulos intermedios (cada 5° o menos) para que no la "salte".

### Rocas: tiro parabólico

Se conoce dónde está el Ronin y se **despeja** la velocidad inicial para pasar por ahí tras un tiempo `T`:

- `v_x = Δx / T` y `v_y = (Δy − g·T²/2) / T`, con `g = 900 px/s²`
- `T = distancia horizontal / 420`, limitado entre 0,70 y 1,10 s
- cada cuadro: `y = y + (v_y anterior + v_y nueva)/2 · dt`, exacto con aceleración constante
- giran como una rueda de su radio: `ω = v_x / r`, con `r = 20 px`

Al **desviarla** se calcula el mismo tiro hacia el Oni (`T = distancia / 620`, entre 0,35 y 0,80 s). Contra las rocas
la hoja cubre además 30 px sobre la cabeza, porque caen desde arriba.

### Otros

| Concepto | Dónde | Fórmula |
|---|---|---|
| Tiro parabólico | Salto sobre la posición del Ronin | `v_y = −g·T/2`, `v_x = (x_objetivo − x)/T`, con `T = 0,9 s` |
| Impulso radial | Rugido | dirección `d/|d|`, intensidad decreciente con la distancia |
| Movimiento circular | Estrellas del aturdimiento | `θ = ω·t` |

Con `F1` se ven el segmento del garrote y sus valores `θ`, `ω` y `v` en vivo.

## Ajuste de la dificultad

Jugadores automáticos (`tests/ayudas/arena_prueba.py`), 20 peleas con distinto azar:

| Jugador | Gana | Observación |
|---|---|---|
| Esquiva, devuelve las rocas y pega solo cuando está abierto | 20 de 20 | Entre 22 y 38 s; termina con unos 4 corazones |
| El mismo sin usar el desvío (se aparta de las rocas) | 2 de 20 | Entre 71 y 101 s |
| Se acerca y repite el tajo sin mirar | 0 de 20 | Le quita menos de la mitad de la vida |
| Solo lanza shuriken | 0 de 20 | La guardia bloquea muchos y no alcanza |

Con el corte descendente (se aprende en este nivel) gana 20 de 20 en unos 23 s de media, y sin usar el desvío pasa de
2 a 16 victorias de 20 ([11_objetos_y_tecnicas.md](11_objetos_y_tecnicas.md)).

Son medidas de simulación, no de personas: la dificultad real se debe ajustar jugando.

## Imágenes

Generadas con Gemini, con la hoja del samurái como referencia de estilo, sobre magenta plano:

- `assets/fuentes/gemini/oni_poses.png`: 8 poses de perfil con los puños vacíos (guardia, brazos en alto, golpe hacia
  abajo, salto, sostener sobre la cabeza, lanzar, de rodillas y derrotado).
- `assets/fuentes/gemini/oni_armas.png`: el garrote vertical y la roca.

`python tools/gemini/importar_oni.py` (necesita Pillow) quita el magenta, los rótulos y las líneas del suelo, separa las
poses y las deja en `assets/images/oni/` (lienzo común de 320×224). Si faltaran, el juego dibuja al Oni con figuras
simples.
