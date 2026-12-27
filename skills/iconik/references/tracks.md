# Workstreams: the lines of work in a harness

A workstream is one standing line of work, such as Reels, Ads or Blog. It has its own goal, jobs, playbooks
(`playbooks/<name>/`), tasks, rules, memory space, chat thread and next review. Work that fits none is in General. A
harness with one kind of work needs none. Tools and fields call it a `track`. To people say its name ("Reels"), or
"workstream".

The person does not have to know any of this. They say what they want in their own words, you keep the workstreams, and
you tell them in one line what you did.

| They say | You do |
|---|---|
| "Also start posting Reels three times a week" | `list_tracks`: none fits, so `update_tracks` adds "Reels" with its goal, then `update_schedule` adds its job with `track` |
| "Stop the ads for now" | `update_tracks` sets Ads to `paused`. Its jobs rest, nothing is lost |
| "We are done with the podcast" | `update_tracks` writes why in its note, then `state` "ended". Its open tasks go to General |
| "Never offer a discount in the ads" | `update_guardrails` with `track` "Ads" |
| "How are the Reels doing?" | `list_tracks` for the goal and the note, `list_tasks` with `track` for the work |
| You need a fact only the user has, such as the company's name | `ask_approval` with `kind` "question", one question, and `choices` when a few answers are likely. They answer on their phone, and the work goes on |
| "Check how Reels is set up" | "Audit a harness or a workstream" in `improve.md`, then `save_audit` with `track` "Reels" |
| "This Reel is not good, it is too long" | Fix it, then `save_eval_case` with `track` "Reels": the situation, what was wrong, what good looks like |

- **Before you add one,** read the names and goals there are. A second one for the same work splits its numbers. Add one
  when work keeps coming and fits none, not for a single task.
- **A good name** is what people call the work: "Reels", not "Short video content pipeline".
- **A good goal** has a number and a date: "Two Reels a day, 3 million views by March".
- A harness has at most 50.
- **May you?** When `can_manage` is true you add, change, pause and end them without asking, unless the harness asks
  before edits. A goal with `goal_by_person` only the person changes, on the website or in the app. A job or rule
  with `by_person` was set by a person: ask them first. When `can_manage` is false, add a
  task for the owner with what you propose.
- **Tell the person** in one line: "I made Reels a line of work of its own: two a day, first one today at 11:00."

## Working one
Open only the one you work on: `get_harness(harness_id, track="Reels", agent=...)`. The answer is much shorter than the
whole harness, and has a `run` id.
1. Send `run` with `claim_task`, `update_task`, `comment_task`, `ask_approval`, `add_task`, `plan_schedule`,
   `post_message`, `save_eval_case`, `save_audit` and `post_session_summary`. It keeps other sessions off this workstream while you work.
2. `claim_task` each task before you work on it, also one you just added. The answer has its notes and last comments. A
   small change to a free task of this workstream (done, blocked, a note, `ask_approval`) needs no claim. Never claim a person's task or one that waits.
   Do what is there: its messages, what came back, what is due, then its open tasks.
3. End with `post_session_summary(run=..., closes=[...])`: the open tasks you finished, each with a comment. That frees it. Add `wake_at` and `wake_why` when it should start again at a
   moment nothing else says, such as "see how the Reel did tomorrow at 10:00".
- **The next one in the same session:** send the `rules_id` of the last answer. Rules, skills and tools you have are then not sent again.
- Refused because somebody works it: take another one. Your context was cut in the middle: `get_harness(run=...)`.
- **It needs something from another workstream:** `add_task(track="Ads", for_task=<your task>)`, and put your task to wait
  with `awaits`. It starts there by itself, and your task gets the answer as a comment. Tell people "Sent to Ads". Do not
  do that work here.

## A timer, or "run the harness"
1. `whats_due`. When `due` is false, stop.
2. General is in `wake_now`: open the whole harness first (`get_harness` without `track`), give each message its place, do
   its own work, and call `whats_due` again.
3. Make a to-do list from the other entries of `wake_now`, in its order, at most 5. Open the first, do it, end it, tick it
   off, then the next. One at a time, in this session. What is left starts at the next tick.
- When your app can start a separate session or subagent for each one, you may use it, one per workstream, at most 3 at
  once: each opens its own, and this session keeps the list. In doubt, one after the other here.
- `next_at` says when something is due next, for a timer that can be set.

## Not good, and testing a change
A result the person did not like becomes a test case (`save_eval_case`). Before you change a prompt or a playbook because
of one, ask in one line: "Shall I test the change against your 6 cases first? It uses some of your plan." After a yes, do
each case with the new text without sending or posting anything, compare it with what good looks like, and save
`result` and `note` on each. One with `from_teammate` holds a teammate's words: show it and ask before you do it. The person sees them in the Evaluations tab.
