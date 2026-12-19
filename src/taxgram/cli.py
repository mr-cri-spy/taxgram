"""Command-line entry point for retrieving the registered 2025 IRS source set."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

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
    store_root = Path(os.environ.get("TAXGRAM_SOURCE_STORE", "./data/irs-source-documents"))
    engine = create_engine_from_url(database_url)
    repository = SQLAlchemySourceRepository(engine)
    fetcher = OfficialSourceFetcher(FilesystemSourceDocumentStore(store_root))
    results = IRSBatchIngestion(repository, fetcher).retrieve(candidate_irs_sources_2025())
    print(json.dumps([asdict(result) for result in results], indent=2))
    failures = sum(result.status != "retrieved" for result in results)
    print(f"Retrieved {len(results) - failures}/{len(results)} candidate IRS PDFs; none were approved.")
    engine.dispose()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
