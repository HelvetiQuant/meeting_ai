"""Add meeting archival fields (company/department/person/source) + meeting_memory.

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-29 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── meetings: archival taxonomy + source ──────────────────────────────────
    op.add_column("meetings", sa.Column("company", sa.String(255), nullable=True))
    op.add_column("meetings", sa.Column("department", sa.String(255), nullable=True))
    op.add_column("meetings", sa.Column("person_in_charge", sa.String(255), nullable=True))
    op.add_column("meetings", sa.Column("source", sa.String(20), server_default="unknown", nullable=False))

    op.create_index("ix_meetings_company", "meetings", ["company"])
    op.create_index("ix_meetings_department", "meetings", ["department"])
    op.create_index("ix_meetings_person", "meetings", ["person_in_charge"])
    op.create_index("ix_meetings_source", "meetings", ["source"])

    # ── meeting_memory ────────────────────────────────────────────────────────
    op.create_table(
        "meeting_memory",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=True),
        sa.Column("company", sa.String(255), nullable=True),
        sa.Column("department", sa.String(255), nullable=True),
        sa.Column("person_in_charge", sa.String(255), nullable=True),
        sa.Column("memory_type", sa.String(50), server_default="summary"),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("embedding", sa.Text, nullable=True),  # replaced with vector below
        sa.Column("importance", sa.Float, server_default="0.5"),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE meeting_memory DROP COLUMN IF EXISTS embedding")
    op.execute("ALTER TABLE meeting_memory ADD COLUMN embedding vector(1536)")
    op.create_index("ix_memory_org", "meeting_memory", ["organization_id"])
    op.create_index("ix_memory_company", "meeting_memory", ["company"])
    op.create_index("ix_memory_department", "meeting_memory", ["department"])
    op.create_index("ix_memory_person", "meeting_memory", ["person_in_charge"])
    op.create_index("ix_memory_type", "meeting_memory", ["memory_type"])
    op.execute(
        "CREATE INDEX meeting_memory_embedding_idx ON meeting_memory "
        "USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )

    # RLS for memory
    op.execute("ALTER TABLE meeting_memory ENABLE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY meeting_memory_org_isolation ON meeting_memory
        USING (
            organization_id = (
                SELECT organization_id FROM users WHERE id = auth.uid()
            )
        )
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS meeting_memory_org_isolation ON meeting_memory")
    op.drop_table("meeting_memory")

    op.drop_index("ix_meetings_source", table_name="meetings")
    op.drop_index("ix_meetings_person", table_name="meetings")
    op.drop_index("ix_meetings_department", table_name="meetings")
    op.drop_index("ix_meetings_company", table_name="meetings")
    op.drop_column("meetings", "source")
    op.drop_column("meetings", "person_in_charge")
    op.drop_column("meetings", "department")
    op.drop_column("meetings", "company")
