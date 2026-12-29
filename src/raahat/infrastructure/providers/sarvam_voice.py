"""Sarvam Bulbul text-to-speech adapter (POST /text-to-speech).

Returns WAV audio. Synthesised prompts are cached on disk by a hash of
(model, speaker, language, text), so a fixed question is synthesised once.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import os
import tempfile
from pathlib import Path
from typing import Optional

import httpx

from .base import ProviderError, ProviderNotConfigured, translate_http_errors

PROVIDER = "sarvam_bulbul"
SAMPLE_RATE = 16000

LOCALES = {code: f"{code}-IN" for code in ("hi", "en", "ml", "mr", "ta", "te", "kn", "bn", "gu", "pa")} | {
    "or": "od-IN", "od": "od-IN",
}


class BulbulClient:
    name = PROVIDER

    def __init__(
        self,
        *,
        api_key: Optional[str],
        base_url: str,
        model: str,
        speaker: str,
        cache_dir: Path,
        timeout_seconds: float = 30.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._api_key = api_key
        self._endpoint = f"{base_url.rstrip('/')}/text-to-speech"
        self.model = model
        self.speaker = speaker
        self._cache_dir = cache_dir
        self._timeout = timeout_seconds
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def _cache_path(self, locale: str, text: str) -> Path:
        key = hashlib.sha256(f"{self.model}|{self.speaker}|{locale}|{text}".encode()).hexdigest()
        return self._cache_dir / f"{key}.wav"

    def synthesize(self, text: str, *, language: str) -> bytes:
        """WAV bytes (16 kHz) for ``text`` spoken in ``language`` (short code)."""
        if not self._api_key:
            raise ProviderNotConfigured(PROVIDER, "SARVAM_API_KEY")
        text = text.strip()
        if not text:
            raise ProviderError(PROVIDER, "nothing to speak")
        locale = LOCALES.get(language)
        if locale is None:
            raise ProviderError(PROVIDER, f"language {language!r} is not supported")
        cached = self._cache_path(locale, text)
        if cached.is_file():
            return cached.read_bytes()
        with translate_http_errors(PROVIDER):
            with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.post(
                    self._endpoint,
                    headers={"api-subscription-key": self._api_key},
                    json={
                        "text": text,
                        "language_code": locale,
                        "model": self.model,
                        "speaker": self.speaker,
                        "speech_sample_rate": SAMPLE_RATE,
                        "output_audio_codec": "wav",
                    },
                )
                response.raise_for_status()
        try:
            audio = base64.b64decode(response.json()["audios"][0], validate=True)
        except (ValueError, KeyError, IndexError, TypeError, binascii.Error) as exc:
            raise ProviderError(PROVIDER, "unexpected response shape") from exc
        if not audio.startswith(b"RIFF"):
            raise ProviderError(PROVIDER, "response was not WAV audio")
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self._cache_dir, suffix=".part")
        with os.fdopen(fd, "wb") as handle:
            handle.write(audio)
        os.replace(tmp, cached)
        return audio
