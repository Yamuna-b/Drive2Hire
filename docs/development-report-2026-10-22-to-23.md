# Drive2Hire development and validation report

Prepared: 23 October 2026, Asia/Kolkata  
Current extension: **0.5.22**  
Current operating mode: **automatic local review/demo mode**  
Backend: local FastAPI with PostgreSQL; no public deployment performed.

## 1. Scope and evidence

This report records the recent implementation sequence requested for the 22–23 October review period and explains the current system. Some underlying features were implemented earlier and retained; their inclusion here does not mean every feature was first written during these two dates. Version order, source files, validation notes and recorded tests provide the reliable change sequence. A precise minute-by-minute history is not established by the available records.

Evidence sources are the current repository, `docs/implementation-validation.md`, this conversation's execution results, and regression tests. Historical implementation notes are not automatically current requirements. In particular, earlier password-login, three-question interview, no-voice and Pause-button descriptions have been superseded.

## 2. Product and architecture

Drive2Hire is a browser-integrated placement companion. Its Chrome Manifest V3 extension provides a sidebar; FastAPI performs parsing, evidence processing, matching and account-backed operations. PostgreSQL stores owned account state and session records. Optional Gemini services support enrichment, coaching, generated learning content and consented transcription.

It is inaccurate to call the complete system entirely client-side, completely stateless, database-free, fully offline or guaranteed to operate without external services. The sidebar can open immediately in demo mode, but account-backed analysis and assessment require the backend. External evidence and model features require their respective connectivity and configuration.

The five views remain separate: Home presents profile, opportunities and application preparation; Job presents the selected job's analysis; Company presents company information; Coding presents coding evidence, practice and learning; Settings presents profile connections, preferences and privacy controls.

## 3. Branding and visual changes

The four supplied logo images were copied into the extension's brand assets and used without AI regeneration. The mascot is used in compact branding and extension icons; the FocusBar lockup is used for startup/sign-in branding. Other supplied lockups remain available for appropriate screens.

Primary controls use plum `#623960`; coral `#e88273` is an accent for highlights and charts. Neutral surfaces preserve readability. Labels in fact rows are bold, while values remain normal weight. Raw dependency dumps, long tracking URLs and raw GitHub event lists were removed from normal student views. Requirement-review and saved-job controls received alignment fixes; translated buttons can wrap rather than overflow narrow layouts.

## 4. Startup and onboarding

A short logo intro runs on each new sidebar document opening, then Home appears. Normal timing is approximately 850 ms plus a 180 ms fade. Reduced-motion preferences use a shorter static presentation.

The first-install guide uses a small, non-modal card instead of a full-screen popup. It highlights the relevant tab or control and repositions when the tab, scroll position or viewport changes. Navigation remains visible. Signed-in guidance includes profile setup, resume upload, GitHub/coding profiles, interview language, saved answers, job reading, Job, Company and Coding. Guide completion is remembered per installation and replay is available from Settings.

The Pause/Resume button was added in an intermediate version, then removed at the user's request. Current controls are Back, Next/Finish and Close. First-install guidance and the per-opening logo intro are distinct features. The guide does not yet explain every control in the newer opportunity queue and learning workflow individually.

## 5. Live job analysis and responsiveness

The intended extension flow is: open a job page → open Job → extract the visible page → identify required skills → reuse saved answers or ask new skill questions → show the comparison → optionally enrich it.

Users do not need to paste a job description or manually describe every GitHub project. Page extraction runs through the extension's active-tab/content-script path. The previous `location` temporal-dead-zone error was addressed by using explicit browser URL access and a distinct job-location variable. The active extractor filename also changed to avoid the old script path.

The initial analysis uses local parsing and matching instead of waiting for Gemini. Relevant evidence refresh and company prefetch can begin during the interview. Prepared page snapshots are reused for the same URL for up to five minutes; public-profile refresh and company caches have shorter lifetimes. Later enrichment preserves the initial result if a provider fails. Analysis identifiers and navigation checks prevent older requests replacing a newer job result.

Automatic job reading was restored for the review workflow, removing the need to enable it in Settings before the demonstration. Consent/site-exclusion controls still exist. Previously answered questions can be reused instead of presenting the same popup repeatedly.

LinkedIn permission was removed during the platform-policy review and restored after the user requested the earlier live-page flow. The missing host permission caused the reported Chrome access error. Restoring permission is a technical access change, not evidence that a platform has approved the extension or that it complies with every site's terms. Actual supported layouts still require native-browser validation.

## 6. Authentication: implemented, revised and temporarily bypassed in the interface

### Google implementation

The previous flow used a Chrome access token and email-based backend lookup. The revised implementation uses an authorization code with PKCE through `launchWebAuthFlow`, a five-minute server challenge, random state/nonce values, backend code exchange and Google ID-token verification. Signature, issuer, audience, expiry and verified identity claims are validated. Google `sub` is the identity key; email coincidence does not merge accounts.

Only basic `openid email profile` permissions are requested. Google passwords and Gmail access are not requested. Client secrets remain backend configuration. The developer's Web OAuth client uses the exact redirect `https://EXTENSION_ID.chromiumapp.org/google`. Students do not need their own Cloud projects or model API keys.

Drive2Hire issues its own opaque sessions. Google sessions expire after eight hours; the database stores token hashes. Logout revokes the selected session. Explicit legacy linking requires both an authenticated legacy session and a newly verified Google identity. Conflicting identities are rejected rather than merged.

The user configured the Google environment values. The local readiness and authorization-start endpoints subsequently succeeded. However, successful native Google sign-in and saved-data isolation with two real Google accounts have **not** been confirmed. Automated provider mocks and cryptographic tests are distinct from that real-account test.

### Superseded password work

Password registration/login and hashing existed in an intermediate implementation. Email verification/recovery code was started, then removed following the user's Google-only requirement before that email work was deployed. Current password registration, password login and password-change endpoints are retired. No SMTP/Brevo/Resend authentication dependency is active. Legacy credential rows and accounts were preserved, not deleted or automatically linked.

### Current review mode

Following repeated login/session interruptions and the review deadline, Google sign-in was made optional, a Use without sign-in button was added, and finally automatic review mode was enabled. Current `reviewMode:true` opens Local Demo without displaying a sign-in barrier. Google implementation remains available for later reactivation/configuration, but should not be described as the active login requirement for today's build.

The demo creates an isolated anonymous backend account with a random identity and a seven-day session when backend operations are needed. It is not a shared public account and not wholly database-free. Different demo sessions cannot access each other's saved state. Previous local account snapshots are preserved separately when entering demo mode.

## 7. Session defects and corrective work

The user reported repeated `Sign in to use saved records` errors despite a visible signed-in/demo profile. Corrections addressed several separate paths:

1. Immediate demo UI entry previously preceded backend session readiness; authenticated skill-check requests now await connection.
2. Missing/expired demo sessions are created or renewed, and concurrent connection requests are coalesced.
3. Older local profiles lacking a provider label are recognised as legacy local profiles; explicit Google/password identities are not treated as anonymous automatically.
4. A stale caller Authorization header could override the newly selected demo token; the valid demo token now takes precedence.
5. Demo session recovery moved into the API client itself, eliminating reliance on a separate helper being loaded by the sidebar document.
6. Local snapshots are keyed by backend account identity rather than email alone. Owner checks prevent restoration into a different account.
7. Failed automatic job attempts no longer remain permanently marked as already attempted.
8. An uncaught initial queue-loading rejection was given a visible handled error path.

The latest live local test loaded the API client without the separate demo helper, established a new demo session and fetched Python skill-check questions. A second live test exercised automatic review entry from a synthetic previously signed-in profile, preserved its local archive and opened the skill check. Only those disposable test accounts were removed.

Important validation boundary: the user's native Chrome failures persisted through earlier revisions. The latest 0.5.22 native Chrome path has not yet been confirmed successful by the user. The report must not state that all production authentication/browser issues are resolved solely because local tests passed.

## 8. Resume processing

Uploading a text PDF, DOCX or TXT automatically parses the resume, extracts skills and organises supported sections. No separate Parse Uploaded Resume button is required. Education, experience, projects and certifications are extracted when supported by the document; absent facts are not invented.

A scanned-PDF OCR path was added using PDFium rendering and a local Tesseract process. Rendering/OCR work runs outside the main async event loop; input size, page count, rendering dimensions and processing time are bounded. Temporary image files are removed after processing, including failures.

The Docker configuration includes Tesseract and English data. **Tesseract is not installed in the current local runtime**, so scanned/image-only resumes are not currently verified working locally. OCR necessarily creates temporary render files; the report must not claim that no processing ever touches disk. Text-based resume parsing remains separate and does not require OCR. ATS checks are heuristic and do not guarantee compatibility with every employer's ATS.

## 9. Assessment, saved answers and accessibility

The reviewed offline question bank currently contains **29 questions covering 22 skill labels**. Job interviews select questions for matching skills; the old fixed three-question description is obsolete. Unsupported skills are not silently presented as assessed.

Multiple-choice questions reduce typing. Students can select I do not know, choose a written alternative or add their own answer. Optional experience fields and multiple GitHub project selections capture additional context. Written alternatives in the main interview are saved as ungraded and excluded from the choice-question score.

Server-owned question memory is keyed by stable question ID and revision. New jobs reuse applicable stored answers and ask new or revised questions. If all relevant questions are answered and initial profile information is available, the popup can be skipped. Settings offers explicit answer review/update. Generic client state patches cannot replace server-owned grading memory.

This is not a comprehensive or psychometrically validated skill assessment. Correct answers to a small item bank do not establish complete job readiness, and self-reported experience is not independently verified employment evidence.

## 10. Languages and voice

Interview/practice/coaching support English, Tamil, Hindi, Telugu and Bengali. Main interface translation was expanded with **115 common labels in each of the four non-English languages**. Navigation, profile, queue, learning and action labels are bundled locally; rendering them does not transmit student text to a translation provider. The labels were generated during development and still need native-speaker review. Dynamic status messages, descriptions and some advanced controls remain untranslated; complete interface localisation must not be claimed.

Optional microphone input supports browser SpeechRecognition where available. Permission, missing-device, busy-device and network errors have distinct handling. A recording fallback sends bounded, explicitly consented audio to authenticated backend transcription. Typed input remains available. A prior live test used generated silent WAV audio and received an empty transcript as expected; that did not establish physical microphone operation on the user's Windows/Chrome setup.

## 11. Evidence, company information and gap ranking

Public GitHub evidence includes recently pushed repositories, language summaries, bounded dependency inspection and public activity. Student views display useful stack groups and charts instead of package-name dumps or raw PushEvent logs. Forks and dependency declarations are not treated as proof of personal mastery.

Coding integrations retain platform-specific coverage. Public accepted-problem records and dates can populate activity charts. Visible page observation is separate from a confirmed accepted submission. Missing/unavailable timing is not fabricated. Public profile handles alone do not prove ownership; HackerRank does not currently provide a complete solving-history integration.

Company resolution rejects generic JD boilerplate as an About section and avoids labelling all job skills as company-wide technologies. YC records are matched to company/batch; Wikidata and public job-source fallbacks remain. Descriptions, founders, industry, locations and per-listing salary information are shown when sourced. Founder status is not automatically converted into a CEO/CTO title. Unpublished contacts, complete office directories, guaranteed salary coverage and exhaustive company stacks are not invented.

Gap ranking uses requirement importance (40%), capped mention frequency (20%), literal role relevance (15%) and evidence/assessment gap (25%). These are heuristic preparation-priority weights, not validated hiring probabilities. ESCO concept resolution supports terminology alignment; it does not verify proficiency. O*NET integration is not implemented.

## 12. Optional private GitHub evidence

A GitHub App integration was prepared separately from Google login. It uses backend-protected encrypted user tokens, authorised installation/repository enumeration and explicit repository selection. Current private endpoints read repository names, language summaries and latest push metadata; they do not clone or execute private code.

Settings includes authorisation, repository loading/selection and disconnect controls. Public-profile analysis remains available independently. Private connection/challenge records are excluded from account export. Revoked/expired access produces reconnection guidance and is not counted as evidence that a skill is missing.

Private evidence is not inserted into public caches or forwarded to Gemini. A separate private-AI transmission feature is not implemented or authorised by public AI opt-in. The requested App configuration and live authorisation, selection, read-only, disconnect and revocation tests remain outstanding. Mocked adapter/isolation tests passed; that is not a completed live GitHub integration.

## 13. Adaptive learning

Coding now contains a learning path with a selected skill, short lesson, exercise and scored checkpoint. Offline content uses the reviewed bank. With explicit AI use enabled, the backend can generate a lesson, practical exercise and three scenario questions in the selected language. Answer keys are stored server-side in owner-scoped attempts rather than returned with the initial question packet.

AI practice adjusts the next level within 1–3 based on the previous checkpoint score; offline items remain uncalibrated level 1. Results are owner-protected and repeat submissions return the original result. Optional written exercise answers can receive AI feedback; that feedback is not independent verification of technical correctness or mastery. End-to-end student learning effectiveness and long-term curriculum coverage remain unmeasured.

## 14. Opportunity discovery and application preparation

An integration review was written before adopting the proposed external autofill/template components. No third-party autofill repository was copied. Separate open-source software licence fees, developer credentials, API terms and hosting/model costs are documented.

Backend adapters were implemented for Greenhouse employer boards, Lever employer boards and optionally Adzuna developer credentials. They use fixed provider hosts and validated board identifiers rather than arbitrary backend URL fetching. A labelled demo source supplies two demonstration vacancies. Filters, deduplication, simple confirmed-skill matching and eligibility-unknown notices support a shortlist. These adapters are not an exhaustive search engine or proof of fresh coverage of all employers. Live Adzuna and broad employer-board coverage remain unverified.

A confirmed master profile stores name, education, skills, project descriptions, target roles/location and availability. The user confirms facts; missing eligibility is not inferred. Preparation uses a server-side discovered job snapshot and confirmed profile facts to construct a package with employer, role, destination, answers and a downloadable plain-text resume. It reorders confirmed skills rather than inventing missing qualifications. Word-template generation via python-docx-template is not implemented; the current generated document is TXT.

## 15. Queue, approval and controlled execution

The application queue supports needs_input, ready_for_review, approved, submitted for the controlled demo, and manual_handoff for external listings. Updating availability invalidates prior approval. Approval binds to the exact package hash and expires after 15 minutes. Selected packages can be approved together, but preparation and final execution are distinct actions.

The controlled demo receiver records a confirmation and package hash in the same database transaction. Repeated execution of the same confirmed package reuses its receipt instead of duplicating submission. External employer packages produce manual handoffs without a submitted status or fabricated confirmation.

This is a controlled API-level demo workflow, not a completed universal browser-autofill or unattended employer-submission system. No employer-only submission credentials were obtained. A separate full demonstration website with Playwright-driven browser autofill, real external submission workers and robust uncertain-external-outcome reconciliation remains future work. Successful controlled database tests must not be presented as successful applications to real companies.

## 16. Deployment and operational preparation

Prepared files include a non-root Docker image with OCR dependencies, a Render web-service blueprint, separate self-hosted Compose/Caddy configuration, a placeholder-only .env.example, health/readiness checks and a private self-hosted pg_dump backup script. The extension's public API base URL is configurable; CORS must identify exact extension/hosted origins. PostgreSQL is not publicly exposed by the production Compose configuration.

Deployment instructions explain provider-issued HTTPS URLs, environment secrets, target-database migrations, release extension permissions/configuration, Google redirect setup and verification. The existing local setup was preserved. No hosting resource was purchased, no public deployment was approved/performed and no store package was published. Free-tier restrictions, cold starts, limited database retention/restore and separate model/API costs require review before provider selection. Production backup restoration, shared multi-worker rate limiting, monitoring and operational security remain unverified.

## 17. Current validation results

Fresh verification on 23 October: **62 Python tests passed**. All **14 JavaScript regression suites passed**, and extension JavaScript files passed syntax checks. Python tests used the disposable test database and mocked external boundaries where specified; passing them is not proof of live provider behaviour.

Coverage includes account ownership; first/returning mocked Google subjects; issuer/audience/signature/expiry rejection; nonce/state challenge flow; replay prevention; explicit linking; logout; answer memory; multilingual questions; multiple project choices; voice fallback; page extraction; stale-result protection; demo readiness; missing-helper recovery; queue content changes; approval expiry; duplicate demo execution; manual handoff; learning ownership; private-evidence selection/revocation handling; and OCR-engine-unavailable handling.

Live local checks confirmed backend readiness, database connection, Google authorisation-start configuration, authenticated demo skill-check retrieval and automatic review-mode entry. Physical microphone use, two native Google accounts, latest native LinkedIn/Naukri layouts, real private GitHub authorisation, scanned OCR and full public deployment remain unverified.

No new labelled evaluation dataset, inter-annotator agreement, precision/recall/F1 study, keyword baseline comparison or student pilot was conducted. No new claim of 545 ms end-to-end latency, hiring accuracy, assessment accuracy or student time savings is supported. Earlier local warm-API timings are not native-browser response-time measurements.

## 18. Recommended report wording and specifications

Suggested implementation description:

> Drive2Hire is a browser-integrated placement companion implemented using a Chrome Manifest V3 sidebar, FastAPI and PostgreSQL. It extracts information from supported active job pages, compares requirements with available resume and authorised profile evidence, reuses previously saved skill-check answers and generates preparation guidance. Local parsing provides an initial result, while optional Gemini services support enrichment, coaching and learning activities. The current review build opens an isolated demonstration workspace automatically. Application packages can be reviewed and approved as a batch; submission confirmation is demonstrated through a controlled receiver, while external employer listings use explicit manual handoff. Automated regression tests validate functional and ownership behaviour, but native-browser, provider and student-outcome evaluation remain separate validation tasks.

Hardware wording:

> An Intel Core i5-class processor, 8 GB RAM and 256 GB SSD may be listed as recommended development specifications, not experimentally established minimum requirements. The extension requires a supported Chrome environment; backend compute/database/OCR requirements are separate. Cloud-model use depends on internet access. Local model inference is not the configured deployment, and no universal minimum device specification has been benchmarked.

Do not describe current authentication as password registration, current review mode as requiring Google, the full interface as completely translated, OCR as locally verified, all skills as comprehensively assessed, all company facts as available, a handoff as a submission, or all current Chrome features as proven working. The immediate remaining review task is to confirm that version 0.5.22 opens the demo and successfully analyses the user's actual job page in native Chrome.
