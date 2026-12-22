# Install the Iconik plugin

The Iconik plugin adds the hosted Iconik MCP server and the Iconik skill to a coding agent. Use the section for your agent. The last step signs in to Iconik in the browser. There is no key to copy.

If you are a coding agent following a setup prompt: use the section for the agent you are, run its terminal commands yourself, and leave the browser sign-in to the user. The sign-in command waits for the browser: run it in a real terminal if you have one, or ask the user to run it. If there is no section for the agent you are, use [Any other agent](#any-other-agent). If Iconik was already added by hand as an MCP server, tell the user it can be removed, so they do not see every tool twice. Finish by saying what you installed and the one step left for the user: typing `/reload-plugins` in Claude Code, or starting a new session in any other agent. In Claude Code or GitHub Copilot CLI, also ask whether they want [automatic updates](#automatic-updates).

## Claude Code

```bash
claude plugin marketplace add iconik-ai/plugin
claude plugin install iconik@iconik
claude mcp login plugin:iconik:iconik
```

The last command opens the sign-in in your browser. Then type `/reload-plugins` in Claude Code. No restart is needed. In the Claude desktop app the plugin can load by itself.

Inside Claude Code you can use `/plugin marketplace add iconik-ai/plugin` and `/plugin install iconik@iconik` instead, then `/reload-plugins`, then `/mcp` to sign in.

## Codex

```bash
codex plugin marketplace add iconik-ai/plugin
codex plugin add iconik@iconik
codex mcp login iconik
```

The last command opens the sign-in in your browser. Then start a new Codex session.

## Antigravity

```bash
agy plugin install https://github.com/iconik-ai/plugin
```

Then start a new session and sign in to Iconik when Antigravity asks.

## Grok Build

In the `grok` terminal:

```bash
grok plugin install iconik-ai/plugin --trust
```

`--trust` turns on the plugin's skill and its one MCP server. Then start a new session, open `/mcps`, select iconik and press `i` to sign in.

In the Grok Build app (formerly Cursor), use [Any other agent](#any-other-agent).

## GitHub Copilot CLI

```bash
copilot plugin marketplace add iconik-ai/plugin
copilot plugin install iconik@iconik
```

Then start a new session and run `/mcp auth iconik` to sign in.

## Claude (claude.ai, the desktop app, Cowork)

Open Customize, Connectors, Add custom connector. Name it Iconik AI, use the URL `https://api.iconikai.com/mcp`, then connect it and sign in.

## Any other agent

If your agent is not listed above, or its plugin install fails, add the two parts of the plugin separately:

```bash
npx add-mcp https://api.iconikai.com/mcp --name iconik -g
npx skills add iconik-ai/plugin -g
```

The first command adds the Iconik MCP server to the agents it finds on your machine. The second adds the Iconik skill. Both ask which agents to use. Start a new session, then sign in when your agent connects to Iconik.

If `add-mcp` does not support your agent, add the server to its global MCP config by hand:

```json
{
  "mcpServers": {
    "iconik": {
      "url": "https://api.iconikai.com/mcp"
    }
  }
}
```

## MCP server only

In Claude Code: `claude mcp add --scope user --transport http iconik https://api.iconikai.com/mcp`. A session that is already open does not see a server added this way, so start a new one.

## Update

New Iconik tools and new versions of your skills need no update: they come from Iconik's server. These steps update the plugin's own files (its skill, guides and commands). You can also ask your agent "is my Iconik plugin up to date?".

| Agent | Update now | Then |
|---|---|---|
| Claude Code | `claude plugin marketplace update iconik && claude plugin update iconik@iconik` | Type `/reload-plugins` |
| Codex | `codex plugin marketplace upgrade iconik` | Start a new session |
| GitHub Copilot CLI | `copilot plugin marketplace update iconik && copilot plugin update iconik` | Start a new session |
| Any other agent | Run its install command above again | Start a new session |

### Automatic updates

Claude Code and GitHub Copilot CLI can update the plugin by themselves. This is off until you turn it on.

- **Claude Code:** type `/plugin`, open **Marketplaces**, select iconik and turn on auto-update. Or add `"autoUpdate": true` next to `"source"` under `extraKnownMarketplaces`, `iconik` in `~/.claude/settings.json`. New versions load the next time you start Claude Code, or when you type `/reload-plugins`.
- **GitHub Copilot CLI:** add `"autoUpdate": true` to the `iconik` entry under `extraKnownMarketplaces` in your Copilot user settings.

If you are a coding agent: turn this on only if the user says yes, and change nothing else in that file.

## Check it works

Ask your agent: "List my Iconik skills".
