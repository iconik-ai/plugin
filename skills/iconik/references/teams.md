# Teams and sharing

A team is a private group that shares skills, connectors and harnesses. Only members see what is
in it, unless a skill is made public.

| Role | Can do |
|---|---|
| Owner | Everything, including deleting the team and changing any role. One per team. |
| Admin | Invite and remove people, change the sharing of the team's skills. |
| Member | See and install the team's skills, and add skills to the team. |

## Tools
- `list_teams`: the user's teams, with ids, their role and counts. Start here: the other tools
  need the team id.
- `create_team`: a new private team. The user becomes its owner.
- `invite_to_team`: invite people by email, as member or admin. They join only once they accept.
- `list_team_invites`, then `answer_team_invite`: invites waiting for the user.
- `update_team`: name, logo and public page handle (owners and admins).
- `shared_teams_with`: the teams the user shares with one person, by handle.

## Putting a skill in a team
- **New skill**: `publish_skill` with the team's id. Ask first whether it goes to the user's
  personal workspace or a team.
- **Existing skill**: `share_skill` with visibility `team` and the team's id.
- **A few people only**: `share_skill` with visibility `private` and `people` (email, and role
  `use` or `edit`). The list replaces the old one, so include everyone who should keep access.
- **Everyone**: visibility `public`. Anyone can then find and install it. Confirm this in plain
  words before doing it.

## Examples
- "Set up a team for marketing and add Ana": `create_team`, confirm Ana's email and role, then
  `invite_to_team`. Tell the user Ana has to accept the email first.
- "Share my release-notes skill with the team": `list_my_skills` for its id, `list_teams` (ask
  which one if there are several), then `share_skill`.
- "Do I have any invites?": `list_team_invites`, show who invited them and the role, and call
  `answer_team_invite` only with the user's answer.

## Ask first
Inviting people, answering an invite, and changing who can see a skill all affect other people.
Do them only when the user says so, with the exact names, emails and team.
