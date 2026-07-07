"""Initial schema — organizations, users, speakers, meetings, transcripts, tasks, emails, events.

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")

    # organizations
    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), unique=True, nullable=False),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    # users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.Text, nullable=False),
        sa.Column("role", sa.String(50), server_default="member"),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("is_verified", sa.Boolean, server_default="false"),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=True),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_org", "users", ["organization_id"])

    # speakers
    op.create_table(
        "speakers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("voice_embedding", sa.Column("voice_embedding", sa.Text, nullable=True)),  # vector stored as text in migration; pgvector handles it
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confidence_score", sa.Float, server_default="0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    # Replace placeholder with actual vector column
    op.execute("ALTER TABLE speakers DROP COLUMN IF EXISTS voice_embedding")
    op.execute("ALTER TABLE speakers ADD COLUMN voice_embedding vector(192)")
    op.execute("CREATE INDEX speakers_embedding_idx ON speakers USING ivfflat (voice_embedding vector_cosine_ops) WITH (lists = 100)")
    op.create_index("ix_speakers_org", "speakers", ["organization_id"])

    # meetings
    op.create_table(
        "meetings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(512), nullable=True),
        sa.Column("type", sa.String(50), server_default="unknown"),
        sa.Column("status", sa.String(50), server_default="created"),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("audio_file_path", sa.Text, nullable=True),
        sa.Column("duration_seconds", sa.Float, nullable=True),
        sa.Column("language", sa.String(10), server_default="en"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_meetings_org", "meetings", ["organization_id"])

    # speaker_meeting_map
    op.create_table(
        "speaker_meeting_map",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("speaker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("speakers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_detected", sa.String(100), nullable=True),
        sa.Column("alias_in_meeting", sa.String(255), nullable=True),
    )
    op.create_index("ix_smm_meeting", "speaker_meeting_map", ["meeting_id"])

    # transcript_segments
    op.create_table(
        "transcript_segments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("speaker_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("speakers.id"), nullable=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("timestamp_start", sa.Float, nullable=False),
        sa.Column("timestamp_end", sa.Float, nullable=False),
        sa.Column("confidence", sa.Float, server_default="1.0"),
        sa.Column("language", sa.String(10), server_default="en"),
        sa.Column("embedding", sa.Text, nullable=True),  # replaced below
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE transcript_segments DROP COLUMN IF EXISTS embedding")
    op.execute("ALTER TABLE transcript_segments ADD COLUMN embedding vector(1536)")
    op.create_index("ix_ts_meeting_start", "transcript_segments", ["meeting_id", "timestamp_start"])

    # tasks
    op.create_table(
        "tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("assignee_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("assignee_name", sa.String(255), nullable=True),
        sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("priority", sa.String(20), server_default="medium"),
        sa.Column("status", sa.String(50), server_default="pending"),
        sa.Column("source_segment_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_tasks_meeting", "tasks", ["meeting_id"])

    # emails
    op.create_table(
        "emails",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email_type", sa.String(50), nullable=False),
        sa.Column("subject", sa.String(512), nullable=False),
        sa.Column("body_html", sa.Text, nullable=False),
        sa.Column("body_text", sa.Text, nullable=False),
        sa.Column("to_addresses", postgresql.JSONB, server_default="[]"),
        sa.Column("cc_addresses", postgresql.JSONB, server_default="[]"),
        sa.Column("status", sa.String(50), server_default="draft"),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_emails_meeting", "emails", ["meeting_id"])

    # meeting_insights
    op.create_table(
        "meeting_insights",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("insight_type", sa.String(50), nullable=False),
        sa.Column("data", postgresql.JSONB, server_default="{}"),
        sa.Column("model_used", sa.String(100), nullable=True),
        sa.Column("confidence", sa.Float, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_insights_meeting", "meeting_insights", ["meeting_id"])

    # domain_events
    op.create_table(
        "domain_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("aggregate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("aggregate_type", sa.String(100), nullable=False),
        sa.Column("payload", postgresql.JSONB, server_default="{}"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer, server_default="1"),
    )
    op.create_index("ix_events_type", "domain_events", ["event_type"])
    op.create_index("ix_events_aggregate", "domain_events", ["aggregate_id"])

    # ── Row Level Security (Supabase multi-tenant) ────────────────────────────
    for table in ["meetings", "transcript_segments", "tasks", "emails", "meeting_insights"]:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY {table}_org_isolation ON {table}
            USING (
                organization_id = (
                    SELECT organization_id FROM users
                    WHERE id = auth.uid()
                )
            )
        """)

    # ── Seed organizations ────────────────────────────────────────────────────
    op.execute("""
        INSERT INTO organizations (id, name, slug, is_active)
        VALUES
            ('00000000-0000-0000-0000-000000000001', 'Default', 'default', true),
            ('00000000-0000-0000-0000-000000000002', 'Natalia', 'natalia', true)
        ON CONFLICT (id) DO NOTHING
    """)


def downgrade() -> None:
    for table in ["meetings", "transcript_segments", "tasks", "emails", "meeting_insights"]:
        op.execute(f"DROP POLICY IF EXISTS {table}_org_isolation ON {table}")

    for table in [
        "domain_events", "meeting_insights", "emails", "tasks",
        "transcript_segments", "speaker_meeting_map", "meetings",
        "speakers", "users", "organizations",
    ]:
        op.drop_table(table)

    op.execute("DROP EXTENSION IF EXISTS vector")
