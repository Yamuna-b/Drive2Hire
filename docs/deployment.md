# Deployment preparation — no resources created

The existing local `.env` and local PostgreSQL data remain in place. No public deployment or paid resource has been created.

## Free demonstration option to review before choosing

Render's free Docker web service can issue an HTTPS `onrender.com` address; a purchased domain is unnecessary. Its free services sleep after 15 minutes of inactivity and share 750 free instance hours per workspace/month. Cold starts conflict with an always-instant sidebar experience. Render free PostgreSQL expires after 30 days, so it is unsuitable as the persistent project database. [Current Render limits](https://render.com/docs/free).

Neon is a separate possible managed PostgreSQL provider. Its October 2026 announcement gives 1 GB per free project, with compute/transfer quotas and limited restore history; verify the dashboard's current allowances before creating anything. Free tiers do not provide unlimited compute, production backups or an availability guarantee. [Neon free storage announcement](https://neon.com/blog/neon-free-plan-1-gb-per-project), [plans](https://neon.com/docs/introduction/plans).

Gemini and optional Adzuna quotas/billing are independent; keep developer keys backend-only and daily limits enabled. No SMTP is needed for Google-only login. No student needs API keys or a Cloud project. App-store distribution and any paid hosting are separate choices requiring your approval.

## Files and commands

- `Dockerfile`: Python 3.12, backend dependencies, local Tesseract English OCR, non-root user. Start: `uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-access-log`.
- `render.yaml`: free web-service blueprint with secret placeholders only; it creates no database.
- `.env.example`: placeholders; copy values into provider secret settings, never commit real values.
- `deploy/compose.production.yaml` and Caddyfile: optional future self-hosted deployment; no public PostgreSQL port. This route requires a domain/server and is **not** the free provider-URL route.
- `/health`: process/database status; `/ready`: 503 until PostgreSQL and all schema tables are ready. Configure the host readiness check to `/ready`.

## Manual steps after approving a provider

1. Create the selected free database; retain its TLS connection string privately. Use `postgresql+psycopg://...?...sslmode=require`. Do not expose a local PostgreSQL port to the internet.
2. Run migrations against that **new** target database from a trusted terminal with `DATABASE_URL` set in that process: `python -m alembic upgrade head`. Do not replace the working local `.env`. Migrations do not migrate local student records to hosting automatically.
3. Create the Docker web service from the repo. Set DATABASE_URL, DB_CREATE_TABLES=false, Google variables, CORS_ORIGINS, and optional Gemini variables as provider secrets. Set CORS to the exact release `chrome-extension://ID` and hosted preview origin. No wildcard credentialed CORS.
4. Deploy, then check `/health` and `/ready` on the issued HTTPS URL. The blueprint intentionally requires explicit migration completion first.
5. Create a **separate release copy** of `extension`. In that copy, set `extension/shared/config.js` apiBaseUrl to the provider HTTPS origin and add `https://YOUR_SERVICE.onrender.com/*` to manifest host permissions. Keep the current local extension unchanged. All main sidebar/account/service-worker clients read this public configuration. Review any optional older options-page tools before release.
6. Configure the release Chrome ID's exact Google redirect and backend CORS; complete the two-Google-account tests in `google-only-setup.md`. Test real extension → HTTPS backend, resume upload, account restore and logout.
7. Keep one API worker while using the current process-local request limiter; a multi-worker deployment needs a shared rate-limit store. Monitor readiness, errors and database usage without logging tokens/resume bodies.
8. Establish backups and test restoration before treating this as production. `deploy/backup.sh` exports a private pg_dump for self-hosting; managed hosting needs a separately scheduled export/retention/encryption policy. Free restore history is not a full backup policy.

Public deployment remains **unverified** until all HTTPS and native extension checks pass.

## Production separation and discovery worker update

The production Compose file now reads ../.env.production, not the working local .env. Copy deploy/.env.production.example to the project-root .env.production and fill it locally only after choosing an approved deployment target. The populated file is gitignored. Keep PostgreSQL internal; only the HTTPS proxy exposes ports. The worker reuses the backend image/configuration, runs `python -m backend.opportunity_worker`, exposes no port and does not inherit the API HTTP health probe. Run migrations against the target database before starting API/worker. This prepares continuous discovery on a running host; it does not make a sleeping free web tier an always-on worker.

Use `docker compose --env-file .env.production -f deploy/compose.production.yaml config --quiet` to validate without printing interpolated secrets. Do not run a plain config command into shared logs because it may expose resolved credentials. Resources, provider accounts and deployment have not been created by this file update. This self-hosted Compose example requires an approved hostname; the separate provider-issued HTTPS path still requires provider selection, account access, cost/limit review and endpoint testing.
