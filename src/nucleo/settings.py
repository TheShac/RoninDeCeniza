"""Constantes globales del juego (unidades: píxeles y segundos)."""
from pathlib import Path

# --- Rutas ---
BASE_DIR = Path(__file__).resolve().parents[2]
LEVELS_DIR = BASE_DIR / "levels"
SPRITES_DIR = BASE_DIR / "assets" / "images"
SOUNDS_DIR = BASE_DIR / "assets" / "sounds"
MUSIC_DIR = BASE_DIR / "assets" / "music"

# --- Mapas y menús: (nombre que se muestra, archivo en levels/) ---
LEVELS = (("Tutorial", "tutorial.txt"), ("Nivel 1", "nivel1.txt"), ("Nivel 2", "nivel2.txt"), ("Práctica", "practica.txt"))
MENU_LEVELS = (LEVELS[0],)                       # mapas con botón propio en el menú principal
CAMPAIGN = ("nivel1.txt", "nivel2.txt")          # capítulos del Modo historia, en orden
PRACTICE_LEVELS = (("Campo de práctica", "practica.txt"), ("Nivel 1: Aldea en llamas", "nivel1.txt"),
                   ("Nivel 2: Templo de la montaña", "nivel2.txt"))          # submenú de práctica
HELP_TIME = 15.0          # s que se ven los controles al empezar un nivel (en pausa se vuelven a mostrar)

# --- Escenas de la historia ---
STORY_LOCK = 0.3          # s en que una página recién puesta ignora las teclas (evita saltarla sin querer)
LIGHTHOUSE_TIME = 2.0     # s que tarda en encenderse el faro en el final
LAMP_AT = (0.515, 0.265)  # brasero del faro dentro de su imagen (fracciones de ancho y alto)
LAMP_GLOW = 170           # px de radio del resplandor

# --- Ventana ---
WIDTH, HEIGHT = 960, 544
FPS = 60
TILE = 32                 # tamaño de cada bloque del mapa
MAX_DT = 1 / 30           # tope del delta time (evita saltos enormes si el juego se congela)

# --- Paleta: tinta sobre papel ---
PAPER = (238, 232, 218)
INK = (24, 24, 28)
RED = (190, 40, 40)
BLUE = (60, 100, 170)
GREY = (120, 120, 126)
GREEN = (40, 150, 70)
STEEL = (150, 154, 166)
ICE = (178, 208, 226)
ICE_LINE = (232, 244, 250)
WOOD = (150, 118, 74)
MUD = (92, 70, 48)
MUD_DARK = (58, 42, 30)
EARTH_SHADOW = (30, 22, 22)   # interior de las zanjas en los niveles con tema
THEME_SHADOW = {"nieve": (30, 38, 60)}     # los temas que usan otro color en las zanjas

# --- Meta del nivel: torii ---
GOAL_HALF_WIDTH = 12         # px a cada lado del centro del torii: al cruzar esa franja se llega a la meta
TORII_SIZE = (247, 180)      # tamaño del dibujo si falta la imagen (ver tools/gemini/importar_fondos.py)
MENU_LOCK = 0.6              # s en que las pantallas de victoria y derrota ignoran "aceptar" (evita saltarlas sin querer)
TITLE_SCROLL_SPEED = 40.0    # px/s a los que se desplaza el fondo del menú principal

# --- Zonas del fondo ---
ZONE_RAMP = 14               # casillas que dura el cambio de fondo al entrar en una zona
TEMPLE_HALL_OFFSET = 416     # px a la izquierda del torii donde se ancla el salón del templo

# --- Física del jugador ---
GRAVITY = 2200.0          # px/s^2 (se puede cambiar por nivel)
MAX_FALL_SPEED = 1400.0   # velocidad terminal
RUN_SPEED = 300.0         # px/s
GROUND_ACCEL = 2600.0     # px/s^2 al acelerar en el suelo
GROUND_FRICTION = 2200.0  # px/s^2 al soltar las teclas en el suelo
AIR_ACCEL = 1500.0        # control en el aire
AIR_DRAG = 300.0          # frenado leve en el aire sin input
JUMP_SPEED = 780.0        # velocidad inicial del salto (altura = v^2 / 2g, unos 138 px)
JUMP_CUT = 0.45           # al soltar el botón en ascenso, la velocidad vertical se multiplica por esto
COYOTE_TIME = 0.10        # s de gracia para saltar justo después de dejar el borde
JUMP_BUFFER = 0.12        # s en que se recuerda un salto pedido un poco antes de aterrizar

PLAYER_SIZE = (24, 58)   # hitbox (ancho, alto); el dibujo es un poco más ancho que la hitbox
SPRITE_FRAME = 96        # tamaño de cada cuadro de animación
SPRITE_FEET_Y = 90       # fila del cuadro donde apoyan los pies

PLAYER_CROUCH_H = 40      # alto de la hitbox al agacharse (el ancho no cambia)
CROUCH_SPEED_MULT = 0.4   # agachado se camina más lento
ACTION_SPEED_MULT = 0.5   # mientras ataca, desvía o lanza, se camina a la mitad

# --- Acciones del Ronin (duración en segundos; coinciden con la animación) ---
ACTION_TIME = {"attack": 0.30, "parry": 0.35, "throw": 0.30, "dash": 0.15, "hurt": 0.40, "death": 0.80,
               "plunge": 10.0, "plunge_land": 0.22}      # "plunge" termina al tocar el suelo
DASH_SPEED = 650.0        # px/s durante el dash
DASH_COOLDOWN = 1.0       # s entre dashes
DASH_DIAGONAL_SPEED = 800.0       # px/s del dash en diagonal (W + A/D + Shift): llega más lejos que el horizontal
DASH_DIAGONAL_EXIT_KEEP = 0.35    # al terminar el dash diagonal conserva este % de la velocidad (evita planear lejos)
HURT_KNOCKBACK = (200.0, -280.0)   # impulso al recibir un golpe (hacia atrás y arriba)

CROUCH_ACTIONS = ("attack", "parry", "throw")   # acciones que también se hacen agachado

# --- Shuriken (tiro parabólico + rotación) ---
SHURIKEN_SPEED = 700.0       # px/s horizontal
SHURIKEN_LIFT = -60.0        # px/s vertical inicial (sale levemente hacia arriba)
SHURIKEN_GRAVITY = 600.0     # px/s^2 (mucho menor que la del jugador)
SHURIKEN_SPIN = 720.0        # grados/s
SHURIKEN_RADIUS = 9
SHURIKEN_LIFETIME = 2.0      # s
THROW_RELEASE = 0.15         # s desde que empieza el lanzamiento hasta que la estrella sale de la mano
SHURIKEN_HAND = (22, -26)    # posición de salida respecto a los pies (x hacia donde mira, y hacia arriba)
SHURIKEN_HAND_CROUCH = (22, -20)  # lo mismo al lanzar agachado

# --- Provisiones y objetos del mapa ---
SHURIKEN_START = 5           # shuriken al empezar un nivel (y mínimo garantizado al llegar al jefe)
SHURIKEN_MAX = 10
SHURIKEN_PICKUP = 3          # los que trae cada estuche
TEA_HEAL = 1                 # corazones que recupera un té
PICKUP_SIZE = (30, 34)       # caja que hay que tocar (ancho, alto), apoyada en el suelo
PICKUP_BOB = (3.0, 3.0)      # flotación: amplitud (px) y frecuencia angular (rad/s)
MESSAGE_TIME = 4.5           # s que se muestra el aviso de una técnica nueva

# --- Técnicas de espada (se aprenden con los pergaminos) ---
TECHNIQUES = {               # nombre interno -> (título, cómo se usa)
    "contragolpe": ("Contragolpe", "Tras un desvío certero, el siguiente tajo golpea mucho más fuerte"),
    "descendente": ("Corte descendente", "En el aire: S + ataque. Mientras más alto, más daño"),
}
COUNTER_WINDOW = 1.5         # s que dura la oportunidad después de desviar
COUNTER_DAMAGE = 3           # daño del tajo de contragolpe (el normal es 1)
PLUNGE_HANG = 0.08           # s suspendido en el aire antes de caer (aviso)
PLUNGE_SPEED = 600.0         # px/s de velocidad inicial hacia abajo
PLUNGE_DRIFT = 150.0         # px/s que se puede corregir hacia los lados mientras cae
PLUNGE_REF_SPEED = 520.0     # px/s: velocidad de referencia de la energía (daño = 1 + (v / v_ref)^2)
PLUNGE_MAX_DAMAGE = 4
PLUNGE_GUARD_DAMAGE = 1      # lo que atraviesa la guardia de un jefe cayendo desde arriba
PLUNGE_BLADE = (40, 30)      # caja de la hoja bajo los pies (ancho, alto)
PLUNGE_RADIUS = 60.0         # px a cada lado que sacude el golpe contra el suelo
PLUNGE_BOUNCE = (230.0, -620.0)   # rebote al golpear a un jefe (hacia atrás y arriba)
PLUNGE_BOUNCE_IFRAMES = 0.6
PLUNGE_COOLDOWN = 1.5        # s entre cortes descendentes

# --- Vida y combate del Ronin ---
PLAYER_MAX_HEALTH = 5        # corazones
PLAYER_IFRAMES = 1.0         # s de invulnerabilidad tras recibir daño
SLASH_REACH = 64.0           # px de alcance del tajo
SLASH_ARC = 120.0            # grados de apertura del tajo (60 a cada lado de la horizontal)
SLASH_WINDOW = (0.06, 0.22)  # s desde que empieza el ataque durante los que el arco hace daño
SLASH_ORIGIN_Y = 0.35        # altura del hombro como fracción del alto de la hitbox (desde arriba)
FALL_DAMAGE = 1             # corazones que cuesta caer al vacío
DEATH_SCREEN_DELAY = 1.5     # s tras morir antes de mostrar la pantalla de derrota

# --- Zombi caminante (variantes: aldeano y samurai) ---
WALKER_SIZE = (24, 50)
WALKER_HEALTH = 1
WALKER_PATROL_SPEED = 60.0
WALKER_CHASE_SPEED = 90.0
WALKER_ACCEL = 700.0
WALKER_SIGHT = 220.0         # px de visión (se compara el cuadrado de la distancia)
WALKER_SIGHT_DY = 90.0       # diferencia de altura máxima para verte
WALKER_ATTACK_RANGE = 30.0   # px de separación entre cajas para lanzar el zarpazo
WALKER_ATTACK_COOLDOWN = 1.0
ENEMY_ACTION_TIME = {"attack": 0.40, "hurt": 0.35, "death": 0.80}
ENEMY_HIT_WINDOW = (0.15, 0.30)   # s del ataque en los que el zarpazo hiere
ENEMY_CLAW = (36, 34)        # caja del zarpazo delante del enemigo
ENEMY_KNOCKBACK = (180.0, -200.0)
CORPSE_TIME = 2.0            # s que queda el cuerpo antes de desaparecer

# --- Zombi corredor (variantes: campesino y ashigaru) ---
RUNNER_SIZE = (26, 46)
RUNNER_HEALTH = 1
RUNNER_PATROL_SPEED = 80.0
RUNNER_SIGHT = 320.0         # px; al verte con el Ronin dentro de este radio, embiste
RUNNER_ACCEL = 900.0         # px/s^2 (movimiento uniformemente acelerado)
RUNNER_MAX_SPEED = 260.0     # px/s
RUNNER_BRAKE = 1400.0        # px/s^2 de frenado por fricción al terminar la embestida
RUNNER_CHARGE_DIST = 420.0   # px máximos que recorre una embestida
RUNNER_STUN = 0.8            # s aturdido si la embestida falla
RUNNER_COOLDOWN = 1.2        # s antes de poder embestir de nuevo

# --- Zombi hinchado (luchador de sumo): lento, se infla y explota ---
BLOATER_SIZE = (60, 62)         # cabe bajo una plataforma a 2 casillas del suelo (64 px)
BLOATER_FRAME = (160, 128)   # sus cuadros son más grandes que los 96x96 del resto
BLOATER_FEET_Y = 124         # fila del cuadro donde apoyan los pies
BLOATER_HEALTH = 3
BLOATER_PATROL_SPEED = 30.0
BLOATER_CHASE_SPEED = 48.0
BLOATER_SIGHT = 260.0        # px de visión
BLOATER_TRIGGER = 34.0       # px de separación entre cajas a los que empieza a inflarse
BLOATER_TRIGGER_DY = 50.0
BLOATER_FUSE = 1.0           # s inflándose antes de reventar
BLOATER_DEATH_FUSE = 0.45    # s que tarda en reventar si lo matan (da tiempo de alejarse)
BLOATER_EXPLODE_TIME = 0.6   # s de animación de la explosión

# --- Masas (respecto al Ronin): un impulso J cambia la velocidad en J / masa ---
PLAYER_MASS = 1.0
WALKER_MASS = 1.0
RUNNER_MASS = 0.8            # flaco: el mismo golpe lo lanza más lejos
ARCHER_MASS = 1.0
BLOATER_MASS = 3.0           # sumo: pesa tres veces más, casi no retrocede

# --- Explosión (impulso radial) ---
BLAST_RADIUS = 110.0         # px
BLAST_IMPULSE = 560.0        # impulso en el centro (masa 1 sale a 560 px/s); baja linealmente hasta 0 en el borde
BLAST_LIFT = 0.6             # componente hacia arriba que se suma a la dirección radial
BLAST_PLAYER_DAMAGE = 2      # corazones que quita al Ronin
BLAST_ENEMY_DAMAGE = 3       # daño a otros zombis (mata a todos, incluso a otro hinchado: reacción en cadena)
BLAST_RING_TIME = 0.35       # s que dura el anillo visual

# --- Sierras giratorias (peligro del escenario) ---
SAW_RADIUS = 26.0            # px del dibujo (cabe en una casilla de 32 px con los dientes)
SAW_HIT_SCALE = 0.88         # la zona de golpe es un 88 % del radio dibujado: perdona un poco los dientes
SAW_OMEGA = 18.0             # rad/s (unas 2,9 vueltas por segundo)
SAW_TEETH = 12
SAW_PATH_SPEED = 90.0        # px/s por defecto cuando va y viene por un riel
SAW_DAMAGE = 1               # corazones por contacto

# --- Suelo de hielo y plataformas móviles ---
MUD_SPEED_MULT = 0.50         # lodo: la velocidad máxima al caminar se multiplica por esto
MUD_JUMP_MULT = 0.75          # lodo: la rapidez de despegue del salto se multiplica por esto (altura ≈ 0,56 de la normal, h = v²/2g)
ICE_GRIP = 0.10              # el agarre del suelo se multiplica por esto sobre hielo (poca aceleración y poco frenado)
PLATFORM_H = 16              # px de alto de una plataforma móvil
PLATFORM_SPEED = 70.0        # px/s por defecto de una plataforma lineal
PLATFORM_OMEGA = 0.8         # rad/s por defecto de una plataforma circular (una vuelta cada 7,9 s)

# --- Sensación de golpe: destello, pausa de impacto (s) y temblor de cámara (px, s) ---
HIT_FLASH = 0.10
HITSTOP = {"golpe": 0.045, "desvio": 0.07, "herido": 0.09, "jefe_cae": 0.18}
SHAKE_HURT = (5.0, 0.22)
SHAKE_BLAST = (8.0, 0.30)
SHAKE_SLAM = (4.0, 0.22)
# acción del Ronin -> efecto de sonido al empezarla
ACTION_SOUNDS = {"attack": "tajo", "parry": "guardia", "dash": "dash", "hurt": "herido", "death": "muerte",
                 "plunge": "picada"}

SPARK_TIME = 0.15            # s que dura la chispa de un desvío o bloqueo
DEBUG_TRACE_TIME = 2.0       # s que la vista F1 mantiene dibujado un desvío o un empujón

# --- Sonido (tools/sonido/: generar_sonidos.py para los efectos y generar_musica.py para la música) ---
MUSIC_BY_THEME = {"aldea": "aldea", "nieve": "nieve"}   # ;tema= del nivel -> pista (sin tema: la de la aldea)
MUSIC_GAIN = 0.7             # volumen de la música al 100 % (para que no tape los efectos)
MUSIC_FADE_MS = 800          # ms que tarda en entrar una pista
VOLUME_STEP = 10             # % que cambia el volumen en cada paso del menú
SOUND_RATE = 22050
SOUND_VOLUME = 0.55
SOUND_VOLUMES = {"vacio": 0.35, "recoger": 0.5, "menu_mover": 0.35, "menu_aceptar": 0.45, "salto": 0.35, "shuriken": 0.4, "guardia": 0.35,
                 "tajo": 0.45, "dash": 0.4, "explosion": 0.8, "golpe_suelo": 0.75, "rugido": 0.8}

# --- Desvío (parry) ---
PARRY_WINDOW = (0.05, 0.25)  # s del desvío durante los que la hoja devuelve proyectiles
PARRY_LOCKOUT = 0.6          # s inutilizable si el desvío no tocó ningún proyectil
PARRY_ZONE = (48, 56)        # caja delante del Ronin que cubre la hoja (ancho, alto)
PARRY_SPEED_BONUS = 1.25     # el proyectil devuelto sale un 25 % más rápido

# --- Flechas y zombi arquero (variantes: cazador y kyudoka) ---
ARROW_SPEED = 420.0
ARROW_LIFETIME = 3.0
REFLECTED_ARROW_DAMAGE = 2   # una flecha devuelta mata a un arquero (2 de vida)
ARCHER_SIZE = (24, 50)
ARCHER_HEALTH = 2
ARCHER_SIGHT = 450.0         # px a los que dispara
ARCHER_RETREAT_DIST = 150.0  # si el Ronin se acerca más que esto, retrocede
ARCHER_RETREAT_SPEED = 80.0
ARCHER_COOLDOWN = 2.0        # s entre disparos
ARCHER_SHOOT_TIME = 0.8      # duración de la animación de disparo
ARCHER_RELEASE = 0.48        # s desde que empieza a tensar hasta que suelta la flecha
ARCHER_BOW = (24, -35)       # salida de la flecha respecto a los pies (adelante, arriba)
ARCHER_MAX_SLOPE = 0.7       # inclinación máxima del disparo (|dy| <= 0.7 |dx|)

# --- Jefes: reglas comunes (BOSS_*, ver src/jefes/boss.py) ---
BOSS_SPAWN_COL = 22          # columna dentro de la arena donde cae al empezar
BOSS_DROP_HEIGHT = 420.0     # px sobre el suelo desde donde cae
BOSS_INTRO_TIME = 0.9        # s quieto tras aterrizar, antes de pelear
BOSS_HEAL = True             # al cruzar el torii el Ronin recupera todos los corazones
BOSS_ACCEL = 700.0           # px/s^2 al ponerse a caminar
BOSS_PHASE2_SPEEDUP = 0.78   # en la fase 2 los avisos y las recuperaciones duran este % del tiempo
BOSS_LEAP_TIME = 0.90        # s en el aire: v_y = -g t / 2 y v_x = distancia / t
BOSS_ROAR_TIME = 1.2         # s del rugido al pasar a la fase 2 (invulnerable, empuja al Ronin)
BOSS_ROAR_PUSH = 520.0       # impulso del empuje del rugido
BOSS_ROAR_RADIUS = 220.0
BOSS_BLOCK_PUSH = 260.0      # px/s que retrocede el Ronin si su tajo es bloqueado
BOSS_DEATH_TIME = 2.4        # s desde que cae hasta la pantalla de victoria

# --- Samurái Caído (jefe del nivel 1, pelea en la arena del templo; ver src/jefes/samurai.py) ---
SAMURAI_SIZE = (52, 112)        # hitbox; el Ronin salta unos 138 px
SAMURAI_FRAME = (272, 176)      # lienzo de cada pose (tools/gemini/importar_jefe.py)
SAMURAI_FEET_Y = 166            # fila del lienzo donde apoyan los pies
SAMURAI_HEALTH = 18             # un golpe quita 1 (2 si está aturdido); a la mitad empieza la fase 2
SAMURAI_WALK_SPEED = (90.0, 125.0)             # px/s en guardia: (fase 1, fase 2)
SAMURAI_THINK = ((0.7, 1.2), (0.45, 0.8))      # s en guardia antes de atacar, por fase
SAMURAI_CLOSE = 80.0            # px de separación entre cajas desde los que usa el tajo
SAMURAI_WINDUP = {"slash": 0.60, "charge": 0.70, "leap": 0.55, "wave": 0.65}     # s de aviso antes de cada ataque
SAMURAI_RECOVER = {"slash": 0.80, "charge": 0.50, "leap": 0.90, "wave": 0.70}    # s abierto después de cada ataque
SAMURAI_SLASH_TIME = 0.18       # s en que el tajo hiere
SAMURAI_SLASH_REACH = 112.0     # px desde su hombro
SAMURAI_SLASH_ARC = 150.0       # grados
SAMURAI_CHARGE_ACCEL = 1400.0   # px/s^2 (movimiento uniformemente acelerado)
SAMURAI_CHARGE_SPEED = (520.0, 620.0)          # rapidez máxima de la embestida por fase
SAMURAI_CHARGE_PASS = 150.0     # px que sigue de largo después de pasar al Ronin
SAMURAI_CHARGE_LOW = 22         # px: durante la embestida va agazapado y su parte alta no golpea
SAMURAI_WALL_STUN = 1.4         # s aturdido si choca con una pared al embestir
SAMURAI_PARRY_STUN = 1.1        # s aturdido si se desvía su tajo
SAMURAI_WAVE_STUN = 1.5         # s aturdido si le devuelven la onda

SHOCK_SPEED = 330.0          # px/s de las ondas que salen por el suelo al aterrizar
SHOCK_RANGE = 320.0          # px que recorren
SHOCK_SIZE = (26, 28)

WAVE_SPEED = (340.0, 400.0)  # onda de ceniza, por fase
WAVE_SIZE = (22, 24)
WAVE_HIGH = 56.0             # px sobre el suelo del centro de la onda alta (se esquiva agachado)
WAVE_LOW = 20.0              # px de la onda baja de la fase 2 (se salta)
WAVE_GAP = 0.45              # s entre las dos ondas de la fase 2
WAVE_REFLECT_DAMAGE = 3      # daño al jefe si se le devuelve

# ---------------------------------------------------------------- Oni (jefe del nivel 2, ver oni.py)
BOSS_KINDS = ("samurai", "oni")     # valores de ;jefe= en los mapas
ONI_SIZE = (68, 128)         # hitbox; el Ronin salta unos 138 px
ONI_FRAME = (320, 224)       # lienzo de cada pose (tools/gemini/importar_oni.py)
ONI_FEET_Y = 214             # fila del lienzo donde apoyan los pies
ONI_HEALTH = 28
ONI_WALK_SPEED = (70.0, 105.0)               # px/s en guardia, por fase
ONI_THINK = ((0.8, 1.3), (0.5, 0.9))         # s en guardia antes de atacar, por fase
ONI_CLOSE = 76.0             # px de separación entre cajas desde los que usa el garrote
ONI_WINDUP = {"swing": 0.65, "leap": 0.60, "throw": 0.70}      # s de aviso
ONI_RECOVER = {"swing": 1.00, "leap": 1.00, "throw": 0.70}     # s abierto después de cada ataque
ONI_SWING_TIME = 0.30        # s que dura el barrido del garrote
ONI_SWING_ANGLES = (-150.0, 30.0)    # grados: 0 = hacia adelante, positivo = abajo (a 30 toca el suelo)
ONI_CLUB = 94.0              # px de la mano a la punta del garrote
ONI_CLUB_GRIP = 20.0         # px del mango que quedan por detrás de la mano
ONI_CLUB_HIT = 12.0          # px: grosor de la zona de golpe a cada lado del garrote
ONI_SHOULDER = 92            # px del hombro sobre los pies (el brazo también golpea)
ONI_HANDS = {                # puño que sostiene el garrote en cada pose: (px hacia adelante, px sobre los pies)
    "guardia": (52, 84), "alzar": (-36, 156), "golpe": (88, 47), "salto": (-15, 148), "roca": (-60, 22),
    "aturdido": (50, 18), "caido": (96, 16)}
ONI_ROCK_GAP = 0.55          # s entre rocas en la fase 2
ONI_PHASE2_ROCKS = 3         # rocas por ataque en la fase 2 (en la 1 lanza una)
ONI_ROCK_SPEED = 420.0       # px/s horizontales aproximados: tiempo de vuelo = distancia / esto ...
ONI_ROCK_TIME = (0.70, 1.10) # ... limitado entre estos segundos
ONI_ROCK_HELD = (0, 184)     # roca sostenida sobre la cabeza: (px hacia adelante, px sobre los pies)
ONI_ROCK_RELEASE = (92, 126) # de dónde sale lanzada: la mano extendida
ONI_STUN = 1.0               # s aturdido si le devuelven una roca
ONI_PLUNGE_STUN = 1.2        # s aturdido si el corte descendente le cae encima mientras se recupera
ROCK_RADIUS = 20
ROCK_GRAVITY = 900.0         # px/s^2
ROCK_REFLECT_DAMAGE = 2
ROCK_PARRY_REACH = 30        # px sobre la cabeza que también cubre el desvío contra una roca
ROCK_RETURN_SPEED = 620.0    # px/s aproximados de la roca devuelta
ROCK_RETURN_TIME = (0.35, 0.80)

