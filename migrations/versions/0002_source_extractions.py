"""Add append-only page-level IRS source extraction runs."""
from alembic import op
import sqlalchemy as sa

revision = "0002_source_extractions"
down_revision = "0001_source_registry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "taxgram_source_extraction_runs",
        sa.Column("extraction_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "source_id", sa.String(length=200),
            sa.ForeignKey("taxgram_source_records.source_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("extraction_sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=1024), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("text_character_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("extractor_version", sa.String(length=100), nullable=False),
        sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_taxgram_source_extraction_source_time",
        "taxgram_source_extraction_runs",
        ["source_id", "extracted_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_taxgram_source_extraction_source_time", table_name="taxgram_source_extraction_runs")
    op.drop_table("taxgram_source_extraction_runs")
