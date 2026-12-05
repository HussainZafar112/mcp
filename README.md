# Northgate Robotics: MoRoOp MCP host

A local demo of operational PostgreSQL data exposed to AI assistants through MCP. React provides the workbench; FastAPI connects to a separate Python MCP server over Streamable HTTP.

## What this demonstrates

- An MCP server that discovers and serves typed tools for related operational records.
- A React host that lists tools, accepts questions and manual calls, shows answers, and logs MCP messages in both directions.
- Deliberate investigation creation and status updates with explicit approval and audit events.
- A deterministic evaluation that checks tool results without spending model tokens.

## Data

MoRoOp links jobs, operations, dispatcher events, robot telemetry, and kit inventory by keys. The local dataset has nine observed shift IDs, including gaps, with 1,382 jobs, 4,815 operations, 19,352 dispatch events, 140,386 raw telemetry records, 137,427 cleaned telemetry records, and 88 kit variants.

The volume makes search, paging, and linked lookups necessary. Record IDs can repeat across shifts, so joins use the shift ID too. The data has no official shift schedule, robot identities, kit-variant usage links, or inventory effective times; the tools do not infer those facts.

## Questions a user would ask

These are the questions an operations engineer would bring to an assistant, with the answers the data gives. Each one is an evaluation case in [`evaluations/cases.json`](evaluations/cases.json); `QA` marks questions taken from the dataset's own QA sheet.

**Shift overview**

| Question | Expected answer | Tools |
|---|---|---|
| Which shifts have records, and when does the first one start? | 9 shift IDs; first is `2026_07_27_evening`, first record at 2026-07-27 16:00:02.94 UTC | `list_shifts` |
| How many jobs / operations / dispatch events / cleaned telemetry rows in the 27 July evening shift? | 154 / 535 / 2,145 / 15,038 | `get_shift_summary` |
| Compare job counts for the 27 and 28 July evening shifts. | 154 vs 155 | `compare_shifts` |

**Failures and outcomes**

| Question | Expected answer | Tools |
|---|---|---|
| How many jobs failed / succeeded in the 27 July evening shift? | 1 failed, 153 succeeded | `search_jobs` |
| Did any operation fail in the 27 July evening shift? (QA Q2) | Yes, 1 | `search_operations` |
| How many operations failed in the 28 July evening shift? (QA Q37) | 0 | `search_operations` |
| Did job `071242f6-…` finish successfully? (QA Q1) | No | `search_jobs` |
| How many jobs finished after their due date? | 198 (jobs with both timestamps only) | `search_jobs` |
| **Linked:** for the failed K014 job on 27 July evening, what happened? | Job outcome FAILURE; 4 operations; the 2nd failed with TIMEOUT; full event history returned | `search_jobs` → `get_job_evidence` |

**Dispatcher events**

| Question | Expected answer | Tools |
|---|---|---|
| How many operation starts were denied in the 27 July evening shift? | 2 | `search_dispatch_events` |
| How many times did the dispatcher refuse a start by 23:00 UTC on 31 July? (QA Q46) | 39 | `search_dispatch_events` |
| When did the dispatcher first refuse to start an operation? (QA Q62) | 2026-07-27 06:29:04.12 UTC | `search_dispatch_events` |
| What event was recorded at 07:14:16.33 UTC on 31 July? (QA Q19) | `operation_started` | `search_dispatch_events` |
| How many kitting operations in the 27 July evening shift? | 151 | `search_operations` |

**Robot telemetry**

| Question | Expected answer | Tools |
|---|---|---|
| Was the robot blocked by an obstacle in the 29 July evening shift? (QA Q5) | Yes, 17 telemetry records | `search_robot_states` |
| When did it last report an obstacle that shift? (QA Q56) | 2026-07-30 00:05:20.29 UTC | `search_robot_states` |
| Did the top-left battery drop below 42% in the 29 July evening shift? (QA Q8) | Yes; minimum 37% (record 92334) | `search_robot_states` |
| When did the top-left battery first drop below 45% on 28 July evening? (QA Q59) | 2026-07-28 22:29:37.47 UTC | `search_robot_states` |
| Bottom-right battery at 11:12:14.53 UTC on 27 July? (QA Q38) | 76% | `search_robot_states` |

**Write action:** "Open an investigation into the failed K014 job" → `open_investigation` with evidence links to the job and failed operation. The server asks for approval first and refuses if approval is declined or if a linked record does not exist.

## Architecture

```text
React workbench and history
          │ HTTP
          ▼
FastAPI host (MCP client, optional model loop)
          │ Streamable HTTP / JSON-RPC
          ▼
Python MCP server (official MCP SDK)
          ▼
Domain services → fixed SQL repositories → PostgreSQL (schema moroop)

Host history and the protocol log → PostgreSQL (schema host)
```

The MCP SDK handles protocol setup, discovery, calls, and transport. Project code defines the tool schemas, validation, services, SQL, and safety rules. The host starts the MCP server on `127.0.0.1:8001` and serves the website/API on port `8000`. The React dev server runs on `5173`.

## Tools

| Tool | What it does |
|---|---|
| `list_shifts` | Lists shift IDs that actually have records and their observed UTC time windows. These are not scheduled shift boundaries. |
| `get_shift_summary` | Counts jobs, operations, events, and cleaned telemetry for one shift. |
| `compare_shifts` | Returns the same summary for two to five shifts in the requested order. |
| `search_jobs` | Filters and pages jobs by shift, ID, outcome, payload fields, dates, and lateness. |
| `search_operations` | Filters and pages operations by shift, job, state, outcome, goal, retry count, and timestamps. |
| `get_job_evidence` | Follows one job to its operations and their dispatcher events using linked keys. |
| `search_dispatch_events` | Filters and pages dispatcher events by shift, operation, type, and time. |
| `search_robot_states` | Searches raw or cleaned telemetry by state, position, battery, and time. |
| `search_kits` | Searches inventory by kit, color, size, and quantity. |
| `get_kit_job_references` | Finds jobs whose payload references a kit ID, alongside inventory rows for that ID. It does not prove that a kit was consumed or identify the used variant. |
| `open_investigation` | Creates an investigation with exact links to existing source rows. Requires approval. |
| `update_investigation` | Changes an investigation status with a reason and audit event. Requires approval. |
| `search_investigations` | Searches investigations and returns linked evidence and status history. |

Every search returns structured data with explicit fields and paging where applicable. Tools accept domain filters, never SQL.

## Safety

The AI assistant receives read-only tools. Investigation writes go through an approval request that shows the exact change. The website host supplies that approval from its confirmation UI; MCP clients that support elicitation can approve through their own UI. If approval is declined or unavailable, the server fails closed.

Evidence must point to a real row in the stated shift. Opening an investigation, saving its evidence links, and writing its opening event happen in one transaction. A status change and its audit event also commit together or roll back together. The actor is a configured label, not verified identity; this local demo is not ready for public multi-user access without authentication.

## Evaluation and proof

Three layers, each with its own source of truth:

| Layer | What it checks | Right answers come from | Latest result |
|---|---|---|---|
| Tool cases, `scripts/evaluate_host.py` | 37 direct tool calls through the host, MCP client, MCP server and PostgreSQL, with no AI: every read tool, plus 7 requests that must be refused (bad shift key, page size over the limit, unknown argument, unknown tool, unapproved write, and more) | 11 from the dataset's QA sheet; the rest written by hand and recomputed with plain SQL by `scripts/check_expected_values.py` (21/21 match) | **37/37** |
| Write workflow, `tests/test_write_workflow.py` | A real stdio MCP client opens and updates an investigation in PostgreSQL: decline, cancel, approve, duplicate, missing evidence, stale and mismatched updates, audit trail, and a client with no approval prompt (fails closed) | The database state after each step | **14/14 steps** |
| Claude Code, `scripts/evaluate_claude_code.py` | 44 questions asked in Claude Code, which starts the server itself over stdio; the web host is not involved. 30 answerable questions and 14 the dataset marks unanswerable | The dataset's `moroop.qa` table: gold answers, and for unanswerable questions the expected behaviour and the trap answer | **30/30 answerable, 12/14 unanswerable** after manual review |

The Claude Code run (model `claude-sonnet-5-5`, read tools only) made 167 tool calls and no write attempts. The two misses are an opinion question it answered with a verdict, and a what-if question it answered with its own estimate. Every answer and verdict is in [`evaluations/claude_code_results.md`](evaluations/claude_code_results.md).

The unit and protocol tests cover tool schemas and descriptions, query filters and paging, linked lookups, write transactions, approval round trips, refusal of bad requests through a real MCP client, assistant behavior, and history. The latest local run: **65 passed, 1 skipped** (the write workflow, which runs only with `MOROOP_DB_TESTS=1` because it writes to the database).

A real MCP client transcript is in [`docs/proof/mcp-client-transcript.md`](docs/proof/mcp-client-transcript.md).

Screenshots from a Claude Code session connected to the local MCP server are in [`docs/proof/`](docs/proof/README.md).

## Run locally (Windows)

Requirements: Python 3.11+, Node.js/npm, and PostgreSQL with the MoRoOp tables loaded.

1. Copy `.env.example` to `.env`. Set the PostgreSQL connection values. Add a model key only if you want the website assistant. `.env` is Git-ignored; never put credentials in a `VITE_` variable.
2. Install dependencies from the repository root:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pip install -e "backend[dev]"
npm --prefix frontend ci
```

For an existing MoRoOp database, apply migrations. They are idempotent; `005_host_records.sql` adds the `host` schema that stores history and the protocol log:

```powershell
.\venv\Scripts\python.exe scripts\apply_migrations.py
```

For a fresh database, download the MoRoOp dataset from Hugging Face (about 300k rows, into the Git-ignored `data\moroop\data`), load the schema, then load the data:

```powershell
.\venv\Scripts\python.exe scripts\download_data.py
psql -U postgres -d moroop_db -f database\schema.sql
.\venv\Scripts\python.exe scripts\load_data.py
.\venv\Scripts\python.exe scripts\apply_migrations.py
```

3. Start the FastAPI host from the repository root. It starts the MCP server and connects to it automatically:

```powershell
.\venv\Scripts\python.exe -m uvicorn --app-dir backend/src moroop_mcp.host.app:app --host 127.0.0.1 --port 8000
```

4. In another terminal, start React and open `http://127.0.0.1:5173`:

```powershell
npm --prefix frontend run dev
```

Health check: `http://127.0.0.1:8000/api/health`. MCP endpoint: `http://127.0.0.1:8001/mcp` while the host is running. Do not start a second MCP server on port 8001.

## Use the server from a desktop MCP client (stdio)

Desktop clients such as Claude Desktop or Cursor start a local MCP server themselves and talk to it over stdin/stdout. The same 13 tools run this way, with no web host needed:

```powershell
.\venv\Scripts\python.exe -m moroop_mcp.mcp_server
```

Claude Desktop config (`%APPDATA%\Claude\claude_desktop_config.json`), using the full path to your clone:

```json
{
  "mcpServers": {
    "northgate-moroop": {
      "command": "C:\\path\\to\\northgate-mcp\\venv\\Scripts\\python.exe",
      "args": ["-m", "moroop_mcp.mcp_server"]
    }
  }
}
```

The server reads database settings from the repository's `.env`, wherever the client starts it from. Write tools ask for approval through the client's elicitation prompt; a client that cannot show one gets a refusal and nothing is saved.

## Checks

Run from the repository root with PostgreSQL configured and the host running:

```powershell
.\venv\Scripts\python.exe -m pytest -q
npm --prefix frontend run build
.\venv\Scripts\python.exe scripts\check_expected_values.py
.\venv\Scripts\python.exe scripts\evaluate_host.py
.\venv\Scripts\python.exe scripts\verify_mcp_client.py --output docs\proof\mcp-client-transcript.md
```

`evaluate_host.py` starts its own host with `MOROOP_RECORD_HOST_ACTIVITY=false`, so its calls never appear in the History page or the protocol log, and it does not create or update investigations.

The write workflow writes to PostgreSQL and deletes everything it created, so it runs only when asked:

```powershell
$env:MOROOP_DB_TESTS = "1"; .\venv\Scripts\python.exe -m pytest tests\test_write_workflow.py -v
```

The Claude Code evaluation needs Claude Code installed and signed in. It writes nothing to the database:

```powershell
.\venv\Scripts\python.exe scripts\evaluate_claude_code.py              # all 44 questions
.\venv\Scripts\python.exe scripts\evaluate_claude_code.py --only Q1,Q46
```

## Deployment

Deployment is optional. The app has a Docker build for the website and FastAPI host. Add a model provider key only if the live AI question box needs to generate answers.

A public deployment has no login, so set `MOROOP_ALLOW_WRITES=false` there. The host then refuses `open_investigation` and `update_investigation` with a clear message, and the page explains that writes work when the project runs locally. All read tools and the question box keep working.

Before deploying a version that adds a migration, apply it to the hosted database (set `DATABASE_URL` to its external connection string):

```powershell
$env:DATABASE_URL = "<hosted database URL>"; .\venv\Scripts\python.exe scripts\apply_migrations.py
```

Everyone using the public site sees the same History page and protocol log.

## Project layout

```text
backend/src/moroop_mcp/  MCP tools, host, services, repositories, database access
frontend/src/            React workbench (tools, question, protocol log) and history page
database/                SQL schema and migrations
Dockerfile               Builds the React UI and FastAPI/MCP app
evaluations/              Tool cases, Claude Code questions, and Claude Code results
scripts/                  Data setup, migrations, evaluators, SQL checks, MCP client verification
tests/                    Unit and protocol-flow tests
docs/proof/               Real-client transcript, screenshots, and index
DECISIONS.md              Short architecture and data choices
AI_USAGE.md               AI assistance disclosure
```

Before staging, check `git status --short` and `git check-ignore .env var/`. Keep credentials, local logs, and downloaded data out of Git.
