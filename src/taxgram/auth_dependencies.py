"""FastAPI dependencies for authenticated TaxGram API routes."""
from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .authn import (
    AuthenticationConfigurationError,
    IdentityProviderUnavailable,
    TokenAuthenticationError,
    get_oidc_authenticator,
)
from .authorization import AuthenticatedPrincipal

_bearer = HTTPBearer(auto_error=False)


def require_authenticated_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AuthenticatedPrincipal:
    """Require a verified OIDC bearer token; fail closed when auth is not configured."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Bearer authentication is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return get_oidc_authenticator().authenticate(credentials.credentials)
    except AuthenticationConfigurationError as exc:
        raise HTTPException(status_code=503, detail="TaxGram authentication is not configured") from exc
    except IdentityProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail="TaxGram identity provider is unavailable") from exc
    except TokenAuthenticationError as exc:
        raise HTTPException(
            status_code=401,
            detail="Bearer token is invalid or does not grant TaxGram access",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
