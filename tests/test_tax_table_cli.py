import json
from pathlib import Path

import pytest

from taxgram.tax_table_cli import build_candidate


def _sidecar() -> dict:
    lines = []
    for index in range(2000):
        lower = index * 50
        upper = lower + 50
        single = max(0, index * 6 - 235)
        lines.append(
            f"{lower:,} {upper:,} {single:,} {single + 10:,} "
            f"{single + 20:,} {single + 30:,}"
        )
    pages = []
    cursor = 0
    for page_number in range(69, 82):
        chunk = lines[cursor:cursor + 154]
        cursor += len(chunk)
        pages.append({
            "page_number": page_number,
            "text": "\n".join(chunk),
            "has_text": True,
        })
    return {
        "source_id": "irs:form1040-instructions:2025:v1",
        "source_sha256": "a" * 64,
        "extractor_version": "pypdf-layout-v1",
        "status": "text_extracted",
        "page_count": 126,
        "pages": pages,
    }


def test_build_candidate_preserves_source_and_extraction_hashes(tmp_path: Path) -> None:
    sidecar = tmp_path / "extraction.json"
    sidecar.write_text(json.dumps(_sidecar()), encoding="utf-8")

    candidate = build_candidate(
        sidecar,
        source_id="irs:form1040-instructions:2025:v1",
        tax_year=2025,
        first_pdf_page=69,
        last_pdf_page=81,
    )

    assert candidate["candidate_status"] == "parsed_not_reviewed"
    assert candidate["row_count"] == 8000
    assert candidate["source_sha256"] == "a" * 64
    assert len(candidate["extraction_sha256"]) == 64
    assert candidate["pdf_page_range"] == [69, 81]


def test_build_candidate_rejects_partial_ocr_extraction(tmp_path: Path) -> None:
    sidecar = tmp_path / "partial.json"
    payload = _sidecar()
    payload["status"] = "partial_ocr_required"
    sidecar.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="not fully text_extracted"):
        build_candidate(
            sidecar,
            source_id="irs:form1040-instructions:2025:v1",
            tax_year=2025,
            first_pdf_page=69,
            last_pdf_page=81,
        )


def test_build_candidate_rejects_wrong_source_identity(tmp_path: Path) -> None:
    sidecar = tmp_path / "wrong-source.json"
    payload = _sidecar()
    payload["source_id"] = "irs:other-document:2025:v1"
    sidecar.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="source_id does not match"):
        build_candidate(
            sidecar,
            source_id="irs:form1040-instructions:2025:v1",
            tax_year=2025,
            first_pdf_page=69,
            last_pdf_page=81,
        )
