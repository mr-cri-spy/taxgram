"""Create append-only source registry and review event tables."""
from alembic import op
import sqlalchemy as sa

revision = "0001_source_registry"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "taxgram_source_records",
        sa.Column("source_id", sa.String(length=200), primary_key=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("uri", sa.String(length=2048), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("tax_years", sa.JSON(), nullable=False),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("revision_date", sa.Date(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_sha256", sa.String(length=64), nullable=True),
        sa.Column("extraction_status", sa.String(length=80), nullable=False),
        sa.Column("verification_status", sa.String(length=40), nullable=False),
        sa.Column("superseded_by", sa.String(length=200), nullable=True),
    )
    op.create_table(
        "taxgram_source_review_events",
        sa.Column("sequence", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.String(length=200), nullable=False, unique=True),
        sa.Column("source_id", sa.String(length=200), sa.ForeignKey("taxgram_source_records.source_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("reviewer", sa.String(length=200), nullable=False),
        sa.Column("rationale", sa.String(length=4000), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_taxgram_source_review_source_time", "taxgram_source_review_events", ["source_id", "sequence"])


def downgrade() -> None:
    op.drop_index("ix_taxgram_source_review_source_time", table_name="taxgram_source_review_events")
    op.drop_table("taxgram_source_review_events")
    op.drop_table("taxgram_source_records")
