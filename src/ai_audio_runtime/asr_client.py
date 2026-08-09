"""ASR client adapter for the qwen3-asr-server MLX backend."""

from __future__ import annotations

import io
import struct
import time
import wave

from .interfaces import TranscriptResult


class MLXASRClient:
    """Calls the local qwen3-asr-server via its Whisper-compatible API."""

    def __init__(self, endpoint: str, model: str = "Qwen3-ASR-1.7B"):
        self.endpoint = endpoint.rstrip("/")
        self.model = model

    def transcribe(
        self, audio_bytes: bytes, sample_rate: int, language: str
    ) -> TranscriptResult:
        import requests

        wav_bytes = _pcm_to_wav(audio_bytes, sample_rate)
        url = f"{self.endpoint}/v1/audio/transcriptions"
        files = {"file": ("chunk.wav", wav_bytes, "audio/wav")}
        data = {"model": self.model}

        start = time.perf_counter()
        try:
            resp = requests.post(url, files=files, data=data, timeout=30)
            resp.raise_for_status()
            result = resp.json()
        except requests.exceptions.ConnectionError:
            return TranscriptResult(
                text="[ASR offline]",
                language=language,
                timings_ms={"asr_ms": -1},
            )

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return TranscriptResult(
            text=result.get("text", "").strip(),
            language=result.get("language", language),
            timings_ms={"asr_ms": elapsed_ms},
        )


def _pcm_to_wav(pcm: bytes, sample_rate: int, channels: int = 1, sampwidth: int = 2) -> bytes:
    """Wrap raw 16-bit PCM bytes into a WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()
