"""Explicit tenant/taxpayer authorization policy primitives.

Authentication adapters must construct these principals from verified identity claims.
Never build a principal from tenant or taxpayer IDs supplied by an HTTP request.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class AuthorizationError(PermissionError):
    """Raised when a verified principal is outside the requested access scope."""


class TaxGramRole(StrEnum):
    TAXPAYER = "taxpayer"
    PREPARER = "preparer"
    REVIEWER = "reviewer"
    TENANT_ADMIN = "tenant_admin"


@dataclass(frozen=True, slots=True)
class AuthenticatedPrincipal:
    """Identity and resource grants established by a trusted authentication adapter."""

    subject_id: str
    tenant_id: str
    taxpayer_ids: frozenset[str]
    roles: frozenset[TaxGramRole]

    def __post_init__(self) -> None:
        if not self.subject_id.strip() or not self.tenant_id.strip():
            raise ValueError("principal subject_id and tenant_id are required")
        if any(not item.strip() for item in self.taxpayer_ids):
            raise ValueError("taxpayer grants must not contain blank identifiers")


def require_tenant_scope(principal: AuthenticatedPrincipal, tenant_id: str) -> None:
    """Require the resource tenant to match the tenant in verified identity claims."""
    if not tenant_id or principal.tenant_id != tenant_id:
        raise AuthorizationError("principal is not authorized for this tenant")


def require_taxpayer_scope(
    principal: AuthenticatedPrincipal, tenant_id: str, taxpayer_id: str
) -> None:
    """Require both tenant equality and an explicit taxpayer grant."""
    require_tenant_scope(principal, tenant_id)
    if not taxpayer_id or taxpayer_id not in principal.taxpayer_ids:
        raise AuthorizationError("principal is not authorized for this taxpayer")


def require_role(principal: AuthenticatedPrincipal, role: TaxGramRole) -> None:
    """Require an explicit role grant; tenant membership alone grants no role."""
    if role not in principal.roles:
        raise AuthorizationError(f"principal lacks required role: {role.value}")
