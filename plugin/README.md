# Nukta Cheen plugins

Nukta Cheen comes from Hindi/Urdu नुक्ता-चीं / نکتہ چیں. It means a close critic: someone who reads carefully and picks out the fine points. Say it NOOK-tah CHEEN (`cheen` rhymes with `seen`).

This folder is the Cursor plugin and the Claude plugin. The host model writes the answers and the checks. No separate API key is required. The reading loop keeps three passes and explains one step at a time. The first output says what the paper is. Prerequisites are listed only when needed before reading, or when the paper explicitly says so.

The plugin needs Python 3.11 or newer, with `python3` on the PATH. The first start prepares a local environment in `~/.local/share/nukta-cheen` and downloads the PDF and MCP packages from PyPI. Later starts reuse that environment. Sessions and patterns stay in the same folder. The plugin does not send paper text to a Nukta Cheen server. See `PRIVACY.md` and `TERMS.md`.

## Cursor

Install the plugin from the Cursor marketplace, or from this repository after a local copy:

```bash
python3 plugin/scripts/install-cursor
```

Reload the window, then open Customize and confirm the `nukta-cheen` skill, rule, command, and MCP server are listed.

Ask Cursor to read a paper PDF, or run the `read-paper` command. Give it a PDF path.

![Read Paper command with a PDF path](docs/read-paper-command.png)

The first reply says what the paper is, then asks: Got it? Have questions? Or do we move ahead?

![Opening reply that says what the paper is](docs/read-paper-opening.png)

## Claude

Install the plugin from the Claude directory, or add this repository as a marketplace:

```text
/plugin install nukta-cheen --marketplace karun-pant/nukta-cheen
```

For a local copy:

```bash
python3 plugin/scripts/install-claude
```

Claude Code loads `~/.claude/skills/nukta-cheen` on the next session as `nukta-cheen@skills-dir`. In a running session, use `/reload-plugins`.

Ask Claude to read a paper PDF, or run `/nukta-cheen:read-paper`.

To load the plugin from this repository for one session:

```bash
claude --plugin-dir ./plugin
```

The paper tools run in Claude Code, and in a Cowork session on your computer. Chat on claude.ai can load the skill and the command. The local paper tools run where Claude can start a local server.
