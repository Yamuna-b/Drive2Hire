> Superseded for current scoring examples: use output/technical-guide/Drive2Hire-Technical-Guide.md (1 November 2026, build 0.5.47). Older written-only coverage examples below are historical.

# Drive2Hire technical defence handbook

Prepared 25 October 2026. Source audit of the current 0.5.23 implementation. This is a technical explanation and question bank, not a claim of a completed scientific validation study. No student data or external model calls were needed for the worked scoring examples.

## 1. The most important answer: what are we measuring?

**We do not currently measure an absolute percentage of a person's skill.** We operationalise several observable quantities: evidence availability for a named skill, correctness on selected questions, coverage of a job's extracted skill list, and preparation priority. None is interchangeable with mastery, employability or probability of selection.

If a panel asks “How can you say someone has 70% Python?”, answer:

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

## 2. Construct, observation and inference

“Python proficiency” is a latent construct. Resume mentions, code metadata and quiz choices are observations. A rule converts observations into a support judgement; that inference must remain narrower than the construct.

Examples:
- A repository language count can support that Python appears in a repository. It does not prove the student wrote that code, understands it or can implement a new solution.
- An accepted algorithm problem supports a particular observed platform outcome. It does not establish production API design or teamwork ability.
- An articulate answer can describe experience. It does not prove ownership of the project.
- No available public repository is an observation about access/evidence, not proof of no experience.

The system supports self-directed preparation. It must not be presented as an autonomous employment eligibility decision-maker.

## 3. End-to-end algorithm and ownership of the implementation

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

## 4. Local extraction: detailed mechanism

### 4.1 Cleaning and canonicalisation

Known page boilerplate is removed. Skill aliases map supported variants to a canonical name. Word-boundary matching reduces substring collisions; technical symbols require special handling. Catalogue matching can identify only known terms/aliases and can fail on context, uncommon terminology, negation and overly broad concepts.

### 4.2 Requirement context

Required/must/mandatory wording and recognised requirement headings influence required classification; preferred/nice-to-have/bonus wording influences preferred classification. The parser retains current-job source phrases where supported. The default treatment of ambiguous terms is an implementation heuristic, not an expert-validated semantic interpretation.

### 4.3 Repetition and duplicates

Extracted skills are consolidated. Gap ranking removes exactly duplicate case-folded lines before mention counting and caps its frequency contribution at five mentions. Paraphrased duplicate blocks can still inflate counts. Frequency is not proof of business importance: a skill mentioned once can be essential.

### 4.4 ESCO

ESCO concept resolution is a terminology alignment aid. It does not turn a detected keyword into verified proficiency or provide a validated student score. O*NET integration is not currently implemented. Do not claim a complete ontology-based competency model.

## 5. Candidate evidence and the current four labels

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
5. “Unverified” has two internal paths with different coverage credits. The displayed category alone is therefore insufficient to reconstruct readiness.
6. Whether a rich evidence source exists in the product is separate from whether it reaches a particular request's scoring fields. API callers can omit evidence; source population and truncation must be audited end to end.

## 6. Job coverage/readiness calculation

For every finding, internal matched receives 1, weak receives 0.5, and missing receives 0. The job score is:

`C = round(100 × (number_matched + 0.5 × number_weak) / max(1, number_findings))`

The result is bounded to 0–100. Required and preferred findings receive equal credit in this particular percentage. Requirement importance affects priority separately.

Example: four matched, four weak and two missing findings produce `(4 + 2) / 10 × 100 = 60%` evidence coverage. It is not “60% knowledge” or “60% recruitment success.”

A single Python requirement with only partial evidence produces 50% job coverage. That does **not** establish 50% Python ability. With zero findings the code yields 0; the more appropriate student interpretation is insufficient requirements to assess, not demonstrated zero readiness. A future revision should display an explicit not-assessed state.

## 7. Preparation-priority calculation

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

## 8. Worked examples executed against the current code

The input title is Python Backend Developer. The three distinct JD lines each mention Python; the skill is required. Therefore R=1, F=0.6 and L=1. The fixture has one skill only so its overall coverage is easy to interpret. Full machine-readable outputs are in `skill-scoring-worked-examples.json`.

| Candidate input | E | Assessment A | Displayed label | Coverage C | Priority P |
|---|---:|---:|---|---:|---:|
| Resume + profile | 0.25 | absent | Partially Supported | 50 | 85.8 |
| Resume + profile + GitHub | 0.80 | absent | Supported | 100 | 25.2 |
| Written interview example only | 0 | absent | Unverified | 50 | 92.0 |
| Resume + profile + GitHub; both quiz items wrong | 0.80 | 0 | Supported | 100 | 79.0 |

The last two rows expose real interpretation problems. An unverified written claim can receive partial coverage. Failed quiz items increase priority but **do not currently reduce the readiness percentage or change Supported to a weaker label**. Assessment influences `gap_priority.py`; it is not fused into the readiness-classification decision. Do not defend this as an ideal calibrated measurement model. State that it is a current limitation requiring a unified scoring policy.

## 9. Assessment design and measurement limits

The reviewed bank has 29 items across 22 skill labels. Questions are selected by extracted skill, not by a complete role competency blueprint. Correct choices are checked against server-side keys in owner-bound attempts. Completed results are idempotent. Saved answers are keyed by stable IDs/revisions; the user can request review. Changed items may be asked again.

`Quiz percentage = 100 × correct_graded_items / graded_items`

“I don't know” is retained as a non-correct choice. Typed alternatives are retained with correctness null and excluded from the graded denominator. Such alternatives can inform coaching, but they are not an objective grade.

Two correct items out of two produce 100% on those items, not 100% subject knowledge. Items are too few and not necessarily independent or representative. No reliability estimate, calibrated difficulty model, item-response model, cheating resistance or test/retest study supports broad proficiency claims. Saved answers reduce burden but can become stale; there is no established periodic revalidation interval.

## 10. Optional AI learning and written feedback

The separate learning path can generate a short lesson, exercise and three questions when the user enables AI. The next level is bounded to 1–3 and adjusted by the prior checkpoint score. Offline bank content remains uncalibrated level 1. Answer keys stay server-side during a session.

Generated questions/keys and written-answer feedback can be wrong. Schema validation checks structure and bounds, not pedagogical or factual correctness. Scores on model-generated items are not independently validated competency grades. No sandboxed coding execution or performance-task grading is implemented in this path. Do not call the level adjustment a psychometrically validated adaptive test.

## 11. ATS heuristic, separate from skill measurement

The local advisory ATS score starts at 50. JD keyword coverage contributes up to 30; without JD skills the implementation uses a bounded resume-skill richness bonus instead. Formatting flags deduct 8/4/1 points for error/warning/info; action-verb matches contribute up to 10; word-count bands contribute up to 10. The result is clamped to 0–100.

This is a text/formatting heuristic. The function's comments and actual operations should not be treated as an external ATS standard. Structural file warnings appended later are not necessarily recomputed into that numeric score. Never describe the output as a score returned by an employer's ATS or a guarantee of passing screening.

## 12. Gemini's precise role and limitations

Gemini may enrich requirements, generate coaching, generate learning content or transcribe explicitly consented audio. Local initial matching can run without it. LLM extraction requests structured output and checks bounded names and source quotes against the supplied JD. That reduces unsupported extraction but does not prove the semantic correctness of every canonical name or priority.

Prompts treat supplied text as data; structured validation, limits and fallback handling provide additional boundaries. They do not eliminate prompt-injection or hallucination risks. Local scoring rules remain deterministic for fixed inputs; enabling model enrichment can change extracted inputs and therefore change the eventual score. Deterministic arithmetic is not a guarantee of correct inputs or valid construct measurement.

## 13. Evaluation protocol required for scientific claims

### 13.1 Separate evaluation tasks

Evaluate (a) skill extraction, (b) evidence classification, (c) question validity/reliability, (d) priority usefulness, (e) latency/reliability, and (f) active student effort. One overall accuracy number cannot substitute for all six.

### 13.2 Dataset and labels

Collect consented/anonymised candidate examples and permitted job descriptions across roles and difficulty levels. Define canonical skills and an evidence-status annotation rubric first. Use independent expert labels, record disagreements and adjudicate. Document sample sizes, class supports, source dates and inclusion/exclusion criteria. Choose pilot/sample sizes through study design rather than inventing a convenient number as if already collected.

Split by candidate and job/source families as needed; avoid putting the same resume, near-duplicate posting or derived answer on both sides of the split. Freeze weights and the bank before held-out testing. Record the exact parser/model/configuration version.

### 13.3 Extraction

TP is a correctly extracted gold skill; FP an extra incorrect skill; FN a missed gold skill. Use `precision=TP/(TP+FP)`, `recall=TP/(TP+FN)`, `F1=2PR/(P+R)`. Report alias matching policy, boundary cases and micro/macro aggregation choices. Keyword presence alone is not a gold annotation.

### 13.4 Classification and agreement

Use all four supported status labels and publish a confusion matrix and per-class support, precision, recall and F1. Classification accuracy is correct labels divided by labelled instances. Macro-F1 weights classes equally; weighted-F1 weights by class support. Majority-class behaviour can inflate accuracy. Expert agreement must be measured separately, with a suitable agreement statistic and documented assumptions.

The current evaluation utility still names one class Verified while the runtime uses Supported. Align that schema deliberately before a study; do not silently equate independently verified competence with source support. The utility's Wilson interval assumes independent instances; many skills from the same candidate/job violate simple independence, so consider clustered resampling or a suitable hierarchical analysis.

### 13.5 Baselines and ablations

Compare plain keyword matching, the local parser/evidence rules, optional Gemini extraction and the combined workflow on the same held-out tasks. The existing utility's baseline is the current catalogue parser, not a separately verified commercial ATS. Ablate resume-only vs additional evidence, with/without assessment, and with/without priority components. Report whether differences persist beyond a few selected examples.

### 13.6 Weight sensitivity and calibration

Vary plausible weights on development data and examine rank stability and expert-rated action usefulness. If weights are tuned, keep tuning separate from the final test set. Calibration plots/Brier score make sense only after defining a genuine probabilistic target; applying them to an arbitrary priority index does not turn it into a probability.

### 13.7 Student study

Measure active student time separately from background runtime. Record corrections, repeated questions, interruptions, completion rate, task success and accessibility feedback. Compare the same tasks manually vs assisted, accounting for order/learning effects. A tiny convenience pilot is formative evidence, not proof of general population effectiveness. Do not claim measured time savings before conducting the study.

## 14. Engineering reliability, security and privacy

Ownership is resolved through backend sessions, not client-supplied user IDs. Session hashes are stored in SQL. Google uses verified subject identity and explicit legacy linking. Current review mode uses separate anonymous accounts; it is not a shared global login or a removal of backend ownership checks. Cached profile display alone does not establish a valid backend session; the recent session fixes address this distinction.

Resume upload processing reaches the backend; local OCR may write temporary render images and delete them afterwards. Raw resume text is retained in the browser unless deleted. Derived account state can be persisted in PostgreSQL. Optional model and speech providers have separate data handling; do not claim complete local-only privacy. Private GitHub tokens are encrypted backend-side; private metadata is not automatically sent to AI. No claim of regulatory certification is established.

Public handles do not prove ownership. Repositories may contain copied/group work and public signals may be sparse. No private access is inferred. Browser permissions and user consent are not substitutes for platform permission. Page-layout changes, rate limits, provider errors and unavailable evidence are expected failure modes, not reasons to invent facts.

## 15. Data model and traceability

Key persisted entities include users, hashed auth sessions, Google subject mappings/challenges, owned user state/question memory, learning attempts, application packages/approvals/receipts and optional encrypted GitHub connections. Legacy tables may remain for preserved data. A schema table's presence does not mean every proposed feature is live.

For defensible outputs retain: job snapshot/version and source time; canonical skill; evidence source and claim scope; derived status; score components; question IDs/revisions; applicable assessment reference; model/version/fallback metadata; algorithm/configuration version. Not every ideal provenance field or reproducibility artifact is currently exposed/persisted; this is also a concrete improvement checklist.

No global peer percentile, universal skill graph, trained candidate-ranking model or calibrated confidence interval for each student's proficiency is currently implemented.

## 16. Code map for deeper questions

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

## 17. Changes needed before claiming calibrated skill proficiency

These are recommendations, not completed features:

1. Define subskills and behaviour-based performance levels with expert-reviewed rubrics.
2. Separate source availability, ownership, task performance, recency and uncertainty.
3. Resolve conflicting evidence explicitly instead of equating source count with competence.
4. Unify assessment effects across classification, coverage and priority; fix the failed-quiz/high-readiness inconsistency.
5. Make an Unverified label's coverage contribution consistent or expose its distinct meanings separately.
6. Distinguish not assessed/insufficient evidence from missing, including zero extracted requirements.
7. Expand and independently review the question bank; measure item quality and reliability.
8. Add controlled coding/performance tasks if making claims about practical ability, with secure execution and ownership controls.
9. Account for correlated sources, private/group work, stale answers and repeated testing.
10. Conduct held-out evaluation and student usability/accessibility studies before publishing accuracy or benefit percentages.

## 18. Presentation rules

Say: evidence-backed comparison, heuristic coverage, preparation priority, performance on selected questions, optional AI enrichment, functional tests and pending field validation.

Do not say: 80% mastery of Python, verified competence from GitHub alone, empirically optimal weights, guaranteed ATS success, guaranteed employment, comprehensive adaptive certification, trained proprietary prediction model, universally compliant portal automation, or measured accuracy/time savings without data.

For a question not covered, use this answer structure: define the quantity → identify its observable inputs → explain the implemented rule → give a worked example → state the validation performed → identify the remaining uncertainty. This is more technically sound than pretending every possible question has a definitive positive answer.
