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
Domain services → fixed SQL repositories → PostgreSQL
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

`evaluations/cases.json` contains 26 deterministic cases, including 11 verified questions from the supplied QA sheet. `scripts/evaluate_host.py` runs them through the host, MCP client, MCP server, and PostgreSQL. It does not call an AI model, so it checks data/tool behavior rather than how well a model interprets questions. The full 200-question answer-quality benchmark has not been run.

The automated tests cover tool schemas and descriptions, query filters and paging, linked lookups, write transactions, approval round trips, assistant behavior, and history. The latest local run: **44 tests passed; host evaluation 26/26 passed**.

A real MCP client transcript is in [`docs/proof/mcp-client-transcript.md`](docs/proof/mcp-client-transcript.md).

Screenshots from a Claude Code session connected to the local MCP server are in [`proof/`](proof/README.md).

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

For an existing MoRoOp database, apply migrations:

```powershell
.\venv\Scripts\python.exe scripts\apply_migrations.py
```

For a fresh database, load `database\schema.sql` and run `scripts\load_data.py`.

3. Start the FastAPI host from the repository root. It starts the MCP server and connects to it automatically:

```powershell
.\venv\Scripts\python.exe -m uvicorn --app-dir backend/src moroop_mcp.host.app:app --host 127.0.0.1 --port 8000
```

4. In another terminal, start React and open `http://127.0.0.1:5173`:

```powershell
npm --prefix frontend run dev
```

Health check: `http://127.0.0.1:8000/api/health`. MCP endpoint: `http://127.0.0.1:8001/mcp` while the host is running. Do not start a second MCP server on port 8001.

## Checks

Run from the repository root with PostgreSQL configured and the host running:

```powershell
.\venv\Scripts\python.exe -m pytest -q
npm --prefix frontend run build
.\venv\Scripts\python.exe scripts\evaluate_host.py
.\venv\Scripts\python.exe scripts\verify_mcp_client.py --output docs\proof\mcp-client-transcript.md
```

The evaluator reads data and does not create or update investigations.

## Deployment

Deployment is optional. The app has a Docker build for the website and FastAPI host. Add a model provider key only if the live AI question box needs to generate answers.

## Project layout

```text
backend/src/moroop_mcp/  MCP tools, host, services, repositories, database access
frontend/src/            React workbench and call history
database/                SQL schema and migrations
Dockerfile               Builds the React UI and FastAPI/MCP app
evaluations/              Deterministic cases and expected assertions
scripts/                  Data setup, evaluator, MCP client verification
tests/                    Unit and protocol-flow tests
docs/proof/               Real-client transcript
proof/                    Real-client screenshots and index
DECISIONS.md              Short architecture and data choices
AI_USAGE.md               AI assistance disclosure
```

Before staging, check `git status --short` and `git check-ignore .env var/assistant-history.sqlite3 var/protocol.jsonl`. Keep credentials, local history, protocol logs, and downloaded data out of Git.
