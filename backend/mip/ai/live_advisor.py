"""Real-time meeting advisor.

Maintains a rolling transcript buffer per meeting and, when enough new content
has accumulated, recalls relevant long-term memory and asks the AI orchestrator
for short actionable advice. Results are pushed to all WS clients of the meeting.
"""
from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

import structlog
from sqlalchemy import select

from mip.ai.orchestrator import ai_orchestrator
from mip.ai.memory import recall_memories, format_memories_for_prompt
from mip.core.database import AsyncSessionLocal
from mip.models.meeting import Meeting

log = structlog.get_logger(__name__)

# Trigger advice after this many characters of NEW transcript accumulate.
ADVICE_CHAR_THRESHOLD = 350
# Keep at most this many characters of rolling window for the prompt.
WINDOW_MAX_CHARS = 2500


@dataclass
class MeetingScope:
    organization_id: Optional[uuid.UUID] = None
    company: Optional[str] = None
    department: Optional[str] = None
    person_in_charge: Optional[str] = None
    loaded: bool = False


@dataclass
class AdvisorState:
    window: list[str] = field(default_factory=list)
    chars_since_advice: int = 0
    scope: MeetingScope = field(default_factory=MeetingScope)
    running: bool = False


class LiveAdvisor:
    def __init__(self) -> None:
        self._states: dict[str, AdvisorState] = defaultdict(AdvisorState)

    def reset(self, meeting_id: str) -> None:
        self._states.pop(meeting_id, None)

    async def _load_scope(self, meeting_id: str, state: AdvisorState) -> None:
        if state.scope.loaded:
            return
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(Meeting).where(Meeting.id == uuid.UUID(meeting_id))
                )
                meeting = result.scalar_one_or_none()
                if meeting:
                    state.scope = MeetingScope(
                        organization_id=meeting.organization_id,
                        company=meeting.company,
                        department=meeting.department,
                        person_in_charge=meeting.person_in_charge,
                        loaded=True,
                    )
                else:
                    state.scope.loaded = True
        except Exception as exc:
            log.warning("advisor.scope_load_failed", error=str(exc))
            state.scope.loaded = True

    async def add_transcript(self, meeting_id: str, text: str) -> Optional[dict]:
        """Append a transcript snippet; returns advice dict when triggered."""
        text = (text or "").strip()
        if not text:
            return None

        state = self._states[meeting_id]
        state.window.append(text)
        state.chars_since_advice += len(text)

        # Trim rolling window
        joined = "\n".join(state.window)
        if len(joined) > WINDOW_MAX_CHARS:
            # keep only the tail
            while state.window and len("\n".join(state.window)) > WINDOW_MAX_CHARS:
                state.window.pop(0)

        if state.chars_since_advice < ADVICE_CHAR_THRESHOLD or state.running:
            return None

        state.running = True
        state.chars_since_advice = 0
        try:
            return await self._generate(meeting_id, state)
        finally:
            state.running = False

    async def force(self, meeting_id: str) -> Optional[dict]:
        """Force advice generation regardless of threshold."""
        state = self._states[meeting_id]
        if not state.window or state.running:
            return None
        state.running = True
        try:
            return await self._generate(meeting_id, state)
        finally:
            state.running = False

    async def _generate(self, meeting_id: str, state: AdvisorState) -> Optional[dict]:
        await self._load_scope(meeting_id, state)
        window_text = "\n".join(state.window)

        memory_context = "No prior context available."
        if state.scope.organization_id:
            try:
                async with AsyncSessionLocal() as db:
                    memories = await recall_memories(
                        db,
                        organization_id=state.scope.organization_id,
                        query=window_text[-800:],
                        company=state.scope.company,
                        department=state.scope.department,
                        person_in_charge=state.scope.person_in_charge,
                        limit=5,
                    )
                    memory_context = format_memories_for_prompt(memories)
            except Exception as exc:
                log.warning("advisor.recall_failed", error=str(exc))

        try:
            advice = await ai_orchestrator.generate_advice(window_text, memory_context)
            log.info("advisor.advice_generated", meeting_id=meeting_id)
            return advice
        except Exception as exc:
            log.warning("advisor.generate_failed", error=str(exc))
            return None


live_advisor = LiveAdvisor()


def format_advice_for_ws(advice: dict) -> list[dict]:
    """Normalize orchestrator advice JSON into frontend-friendly WS messages."""
    items: list[dict] = []
    for s in advice.get("suggestions", []):
        if isinstance(s, dict):
            items.append({
                "type": "advice",
                "advice_type": s.get("category", "suggestion"),
                "message": s.get("text", ""),
                "confidence": 0.85,
            })
        elif isinstance(s, str):
            items.append({
                "type": "advice",
                "advice_type": "suggestion",
                "message": s,
                "confidence": 0.85,
            })
    for tp in advice.get("talking_points", []):
        items.append({
            "type": "advice",
            "advice_type": "talking_point",
            "message": str(tp),
            "confidence": 0.8,
        })
    for w in advice.get("watch_outs", []):
        items.append({
            "type": "advice",
            "advice_type": "risk",
            "message": str(w),
            "confidence": 0.9,
        })
    return items
