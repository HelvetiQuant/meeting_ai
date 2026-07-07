"""Initialize local SQLite database — creates all tables.

Used when DB_MODE="local" or "both" to set up the offline SQLite database
without requiring Alembic migrations (which are Postgres-specific).

Usage:
    python -m mip.core.init_local_db
"""
from __future__ import annotations

import asyncio
import structlog
from sqlalchemy import inspect, text

from mip.core.config import settings
from mip.core.database import Base, local_engine, LocalAsyncSessionLocal

# Import all models so Base.metadata knows about them
import mip.models.user  # noqa: F401
import mip.models.meeting  # noqa: F401

log = structlog.get_logger(__name__)


async def init_local_db() -> None:
    """Create all tables in the local SQLite database."""
    if not local_engine:
        log.error("init_local_db.engine_not_configured", db_mode=settings.DB_MODE)
        return

    async with local_engine.begin() as conn:
        # SQLite doesn't support pgvector — create tables without vector columns
        # We use raw DDL for SQLite-compatible schema
        await conn.execute(text("PRAGMA journal_mode=WAL"))
        await conn.execute(text("PRAGMA foreign_keys=ON"))

        inspector = await inspect(conn)
        existing_tables = await inspector.get_table_names()

        if existing_tables:
            log.info("init_local_db.existing_tables", tables=existing_tables)
        else:
            log.info("init_local_db.creating_tables")

        # Create tables using SQLAlchemy metadata
        # SQLite handles JSON as TEXT, UUID as TEXT (via SQLAlchemy String type)
        await conn.run_sync(_create_all_sqlite_compatible)

        # Verify
        inspector = await inspect(conn)
        tables = await inspector.get_table_names()
        log.info("init_local_db.done", tables=tables)


def _create_all_sqlite_compatible(conn) -> None:
    """Create all tables, handling SQLite incompatibilities."""
    # For SQLite, we need to override vector columns to use TEXT instead
    # Base.metadata.create_all will work if the engine is SQLite,
    # but pgvector Vector columns will fail. We handle this by
    # creating tables with raw SQL that replaces vector with TEXT.
    import sqlite3

    # Get the raw connection
    raw_conn = conn.connection

    # Define SQLite-compatible DDL for all tables
    ddl_statements = [
        # organizations
        """CREATE TABLE IF NOT EXISTS organizations (
            id TEXT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            slug VARCHAR(100) UNIQUE NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            metadata JSON DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",

        # users
        """CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            full_name VARCHAR(255) NOT NULL,
            hashed_password TEXT NOT NULL,
            role VARCHAR(50) DEFAULT 'member',
            is_active BOOLEAN DEFAULT 1,
            is_verified BOOLEAN DEFAULT 0,
            organization_id TEXT REFERENCES organizations(id),
            metadata JSON DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_users_email ON users(email)",
        "CREATE INDEX IF NOT EXISTS ix_users_org ON users(organization_id)",

        # speakers
        """CREATE TABLE IF NOT EXISTS speakers (
            id TEXT PRIMARY KEY,
            name VARCHAR(255),
            voice_embedding TEXT,
            organization_id TEXT,
            metadata JSON DEFAULT '{}',
            first_seen DATETIME,
            last_seen DATETIME,
            confidence_score FLOAT DEFAULT 0.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_speakers_org ON speakers(organization_id)",

        # meetings
        """CREATE TABLE IF NOT EXISTS meetings (
            id TEXT PRIMARY KEY,
            organization_id TEXT NOT NULL,
            created_by TEXT NOT NULL,
            title VARCHAR(512),
            type VARCHAR(50) DEFAULT 'unknown',
            status VARCHAR(50) DEFAULT 'created',
            company VARCHAR(255),
            department VARCHAR(255),
            person_in_charge VARCHAR(255),
            source VARCHAR(20) DEFAULT 'unknown',
            is_confidential BOOLEAN DEFAULT 0,
            passphrase_hash TEXT,
            enc_salt TEXT,
            wrapped_dek_user TEXT,
            wrapped_dek_master TEXT,
            start_time DATETIME,
            end_time DATETIME,
            audio_file_path TEXT,
            duration_seconds FLOAT,
            expected_participant_count INTEGER,
            language VARCHAR(10) DEFAULT 'en',
            metadata JSON DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_meetings_org ON meetings(organization_id)",
        "CREATE INDEX IF NOT EXISTS ix_meetings_company ON meetings(company)",
        "CREATE INDEX IF NOT EXISTS ix_meetings_department ON meetings(department)",
        "CREATE INDEX IF NOT EXISTS ix_meetings_person ON meetings(person_in_charge)",
        "CREATE INDEX IF NOT EXISTS ix_meetings_source ON meetings(source)",
        "CREATE INDEX IF NOT EXISTS ix_meetings_confidential ON meetings(is_confidential)",

        # speaker_meeting_map
        """CREATE TABLE IF NOT EXISTS speaker_meeting_map (
            id TEXT PRIMARY KEY,
            meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
            speaker_id TEXT NOT NULL REFERENCES speakers(id) ON DELETE CASCADE,
            role_detected VARCHAR(100),
            alias_in_meeting VARCHAR(255)
        )""",
        "CREATE INDEX IF NOT EXISTS ix_smm_meeting ON speaker_meeting_map(meeting_id)",

        # participants
        """CREATE TABLE IF NOT EXISTS participants (
            id TEXT PRIMARY KEY,
            meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
            first_name VARCHAR(255) NOT NULL,
            last_name VARCHAR(255) NOT NULL,
            email VARCHAR(255),
            company VARCHAR(255),
            role VARCHAR(100),
            transcription_approved BOOLEAN DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_participants_meeting ON participants(meeting_id)",

        # transcript_segments
        """CREATE TABLE IF NOT EXISTS transcript_segments (
            id TEXT PRIMARY KEY,
            meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
            speaker_id TEXT REFERENCES speakers(id),
            text TEXT NOT NULL,
            timestamp_start FLOAT NOT NULL,
            timestamp_end FLOAT NOT NULL,
            confidence FLOAT DEFAULT 1.0,
            language VARCHAR(10) DEFAULT 'en',
            embedding TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_ts_meeting_start ON transcript_segments(meeting_id, timestamp_start)",

        # tasks
        """CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
            organization_id TEXT NOT NULL,
            description TEXT NOT NULL,
            assignee_id TEXT,
            assignee_name VARCHAR(255),
            due_date DATETIME,
            priority VARCHAR(20) DEFAULT 'medium',
            status VARCHAR(50) DEFAULT 'pending',
            source_segment_id TEXT,
            metadata JSON DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_tasks_meeting ON tasks(meeting_id)",
        "CREATE INDEX IF NOT EXISTS ix_tasks_org_status ON tasks(organization_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_tasks_org_priority ON tasks(organization_id, priority)",

        # emails
        """CREATE TABLE IF NOT EXISTS emails (
            id TEXT PRIMARY KEY,
            meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
            organization_id TEXT NOT NULL,
            email_type VARCHAR(50) NOT NULL,
            subject VARCHAR(512) NOT NULL,
            body_html TEXT NOT NULL,
            body_text TEXT NOT NULL,
            to_addresses JSON DEFAULT '[]',
            cc_addresses JSON DEFAULT '[]',
            status VARCHAR(50) DEFAULT 'draft',
            sent_at DATETIME,
            external_id VARCHAR(255),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_emails_meeting ON emails(meeting_id)",

        # meeting_insights
        """CREATE TABLE IF NOT EXISTS meeting_insights (
            id TEXT PRIMARY KEY,
            meeting_id TEXT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
            insight_type VARCHAR(50) NOT NULL,
            data JSON DEFAULT '{}',
            model_used VARCHAR(100),
            confidence FLOAT DEFAULT 1.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_insights_meeting ON meeting_insights(meeting_id)",
        "CREATE INDEX IF NOT EXISTS ix_insights_type ON meeting_insights(insight_type)",

        # meeting_memory
        """CREATE TABLE IF NOT EXISTS meeting_memory (
            id TEXT PRIMARY KEY,
            organization_id TEXT NOT NULL,
            meeting_id TEXT REFERENCES meetings(id) ON DELETE CASCADE,
            company VARCHAR(255),
            department VARCHAR(255),
            person_in_charge VARCHAR(255),
            memory_type VARCHAR(50) DEFAULT 'summary',
            content TEXT NOT NULL,
            embedding TEXT,
            importance FLOAT DEFAULT 0.5,
            metadata JSON DEFAULT '{}',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        "CREATE INDEX IF NOT EXISTS ix_memory_org ON meeting_memory(organization_id)",
        "CREATE INDEX IF NOT EXISTS ix_memory_company ON meeting_memory(company)",
        "CREATE INDEX IF NOT EXISTS ix_memory_department ON meeting_memory(department)",
        "CREATE INDEX IF NOT EXISTS ix_memory_person ON meeting_memory(person_in_charge)",
        "CREATE INDEX IF NOT EXISTS ix_memory_type ON meeting_memory(memory_type)",

        # domain_events
        """CREATE TABLE IF NOT EXISTS domain_events (
            id TEXT PRIMARY KEY,
            event_type VARCHAR(100) NOT NULL,
            aggregate_id TEXT NOT NULL,
            aggregate_type VARCHAR(100) NOT NULL,
            payload JSON DEFAULT '{}',
            metadata JSON DEFAULT '{}',
            created_at DATETIME NOT NULL,
            version INTEGER DEFAULT 1
        )""",
        "CREATE INDEX IF NOT EXISTS ix_events_type ON domain_events(event_type)",
        "CREATE INDEX IF NOT EXISTS ix_events_aggregate ON domain_events(aggregate_id)",
    ]

    for stmt in ddl_statements:
        raw_conn.execute(stmt)

    # Seed organizations (idempotent)
    raw_conn.execute("""
        INSERT OR IGNORE INTO organizations (id, name, slug, is_active)
        VALUES
            ('00000000-0000-0000-0000-000000000001', 'Default', 'default', 1),
            ('00000000-0000-0000-0000-000000000002', 'Natalia', 'natalia', 1)
    """)


async def drop_local_db() -> None:
    """Drop all tables in the local SQLite database (dangerous!)."""
    if not local_engine:
        return
    async with local_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    log.warning("init_local_db.dropped_all_tables")


if __name__ == "__main__":
    asyncio.run(init_local_db())
    print("Local SQLite database initialized successfully.")
