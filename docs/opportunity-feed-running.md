# Running the automatic opportunity feed

Build 0.5.27 adds a shared PostgreSQL job index, a separate discovery worker and account-scoped evidence explanations. It does not add real employer submission.

Local start, in separate PowerShell terminals from the project folder:

```powershell
./scripts/run-verified-backend.ps1 -Port 8000
./scripts/run-opportunity-worker.ps1
```

The worker script defaults to Stripe's public Greenhouse board, verified to return 719 postings on 25 October 2026. This is limited employer coverage, not 719 student matches. To select reviewed additional Greenhouse boards use `-Boards 'stripe,another-reviewed-board'`. Board configuration belongs to the developer, not students. Do not add arbitrary URLs. Normalise only HTTPS application destinations. The worker itself can run using `python -m backend.opportunity_worker` with `OPPORTUNITY_GREENHOUSE_BOARDS` configured on the backend.

Existing local data is retained by an additive Alembic migration. No credentials were added to extension code and no paid dependencies were installed. Stop the worker with Ctrl+C. Closing it or sleeping the computer stops updates; this is not hosted 24/7 operation. The source is checked every 30 minutes after success, with a one-minute due-source scan and bounded exponential backoff after errors. Scheduling is not an every-minute freshness guarantee. Each source is locked during refresh to avoid parallel duplicate fetching on PostgreSQL.

Home loads the existing shared index immediately and polls the backend once per minute while visible. Confirm the application profile once. Jobs are filtered by target-role terms, preferred location/remote and explicit senior-title exclusions, then matched with declared skills, saved project descriptions, public repository language signals and saved practice outcomes. These signals are labelled separately; none proves mastery or hiring probability. Current grouping is deliberately conservative: worth considering or needs clarification. Strong-match certification is not implemented. Requirement discovery still uses a local skill vocabulary; alternatives, experience depth and comprehensive eligibility extraction remain future work.

Save/Not interested decisions are account-scoped. Dismissed jobs resurface only when normalised source content materially changes. Source updated time is never labelled as posted time. A failed source request does not retire jobs. Missing jobs are retired only after a successful complete snapshot and at least one hour since last seen; inactive jobs can reopen without duplicate identities. Two-hour-old records are stale and cannot be newly prepared. Existing indexed packages are rechecked for closure/revision/freshness at execution.

Real employer jobs produce reviewable TXT packages and manual handoff, never automatic submission. Original uploads are not modified. Generated DOCX/PDF tailoring, browser-facing demo upload portal, broader sources, complete eligibility modelling, production worker monitoring and actual authorised employer adapters remain pending. The prior manual /discover API remains for compatibility; normal Home no longer exposes provider/board selectors.

Verification: new tests cover evidence distinctions, unavailable/forked evidence handling, same-title distinct IDs, revision changes, retirement/reopening, owner-specific feeds, dismissal, reappearance and stale preparation. Existing backend regression suite passed separately; live local readiness/feed returned 200 using an isolated disposable demo account, which was deleted afterwards. Native Chrome visual inspection remains pending.

## Word document update 0.5.28

New Prepare application packages now download DOCX rather than TXT. They retain a plain-text review and include exact file bytes in the approval hash. Old TXT packages continue to work. No original resume is overwritten, and no unconfirmed qualifications are added. This updates the earlier TXT-only limitation above. Visual Word pagination and ATS acceptance remain unverified because the local document renderer lacks LibreOffice. This is document generation and review, not real employer delivery.

## Update 0.5.39

Prepared resumes support subset selection from the currently confirmed skills/projects, guarded by a profile hash. The master profile and original file remain unchanged; unsupported additions and stale choices are rejected. Every generated attachment change invalidates approval. A local sandboxed content preview supports Print / Save as PDF through the browser; it is not an exact Word/PDF layout renderer or automatic server PDF conversion. Printed PDFs must be uploaded and reviewed to become the selected attachment.

Scheduled discovery now supports Greenhouse and paginated Lever global boards with a bounded complete-snapshot requirement. The local worker script defaults to verified public Stripe (Greenhouse) and Palantir (Lever) boards. Override developer-reviewed boards using `-Boards` and `-LeverBoards`, or configure OPPORTUNITY_GREENHOUSE_BOARDS / OPPORTUNITY_LEVER_BOARDS when running the Python module. These two employers are not comprehensive student-market coverage. Public postings retrieval does not authorise application submission. Lever reference: https://github.com/lever/postings-api/blob/master/README.md . Pagination repeats, timeouts and bounded-size failures leave existing jobs intact instead of treating a partial source as complete.
