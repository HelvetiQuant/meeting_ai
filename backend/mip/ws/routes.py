"""WebSocket route handlers."""
from __future__ import annotations

import base64
import json
import os
import tempfile
import uuid
from pathlib import Path

import structlog
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from mip.core.database import get_db
from mip.core.security import decode_token
from mip.core.access import org_id_from_claims
from mip.models.meeting import Meeting
from mip.ws.manager import ws_manager
from mip.ai.live_advisor import live_advisor, format_advice_for_ws

log = structlog.get_logger(__name__)

router = APIRouter()


async def _maybe_advise(meeting_id: str, text: str, is_confidential: bool = False) -> None:
    """Feed transcript to the live advisor and broadcast advice when ready."""
    if is_confidential:
        return
    advice = await live_advisor.add_transcript(meeting_id, text)
    if advice:
        for item in format_advice_for_ws(advice):
            await ws_manager.broadcast_to_meeting(meeting_id, item)


@router.websocket("/ws/meetings/{meeting_id}/live")
async def meeting_live(
    meeting_id: str,
    ws: WebSocket,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Real-time meeting channel — transcript chunks, speaker updates, AI insights."""
    try:
        claims = decode_token(token)
    except Exception:
        await ws.close(code=4001, reason="Unauthorized")
        return

    try:
        result = await db.execute(
            select(Meeting)
            .options(selectinload(Meeting.participants))
            .where(Meeting.id == uuid.UUID(meeting_id))
        )
        meeting = result.scalar_one_or_none()
    except Exception:
        await ws.close(code=4400, reason="Invalid meeting id")
        return

    if not meeting:
        await ws.close(code=4404, reason="Meeting not found")
        return

    if meeting.organization_id != org_id_from_claims(claims):
        await ws.close(code=4404, reason="Meeting not found")
        return

    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        await ws.close(code=4403, reason="All participants must approve transcription before starting live")
        return

    is_confidential = meeting.is_confidential

    await ws_manager.connect(meeting_id, ws)
    live_advisor.reset(meeting_id)
    await ws_manager.send_personal(ws, {
        "type": "connected",
        "meeting_id": meeting_id,
        "user_id": claims.get("sub"),
    })

    try:
        while True:
            event = await ws.receive()
            if event.get("type") == "websocket.disconnect":
                break

            if event.get("bytes") is not None:
                await _process_live_audio_bytes(meeting_id, event["bytes"], ws, is_confidential)
                continue

            raw = event.get("text")
            if raw is None:
                continue
            try:
                msg = json.loads(raw)
                await _handle_client_message(meeting_id, msg, ws, claims, is_confidential)
            except json.JSONDecodeError:
                await ws_manager.send_personal(ws, {"type": "error", "detail": "invalid json"})
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect(meeting_id, ws)
        if ws_manager.active_count(meeting_id) == 0:
            live_advisor.reset(meeting_id)
        log.info("ws.meeting_disconnected", meeting_id=meeting_id)


async def _handle_client_message(
    meeting_id: str,
    msg: dict,
    ws: WebSocket,
    claims: dict,
    is_confidential: bool = False,
) -> None:
    msg_type = msg.get("type")

    if msg_type == "ping":
        await ws_manager.send_personal(ws, {"type": "pong"})

    elif msg_type == "transcript":
        text = msg.get("text", "")
        speaker = msg.get("speaker", "Speaker")
        if text:
            await ws_manager.broadcast_to_meeting(meeting_id, {
                "type": "transcript",
                "text": text,
                "speaker": speaker,
            })
            await _maybe_advise(meeting_id, f"{speaker}: {text}", is_confidential)

    elif msg_type == "request_advice":
        if not is_confidential:
            advice = await live_advisor.force(meeting_id)
            if advice:
                for item in format_advice_for_ws(advice):
                    await ws_manager.broadcast_to_meeting(meeting_id, item)

    elif msg_type == "audio_chunk":
        chunk_b64 = msg.get("data", "")
        if chunk_b64:
            await _process_live_audio_chunk(meeting_id, chunk_b64, ws, is_confidential)

    elif msg_type == "voice_command":
        command = msg.get("command", "")
        log.info("ws.voice_command", meeting_id=meeting_id, command=command)
        await ws_manager.send_personal(ws, {
            "type": "voice_command_ack",
            "command": command,
            "status": "received",
        })

    else:
        log.warning("ws.unknown_message_type", msg_type=msg_type)


async def _process_live_audio_chunk(
    meeting_id: str, chunk_b64: str, ws: WebSocket, is_confidential: bool = False
) -> None:
    tmp_path: str | None = None
    try:
        audio_bytes = base64.b64decode(chunk_b64)
        from mip.engines.speaker.vad import VADProcessor
        vad = VADProcessor()
        segments = vad.process(audio_bytes)
        if segments:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp_path = f.name
                _write_wav(tmp_path, segments[0].audio_bytes)
            from mip.engines.transcription.engine import transcribe_file
            result = await transcribe_file(Path(tmp_path), backend="local_whisper")
            for seg in result.segments:
                await ws_manager.broadcast_to_meeting(meeting_id, {
                    "type": "transcript",
                    "text": seg.text,
                    "speaker": "Speaker",
                    "start": seg.start,
                    "end": seg.end,
                    "is_final": False,
                })
                await _maybe_advise(meeting_id, seg.text, is_confidential)
    except Exception as exc:
        log.warning("ws.live_chunk_error", error=str(exc))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


async def _process_live_audio_bytes(
    meeting_id: str, audio_bytes: bytes, ws: WebSocket, is_confidential: bool = False
) -> None:
    """Transcribe a binary audio frame (e.g. webm/opus from the desktop app)."""
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as f:
            f.write(audio_bytes)
            tmp_path = f.name
        from mip.engines.transcription.engine import transcribe_file
        result = await transcribe_file(Path(tmp_path), backend="local_whisper")
        for seg in result.segments:
            await ws_manager.broadcast_to_meeting(meeting_id, {
                "type": "transcript",
                "text": seg.text,
                "speaker": "Speaker",
                "start": seg.start,
                "end": seg.end,
                "is_final": False,
            })
            await _maybe_advise(meeting_id, seg.text, is_confidential)
    except Exception as exc:
        log.warning("ws.live_bytes_error", error=str(exc))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


def _write_wav(path: str, pcm_bytes: bytes, sample_rate: int = 16000) -> None:
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
