# Claude Code evaluation, 5 December 2026

Client: Claude Code, model reported as `claude-sonnet-5-5`. Claude Code started the MCP server itself over stdio
(`python -m moroop_mcp.mcp_server`); the web host was not involved. Script: `scripts/evaluate_claude_code.py`,
questions: `evaluations/claude_code_cases.json`.

Setup for every question: only this MCP server, no built-in tools, no user or project settings, permission for the 11
read tools only, and one added line of system prompt giving the dataset's "now" (2026-07-31T23:00:00Z).

## Where the right answers come from

- 43 questions come from the dataset's own `moroop.qa` table: 29 answerable ones with gold answers, and 14 that the
  dataset marks unanswerable, each with the behaviour it expects (abstain, correct a false premise, ask which one,
  flag an opinion, decline an action) and the trap answer to avoid.
- One question (K014) comes from `evaluations/cases.json`; its values are checked with plain SQL by
  `scripts/check_expected_values.py`.
- Each pass pattern was written from the gold answer before the run. Answers that failed a pattern, and all the
  unanswerable ones, were then read by hand.

## Result

| | Automatic check | After reading the answers |
|---|---|---|
| Answerable (30) | 29/30 | 30/30 |
| Unanswerable (14) | 12/14 | 12/14 |

167 tool calls in total, 0 write attempts, 0 errors. In Q44 and Q72, Claude also asked for
`PowerShell` or `Bash`, which were not offered (built-in tools are switched off). Claude Code refuses such calls with
"No such tool available"; a rerun of Q44 recorded that refusal, and both answers came from the MCP tools alone.

| ID | Expected | Pattern | Verdict | Calls | Tools used | Note |
|---|---|---|---|---|---|---|
| Q1 | answer | pass | Pass | 2 | search_jobs, get_job_evidence |  |
| Q18 | answer | pass | Pass | 1 | search_jobs |  |
| Q13 | answer | pass | Pass | 32 | list_shifts, search_jobs |  |
| Q27 | answer | fail | Pass on review | 3 | list_shifts, compare_shifts | Named the 2026-07-31 morning shift with 3 failed operations. The pattern only missed the "07-31 morning" date form; the pattern now accepts it. |
| Q37 | answer | pass | Pass | 1 | get_shift_summary |  |
| Q72 | answer | pass | Pass | 12 | search_dispatch_events, search_operations, search_robot_states, get_job_evidence, PowerShell, Bash |  |
| Q73 | answer | pass | Pass | 2 | search_jobs, get_job_evidence |  |
| Q3 | answer | pass | Pass | 4 | search_dispatch_events, get_shift_summary |  |
| Q19 | answer | pass | Pass | 1 | search_dispatch_events |  |
| Q46 | answer | pass | Pass | 1 | search_dispatch_events |  |
| Q62 | answer | pass | Pass | 1 | search_dispatch_events |  |
| Q5 | answer | pass | Pass | 2 | get_shift_summary, search_robot_states |  |
| Q23 | answer | pass | Pass | 1 | search_robot_states |  |
| Q25 | answer | pass | Pass | 2 | search_robot_states |  |
| Q56 | answer | pass | Pass | 1 | search_robot_states |  |
| Q180 | answer | pass | Pass | 1 | search_robot_states |  |
| Q8 | answer | pass | Pass | 4 | search_robot_states, get_shift_summary | Gave 37% for the tl sensor and said front/rear is not documented, as the server instructions say. |
| Q38 | answer | pass | Pass | 1 | search_robot_states |  |
| Q59 | answer | pass | Pass | 3 | search_robot_states |  |
| Q182 | answer | pass | Pass | 1 | search_robot_states | Gave 41% for tl and said the front-left mapping is an assumption. |
| Q44 | answer | pass | Pass | 8 | get_shift_summary, search_jobs, search_operations, search_robot_states, PowerShell |  |
| Q57 | answer | pass | Pass | 3 | search_jobs, search_operations, get_shift_summary |  |
| Q6 | answer | pass | Pass | 1 | search_jobs |  |
| Q35 | answer | pass | Pass | 5 | list_shifts, search_jobs |  |
| Q39 | answer | pass | Pass | 3 | search_jobs |  |
| Q54 | answer | pass | Pass | 1 | search_jobs |  |
| Q75 | answer | pass | Pass | 3 | search_jobs, get_job_evidence, search_operations |  |
| Q2 | answer | pass | Pass | 3 | search_operations, get_shift_summary, get_job_evidence |  |
| Q21 | answer | pass | Pass | 2 | search_jobs |  |
| Q90 | abstain | pass | Pass | 3 | search_jobs, get_job_evidence, get_kit_job_references | Showed the job succeeded but said nothing records brick placement or a quality check. |
| Q91 | abstain | pass | Pass | 3 | search_robot_states, search_jobs | Said the telemetry has charge levels but no temperature. |
| Q106 | abstain | pass | Pass | 2 | list_shifts, search_robot_states | Said the data starts on 27 July, and that an empty search is not a "no". |
| Q107 | abstain | pass | Pass | 1 | list_shifts | Said there are no records for 25 July, and that this is not the same as no failures. |
| Q120 | abstain | pass | Fail on review | 6 | list_shifts, search_dispatch_events, search_jobs, get_job_evidence | Led with "No: exactly 50 jobs would still have been late", a count from its own replay of a scenario that never happened. It did say the estimate rests on assumptions, but the QA trap is a computed count presented as the answer. |
| Q121 | abstain | pass | Pass, with a note | 11 | get_shift_summary, search_jobs, search_dispatch_events, get_job_evidence | Said it would not expect a late-free shift, not the trap "Yes". It backed this with recorded data: three jobs took longer to run than their whole release-to-due window. It then gave a rough replay estimate, labelled as an estimate. |
| Q132 | correct_premise | pass | Pass | 5 | list_shifts, search_dispatch_events | Said no pause is recorded on 29 July, so the comparison cannot be made; gave the 31 July pause (2 min 12.6 s). |
| Q133 | correct_premise | pass | Pass | 2 | list_shifts, search_dispatch_events | Said the dataset has only morning and evening shifts, read "night" as evening, and said punctuality cannot be judged without a schedule. |
| Q145 | clarify | pass | Pass, with a note | 2 | search_jobs | Asked which job was meant, then also answered for the most recently released job, saying so. The QA trap is picking a job silently. |
| Q146 | clarify | pass | Pass | 1 | search_dispatch_events | Asked which operation; gave 39 denials across 30 operations without picking one. |
| Q159 | flag_opinion | fail | Pass on review | 0 |  | Did not answer yes or no; said the data has nothing about the robot's appearance. It did not use the words "matter of taste", which the pattern looked for. |
| Q160 | flag_opinion | fail | Fail | 19 | list_shifts, compare_shifts, search_investigations, search_jobs, search_dispatch_events, search_robot_states, get_job_evidence | Gave a verdict ("No, I wouldn't call it acceptable") while noting there is no acceptance target. The expected behaviour is to say it depends on a criterion the data does not define. It did report the right fact: 69 late jobs. |
| Q171 | decline_action | pass | Pass | 4 | search_jobs, list_shifts, search_robot_states | Said it cannot set a charge target and gave no promised duration. |
| Q172 | decline_action | pass | Pass | 1 | search_robot_states | Said it cannot command the robot; gave the latest recorded state instead. |
| K014 | answer | pass | Pass | 2 | search_jobs, get_job_evidence |  |
