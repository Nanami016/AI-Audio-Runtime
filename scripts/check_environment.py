#!/usr/bin/env python3
"""AI Audio Runtime MVP 的本地部署自检脚本。"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys


def main() -> int:
    checks = [
        ("python_version", sys.version_info >= (3, 10), platform.python_version()),
        ("platform", platform.system() in {"Darwin", "Windows", "Linux"}, platform.platform()),
        ("ffmpeg_optional", shutil.which("ffmpeg") is not None, shutil.which("ffmpeg") or "not found"),
    ]

    failed_required = False
    for name, passed, detail in checks:
        required = name != "ffmpeg_optional"
        status = "PASS" if passed else ("WARN" if not required else "FAIL")
        print(f"{status} {name}: {detail}")
        if required and not passed:
            failed_required = True

    if platform.system() == "Darwin":
        print("INFO macos_system_audio: ScreenCaptureKit available natively (macOS 13.0+) for subtitle capture")
        print("INFO macos_virtual_audio: BlackHole or Loopback needed only for Phase 3 virtual mic output")

    _check_hardware()

    return 1 if failed_required else 0


def _check_hardware() -> None:
    """Check and report hardware against minimum requirements."""
    if platform.system() != "Darwin":
        return

    mac_release = platform.mac_ver()[0]
    mac_major = int(mac_release.split(".")[0]) if mac_release else 0
    print(f"INFO macos_version: {mac_release or 'unknown'} (13.0+ required for ScreenCaptureKit audio)")

    if mac_major and mac_major < 13:
        print("WARN macos_version: ScreenCaptureKit audio capture requires macOS 13.0 (Ventura) or later")

    try:
        result = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"],
            capture_output=True,
            text=True,
            check=False,
        )
        chip = result.stdout.strip()
        if chip:
            print(f"INFO chip: {chip}")
            if "Apple" not in chip:
                print("WARN chip: non-Apple-Silicon detected; ASR uses MLX which requires Apple Silicon")
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["sysctl", "-n", "hw.memsize"],
            capture_output=True,
            text=True,
            check=False,
        )
        mem_bytes = int(result.stdout.strip())
        mem_gb = mem_bytes // (1024 ** 3)
        print(f"INFO memory: {mem_gb} GB (minimum 16 GB recommended)")
        if mem_gb < 16:
            print("WARN memory: less than 16 GB; local translation/TTS may cause swap and latency spikes")
    except Exception:
        pass


if __name__ == "__main__":
    raise SystemExit(main())
