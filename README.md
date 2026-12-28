# Iconik plugin

Iconik gives your agents one managed harness: a saved setup that owns an area of work, such as
Growth or Product Development, with its schedule, skills, memory, tools, files, database and tasks. Any connected agent can open it and
pick up where the last one stopped, so a job can start in Claude Code and finish in Codex.

This plugin connects Claude Code, Codex, Antigravity, Grok Build, GitHub Copilot and any other
agent that speaks MCP.

## Set up with a prompt

Paste this into your coding agent:

```text
Set up Iconik in this coding agent using the guide at
https://github.com/iconik-ai/plugin/blob/main/INSTALL.md.
Install the Iconik plugin, then start the Iconik MCP sign-in
so I can approve it in my browser.
```

Or follow [INSTALL.md](INSTALL.md) yourself. Inside Claude Code it is one line, then `/reload-plugins`:

```text
/plugin install iconik --marketplace iconik-ai/plugin
```

## What you get
- The Iconik MCP server (`https://api.iconikai.com/mcp`). You sign in once in the browser, with no key to copy.
- An `iconik` skill, so your agent can:
  - create a skill from your real examples, fix one that gets something wrong, and try it before you publish it
  - find, install and share skills
  - create and run your harnesses, each with a schedule: what must happen, how often, and the playbook that says how
  - improve a skill or harness by testing small edits, when you ask

  It also covers what to keep where, a harness's memory, teams, connectors and machines.
- Commands, in agents that support them: `/iconik:harness`, `/iconik:improve`, `/iconik:install`,
  `/iconik:publish`, and `/iconik:memory` to show or change what a harness has learned about its job.

## Updates
New Iconik tools and new versions of your skills reach your agent without updating anything. For
the plugin's own files, turn on automatic updates in Claude Code or GitHub Copilot CLI, or ask
your agent "is my Iconik plugin up to date?" in any agent: see [Update](INSTALL.md#update).

## What it can do in your name
Every tool runs as you, on what you can already open in Iconik. Tools
that add, change or delete are marked so your agent app can ask you first, and nothing in Iconik
turns its permission prompts off.

| It can | Tools |
|---|---|
| Publish or change your skills, or share them | `publish_skill`, `clone_skill`, `update_skill_from_parent`, `update_skill_listing`, `upload_skill_media`, `share_skill` |
| Send an email | `invite_to_team` (an invite), `share_skill` with a person's address |
| Post where your team reads it | `post_message`, `upload_message_image`, `add_task`, `send_task`, `comment_task`, `post_session_summary` |
| Change a harness, its schedule and its data | `create_harness`, `update_harness`, `update_task_tag`, `update_schedule`, `plan_schedule`, `harness_sql_write`, `save_artifact`, `upload_harness_file`, `save_memory` |
| Send, change or delete in a service you connected | `call_connector_api_write`, `call_connector_api_delete`, `call_connector_tool`. Only for accounts you connected or a teammate shared with you, and only with the tools switched on there. Delete tools start off. |
| Delete in Iconik (cannot be undone) | `delete_skill`, `delete_harness` (a run on a machine only marks things deprecated), `delete_harness_file`, `delete_artifact`, `forget_memory`, `remove_skill_media`, `disconnect_connector` |
| Start a cloud machine, which uses your hours | `start_machine` |
| Let a harness run on your computer, on your Claude plan | `attach_harness_machine`, `run_harness_now`, `pause_harness_machine`. Start itself is yours, on the harness page. |
| Give your agent a command that saves a harness as a skill on your computer | `install_harness` |

It does not move money: Iconik refuses transfers and payouts.

**Your yes comes first for what other people wrote.** A public skill, and each new version of one,
is shown to you before your agent reads its instructions. A teammate's pinned message or task is
shown to you before your agent acts on it. Your own skills, your teams' skills and your own
messages need no extra yes.

**Your own MCP servers.** You can add one to Iconik on the website. Its tools are the server's own,
not Iconik's: you choose which are on, and they run through one tool,
`call_connector_tool`, which is marked as able to change things.

**Websites.** Iconik can keep a list of sites you use (an address and what is allowed there). It has
no tool that opens, reads or clicks on a website. That needs your agent app's own browser feature,
turned on and allowed by you.

## What it connects to
Only `https://api.iconikai.com/mcp`, signed in with your Iconik account (OAuth). The plugin has no
hooks and no keys. It has two scripts in `skills/iconik/scripts/`, which your agent runs. Neither makes a network
call:
- `harness_plan.py` checks the plan of a new harness. It reads and writes the plan's files in one folder.
- `skill_check.py` checks a skill's folder before you publish it, and packs it as a zip. It never runs the skill's
  files.
