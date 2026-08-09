"""Backend interface contracts shared by mock and real implementations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Protocol


@dataclass
class TranscriptResult:
    text: str
    language: str = "unknown"
    timings_ms: Dict[str, int] = field(default_factory=dict)


class ASRBackend(Protocol):
    def transcribe(
        self, audio_bytes: bytes, sample_rate: int, language: str
    ) -> TranscriptResult: ...


class TranslationBackend(Protocol):
    def translate(self, text: str, source_lang: str, target_lang: str) -> str: ...


class TTSBackend(Protocol):
    def synthesize(self, text: str, language: str) -> bytes: ...
