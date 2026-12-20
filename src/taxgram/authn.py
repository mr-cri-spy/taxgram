"""OIDC/JWKS-backed bearer authentication for TaxGram APIs.

The identity provider must issue RS256 access tokens containing the documented TaxGram
tenant_id, taxpayer_ids and roles claims. Resource identifiers from request bodies or
query parameters must never be used to construct an authenticated principal.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Protocol
from urllib.parse import urlparse

import jwt
from jwt import PyJWKClient

from .authorization import AuthenticatedPrincipal, TaxGramRole


class AuthenticationConfigurationError(RuntimeError):
    """Raised when OIDC authentication is not safely configured."""


class TokenAuthenticationError(ValueError):
    """Raised when a bearer token is invalid or lacks required TaxGram claims."""


class IdentityProviderUnavailable(RuntimeError):
    """Raised when the configured OIDC provider cannot be reached."""


class SigningKeyResolver(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> Any: ...


@dataclass(frozen=True, slots=True)
class OIDCAuthConfig:
    issuer: str
    audience: str
    jwks_url: str

    def __post_init__(self) -> None:
        if not self.issuer.strip() or not self.audience.strip():
            raise AuthenticationConfigurationError("OIDC issuer and audience are required")
        issuer_parsed = urlparse(self.issuer)
        if issuer_parsed.scheme != "https" or not issuer_parsed.hostname:
            raise AuthenticationConfigurationError("OIDC issuer must use HTTPS")
        parsed = urlparse(self.jwks_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise AuthenticationConfigurationError("OIDC JWKS URL must use HTTPS")

    @classmethod
    def from_env(cls) -> "OIDCAuthConfig":
        issuer = os.environ.get("TAXGRAM_OIDC_ISSUER", "").strip()
        audience = os.environ.get("TAXGRAM_OIDC_AUDIENCE", "").strip()
        jwks_url = os.environ.get("TAXGRAM_OIDC_JWKS_URL", "").strip()
        if not issuer or not audience or not jwks_url:
            raise AuthenticationConfigurationError(
                "TAXGRAM_OIDC_ISSUER, TAXGRAM_OIDC_AUDIENCE and "
                "TAXGRAM_OIDC_JWKS_URL must all be configured"
            )
        return cls(issuer=issuer, audience=audience, jwks_url=jwks_url)


class OIDCAuthenticator:
    """Verify RS256 JWT signatures and map verified claims to explicit TaxGram grants."""

    def __init__(self, config: OIDCAuthConfig, key_resolver: SigningKeyResolver | None = None) -> None:
        self.config = config
        self.key_resolver = key_resolver or PyJWKClient(
            config.jwks_url, cache_keys=True, timeout=5, lifespan=300
        )

    def authenticate(self, token: str) -> AuthenticatedPrincipal:
        if not token or len(token) > 16_384:
            raise TokenAuthenticationError("bearer token is empty or exceeds the size limit")
        try:
            signing_key = self.key_resolver.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                issuer=self.config.issuer,
                audience=self.config.audience,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
                leeway=30,
            )
            subject = claims.get("sub")
            tenant_id = claims.get("tenant_id")
            taxpayer_ids = claims.get("taxpayer_ids", [])
            role_values = claims.get("roles", [])
            if not isinstance(subject, str) or not subject.strip():
                raise TokenAuthenticationError("token subject is missing")
            if not isinstance(tenant_id, str) or not tenant_id.strip():
                raise TokenAuthenticationError("token tenant_id claim is missing")
            if not isinstance(taxpayer_ids, list) or any(
                not isinstance(value, str) or not value.strip() for value in taxpayer_ids
            ):
                raise TokenAuthenticationError("token taxpayer_ids claim must be a list of nonblank strings")
            if not isinstance(role_values, list) or any(
                not isinstance(value, str) for value in role_values
            ):
                raise TokenAuthenticationError("token roles claim must be a list of strings")
            try:
                roles = frozenset(TaxGramRole(value) for value in role_values)
            except ValueError as exc:
                raise TokenAuthenticationError("token contains an unknown TaxGram role") from exc
            return AuthenticatedPrincipal(
                subject_id=subject,
                tenant_id=tenant_id,
                taxpayer_ids=frozenset(taxpayer_ids),
                roles=roles,
            )
        except TokenAuthenticationError:
            raise
        except jwt.PyJWKClientConnectionError as exc:
            raise IdentityProviderUnavailable("OIDC JWKS endpoint is unavailable") from exc
        except (jwt.PyJWTError, TypeError, ValueError, KeyError) as exc:
            raise TokenAuthenticationError("bearer token validation failed") from exc


@lru_cache(maxsize=1)
def get_oidc_authenticator() -> OIDCAuthenticator:
    """Cache the JWKS client so key-set caching is effective across API requests."""
    return OIDCAuthenticator(OIDCAuthConfig.from_env())
