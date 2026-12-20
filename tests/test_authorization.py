import pytest

from taxgram.authorization import (
    AuthenticatedPrincipal,
    AuthorizationError,
    TaxGramRole,
    require_role,
    require_taxpayer_scope,
    require_tenant_scope,
)


@pytest.fixture
def principal() -> AuthenticatedPrincipal:
    return AuthenticatedPrincipal(
        subject_id="user-1",
        tenant_id="tenant-a",
        taxpayer_ids=frozenset({"taxpayer-1"}),
        roles=frozenset({TaxGramRole.PREPARER, TaxGramRole.REVIEWER}),
    )


def test_principal_can_access_its_granted_tenant_and_taxpayer(
    principal: AuthenticatedPrincipal,
) -> None:
    require_tenant_scope(principal, "tenant-a")
    require_taxpayer_scope(principal, "tenant-a", "taxpayer-1")


def test_tenant_mismatch_is_denied(principal: AuthenticatedPrincipal) -> None:
    with pytest.raises(AuthorizationError):
        require_tenant_scope(principal, "tenant-b")


def test_taxpayer_without_explicit_grant_is_denied(
    principal: AuthenticatedPrincipal,
) -> None:
    with pytest.raises(AuthorizationError):
        require_taxpayer_scope(principal, "tenant-a", "taxpayer-2")


def test_cross_tenant_taxpayer_request_is_denied(
    principal: AuthenticatedPrincipal,
) -> None:
    with pytest.raises(AuthorizationError):
        require_taxpayer_scope(principal, "tenant-b", "taxpayer-1")


def test_role_must_be_explicitly_granted(principal: AuthenticatedPrincipal) -> None:
    require_role(principal, TaxGramRole.PREPARER)
    with pytest.raises(AuthorizationError):
        require_role(principal, TaxGramRole.TENANT_ADMIN)


def test_principal_rejects_blank_identity_and_tenant() -> None:
    with pytest.raises(ValueError):
        AuthenticatedPrincipal("", "tenant-a", frozenset(), frozenset())
    with pytest.raises(ValueError):
        AuthenticatedPrincipal("user-1", "", frozenset(), frozenset())


def test_principal_rejects_blank_taxpayer_grant() -> None:
    with pytest.raises(ValueError):
        AuthenticatedPrincipal(
            "user-1", "tenant-a", frozenset({""}), frozenset({TaxGramRole.TAXPAYER})
        )
