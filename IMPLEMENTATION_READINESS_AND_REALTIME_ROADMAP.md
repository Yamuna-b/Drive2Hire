# Drive2Hire implementation readiness and real-time roadmap

**Prepared:** 16 October 2026  
**Purpose:** Record what the current repository demonstrates, explain unsupported evaluation-table values, and define an actionable path to a dependable live product. This is a code review and implementation plan, not a claim that every feature has been production-tested.

## 1. Why the table says “Not reported”

“Not reported” means the report did not provide the underlying labeled examples or counts needed to calculate that metric. It does **not** mean zero performance, and it must not be replaced by a guessed value.

To report accuracy or per-class results reproducibly, preserve a test set and its gold labels, record the system predictions, then publish the confusion matrix counts (TP, FP, FN, TN where applicable), sample count, class support, averaging method, and formulas. For skill extraction, annotate the skills present in each job description and compare the extracted set to those labels. For status classification, label each evidence-to-skill pair (for example Supported, Partially Supported, Unverified, Missing) using a written rubric. If multiple people label examples, report agreement and how disagreements were resolved.

The reported extraction values (precision 54.9%, recall 44.3%, F1 49.1%) are not independently reproducible from the files reviewed because the dataset, label counts, and predictions are absent. The F1 is broadly consistent with the harmonic mean of the displayed precision and recall, subject to rounding; that alone does not validate the experiment. Other class rows and the overall classification figures likewise need their support counts and averaging method. Do not present these as verified benchmark results until their source data and computation are available.

## 2. Why latency is missing or unclear

The report contains an **average latency of 545 ms**. That number is a legacy manuscript claim, not a new measurement of the current checkout. Its stated breakdown (120 ms page parsing + 340 ms LLM inference/extraction + 85 ms database query) does not describe the present implementation: the checked-in job analyzer uses local parsing/rule matching, there is no configured LLM provider/client, and the API was only smoke-checked without PostgreSQL. Accordingly, 545 ms cannot currently be treated as measured end-to-end latency for this build.

The other “Not reported” cells are quality metrics, not latency entries. Latency needs its own clearly defined measurement: start/end points, environment, network, database state, sample count, warm-up policy, and percentiles. Replace the legacy value with a reproducible result, or label it **“Not measured on this build”** until that is done. Report p50, p95, p99 and failures/timeouts; a mean alone hides slow requests.

## 3. Current implementation status from repository inspection

| Area | What exists in the repository | Status / consequence |
|---|---|---|
| Current job-page analysis | Extension extracts the active page and calls `POST /job/analyse`; FastAPI parses the supplied text and returns skills, evidence findings, readiness, and a timestamp. | **Live on explicit user action**, not continuous/background tracking. Rule/catalog-based parsing is not an LLM. Supported-site extraction still needs a documented test matrix. |
| Readiness score | Backend computes a rule-based evidence score and clamps it to a 15–95 range. | **Explainable heuristic, not a validated probability.** A displayed 15/100 can be the imposed floor and is not automatically evidence of a measured outcome. Explain formula and floor in UI/docs or remove the floor after validation. |
| Resume analysis | Upload route accepts PDF/DOCX/TXT text extraction and the extension stores resume text locally. | **Partial/local-first.** No structured resume parser library or database-backed resume record is wired in the reviewed path. Verify file size, encrypted transport, text quality, deletion, and ownership. |
| Profile and sign-in | Google OAuth verifies the account; extension stores the profile locally. | **Not full backend authentication.** Architecture docs say no issued backend session and no user-scoped API writes. Avoid treating client-provided `user_id` as identity. |
| PostgreSQL persistence | SQLAlchemy models and several DB-backed routes exist; `DATABASE_URL` is optional and health can report `database: not_configured`. | **Not validated end-to-end.** `backend/db/database.py` creates an `AsyncSession`, while multiple routes/services import synchronous `Session` and call `.query()`/sync commits. This is a likely runtime incompatibility and blocks trusting persistence until fixed and exercised against PostgreSQL. |
| Q&A | English skill-experience questions and save/read routes exist. | **Not the multilingual voice proficiency questionnaire described in project claims.** Voice input, localization, and validated scoring need implementation or removal from claims. |
| GitHub / coding platforms | Public profile sync and coding page parsing code exist. | **Partial.** Public profile fields are not the same as verified skill evidence; availability and topic history vary by provider. Store source, timestamp, URL, and evidence snippet, and show failures. |
| Company view | Page-derived company analysis is present. | **Page-context feature**, not a verified company intelligence feed. Label provenance; do not imply independent salary, leadership, or interview research without a source. |
| Saved jobs / application stages | UI and database models/routes exist. | **Unverified with a configured database and proper authenticated ownership.** Verify that each record is scoped to the signed-in user and survives restart. |
| Real-time behavior | User presses Analyze; UI refreshes service health periodically and reacts to browser storage changes. | “Real-time” currently means on-demand analysis of the active page. It does not mean continuous page monitoring or background updates. State this accurately and avoid sending page contents without clear consent. |
| LLM extraction | No model/provider configuration or LLM client was found in the current analyzer path. | **Not implemented in the checked path.** If required, select and name the model/provider, add secrets via environment configuration, schema validation, timeouts, retry/fallback, budget controls, and disclose data sent to it. |
| Research/evaluation | Manuscript includes metrics and latency claims. | **Not reproducible from repository artifacts reviewed.** Add a versioned gold dataset, annotation protocol, scoring script, baseline, and raw timing results. |
| Browser distribution | Manifest V3 Chrome extension, load-unpacked workflow. | **Local prototype distribution.** Store release, hosted backend, production CORS/auth, supported browser matrix, and operational monitoring remain. |

## 4. Prioritized implementation plan

### P0 — Make persistence and identity reliable

1. **Choose one SQLAlchemy execution model.** Either use a synchronous engine/session consistently (simple for current `.query()` routes) or convert every route/service to `AsyncSession`, `select()`, and awaited commits. Do not mix async session creation with synchronous ORM calls. Check `company_analyzer.py`, `coding_tracker.py`, `gap_analysis.py`, `qa.py`, `application_tracking.py`, and `coding_session.py` as part of the migration.
2. **Create and version the schema.** Add database migrations, safe startup/readiness checks, indexes/constraints, and a clean local PostgreSQL setup. `/health` should distinguish liveness from readiness and report DB availability without exposing credentials.
3. **Implement backend sessions and ownership.** Exchange verified OAuth identity for a short-lived backend session/JWT, validate it on protected routes, derive user ID server-side, and enforce ownership for resumes, Q&A, jobs, applications, and coding records. Remove default-user fallbacks such as silently using user ID 1.
4. **Define persistence and privacy.** Decide exactly which fields live in Chrome storage and PostgreSQL, retention duration, delete/export behavior, encryption, and whether resume/job text is sent to an external model. Make the actual behavior match the privacy notice and report.
5. **Prove critical flows against PostgreSQL.** Start with fresh database: sign-in/session, upload/delete resume, analyze, save Q&A, sync coding account, save/update application, fetch after restart, reject another user’s IDs, and handle database outage. Capture failures rather than returning success-shaped empty data.

**P0 exit criteria:** no synchronous `.query()` against an `AsyncSession`; database-backed endpoints succeed against a clean PostgreSQL instance; each user can only read/write their own records; restart retains intended records; health/readiness accurately reflect DB state.

### P1 — Complete the live job-analysis path

1. Trace the complete path: active tab → content extraction → service worker → API → response → side panel. Create fixtures for supported job boards and generic job pages, including missing/ambiguous job descriptions, dynamic pages, and login walls.
2. Add robust extraction metadata: source URL, extraction timestamp, confidence, selected text length, parser/version, and user-visible “could not read this page” states. Avoid analyzing stale data from a previous tab/job.
3. Re-analyze only after explicit user action or a clearly disclosed page-change prompt. Debounce repeated actions, cancel stale requests, prevent response races, and show loading/error/timeout/retry states.
4. Keep required and preferred skills distinct, normalize aliases, let users correct extracted requirements, and retain provenance for every finding. Avoid marking a skill missing solely because a public profile source was unavailable.
5. If an LLM is a project requirement, implement it as a real optional extraction provider with a typed JSON schema, model/version metadata, secure key configuration, retry/backoff and timeouts, deterministic rule-based fallback, privacy disclosure, and cost/rate limits. Compare it against the current parser before making it the default.
6. Treat GitHub/LeetCode as evidence sources, not ground truth. Attach repository/profile URL, fetched time, evidence snippet/field, source availability, confidence, and user confirmation. Do not infer proficiency from a language count alone.

**P1 exit criteria:** for the supported-site matrix, the extension extracts the correct active job, returns current analysis only, clearly explains each skill status, and gives actionable errors when extraction or API calls fail.

### P2 — Resolve product gaps and claims

- **Questionnaire:** choose whether the product needs (a) experience questions, (b) technical adaptive assessment, or both. Add proficiency rules, answer persistence, language selection, voice capture/transcription and consent if required. Voice and multilingual behavior are not evidenced by the current English questionnaire code. Otherwise remove these claims from the report and UI.
- **Company View:** label content as page-extracted unless backed by an external source; add source links and retrieval dates for any independent company facts.
- **Readiness and Action Plan:** document the exact scoring equation, evidence weights, floor/ceiling, uncertainty, and reason for each action. Test edge cases (no profile, no resume, unavailable coding source, all preferred skills, duplicate aliases). Do not market the score as hiring probability.
- **Resume parser:** define supported layouts, page limits, language coverage, scanned-PDF behavior/OCR, malformed-file handling, and deletion. If adding a parser library, pin/version it and include it in Software Specification and deployment setup.
- **Extension UX:** add empty/loading/offline/permission denied/provider unavailable states, keyboard and screen-reader checks, and clear controls for consent, re-analysis, data export, and deletion.
- **Security and release:** narrow host permissions to supported job/coding sites where feasible, restrict API CORS to actual extension origins, protect secrets, validate upload types/sizes, add rate limits, dependency updates, production HTTPS, and a signed/store-ready package.

### P3 — Build a defensible evaluation and latency benchmark

1. **Dataset:** publish dataset source, collection date, roles, inclusion/exclusion rules, number of job descriptions, and train/dev/test split. Remove personal data and respect source terms.
2. **Annotation:** provide a labeling guide and examples. Label required/preferred skills and candidate evidence status separately. Use two annotators or record adjudication; report inter-annotator agreement.
3. **Metrics:** ship a script that reads gold labels and predictions and emits sample counts, per-class precision/recall/F1/support, macro and micro averages, accuracy where defined, confusion matrix, and confidence intervals. Include the raw outputs and code/version hash.
4. **Baseline:** compare against normalized keyword/alias matching on the exact same held-out examples and labels. Report per-class as well as aggregate metrics; do not compare numbers from different data splits.
5. **Latency:** instrument page extraction, API round trip, parsing/model inference, evidence retrieval, DB work, and rendering separately. On a documented machine/network with representative real pages and a configured DB, run warm-up plus at least 100 requests and report p50/p95/p99, mean, errors, timeouts, and payload sizes. Save raw timings and analyzer/model version. Include both cold and warm measurements if caching exists.
6. **Targets:** agree product SLOs before claiming “real time.” A reasonable initial proposal is local rule-based analysis p95 ≤ 500 ms and end-to-end analysis p95 ≤ 2.5 s under the stated test setup; for a remote LLM, publish provider-inclusive timings separately and define a timeout/fallback. These are proposed targets, not current results.

### P4 — Operate it as a service

- Add structured request IDs, error categories, latency histograms, provider/DB health, and redacted logs. Never log full resumes or full job page contents by default.
- Add a deployment recipe for API, PostgreSQL, migrations, secrets, HTTPS, backups/restore, and rollback. Provide a non-production demo environment with synthetic data.
- Set up dependency/security updates, backup restore drills, and a release checklist. Maintain supported browser and job-site compatibility versions.
- Capture fresh, anonymized screenshots only after the live flow is working; explain any synthetic/demo data explicitly.

## 5. Documentation and report corrections

- Replace unverified table entries with measured values plus sample counts and a link to the evaluation artifact. Until then use **“Not reported: underlying labels/predictions unavailable”** for quality metrics and **“Not measured on this build”** for latency.
- If retaining the old 545 ms claim for historical context, mark it **legacy, unverified, and not comparable to the current implementation**; do not describe an LLM/database breakdown as current until those components are actually configured and measured.
- State that the current analyzer is rule/catalog-based if that remains true; name the actual LLM and version only after one is integrated. Remove claims about voice, multilingual assessment, stored resumes, or persistent cross-device profiles until those flows exist and pass acceptance checks.
- Explain the readiness equation and the 15–95 clamp. Review screenshots that show a low score or placeholder identity; use test accounts and describe synthetic values.
- Reconcile privacy statements with real storage in extension and database. Add the stored-field list, retention/deletion, and external data transfers.
- Confirm cover date, certificate wording, and template font size with the department. These are institutional decisions, not inferable from source code.
- Update software specification for actual dependencies (including SQLAlchemy and whichever resume parser is genuinely used), database, browser APIs, and model/provider. Keep implementation and manuscript claims in sync.

## 6. “Working in real time” acceptance definition

For this project, define real-time as **on-demand analysis of the currently active supported job page using the latest user-approved profile/evidence, with a visible retrieval time and no stale cross-tab result**. If automatic refresh on page changes is desired, implement and disclose it separately. The current product documentation describes explicit Analyze action; continuous background monitoring is not necessary for a useful live product and would require separate privacy and performance decisions.

The project is ready for a demonstrated end-to-end release when all P0 exit criteria pass, the supported-site live path passes P1, privacy and failure states are clear, P3 numbers are reproducible, and every user-facing feature claim maps to an implemented and verified flow. “Perfect” cannot be guaranteed; these gates make the product testable, explainable, and reliable enough to improve systematically.

## 7. Suggested implementation tickets

1. Unify SQLAlchemy sync/async usage and make PostgreSQL route smoke checks pass.
2. Add migrations, DB readiness health, and a reproducible PostgreSQL development setup.
3. Add backend-issued auth/session and user-scoped authorization; remove default user IDs.
4. Document and implement persistence, retention, export, and deletion semantics.
5. Add supported-page fixtures and automated end-to-end extension/API checks.
6. Add stale-result protection, extraction confidence, timeout/retry, and error UI.
7. Decide and implement multilingual/voice assessment or remove those product claims.
8. Add evidence provenance and explicit source-unavailable/uncertain statuses.
9. Create a labeled evaluation set, annotation guide, metric script, and keyword baseline.
10. Instrument and publish reproducible end-to-end latency percentiles.
11. Add production deployment/security/release/backup monitoring checklist.
12. Refresh the manuscript tables, diagrams, screenshots, references, and software specification from verified implementation evidence.
