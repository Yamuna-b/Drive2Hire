# Claim to evidence audit

Date: 26 October 2026, Asia/Calcutta. The original six-page PDF was reviewed locally and is not included here. Supporting implementation is the working tree leading to build 0.5.34, not the unchanged Git base commit alone. This is a software/source audit, not independent validation of assessment accuracy.

Status meanings: supported = source or a named executable artifact supports the limited statement; unsupported = required empirical records not located; unverified = implementation or a claim exists but the stated external/real-user behavior has not been established.

| Exact claim and location | Code or artifact | Status | Correction |
|---|---|---|---|
| Abstract p1: "client-side placement optimization architecture" | extension background/side panel plus backend/main.py | Unsupported as a client-only description | Browser-integrated client/server prototype |
| Abstract p1: "a large language model extracts and normalizes" | backend/routers/job.py; services/jd_parser.py and gemini.py | Supported only as optional path | Local parser plus optional schema-validated enrichment and fallback; do not imply every result used Gemini |
| Abstract p1: "Verified, Partially Supported, or Missing" | routers/job.py candidate_status | Outdated/unverified as evaluated taxonomy | Supported, Partially Supported, Unverified, Missing; rerun any classification evaluation using final definitions |
| Abstract p1 / III-A p2 / III-C p4: candidate data "are not persisted; only account identity" | models/user_state.py, application_package.py, opportunity_index.py; account.py | Contradicted by code | Explicit browser-local and account-scoped backend persistence; generated document bytes can be stored |
| Abstract p1 and IV p5: "30 live job postings and 10 student profiles" | evaluation directory contains no corresponding labelled job/profile dataset | Unsupported by located artifacts | Remove sample-size claim unless original records are supplied |
| IV p5: "prepared independently by three domain experts" | No independent labels, rubric or adjudication records located | Unsupported | Remove; do not invent annotation records |
| Abstract/IV/V: "85.5%" accuracy | No supporting per-instance predictions/gold labels/confusion matrix located | Unsupported | Remove from abstract, table and conclusion pending reproducible evaluation |
| IV p5 Table I extraction and weighted class metrics | evaluation/metrics.py exists, but no input supporting published table located | Unsupported experimentally; values arithmetically plausible | Do not preserve/relabel figures without records; metrics script is tooling, not experimental evidence |
| IV p5: 50 runs and 120/340/85 ms stages; "545 ms" | evaluation/timings-local.json + benchmark-environment.json record an older 100-run loopback backend test, model_provider null | Unsupported for browser/Gemini end-to-end | Remove breakdown; older file cannot be transferred to current build |
| III-B p3 Algorithm 1: all-source intersection -> Verified | Actual code checks evidence types, source count and declared level | Contradicted | Replace with code-aligned pseudocode in methods document |
| III-B p3 runtime novelty beyond dictionaries | Local catalog/rules retained; optional enrichment | Unsupported as an unconditional capability | State vocabulary limits and optional enrichment separately |
| III-B p3 TODO model; Fig2 provider label | Configured model/fallback are environment-controlled; successful experiment model not recorded | Unverified | Do not fill with a configured name as though experimentally used |
| III-B p3 / Introduction p2: accessible multilingual/voice assessment | guided-analysis.js, voice-input.js, locale files; mocks/software checks | Supported implementation, unverified accessibility benefit | Optional choices/typing/language support; no fairness or native microphone success claim |
| III-E p4: "only for the current session" / temporary data cleared at logout | persistent browser/account records | Contradicted | Logout invalidates session; deletion is separate. Describe actual retained fields |
| III-E p5: "nothing stored = no deletion needed" | account export/delete routes and browser controls | Contradicted | User-controlled export/deletion with storage-scope distinctions |
| III-E p5: avoidance of biased profiling | No student/fairness study located | Unsupported | Design intention and limitation, not measured outcome |
| Fig3 p4 real-time job-analysis screenshot | Image shows older Home screen | Caption unsupported by image | Remove old image; capture actual current Job output after browser verification |
| Fig4(b) p4 evidence check | Image shows Company View | Incorrect caption | Remove/replace with matching content |
| Fig5(b) p4 recommendations | Image shows Settings/upload form | Incorrect caption | Remove/replace; mask personal data in any new captures |
| V p5 learning/dashboard entirely future | learning.py, progress.py, associated UI exist | Outdated scope statement | Implemented prototype interfaces; validation and expansion remain future |
| New discovery capability | worker + opportunity index + earlier recorded live source check | Supported limited implementation | One configured employer board; no market-wide coverage or hosted 24/7 claim |
| New resume preparation | application_resume.py and regression tests | Supported file/content generation, unverified visual pagination | Confirmed facts, exact document package hash; no general ATS acceptance claim |
| Real employer submission | opportunities.py external mode + links | Not implemented | Manual employer handoff; no false Submitted status |

## Empirical artifact search

Searched evaluation/, tests/, docs/ and project source for the cited sample sizes, metric values and annotation claims. No original labelled corpus, annotator-specific records, adjudication file, per-instance predictions or 50-run browser stage timings supporting the paper were located in those project areas. This is a bounded repository search, not a claim about files the authors may hold elsewhere.

Located artifacts:
- evaluation/metrics.py: executable extraction/classification metric calculations; not a labelled dataset.
- evaluation/benchmark.py: API HTTP timing harness; does not instrument browser extraction/rendering.
- evaluation/timings-local.json: 100 old successful measured requests, mean about 21.15 ms and p95 about 47.14 ms; explicitly backend HTTP round trip only.
- evaluation/benchmark-environment.json: 16 October 2026 record, older analyzer, loopback client, no model provider; does not identify the final research build.
- tests/: synthetic/controlled software assertions and mocked providers; not human skill-validation evidence.
- output/resume-format-check.docx: synthetic layout fixture; not a participant resume or usability result. Visual rendering blocked by missing LibreOffice.
- docs/implementation-validation.md: chronological implementation checks, not independent empirical classification records.

## Bibliography check for revision scope

Use verified primary entries only in the new scoped manuscript. SkillSpan original [9] is wrong: Mike Zhang, Kristian Jensen, Sif Sonniks, Barbara Plank; SkillSpan: Hard and Soft Skill Extraction from English Job Postings; NAACL-HLT 2022, pp4962-4984, DOI 10.18653/v1/2022.naacl-main.366. JobMatchAI original [8] has a matching ACL2026 publisher record. Sentence-BERT has ACL record D19-1410. Greenhouse public GET documentation establishes retrieval capability, not employer submission authorisation or blanket reuse rights. Remaining original bibliography entries are not all independently cleared and should not be treated as fully verified by this revision.

Primary links: https://aclanthology.org/2022.naacl-main.366/ ; https://aclanthology.org/2026.acl-demo.52/ ; https://aclanthology.org/D19-1410/ ; https://docs.greenhouse.io/job-board.html .
