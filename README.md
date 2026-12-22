# Iconik plugin

Iconik gives your agents one managed harness: a saved setup for a job you do again and again,
with its skills, memory, tools, files, database and tasks. Any connected agent can open it and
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
- An `iconik` skill, so your agent can create and run your harnesses, and find, install and publish
  skills. It has a guide for harnesses, memory, teams, connectors and machines.
- Commands, in agents that support them: `/iconik:harness`, `/iconik:install`, `/iconik:publish`, `/iconik:memory`.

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
| Post where your team reads it | `post_message`, `add_task`, `send_task`, `comment_task`, `post_session_summary` |
| Change a harness and its data | `create_harness`, `update_harness`, `harness_sql_write`, `save_artifact`, `upload_harness_file`, `save_memory` |
| Send, change or delete in a service you connected | `call_connector_api_write`, `call_connector_api_delete`, `call_connector_tool`. Only for accounts you connected or a teammate shared with you, and only with the tools switched on there. Delete tools start off. |
| Delete in Iconik (cannot be undone) | `delete_skill`, `delete_harness`, `delete_harness_file`, `delete_artifact`, `forget_memory`, `remove_skill_media`, `disconnect_connector` |
| Start a cloud machine, which uses your hours | `start_machine` |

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
hooks, no scripts and no keys.
