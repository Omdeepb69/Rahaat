"""Sarvam Saaras speech-to-text adapter (POST /speech-to-text).

Multipart upload with ``file``, ``model``, ``mode`` and ``language_code``,
authenticated with the ``api-subscription-key`` header. The endpoint accepts
at most 30 seconds of audio, so longer WAV recordings are sent in consecutive
parts and the transcripts joined in order.
"""
from __future__ import annotations

import io
import wave
from dataclasses import dataclass
from typing import Any, Optional

import httpx

from .base import ProviderError, ProviderNotConfigured, Stopwatch, translate_http_errors

PROVIDER = "sarvam_saaras"
AUTO_LANGUAGE = "unknown"
MAX_PART_SECONDS = 28

# Short code -> Saaras locale. Languages not listed are sent as automatic
# detection rather than guessed.
LOCALES = {
    code: f"{code}-IN"
    for code in (
        "hi", "en", "ml", "mr", "ta", "te", "kn", "bn", "gu", "pa", "as", "ur", "ne", "kok",
        "ks", "sd", "sa", "sat", "mni", "brx", "mai", "doi",
    )
} | {"or": "od-IN", "od": "od-IN"}


@dataclass(frozen=True)
class Transcription:
    text: str
    language: Optional[str]
    # Saaras reports how sure it is of the language, not of the words, so this
    # stays None. Never defaulted.
    confidence: Optional[float]
    provider: str
    model: str
    duration_ms: float
    language_probability: Optional[float] = None


def sniff_audio(raw: bytes, sample_rate: int = 16000) -> tuple[str, str, bytes]:
    """Return (filename, mime type, payload), wrapping headerless PCM in a WAV container."""
    if raw.startswith(b"RIFF") and b"WAVE" in raw[:16]:
        return "report.wav", "audio/wav", raw
    if raw.startswith(b"ID3") or (len(raw) > 2 and raw[0] == 0xFF and (raw[1] & 0xE0) == 0xE0):
        return "report.mp3", "audio/mpeg", raw
    if raw.startswith(b"OggS"):
        return "report.ogg", "audio/ogg", raw
    if raw.startswith(b"\x1a\x45\xdf\xa3"):
        return "report.webm", "audio/webm", raw
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(raw)
    return "report.wav", "audio/wav", buffer.getvalue()


def split_wav(payload: bytes, max_seconds: int = MAX_PART_SECONDS) -> list[bytes]:
    """Cut a WAV into consecutive parts the endpoint accepts. Unreadable WAVs are sent whole."""
    try:
        with wave.open(io.BytesIO(payload), "rb") as source:
            per_part = source.getframerate() * max_seconds
            if source.getnframes() <= per_part:
                return [payload]
            params = source.getparams()
            parts = []
            while frames := source.readframes(per_part):
                buffer = io.BytesIO()
                with wave.open(buffer, "wb") as part:
                    part.setparams(params)
                    part.writeframes(frames)
                parts.append(buffer.getvalue())
            return parts
    except (wave.Error, EOFError):
        return [payload]


class SaarasClient:
    name = PROVIDER

    def __init__(
        self,
        *,
        api_key: Optional[str],
        base_url: str,
        model: str = "saaras:v4",
        timeout_seconds: float = 30.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._api_key = api_key
        self._endpoint = f"{base_url.rstrip('/')}/speech-to-text"
        self.model = model
        self._timeout = timeout_seconds
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def transcribe(
        self, audio: bytes, *, language_hint: Optional[str] = None, sample_rate: int = 16000
    ) -> Transcription:
        if not self._api_key:
            raise ProviderNotConfigured(PROVIDER, "SARVAM_API_KEY")
        if not audio:
            raise ProviderError(PROVIDER, "no audio supplied")

        filename, mime, payload = sniff_audio(audio, sample_rate)
        parts = split_wav(payload) if mime == "audio/wav" else [payload]
        locale = LOCALES.get((language_hint or "").lower(), AUTO_LANGUAGE)
        texts: list[str] = []
        language: Optional[str] = None
        probability: Optional[float] = None
        watch = Stopwatch()
        with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
            for part in parts:
                body = self._send(client, filename, part, mime, locale)
                text = body.get("transcript")
                if not isinstance(text, str):
                    raise ProviderError(PROVIDER, "response contained no transcript")
                if text.strip():
                    texts.append(text.strip())
                if language is None and body.get("language_code"):
                    language = str(body["language_code"])
                    score = body.get("language_probability")
                    probability = float(score) if isinstance(score, (int, float)) else None
        return Transcription(
            text=" ".join(texts),
            language=language,
            confidence=None,
            provider=PROVIDER,
            model=self.model,
            duration_ms=watch.elapsed_ms,
            language_probability=probability,
        )

    def _send(
        self, client: httpx.Client, filename: str, payload: bytes, mime: str, locale: str
    ) -> dict[str, Any]:
        with translate_http_errors(PROVIDER):
            response = client.post(
                self._endpoint,
                headers={"api-subscription-key": self._api_key or ""},
                files={"file": (filename, payload, mime)},
                data={"model": self.model, "mode": "transcribe", "language_code": locale},
            )
            response.raise_for_status()
        try:
            body = response.json()
        except ValueError as exc:
            raise ProviderError(PROVIDER, "response was not JSON") from exc
        if not isinstance(body, dict):
            raise ProviderError(PROVIDER, "unexpected response shape")
        return body
