# Optional GitHub App evidence — separate from Google login

Public-profile analysis remains available without this connection. No user pastes a PAT or password.

## Developer configuration

1. Register a **GitHub App**, not a classic OAuth App. Select Repository permissions: **Contents Read-only** and **Metadata Read-only** (automatic). No write, administration, deletion, email, Actions or organization permissions. Use selected repositories during installation.
2. Set the user authorization callback to `http://127.0.0.1:8000/github/private/callback` for local development; add the hosted HTTPS callback later. Enable user authorization. Keep expiring user access tokens enabled; this initial connection requires reconnecting on expiry rather than silently using long-lived tokens.
3. Put `GITHUB_APP_ID`, `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET`, and `GITHUB_APP_CALLBACK_URL` in the backend `.env`. Generate `INTEGRATION_ENCRYPTION_KEY` using `Fernet.generate_key()` locally and retain it securely; changing it requires reconnection. Never put it or tokens in extension code.
4. Install the App on only the repositories you want to expose. In Drive2Hire Settings, open Optional private GitHub projects → Authorize GitHub App → Load authorized repositories → select projects → Save selected repositories.

## What the current endpoints read

`/user` establishes the GitHub user. `/user/installations` and `/user/installations/{id}/repositories` enumerate repositories the App and user can both access. `/repositories/{id}/languages` reads only selected repositories' language summaries. Displayed metadata includes repository name and latest pushed timestamp. This version does not clone code or retrieve private dependency files. Installation/user scopes bound the GitHub App user token.

Tokens are encrypted on the backend and excluded from export/browser responses/logs. Private evidence is fetched on demand and not inserted into the public GitHub cache, job evidence or Gemini input. **No private-AI transmission is implemented or authorized.** A future private-AI feature requires a separate preview and explicit consent showing the exact data to transmit; public Gemini opt-in alone does not authorize it.

Disconnect deletes the local connection, selection and any pending connection challenges. No private source code is persisted. Users can additionally revoke/uninstall the App in GitHub Settings; revoked/expired access requires reconnecting. Missing access is never a missing-skill classification.

## Review status

The adapter and Settings controls are implemented. Live authorization, repository selection, read-only behavior, disconnect and revocation must be tested against the configured App before calling the integration complete. App registration and API usage remain subject to GitHub's quotas/terms; backend hosting is separate.

[GitHub App permissions](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app)
