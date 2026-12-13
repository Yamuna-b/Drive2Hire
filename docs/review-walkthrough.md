# Review walkthrough

Build 0.5.48 adds Settings → Review walkthrough → Open sample walkthrough when reviewMode is enabled.

The six sample screens demonstrate account entry, candidate evidence, job cards, a guided question, score arithmetic and reviewed application steps. They remain inside an isolated dialog. They do not create accounts, fetch private repositories, call Gemini, persist sample records or send applications. Sample content is labelled and stays separate from live opportunities.

Use the live Home feed and current-page analysis for real-source demonstrations. Google authorization, GitHub private authorization and employer submission require their real configuration and tests; the walkthrough does not establish them as working integrations. Public hosting is not simulated as a successful deployment.

Reload the unpacked extension, open Settings, launch the walkthrough, and close it to return to the real workspace. No sample cleanup or account deletion is required.
