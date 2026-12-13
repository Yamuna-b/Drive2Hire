from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from fastapi.responses import JSONResponse
import os
import time
import uuid
from hashlib import sha256
from backend.services.request_limits import BurstLimiter
from backend.security import request_limit_identity
from starlette.concurrency import run_in_threadpool

_analysis_limits = BurstLimiter()

from backend.db.database import engine
from backend.db.init_db import init_db
from backend.routers import account
from backend.routers import (
    job, resume, company, coding, qa,
    coding_session, gap_analysis, application_tracking, github, auth, practice
)

app = FastAPI(title="Placement FocusBar Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[v.strip() for v in os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000").split(",") if v.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    app.state.db_ready = await init_db()


@app.get("/health")
async def health_check():
    if not engine:
        return {"status": "ok", "database": "not_configured"}

    db_status = "disconnected"
    app.state.db_ready = await init_db()
    if app.state.db_ready:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception:
            db_status = "error"
    return {"status": "ok", "database": db_status}


@app.get("/ready")
async def readiness():
    state = await health_check()
    ready = state["database"] == "connected"
    return JSONResponse({"ready": ready, **state}, status_code=200 if ready else 503)

@app.middleware("http")
async def request_metrics(request, call_next):
    started = time.perf_counter()
    if request.method == 'POST' and request.url.path.startswith('/auth/'):
        key='auth:'+ (request.client.host if request.client else 'unknown')
        allowed,retry=_analysis_limits.allow(key,10)
        if not allowed:
            return JSONResponse({'detail':'Too many sign-in attempts. Please wait.'},status_code=429,headers={'Retry-After':str(retry)})
    if request.method == 'POST' and (request.url.path.startswith(('/learning/','/opportunities/','/github/private/')) or request.url.path in {'/job/analyse','/job/requirements','/job/details','/practice/coach','/coach/questions','/coach/recommendations','/progress/sync','/github/analyse','/company/from-page','/taxonomy/resolve','/practice/interview/start','/practice/interview/grade','/practice/transcribe'}):
        # Tokens remain opaque; neither credentials nor request bodies are logged.
        identity = await run_in_threadpool(request_limit_identity,request.headers.get('authorization'),request.client.host if request.client else 'unknown')
        key = sha256(identity.encode()).hexdigest()
        allowed, retry = _analysis_limits.allow(key, max(1,int(os.getenv('ANALYSIS_REQUESTS_PER_MINUTE','60'))))
        # An IP ceiling also stops callers bypassing protection with random tokens.
        ip_allowed, ip_retry = _analysis_limits.allow('ip:'+ (request.client.host if request.client else 'unknown'),max(1,int(os.getenv('ANALYSIS_IP_REQUESTS_PER_MINUTE','180'))))
        if not allowed or not ip_allowed:
            retry = max(retry,ip_retry)
            return JSONResponse({'detail':'Too many analysis requests. Please wait before retrying.'},status_code=429,headers={'Retry-After':str(retry),'X-Request-ID':str(uuid.uuid4())})
    response = await call_next(request)
    response.headers["X-Request-ID"] = str(uuid.uuid4())
    response.headers["Server-Timing"] = f"api;dur={(time.perf_counter()-started)*1000:.3f}"
    return response


from fastapi.responses import HTMLResponse


@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Drive2Hire - Backend Server</title>
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                background: #0f172a;
                color: #f8fafc;
                margin: 0;
                padding: 40px 20px;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 80vh;
            }
            .card {
                background: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                max-width: 650px;
                width: 100%;
                padding: 32px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.3);
            }
            .badge {
                display: inline-block;
                background: #065f46;
                color: #34d399;
                font-weight: 600;
                font-size: 12px;
                padding: 4px 10px;
                border-radius: 9999px;
                margin-bottom: 16px;
            }
            h1 {
                font-size: 24px;
                margin: 0 0 10px 0;
                color: #ffffff;
            }
            p {
                font-size: 14px;
                line-height: 1.6;
                color: #94a3b8;
                margin: 0 0 16px 0;
            }
            .section {
                background: #0f172a;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 16px;
                margin-top: 20px;
            }
            .section h3 {
                font-size: 14px;
                margin: 0 0 8px 0;
                color: #38bdf8;
            }
            ol {
                margin: 0;
                padding-left: 20px;
                font-size: 13px;
                color: #cbd5e1;
                line-height: 1.6;
            }
            .btn-group {
                display: flex;
                gap: 12px;
                margin-top: 24px;
            }
            .btn {
                background: #2563eb;
                color: #ffffff;
                text-decoration: none;
                padding: 10px 18px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 600;
                transition: background 0.2s;
                display: inline-block;
            }
            .btn:hover {
                background: #1d4ed8;
            }
            .btn-secondary {
                background: #334155;
                color: #e2e8f0;
            }
            .btn-secondary:hover {
                background: #475569;
            }
        </style>
    </head>
    <body>
        <div class="card">
            <span class="badge">● Server Active & Running</span>
            <h1>Drive2Hire Placement FocusBar Backend</h1>
            <p>This is the <strong>FastAPI Backend API server</strong>. It handles skill extraction, job analysis, ATS scoring, company intelligence, and placement readiness calculations.</p>

            <div class="section">
                <h3>💡 How to use Drive2Hire:</h3>
                <ol>
                    <li>This server provides the backend APIs for the <strong>Drive2Hire Chrome Extension</strong>.</li>
                    <li>To open the user interface, load the extension in Google Chrome:
                        <br>→ Go to <code>chrome://extensions/</code>
                        <br>→ Enable <strong>Developer mode</strong>
                        <br>→ Click <strong>Load unpacked</strong> and select the <code>extension</code> directory.
                    </li>
                    <li>Open any job posting on LinkedIn, Naukri, or Indeed, and open the FocusBar side panel.</li>
                </ol>
            </div>

            <div class="btn-group">
                <a href="/docs" class="btn" target="_blank">Explore Interactive API Docs (/docs)</a>
                <a href="/health" class="btn btn-secondary" target="_blank">Health Check (/health)</a>
            </div>
        </div>
    </body>
    </html>
    """


# Phase 1-2: Job parsing and basic features
app.include_router(job.router, prefix="/job", tags=["job"])
app.include_router(job.router, prefix="/api", tags=["job-api"])
app.include_router(resume.router, prefix="/user", tags=["resume"])
app.include_router(resume.router, prefix="/api", tags=["resume-api"])

# Phase 3: Q&A and skill refinement
app.include_router(qa.router, prefix="/qa", tags=["qa"])

# Phase 5: Company insights
app.include_router(company.router, prefix="/company", tags=["company"])
app.include_router(company.router, prefix="/api", tags=["company-api"])

# Phase 6: Coding session tracker
app.include_router(coding.router, prefix="/coding", tags=["coding"])
app.include_router(coding.router, prefix="/api", tags=["coding-api"])
app.include_router(coding_session.router, prefix="/coding-session", tags=["coding-session"])

# Phase 7: Gap analysis and learning roadmap
app.include_router(gap_analysis.router, prefix="/gap-analysis", tags=["gap-analysis"])
app.include_router(gap_analysis.router, prefix="/api", tags=["gap-analysis-api"])

# Phase 8: Application tracking
app.include_router(application_tracking.router, prefix="/applications", tags=["applications"])

# GitHub API integration
app.include_router(github.router, prefix="/github", tags=["github"])
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(practice.router, prefix="/practice", tags=["practice"])
app.include_router(account.router, prefix="/account", tags=["account"])



from fastapi.staticfiles import StaticFiles
from pathlib import Path
app.mount("/app", StaticFiles(directory=str(Path(__file__).resolve().parents[1] / "extension/side_panel"), html=True), name="workspace")
from backend.routers import coach
app.include_router(coach.router, prefix="/practice", tags=["practice"])
from backend.routers import assessment
app.include_router(assessment.router, prefix="/practice", tags=["practice"])
from backend.routers import taxonomy
app.include_router(taxonomy.router, prefix="/taxonomy", tags=["skills"])
from backend.routers import voice
app.include_router(voice.router, prefix="/practice", tags=["voice"])
from backend.routers import progress
app.include_router(progress.router, prefix="/progress", tags=["progress"])
from backend.routers import learning
app.include_router(learning.router,prefix='/learning',tags=['learning'])
from backend.routers import opportunities
app.include_router(opportunities.router,prefix='/opportunities',tags=['opportunities'])
from backend.routers import private_github
app.include_router(private_github.router,prefix='/github/private',tags=['private evidence'])

app.mount("/shared", StaticFiles(directory=str(Path(__file__).resolve().parents[1] / "extension/shared")), name="extension-shared")
