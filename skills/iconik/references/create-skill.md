# Create or change a skill

A skill is a folder of instructions that lets any agent do one kind of work the way the user wants it. Good
ones come from real examples and from being tried before they are published, not from careful wording alone.

- **A new skill:** steps 1 to 7.
- **Something wrong in a skill the user has:** "Fix a skill" at the end.
- **"Make it better", with proof:** `improve.md`.

## 1. Look first
- `list_my_skills` (also those they wrote and never installed): does the user have one for this? Change that one.
- `search_skills` and `explore_skills`: does a public one do it? Show the best one or two. The user may prefer it.

## 2. Collect real examples
Ask in one message, and ask for the files themselves, not a description:
- 2 to 5 past cases: what came in, and what the user really produced from it.
- What must always happen, and what must never happen.
- Who will use it: only the user, a team, or everyone.

**Hold one case back.** Do not use it while you write: it shows whether the skill works on something new. With no
past case, do one together and let the user correct the result. The corrected result is the example.

**Real customer data is replaced before it is saved.** Invent the names, emails, phone numbers, addresses and
account numbers. Keep what makes the case hard, such as a date format. Everyone who gets the skill gets its cases, so
for a team or the public, change the amounts too and have the user read the cases first.

## 3. Decide what goes where
| Home | What |
|---|---|
| `SKILL.md` | When to use it, the steps, the rules with their reason, how to check the result, when to ask |
| `references/` | Details that only some runs need. SKILL.md says when to open each file |
| `scripts/` | Work that must be exact or is the same every time: sums, dates, reading a file format |
| `templates/` or `assets/` | Files the result is made from |
| `evals/` | The examples, as test cases |

| Never in a skill | Where instead |
|---|---|
| Business records and numbers that change | The user's own files, or a harness's database |
| A fact from this one task, such as last month's total | Nowhere |
| What one user prefers or decided for a job | That job's harness memory, with `save_memory` |
| A lasting rule about how the skill works | The skill itself, as a new version ("Fix a skill") |
| Keys, passwords, personal data | Nowhere. Name the variable or service the skill needs |

## 4. Write it
- **Description:** the only part an agent sees when it chooses a skill. Say what it does, then "Use when" with the
  words the user types, also ones that do not name the skill, then what it is not for. At most 1024 characters.
- **Body:** as short as it can be, well under 200 lines. Leave out what every agent knows. Write the general rule,
  not the answer to one example, and say what to do when something is missing or unclear.

```markdown
---
name: invoice-check
description: >-
  Checks supplier invoices against our orders and lists what does not match. Use when the user says "check this
  invoice" or "is this bill right", or adds a supplier PDF. Not for writing invoices to customers.
---
```

## 5. Keep the examples as test cases
In `evals/evals.json`, with their files in `evals/files/`. Score with facts someone can check, not "looks good".
```json
{"skill_name": "invoice-check", "evals": [{
  "id": "day-before-month", "held_back": true, "prompt": "Check this invoice.", "files": ["evals/files/invoice-2.txt"],
  "expected_output": "One problem: the price of line 2 is 12.00, the order says 11.50.",
  "assertions": ["Reads 03/04/2027 as 3 April", "Names line 2 and both prices", "Reports nothing else"]}]}
```

## 6. Try it
1. Run every script on a real file and compare with the known answer. A script that only starts is not tested.
2. Give the held-back case to a fresh agent: the skill's folder, the request and its files. Nothing from this chat, and
   not the expected result (take that case out of its copy). If the app cannot start one, do it yourself from the
   written text alone, and say so.
3. Compare with what the user really produced, point by point. Fix the rule behind each difference, then try again.
4. `python3 scripts/skill_check.py check <folder>` (in this skill's folder). Fix the errors, think about the warnings.

## 7. Show it, ask, publish
Show the user the held-back result next to their own, and what still differs. Ask where it goes (personal, or which
team from `list_teams`) and who can use it (private, team or public). **Publish only after their yes.**
1. `python3 scripts/skill_check.py zip <folder> --out <file>.zip`. Then `publish_skill` with upload_zip=true, run the
   command it returns, and call it again with the upload_id, title, summary, visibility, and team_id or workspace.
2. `get_version_status` until it is live. If the safety scan refuses it, the answer may not name the line. Look for
   text that asks an agent to hide something or to act with no yes, a download that is run straight away, text run as
   code, and hidden characters or comments.
3. Save an Overview with `update_skill_listing`: what it does and for whom, how it works, two or three example requests.

## Fix a skill
1. **Find it:** `list_my_skills` (installed false: they wrote it and never installed it), then `search_skills` with
   yours=true, then without it for a team's. A harness has its own copy of a skill: `get_harness` gives its id. If
   more than one fits, ask.
2. **Get every file** with `get_skill`, into a temporary folder, never the installed copy. Leave out ICONIK.md and the
   "Managed by Iconik" line: Iconik adds them. If `can_edit` is false it is someone else's: offer `clone_skill`, a private
   copy under a new name, and fix that. If several harnesses use it, ask: change it for all of them, or only for one?
3. **See it go wrong** on the user's example. No example: ask for one.
4. **Fix the text and the script together.** Look for the same rule in every file, or the two will disagree.
5. **Run it** on that example and on an older case, then add the example to `evals/` (step 2's rule on real data holds).
6. **Show and ask.** What changed in a line or two, and the result before and after. "Fix it" is not a yes to
   publish: everyone who has the skill gets the new version.
7. **Publish** with `publish_skill`: skill_id, every file (or the zip, as in step 7) and a changelog that says what is
   different for the user. The title, place and visibility stay. Check it is live with `get_version_status`.
8. **Refresh the local copy** in the user's skills folder with the new files (`get_skill`). Leave any file the
   user added there themselves in place.
