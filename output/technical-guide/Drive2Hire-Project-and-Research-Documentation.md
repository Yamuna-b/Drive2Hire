# Drive2Hire Project and Research Documentation

Implementation reference build 0.5.47. Documentation updated 1 November 2026. Operational setup and measured evaluation status must be checked against the deployed version.

## Measurement scope

**We do not currently measure an absolute percentage of a person's skill.** We operationalise several observable quantities: evidence availability for a named skill, correctness on selected questions, coverage of a job's extracted skill list, and preparation priority. None is interchangeable with mastery, employability or probability of selection.

> We cannot justify 70% Python mastery from a resume and repository. Our present system reports evidence support and scores on specified assessment items. A job-level percentage summarises evidence coverage under a disclosed rubric. Establishing a calibrated proficiency percentage would require a defined competency framework, representative performance tasks, reliable assessment and validation against expert judgements.

The unit of analysis must be named every time: one skill claim, one quiz, one job comparison or one evaluation dataset. A percentage without its denominator and interpretation is incomplete.

### Score dictionary

| Quantity | Unit and denominator | What it means | What it does not mean |
|---|---|---|---|
| Evidence strength E | One skill; weighted source indicators, 0–1 | A heuristic input to preparation priority | Probability that the student knows the skill |
| Candidate status | One skill; rule-selected category | How available candidate evidence supports the claim | Verified mastery or complete absence of ability |
| Assessment fraction A | Correct graded applicable items / graded applicable items | Performance on those items | Percentage of the whole subject mastered |
| Job readiness C | Sum of per-requirement coverage credits / requirement count | Coverage of the extracted job skill list | Hiring probability or algorithm accuracy |
| Preparation priority P | Weighted importance/gap index, 0–100 | What deserves attention first | A proficiency score; a larger number means a larger preparation need |
| ATS heuristic score | Resume keyword/text checks | Advisory resume feedback | An employer ATS result or acceptance guarantee |
| Extraction precision/recall/F1 | Predictions against labelled skill sets | Extraction performance on a specified dataset | Student competence |
| Classification accuracy | Correct predictions / labelled classifications | Agreement with the chosen reference rubric | Percentage match of a particular student |

## Construct, observation and inference

“Python proficiency” is a latent construct. Resume mentions, code metadata and quiz choices are observations. A rule converts observations into a support judgement; that inference must remain narrower than the construct.

Examples:
- A repository language count can support that Python appears in a repository. It does not prove the student wrote that code, understands it or can implement a new solution.
- An accepted algorithm problem supports a particular observed platform outcome. It does not establish production API design or teamwork ability.
- An articulate answer can describe experience. It does not prove ownership of the project.
- No available public repository is an observation about access/evidence, not proof of no experience.

The system supports self-directed preparation. It must not be presented as an autonomous employment eligibility decision-maker.

## End-to-end algorithm and ownership of the implementation

1. The extension identifies the active tab and reads supported visible job content after the configured analysis choice.
2. Page-specific selectors, structured content and fallback extraction produce a job snapshot with URL/title/company/description where available.
3. The local parser cleans recognised interface boilerplate, resolves known skill aliases and searches catalogue terms using boundaries.
4. Requirement indicators and section context assign required/preferred priority. Ambiguous extraction remains a limitation.
5. The candidate evidence engine compares each canonical skill against the supplied profile/resume/project/GitHub/topic inputs.
6. Applicable stored question answers are reused. New questions are selected and graded server-side.
7. Explicit rules produce skill statuses and a job evidence-coverage percentage.
8. A separate weighted function ranks preparation needs; explanations expose its component values.
9. Optional Gemini extraction/coaching/refinement runs where enabled. Initial local results do not wait for it.
10. Account ownership, caching and request-generation checks control persistence and stale-result handling.

The custom work is the integrated extraction, evidence comparison, scoring, memory and workflow implementation. The project uses established rules, weighted sums and standard metrics; those techniques should not be claimed as newly invented machine-learning algorithms.

## Local extraction: detailed mechanism

### Cleaning and canonicalisation

Known page boilerplate is removed. Skill aliases map supported variants to a canonical name. Word-boundary matching reduces substring collisions; technical symbols require special handling. Catalogue matching can identify only known terms/aliases and can fail on context, uncommon terminology, negation and overly broad concepts.

### Requirement context

Required/must/mandatory wording and recognised requirement headings influence required classification; preferred/nice-to-have/bonus wording influences preferred classification. The parser retains current-job source phrases where supported. The default treatment of ambiguous terms is an implementation heuristic, not an expert-validated semantic interpretation.

### Repetition and duplicates

Extracted skills are consolidated. Gap ranking removes exactly duplicate case-folded lines before mention counting and caps its frequency contribution at five mentions. Paraphrased duplicate blocks can still inflate counts. Frequency is not proof of business importance: a skill mentioned once can be essential.

### ESCO

ESCO concept resolution is a terminology alignment aid. It does not turn a detected keyword into verified proficiency or provide a validated student score. O*NET integration is not currently implemented. Do not claim a complete ontology-based competency model.

## Candidate evidence and the current four labels

Evidence detection currently uses normalised skill names against available text and exact topic-name matches. It does not perform a complete semantic analysis of repository code.

| Evidence indicator | Current observation |
|---|---|
| Profile | Canonical skill exists in profile skills |
| Resume | Skill term appears with boundaries in supplied resume text |
| Project | Skill term appears in supplied project evidence text |
| GitHub | Skill term appears in supplied GitHub evidence text |
| Coding topic | A successful platform result contains an exact matching topic with a positive count |
| Interview example | Matching question and a sufficiently long answer not rejected by recognised negative wording |

These are availability indicators, not independent proofs. The label “manually added profile skill” is a current output string; profile skills may also originate from parsing/import, so that label is not a complete provenance record.

### Actual decision rules

- No evidence: internal status `missing`; displayed Missing, or Unverified when the legacy proficiency answer explicitly indicates none.
- Evidence exists but declared level is weak/beginner/learning: internal `weak` and generally Partially Supported.
- No GitHub/topic corroboration, or only one evidence source: internal `weak`.
- A self-reported interview example alone: displayed Unverified, internal `weak`.
- Otherwise: internal `matched`, displayed Supported.

Legacy self-report parsing recognises simple phrases for none/weak/strong. A “none” answer currently clears evidence for classification. This is simplistic conflict resolution, not a complete provenance-aware policy. Structured years/confidence and chosen repository links are attached to findings as declared metadata; they are not a validated conversion from years to mastery.

### Important caveats in the current code

1. Resume + profile + project can still be partial without public/topic corroboration. This can disadvantage students with private evidence.
2. The same underlying project can appear in several sources; current indicators are not fully deduplicated by origin or statistical dependence.
3. A single positive coding-topic count is enough to trigger that indicator. Count volume, task difficulty and recency are not calibrated in this rule.
4. Legacy self-report matching is lexical and English-oriented; it is not a validated multilingual interpretation model.
5. “Unverified” has two internal paths, but both receive zero coverage credit in the current implementation.
6. Whether a rich evidence source exists in the product is separate from whether it reaches a particular request's scoring fields. API callers can omit evidence; source population and truncation must be audited end to end.

## Current job coverage/readiness calculation

Source: backend/routers/job.py, _build_readiness.

C = round(100 × (Supported count + 0.5 × Partially Supported count) / unique requirement count).

Required AND preferred skills are included with equal coverage credit. Required entries are processed first, so canonical duplicates keep required category. Both Missing and Unverified receive zero credit. Internal weak includes written-only Unverified cases, so counting all internal weak findings is incorrect for the current score.

Example: 3 Supported + 1 Partial + 1 Missing across 5 requirements gives 100 × 3.5 / 5 = 70. This is evidence coverage, not 70% proficiency, eligibility or hiring probability. If no requirements are extracted, score_defined=false; numeric zero is compatibility output, not a meaningful 0% match. Python round uses ties-to-even rather than universal half-up rounding.

## Preparation-priority calculation

For skill s:

`P = round(100 × (0.40R + 0.20F + 0.15L + 0.25G), 1)`

- `R = 1` required, `0.5` preferred.
- `F = min(mention_count, 5) / 5` after exact-line deduplication.
- `L = 1` if the canonical term occurs in the title; otherwise `0.7` for a body occurrence or `0.3` with no occurrence.
- `G` is the evidence/assessment gap below.

Evidence strength:

`E = min(1, 0.55B + 0.20J + 0.15T + 0.10U)`

Here B means GitHub **or** coding-topic evidence (one combined indicator, not 0.55 each), J project evidence, T resume evidence and U profile evidence. An interview example alone does not receive a positive E weight.

Without graded items, `G = 1 − E`. With applicable graded assessment fraction A:

`G = 0.65(1 − E) + 0.35(1 − A)`

Typed-only ungraded answers are excluded from A. If the internal status is matched and A is absent or at least 0.75, the rounded priority is multiplied by 0.35 and rounded again. The final thresholds are High ≥70, Medium ≥45, otherwise Low.

The sequence matters: base priority is rounded before the supported-skill reduction. All weights, thresholds and the 0.35 multiplier are initial design heuristics. No optimisation study established them as best values. E=0.8 is a weighted evidence index, **not** an 80% confidence or mastery estimate.

## Examples directly executed against the current classifier

Synthetic one-skill Python job; these verify output behavior, not student accuracy.

| Input | Label | Coverage / 100 |
|---|---|---|
| No evidence | Missing | 0 |
| Profile only | Partially Supported | 50 |
| Resume only | Partially Supported | 50 |
| Written example only | Unverified | 0 |
| Profile and GitHub | Supported | 100 |
| Weak level with GitHub | Partially Supported | 50 |
| Explicit no familiarity | Unverified | 0 |

The full function results are in executed-examples.json. Quiz results influence preparation priority, not the coverage label directly. A Supported skill can retain coverage credit despite wrong quiz answers; these outputs must be explained separately.

## Assessment design and measurement limits

The reviewed bank has 29 items across 22 skill labels. Questions are selected by extracted skill, not by a complete role competency blueprint. Correct choices are checked against server-side keys in owner-bound attempts. Completed results are idempotent. Saved answers are keyed by stable IDs/revisions; the user can request review. Changed items may be asked again.

`Quiz percentage = 100 × correct_graded_items / graded_items`

“I don't know” is retained as a non-correct choice. Typed alternatives are retained with correctness null and excluded from the graded denominator. Such alternatives can inform coaching, but they are not an objective grade.

Two correct items out of two produce 100% on those items, not 100% subject knowledge. Items are too few and not necessarily independent or representative. No reliability estimate, calibrated difficulty model, item-response model, cheating resistance or test/retest study supports broad proficiency claims. Saved answers reduce burden but can become stale; there is no established periodic revalidation interval.

## Optional AI learning and written feedback

The separate learning path can generate a short lesson, exercise and three questions when the user enables AI. The next level is bounded to 1–3 and adjusted by the prior checkpoint score. Offline bank content remains uncalibrated level 1. Answer keys stay server-side during a session.

Generated questions/keys and written-answer feedback can be wrong. Schema validation checks structure and bounds, not pedagogical or factual correctness. Scores on model-generated items are not independently validated competency grades. No sandboxed coding execution or performance-task grading is implemented in this path. Do not call the level adjustment a psychometrically validated adaptive test.

## ATS heuristic, separate from skill measurement

The local advisory ATS score starts at 50. JD keyword coverage contributes up to 30; without JD skills the implementation uses a bounded resume-skill richness bonus instead. Formatting flags deduct 8/4/1 points for error/warning/info; action-verb matches contribute up to 10; word-count bands contribute up to 10. The result is clamped to 0–100.

This is a text/formatting heuristic. The function's comments and actual operations should not be treated as an external ATS standard. Structural file warnings appended later are not necessarily recomputed into that numeric score. Never describe the output as a score returned by an employer's ATS or a guarantee of passing screening.

## Gemini's precise role and limitations

Gemini may enrich requirements, generate coaching, generate learning content or transcribe explicitly consented audio. Local initial matching can run without it. LLM extraction requests structured output and checks bounded names and source quotes against the supplied JD. That reduces unsupported extraction but does not prove the semantic correctness of every canonical name or priority.

Prompts treat supplied text as data; structured validation, limits and fallback handling provide additional boundaries. They do not eliminate prompt-injection or hallucination risks. Local scoring rules remain deterministic for fixed inputs; enabling model enrichment can change extracted inputs and therefore change the eventual score. Deterministic arithmetic is not a guarantee of correct inputs or valid construct measurement.

## Evaluation protocol required for scientific claims

### Separate evaluation tasks

Evaluate (a) skill extraction, (b) evidence classification, (c) question validity/reliability, (d) priority usefulness, (e) latency/reliability, and (f) active student effort. One overall accuracy number cannot substitute for all six.

### Dataset and labels

Collect consented/anonymised candidate examples and permitted job descriptions across roles and difficulty levels. Define canonical skills and an evidence-status annotation rubric first. Use independent expert labels, record disagreements and adjudicate. Document sample sizes, class supports, source dates and inclusion/exclusion criteria. Choose pilot/sample sizes through study design rather than inventing a convenient number as if already collected.

Split by candidate and job/source families as needed; avoid putting the same resume, near-duplicate posting or derived answer on both sides of the split. Freeze weights and the bank before held-out testing. Record the exact parser/model/configuration version.

### Extraction

TP is a correctly extracted gold skill; FP an extra incorrect skill; FN a missed gold skill. Use `precision=TP/(TP+FP)`, `recall=TP/(TP+FN)`, `F1=2PR/(P+R)`. Report alias matching policy, boundary cases and micro/macro aggregation choices. Keyword presence alone is not a gold annotation.

### Classification and agreement

Use all four supported status labels and publish a confusion matrix and per-class support, precision, recall and F1. Classification accuracy is correct labels divided by labelled instances. Macro-F1 weights classes equally; weighted-F1 weights by class support. Majority-class behaviour can inflate accuracy. Expert agreement must be measured separately, with a suitable agreement statistic and documented assumptions.

The current evaluation utility still names one class Verified while the runtime uses Supported. Align that schema deliberately before a study; do not silently equate independently verified competence with source support. The utility's Wilson interval assumes independent instances; many skills from the same candidate/job violate simple independence, so consider clustered resampling or a suitable hierarchical analysis.

### Baselines and ablations

Compare plain keyword matching, the local parser/evidence rules, optional Gemini extraction and the combined workflow on the same held-out tasks. The existing utility's baseline is the current catalogue parser, not a separately verified commercial ATS. Ablate resume-only vs additional evidence, with/without assessment, and with/without priority components. Report whether differences persist beyond a few selected examples.

### Weight sensitivity and calibration

Vary plausible weights on development data and examine rank stability and expert-rated action usefulness. If weights are tuned, keep tuning separate from the final test set. Calibration plots/Brier score make sense only after defining a genuine probabilistic target; applying them to an arbitrary priority index does not turn it into a probability.

### Student study

Measure active student time separately from background runtime. Record corrections, repeated questions, interruptions, completion rate, task success and accessibility feedback. Compare the same tasks manually vs assisted, accounting for order/learning effects. A tiny convenience pilot is formative evidence, not proof of general population effectiveness. Do not claim measured time savings before conducting the study.

## Engineering reliability, security and privacy

Ownership is resolved through backend sessions, not client-supplied user IDs. Session hashes are stored in SQL. Google uses verified subject identity and explicit legacy linking. Current review mode uses separate anonymous accounts; it is not a shared global login or a removal of backend ownership checks. Cached profile display alone does not establish a valid backend session; the recent session fixes address this distinction.

Resume upload processing reaches the backend; local OCR may write temporary render images and delete them afterwards. Raw resume text is retained in the browser unless deleted. Derived account state can be persisted in PostgreSQL. Optional model and speech providers have separate data handling; do not claim complete local-only privacy. Private GitHub tokens are encrypted backend-side; private metadata is not automatically sent to AI. No claim of regulatory certification is established.

Public handles do not prove ownership. Repositories may contain copied/group work and public signals may be sparse. No private access is inferred. Browser permissions and user consent are not substitutes for platform permission. Page-layout changes, rate limits, provider errors and unavailable evidence are expected failure modes, not reasons to invent facts.

## Data model and traceability

Key persisted entities include users, hashed auth sessions, Google subject mappings/challenges, owned user state/question memory, learning attempts, application packages/approvals/receipts and optional encrypted GitHub connections. Legacy tables may remain for preserved data. A schema table's presence does not mean every proposed feature is live.

For defensible outputs retain: job snapshot/version and source time; canonical skill; evidence source and claim scope; derived status; score components; question IDs/revisions; applicable assessment reference; model/version/fallback metadata; algorithm/configuration version. Not every ideal provenance field or reproducibility artifact is currently exposed/persisted; this is also a concrete improvement checklist.

No global peer percentile, universal skill graph, trained candidate-ranking model or calibrated confidence interval for each student's proficiency is currently implemented.

## Code and implementation map

| Subject | Current source location |
|---|---|
| Extraction/catalogue/aliases/context | backend/services/jd_parser.py |
| Candidate labels/readiness | backend/routers/job.py: _build_readiness |
| Source weights and ranking | backend/services/gap_priority.py: prioritize |
| MCQ selection/memory/grade | backend/routers/assessment.py |
| Additional reviewed questions | backend/services/interview_bank.py |
| Localised question text | backend/services/interview_language.py and backend/data/interview_locales.json |
| ATS advisory arithmetic | backend/services/ats_checker.py |
| LLM output/source quote checks | backend/services/llm_extraction.py |
| Bounded model requests | backend/services/gemini.py |
| Generated learning | backend/routers/learning.py |
| Public/private GitHub | backend/services/github_evidence.py and backend/routers/private_github.py |
| Metrics/benchmark protocol | evaluation/metrics.py and evaluation/README.md |
| Live page/async flow | extension/content-scripts/job-page-extractor.js and extension/side_panel/guided-analysis.js |

## Changes needed before claiming calibrated skill proficiency

These are recommendations, not completed features:

1. Define subskills and behaviour-based performance levels with expert-reviewed rubrics.
2. Separate source availability, ownership, task performance, recency and uncertainty.
3. Resolve conflicting evidence explicitly instead of equating source count with competence.
4. Unify assessment effects across classification, coverage and priority; fix the failed-quiz/high-readiness inconsistency.
5. Keep the now-consistent zero coverage for Unverified and test both internal paths against regressions.
6. Distinguish not assessed/insufficient evidence from missing, including zero extracted requirements.
7. Expand and independently review the question bank; measure item quality and reliability.
8. Add controlled coding/performance tasks if making claims about practical ability, with secure execution and ownership controls.
9. Account for correlated sources, private/group work, stale answers and repeated testing.
10. Conduct held-out evaluation and student usability/accessibility studies before publishing accuracy or benefit percentages.

## Custom implementation and external services

**Implementation summary:** We built the browser-to-backend placement workflow: selected-job extraction, catalogue normalization, multi-source evidence comparison, rule-based labels, reproducible coverage and preparation-priority calculations, account-scoped question memory, public-job indexing and filtering, and reviewed application preparation. Gemini is optional language assistance; it is not our webpage reader, database, authentication system or scoring function.

This is an engineering and system-integration contribution. We do not claim to have invented weighted sums, regular expressions, OAuth or a foundation model.

### Responsibility map

| Component | Technology | Our implementation responsibility |
|---|---|---|
| Interface | Vanilla JavaScript, HTML, CSS | Side panel, onboarding, chatbot-style questions, choices and typing |
| Browser integration | Chrome Manifest V3 | Worker, content scripts, permissions and active-page orchestration |
| Backend | Python, FastAPI, Uvicorn, Pydantic | Routes, input validation, extraction, comparison and scores |
| Persistence | PostgreSQL, SQLAlchemy, Alembic | Account ownership, sessions, state, packages, index and migrations |
| External HTTP | httpx and supporting requests usage | Provider adapters, timeouts and failure handling |
| PDF handling | pypdf and pypdfium2 | Resume extraction and PDF-related processing |
| Optional language service | Configurable Gemini HTTP API | Extraction or generation where enabled; validate and handle failure |
| Tests | pytest and Node assert/vm | Backend fixtures and controlled Chrome API tests |

Local rules run mainly on the Python backend. Local does not mean the entire product is offline or browser-only. This frontend is not React. Webpage reading uses DOM and structured JobPosting data; it is not Selenium or OCR.

## API request explained step by step

1. A user action or configured trigger starts a JavaScript handler.
2. Chrome obtains a selected-job snapshot and available candidate context.
3. The extension sends JSON with fetch to the configured backend. Protected routes receive the Drive2Hire bearer session token.
4. FastAPI matches the URL and Pydantic validates declared types and constraints.
5. Authentication dependencies resolve the session owner where required. Python services compute outputs or call providers.
6. SQLAlchemy reads/writes permitted records and commits changes. The backend returns JSON.
7. JavaScript renders results and handles errors without treating stale data or opened links as successful actions.

| Endpoint | Purpose |
|---|---|
| POST /job/requirements | Extract requirements for guided analysis |
| POST /job/analyse | Compare candidate signals and return labels/coverage/priority |
| POST /practice/interview/start | Start or resume an account-owned attempt |
| POST /practice/interview/grade | Grade fixed choices and save typed alternatives |
| GET /opportunities/feed | Read personalized indexed opportunities |
| GET or PUT /opportunities/filters | Read/save job preferences |
| POST /opportunities/prepare | Prepare a selected vacancy package |
| POST /opportunities/approve | Approve exact reviewed package content |
| POST /opportunities/queue/{id}/greenhouse/submit | Configured authorized-board submission |
| GET /health | Basic backend/database health |

Consult /openapi.json on the running backend for the actual schema. Health success is not proof of Google login, Gemini generation, source freshness or employer submission.

### Data flow

```text
Selected job → DOM/JSON-LD snapshot → API validation → normalized requirements
Candidate resume/profile/projects/repositories/topics → evidence indicators
Requirements + indicators → labels → coverage + preparation priorities
Job-relevant question bank → guided chatbot → server grading → account memory

Public employer boards → periodic worker → shared index → filters → Home jobs
Selected vacancy → factual materials → review → exact approval
→ authorized submission OR employer handoff → separately labelled outcomes
```

## Fully worked preparation calculation

For required Python, two canonical mentions, present in title, profile + resume + GitHub, no quiz:

```text
R = 1
F = min(2,5)/5 = 0.4
L = 1
E = 0.55 + 0.15 + 0.10 = 0.80
G = 1 - 0.80 = 0.20
Base P = round(100 × (0.40 + 0.08 + 0.15 + 0.05),1) = 68.0
Supported and no applicable quiz → final P = round(68.0 × 0.35,1) = 23.8
Final priority = Low
```

This 23.8 is preparation priority, not Python proficiency. E=0.80 is an evidence index, not 80% certainty. Weights are policy choices, not learned optimal parameters.

At A=0.74 a matched skill does not receive the reduction; at A=0.75 or 0.76 it does. That discontinuity must be disclosed and examined through sensitivity testing. The calculation first rounds the base score, then applies and rounds the reduction.

## Independent response reminders and assessment integrity

 We do not claim that a browser quiz proves independent authorship. We keep fixed-choice grading and account checks on the server. Our guided chatbot presents one question at a time, offers choices and typing, and reuses saved answers to reduce repeated effort. During an opted-in skill check, local reminders warn about tab switches, copying question text and activation of known AI websites. They encourage independent answers but do not prove misconduct or change the score.

### Current reminder mechanism

| Event | Mechanism | Response |
|---|---|---|
| Same-window tab activation | chrome.tabs.onActivated | Inline warning during enabled assessment |
| Known AI tab activated | chrome.tabs.get and exact hostname list | Independent-answer reminder; no AI-use verdict |
| Question text copied | document copy event and selection origin | Reminder without blocking copy |
| Assessment document becomes hidden | visibilitychange | Reminder visible on return |
| Assessment chat destroyed | Listener cleanup | Monitoring for that instance stops |

Source: extension/side_panel/assessment-reminders.js, mounted through guided-chat.js. The checkbox explains scope. No browsing records are stored or uploaded by this module; it does inspect the activated tab URL locally. The browser tabs permission is already present.

**Not detected reliably:** another device, another application, a helper, screenshots, unknown AI sites, navigating within the same tab, AI already open before enabling reminders, or every clipboard method. Other windows are not included in the same-window tab listener. Restricted pages may limit tab information. Native Chrome behavior still needs hands-on verification; controlled JavaScript tests do not replace it.

Chatbot appearance improves guidance, not cheating resistance. Never say that a support-chat layout prevents students using AI. Proposed stronger assessment includes novel practical tasks and project walkthroughs, with consent and human review; it is not implemented proctoring.

## Live jobs and the application workflow

The public worker polls configured Greenhouse/Lever employer boards, persists real snapshots, and schedules successful sources after 30 minutes. Failures back off. Home reads the shared index and applies saved filters/evidence matching. It is not a search of every internet resource.

The Settings 30/60-minute choice controls the Home feed timer; it does not change the shared worker schedule. Closing the sidebar stops its UI timer. The separate worker must remain running for indexing. A previous successful refresh is not proof that the service remains up today.

Role, location, type, work mode and experience filters are currently lexical. Unknown data can exclude jobs under strict filters. Title-pattern experience levels are not a complete verified comparison of required years. More employer boards and richer structured filtering can improve coverage.

Auto apply currently begins preparation/review. It does not authorize unattended submission. Review and approval bind to the exact content and destination; changes invalidate approval. Direct Greenhouse submission requires the authorized employer board/key on the backend. Opening the employer page is handoff, not submitted. User-reported outcomes are separate from API acknowledgments. Uncertain timeouts must not be blindly resent; duplicate guards protect the supported route.

## Security and persistence to explain accurately

Google sign-in validates identity and maps the verified subject identifier to the Drive2Hire account. Drive2Hire issues its own opaque session; SQL stores its SHA-256 hash, owner and expiry. Random high-entropy session tokens differ from human passwords. Google-only login never requires the Google password, Gmail inbox access or email sending permission.

Authorization resolves the owner from the bearer session, rather than trusting a request's user ID. A hidden frontend button is not a security boundary. Production also requires HTTPS, safe configuration, restricted database networking, backups and operational verification.

The architecture is not stateless: PostgreSQL can store account state, answers, prepared resume content, packages, approval and submission records, plus the public index. Browser storage also holds local state. Private-repository authorization does not authorize sending its content to Gemini. Legacy password-related code/tables can remain for migration and should not be silently deleted or merged.


# Detailed Technical Reference

## Measurement and scoring

### Scope of Python competence measurement
We do not establish an absolute Python mastery percentage. We observe evidence and performance on selected questions. A mastery claim requires a defined competency blueprint and validated tasks.

### Interpretation of a coverage result
Name the screen/metric. Job readiness is evidence coverage over extracted requirements. A quiz percentage is correct items over graded items. Priority is a preparation index. None is automatically 70% skill or 70% hiring probability.

### Skill classification mechanism
The backend checks profile/resume/project/GitHub/topic evidence and simple legacy self-reported level rules. Sparse or weak evidence is partial; stronger corroborated evidence may be Supported. These are source-support judgements, not independent mastery verification.

### Partial support credit
It is an initial coverage-credit design choice. We have not shown that partial evidence represents exactly half the real competency. Its influence needs sensitivity analysis and expert validation.

### Precision of skill estimates
That precision would be misleading without calibrated measurements. A categorical support label with provenance and a small quiz score is a more honest representation of current evidence.

### Priority weight rationale
They express a proposed preparation policy favouring requirement importance, then frequency, relevance and gap. They are not learned or experimentally optimal. Development-data tuning and held-out evaluation are future work.

### Required skill importance
Not currently. Required/preferred findings have equal credit in the coverage percentage. Mandatory importance contributes more in preparation priority. These are separate functions.

### Critical gaps and aggregate scores
Yes, a simple average can dilute a critical requirement. We should show mandatory gaps explicitly. Hard eligibility constraints need separate user-confirmed handling; an aggregate percentage cannot establish eligibility.

### Evidence strength interpretation
No. It is a weighted indicator sum used in priority. No probabilistic calibration establishes 80% likelihood of competence.

### Public evidence weight
The implementation assigns it stronger evidence weight than a textual claim, but the value is heuristic. It does not account fully for code ownership, copying, group contribution or task complexity.

### Combined repository and topic indicator
No. The current public indicator combines GitHub or coding-topic evidence into one 0.55 contribution. Do not double-count it when explaining the formula.

### Evidence source dependence
No. A resume, profile and repository may describe one project. Current source indicators do not fully model dependence. Claim-level provenance and contribution-aware evidence are improvements needed.

### Empty requirement sets
The current code sets score_defined=false when there are no requirements and retains numeric zero only for compatibility. Interpret it as not assessed.

### Assessment results and coverage
Currently it increases preparation priority but does not directly change the readiness status/percentage. This is a known scoring inconsistency, demonstrated in the worked examples. A unified fusion rule is proposed, not already implemented.

### Unverified coverage credit
No. In the current implementation both written-only and explicit no-familiarity Unverified cases receive zero coverage. Internal status alone does not determine the current score.

### Declared experience and scores
Structured years/confidence are stored as declared context. There is no validated years-to-mastery conversion. One year of repeated simple tasks is not equivalent to one year of diverse advanced work.

## Extraction, context and evidence

### Lexical matching and evidence interpretation
Local extraction includes a catalogue, aliases, boundary handling and requirement-context rules. The evidence/assessment/workflow layers extend beyond extraction. Still, the local text matching is largely lexical; it is not a complete semantic understanding system.

### Token boundaries and overlapping names
Boundary-aware matching and catalogue/alias handling reduce such collisions. Symbol-containing names need specific handling. Regression tests cover selected cases, not every term.

### Unknown skill terminology
They may be missed by the catalogue. Optional LLM extraction can expand coverage if it returns supported source evidence. Unknown terms and unassessed skills should remain visible as uncertainty rather than being invented or silently graded.

### Requirement category uncertainty
No. Section headings and cue words are heuristics. Ambiguous wording, nested requirements and negation can defeat them. Extraction needs expert-labelled error analysis.

### Evidence phrase grounding
It proves a phrase exists in the supplied text. It does not guarantee the canonical name or required/preferred interpretation is semantically correct.

### Frequency and importance
Only weakly. Exact duplicate lines are removed and frequency is capped, but copied/paraphrased content can still bias it. Requirement and role-context signals are separate because frequency alone is inadequate.

### Exaggerated resume claims
Textual mentions are claims. Additional sources and assessment can provide support, but the current system cannot guarantee truth. It is a preparation assistant, not an independent credential verifier.

### Repository authorship
No. Public repositories can be forks, copied code or group work. The public collector labels/excludes forks in its evidence processing, but full contribution and ownership verification is not established.

### Dependency metadata interpretation
No. A dependency declaration supports that a project declares a technology. It does not prove meaningful use or personal mastery. The UI intentionally avoids dumping dependencies as if they were achievements.

### Coding topic and language scope
No automatic general equivalence exists. The current topic indicator uses matching topic names and positive counts, so topic evidence should be interpreted narrowly. A principled topic-to-competency map would require validation.

### Private project evidence
Unavailable public evidence should not be interpreted as no ability. Optional selected-repository GitHub App support is prepared, but live integration validation is pending. Alternative evidence should remain possible.

### Evidence recency
Fetching time is not the same as skill recency. The present scoring lacks a fully validated recency/decay model. Periodic assessment and explicit evidence dates are proposed improvements.

### ESCO contribution
Terminology/concept alignment. It does not validate the candidate's skill or supply a calibrated proficiency percentage. O*NET is not integrated.

## Assessment and language

### Server side answer grading
Reviewed multiple-choice items are graded on the backend against stored keys in an owner-bound attempt. Main-interview written alternatives remain ungraded. AI learning feedback is a separate, fallible feature.

### Assessment breadth and mastery
No. It establishes two correct answers. Breadth, difficulty, task representativeness and reliability are insufficient for an expert classification.

### Question bank coverage
That is the current reviewed offline bank, covering 22 labels. It is a prototype coverage limit. AI-generated practice can add variety, but generated items are not a substitute for reviewed, calibrated assessment coverage.

### External help and guessing
Opt-in assessment reminders warn on tab switches, question copying and known AI-site activation without saving browsing history or penalizing scores. The MCQ flow does not eliminate guessing or external help. Server-side keys and owned attempts protect integrity of stored results, not the student's behaviour. Performance tasks and study design are future work.

### Saved answer reuse
To reduce repeated student effort. Stable IDs/revisions distinguish genuinely new or changed questions. Reuse also risks stale or memorised answers; there is no validated refresh interval yet.

### Language and input accessibility
Structured choices, five interview languages, optional typing and optional voice reduce barriers. Neither voice nor fluent English is required for selecting answers. Translation quality and accessibility outcomes still need user studies.

### Translation equivalence
Not established. Translation availability is implemented; measurement equivalence needs expert review and participant testing. Identical option indices alone do not establish linguistic fairness.

### Voice transcription and grading
No validated accent/confidence grading is implemented. Voice is an optional input method. Transcription errors can change an answer, so users need opportunities to inspect/correct text.

### Adaptive learning scope
The AI learning path adjusts a bounded level using a prior checkpoint score. It is not a calibrated item-response-theory adaptive test or proof of long-term learning benefit.

## Gemini, engineering and failure handling

### Custom engineering contribution
Browser integration, local extraction/context rules, evidence processing, explainable scoring, server-side assessment, remembered answers, asynchronous updates, source handling, ownership/persistence and reviewed application workflow. Gemini is an optional component in that system.

### Gemini availability and fallback
Local extraction/matching and reviewed practice can operate with the backend available. AI enrichment, generated lessons and model transcription may be unavailable. Do not claim complete offline operation.

### AI output variation
The downstream arithmetic may be deterministic while the extracted inputs change. Record the model, source snapshot, parser/configuration and fallback status to interpret a change.

### Unsubstantiated model outputs
Structured schemas, size/type checks, source-quote checks and fallbacks reduce risk. They do not prove factual correctness or eliminate prompt injection.

### Guest session synchronization
Displayed profile state and valid backend authentication are different. Recent fixes coordinate demo session readiness, renewal and token selection. Automatic review mode removes the sign-in screen; native Chrome still needs final confirmation.

### Guest account isolation
No. It creates an isolated anonymous backend account/session. Existing Google account data is preserved separately. Backend ownership checks remain in place.

### Stale analysis results
URL/generation/analysis identifiers prevent stale refinement replacing a newer result. This addresses tested race cases, not every possible portal behaviour.

### Health and integration status
No. It indicates backend health/connectivity. It does not establish a valid user session, successful extraction, external-provider availability or successful end-to-end analysis.

### Real time processing boundaries
It is interactive and retrieves current supported-page/source data on demand, with bounded caches. It has no hard real-time deadline guarantee. Cache age, network and provider delays matter.

### Latency measurement
No current end-to-end evidence establishes that guarantee. Separate DOM extraction, local API time, assessment interaction, external calls and rendering. Publish representative latency distributions and failures if measured.

## Accuracy, experiments and contribution

### Extraction evaluation
Use independently labelled gold skills and report precision, recall and F1 with counts and alias policy. A student's match score is not an extraction metric.

### Classification evaluation
Compare with expert rubric labels and report the full confusion matrix, class support, accuracy and per-class/macro/weighted F1. First align runtime Supported with the evaluation schema's older Verified label.

### Class imbalance
Imbalanced classes can make a majority-class system look accurate. Per-class results and macro-F1 expose neglected classes. The choice of reference rubric also limits what accuracy means.

### Reference labels
Independent qualified annotators applying a predefined rubric; disagreements and adjudication must be recorded. The system's own predictions or Gemini outputs cannot simply be treated as independent ground truth.

### Software verification scope
No. The latest recorded Python suite tested software behaviour on fixtures/mocks; JavaScript suites tested selected flows. Functional correctness, provider correctness and scientific measurement validity are different.

### Baseline comparison
At minimum a defined keyword method and the local catalogue path, evaluated on the same held-out records. Optional model-only/combined variants and evidence ablations help identify added value. No completed commercial ATS comparison is established.

### Weight evaluation
Use expert-rated preparation usefulness, rank stability and ablations on development/held-out data. Do not tune weights on the final test examples and then report them as unbiased results.

### System contribution
The proposed contribution is the student-oriented integration of contextual job comparison, multiple evidence sources, reusable accessible assessment and actionable workflow. A unique algorithmic or scientific novelty claim requires a separate literature comparison and evidence.

### Student benefit measurement
Measure active time, repeated inputs, corrections, task completion and usability on equivalent manual/assisted tasks. Account for learning/order effects. No time-saving percentage has yet been established.

## Privacy, sources, deployment and applications

### Persistence scope
No. Raw resume text is browser-retained; uploads reach the backend for processing; derived account state and sessions are persisted in PostgreSQL. OCR may create temporary render files. External model/speech requests have separate policies.

### Google identity permissions
No. Basic identity scopes are sufficient. Google passwords are never collected. The developer configures the OAuth app; students need no API keys or Cloud project.

### Private evidence and AI consent
Not in the current private evidence path. Private metadata remains separate. Any future AI transmission requires separate explicit consent describing the actual data.

### Source access and permission
No. Browser permission, user consent and provider/platform authorisation are distinct. Technical access does not establish terms compliance or legal certification.

### Authorized application submission
Authorized Greenhouse submission is implemented for a configured employer board with exact approval and duplicate protection, but employer credentials and live authorization testing remain. Other external destinations use handoff; no live employer application was sent. Universal unattended submission is not implemented.

### Exact approval binding
They bind to the exact content hash/destination and expire. Edits invalidate approval. This is a tested controlled workflow, not proof of every external portal outcome.

### ATS compatibility scope
No. The ATS score is advisory arithmetic, not an employer's actual parser result. Formatting and keyword heuristics need validation against chosen ATS tasks.

### Deployment and operating costs
No public deployment has been completed. Deployment files are prepared. Open-source libraries do not remove hosting/model/API quotas, operational costs or free-tier restrictions.

### Technical development priorities
Unify assessment and readiness semantics; distinguish unassessed from missing; improve evidence provenance/ownership; expand reviewed assessment coverage; validate weights and language equivalence; complete native-browser/provider testing; conduct a labelled evaluation and student pilot.


# System Operation and Research Reproducibility

## Purpose and intended use

Drive2Hire connects job requirements with candidate records and guided responses to support explainable preparation and application workflows. Its classifications describe evidence support. They do not certify proficiency, establish independent authorship or determine hiring eligibility.

## Workflow summary

1. Maintain candidate records and preferred roles or locations.
2. Discover available vacancies from configured permitted sources or read one selected job page.
3. Extract and review job requirements.
4. Compare candidate signals, collect relevant responses and reuse compatible account memory.
5. Show evidence labels, coverage and separate preparation priorities.
6. Prepare factual application materials, review exact content and authorize supported actions.
7. Retain clearly distinguished outcomes and follow preparation goals.

## Installation and configuration

The local development configuration separates the extension from the backend. Load the extension folder as an unpacked extension in Chrome, configure the backend environment using placeholder examples, apply Alembic migrations, and start the API and the separate opportunity worker. The configured API base URL must match the backend and permitted extension hosts.

The existing repository provides scripts/run-verified-backend.ps1 and scripts/run-opportunity-worker.ps1. These scripts assume the workspace runtime and local configuration they were written for; other machines should follow the documented dependency and database setup. Inspect scripts before running migrations on an existing database. Preserve backups and never replace a user's database with a fixture database.

Google OAuth requires a developer-configured client and exact redirect URIs. Students sign in using their own Google accounts; they do not need their own Cloud projects or model keys. Private GitHub access is a separate optional integration. Authorized employer submission requires backend employer credentials. Store secrets only in backend configuration, not extension code, document examples or logs.

## Operational checks

| Check | Evidence to inspect |
|---|---|
| Backend availability | /health response and sanitized startup errors |
| Route contract | /openapi.json from the running build |
| Database readiness | Connection status and migration head |
| Opportunity freshness | Source last-success time, failure state and listing last-check time |
| Authentication | First sign-in, returning sign-in, logout, expiry and two-account isolation |
| AI service | Successful actual response and configured/served model identifier |
| Browser integration | Native Chrome permissions, active tab, page extraction and UI behavior |
| Applications | Exact approval, expiry, duplicate protection and confirmed/uncertain outcomes |

## Failure handling and troubleshooting

| Symptom | Investigation |
|---|---|
| Service unavailable | Check backend process, selected port, database readiness and API URL. |
| Sign-in or expired session error | Check the active account, session expiry, OAuth callback and guest-session path. |
| No relevant jobs | Check confirmed profile, filters, source coverage, worker process and freshness. |
| Incomplete job fields | Inspect selected-page content, collapsed sections, structured data and current extraction adapters. |
| Unexpected labels | Inspect canonical requirements, actual request evidence, declared level and classification branch. |
| Unexpected priority | Inspect priority_components, applicable quiz denominator, threshold and rounding order. |
| AI failure | Inspect sanitized provider status, quota, timeout, configured model and fallback behavior. |
| Submission uncertainty | Inspect persisted state and available receipt before retrying; do not resend blindly. |

No single health indicator establishes all external integrations. Unknown data must remain unknown rather than being filled with unsupported claims.

## Database design boundaries

The implemented persistence includes users, Google identities, hashed sessions, account JSON state, opportunity sources, indexed opportunities, application packages, application tracking and duplicate-protected employer submissions. Some profile and assessment entities are JSON structures rather than separate normalized SQL tables. Conceptual entities in a report must be distinguished from physical tables. A logical source association is not automatically a declared foreign key.

## API and data contract evolution

Version policy changes and question revisions. Preserve identifiers and account ownership when migrating. Return explicit validity and source information rather than forcing every state into a number. Distinguish missing evidence from an unavailable source and a missing job requirement. Schema validation prevents invalid shapes; it does not establish truth or ownership of supplied content.

## Test organization

Python pytest exercises backend rules, APIs and integration boundaries. Node assert/vm tests exercise JavaScript with controlled Chrome interfaces. Run native-browser tests separately for permissions, layouts, focus, microphone and tab events. Use disposable test databases for fixtures; never run destructive test setup against user records.

The calculation outputs accompanying the guide are reproducible function executions. They verify those input/output cases. They do not substitute for independent labels, item calibration, participant trials or production load tests. Historical test counts must identify the suite and snapshot rather than implying complete system certification.

## Research reporting

A manuscript should keep the architecture, algorithm, formulas, physical storage and served implementation consistent. Use Supported, Partially Supported, Unverified and Missing consistently. Explain coverage separately from quiz correctness and priority. Describe catalogue/rule extraction and optional AI assistance accurately rather than attributing the entire pipeline to an LLM.

Report completed experiments in the past tense with records. Describe protocols not yet executed as protocols. Software verification and independent human evaluation answer different research claims. Exclude accuracy or latency numbers that lack their own recorded inputs, labels, environment and outputs.

## Literature and citation management

Verify each retained source using the publisher or DOI record. Store title, authors, venue, year, identifier, relevant claim and the scope of any reported metric. A role-classification accuracy cannot be reused as evidence of skill proficiency. A feature absent from an abstract is not proof that the full system lacks it.

The previously supplied bibliography includes entries needing primary-source verification, including DeepSkill with pages 45678–45692, ResumeParser with article 5678, and SkillMatch with the supplied volume/year combination. Their metadata is not endorsed here. Remove any entry that cannot be located, complete unfinished availability fields, and check JobMatchAI and Shahade against their actual records.

## Accessibility and responsible interpretation

Provide choices, typing, clear labels, language options and recoverable errors. Do not require fluent English speech, extensive public repositories or lengthy self-description as a prerequisite for help. Availability of translations does not establish measurement equivalence. Reminder events do not establish misconduct. Assessment results support preparation and must not be used as an unvalidated employment gate.

## Maintenance and change control

Record build, migration, parser catalogue and question revisions. Keep test fixtures and expected formulas synchronized with changes. Revisit priority weights, source dependence, evidence recency, accessibility and source coverage using recorded evaluation. Preserve meaningful distinctions between implementation, external configuration and independently established outcomes.
