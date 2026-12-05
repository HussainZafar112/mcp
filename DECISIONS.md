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
| History and protocol log in PostgreSQL, schema `host` | They survive restarts and redeploys (the hosting disk does not). A separate schema keeps the host's records apart from the MoRoOp data. Both tables are capped: the newest 1,000 history entries, and the protocol log at 5,000 messages or 50 MB, with any single message over 256 KB stored as a marked preview. |
| Protocol log written on a background thread | A slow or unreachable database never delays or breaks MCP traffic; messages are dropped with a warning instead. |
| History records refusals and declined writes | A declined approval never reaches the MCP server, so it cannot appear in an investigation's audit trail; the host history is where it is visible. |
| Claude Code as the evaluation client | It is an independent MCP client, so the score measures the server's tools and descriptions rather than this project's own tool loop. The dataset's QA table supplies the right answers, including questions that should not be answered. |
| Step summaries computed from tool results, not by the model | "Returned 1 of 17 matching records" is read from `page.total`, so the explanation of each step cannot be invented. |

## Data limits

- There are nine observed shift IDs, with gaps; the database does not define scheduled boundaries.
- Job `kit_id` values are references in payloads. They do not prove kit consumption or identify color/size variants.
- Telemetry has no `robot_id`; sensor names `tl`, `tr`, `bl`, and `br` do not define front/rear positions.
- Inventory rows have no effective timestamp.

## What changed

The first handwritten stdio protocol and keyword router did not fit the HTTP host. I replaced them with the official SDK, Streamable HTTP, typed tool schemas, and explicit host-to-server calls.

## Checks

- **65 tests passed, 1 skipped.** They cover all 13 tools across schema, query, paging, joins, approval, and transaction tests, bad requests refused through a real MCP client, and the history and protocol-log storage. The skipped one is the end-to-end write workflow (14 steps, passed), which runs only with `MOROOP_DB_TESTS=1` because it writes to PostgreSQL.
- **Tool cases: 37/37 passed**, without an AI model: every read tool and 7 requests that must be refused. Hand-written expected values are recomputed with plain SQL (`scripts/check_expected_values.py`), so a tool bug cannot make its own test pass.
- **Claude Code as the client: 30/30 answerable and 12/14 unanswerable** questions from the dataset's QA table, with the server started by Claude Code over stdio and no host code involved. Results and the manual review are in `evaluations/claude_code_results.md`. The full 200-question QA set has not been run.
- The real-client transcript is in `docs/proof/mcp-client-transcript.md`.

## Limits

There is no user authentication, so the public deployment runs with writes disabled (`MOROOP_ALLOW_WRITES=false`), and everyone sees the same history and protocol log. With logins I would scope history to each user.

## Time spent

5–6 hours.
