# Annotation rubric and study collection procedure

Version evidence-support-v1. Prepared 26 October 2026. Protocol only; no participants, annotators, permissions or results are invented. Confirm institutional/venue research requirements before collection.

## Research question and boundary

Does adding available project and external coding/repository evidence improve agreement with independent evidence-support judgments compared with resume-only input, on the same held-out job/profile cases? This does not ask whether a student is competent or likely to be hired. Classifier accuracy against this rubric is agreement with an operational evidence-support definition, not mastery accuracy.

Separate three experiments:
1. Extraction: identify canonical required/preferred skills from job descriptions, using permitted source snapshots and independent skill annotations. Use evaluation.metrics only with actual extraction predictions. The classifier study below uses annotated requirements so extraction errors cannot be silently mixed into classification.
2. Classification ablation: fixed annotated requirements and three candidate-evidence conditions, identical held-out cases and one frozen classifier build.
3. Student usability: separate consented task study, active effort, interruptions/corrections, accessibility and completion outcomes. Not inferred from software tests.

## Before collecting

Record build snapshot hash, rubric version, collection dates, permitted job sources, inclusion criteria and independently chosen annotator identifiers. Keep the mapping from pseudonyms to real participants/annotators in restricted local records outside the repository. Record actual credentials/experience of annotators in a consented study document; do not invent qualifications or replace annotators with AI agents. Decide sampling/sample size before inspecting held-out results. Do not call a small convenience pilot population-representative.

Use a private directory such as evaluation/study-local (gitignored). Do not put raw resumes, contact data, credentials, private code or consent documents in templates or public exports. Store references/hashes to restricted records where possible. Reuse of provider data and student materials requires appropriate permission; a URL or checkbox in a JSON file is not evidence that permission exists.

## Independent human labeling

Annotators read the same pseudonymised job requirement and authorised evidence packet independently, without system predictions, heuristic score values or other annotators' labels. Annotate extraction before showing system-extracted skills. Each decision records skill, source passages/references, date, label and rationale. Keep original independent files immutable; merge their labels only after collection. The tool computes agreement from independent labels before adjudication. At least two complete independent label sets are required by the current fixed-rater Fleiss agreement implementation; three raters may be used if actually available. Do not mix differing rater counts in a single run.

## Operational evidence labels

| Label | Human judgment boundary |
|---|---|
| Supported | The authorised packet contains relevant, concrete application evidence for the requirement, with an identifiable relationship to the student's stated contribution; the evidence is sufficient under the recorded rubric. This is support for a claim, not proof of mastery. |
| Partially Supported | There is relevant but limited evidence (for example a resume claim plus a project summary with insufficient application/contribution detail). Record what is missing. |
| Unverified | Evidence cannot be inspected, contribution is unresolved, sources conflict, or an assertion cannot be assessed with the packet. Do not infer inability from unavailable private evidence. |
| Missing | The relevant accessible packet has been inspected and contains no supporting claim or evidence for the requirement. This describes packet coverage, not confirmed lack of skill. |

Do not label repository language counts, dependency declarations, total commits, another person's code, written fluency or confidence as mastery. A linked project can support different skills differently. Distinguish authentic activity from the student's individual contribution; do not infer ownership from a handle alone. An assessment answer is a limited observation, not replacement for all other evidence. Record contradictory evidence rather than resolving it by keyword count.

Gold labels must be human judgments under this rubric, not copied from the classifier's branch conditions. Disagreement with code is informative, not a reason to edit the reference label until it agrees.

## Requirement annotation

Use the original description passage to identify required/preferred status and alternatives. Canonicalise aliases consistently. Annotate Python OR Java as an alternative group in the source worksheet; the current classifier does not fully support group logic, so record these cases as a separate error category rather than claiming solved AND/OR interpretation. Avoid recommendation-card text and duplicate page blocks. Preserve annotated passages for extraction error analysis.

## Sampling and leakage

Assign development/test groups before tuning rules or weights. Keep every profile, job identifier and duplicate description within a single split; repeated cases within a split are allowed but are not statistically independent. The validator rejects the same job/profile/text hash crossing splits. Similar reworded postings need manual duplicate review beyond exact hashes. Keep test labels hidden from developers while choosing thresholds and weights. Do not optimise weights on held-out labels.

## Adjudication

Compute and preserve initial agreement. Review disagreements after independent files are locked. A designated reviewer records the final label, their identifier, rationale and evidence references. Consensus cases also need a traceable final decision. Never overwrite independent labels. Record unresolved cases explicitly and decide exclusion policy in advance; do not silently drop hard cases to improve metrics. The current report requires an adjudicated label for every included test instance.

## Ablation conditions

- resume_only: resume text only; remove declared project text, repository/coding evidence, proficiency/interview fields and graded practice.
- resume_projects: resume and authorised project descriptions; external repository/coding and interview/practice fields removed.
- full_evidence: resume, project and authorised available external evidence. State whether saved self-report/assessment is included; do not change this between cases without recording it.

Use identical annotated requirement lists for all conditions. Record output labels for every included case/skill and condition, including mistakes. The reporting tool requires complete predictions from all three conditions and a matching build hash. It does not generate predictions or independently verify that the investigator actually withheld each excluded source. Preserve runner requests and responses in restricted research storage. Do not include secrets in requests or logs.

## Reporting

Report job/profile/skill-instance counts, class supports, confusion matrices, accuracy, macro/weighted F1 and paired corrected/regressed counts. Fleiss kappa is pre-adjudication agreement; it is undefined for degenerate one-class marginals. Zero-support classes remain in macro F1 with zero F1 by convention. Repeated instances share jobs/profiles, so use an appropriate clustered uncertainty analysis before making population claims; do not mislabel an independent-instance Wilson interval as cluster-valid. Sensitivity analysis and clustered bootstrap are still separate work, not claimed by this script.

No software-generated report alone proves real consent, independent annotation, external model success, research validity or hiring benefit.
