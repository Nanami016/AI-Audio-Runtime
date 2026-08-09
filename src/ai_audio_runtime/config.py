"""TOML-based configuration management."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_PATH = Path.home() / ".config" / "ai-audio-runtime" / "config.toml"
PROJECT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "config.toml"

DEFAULTS: dict = {
    "hotkey": {"key": "F8", "modifiers": []},
    "language": {"source": "zh", "target": "en"},
    "asr": {"endpoint": "http://127.0.0.1:8001", "model": "Qwen3-ASR-1.7B"},
    "translation": {"backend": "stub", "api_key": "", "model": ""},
    "tts": {"backend": "stub", "api_key": "", "model": ""},
    "devices": {"input": "", "output": ""},
    "audio": {
        "sample_rate": 16000,
        "channels": 1,
        "frame_duration_ms": 30,
        "vad_energy_threshold": 500.0,
        "vad_silence_duration_ms": 700,
        "vad_min_speech_ms": 300,
    },
}


@dataclass
class AppConfig:
    hotkey: dict = field(default_factory=lambda: dict(DEFAULTS["hotkey"]))
    language: dict = field(default_factory=lambda: dict(DEFAULTS["language"]))
    asr: dict = field(default_factory=lambda: dict(DEFAULTS["asr"]))
    translation: dict = field(default_factory=lambda: dict(DEFAULTS["translation"]))
    tts: dict = field(default_factory=lambda: dict(DEFAULTS["tts"]))
    devices: dict = field(default_factory=lambda: dict(DEFAULTS["devices"]))
    audio: dict = field(default_factory=lambda: dict(DEFAULTS["audio"]))

    @property
    def source_lang(self) -> str:
        return self.language.get("source", "zh")

    @property
    def target_lang(self) -> str:
        return self.language.get("target", "en")

    @property
    def asr_endpoint(self) -> str:
        return self.asr.get("endpoint", "http://127.0.0.1:8000")

    @property
    def sample_rate(self) -> int:
        return int(self.audio.get("sample_rate", 16000))

    @property
    def vad_silence_ms(self) -> int:
        return int(self.audio.get("vad_silence_duration_ms", 700))

    @property
    def vad_energy_threshold(self) -> float:
        return float(self.audio.get("vad_energy_threshold", 500.0))

    @property
    def vad_min_speech_ms(self) -> int:
        return int(self.audio.get("vad_min_speech_ms", 300))


def load_config(path: Path | None = None) -> AppConfig:
    """Load config from TOML file, falling back to defaults."""
    path = path or (PROJECT_CONFIG_PATH if PROJECT_CONFIG_PATH.exists() else CONFIG_PATH)
    cfg = AppConfig()
    if not path.exists():
        return cfg
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except Exception:
        return cfg
    for section in ("hotkey", "language", "asr", "translation", "tts", "devices", "audio"):
        if section in data and isinstance(data[section], dict):
            merged = dict(getattr(cfg, section))
            merged.update(data[section])
            setattr(cfg, section, merged)
    return cfg
