# Implementation and validation on 16 October 2026

## Implemented

- Unified synchronous SQLAlchemy sessions and psycopg PostgreSQL driver; removed the async-session/synchronous-query mismatch.
- Added an initial Alembic schema migration. Startup checks readiness; automatic table creation is opt-in for development.
- Added Google audience and verified-email checks, one-hour opaque backend sessions, hashed token storage, revocation and ownership checks for Q&A, coding sessions, applications and gap APIs. Removed Q&A's default user 1 write.
- Added account export/deletion and browser-local export/deletion. Fixed Delete all local data retaining the account archive. Sign-out retains the archive intentionally and revokes the current backend session when reachable.
- Gated page analysis on affirmative consent and explicit action; invalidated analysis on tab/navigation change; rejected stale/superseded responses. Removed automatic analysis on tab activation/navigation.
- Added upload size/page/expansion limits and malformed-file errors; fixed coding-session datetime JSON serialisation and persistence errors returning success-shaped responses.
- Added configurable CORS, separate readiness, request IDs and API timing headers.
- Added a reproducible evaluation script, catalogue-parser baseline, all four class metrics/supports/confusion matrix, documented macro/weighted averaging and accuracy interval. Added HTTP latency benchmark with raw outputs.
- Revised the research paper and project report to describe actual rules, storage, account ownership and limitations. Corrected publication status to submitted based on the supplied CMT acknowledgement, removed identifying historical screenshots and used four substantiated references.

## Verification

Eleven Python tests passed against a disposable PostgreSQL 18.3 instance on port 55432. Three mocked extension behaviour checks passed (account-switch session preservation, tab changes without automatic API analysis, consent rejection). All eight extension JavaScript files passed syntax checks. Python source parsed successfully.

The initial migration applied successfully to clean PostgreSQL. Tests read committed Q&A/application data through new connections. A separate PostgreSQL stop/start check confirmed that Q&A, applications and coding sessions survived an actual database restart. OAuth provider responses are mocked; live Google sign-in and Chrome/portal UI flows were not exercised.

The 100-request synthetic loopback HTTP benchmark had five warm-ups, 100 successes and zero failures: mean 21.15 ms, p50 13.34 ms, p95 47.14 ms, p99 116.80 ms. It excludes DOM extraction, panel rendering, public-platform retrieval and LLM inference. The analysis route performs no database queries. Raw request/timings and source/environment fingerprints are in evaluation/. Do not substitute these timings for full browser end-to-end latency.

## Run

1. Create a valid Python environment and install backend/requirements.txt. The local .runtime-test-packages folder is only this workspace's verification environment. backend/requirements-tested.txt records its package versions, including test tools.
2. Copy .env.example to .env, configure DATABASE_URL and CORS_ORIGINS including the extension ID, and make GOOGLE_CLIENT_ID match extension/manifest.json. Use PostgreSQL credentials you control. compose.yaml is an optional local database recipe and was not exercised.
3. On a clean database run `python -m alembic upgrade head`. Existing unversioned databases need a schema comparison/backup and an adoption migration; do not blindly stamp or drop existing tables.
4. Run `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`. The workspace-specific `scripts/run-verified-backend.ps1` can use the bundled verification runtime on this machine. It still requires your own configured database for persistent account features.
5. Reload the unpacked extension, accept consent in Settings, and use Analyze on the current job page. Backend /health reports liveness; /ready must return 200 for saved account features. Local saved-job snapshots are not automatically synchronized to backend applications.

For tests, set TEST_DATABASE_URL to a disposable database, then run `python -m pytest tests -q` and `node tests/extension-behavior.cjs`. Never point tests at production or real student records.

## Still outstanding

The named Chatgpt_Prompt_10-10.docx was not found in the supplied project-documents tree. Implementation followed the supplied 16 October roadmap and repository evidence.

No labelled research dataset or annotation records were supplied. Historical precision, recall, accuracy and F1 values remain unsupported; the revised documents do not invent replacements. Live OAuth, a job-site/browser acceptance matrix, an independently evaluated baseline, multilingual technical/voice assessment, optional semantic/LLM extraction, hosted HTTPS, rate limiting, retention/backup policy and user studies remain outstanding.

The report retains the supplied November 2025 cover date and certificate signatory labels. Those require department confirmation, especially because the CMT submission is dated September 2026. The acknowledgement establishes submission creation only; it does not prove acceptance, publication or upload of the revised paper. No CMT upload or external publication was performed.

Visual verification used Word PDF export after the packaged LibreOffice renderer was unavailable. The report's previous malformed fields required rebuilding the document body; retained names, substantive content and template typography were preserved, with 14 pt body text and refreshed contents.


## 20 October 2026: pilot safeguards and proof outputs

- 37 Python acceptance/metrics checks passed; 17 JavaScript behavior checks passed; all extension JavaScript files passed syntax checking. This final suite used a disposable SQLite acceptance database. Earlier PostgreSQL checks and the live check below cover actual local PostgreSQL persistence.
- Live temporary-guest sync imported 100 public accepted Codeforces problems into 17 date/platform groups; a new dashboard request read the saved results. Public account totals returned Codeforces 3055 and LeetCode 45 at check time; these are public sample accounts, not the user’s accounts or evaluation results. Codeforces numeric ratings are retained without inventing Easy/Medium/Hard mappings.
- Live company enrichment returned sourced industry and one executive for a public company. Zero related listings could be validated; the UI correctly leaves them unavailable.
- Gemini diagnostic returned HTTP 503 UNAVAILABLE. Successful live generation remains unverified; local fallbacks are explicit. No claim of a fixed 545 ms latency is made.
- Backend restarted with final code, connected to the local PostgreSQL development database. The local browser shows separate Home/Coding views, coding progress and placement goals. Its current profile has no coding accounts connected, so its screenshot correctly contains no imported activity.
- Narrow host permissions, active-tab extraction, highlight fallback, account/IP burst protection, bounded requirement cache, Supported labels, local skill feedback and collapsible job detail sections added. Native Chrome/Edge installation and updated Job rendering still require browser validation; localhost cannot read native Chrome tabs.
- Pilot/release preparation is in pilot-readiness.md. HTTPS hosting, store publication, real operator privacy contact, distributed quotas/monitoring and the student study have not been performed.


## Automatic resume upload — 20 October 2026

Selecting PDF/DOCX/TXT now immediately uploads, parses, groups and saves the resume. Removed Parse Uploaded Resume, Save skills, Replace resume, pasted-text editing and the duplicate Settings ATS button; job-specific ATS feedback stays in Job. Skills are grouped by category, explicitly headed education/experience/projects/certifications are expandable, and unsupported sections are not invented. Extracted text and grouping metadata remain in the browser account archive; only the existing allowed skills sync path is used.

38 backend checks and 19 extension behavior checks passed. A synthetic TXT resume was selected through the browser file chooser on the separate localhost onboarding-test profile. Categories appeared without an additional click and survived reload. The main 127.0.0.1 profile and its resume were preserved. Native Chrome empty state keeps only an extraction retry after consent; localhost explicitly explains that it cannot inspect Chrome tabs.


## Company source resolution — 20 October 2026

Company lookup normalizes YC batch suffixes and validates the live YC record against both company name and batch. It reads published descriptions, industry categories, headquarters location, official website, active founders, listed roles and per-role published salary strings from the fetched page. No Weekday-specific facts are hardcoded. Founders are not promoted to CEO/CTO. Other companies retain Wikidata and structured job-source fallbacks.

The local /company/from-page endpoint returned HTTP 200 for Weekday (YC W21), with industry B2B/Recruiting, Bengaluru location, three founders, four listed roles with published salary ranges, and YC/official website source links. This confirms that source retrieval and the backend endpoint work; native extension rendering still requires reloading the current extension folder.

Removed the misleading JD-as-company-stack presentation, generic coverage chart, raw description fallback and global follower-count scanning. Company stack output excludes soft skills and is explicitly scoped to the current job requirements. About-company boilerplate is rejected. Frontend company caching is scoped per job/company, expires after one minute, and ignores superseded requests. Source refresh bypasses the cache. Private contact details, unlisted offices, missing tech inventory and unpublished executive titles are not invented.

Validation: 40 Python checks and 29 extension behavior checks passed; all extension scripts passed syntax checking. Version 0.5.6.


## Simplified interface — 20 October 2026

Removed interview dictation controls and speech-recognition code. Interview now asks up to three questions, with optional skill detail fields and source/proficiency explanations collapsed. Connected evidence refresh remains automatic. Removed duplicate Home statistics and shortened labels. Coding history, topic coverage, practice, goals, company roles, people and source details use collapsible sections; primary results stay visible. Privacy consent, source links and evidence limitations remain accessible.

33 extension behavior checks passed, including question count, collapsed optional details, submitting answers and preserving the analysis payload. All extension scripts passed syntax checking. The Coding screen was visually checked at 380 pixels with no horizontal overflow. Version 0.5.7.


## Progressive job response — 20 October 2026

Version 0.5.8 removes the post-interview wait for account sync, public-profile refresh and Gemini. Answers save locally first and sync in the background with their original account token. Public coding/GitHub refresh and company prefetch start while the user answers. Automatic profile refresh reuses records no older than two minutes; explicit refresh still forces retrieval. Company prefetch is scoped to the exact job/company and expires after one minute.

After submission, the panel immediately acknowledges matching. The service worker reuses the prepared job snapshot (same tab URL, at most five minutes old), calls /job/analyse with use_llm=false, and returns the real computed initial match. The current job remains validated against the active URL. Optional model enrichment and freshly fetched profile evidence run after the initial result; the UI labels the update as pending. A failed refinement preserves the initial result. Analysis IDs, navigation checks and consent checks prevent superseded results from replacing the current job. Manual skill corrections invalidate pending refinement. Backend health probes are reused for thirty seconds.

Validation: 44 extension behavior checks passed, including stalled evidence refresh, non-blocking account sync, account-switch token binding, prepared-page reuse, model-free initial request, later AI refinement, rejection of obsolete results and preservation of initial results on failure. Extension scripts passed syntax checks. The unchanged local FastAPI /job/analyse fast path was measured using one synthetic short job/resume/answer payload: five warm requests, median 16.9 ms, range 13.9–44.7 ms. These are local API timings only, not full native Chrome/UI or large-document latency. Native Chrome interaction still needs a real-user timing check after reload; external source/model speed is not guaranteed.


## Account and assessment implementation — 23 October 2026

- Added email/password registration and login, 15–128 character registration passwords, random-salt scrypt hashes (N=131072, r=8, p=1), generic login errors, IP throttling, password-change session revocation and a credential-table migration. Credentials are excluded from account export. Email ownership is not verified; Google identities are never automatically merged into password accounts. SMTP verification and recovery are not configured.
- Main job interviews now select multiple-choice scenario questions for all matching extracted skills from a 29-item reviewed bank covering 22 skill labels. Unsupported skills are explicitly unassessed. Answers are graded server-side against an owner-bound, two-hour attempt, persisted in account state and fetched by session owner during analysis. Repeat submission returns the original grade. These are question-item results, not validated broad proficiency levels. There is no claim of an adaptive or psychometrically validated assessment.
- Optional microphone input is available for the experience example where the browser supports SpeechRecognition. It starts only on click with speech-service disclosure, supports the selected language and stops when the dialog closes. Typed answers remain available. Audio permission/device support must be tested on the user's Chrome installation.
- Gap ranking now publishes numeric component values: 40% required/preferred, 20% capped mention frequency, 15% literal role-title/body relevance and 25% source/assessment gap. Exact duplicate JD lines are removed before counting. Public evidence, resume, projects and profile claims have distinct weights. This preparation heuristic is not an empirically fitted hiring score.
- Free public ESCO API integration resolves exact labels and programming-language qualifier variants, caches bounded public results and attaches source URIs to matching findings. Ambiguous/unavailable concepts are explicit. Job analysis does not wait for taxonomy on its first render. O*NET is not integrated; ESCO currently supplies the external taxonomy.
- Live synthetic-data checks succeeded for Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`): source-quoted extraction of Python, SQL, Git, FastAPI and Docker, four Socratic questions and four recommendations. Previous 3.8 Flash requests returned 503 and 2.5 Flash returned 404. Primary configuration is updated to the model that succeeded. The existing Google key was used without changing billing. Success is an observed test, not an uptime promise; Google quota and consent still apply.

### Suggested report hardware wording

Recommended development environment: a recent four-core Intel Core i5 / AMD Ryzen 5 or equivalent, 8 GB RAM (16 GB preferred when running Chrome, editor and PostgreSQL together), and an SSD with at least 10 GB available for this project and its tools. A 256 GB SSD is a comfortable whole-machine capacity, not an application minimum. These are recommendations, not measured minimum requirements.

Extension client: a current desktop Chrome release, enough memory for the user's normal browser workload, microphone only for optional voice, and network access to the configured backend. No GPU is required for cloud Gemini inference.

Small-demo backend: recommend two CPU cores, 2 GB RAM and persistent database storage as an initial deployment sizing target; load testing is required before asserting supported concurrent users. Cloud Gemini requires internet and an eligible API key. A local LLM has separate model-dependent RAM/GPU requirements and is not part of this tested setup.

AI opt-in now requests strict Gemini extraction for the refined result: provider failure returns 503 instead of mislabelling a local fallback as a completed AI result. The immediate initial match stays local and available. Consent remains explicit in Settings.

Final validation: 44 Python integration/metrics checks and 44 JavaScript regression checks passed; all extension JavaScript parsed. Live PostgreSQL registration returned 201, the eight-question synthetic job assessment graded successfully, ESCO resolved Python/SQL, and the running job analysis returned Gemini 3.5 Flash-Lite with fallback=false and its owner-bound assessment. The temporary account was deleted. The login form was inspected at 380 px with no horizontal overflow.

## Multilingual interview implementation — 23 October 2026

English, Tamil, Hindi, Telugu and Bengali are supported throughout the job skill-check questions, option labels, explanations and local coaching templates. The four non-English banks ship 29 aligned translations each and require no Gemini translation request. Technical identifiers and option order stay stable. Scoring uses the original answer index and does not grade language fluency. The selected language is sent to the server and stored with the attempt. Switching language preserves choices, typed examples and the owner-bound attempt. Optional speech recognition uses the corresponding browser locale. Coding practice uses the same language preference. The extension navigation and unrelated dashboard content remain in English.

Validation: 49 Python checks, the existing JavaScript regression suites and a new multilingual interview-flow test passed. Every translated question has matching option counts; grading all correct answers produces the same score in all languages. Browser testing confirmed Tamil questions and choices appear in Coding practice.

Browser grading verification also confirmed that Tamil feedback remains visible after saving answers; answer persistence no longer destroys the practice form. Tamil practice controls and feedback labels are localized.

## Student-facing cleanup — FocusBar 0.5.11

- Skill-check project evidence now supports multiple checkboxes per skill and sends all selected repository URLs; the previous single repository field remains compatible.
- Removed the long analyzed-page URL notice, raw dependency lists, raw GitHub event entries and missing observed-time text from solved problems. Compact project summaries list only known technologies grouped by purpose. Bold labels and normal details share a consistent row style; requirement-review actions use aligned rows. Privacy choices remain explicit in Settings.
- Coding replaces the Current coding page empty state with a recent-practice chart using recorded accepted dates. GitHub shows a chart instead of PushEvent logs. Empty charts ask users to connect profiles; no activity is fabricated.
- Voice errors distinguish blocked permissions, missing devices, busy microphones and speech-service network errors. Recording fallback uses authenticated, explicitly consented, bounded memory-only audio transcription. A live synthetic silent WAV succeeded with Gemini 3.5 Flash-Lite and returned an empty transcript, as expected. No physical microphone was activated during testing.
- Added regression coverage for multiple project choices, curated project summaries, real-date activity graphs, microphone fallback/cleanup and authenticated audio input validation.

Final checks for 0.5.11: 51 Python integration/metrics checks passed and all JavaScript regression suites passed. The running authenticated transcription endpoint returned HTTP 200 for a generated one-second silent WAV and an empty transcript. Its disposable account was removed. The cleaned coding view was visually checked in the local browser.

## Account answer memory and restrained brand theme — FocusBar 0.5.12

Each job skill-check question now accepts a choice or an optional written alternative. A typed-only alternative is retained as ungraded and excluded from the choice-question score and assessment-based gap fraction. Relevant written responses are included in the selected job's interview context. Experience, project choices, examples and first-time profile preferences are committed to the authenticated account.

Server-owned interview memory is keyed by stable question ID and canonical question revision. New jobs only request unanswered questions. If every applicable question has an answer, the initial popup is skipped and stored answers are used automatically. Completed legacy checks are recovered from prior owner-bound attempts. Memory is independent of the bounded per-job interview history and survives logout/login and connection disposal. Students can explicitly review/update answers from Settings; a new or materially revised question may be asked. Generic client state patches cannot replace the server-owned memory.

Plum (#623960) is used for primary actions and selection, with coral (#e88273) on small decorative/chart accents. Reading surfaces stay neutral and status colours retain their meaning.

Final verification for 0.5.12: 52 Python integration/metrics checks and all JavaScript regression suites passed. A disposable PostgreSQL password account saved written answers, logged out, logged back in, and received zero repeat questions for Python with its profile retained; the temporary account was deleted. The browser showed the saved-answer controls and the Plum/Coral palette, with no horizontal overflow.

### Sidebar onboarding and startup (0.5.14)
- Each sidebar opening shows the supplied FocusBar logo for about one second, then opens Home; reduced-motion preferences shorten the intro.
- First-install guidance uses a small anchored card with coral target highlighting. Tabs remain visible; the card follows each control as views change and scroll.
- Back, Next, Pause, Close and Settings > Show me around support independent navigation and replay.
- Verified in the local browser preview at a narrow sidebar width: tab and resume controls remained uncovered. All 12 JavaScript regression suites and extension JavaScript syntax checks passed, including 8 new startup/placement checks.
- Native Chrome extension reload is required to load the new manifest and scripts.


### Startup and onboarding timing repair — 0.5.23
- Verified fresh localhost preview storage on a separate port, preserving the main browser profile and backend.
- Startup waits for local demo setup before starting the tour; backend connection remains independent.
- Initial guide card is hidden until its text and anchor placement are ready. Target tab rendering is matched to the intended tab.
- Session/archive-only storage updates no longer repaint the active tab. Automatic steps wait while guide controls have focus or hover; navigation is disabled during a step transition.
- Corrected preview health checks to use the current HTTP origin.
- All 14 JavaScript suites passed. Fresh welcome, guide replay and narrow 380-pixel layout were checked; no console errors were captured in the corrected preview. Native Chrome validation remains separate.


## Guided skill-check chat — 25 October 2026, 0.5.24

Existing question grading is now presented through a one-question-at-a-time assistant with buttons, optional typing, backward editing and final answer review. Optional profile/experience fields remain collapsed. Language changes retain drafts; project multi-selection and saved answers remain on the prior account-backed path. Voice controls are mounted on the review step and stopped when leaving it. Skip for now is an ungraded answer value and is eligible to be asked again; it does not silently become an incorrect answer.

63 Python tests passed. All 16 JavaScript regression files passed, including the chat component and the actual interview/component integration. Extension scripts passed syntax checks. An isolated live backend test completed the guided review/save flow and verified skipped answers had null correctness. Disposable test account removed. Visual browser/native Chrome testing remains pending because CUA failed to initialise even after reset. No browser screenshot or anti-cheating claim is made.

The application workflow attachment is recorded in docs/application-milestone-plan.md. Scoring corrections, integrity notices, live provider setup and the new application portal are not marked complete.

## Conversation-style chat redesign — 25 October 2026, 0.5.25

Replaced the visible wizard layout with a conversation thread: left assistant messages, right student bubbles, retained earlier exchanges, instant quick-reply sending, a typed-answer composer, Enter-to-send (Shift+Enter/IME composition preserved), and editing earlier replies. The assessment opens as a modeless branded chat drawer with a close control. Preview opens the conversation automatically; its explicit demo replay still requests questions after prior saved answers. Existing Job flows retain answer reuse. No model answers are generated by the interface.

All 16 JavaScript regression files and extension syntax checks passed. New tests cover conversation history, reply editing, quick-reply auto-advance, typed messages and IME handling. A live disposable-account check sent a quick reply and typed message through the actual backend and confirmed the typed answer remained ungraded. Backend scoring was not changed in this visual task. Browser visual verification remains blocked: CUA cannot initialise its kernel assets. No screenshot of the new appearance is claimed.

### 0.5.26 — In-extension support chat
- Added the mascot chat launcher directly to focusbar.html, outside the changing tab content.
- Added assistant/student bubbles, quick replies, a persistent message composer, collapse and Escape controls.
- Connected actions to Job, Settings and the existing assessment. Typed commands route to supported actions; this is not a general-purpose AI chat.
- Skill checks retain structured answers, typed alternatives, review and editing. Their answer composer stays outside the scrollable conversation.
- Verified all 17 JavaScript regression files and syntax checks for side-panel JavaScript. New widget checks cover launcher/collapse, typed routing, assessment invocation and Settings navigation.
- Native Chrome visual inspection remains pending because the computer-use tool is unavailable. No claim of visual verification or anti-cheating protection is made.

### 0.5.27 — Shared discovery and opportunity feed
- Added an additive opportunity_sources/indexed_opportunities migration, Greenhouse worker with PostgreSQL source locking, successful-snapshot retirement and failure backoff.
- Removed provider/board selectors from normal Home. Added automatic feed refresh, supporting evidence explanations, unknowns, Prepare, Save and Not interested with account-scoped persistence.
- Conservatively separated project descriptions, public repository language signals and saved practice outcomes. No mastery or hiring probability claimed. Forked/unavailable/private repository records do not supply public evidence signals.
- Added stale/revision/closure protection for indexed application packages and preserved explicit employer handoffs.
- Verified a real Stripe public feed (719 postings) and live local /ready and authenticated /opportunities/feed using a disposable account; account deleted after the check. One source is not broad coverage.
- Final regression: 66 Python tests passed; all 17 JavaScript regression files passed, plus changed Home script syntax check. Native Chrome visual verification remains pending.
- Running instructions and remaining boundaries: docs/opportunity-feed-running.md. Local worker is not a publicly hosted continuous service. Generated document upgrades, broader source coverage, verified Google/private-GitHub flows and real authorised employer submission remain separate work.

### 0.5.28 — Reviewable Word resume packages
- New prepared packages contain a real DOCX generated from confirmed profile facts, with a plain-text content preview, MIME type, exact file bytes and SHA-256. The package approval hash includes those bytes. Existing TXT packages remain readable/downloadable.
- Required and available job skill mentions can reorder confirmed skills; no unsupported skill/project is inserted. The original browser upload is untouched. Public repository signals are not converted into resume claims.
- Deterministic generation prevents incidental ZIP timestamps from producing a different document for identical content. XML text is escaped and control characters removed; Unicode is retained. Demo placeholder emails are excluded from the resume document.
- Home downloads the actual Word bytes instead of plain text with a Word filename. Temporary download URLs are released on queue refresh/tab removal.
- Verified 68 Python regression tests before the final small indexed-skill ordering adjustment; the live local preparation check after that adjustment returned 200 and verified document ZIP structure/hash. The changed UI script passed syntax checks. A disposable smoke-test account was deleted.
- Visual DOCX rendering was attempted but could not run: the packaged renderer requires LibreOffice soffice.exe, which is unavailable. File/content integrity is verified; visual pagination and employer ATS acceptance are not claimed.
- Still pending: original-upload versus generated-document selection, custom document replacement, richer factual tailoring, PDF export, rendered in-panel document preview, and authorised employer submission. Current text preview shows document content, not a rendered Word page.

### 0.5.29 — Real employer workflow clarification
- Normal Home and prepared-material cards exclude synthetic vacancies. Backend demo discovery, package access and execution require explicit ENABLE_DEMO_APPLICATIONS=true developer configuration; default is disabled. Existing fixture records are preserved, not deleted.
- Removed the student-facing demo-send button. Real prepared materials link directly to the employer process; opening a page does not report submitted status. Exact material review remains separate from employer submission.
- Preserved job source, requisition identifiers, application destinations and freshness on existing indexed records/packages.
- Tests explicitly enable synthetic fixtures only for developer regression cases; normal-mode regression verifies demo discovery rejection.

### 0.5.30 — Coding refresh timeout
- Fixed the uncaught rejection in the Coding refresh button (reported focusbar.js line 923). Timeout/network failures now restore the button and display an accessible retry message.
- Bounded each concurrent coding-platform fetch to 12 seconds. Other completed platforms still return partial results; failure is not represented as a zero solved count. Existing imported problem history is retained by the progress merge.
- Verified a simulated slow platform returns within its deadline while a second platform succeeds, and a JavaScript handler regression confirms timeout rejection is caught, the button restored and feedback shown. Changed script syntax passed. Local backends restarted with the fix.

### 0.5.31 — Shared coding-sync failure handling
- Wrapped the shared syncCodingHandles request/save boundary so all its callers receive a recoverable result for timeout/network errors. A failed request does not overwrite cached coding statistics.
- Added the running UI version to Settings to distinguish old sidebar contexts from newly loaded scripts.
- Verified Chrome's registered unpacked Drive2Hire folder matches this workspace (read version/path configuration only). Latest supplied trace still identifies 0.5.29; this does not establish a new failure in 0.5.30.
- Two JavaScript regression checks passed: shared timeout handling with cache preservation/successful saves, and refresh-button error recovery. Syntax passed.

### 0.5.32 — Selected-job extraction scope
- Removed main/article/body text fallbacks and the requirement-keyword broadening that could replace a precise description with unrelated page text. Removed arbitrary text-selection fallback.
- Prefer a dedicated active detail pane; scope skill chips, location, work mode and company text to it. Dedicated descriptions strip nested recommendation/card regions. Multiple descriptions without an identified pane are treated as ambiguous.
- Select JobPosting structured data by the active currentJobId/job URL rather than taking the first entry. Explicitly different vacancy data is not used as a singleton fallback.
- Missing/ambiguous descriptions now fail with guidance to open the full selected job; suggestions are not used to fill gaps.
- All 19 JavaScript regression files passed, including 13 extractor/isolation checks. Native Chrome testing across current site layouts remains pending; unsupported layouts may now fail safely rather than return broad text.

### 0.5.33 — Coding consent guidance and LinkedIn description recovery
- Added an anchored Settings tour step for #chk-coding-observation. Explains title/tags/time collection, optional opt-in and lack of solved-submission verification. Coding and job-reading consent steps no longer auto-advance; neither checkbox is toggled by the tour.
- Extended dedicated job-description selectors and matching of the scope element itself. Added exact About the job / Job description heading recovery within its own section with recommendation boundaries, and a bounded wait for delayed detail rendering.
- Kept page/body fallback disabled. Multiple description headings remain ambiguous rather than merging jobs.
- All 20 JavaScript regression files passed, including selected-heading/related-job exclusion and consent-step checks. Actual LinkedIn screenshot layout remains unverified by browser control; no claim of live Chrome success.

### 0.5.34 — Research method freeze
- Corrected evidence coverage to use displayed Supported/Partially Supported labels; written-only Unverified claims receive zero credit. Unique normalised requirements count once; required wins duplicates. Zero requirements sets score_defined=false and displays Not assessed in the main score.
- Renamed main score to Evidence coverage. Practice correctness remains a separate observation affecting preparation priority; it is not a validated competence estimate. Updated evaluation label schema from Verified to Supported without converting historical data.
- 73 Python tests and all 20 JavaScript regression files passed. A separate source archive/manifest identifies the tested working tree, not merely its unchanged Git base commit.
- Claim audit, exact methods, separate manuscript content draft and submission handoff are in docs/research-*.md and docs/paper-revision-supported-evidence.md. Historical accuracy/latency unsupported by located records are excluded. Original manuscript remains unchanged. Final IEEE typesetting/screenshots and empirical validation are pending.

### Research evaluation kit v1
- Completed an independent annotation rubric, intentionally blank templates, split-leakage/provenance checks, pre-adjudication agreement, adjudication requirements, offline source-withholding ablations and paired held-out metric reporting.
- Kept the 0.5.34 classifier snapshot unchanged. New tooling verifies its archived file hashes before prediction and makes no external AI/profile requests.
- Full regression: 84 Python tests passed; raw console output saved in output/study-regression-2026-10-26.txt. Unit fixtures are synthetic, explicitly marked and not research records.
- No study metrics were generated without collected data. Permission authenticity, annotator independence, sampling validity, browser end-to-end timing, student benefit and final conference requirements remain externally dependent.
- Reusable kit: output/research-evaluation-kit-v1.zip; status and next action: docs/research-evaluation-status.md.

### 0.5.35 — Required experience comparison and skip removal
- Removed Skip for now from newly rendered main-interview choices. Legacy saved skip values do not preselect an invalid option; backend compatibility for historical records remains.
- Requirements preview extracts bounded numeric experience phrases (including 2+ years and ranges). Interview shows the quoted requirement and asks for relevant experience with no silent zero default, even when skill-question memory would otherwise bypass the dialog.
- Relevant years are saved with the role and exact requirement context, reused as editable prefilled declarations, and sent with analysis. Job results separately show meets/below minimum/needs clarification on self-report; no mastery, verified employment or overall eligibility claim and no skill-coverage penalty.
- Numeric/year interpretation is conservative, not complete experience/eligibility NLP; complex alternatives and multiple simultaneous requirements still need interpretation. Optional per-skill years remain separate from the required role-specific comparison.
- Full Python suite: 86 passed. Existing 20 JS regressions plus new required-role-experience regression passed; changed JS syntax passed. Native Chrome confirmation remains pending. Frozen research 0.5.34 source archive remains unchanged; new product code requires a new research snapshot before evaluation.

### 0.5.36–0.5.37 — Clean skill check and job/company recovery
- Corrected close-button i18n metadata so language refresh cannot replace the × icon with wrapped Cancel text; fixed close/send control sizing and project-checkbox alignment. Visual Chrome verification remains pending.
- Public GitHub listing now pages metadata (up to 1000 repositories per refresh, with truncation/error reporting), returning every fetched public repository for checkboxes, including labelled forks. Detailed stack inspection stays limited to five recently pushed repositories; private repositories still require separate authorisation. Sync GitHub once to replace older five-repository caches.
- Removed long no-question-bank-coverage notice and the generic Experience example field from the active chat interface; per-question typed alternatives remain. Optional voice targets the current composer rather than the removed general field. Legacy interview compatibility remains.
- Added known job-header location selectors, reading of collapsed DOM text and narrowly selected description Show more buttons. Links, generic menus and application controls are not activated. Entire-page/recommended-job fallbacks remain disabled.
- Recover explicit location, work mode, employment, salary and numeric experience from the actual description on the backend. Removed missing-field-only noisy warning and repeated empty metadata rows; important available facts display directly.
- Added bounded public same-vacancy structured-data lookup in the background. Requires explicit URL/sameAs vacancy identity plus employer/title agreement; preserves meaningful job query identifiers and strips tracking from search references. No guessed fields from similar jobs; no promise of all-internet coverage or success on inaccessible pages. Existing results render first; later details only apply to the same analysis ID.
- Company search no longer restricts openings to the selected title; includes active jobs from the shared exact-employer index. Removed duplicate Current role card, displays Open roles/About/technology facts directly and makes absence wording scoped to sources checked. Verified employer website link provided when available.
- Full backend regression: 90 passed. JavaScript regression files passed before the last narrowly scoped adjustments; targeted extraction/expansion and script syntax checks passed afterward. No real-site extraction, visual perfection or external vacancy-lookup success is claimed from mock fixtures.

### 0.5.38 — Student-selected application resume
- Added package-scoped PDF/DOCX/UTF-8 TXT upload with a 2 MiB bound, file parsing/signature checks, readable text preview and exact document hashes. This does not overwrite the original Settings resume.
- Preserves the generated document and lets students switch back. Replacing/restoring the selected attachment clears approval and requires review again. Owner isolation and terminal-state guards prevent changing another account's package or changing materials after execution begins.
- The selected uploaded file is stored in the local backend package and downloaded byte-for-byte. No employer receives it from these controls. Uploaded claims are not automatically certified; preview truncation is disclosed.
- Full Python regression: 92 passed. New UI picker regression verifies file upload, review refresh and oversized-file rejection; changed UI syntax passed. Both local backends restarted. Native browser upload/visual verification remains pending.
- Still externally dependent: real Google/private GitHub account verification, physical microphone/accessibility and student evaluation, public hosting approval and authorised employer submission. Remaining local work includes richer factual tailoring, rendered previews/PDF generation and broader evidence/eligibility modelling.

### 0.5.39 — Confirmed-fact tailoring, printable preview and second source
- Added package-specific selection of confirmed skills and projects, guarded by a current profile hash. Unknown qualifications, invalid indices, stale profiles and foreign packages are rejected. Selection changes document bytes/hash and invalidates approval; original Settings/profile facts and original prepared document are retained.
- Added safe local HTML content preview with browser Print / Save as PDF. Text is escaped, no remote renderer/scripts/resources are used, and uploaded file layout differences are disclosed. This is not automated PDF conversion or an exact rendered DOCX/PDF preview. A printed PDF must be reattached before approving its bytes.
- Added paginated Lever public source adapter with unique posting IDs, full requirement-list text, HTTPS destination validation and complete-snapshot/repeated-page checks. Scheduled worker supports both provider types and bounded fetch deadlines. Public Palantir board returned live postings; no employer submission authority inferred.
- Full regression before final small empty-Skills-heading adjustment: 97 Python tests passed; preview safety/file-picker checks and changed script syntax passed. Targeted document/scoring checks follow that adjustment. Native print dialog/layout, real student data and employer application completion remain unverified.
- Product version 0.5.39 is separate from the unchanged archived research 0.5.34 snapshot. No frozen research metrics are inferred from these new features.
- Live worker verification on 27 October 2026: active shared index contained 714 Stripe/Greenhouse postings and 307 Palantir/Lever postings; both source records had successful checks and zero recorded failures at inspection. Counts are indexed vacancies, not personalised student matches, and change as employers update postings.

### 0.5.40 — Remaining verification preflight and original PDF review
- Original uploaded PDF bytes are available via a local browser-viewer link, separate from approximate printable text. Original-layout viewing is enabled as a UI capability, not claimed as a completed native viewer/print test. Object URLs are cleaned up on refresh/tab removal. DOCX original-layout rendering remains unavailable without Word/renderer verification.
- Fixed review-mode startup so an already signed-in Google workspace/session is not forcibly switched to Local Demo on reopen. Explicit demo entry and signed-out demo startup remain supported. New regression verifies preservation; provider authentication remains mocked in software tests.
- Added dialog focus restoration as an accessibility improvement. All 27 JavaScript regression files passed; this does not establish WCAG compliance or student accessibility success.
- Google configuration is present and local /auth/health reports configured. Actual two-account login/return/logout/isolation testing not performed because computer-use initialization still fails after reset.
- Private GitHub App client ID, secret and callback are missing. Generated the missing backend-only encryption key into ignored .env without displaying its value; no external keys/accounts were created and no old encryption key was rotated.
- Deployment Compose now separates .env.production from working .env and includes a bounded discovery-worker service with no exposed port. Docker CLI and a local YAML parser are unavailable; deployment configuration is prepared but not built/deployed/verified. No paid resources created.
- Redacted local preflight: output/integration-preflight-2026-10-27.json. Existing research 0.5.34 snapshot unchanged. Real authorisations, public hosting, independent human/accessibility testing and authorised employer submission remain pending; no false completion claim.
