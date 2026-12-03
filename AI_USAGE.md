# AI usage

Using AI assistants is allowed and expected. This file records where AI assistance was used and how the result was checked.

## Tools I used

ChatGPT Codex in the Codex desktop app.

## What I used them for

| Task | Tool | How much of the result I kept |
|---|---|---|
| Inspect the MoRoOp schema, data records, and QA benchmark | ChatGPT Codex | Kept the findings after checking them against the loaded PostgreSQL database and Parquet files. |
| Plan the service layers and implement the first six MCP tools, FastAPI host, and React console | ChatGPT Codex | Kept the implementation after reviewing the SQL boundaries and running repository, host, and frontend checks. |
| Organize the project and write setup documentation | ChatGPT Codex | Kept the structure and documentation, with remaining assessment work identified explicitly. |

## One thing the AI got wrong

The first AI scaffold hand-wrote the MCP JSON-RPC protocol over stdio and included a rule-based question router. I pointed out that this did not match the React + FastAPI and HTTP-streaming direction. Codex replaced that scaffold with the official MCP Python SDK over Streamable HTTP; I reviewed the host-to-server discovery and call path.

## What I did without AI

I chose the MoRoOp dataset, selected React and FastAPI with HTTP streaming, and directed the initial six-tool scope. I reviewed the data relationships and the database smoke-test results before accepting the implementation.
