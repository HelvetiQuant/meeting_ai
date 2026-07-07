"""Long-term semantic memory service.

Stores distilled memories (summaries, decisions, facts, commitments, preferences)
with embeddings, and recalls the most relevant ones via pgvector cosine distance,
scoped by organization / company / department / person_in_charge.
"""
from __future__ import annotations

import uuid
from typing import Optional

import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from mip.ai.orchestrator import ai_orchestrator
from mip.models.meeting import MeetingMemory

log = structlog.get_logger(__name__)


async def store_memory(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    content: str,
    memory_type: str = "summary",
    meeting_id: Optional[uuid.UUID] = None,
    company: Optional[str] = None,
    department: Optional[str] = None,
    person_in_charge: Optional[str] = None,
    importance: float = 0.5,
    metadata: Optional[dict] = None,
) -> MeetingMemory:
    """Persist a memory entry with its embedding."""
    embedding: Optional[list[float]] = None
    try:
        embedding = await ai_orchestrator.embed(content)
    except Exception as exc:  # embedding is best-effort
        log.warning("memory.embed_failed", error=str(exc))

    memory = MeetingMemory(
        organization_id=organization_id,
        meeting_id=meeting_id,
        company=company,
        department=department,
        person_in_charge=person_in_charge,
        memory_type=memory_type,
        content=content,
        embedding=embedding,
        importance=importance,
        metadata_=metadata or {},
    )
    db.add(memory)
    await db.flush()
    log.info(
        "memory.stored",
        memory_id=str(memory.id),
        memory_type=memory_type,
        company=company,
        department=department,
    )
    return memory


async def recall_memories(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    query: str,
    company: Optional[str] = None,
    department: Optional[str] = None,
    person_in_charge: Optional[str] = None,
    limit: int = 5,
) -> list[MeetingMemory]:
    """Recall the most relevant memories for a given query.

    Uses vector similarity when an embedding can be computed; otherwise falls
    back to recency ordering. Always scoped to the organization, and narrowed
    by company/department/person when provided.
    """
    base = select(MeetingMemory).where(
        MeetingMemory.organization_id == organization_id
    )
    if company:
        base = base.where(MeetingMemory.company == company)
    if department:
        base = base.where(MeetingMemory.department == department)
    if person_in_charge:
        base = base.where(MeetingMemory.person_in_charge == person_in_charge)

    # Try semantic search via pgvector
    try:
        query_embedding = await ai_orchestrator.embed(query)
        stmt = (
            base.order_by(
                MeetingMemory.embedding.cosine_distance(query_embedding)
            )
            .limit(limit)
        )
        result = await db.execute(stmt)
        memories = list(result.scalars().all())
        if memories:
            return memories
    except Exception as exc:
        log.warning("memory.recall_semantic_failed", error=str(exc))

    # Fallback: most important + most recent
    stmt = (
        base.order_by(
            MeetingMemory.importance.desc(), MeetingMemory.created_at.desc()
        )
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


def format_memories_for_prompt(memories: list[MeetingMemory]) -> str:
    """Render recalled memories as a compact context block for the LLM."""
    if not memories:
        return "No prior context available."
    lines = []
    for m in memories:
        tag = m.memory_type.upper()
        scope = " / ".join(filter(None, [m.company, m.department, m.person_in_charge]))
        prefix = f"[{tag}]" + (f" ({scope})" if scope else "")
        lines.append(f"{prefix} {m.content}")
    return "\n".join(lines)
