# Drive2Hire: A Browser-Integrated Context-Aware Framework for Explainable Multi-Source Skill Extraction and Candidate Job Alignment

Yamuna B, Swetha P and R. Sarala
Department of Computer Science and Engineering, Velammal College of Engineering and Technology, Madurai, India

## Abstract

Drive2Hire is a browser-integrated placement-preparation prototype delivered through the FocusBar Chrome extension and a FastAPI backend. On explicit user action, it extracts visible job-page requirements, normalises skills with a local catalogue and compares them with selected resume, profile, project and public coding evidence. Four rule-defined labels describe the support found for each requirement and guide preparation actions. The implementation uses browser-local storage for selected candidate data and authenticated PostgreSQL persistence for explicitly saved records; it is not stateless. Eleven functional checks passed against a disposable PostgreSQL instance. A 100-request synthetic loopback benchmark measured a backend HTTP median of 13.34 ms and p95 of 47.14 ms, excluding browser extraction, rendering and external platforms. These engineering measurements do not establish extraction accuracy or hiring outcomes. A labelled research dataset, multilingual technical assessment and an LLM extraction provider remain future work.

Keywords: browser extension, skill extraction, evidence-aware matching, placement preparation, FastAPI, explainability.

## I Introduction

Placement preparation spans job portals, resumes, project repositories and coding platforms. Students must interpret a particular role's requirements while assembling evidence dispersed across these sources. A useful assistant should show which requirements it found, which candidate inputs support each finding and what preparation action follows.

Drive2Hire places this workflow beside the job posting through the FocusBar side panel. The extension extracts visible content from the active page after consent and an explicit Analyze action. The backend identifies catalogue-supported requirements and builds an interpretable comparison with candidate-side inputs. Required and preferred skills remain distinct, and each result includes its source and retrieval time.

The contribution is an implemented browser workflow with transparent evidence rules, preparation actions and account-scoped persistence. The system does not independently certify technical proficiency, predict selection probability or establish superiority over other matching systems. The present work separates implementation verification from research performance, because the available legacy evaluation tables have no accompanying labelled instances or predictions.

## II Related Work

Zhang et al. introduce SkillSpan, a corpus and annotation framework for hard- and soft-skill extraction from English job postings [1]. Its emphasis on labelled spans motivates a reproducible extraction evaluation rather than reporting unsupported aggregate values.

Reimers and Gurevych introduce Sentence-BERT for sentence representation and similarity [2]. Semantic embeddings provide a possible extension to catalogue matching, but they are not used by the current Drive2Hire extraction path. Vyas et al. present JobMatchAI with knowledge graphs, semantic search and explainable matching [3]. Drive2Hire's browser presentation and preparation workflow have a different emphasis; no accuracy advantage over JobMatchAI is claimed.

Dhanalakshmi et al. describe NLP preprocessing and machine-learning classification for resume screening [4]. Their results concern their own dataset and classification task. They cannot be transferred to Drive2Hire's requirement extraction or evidence labels. These works motivate future evaluation and semantic extensions without establishing the current prototype's effectiveness.

## III Methodology and Implementation

### A Browser workflow

The implementation uses Chrome Manifest V3 content scripts, a background service worker and a side panel. Supported extraction selectors include LinkedIn and Naukri layouts, with generic parsing paths for other pages. Selector availability is an implementation feature; dependable live coverage requires a maintained browser test matrix across page variants and login states.

An explicit Analyze request reads the visible page and sends job fields and selected candidate evidence to FastAPI. Consent defaults to requiring an affirmative setting. Switching tabs or navigating invalidates the current analysis. A request-generation guard prevents a superseded analysis from replacing a newer result. No continuous page-analysis claim is made. Health polling checks service availability rather than transmitting browsing content.

### B Skill extraction

The current parser cleans page text, matches a maintained skills catalogue and normalises aliases. It distinguishes required and preferred terms using local patterns and returns extraction notes. The pipeline is rule-based. No LLM provider, model, prompt or external inference call is configured in this build. Catalogue gaps and ambiguous language can therefore cause omissions or false positives; vocabulary maintenance remains necessary.

Figure 1 summarises the implemented workflow. The backend returns the analyzer version, source URL, generated timestamp and page-quality notes. These fields describe provenance and parser conditions; their confidence labels are heuristic rather than calibrated probabilities.

### C Evidence classification

For each extracted skill, the readiness function searches supplied profile skills, resume text, project text, GitHub repository text and coding statistics. A skill-specific proficiency input may modify the rule outcome. The English preference questionnaire is a separate feature and does not itself establish technical proficiency.

Algorithm 1 defines the actual four-way logic. If a supplied proficiency answer explicitly indicates none, the skill is Unverified. Otherwise, no matching evidence produces Missing. One source, or a weak/beginner/learning profile level, produces Partially Supported. Multiple sources with a non-weak level produce Verified. A GitHub-only match is therefore Partially Supported.

The names are implementation labels. In particular, Verified means that the rule found multiple candidate-side sources; it does not mean an expert independently validated competence. A copied statement in a resume and profile can create apparent corroboration. Public platform counts are indicators, and unavailable platform data must not be interpreted as proof that a candidate lacks a skill.

Algorithm 1 Evidence classification
1. Gather matching candidate-side evidence for each extracted requirement.
2. If explicit proficiency is none, return Unverified.
3. Else if evidence is empty, return Missing.
4. Else if one source is found or the profile level is weak, return Partially Supported.
5. Else return Verified.

### D Readiness and preparation actions

The readiness score assigns one point to matched findings, half a point to weak findings and zero to missing findings. It converts the mean to a percentage and clamps the result between 15 and 95. With M matched, W weak and N findings, the implementation computes S = max(15, min(95, round(100(M + 0.5W)/max(1,N)))). Consequently, an empty or unsupported profile can display 15 because of the imposed floor. The score is a heuristic, not a probability or a validated outcome measure.

Actions prioritise missing required skills, preferred gaps and limited evidence. Suggestions direct the student toward learning, concrete project evidence and interview preparation. The English preference questionnaire compares stated role preferences with the current job; multilingual delivery, voice input and validated technical assessment remain future work.

### E Storage and account security

The extension retains selected profile, resume text, handles and evidence in Chrome local storage until local deletion. Current analysis and backend session tokens use Chrome session storage. A resume upload parses PDF, DOCX or TXT and returns text without creating a Resume row. Uploads are bounded at 5 MiB; PDFs are limited to 30 pages and DOCX expansion to 20 MiB. Textless, encrypted or malformed inputs require an actionable error rather than fabricated skills.

Optional PostgreSQL persistence stores user identity, hashed expiring sessions and explicitly saved Q&A, skill, coding-session and application records. Additional schema entities do not imply that the active upload or analysis endpoint writes them. Local saved job snapshots and backend application records are separate paths and are not automatically synchronised.

Google token exchange checks the configured audience and verified email before issuing a one-hour opaque backend session. Only a SHA-256 token hash is persisted. Protected routes authenticate the session and reject foreign user selectors. Logout revokes the current token. Export returns account-owned server records, excluding session hashes; account deletion removes owned records and sessions. Settings separately provide browser-local export and deletion. A deployment must document backups and any additional retention policy.

The schema is versioned through Alembic and uses synchronous SQLAlchemy sessions consistently. Liveness and database readiness have separate endpoints. Readiness returns an unavailable response when persistence is not ready. CORS origins are configured explicitly for the deployment and extension.

### F External sources and privacy

Public GitHub and coding-platform routes retrieve provider information. Company View can combine page fields with public search snippets. Source links and retrieval time should accompany third-party material; snippets are not verified salary, leadership or interview facts. Provider availability and rate limits affect these features.

The current backend uses no LLM service, so no model-provider retention policy is asserted. If a future provider receives resume or page text, its transfer and retention terms must be disclosed. Reading a user-visible page does not establish permission under a platform agreement. Platform-policy and legal compliance have not been assessed, and this paper makes no claim of compliance or absence of bias.

## IV Verification and Evaluation Limits

### A Functional verification

Eleven automated checks passed using synthetic fixtures and a disposable PostgreSQL 18.3 instance. They cover database readiness, unauthenticated and foreign-account rejection, committed Q&A and application records, resume validation, analysis metadata, export/deletion, expired sessions, coding-session date serialisation, mocked Google audience verification and logout, and metric arithmetic. Persisted records were read through new database connections. Mocked provider responses verify handling logic, not live OAuth deployment or external-platform compatibility.

The schema migration was applied to a clean PostgreSQL database. These checks establish tested engineering behaviour, not accuracy, usability, accessibility, fairness or hiring effectiveness. A live extension acceptance matrix and participant study remain necessary.

### B Local latency measurement

A synthetic job request was sent over loopback to the revised backend on port 8016. Five warm-up requests preceded 100 measured requests, all successful. The environment was Windows 11 (build 26300), Python 3.12.14 and an Intel64 Family 6 Model 186 processor. PostgreSQL 18.3 was configured, but the job-analysis route performs no database queries. Table I reports HTTP round-trip latency, including client transport and response reading.

Table I Local backend HTTP latency
Requests: 100 measured after 5 warm-ups
Failures: 0
Mean: 21.15 ms
Median: 13.34 ms
p95: 47.14 ms
p99: 116.80 ms

Raw timings and the exact request are retained in evaluation/timings-local.json and evaluation/benchmark-request.json. This small synthetic loopback workload is not representative of all job pages or production concurrency. It excludes DOM extraction, side-panel rendering, external-source retrieval and LLM inference. Browser end-to-end latency remains unmeasured. The legacy 545 ms inference/database breakdown is not used as a current result.

### C Research metrics and reproducibility

The legacy paper describes 30 postings, 10 profiles and three experts, but the examples, labels, class counts and agreement records are absent. The report and paper give conflicting extraction and classification values. Selecting one table would not establish its validity. No extraction precision, recall, F1 or classification accuracy is therefore claimed for this build.

A supplied evaluation script accepts labelled job records and produces extraction TP/FP/FN, precision/recall/F1, four-class support, confusion matrix, macro and weighted F1, accuracy and a Wilson confidence interval. Macro F1 averages all four classes equally; weighted F1 uses their support. Missing class rows cannot be inferred from an overall score. Classes with no support receive zero F1 under the script's documented four-class convention.

The comparison baseline is the current catalogue parser evaluated on the same records. It is not an independently evaluated ATS, and an extraction system identical to that parser will have identical scores. Collection dates, source selection, held-out splits, annotation guidelines, independent annotator records and adjudication must accompany any future results. Agreement cannot be reconstructed from final labels alone.

### D Error analysis

Expected failure modes include catalogue omissions, ambiguous abbreviations, mixed listing/navigation text and dynamic job-page changes. Evidence comparisons can overstate support when terms appear without substantive context or when sources repeat a self-reported claim. Provider failure creates uncertainty, not a negative capability label. A labelled error sample is required to measure these effects and identify whether semantic extraction improves them.

## V Conclusion and Future Work

Drive2Hire demonstrates an on-demand browser-integrated preparation workflow with local requirement extraction, transparent evidence labels, preparation actions and authenticated saved records. Functional tests and a narrowly scoped local HTTP benchmark provide reproducible engineering evidence. They do not validate the historical accuracy figures or the effectiveness of the four evidence labels.

Future work includes a labelled extraction and evidence dataset, a documented baseline comparison, error and accessibility studies, source-availability handling, supported-site browser tests, production deployment and retention controls. Optional semantic or LLM extraction should be evaluated before replacing the current parser. Multilingual technical assessment and voice input require implementation and user evaluation. Additional portals may include FreshersWorld and Internshala; Naukri is already represented in the present extraction code.

## References


[1] M. Zhang, K. Jensen, S. Sonniks and B. Plank, "SkillSpan: Hard and Soft Skill Extraction from English Job Postings," Proc. NAACL-HLT, 2022, pp. 4962-4984. doi: 10.18653/v1/2022.naacl-main.366.

[2] N. Reimers and I. Gurevych, "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks," Proc. EMNLP-IJCNLP, 2019, pp. 3982-3992. doi: 10.18653/v1/D19-1410.

[3] M. Vyas, A. Chakraborty and V. Gupta, "JobMatchAI - An Intelligent Job Matching Platform Using Knowledge Graphs, Semantic Search and Explainable AI," Proc. ACL, vol. 3: System Demonstrations, 2026, pp. 526-535. doi: 10.18653/v1/2026.acl-demo.52.

[4] R. V. Dhanalakshmi et al., "AI-Powered Resume Screening System Using NLP and Machine Learning," Proc. ICICI, 2025. doi: 10.1109/ICICI65870.2025.11069785.
