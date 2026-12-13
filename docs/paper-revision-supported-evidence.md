# Drive2Hire A Browser Integrated Prototype for Explainable Evidence Aware Skill Alignment

Revision draft dated 26 October 2026. This separate content draft preserves the original manuscript. It is not a submission-ready IEEE PDF. Target venue, template, author/anonymity rules, length and permissions must be checked before typesetting. Old screenshots are deliberately excluded because their captions do not match their content and the final native browser journey is unverified.

Authors for a non-anonymous version: Yamuna B, Swetha P, R Sarala. Retain or remove identifying affiliations according to the selected conference's instructions.

## Abstract

Students preparing for placement often maintain job requirements, resume information, projects and coding activity across separate services. Drive2Hire is a browser-integrated prototype that presents role-specific requirement analysis and the evidence available for candidate skill claims. The system combines a Chrome side panel with a FastAPI backend, local skill normalisation, account-scoped persistence and optional external language-model enrichment. Deterministic rules assign Supported, Partially Supported, Unverified or Missing labels, with source descriptions intended to make the result inspectable. A heuristic evidence-coverage score is kept separate from practice correctness and preparation-priority ranking. Guided choices and optional written answers reduce dependence on open-ended chat. This paper documents the implementation and its functional verification boundary; it does not establish the validity of skill assessment, hiring effectiveness or student time savings. Independent annotation, comparison baselines and native-browser usability evaluation remain necessary before making those claims.

Keywords: browser extension, evidence provenance, skill alignment, placement preparation, explainable rules.

## I Introduction

A student may express skills in a resume, demonstrate selected technologies through projects, practise on coding platforms and encounter role requirements on employer websites. Comparing these sources is laborious and can obscure whether a skill is merely declared or accompanied by contextual evidence. However, additional sources do not automatically make a skill claim true. Repository ownership, language counts and solved-problem totals require interpretation and may be incomplete.

Drive2Hire investigates an inspectable workflow for showing the evidence collected for individual job requirements. The implemented contribution is a rule-based evidence classification and explanation pipeline within a browser companion, together with explicit separation of evidence coverage, practice results and preparation priorities. The motivating research question is whether multi-source evidence can improve the usefulness of student-job alignment compared with resume-only analysis. The present functional verification does not answer that empirical question; it establishes a versioned implementation on which a controlled study can be conducted.

## II Related Work

Skill extraction is a distinct task from competence verification. SkillSpan supplies expert-annotated hard and soft skill spans in job postings and supports extraction research [1]. Sentence-BERT provides a semantic representation method useful for similarity retrieval, but similarity alone does not establish practical ability [2]. JobMatchAI combines semantic search, knowledge graphs and interpretable reranking [3]. Consequently, explainable job matching itself is not claimed as unique to Drive2Hire.

The focus here is an accessible student-facing integration with source-labelled evidence and explicit uncertainty. The implementation uses a local vocabulary and heuristic rules rather than claiming a newly trained extraction model or a calibrated competence estimator. A future evaluation must compare this pipeline against a resume-only baseline under common labels and inputs, rather than comparing headline accuracy values from unrelated datasets.

## III System and Data Flow

The extension requests analysis of the selected job and sends a bounded payload to the backend. Dedicated description blocks, matching structured job data or an exact description heading are preferred over surrounding page text. Generic body-text fallback is disabled to reduce contamination from recommended vacancies. The selectors can fail on changed layouts; current layout coverage requires native-browser testing. Technical extraction capability must not be confused with platform authorisation.

The backend performs local extraction and normalisation. Optional external model enrichment uses structured responses, validation and fallback. The deterministic verification scope in this draft disables that path; no model-generated experiment is reported. A configured model identifier is not treated as proof that a provider completed a successful run.

Candidate state is not memory-only. Resume-related data can remain in browser storage, while selected profile facts, answers, coding summaries and preparation state can persist in account-scoped backend records. Generated resume bytes can be retained in application packages. Public vacancy snapshots are stored separately in a shared index. Authentication tokens are managed separately from ordinary profile fields. Logout does not imply deletion of all records.

```mermaid
flowchart TD
 A[Selected job description] --> B[Local extraction and normalisation]
 B --> C[Unique required and preferred skills]
 D[Available candidate evidence and saved answers] --> E[Rule based classification]
 C --> E
 E --> F[Source labelled explanations]
 E --> G[Heuristic evidence coverage]
 H[Graded practice observations] --> I[Preparation priority]
 E --> I
 F --> J[FocusBar review and preparation]
```

This diagram describes the prototype method, not measured performance or proof of employer submission.

## IV Classification and Scoring

Canonical skill names are deduplicated across required and preferred buckets, with required taking precedence for duplicate entries. Each unique skill contributes once to the coverage denominator. Mention frequency is handled separately in preparation priority. Alternative requirements and experience depth are not comprehensively modelled.

Signals include declared skills, bounded lexical matches in resume/project/repository text, coding-topic activity and qualifying written self-report. These are exposure and claim indicators. They do not independently verify authorship, project contribution or mastery. A declared lack of familiarity suppresses signals in the current heuristic; ambiguous wording can therefore cause errors.

For each requirement, absence of collected evidence produces Missing, or Unverified when the declared proficiency resolves to none. A weak declared level, lack of a repository/topic signal or only one source produces Partially Supported, except that a written-example-only claim is Unverified. Remaining cases with multiple signals and an external repository/topic indicator are Supported. Missing denotes missing available evidence, not proven inability. The core classifier does not fully distinguish all causes of inaccessible evidence; this is a limitation.

```text
for each unique canonical requirement:
    collect available evidence signals
    interpret declared proficiency
    if declared none: clear signals
    if no signals:
        label = Unverified when declared none, otherwise Missing
    else if weak level or no repository/topic signal or only one signal:
        label = Unverified for written self-report alone
        otherwise label = Partially Supported
    else:
        label = Supported
    retain evidence descriptions and priority components
```

Let S be the number of Supported requirements, P the number Partially Supported and N the unique requirement count. Evidence coverage is R = round(100(S + 0.5P)/N). Unverified and Missing receive zero credit. For N=0, the score is undefined; the API retains a numeric compatibility sentinel and marks score_defined=false so the UI can display Not assessed. The coefficient 0.5 is heuristic, not empirically calibrated. This quantity is not a percentage of competence.

Preparation priority is separately computed as 100(0.40r + 0.20f + 0.15v + 0.25g). Required/preferred status sets r to 1/0.5. Deduplicated description lines produce a capped frequency f=min(mentions,5)/5. Role relevance v is 1 for a title occurrence, 0.7 for a description occurrence and 0.3 otherwise. Evidence strength assigns heuristic contributions of 0.55 for an external repository/topic indicator, 0.20 for project text, 0.15 for resume text and 0.10 for a declared skill, capped at one. The initial gap is 1-strength. Where graded practice results exist, the gap becomes 0.65 times the evidence gap plus 0.35 times the incorrect-answer fraction. Ungraded written answers are excluded from that practice fraction.

The base priority is rounded to one decimal. Supported internal matches with no graded practice or at least 0.75 correctness receive a 0.35 multiplier and are rounded again. Thresholds of 70 and 45 assign High and Medium; lower values are Low. Stable descending sorting preserves input order for ties. These constants are design choices, with sensitivity evaluation still pending.

Practice correctness is reported separately and does not change evidence coverage. A failed checkpoint does not erase repository exposure; a correct checkpoint does not establish broad competence. Legacy matched/weak/missing arrays remain API compatibility structures and are not the four-class evaluation labels.

## V Guided Interaction and Secondary Features

The side panel presents short questions with choices, an optional typing alternative, saved contextual answers and multiple project selection. Language-specific controls are available. Voice-related code paths exist, but physical microphone and end-user accessibility success are outside the verified scope. The interface does not detect use of another AI service and is not a secure certification examination.

Secondary implementation features include a shared employer-board index, account-specific opportunity decisions and factual Word document preparation. Public Greenhouse GET endpoints support job retrieval, whereas application POST requires separate authentication [4]. Employer listing access therefore does not establish submission permission. Real opportunities use an explicit employer-site handoff. Opening a page is not recorded as confirmed employer receipt. The document generator preserves the original upload and includes generated bytes in a reviewable package hash; visual Word pagination and universal ATS acceptance have not been established.

## VI Verification and Evaluation Boundary

For build 0.5.34, a local software regression run passed 73 Python tests against a disposable database. These include controlled assertions for evidence rules, extraction metrics, owner isolation, persistence and preparation safeguards. New scoring checks cover zero credit for written-only Unverified claims, undefined coverage when no requirements are extracted, and unique requirement counting. JavaScript regressions separately exercise page scoping and interface logic. These tests use controlled inputs and mocked boundaries where applicable. Their pass count is not skill-classification accuracy.

The repository contains an older backend HTTP timing artifact with 100 measured successful requests. It excludes DOM extraction and side-panel rendering and records no model provider; it is not reused as a performance result for the current method. No current end-to-end latency is claimed.

No labelled corpus and annotation/prediction records supporting the original manuscript's 30-posting, 10-profile, three-annotator evaluation were located in the project audit. Accordingly, this revision does not report the earlier 85.5 percent accuracy, extraction table or 545 ms latency. Independent assessment validity, native Chrome completion and student benefit remain unevaluated.

A subsequent study should use consented profiles and permitted job inputs, a shared annotation rubric, independent labels with adjudication, role/profile-separated evaluation, and resume-only versus multi-source ablations. Report class supports, confusion matrices, macro and weighted F1, error categories and uncertainty. Browser timings must identify input/output boundaries, warm-up/cache conditions, failures and percentiles. A student study should measure active effort separately from background runtime.

## VII Limitations and Conclusion

Drive2Hire implements an inspectable evidence-alignment prototype with local rules, guided interaction and explicit separation of evidence coverage from practice correctness. Its present limitations include vocabulary coverage, shallow contribution inference, incomplete alternative/eligibility interpretation, uncertainty handling, heuristic weights, restricted employer coverage and unverified browser/accessibility behavior. Data retention and external processing require transparent controls and review; neither minimal collection nor a local demo establishes legal compliance.

The prototype is a basis for evaluation rather than proof of accurate proficiency assessment or improved hiring outcomes. Next work should validate the defined method and usability before expanding claims. Authorised application integrations and continuously hosted discovery remain product development tasks outside the central research claim.

## References

[1] M. Zhang, K. Jensen, S. Sonniks, and B. Plank, “SkillSpan: Hard and Soft Skill Extraction from English Job Postings,” NAACL-HLT, 2022, pp. 4962–4984. https://aclanthology.org/2022.naacl-main.366/

[2] N. Reimers and I. Gurevych, “Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks,” EMNLP-IJCNLP, 2019. https://aclanthology.org/D19-1410/

[3] M. Vyas, A. Chakraborty, and V. Gupta, “JobMatchAI - An Intelligent Job Matching Platform Using Knowledge Graphs, Semantic Search and Explainable AI,” ACL System Demonstrations, 2026. https://aclanthology.org/2026.acl-demo.52/

[4] Greenhouse, “Job Board API,” online documentation, accessed 26 October 2026. https://docs.greenhouse.io/job-board.html
