"""Energy-based voice activity detection for utterance segmentation.

Zero-dependency VAD: splits continuous audio into speech segments using
RMS energy thresholding. Good enough for MVP; can be replaced with
webrtcvad or silero later via the same interface.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class VADConfig:
    energy_threshold: float = 500.0
    frame_duration_ms: int = 30
    sample_rate: int = 16000
    silence_duration_ms: int = 700
    min_speech_ms: int = 300
    padding_ms: int = 100


@dataclass
class SpeechSegment:
    pcm_bytes: bytes
    sample_rate: int
    duration_ms: int


class EnergyVAD:
    """Stateful VAD that accumulates frames and emits complete segments."""

    def __init__(self, config: VADConfig | None = None):
        self.cfg = config or VADConfig()
        self._frame_size = int(
            self.cfg.sample_rate * self.cfg.frame_duration_ms / 1000
        )
        self._buffer: list[bytes] = []
        self._speech_frames: list[bytes] = []
        self._in_speech = False
        self._silence_count = 0
        self._total_silence_needed = self.cfg.silence_duration_ms // self.cfg.frame_duration_ms

    def feed(self, pcm_int16: bytes) -> SpeechSegment | None:
        """Feed one frame of 16-bit PCM. Returns a segment when speech ends."""
        self._buffer.append(pcm_int16)

        samples = np.frombuffer(pcm_int16, dtype=np.int16).astype(np.float32)
        energy = float(np.sqrt(np.mean(samples ** 2))) if len(samples) > 0 else 0.0

        if energy > self.cfg.energy_threshold:
            if not self._in_speech:
                self._in_speech = True
            self._speech_frames.extend(self._buffer)
            self._buffer.clear()
            self._silence_count = 0
        else:
            if self._in_speech:
                self._speech_frames.extend(self._buffer)
                self._buffer.clear()
                self._silence_count += 1

                if self._silence_count >= self._total_silence_needed:
                    return self._emit_segment()

        return None

    def flush(self) -> SpeechSegment | None:
        """Emit any remaining speech when audio stops."""
        if self._in_speech and self._speech_frames:
            return self._emit_segment()
        return None

    def _emit_segment(self) -> SpeechSegment | None:
        pcm = b"".join(self._speech_frames)
        self._speech_frames.clear()
        self._buffer.clear()
        self._in_speech = False
        self._silence_count = 0

        frame_count = len(pcm) // 2
        duration_ms = int(frame_count / self.cfg.sample_rate * 1000)
        if duration_ms < self.cfg.min_speech_ms:
            return None

        return SpeechSegment(pcm_bytes=pcm, sample_rate=self.cfg.sample_rate, duration_ms=duration_ms)

    @property
    def is_speaking(self) -> bool:
        return self._in_speech
