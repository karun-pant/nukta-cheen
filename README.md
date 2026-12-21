# Nukta Cheen

A patient tutor for technical research papers. It converts a PDF to markdown, answers questions, and keeps the saved understanding separate from those answers.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

The default is an agentic chat system: ChatGPT, Claude, or the model already running in Cursor or Claude. Ollama is optional.

In Cursor or Claude, use the plugin. The host model answers, so no separate key is required.

For the REPL, sign in with ChatGPT:

```text
/login
```

Or use a Claude or OpenAI key:

```bash
export ANTHROPIC_API_KEY=...
export OPENAI_API_KEY=...
```

Save a key in the REPL with `/key anthropic <key>` or `/key openai <key>`.

Ollama remains available with `/provider ollama`. If you use it, start the server with a large context:

```bash
ollama pull qwen3-vl:8b
OLLAMA_CONTEXT_LENGTH=64000 ollama serve
```

Xberg converts the PDF to markdown. Formula text can still be imperfect when the PDF does not store equations as readable text.

## REPL

```bash
nukta-cheen
```

```text
load papers/example.pdf
```

Each time a paper is opened, Nukta Cheen builds a summary from the paper and the current patterns, then asks how the next summary should change. That feedback updates the patterns.

- A tutor question is answered from the paper, the saved understanding, and the patterns.
- The question and the summary stay off the saved understanding.
- `/note <text>` is how the understanding changes.
- `/summary` generates the summary again.
- `/feedback <text>` records a summary review.
- `/patterns` shows the learned preferences.
- `/rewind` drops the latest tutor turn.
- `/provider anthropic` or `/provider chatgpt` switches the model source.
- `/provider ollama` is optional.
- `/quit` saves the session.

Sessions and patterns are stored in `./data` unless `NUKTA_DATA_DIR` is set. Credentials stay in `~/.config/nukta-cheen/`.

## Agent plugin

This is the default way to read a paper in Cursor or Claude. The plugin lets that host answer with its own model. Install this package first, then point the host at `plugin/`.

Claude Code loads `plugin/.claude-plugin/plugin.json` and `plugin/.mcp.json`. Run `plugin/bin/install-claude`, then `/reload-plugins` or start a new session. Ask Claude to read a paper, or run `/nukta-cheen:read-paper`. The plugin uses Claude's own model.

Cursor loads a copy of `plugin/` from `~/.cursor/plugins/local/nukta-cheen/`. Cursor skips a symlink that points outside that folder. Run `plugin/bin/install-cursor`, then reload the window. Ask Cursor to read a paper, or run the `read-paper` command. The plugin uses Cursor's own model.

Codex loads the root `plugin/plugin.json`. Point its MCP command at `plugin/bin/run-mcp`. `plugin/mcp.json` is the Cursor server config and uses `${CURSOR_PLUGIN_ROOT}`.

When a paper is opened, the host should summarize it from the paper and the patterns, save that summary, ask for feedback, and record the feedback so the next summary can change.
