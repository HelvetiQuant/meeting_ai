"""Celery tasks — full meeting processing pipeline."""
from __future__ import annotations

import asyncio
import os
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from mip.workers.celery_app import celery_app

log = structlog.get_logger(__name__)


def _run_async(coro):
    """Run an async coroutine from a sync Celery task."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


@celery_app.task(bind=True, name="mip.workers.tasks.process_meeting", max_retries=3)
def process_meeting(self, meeting_id: str) -> dict[str, Any]:
    """Full pipeline: transcribe → diarize → identify speakers → AI insights → tasks → emails."""
    try:
        return _run_async(_process_meeting_async(meeting_id))
    except Exception as exc:
        log.error("process_meeting.failed", meeting_id=meeting_id, error=str(exc))
        raise self.retry(exc=exc, countdown=30)


async def _process_meeting_async(meeting_id: str) -> dict[str, Any]:
    from sqlalchemy import select
    from mip.core.database import AsyncSessionLocal
    from mip.models.meeting import Meeting, TranscriptSegment, Task, Email, MeetingInsight
    from mip.engines.transcription.engine import transcribe_file, merge_diarization_with_transcript
    from mip.engines.speaker.diarization import diarize_audio
    from mip.engines.speaker.embedding import extract_embedding
    from mip.engines.speaker.registry import SpeakerRegistry
    from mip.engines.audio_utils import load_audio_pcm
    from mip.ai.orchestrator import ai_orchestrator
    from mip.engines.workflow.engine import workflow_engine, extract_decisions_from_workflow
    from mip.engines.knowledge.graph import build_meeting_knowledge_graph
    from mip.core.events import transcript_completed_event, speaker_identified_event
    from mip.core.event_bus import event_bus
    from mip.ws.manager import ws_manager

    mid = uuid.UUID(meeting_id)

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Meeting).where(Meeting.id == mid))
        meeting = result.scalar_one_or_none()
        if not meeting:
            log.error("process_meeting.not_found", meeting_id=meeting_id)
            return {"error": "not found"}

        meeting.status = "transcribing"
        await db.flush()

        audio_path = Path(meeting.audio_file_path)
        if not audio_path.exists():
            meeting.status = "error"
            await db.commit()
            return {"error": "audio file not found"}

        is_confidential = meeting.is_confidential
        _dek = None
        if is_confidential and meeting.wrapped_dek_master and meeting.enc_salt:
            try:
                from mip.core.confidential import dek_from_master
                _dek = dek_from_master(meeting.enc_salt, meeting.wrapped_dek_master)
            except Exception as exc:
                log.warning("process_meeting.dek_recover_failed", error=str(exc))

        def _maybe_encrypt(text: str) -> str:
            if _dek is not None:
                from mip.core.confidential import encrypt_text
                return encrypt_text(text, _dek)
            return text

        async def _safe_broadcast(payload: dict[str, Any]) -> None:
            if is_confidential:
                return
            await ws_manager.broadcast_to_meeting(meeting_id, payload)

        # ── Step 1: Load PCM for diarization ──────────────────────────────────
        try:
            audio_pcm, _pcm_duration = load_audio_pcm(audio_path)
        except Exception as exc:
            log.error("process_meeting.audio_load_failed", error=str(exc))
            meeting.status = "error"
            await db.commit()
            return {"error": "audio load failed"}

        # ── Step 2: Transcribe ───────────────────────────────────────────────
        transcript_result = await transcribe_file(
            audio_path, language=meeting.language or None
        )
        log.info(
            "process_meeting.transcribed",
            meeting_id=meeting_id,
            backend=transcript_result.backend_used,
            segments=len(transcript_result.segments),
        )

        # ── Step 3: Diarization (on decoded PCM) ──────────────────────────────
        meeting.status = "diarizing"
        await db.flush()

        diarization_segments = []
        try:
            diarization_segments = diarize_audio(audio_pcm)
            transcript_result = merge_diarization_with_transcript(
                transcript_result, diarization_segments
            )
        except Exception as exc:
            log.warning("process_meeting.diarization_failed", error=str(exc))

        # ── Step 4: Speaker identification ────────────────────────────────────
        meeting.status = "identifying_speakers"
        await db.flush()

        registry = SpeakerRegistry(meeting.organization_id)
        await registry.load_from_db(db)

        speaker_label_to_id: dict[str, uuid.UUID] = {}
        for dseg in diarization_segments:
            if dseg.speaker_label in speaker_label_to_id:
                continue
            if dseg.audio_bytes:
                embedding = extract_embedding(dseg.audio_bytes)
                resolution = await registry.identify(embedding, db)
                speaker_label_to_id[dseg.speaker_label] = resolution.speaker_id
                await event_bus.publish(
                    speaker_identified_event(
                        mid, resolution.speaker_id, resolution.confidence, dseg.start, dseg.end
                    )
                )
                await _safe_broadcast({
                    "type": "speaker_identified",
                    "speaker_id": str(resolution.speaker_id),
                    "label": dseg.speaker_label,
                    "confidence": resolution.confidence,
                })

        # ── Step 5: Persist transcript segments ───────────────────────────────
        meeting.status = "saving_transcript"
        await db.flush()

        for seg in transcript_result.segments:
            speaker_id = speaker_label_to_id.get(seg.speaker_label or "") if seg.speaker_label else None
            ts = TranscriptSegment(
                meeting_id=mid,
                speaker_id=speaker_id,
                text=_maybe_encrypt(seg.text),
                timestamp_start=seg.start,
                timestamp_end=seg.end,
                confidence=seg.confidence,
                language=seg.language,
            )
            db.add(ts)

            await _safe_broadcast({
                "type": "transcript_chunk",
                "text": seg.text,
                "start": seg.start,
                "end": seg.end,
                "speaker_id": str(speaker_id) if speaker_id else None,
            })

        await db.flush()
        await event_bus.publish(transcript_completed_event(mid, mid))

        # ── Step 6: AI — classify + workflow ──────────────────────────────────
        meeting.status = "analyzing"
        await db.flush()

        full_transcript = " ".join(s.text for s in transcript_result.segments)

        meeting_type = await ai_orchestrator.classify_meeting(full_transcript)
        meeting.type = meeting_type
        await db.flush()

        workflow_output = await workflow_engine.execute(
            mid, meeting_type, full_transcript, ai_orchestrator, db,
            organization_id=meeting.organization_id,
        )

        # ── Step 7: Extract entities + insights ───────────────────────────────
        entities = await ai_orchestrator.extract_entities(full_transcript)
        summary = await ai_orchestrator.summarize(full_transcript, meeting_type)

        insight = MeetingInsight(
            meeting_id=mid,
            insight_type="summary",
            data={
                "summary": _maybe_encrypt(summary),
                "entities": entities if _dek is None else {},
                "workflow": workflow_output if _dek is None else {},
                "encrypted": _dek is not None,
            },
            model_used=f"gpt-4o+{transcript_result.backend_used}",
            confidence=0.95,
        )
        db.add(insight)

        await _safe_broadcast({
            "type": "insights_generated",
            "summary": summary,
            "meeting_type": meeting_type,
        })

        # ── Step 7b: Long-term memory (skip confidential) ─────────────────────
        if not is_confidential:
            try:
                from mip.ai.memory import store_memory
                await store_memory(
                    db,
                    organization_id=meeting.organization_id,
                    content=summary,
                    memory_type="summary",
                    meeting_id=mid,
                    company=meeting.company,
                    department=meeting.department,
                    person_in_charge=meeting.person_in_charge,
                    importance=0.7,
                    metadata={"meeting_type": meeting_type},
                )
            except Exception as exc:
                log.warning("process_meeting.memory_store_failed", error=str(exc))

        # ── Step 8: Generate tasks ─────────────────────────────────────────────
        raw_tasks = await ai_orchestrator.generate_tasks(full_transcript)
        created_tasks: list[Task] = []
        for t in raw_tasks:
            task = Task(
                meeting_id=mid,
                organization_id=meeting.organization_id,
                description=_maybe_encrypt(t.get("description", "")) if _dek else t.get("description", ""),
                assignee_name=t.get("assignee_name"),
                priority=t.get("priority", "medium"),
                status="pending",
            )
            db.add(task)
            created_tasks.append(task)

        await db.flush()

        # ── Step 9: Generate follow-up email ──────────────────────────────────
        email_data = await ai_orchestrator.generate_email(
            email_type="follow_up",
            meeting_summary=summary,
            recipient_name="Team",
            sender_name="MIP Assistant",
        )
        if email_data:
            email = Email(
                meeting_id=mid,
                organization_id=meeting.organization_id,
                email_type="follow_up",
                subject=_maybe_encrypt(email_data.get("subject", "Meeting Follow-up")) if _dek else email_data.get("subject", "Meeting Follow-up"),
                body_html=_maybe_encrypt(email_data.get("body_html", "")) if _dek else email_data.get("body_html", ""),
                body_text=_maybe_encrypt(email_data.get("body_text", "")) if _dek else email_data.get("body_text", ""),
                status="draft",
            )
            db.add(email)

        # ── Step 10: Build knowledge graph ────────────────────────────────────
        speakers_for_graph = [
            {"id": str(sid), "name": None, "org_id": str(meeting.organization_id)}
            for sid in speaker_label_to_id.values()
        ]
        topics = entities.get("topics", []) if isinstance(entities, dict) else []
        decisions_list = extract_decisions_from_workflow(workflow_output, meeting_type)
        tasks_for_graph = [
            {"id": str(t.id), "description": t.description, "owner_id": None}
            for t in created_tasks
        ]

        try:
            await build_meeting_knowledge_graph(
                meeting_id=meeting_id,
                title=meeting.title or "Untitled",
                meeting_type=meeting_type,
                start_time=str(meeting.start_time or datetime.utcnow()),
                speakers=speakers_for_graph,
                topics=topics,
                decisions=decisions_list,
                tasks=tasks_for_graph,
            )
        except Exception as exc:
            log.warning("process_meeting.kg_failed", error=str(exc))

        # ── Step 11: Finalize ─────────────────────────────────────────────────
        meeting.status = "completed"
        meeting.duration_seconds = transcript_result.duration
        await db.commit()

        await _safe_broadcast({
            "type": "meeting_completed",
            "meeting_id": meeting_id,
            "duration": transcript_result.duration,
            "meeting_type": meeting_type,
        })

        log.info("process_meeting.completed", meeting_id=meeting_id, type=meeting_type)
        return {"status": "completed", "meeting_type": meeting_type}


@celery_app.task(name="mip.workers.tasks.send_email")
def send_email(email_id: str) -> dict[str, Any]:
    return _run_async(_send_email_async(email_id))


async def _send_email_async(email_id: str) -> dict[str, Any]:
    from sqlalchemy import select
    from mip.core.database import AsyncSessionLocal
    from mip.models.meeting import Email, Meeting
    from mip.models.user import User

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Email).where(Email.id == uuid.UUID(email_id)))
        email = result.scalar_one_or_none()
        if not email or email.status != "approved":
            return {"error": "email not found or not approved"}

        meeting_result = await db.execute(select(Meeting).where(Meeting.id == email.meeting_id))
        meeting = meeting_result.scalar_one_or_none()
        credentials_json = None
        if meeting:
            user_result = await db.execute(select(User).where(User.id == meeting.created_by))
            user = user_result.scalar_one_or_none()
            if user and user.metadata_:
                credentials_json = user.metadata_.get("gmail_credentials")

        from mip.integrations.gmail import send_gmail
        success = await send_gmail(
            to=email.to_addresses or [],
            subject=email.subject,
            body_html=email.body_html,
            credentials_json=credentials_json,
        )
        if success:
            email.status = "sent"
            email.sent_at = datetime.utcnow()
            await db.commit()
        return {"sent": success}


@celery_app.task(name="mip.workers.tasks.sync_crm")
def sync_crm(meeting_id: str) -> dict[str, Any]:
    return _run_async(_sync_crm_async(meeting_id))


async def _sync_crm_async(meeting_id: str) -> dict[str, Any]:
    log.info("crm_sync.placeholder", meeting_id=meeting_id)
    return {"status": "crm_sync_not_configured"}
