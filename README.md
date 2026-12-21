# Nukta Cheen

A patient tutor for technical research papers. It converts a PDF to markdown, answers questions, and keeps the saved understanding separate from those answers.

## Citation

This project was helped by S. Keshav and Yashar Ganjali, [How to Read a Paper Using AI](https://svr-sk818-web.cl.cam.ac.uk/keshav/images/Reading_Paper_Using_AI.pdf), 3 December 2026.

The paper keeps a three-pass reading method and splits the work with AI: the reader checks what AI produces, and AI helps fetch the background needed to read the paper. Nukta Cheen follows that split. Pass 1 gathers background and a first judgment for the reader to check. Pass 2 keeps reader questions and adds a guided check after the reader has read a section. Pass 3 helps the reader rebuild the paper. Proposed notes stay separate from the saved understanding until the reader asks to keep them.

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

Each time a paper is opened, Nukta Cheen starts Pass 1: a note the reader can check, covering background, context, and the five Cs. The reader marks background, then continues to Pass 2 or stops. Pass 2 keeps ordinary questions and adds `/check` after the reader has read a section. Pass 3 reviews a reconstruction and may propose nuggets.

- A tutor question is answered from the paper, the saved understanding, the active pass, and the patterns.
- Questions, Pass 1 notes, guided checks, and proposed nuggets stay off the saved understanding.
- `/note <text>` is how the understanding changes.
- `/mark <item> known|look up|skip` records a Pass 1 background mark.
- `/pass2` and `/pass3` move between passes.
- `/check <section>` starts a guided check.
- `/keep <index>` keeps a proposed nugget.
- `/summary` generates a summary. `/feedback <text>` records a summary review.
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

When a paper is opened, the host should draft a Pass 1 note, save it, and ask the reader to check it. Later passes keep reader questions, add a guided section check, and save understanding only when the reader asks to keep a note.
