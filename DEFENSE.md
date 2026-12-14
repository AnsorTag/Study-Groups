# Defence notes · Study Groups

Working notes for rehearsal. The student should personalize these before submission.

## What it does

Students find classmates by course and coordinate study sessions. Owners schedule meetings and can edit a suggested agenda before sharing it with members.

Demo with two accounts. Create a group, draft and save a meeting, switch accounts, show the group without meeting details, then join and show the schedule. Explain why joining never unlocks editing.

## The three files I will open

1. `app/services/groups.py` — compare require_owner with list_sessions. Ownership and membership are checked for the requested group.
2. `app/services/tools.py` — trace a stdio request into the same service as the web route. The adapter opens its own database session.
3. `app/integrations/model_client.py` — show where a provider response becomes a validated draft and how failure preserves the requested minutes.

## Decisions I can defend

- FastAPI and Jinja keep cookie handling, form validation and rendering in one deployable application. A separate client would add another API contract. Offline editing might justify it.
- Services enforce access even if a caller ignores the UI. Repeating checks in each adapter would require keeping two policies synchronized. A separate policy engine would need more complex roles to justify its cost.
- Argon2 protects local passwords. An opaque, expiring session backed by a digest allows immediate logout across web and MCP. A self-contained token would require extra revocation machinery. Google subject identifies the linked account. Even verified matching email alone cannot link an existing user.
- Gemini can vary practice activities from a short topic. A fixed template costs less and stays available during outages, so it remains the fallback. Measure usefulness and latency before changing providers. Valid minutes cannot prove factual accuracy.
- MCP allows discovery, joining and reading sessions. Editing and scheduling stay in owner forms where the student can review changes. More write tools would warrant independently scoped credentials.
- The membership key pairs user and group, preventing duplicate joins. An owner is a member with a flag. This permits efficient membership checks but the database alone cannot guarantee exactly one owner. Revisit that invariant before supporting transfers.

## How I know it works

AC-10 and AC-12 exercise refused writes and private schedules in tests/test_groups.py. AC-18 compares the tool path. AC-15 uses mocked exchanges in tests/test_google.py. The local suite passed 80 tests with 100% service coverage including 52 branches and 98.56% overall. The previous suite covered every service branch too, yet missed the failure cases in REVIEW.md. Earlier local browser checks covered editing and saving a draft. Live health probes cannot verify either provider.

## What is wrong with it

1. Login and generation lack rate limits. Resource use and provider cost need controls before wider use.
2. MCP shares a full web credential. A separately revocable credential would reduce the impact of disclosure.
3. SQLite tests cannot establish PostgreSQL concurrency behavior. Exercise migrations and simultaneous joins on a disposable PostgreSQL instance before deployment.
4. Provider timeouts apply per network phase. Test actual latency and accessibility with representative users.

## The thing in this repository I did not write and cannot explain

Personal answer pending student rehearsal. A useful self-check is to trace the one-use OAuth state through DELETE RETURNING, explain why the flow is detached before commit and predict the result of a repeated callback. Record the actual point of uncertainty after trying this without notes.
