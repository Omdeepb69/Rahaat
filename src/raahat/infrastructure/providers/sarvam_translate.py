"""Sarvam text translation adapter (POST /translate).

Reports whose language is known go to Sarvam-Translate, which covers 22 Indian
languages including Konkani. When the language is undetermined, Mayura is used
because it can detect the source itself. Long reports are sent in pieces cut at
sentence ends, within each model's character limit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import httpx

from .base import ProviderError, ProviderNotConfigured, Stopwatch, translate_http_errors

PROVIDER = "sarvam_translate"
KNOWN_MODEL = "sarvam-translate:v1"
DETECT_MODEL = "mayura:v1"
LIMITS = {KNOWN_MODEL: 2000, DETECT_MODEL: 1000}

LOCALES = {
    code: f"{code}-IN"
    for code in (
        "hi", "ml", "mr", "ta", "te", "kn", "bn", "gu", "pa", "as", "ur", "ne", "kok",
        "ks", "sd", "sa", "sat", "mni", "brx", "mai", "doi",
    )
} | {"or": "od-IN", "od": "od-IN"}

_SENTENCE = re.compile(r"(?<=[.!?।\n])\s+")


@dataclass(frozen=True)
class TextTranslation:
    text: str
    source_language: Optional[str]
    provider: str
    model: str
    duration_ms: float


def split_text(text: str, limit: int) -> list[str]:
    """Pieces of at most ``limit`` characters, cut at sentence ends where possible."""
    pieces: list[str] = []
    current = ""
    for sentence in _SENTENCE.split(text.strip()):
        while len(sentence) > limit:
            if current:
                pieces.append(current)
                current = ""
            cut = sentence.rfind(" ", 1, limit)
            cut = cut if cut > 0 else limit
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].lstrip()
        if current and len(current) + 1 + len(sentence) > limit:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}" if current else sentence
    if current:
        pieces.append(current)
    return pieces


class SarvamTranslateClient:
    name = PROVIDER
    model = KNOWN_MODEL

    def __init__(
        self,
        *,
        api_key: Optional[str],
        base_url: str,
        timeout_seconds: float = 30.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._api_key = api_key
        self._endpoint = f"{base_url.rstrip('/')}/translate"
        self._timeout = timeout_seconds
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def to_english(self, text: str, *, source_language: Optional[str]) -> TextTranslation:
        if not self._api_key:
            raise ProviderNotConfigured(PROVIDER, "SARVAM_API_KEY")
        if not text.strip():
            raise ProviderError(PROVIDER, "nothing to translate")
        source = LOCALES.get((source_language or "").lower())
        model = KNOWN_MODEL if source else DETECT_MODEL
        translated: list[str] = []
        detected: Optional[str] = None
        watch = Stopwatch()
        with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
            for piece in split_text(text, LIMITS[model]):
                with translate_http_errors(PROVIDER):
                    response = client.post(
                        self._endpoint,
                        headers={"api-subscription-key": self._api_key},
                        json={
                            "input": piece,
                            "source_language_code": source or "auto",
                            "target_language_code": "en-IN",
                            "model": model,
                            "mode": "formal",
                        },
                    )
                    response.raise_for_status()
                try:
                    body = response.json()
                    result = body["translated_text"]
                    detected = detected or body.get("source_language_code")
                except (ValueError, KeyError, TypeError, AttributeError) as exc:
                    raise ProviderError(PROVIDER, "unexpected response shape") from exc
                if not isinstance(result, str) or not result.strip():
                    raise ProviderError(PROVIDER, "translation missing from response")
                translated.append(result.strip())
        return TextTranslation(
            text=" ".join(translated),
            source_language=str(detected).split("-")[0] if detected else None,
            provider=PROVIDER,
            model=model,
            duration_ms=watch.elapsed_ms,
        )
