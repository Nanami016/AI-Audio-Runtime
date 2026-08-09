import tempfile
import unittest
from pathlib import Path

from ai_audio_runtime.config import AppConfig, load_config


class ConfigTest(unittest.TestCase):
    def test_defaults(self) -> None:
        cfg = load_config(Path("/nonexistent/config.toml"))
        self.assertEqual(cfg.source_lang, "zh")
        self.assertEqual(cfg.target_lang, "en")
        self.assertEqual(cfg.sample_rate, 16000)

    def test_corrupt_file_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text("not [valid toml")
            cfg = load_config(path)
        self.assertEqual(cfg.source_lang, "zh")
        self.assertEqual(cfg.asr_endpoint, "http://127.0.0.1:8001")

    def test_section_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text('[language]\nsource = "en"\ntarget = "ja"\n')
            cfg = load_config(path)
        self.assertEqual(cfg.source_lang, "en")
        self.assertEqual(cfg.target_lang, "ja")


if __name__ == "__main__":
    unittest.main()
