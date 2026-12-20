from fastapi.testclient import TestClient

from taxgram.api import app
from taxgram.auth_dependencies import require_authenticated_principal
from taxgram.authorization import AuthenticatedPrincipal, TaxGramRole


def test_security_identity_endpoint_requires_bearer_token() -> None:
    response = TestClient(app).get("/v1/security/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_security_identity_endpoint_uses_verified_principal_dependency() -> None:
    principal = AuthenticatedPrincipal(
        subject_id="user-1",
        tenant_id="tenant-a",
        taxpayer_ids=frozenset({"taxpayer-1", "taxpayer-2"}),
        roles=frozenset({TaxGramRole.PREPARER, TaxGramRole.REVIEWER}),
    )
    app.dependency_overrides[require_authenticated_principal] = lambda: principal
    try:
        response = TestClient(app).get("/v1/security/me")
    finally:
        app.dependency_overrides.pop(require_authenticated_principal, None)

    assert response.status_code == 200
    assert response.json() == {
        "authenticated": True,
        "subject_id": "user-1",
        "tenant_id": "tenant-a",
        "roles": ["preparer", "reviewer"],
        "taxpayer_access_count": 2,
    }
