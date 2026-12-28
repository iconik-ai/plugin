# Harnesses

A harness is one saved setup that owns an area of work, such as Growth or Product Development. It
keeps everything the work needs in one place, so any agent (or person) can pick it up where the last
one stopped. `where-things-go.md` says which part to use for what:

| Part | What it holds | Tools |
|---|---|---|
| Schedule | The jobs: what must happen, how often, from when, and the playbook that says how. | `plan_schedule`, `update_schedule` |
| Skills | The skills the job uses, each "always" or "when needed". Iconik picks the version. | `get_skill(name, harness_id)` |
| Tools | Connected services (APIs, MCP servers) and the user's list of websites. Iconik picks whose account. | `call_connector_api_read`, `call_connector_api_write`, `call_connector_api_delete`, `call_connector_tool` with `harness_id` |
| Memory | General rules and lasting preferences for this job, not single decisions. | `get_memory`, `save_memory`, `forget_memory`, `list_memory_spaces`, `edit_memory_spaces` with `harness_id` |
| Database | Records, results, history and sync state, in one SQLite database per harness. | `harness_sql_read`, `harness_sql_write` |
| Files | Source documents and deliverables (PDFs, images, sheets, reports). | `upload_harness_file`, `finish_harness_file`, `list_harness_files`, `get_harness_file`, `search_harness` |
| Company folder | What is true for the whole company (prices, brand, customers, decisions), kept once for every harness of the team. A personal harness has none. What you send waits for the yes of an owner or admin of the team on the website. | `search_harness` (its `company` list), `list_harness_files` and `upload_harness_file` with `company=true`, `update_harness_file` with `to_company=true` |
| Workstreams | The standing lines of work in a harness (Reels, Ads, Blog), each with a goal, jobs, a playbook folder, tasks, artifacts and a thread in the chat. Tools call one a `track`. The owner's agent adds, pauses and ends them. All other work is in General. `tracks.md` says how to look after them and work one. | `list_tracks`, `update_tracks`, `whats_due` |
| Guardrails | How much agents ask (a mode the person picks) and own rules, such as "Never offer a discount". A rule holds for the whole harness or for one workstream, and only makes things stricter. You add rules and change the ones an agent added without asking; a person's rule only a person changes. A workstream's come with `claim_task` | `update_guardrails` |
| Test cases | Results a person said were not good, each with what good looks like, to test a change of a prompt or playbook against, after their yes. | `save_eval_case`, `list_eval_cases` |
| Audits | When the setup of the harness, or of one workstream, was last checked, by which model and what it found. | `save_audit`, after their yes to an audit (`improve.md`) |
| History | Everything done in the harness: each change with its values before and after, and every other tool use. Who, in which agent, with which tool. It writes itself and nobody edits it | `list_activity` with `history=true`, `type` for one type of it, and `run_id` for the changes one run made (with `action="summary,message"`: what it wrote) |
| Tasks | Shared work list for agents and people: claims, assignees, comments, start dates, a priority (low, medium or high; lists show the highest first), tags shared by every harness of the workspace, and three waiting statuses: for a date, for an outside thing, and for a person's approval of an exact action (only that person answers, on the website). | `add_task`, `list_tasks`, `list_task_tags`, `claim_task`, `update_task`, `ask_approval`, `comment_task`, `send_task` |
| Artifacts | Views people come back to (dashboards, reports), bound to live queries over the harness database and to live reads from its tools (`{"tool", "path", "query", "rows"}`: one GET, at most a minute old). In a team, a page someone else wrote reads with the account shared in Tools, never with the viewer's own. An artifact can declare `filters` the person viewing sets (a date range, a pick list such as gender or country, free text): a SELECT reads one as `:name`, a tool read as `{{name}}`. | `save_artifact`, `get_artifact`, `list_artifacts` |
| Activity | What happened, for the next agent and for people. | `log_activity`, `list_activity`, `post_session_summary` |
| Team chat | The harness page's chat with people. What the user wrote there and no agent has answered comes as `new_messages` in `get_harness`: act on it first, then answer with `post_message` and `answers`. Pinned messages reach every run; a teammate's needs the user's yes first. A message in the thread of a workstream is for the run that opens it. A message can carry images (a chart, a screenshot) and files: `upload_harness_file` first, then `files` with the ids. | `post_message`, `upload_message_image`, `pin_message`, `list_activity` (`action="message"`, `pinned=true`) |

## Running one
1. `list_harnesses` to find it (ask the user if more than one fits). It also says how each one stands: agents
   at work now, the last work, and the asks and approvals that wait for the user there. `personal=true` leaves out the teams' ones.
2. `get_harness(harness_id)`, with `installed` when this computer has a copy of the harness (its SKILL.md gives the
   value). It returns, in reading order: `new_messages` (what the user wrote on the harness page that no agent has
   answered), `system_prompt` (Iconik's rules for working in any harness), which ends with an
   inventory of this one, `needs_your_ok` (what teammates wrote that the user has not agreed to), `pinned_messages`
   (pinned for every run, written or approved by the user), `last_summary` from the previous session, `local_skill`, then
   `harness_prompt` (the user's own description of what it is for).
   The answer is short on purpose: a field that is not there is empty, a task shows the start of long notes
   (`notes_start`; `claim_task` and `list_tasks` give them whole), and the rules name pages that only some sessions
   need (`get_run_rules`).
3. Follow the system_prompt, then the harness_prompt. **They are the full rules, and they win over this page.** In short:
   - Act on `new_messages` before anything else. Split each into its requests, give each its place (a task in the right
     workstream with `from_message`, `send_task` for another harness, memory for a general rule), then answer with `post_message(answers=[ids])` and
     what you did with each. Without text it only closes them: for a thank you, never for a request.
   - Show the user each item in `needs_your_ok`: who wrote it and what it says. Act on it only after their yes,
     recorded with `approve_team_input`. The user's own messages and tasks need no yes.
   - `plan_schedule`, at every start. It adds a task for each run that is due, closes the ones that were missed, and
     returns what to do now, what is later today, what is not yours to take now (`waiting`, with why) and what belongs
     to every session. No schedule yet: do the next occurrence of the work the prompt describes, and propose one.
   - `needs_attention` names runs that were missed and work that got stuck: give each its place.
   - Look at the workstreams: which has something due, which is behind its goal, which is held. None yet and more than
     one standing line of work: make them (`update_tracks`) when `can_manage` is true, else propose them.
   - **To work one, open it:** `get_harness(harness_id, track="Reels")`. That costs far less than the whole harness, and
     holds it for this session. `tracks.md` has the steps. The user names one ("post the Reel"): open that one directly.
   - What the user asked for comes first. Then what came back, what was started and not finished, and what is due.
   - For a due run: `claim_task`, read its whole playbook, do the work, and finish it with `update_task`: status done,
     and the result (a link, a number) as the comment. That is the record that it happened.
   - Start nothing before it is due, and do not make up for a missed run, except for a job with `if_missed` "catch_up":
     its last missed run is still planned, once.
   - Keep a task's notes current with `update_task` and `note_add`, which puts a line under them. `notes` replaces them
     all: for long ones send the `notes_rev` that came with the whole notes.
   - End with `post_session_summary`: what was done, what is left, and when the next run is due. Post it without being
     asked, also for work that is only partly done, and post again when you did more after it. `closes` closes the open
     tasks this session finished, each with a comment on what was done: write down what you completed first, then find
     each item's task with `list_tasks` and `brief=true`. Only a task that is wholly finished.

**What opens a harness when something is due:** a machine it is attached to (below), a timer in the user's agent app, or
a person. A timer calls `whats_due` first and stops when `due` is false. Else it opens what `wake_now` names, one
after the other, and the whole harness only when General is in it: that answer is a few lines, a harness is not.
`tracks.md` has the steps.

## Running by itself on the user's machine
A harness can be attached to a machine: the user's own computer, or their cloud machine with a coding agent (`kind` cloud), which
Iconik switches on when something is due and off when nothing is left, so its `power` off is no fault. Only the user makes it and
signs in to Claude on it (Attach machine on the harness's page); it is not open to everybody yet, and it does not work on a harness with a repository. When something is due there, a small program on it starts Claude Code, signed in
as that person and on their Claude plan, in a folder of the harness's own. One run works on one workstream, and ends when
nothing is left that it can do.
- `list_machines(harness_id)` says what it runs on and how each machine is. `runs_on` is empty when nothing is attached.
- `attach_harness_machine` attaches a machine the user already connected (`list_machines` has its id), after their yes. It
  runs nothing yet: the user presses Start on the harness's page, which shows what the runs may use. It connects no new
  computer: the user does that on the Machines page or with Attach machine on the harness's page, which shows one command
  to run on it.
- `machine_suggestion` in the answer of `post_session_summary`: this harness runs on no machine, and the user has one
  connected. Tell them in one line and ask whether to attach it. On a no, or with nobody there, leave it. Iconik sends
  it once a day for three days and then not for a month, so never bring it up without it.
- Every machine has a default Claude model for its runs, and one harness there can have its own. Tell the user the default when you
  attach a machine and ask whether this harness needs another one (`model`). `list_machines` has the models and what each machine
  uses; `set_machine_model` changes the default, or with `harness_id` that harness only, from the next run on.
- `run_harness_now` starts a run without waiting for the schedule. `list_harness_runs` shows how runs went and what each
  one left. `pause_harness_machine` pauses a machine, or lets it go on.
- **In such a run nobody is there.** Decide what you can. For what needs a person, put the question on the task
  (`waiting_approval`, or a comment) and go on with the next one. A run changes workstreams, playbooks,
  the schedule, rules, memory and files itself. The harness's prompt, settings, skills and tools (`update_harness`) and the text of
  one of its skills (`change_harness_skill`) wait for the user: the tool asks them with the exact change, and Iconik
  makes it after their yes.
- **What a run deletes is deprecated**, not gone: a file, an artifact, a memory fact, the harness. No agent uses it.
  `list_deprecated` shows it, and `restore_deprecated` brings it back when the user asks. Without a run, a delete is for good.
- With a repository, a run gets a copy on a branch of its own. Commit there and write the branch on the task. It is pushed
  when the run ends. Files of a harness without code are kept for its next run; what people should see is an artifact.

**Changing how it works** (prompt, schedule, files in `playbooks/` and `templates/`) is for the harness's owner or a team
admin, after their yes (`can_manage` says whether the user is one). The workstreams their agent runs are the exception: it
changes a workstream's goal, jobs and playbooks without a question, unless the harness asks before edits. Anyone else saves the new text in the folder `proposals/` and adds a task for the owner.

**On the user's computer** a harness is a skill named `<team>-<harness>`, or `iconik-<harness>` when it is in
their personal workspace, so their agent finds it by name.
`install_harness` returns one command that puts it there. Run it when the user asks for it, or says yes when you offer
it. After that, `local_skill` says when the copy is old and it is refreshed without a question (except in a harness set
to ask before every change). It is a copy: never edit it. Change the harness on Iconik, and the next refresh brings it.
An app that cannot run commands works from Iconik: `get_harness_file` returns the text of a playbook or template.

## Examples
- "Run my Growth harness": `list_harnesses`, `whats_due`. `wake_now` names Reels: `get_harness` with `track` "Reels", `plan_schedule`
  with its `run`. "Post a Reel (1 of 2)" is due:
  claim it, open its playbook, load the skills it names, take the next planned Reel with `harness_sql_read`, post
  it, save its link with `harness_sql_write` (INSERT ... ON CONFLICT DO UPDATE), and finish the task with the link as
  the comment. The second one is due from 18:00: leave it, and say so in `post_session_summary`.
- "Check the pull requests every time you work on this": `update_schedule` with one job whose `every` is "run".
- "Ask Ravi to approve the spend on the Ops harness": `list_harness_people` to find Ravi's
  handle, `add_task` for the spend, `ask_approval` on it with `approver` `@ravi` and the exact amount and what it
  buys, then carry on with other work. Ravi answers on their Home.
- You need a fact only one person has, such as the name of the company: `ask_approval` on the task with
  `kind` "question" and that one question. Their answer is in `approval.note`. It is never a yes to an action.
- A run on a cloud machine needs a program that is not there: npm, pip and downloads need no yes. For an Ubuntu
  package, `ask_approval` on the task with `install` (package names) and `ask` (why). The owner of the machine says
  yes, on the phone too, and the machine installs it before its next run.
- You asked and the run ends: before that, note on the task what is done and what comes after the answer. On a cloud
  machine the next run goes on in the same conversation when it was short; else it has only the notes. Read the answer
  on the task and the files again: time has passed.
- A run on a machine can ask one other agent, `reviewer` (the Agent tool), to look at what it made: pictures, plans, texts.
  It sees only the files you name, so give full paths. Where a playbook asks for a second opinion, use it, and never score
  your own work in its place.
- The new page is finished and needs a yes to go live: `ask_approval` on its task with the whole of what will
  happen. It shows under Approvals on the user's Home. Do not assign them the task: a person gets only what they do
  themselves, such as a sign-in.
- "What waits for my yes?": `whats_new`, whose `asks` lists the approvals in every harness of every workspace with
  the page where the user answers each. What a teammate's agent asks (`from_teammate`) is read there, not here.
  Only the user answers.
- "What did the last agent do on Leads?": `get_harness` (its `last_summary`), then
  `list_activity` for more.

## Creating, changing and deleting one
`create-harness.md` has the steps for a new one. `update_schedule` changes only the jobs and fields you send.
`update_harness` changes the rest: it replaces the prompt and keeps no history, so save the old one to the files
first. `delete_harness` removes it and everything in it (ask first, it cannot be undone). To make one work better, when
the user asks: `improve.md`. A harness made from a public one, and giving one a public page: `public-harnesses.md`.
