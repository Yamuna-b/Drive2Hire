# Frozen methods for Drive2Hire 0.5.34

Date: 26 October 2026. Scope: deterministic evidence classification and coverage/priority calculation, with prototype functional verification. This is not a calibrated proficiency measure. See output/research-freeze-0.5.34/manifest.json for source hashes. The Git base commit alone does not identify this modified working tree.

## Inputs and unique requirements

Job requirements are split into required/preferred buckets. Canonical names use normalize_skill from jd_parser.py. The final scorer deduplicates case-insensitive canonical names across both buckets, visiting required first, so required wins a duplicate conflict. Each unique skill counts once in N. Repeated mentions can affect preparation priority but not N. Alternatives such as Python OR Java are not comprehensively parsed into eligibility groups; the prototype may count both extracted terms. This is a limitation, not an AND/OR reasoning claim.

Candidate signals are declared skills, boundary-matched resume text, project text, GitHub text, coding-topic activity and a qualifying self-reported interview example. Presence is an exposure/claim signal, not authorship or technical mastery. Written examples qualify under lexical rules (question contains the skill, answer at least 10 characters, no listed explicit denial phrase); this is not semantic grading or an AI-use detector.

## Exact displayed labels and internal states

| Condition in evaluation order | Display label | Legacy internal state | Coverage credit |
|---|---|---|---|
| No collected signals and declared proficiency resolves to none | Unverified | missing | 0 |
| No collected signals otherwise | Missing | missing | 0 |
| Weak/beginner/learning declared level, or no repository/topic signal, or one evidence source; only signal is self-reported interview example | Unverified | weak | 0 |
| Same weak-support condition with other evidence | Partially Supported | weak | 0.5 |
| Remaining case: multiple signals, repository/topic signal, and no weak-level condition | Supported | matched | 1 |

A declared none answer clears collected signals before classification. Strong/moderate/weak levels influence rule branches but do not independently establish skill mastery. Exact proficiency phrase lookup is in _proficiency_level; it is a heuristic and can misread ambiguous self-report. Missing means no supporting signal collected, not confirmed inability. Unverified merges more than one uncertainty case. Unavailable/private/revoked evidence is not separately modelled by this core string-matching classifier; do not claim that absence conclusively establishes a gap. The public opportunity-feed matcher separately excludes unavailable/private/forked public-evidence signals.

## Corrected coverage

R = round(100 * (S + 0.5*P) / N).

S counts displayed Supported, P displayed Partially Supported, N unique extracted requirements. Unverified and Missing receive zero. All weights are heuristic. If N=0, score_defined=false; score=0 is an API compatibility sentinel, and the current Job score reads Not assessed. It must not be interpreted as zero ability. Required and preferred terms have equal coverage weights in this version. The 0.5 partial credit has not been optimised or empirically calibrated.

Before 0.5.34, internal weak counted toward coverage even when its displayed label was Unverified. That inconsistency is corrected. No historical results are transferred to the corrected method.

Assessment correctness does not change the evidence-coverage numerator or label. It remains a distinct practice observation and modifies preparation priority. This is intentional separation of available evidence from correctness on a small practice sample, not a claim of comprehensive proficiency scoring. An incorrect answer must not erase genuine project exposure; a correct answer must not be represented as verified mastery. The UI names the quantity Evidence coverage instead of Overall Readiness Score.

## Preparation priority

P0 = 100 * (0.40*r + 0.20*f + 0.15*v + 0.25*g).

- r=1 for required, 0.5 for preferred.
- Description lines are stripped/casefolded and deduplicated before frequency counting. Boundary-matched canonical mentions yield count c; f=min(c,5)/5.
- v=1 when the canonical skill occurs in the role title; otherwise 0.7 when c>0; otherwise 0.3.
- Evidence strength e=min(1, 0.55*public + 0.20*project + 0.15*resume + 0.10*declared). Public is one indicator for GitHub repositories or a topic-activity source; it is not added separately for every external source. Self-reported written examples do not add to e.
- Initial g=1-e. If graded choice results exist for that skill, a=correct/graded and g=0.65*(1-e)+0.35*(1-a). Written/skipped results with correct=null are excluded.
- Round P0 to one decimal. If legacy status=matched and a is absent or >=0.75, multiply the rounded P0 by 0.35 and round to one decimal again.
- High >=70, Medium >=45, otherwise Low. Findings sort by final descending priority. Ties retain original unique requirement order through Python's stable sort. Action lists inherit finding priority and also use stable descending sorting.

These coefficients, threshold values, title relevance tiers, frequency cap, partial-credit factor and evidence weights are hand-selected heuristics. No training, optimisation, sensitivity experiment or held-out validation establishes them as optimal. Proposed sensitivity analysis must be reported only after actual execution on labelled examples.

## Code-aligned classification pseudocode

```text
requirements = canonical unique(required followed by preferred)
for skill in requirements:
    evidence = collect bounded lexical and coding signals(skill)
    level, declared_none = interpret declared proficiency
    if declared_none: evidence = empty
    if evidence empty:
        internal = missing
        label = Unverified if declared_none else Missing
    else if weak_level OR no_repository_or_topic_signal OR one_source:
        internal = weak
        label = Unverified if only_written_self_report else Partially Supported
    else:
        internal = matched
        label = Supported
    record provenance, label and priority components
coverage = label-based formula above; undefined if no requirements
priority = separately computed heuristic using evidence and graded practice
```

## Configuration and scope record

Local parser and the classifier are included. Optional Gemini is disabled for the proposed deterministic methods evaluation; model actually used in that scope: none. Environment-configured model strings are not successful-run records and are not used to fill the original paper's model TODO. Real Google login/private GitHub, native microphone, browser end-to-end timing and production employer submission are outside the verified research scope. Discovery and document preparation are secondary implementation context.

## Changes and compatibility

No user data is deleted, accounts merged or original manuscript overwritten. Existing stored analyses are not automatically recalculated. Re-analyse a job to obtain the corrected score. Legacy matched/weak/missing response arrays remain for compatibility; researchers must evaluate candidate_status rather than treating weak as synonymous with Partially Supported. evaluation/metrics.py now accepts Supported rather than Verified and rejects unknown labels instead of silently converting old datasets.
