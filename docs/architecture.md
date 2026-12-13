# Drive2Hire architecture

The Manifest V3 extension reads the active job page on explicit Analyze action with affirmative consent. A background service worker passes selected page and candidate evidence to FastAPI. Local rules and a maintained skills catalogue extract requirements; no LLM is configured. Findings carry source, timestamp and analyzer version. Tab/navigation changes invalidate current analysis and a generation guard rejects superseded responses.

The readiness heuristic is `clamp(round(100*(matched+0.5*weak)/max(1,N)),15,95)`. Four labels describe rule-based evidence support, not independently verified competence. Multiple sources may repeat the same claim. The English questionnaire measures role preferences, not technical proficiency.

Persistence uses synchronous SQLAlchemy with the psycopg driver. Alembic versions the schema. `/health` reports liveness and database state; `/ready` returns 503 unless persistence is ready. `DB_CREATE_TABLES=true` is an explicit development convenience, not the deployment migration mechanism.

Google access tokens are checked for the configured OAuth client audience and verified email. Login creates/retrieves an account and issues a one-hour opaque session; only its SHA-256 hash is persisted. Protected Q&A, coding-session, application and gap-analysis routes validate ownership through the authenticated account. Legacy user selectors are accepted only when they match that account. Logout revokes the current session.

Chrome local storage contains profile/resume/selected evidence and local saved jobs; Chrome session storage holds current analysis and the backend token. Backend saved records are a separate path. The UI does not automatically synchronise local saved jobs into PostgreSQL. Account export/deletion and browser-local export/deletion are separate controls. See privacy.md.

Public coding APIs and company search snippets are external sources with availability and provenance limits. Company snippets are not verified company facts. Load-unpacked distribution, a live job-site acceptance matrix, hosted HTTPS, production rate limiting, backup retention and formal user/evaluation studies remain outstanding.
