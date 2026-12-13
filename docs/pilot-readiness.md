# Drive2Hire pilot readiness

Updated: 20 October 2026, Asia/Calcutta.

The intended audience is engineering students preparing for placements. The first result should show an evidence match, three gaps and one next action. Detailed source evidence remains available through expandable sections. Page extraction uses the current job page; when selectors fail, highlight its description and retry. No pasted job/project description is required.

## Implemented safeguards

- Supported job/coding hosts have explicit manifest permissions; other pages use activeTab. No blanket `<all_urls>` permission or remotely loaded executable code.
- Profiles and resume text remain available locally between browser sessions. Explicitly saved account records, coding imports, observations and goals also have server persistence; this is not a completely local or stateless system.
- The API key stays on the backend. Provider errors/timeouts fall back explicitly; generated extraction quotes must appear in the supplied description.
- Successful requirement extraction has a bounded five-minute memory cache. Candidate evidence is excluded. Burst protection resolves valid sessions to their account, with anonymous/IP limits and a separate IP ceiling; distributed quotas are still required before multiple backend workers.
- Skill labels say Supported rather than Verified. Per-skill mistake reports stay locally on the device and link users to the existing correction editor. Feedback does not automatically change scores.
- Account export/deletion and local deletion are separate operations. Site exclusions are available in Settings and extension options.

## Before recruiting a pilot

1. Run the acceptance tests and manually load the extension in Chrome and Edge. Check sign-in, fresh-install tour, consent, real LinkedIn/Naukri job pages, selector failure, exclusions, coding imports, logout and deletion. Browser previews do not prove Chrome tab access.
2. Deploy one HTTPS backend with secrets outside the extension. Configure origins, OAuth redirect/client identity, backups, retention, health checks and structured error monitoring. Add shared per-account quotas before multiple workers. Never use the local trust-authenticated development database in production.
3. Supply actual operator contact details and hosted privacy/terms URLs. Review platform access policies. Disclose actual transferred fields rather than claiming no storage or guaranteed legal compliance.
4. Verify a live successful model call with the deployment's credentials and model. Do not promise a fixed 545 ms response time; measure the whole flow, including external services.
5. Prepare accurate screenshots and a short demo. Store registration, publishing and public rollout require the owner's action; no account purchase or publication has been performed.

## Pilot protocol

Recruit 30–50 consenting students through the project team or placement cell. Use developer-mode or an approved restricted distribution. Record baseline readiness and a second session over the following two weeks. Do not upload resumes or interview transcripts for research without separate consent.

Collect only consented measurements: time to first useful result, analyses completed, extraction corrections per reviewed requirement, source-fetch failures, provider fallbacks, repeat users, and self-reported actions (resume improvement, practice, application). Record denominators and missing responses. A match score alone is not an employment outcome.

Have two reviewers label a sample of extracted requirements against the original job text and report agreement, precision and recall. Keep public activity evidence separate from demonstrated proficiency. Review changes with participants before collecting quotations. Publish no invented pilot results or testimonials.

Expand distribution only after repeat use, acceptable extraction quality and reliable source retrieval have been observed. This document is a preparation checklist, not proof that those external validations are complete.
