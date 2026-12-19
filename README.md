# Iconik plugin for Claude

Iconik's Claude plugin and the marketplace that lists it. Install it in Claude Code with
`/plugin marketplace add iconik-ai/iconik-claude-plugin`, then `/plugin install iconik@iconik`.

| Path | What |
|---|---|
| `.claude-plugin/marketplace.json` | The `iconik` marketplace, listing the one plugin, `iconik` (install `iconik@iconik`). |
| `iconik/.claude-plugin/plugin.json` | Manifest. `name` "iconik" is permanent; raise `version` on every release. |
| `iconik/.mcp.json` | The Iconik MCP server (production URL). No keys: users sign in through OAuth. |
| `iconik/skills/iconik/SKILL.md` | When and how Claude uses Iconik. |
| `iconik/skills/iconik/references/ICONIK.md` | Generated from `ICONIK_MD` in `iconik_core/skillpack/delivery.py`. Never edit by hand. |
| `iconik/skills/iconik/references/memory.md`, `harness.md` | Memory and harnesses explained, with examples. The harness rules themselves come from `get_harness` (`harnesses/prompts.py`). |
| `iconik/commands/` | `/iconik:install`, `/iconik:publish`, `/iconik:memory`, `/iconik:harness`. |

Invariants:
- `references/ICONIK.md` equals `ICONIK_MD`. After changing it, run
  `cd backend && uv run python -I scripts/build_claude_plugin.py`. `test_claude_plugin` fails
  until you do.
- Marketplace entry name equals the manifest name. No top-level `bin/` (it blocks claude.ai and
  Cowork installs). No keys or tokens in any file: every installer gets every file.
- Tool names in the skill and commands are the MCP server's own (`iconik_api/mcp/server.py`).
- User-facing copy rules apply: no em dash, no infra vendor names.
- Validate before release: `claude plugin validate plugins/claude` and
  `claude plugin validate plugins/claude/iconik`.
- Release: raise `version` in plugin.json, commit, then `make plugin-publish`. It validates, then
  pushes the committed folder to `iconik-ai/iconik-claude-plugin` as one commit authored by
  Iconik (never a person), on top of the repo's main. Never `git subtree push` it: that
  carries personal authors.
