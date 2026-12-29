"""Sarvam Prism decisions adapter (POST /v2/systemone).

Prism answers yes/no questions with a probability. RAAHAT asks it for a second
opinion on each report. The answers are shown to operators beside the report
and never change an incident's facts, priority or status.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import httpx

from .base import ProviderError, ProviderNotConfigured, Stopwatch, translate_http_errors

PROVIDER = "sarvam_prism"

QUESTIONS = {
    "life_at_risk": "Does this emergency report describe someone whose life is in immediate danger?",
    "cannot_leave": "Does this emergency report say that people are unable to leave the place they are in?",
    "needs_medical": "Does this emergency report say that someone needs urgent medical care?",
}


@dataclass(frozen=True)
class SecondOpinion:
    # Question id -> probability that the answer is yes.
    probabilities: dict[str, float]
    provider: str
    model: str
    duration_ms: float


class PrismClient:
    name = PROVIDER
    model = "sarvam-prism"

    def __init__(
        self,
        *,
        api_key: Optional[str],
        base_url: str,
        timeout_seconds: float = 30.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._api_key = api_key
        self._endpoint = f"{base_url.rstrip('/')}/v2/systemone"
        self._timeout = timeout_seconds
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def assess(self, report: str) -> SecondOpinion:
        if not self._api_key:
            raise ProviderNotConfigured(PROVIDER, "SARVAM_API_KEY")
        watch = Stopwatch()
        with translate_http_errors(PROVIDER):
            with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
                response = client.post(
                    self._endpoint,
                    headers={"api-subscription-key": self._api_key},
                    json={
                        "model": self.model,
                        "state": report,
                        "questions": {
                            key: {"type": "noul", "instructions": text} for key, text in QUESTIONS.items()
                        },
                    },
                )
                response.raise_for_status()
        try:
            answers = response.json()["answers"]
            probabilities = {key: float(answers[key]["noul"]) for key in QUESTIONS}
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderError(PROVIDER, "unexpected response shape") from exc
        if not all(0.0 <= p <= 1.0 for p in probabilities.values()):
            raise ProviderError(PROVIDER, "probability outside 0 to 1")
        return SecondOpinion(probabilities, PROVIDER, self.model, watch.elapsed_ms)
