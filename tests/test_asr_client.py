import unittest

from ai_audio_runtime.asr_client import MLXASRClient


class ASRClientTest(unittest.TestCase):
    def test_offline_server_returns_offline_marker(self) -> None:
        client = MLXASRClient(endpoint="http://127.0.0.1:9")
        result = client.transcribe(b"\x00\x00\x00\x00", 16000, "zh")
        self.assertEqual(result.text, "[ASR offline]")


if __name__ == "__main__":
    unittest.main()
