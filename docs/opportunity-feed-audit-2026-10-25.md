# Evidence-aware opportunity feed: pre-implementation audit

25 October 2026. Inspected actual opportunities router, application models, Home integration and existing milestone/status documents. This document specifies proposed changes; it does not mark them implemented.

## 1. Existing versus missing

| Area | Existing | Missing / correction |
|---|---|---|
| Discovery | On-demand Greenhouse, Lever and Adzuna adapters; clearly labelled demo vacancies | Scheduled source registry, shared durable index, incremental ingestion, automatic per-student feed |
| Matching | Master-profile skill strings found in descriptions; sorted by matched count | Skill-specific project/coding/assessment evidence, eligibility logic, alternative requirements, provenance, uncertainty and match categories |
| Deduplication | Company/title/location tuple within one response | Stable requisition identity across refreshes; conservative cross-source linking. Existing tuple can incorrectly collapse distinct requisitions |
| Freshness | Response fetched_at timestamp | Separate source-posted/updated, first-seen, last-successful-check and last-seen times; closed/stale handling |
| Profile | Confirmed master facts, preferences, account state and saved assessment answers | Reuse parsed facts to avoid repeated entry; contextual confirmations, versioning, provenance and preference-aware rematching |
| Home | Provider/board/query controls, profile form and queue | Automatic feed, useful match explanations, Save/Not interested, persistent suppression, attention-first layout |
| Documents | Factual TXT package with reordered declared skills | Original upload preservation/version selection, reviewable factual changes, generated uploadable document, evidence-backed selection rather than keyword order |
| Approvals | Exact packet hash, expiring approval, owner-scoped queue | Job/document revisions and source closure checks at execution; inspected final attachment bytes |
| Execution | Controlled demo receipt committed with package; external manual_handoff | Browser-facing demo portal/upload workflow; permitted external adapters; asynchronous uncertainty reconciliation |

Existing /discover stores only the latest per-user discoveredJobs snapshot (up to 50), not a shared job index. /prepare requires that snapshot. A later discovery can remove earlier preparation candidates. No continuous scheduler is present in this flow. Existing demo receiver success does not establish real employer delivery.

## 2. Source capability and permission matrix

| Source | Discovery/details | Credentials and coverage | Submission | Terms, quota, attribution decision |
|---|---|---|---|---|
| Greenhouse Job Board | Documented public GET; employer-specific boards | No key for public GET; developer maintains reviewed employer-board registry; not a global search engine | POST requires employer-authorised Basic Auth; default to hosted form handoff | Read provider terms for intended aggregation/retention. Preserve employer/source link. No universal numeric quota assumed; conservative schedule/backoff required |
| Lever Postings | Documented employer-specific public postings and apply URLs | No student key for public discovery; global/EU boards must be configured deliberately | POST requires employer account API key; default hosted form handoff | Follow documented API terms/rate handling; retain source and apply link. No unlimited ingestion claim |
| Adzuna | Documented country/keyword/location search | Developer app_id/app_key; country/entry-level coverage must be tested | Redirect handoff, not universal submission | Free key is evaluation access. Current terms impose a 14-day organisational trial and subsequent licence requirements; account determines quotas. Required linked attribution needs improvement over current plain text |
| Fastlyy | Marketing site describes direct career-page monitoring and 15-minute sync | No documented public developer API identified in checked homepage/search results; partnership access remains unknown | No submission permission established | Do not implement undocumented endpoints or assume free reuse. API licence, quotas, redistribution and price require provider confirmation |
| Drive2Hire demo | Controlled fixture vacancies only | Local development, no external key | Controlled receipt only | Clearly label demonstration; never mix into real job results |

Sources checked: https://docs.greenhouse.io/job-board.html ; https://github.com/lever/postings-api/blob/master/README.md ; https://developer.adzuna.com/overview ; https://developer.adzuna.com/docs/terms_of_service ; https://fastlyy.com/ . Public retrieval documentation is not a blanket redistribution or submission licence. No Fastlyy code/data integration, new dependency or paid resource was added.

## 3. Proposed data model and worker

- job_sources: provider, board/region, reviewed usage configuration, attribution, enabled, interval, next_due, last_success, failure_count, ETag/Last-Modified and capability flags. Credentials are backend configuration, never source rows returned to clients.
- jobs: internal ID, source/requisition ID, employer, role, description, locations/work mode, structured requirements with supporting passages, application destination, content hash, nullable source_posted_at/source_updated_at, first_seen_at, last_seen_at, last_checked_at, availability state. Preserve source aliases instead of deleting provenance.
- ingestion_runs: source, bounded counts, start/end, result and sanitised error category. No resume, private code or credentials in logs.
- opportunity_decisions: account, job, material revision, saved/dismissed/preparing. A dismissed job stays hidden unless materially changed; minor timestamp changes do not resurface it.
- opportunity_matches: account, job revision, profile/evidence revision, category, supporting evidence references, preference checks and unresolved facts. No hiring-probability field.
- evidence references: skill/project scope, provenance type, observed/confirmed time, consent/access status and supersession. Do not duplicate private source code into the shared index.
- application packages: extend existing owner-scoped packages with immutable job, answer and document versions. Preserve existing records and migrations; no destructive replacement.

Run a separate backend worker against the same PostgreSQL database. A one-minute tick leases due sources, with a database lock/lease preventing duplicate ingestion across workers. Fetch each source once, then match its jobs to accounts. Use conditional HTTP requests when supported, bounded concurrency, Retry-After, exponential backoff/jitter and source-specific intervals. Update a source transactionally only after complete successful retrieval; partial pagination/errors must not close unseen jobs. Confirm removal using successful complete refreshes and a configured grace policy. Mark stale rather than claim fresh when source checks fail.

Only extract changed descriptions; deterministic extraction can run first. Cache optional Gemini enrichment by content/model/schema version. A source update or relevant account evidence revision invalidates affected matches. Feed reads use the index, not a fresh external fetch per student. Backend operation continues only while the worker and database are running.

## 4. Matching contract and first implementation slice

First real discovery adapter: Greenhouse, using a developer-maintained registry of reviewed employer boards, hidden from everyday student Home. Existing adapter is reusable but needs pagination/completeness, provenance, timestamp and persistence work. Employer coverage must be measured; no global coverage claim.

First apply confirmed hard constraints: roles, location/work mode, explicit experience and eligibility. Unknown graduation/eligibility/access stays unknown, never false. Then map required/preferred skills and alternatives to relevant evidence references. Resume mentions remain self-report; repository dependencies alone do not establish applied competence; quiz answers remain assessment observations. Revoked/private/unavailable evidence is unavailable, not proof of absence.

Proposed categories: strong matches when confirmed preferences fit and required evidence criteria are satisfied; worth considering for relevant roles with manageable gaps; needs clarification when consequential criteria remain unknown. Exact thresholds and requirement interpretation need fixture validation before enabling labels. Explain two or three concrete reasons and uncertainties; do not display invented qualification percentages. Limited evidence must not permanently exclude a beginner from optional opportunities.

Smallest complete slice: reviewed Greenhouse boards → worker/index → conservative identity and stale handling → evidence-referenced feed → Home reasons and Prepare/Save/Not interested → existing exact package review → explicit external handoff. Keep demo listings separate. Questions arise only for unresolved skill/project/eligibility/application facts, reusing context-specific saved answers.

## 5. First submission workflow

Real external jobs: prepare and inspect materials, then explicitly labelled manual handoff. This is not submission. Existing demo execution records a local receipt; extend it into a controlled browser portal with attachment upload, field mapping, final content review, approval and receiver confirmation before claiming a tested full browser workflow.

Preparation approval and final sending approval remain separate. Bind final approval to employer, requisition, exact destination, document bytes and answers; invalidate on material change. Recheck availability before execution. Require separate user decisions for consequential/sensitive fields. Preserve original resume; suggested improvements are optional, never insert unsupported skills or block application on every preferred skill. Unknown outcome must not trigger blind retries. External adapters require independently established permission and credentials, not student-owned employer API keys.

## 6. Cost and freshness assumptions

No paid provider/dependency selected. Public-feed retrieval does not require student API keys. Hosting/worker uptime, PostgreSQL storage/backups and network traffic consume resources; free hosting may sleep or restrict background workers. Optional Gemini calls have separate quotas/costs. Adzuna ongoing use needs its applicable licence, not an assumption of permanent free access. Fastlyy partnership cost is unknown.

Initial engineering target: due-source scan every minute; configurable conservative source fetch interval (proposed 15–60 minutes, pending source rules and capacity checks), not a promise of every-minute job freshness. Store and display actual last successful check. Source-posted time remains unknown when absent: do not substitute discovery or updated time. No early-application interview uplift is claimed.

## 7. Required tests and release gates

- Matching: identical resume keywords with different evidence yield distinguishable reasons; self-report vs project vs quiz separated; alternatives, required/preferred, senior-role mismatch and unknown eligibility tested. No invented percentage output.
- Freshness: failed/partial pagination cannot close jobs; successful removal/grace, reopen, changed content, missing posted time and stale outage tested with controlled clocks.
- Identity: distinct requisitions with identical titles/locations survive; repeated source IDs update once; cross-source aliases retain provenance; workers cannot ingest same lease concurrently.
- Account isolation: two accounts see only their own evidence, preferences, saved/dismissed jobs and packages; private evidence never leaks into shared jobs.
- Changed profile/resume: rematch only affected entries; retain original; changed document/destination/answers revoke approval; dismissed unchanged jobs remain suppressed.
- Revoked access: preserve unavailable status, remove private imported evidence according to deletion controls, avoid declaring skill absence or sending private contents to an external LLM without separate consent.
- Execution: missing required answer, stale/closed job, expired approval, changed hash, duplicate clicks/concurrent execution, network timeout, unknown outcome reconciliation and manual handoff without false submitted status.
- UI: automatic feed without provider controls, empty/error/stale states, keyboard/reader labels, quick replies plus typing, and no repeat questions already confirmed in equivalent context.
- Measure active student effort separately from background time. Evaluate relevance and extraction against labelled fixtures/student pilot before claiming accuracy/time savings.

Next task is the first implementation slice above. This audit intentionally makes no runtime or real employer integration completion claim.
