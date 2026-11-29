# Prompts de Gemini: fondo del nivel 2 (montaña nevada)

Abre un chat nuevo, adjunta `docs/img/fondo_aldea.png` como referencia de estilo, pega el CONTEXTO y pide una imagen
por mensaje. Guarda cada resultado en `assets/fuentes/gemini/` con el nombre indicado, sin editarlo, y ejecuta
`python tools/gemini/importar_fondos.py` (necesita Pillow). Las imágenes pueden agregarse de a una.

## CONTEXTO (pegar primero)

```
Estoy creando "Ronin de Ceniza", un videojuego 2D de plataformas de scroll lateral: un samurái contra zombis en el Japón feudal. El nivel 2 es la subida nocturna a un monasterio en una montaña nevada, donde hay un faro sagrado apagado. La imagen adjunta es el fondo del nivel 1: mantén el mismo grosor de línea, textura y forma de dibujar, pero con paleta fría.

Reglas para TODAS las imágenes:
- Vista estrictamente lateral y frontal, como una elevación: sin punto de fuga ni perspectiva que converja.
- Pintura digital con línea de tinta y acuarela sobre papel washi. Noche de invierno clara: azules grisáceos, blancos de nieve, grises fríos. Bermellón solo en pequeños acentos de madera.
- Bajo contraste y sin negros puros: delante irán personajes pequeños y oscuros.
- Donde deba haber transparencia, fondo PLANO magenta puro #FF00FF, sin degradados, sombras ni brillos sobre él. No uses magenta, rosa ni morado en ninguna otra parte.
- Sin personas, animales, texto, marcos, marcas de agua ni interfaz. Formato 16:9 y la máxima resolución posible.
```

## 1. Cielo (guardar como `nieve_cielo.png`)

```
Cielo nocturno de invierno, imagen completa y opaca, sin suelo, montañas ni edificios. Degradado de azul grisáceo medio arriba a gris azulado muy claro en el horizonte. Una luna llena grande y pálida, velada por nubes finas, al 60 % del ancho y 30 % de la altura. Nubes en bandas horizontales suaves y nieve cayendo muy tenue.
```

## 2. Montañas lejanas (guardar como `nieve_montanas_lejos.png`)

```
Cordillera nevada lejana en una sola franja horizontal, muy suave y con niebla, tonos azul grisáceo claro. Ocupa SOLO el 50 % inferior de la imagen, apoyada en el borde inferior; todo lo demás magenta plano. Empieza y termina a la misma altura en los bordes izquierdo y derecho.
```

## 3. Montañas cercanas (guardar como `nieve_montanas_cerca.png`)

```
Cordillera nevada cercana, más oscura que la anterior, con roca gris azulada, nieve en las cumbres y pinos pequeños. Ocupa SOLO el 42 % inferior, apoyada en el borde inferior; el resto magenta plano. Empieza y termina a la misma altura en ambos bordes.
```

## 4. Monasterio (guardar como `nieve_monasterio.png`)

```
Hilera de edificios de un monasterio japonés de montaña cubiertos de nieve: pabellones de madera con tejados curvos nevados, una pagoda pequeña, faroles de piedra y muros bajos, vistos de frente sobre una línea de suelo recta que coincide con el borde inferior. Ocupa como máximo el 32 % inferior; el resto magenta plano. Nada cortado en los bordes laterales.
```

## 5. Pinos (guardar como `nieve_pinos.png`)

```
Cinco o seis pinos y cedros japoneses cargados de nieve, muy separados entre sí, con huecos grandes para no tapar la acción. Silueta gris azulada, nunca negra. Apoyados en el borde inferior, ocupando como máximo el 45 % inferior; el resto magenta plano. Ningún árbol cortado en los bordes laterales.
```

## 6. Faro (guardar como `nieve_faro.png`)

```
Un único edificio centrado: el faro sagrado del monasterio, una torre de piedra y madera de dos pisos con tejado curvo nevado, escalinata ancha y en lo alto un gran brasero de piedra apagado. Vista de frente y simétrico. Ocupa como máximo el 70 % inferior de la altura y el 50 % central del ancho, apoyado en el borde inferior; el resto magenta plano.
```
