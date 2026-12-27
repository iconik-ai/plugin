# Improve a skill or a harness

**Only when the user asks for it.** It takes many agent runs on the user's own account and it changes
something they rely on. If you notice a problem during other work, say so in one line and offer this. Do
not start it yourself, and never as part of a scheduled run.

The loop treats the text like something you train: run it, see what fails, make a few small edits, and keep
them only when the score on cases you did not tune on goes up. It follows SkillOpt
(https://arxiv.org/abs/2605.23904), which found that small tested edits beat rewriting, and that a good skill
needs very few of them: 1 to 4 kept edits in each of its tests.

One wrong fact, a typo or a changed link needs none of this: follow "Fix a skill" in `create-skill.md`. In a
harness, change the one line in the playbook or prompt, show the user, and save it after their yes.

## Audit a harness or a workstream
A look at the setup, without test runs. `get_harness` says when the last one was and with which model
(`last_audit`), and `audit_due` names what nobody checked for 90 days. A newer model often sees what an older
one wrote badly. Offer it in one sentence, and start after the user's yes. For one workstream, open it with
`track`.
1. Read the prompt, the playbooks, the jobs, the guardrails and `list_eval_cases`.
2. Compare them with what happened: `list_activity` (missed jobs, blocked tasks, rejected approvals) and the
   last session summaries.
3. Look for: a rule nobody follows or that is said twice, a job that brings nothing, a playbook that no longer
   fits, a goal without a number, steps a newer model does not need.
4. Show the user at most five changes, one line each. Make the ones they agree to.
5. `save_audit` with what you found and changed, and the model you are. With `track` for one workstream.

Trying a new text against cases is the loop below, and needs its own yes.

## 1. Agree on the target
Ask the user what goes wrong or what should be better, with one or two real examples. Then:
- **Skill:** get every file (`get_skill`, or the local folder). If the user may not edit it, offer
  `clone_skill`.
- **Harness:** `get_harness`, then its playbooks. The evidence is already there: session summaries,
  blocked and missed tasks, corrections saved in memory.

Keep an untouched copy of the current version. It is what you compare with, and the way back.

## 2. Collect cases
A case is a realistic request, any files it needs, and how to score the result. Take them from real use.

| Group | Share | Used for |
|---|---|---|
| Practice | about half | Finding out what fails. You may read these results closely |
| Gate | about a third | Deciding whether an edit stays. Never write an edit for one of these |
| Final | the rest | Run once at the end, for an honest score |

- Aim for 10 or more. With fewer than 6 the score is mostly luck: make the edit, show it to the user, and
  say it was not measured.
- Score with a script or an exact check where you can: the file opens, the total is right, the row exists.
  For taste, show the user both results in random order and let them pick without saying which is new.
- For a skill, keep the cases in its `evals/` folder. For a harness, in its files under `evals/`.

## 3. Say what it costs
Runs = cases x repeats x versions. Ten cases, 3 repeats and 3 versions is about 90 runs. Tell the user the
number, agree on a limit, and stop when it is reached.

## 4. Run the current version
Give each case to a fresh agent that has the skill and the request and nothing from this conversation. Keep
the model, agent app and settings the same in every round, or you measure those instead. Run each case 3
times, because one run can pass or fail by chance.

## 5. Find what repeats
Read the runs that failed and the runs that worked separately. Look at what the agent did, not only at the
answer. One failure is an anecdote. The same mistake in two or more runs is a pattern.

| Pattern | Usual edit |
|---|---|
| The skill was not picked up | Its description |
| It does not say what to do | Add it, with the reason |
| It says it, but agents skip it | Move it up, shorten it, or remove what competes with it |
| Agents write the same helper every time | Add a script |
| It says something wrong or old | Correct it |
| The case itself is wrong | Fix the case, not the skill |

From the runs that worked, note what must not be lost.

## 6. Make a few small edits
At most 4 in the first round and 2 in later rounds. Choose those that fix the most failures.
- Each edit adds, replaces or deletes one passage. No rewrites: they lose rules that were working, and you
  cannot tell which change helped.
- Write the general rule, never the answer to a case. "Check the sheet names before reading a range" helps
  everywhere; "use Sheet2" helps once.
- Deleting counts. The best skills in the study stayed under 2,000 tokens.
- Read the list of rejected edits first, so you do not try one again.

## 7. Let the gate decide
Run the gate cases with the new version.
- **Higher score:** keep it. This is now the current version.
- **Same or lower:** go back, and write the edit down as rejected, with the scores and your best guess why.

A tie is a no, because text that does not help still costs every reader time. When the scores of repeated runs
overlap, call it "no clear change", not a win.

## 8. Look back every second round
Run the same cases with the version from two rounds ago and the current one, and sort them: got better, got
worse, still failing, still fine. Fix what got worse first. Small edits can each look good and still pull the
skill in a bad direction together. In the study, dropping this step and its notes caused the largest loss of
all the parts they tested (on the spreadsheet tasks).

## 9. Stop
Stop when the user is happy, after 2 rounds in a row with nothing kept, or at the agreed limit. Then run the
final cases once, with the first and the last version.

## 10. Publish it
Show the user the edits, the scores before and after, and what still fails. After their yes:
- **Skill:** `publish_skill` with every file. The changelog says what changed and the scores.
- **Harness:** first save the current prompt as a file, such as `setup/prompt-2027-01-31.md`, because an update
  replaces it and there is no history. Then `update_harness` for the prompt, and upload changed playbooks with
  the same folder and name. Both are for the harness's owner or a team admin: for anyone else, save the new text in
  `proposals/` and add a task for the owner. Look at the next real runs, and go back if they are worse.

Keep the log with the cases, as `evals/log.md`: each round, what was tried, kept or rejected, and the scores.
The next person to improve it starts there.

## Harness cases must not touch the real world
A harness can post, send and write. While testing:
- Copy the data a job needs into files, and give the agent those instead of the live tools.
- Turn the writing tools off, or have the agent write down each call it would make. Score that list.
- Never run a case against the harness's own database.

A skill inside a harness may be used by other harnesses too (`get_harness` shows it). Ask before changing it for
all of them.
