"""MCP tools so a host agent can tutor with its own model."""

from __future__ import annotations

from mcp.server import MCPServer

from nukta_cheen.patterns import apply_feedback, observe_question, preferred_style, remember_summary_style, summarize_patterns
from nukta_cheen.prompt import reading_context, walk_messages
from nukta_cheen.store import (
    active_session,
    advance_section_check as advance_check,
    advance_walk_step,
    append_tutor_turn,
    current_walk_step,
    format_pass_state,
    keep_nugget as keep_saved_nugget,
    mark_background as mark_saved_background,
    open_paper,
    paper_excerpt,
    propose_nugget as propose_saved_nugget,
    save_pass1_note as save_saved_pass1_note,
    save_summary,
    set_reading_pass as set_saved_pass,
    start_section_check as start_saved_check,
    update_understanding,
)

mcp = MCPServer("nukta_cheen")


def _session_guard(session, understanding_before: str, action: str) -> None:
    if session.understanding != understanding_before:
        raise RuntimeError(f"{action} must leave understanding unchanged.")


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def load_paper(path: str) -> str:
    """Convert a PDF and open or resume its reading session. Does not change saved understanding."""
    session = open_paper(path)
    if session.pass1_note.get("text"):
        step = current_walk_step(session) or "the step-by-step walk is complete"
        opening = (
            f"Resume at {session.pass_name}. Current reading step: {step}. "
            "Use the saved opening answer. An opening answer is not saved understanding."
        )
    else:
        opening = (
            "Start the reading. Answer only: What is this paper? "
            "A prerequisite is prior knowledge needed before reading, not the paper's topic. "
            "List prerequisites only if they are needed, or if the paper explicitly says so. "
            "If you list them, give each one a concise explainer and ask whether the reader knows them, "
            "or needs help with them first. If none are needed, do not invent a list. "
            "Save that opening with save_pass1_note. "
            "End with: Got it? Have questions? Or do we move ahead? "
            "Leave the next step unnamed, and leave the reading process unexplained. "
            "Wait until the reader asks to move ahead. "
            "An opening answer is not saved understanding."
        )
    return (
        f"Loaded {session.paper_id}.\n"
        + opening
        + "\n\n"
        + walk_messages(session)[1]["content"]
        + "\n\n"
        + reading_context(session)
    )


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def get_reading_context(section: str = "") -> str:
    """Return paper text or one section, plus saved understanding, patterns, pass state, and recent tutor turns."""
    session = active_session()
    excerpt = paper_excerpt(session, section)
    recent = session.tutor_thread[-6:]
    recent_text = "\n".join(f"{item['role']}: {item['content']}" for item in recent) or "No tutor turns yet."
    summary = session.summary or "No summary generated yet."
    return "\n\n".join(
        [
            reading_context(session, excerpt),
            "<summary>\n" + summary + "\n</summary>",
            "<recent_tutor_turns>\n" + recent_text + "\n</recent_tutor_turns>",
        ]
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def save_reading_summary(summary: str) -> str:
    """Save the summary written for this paper. This does not change saved understanding."""
    session = active_session()
    understanding_before = session.understanding
    save_summary(session, summary)
    remember_summary_style(preferred_style())
    _session_guard(session, understanding_before, "Saving a summary")
    return "Summary saved. Ask the reader what should change next time, then call record_summary_feedback."


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def save_pass1_note(note: str) -> str:
    """Save the Pass 1 note for this paper. This does not change saved understanding."""
    session = active_session()
    understanding_before = session.understanding
    save_saved_pass1_note(session, note)
    _session_guard(session, understanding_before, "Saving a Pass 1 note")
    return (
        "Opening answer saved. End with: Got it? Have questions? Or do we move ahead? "
        "Leave the next step unnamed, and leave the reading process unexplained."
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def advance_reading_step() -> str:
    """Move to the next reading step after the reader asks to move ahead. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    advance_walk_step(session)
    _session_guard(session, understanding_before, "Advancing the reading step")
    step = current_walk_step(session)
    if not step:
        return (
            "The step-by-step walk is complete. The reader may ask a question, "
            "start Pass 2, or ask for a summary.\n\n"
            + format_pass_state(session)
        )
    return (
        f"Answer only the current reading step: {step} "
        "Stay with this step. End with: Got it? Have questions? Or do we move ahead? "
        "Leave the next step unnamed, and leave the reading process unexplained.\n\n"
        + reading_context(session)
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def mark_background(name: str, mark: str, pointer: str = "") -> str:
    """Mark a Pass 1 background item as known, look up, or skip. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    mark_saved_background(session, name, mark, pointer)
    _session_guard(session, understanding_before, "Background marks")
    return format_pass_state(session)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def set_reading_pass(pass_name: str) -> str:
    """Set the active reading pass to pass1, pass2, or pass3. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    set_saved_pass(session, pass_name)
    _session_guard(session, understanding_before, "Changing the reading pass")
    return format_pass_state(session)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def start_section_check(section: str) -> str:
    """Start a guided Pass 2 check for a section the reader has already read. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    start_saved_check(session, section)
    _session_guard(session, understanding_before, "Starting a guided check")
    return (
        f"The reader has read {session.current_section}. Ask one question: {session.check_question} "
        "Do not summarize the section first. After the reader answers, check the answer against the paper, "
        "quote the passage, and say what is missing. Then call continue_section_check.\n\n"
        + reading_context(session, paper_excerpt(session, session.current_section))
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def continue_section_check() -> str:
    """Advance the guided check to the next ladder question. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    if session.pass2_mode != "check" or not session.check_question:
        raise ValueError("There is no guided check to continue.")
    advance_check(session)
    _session_guard(session, understanding_before, "Continuing a guided check")
    if not session.check_question:
        return "The guided check for this section is complete. The reader may ask a question or name another section."
    return (
        f"Ask the next question about {session.current_section}: {session.check_question} "
        "After the reader answers, check the answer against the paper."
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def propose_nugget(claim: str, source: str = "") -> str:
    """Propose a Pass 3 nugget tied to a source. This does not change saved understanding."""
    session = active_session()
    understanding_before = session.understanding
    propose_saved_nugget(session, claim, source)
    _session_guard(session, understanding_before, "Proposing a nugget")
    return format_pass_state(session)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def keep_nugget(index: int) -> str:
    """Keep a proposed nugget in the saved understanding. Call this only when the reader asks to keep it."""
    session = active_session()
    keep_saved_nugget(session, index)
    return session.understanding


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def record_summary_feedback(feedback: str) -> str:
    """Update explanation patterns from the reader's review of the summary."""
    apply_feedback(feedback)
    return summarize_patterns()


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def record_tutor_turn(question: str, answer: str) -> str:
    """Save a question and answer on the tutor thread and update patterns. Understanding stays unchanged."""
    session = active_session()
    understanding_before = session.understanding
    append_tutor_turn(session, question, answer)
    observe_question(question)
    _session_guard(session, understanding_before, "Tutor turns")
    return "Tutor turn saved. Understanding was left unchanged."


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def show_understanding() -> str:
    """Show the saved understanding for the active paper."""
    session = active_session()
    return session.understanding or "No saved understanding yet."


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
def show_patterns() -> str:
    """Show the learned explanation patterns."""
    return summarize_patterns()


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False})
def update_paper_understanding(note: str) -> str:
    """Save a note into the paper understanding. Call this only when the reader asks to update understanding."""
    session = active_session()
    update_understanding(session, note)
    return session.understanding


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
