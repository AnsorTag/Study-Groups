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

## 2026-12-13 · Exercise 2 takeover
- Goal — Complete local sign-in and the protected study group list for AC-1 through AC-5.
- Delegated — Codex implemented the FastAPI routes, services, repositories, templates and tests.
- Checkpoints — Exercise 2 initially passed 29 of 32 checks. The existing MCP server passed all 12.
- Went wrong — The checker treated slice prose as criteria. The initial pytest run stalled in TestClient startup.
- Changed by hand — No manual edits reported during the takeover.
- Results — Outside the socket-restricted sandbox, 13 tests passed with 100% service coverage and 98.44% overall coverage. Exercise 2 passed 32 of 32 checks.
