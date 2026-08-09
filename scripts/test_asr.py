#!/usr/bin/env python3
"""Transcribe a local audio file through qwen3-asr-server."""

from __future__ import annotations

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

from ai_audio_runtime.asr_client import MLXASRClient


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True, help="Path to audio file (mp3/wav/etc.)")
    parser.add_argument("--language", default="zh")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8001")
    args = parser.parse_args()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(Path(args.audio).resolve()),
            "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", tmp_path,
        ],
        check=True,
        capture_output=True,
    )

    with wave.open(tmp_path, "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
        sample_rate = wf.getframerate()

    client = MLXASRClient(endpoint=args.endpoint)
    result = client.transcribe(pcm, sample_rate, args.language)
    print(f"language={result.language}")
    print(f"transcript={result.text}")
    print(f"asr_ms={result.timings_ms.get('asr_ms')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
