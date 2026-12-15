# Agent log

One entry per agent session, newest at the bottom. Be honest: what went wrong is the useful part.

<!-- Copy this block for each session:

## YYYY-MM-DD · <short title>
- Goal:
- Delegated:
- Checkpoints:
- Went wrong:
- Changed by hand:

-->

## Exercises 1 and 2 · Development background

This retrospective records the student's account of the early work. In Exercise 1, the student wrote the Python MCP protocol implementation by hand with AI tutoring assistance. The later Study Groups tools extended that protocol.

The student initially followed the course recommendation to use Gemini CLI. During Exercise 2, Gemini CLI created the MCP start script in `package.json` and then exhausted its daily quota before the application was complete. OpenAI Codex CLI was available through the student's existing ChatGPT subscription. Switching agents allowed work to continue without waiting for the quota to reset.

Codex CLI became the primary agent for implementation, debugging, testing, deployment preparation and security evaluation. The entries below record the work and verification at each stage.

## 2026-12-13 · Exercise 2 takeover
- Goal — Complete local sign-in and the protected study group list for AC-1 through AC-5.
- Delegated — Codex implemented the FastAPI routes, services, repositories, templates and tests.
- Checkpoints — Exercise 2 initially passed 29 of 32 checks. The existing MCP server passed all 12.
- Went wrong — The checker treated slice prose as criteria. The initial pytest run stalled in TestClient startup.
- Changed by hand — No manual edits reported during the takeover.
- Results — Outside the socket-restricted sandbox, 13 tests passed with 100% service coverage and 98.44% overall coverage. Exercise 2 passed 32 of 32 checks.

## 2026-12-14 · CI and Exercise 3
- Goal — Correct the Python CI commands and coverage gates before continuing feature work.
- Plan — Verify the existing suite, implement storage and agenda validation, then connect the approved permissions and interfaces.
- Correction — The npm test script repeats the MCP checker. CI now runs that checker in its dedicated job and measures the Python application separately.
- Checkpoints — The original 13 tests passed with all eight service branches covered and 98.44% overall line coverage.
- Went wrong — Sandboxed Node subprocesses could not read Git history. Rechecking outside the sandbox confirmed the commit history.

## 2026-12-14 · Exercise 3 web and MCP integration
- Goal — Finish AC-6 through AC-14 and AC-16 through AC-18. Reserve Google OAuth and linking for Exercise 4.
- Plan — Share session validation and permissions across the two interfaces, add owner and member pages, validate drafts, then verify both interfaces against temporary databases.
- Delegated — Codex implemented service checks, forms, MCP tools, documentation and tests with fake Gemini responses.
- Correction — The checker missed a package-level service import. The MCP dispatcher now imports the service function directly. The original protocol handler and lecture tools remain in place.
- Scope — The AC-15 local test checks that client-supplied identity claims cannot bypass local authentication. OAuth sign-in and linking remain outstanding.
- Verification — 38 Python tests passed. Services covered 107 statements and 22 branches with no misses. Overall coverage was 99.29%. MCP conformance passed 12/12, Exercise 2 passed 32/32 and Exercise 3 passed 18/18. SQLite and fake Gemini responses were used.

## 2026-12-14 · Exercise 4
- Goal — Implement AC-15, prepare Neon and Render, test Docker and collect readiness evidence. No Exercise 5 work.
- Delegated — Codex implemented browser-bound Google authorization with PKCE, signed ID-token validation, explicit password-confirmed linking, v002, production settings, health checks and UI feedback.
- Checkpoints — 64 Python tests passed with 100% service coverage including 50 branches and 98.60% overall. The non-root image started with disposable SQLite and with local TLS PostgreSQL 16. Restart retained the account and seed groups. Playwright captured eight screenshots using fake model responses.
- Went wrong — Committing the single-use state deletion expired the returned ORM object. Detaching it before commit fixed callback processing. Docker reassigned its temporary host port on restart, so the smoke check rediscovered the port.
- Pending — Public URL, hosted CI, managed Neon, live Google and Gemini verification. No credentials were changed or cloud resources created.
- Final checks — MCP 12/12, Exercise 2 32/32, Exercise 3 18/18 and Exercise 4 28/29. Only liveUrl was missing. Live HTTP probes have not run.

## 2026-12-14 · Scheduling and agenda regression
- Investigated the supplied Render URL read-only. Its public form uses /signin and /app.js, unlike this checkout's /login and /static/forms.js. Production identity and private configuration remain unconfirmed.
- Reproduced a blocked draft submission in local Chromium with no model request when the date and location were empty. Added visible owner shortcuts and separated draft validation from saving.
- Retested in local Chromium with synthetic accounts and mocked model success, timeout and quota failure. Confirmed draft editing, scheduling, and hidden member controls at mobile width. No live model calls or production writes.
- Checks passed for 71 Python tests, 100% service coverage including branches, 98.50% overall, MCP 12/12, Exercise 2 32/32 and Exercise 3 18/18. Exercise 4 reached 28/29 pending confirmation of the correct deployment URL.

## 2026-12-14 · Corrected Render origin and readiness verification
- Updated the production origin in the manifest and documentation to https://study-groups-7iu5.onrender.com. The owner reported that PUBLIC_BASE_URL had pointed to a different application.
- Verified health and sign-in HTML over HTTPS. Anonymous group requests returned 401. Public CSS and JavaScript matched 7b64bbc rather than the scheduling update in 2164dfa. The backend revision was not determined.
- Local tests passed 71/71, service coverage 100% including all 50 branches, overall coverage 98.50%, MCP 12/12 and Exercises 2, 3 and 4 respectively 32/32, 18/18 and 34/34. No checker or deployment changes.

## 2026-12-14 · UI and browser verification
- Goal — Improve navigation, discovery, session planning and account linking without changing permissions.
- Implementation — Added read-only membership, upcoming-session and account views. Kept existing authorization and write operations. Updated Jinja, CSS, JS and the UI evidence.
- Browser findings — The draft page inherited its own URL on the save button. Checking the explicit generation action fixed the mistaken replacement prompt. Chromium verified registration, sign-in, joining, editing, AI timeout and retry, saving edits, upcoming links and sign-out using temporary data and a fake model.
- Local tests — 75 passed, 100% service coverage across 172 statements and 50 branches, 98.54% overall. The revised UI has not been deployed.

## 2026-12-14 · Exercise 5 local review

- Reviewed HTTP and MCP boundaries, identity linking, database integrity, model handling and installed packages. No partner feedback was available. See REVIEW.md for evidence and outstanding work.
- Recorded failing tests before fixes for SQLite foreign keys, Gemini completion status and group ID overflow. No changes to authentication, UI, CI, migrations or checkers.
- Added npm wrappers for the existing Python coverage gates so checks/project.mjs measures app instead of its default src. Local results were 80 passed, 100% services including branches and 98.56% overall.

## 2026-12-14 · R4 installer update

- Upgraded approved pip version from 25.0.1 to 26.3.1 locally and in the Docker build. Rechecked both environments against PyPI, ran both coverage gates and MCP, and verified a local image health response. Results and scope are in REVIEW.md.

## 2026-12-14 · Final compliance corrections

- Moved initial table creation to v000 without changing v001 or v002. Added a SQLite baseline regression and compared all rows across repeat startup in temporary PostgreSQL 16.
- Explained the Gemini choice and request contents in SPEC.md. Verified 23 browser checkpoints at three widths and corrected the native date/time focus outline. See docs/UI.md for scope.
- Local runs passed 81 Python tests, 100% service coverage including branches, 98.57% overall coverage and 12 MCP checks. No production deployment or change to peer review, historical CI evidence or personal defence notes.

## 2026-12-14 · Development history clarification

- Recorded the student's account of Exercise 1 authorship and the Exercise 2 agent switch. Preserved prior results and marked missing usage measurements as unavailable.
