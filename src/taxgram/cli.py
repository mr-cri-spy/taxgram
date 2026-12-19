"""Command-line entry point for retrieving and extracting the 2025 IRS source set."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from .extraction import FilesystemExtractionStore, PDFTextExtractor
from .ingestion import IRSBatchIngestion
from .persistence import SQLAlchemySourceRepository, create_engine_from_url
from .source_catalog import candidate_irs_sources_2025
from .source_fetch import OfficialSourceFetcher
from .source_store import FilesystemSourceDocumentStore


def main() -> int:
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        print("DATABASE_URL is required. Run Alembic migrations before ingestion.", file=sys.stderr)
        return 2
    source_root = Path(os.environ.get("TAXGRAM_SOURCE_STORE", "./data/irs-source-documents"))
    extraction_root = Path(os.environ.get("TAXGRAM_EXTRACTION_STORE", "./data/irs-extractions"))
    engine = create_engine_from_url(database_url)
    repository = SQLAlchemySourceRepository(engine)
    fetcher = OfficialSourceFetcher(FilesystemSourceDocumentStore(source_root))
    ingestion = IRSBatchIngestion(
        repository,
        fetcher,
        PDFTextExtractor(),
        FilesystemExtractionStore(extraction_root),
    )
    results = ingestion.retrieve(candidate_irs_sources_2025())
    print(json.dumps([asdict(result) for result in results], indent=2))
    retrieval_failures = sum(result.status != "retrieved" for result in results)
    extraction_failures = sum(result.extraction_status == "failed" for result in results)
    ocr_required = sum(result.extraction_status in {"needs_ocr", "partial_ocr_required"} for result in results)
    print(
        f"Retrieved {len(results) - retrieval_failures}/{len(results)} PDFs; "
        f"{len(results) - retrieval_failures - extraction_failures}/{len(results)} extraction attempts completed; "
        f"{ocr_required} require OCR review. No source was approved."
    )
    engine.dispose()
    return 1 if retrieval_failures or extraction_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
