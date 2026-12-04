# AI usage

## Tools used

ChatGPT and GitHub Copilot.

## Assisted work

| Task | Use |
|---|---|
| MCP server, host, UI, and documentation | Implementation help, explanations, and editing. |
| Debugging and verification | Investigated issues and ran targeted checks. |

## One thing AI got wrong

The first write design was a generic annotation tool. It was disconnected from jobs and operations, so it could save a note without clearly tying it to the records an engineer was investigating. I replaced it with investigations that must link to existing source records, require explicit approval, and keep a status and audit history.

## What I decided or did

I chose the dataset, React + FastAPI stack, Streamable HTTP, local PostgreSQL source, and initial tool scope. I reviewed the data relationships and verification results.
