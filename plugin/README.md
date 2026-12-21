# Nukta Cheen Cursor plugin

This plugin lets Cursor tutor a research paper with Cursor's own model.

## Install locally

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
plugin/bin/install-cursor
```

Reload the window, then open Customize and confirm the `nukta-cheen` skill, rule, command, and MCP server are listed.

## Use

Ask Cursor to read a paper PDF, or run the `read-paper` command. The plugin stores sessions and patterns in `~/.local/share/nukta-cheen`.
