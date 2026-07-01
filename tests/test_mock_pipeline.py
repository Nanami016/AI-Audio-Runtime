import unittest

from ai_audio_runtime import MockAudioRuntime


class MockAudioRuntimeTest(unittest.TestCase):
    def test_translates_known_phrase(self) -> None:
        result = MockAudioRuntime().process_turn(
            "我想确认一下今天的会议安排",
            target_language="en",
        )

        self.assertEqual(result.translated_text, "I would like to confirm today's meeting schedule.")
        self.assertEqual(result.audio_route, "speaker")
        self.assertIn("total_ms", result.timings_ms)

    def test_accepts_virtual_mic_route(self) -> None:
        result = MockAudioRuntime().process_turn(
            "谢谢",
            target_language="en",
            audio_route="virtual_mic",
        )

        self.assertEqual(result.translated_text, "Thank you.")
        self.assertEqual(result.audio_route, "virtual_mic")


if __name__ == "__main__":
    unittest.main()

