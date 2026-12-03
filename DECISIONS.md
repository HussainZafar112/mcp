# Decision log

## 1. Approach in five lines

MoRoOp’s PostgreSQL database remains the source for jobs, operations, dispatch events, and robot telemetry.
The official MCP Python SDK exposes the first six read-only tools over Streamable HTTP.
Tool handlers validate model arguments and call a domain service layer.
Services use fixed, parameterized repository queries through a PostgreSQL read-only connection pool.
FastAPI starts and connects to the MCP server; React shows tools, questions, results, and protocol traffic.

## 2. Key decisions

| Decision | What else I considered | Why I chose this |
|---|---|---|
| Separate FastAPI host and MCP server processes | Mount the MCP endpoint inside the host app | The host must connect as an MCP client and discover tools; a separate MCP endpoint is also usable by another client. |
| Streamable HTTP with the official Python SDK | stdio or handwritten JSON-RPC | HTTP is the chosen transport, and the SDK handles protocol details and interoperability. |
| Tool → service → repository → PostgreSQL layers | Put SQL in each MCP handler or expose generic SQL | Typed tools can validate intent; fixed repository queries keep the model away from SQL and make the data boundary reviewable. |
| Keep the first six tools read-only | Add a write operation in the same slice | The current slice focuses on reliable retrieval. The required audited write tool remains a later assessment item. |

## 3. Things in the data or problem that surprised me

- Kit ID and job type are in `jobs.payload` as `kit_id` and `job_type`; they are not separate columns.
- Operation payloads carry named goals (`assembly`, `charging`, `kitting`, `warehouse`); robot telemetry carries numeric position IDs. Goal/telemetry correlation supports the map 135=charging, 136=warehouse, 137=kitting, 138=assembly, with one observed transitional mismatch in the sampled navigation targets.
- The database has an empty `moroop.test_connection` table outside `schema.sql`; it is not used by the application.
- The data records nine shifts; the QA benchmark uses a fixed cutoff of 31 July 2026, 23:00 UTC.

## 4. What I tried that did not work

The initial scaffold used a handwritten stdio protocol and a simple keyword router. That did not fit the chosen React + FastAPI and HTTP-streaming architecture. I redirected the implementation to the official MCP SDK and Streamable HTTP, then verified discovery through the host client.

## 5. Results

| Check | Result |
|---|---|
| Database row counts | Match local dataset counts across all seven data tables. |
| Database integrity queries | Zero orphan operation/job or event/operation links, invalid cleaned-state references, negative kit quantities, or finish-before-start times. |
| Repository tests | 6 passed. |
| Host → MCP smoke call | 6 tools discovered; shift summary returned 154 jobs; both request and response directions appeared in the protocol log. |
| React production build | Passed. |
| 200-question model evaluation | Not run; model integration and evaluation runner are not implemented yet. Model/provider calls: 0. |

## 6. What I would do with one more week

1. Add a model-backed host loop with tool calling and evidence-linked answers; this is needed for natural-language questions.
2. Add the remaining targeted analysis tools, the separately audited annotation write tool, and evaluation coverage for all 200 QA cases.
3. Connect a separate MCP client, capture the required proof screenshot/transcript, and finish a clean install/run pass on another machine.

## 7. Time spent

Not tracked accurately yet; fill in an honest per-part estimate before submission.
