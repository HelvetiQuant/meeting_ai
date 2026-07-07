"""Add expected_participant_count to meetings.

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-03 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("meetings", sa.Column("expected_participant_count", sa.Integer, nullable=True))


def downgrade() -> None:
    op.drop_column("meetings", "expected_participant_count")
