# Prompts de Gemini: templo, torii, jefe y personajes

Orden recomendado: 1 a 4 (templo y torii), 5 (jefe) y, solo si queda tiempo, 6 (personajes).
Pega el CONTEXTO al iniciar un chat nuevo y adjunta como referencia `docs/img/fondo_aldea.png`.
Guarda cada resultado en `assets/fuentes/gemini/` con el nombre indicado, sin editarlo.

## CONTEXTO (pegar primero)

Estoy creando "Ronin de Ceniza", un videojuego 2D de plataformas de scroll lateral: un samurái contra zombis en el
Japón feudal. El nivel 1 empieza en una aldea en llamas al atardecer y termina en un templo al pie de la montaña.
La imagen adjunta es el fondo de la aldea: mantén exactamente su estilo, paleta, grosor de línea e iluminación.

Reglas para TODAS las imágenes:
- Vista estrictamente lateral y frontal, como una elevación: sin punto de fuga ni perspectiva que converja.
- Pintura digital con línea de tinta y textura de acuarela sobre papel washi. Paleta apagada y cálida; bermellón
  solo en acentos y naranja solo en el fuego. Luz de atardecer. Sin nieve.
- Fondo PLANO magenta puro #FF00FF donde deba haber transparencia: sin degradados, sombras ni brillos sobre él.
  No uses magenta, rosa ni morado en ninguna otra parte.
- Sin texto, marcos, firmas, marcas de agua ni interfaz. Formato 16:9 y la máxima resolución posible.

## 1. Muralla del templo (guardar como `templo_muralla.png`)

Capa de fondo del recinto de un templo: una muralla larga de yeso envejecido con remate de tejas, algunos faroles
apagados y, detrás, los tejados de edificios secundarios y una pagoda de cinco pisos. Sin personas. La base es una
línea horizontal recta pegada al borde inferior. Todo ocupa como máximo el 40 % inferior de la imagen; el resto es
magenta plano. Tonos medios y bajo contraste, porque delante irán los personajes. No cortes edificios en los bordes
izquierdo ni derecho.

## 2. Cedros y faroles (guardar como `templo_cedros.png`)

Capa cercana: cinco o seis cedros japoneses (sugi) altos, algunos quemados, y faroles de piedra (tōrō), muy separados
entre sí, con huecos grandes para no tapar la acción. Silueta gris pardo, nunca negra. Apoyados en el borde inferior,
ocupando como máximo el 45 % inferior; el resto magenta plano. Nada cortado en los bordes laterales.

## 3. Salón principal (guardar como `templo_salon.png`)

Un único edificio, centrado: el salón principal de un templo budista japonés, visto de frente y simétrico, con gran
tejado curvo de tejas oscuras, columnas de madera bermellón gastada, puertas cerradas y una escalinata de piedra
ancha. Algo dañado y con humo suave. Ocupa como máximo el 60 % inferior de la imagen y el 70 % central del ancho,
apoyado en el borde inferior. Todo lo demás magenta plano.

## 4. Torii (guardar como `torii.png`)

Un solo torii japonés de madera, visto exactamente de frente y simétrico: dos pilares, travesaño superior curvo
(kasagi) y travesaño inferior (nuki), bermellón gastado y ahumado con base de piedra, una cuerda shimenawa con tiras
de papel blanco. El espacio entre los pilares debe quedar completamente vacío (magenta), amplio y alto. Proporción
casi cuadrada. El torii centrado, ocupando el 80 % de la altura, con las bases sobre la misma línea. Todo lo que no
sea torii es magenta plano.

## 5. Jefe: Samurái Caído (guardar como `jefe_samurai.png`)

Hoja de poses de UN MISMO personaje para un videojuego 2D: el "Samurái Caído", un antiguo general convertido en
muerto viviente. Armadura samurái pesada y agrietada, casco kabuto con un cuerno roto, máscara menpō, ojos rojo
apagado, capa desgarrada, odachi mellada. Corpulento, bastante más grande que un hombre. Cuerpo completo, mirando
a la DERECHA, de perfil. Siete poses en dos filas, bien separadas y sin tocarse:
1) en guardia, 2) agachándose para embestir, 3) embistiendo, 4) tajo amplio, 5) lanzando una onda con la espada,
6) aturdido apoyado en la espada, 7) derrotado en el suelo.
Mismo tamaño, mismos colores, misma armadura y misma arma en las siete; los pies de cada fila sobre una misma línea
horizontal. Fondo magenta plano, sin suelo ni sombras. Siluetas claras: se verá de unos 100 px de alto.

## 6. Mejora de personajes (solo si queda tiempo)

Adjunta `docs/img/ronin_animaciones.png` (o `zombi_<tipo>.png`) y pide primero UNA pose de referencia:

Rediseña este personaje manteniendo su silueta, proporciones y colores principales, con más detalle y el mismo
estilo de tinta y acuarela del fondo. Cuerpo completo, de perfil mirando a la derecha, en reposo, sobre magenta
plano, sin sombras. Debe distinguirse bien a 60 px de alto sobre un fondo gris cálido.

Si convence, pide en el mismo chat cada animación como una fila de poses del mismo personaje, indicando la cantidad
de cuadros. Riesgo: la IA suele cambiar detalles y proporciones entre poses, y eso se nota al animar. No borres los
sprites actuales hasta ver la animación nueva funcionando.

## Cómo se incorporan al juego

Las imágenes 1 a 4 ya están en el juego (la muralla es la segunda versión, con el cielo en magenta).
`python tools/gemini/importar_fondos.py` lee `assets/fuentes/gemini/` y genera las capas `templo_*.png` y el torii (ver
[03_parallax.md](03_parallax.md)).

La hoja de poses del jefe (`assets/fuentes/gemini/jefe_samurai.png`) está guardada; se recortará al programar su pelea.
