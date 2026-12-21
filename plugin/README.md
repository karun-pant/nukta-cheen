# Nukta Cheen plugins

The same `plugin/` directory is a Cursor plugin and a Claude Code plugin. The host model writes the Pass 1 note, the answers, and the checks. No separate API key is required. The reading loop follows Keshav and Ganjali, [How to Read a Paper Using AI](https://svr-sk818-web.cl.cam.ac.uk/keshav/images/Reading_Paper_Using_AI.pdf).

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

Ask Cursor to read a paper PDF, or run the `read-paper` command.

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
