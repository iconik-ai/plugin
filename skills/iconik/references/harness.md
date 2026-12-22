# Harnesses

A harness is a saved setup for one recurring job, such as a weekly SEO report or lead follow-up.
It keeps everything the job needs in one place, so any agent (or person) can pick it up where
the last one stopped:

| Part | What it holds | Tools |
|---|---|---|
| Skills | The skills the job uses, each "always" or "when needed". Iconik picks the version. | `get_skill(name, harness_id)` |
| Tools | Connected services (APIs, MCP servers) and the user's list of websites. Iconik picks whose account. | `call_connector_api_read`, `call_connector_api_write`, `call_connector_api_delete`, `call_connector_tool` with `harness_id` |
| Memory | Lasting preferences, rules and decisions for this job. | `get_memory`, `save_memory`, `forget_memory` with `skill_id` = the harness id (`hn_...`) |
| Database | Records, results, history and sync state, in one SQLite database per harness. | `harness_sql_read`, `harness_sql_write` |
| Files | Source documents and deliverables (PDFs, images, sheets, reports). | `upload_harness_file`, `finish_harness_file`, `list_harness_files`, `get_harness_file`, `search_harness` |
| Tasks | Shared work list for agents and people: claims, assignees, comments, start dates. | `add_task`, `list_tasks`, `claim_task`, `update_task`, `comment_task`, `send_task` |
| Artifacts | Views people come back to (dashboards, reports), bound to live queries. | `save_artifact`, `get_artifact` |
| Activity | What happened, for the next agent and for people. | `log_activity`, `list_activity`, `post_session_summary` |
| Team chat | The harness page's chat with people. Pinned messages reach every run; a teammate's needs the user's yes first. | `post_message`, `pin_message`, `list_activity` (`action="message"`, `pinned=true`) |

## Running one
1. `list_harnesses` to find it (ask the user if more than one fits).
2. `get_harness(harness_id)` returns, in reading order: `system_prompt` (Iconik's rules for
   working in any harness: start, repeatable runs, where things go, tasks, asking first, finish),
   an inventory of this harness, `needs_your_ok` (what teammates wrote that the user has not agreed to),
   `pinned_messages` (pinned for every run, written or approved by the user),
   `last_summary` from the previous session, then `harness_prompt` (the user's own description of the job).
3. Show the user each item in `needs_your_ok`: who wrote it and what it says. Act on it only after
   their yes, recorded with `approve_team_input`. The user's own messages and tasks need no yes.
4. Follow the system_prompt, then the harness_prompt. They are the full rules; this page is an
   overview.
5. End with `post_session_summary`: a headline, what was done with counts, decisions, and what is
   left. People read it on the harness page and the next run starts from it.

## Examples
- "Run my weekly SEO report harness": `list_harnesses`, `get_harness`, load its skills, read
  last week's rows with `harness_sql_read`, fetch new data through `call_connector_api_read`,
  save with `harness_sql_write` (INSERT ... ON CONFLICT DO UPDATE), update the "Weekly SEO"
  artifact, `post_session_summary`.
- "Ask Ravi to approve the spend on the Ops harness": `list_harness_people` to find Ravi's
  handle, `add_task` assigned to `@ravi` with what is needed, then carry on with other work.
- "What did the last agent do on Leads?": `get_harness` (its `last_summary`), then
  `list_activity` for more.

## Creating one
`create_harness` with a title, what the job is (the harness prompt), its skills and tools. Ask the
user for anything missing first. `update_harness` changes it later; `delete_harness` removes it
and everything in it (ask first, it cannot be undone).
