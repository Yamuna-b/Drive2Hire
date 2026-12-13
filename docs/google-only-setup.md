# Google-only authentication: developer setup and review status

## What changed

The previous extension used `chrome.identity.getAuthToken`, passed an access token, and selected the backend account by email. The new flow uses `launchWebAuthFlow`, authorization code + PKCE, a five-minute single-use server challenge, nonce, Google signature/issuer/audience/expiry validation using `google-auth`, and a unique Google `sub` → Drive2Hire user mapping. Only `openid email profile` is requested. Our opaque eight-hour sessions remain hashed in SQL and logout revokes the selected session. No Gmail or sending permissions; no Google password collection.

## Exact local configuration needed

Inspection on 23 October found none of `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, or `GOOGLE_REDIRECT_URIS` configured in the local environment. The old manifest contained a hardcoded client ID, but a client ID alone does not establish its Cloud project, client type, permitted redirect or consent-screen state. Those cannot be inspected from the repository.

1. Load the **current** `extension` folder in Chrome and copy its ID from `chrome://extensions`. Keep that ID stable during testing; moving the unpacked extension can change it.
2. In your Google Cloud project, configure Google Auth Platform branding/audience. For external testing, add **both** Google accounts as test users. Use your developer support email and truthful app details. Students do not create Cloud projects.
3. Create an OAuth client of type **Web application** for this backend code-exchange flow. This replaces the old Chrome `getAuthToken` configuration. Add the exact authorized redirect URI `https://EXTENSION_ID.chromiumapp.org/google` (including `/google`; no extra trailing slash). The extension obtains this with `chrome.identity.getRedirectURL('google')`.
4. Put the Web client ID and secret only in the backend `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. Put that exact redirect URI in `GOOGLE_REDIRECT_URIS`. Multiple allowed development/release IDs can be comma separated. Never put the client secret in extension code, screenshots, reports or chat.
5. Add `chrome-extension://EXTENSION_ID` to `CORS_ORIGINS`. Keep local origins for the preview. Restart with `scripts/run-verified-backend.ps1` and reload the extension. `/auth/health` exposes configuration readiness and public client/redirect information, never the secret.
6. Click **Continue with Google**. Repeat using a second Google account, then return to the first. Validate saved data, sign-out and isolation. The localhost preview cannot run Chrome Identity; use the native Chrome extension.
7. For a hosted backend, keep this same Chrome redirect URI; change the extension API URL/host permission/CORS as described in deployment instructions. Add the hosted app/support/privacy information required by Google before broader distribution.

## Legacy migration: no data discarded or merged

The migration adds identity/challenge tables; it does **not** delete old users, password credential rows, guest rows or saved state. New password registration/login/recovery and guest creation are retired. The old password hashes are retained solely as legacy records; no active login hashes passwords. Existing unexpired sessions can export their account and explicitly choose **Link this workspace to Google** in Settings. Linking requires both that authenticated legacy session and a freshly verified Google identity. A Google identity already linked elsewhere is refused; email coincidence never merges data.

If a legacy session has expired, do not delete or auto-link its records. A developer-assisted migration must establish ownership, show the exact source account and obtain explicit approval before adding the subject mapping. Accounts without that evidence remain preserved. The previous Google users also lack verified stored `sub` mappings, so the same migration rule applies.

## Testing status

Automated tests mock Google's provider boundary to exercise first/returning subjects, account separation, changed email, explicit legacy linking, invalid and expired challenges, replay rejection, logout and data persistence. These are **not** two real Google account tests. Do not present native Google login as complete until the local Cloud configuration and two-account checklist pass.

Direct Google sign-in adds no paid authentication broker or SMTP service. `google-auth` and `requests` are open-source verification dependencies. Hosting, model usage and unrelated API quotas are separate costs.

Official references: [Google backend verification](https://developers.google.com/identity/sign-in/web/backend-auth), [Google OIDC](https://developers.google.com/identity/openid-connect/openid-connect), [Chrome Identity redirect behavior](https://developer.chrome.com/docs/extensions/reference/api/identity).
