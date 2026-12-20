"""CLI to create a review-only tax-table candidate from a stored IRS extraction."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from .tax_table_ingest import parse_irs_tax_table_pages


def build_candidate(
    extraction_path: Path,
    *,
    source_id: str,
    tax_year: int,
    first_pdf_page: int,
    last_pdf_page: int,
) -> dict[str, Any]:
    raw = extraction_path.read_bytes()
    extraction_sha256 = hashlib.sha256(raw).hexdigest()
    payload = json.loads(raw)
    if payload.get("source_id") != source_id:
        raise ValueError("extraction sidecar source_id does not match the requested IRS source")
    source_sha256 = payload.get("source_sha256")
    if not isinstance(source_sha256, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", source_sha256):
        raise ValueError("extraction sidecar has no valid source SHA-256")
    extractor_version = payload.get("extractor_version")
    if not isinstance(extractor_version, str) or not extractor_version.strip():
        raise ValueError("extraction sidecar has no extractor version")
    if payload.get("status") != "text_extracted":
        raise ValueError(
            "source extraction is not fully text_extracted; OCR or extraction review is required"
        )
    pages = payload.get("pages")
    if not isinstance(pages, list):
        raise ValueError("extraction sidecar has no page list")
    selected = [
        page for page in pages
        if isinstance(page, dict)
        and isinstance(page.get("page_number"), int)
        and first_pdf_page <= page["page_number"] <= last_pdf_page
    ]
    expected_page_numbers = list(range(first_pdf_page, last_pdf_page + 1))
    actual_page_numbers = sorted(page["page_number"] for page in selected)
    if actual_page_numbers != expected_page_numbers:
        raise ValueError("extraction sidecar does not contain each requested PDF page exactly once")
    if any(not page.get("has_text") or not isinstance(page.get("text"), str) for page in selected):
        raise ValueError("one or more tax-table pages have no extracted text")
    rows = parse_irs_tax_table_pages(
        [page["text"] for page in selected],
        tax_year=tax_year,
        source_id=source_id,
    )
    return {
        "candidate_status": "parsed_not_reviewed",
        "tax_year": tax_year,
        "source_id": source_id,
        "source_sha256": source_sha256,
        "extraction_sha256": extraction_sha256,
        "extractor_version": extractor_version,
        "extraction_status": payload.get("status"),
        "pdf_page_range": [first_pdf_page, last_pdf_page],
        "row_count": len(rows),
        "rows": [
            {
                "row_id": row.row_id,
                "tax_year": row.tax_year,
                "filing_status": row.filing_status,
                "lower_bound": str(row.lower_bound),
                "upper_bound": str(row.upper_bound),
                "tax": str(row.tax),
                "source_id": row.source_id,
            }
            for row in rows
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Parse a stored IRS Form 1040 tax-table extraction into a review-only candidate."
    )
    parser.add_argument("--extraction-json", required=True, type=Path)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--tax-year", required=True, type=int)
    parser.add_argument("--first-pdf-page", type=int, default=69)
    parser.add_argument("--last-pdf-page", type=int, default=81)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.first_pdf_page <= 0 or args.last_pdf_page < args.first_pdf_page:
            raise ValueError("invalid PDF page range")
        candidate = build_candidate(
            args.extraction_json,
            source_id=args.source_id,
            tax_year=args.tax_year,
            first_pdf_page=args.first_pdf_page,
            last_pdf_page=args.last_pdf_page,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(candidate, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"tax table candidate not created: {exc}", file=sys.stderr)
        return 1
    print(
        f"Created {candidate['row_count']} candidate rows for tax year {args.tax_year}; "
        "status=parsed_not_reviewed. No source or rule was approved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
