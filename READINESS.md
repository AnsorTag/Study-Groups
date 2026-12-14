# Exercise 4 readiness · 14 December 2026

## Live URL and verification

No public deployment has been verified. `course.json` deliberately leaves `liveUrl` empty. No cloud resources were created. Local checks used real Docker and temporary PostgreSQL, mocked Google and Gemini, and local Chromium.

Local verification passed 64 Python tests, 100% service coverage including 50 branches, 98.60% overall coverage, 12/12 MCP checks, 32/32 Exercise 2 checks and 18/18 Exercise 3 checks. Exercise 4 passed 28/29 checks. The missing public URL prevented the live probes from running.

### Deployment steps

1. After review, make this revision available in the GitHub repository connected to Render. Check that the push workflow passes. No changes were pushed during this work.
2. In [Neon](https://neon.com/docs/connect/connect-from-any-app), select a free project, region near the web service, target branch, database and owner role. For existing data, make a restore point or backup first. Choose **Connect**, disable pooling for this small deployment and copy the PostgreSQL URI privately. Keep channel binding if supplied. For the Docker image, use [verified TLS](https://neon.com/docs/connect/connect-securely) by setting the URI query parameters `sslmode=verify-full&sslrootcert=system`. Keep the hostname and percent-encoded credentials intact. Never paste the URI into Git, chat or a screenshot.
3. In [Render](https://render.com/docs/blueprint-spec), select **New → Blueprint**, connect the repository and select the reviewed branch with `render.yaml`. Confirm one free Docker web service, no paid resources, and supply `DATABASE_URL` privately. Stop if a paid plan is required. Apply the blueprint. Auto-deploy is off. For manual setup use **New → Web Service**, Docker runtime, repository root, free instance, health path `/health`, and the same environment variables. Leave the start command unset. Render supplies [the public origin](https://render.com/docs/environment-variables) and [port](https://render.com/docs/web-services).
4. Open the assigned HTTPS hostname. Confirm `/health` responds with HTTP 200 and `ok`, and `/` redirects to the sign-in page. Copy the exact HTTPS origin without a trailing slash. If using a custom domain, use it consistently for the health check host, OAuth and PUBLIC_BASE_URL.
5. In [Google Cloud](https://developers.google.com/identity/openid-connect/openid-connect), select the project. In **Google Auth Platform → Branding** enter the app name, support email and developer contact. In **Audience**, choose External and Testing and add the test accounts if applicable. Under **Data Access** use only OpenID and email. In **Clients → Create client → Web application**, add the authorized redirect URI `https://YOUR-SERVICE.onrender.com/auth/google/callback` substituting the actual host. For local testing optionally register `http://localhost:8000/auth/google/callback` on a separate development client. No JavaScript origin is required for this server flow.
6. In Render **Environment**, set `PUBLIC_BASE_URL` to that exact origin and add both Google credentials as private values. Optionally add an authorized Gemini key with appropriate budget controls. Save and deploy. Test local sign-in, explicit linking, sign-out and Google sign-in using the same account. Verify ownership survives. Cancel a Google attempt and confirm no new session. Check with a second account that private sessions remain inaccessible.
7. Enter the verified HTTPS origin in `course.json` as `liveUrl`. Run `node checks/ex4.mjs` to exercise the live health and HTML probes. Repeat after any hostname change. Use Render's manual deploy for subsequent revisions.

**How I checked** — Built the Dockerfile and ran the image as UID 10001, including a non-default port. Verified the CI startup command with disposable SQLite, then tested production mode against local PostgreSQL 16 over TLS. Health, registration, login and protected listing worked. After restarting the web container health returned 200, with one account and two seeded groups retained. The local certificate test used `sslmode=require`. Neon certificate verification, Google consent, Render routing and hosted CI remain unverified.

## Environment variables

| Name | Where and why |
| --- | --- |
| APP_ENV | Docker defaults to production. Render also sets RENDER=true. Local development defaults to SQLite. |
| DATABASE_URL | Private PostgreSQL URI for web and separately configured MCP process. Production rejects SQLite and missing TLS. Local default is sqlite:///study.db. |
| PORT | Docker defaults to 10000 and honours Render's value. Local Uvicorn command uses 8000. |
| PUBLIC_BASE_URL | HTTPS origin in production. Defaults to RENDER_EXTERNAL_URL on Render and http://localhost:8000 locally. |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | Google web client pair. Buttons are hidden until both are present. |
| GEMINI_API_KEY | Optional private provider key. Missing key selects a local fallback. |
| GEMINI_MODEL | Defaults to gemini-3.5-flash-lite. |
| MCP_TOKEN | Private login session for the separate stdio process only. |

**How I checked** — Compared the template with the application settings, Dockerfile and MCP dispatcher. The app reads process variables directly. No signing secret is needed for opaque server-side sessions. The Docker context excludes local databases and environment files.

## Failure behaviour and migrations

Web startup serializes PostgreSQL initialization with a transaction-scoped advisory lock. It creates missing base tables, runs additive migrations v001 and v002, then seeds only if there are no study groups. No existing rows are rewritten. The migrations check table existence and cannot repair incompatible column definitions. For rollback, revert the image while retaining additive tables. Recover damaged data from a verified backup. A new Neon database does not import local SQLite data automatically.

Database startup failure prevents service readiness. A query failure on `/health` returns 503. Check the Render logs, TLS settings and database availability before retrying. Google denial, expired state or invalid signatures return a sign-in error. An existing address needs explicit linking. Local passwords remain usable during Google outages.

**How I checked** — Tested repeated upgrades of older SQLite schemas with an existing user and login, a PostgreSQL restart and mocked authentication errors. Remote disaster recovery and failover have not been tested.

## Four states of the session screen

The [empty group](docs/evidence/empty.png) explains when sessions appear. [Generation in progress](docs/evidence/loading.png) changes the submit label. A [provider failure](docs/evidence/fallback.png) leaves a draft for manual editing. The [saved session](docs/evidence/scheduled.png) shows the edits.

**How I checked** — Used Playwright with synthetic accounts, a delayed fake timeout and a fake valid response. See [the UI checklist](docs/UI.md) for measurements and screenshot conditions.

## Request waterfall

**How I checked** — Chromium Navigation Timing and Resource Timing on a warm local sign-in run. The POST and redirect ended at the groups HTML response at 209 ms. CSS and deferred JavaScript each started and finished at approximately 210 ms with zero transferred bytes from the warm cache. Jinja includes group data in HTML. There is no separate list fetch. This single local run does not predict Render cold starts or Neon latency.

## Security

**How I checked** — Tests verified local Argon2 authentication, callback state and browser binding, one-time consumption, cancellation, expired or forged tokens, audience, issuer, nonce, verified email and subject ownership. Linking requires a current session plus fresh password and matching Google email. A duplicate sign-in never silently links. The callback rotates a linked session. The database enforces unique Google subject and user ID. Only the identity mapping persists, with no Google access or refresh tokens.

Production uses HTTPS-only Secure, HttpOnly, SameSite=Lax session cookies, an exact POST Origin check, trusted hosts and HSTS. Uvicorn access logging is disabled in Docker to avoid logging callback query strings. PostgreSQL smoke tests verified rejection without the correct origin, the cookie flag and successful authenticated listing. Hosted edge logs and HTTPS still need inspection.

## Known gaps ranked by risk

1. High — No live hostname, managed database restore test or provider round trip. Complete the deployment checks above before inviting students.
2. High — No per-account throttling or self-service identity recovery. Restrict access to a coursework test audience until abuse controls and a recovery process exist.
3. Medium — A copied MCP token carries the same permissions as its web session. Use a dedicated test login, protect the process environment and sign out to revoke it.
4. Medium — Only local Chromium was measured. Check mobile Safari, a screen reader, real cold starts and the custom-domain health check before broader use.
5. Low — Starlette warns about the current HTTPX TestClient transport. All tests run, but review compatibility before upgrading.

**How I checked** — Reviewed implementation and recorded the boundaries of the local test runs. No hosted availability or security audit is claimed.

## Model in production

Generating a draft sends the course, topic and duration to Google with a fixed instruction. Student names, session cookies, passwords, location and existing draft are excluded. Course and topic are user text and could contain personal information. Avoid sensitive input. No data leaves the app for generation without a configured key. The eight-second HTTPX timeout applies per network phase. Timeout, 429, malformed data and mismatched totals yield one editable fallback activity covering the requested duration.

**How I checked** — Mock transports and fake clients exercised success and failure. No paid request was made. On 14 December 2026 the [Gemini 3.5 Flash-Lite standard price table](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) listed $0.30 per million text input tokens and $2.50 per million output tokens including thinking. An illustrative 100 input and 300 output tokens cost $0.00078 at those rates. This is an estimate, not a measured bill.

## MCP in production

Run the stdio process separately from the web service, from the same revision and Python environment. Use the same private DATABASE_URL, APP_ENV=production and a valid MCP_TOKEN as described in [MCP setup](mcp-server/README.md). Never publish an unauthenticated stdio bridge. Authenticated users can discover groups, non-members can join once, and only members including owners may list sessions. Lecture tools remain public. Expiry or sign-out removes application access.

**How I checked** — The protocol checker covers the original lecture tools. Python tests also run the server over stdio and compare HTTP and MCP behavior against isolated accounts. A production Neon-backed process remains untested.
