"""Speaker Registry — FAISS index + PostgreSQL persistence."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import faiss
import numpy as np
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from mip.core.config import settings
from mip.models.meeting import Speaker
from mip.engines.speaker.embedding import cosine_similarity

log = structlog.get_logger(__name__)


@dataclass
class IdentityResolutionResult:
    speaker_id: uuid.UUID
    is_new: bool
    confidence: float
    match_type: str  # "definitive" | "probabilistic" | "new"


class SpeakerRegistry:
    """In-memory FAISS index synced with PostgreSQL speaker table.

    Thread-safety: not guaranteed — call from a single worker context only.
    """

    def __init__(self, org_id: uuid.UUID) -> None:
        self.org_id = org_id
        self._dim = settings.SPEAKER_EMBEDDING_DIM
        self._index = faiss.IndexFlatIP(self._dim)  # Inner product = cosine on normalized vecs
        self._id_map: list[uuid.UUID] = []  # FAISS position → speaker UUID

    async def load_from_db(self, db: AsyncSession) -> None:
        """Populate FAISS index from all known speakers in org."""
        result = await db.execute(
            select(Speaker).where(
                Speaker.organization_id == self.org_id,
                Speaker.voice_embedding.isnot(None),
            )
        )
        speakers = result.scalars().all()

        if not speakers:
            return

        embeddings = np.array([s.voice_embedding for s in speakers], dtype=np.float32)
        self._index.add(embeddings)
        self._id_map = [s.id for s in speakers]
        log.info("speaker_registry.loaded", org_id=str(self.org_id), count=len(speakers))

    async def identify(
        self, embedding: np.ndarray, db: AsyncSession
    ) -> IdentityResolutionResult:
        """Match embedding against known speakers, create new if no match."""
        HIGH = settings.SPEAKER_SIMILARITY_THRESHOLD_HIGH
        LOW = settings.SPEAKER_SIMILARITY_THRESHOLD_LOW

        if self._index.ntotal == 0:
            return await self._create_new_speaker(embedding, db)

        query = embedding.reshape(1, -1).astype(np.float32)
        distances, indices = self._index.search(query, k=1)
        best_score = float(distances[0][0])
        best_idx = int(indices[0][0])

        if best_score >= HIGH:
            speaker_id = self._id_map[best_idx]
            await self._update_last_seen(speaker_id, db)
            return IdentityResolutionResult(
                speaker_id=speaker_id,
                is_new=False,
                confidence=best_score,
                match_type="definitive",
            )
        elif best_score >= LOW:
            speaker_id = self._id_map[best_idx]
            return IdentityResolutionResult(
                speaker_id=speaker_id,
                is_new=False,
                confidence=best_score,
                match_type="probabilistic",
            )
        else:
            return await self._create_new_speaker(embedding, db)

    async def _create_new_speaker(
        self, embedding: np.ndarray, db: AsyncSession
    ) -> IdentityResolutionResult:
        speaker = Speaker(
            organization_id=self.org_id,
            voice_embedding=embedding.tolist(),
            first_seen=datetime.utcnow(),
            last_seen=datetime.utcnow(),
            confidence_score=0.0,
        )
        db.add(speaker)
        await db.flush()

        vec = embedding.reshape(1, -1).astype(np.float32)
        self._index.add(vec)
        self._id_map.append(speaker.id)

        log.info("speaker_registry.new_speaker", speaker_id=str(speaker.id))
        return IdentityResolutionResult(
            speaker_id=speaker.id,
            is_new=True,
            confidence=0.0,
            match_type="new",
        )

    async def _update_last_seen(self, speaker_id: uuid.UUID, db: AsyncSession) -> None:
        result = await db.execute(select(Speaker).where(Speaker.id == speaker_id))
        speaker = result.scalar_one_or_none()
        if speaker:
            speaker.last_seen = datetime.utcnow()
            await db.flush()
