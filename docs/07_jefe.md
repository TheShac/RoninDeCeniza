# Jefe del nivel 1: el Samurái Caído

El general bajo cuyo mando sirvió el Ronin, convertido en una sombra. Sus ataques están en `src/jefes/samurai.py` y lo común
a los dos jefes (guardia, salto, rugido y daño) en la clase `Boss` de `src/jefes/boss.py`; sus ondas en `src/objetos/projectile.py`;
valores en `src/nucleo/settings.py` (bloques `BOSS_*`, `SAMURAI_*`, `SHOCK_*` y `WAVE_*`).

## La arena

- Al cruzar el torii del nivel 1 se levanta un muro detrás del Ronin, la cámara queda fija en una pantalla de ancho
  (30 casillas), se recuperan los corazones (`BOSS_HEAL`) y el jefe cae desde arriba.
- En el mapa se declara con `;arena=columna` (dónde se levanta el muro). El torii va 3 casillas más a la derecha.
- Se gana al derrotarlo. Si el Ronin cae, "Reintentar" reinicia el nivel completo (no hay checkpoints).
- Para probar la pelea: `F1` y luego `F5` dejan al Ronin poco antes del torii.

## Regla del combate

Mientras camina o avisa un ataque (signo `!`) **bloquea** los tajos y shuriken que le llegan de frente. Queda abierto
mientras ataca, mientras se recupera y cuando está **aturdido** (estrellas girando), donde cada golpe vale doble.
Vida: 18. Barra abajo, con una marca a la mitad.

## Ataques

| Ataque | Aviso | Cómo se evita | Oportunidad |
|---|---|---|---|
| Tajo (de cerca) | Baja la katana | Alejarse a tiempo, o **desvío** justo antes del golpe | El desvío lo aturde 1,1 s |
| Embestida | Polvo en los pies | Saltarla o atravesarla con el dash | Si choca con la pared queda aturdido 1,4 s |
| Salto aplastante | Marca roja en el suelo | Salir de la marca y saltar las dos ondas del suelo | Queda apoyado en la katana 0,9 s |
| Onda de ceniza | Bola oscura en la katana | Agacharse, o devolverla con el desvío | Devuelta le quita 3 y lo aturde 1,5 s |

**Fase 2** (mitad de la vida): ruge y empuja al Ronin (sin daño); avisa y se recupera en un 78 % del tiempo, camina y
embiste más rápido, y lanza dos ondas: una alta (agacharse) y una baja (saltar).

## Estados

```mermaid
stateDiagram-v2
    [*] --> intro
    intro --> land: toca el suelo
    land --> guard
    guard --> windup: elige ataque
    windup --> slash
    windup --> charge
    windup --> leap
    windup --> wave
    slash --> recover
    slash --> stun: tajo desviado
    charge --> brake: pasa de largo
    charge --> stun: choca con la pared
    brake --> recover
    leap --> recover: aterriza
    wave --> recover
    recover --> guard
    stun --> guard
    guard --> roar: vida a la mitad
    recover --> roar: vida a la mitad
    stun --> roar: vida a la mitad
    roar --> guard
    recover --> dead: sin vida
    stun --> dead: sin vida
    dead --> [*]
```

El diagrama resume los caminos principales: `roar` y `dead` pueden llegar desde cualquier estado en que reciba daño.

La elección depende de la distancia (cerca: tajo o salto; lejos: embestida, salto u onda), con azar y sin repetir el
mismo ataque tres veces seguidas.

## Física y matemáticas

| Concepto | Dónde | Fórmula |
|---|---|---|
| Movimiento uniformemente acelerado | Embestida | `v = v + a·dt` hasta 520 px/s (620 en fase 2) |
| Tiro parabólico | Salto sobre la posición del Ronin | `v_y = −g·T/2`, `v_x = (x_objetivo − x)/T`, con `T = 0,9 s` (sube `g·T²/8 ≈ 223 px`) |
| Reflexión de vectores | Onda devuelta | `v' = v − 2(v·n)n` |
| Impulso radial | Rugido | dirección `d/|d|`, intensidad decreciente con la distancia |
| Producto punto | Arco del tajo del jefe (150°) | `v·f ≥ |v|·cos(75°)` |
| Movimiento circular | Estrellas del aturdimiento | `θ = ω·t` |

## Ajuste de la dificultad

Se midió con dos jugadores automáticos (`tests/ayudas/arena_prueba.py`) en 20 peleas con distinto azar:

| Jugador | Gana | Observación |
|---|---|---|
| Esquiva cada ataque, desvía el tajo y pega solo cuando está abierto | 20 de 20 | Entre 34 y 75 s |
| El mismo sin desviar el tajo | 0 de 20 | Lo deja entre 4 y 9 de vida; su forma de retroceder es limitada |
| Se acerca y repite el tajo sin mirar | 0 de 20 | Lo deja a media vida |
| Solo lanza shuriken | 0 de 20 | La guardia los bloquea |

Con el contragolpe (se aprende en este nivel) el jugador cuidadoso sigue ganando 20 de 20 y baja de 55 a 40 s de media
([11_objetos_y_tecnicas.md](11_objetos_y_tecnicas.md)).

Son medidas de simulación, no de personas: la dificultad real se debe ajustar jugando.

## Sprites

La hoja de Gemini (`assets/fuentes/gemini/jefe_samurai.png`) trae 7 poses. `python tools/gemini/importar_jefe.py` quita el
magenta y la línea del suelo, separa las poses y las deja en `assets/images/jefe/` sobre un lienzo común de 272×176.
El movimiento entre poses (balanceo, temblor del aviso) se hace por código.
