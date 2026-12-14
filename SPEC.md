# Study Groups

## Project option

Study groups.

## Goals

- Allow students to create accounts and sign in.
- Allow students to discover, create and join study groups.
- Allow group owners to manage groups and schedule study sessions.
- Allow members to view upcoming study sessions.
- Provide AI-assisted study agenda generation.
- Expose selected application functionality through an authenticated MCP server.

## Non-goals

- Real-time messaging.
- Email and push notifications.
- File sharing.
- Video conferencing.
- Mobile applications.
- University information system integration.
- Advanced administration panels.
- Payments.

## Constraints

- Python 3.12 and FastAPI for the backend.
- SQLAlchemy for database access.
- SQLite during local development and PostgreSQL in production.
- REST API with appropriate HTTP status codes.
- Jinja2, HTML, CSS and JavaScript for the frontend.
- Business logic must be shared between HTTP routes and MCP tools.
- Passwords must be securely hashed.
- Secrets must be supplied through environment variables.
- Application must be deployable using Docker and Render.
- Tests must not depend on external AI services.

## The model feature

- Model: Google Gemini, text-to-text generation, accessed through a configurable model client.
- Choice: A short text draft lets the owner turn a topic into timed activities and edit them before saving. Gemini supports JSON responses, so the app can validate each activity and check the total against the session length. Hosting inference at Google avoids running a model on the small Render instance. The trade-offs are external processing, latency, quotas and possible usage charges.
- Data sent to Google: When an owner requests a draft with a configured client, the server sends a fixed instruction about activities and minutes, the group’s course name, the submitted topic and the duration in minutes. The request asks for JSON, selects the configured model in the URL and authenticates with the server API key in a header. Course and topic are free text, so any personal details typed there are also sent.
- The app does not include separate fields for the group name, description, member identities, email, login credentials, cookies, meeting time, location or existing agenda. Saving a session does not call Gemini. Without an API key the app uses the local fallback without sending a request.
- Output: A structured, editable study agenda with suggested activities and time allocations.
- When it fails: On timeout, rate limiting, malformed output or invalid time allocations, generate a deterministic default agenda. Users can also enter or edit agendas manually.

## Auth

- Local: Registration and sign-in using email and password. Passwords are securely hashed.
- Provider: Google OAuth authorization code flow with PKCE and OpenID Connect. POST /auth/google starts sign-in. POST /auth/google/link requires an active local session and password confirmation. GET /auth/google/callback consumes a browser-bound challenge valid for ten minutes.
- Linking: A verified Google account may be associated with an existing local account using the same verified email address through a secure account-linking flow. Duplicate accounts must not be created.

## MCP tools

| Tool | What it does | Who may call it |
| --- | --- | --- |
| list_groups | Lists study groups available for the authenticated student to discover. | Authenticated users |
| join_group | Adds the authenticated student to an available study group. | Authenticated non-members |
| list_sessions | Retrieves scheduled study sessions for a group the student belongs to. | Group members and owners |

## UI

The frontend uses Jinja2 templates, HTML, CSS and minimal JavaScript.

Screens:

- Registration and sign-in.
- My Groups lists owned and joined groups with their upcoming sessions in UTC. Discover Groups lists groups available to join.
- Account shows Google connection status and offers password-confirmed linking when available.
- Group details and membership management.
- Group creation and editing.
- Study session creation and listing.

The interface must provide visible feedback for successful operations, validation failures and unauthorized actions.

## Architecture

HTTP routes and MCP tools call shared service functions. Services enforce business rules and authorization. Repositories handle database access.

Implemented structure

- `app/routes/` — HTTP route handlers.
- `app/services/` — business logic and authorization.
- `app/repositories/` — database access.
- `app/models/` — SQLAlchemy models.
- `app/schemas/` — request and response schemas.
- `app/templates/` — frontend templates.
- `app/static/` — styles and JavaScript.
- `app/integrations/` — external model integration.
- `mcp-server/` — MCP entry point.
- `tests/` — automated tests.

Core entities:

- User, LoginSession, GoogleIdentity and OAuthFlow
- Course
- StudyGroup
- Membership
- StudySession

Users and study groups have a many-to-many relationship through Membership.

For a join, `POST /groups/{group_id}/join` calls `web.join_group`. The MCP server dispatches the same operation through `app.services.tools.call`. Both reach `app.services.groups.join_group`, which resolves the login through `students.require_user`, checks that the group exists and calls `app.repositories.groups.join`. The membership primary key protects against concurrent duplicate joins. A duplicate becomes HTTP 409 or an MCP tool error.

HTTP uses a request-scoped database session. MCP opens a session for each tool invocation and converts the service result to JSON before closing it. The web interface uses HTML form posts and redirects for writes. Only the web startup initializes the shared database. The numbered migrations run in order with SQLAlchemy existence checks. v000 creates the original user, login session, course and group tables, v001 adds memberships and study sessions, and v002 adds Google identities and OAuth flows. They do not support column alterations or downgrades.

## Acceptance criteria

- [AC-1] A visitor who registers with a valid email and password can sign in. One user record is created and the plaintext password is not stored.

- [AC-2] A visitor who attempts to register with an existing email receives an error. No duplicate user record is created.

- [AC-3] A user who submits an incorrect password cannot sign in and receives an authentication error.

- [AC-4] An authenticated student can view existing study groups, including their name, course and description.

- [AC-5] An unauthenticated visitor cannot access protected group functionality.

- [AC-6] An authenticated student can create a study group with a valid name, course and description. A group record and an owner membership are created.

- [AC-7] An authenticated student can join an existing group. A membership record is created.

- [AC-8] A student cannot join the same group twice. No duplicate membership record is created.

- [AC-9] A group owner can update the group's details. The changes are stored in the database.

- [AC-10] A student who does not own a group cannot modify its details. The request is refused and the stored data remains unchanged.

- [AC-11] A group owner can schedule a study session with a valid topic, date, duration and location. A session record is created.

- [AC-12] A group member can view the group's scheduled sessions. A non-member cannot access those sessions.

- [AC-13] A group owner can generate an editable study agenda through the model feature.

- [AC-14] When the model fails or returns invalid data, the application provides a deterministic fallback agenda.

- [AC-15] A user can sign in through Google OAuth. Securely linked local and Google identities refer to the same user record.

- [AC-16] An authenticated MCP client can list groups, join groups and retrieve sessions through the same service functions used by HTTP routes.

- [AC-17] An MCP client without valid authentication cannot access protected application data.

- [AC-18] Authorization and membership restrictions apply equally to HTTP requests and MCP tool calls.

## Slice 1: sign-in and group list

Implement AC-1 through AC-5.

The first slice includes local registration, local sign-in, session authentication, database initialization and a protected group listing screen.

Use seeded study groups to demonstrate the listing before group creation is implemented.

Do not implement Google OAuth, group management, study sessions, the model feature or project-specific MCP tools during this slice.

## Traceability

| Criterion | Test |
| --- | --- |
| AC-1 | `test_ac_1_baseline`, `test_ac_1_register`, `test_ac_1_invalid` |
| AC-2 | `test_ac_2_duplicate` |
| AC-3 | `test_ac_3_rejected` |
| AC-4 | `test_ac_4_listing` |
| AC-5 | `test_ac_5_protected`, `test_ac_5_session_ends` |
| AC-6, AC-9 | `test_ac_6_ac_9_owner`, `test_ac_6_upgrade` |
| AC-4, AC-7, AC-13, AC-14 | `test_ac_4_group_id_range`, `test_ac_7_membership_references_user`, `test_ac_13_ac_14_finish_reason` (Exercise 5 regressions) |
| AC-7, AC-8, AC-10, AC-11, AC-12 | `test_ac_7_ac_8_ac_10_ac_11_ac_12_membership` |
| AC-11, AC-12 | `test_ac_11_ac_12_schedule_controls` |
| AC-13, AC-14 | `test_ac_13_ac_14_partial_draft`, `test_ac_13_ac_14_configuration`, `test_ac_13_ac_14_draft`, `test_ac_13_ac_14_transport`, `test_ac_14_fallback` |
| AC-15 | `test_ac_15_google`, `test_ac_15_link`, `test_ac_15_reject`, `test_ac_15_wrong_account`, `test_ac_15_local_identity` (mocked Google responses). |
| AC-16, AC-18 | `test_ac_16_ac_18_tools`, `test_ac_16_stdio` |
| AC-17 | `test_ac_17_token` |

## Spec vs result

Slice 1 uses HTML forms. Registration redirects to sign-in. A protected request without a valid session returns the sign-in form with HTTP 401. Sessions expire after 24 hours and sign-out revokes them immediately. The listing starts with two seeded groups.

Exercise 3 adds group creation, joining, editing, sessions and draft agendas. Group creation commits the owner membership together with the group. Seed groups remain ownerless and joinable. Only owners can edit, schedule or request an agenda. Members including owners can see sessions in chronological order. Session times are UTC. Durations range from 1 to 1440 minutes.

Owners can open the schedule form from My Groups or group details. Generating a draft needs only the topic and minutes. Start time and location are required to save the session. Suggestions must contain named activities with positive integer minutes totaling the requested duration. Missing configuration, provider errors or invalid output produce a labelled single-activity fallback. Owners can edit or replace the draft as free text before scheduling.

MCP supports the three tools listed above with a valid login session in `MCP_TOKEN`.

Exercise 4 verifies the Google signature, issuer, audience, timestamps, nonce and verified email. A first Google login can create a user with a random, inaccessible local password hash. A known subject signs in to its existing user. A matching local email requires explicit linking from Account with the same session and address. The unique Google subject and user ID prevent replacing links. Google credentials and tokens are never stored in the database.

Docker serves the web application and /health on PORT. Production requires PostgreSQL over TLS and an HTTPS public origin. Local PostgreSQL, mocked OAuth and browser evidence are described in [READINESS.md](READINESS.md). The [Render deployment](https://study-groups-7iu5.onrender.com) uses the Google callback `https://study-groups-7iu5.onrender.com/auth/google/callback`. See the readiness report for the scope of live verification.
