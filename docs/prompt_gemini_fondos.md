# Prompt para generar los fondos del nivel 1 con Gemini

Pega primero el CONTEXTO (una sola vez, al inicio del chat) y luego pide cada capa con su prompt, una por mensaje.
Pide siempre "la máxima resolución posible" y formato 16:9. Si una capa sale mal, repite solo esa.

## CONTEXTO (pegar primero)

Vas a crear los fondos de un videojuego 2D de plataformas de scroll lateral llamado "Ronin de Ceniza": un samurái
contra zombis en un Japón feudal, nivel 1 = "aldea en llamas" al atardecer. El fondo se compone de CAPAS
independientes con parallax (cada capa se mueve a distinta velocidad), así que te pediré una capa por imagen.

Reglas para TODAS las imágenes:
- Vista estrictamente LATERAL y frontal, como una elevación (sin punto de fuga, sin cámara en picado, sin perspectiva
  que converja). El horizonte es una línea horizontal recta.
- Estilo: pintura digital semi-realista (matte painting) con textura de tinta y acuarela sobre papel washi. Paleta
  apagada y cálida: crema de papel, grises cálidos, marrones ahumados; rojo bermellón SOLO en el sol y naranjas SOLO
  en el fuego. Mismo estilo, paleta e iluminación en todas las capas (luz de atardecer, sol rojo bajo detrás del humo).
- Bajo contraste: el primer plano del juego usa siluetas negras muy marcadas y personajes pequeños, así que el fondo
  NO puede tener negros puros ni detalles de alto contraste. Los tonos más oscuros, un gris carbón suave.
- Sin personajes, sin personas, sin animales, sin texto, sin marcos, sin viñetas, sin marcas de agua, sin interfaz.
- Escala: la pantalla del juego es de 960x544 px y el protagonista mide unos 58 px de alto (≈ 10 % de la altura de
  pantalla). Una casa lejana debe verse del orden de 60 a 120 px de alto sobre 544.
- Las capas con transparencia se entregan sobre fondo PLANO color magenta puro #FF00FF (sin degradados, sin sombras
  ni brillos sobre el magenta, bordes nítidos) para quitarlo después. No uses magenta en ningún otro lugar.
- Las capas "repetibles" se encadenan en horizontal: nada cortado en los bordes izquierdo y derecho, y el relieve debe
  empezar y terminar a la misma altura en ambos lados.

## CAPA 1 · Cielo (opaca, fija) — pedir 16:9, final 1920x1088 px

Cielo de atardecer sobre una aldea en llamas, imagen completa y opaca, sin suelo ni edificios ni montañas. Degradado
de crema pálida arriba a naranja ahumado y rojizo en el horizonte (el horizonte está al 85 % de la altura, la zona
inferior se tapará con otras capas). Un sol rojo bermellón grande y bajo, apenas visible tras cortinas de humo,
situado al 60 % del ancho y al 30 % de la altura. Humo de incendio en bandas horizontales suaves y translúcidas por
todo el cielo, textura de acuarela sobre papel washi. Sin pájaros, sin estrellas. Sin nada en el 10 % inferior
salvo el resplandor del horizonte.

## CAPA 2 · Montañas lejanas (repetible) — pedir 16:9, ancho = 2560, final 2560x708 px

Cordillera lejana en una sola franja horizontal, estilo pintura de tinta con niebla, tonos gris cálido claro,
muy suave y atmosférica, con crestas redondeadas. La cordillera ocupa SOLO el 49 % inferior de la imagen, con el
borde inferior pegado a la base del lienzo y niebla clara al pie; todo lo demás (51 % superior) es magenta #FF00FF
plano. Repetible: la cresta empieza y termina a la misma altura en los bordes izquierdo y derecho.

## CAPA 3 · Montañas cercanas (repetible) — pedir 16:9, ancho = 2560, final 2560x588 px

Segunda cordillera más cercana y más oscura (gris pardo medio), con laderas más definidas y algo de textura
rocosa y pinos muy pequeños en silueta. Ocupa SOLO el 41 % inferior de la imagen, apoyada en el borde inferior; el
resto es magenta #FF00FF plano. Niebla clara en la base. Repetible en horizontal como la capa anterior.

## CAPA 4 · Aldea en llamas (repetible) — pedir 16:9, ancho = 3072, final 3072x488 px

Hilera de casas japonesas tradicionales de madera con tejados de teja curvados, vistas de frente y en elevación,
alineadas sobre una línea de suelo horizontal recta que coincide con el borde inferior de la imagen. Varias casas
arden (llamas naranjas y brasas, columnas de humo oscuro subiendo) y otras están intactas u oscurecidas por el humo.
Alguna torii o torre de vigilancia pequeña. Tonos medios, mate, con humo atmosférico; las casas más lejanas que el
primer plano, así que sin detalle fino. Ocupa SOLO el 28 % inferior de la imagen (casas de 60 a 120 px de alto en la
escala del juego); el resto es magenta #FF00FF plano. Sin edificios cortados en los bordes laterales; deja 40 px
libres en cada extremo. Repetible en horizontal.

## CAPA 5 · Árboles secos (repetible) — pedir 16:9, ancho = 3840, final 3840x588 px

Cinco o seis árboles desnudos y retorcidos (cerezos y pinos quemados), muy separados entre sí (huecos grandes entre
uno y otro para no tapar la acción), en silueta gris pardo medio-oscura (no negra) con textura de tinta, algunas
ramas con brasas anaranjadas muy pequeñas. Troncos apoyados en el borde inferior de la imagen. Ocupan SOLO el 27 %
inferior; el resto es magenta #FF00FF plano. Ningún árbol cortado en los bordes laterales (40 px libres en cada
extremo). Repetible en horizontal.

## Después

Entrégame los PNG (nombres: cielo, montanas_lejos, montanas_cerca, aldea, arboles). Yo recorto la banda, quito el
magenta, los reduzco a 960x544 (o los dejo al doble para pantalla grande), los hago repetibles y los conecto en
`src/graficos/parallax.py`.
