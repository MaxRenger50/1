from pathlib import Path

import pygame


class AudioManager:
    """Central audio playback manager using pygame mixer."""

    def __init__(self) -> None:
        self.initialized = False

    def init_audio(self) -> bool:
        try:
            if not self.initialized:
                pygame.mixer.init()
                self.initialized = True
            return True
        except pygame.error:
            self.initialized = False
            return False

    def play_sound(self, path: str, volume: int) -> tuple[bool, str]:
        if not self.initialized and not self.init_audio():
            return False, "Audio device unavailable."

        sound_file = Path(path)
        if not sound_file.exists():
            return False, f"Missing sound file: {sound_file}"

        try:
            sound = pygame.mixer.Sound(str(sound_file))
            sound.set_volume(max(0.0, min(1.0, volume / 100.0)))
            sound.play()
            return True, "Playing sound"
        except pygame.error as err:
            return False, f"Cannot play sound: {err}"

    def play_sound_with_fade(self, path: str, volume: int, fade_ms: int) -> tuple[bool, str]:
        if not self.initialized and not self.init_audio():
            return False, "Audio device unavailable."

        sound_file = Path(path)
        if not sound_file.exists():
            return False, f"Missing sound file: {sound_file}"

        try:
            sound = pygame.mixer.Sound(str(sound_file))
            sound.set_volume(max(0.0, min(1.0, volume / 100.0)))
            sound.play(fade_ms=max(0, fade_ms))
            return True, "Playing sound with fade"
        except pygame.error as err:
            return False, f"Cannot play faded sound: {err}"

    def shutdown(self) -> None:
        if self.initialized:
            try:
                pygame.mixer.stop()
                pygame.mixer.quit()
            except pygame.error:
                pass
            finally:
                self.initialized = False
