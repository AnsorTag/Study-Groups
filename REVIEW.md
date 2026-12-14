# Exercise 5 · Study Groups self-review

Baseline 0697822. Local review only. The assigned partner project, independent findings and incoming review have not been supplied. These results cannot substitute for that exchange.

## Findings and evidence

Run the named pytest cases on the test and fix revisions in an isolated checkout. No production data is needed.

| ID | Severity | Verdict | Evidence and reproduction | Resolution |
|---|---|---|---|---|
| R1 | Medium | Confirmed | app/repositories/database.py, database_engine. In tests/test_review.py run test_ac_7_membership_references_user. SQLite committed a membership referencing an absent user at 700fff5. This required direct database access. | 5a65074 enables foreign keys per SQLite connection. Existing rows are not repaired. |
| R2 | Medium | Confirmed | app/integrations/model_client.py, GeminiClient.generate. Run test_ac_13_ac_14_finish_reason at e18bcae. Two mock candidates with valid JSON but explicit MAX_TOKENS or SAFETY were shown as successful. STOP passed. | c081488 rejects explicit non-STOP outcomes and use the deterministic fallback. Missing status remains compatible with existing mock responses. |
| R3 | Low | Confirmed | app/services/groups.py, lookup. Run tests/test_groups.py::test_ac_4_group_id_range with the authenticated fixture. A value beyond SQLite integer capacity raised OverflowError. MCP already limited IDs. | c90365e reproduced the error. 9d2fe58 checks the positive PostgreSQL integer range before lookup and returns the normal missing-group response. No authorization change. |
| R4 | Low for this review | Confirmed | Local tooling. Check pip 25.0.1 against the [PyPI release metadata](https://pypi.org/pypi/pip/25.0.1/json). It lists advisories including [GHSA-qwm4-qh6w-59xr](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) for package URL handling. | Fixed locally and in the Dockerfile with pip 26.3.1. See the R4 follow-up below. |

## Precision and scope

Integrity and input validation pass confirmed 2 of 2 recorded candidates by regression. Model pass confirmed 1 of 1. Dependency pass confirmed 1 of 1 advisory matches across 40 installed distributions. These counts describe the local review only. No independent partner passes are available to compare. What no agent found requires human review against those passes.

## Replies

No partner findings received. The local dispositions above record the changes made here. Add a response with commit or counter-evidence for each incoming finding when received.

## Boundary review

- Authentication and session security — app/services/students.py uses Argon2, random session tokens and a 24-hour database expiry. Logout removes the digest. Production sets Secure, HttpOnly and SameSite=Lax. Expired records lack scheduled cleanup. High operational risk already recorded in READINESS.md — inspect sign_in and the login route for the absence of throttling. Verify rate controls at the hosting boundary before wider use. No load tests conducted.
- Google — app/services/google.py and app/repositories/google.py consume expiring state once. app/integrations/google.py verifies RS256, issuer, audience, nonce and PKCE flow. Linking requires a current password, same live session and matching verified email. AC-15 exercises mocked identities. No live token exchange or concurrent linking test here.
- Authorization — AC-10 and AC-12 check denied changes, hidden schedules and no model call. AC-18 compares HTTP and MCP before and after joining and after logout. Membership lookup uses both IDs. No confirmed privilege escalation. MCP_TOKEN doubles as a web session, a medium exposure risk if shared. Restrict its use and consider separately revocable credentials. The 12 lecture checks alone do not prove application access control.
- SQL and rendering — app/repositories/groups.py uses ORM expressions with bound values. The startup advisory lock is constant SQL. Jinja HTML escaping and forms.js textContent keep agenda text out of executable markup. No injection confirmed. Production POSTs require the configured Origin and reject cross-site fetch metadata in app/main.py. Development lacks the strict origin check. Keep development isolated.
- UI and accessibility — app/templates/forms.html wraps inputs in labels. draft.html distinguishes fallback alerts from successful status. Static inspection cannot establish focus behavior or screen-reader announcements. Recheck with assistive technology before claiming compliance.
- Model — course and topic are untrusted prompt data. JSON encoding cannot guarantee instructions are followed. No tool invocation or automatic save occurs. Review draft content manually. Validation checks positive integer minutes, total and activity bounds. HTTPX applies eight seconds per phase, not an end-to-end deadline. Group fields including the course lack application length limits in app/schemas/__init__.py. Consider bounding them before larger workloads.
- Production and dependencies — database_engine requires TLS in production but permits sslmode=require. Verify the deployed hostname validation settings privately. Docker uses a non-root runtime and disables access logs. No secret values inspected. The initial audit covered the virtual environment only. Floating requirements and the base image can change on rebuild. Record resolved versions and scan the deployed image separately.
- Architecture — app/routes/web.py calls database.healthy directly for the infrastructure probe. No user operation passes through that exception. Database queries stay in repositories. No change to business policies.
- Test limitations — tools tests check denial via isError, which alone cannot identify the cause. The success after joining supplies a control. Neither SQLite nor coverage establishes transaction behavior on Neon. The final checker uses package.json coverage scripts because its Python fallback targets src. Both commands measure app at the same thresholds as Makefile.

Reference material includes [SQLAlchemy SQLite constraints](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#foreign-key-support) and [Gemini candidate finish reasons](https://ai.google.dev/api/generate-content#FinishReason).

## Verification boundaries

Exercise 3 selects npm test because package.json exists. That command covers MCP conformance only. Run python -m pytest separately for application tests. Exercise 5 uses keyword checks and inspects commit labels and paths. It cannot verify an independent partner review or prove a test failed before its fix. The local red runs showed one missing IntegrityError, two unexpected successful drafts and one OverflowError. These were local runs, without remote CI.

The official repository instructions used here are README.md, DEFENSE.md, checks/ex5.mjs and checks/project.mjs. The external course assignment and question bank remain unverified. For submission, obtain the partner revision and review evidence, record actual per-pass verdicts and independent misses, and respond to incoming issues with commits or evidence. Preserve this local audit separately from the peer assessment.

## Local results · 14 December 2026

80 Python tests passed with one Starlette TestClient deprecation warning. Service coverage reached 100% across 174 statements and 52 branches. Overall coverage reached 98.56%. MCP passed 12/12. Exercises 2 through 5 passed 32/32, 18/18, 34/34 and 16/16 respectively. The combined project check passed 7/7. The public probes checked health and HTML only. No deployment, authenticated production test or live model request was performed for this review.

## R4 follow-up · 14 December 2026

The virtual environment, cached python:3.12-slim base and prior production build study-ex4:local all contained pip 25.0.1. PyPI returned 12 non-withdrawn advisory records for that version, including overlapping identifiers. With approval, upgraded the virtual environment and pinned [pip 26.3.1](https://pypi.org/project/pip/26.3.1/) before installing runtime requirements in Docker.

For each environment, checked every name and version from pip list against its PyPI release JSON, excluding withdrawn records. Both pip check runs passed. No active advisory records matched the 40 local or 33 rebuilt image packages. This check covers installed Python distributions, excluding OS packages and embedded copies.

The Docker build study-r4:local passed. A network-isolated TestClient smoke test in development mode with temporary SQLite returned HTTP 200 and ok at /health. Both coverage runs passed all 80 tests with 100% service branch coverage and 98.56% overall coverage. MCP passed 12/12. The existing Starlette TestClient deprecation warning remains.

The running Render image was not inspected or replaced. Rebuild and deploy this Dockerfile, then verify python -m pip --version in the deployed container.
