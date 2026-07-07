"""Text redaction utilities for participant privacy.

Masks names, company, role and email of participants who have not yet approved
transcription wherever that content is rendered or exported.
"""
import re
from typing import Any

from mip.models.meeting import Participant


def redact_participant_details(text: str, participants: list[Participant]) -> str:
    """Mask participant details inside a plain text string."""
    for p in participants:
        if p.transcription_approved:
            continue
        tokens = [t for t in (p.first_name, p.last_name, p.company, p.role, p.email) if t]
        full_name = " ".join([p.first_name or "", p.last_name or ""]).strip()
        if full_name:
            tokens.append(full_name)
        for token in sorted(set(tokens), key=len, reverse=True):
            pattern = re.compile(re.escape(token), re.IGNORECASE)
            text = pattern.sub("[REDACTED]", text)
    return text


def redact_in_data(data: Any, participants: list[Participant]) -> Any:
    """Recursively redact participant details inside a JSON-like structure."""
    if isinstance(data, str):
        return redact_participant_details(data, participants)
    if isinstance(data, dict):
        return {k: redact_in_data(v, participants) for k, v in data.items()}
    if isinstance(data, list):
        return [redact_in_data(v, participants) for v in data]
    return data
