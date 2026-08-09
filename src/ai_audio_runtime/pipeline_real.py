"""Real pipeline orchestrator: audio -> VAD -> ASR -> translation -> UI.

Runs audio capture on a dedicated thread, processing in a worker thread,
and delivers results to the UI thread via callbacks. Designed to be called
from the PySide6 main thread.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict

from .audio.mic_capture import MicCapture
from .audio.vad import EnergyVAD, SpeechSegment, VADConfig
from .asr_client import MLXASRClient
from .translation_client import create_translator

logger = logging.getLogger(__name__)


@dataclass
class PipelineEvent:
    stage: str  # "asr", "translation", "done", "error", "status"
    original: str = ""
    translated: str = ""
    timings_ms: Dict[str, int] = field(default_factory=dict)
    message: str = ""


class SubtitlePipeline:
    """Wires capture -> VAD -> ASR -> translation, emits events via callback."""

    def __init__(
        self,
        asr_client: MLXASRClient,
        translator,
        source_lang: str = "zh",
        target_lang: str = "en",
        sample_rate: int = 16000,
        vad_config: VADConfig | None = None,
        on_event: Callable[[PipelineEvent], None] | None = None,
    ):
        self.asr = asr_client
        self.translator = translator
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.sample_rate = sample_rate
        self._on_event = on_event
        self._vad = EnergyVAD(vad_config or VADConfig(sample_rate=sample_rate))
        self._capture: MicCapture | None = None
        self._running = False
        self._processing_lock = threading.Lock()

    def start_mic(self, device: int | None = None):
        """Start microphone capture and begin processing."""
        self._running = True
        self._capture = MicCapture(
            sample_rate=self.sample_rate,
            frame_duration_ms=self._vad.cfg.frame_duration_ms,
            device=device,
            on_frame=self._on_audio_frame,
        )
        self._capture.start()
        self._emit(PipelineEvent(stage="status", message="Microphone active"))

    def stop(self):
        """Stop capture and processing."""
        self._running = False
        if self._capture:
            self._capture.stop()
            self._capture = None
        seg = self._vad.flush()
        if seg:
            self._process_segment(seg)
        self._emit(PipelineEvent(stage="status", message="Stopped"))

    def _on_audio_frame(self, pcm: bytes):
        """Called from the audio capture thread. Must not block."""
        segment = self._vad.feed(pcm)
        if segment:
            threading.Thread(
                target=self._process_segment, args=(segment,), daemon=True
            ).start()

    def _process_segment(self, segment: SpeechSegment):
        """Process one speech segment: ASR -> translation. Runs in worker thread."""
        if not self._running and not segment:
            return

        with self._processing_lock:
            self._emit(PipelineEvent(stage="status", message="Recognizing..."))

            # ASR
            t0 = time.perf_counter()
            result = self.asr.transcribe(
                segment.pcm_bytes, segment.sample_rate, self.source_lang
            )
            asr_ms = int((time.perf_counter() - t0) * 1000)

            if not result.text or result.text == "[ASR offline]":
                self._emit(PipelineEvent(
                    stage="error",
                    message=result.text or "ASR returned empty",
                    timings_ms={"asr_ms": asr_ms},
                ))
                return

            # Translation
            t1 = time.perf_counter()
            try:
                translated = self.translator.translate(
                    result.text, self.source_lang, self.target_lang
                )
            except Exception as e:
                logger.error(f"Translation failed: {e}")
                translated = ""
            translation_ms = int((time.perf_counter() - t1) * 1000)

            self._emit(PipelineEvent(
                stage="done",
                original=result.text,
                translated=translated,
                timings_ms={
                    "asr_ms": asr_ms,
                    "translation_ms": translation_ms,
                    "total_ms": asr_ms + translation_ms,
                },
            ))

    def _emit(self, event: PipelineEvent):
        if self._on_event:
            self._on_event(event)
