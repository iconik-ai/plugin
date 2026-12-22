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
the plugin's own files, your agent checks once per session and offers the update. In Claude Code
and GitHub Copilot CLI you can turn on automatic updates: see [Update](INSTALL.md#update).

## What it connects to
Only `https://api.iconikai.com/mcp`, signed in with your Iconik account (OAuth). The plugin has no
hooks, no scripts and no keys.
