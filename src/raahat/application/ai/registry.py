"""Builds provider clients from settings. The one place adapters are constructed."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Optional

from raahat.config import Settings, get_settings
from raahat.infrastructure.providers.cap import CapFeedClient
from raahat.infrastructure.providers.geo import NominatimClient, OsrmClient
from raahat.infrastructure.providers.llm import JsonModelClient, SarvamChatClient
from raahat.infrastructure.providers.sarvam_prism import PrismClient
from raahat.infrastructure.providers.sarvam_speech import SaarasClient
from raahat.infrastructure.providers.sarvam_translate import SarvamTranslateClient
from raahat.infrastructure.providers.sarvam_voice import BulbulClient


@dataclass(frozen=True)
class Providers:
    speech: SaarasClient
    text_model: Optional[JsonModelClient]
    geocoder: NominatimClient
    routing: OsrmClient
    alerts: CapFeedClient
    voice: Optional[BulbulClient] = None
    translator: Optional[SarvamTranslateClient] = None
    second_opinion: Optional[PrismClient] = None


def build_providers(settings: Settings) -> Providers:
    sarvam: dict[str, Any] = {
        "api_key": settings.sarvam_api_key,
        "base_url": settings.sarvam_base_url,
        "timeout_seconds": settings.provider_timeout_seconds,
    }
    enrich = settings.llm_provider == "sarvam"
    return Providers(
        speech=SaarasClient(**sarvam, model=settings.saaras_model),
        text_model=SarvamChatClient(**sarvam, model=settings.sarvam_chat_model) if enrich else None,
        translator=SarvamTranslateClient(**sarvam) if enrich else None,
        second_opinion=PrismClient(**sarvam) if enrich else None,
        geocoder=NominatimClient(
            enabled=settings.geocoder_provider == "nominatim",
            base_url=settings.nominatim_base_url,
            user_agent=settings.http_user_agent,
            country_codes=settings.geocoder_country_codes,
        ),
        routing=OsrmClient(base_url=settings.osrm_base_url if settings.routing_provider == "osrm" else None),
        alerts=CapFeedClient(feed_url=settings.cap_alert_feed_url, user_agent=settings.http_user_agent),
        voice=BulbulClient(
            **sarvam,
            model=settings.bulbul_model,
            speaker=settings.bulbul_speaker,
            cache_dir=settings.audio_storage_dir / "prompts",
        ),
    )


@lru_cache(maxsize=1)
def get_providers() -> Providers:
    return build_providers(get_settings())
