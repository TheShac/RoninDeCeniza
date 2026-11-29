# Biblioteca elegida: pygame-ce en lugar de GFC

El enunciado propone GFC (Games Fundamental Classes) de forma opcional y pide justificar el uso de otra biblioteca.
Este juego usa **Python con [pygame-ce](https://pyga.me/)**, la versión mantenida por la comunidad de pygame.

## Comparación

| | GFC 2.60 (la entregada en el curso) | pygame-ce 2.5.8 |
|---|---|---|
| Lenguaje | C++ | Python |
| Base | SDL 1.2 (rama antigua de SDL) | SDL 2 |
| Cómo se instala | Proyecto de Visual Studio (`v141`) y bibliotecas `.dll` / `.lib` para Windows | `pip install -r requirements.txt` |
| Plataformas | La entrega del curso está preparada para Windows | Windows, Linux y macOS |
| Qué trae | Clases de juego, sprites, vectores, gráficos, sonido y texto | Ventana, superficies, eventos, vectores, sonido y texto |

## Razones

1. **Instalación repetible.** Con un entorno virtual y `requirements.txt`, cualquier equipo ejecuta el juego con los
   mismos pasos, sin compilar ni configurar rutas de bibliotecas.
2. **Base vigente.** pygame-ce se apoya en SDL 2 y sigue recibiendo versiones.
3. **La física queda a la vista.** pygame-ce no incluye un motor de física: la gravedad, las colisiones, la reflexión,
   el impulso, la rotación y el parallax están escritos en el proyecto, con nombres y fórmulas que se pueden revisar.
   Es lo que busca el enfoque educativo.
4. **Pruebas automáticas.** La lógica (mundo, menús, física) se prueba con `unittest`, sin abrir una ventana.
5. **Tiempo de desarrollo.** El proyecto es individual; Python permite escribir y ajustar mecánicas con menos código.

## Lo que hubo que construir

pygame-ce es de más bajo nivel en la organización del juego. Lo que GFC ofrece como clases base se hizo en el proyecto:

| Necesidad | En GFC | En este juego |
|---|---|---|
| Modos de juego (menú, juego, fin) | `CGame` y sus modos | Máquina de estados `Flow` (`interfaz/menu.py`) |
| Tiempo entre cuadros | `CGame::GetDeltaTime` | `clock.tick` con tope `MAX_DT` (`juego/game.py`) |
| Objetos que se mueven | `CSprite` | `Entity` y `Projectile`, con `Animator` para los cuadros |
| Vectores | `CVector` | `pygame.math.Vector2` y `nucleo/physics.py` |
| Eventos de teclado y mouse | Métodos `OnKeyDown`, `OnLButtonDown`, … | `Game.handle_events` |
| Niveles | `CGame::OnStartLevel` | Mapas de texto leídos por `mundo/level.py` |

**Costo.** Python es más lento que C++. El juego se mantiene liviano: dibuja en un lienzo de 960 x 544 y, en el
escenario, solo las casillas visibles.
