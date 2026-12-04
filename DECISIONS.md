# Decision log

## Approach

I chose MoRoOp because its jobs, operations, dispatcher events, robot states, and kit inventory are linked by keys and large enough to need search and paging. I use React + FastAPI for the host, a separate Python MCP server, and PostgreSQL for the data.

## Main choices

| Choice | Why |
|---|---|
| Official Python MCP SDK over Streamable HTTP | Handles MCP protocol and transport; project code owns the tools and data logic. |
| Separate server, host, services, and repositories | The host acts as a real MCP client; SQL and validation stay behind the tools. |
| Typed, task-focused tools | Lets the assistant find and link records without writing SQL or guessing keys. |
| Read-only assistant tools; approved investigation writes | A model can’t silently change data. Writes show the exact request and save audit events transactionally. |
| Local model configuration | Keys stay in the ignored `.env`; the website assistant and MCP server remain separate. |

## Data limits

- There are nine observed shift IDs, with gaps; the database does not define scheduled boundaries.
- Job `kit_id` values are references in payloads. They do not prove kit consumption or identify color/size variants.
- Telemetry has no `robot_id`; sensor names `tl`, `tr`, `bl`, and `br` do not define front/rear positions.
- Inventory rows have no effective timestamp.

## What changed

The first handwritten stdio protocol and keyword router did not fit the HTTP host. I replaced them with the official SDK, Streamable HTTP, typed tool schemas, and explicit host-to-server calls.

## Checks

- **44 tests passed.** They cover all 13 tools across schema, query, paging, joins, approval, and transaction tests.
- **Host evaluation: 26/26 passed.** It runs deterministic MCP calls without an AI model, including 11 verified questions from the supplied QA sheet.
- The full 200-question model answer-quality benchmark has not been run.
- The real-client transcript is in `docs/proof/mcp-client-transcript.md`.

## Not deployed

This is a local demo. It has no user authentication, and its logs/history use local files. I would add access control and hosted storage before exposing it publicly.

## Time spent

5–6 hours.
