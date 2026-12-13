# Drive2Hire panel question bank

Prepared 25 October 2026. Read with technical-defence-handbook.md. Answers describe the current implementation unless explicitly labelled proposed. This covers common deep questions, not literally every question a panel can ask.

## A. Measurement and scoring

**1. How can you measure how much Python a student knows?**
We do not establish an absolute Python mastery percentage. We observe evidence and performance on selected questions. A mastery claim requires a defined competency blueprint and validated tasks.

**2. Then what does a 70% result mean?**
Name the screen/metric. Job readiness is evidence coverage over extracted requirements. A quiz percentage is correct items over graded items. Priority is a preparation index. None is automatically 70% skill or 70% hiring probability.

**3. How is a particular skill classified?**
The backend checks profile/resume/project/GitHub/topic evidence and simple legacy self-reported level rules. Sparse or weak evidence is partial; stronger corroborated evidence may be Supported. These are source-support judgements, not independent mastery verification.

**4. Why does partial support receive 0.5?**
It is an initial coverage-credit design choice. We have not shown that partial evidence represents exactly half the real competency. Its influence needs sensitivity analysis and expert validation.

**5. Why not give each skill a percentage?**
That precision would be misleading without calibrated measurements. A categorical support label with provenance and a small quiz score is a more honest representation of current evidence.

**6. Why the 40/20/15/25 weights?**
They express a proposed preparation policy favouring requirement importance, then frequency, relevance and gap. They are not learned or experimentally optimal. Development-data tuning and held-out evaluation are future work.

**7. Do mandatory skills count more in readiness?**
Not currently. Required/preferred findings have equal credit in the coverage percentage. Mandatory importance contributes more in preparation priority. These are separate functions.

**8. Can a mandatory missing skill be hidden by a high overall score?**
Yes, a simple average can dilute a critical requirement. We should show mandatory gaps explicitly. Hard eligibility constraints need separate user-confirmed handling; an aggregate percentage cannot establish eligibility.

**9. Is 0.8 evidence strength 80% confidence?**
No. It is a weighted indicator sum used in priority. No probabilistic calibration establishes 80% likelihood of competence.

**10. Why does GitHub/topic evidence get 0.55?**
The implementation assigns it stronger evidence weight than a textual claim, but the value is heuristic. It does not account fully for code ownership, copying, group contribution or task complexity.

**11. Do GitHub and LeetCode each add 0.55?**
No. The current public indicator combines GitHub or coding-topic evidence into one 0.55 contribution. Do not double-count it when explaining the formula.

**12. Do several sources necessarily mean independent evidence?**
No. A resume, profile and repository may describe one project. Current source indicators do not fully model dependence. Claim-level provenance and contribution-aware evidence are improvements needed.

**13. What if no skill can be extracted?**
The current arithmetic yields zero because the denominator is bounded to at least one. That should be interpreted as insufficient requirements to assess, not demonstrated zero ability. An explicit not-assessed UI state is preferable.

**14. Can quiz failure reduce readiness?**
Currently it increases preparation priority but does not directly change the readiness status/percentage. This is a known scoring inconsistency, demonstrated in the worked examples. A unified fusion rule is proposed, not already implemented.

**15. Why can Unverified receive partial coverage?**
A written example alone uses the internal weak path, while another Unverified path uses missing. These display/internal semantics need alignment. We should not conceal the difference or call it scientifically validated.

**16. How do years of experience affect the number?**
Structured years/confidence are stored as declared context. There is no validated years-to-mastery conversion. One year of repeated simple tasks is not equivalent to one year of diverse advanced work.

## B. Extraction, context and evidence

**17. Is this only keyword matching?**
Local extraction includes a catalogue, aliases, boundary handling and requirement-context rules. The evidence/assessment/workflow layers extend beyond extraction. Still, the local text matching is largely lexical; it is not a complete semantic understanding system.

**18. How do you avoid matching Java inside JavaScript?**
Boundary-aware matching and catalogue/alias handling reduce such collisions. Symbol-containing names need specific handling. Regression tests cover selected cases, not every term.

**19. What happens to unknown skills?**
They may be missed by the catalogue. Optional LLM extraction can expand coverage if it returns supported source evidence. Unknown terms and unassessed skills should remain visible as uncertainty rather than being invented or silently graded.

**20. Does required/preferred always work?**
No. Section headings and cue words are heuristics. Ambiguous wording, nested requirements and negation can defeat them. Extraction needs expert-labelled error analysis.

**21. Does a quoted JD phrase prove the extracted skill is correct?**
It proves a phrase exists in the supplied text. It does not guarantee the canonical name or required/preferred interpretation is semantically correct.

**22. Does repetition imply importance?**
Only weakly. Exact duplicate lines are removed and frequency is capped, but copied/paraphrased content can still bias it. Requirement and role-context signals are separate because frequency alone is inadequate.

**23. What if a resume exaggerates skills?**
Textual mentions are claims. Additional sources and assessment can provide support, but the current system cannot guarantee truth. It is a preparation assistant, not an independent credential verifier.

**24. Does a repository prove the student wrote it?**
No. Public repositories can be forks, copied code or group work. The public collector labels/excludes forks in its evidence processing, but full contribution and ownership verification is not established.

**25. Does package.json prove React proficiency?**
No. A dependency declaration supports that a project declares a technology. It does not prove meaningful use or personal mastery. The UI intentionally avoids dumping dependencies as if they were achievements.

**26. Can DSA activity prove Python or backend skill?**
No automatic general equivalence exists. The current topic indicator uses matching topic names and positive counts, so topic evidence should be interpreted narrowly. A principled topic-to-competency map would require validation.

**27. What if the student has private projects?**
Unavailable public evidence should not be interpreted as no ability. Optional selected-repository GitHub App support is prepared, but live integration validation is pending. Alternative evidence should remain possible.

**28. What about outdated evidence?**
Fetching time is not the same as skill recency. The present scoring lacks a fully validated recency/decay model. Periodic assessment and explicit evidence dates are proposed improvements.

**29. What does ESCO contribute?**
Terminology/concept alignment. It does not validate the candidate's skill or supply a calibrated proficiency percentage. O*NET is not integrated.

## C. Assessment and language

**30. How are technical answers checked?**
Reviewed multiple-choice items are graded on the backend against stored keys in an owner-bound attempt. Main-interview written alternatives remain ungraded. AI learning feedback is a separate, fallible feature.

**31. Is 2/2 enough to call someone expert?**
No. It establishes two correct answers. Breadth, difficulty, task representativeness and reliability are insufficient for an expert classification.

**32. Why only 29 questions?**
That is the current reviewed offline bank, covering 22 labels. It is a prototype coverage limit. AI-generated practice can add variety, but generated items are not a substitute for reviewed, calibrated assessment coverage.

**33. How do you prevent guessing or cheating?**
The present MCQ flow does not eliminate guessing or external help. Server-side keys and owned attempts protect integrity of stored results, not the student's behaviour. Performance tasks and study design are future work.

**34. Why save and reuse answers?**
To reduce repeated student effort. Stable IDs/revisions distinguish genuinely new or changed questions. Reuse also risks stale or memorised answers; there is no validated refresh interval yet.

**35. What if users cannot type or speak English?**
Structured choices, five interview languages, optional typing and optional voice reduce barriers. Neither voice nor fluent English is required for selecting answers. Translation quality and accessibility outcomes still need user studies.

**36. Are translated versions equally difficult?**
Not established. Translation availability is implemented; measurement equivalence needs expert review and participant testing. Identical option indices alone do not establish linguistic fairness.

**37. Does the speech system grade accent or confidence?**
No validated accent/confidence grading is implemented. Voice is an optional input method. Transcription errors can change an answer, so users need opportunities to inspect/correct text.

**38. What does adaptive learning mean here?**
The AI learning path adjusts a bounded level using a prior checkpoint score. It is not a calibrated item-response-theory adaptive test or proof of long-term learning benefit.

## D. Gemini, engineering and failure handling

**39. What did your team build beyond Gemini?**
Browser integration, local extraction/context rules, evidence processing, explainable scoring, server-side assessment, remembered answers, asynchronous updates, source handling, ownership/persistence and reviewed application workflow. Gemini is an optional component in that system.

**40. Does it work if Gemini is unavailable?**
Local extraction/matching and reviewed practice can operate with the backend available. AI enrichment, generated lessons and model transcription may be unavailable. Do not claim complete offline operation.

**41. Why can results change with AI enabled?**
The downstream arithmetic may be deterministic while the extracted inputs change. Record the model, source snapshot, parser/configuration and fallback status to interpret a change.

**42. How do you prevent hallucination?**
Structured schemas, size/type checks, source-quote checks and fallbacks reduce risk. They do not prove factual correctness or eliminate prompt injection.

**43. Why was the local demo asking for sign-in?**
Displayed profile state and valid backend authentication are different. Recent fixes coordinate demo session readiness, renewal and token selection. Automatic review mode removes the sign-in screen; native Chrome still needs final confirmation.

**44. Is demo mode a shared insecure account?**
No. It creates an isolated anonymous backend account/session. Existing Google account data is preserved separately. Backend ownership checks remain in place.

**45. How do you handle a changed job while analysis is running?**
URL/generation/analysis identifiers prevent stale refinement replacing a newer result. This addresses tested race cases, not every possible portal behaviour.

**46. Does Connected mean everything works?**
No. It indicates backend health/connectivity. It does not establish a valid user session, successful extraction, external-provider availability or successful end-to-end analysis.

**47. Is the system real-time?**
It is interactive and retrieves current supported-page/source data on demand, with bounded caches. It has no hard real-time deadline guarantee. Cache age, network and provider delays matter.

**48. Is 545 ms established?**
No current end-to-end evidence establishes that guarantee. Separate DOM extraction, local API time, assessment interaction, external calls and rendering. Publish representative latency distributions and failures if measured.

## E. Accuracy, experiments and contribution

**49. How do you measure extraction accuracy?**
Use independently labelled gold skills and report precision, recall and F1 with counts and alias policy. A student's match score is not an extraction metric.

**50. How do you measure classification quality?**
Compare with expert rubric labels and report the full confusion matrix, class support, accuracy and per-class/macro/weighted F1. First align runtime Supported with the evaluation schema's older Verified label.

**51. Why not accuracy alone?**
Imbalanced classes can make a majority-class system look accurate. Per-class results and macro-F1 expose neglected classes. The choice of reference rubric also limits what accuracy means.

**52. Who supplies ground truth?**
Independent qualified annotators applying a predefined rubric; disagreements and adjudication must be recorded. The system's own predictions or Gemini outputs cannot simply be treated as independent ground truth.

**53. Do 62 passing tests prove accuracy?**
No. The latest recorded Python suite tested software behaviour on fixtures/mocks; JavaScript suites tested selected flows. Functional correctness, provider correctness and scientific measurement validity are different.

**54. What baseline will you compare against?**
At minimum a defined keyword method and the local catalogue path, evaluated on the same held-out records. Optional model-only/combined variants and evidence ablations help identify added value. No completed commercial ATS comparison is established.

**55. How will you show your weights help?**
Use expert-rated preparation usefulness, rank stability and ablations on development/held-out data. Do not tune weights on the final test examples and then report them as unbiased results.

**56. What is novel?**
The proposed contribution is the student-oriented integration of contextual job comparison, multiple evidence sources, reusable accessible assessment and actionable workflow. A unique algorithmic or scientific novelty claim requires a separate literature comparison and evidence.

**57. How will you show student benefit?**
Measure active time, repeated inputs, corrections, task completion and usability on equivalent manual/assisted tasks. Account for learning/order effects. No time-saving percentage has yet been established.

## F. Privacy, sources, deployment and applications

**58. Is no data stored?**
No. Raw resume text is browser-retained; uploads reach the backend for processing; derived account state and sessions are persisted in PostgreSQL. OCR may create temporary render files. External model/speech requests have separate policies.

**59. Does Google login need Gmail permissions?**
No. Basic identity scopes are sufficient. Google passwords are never collected. The developer configures the OAuth app; students need no API keys or Cloud project.

**60. Is private GitHub code sent to Gemini?**
Not in the current private evidence path. Private metadata remains separate. Any future AI transmission requires separate explicit consent describing the actual data.

**61. Does user consent make scraping every site permissible?**
No. Browser permission, user consent and provider/platform authorisation are distinct. Technical access does not establish terms compliance or legal certification.

**62. Does the system apply automatically to real employers?**
Current confirmed submission is a controlled demo receiver with exact package approval and idempotent receipt handling. External destinations use manual handoff. Universal unattended employer submission is not implemented.

**63. How do approvals prevent wrong applications?**
They bind to the exact content hash/destination and expire. Edits invalidate approval. This is a tested controlled workflow, not proof of every external portal outcome.

**64. Can you guarantee ATS compatibility?**
No. The ATS score is advisory arithmetic, not an employer's actual parser result. Formatting and keyword heuristics need validation against chosen ATS tasks.

**65. Is it deployed publicly and free without limits?**
No public deployment has been completed. Deployment files are prepared. Open-source libraries do not remove hosting/model/API quotas, operational costs or free-tier restrictions.

**66. What should you prioritise next technically?**
Unify assessment and readiness semantics; distinguish unassessed from missing; improve evidence provenance/ownership; expand reviewed assessment coverage; validate weights and language equivalence; complete native-browser/provider testing; conduct a labelled evaluation and student pilot.

## A short oral answer to memorise

> We measure evidence support and performance on specific questions, not an absolute percentage of skill mastery. Our local rules classify evidence and compute job coverage; a separate weighted index ranks preparation needs. The weights are transparent heuristics, not experimentally optimal probabilities. To establish accuracy, we need independently labelled examples and a held-out evaluation. We can explain every current rule, and we also identify where the scoring policy still needs improvement.
