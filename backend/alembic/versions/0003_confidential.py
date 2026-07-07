"""Add confidential meeting fields (envelope encryption).

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-30 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("meetings", sa.Column("is_confidential", sa.Boolean, server_default=sa.text("false"), nullable=False))
    op.add_column("meetings", sa.Column("passphrase_hash", sa.Text, nullable=True))
    op.add_column("meetings", sa.Column("enc_salt", sa.Text, nullable=True))
    op.add_column("meetings", sa.Column("wrapped_dek_user", sa.Text, nullable=True))
    op.add_column("meetings", sa.Column("wrapped_dek_master", sa.Text, nullable=True))

    op.create_index("ix_meetings_confidential", "meetings", ["is_confidential"])


def downgrade() -> None:
    op.drop_index("ix_meetings_confidential", table_name="meetings")
    op.drop_column("meetings", "wrapped_dek_master")
    op.drop_column("meetings", "wrapped_dek_user")
    op.drop_column("meetings", "enc_salt")
    op.drop_column("meetings", "passphrase_hash")
    op.drop_column("meetings", "is_confidential")
