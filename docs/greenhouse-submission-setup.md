# Authorized Greenhouse application workflow

Drive2Hire login remains Google or local demo. Students do not create developer accounts or paste API keys. This integration uses the employer's Greenhouse Job Board API, not Harvest or a student's Google credentials.

## Developer configuration

1. Obtain written authorization from the employer to use its Job Board submission endpoint. Retain the authorization record outside source control.
2. The employer's Greenhouse administrator creates/provides its **Job Board API key** through its API credentials settings. Do not request a Harvest administration key.
3. Find the employer's board token from its hosted board URL. Add that token to `OPPORTUNITY_GREENHOUSE_BOARDS` for normal scheduled discovery.
4. In the backend `.env` only, set:

       GREENHOUSE_SUBMISSION_AUTHORIZED=true
       GREENHOUSE_SUBMISSION_BOARD=YOUR_AUTHORIZED_EMPLOYER_BOARD
       GREENHOUSE_JOB_BOARD_API_KEY=EMPLOYER_JOB_BOARD_API_KEY

   The current connector supports one authorized board per deployment. Other employers retain manual handoff. Never paste the key into chat, JavaScript, screenshots, or logs.
5. Back up the database before schema changes, then apply the additive migration with `python -m alembic upgrade head`. It creates `employer_submissions`, a durable duplicate guard; it does not delete existing accounts or packages.
6. Restart the backend using the project's existing launch command. Preserve the existing Google and database configuration.
7. Confirm your application contact email and profile on Home. Select real indexed vacancies and choose **Prepare selected jobs**.
8. Open each review, select **Load authorized employer form**, complete required answers, inspect the exact attachment, employer destination, notices and answers, then **Confirm reviewed materials**. Changing a field, attachment, destination or form invalidates that approval.
9. Choose **Submit approved application** only for the selected employer/job. Do the first real test with the employer's explicitly designated test vacancy and a consenting test applicant. Approval lasts 15 minutes.

## What is supported

Text questions, single/multiple choice answers and the reviewed resume attachment are sent through backend-proxied multipart HTTPS with HTTP Basic Auth. The backend validates required fields itself because Greenhouse's endpoint does not enforce their presence. First/last name and contact email are required explicitly; names, eligibility, salary and sensitive answers are not guessed.

Required location/hidden fields, specialized uploads, demographic declarations, or employer-specific privacy-consent forms currently require the hosted employer workflow. The connector shows these as blockers. Optional demographic fields are omitted. Do not bypass these blockers or relabel a handoff as automatic submission.

The form schema is refreshed before sending. A durable unique user/board/job guard prevents repeat POSTs across package revisions. Timeout, connection failure, redirect or 5xx is **outcome_unknown**, never automatically retried. A 4xx is recorded as rejection; edit and approve again before retrying. A 2xx is recorded as an acknowledgment by the Greenhouse API, not a hiring decision, recruiter review or email confirmation. Consult the employer when an outcome is uncertain.

## Costs and verification

This implementation adds no paid authentication service or new Python dependencies. Greenhouse access depends on the employer's existing account and authorization; it is not a free universal apply-anywhere API. Existing hosting/model/API charges are unchanged. No resources have been purchased or deployed.

Automated tests use controlled provider responses only. Actual employer authorization, a real test submission, receipt confirmation with the employer, and installed Chrome interaction still require local verification. Do not describe them as completed before that test.

Official API reference: https://docs.greenhouse.io/job-board.html
