#!/usr/bin/env python3
"""运行零依赖的语音翻译 mock 链路。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_audio_runtime import MockAudioRuntime


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", default="我想确认一下今天的会议安排")
    parser.add_argument("--target-language", default="en")
    parser.add_argument("--audio-route", choices=["speaker", "virtual_mic"], default="speaker")
    args = parser.parse_args()

    runtime = MockAudioRuntime()
    result = runtime.process_turn(
        source_text=args.text,
        target_language=args.target_language,
        audio_route=args.audio_route,
    )
    print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
