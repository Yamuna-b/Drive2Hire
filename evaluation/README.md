# Evaluation protocol

No production evaluation dataset is supplied. Do not substitute synthetic fixtures for research results.

Supply JSONL, one record per held-out job: `id`, `jd`, `gold_skills`, `predicted_skills`, and optional `classifications` with `skill`, `gold`, `predicted`. Valid classes: Supported, Partially Supported, Unverified, Missing. Label skill aliases consistently. Record posting sources/dates, role distribution, candidate consent, annotation rubric, independent labels, disagreements and adjudication separately. Split by posting/profile to avoid leakage.

Run `python -m evaluation.metrics DATA.jsonl --out results.json`. Extraction reports micro set precision/recall/F1 and counts; classification reports all four classes, supports, confusion matrix, macro/weighted F1, accuracy and a Wilson interval. A class with no support has zero F1 by convention and is retained in the four-class macro mean. The comparison baseline is the current local catalog parser, not an independent ATS or a claimed LLM benchmark. An extraction system identical to that parser will match its baseline.

Run `python -m evaluation.benchmark --payload request.json --runs 100 --warmup 5 --out timings.json` against the newly started build. Record hardware, network, commit, database configuration and analyzer version alongside raw output. This times API HTTP round trips only. DOM extraction, rendering and external providers need separate browser instrumentation; do not call it end-to-end latency. Warm-up failures are excluded. Failed measured runs are counted and are never treated as zero milliseconds.

## Independent annotation and paired study reports

Read annotation-rubric.md first. study-template.json, case-template.json and predictions-template.json are blank templates, not a collected dataset. Do not change record_kind to collected_research until actual authorised collection has occurred. Supply actual frozen source hash and independent annotator records. Store participant data in the gitignored study-local directory or another appropriately restricted location.

Pre-adjudication agreement (requires complete independent labels, not final decisions):

```text
python -m evaluation.study evaluation/study-local/study.json --out evaluation/study-local/agreement-v1.json
```

After adjudication and actual three-condition predictions:

```text
python -m evaluation.study evaluation/study-local/study.json --predictions evaluation/study-local/predictions.json --out evaluation/study-local/report-v1.json
```

The tool refuses blank templates, missing labels, missing permission references, exact job/profile/text split leakage, duplicate predictions, build mismatches, incomplete condition coverage and overwriting an existing result file. It calculates pre-adjudication Fleiss agreement, final confusion matrices/class supports, macro/weighted F1 and paired corrected/regressed counts. It does not manufacture predictions, verify permission authenticity, replace annotators, compute hiring outcomes or establish mastery. Current scope is classification given annotated requirements; extraction/end-to-end experiments remain separate. Unit-test fixtures are deliberately synthetic software tests and must not be reported as collected research.

The optional offline runner produces actual classifier predictions without external AI or profile requests:

```text
python -m evaluation.ablations evaluation/study-local/study.json --manifest output/research-freeze-0.5.34/manifest.json --out evaluation/study-local/predictions-v1.json
```

Supply actual candidate_evidence and annotated required/preferred categories in every test case. The runner verifies all manifest file hashes against the current source before running; if any frozen file changed, restore the snapshot in an isolated directory or define/test a new version rather than changing the old manifest. The full_evidence runner condition contains resume, project descriptions, GitHub evidence text and coding statistics only. Declared profile skills, interview self-report and graded practice are excluded from all conditions to keep the source ablation controlled. It uses human-annotated requirements for classification: these are not end-to-end extraction results. The output contains pseudonymous IDs/labels, not the raw resume.
