"""Efectos de sonido (assets/sounds/*.wav, generados con tools/sonido/generar_sonidos.py).

Si no hay dispositivo de audio o faltan archivos, el juego sigue igual, en silencio."""
import pygame

from nucleo import settings as S


def prepare():
    """Antes de pygame.init(): un búfer corto para que el sonido no llegue tarde."""
    try:
        pygame.mixer.pre_init(S.SOUND_RATE, -16, 1, 512)
    except (pygame.error, AttributeError, NotImplementedError):
        pass


class SoundBank:
    def __init__(self, enabled=True, folder=S.SOUNDS_DIR):
        self.enabled = enabled
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            for path in sorted(folder.glob("*.wav")):
                sound = pygame.mixer.Sound(str(path))
                sound.set_volume(S.SOUND_VOLUMES.get(path.stem, S.SOUND_VOLUME))
                self.sounds[path.stem] = sound
        except (pygame.error, OSError, AttributeError, NotImplementedError) as error:
            print(f"Aviso: sin sonido ({error}).")

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def play_all(self, names):
        for name in names:
            self.play(name)
