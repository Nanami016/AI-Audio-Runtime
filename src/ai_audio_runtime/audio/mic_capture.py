"""Threaded microphone capture using sounddevice (PortAudio).

Continuously captures audio into a ring buffer. The capture callback
never blocks on processing; consumers poll via ``read_available()``.
"""

from __future__ import annotations

import queue
import threading
from typing import Callable

import numpy as np
import sounddevice as sd


class MicCapture:
    """Microphone capture with frame-level callback delivery."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        frame_duration_ms: int = 30,
        device: int | None = None,
        on_frame: Callable[[bytes], None] | None = None,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size = int(sample_rate * frame_duration_ms / 1000)
        self.device = device
        self._on_frame = on_frame
        self._stream: sd.InputStream | None = None
        self._running = False
        self._lock = threading.Lock()

    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status):
        if status and status.input_overflow:
            pass
        if self._on_frame and self._running:
            pcm = (indata[:, 0] * 32767).astype(np.int16).tobytes()
            self._on_frame(pcm)

    def start(self):
        with self._lock:
            if self._running:
                return
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                blocksize=self.frame_size,
                dtype="float32",
                device=self.device,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._running = True

    def stop(self):
        with self._lock:
            self._running = False
            if self._stream:
                self._stream.stop()
                self._stream.close()
                self._stream = None

    @property
    def is_running(self) -> bool:
        return self._running

    @staticmethod
    def list_devices() -> list[dict]:
        devices = sd.query_devices()
        inputs = []
        for i, d in enumerate(devices):
            if d["max_input_channels"] > 0:
                inputs.append({
                    "index": i,
                    "name": d["name"],
                    "channels": d["max_input_channels"],
                    "default_rate": d["default_samplerate"],
                })
        return inputs
