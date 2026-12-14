# Instructions for the agent

Read this file at the start of every session. Keep it short and correct; update it when the project changes.

## Project

Study Groups is a web application for students to discover, create and join study groups and organize study sessions.

See `SPEC.md` for goals, non-goals and acceptance criteria.

## Commands

- Install: `pip install -r requirements.txt`
- Run: `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
- Test: `python -m pytest`
- Service coverage: `python -m pytest --cov=app/services --cov-branch --cov-report=term-missing --cov-fail-under=100`
- Overall coverage: `python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80`
- Both gates: `make coverage`
- Docker: `docker build -t study-groups .`
- Readiness: `node checks/ex4.mjs` (uses course.json liveUrl)
- MCP server: `npm run --silent mcp`

Keep these commands synchronized with the implementation.

## Conventions

- Use Python 3.12, FastAPI, SQLAlchemy and Pydantic.
- Use Jinja2 templates, HTML, CSS and minimal JavaScript.
- Use SQLite locally and PostgreSQL in production.
- Use snake_case for Python functions, variables and modules.
- Use type hints where appropriate.
- Keep HTTP handlers thin.
- Enforce business rules and authorization in services.
- Return appropriate HTTP status codes.
- Avoid unnecessary dependencies and abstractions.
- Implement only the requested slice.

## Layers

Requests arrive two ways and both end in the same place:

- HTTP route handler → service → data access → database
- MCP tool → the same service → data access → database

Layer locations:

- HTTP: `app/routes/`
- Services: `app/services/`
- Data access: `app/repositories/`
- Database models: `app/models/`
- MCP: `mcp-server/`

A route handler reads the request and turns a result into a status code. A service holds the rules and knows nothing about HTTP or MCP. Only the data layer performs database queries.

An MCP tool must never bypass the service layer.

## Authentication and deployment

- Google code exchange and ID token validation live in `app/integrations/google.py`. Linking rules live in `app/services/google.py`. Never link by email alone.
- Tests use a mock HTTP transport and temporary signing keys. No real credentials are needed.
- Startup runs additive migrations under `app/repositories/migrations/`. See `READINESS.md` for Render, Neon and provider configuration. Keep course.json liveUrl and PUBLIC_BASE_URL aligned with `https://study-groups-7iu5.onrender.com`.

## The model feature

- The provider implementation lives in `app/integrations/model_client.py`.
- The provider is Google Gemini.
- The API key comes from the `GEMINI_API_KEY` environment variable and is never committed or logged.
- Every call has a timeout and a deterministic fallback.
- Generated agendas must be validated before being saved or shown.
- Tests never call the provider: they pass in a fake client.

## The MCP server

- Lives in `mcp-server/`, grew out of Exercise 1.
- Preserve the existing Python protocol implementation.
- Every application tool calls a service function; none touches the data layer or database directly.
- The `MCP_TOKEN` identifies an authenticated user.
- MCP tools enforce exactly the same authorization rules as HTTP routes.
- Adding a tool means adding a row to the table in `SPEC.md` too.
- The three project tools use the same expiring sessions as HTTP. Start the web app once before calling them.

## Tests and coverage

- Every acceptance criterion in `SPEC.md` has an id like `AC-3`, and a test whose title contains that id.
- For pytest, use function names containing the corresponding AC identifier and readable test identifiers containing the exact AC id.
- The coverage gate runs in CI: 100% of the service layer, 80% overall.
- A test is evidence. Changing a test so the code passes destroys the evidence.
- Tests must use an isolated database and must not require external services.

## Always ask before

- deleting files or folders
- editing a migration that has already run
- installing or removing dependencies
- pushing, tagging or changing CI
- anything that touches secrets or `.env`
- changing an authentication or authorization rule
- adding, renaming or removing an MCP tool
- changing a coverage threshold
- sending user data to a third-party model

## Never

- commit secrets, passwords, API keys or an OAuth client secret
- weaken or delete a test to make it pass
- lower a coverage threshold or switch off a CI job to make the build green
- add an MCP tool that reaches past the service layer
- log a prompt that contains somebody's personal data
