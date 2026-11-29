"""Efectos de sonido (assets/sounds/*.wav) y música de fondo (assets/music/*.wav), generados con tools/sonido/.

Los volúmenes van de 0 a 100 % y se eligen en el menú Configuración. Si no hay dispositivo de audio o faltan
archivos, el juego sigue igual, en silencio."""
import pygame

from interfaz import menu
from nucleo import settings as S

AUDIO_ERRORS = (pygame.error, OSError, AttributeError, NotImplementedError)


def prepare():
    """Antes de pygame.init(): un búfer corto para que el sonido no llegue tarde."""
    try:
        pygame.mixer.pre_init(S.SOUND_RATE, -16, 1, 512)
    except AUDIO_ERRORS:
        pass


def music_track(screen, theme=None, boss=False, in_level=False):
    """Pista que corresponde (None = silencio). En victoria y derrota se calla para que se oiga su melodía; sin nivel
    cargado y en las escenas de la historia suena la del menú; con el jefe en la arena, la del jefe; si no, la del tema del nivel."""
    if screen in (menu.VICTORY, menu.DEFEAT):
        return None
    if not in_level or screen == menu.STORY:
        return "menu"
    if boss:
        return "jefe"
    return S.MUSIC_BY_THEME.get(theme, "aldea")


class SoundBank:
    def __init__(self, effects=100, music=100, folder=S.SOUNDS_DIR, music_folder=S.MUSIC_DIR):
        self.effects_volume, self.music_volume = effects, music     # porcentajes
        self.music_folder = music_folder
        self.track = None                                           # pista pedida (aunque no haya audio)
        self.sounds = {}
        self.ready = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            self.ready = True
            for path in sorted(folder.glob("*.wav")):
                self.sounds[path.stem] = pygame.mixer.Sound(str(path))
        except AUDIO_ERRORS as error:
            print(f"Aviso: sin sonido ({error}).")
        self.set_effects_volume(effects)

    def set_effects_volume(self, percent):
        """Cada efecto tiene su volumen propio (SOUND_VOLUMES); el porcentaje lo multiplica."""
        self.effects_volume = percent
        for name, sound in self.sounds.items():
            sound.set_volume(S.SOUND_VOLUMES.get(name, S.SOUND_VOLUME) * percent / 100)

    def set_music_volume(self, percent):
        self.music_volume = percent
        if self.ready and self.track:
            try:
                pygame.mixer.music.set_volume(S.MUSIC_GAIN * percent / 100)
            except AUDIO_ERRORS:
                pass

    def play(self, name):
        if self.effects_volume > 0 and name in self.sounds:
            self.sounds[name].play()

    def play_all(self, names):
        for name in names:
            self.play(name)

    def music(self, track):
        """Pone en bucle la pista `track` (None la detiene). Si ya está sonando, no hace nada."""
        if track == self.track:
            return
        self.track = track
        if not self.ready:
            return
        try:
            if track is None:
                pygame.mixer.music.stop()
                return
            pygame.mixer.music.load(str(self.music_folder / f"{track}.wav"))
            self.set_music_volume(self.music_volume)
            pygame.mixer.music.play(-1, fade_ms=S.MUSIC_FADE_MS)
            self.set_music_volume(self.music_volume)        # algunas versiones reinician el volumen al empezar
        except AUDIO_ERRORS as error:
            pygame.mixer.music.stop()                       # que no siga sonando la pista anterior
            print(f"Aviso: sin música ({error}).")
