"""Add versioned calculation rules and append-only approval events."""

from alembic import op
import sqlalchemy as sa

revision = "0004_calculation_rule_registry"
down_revision = "0003_taxpayer_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "taxgram_calculation_rules",
        sa.Column("rule_id", sa.String(length=200), primary_key=True),
        sa.Column("version", sa.String(length=80), primary_key=True),
        sa.Column("output_node_id", sa.String(length=256), nullable=False),
        sa.Column("tax_year", sa.Integer(), nullable=False),
        sa.Column("spec_json", sa.JSON(), nullable=False),
        sa.Column("source_ids", sa.JSON(), nullable=False),
        sa.Column("authority_uris", sa.JSON(), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_taxgram_calculation_rule_output_year",
        "taxgram_calculation_rules",
        ["output_node_id", "tax_year"],
    )
    op.create_table(
        "taxgram_calculation_rule_review_events",
        sa.Column("sequence", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.String(length=64), nullable=False, unique=True),
        sa.Column("rule_id", sa.String(length=200), nullable=False),
        sa.Column("version", sa.String(length=80), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("reviewer", sa.String(length=200), nullable=False),
        sa.Column("rationale", sa.String(length=4000), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["rule_id", "version"],
            ["taxgram_calculation_rules.rule_id", "taxgram_calculation_rules.version"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_taxgram_calculation_rule_review_time",
        "taxgram_calculation_rule_review_events",
        ["rule_id", "version", "sequence"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_taxgram_calculation_rule_review_time",
        table_name="taxgram_calculation_rule_review_events",
    )
    op.drop_table("taxgram_calculation_rule_review_events")
    op.drop_index(
        "ix_taxgram_calculation_rule_output_year",
        table_name="taxgram_calculation_rules",
    )
    op.drop_table("taxgram_calculation_rules")
