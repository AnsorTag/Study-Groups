# Exercise 1 · MCP server

Your hand-written MCP server lives in this folder. Write it in any language you like. The full task is on the exercise page; this file is the short version plus your notes.

## What is already here

| File | What it is |
|---|---|
| `lectures.json` | The course lectures. Your first tool reads this file. |
| `messages.jsonl` | The messages a client sends, in order, with what your server must answer. |
| `check.mjs` | The self-check. It starts your server, sends those messages and tells you what is wrong. |

## The two tools

1. **`find_lecture`**: everyone writes this one. Input: `number` (1 to 10). It returns the title and topics of that lecture from `lectures.json`. A number outside the range is not a crash and not a protocol error: it is a result with `isError: true` and a readable message.
2. **One of your own**: anything useful that reads local data. Give it a description a model can choose by. Every tool needs one: the self-check applies the same rule to all of them, because a description is the only thing a model reads when it decides what to call.

## Where this goes next

Do not throw this folder away after Exercise 1. From Exercise 3 it becomes **your project's own MCP server**: the same protocol loop, with the tools rewired from `lectures.json` to your real data. Its tools call exactly the same service functions your HTTP routes call, so a tool obeys the same rules an API request does, and it carries a user (the `MCP_TOKEN` in `.env.example`) so it may do what that person may do and no more.

That is the whole design, and it is one sentence: **one set of rules, two front doors.** An MCP tool that writes its own database query is a second way into your data with none of your rules on it, and Exercise 5 is very good at finding those.

Add an `mcp` script to `package.json` (`"mcp": "node mcp-server/server.js"`) so your agent, CI and the lecturer can all start the server the same way.

## Run the self-check

```bash
node mcp-server/check.mjs -- <your start command>
# for example
node mcp-server/check.mjs -- node mcp-server/server.js
node mcp-server/check.mjs -- python3 mcp-server/server.py
# once you have added the mcp script
node mcp-server/check.mjs -- npm run --silent mcp
```

It prints one line per check. Fix the failures yourself: the agent may explain a message or review your handler, but it must not write the protocol code for you.

## How to start it
Run from the repository root:

```bash
python3 mcp-server/server.py
```

## Session transcript
@AnsorTag ➜ /workspaces/Study-Groups (main) $ node mcp-server/check.mjs -- python3 mcp-server/server.py
ok   initialize answered
ok   notification gets no reply
ok   tools/list returns your tools
ok   find_lecture has an input schema
ok   find_lecture has a real description
ok   a second tool of your own
ok   every tool has a real description
ok   find_lecture returns lecture 5
ok   a lecture that does not exist is a tool error
ok   unknown tool is a protocol error (-32602)
ok   unknown method is a protocol error (-32601)
ok   nothing but protocol on stdout

12/12 checks passed
@AnsorTag ➜ /workspaces/Study-Groups (main) $ python3 mcp-server/server.py
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"me","version":"1.0.0"}}}
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"me","version":"1.0.0"}}}

{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}, "serverInfo": {"name": "lectures", "version": "0.1.0"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","method":"notifications/initialized"}

{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}

{"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "find_lecture", "description": "Retrieve lecture information by lecture number", "inputSchema": {"type": "object", "properties": {"number": {"type": "integer", "description": "Lecture number from 1 to 10"}}, "required": ["number"]}}, {"name": "search_lectures", "description": "Retrieve lecture information by lecture topic or/and title", "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "description": "Lecture titles and topics from first till the last."}}, "required": ["query"]}}]}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"find_lecture","arguments":{"number":5}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"find_lecture","arguments":{"number":5}}}

{"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "Lecture 5: What the agent built, part 1. Topics: HTTP, REST vs GraphQL, data modeling, ORM, layers"}], "isError": false}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"find_lecture","arguments":{"number":99}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"find_lecture","arguments":{"number":99}}}

{"jsonrpc": "2.0", "id": 4, "result": {"content": [{"type": "text", "text": "Lecture 99 not found"}], "isError": true}}
^CTraceback (most recent call last):
  File "/workspaces/Study-Groups/mcp-server/server.py", line 171, in <module>
    for i in sys.stdin:
             ^^^^^^^^^
KeyboardInterrupt

│                                                                            │
│  Session Stats                                                             │
│                                                                            │
│  Interaction Summary                                                       │
│  Session ID:                 867981ea-e305-47b0-a963-c1847b4f1182          │
│  Auth Method:                gemini-api-key                                │
│  Tool Calls:                 2 ( ✓ 2 x 0 )                                 │
│  Success Rate:               100.0%                                        │
│  User Agreement:             100.0% (2 reviewed)                           │
│                                                                            │
│  Performance                                                               │
│  Wall Time:                  50m 35s                                       │
│  Agent Active:               2m 2s                                         │
│    » API Time:               1m 47s (88.2%)                                │
│    » Tool Time:              14.3s (11.8%)                                 │
│                                                                            │
│                                                                            │
│  Model Usage                                                               │
│  Use /model to view model quota information                                │
│                                                                            │
│  Model                        ReqsInput Tokens  Cache Reads       Output   │
│                                                                   Tokens   │
│  ────────────────────────────────────────────────────────────────────────  │
│  gemini-3.5-flash-lite           2       2,230            0           41   │
│    ↳ utility_router              1       1,777            0           30   │
│    ↳ utility_summarizer          1         453            0           11   │
│  gemini-3.8-flash                3      37,938       21,267           76   │
│    ↳ main                        3      37,938       21,267           76


 Session Stats                                                             │
│                                                                            │
│  Interaction Summary                                                       │
│  Session ID:                 2e0196f0-6f8d-4bb3-8460-5851c2cfd15f          │
│  Auth Method:                gemini-api-key                                │
│  Tool Calls:                 28 ( ✓ 27 x 1 )                               │
│  Success Rate:               96.4%                                         │
│  User Agreement:             100.0% (28 reviewed)                          │
│  Code Changes:               +8 -0                                         │
│                                                                            │
│  Performance                                                               │
│  Wall Time:                  58m 46s                                       │
│  Agent Active:               7m 42s                                        │
│    » API Time:               5m 29s (71.1%)                                │
│    » Tool Time:              2m 14s (28.9%)                                │
│                                                                            │
│                                                                            │
│  Model Usage                                                               │
│  Use /model to view model quota information                                │
│                                                                            │
│  Model                        ReqsInput Tokens  Cache Reads       Output   │
│                                                                   Tokens   │
│  ────────────────────────────────────────────────────────────────────────  │
│  gemini-3.5-flash-lite           2       2,538            0           59   │
│    ↳ utility_router              1       2,230            0           51   │
│    ↳ utility_summarizer          1         308            0            8   │
│  gemini-3.8-flash               21     461,628      357,261        1,092   │
│    ↳ main                       21     461,628      357,261        1,092

## The description experiment
<!-- Three sentences: what you changed in the description, whether the model chose the tool differently, and why you think so. -->

## Exercise 3 study group tools

Start the web application once to initialize the database. Use the same working directory, Python environment and DATABASE_URL for both processes. For a local test, sign in with a dedicated test account and supply the resulting session cookie value to the MCP process through its private environment. The following Bash command reads it without echoing or placing it in shell history.

```bash
source .venv/bin/activate
read -rs -p 'Test account session token: ' MCP_TOKEN
MCP_TOKEN="$MCP_TOKEN" npm run --silent mcp
unset MCP_TOKEN
```

Treat this as a bearer credential. Keep it out of tool arguments, chat, logs and committed configuration. The session expires after 24 hours. Signing out of that session revokes access.

- `list_groups` takes an empty object and returns group IDs, names, courses and descriptions.
- `join_group` takes a positive integer `group_id` and rejects duplicate membership.
- `list_sessions` takes the same argument. Only group members and owners can read sessions.

Tool failures set `isError`. The original lecture tools remain available without authentication.
