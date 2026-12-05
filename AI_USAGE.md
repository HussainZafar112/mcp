# AI usage

## Tools used

ChatGPT, OpenAI Codex, GitHub Copilot, and Claude Code.

## Assisted work

| Task | Use |
|---|---|
| MCP server, host, UI, and documentation | Implementation help, explanations, and editing. |
| Debugging and verification | Investigated issues and ran targeted checks. |
| Review against the brief (Claude Code) | Gap review; removed an unused relay provider; added bad-request MCP tests and the questions table. |
| Evaluation (Claude Code) | Proposed the question set, wrote the SQL checks, write-workflow test and Claude Code evaluation script, and drafted the manual review of flagged answers; I approved the plan and the results. Claude Code (claude-sonnet-5-5) was also the client under test. |

## One thing AI got wrong

The first write design was a generic annotation tool. It was disconnected from jobs and operations, so it could save a note without clearly tying it to the records an engineer was investigating. I replaced it with investigations that must link to existing source records, require explicit approval, and keep a status and audit history.

## What I decided or did

I chose the dataset, React + FastAPI stack, Streamable HTTP, local PostgreSQL source, and initial tool scope. I reviewed the data relationships and verification results.
