"""用于本地部署冒烟测试的最小运行时链路。"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Dict


@dataclass(frozen=True)
class RuntimeResult:
    source_text: str
    transcript: str
    translated_text: str
    target_language: str
    audio_route: str
    timings_ms: Dict[str, int]


class MockAudioRuntime:
    """未来 ASR/translation/TTS 链路的零依赖占位实现。"""

    def process_turn(
        self,
        source_text: str,
        target_language: str = "en",
        audio_route: str = "speaker",
    ) -> RuntimeResult:
        started = perf_counter()

        asr_started = perf_counter()
        transcript = self._mock_asr(source_text)
        asr_ms = self._elapsed_ms(asr_started)

        translation_started = perf_counter()
        translated_text = self._mock_translate(transcript, target_language)
        translation_ms = self._elapsed_ms(translation_started)

        tts_started = perf_counter()
        self._mock_tts(translated_text, audio_route)
        tts_ms = self._elapsed_ms(tts_started)

        total_ms = self._elapsed_ms(started)
        return RuntimeResult(
            source_text=source_text,
            transcript=transcript,
            translated_text=translated_text,
            target_language=target_language,
            audio_route=audio_route,
            timings_ms={
                "capture_ms": 0,
                "vad_ms": 0,
                "asr_ms": asr_ms,
                "translation_ms": translation_ms,
                "tts_ms": tts_ms,
                "output_ms": 0,
                "total_ms": total_ms,
            },
        )

    def _mock_asr(self, source_text: str) -> str:
        return source_text.strip()

    def _mock_translate(self, transcript: str, target_language: str) -> str:
        phrasebook = {
            ("你好", "en"): "Hello.",
            ("谢谢", "en"): "Thank you.",
            ("我想确认一下今天的会议安排", "en"): "I would like to confirm today's meeting schedule.",
        }
        return phrasebook.get((transcript, target_language), f"[{target_language}] {transcript}")

    def _mock_tts(self, translated_text: str, audio_route: str) -> None:
        if not translated_text:
            raise ValueError("translated_text must not be empty")
        if audio_route not in {"speaker", "virtual_mic"}:
            raise ValueError("audio_route must be 'speaker' or 'virtual_mic'")

    def _elapsed_ms(self, started: float) -> int:
        return int((perf_counter() - started) * 1000)
