---
description: Find an Iconik skill for a job and install it
argument-hint: "[what the skill should do, or a skill id]"
---

Find and install an Iconik skill for: $ARGUMENTS

If that is a skill id (sk_...) or a name like @owner/slug, call the iconik `install_skill` tool
with it. Otherwise look in the user's library first (`list_my_skills`), then `search_skills`
and `explore_skills`. Show the best two or three matches with one line each and install the one
the user picks. Then say how to use it.
