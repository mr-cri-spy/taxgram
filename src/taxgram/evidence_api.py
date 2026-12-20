"""Environment-gated evidence ingestion service factory.

This factory deliberately keeps taxpayer uploads disabled unless an operator explicitly
enables them and configures both a database and a private evidence storage directory.
"""
from __future__ import annotations

import os
from functools import lru_cache

from .evidence import FilesystemEvidenceVault
from .evidence_ingestion import TaxpayerEvidenceIngestion
from .evidence_persistence import SQLAlchemyEvidenceRepository
from .persistence import create_engine_from_url


class EvidenceUploadUnavailable(RuntimeError):
    """Raised when durable taxpayer evidence ingestion is not configured."""


@lru_cache(maxsize=1)
def get_evidence_ingestion() -> TaxpayerEvidenceIngestion:
    """Build the durable ingestion service only after explicit operator enablement."""
    enabled = os.environ.get("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", "false").strip().lower()
    if enabled != "true":
        raise EvidenceUploadUnavailable("taxpayer evidence uploads are disabled")
    database_url = os.environ.get("DATABASE_URL", "").strip()
    storage_root = os.environ.get("TAXGRAM_EVIDENCE_STORE", "").strip()
    if not database_url or not storage_root:
        raise EvidenceUploadUnavailable(
            "DATABASE_URL and TAXGRAM_EVIDENCE_STORE are required for evidence uploads"
        )
    engine = create_engine_from_url(database_url)
    vault = FilesystemEvidenceVault(storage_root)
    repository = SQLAlchemyEvidenceRepository(engine)
    return TaxpayerEvidenceIngestion(vault, repository)
