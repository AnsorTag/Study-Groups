# Exercise 4 readiness · 14 December 2026

## Live URL and verification

[Study Groups](https://study-groups-7iu5.onrender.com) · [Health probe](https://study-groups-7iu5.onrender.com/health)

The deployment owner identified the earlier issue as an incorrect `PUBLIC_BASE_URL` pointing to another application. Set both Render’s `PUBLIC_BASE_URL` and `course.json` → `liveUrl` to `https://study-groups-7iu5.onrender.com` without a trailing slash. FastAPI uses this origin for host and form origin checks and the Google callback. The previous hostname’s responses do not describe this deployment.

### Verified results

| Scope | Observation |
| --- | --- |
| Public HTTPS | GET `/health` returned HTTP 200 and plain text `ok`. GET `/` reached `/login` with HTTP 200 and forms for local and Google sign-in. |
| Anonymous access | GET `/groups` without cookies returned HTTP 401. |
| Local regression suite | `python -m pytest -q` passed 75 tests. `make coverage` passed both gates with all 172 service statements and 50 branches covered and 98.54% overall line coverage. |
| Coursework | Exercise 2 passed 32/32, Exercise 3 passed 18/18 and Exercise 4 passed 34/34 including live health and HTML probes. All three ran without URL overrides. |
| Local MCP | `node mcp-server/check.mjs -- npm run --silent mcp` passed 12/12 protocol checks. The Python suite separately exercised the study group tools. |

**How I checked** — Read-only HTTPS requests and the local suite on the UI changes based on revision `2164dfa`. The requests did not sign in, modify production data or contact Gemini. Local tests used isolated databases and mocked provider responses.

### Production scope

The deployment owner reported that the core production workflows passed after correcting the origin. This report does not establish a separate test result for each provider failure mode. The interface changes below were tested locally.

**Earlier release comparison** — During the previous verification, both public assets, `/static/forms.js` and `/static/style.css`, matched revision `7b64bbc` byte for byte and differed from `2164dfa`. I repeated both requests with a fresh query string and a no-cache header. These files identify the assets served during the check, not the backend revision. Check the Render deploy history for `2164dfa` or a later revision containing the scheduling fix. Repeat the owner and member flows on that deployment.

### Deployment configuration and verification

1. In the existing [Render service](https://render.com/docs/web-services), check the deployed revision, Docker runtime, `PORT` binding and health check path `/health`. The repository blueprint disables automatic deploys. Confirm the selected revision after manual deployment.
2. Keep the [Neon connection string](https://neon.com/docs/connect/connect-from-any-app) private in `DATABASE_URL`. Back up existing data before upgrades. For [certificate and hostname verification](https://neon.com/docs/connect/connect-securely) use `sslmode=verify-full&sslrootcert=system` in the Docker image. Preserve the hostname, encoded credentials and channel binding if supplied.
3. In [Google Auth Platform](https://developers.google.com/identity/openid-connect/openid-connect), check the web client’s authorized redirect URI is exactly `https://study-groups-7iu5.onrender.com/auth/google/callback`. Keep both Google credentials private. Local testing uses a separate `http://localhost:8000/auth/google/callback` redirect.
4. After a deploy, run `node checks/ex4.mjs` without a URL override. Test sign-in, explicit linking, session visibility with a second account, agenda generation and editing separately. The public probes do not cover those actions.

### Local deployment evidence

**How I checked** — Built the Dockerfile and ran the image as UID 10001, including a non-default port. Verified the CI startup command with disposable SQLite, then tested production mode against local PostgreSQL 16 over TLS. Health, registration, login and protected listing worked. After restarting the web container health returned 200, with one account and two seeded groups retained. The local certificate test used `sslmode=require`. This local run did not exercise managed Neon or hosted CI.

## Environment variables

| Name | Where and why |
| --- | --- |
| APP_ENV | Docker defaults to production. Render also sets RENDER=true. Local development defaults to SQLite. |
| DATABASE_URL | Private PostgreSQL URI for web and separately configured MCP process. Production rejects SQLite and missing TLS. Local default is sqlite:///study.db. |
| PORT | Docker defaults to 10000 and honours Render's value. Local Uvicorn command uses 8000. |
| PUBLIC_BASE_URL | Use `https://study-groups-7iu5.onrender.com` in production. Defaults to RENDER_EXTERNAL_URL on Render and http://localhost:8000 locally. |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | Google web client pair. Buttons are hidden until both are present. |
| GEMINI_API_KEY | Optional private provider key. Missing key selects a local fallback. |
| GEMINI_MODEL | Defaults to gemini-3.5-flash-lite. |
| MCP_TOKEN | Private login session for the separate stdio process only. |

**How I checked** — Compared the template with the application settings, Dockerfile and MCP dispatcher. The app reads process variables directly. No signing secret is needed for opaque server-side sessions. The Docker context excludes local databases and environment files.

## Failure behaviour and migrations

Web startup serializes PostgreSQL initialization with a transaction-scoped advisory lock. It runs baseline migration v000 for missing base tables, followed by additive migrations v001 and v002, then seeds only if there are no study groups. No existing rows are rewritten. The migrations check table existence and cannot repair incompatible column definitions. For rollback, revert the image while retaining additive tables. Recover damaged data from a verified backup. A new Neon database does not import local SQLite data automatically.

**Baseline verification** — On a disposable PostgreSQL 16 instance, initialization created all eight tables. After inserting sample user, membership, Google identity and study session records, two further initializations left the row snapshots identical. SQLite tests also cover an existing pre-migration schema. No production database was accessed for these tests.

Database startup failure prevents service readiness. A query failure on `/health` returns 503. Check the Render logs, TLS settings and database availability before retrying. Google denial, expired state or invalid signatures return a sign-in error. An existing address needs explicit linking. Local passwords remain usable during Google outages.

**How I checked** — Tested repeated upgrades of older SQLite schemas with an existing user and login, a PostgreSQL restart and mocked authentication errors. Remote disaster recovery and failover have not been tested.

## Four states of the session screen

The [empty group](docs/evidence/new-owner-empty.png) explains when sessions appear. [Generation in progress](docs/evidence/new-loading.png) changes the submit label. A [provider failure](docs/evidence/new-fallback.png) leaves a draft for manual editing. The [saved session](docs/evidence/new-owner.png) shows the edits.

**How I checked** — The screenshots show the revised local UI with synthetic accounts, a delayed fake timeout and a fake valid response. A subsequent local Chromium regression run verified that owners can draft with topic and duration alone, that scheduling still requires time and location, and that members have no scheduling controls. See [the UI checklist](docs/UI.md) for measurements and screenshot conditions.

## Request waterfall

**How I checked** — Chromium Navigation Timing and Resource Timing on a warm local sign-in run. The POST and redirect ended at the groups HTML response at 209 ms. CSS and deferred JavaScript each started and finished at approximately 210 ms with zero transferred bytes from the warm cache. Jinja includes group data in HTML. There is no separate list fetch. This single local run does not predict Render cold starts or Neon latency.

## Security

**How I checked** — Tests verified local Argon2 authentication, callback state and browser binding, one-time consumption, cancellation, expired or forged tokens, audience, issuer, nonce, verified email and subject ownership. Linking requires a current session plus fresh password and matching Google email. A duplicate sign-in never silently links. The callback rotates a linked session. The database enforces unique Google subject and user ID. Only the identity mapping persists, with no Google access or refresh tokens.

Production uses HTTPS-only Secure, HttpOnly, SameSite=Lax session cookies, an exact POST Origin check, trusted hosts and HSTS. Uvicorn access logging is disabled in Docker to avoid logging callback query strings. PostgreSQL smoke tests verified rejection without the correct origin, the cookie flag and successful authenticated listing. The public HTTPS login response included HSTS, X-Frame-Options DENY, nosniff and Cache-Control no-store. Hosted edge logs and authenticated cookie issuance were not inspected.

## Known gaps ranked by risk

1. High — Confirm the deployed revision and repeat authenticated scheduling and agenda checks before relying on the local fixes. Managed database restoration and failover have not been exercised. Verify backups and rehearse a restore before relying on recovery.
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
