# Deployment guide — Render service + Neon Postgres

The existing local `.env` and local PostgreSQL data remain in place. The public demo backend is deployed as a Render free Docker web service using Neon Free PostgreSQL. Free tiers have limits and can change; do not use them for production student records without independent backups and a reviewed privacy plan.

## Current public deployment

- API: <https://drive2hire-api.onrender.com>
- Health: <https://drive2hire-api.onrender.com/health> — verified `status: ok`, `database: connected`.
- Readiness: <https://drive2hire-api.onrender.com/ready> — verified `ready: true`, `status: ok`, `database: connected`.
- Render Blueprint: `drive2hire-api`, free Docker service, readiness probe `/ready`.
- Database: Neon PostgreSQL on the `production` branch. The Render service holds its connection string as a secret; do not commit it or paste it into logs.
- The first request after inactivity may take 50 seconds or more while Render wakes the free instance. The extension still requires a separately configured release build, exact CORS origin and browser end-to-end verification before claiming extension-to-hosted integration.

## Expected free-tier behavior

Render's free Docker web service can issue an HTTPS `onrender.com` address; a purchased domain is unnecessary. The service spins down after inactivity and has monthly free-instance limits, so the first request after a quiet period can be slow. [Current Render limits](https://render.com/docs/free).

Neon's current Free plan advertises up to 1 GB per project and compute that scales to zero, subject to project quotas. Verify the dashboard's current allowances before creating a project. Free tiers do not provide unlimited compute, production backups or an availability guarantee. [Neon Free plan details](https://neon.com/faqs), [current plans](https://neon.com/pricing).

Gemini and optional Adzuna quotas/billing are independent; keep developer keys backend-only and daily limits enabled. No SMTP is needed for Google-only login. No student needs API keys or a Cloud project. App-store distribution and any paid hosting are separate choices requiring your approval.

## Files and commands

- `Dockerfile`: Python 3.12, backend dependencies, local Tesseract English OCR, non-root user. Start: `uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-access-log`.
- `render.yaml`: free web-service blueprint with secret placeholders only; it creates no database.
- `.env.example`: placeholders; copy values into provider secret settings, never commit real values.
- `deploy/compose.production.yaml` and Caddyfile: optional future self-hosted deployment; no public PostgreSQL port. This route requires a domain/server and is **not** the free provider-URL route.
- `/health`: process/database status; `/ready`: 503 until PostgreSQL and all schema tables are ready. Configure the host readiness check to `/ready`.

## Original setup sequence (already completed for the deployment above)

1. Create a Neon Free PostgreSQL project and retain its TLS connection string privately. Use `postgresql+psycopg://...?...sslmode=require`. Do not expose a local PostgreSQL port to the internet.
2. Run migrations against that **new** target database from a trusted terminal with `DATABASE_URL` set in that process: `python -m alembic upgrade head`. Do not replace the working local `.env`. Migrations do not migrate local student records to hosting automatically.
3. Create the Render Docker web service from this repository's Blueprint and set `DATABASE_URL`; `DB_CREATE_TABLES=false` is supplied by the Blueprint. The API can pass its health checks before extension CORS is configured. After creating the release extension copy, set `CORS_ORIGINS` to its exact `chrome-extension://ID` origin in Render. Never use wildcard credentialed CORS. Google sign-in remains disabled until its Web OAuth client and exact extension redirect are configured; add `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URIS` as backend secrets later. Optional Gemini variables are also backend-only.
4. Deploy, then check `/health` and `/ready` on the issued HTTPS URL. The blueprint intentionally requires explicit migration completion first.
5. Create a **separate release copy** of `extension`. In that copy, set `extension/shared/config.js` apiBaseUrl to the provider HTTPS origin and add `https://YOUR_SERVICE.onrender.com/*` to manifest host permissions. Keep the current local extension unchanged. All main sidebar/account/service-worker clients read this public configuration. Review any optional older options-page tools before release.
6. Configure the release Chrome ID's exact Google redirect and backend CORS; complete the two-Google-account tests in `google-only-setup.md`. Test real extension → HTTPS backend, resume upload, account restore and logout.
7. Keep one API worker while using the current process-local request limiter; a multi-worker deployment needs a shared rate-limit store. Monitor readiness, errors and database usage without logging tokens/resume bodies.
8. Establish backups and test restoration before treating this as production. `deploy/backup.sh` exports a private pg_dump for self-hosting; managed hosting needs a separately scheduled export/retention/encryption policy. Free restore history is not a full backup policy.

The HTTPS health and database-readiness checks are verified. Native Chrome extension-to-hosted API checks, OAuth, operational backups and production suitability remain unverified.

## Production separation and discovery worker update

The production Compose file now reads ../.env.production, not the working local .env. Copy deploy/.env.production.example to the project-root .env.production and fill it locally only after choosing an approved deployment target. The populated file is gitignored. Keep PostgreSQL internal; only the HTTPS proxy exposes ports. The worker reuses the backend image/configuration, runs `python -m backend.opportunity_worker`, exposes no port and does not inherit the API HTTP health probe. Run migrations against the target database before starting API/worker. This prepares continuous discovery on a running host; it does not make a sleeping free web tier an always-on worker.

Use `docker compose --env-file .env.production -f deploy/compose.production.yaml config --quiet` to validate without printing interpolated secrets. Do not run a plain config command into shared logs because it may expose resolved credentials. This self-hosted Compose example requires a hostname and is separate from the deployed provider-issued HTTPS service.
