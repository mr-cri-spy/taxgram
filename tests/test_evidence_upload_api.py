from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

import taxgram.api as api
from taxgram.auth_dependencies import require_authenticated_principal
from taxgram.authorization import AuthenticatedPrincipal, TaxGramRole


def principal(
    *,
    taxpayer_ids: frozenset[str] = frozenset({"taxpayer-1"}),
    roles: frozenset[TaxGramRole] = frozenset({TaxGramRole.PREPARER}),
) -> AuthenticatedPrincipal:
    return AuthenticatedPrincipal(
        subject_id="preparer-1",
        tenant_id="tenant-a",
        taxpayer_ids=taxpayer_ids,
        roles=roles,
    )


def post_upload() -> object:
    return TestClient(api.app).post(
        "/v1/taxpayers/taxpayer-1/evidence",
        data={"tax_year": "2025", "document_type": "W2"},
        files={"file": ("w2.pdf", b"%PDF-test", "application/pdf")},
    )


def test_evidence_upload_is_disabled_by_default(monkeypatch) -> None:
    monkeypatch.delenv("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", raising=False)
    api.app.dependency_overrides[require_authenticated_principal] = lambda: principal()
    try:
        response = post_upload()
    finally:
        api.app.dependency_overrides.pop(require_authenticated_principal, None)
    assert response.status_code == 503


def test_evidence_upload_denies_taxpayer_without_explicit_grant(monkeypatch) -> None:
    monkeypatch.setenv("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", "true")
    api.app.dependency_overrides[require_authenticated_principal] = lambda: principal(
        taxpayer_ids=frozenset()
    )
    try:
        response = post_upload()
    finally:
        api.app.dependency_overrides.pop(require_authenticated_principal, None)
    assert response.status_code == 403


def test_evidence_upload_denies_reviewer_only_role(monkeypatch) -> None:
    monkeypatch.setenv("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", "true")
    api.app.dependency_overrides[require_authenticated_principal] = lambda: principal(
        roles=frozenset({TaxGramRole.REVIEWER})
    )
    try:
        response = post_upload()
    finally:
        api.app.dependency_overrides.pop(require_authenticated_principal, None)
    assert response.status_code == 403


def test_evidence_upload_requires_durable_database_and_storage(monkeypatch) -> None:
    monkeypatch.setenv("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", "true")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TAXGRAM_EVIDENCE_STORE", raising=False)
    api.get_evidence_ingestion.cache_clear()
    api.app.dependency_overrides[require_authenticated_principal] = lambda: principal()
    try:
        response = post_upload()
    finally:
        api.app.dependency_overrides.pop(require_authenticated_principal, None)
        api.get_evidence_ingestion.cache_clear()
    assert response.status_code == 503


def test_evidence_upload_uses_principal_tenant_and_returns_review_required_metadata(
    monkeypatch,
) -> None:
    monkeypatch.setenv("TAXGRAM_EVIDENCE_UPLOAD_ENABLED", "true")
    captured: dict[str, object] = {}

    class FakeIngestion:
        def ingest_pdf(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                document=SimpleNamespace(
                    evidence_id="evidence-123",
                    tax_year=2025,
                    document_type="W2",
                    sha256="a" * 64,
                    status=SimpleNamespace(value="text_extracted"),
                ),
                page_count=2,
                extracted_text_pages=2,
            )

    monkeypatch.setattr(api, "get_evidence_ingestion", lambda: FakeIngestion())
    api.app.dependency_overrides[require_authenticated_principal] = lambda: principal()
    try:
        response = post_upload()
    finally:
        api.app.dependency_overrides.pop(require_authenticated_principal, None)

    assert response.status_code == 200
    assert captured["tenant_id"] == "tenant-a"
    assert captured["taxpayer_id"] == "taxpayer-1"
    assert captured["content"] == b"%PDF-test"
    assert response.json()["review_required"] is True
    assert response.json()["fact_extraction_performed"] is False
