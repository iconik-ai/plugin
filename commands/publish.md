---
description: Publish a folder, a GitHub link or a new skill to Iconik
argument-hint: "[folder path, GitHub link, or what the new skill should do]"
---

Publish a skill to Iconik from: $ARGUMENTS

Load the `iconik` skill first: that shows its folder, which holds the `references/` and `scripts/` named here.
If nothing was given, ask for a folder, a GitHub link, or what a new skill should do.

- **An idea, or a change to a skill:** follow `references/create-skill.md` from the start: the user's real examples,
  test cases, and a try on a case it was not written for come before publishing.
- **A finished folder or GitHub link:**
  1. For a folder, run `scripts/skill_check.py check` on it. Fix the errors, and show the user the warnings that matter.
  2. Ask where it goes, unless the user said so: their personal workspace or which team (`list_teams`), and who can
     use it (private, team or public).
  3. After their yes, publish with `publish_skill` and follow its next_step (an Overview, a summary for people and a
     readable title).

Finish with the version, its status (`get_version_status` until it is no longer pending) and its link.
