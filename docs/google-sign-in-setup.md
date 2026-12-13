# Google sign-in configuration

The extension uses Chrome Identity `getAuthToken`, not a Web application redirect flow. The old code attempted `launchWebAuthFlow` with the same client after a failure, which could open Google's `redirect_uri_mismatch` error page. That fallback has been removed. Cancelling or misconfigured sign-in now leaves the user in the panel with an error and guest access available.

For the project owner:

1. Open `chrome://extensions`, find Placement FocusBar and copy its actual extension ID.
2. In Google Cloud / Google Auth Platform → Clients, inspect the OAuth client used in `extension/manifest.json`. It must be a **Chrome Extension** client whose Item ID matches that actual extension ID. If it is a Web application client, create the correct client instead of adding redirect URLs to this flow.
3. Put that public client ID in the manifest, the service worker's `GOOGLE_CLIENT_ID`, and the backend `GOOGLE_CLIENT_ID` environment setting. Restart the backend after changing its environment and reload the extension.
4. Configure the OAuth consent audience and test users if the app is in testing. Keep a stable extension ID across development/install locations; Chrome documents using the store public key in the manifest for that purpose. Do not invent a key or substitute an unrelated extension ID.
5. Click Sign in with Google and verify the backend session and account profile. Opening the panel alone does not initiate interactive sign-in.

This cannot be fully repaired by changing CSS or a local redirect string: the owner must control the matching Google Cloud OAuth client. Google passwords and client secrets must never be placed in the extension. A client ID is public configuration, not a secret.

Official documentation: https://developer.chrome.com/docs/extensions/how-to/integrate/oauth
