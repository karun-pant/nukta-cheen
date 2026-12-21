# Nukta Cheen plugins

Nukta Cheen comes from Hindi/Urdu नुक्ता-चीं / نکتہ چیں. It means a close critic: someone who reads carefully and picks out the fine points. Say it NOOK-tah CHEEN (`cheen` rhymes with `seen`).

The same `plugin/` directory is a Cursor plugin and a Claude Code plugin. The host model writes the answers and the checks. No separate API key is required. The reading loop keeps three passes and explains one step at a time. The first output says what the paper is. Prerequisites are listed only when needed before reading, or when the paper explicitly says so.

Sessions and patterns are stored in `~/.local/share/nukta-cheen`.

## Cursor

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
plugin/bin/install-cursor
```

Reload the window, then open Customize and confirm the `nukta-cheen` skill, rule, command, and MCP server are listed.

Ask Cursor to read a paper PDF, or run the `read-paper` command. Give it a PDF path or an arXiv PDF link.

![Read Paper command with an arXiv PDF link](docs/read-paper-command.png)

The first reply says what the paper is, then asks: Got it? Have questions? Or do we move ahead?

![Opening reply that says what the paper is](docs/read-paper-opening.png)

## Claude Code

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
plugin/bin/install-claude
```

Claude Code loads `~/.claude/skills/nukta-cheen` on the next session as `nukta-cheen@skills-dir`. In a running session, use `/reload-plugins`.

Ask Claude to read a paper PDF, or run `/nukta-cheen:read-paper`.

After this repository is on GitHub, Claude Code can also install it from the marketplace:

```text
/plugin install nukta-cheen --marketplace karun-pant/nukta-cheen
```

To load the plugin from this repository for one session:

```bash
claude --plugin-dir ./plugin
```
