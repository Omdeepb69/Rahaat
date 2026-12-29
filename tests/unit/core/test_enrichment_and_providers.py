from __future__ import annotations

import base64
import io
import json
import wave

import httpx
import pytest

from raahat.application.ai import enrichment
from raahat.infrastructure.providers.base import ProviderError, ProviderNotConfigured
from raahat.infrastructure.providers.geo import NominatimClient, OsrmClient
from raahat.infrastructure.providers.llm import JsonCompletion, SarvamChatClient
from raahat.infrastructure.providers.sarvam_speech import SaarasClient
from raahat.infrastructure.providers.sarvam_translate import SarvamTranslateClient, split_text
from raahat.infrastructure.providers.sarvam_voice import BulbulClient

SARVAM = "https://sarvam.test"


class FakeModel:
    name = "fake"
    model = "fake-1"
    configured = True

    def __init__(self, data):
        self.data = data

    def complete_json(self, *, system, user, max_tokens=1024):
        return JsonCompletion(self.data, "fake", "fake-1", 12.0)


def test_model_findings_without_supporting_quotes_are_rejected():
    model = FakeModel({
        "people_count": 6, "trapped": True, "water_depth_cm": 150, "needs": ["rescue_boat"],
        "location_phrases": ["near the old bridge", "Ernakulam district"],
        "summary": "Six people trapped near a bridge.",
        "quotes": {"people_count": "6 people", "trapped": "we cannot get out",
                   "water_depth_cm": "five feet", "needs": "send a boat"},
    })
    text = "We are 6 people near the old bridge, send a boat"
    result = enrichment.extract_with_model(model, text=text)
    accepted = {(f.attribute, f.value) for f in result.findings}
    assert ("people_count", 6) in accepted
    assert ("relief_need", "rescue_boat") in accepted
    assert ("trapped_status", True) not in accepted
    assert all(not a.startswith("water_depth") for a, _ in accepted)
    assert result.location_phrases == ["near the old bridge"]
    assert len(result.rejected) == 3


def test_out_of_schema_values_are_dropped():
    model = FakeModel({"category": "alien_invasion", "people_count": "many", "hazards": ["sharks"],
                       "quotes": {"hazards": "sharks"}})
    result = enrichment.extract_with_model(model, text="sharks")
    assert result.category is None and result.findings == []


def test_translation_requires_text():
    with pytest.raises(ProviderError):
        enrichment.translate_to_english(FakeModel({"translation": ""}), text="x", source_language="ml")


def _transport(handler):
    return httpx.MockTransport(handler)


def test_unconfigured_providers_raise_instead_of_returning_data():
    with pytest.raises(ProviderNotConfigured):
        SaarasClient(api_key=None, base_url=SARVAM).transcribe(b"x")
    with pytest.raises(ProviderNotConfigured):
        SarvamChatClient(api_key=None, base_url=SARVAM).complete_json(system="", user="")
    with pytest.raises(ProviderNotConfigured):
        SarvamTranslateClient(api_key=None, base_url=SARVAM).to_english("x", source_language="ml")
    with pytest.raises(ProviderNotConfigured):
        NominatimClient(enabled=False, base_url="https://x", user_agent="t").search("Kochi")
    with pytest.raises(ProviderNotConfigured):
        OsrmClient(base_url=None).route(origin=(10, 76), destination=(10.1, 76.1))


def _wav(seconds: float) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(b"\x01\x00" * int(16000 * seconds))
    return buffer.getvalue()


def test_saaras_request_and_response():
    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert request.url.path == "/speech-to-text"
        assert request.headers["api-subscription-key"] == "key"
        assert b"saaras:v4" in body and b"ml-IN" in body and b'name="file"' in body
        return httpx.Response(200, json={"transcript": " വെള്ളം കയറി ", "language_code": "ml-IN",
                                         "language_probability": 0.97})

    client = SaarasClient(api_key="key", base_url=SARVAM, transport=_transport(handler))
    result = client.transcribe(_wav(1), language_hint="ml")
    assert result.text == "വെള്ളം കയറി"
    assert result.language == "ml-IN"
    # Language probability is not confidence in the words.
    assert result.confidence is None and result.language_probability == 0.97


def test_saaras_splits_recordings_longer_than_the_endpoint_accepts():
    lengths: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert b"unknown" in body  # no hint: automatic language detection
        lengths.append(len(body))
        return httpx.Response(200, json={"transcript": f"part{len(lengths)}", "language_code": "hi-IN"})

    client = SaarasClient(api_key="key", base_url=SARVAM, transport=_transport(handler))
    assert client.transcribe(_wav(60)).text == "part1 part2 part3"
    assert max(lengths) < 16000 * 2 * 30


def test_provider_http_errors_become_provider_errors():
    client = SaarasClient(
        api_key="key", base_url=SARVAM, transport=_transport(lambda r: httpx.Response(503, text="overloaded")),
    )
    with pytest.raises(ProviderError) as info:
        client.transcribe(b"\x00" * 10)
    assert info.value.retryable


def test_bulbul_decodes_audio_and_caches_it(tmp_path):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"audios": [base64.b64encode(_wav(0.1)).decode()]})

    client = BulbulClient(api_key="key", base_url=SARVAM, model="bulbul:v3", speaker="priya",
                          cache_dir=tmp_path, transport=_transport(handler))
    assert client.synthesize("नमस्ते", language="hi") == client.synthesize("नमस्ते", language="hi")
    assert len(calls) == 1
    assert calls[0]["language_code"] == "hi-IN" and calls[0]["speaker"] == "priya"
    with pytest.raises(ProviderError):
        client.synthesize("x", language="fr")


def test_sarvam_chat_asks_for_json_without_reasoning():
    def handler(request: httpx.Request) -> httpx.Response:
        sent = json.loads(request.content)
        assert request.url.path == "/v2/chat/completions"
        assert request.headers["api-subscription-key"] == "secret-key"
        assert sent["model"] == "sarvam-105b" and sent["reasoning_effort"] == "none"
        assert sent["response_format"] == {"type": "json_object"}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps({"ok": True})}}]})

    client = SarvamChatClient(api_key="secret-key", base_url=SARVAM, transport=_transport(handler))
    assert client.complete_json(system="s", user="u").data == {"ok": True}


def test_translation_model_depends_on_whether_the_language_is_known():
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"translated_text": "Water is rising.", "source_language_code": "kok-IN"})

    client = SarvamTranslateClient(api_key="key", base_url=SARVAM, transport=_transport(handler))
    known = client.to_english("उदक वाडटा", source_language="kok")
    assert known.text == "Water is rising." and known.model == "sarvam-translate:v1"
    client.to_english("pani badh raha hai", source_language="und")
    assert [(s["model"], s["source_language_code"]) for s in sent] == [
        ("sarvam-translate:v1", "kok-IN"), ("mayura:v1", "auto")]


def test_long_text_is_split_within_the_limit_without_losing_words():
    text = "One two three. " * 30 + "word " * 100
    pieces = split_text(text, 100)
    assert all(0 < len(p) <= 100 for p in pieces)
    assert " ".join(pieces).split() == text.split()


def test_nominatim_candidates_and_osrm_route():
    def geocode(request: httpx.Request) -> httpx.Response:
        assert request.headers["User-Agent"]
        return httpx.Response(200, json=[{"lat": "10.0", "lon": "76.3", "display_name": "Kakkanad",
                                          "importance": 0.4, "osm_type": "node", "osm_id": 1,
                                          "boundingbox": ["9.99", "10.01", "76.29", "76.31"]}])

    nominatim = NominatimClient(enabled=True, base_url="https://n.test", user_agent="t", transport=_transport(geocode))
    candidate = nominatim.search("Kakkanad").candidates[0]
    assert candidate.osm_ref == "node/1" and candidate.bounding_radius_m > 0

    def route(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"code": "Ok", "routes": [{"distance": 1500.0, "duration": 240.0,
                              "geometry": {"coordinates": [[76.3, 10.0], [76.31, 10.01]]}}]})

    osrm = OsrmClient(base_url="https://o.test", transport=_transport(route))
    estimate = osrm.route(origin=(10.0, 76.3), destination=(10.01, 76.31))
    assert estimate.distance_m == 1500.0 and estimate.geometry[0] == (10.0, 76.3)
