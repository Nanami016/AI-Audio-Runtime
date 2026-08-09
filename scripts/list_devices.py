#!/usr/bin/env python3
"""List available audio input/output devices."""

from __future__ import annotations

import sounddevice as sd


def main() -> int:
    print("INPUT DEVICES")
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            print(f"  [{i}] {dev['name']} ({dev['max_input_channels']}ch)")
    print("OUTPUT DEVICES")
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_output_channels"] > 0:
            print(f"  [{i}] {dev['name']} ({dev['max_output_channels']}ch)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
