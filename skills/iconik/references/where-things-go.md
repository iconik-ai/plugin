# Where things go in a harness

Every piece of information has one home. When it is kept in two places, one of them goes out of date and
the next agent cannot tell which. Pick the home with this table, and refer to it from everywhere else.

| It is... | Put it in | Because |
|---|---|---|
| What must happen, how often, from when | **Schedule** | Iconik works out what is due, so no agent has to |
| How to do one job, step by step, with the skills it uses | **Playbook** (a file in `playbooks/`) | Read only when that job runs, so the prompt stays short |
| The goal, what is approved, a rule for every job | **Harness prompt** | Every run reads it first |
| A way of working that other harnesses need too | **Skill** | Versioned and shared |
| A general rule or a lasting preference | **Memory** | Short, searchable, and it expires |
| A choice made for one thing only | **A comment on its task** | It settles nothing else |
| Anything you count, filter, look up or must not do twice | **Database** | Exact, and safe to update again |
| A fact or document every harness of the team needs: prices, brand, customers | **Company folder** | Kept once, so harnesses never disagree |
| A document: PDF, picture, sheet, export, finished report | **Files** | Kept as it is, found by meaning |
| A page people come back to | **Artifact** | Shows live numbers from the database |
| One piece of work: a job that is due, something unfinished, something for a person | **Task** | Can be claimed, resumed and answered |
| That a job was done, and when | **The finished task** | The schedule reads it, so no table of runs is needed |
| What happened in this run | **Session summary** | The next run starts from it |

## Ask in this order
1. Is it a key or a password? It goes nowhere. The user connects the service instead.
2. Must it happen again and again? Schedule for when, playbook for how.
3. Must it still hold in a year? Prompt or playbook, not memory.
4. Will there be many of them, or will someone count them? Database.
5. Would it help with a case nobody has seen yet? Memory. If not, it is a comment on its task.
6. Is it for people to look at again? Artifact.

## When the user corrects or decides something
Do not save the sentence they said. First work out why they decided it: what would have gone wrong the other
way, and what is true beyond this one case. Then write the rule that reason gives, with their case as its
example. A rule written this way also settles the next case, the one they have not seen yet.

- They said: "Put the track chips on the right, not above the chat." Why: there is one chat for the whole
  harness, and chips above it would read as a switch between chats. The rule: "The main thing on a screen stays
  single and keeps its place. Things there are many of sit beside it."
- If you cannot tell why, ask one short question. A rule copied without its reason gets applied in the wrong places.
- If the reason holds for this one thing only, it is not a rule. Just do it.

Then pick its home by how far the rule reaches:

| The rule is about | Home |
|---|---|
| How a skill does its work, in any harness (how to design, write, review) | That skill, as a new version |
| What must never happen, or must always be asked, in this harness or one workstream | A guardrail: `update_guardrails`, on the workstream when it is about one |
| This job only | The harness prompt or a playbook |
| Something true for now, or a rule that still waits for its home | Harness memory |

A skill gets a new version only after the user's yes, so save the rule in harness memory at once, where it is not
lost. When that skill is next updated or audited, move every such rule into it and forget the memory fact
(`forget_memory`), so there is one copy.

## Schedule and playbooks
The schedule is a list of jobs. A job says **what must happen and when**, and names its playbook. The playbook says
**how**: the steps, the skills for each step, the checks, and what to save. "Two Reels a day" is a job. "Pick the
next planned Reel, write it with the caption skill, check it, post it" is its playbook.

- Never write a time or "every Monday" in the prompt or a playbook. Two copies drift apart.
- Once is a task (with a start date if it is for later). Again and again is a job.
- Work that belongs together, also across harnesses (a launch, a customer), gets the same **tag** on its tasks. The
  workspace has one list of tags (`list_task_tags`), and there are no projects.
- `plan_schedule` adds one task for each run that is due. Finishing it (status done, the result as the comment) is the
  record that it happened. A run nobody started in its day, week or month is closed as missed.
- The things a job makes, such as each Reel with its link and views, are rows in the database.
- A starting point that a playbook fills in, such as an email text, is a file in `templates/`.

## Memory
One fact is one plain sentence. Facts expire on their own: project after 30 days, note after 90,
decision after 180, preference after 365. So memory suits what is true for now. A rule that must
always hold goes in the prompt or a playbook, even when the user first said it in chat. Do not save it in
memory as well: the copy expires, or stays behind when the rule changes.

- Good: "Prefers short posts with one picture" (preference). "Send when people have time to read. Example: the
  newsletter on Tuesday" (decision, with its reason).
- Widen a fact that is there already (`update:<fact_id>`) instead of adding one that says nearly the same.
- Not memory: "chose the blue picture for May" (a comment on the task), 200 leads (database), a brand guide (file), "never post more than twice a day" (prompt).

Memory belongs to the harness: the tools take its `hn_...` id as `harness_id`. A skill has no memory, so a
lasting rule about how one skill works goes into that skill as a new version (the table above).
`memory.md` has the tools.

## Database
One SQLite database per harness, for records, results, history and sync state.

- Give every table a primary key, and a UNIQUE key on what makes a row the same thing: an order id, an
  email, a date with the name of a number. Write with INSERT and ON CONFLICT DO UPDATE. A second run then updates
  the row instead of adding it again.
- Record before doing. A row that says a post was published is what stops the next agent from
  publishing it twice.
- Use it instead of memory as soon as there is a second row of the same kind.

## Files
Source documents and finished work. Iconik does not open files, so the one-line `about` and the `text`
you give when an upload finishes are the only way to find them again.

- A table inside a PDF that you will query belongs in the database too: keep the PDF, load the rows.
- Uploading the same folder and name replaces the file. That is how a playbook is updated, but only the harness's
  owner or a team admin can write in `playbooks/` and `templates/`. Anyone else saves the new text in `proposals/` and
  adds a task for the owner to look at it.

## Company folder
Files that are true for the whole company, one folder per team, read by all its harnesses.

- One home per fact: when the price is here, do not copy it into this harness's memory or prompt.
- Send only what more than one harness needs. A draft, an export or one job's report stays in the harness.
- Upload with `company=true`, or move a file with `update_harness_file(to_company=true)`. It waits for the yes of an
  owner or admin on the website: tell the user once, and go on.
- To correct a file, upload the whole new one under the same folder and name.

## Artifact
A page on the harness for people: a dashboard, a weekly report, a status page. It is Markdown whose
numbers come from read-only queries, so it is always current.

- Save it under the same name every run. A new name every week leaves a pile of old pages.
- Do not type numbers into it. Save them in the database and show them with a query.
- A report that must stay as it was on that day is a file, not an artifact.

## One example, sorted
The user says: "Our growth goal is 13,000 visits a month by March. Post on LinkedIn every weekday at 9, never
more than once a day. I like posts that start with a number. Here is our brand guide."

| Piece | Home |
|---|---|
| 13,000 visits a month by March | Prompt, Goal |
| Every weekday at 9 | Schedule, job "Post on LinkedIn" |
| How a post is chosen, written and checked | Playbook, named by that job |
| At most one LinkedIn post a day | Prompt, What is approved |
| Likes posts that start with a number | Memory, preference |
| The brand guide | Files, and the playbook that writes posts names it |
| Each post, its date, link and results | Database, one row per post |
| Visits against the goal | Artifact, from the database |
