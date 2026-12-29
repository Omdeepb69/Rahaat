"""Background worker: channel reports, unavailable speech provider, crash recovery."""
from __future__ import annotations

import dataclasses
import io
import json
import wave

import httpx
from sqlalchemy import text

from raahat.config import get_settings
from raahat.infrastructure.providers.llm import SarvamChatClient
from raahat.infrastructure.providers.sarvam_prism import PrismClient
from raahat.infrastructure.providers.sarvam_speech import SaarasClient
from raahat.infrastructure.providers.sarvam_translate import SarvamTranslateClient
from raahat.workers.main import Worker


def _worker(db) -> Worker:
    return Worker(get_settings(), db)


def test_worker_analyses_channel_reports(app, admin, operation, db):
    accepted = app.post("/api/v1/reports/channels/sms", headers=admin, json={
        "disaster_id": operation, "sender": "+919811111111", "message": "5 people trapped, water rising",
        "message_id": "sms-1",
    })
    assert accepted.status_code == 202, accepted.text
    worker = _worker(db)
    assert worker.run_once() == 1
    report = app.get(f"/api/v1/reports/{accepted.json()['report_id']}", headers=admin).json()
    assert report["processing_status"] == "processed"
    assert report["incident_reference"] == "INC-000001"
    with db() as session:
        beat = session.execute(text("SELECT details FROM worker_heartbeats")).scalar_one()
    assert beat["processed_total"] == 1
    status = app.get("/api/v1/system/status", headers=admin).json()
    assert next(c for c in status["components"] if c["key"] == "worker")["status"] == "operational"


def test_audio_without_speech_provider_is_flagged_not_invented(app, admin, operation, db, tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIO_STORAGE_DIR", str(tmp_path))
    get_settings.cache_clear()
    from raahat.application.intake import service as intake
    from raahat.domain.reports.report import ReportSubmission
    from raahat.domain.shared.enums import SourceType

    stored = intake.save_audio(tmp_path, data=b"RIFF....WAVEfmt fake audio", filename="call.wav")
    with db() as session:
        report, _ = intake.store_channel_report(session, ReportSubmission(
            disaster_id=operation, source_type=SourceType.WEB, raw_payload={"audio": stored},
            idempotency_key="voice-fixture-1",
        ))
    _worker(db).run_once()
    detail = app.get(f"/api/v1/reports/{report.id}", headers=admin).json()
    assert detail["original_text"] is None
    assert "not configured" in detail["processing_error"]
    assert detail["has_audio"] is True
    runs = {(r["stage"], r["status"]) for r in detail["processing_runs"]}
    assert ("transcription", "not_configured") in runs
    get_settings.cache_clear()


def test_interrupted_reports_return_to_the_queue(app, admin, operation, db):
    app.post("/api/v1/reports/channels/sms", headers=admin, json={
        "disaster_id": operation, "sender": "+919822222222", "message": "Help", "message_id": "sms-2"})
    with db() as session:
        session.execute(text("UPDATE reports SET processing_status = 'claimed'"))
        session.commit()
    worker = _worker(db)
    assert worker.recover() == 1
    assert worker.run_once() == 1


def test_voice_note_goes_through_saaras_translate_and_105b(app, admin, operation, db, tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIO_STORAGE_DIR", str(tmp_path))
    get_settings.cache_clear()
    from raahat.application.intake import service as intake
    from raahat.domain.reports.report import ReportSubmission
    from raahat.domain.shared.enums import SourceType

    said, english = "വീട്ടിൽ വെള്ളം കയറി, ഞങ്ങൾ 5 പേരുണ്ട്", "Water has entered the house, there are 5 of us"

    def prism_reply(questions: dict) -> httpx.Response:
        return httpx.Response(200, json={"answers": {q: {"type": "noul", "noul": 0.93} for q in questions}})

    def sarvam(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speech-to-text":
            return httpx.Response(200, json={"transcript": said, "language_code": "ml-IN"})
        if request.url.path == "/translate":
            assert json.loads(request.content)["source_language_code"] == "ml-IN"
            return httpx.Response(200, json={"translated_text": english, "source_language_code": "ml-IN"})
        if request.url.path == "/v2/systemone":
            asked = json.loads(request.content)
            assert asked["model"] == "sarvam-prism" and english in asked["state"]
            assert {q["type"] for q in asked["questions"].values()} == {"noul"}
            return prism_reply(asked["questions"])
        reply = {"category": "flood", "people_count": 5, "trapped": True,
                 "quotes": {"people_count": "there are 5 of us", "trapped": "we are stuck"}}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    audio = io.BytesIO()
    with wave.open(audio, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(b"\x01\x00" * 16000)
    stored = intake.save_audio(tmp_path, data=audio.getvalue(), filename="note.wav")
    with db() as session:
        report, _ = intake.store_channel_report(session, ReportSubmission(
            disaster_id=operation, source_type=SourceType.WEB, raw_payload={"audio": stored},
            idempotency_key="voice-fixture-sarvam",
        ))
    worker = _worker(db)
    client = {"api_key": "key", "base_url": "https://sarvam.test", "transport": httpx.MockTransport(sarvam)}
    worker._pipeline._providers = dataclasses.replace(
        worker._pipeline._providers, speech=SaarasClient(**client),
        translator=SarvamTranslateClient(**client), text_model=SarvamChatClient(**client),
        second_opinion=PrismClient(**client),
    )
    worker.run_once()
    detail = app.get(f"/api/v1/reports/{report.id}", headers=admin).json()
    assert detail["processing_status"] == "processed", detail["processing_error"]
    assert detail["original_text"] == said and detail["translated_text"] == english
    runs = {(r["stage"], r["provider"], r["status"]) for r in detail["processing_runs"]}
    assert {("transcription", "sarvam_saaras", "succeeded"), ("translation", "sarvam_translate", "succeeded"),
            ("extraction", "sarvam", "succeeded"), ("second_opinion", "sarvam_prism", "succeeded")} <= runs
    opinion = next(r for r in detail["processing_runs"] if r["stage"] == "second_opinion")
    assert opinion["details"]["probabilities"]["life_at_risk"] == 0.93
    get_settings.cache_clear()


def test_second_opinion_failure_does_not_stop_the_report(app, admin, operation, db):
    app.post("/api/v1/reports/channels/sms", headers=admin, json={
        "disaster_id": operation, "sender": "+919833333333", "message": "Water rising, 3 people here",
        "message_id": "sms-prism"})

    def sarvam(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v2/systemone":
            return httpx.Response(503, json={"error": {"message": "busy", "code": "model_overloaded"}})
        reply = {"people_count": 3, "quotes": {"people_count": "3 people here"}}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    worker = _worker(db)
    client = {"api_key": "key", "base_url": "https://sarvam.test", "transport": httpx.MockTransport(sarvam)}
    worker._pipeline._providers = dataclasses.replace(
        worker._pipeline._providers, text_model=SarvamChatClient(**client), second_opinion=PrismClient(**client))
    assert worker.run_once() == 1
    with db() as session:
        runs = dict(session.execute(text(
            "SELECT stage, status FROM processing_runs WHERE provider LIKE 'sarvam%'")).all())
        state = session.execute(text("SELECT processing_status FROM reports")).scalar_one()
    assert runs == {"second_opinion": "failed", "extraction": "succeeded"} and state == "processed"
