# Sonido

Todo el audio del juego es propio: sale de fórmulas escritas en `tools/sonido/` (solo biblioteca estándar, sin
grabaciones ni archivos descargados). Son archivos `.wav` mono de 16 bits a 22 050 muestras por segundo.

```powershell
python tools/sonido/generar_sonidos.py      # 32 efectos en assets/sounds/
python tools/sonido/generar_musica.py       # 4 pistas en assets/music/  (o una sola: ... generar_musica.py jefe)
```

## Volumen

En **Configuración** (desde el menú principal o la pausa) hay dos ajustes independientes, de 0 a 100 % en pasos de 10:
**Volumen de la música** y **Volumen de los efectos**. Se cambian con `A`/`D`, las flechas o el mouse, se aplican al
instante y se guardan en `config.json` (`volumen_musica`, `volumen_efectos`). En 0 % no se oyen.

Cada efecto tiene además un volumen base (`SOUND_VOLUMES` en `settings.py`) que el porcentaje multiplica; la música al
100 % queda en `MUSIC_GAIN` = 0,7 para no tapar los efectos.

## Música

| Pista | Cuándo suena | Tempo | Duración | Qué se oye |
|---|---|---|---|---|
| `menu` | Menú principal, su configuración y las escenas de la historia | 60 | 32,0 s | Shakuhachi sobre koto lento y campana de templo |
| `aldea` | Niveles con `;tema=aldea` (tutorial, nivel 1, práctica) | 88 | 32,7 s | Koto en corcheas, taiko pausado y frases de flauta |
| `nieve` | Niveles con `;tema=nieve` (nivel 2) | 66 | 29,1 s | Viento, koto agudo, campanillas y flauta |
| `jefe` | Desde que empieza la pelea con un jefe | 132 | 29,1 s | Conjunto de taiko y riff de shamisen |

En las pantallas de victoria y derrota la música se detiene para que se oiga su melodía. En pausa sigue sonando.

Las pistas son **bucles**: se mezclan en un búfer circular, así que la cola de una nota (y su eco) que pasa del final
se suma al principio y al repetirse no se nota el corte. Las melodías usan escalas pentatónicas japonesas: *in*
(miyako-bushi: D Eb G A Bb) e *hirajoshi* (A B C E F).

## Instrumentos (física de las ondas)

| Instrumento | Se usa en | Modelo |
|---|---|---|
| Koto y shamisen | música, menús, objetos, técnicas | Cuerda pulsada: Karplus-Strong |
| Shakuhachi | música, muerte, derrota, picada | Armónicos + ruido con resonancia + vibrato |
| Taiko, shime y tsuzumi | música, golpes, salto, explosión | Modos de una membrana circular |
| Campanas (rin, templo) y metal | desvío, bloqueo, aturdido, jefe | Parciales amortiguados no armónicos |
| Claves de madera (hyoshigi) | menús, redobles | Dos resonancias muy cortas |
| Soplo | tajos, dash, shuriken, viento | Ruido filtrado con una resonancia que se desliza |

**Notas.** Temperamento igual a partir de La4 = 440 Hz: `f = 440 * 2^(n / 12)`, con `n` en semitonos.

**Cuerda pulsada.** Una línea de retardo de un período guarda la onda que viaja por la cuerda. En cada vuelta se
promedian dos muestras vecinas (los agudos se pierden primero) y se multiplica por una pérdida `g`:

```
y[n] = x[n] + g * ((1 - s) * y(n - d) + s * y(n - d - 1))       d + s = 22050 / f
g = 10^(-3 / (f * t60))          t60: segundos en que el sonido cae 60 dB
```

`x[n]` es el golpe de la púa: un período de ruido. Restarle una copia desplazada simula en qué punto se pulsa.

**Tambores.** Una membrana circular no vibra en múltiplos enteros de su fundamental, sino en 1; 1,593; 2,136; 2,296
(ceros de las funciones de Bessel); por eso un tambor no suena a una nota clara. El golpe tensa la membrana: la
frecuencia parte más alta y baja en pocos milisegundos.

**Campanas.** `y(t) = Σ A_k e^(-d_k t) sin(2π r_k f t)`. Dos parciales casi iguales (1 y 1,007) producen el latido de la
campana de templo, a `|f1 - f2|` veces por segundo.

**Muestreo.** Con 22 050 muestras por segundo solo se representan frecuencias bajo 11 025 Hz (Nyquist); los parciales
que la superan se omiten.

## En el código

- `src/juego/sound.py`: `SoundBank` carga los efectos, aplica los volúmenes y cambia de pista; `music_track()` decide
  cuál corresponde según la pantalla, el tema del nivel y si hay un jefe.
- `tools/sonido/instrumentos.py`, `generar_sonidos.py` y `generar_musica.py`.
- Pruebas: `tests/pantallas/test_audio.py` (volumen, cambio de pista, bucles, afinación de la cuerda) y
  `TestSonido` en `tests/general/test_mejoras.py`.
- Sin dispositivo de audio, o si falta un archivo, el juego funciona igual en silencio.

Para cambiar un sonido se edita su receta y se vuelve a ejecutar el generador. También se puede reemplazar un `.wav` por
otro con el mismo nombre (en ese caso, la prueba que compara los archivos con el generador dejará de pasar).
