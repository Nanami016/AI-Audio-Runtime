"""Translation backend adapter.

Supports any OpenAI-compatible chat API (OpenAI, DeepSeek, local LLM)
and falls back to a stub for development without an API key.
"""

from __future__ import annotations

import time

LANG_NAMES = {
    "zh": "Chinese", "en": "English", "ja": "Japanese", "ko": "Korean",
    "es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese",
    "ru": "Russian", "ar": "Arabic", "it": "Italian", "th": "Thai",
    "vi": "Vietnamese", "id": "Indonesian", "tr": "Turkish",
    "hi": "Hindi", "ms": "Malay", "nl": "Dutch", "sv": "Swedish",
    "da": "Danish", "fi": "Finnish", "pl": "Polish", "cs": "Czech",
    "fil": "Filipino", "fa": "Persian", "el": "Greek", "ro": "Romanian",
    "hu": "Hungarian", "mk": "Macedonian", "yue": "Cantonese",
}


class StubTranslator:
    """Pass-through translator for development without an API key."""

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        return text


class OpenAITranslator:
    """OpenAI-compatible translation via chat completions API."""

    def __init__(self, endpoint: str, api_key: str, model: str):
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.model = model

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        import requests

        src = LANG_NAMES.get(source_lang, source_lang)
        tgt = LANG_NAMES.get(target_lang, target_lang)

        url = f"{self.endpoint}/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"You are a professional translator. "
                        f"Translate the user's text from {src} to {tgt}. "
                        f"Output ONLY the translation, nothing else."
                    ),
                },
                {"role": "user", "content": text},
            ],
            "temperature": 0.3,
        }

        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


def create_translator(config: dict) -> StubTranslator | OpenAITranslator:
    """Factory: build a translator from config dict."""
    backend = config.get("backend", "stub")
    if backend == "openai":
        return OpenAITranslator(
            endpoint=config.get("endpoint", "https://api.openai.com"),
            api_key=config.get("api_key", ""),
            model=config.get("model", "gpt-4o-mini"),
        )
    return StubTranslator()
