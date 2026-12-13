# Drive2Hire

Drive2Hire is a Manifest V3 Chrome side-panel and FastAPI service for reviewing how well a candidate's claimed skills are supported by a resume, projects, public coding evidence, and a specific job description.

The readiness percentage is a transparent heuristic over the evidence available for the selected job. It is not a hiring recommendation, an employability prediction, or proof of technical mastery. Profile statements and interview answers remain self-reported; public repositories and coding activity are evidence signals, not definitive proficiency tests.

## What is included

- **Chrome extension:** Job, Company, Coding, Home, and Settings views; job-page extraction; privacy and analysis controls.
- **FastAPI backend:** authentication, job analysis, resume/profile and evidence workflows, coding integrations, coaching, and health/readiness endpoints.
- **Scoring:** deterministic evidence coverage and explainable gap priorities in `backend/routers/job.py` and `backend/services/gap_priority.py`.
- **Optional LLM:** Gemini can enrich job requirement extraction. Each returned requirement must include an exact quote from the job description. Provider errors or invalid output fall back to the local catalog/parser, with fallback status surfaced in the response.
- **Persistence:** PostgreSQL, SQLAlchemy models, and versioned Alembic migrations.
- **Evaluation:** pytest API/unit tests and a separate research evaluation toolkit. Research templates and synthetic tests are not study results.
- **Operations:** Docker image, local Compose configuration, a Render blueprint, and GitHub Actions pytest CI.

## Run locally

Requirements: Python 3.12+, PostgreSQL, and Google Chrome.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with a PostgreSQL `DATABASE_URL`, a sufficiently long `SESSION_SECRET`, and the Google OAuth values if using Google sign-in. Keep `.env` private; `.env.example` contains placeholders. The API loads the root `.env` and can fall back to `backend/.env`.

Create the database, then apply migrations and start the API:

```powershell
python -m alembic upgrade head
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) for process/database status and [http://127.0.0.1:8000/ready](http://127.0.0.1:8000/ready) for readiness. `/ready` returns success only after PostgreSQL and the migrated schema are available. API documentation is at `/docs`.

For the existing local development PostgreSQL cluster, `powershell -ExecutionPolicy Bypass -File scripts/run-verified-backend.ps1` starts the configured loopback cluster, applies migrations, and runs the API. It uses the repo's local runtime package cache; use the standard setup above on a clean checkout.

## Load the Chrome extension

1. Open `chrome://extensions` and enable **Developer mode**.
2. Choose **Load unpacked** and select this repository's `extension/` directory.
3. Pin **Drive2Hire Placement FocusBar** and open its side panel on a job page.

The checked-in extension configuration targets `http://127.0.0.1:8000`. Start the API first. A LinkedIn job search results page is not a single posting; open a specific job description before asking the extension to analyze it. Analysis is consent-gated. The local extension uses a development OAuth client ID; configure the matching client and extension ID before testing Google sign-in.

To enable optional Gemini extraction, set `GEMINI_API_KEY` and, if needed, `GEMINI_MODEL` in the ignored `.env`. Keep Gemini disabled when you do not want job descriptions or coaching answers sent to Google. Local extraction remains available without a key.

## Tests

```powershell
python -m pip install -r backend\requirements.txt pytest
python -m pytest -q
```

The root pytest configuration limits collection to `tests/`. Browser behavior checks are separate `.cjs` scripts and require their documented browser/test setup.

## Docker and deployment status

Build the API image with `docker build -t drive2hire-api .`. The container listens on port `8000`; configure a PostgreSQL `DATABASE_URL`, run `python -m alembic upgrade head` against the target database, then use `/ready` as the service readiness probe. The local `compose.yaml` provides the development stack.

**Public API demo:** [drive2hire-api.onrender.com](https://drive2hire-api.onrender.com). Its [`/health`](https://drive2hire-api.onrender.com/health) and [`/ready`](https://drive2hire-api.onrender.com/ready) endpoints were verified against the deployed Neon PostgreSQL database. Render's free service may sleep between requests. The Chrome extension has not yet been verified against this hosted API; see [deployment notes](docs/deployment.md) for the release setup and remaining checks.

## Project map

```text
backend/       FastAPI application, routers, services, database, migrations
extension/     Manifest V3 side panel and browser scripts
tests/         pytest suite and standalone browser behavior checks
evaluation/    metrics, benchmark, research protocol, blank study templates
docs/          architecture, API, privacy, development, and deployment notes
deploy/        optional production Compose and backup configuration
```
