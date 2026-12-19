# Iconik for Claude

Iconik is a registry for agent skills: versioned publishing, install into any agent, sharing
with your team, and a memory per skill of how you like it used. This plugin brings it to Claude.

## What you get
- The Iconik MCP server (`https://api.iconikai.com/mcp`). The first call opens Iconik's sign-in once.
- An `iconik` skill, so Claude uses your installed skills, keeps them current and remembers
  your preferences for each.
- Commands: `/iconik:install`, `/iconik:publish`, `/iconik:memory`, `/iconik:harness`.

## Install
In Claude Code:

```bash
claude plugin marketplace add iconik-ai/iconik-claude-plugin
```

```bash
claude plugin install iconik@iconik
```

In claude.ai: Customize, Plugins, Add marketplace, then `iconik-ai/iconik-claude-plugin`.

If you added the Iconik MCP yourself before (`claude mcp add iconik ...`), remove that copy so
Claude does not see every tool twice: `claude mcp remove iconik --scope user`.

## Privacy and support
Privacy policy: https://iconikai.com/privacy-policy. Terms: https://iconikai.com/terms-of-use.
Docs: https://iconikai.com/mcp.
