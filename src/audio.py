"""搞笑音效：用 Python 标准库合成 WAV，不依赖任何音频素材文件。"""

import io
import math
import random
import wave

import pygame

RATE = 22050


class SoundKit:
    """生成并播放跳跃、拾取、打滑、受伤、胜利音效。"""

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sounds = {}
        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE, size=-8, channels=1)
        except Exception:
            self.enabled = False
            return
        self.sounds = {
            "jump": self._seq([(660, 0.06), (990, 0.09)], "square"),
            "pickup": self._seq([(523, 0.06), (659, 0.06), (784, 0.10)], "square"),
            "banana": self._seq([(440, 0.07), (330, 0.08)], "sine"),
            "slip": self._slide(800, 160, 0.45),
            "scream": self._scream(),
            "bonk": self._bonk(),
            "hurt": self._noise(0.28),
            "win": self._seq([(523, 0.12), (659, 0.12), (784, 0.12), (1047, 0.26)], "square"),
        }

    def play(self, name):
        """播放音效；无音频设备时静默跳过。"""
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    @staticmethod
    def _tone(freq, duration, shape="square", volume=0.25):
        """合成一段单音，返回 8 位无符号 PCM 字节。"""
        n = max(1, int(RATE * duration))
        data = bytearray()
        phase = 0.0
        for i in range(n):
            phase += 2 * math.pi * freq / RATE
            if shape == "noise":
                value = random.uniform(-1.0, 1.0)
            elif shape == "sine":
                value = math.sin(phase)
            else:
                value = 1.0 if math.sin(phase) >= 0 else -1.0
            # 短促的淡入淡出，避免爆音
            envelope = min(1.0, i / (RATE * 0.008)) * max(0.0, 1.0 - i / n)
            sample = int(128 + 127 * volume * value * envelope)
            data.append(max(0, min(255, sample)))
        return bytes(data)

    def _seq(self, steps, shape):
        """把多个单音串成一段旋律。"""
        raw = b"".join(self._tone(f, d, shape) for f, d in steps)
        return self._sound(raw)

    def _slide(self, start_freq, end_freq, duration):
        """频率下滑音：猫踩香蕉皮时的滑稽效果。"""
        n = int(RATE * duration)
        data = bytearray()
        for i in range(n):
            t = i / n
            freq = start_freq + (end_freq - start_freq) * t
            phase = 2 * math.pi * freq * i / RATE
            envelope = max(0.0, 1.0 - t)
            sample = int(128 + 127 * 0.25 * math.sin(phase) * envelope)
            data.append(max(0, min(255, sample)))
        return self._sound(bytes(data))

    def _scream(self):
        """猫被香蕉砸中的惨叫：先拔高再带颤音下滑，像一声'喵嗷~'。"""
        n = int(RATE * 0.55)
        data = bytearray()
        phase = 0.0
        for i in range(n):
            t = i / n
            # 前 25% 频率上扬，之后拖长下滑
            if t < 0.25:
                base = 500 + 800 * (t / 0.25)
            else:
                base = 1300 - 850 * ((t - 0.25) / 0.75)
            vibrato = 1.0 + 0.04 * math.sin(2 * math.pi * 18 * t)  # 颤音
            phase += 2 * math.pi * base * vibrato / RATE
            wave = math.sin(phase) + 0.30 * math.sin(2 * phase)
            envelope = min(1.0, i / (RATE * 0.01)) * max(0.0, 1.0 - t) ** 0.7
            sample = int(128 + 127 * 0.30 * wave * envelope)
            data.append(max(0, min(255, sample)))
        return self._sound(bytes(data))

    def _bonk(self):
        """撞墙的闷响：低频短音 + 一点噪声，像'咚'的一声。"""
        low = self._tone(140, 0.16, "square", volume=0.30)
        noise = self._tone(0, 0.09, "noise", volume=0.12)
        return self._sound(low + noise)

    def _noise(self, duration):
        """噪声：掉进熔岩时的爆炸声。"""
        return self._sound(self._tone(0, duration, "noise"))

    @staticmethod
    def _sound(raw):
        """把 PCM 字节包装成 pygame.mixer.Sound。"""
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(1)
            wav.setframerate(RATE)
            wav.writeframes(raw)
        buffer.seek(0)
        return pygame.mixer.Sound(file=buffer)
