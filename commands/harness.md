---
description: Open an Iconik harness and carry on its work, or create one
argument-hint: "[harness name, or the area it should own]"
---

Iconik harness: $ARGUMENTS

Load the `iconik` skill first: that shows its folder, which holds the `references/` and `scripts/` named here.
Do not search the disk for them.

Look for the harness with `list_harnesses` (ask if more than one fits).
- **It exists:** a timer started you and nobody is there: call `whats_due` first, and stop when `due` is false. Else
  open what `wake_now` names, as `references/tracks.md` says. A person asked, and it is for one workstream: call
  `get_harness` with its `track`. Otherwise call `get_harness` and follow its system_prompt, then its harness_prompt. `plan_schedule` says what
  is due. When the work is done, post what this session did with `post_session_summary`.
- **It does not, or the user asked for a new one:** follow `references/create-harness.md`, also when a
  harness turns out to own the area already. Build or change nothing before the user has seen the plan and
  said yes.
