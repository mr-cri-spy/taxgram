# Persistence and Migrations

## Database tables

The SQLAlchemy Core schema persists:

- taxgram_source_records: source identity, title, canonical URI, category, tax-year applicability, publication/revision/retrieval dates, PDF SHA-256, extraction state, verification state and supersession pointer.
- taxgram_source_review_events: ordered immutable review events, reviewer, rationale and timezone-aware recorded timestamp.
- taxgram_source_extraction_runs: immutable extraction artifacts linked to a source, including source PDF hash, extracted JSON hash, storage key, page count, text character count, extraction state, extractor version and extraction timestamp.

Retrieval and extraction metadata updates do not approve the source. Review events remain a separate, append-only governance path.

## Migration commands

Set DATABASE_URL in the deployment environment; never commit credentials.

```bash
alembic upgrade head
alembic current
alembic downgrade -1
```

Migration 0001 creates the source registry and review events. Migration 0002 adds append-only page-level extraction runs.

SQLite in-memory tests exercise repository semantics. PostgreSQL is the intended transactional store. Production deployment still requires managed credentials, TLS, backups, retention policy, monitoring and restore tests.
