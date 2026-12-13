# Application workflow — build 0.5.45

## Implemented

- Existing scheduled Greenhouse/Lever public posting discovery and personalized Home feed preserved.
- Select up to 20 real vacancies and prepare factual application packets in one action; duplicate keys are coalesced and partial failures reported per job.
- Confirmed contact email, first/last name and phone can be reused. Local guest placeholder email is not inserted in real application resumes.
- Existing generated Word resume, uploaded attachment, skill/project selection, preview/print and exact-content review remain available.
- Reviewed employer-site handoff validates content hash, approval expiry and indexed listing freshness. Opening a page never marks submission.
- Manual outcomes are explicitly user-reported, with employer receipt unverified.
- Optional employer-authorized Greenhouse connector loads current questions, supports text/select fields and the exact resume, and binds approval to the complete packet.
- Fresh schema validation, account isolation, additive database duplicate guard, concurrent claim, idempotent success handling, rejection handling and no automatic retry on uncertain outcomes.
- Unsupported specialized or privacy/compliance forms require employer-site completion.

## Verification executed

34 targeted regression tests passed in 21.33 seconds against a disposable SQLite database, with provider doubles. Existing Google/queue, opportunity feed, resume selection/content/upload and public-source tests were included. Employer transport tests assert backend Basic Auth and multipart attachment fields. Extension JavaScript passed Node syntax checking and the 46-file extension package was validated.

The configured local PostgreSQL database was backed up in ignored tmp storage, and the additive 20261028 employer-submission migration was applied. Local servers on 8000 and 8002 were restarted. Both returned health database=connected, exposed the new routes in OpenAPI, and served the updated UI script.

## Still requires the developer/user

Configure the authorized employer board and its Job Board API key using greenhouse-submission-setup.md. No real employer application has been sent in this work. Run the employer-approved test vacancy with a consenting test applicant and verify the result with the employer before claiming production integration.

Native Chrome visual control failed with kernel-assets os error 3, so installed-extension clicks and browser appearance were not verified. Reload the installed extension after updating. Hosted always-on execution remains a separate deployment milestone; no resources were purchased or deployed. The paper release and its frozen verification supplement were not changed by this project milestone.
