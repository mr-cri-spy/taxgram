"""Add tenant-scoped taxpayer evidence and append-only fact reviews."""

from alembic import op
import sqlalchemy as sa

revision = "0003_taxpayer_evidence"
down_revision = "0002_source_extractions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "taxgram_evidence_documents",
        sa.Column("evidence_id", sa.String(length=64), primary_key=True),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("taxpayer_id", sa.String(length=128), nullable=False),
        sa.Column("tax_year", sa.Integer(), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False),
        sa.Column("original_filename", sa.String(length=180), nullable=False),
        sa.Column("media_type", sa.String(length=100), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=1024), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
    )
    op.create_index(
        "ix_taxgram_evidence_scope", "taxgram_evidence_documents",
        ["tenant_id", "taxpayer_id", "tax_year"],
    )
    op.create_table(
        "taxgram_evidence_pages",
        sa.Column(
            "evidence_id", sa.String(length=64),
            sa.ForeignKey("taxgram_evidence_documents.evidence_id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("page_number", sa.Integer(), primary_key=True),
        sa.Column("text", sa.Text(), nullable=False),
    )
    op.create_table(
        "taxgram_fact_candidates",
        sa.Column("candidate_id", sa.String(length=64), primary_key=True),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("taxpayer_id", sa.String(length=128), nullable=False),
        sa.Column("tax_year", sa.Integer(), nullable=False),
        sa.Column("concept_id", sa.String(length=256), nullable=False),
        sa.Column("value", sa.String(length=100), nullable=False),
        sa.Column("unit", sa.String(length=40), nullable=False),
        sa.Column("source_key", sa.String(length=256), nullable=False, server_default="default"),
        sa.Column(
            "evidence_id", sa.String(length=64),
            sa.ForeignKey("taxgram_evidence_documents.evidence_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("quote", sa.Text(), nullable=False),
        sa.Column("field_label", sa.String(length=300), nullable=False),
        sa.Column("source_value_text", sa.String(length=100), nullable=False),
        sa.Column("extractor", sa.String(length=120), nullable=False),
        sa.Column("confidence", sa.String(length=40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_taxgram_fact_candidate_scope", "taxgram_fact_candidates",
        ["tenant_id", "taxpayer_id", "tax_year", "concept_id", "source_key"],
    )
    op.create_table(
        "taxgram_fact_review_events",
        sa.Column("sequence", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.String(length=64), nullable=False, unique=True),
        sa.Column(
            "candidate_id", sa.String(length=64),
            sa.ForeignKey("taxgram_fact_candidates.candidate_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("taxpayer_id", sa.String(length=128), nullable=False),
        sa.Column("reviewer", sa.String(length=200), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("rationale", sa.String(length=4000), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_taxgram_fact_review_candidate_time", "taxgram_fact_review_events",
        ["candidate_id", "sequence"],
    )


def downgrade() -> None:
    op.drop_index("ix_taxgram_fact_review_candidate_time", table_name="taxgram_fact_review_events")
    op.drop_table("taxgram_fact_review_events")
    op.drop_index("ix_taxgram_fact_candidate_scope", table_name="taxgram_fact_candidates")
    op.drop_table("taxgram_fact_candidates")
    op.drop_table("taxgram_evidence_pages")
    op.drop_index("ix_taxgram_evidence_scope", table_name="taxgram_evidence_documents")
    op.drop_table("taxgram_evidence_documents")
