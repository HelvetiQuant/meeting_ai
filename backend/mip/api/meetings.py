"""Meeting CRUD + audio upload + processing trigger endpoints."""
import uuid
from pathlib import Path
from typing import Optional

import aiofiles
import structlog
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, status, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from mip.core.database import get_db
from mip.core.security import get_current_user, require_role
from mip.core.access import org_id_from_claims, assert_meeting_access
from mip.core.events import meeting_created_event, audio_chunk_received_event
from mip.core.event_bus import event_bus
from mip.core.config import settings
from mip.core.redaction import redact_in_data, redact_participant_details
from mip.models.meeting import Meeting, Participant, TranscriptSegment, Task, Email, MeetingInsight
from mip.schemas.meeting import (
    MeetingCreate, MeetingRead, MeetingUpdate,
    TranscriptSegmentRead, TaskRead, InsightRead, EmailRead,
    UnlockRequest, UnlockResponse,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/meetings", tags=["meetings"])


@router.post("", response_model=MeetingRead, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    body: MeetingCreate,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    org_id = org_id_from_claims(claims)
    meeting = Meeting(
        organization_id=org_id,
        created_by=uuid.UUID(claims["sub"]),
        title=body.title,
        type=body.type,
        language=body.language,
        company=body.company,
        department=body.department,
        person_in_charge=body.person_in_charge,
        source=body.source,
        is_confidential=body.is_confidential,
        start_time=body.start_time,
        expected_participant_count=body.expected_participant_count,
        metadata_=body.metadata,
        status="created",
    )

    # Confidential meeting: set up envelope-encryption keys from the passphrase
    if body.is_confidential:
        from mip.core.confidential import normalize_passphrase, create_confidential_keys, PassphraseError
        if not body.passphrase:
            raise HTTPException(status_code=400, detail="A 5-word passphrase is required for confidential meetings")
        try:
            normalized = normalize_passphrase(body.passphrase)
        except PassphraseError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        keys = create_confidential_keys(normalized)
        meeting.passphrase_hash = keys["passphrase_hash"]
        meeting.enc_salt = keys["enc_salt"]
        meeting.wrapped_dek_user = keys["wrapped_dek_user"]
        meeting.wrapped_dek_master = keys["wrapped_dek_master"]

    db.add(meeting)
    await db.flush()

    for p in body.participants:
        participant = Participant(
            meeting_id=meeting.id,
            first_name=p.first_name,
            last_name=p.last_name,
            email=p.email,
            company=p.company,
            role=p.role,
            transcription_approved=p.transcription_approved,
        )
        db.add(participant)

    await db.flush()
    await db.refresh(meeting, attribute_names=["participants"])
    await event_bus.publish(meeting_created_event(meeting.id, org_id, body.type))
    return meeting


@router.get("", response_model=list[MeetingRead])
async def list_meetings(
    skip: int = 0,
    limit: int = 20,
    company: Optional[str] = None,
    department: Optional[str] = None,
    person_in_charge: Optional[str] = None,
    source: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    org_id = org_id_from_claims(claims)
    q = select(Meeting).options(selectinload(Meeting.participants)).order_by(Meeting.created_at.desc())
    q = q.where(Meeting.organization_id == org_id)
    if company:
        q = q.where(Meeting.company == company)
    if department:
        q = q.where(Meeting.department == department)
    if person_in_charge:
        q = q.where(Meeting.person_in_charge == person_in_charge)
    if source:
        q = q.where(Meeting.source == source)
    q = q.offset(skip).limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/{meeting_id}", response_model=MeetingRead)
async def get_meeting(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    return meeting


@router.patch("/{meeting_id}", response_model=MeetingRead)
async def update_meeting(
    meeting_id: uuid.UUID,
    body: MeetingUpdate,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(meeting, field if field != "metadata" else "metadata_", value)
    await db.flush()
    return meeting


@router.post("/{meeting_id}/upload", status_code=status.HTTP_202_ACCEPTED)
async def upload_audio(
    meeting_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)

    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        raise HTTPException(
            status_code=403,
            detail="All participants must approve transcription before uploading audio"
        )

    upload_path = Path(settings.UPLOAD_DIR) / str(meeting_id)
    upload_path.mkdir(parents=True, exist_ok=True)
    dest = upload_path / file.filename

    async with aiofiles.open(dest, "wb") as f:
        content = await file.read()
        await f.write(content)

    meeting.audio_file_path = str(dest)
    meeting.status = "processing"
    await db.flush()

    await event_bus.publish(
        audio_chunk_received_event(meeting_id, 0, str(dest), 0)
    )

    background_tasks.add_task(_trigger_processing, str(meeting_id))
    return {"message": "Audio uploaded, processing started", "meeting_id": str(meeting_id)}


@router.get("/{meeting_id}/transcript", response_model=list[TranscriptSegmentRead])
async def get_transcript(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    result = await db.execute(
        select(TranscriptSegment)
        .where(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.timestamp_start)
    )
    segments = result.scalars().all()
    if meeting.is_confidential:
        # Detach from session so redaction is never persisted to the DB
        from mip.core.confidential import is_encrypted
        for s in segments:
            db.expunge(s)
            if is_encrypted(s.text):
                s.text = "🔒 Confidential — unlock with passphrase to view"

    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        for s in segments:
            db.expunge(s)
            s.text = redact_participant_details(s.text, unapproved)
        return segments

    return segments


@router.get("/{meeting_id}/tasks", response_model=list[TaskRead])
async def get_tasks(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    result = await db.execute(
        select(Task).where(Task.meeting_id == meeting_id).order_by(Task.created_at)
    )
    tasks = result.scalars().all()
    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        for task in tasks:
            db.expunge(task)
            task.description = redact_participant_details(task.description, unapproved)
            if task.assignee_name:
                task.assignee_name = redact_participant_details(task.assignee_name, unapproved)
    return tasks


@router.get("/{meeting_id}/insights", response_model=list[InsightRead])
async def get_insights(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    result = await db.execute(
        select(MeetingInsight).where(MeetingInsight.meeting_id == meeting_id)
    )
    insights = result.scalars().all()
    if meeting.is_confidential:
        from mip.core.confidential import is_encrypted
        for ins in insights:
            db.expunge(ins)
            # If the insight data contains encrypted strings, redact the whole payload
            data_str = str(ins.data)
            if is_encrypted(data_str) or ins.data.get("encrypted"):
                ins.data = {"message": "🔒 Confidential — unlock with passphrase to view"}

    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        for ins in insights:
            db.expunge(ins)
            ins.data = redact_in_data(ins.data, unapproved)
        return insights

    return insights


@router.post("/{meeting_id}/unlock", response_model=UnlockResponse)
async def unlock_meeting(
    meeting_id: uuid.UUID,
    body: UnlockRequest,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    """Decrypt a confidential meeting's transcript and insights using the passphrase."""
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    if not meeting.is_confidential:
        raise HTTPException(status_code=400, detail="Meeting is not confidential")

    from mip.core.confidential import (
        normalize_passphrase, verify_passphrase, dek_from_passphrase,
        decrypt_text, is_encrypted, PassphraseError,
    )

    try:
        normalized = normalize_passphrase(body.passphrase)
    except PassphraseError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not verify_passphrase(normalized, meeting.passphrase_hash):
        raise HTTPException(status_code=403, detail="Incorrect passphrase")

    dek = dek_from_passphrase(normalized, meeting.enc_salt, meeting.wrapped_dek_user)

    # Decrypt transcript segments
    seg_result = await db.execute(
        select(TranscriptSegment)
        .where(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.timestamp_start)
    )
    segments = seg_result.scalars().all()
    for s in segments:
        db.expunge(s)
        if is_encrypted(s.text):
            s.text = decrypt_text(s.text, dek)

    # Decrypt insights
    ins_result = await db.execute(
        select(MeetingInsight).where(MeetingInsight.meeting_id == meeting_id)
    )
    insights = ins_result.scalars().all()
    for ins in insights:
        db.expunge(ins)
        if ins.data.get("encrypted"):
            decrypted_data = {}
            for key, value in ins.data.items():
                if key == "encrypted":
                    continue
                if isinstance(value, str) and is_encrypted(value):
                    decrypted_data[key] = decrypt_text(value, dek)
                else:
                    decrypted_data[key] = value
            ins.data = decrypted_data

    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        for s in segments:
            s.text = redact_participant_details(s.text, unapproved)
        for ins in insights:
            ins.data = redact_in_data(ins.data, unapproved)

    return UnlockResponse(transcript=segments, insights=insights)


@router.get("/{meeting_id}/emails", response_model=list[EmailRead])
async def get_emails(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    result = await db.execute(
        select(Email).where(Email.meeting_id == meeting_id).order_by(Email.created_at)
    )
    emails = result.scalars().all()
    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        for email in emails:
            db.expunge(email)
            email.subject = redact_participant_details(email.subject, unapproved)
            email.body_html = redact_participant_details(email.body_html, unapproved)
            email.body_text = redact_participant_details(email.body_text, unapproved)
            email.to_addresses = [redact_participant_details(a, unapproved) for a in email.to_addresses]
            email.cc_addresses = [redact_participant_details(a, unapproved) for a in email.cc_addresses]
    return emails


@router.post("/{meeting_id}/emails/{email_id}/approve", status_code=200)
async def approve_email(
    meeting_id: uuid.UUID,
    email_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    result = await db.execute(select(Email).where(Email.id == email_id, Email.meeting_id == meeting_id))
    email = result.scalar_one_or_none()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    email.status = "approved"
    await db.flush()
    background_tasks.add_task(_trigger_send_email, str(email.id))
    return {"status": "approved"}


def _trigger_send_email(email_id: str) -> None:
    from mip.workers.tasks import send_email
    send_email.delay(email_id)


@router.get("/{meeting_id}/report")
async def get_meeting_report(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    """Generate an official meeting report (markdown) with participant details redacted."""
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    unapproved = [p for p in meeting.participants if not p.transcription_approved]

    seg_result = await db.execute(
        select(TranscriptSegment)
        .where(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.timestamp_start)
    )
    segments = seg_result.scalars().all()

    task_result = await db.execute(
        select(Task).where(Task.meeting_id == meeting_id).order_by(Task.created_at)
    )
    tasks = task_result.scalars().all()

    ins_result = await db.execute(
        select(MeetingInsight).where(MeetingInsight.meeting_id == meeting_id)
    )
    insights = ins_result.scalars().all()

    if meeting.is_confidential:
        from mip.core.confidential import is_encrypted
        for s in segments:
            db.expunge(s)
            if is_encrypted(s.text):
                s.text = "🔒 Confidential — unlock with passphrase to view"
        for ins in insights:
            db.expunge(ins)
            data_str = str(ins.data)
            if is_encrypted(data_str) or ins.data.get("encrypted"):
                ins.data = {"message": "🔒 Confidential — unlock with passphrase to view"}

    lines = [
        f"# {meeting.title or 'Meeting Report'}",
        f"**Type:** {meeting.type}",
        f"**Date:** {meeting.created_at}",
        f"**Participants:** {len(meeting.participants)} total, {sum(1 for p in meeting.participants if p.transcription_approved)} approved",
        "",
        "## Summary",
    ]
    summary = next((i for i in insights if i.insight_type == "summary"), None)
    lines.append(str(redact_in_data(summary.data, unapproved)) if summary else "No summary available.")

    lines.extend(["", "## Transcript"])
    for s in segments:
        lines.append(f"- **{s.timestamp_start:.1f}s** {redact_participant_details(s.text, unapproved)}")

    lines.extend(["", "## Tasks"])
    if tasks:
        for t in tasks:
            desc = redact_participant_details(t.description, unapproved)
            assignee = redact_participant_details(t.assignee_name or "", unapproved) or "—"
            lines.append(f"- {desc} (Assignee: {assignee}, Status: {t.status})")
    else:
        lines.append("No tasks extracted.")

    lines.extend(["", "## Insights"])
    if insights:
        for i in insights:
            lines.append(f"- **{i.insight_type}**: {redact_in_data(i.data, unapproved)}")
    else:
        lines.append("No insights available.")

    return {"report": "\n\n".join(lines)}


@router.get("/{meeting_id}/verbale")
async def export_verbale(
    meeting_id: uuid.UUID,
    format: str = Query("txt", pattern="^(txt|pdf)$"),
    include_summary: bool = Query(True),
    passphrase: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    """Export full meeting minutes (verbale) as TXT or PDF, with optional summary section."""
    from mip.core.verbale import build_verbale_text, build_verbale_pdf
    from mip.core.confidential import (
        normalize_passphrase, verify_passphrase, dek_from_passphrase,
        decrypt_text, is_encrypted, PassphraseError,
    )

    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    unapproved = [p for p in meeting.participants if not p.transcription_approved]

    seg_result = await db.execute(
        select(TranscriptSegment)
        .where(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.timestamp_start)
    )
    segments = list(seg_result.scalars().all())

    task_result = await db.execute(
        select(Task).where(Task.meeting_id == meeting_id).order_by(Task.created_at)
    )
    tasks = list(task_result.scalars().all())

    ins_result = await db.execute(
        select(MeetingInsight).where(MeetingInsight.meeting_id == meeting_id)
    )
    insights = list(ins_result.scalars().all())

    dek = None
    if meeting.is_confidential:
        if not passphrase:
            raise HTTPException(
                status_code=400,
                detail="Passphrase required to export confidential meeting verbale",
            )
        try:
            normalized = normalize_passphrase(passphrase)
        except PassphraseError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        if not verify_passphrase(normalized, meeting.passphrase_hash):
            raise HTTPException(status_code=403, detail="Incorrect passphrase")
        dek = dek_from_passphrase(normalized, meeting.enc_salt, meeting.wrapped_dek_user)

    for s in segments:
        db.expunge(s)
        if dek and is_encrypted(s.text):
            s.text = decrypt_text(s.text, dek)
        elif meeting.is_confidential and is_encrypted(s.text):
            s.text = "[CONFIDENTIAL]"
        s.text = redact_participant_details(s.text, unapproved)

    for t in tasks:
        db.expunge(t)
        if dek and is_encrypted(t.description):
            t.description = decrypt_text(t.description, dek)
        t.description = redact_participant_details(t.description, unapproved)
        if t.assignee_name:
            t.assignee_name = redact_participant_details(t.assignee_name, unapproved)

    for ins in insights:
        db.expunge(ins)
        if dek and ins.data.get("encrypted"):
            decrypted = {}
            for key, value in ins.data.items():
                if key == "encrypted":
                    continue
                if isinstance(value, str) and is_encrypted(value):
                    decrypted[key] = decrypt_text(value, dek)
                else:
                    decrypted[key] = value
            ins.data = decrypted
        elif meeting.is_confidential and ins.data.get("encrypted"):
            ins.data = {"summary": "[CONFIDENTIAL]"}
        ins.data = redact_in_data(ins.data, unapproved)

    safe_title = (meeting.title or "verbale").replace(" ", "_")[:80]
    if format == "pdf":
        content = build_verbale_pdf(
            meeting, segments, tasks, insights, include_summary=include_summary
        )
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{safe_title}.pdf"'},
        )

    text = build_verbale_text(
        meeting, segments, tasks, insights, include_summary=include_summary
    )
    return Response(
        content=text.encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.txt"'},
    )


# ---------- internals ----------

async def _get_meeting_or_404(
    meeting_id: uuid.UUID,
    db: AsyncSession,
    claims: dict,
) -> Meeting:
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.participants))
        .where(Meeting.id == meeting_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    assert_meeting_access(meeting, claims)
    return meeting


def _trigger_processing(meeting_id: str) -> None:
    from mip.workers.tasks import process_meeting
    process_meeting.delay(meeting_id)
