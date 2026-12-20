from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from taxgram.authn import (
    AuthenticationConfigurationError,
    OIDCAuthConfig,
    OIDCAuthenticator,
    TokenAuthenticationError,
)
from taxgram.authorization import TaxGramRole


class FakeSigningKeyResolver:
    def __init__(self, public_key: object) -> None:
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token: str) -> SimpleNamespace:
        return SimpleNamespace(key=self.public_key)


@pytest.fixture
def key_pair() -> tuple[object, object]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


@pytest.fixture
def authenticator(key_pair: tuple[object, object]) -> OIDCAuthenticator:
    _, public_key = key_pair
    config = OIDCAuthConfig(
        issuer="https://identity.example.test/",
        audience="taxgram-api",
        jwks_url="https://identity.example.test/.well-known/jwks.json",
    )
    return OIDCAuthenticator(config, FakeSigningKeyResolver(public_key))


def issue_token(
    private_key: object,
    *,
    overrides: dict[str, object] | None = None,
) -> str:
    now = datetime.now(UTC)
    claims: dict[str, object] = {
        "iss": "https://identity.example.test/",
        "aud": "taxgram-api",
        "sub": "user-123",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "tenant_id": "tenant-a",
        "taxpayer_ids": ["taxpayer-1"],
        "roles": ["preparer", "reviewer"],
    }
    claims.update(overrides or {})
    return jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "test-key"})


def test_valid_oidc_token_maps_only_verified_claims_to_principal(
    authenticator: OIDCAuthenticator,
    key_pair: tuple[object, object],
) -> None:
    private_key, _ = key_pair
    principal = authenticator.authenticate(issue_token(private_key))
    assert principal.subject_id == "user-123"
    assert principal.tenant_id == "tenant-a"
    assert principal.taxpayer_ids == frozenset({"taxpayer-1"})
    assert principal.roles == frozenset({TaxGramRole.PREPARER, TaxGramRole.REVIEWER})


@pytest.mark.parametrize(
    "overrides",
    [
        {"iss": "https://attacker.example.test/"},
        {"aud": "different-api"},
        {"tenant_id": ""},
        {"taxpayer_ids": "taxpayer-1"},
        {"taxpayer_ids": [""]},
        {"roles": ["tenant_admin", "superuser"]},
    ],
)
def test_invalid_identity_claims_are_rejected(
    authenticator: OIDCAuthenticator,
    key_pair: tuple[object, object],
    overrides: dict[str, object],
) -> None:
    private_key, _ = key_pair
    with pytest.raises(TokenAuthenticationError):
        authenticator.authenticate(issue_token(private_key, overrides=overrides))


def test_expired_token_is_rejected(
    authenticator: OIDCAuthenticator,
    key_pair: tuple[object, object],
) -> None:
    private_key, _ = key_pair
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "iss": "https://identity.example.test/",
            "aud": "taxgram-api",
            "sub": "user-123",
            "iat": now - timedelta(hours=2),
            "exp": now - timedelta(hours=1),
            "tenant_id": "tenant-a",
            "taxpayer_ids": ["taxpayer-1"],
            "roles": ["preparer"],
        },
        private_key,
        algorithm="RS256",
    )
    with pytest.raises(TokenAuthenticationError):
        authenticator.authenticate(token)


def test_unsigned_or_wrong_algorithm_token_is_rejected(
    authenticator: OIDCAuthenticator,
) -> None:
    token = jwt.encode(
        {
            "iss": "https://identity.example.test/",
            "aud": "taxgram-api",
            "sub": "user-123",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
            "tenant_id": "tenant-a",
            "taxpayer_ids": [],
            "roles": [],
        },
        key="",
        algorithm="none",
    )
    with pytest.raises(TokenAuthenticationError):
        authenticator.authenticate(token)


def test_jwks_endpoint_must_use_https() -> None:
    with pytest.raises(AuthenticationConfigurationError):
        OIDCAuthConfig(
            issuer="https://identity.example.test/",
            audience="taxgram-api",
            jwks_url="http://identity.example.test/jwks",
        )
