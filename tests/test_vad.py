import unittest

import numpy as np

from ai_audio_runtime.audio.vad import EnergyVAD, VADConfig


def _frame_bytes(samples: np.ndarray) -> bytes:
    return (samples * 32767).astype(np.int16).tobytes()


class EnergyVADTest(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_rate = 16000
        self.frame_ms = 30
        self.frame_size = int(self.sample_rate * self.frame_ms / 1000)

    def test_emits_segment_after_speech_and_silence(self) -> None:
        cfg = VADConfig(
            sample_rate=self.sample_rate,
            frame_duration_ms=self.frame_ms,
            energy_threshold=500.0,
            silence_duration_ms=300,
            min_speech_ms=200,
        )
        vad = EnergyVAD(cfg)

        speech = np.full(self.frame_size, 0.3, dtype=np.float32)
        silence = np.zeros(self.frame_size, dtype=np.float32)

        result = None
        for _ in range(20):  # 600ms speech
            result = vad.feed(_frame_bytes(speech))
        self.assertIsNone(result)

        for _ in range(12):  # 360ms silence
            result = vad.feed(_frame_bytes(silence))
            if result is not None:
                break
        self.assertIsNotNone(result)
        self.assertGreater(result.duration_ms, 0)

    def test_ignores_short_noise(self) -> None:
        cfg = VADConfig(
            sample_rate=self.sample_rate,
            frame_duration_ms=self.frame_ms,
            energy_threshold=500.0,
            silence_duration_ms=300,
            min_speech_ms=500,
        )
        vad = EnergyVAD(cfg)
        speech = np.full(self.frame_size, 0.3, dtype=np.float32)
        silence = np.zeros(self.frame_size, dtype=np.float32)

        result = None
        for _ in range(3):  # 90ms speech, below min
            result = vad.feed(_frame_bytes(speech))
        for _ in range(12):
            result = vad.feed(_frame_bytes(silence))

        self.assertIsNone(result)
        self.assertIsNone(vad.flush())


if __name__ == "__main__":
    unittest.main()
