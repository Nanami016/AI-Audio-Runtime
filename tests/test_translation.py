import unittest

from ai_audio_runtime.translation_client import StubTranslator, create_translator


class TranslationTest(unittest.TestCase):
    def test_stub_returns_source_text(self) -> None:
        translator = create_translator({})
        self.assertIsInstance(translator, StubTranslator)
        self.assertEqual(translator.translate("你好", "zh", "en"), "你好")


if __name__ == "__main__":
    unittest.main()
