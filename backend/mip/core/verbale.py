"""Meeting minutes (verbale) generation — TXT and PDF export."""
from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Optional

from mip.models.meeting import Meeting, TranscriptSegment, Task, MeetingInsight, Participant


def _format_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def _participant_names(participants: list[Participant]) -> str:
    if not participants:
        return "N/A"
    return ", ".join(f"{p.first_name} {p.last_name}" for p in participants)


def _summary_text(insights: list[MeetingInsight]) -> Optional[str]:
    for ins in insights:
        if ins.insight_type == "summary":
            data = ins.data or {}
            summary = data.get("summary")
            if summary and not str(summary).startswith("enc::"):
                return str(summary)
    return None


def build_verbale_text(
    meeting: Meeting,
    segments: list[TranscriptSegment],
    tasks: list[Task],
    insights: list[MeetingInsight],
    *,
    include_summary: bool = True,
) -> str:
    """Build full meeting minutes as plain text."""
    lines: list[str] = [
        "=" * 72,
        "VERBALE DI RIUNIONE",
        "=" * 72,
        "",
        f"Titolo:       {meeting.title or 'Senza titolo'}",
        f"Tipo:         {meeting.type}",
        f"Data:         {meeting.start_time or meeting.created_at}",
        f"Durata:       {int(meeting.duration_seconds or 0) // 60} min"
        + (f" {int(meeting.duration_seconds or 0) % 60} sec" if meeting.duration_seconds else ""),
        f"Partecipanti: {_participant_names(meeting.participants)}",
        f"Azienda:      {meeting.company or '—'}",
        f"Dipartimento: {meeting.department or '—'}",
        f"Responsabile: {meeting.person_in_charge or '—'}",
        "",
    ]

    if include_summary:
        summary = _summary_text(insights)
        lines.extend([
            "-" * 72,
            "RIASSUNTO",
            "-" * 72,
            summary or "Riassunto non disponibile.",
            "",
        ])

    lines.extend([
        "-" * 72,
        "TRASCRIZIONE INTEGRALE",
        "-" * 72,
        "",
    ])

    if segments:
        for seg in segments:
            ts = _format_time(seg.timestamp_start)
            lines.append(f"[{ts}] {seg.text}")
            lines.append("")
    else:
        lines.append("Nessun segmento di trascrizione disponibile.")
        lines.append("")

    if tasks:
        lines.extend([
            "-" * 72,
            "AZIONI / TASK",
            "-" * 72,
            "",
        ])
        for i, t in enumerate(tasks, 1):
            assignee = t.assignee_name or "—"
            lines.append(f"{i}. {t.description}")
            lines.append(f"   Assegnatario: {assignee} | Priorità: {t.priority} | Stato: {t.status}")
            lines.append("")

    lines.extend([
        "-" * 72,
        f"Generato il {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} — Meeting Intelligence Platform",
        "=" * 72,
    ])
    return "\n".join(lines)


def build_verbale_pdf(
    meeting: Meeting,
    segments: list[TranscriptSegment],
    tasks: list[Task],
    insights: list[MeetingInsight],
    *,
    include_summary: bool = True,
) -> bytes:
    """Build meeting minutes as PDF bytes."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "VERBALE DI RIUNIONE", ln=True, align="C")
    pdf.ln(4)

    pdf.set_font("Helvetica", "", 10)
    meta = [
        ("Titolo", meeting.title or "Senza titolo"),
        ("Tipo", meeting.type),
        ("Data", str(meeting.start_time or meeting.created_at)),
        ("Partecipanti", _participant_names(meeting.participants)),
        ("Azienda", meeting.company or "—"),
        ("Dipartimento", meeting.department or "—"),
    ]
    for label, value in meta:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(35, 6, f"{label}:")
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 6, str(value))

    pdf.ln(4)

    if include_summary:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "RIASSUNTO", ln=True)
        pdf.set_font("Helvetica", "", 10)
        summary = _summary_text(insights) or "Riassunto non disponibile."
        pdf.multi_cell(0, 5, summary)
        pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "TRASCRIZIONE INTEGRALE", ln=True)
    pdf.set_font("Helvetica", "", 9)
    if segments:
        for seg in segments:
            ts = _format_time(seg.timestamp_start)
            pdf.multi_cell(0, 5, f"[{ts}] {seg.text}")
            pdf.ln(1)
    else:
        pdf.multi_cell(0, 5, "Nessun segmento disponibile.")

    if tasks:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "AZIONI / TASK", ln=True)
        pdf.set_font("Helvetica", "", 9)
        for i, t in enumerate(tasks, 1):
            assignee = t.assignee_name or "—"
            pdf.multi_cell(0, 5, f"{i}. {t.description} ({assignee}, {t.priority})")

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8)
    pdf.cell(0, 5, f"Generato il {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} — MIP", ln=True)

    out = pdf.output()
    if isinstance(out, str):
        return out.encode("latin-1", errors="replace")
    return bytes(out)
