# MoRoOp MCP server and host

A local MCP demo over the MoRoOp autonomous mobile robot operations dataset. The first implementation slice exposes six read-only tools, a React tool console, and a FastAPI host that starts and connects to the MCP server over **Streamable HTTP**.

## Architecture

```text
React (Vite / production build)
        │ /api
        ▼
FastAPI host :8000 ── MCP Python client ── HTTP :8001/mcp
                                                │
                                                ▼
                                      MCP tool handlers
                                                │
                                                ▼
                                     domain service layer
                                                │
                                                ▼
                              allowlisted SQL repositories
                                                │ read-only pool
                                                ▼
                                      PostgreSQL moroop
```

The tools are the boundary between the assistant and the application. They validate typed arguments and call service functions; services call fixed, parameterized repository queries. The model cannot submit SQL or connect to PostgreSQL directly. The host starts the MCP server as a local ASGI subprocess, connects as an MCP client, discovers its tools, and serves the React UI. The MCP endpoint is also available to another local MCP client at `http://127.0.0.1:8001/mcp` while the host is running.

The MCP server uses the official Python SDK and Streamable HTTP. The SDK supports the current protocol lifecycle and ASGI hosting; the browser’s protocol panel reads the MCP server’s wire log, including request and response JSON-RPC messages.

## Tools in this slice

| Tool | Purpose |
|---|---|
| `search_jobs` | Filter and page jobs, including kit/job type fields observed in `payload`. |
| `search_operations` | Filter and page operations linked to their parent job. |
| `get_job_evidence` | Return one job, its operations, and dispatch events linked through those operations. |
| `search_dispatch_events` | Filter and page dispatch events by shift, operation, type, and time range. |
| `search_robot_states` | Search cleaned or raw telemetry by time, state, position, charging, and battery threshold. |
| `get_shift_summary` | Return grouped job, operation, event, and robot-state counts for a shift. |

All six tools are read-only. Page sizes are capped. SQL values are bound parameters; table and column choices are fixed allowlists. The connection pool marks each tool query read-only at the PostgreSQL transaction level.

The React page is currently an interactive MCP tool host: enter a question, choose a tool, provide its JSON arguments, and view the structured response. A model provider and natural-language tool selection have not been added yet.

## Folder structure

```text
backend/
  pyproject.toml
  src/moroop_mcp/
    db/             connection pool and read-only facade
    repositories/   fixed PostgreSQL queries
    services/       domain validation and orchestration
    mcp_server/     MCP server and six tool registrations
    host/           FastAPI host and MCP client gateway
frontend/
  src/              React application and styles
database/
  schema.sql        PostgreSQL schema
scripts/            dataset download, load, and inspection utilities
tests/              repository and service tests
data/moroop/        dataset descriptor and local Parquet files
docs/               ERD source and rendered ERD
```

## Requirements

- Python 3.11 or newer
- Node.js and npm
- PostgreSQL with the MoRoOp schema and data loaded

Create the ignored root `.env` file (a local template is present) with PostgreSQL settings:

```dotenv
PGHOST=localhost
PGPORT=5432
PGDATABASE=moroop_db
PGUSER=postgres
PGPASSWORD=your-local-password
```

Alternatively, set `DATABASE_URL`. Keep the password in `.env`; do not commit it.

Install backend and data-tool dependencies from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If you need to initialize the database, download the dataset, create `moroop_db`, apply `database/schema.sql`, and load the Parquet files:

```powershell
python scripts\download_data.py
createdb moroop_db
psql -d moroop_db -f database\schema.sql
python scripts\load_data.py
```

The downloaded Parquet files under `data/moroop/data/` are ignored by Git.

## Run locally

Terminal 1, from the repository root:

```powershell
python -m uvicorn moroop_mcp.host.app:app --host 127.0.0.1 --port 8000
```

The FastAPI host starts the MCP server on `127.0.0.1:8001` and discovers its tools over Streamable HTTP.

Terminal 2:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The host API is at `http://127.0.0.1:8000`; the MCP endpoint is `http://127.0.0.1:8001/mcp`.

For a single-origin local build:

```powershell
cd frontend
npm run build
cd ..
python -m uvicorn moroop_mcp.host.app:app --host 127.0.0.1 --port 8000
```

FastAPI serves `frontend/dist` at `/` after the build.

## Run checks

```powershell
$env:PYTHONPATH = "backend/src"
python -m unittest discover -s tests -v
npm --prefix frontend run build
```

The database integrity checks previously run against the local instance are documented in `DECISIONS.md`; the evaluation runner and model-backed QA pass are still to be added.

## Protocol and logs

The MCP server is a separate ASGI process. Use any Streamable HTTP capable client with `http://127.0.0.1:8001/mcp` while the host is running. The React protocol panel displays JSON-RPC request and response bodies captured at the MCP ASGI boundary. The log is local-only and stored under ignored `var/`.

## Current scope

This repository is being built in stages. This slice covers the first six tools, a connected FastAPI host, and a React tool console. Remaining assessment work includes the remaining analytical and write tool, a configured model provider for natural-language answers, the 200-question evaluation runner, and a real-client screenshot or transcript.
