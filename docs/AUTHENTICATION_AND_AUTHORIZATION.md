# TaxGram Authentication and Authorization

## OIDC access-token contract

TaxGram's protected API routes accept bearer access tokens signed with RS256. Configure:

- `TAXGRAM_OIDC_ISSUER`: exact issuer URL expected in the token's `iss` claim.
- `TAXGRAM_OIDC_AUDIENCE`: API audience expected in the token's `aud` claim.
- `TAXGRAM_OIDC_JWKS_URL`: HTTPS URL of the identity provider's JSON Web Key Set.

The verifier requires `exp`, `iat`, `iss`, `aud` and `sub`, validates the signature using the issuer's JWKS, pins the accepted algorithm to RS256, and applies a 30-second clock-skew allowance. JWKS retrieval is cached. Tokens with malformed tenant/taxpayer/role claims or unknown roles are rejected.

The identity provider must issue these additional claims:

- `tenant_id`: one nonblank tenant identifier.
- `taxpayer_ids`: an array of taxpayer identifiers explicitly granted to the subject.
- `roles`: an array containing only `taxpayer`, `preparer`, `reviewer` and/or `tenant_admin`.

The application must map these claims from a trusted identity-provider authorization policy. Do not allow users to self-assign tenant, taxpayer or role claims.

## API probe

`GET /v1/security/me` requires a verified bearer token and returns the subject, tenant, role grants and count of taxpayer grants. It intentionally does not return the taxpayer identifiers.

If OIDC settings are absent, protected routes fail closed with HTTP 503. Missing or invalid bearer tokens receive HTTP 401. Public IRS-source catalogue and graph-candidate endpoints remain public because they contain no taxpayer records.

## Authorization requirements for future data routes

Every taxpayer document, fact candidate, review event, calculation run and generated return endpoint must:

1. Obtain the principal from `require_authenticated_principal`.
2. Resolve tenant and taxpayer scope from server-side resource records, not from client-supplied identifiers alone.
3. Call `require_taxpayer_scope(principal, resource.tenant_id, resource.taxpayer_id)` before reading or mutating the resource.
4. Enforce the required role independently of tenant membership.
5. Scope database queries by tenant and taxpayer, and add database-level row-level security as defense in depth.
6. Audit subject, tenant, taxpayer resource, action, decision, timestamp and request correlation ID without logging taxpayer secrets or document contents.

## Current security boundary

The OIDC verifier and FastAPI dependency are implemented, and `/v1/security/me` demonstrates protected-route integration. Existing taxpayer evidence repositories are not yet exposed as authenticated HTTP routes; the evidence storage layer still requires secure service integration. This is not a production security certification. Before real taxpayer documents are accepted, complete identity-provider configuration, authorization on every data route, database tenant isolation, encrypted object/database storage, key management, malware scanning, audit retention, backup/restore testing and independent security review.
