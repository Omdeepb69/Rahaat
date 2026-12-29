"""Sarvam 105B chat-completion client that returns a parsed JSON object.

The application layer depends only on ``complete_json``.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional, Protocol

import httpx

from .base import ProviderError, ProviderNotConfigured, Stopwatch, translate_http_errors


@dataclass(frozen=True)
class JsonCompletion:
    data: dict[str, Any]
    provider: str
    model: str
    duration_ms: float


class JsonModelClient(Protocol):
    name: str
    model: str

    @property
    def configured(self) -> bool: ...

    def complete_json(self, *, system: str, user: str, max_tokens: int = 1024) -> JsonCompletion: ...


def _parse_json_object(provider: str, text: str) -> dict[str, Any]:
    """Parse a model reply as one JSON object, tolerating a Markdown code fence."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ProviderError(provider, "model reply was not a JSON object")
    try:
        parsed = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ProviderError(provider, f"model reply was not valid JSON: {exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise ProviderError(provider, "model reply was not a JSON object")
    return parsed


class SarvamChatClient:
    """Sarvam 105B through POST /v2/chat/completions, in JSON mode.

    Reasoning is switched off: extraction is a short, constrained task, and
    reasoning tokens would count against ``max_tokens``.
    """

    name = "sarvam"

    def __init__(
        self,
        *,
        api_key: Optional[str],
        base_url: str,
        model: str = "sarvam-105b",
        timeout_seconds: float = 30.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._api_key = api_key
        self._endpoint = f"{base_url.rstrip('/')}/v2/chat/completions"
        self.model = model
        self._timeout = timeout_seconds
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def complete_json(self, *, system: str, user: str, max_tokens: int = 1024) -> JsonCompletion:
        if not self._api_key:
            raise ProviderNotConfigured(self.name, "SARVAM_API_KEY")
        watch = Stopwatch()
        with translate_http_errors(self.name):
            with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.post(
                    self._endpoint,
                    headers={"api-subscription-key": self._api_key},
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": user},
                        ],
                        "temperature": 0,
                        "max_tokens": max_tokens,
                        "reasoning_effort": "none",
                        "response_format": {"type": "json_object"},
                    },
                )
                response.raise_for_status()
        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(self.name, "unexpected response shape") from exc
        return JsonCompletion(
            data=_parse_json_object(self.name, str(content or "")),
            provider=self.name,
            model=self.model,
            duration_ms=watch.elapsed_ms,
        )
