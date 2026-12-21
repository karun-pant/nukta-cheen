"""Interactive loop for reading a paper with a patient tutor."""

from __future__ import annotations

import shlex
import sys

from nukta_cheen.config import DEFAULT_MODELS, load_settings, save_key, save_settings
from nukta_cheen.patterns import summarize_patterns
from nukta_cheen.providers.base import ProviderError
from nukta_cheen.providers.chatgpt import login
from nukta_cheen.providers.registry import get_provider, provider_names
from nukta_cheen.store import (
    Session,
    format_pass_state,
    keep_nugget,
    mark_background,
    open_paper,
    rewind_tutor_turn,
    set_reading_pass,
    update_understanding,
)
from nukta_cheen.tutor import (
    advance_reading,
    answer_question,
    begin_section_check,
    generate_pass1,
    generate_summary,
    review_check_answer,
    review_rebuild,
    review_summary,
)

HELP = """
Commands:
  load <pdf>              Open a paper and say what it is
  /pass1                  Show or draft the opening answer
  /next                   Go to the next reading step
  /pass2                  Move to Pass 2
  /check <section>        Start a guided check after you have read a section
  /pass3 [rebuild]        Move to Pass 3 and review a reconstruction
  /keep <index>           Keep a proposed nugget in the saved understanding
  /summary                Generate the summary again from patterns and the paper
  /feedback <text>        Review the latest summary and update patterns
  /understanding          Show the saved understanding
  /note <text>            Update the saved understanding
  /patterns               Show learned patterns
  /provider [name]        Show or set chatgpt, anthropic, openai, compatible, ollama, fake
  /login                  Sign in with ChatGPT
  /key <kind> ...         Save an API key: openai, anthropic, or compatible <base-url> <key>
  /status                 Show the active provider
  /rewind                 Drop the latest tutor turn
  /quit                   Save and exit
Any other line is a tutor question, or a guided-check answer when a check is waiting.
Questions, opening answers, checks, and proposed nuggets do not change the saved understanding.
Ask to move ahead, or use /next, for the next reading step. A summary is generated only when you ask for one.
""".strip()


def _print(text: str = "") -> None:
    print(text)


def _show_pass1(session: Session) -> None:
    try:
        note = generate_pass1(session)
    except ProviderError as exc:
        _print(str(exc))
        _print("The paper is loaded. Fix the provider, then run /pass1.")
        return
    _print(note)
    _print()
    _print("If prerequisites were listed, say whether you know them, or need help with them first.")
    _print("Got it? Have questions? Or do we move ahead?")


def _show_summary(session: Session) -> None:
    try:
        summary = generate_summary(session)
    except ProviderError as exc:
        _print(str(exc))
        _print("The paper is loaded. Fix the provider, then run /summary.")
        return
    _print(summary)
    _print()
    _print("How should the next summary change? Type feedback, or press Enter to skip.")
    try:
        feedback = input("feedback> ").strip()
    except EOFError:
        feedback = ""
    if feedback:
        review_summary(feedback)
        _print("Patterns updated from that feedback.")


def _handle_command(session: Session | None, line: str) -> tuple[Session | None, bool]:
    parts = shlex.split(line)
    command = parts[0]

    if command == "/quit":
        if session:
            session.save()
        return session, False
    if command == "/help":
        _print(HELP)
        return session, True
    if command == "load":
        if len(parts) < 2:
            _print("Usage: load <pdf>")
            return session, True
        session = open_paper(parts[1])
        _print(f"Loaded {session.paper_id}")
        if session.pass1_note.get("text"):
            _print(f"Resuming at {session.pass_name}.")
            _print(session.pass1_note["text"])
        else:
            _show_pass1(session)
        return session, True
    if command == "/provider":
        settings = load_settings()
        if len(parts) == 1:
            _print(f"Provider: {settings['provider']}  Model: {settings['model'] or '(default)'}")
            _print("Available: " + ", ".join(provider_names()))
            return session, True
        name = parts[1].lower()
        get_provider(name)
        settings["provider"] = name
        settings["model"] = parts[2] if len(parts) > 2 else DEFAULT_MODELS.get(name, "")
        save_settings(settings)
        _print(f"Provider set to {name}.")
        return session, True
    if command == "/login":
        record = login()
        settings = load_settings()
        settings["provider"] = "chatgpt"
        save_settings(settings)
        _print(f"Signed in with ChatGPT as {record.get('email') or record.get('subject')}.")
        return session, True
    if command == "/key":
        if len(parts) < 3:
            _print("Usage: /key openai <key> | /key anthropic <key> | /key compatible <base-url> <key>")
            return session, True
        kind = parts[1].lower()
        if kind == "compatible":
            if len(parts) < 4:
                _print("Usage: /key compatible <base-url> <key>")
                return session, True
            save_key("compatible", parts[3], parts[2])
        else:
            save_key(kind, parts[2])
        _print(f"Saved {kind} key.")
        return session, True
    if command == "/status":
        settings = load_settings()
        provider = get_provider(settings["provider"])
        ready, detail = provider.ready()
        _print(f"Provider: {provider.name}")
        _print(f"Model: {settings['model'] or '(provider default)'}")
        _print(detail if ready else f"Not ready. {detail}")
        if not ready:
            _print("Default: sign in with ChatGPT using /login, set a Claude key with /key anthropic <key>, or open the paper in Cursor or Claude.")
        return session, True

    if session is None:
        _print("Load a paper first: load <pdf>")
        return session, True

    if command == "/pass1":
        if session.pass1_note.get("text"):
            set_reading_pass(session, "pass1")
            _print(session.pass1_note["text"])
            _print()
            _print(format_pass_state(session))
        else:
            _show_pass1(session)
    elif command in {"/next", "/go"}:
        _print(advance_reading(session))
    elif command == "/mark":
        if len(parts) < 3:
            _print("Usage: /mark <item> known|look up|skip")
        else:
            mark_background(session, parts[1], " ".join(parts[2:]))
            _print("Prerequisite note saved.")
    elif command == "/pass2":
        set_reading_pass(session, "pass2")
        _print("Pass 2. Ask a question, or /check <section> after you have read that section.")
    elif command == "/check":
        section = line[len("/check") :].strip()
        if not section:
            _print("Usage: /check <section>")
        else:
            _print(begin_section_check(session, section))
    elif command == "/pass3":
        reconstruction = line[len("/pass3") :].strip()
        set_reading_pass(session, "pass3")
        _print(review_rebuild(session, reconstruction))
        _print("Keep a proposed nugget with /keep <index> only if you want it in the saved understanding.")
    elif command == "/keep":
        if len(parts) < 2:
            _print("Usage: /keep <index>")
        else:
            keep_nugget(session, int(parts[1]))
            _print("Nugget kept in the saved understanding.")
    elif command == "/summary":
        _show_summary(session)
    elif command == "/feedback":
        text = line[len("/feedback") :].strip()
        if not text:
            _print("Usage: /feedback <text>")
        else:
            review_summary(text)
            _print("Patterns updated from that feedback.")
            _print(summarize_patterns())
    elif command == "/understanding":
        _print(session.understanding or "No saved understanding yet.")
    elif command == "/note":
        text = line[len("/note") :].strip()
        update_understanding(session, text)
        _print("Understanding updated.")
    elif command == "/patterns":
        _print(summarize_patterns())
    elif command == "/rewind":
        rewind_tutor_turn(session)
        _print("Latest tutor turn removed.")
    elif session.pass2_mode == "check" and session.check_question and not line.endswith("?"):
        _print(review_check_answer(session, line))
    elif line.lower() in {"go ahead", "ahead", "next", "continue", "go", "move ahead"}:
        _print(advance_reading(session))
    else:
        _print(answer_question(session, line))
    return session, True


def main() -> None:
    _print("Nukta Cheen. Type /help for commands.")
    _print("Default model source is ChatGPT, Claude, or the Cursor/Claude host. Ollama is optional: /provider ollama")
    session: Session | None = None
    while True:
        try:
            line = input("nukta> ").strip()
        except (EOFError, KeyboardInterrupt):
            _print()
            if session:
                session.save()
            break
        if not line:
            continue
        try:
            session, keep_going = _handle_command(session, line)
        except (ProviderError, ValueError, FileNotFoundError) as exc:
            _print(str(exc))
            continue
        if not keep_going:
            break


if __name__ == "__main__":
    sys.exit(main())
