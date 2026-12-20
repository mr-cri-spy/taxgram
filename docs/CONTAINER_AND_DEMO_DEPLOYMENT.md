# Container and Read-only Demo Deployment

## What this image contains

The multi-stage Docker build compiles the React workspace and packages it with the
FastAPI service. The API serves the static workspace from the same origin, so the UI
uses relative API paths and does not need a separate frontend host.

## Build locally

```bash
docker build -t taxgram:local .
docker run --rm -p 8000:8000 taxgram:local
```

Open `http://localhost:8000` and check `http://localhost:8000/health`.

## Render blueprint

`render.yaml` describes a free, Singapore-region, read-only demonstration web service.
It has automatic deployment disabled and does not provision a database or persistent
disk. The current source registry and graph candidate snapshot are in-memory; the demo
must not accept taxpayer documents or be used for filing, calculation or production
taxpayer workloads.

The blueprint is intentionally not deployed by this change. Select the intended Render
workspace and review resource creation before deploying it. A production deployment
requires a managed persistent database, encrypted object storage, configured OIDC
identity provider, durable audit logs, backups, secrets, security review and independent
tax-domain validation.

## Environment

- `PORT` is supplied by Render or defaults to 8000 locally.
- `TAXGRAM_FRONTEND_DIST` defaults to the repository's `frontend-dist` directory
  and is set to `/app/frontend-dist` in the image.
- OIDC-protected routes require `TAXGRAM_OIDC_ISSUER`,
  `TAXGRAM_OIDC_AUDIENCE` and `TAXGRAM_OIDC_JWKS_URL`. Do not deploy real taxpayer
  data routes until the identity provider also issues the required TaxGram claims.
