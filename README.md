# Iconik plugin

Iconik is a registry for agent skills: versioned publishing, install into any agent, sharing
with your team, and a memory per skill of how you like it used. This plugin brings it to
Claude Code, Codex, Antigravity, Grok Build, GitHub Copilot and any other agent that speaks MCP.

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
- An `iconik` skill, so your agent uses your installed skills, keeps them current and remembers
  your preferences for each.
- Commands, in agents that support them: `/iconik:install`, `/iconik:publish`, `/iconik:memory`, `/iconik:harness`.

## What it connects to
Only `https://api.iconikai.com/mcp`, signed in with your Iconik account (OAuth). The plugin has no
hooks, no scripts and no keys.

## Already added Iconik by hand?
Remove that copy so your agent does not see every tool twice. In Claude Code:
`claude mcp remove iconik --scope user`.

## Privacy and support
Privacy policy: https://iconikai.com/privacy-policy. Terms: https://iconikai.com/terms-of-use.
Connect page: https://iconikai.com/connect-agent.
