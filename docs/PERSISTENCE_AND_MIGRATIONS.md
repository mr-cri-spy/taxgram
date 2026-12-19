# Persistence and Migrations

## Initial database slice

The first SQLAlchemy Core schema persists IRS source metadata and append-only source-review events:

- `taxgram_source_records`: source identity, title, canonical URI, category, tax-year applicability, publication/revision/retrieval dates, SHA-256, extraction state, verification state and supersession pointer.
- `taxgram_source_review_events`: ordered immutable review events, reviewer, rationale and timezone-aware recorded timestamp.

The repository locks the source row during review transitions, validates the state machine and preserves event insertion order independently of caller-supplied event IDs.

## Migration commands

Set `DATABASE_URL` in the deployment environment; never commit credentials.

```bash
alembic upgrade head
alembic current
alembic downgrade -1
```

SQLite in-memory tests exercise repository semantics. PostgreSQL is the intended transactional store. Production deployment still requires managed credentials, TLS, backups, retention policy, monitoring and restore tests.
