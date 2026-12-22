# Nukta Cheen

A patient tutor for technical research papers. It converts a PDF to markdown, answers questions, and keeps the saved understanding separate from those answers.

## Name

Nukta Cheen comes from Hindi/Urdu नुक्ता-चीं / نکتہ چیں. It means a close critic: someone who reads carefully and picks out the fine points. Say it NOOK-tah CHEEN (`cheen` rhymes with `seen`).

## Citation

This project was helped by S. Keshav and Yashar Ganjali, [How to Read a Paper Using AI](https://svr-sk818-web.cl.cam.ac.uk/keshav/images/Reading_Paper_Using_AI.pdf), 3 December 2026.

The paper keeps a three-pass reading method. Nukta Cheen follows that split and explains one step at a time. The first output says what the paper is. Prerequisites are listed only when the reader needs prior knowledge before starting, or when the paper explicitly says so. Later steps wait until the reader asks to move ahead. Pass 2 keeps reader questions and adds a guided check after the reader has read a section. Pass 3 helps the reader rebuild the paper. Proposed notes stay separate from the saved understanding until the reader asks to keep them.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

The license is MIT. See `LICENSE`, `PRIVACY.md`, and `TERMS.md`.

The default is an agentic chat system: ChatGPT, Claude, or the model already running in Cursor or Claude. Ollama is optional.

In Cursor or Claude, use the plugin. The host model answers, so no separate key is required. A marketplace install prepares its own local Python environment on first start. The plugin needs Python 3.11 or newer.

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

Each time a paper is opened, Nukta Cheen says what the paper is. It lists prerequisites only when they are needed before reading, or when the paper explicitly says so, and then asks whether the reader knows them or needs help first. The reader asks to move ahead, or uses `/next`, for the next step: what the paper is about, the validations, what is theorized, examples or code, real-world use cases, and how the paper can be used. Pass 2 keeps ordinary questions and adds `/check` after the reader has read a section. Pass 3 reviews a reconstruction and may propose nuggets. A summary is generated only when the reader asks for one.

- A tutor question is answered from the paper, the saved understanding, the active pass, and the patterns.
- Questions, opening answers, guided checks, and proposed nuggets stay off the saved understanding.
- `/note <text>` is how the understanding changes.
- `/next` moves to the next reading step.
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

This is the default way to read a paper in Cursor or Claude. The plugin lets that host answer with its own model. The plugin folder includes the paper tools.

### Usage

In Cursor, run the `read-paper` command and give it a PDF path.

![Read Paper command with a PDF path](plugin/docs/read-paper-command.png)

The first reply says what the paper is, then asks: Got it? Have questions? Or do we move ahead?

![Opening reply that says what the paper is](plugin/docs/read-paper-opening.png)


Claude Code loads `plugin/.claude-plugin/plugin.json` and `plugin/.mcp.json`. From this repository, run `plugin/scripts/install-claude`, then `/reload-plugins` or start a new session. You can also install it from the repository marketplace:

```text
/plugin install nukta-cheen --marketplace karun-pant/nukta-cheen
```

Ask Claude to read a paper, or run `/nukta-cheen:read-paper`. The plugin uses Claude's own model.

Cursor loads a copy of `plugin/` from `~/.cursor/plugins/local/nukta-cheen/`. Cursor skips a symlink that points outside that folder. Run `plugin/scripts/install-cursor`, then reload the window. Ask Cursor to read a paper, or run the `read-paper` command. The plugin uses Cursor's own model.

Codex loads the root `plugin/plugin.json`. Point its MCP command at `python3` with the argument `plugin/run_mcp.py`. `plugin/mcp.json` is the Cursor server config and uses `${CURSOR_PLUGIN_ROOT}`.

The repository catalogs are `.claude-plugin/marketplace.json` and `.cursor-plugin/marketplace.json`. Both point at `plugin/`.

When a paper is opened, the host should say what the paper is. Prerequisites are listed only when needed before reading, or when the paper explicitly says so. The host waits until the reader asks to move ahead. Later passes keep reader questions, add a guided section check, and save understanding only when the reader asks to keep a note.
