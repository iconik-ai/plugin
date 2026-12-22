---
description: Publish a folder, a GitHub link or a new skill to Iconik
argument-hint: "[folder path, GitHub link, or what the new skill should do]"
---

Publish a skill to Iconik from: $ARGUMENTS

1. If nothing was given, ask the user for a folder, a GitHub link, or what a new skill should do.
2. If the user belongs to any team (`list_teams`), ask whether it goes to their personal
   workspace or which team.
3. Publish with the iconik `publish_skill` tool and follow its next_step (an Overview, a summary
   for people and a readable title).
4. Report the version, its status (`get_version_status` if it is still pending) and its link.
