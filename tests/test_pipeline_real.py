import unittest

from ai_audio_runtime.interfaces import TranscriptResult
from ai_audio_runtime.pipeline_real import PipelineEvent, SubtitlePipeline
from ai_audio_runtime.audio.vad import SpeechSegment
from ai_audio_runtime.translation_client import StubTranslator


class FakeASR:
    def transcribe(self, audio_bytes, sample_rate, language):
        return TranscriptResult(text="你好", language=language)


class PipelineRealTest(unittest.TestCase):
    def test_process_segment_emits_done_event(self) -> None:
        events = []
        pipeline = SubtitlePipeline(
            asr_client=FakeASR(),
            translator=StubTranslator(),
            source_lang="zh",
            target_lang="en",
            on_event=events.append,
        )
        pipeline._process_segment(
            SpeechSegment(pcm_bytes=b"\x00\x00" * 1600, sample_rate=16000, duration_ms=100)
        )

        done = [e for e in events if e.stage == "done"]
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0].original, "你好")
        self.assertIn("asr_ms", done[0].timings_ms)


if __name__ == "__main__":
    unittest.main()
